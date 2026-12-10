#ifndef AZ03_CONTROLLER_MQH
#define AZ03_CONTROLLER_MQH
#include "Strategy.mqh"
#include "ManualBE.mqh"
#include "Panel.mqh"
#include "Activation.mqh"
#include "Services/ClockProducer.mqh"
#include "ClockProvisioning.mqh"
#include "Telemetry.mqh"
#include "Migration.mqh"
#include "Observe.mqh"
#include "BrokerSessionsDriver.mqh"
#include "ClockMaintenance.mqh"
class CAZController
{
private:
   CAZMutableState m_state; CAZOwnership m_owner; CAZJournal m_journal;
   CAZNativeBroker m_native_broker; IAZBroker *m_broker;
   CAZFeed m_feed; CAZStrategy m_strategy; CAZRateSource *m_rates;
   CAZExecutor *m_executor; CAZManagement *m_bot; CAZManualBE *m_manual;
   CAZServiceInputs m_local_service; CAZServiceInputs *m_services; AZServiceSnapshot m_service;
   CAZTelemetry m_telemetry; CAZObserveWriter m_observe; CAZBrokerSessionsDriver m_broker_driver; CAZPanel m_panel; AZHealth m_health;
   AZActivationCapability m_activation; AZReadiness m_ready; AZAccountSnapshot m_account;
   // Operating clock: checkpoint from the journal trailer (never from
   // AZState), presence flag, and the process-local runtime. The runtime
   // is never restored: an EA restart starts with no authority and a new
   // challenge, and a service restart needs a new marker/pair.
   AZOperatingClockCheckpoint m_operating; bool m_operating_present; CAZClockRuntime m_clock_runtime;
   // ROUND29 Item 2 — production activation (re-reviewed design,
   // ACCEPT WITH LIMITATIONS). The production slot is SEPARATE
   // process-lifetime memory, never shared with the Tester-only
   // m_activation slot, never persisted, never restored on restart,
   // never auto-renewed (J3). The revocation latch is a SEPARATE,
   // activation-scoped latch (design section 5/M-5): it is NOT a
   // change to latch Q1-Q3/L6-L7. m_production_reason carries the
   // last specific production refusal code for health/telemetry;
   // activation_not_confirmed is a HEALTH REASON ONLY (staged but
   // unconfirmed) and is never raised as a refusal code.
   CAZNativeClockObservationSource m_clock_observation_source;
   AZProductionActivationSlot m_production_activation; AZStagedActivation m_staged_activation;
   AZActivationTrust m_production_trust; bool m_production_trust_present;
   bool m_production_latched; string m_production_latch_reason,m_production_reason;
   CAZOperatorLiveApproval m_operator_approval;
   // ROUND16 Section B: persistent bounded operating replay. The
   // cursor and the pending attempt survive across Timer calls; each
   // Timer call advances it by at most one batch (<=256 records,
   // including any uncached dependency batch read) and PENDING
   // installs nothing. Phase 0 = idle, 1 = verifying the committed
   // head (so it can be MarkAccepted), 2 = verifying the staged
   // target head. The cursor is retained after success, READY at the
   // adopted head, so the next adoption proves from it without a
   // full re-replay; it is Reset only on ERROR (a failed fold may
   // have partially applied one batch and is never resumed).
   CAZClockReplayCursor m_replay_cursor; int m_replay_phase;
   AZServiceSnapshot m_replay_staged,m_replay_latest; AZClockProcessMarker m_replay_marker;
   AZClockCoverage m_replay_verified; AZOperatingClockCheckpoint m_replay_adopted;
   bool m_replay_needs_commit; string m_replay_reason;
   AZEvent m_status_events[]; string m_root,m_build,m_reference; long m_last_drive,m_last_service;
   bool m_initialized,m_busy,m_poisoned,m_feed_ready,m_trade_dirty,m_status_changed;
   bool m_native_configured,m_runtime_ready,m_waiting_account;
   long m_processed; double m_max_callback;
   bool Commit(AZState &next,AZError &error)
   {
      if(!m_journal.Commit(next,error)) { m_poisoned=true; return false; }
      m_journal.Stamp(next); m_state.value=next; return true;
   }
   bool Bootstrap(AZError &error)
   {
      if(m_broker!=GetPointer(m_native_broker)) return true;
      AZBinding b=m_state.value.envelope.binding; string server=AccountInfoString(ACCOUNT_SERVER),currency=AccountInfoString(ACCOUNT_CURRENCY);
      long login=AccountInfoInteger(ACCOUNT_LOGIN);
      if((StringLen(server)>0 && server!=b.server) || (login>0 && (string)login!=b.login) ||
         (StringLen(currency)>0 && currency!="USD") || (login>0 && StringLen(server)>0 && AccountInfoInteger(ACCOUNT_MARGIN_MODE)!=ACCOUNT_MARGIN_MODE_RETAIL_HEDGING))
         return AZFail(error,"controller_binding_changed","known account identity/currency/mode contradicts explicit binding");
      if(!TerminalInfoInteger(TERMINAL_CONNECTED)) return AZFail(error,"broker_disconnected","native account proof unavailable while disconnected");
      if(m_native_configured) return true;
      AZLocalConfiguration c=m_state.value.controls.configuration;
      if(!m_native_broker.Configure(b,c.economics,c.anchor,error)) return false;
      m_native_configured=true; return true;
   }
   // ROUND14 Task 4: once an operating checkpoint is committed,
   // "now" comes from the independently checked runtime plus the
   // committed effective mapping (AZOperatingView over the
   // checkpoint lineages). The runtime is the UTC authority;
   // the effective-view mapping call gates coverage of the
   // current server epoch. The historical configuration map is
   // never a substitute after adoption. Before adoption (no
   // checkpoint yet) the historical path remains: that is the
   // policy-authorization bootstrap, before any operating
   // authority exists, and its staged last_utc is only a
   // watermark seed, never operating evidence.
   bool MappedNow(long &utc,AZError &error)
   {
      if(AZServiceHasOperating(m_service) && m_operating_present)
      {
         AZClockMap effective; if(!AZOperatingView(m_state.value.controls.configuration.clock,m_operating.lineages,effective,error)) return false;
         datetime mapped=0; if(!AZMapTime(m_account.server_epoch,effective,mapped,error)) return false;
         if(!m_account.quote_ready) return AZFail(error,"operating_service_runtime","bound quote required for operating now");
         long utc_msc=0; if(!m_clock_runtime.Now(m_service.lease,m_account.quote,utc_msc,error)) return false;
         utc=utc_msc/1000; return true;
      }
      datetime value=0; if(!AZMapTime(m_account.server_epoch,m_state.value.controls.configuration.clock,value,error)) return false; utc=(long)value; return true;
   }
   void Event(AZEvent &event,const string name,const string id,const string reason,const string basis="operational")
   {
      event.binding=m_state.value.envelope.binding; event.name=name; event.id=id; event.reason=reason;
      event.ticket=""; event.proof_basis=basis; event.time_basis="broker"; event.utc=""; event.server_msc=m_account.server_epoch*1000;
      long utc=0; AZError ignored; bool utc_ok=false;
      if(AZServiceHasOperating(m_service))
      { long utc_msc=0; if(m_account.quote_ready && m_clock_runtime.Now(m_service.lease,m_account.quote,utc_msc,ignored)) { utc=utc_msc/1000; utc_ok=true; } }
      else utc_ok=AZServiceClock(m_service,m_state.value.controls.configuration,m_account.server_epoch,ignored) && MappedNow(utc,ignored);
      if(utc_ok)
      { event.time_basis="utc"; AZUTCText(utc,event.utc,ignored); }
   }
   void Status(const string name,const string capability,const string status,const string reason,const string recovery)
   {
      int i=-1; for(int j=0;j<ArraySize(m_health.components);j++) if(m_health.components[j].name==name) i=j;
      if(i<0) { i=ArraySize(m_health.components); ArrayResize(m_health.components,i+1); }
      AZComponentState c=m_health.components[i]; bool changed=c.status!=status || c.reason!=reason;
      c.name=name; c.capability=capability; c.status=status; c.reason=reason; c.recovery=recovery;
      if(changed) c.first_server=m_account.server_epoch;
      c.last_server=m_account.server_epoch; if(status=="ready") c.last_good_server=m_account.server_epoch;
      m_health.components[i]=c;
      if(changed)
      {
         AZEvent event; string transition=status=="ready" ? "recovered" : status=="waiting" ? "waiting" : "blocked";
         Event(event,transition,"health-"+name+"-"+IntegerToString(m_state.value.journal.sequence+1)+"-"+IntegerToString(ArraySize(m_status_events)),name+":"+reason);
         int n=ArraySize(m_status_events); ArrayResize(m_status_events,n+1); m_status_events[n]=event; m_status_changed=true;
      }
   }
   bool FlushStatus(AZError &error)
   {
      if(!m_status_changed) return true;
      AZState next=m_state.value; ArrayResize(next.components,ArraySize(m_health.components));
      for(int i=0;i<ArraySize(next.components);i++) next.components[i]=m_health.components[i];
      for(int i=0;i<ArraySize(m_status_events);i++) if(!AZQueueEvent(next,m_status_events[i],error)) return false;
      if(!Commit(next,error)) return false; ArrayResize(m_status_events,0); m_status_changed=false; return true;
   }
   bool PersistManagementBlocks(const AZEvent &events[],AZError &error)
   {
      AZState next=m_state.value; bool changed=false;
      for(int i=0;i<ArraySize(events);i++) if(StringFind(events[i].name,"blocked_")>=0)
      {
         AZEvent event; Event(event,"blocked",events[i].id,events[i].name); event.ticket=events[i].ticket;
         if(!AZQueueEvent(next,event,error)) return false; changed=true;
      }
      return !changed || Commit(next,error);
   }
   bool PreflightConfiguration(AZState &candidate,AZError &error,const bool clock_only=false)
   {
      AZLocalConfiguration c=candidate.controls.configuration;
      if(ArraySize(c.economics)==0 || c.economics[0].symbol!=c.binding.symbol)
         return AZFail(error,"configuration_economics","first policy must identify the exact primary strategy symbol");
      for(int i=0;i<ArraySize(c.economics);i++)
      {
         AZBinding expected=c.binding; expected.symbol=c.economics[i].symbol;
         // A flat Observe clock append may retain an expired, otherwise valid
         // immutable policy. It does not renew it: native entry valuation still
         // requires current economics. This permits a subsequent separate cost
         // refresh when clock and policy expired together.
         long policy_epoch=clock_only ? c.economics[i].valid_from : m_account.server_epoch;
         if(!AZEconomicsValid(c.economics[i],policy_epoch) || !MathIsValidNumber(c.economics[i].spec.volume_max) ||
            !AZBindingSame(c.economics[i].spec.envelope.binding,expected))
            return AZFail(error,"configuration_economics","every policy requires complete current bound economics");
         for(int j=0;j<i;j++) if(c.economics[j].symbol==c.economics[i].symbol)
            return AZFail(error,"configuration_economics","duplicate symbol policy is ambiguous");
      }
      // Configure only local staged consumers. A rejected proposal cannot reset
      // the functioning feed, strategy or native adapter.
      CAZNativeBroker broker; CAZFeed feed; CAZStrategy strategy;
      if(m_broker==GetPointer(m_native_broker) && !broker.Configure(c.binding,c.economics,c.anchor,error)) return false;
      if(!feed.Configure(c.binding.symbol,c.clock,m_rates,error) || !strategy.Init(c.economics[0].spec,c.clock,error)) return false;
      if(candidate.strategy.configured)
         return feed.Restore(candidate,error) && strategy.Restore(candidate,error);
      feed.Checkpoint(candidate);
      return strategy.Save(candidate,error) && feed.Restore(candidate,error) && strategy.Restore(candidate,error);
   }
   bool ConfigurationBuildPending()
   {
      AZLocalConfiguration c=m_state.value.controls.configuration;
      return c.confirmed && AZBindingSame(c.binding,m_state.value.envelope.binding) &&
         c.reference_hash==m_reference && AZOperatingIsHex64(c.build_hash) && c.build_hash!=m_build;
   }
   bool ConfigureRuntime(AZError &error)
   {
      AZLocalConfiguration c=m_state.value.controls.configuration;
      if(!c.confirmed) return AZFail(error,"configuration_missing","review and confirm local versioned evidence in MT5");
      if(!AZBindingSame(c.binding,m_state.value.envelope.binding) || c.build_hash!=m_build || c.reference_hash!=m_reference)
         return AZFail(error,"configuration_build_or_binding","configuration must identify this exact bound build/reference");
      if(m_broker==GetPointer(m_native_broker) && !m_native_broker.Configure(c.binding,c.economics,c.anchor,error)) return false;
      if(!m_feed.Configure(c.binding.symbol,c.clock,m_rates,error)) return false;
      if(m_state.value.strategy.configured)
      { if(!m_feed.Restore(m_state.value,error) || !m_strategy.Restore(m_state.value,error)) return false; }
      else
      {
         if(ArraySize(c.economics)==0 || !m_strategy.Init(c.economics[0].spec,c.clock,error)) return false;
         AZState next=m_state.value; m_feed.Checkpoint(next); if(!m_strategy.Save(next,error) || !Commit(next,error)) return false;
      }
      if(m_operating_present)
      {
         if(!m_feed.SetOperatingView(m_operating.lineages,error) || !m_strategy.SetOperatingView(m_operating.lineages,error) ||
            !m_telemetry.SetOperatingView(m_operating.lineages,error) || !m_observe.SetOperatingLineages(m_operating.lineages,error) ||
            !m_broker_driver.SetOperatingLineages(m_operating.lineages,error)) return false;
         m_observe.SetClockRuntime(GetPointer(m_clock_runtime));
         m_broker_driver.SetClockRuntime(GetPointer(m_clock_runtime));
         m_observe.SetOperatingCheckpoint(m_operating);
         m_broker_driver.SetOperatingCheckpoint(m_operating);
      }
      // ROUND29 Item 2 (C8): bind the production observation source
      // here, AFTER configuration confirmation and binding match
      // (not in Init, which runs before the confirmed configuration
      // exists). A binding failure is NOT fatal to startup: the EA
      // continues in Observe, Drive re-attempts while unbound, and
      // production install refuses with operating_source_unbound
      // until ObservationSourceBound() is true.
      { AZError bind_error; BindClockObservationSource(bind_error); }
      m_executor.SetBEPolicy(c.be_policy); m_runtime_ready=true; return true;
   }
   // ROUND29 Item 2 (design section 3.6, R-1): the SINGLE clock
   // selector, used at EffectiveLive, RefreshReadiness, Reconcile,
   // and Drive. Operating-branch iff an operating frame OR a
   // committed checkpoint exists; failure in the selected branch
   // refuses with that branch's code and there is NO OR-fallback.
   // MappedNow is deliberately NOT conformed (design R2 scope):
   // it is unchanged and is not a Live gate.
   bool ClockAuthorized(AZError &error)
   {
      AZLocalConfiguration c=m_state.value.controls.configuration;
      if(AZClockBranchOperating(m_service,m_operating_present))
         return m_operating_present && m_account.quote_ready && AZServiceClock(m_service,c,m_operating,m_clock_runtime,m_account.quote,error);
      return AZServiceClock(m_service,c,m_account.server_epoch,error);
   }
   // ROUND29 Item 2 (C8): steps (1)-(4) in order — provider
   // Configure(envelope binding), file-backed marker from the owner
   // directory (reread for each runtime check), runtime
   // ConfigureObservationSource. A harness-only SetBoundQuote quote
   // can never satisfy this check: only the bound native provider
   // makes ObservationSourceBound() true.
   bool BindClockObservationSource(AZError &error)
   {
      // Tester fixtures own their synthetic quotes. Binding the native
      // account provider here makes Confirm read the real demo account
      // against a fixture binding. Production still requires that provider.
      if(MQLInfoInteger(MQL_TESTER)!=0)
         return AZFail(error,"operating_source_tester","native account observation is production-only");
      if(!m_clock_observation_source.Configure(m_state.value.envelope.binding,error)) return false;
      if(!m_clock_observation_source.BindMarkerDirectory(m_owner.Directory(),error)) return false;
      return m_clock_runtime.ConfigureObservationSource(GetPointer(m_clock_observation_source),error);
   }
   // ROUND29 Item 2 (T4): the once-per-Drive trust re-read, called
   // from Drive before the first EffectiveLive evaluation of that
   // Drive. This method NEVER fails Drive: with no slot installed
   // any trust state is harmless (a pre-activation restore, absence,
   // or malformation never latches); with a slot installed, a flip
   // (revocation, verifier change, absence, malformation, or a
   // single failed re-read) clears the slot AND sets the
   // process-lifetime latch in the same Drive. Restoring the file
   // afterwards changes nothing: only a fresh P3 + C1-C3 install
   // (RUL-L1 clearing path) or a process restart clears the latch.
   void RefreshProductionTrust()
   {
      AZError error; string text; AZActivationTrust trust; bool present=false; string code="";
      if(AZActivationReadOwnerText(m_owner.Directory(),"activation-trust.txt","activation_trust_missing",text,error) &&
         AZActivationParseTrust(text,trust,error)) present=true;
      else code=error.code;
      string flip=AZProductionTrustFlipCode(m_production_activation.installed,present,code,trust,m_production_activation);
      if(present) { m_production_trust=trust; m_production_trust_present=true; }
      else m_production_trust_present=false;
      if(StringLen(flip)>0)
      {
         AZProductionActivationSlot empty_slot; m_production_activation=empty_slot;
         m_production_latched=true; m_production_latch_reason=flip; m_production_reason=flip;
      }
   }
   bool EffectiveLive()
   {
      AZLocalConfiguration c=m_state.value.controls.configuration;
      AZError clock;
      // Mode is determined FIRST, by MQL_TESTER at evaluation time
      // — never by a flag, input, file, or stored mode (design 3.5).
      if(MQLInfoInteger(MQL_TESTER)!=0)
      {
         // Tester branch: every Tester gate conjunct below is
         // preserved verbatim (AZ03-Test/ root, Tester m_activation
         // slot). The clock element is the corrected ClockAuthorized
         // selector per design section 3.6, replacing the legacy-only
         // call at the old line 191: a Tester operating frame no
         // longer fails on version alone, and a Tester legacy frame
         // still passes via the legacy branch. Production state
         // (slot, trust, latch, staged) is ignored in Tester mode.
         if(!ClockAuthorized(clock)) return false;
         return StringFind(m_root,"AZ03-Test/")==0 && m_activation.verified &&
            StringLen(m_activation.id)>0 && StringLen(m_activation.evidence_id)>0 && AZBindingSame(m_activation.binding,m_state.value.envelope.binding) &&
            m_activation.config_id==c.id && m_activation.config_version==c.version && m_activation.build_hash==m_build && m_activation.reference_hash==m_reference &&
            m_activation.owner_generation==m_owner.Generation() && m_account.server_epoch<m_activation.expires_server &&
            m_state.value.controls.requested_mode=="Live" && c.confirmed && m_runtime_ready && !m_waiting_account && m_account.connected && !m_poisoned;
      }
      // Production branch (MQL_TESTER == 0): every old conjunct is
      // kept (adapted to production mode) and the production gates
      // are added — owner-held production slot, trust-file match,
      // per-Drive revocation re-checks, the revocation latch,
      // Panel confirmation (install path only), process-lifetime
      // install, bound observation source (install gate, C2), and
      // the 7-day window (install gate, E6). Bootstrap and
      // ConfigureRuntime are NEVER called from here: only pure
      // observable state is checked (design 3.5, R-8c).
      AZProductionLiveInputs live_in;
      // Explicit operator-approved authority is separate from release evidence.
      // It is created only by the chart Request Live / Confirm route below.
      if(m_operator_approval.Active())
      {
         AZError migration;
         if(!AZMigrationLiveReady(m_state.value,m_reference,migration))
         { m_operator_approval.Revoke(); m_production_reason=migration.code; return false; }
         if(!m_operator_approval.Permitted(m_state.value.envelope.binding,c,m_build,m_reference,m_owner.Generation(),m_account.server_epoch))
         { m_operator_approval.Revoke(); m_production_reason="operator_approval_expired_or_changed"; return false; }
         if(!m_owner.Held() || m_production_latched)
         { m_production_reason=m_production_latched ? m_production_latch_reason : "owner_not_held"; return false; }
         live_in.requested_live=m_state.value.controls.requested_mode=="Live"; live_in.config_confirmed=c.confirmed;
         live_in.poisoned=m_poisoned; live_in.runtime_ready=m_runtime_ready; live_in.waiting_account=m_waiting_account;
         live_in.account_connected=m_account.connected; live_in.clock_ok=ClockAuthorized(clock); live_in.clock_code=clock.code;
         live_in.currency_ok=m_account.currency=="USD"; live_in.margin_ok=m_account.hedge;
         string reason; bool live=AZLiveOperationalEvaluate(live_in,reason);
         m_production_reason=live ? "operator-approved; release uncertified; clears on restart" : reason; return live;
      }
      live_in.slot_installed=m_production_activation.installed;
      live_in.verified=m_production_activation.capability.verified;
      live_in.id=m_production_activation.capability.id; live_in.evidence_id=m_production_activation.capability.evidence_id;
      live_in.latched=m_production_latched; live_in.latched_reason=m_production_latch_reason;
      live_in.binding_same=AZBindingSame(m_production_activation.capability.binding,m_state.value.envelope.binding);
      live_in.config_same=m_production_activation.capability.config_id==c.id && m_production_activation.capability.config_version==c.version;
      live_in.build_same=m_production_activation.capability.build_hash==m_build;
      live_in.reference_same=m_production_activation.capability.reference_hash==m_reference;
      live_in.generation_same=m_production_activation.capability.owner_generation==m_owner.Generation();
      live_in.owner_held=m_owner.Held();
      live_in.server_epoch=m_account.server_epoch; live_in.expires_server=m_production_activation.capability.expires_server;
      if(m_production_trust_present)
      {
         for(int r=0;r<ArraySize(m_production_trust.revoked_key_ids);r++) if(m_production_trust.revoked_key_ids[r]==m_production_activation.review_key_id) live_in.key_revoked=true;
         for(int r=0;r<ArraySize(m_production_trust.revoked_capability_ids);r++) if(m_production_trust.revoked_capability_ids[r]==m_production_activation.capability.id) live_in.capability_revoked=true;
      }
      live_in.trust_present=m_production_trust_present;
      live_in.trust_verifier=m_production_trust.verifier_source_sha256; live_in.slot_verifier=m_production_activation.verifier_source_sha256;
      live_in.requested_live=m_state.value.controls.requested_mode=="Live";
      live_in.config_confirmed=c.confirmed; live_in.poisoned=m_poisoned; live_in.runtime_ready=m_runtime_ready;
      live_in.waiting_account=m_waiting_account; live_in.account_connected=m_account.connected;
      live_in.clock_ok=ClockAuthorized(clock); live_in.clock_code=clock.code;
      live_in.currency_ok=StringLen(m_account.currency)==0 || m_account.currency=="USD";
      live_in.margin_ok=StringLen(m_account.login)==0 || m_account.hedge;
      string reason; bool live=AZProductionLiveEvaluate(live_in,reason); m_production_reason=reason; return live;
   }
   bool RefreshReadiness(AZError &error)
   {
      AZReadiness r; r.envelope.binding=m_state.value.envelope.binding; r.observe=!EffectiveLive();
      // ROUND29 Item 2 (design 3.5, R-8b): live-clock telemetry is
      // mapped by SELECTED branch through the same fields — never a
      // separate field, never legacy fields while operating is
      // selected. Set only on ClockAuthorized success, as before.
      AZError clock; bool live_clock=ClockAuthorized(clock);
      if(live_clock)
      {
         r.clock=m_state.value.controls.configuration.clock;
         if(AZClockBranchOperating(m_service,m_operating_present)) { r.live_clock_id=m_service.lease.id; r.live_clock_expires_server=m_service.lease.expires_server; }
         else { r.live_clock_id=m_service.clock_proof_id; r.live_clock_expires_server=m_service.clock_expires_server; }
      }
      m_telemetry.SetClockEvidence(r.live_clock_id,r.live_clock_expires_server);
      r.ownership.binding=r.envelope.binding; r.ownership.id=m_owner.Directory(); r.ownership.held=m_owner.Held(); r.ownership.generation=m_owner.Generation();
      int n=ArraySize(m_state.value.feed.m5);
      if(n>0 && m_feed_ready && ArraySize(m_state.value.controller.pending_m5)==0)
      {
         r.inputs.binding=r.envelope.binding; r.inputs.id="feed-"+m_state.value.feed.m5[n-1].id; r.inputs.last_bar_id=m_state.value.feed.m5[n-1].id;
         r.inputs.map_id=r.clock.id; r.inputs.map_version=r.clock.map_version; r.inputs.completed_server=m_state.value.feed.m5[n-1].server_close;
         r.inputs.observed_msc=(long)GetTickCount64(); r.inputs.stable=true; r.inputs.synchronized=true;
      }
      if(AZBindingSame(m_service.binding,r.envelope.binding) && m_service.calendar_status=="ready" && m_service.produced_server<=m_account.server_epoch &&
         m_account.server_epoch<m_service.expires_server) r.calendar=m_service.calendar;
      AZAccountSnapshot reconciled;
      if(m_executor.LastReconciled(reconciled,error) && reconciled.content_digest==m_account.content_digest)
      {
         r.reconciliation.binding=r.envelope.binding; r.reconciliation.id="native-"+reconciled.content_digest;
         r.reconciliation.snapshot_digest=reconciled.content_digest; r.reconciliation.owner_generation=m_owner.Generation();
         r.reconciliation.state_sequence=m_state.value.journal.sequence; ArrayResize(r.reconciliation.position_tickets,ArraySize(reconciled.positions));
         for(int i=0;i<ArraySize(reconciled.positions);i++) r.reconciliation.position_tickets[i]=reconciled.positions[i].ticket;
      }
      AZDailyEvidence evidence=m_state.value.controls.baseline; AZBrokerHistory history; AZError daily_error;
      if(m_broker.History((datetime)m_state.value.controls.configuration.anchor.from_server,(datetime)m_account.server_epoch,history,daily_error))
      {
         if(StringLen(evidence.id)==0 || evidence.day!=m_account.day)
         {
            AZLedgerProof proof;
            if(AZLedgerCoherent(history,m_account,proof,daily_error) && !proof.boundary_exposure)
            {
               AZDailyEvidence flat; flat.envelope.binding=r.envelope.binding; flat.id="flat-ledger-"+m_account.day+"-"+StringSubstr(proof.digest,0,16);
               flat.day=m_account.day; flat.method="flat_ledger"; flat.source_id="native-complete-ledger"; flat.verified=true; flat.official=false;
               flat.starting_balance=proof.starting_balance; flat.starting_equity=proof.starting_balance; flat.current_ledger_balance=proof.current_balance;
               flat.boundary_server=AZServerMidnight(m_account.server_epoch); flat.valid_until_server=flat.boundary_server+86400;
               flat.history_id=history.id; flat.ledger_digest=proof.digest; flat.daily_fraction=0.03; flat.total_floor=90000; flat.operational_buffer=200;
               AZDailyLimit verified;
               if(AZDailyBaseline(history,m_account,flat,verified,daily_error))
               { AZState next=m_state.value; next.controls.baseline=flat; if(!Commit(next,error)) return false; evidence=flat; }
            }
         }
         // Refresh only current ledger binding. Official midnight values are
         // immutable evidence, never replaced by the latest account snapshot.
         evidence.history_id=history.id; evidence.ledger_digest=history.ledger_digest; evidence.current_ledger_balance=m_account.balance;
         if(StringLen(evidence.id)>0) AZDailyBaseline(history,m_account,evidence,r.daily,daily_error);
      }
      // Automatic baseline persistence may advance the authoritative sequence.
      if(StringLen(r.reconciliation.id)>0) r.reconciliation.state_sequence=m_state.value.journal.sequence;
      m_ready=r; bool ready;
      if(m_operating_present) ready=AZPrepareReadinessOperating(m_account,m_state.value,m_operating.lineages,m_ready,error);
      else ready=AZPrepareReadiness(m_account,m_state.value,m_ready,error);
      m_executor.SetReadiness(m_ready,m_state.value.controls.configuration.anchor.from_server); m_bot.SetReadiness(m_ready); m_manual.SetReadiness(m_ready);
      m_health.effective_mode=EffectiveLive() ? "Live" : "Observe"; m_health.release_ready=EffectiveLive();
      return ready;
   }
   bool Reconcile(AZError &error,bool &fresh_receipt)
   {
      fresh_receipt=false; long prior=m_executor.ReconciliationSequence();
      // Historical mapping remains usable for read-only broker-event lineage.
      // Missing current proof forces Observe, including automatic TP correction.
      AZReadiness readonly=m_ready; readonly.clock=m_state.value.controls.configuration.clock;
      AZError clock; if(!ClockAuthorized(clock)) readonly.observe=true;
      m_executor.SetReadiness(readonly,m_state.value.controls.configuration.anchor.from_server);
      AZEvent events[]; bool ok=m_executor.Reconcile((datetime)0,events,error);
      // Events are already durable even if a later readiness/target check fails.
      AZError sample; AZAccountSnapshot actual;
      if(m_executor.ReconciliationSequence()>prior && m_executor.LastReconciled(actual,sample))
      { fresh_receipt=true; m_account=actual; m_health.server_epoch=actual.server_epoch; m_telemetry.SetAccount(m_account); }
      AZError ready_error; RefreshReadiness(ready_error); return ok;
   }
   bool Reconcile(AZError &error) { bool fresh=false; return Reconcile(error,fresh); }
   bool CaptureFeed(AZError &error)
   {
      if(ArraySize(m_state.value.controller.pending_m5)>0) return true;
      AZBar five[],hour[]; AZHealth feed_health; bool ok=m_feed.Poll(five,hour,feed_health,error); m_feed_ready=ok && feed_health.ready;
      Status("inputs","entry_and_management",m_feed_ready ? "ready" : feed_health.durable_halt.present ? "blocked" : "waiting",feed_health.reason,"retry coherent completed observations; preserve original revisions");
      AZState next=m_state.value; m_feed.Checkpoint(next);
      ArrayResize(next.controller.pending_m5,ArraySize(five)); for(int i=0;i<ArraySize(five);i++) next.controller.pending_m5[i]=five[i];
      ArrayResize(next.controller.pending_h1,ArraySize(hour)); for(int i=0;i<ArraySize(hour);i++) next.controller.pending_h1[i]=hour[i];
      // A fresh observation epoch alone is volatile. Compare without that one
      // timestamp, then commit the complete original checkpoint for real changes.
      AZState comparison=next; comparison.feed.last_server_epoch=m_state.value.feed.last_server_epoch;
      string before,after; if(!AZExecutionStateDigest(comparison,after) || !AZExecutionStateDigest(m_state.value,before)) return false;
      if(before!=after && !Commit(next,error)) return false;
      return ok;
   }
   string DecisionDetail(const AZDecision &d)
   {
      string detail="{\"stage\":"+AZJsonString(d.stage)+",\"stream\":"+AZJsonString(d.stream)+",\"source_family\":"+AZJsonString(d.source_family)+
         ",\"parent_id\":"+AZJsonString(d.parent_id)+",\"selected_id\":"+AZJsonString(d.selected_id)+",\"allowed\":"+(d.allowed ? "true" : "false")+
         ",\"reason\":"+AZJsonString(d.reason)+",\"known_at\":"+IntegerToString(d.known_at)+",\"fresh\":"+(d.fresh ? "true" : "false")+",\"aligned\":"+(d.aligned ? "true" : "false")+",\"evidence\":[";
      for(int i=0;i<ArraySize(d.evidence);i++)
      { AZEvidence e=d.evidence[i]; if(i>0) detail+=","; detail+="{\"id\":"+AZJsonString(e.id)+",\"kind\":"+AZJsonString(e.kind)+",\"known_at\":"+AZJsonString(e.known_at)+",\"allowed\":"+(e.allowed ? "true" : "false")+",\"low\":"+(e.low.present ? AZTelemetryNumber(e.low.value) : "null")+",\"high\":"+(e.high.present ? AZTelemetryNumber(e.high.value) : "null")+",\"atr\":"+(e.atr.present ? AZTelemetryNumber(e.atr.value) : "null")+"}"; }
      return detail+"]}";
   }
   bool Step(AZError &error)
   {
      AZBar bar=m_state.value.controller.pending_m5[0],hour[]; int consumed=0;
      for(int i=0;i<ArraySize(m_state.value.controller.pending_h1);i++)
      { if(m_state.value.controller.pending_h1[i].server_close>bar.server_close) break; int n=ArraySize(hour); ArrayResize(hour,n+1); hour[n]=m_state.value.controller.pending_h1[i]; consumed++; }
      AZDecision decisions[]; AZSetup setups[]; if(!m_strategy.Step(bar,hour,decisions,setups,error)) return false;
      AZState next=m_state.value; if(!m_strategy.Save(next,error)) return false;
      for(int i=1;i<ArraySize(next.controller.pending_m5);i++) next.controller.pending_m5[i-1]=next.controller.pending_m5[i];
      ArrayResize(next.controller.pending_m5,ArraySize(next.controller.pending_m5)-1);
      for(int i=consumed;i<ArraySize(next.controller.pending_h1);i++) next.controller.pending_h1[i-consumed]=next.controller.pending_h1[i];
      ArrayResize(next.controller.pending_h1,ArraySize(next.controller.pending_h1)-consumed); next.controller.last_strategy_close=bar.server_close;
      for(int i=0;i<ArraySize(decisions);i++)
      {
         AZEvent event; Event(event,decisions[i].allowed ? "source_candidate" : "strategy_rejected","decision-"+bar.id+"-"+IntegerToString(i),decisions[i].reason,"decision");
         event.setup_id=decisions[i].setup_id; event.source_id=decisions[i].id; event.detail_json=DecisionDetail(decisions[i]);
         if(!AZQueueEvent(next,event,error)) return false;
      }
      for(int i=0;i<ArraySize(setups);i++)
      {
         AZEvent event; Event(event,"setup_selected","selected-"+setups[i].id,"AZ03 fixed rules","decision"); event.setup_id=setups[i].id;
         event.detail_json="{\"setup_close_utc\":"+AZJsonString(setups[i].inversion_time)+",\"stop\":"+AZTelemetryNumber(setups[i].stop)+",\"atr\":"+AZTelemetryNumber(setups[i].atr)+",\"target\":"+AZTelemetryNumber(setups[i].target)+"}";
         if(!AZQueueEvent(next,event,error)) return false;
      }
      if(!Commit(next,error)) return false; m_processed++;
      // Startup/backfill is state recovery only. Executor rechecks the actual
      // quote/account boundary and the original15second source-close window.
      long utc=0; bool eligible=bar.server_close>m_state.value.controller.startup_server && MappedNow(utc,error) &&
         utc>=AZH1Epoch(bar.utc_close.value) && utc-AZH1Epoch(bar.utc_close.value)<=15;
      // Only newly observed committed selections qualify. Backfill/replay cannot
      // manufacture the accepted setup needed by the forward Observe gate.
      if(eligible && m_state.value.controls.requested_mode=="Observe")
      {
         for(int i=0;i<ArraySize(setups);i++)
         {
            AZError observation; bool recorded=m_observe.AcceptedSetup(m_service,m_account,setups[i].id,observation);
            Status("observe_collection","release_evidence",recorded ? "ready" : "waiting",recorded ? "native_bound_chain" : observation.code,"retain original evidence; restore confirmed clock/config/migration; never backfill coverage");
         }
      }
      if(ArraySize(setups)>0)
      {
         AZError rec; Reconcile(rec); AZError ready; RefreshReadiness(ready);
         bool allowed=eligible && EffectiveLive() && !m_state.value.controls.pause_entries && AZBEPolicyValid(m_state.value.controls.configuration.be_policy,m_state.value.envelope.binding);
         if(allowed) { AZDecision results[]; m_executor.EnterBatch(setups,(datetime)utc,results,error); }
         else
         {
            AZState blocked=m_state.value;
            for(int i=0;i<ArraySize(setups);i++)
            { AZEvent event; Event(event,"entry_blocked","entry-blocked-"+setups[i].id,!eligible ? "startup_backfill_or_expired" : m_state.value.controls.pause_entries ? "entries_paused" : !EffectiveLive() ? "observe_or_release_pending" : "be_policy_missing","decision"); event.setup_id=setups[i].id; if(!AZQueueEvent(blocked,event,error)) return false; }
            if(!Commit(blocked,error)) return false;
         }
      }
      return true;
   }
   bool Drive(AZError &error)
   {
      if(!m_initialized || m_poisoned) return AZFail(error,"controller_storage_or_startup","recovery required before capabilities");
      if(!m_owner.Held()) return AZFail(error,"controller_owner_lost","exclusive local/CommonFiles ownership required");
      if(!Bootstrap(error))
      {
         bool waiting=error.code=="broker_disconnected"; m_waiting_account=true; m_health.ready=false; m_health.effective_mode="Observe";
         Status("account","entry_and_management",waiting ? "waiting" : "blocked",error.code,waiting ? "reconnect the same explicitly bound USD hedge account" : "explicit binding reconciliation required");
         if(!waiting) { AZError saved=error; FlushStatus(error); m_poisoned=true; error=saved; return false; }
         return FlushStatus(error);
      }
      AZAccountSnapshot a;
      if(!m_broker.Snapshot(a,error)) { m_waiting_account=true; m_health.ready=false; m_health.effective_mode="Observe"; Status("account","entry_and_management","waiting",error.code,"retry native inventory/connection"); return FlushStatus(error); }
      if(!AZBindingSame(a.envelope.binding,m_state.value.envelope.binding))
      { Status("account","entry_and_management","blocked","controller_binding_changed","explicit account binding reconciliation required"); FlushStatus(error); m_poisoned=true; return AZFail(error,"controller_binding_changed","confirmed binding reconciliation required"); }
      m_account=a; m_health.server_epoch=a.server_epoch; m_telemetry.SetAccount(a);
      Status("account","entry_and_management",a.connected ? "ready" : "waiting",a.connected ? "native_inventory" : "disconnected","reconnect native terminal; retain uncertain requests");
      if(!a.connected) { m_waiting_account=true; m_health.ready=false; m_health.effective_mode="Observe"; return FlushStatus(error); }
      // A valid reconnect observation establishes the cutoff before config/feed
      // decisions. A missing initial account epoch can never mean fresh history.
      if(m_waiting_account || m_state.value.controller.startup_server==0)
      { AZState next=m_state.value; next.controller.startup_server=a.server_epoch; if(!Commit(next,error)) return false; m_waiting_account=false; }
      if(!m_state.value.controls.configuration.confirmed) { Status("configuration","entry_and_management","waiting","configuration_missing","review and confirm local evidence in MT5"); return FlushStatus(error); }
      if(!m_runtime_ready && !ConfigureRuntime(error))
      {
         if(!ConfigurationBuildPending()) return false;
         m_health.ready=false; m_health.effective_mode="Observe";
         Status("configuration","entry_and_management","waiting","configuration_build_review_required","review and confirm identity-only configuration for this new build; Live remains disabled");
         return FlushStatus(error);
      }
      // ROUND29 Item 2 (C8/T4): re-attempt the observation-source
      // binding on each Drive while unbound and no production slot
      // is installed, then re-read the trust file once, before the
      // first EffectiveLive evaluation of this Drive.
      if(!m_clock_runtime.ObservationSourceBound() && !m_production_activation.installed) { AZError bind_error; BindClockObservationSource(bind_error); }
      RefreshProductionTrust();
      long utc=0; if(!MappedNow(utc,error)) { Status("clock","entry_and_management","blocked",error.code,"supply explicit historical mapping evidence; never infer offset"); return FlushStatus(error); }
      AZError live_clock; bool clock_ready=ClockAuthorized(live_clock);
      Status("clock","entry_and_management",clock_ready ? "ready" : "waiting",clock_ready ? (AZClockBranchOperating(m_service,m_operating_present) ? m_service.lease.id : m_service.clock_proof_id) : live_clock.code,"refresh independent acquisition against exact confirmed map; never infer offset");
      if(m_state.value.controller.startup_server==0) { AZState next=m_state.value; next.controller.startup_server=a.server_epoch; if(!Commit(next,error)) return false; }
      CaptureFeed(error); if(m_poisoned) return false;
      for(int work=0;work<8 && ArraySize(m_state.value.controller.pending_m5)>0;work++) if(!Step(error)) { m_poisoned=true; return false; }
      AZError reconciled; bool phase_receipt=false; bool settled=Reconcile(reconciled,phase_receipt);
      Status("reconciliation","entry_and_management",settled ? "ready" : "waiting",settled ? "native_order_deal_proof" : reconciled.code,"retry complete anchored broker history; never resend unknown");
      AZError readiness; bool ready=RefreshReadiness(readiness);
      Status("calendar","entry_and_relevant_be",StringLen(m_ready.calendar.id)>0 ? "ready" : "waiting",StringLen(m_ready.calendar.id)>0 ? m_ready.calendar.id : "calendar_absent_or_stale","independent native service must publish fresh committed coverage");
      Status("baseline","entry",StringLen(m_ready.daily.id)>0 ? "ready" : "waiting",StringLen(m_ready.daily.id)>0 ? m_ready.daily.id : "daily_baseline_missing_or_expired","confirm same-account/day official evidence against complete ledger");
      // ROUND29 Item 2 (C3/C5): release health names the specific
      // production state — live id, staged-but-unconfirmed health
      // reason (activation_not_confirmed, HEALTH ONLY), the latched
      // or last specific production refusal code, else the
      // pre-activation default. Tester mode keeps the old behaviour.
      bool release_live=EffectiveLive(); string release_reason;
      if(release_live) release_reason=MQLInfoInteger(MQL_TESTER)!=0 ? m_activation.id : (m_operator_approval.Active() ? "operator-approved; release uncertified" : m_production_activation.capability.id);
      else if(m_staged_activation.present) release_reason="activation_not_confirmed";
      else if(MQLInfoInteger(MQL_TESTER)==0 && StringLen(m_production_reason)>0) release_reason=m_production_reason;
      else release_reason="observe_release_pending";
      Status("release","entry_and_management",release_live ? "ready" : "waiting",release_reason,"later reviewed cutover/release producer required; native Live request alone grants no permission");
      if(phase_receipt && ready && EffectiveLive() && m_feed_ready && ArraySize(m_state.value.controller.pending_m5)==0 &&
         ArraySize(m_state.value.feed.m5)>0 && m_state.value.feed.m5[ArraySize(m_state.value.feed.m5)-1].server_close>m_state.value.controller.startup_server)
      {
         AZEvent events[]; AZError bot_error; bool bot=m_bot.ProcessReconciled(m_state.value.feed.m5,m_account,events,bot_error);
         if(!PersistManagementBlocks(events,error)) return false;
         Status("bot_be","bot_be",bot ? "ready" : bot_error.code=="management_waits_reconciliation" ? "waiting" : "blocked",bot ? "native_management" : bot_error.code,"reconcile; repair only affected target proof; retain original policy and sent tokens");
         // A false result may follow a successful send. Always reconcile and
         // consume the shared root before the independent manual phase.
         AZError between; bool manual_receipt=false; bool between_settled=Reconcile(between,manual_receipt);
         Status("reconciliation","entry_and_management",between_settled ? "ready" : "waiting",between_settled ? "native_order_deal_proof" : between.code,"retry complete anchored broker history; never resend unknown");
         AZError fresh; bool manual_ready=RefreshReadiness(fresh) && manual_receipt;
         AZError manual_error; bool manual=false; ArrayResize(events,0);
         if(manual_ready) manual=m_manual.ProcessReconciled(m_state.value.feed.m5,m_account,events,manual_error);
         else if(StringLen(between.code)>0) manual_error=between; else manual_error=fresh;
         if(!PersistManagementBlocks(events,error)) return false;
         Status("manual_be","manual_be",manual ? "ready" : manual_error.code=="management_waits_reconciliation" ? "waiting" : "blocked",manual ? "explicit_consent_management" : manual_error.code,"reconcile exact consent tuple; preserve server protection on release");
         AZError final_reconcile; Reconcile(final_reconcile);
      }
      m_health.ready=ready; m_health.reason=ready ? "components_ready" : readiness.code;
      return FlushStatus(error);
   }
public:
   CAZController() { m_broker=NULL; m_rates=NULL; m_services=NULL; m_executor=NULL; m_bot=NULL; m_manual=NULL;
      m_initialized=false; m_busy=false; m_poisoned=false; m_feed_ready=false; m_trade_dirty=true; m_status_changed=false; m_native_configured=false; m_runtime_ready=false; m_waiting_account=false; m_last_drive=0; m_last_service=0; m_processed=0; m_max_callback=0; m_replay_phase=0; m_replay_needs_commit=false; m_replay_reason="";
      m_production_trust_present=false; m_production_latched=false; m_production_latch_reason=""; m_production_reason=""; }
   ~CAZController() { Shutdown(); }
   bool Init(const string root,const AZBinding &binding,const string build,const string reference,AZError &error,IAZBroker *broker=NULL,CAZRateSource *rates=NULL,CAZServiceInputs *services=NULL,const bool visible=true)
   {
      ulong started=GetMicrosecondCount(); m_root=root; m_build=build; m_reference=reference; m_rates=rates;
      if(m_initialized || StringLen(build)!=64 || StringLen(reference)!=64 || !m_owner.Configure(root,error) || !m_owner.Acquire(binding,error) ||
         !m_journal.Configure(root,binding,GetPointer(m_owner),error)) return false;
      string path=m_journal.Path();
      if(FileIsExist(path,FILE_COMMON)) { if(!m_journal.Load(m_state.value,error)) return false; m_journal.Stamp(m_state.value); }
      else { m_state.value.envelope.binding=binding; m_state.value.id="native-runtime"; if(!m_journal.Create(m_state.value,error)) return false; }
      m_operating_present=false;
      if(m_journal.TrailerPresent())
      { uchar trailer[]; if(!m_journal.Trailer(trailer)) return AZFail(error,"operating_trailer_read","journal trailer unreadable");
        bool trailer_present=false; if(!AZOperatingTrailerDecode(trailer,m_operating,trailer_present,error) || !trailer_present) return AZFail(error,"operating_trailer_partial","journal trailer must decode as a present operating trailer"); m_operating_present=true; }
      if(!m_clock_runtime.Init(binding,m_owner.Generation(),error)) return false;
      // Publish the fresh EA challenge before any frame can be accepted:
      // the service echoes it only in frames from a pair begun after it.
      AZClockChallenge challenge; if(!m_clock_runtime.Challenge(challenge,error)) return false;
      if(!AZPublishClockChallenge(m_owner.Directory(),challenge,error)) return false;
      m_broker=broker==NULL ? GetPointer(m_native_broker) : broker;
      m_native_configured=false; m_runtime_ready=false; m_waiting_account=false;
      if(!Bootstrap(error)) { if(error.code!="broker_disconnected") return false; m_waiting_account=true; }
      m_executor=new CAZExecutor(m_broker,GetPointer(m_journal),GetPointer(m_state));
      m_bot=new CAZManagement(m_broker,GetPointer(m_journal),GetPointer(m_state),m_executor);
      m_manual=new CAZManualBE(m_broker,GetPointer(m_journal),GetPointer(m_state),m_executor);
      if(!m_local_service.Configure(m_owner.Directory(),binding,error) || !m_telemetry.Configure(root,binding,GetPointer(m_state),GetPointer(m_owner),build,reference,error) ||
         !m_observe.Configure(GetPointer(m_state),GetPointer(m_owner),build,reference,error) ||
         !m_broker_driver.Configure(GetPointer(m_state),GetPointer(m_owner),build,reference,error)) return false;
      m_services=services==NULL ? GetPointer(m_local_service) : services;
      m_panel.Configure(binding,m_owner.Directory(),visible); FolderCreate(m_owner.Directory()+"inputs",FILE_COMMON);
      ArrayResize(m_health.components,ArraySize(m_state.value.components)); for(int i=0;i<ArraySize(m_health.components);i++) m_health.components[i]=m_state.value.components[i];
      m_health.envelope.binding=binding; m_health.startup_ms=(GetMicrosecondCount()-started)/1000.0;
      m_initialized=true; AZError sample;
      if(m_broker.Snapshot(m_account,sample))
      { if(!AZBindingSame(m_account.envelope.binding,binding)) return AZFail(error,"controller_binding_changed","known native snapshot contradicts explicit binding");
         m_waiting_account=!m_account.connected; m_telemetry.SetAccount(m_account); }
      else m_waiting_account=true;
      AZState next=m_state.value; next.controller.startup_server=m_account.server_epoch;
      if(m_waiting_account) next.controller.startup_server=0;
      if(!Commit(next,error)) return false;
      // Task 14 restart: this startup commit is the current-generation
      // record appended before any republication. The checkpoint file is
      // restored (never rewritten with a new commit identity) and a
      // missing/stale receipt is republished with the ORIGINAL commit
      // identity plus the current journal sequence/generation/digest.
      if(next.migration.phase=="committed_native" &&
         (!AZMigrationWriteCheckpoint(m_owner.Directory(),next.migration,error) ||
          !AZWriteMigrationReceipt(m_owner.Directory(),next,m_build,m_journal.Digest(),error)))
      { m_health.reason=error.code; m_poisoned=true; return false; }
      if(next.controls.configuration.confirmed && !m_waiting_account && !ConfigureRuntime(error))
      {
         // A different reference/account still fails startup. An older build
         // may expose the panel for manual adoption, never a configured runtime.
         if(error.code=="configuration_build_or_binding" && ConfigurationBuildPending())
         {
            m_health.ready=false; m_health.effective_mode="Observe"; m_health.reason="configuration_build_review_required";
            Status("configuration","entry_and_management","waiting",m_health.reason,"review and confirm identity-only configuration for this new build; Live remains disabled");
            error.code=""; error.message=""; return true;
         }
         m_health.reason=error.code; m_poisoned=true; return false;
      }
      m_health.effective_mode="Observe"; m_health.reason="observe_release_pending"; error.code=""; error.message=""; return true;
   }
   bool InstallActivationEvidence(const AZActivationCapability &capability,AZError &error)
   {
      if(!MQLInfoInteger(MQL_TESTER) || StringFind(m_root,"AZ03-Test/")!=0)
         return AZFail(error,"release_producer_unavailable","Task14/15 local release validation is not implemented; effective Observe retained");
      m_activation=capability; return true;
   }
   // ROUND16 Section C: candidate-file Confirm recheck. If no
   // candidate request file exists in the owner directory, the
   // pre-existing Panel-direct path runs unchanged (that path stages
   // policy bytes through Panel Review/Confirm itself, not through
   // an operator file). If a candidate file DOES exist, it MUST
   // validate: a present-but-invalid candidate can never be silently
   // skipped, and a forged candidate (wrong request digest, expired
   // request, stale challenge, unreplayed proof) refuses before any
   // guard or commit in Apply. The candidate policy must equal the
   // Panel-staged policy byte-for-byte (policy digest equality).
   // ROUND18 Item 2 (a): the production candidate route is
   // fail-closed on absence. CORRECTION (ROUND18 Item 3, Item 2
   // finding F1): the production publication route is ChartEvent
   // -> PublishStagedClockCandidateRequest -> PublishClockCandidate
   // Request; StageClockCandidate is an available-but-unwired API
   // with zero callers, NOT a production route, and Panel.
   // PublishStagedCandidateRequest is test-only. When the Panel
   // published a candidate for this staged action via the real
   // route, the request file MUST still be the published file at
   // Confirm time: absent means deleted-after-publish and refuses
   // with operating_candidate_absent, and a different digest means
   // a substituted file and refuses with operating_candidate_digest.
   // Only the legacy path — no candidate ever published for this
   // stage — may pass with no file, because there the Panel
   // Stage/Confirm itself is the authorization, not a file.
   // ROUND18 Item 3 (g): the attempted-publish latch (F2) closes
   // the failed-publication seam. A publication that was
   // attempted and failed sets the Panel latch; a later bare
   // Confirm with no file then refuses with
   // operating_candidate_publish_failed instead of silently
   // falling back to the legacy path. The operator recovers by
   // re-Reviewing (a successful republication clears the latch)
   // or by Cancelling (explicit abandonment clears it). A present
   // file is still validated in full below, latch or not, so
   // valid evidence is never blocked by the latch.
   bool ClockCandidateCheck(const AZControlRequest &request,const string action,const AZClockLeasePolicy &policy,AZError &error)
   {
      string home=m_owner.Directory();
      string published_digest=""; bool published=m_panel.CandidatePublished(published_digest);
      if(published)
      {
         AZClockCandidateRequest published_request; string file_digest="";
         if(!AZVerifyPublishedCandidateRequest(home,published_digest,published_request,file_digest,error)) return false;
      }
      if(!FileIsExist(home+"clock-candidate-request.bin",FILE_COMMON))
      {
         if(m_panel.CandidatePublishFailed())
            return AZFail(error,"operating_candidate_publish_failed","candidate publication was attempted and failed for this stage; re-Review to republish or Cancel to abandon it before Confirm");
         return true;
      }
      AZClockCandidateRequest cand; string digest;
      if(!AZReadCandidateRequestFile(home,cand,digest,error)) return false;
      if(cand.action!=action) return AZFail(error,"operating_candidate_action","candidate action must match the Confirm action");
      string staged_digest,cand_digest;
      if(!AZOperatingPolicyDigest(policy,staged_digest,error) || !AZOperatingPolicyDigest(cand.policy,cand_digest,error) || staged_digest!=cand_digest)
         return AZFail(error,"operating_candidate_policy","candidate policy must equal the staged policy bytes");
      AZClockCandidateResult result;
      if(!AZReadCandidateResultFile(home,result,error)) return false;
      CAZFileProofStore store; if(!store.Configure(home,error)) return false;
      AZClockProcessMarker marker; if(!AZReadClockProcessMarker(home,marker,error)) return false;
      if(!m_account.quote_ready) return AZFail(error,"operating_service_runtime","fresh bound quote required for candidate Confirm");
      string lineage_id; if(!AZClockLineageId(cand.policy,lineage_id,error)) return false;
      AZClockLineage lineages[]; int n=0;
      if(m_operating_present) { n=ArraySize(m_operating.lineages); ArrayResize(lineages,n); for(int i=0;i<n;i++) lineages[i]=m_operating.lineages[i]; }
      ArrayResize(lineages,n+1);
      lineages[n].id=lineage_id; lineages[n].historical_digest=cand.policy.historical_digest; lineages[n].historical=cand.historical; lineages[n].policy=cand.policy;
      lineages[n].coverage.binding=cand.binding; lineages[n].proof_head=result.frame.proof_head; lineages[n].transition_digest="";
      CAZClockReplayCursor cursor; long utc_msc=0;
      return AZValidateClockCandidate(home,store,cursor,lineages,marker,m_clock_runtime,m_account.quote,cand,result,utc_msc,error);
   }
   bool Apply(const AZControlRequest &request,AZError &error)
   {
      AZAccountSnapshot current;
      if(CheckPointer(m_broker)==POINTER_INVALID || !m_broker.Snapshot(current,error) || !AZBindingSame(current.envelope.binding,m_state.value.envelope.binding))
         return AZFail(error,"control_snapshot_changed","current bound account snapshot required at confirmation");
      m_account=current;
      if(!m_initialized || m_poisoned || !m_owner.Held() || !request.confirmed || !AZBindingSame(request.binding,m_state.value.envelope.binding) ||
         m_account.server_epoch<request.confirmed_server || m_account.server_epoch>request.expires_server || request.expires_server!=request.confirmed_server+60)
      {
         // ROUND29 Item 2 (C7): a failed generic guard drops the
         // Controller staged half too — the Panel half is already
         // consumed by Confirm, so leaving the slot would create a
         // Confirmable half-stage.
         if(request.action=="activation") { AZStagedActivation empty_staged; m_staged_activation=empty_staged; }
         return AZFail(error,"control_unconfirmed_or_expired","current owned bound native confirmation required");
      }
      AZState next=m_state.value;
      // Operating clock: policy/recovery branches stage a checkpoint
      // below; it is adopted only after the tail journal commit
      // succeeds, so a rejected proposal leaves durable state exact.
      bool operating_commit=false; AZOperatingClockCheckpoint operating_staged;
      // ROUND29 Item 2: activation_commit is set only by the
      // activation branch below, after install; the C6 consume
      // rename runs only after the tail journal commit succeeds.
      bool activation_commit=false,operator_commit=false; string activation_commit_id="";
      // Task 14: migration flags. The generic tail below commits `next`;
      // only after that commit succeeds are checkpoint/receipt files
      // written, so a failed commit never publishes migration proof.
      bool migration_import=false,migration_commit=false;
      if(request.action=="import_migration")
      {
         if(!AZImportMigration(m_owner.Directory(),next,error)) return false;
         migration_import=true;
      }
      else if(request.action=="commit_migration")
      {
         if(!AZMigrationCommitReady(next,m_account,error)) return false;
         next.migration.phase="committed_native";
         next.migration.commit_sequence=m_journal.Sequence()+1;
         next.migration.commit_generation=m_owner.Generation();
         migration_commit=true;
      }
      else if(request.action=="Live" || request.action=="Observe")
      {
         if(request.action=="Observe") m_operator_approval.Revoke();
         if(request.action=="Live" && MQLInfoInteger(MQL_TESTER)==0 && m_operator_approval.Pending())
         {
            if(!AZMigrationLiveReady(next,m_reference,error)) { m_operator_approval.Cancel(); return false; }
            AZError clock;
            if(!m_runtime_ready || m_waiting_account || !m_account.connected || m_account.currency!="USD" || !m_account.hedge ||
               !m_clock_runtime.ObservationSourceBound() || m_production_latched || !ClockAuthorized(clock))
            { m_operator_approval.Cancel(); return AZFail(error,"operator_live_not_ready",StringLen(clock.code)>0 ? clock.code : "current bound clock/account/runtime required"); }
            if(!m_operator_approval.Confirm(m_state.value.envelope.binding,next.controls.configuration,m_build,m_reference,m_owner.Generation(),(long)GetTickCount64(),m_account.server_epoch,error)) return false;
            operator_commit=true;
            AZEvent approval_event; Event(approval_event,"operator_live_approved","operator-live-"+IntegerToString(next.journal.sequence+1),"operator-approved; release uncertified; no reviewer certificate; USD1000 price risk; clears on restart; maximum7days");
            if(!AZQueueEvent(next,approval_event,error)) { m_operator_approval.Revoke(); return false; }
         }
         next.controls.requested_mode=request.action;
      }
      else if(request.action=="Pause" || request.action=="Resume") next.controls.pause_entries=request.action=="Pause";
      else if(request.action=="clock_lease_policy")
      {
         // ROUND16 Section C: when an operator candidate file exists,
         // it must validate (request/result linkage, expiry, current
         // challenge, runtime freshness, cursor proof replay) before
         // any guard or commit below.
         if(!ClockCandidateCheck(request,"clock_lease_policy",request.lease_policy,error)) return false;
         // Same Observe/full-flat/resolved guard as clock_extension for
         // an initial or changed offset. Same-offset refresh with
         // exposure never routes through this action (runtime path).
         if(!next.strategy.configured || !next.controls.configuration.confirmed || next.controls.requested_mode!="Observe" ||
            !AZSnapshotValid(m_account,error) || ArraySize(m_account.positions)>0 || ArraySize(m_account.orders)>0 || ArraySize(next.positions)>0)
            return AZFail(error,"clock_lease_policy_guard","policy authorization requires Observe, flat account and resolved amendments");
         if(!AZManagementExecutionResolved(m_state.value,error)) return false;
         AZClockLeasePolicy policy=request.lease_policy;
         if(policy.build_hash!=m_build || policy.reference_hash!=m_reference)
            return AZFail(error,"clock_lease_policy_build","policy must identify this exact bound build/reference");
         if(!AZClockPolicyAuthorizable(policy,next.controls.configuration,m_operating,m_operating_present,true,error)) return false;
         AZOperatingClockCheckpoint staged;
         if(m_operating_present) staged=m_operating;
         else { staged.last_server=m_account.server_epoch; long utc=0; if(!MappedNow(utc,error)) return false; staged.last_utc=utc; staged.accepted_service_sequence=m_state.value.controller.service_sequence; }
         staged.policy=policy; staged.policy.confirmed=true;
         // ROUND20 Item 3 FIX: a first policy authorization MUST
         // install its lineage in the staged checkpoint. Before this
         // fix staged.lineages stayed empty, so the first Timer
         // replay after authorization ran in cursor "learn" mode
         // instead of against the retained authorized policy: lease
         // records skipped the retained-policy structural check and
         // the digest-qualified anti-aliasing check, and coverage
         // historical/generation tracking stayed empty. The lineage
         // is built from the CONFIRMED policy bytes (so its id
         // matches the retained policy the cursor checks), the
         // current configuration clock, an empty coverage and an
         // empty proof head (no operating evidence exists yet), and
         // no transition digest. On an operating home the retained
         // lineages are carried in staged=m_operating unchanged;
         // appending a second lineage there stays a design-owner
         // decision (carried-OPEN), not done here.
         if(!m_operating_present)
         {
            string lineage_id; if(!AZClockLineageId(staged.policy,lineage_id,error)) return false;
            ArrayResize(staged.lineages,1);
            staged.lineages[0].id=lineage_id; staged.lineages[0].historical_digest=staged.policy.historical_digest;
            staged.lineages[0].historical=next.controls.configuration.clock; staged.lineages[0].policy=staged.policy;
            staged.lineages[0].coverage.binding=request.binding; staged.lineages[0].proof_head.binding=request.binding; staged.lineages[0].transition_digest="";
         }
         uchar trailer[]; if(!AZOperatingTrailerEncode(staged,trailer,error)) return false;
         if(!m_journal.SetOperatingTrailer(trailer,error)) return false;
         operating_commit=true; operating_staged=staged;
      }
      else if(request.action=="clock_recovery")
      {
         // I3 recovery, EXPLICIT Confirm sequence (F-C2). The runtime
         // anchor is installed ONLY by Timer accepting an operating
         // frame (CAZClockRuntime.Accept, echoing the EA challenge the
         // service read from clock-challenge.bin). Timer then runs the
         // runtime-taking AZServiceClock against that frame; if that
         // validation rejects the frame, Timer discards the frame
         // (m_service emptied) but the anchor installed by Accept
         // PERSISTS. Confirm below therefore does NOT silently rely on
         // that side effect: it first checks, explicitly, that the
         // runtime is anchored and that its service instance, challenge
         // consumer/nonce and pair uptime match the staged lease
         // exactly, and only then calls Now against the current bound
         // quote. A file cannot confirm itself, and a pending order
         // remains a blocker. Sequence: Panel Stage/Confirm (60 s
         // window) -> Apply guards -> StageWithCheckpoint builds the
         // candidate from the trailer checkpoint -> explicit anchor
         // check -> Now rechecks freshness and the lease window ->
         // expiry recheck -> journal commit plus trailer adoption.
         AZClockRecoveryProposal proposal=request.recovery_proposal;
         if(proposal.policy.confirmed)
            return AZFail(error,"clock_recovery_self_confirm","a file cannot confirm a recovery policy");
         // ROUND16 Section C: when an operator candidate file exists
         // for this recovery, it must validate (including cursor
         // proof replay of the candidate head) before StageWithCheckpoint.
         if(!ClockCandidateCheck(request,"clock_recovery",proposal.policy,error)) return false;
         // ROUND20 Item 3 FIX (review C1): Confirm flips the LOCAL
         // proposal copy to confirmed here — after ClockCandidateCheck
         // (so the candidate-file digest check still sees the
         // unconfirmed proposal bytes, and after the self-confirm
         // refusal above, which must see them unconfirmed) and before
         // AZClockRecoveryStageWithCheckpoint (so the staged checkpoint
         // policy, the new lineage policy, the transition digests and
         // the lineage root all derive from confirmed bytes
         // consistently). proposal is already a local copy of the
         // request, so the stored/authorized policy is NOT touched and
         // the authorization flip at line 592 is unchanged. Without
         // this flip the post-commit AZPublishAuthorizedPolicy export
         // refuses with operating_policy_unconfirmed and Apply poisons.
         proposal.policy.confirmed=true;
         if(!next.strategy.configured || !next.controls.configuration.confirmed || next.controls.requested_mode!="Observe" ||
            !AZSnapshotValid(m_account,error) || ArraySize(m_account.positions)>0 || ArraySize(m_account.orders)>0 || ArraySize(next.positions)>0)
            return AZFail(error,"clock_recovery_guard","recovery requires Observe, flat account and resolved amendments");
         if(!AZManagementExecutionResolved(m_state.value,error)) return false;
         CAZFileProofStore store; if(!store.Configure(m_owner.Directory(),error)) return false;
         AZOperatingClockCheckpoint base; if(m_operating_present) base=m_operating;
         AZState candidate; AZOperatingClockCheckpoint staged;
         if(!AZClockRecoveryStageWithCheckpoint(m_state.value,base,proposal,store,m_clock_runtime,candidate,staged,error)) return false;
         if(!m_account.quote_ready)
            return AZFail(error,"operating_service_runtime","fresh bound quote required for recovery Confirm");
         // Explicit anchor precondition: the staged lease must be the
         // lease of the pair that anchored this runtime. Now would
         // refuse a mismatch anyway, but Confirm must name the
         // precondition instead of depending on Timer's anchor side
         // effect without checking it. This check is spec-consistent
         // (it restates Now's own lease-match rules) and changes no
         // accepted outcome: a lease that passes it still faces Now.
         if(!m_clock_runtime.Anchored() || m_clock_runtime.ServiceInstance()!=staged.lease.service_instance ||
            m_clock_runtime.ConsumerInstance()!=staged.lease.consumer_instance ||
            m_clock_runtime.ChallengeNonce()!=staged.lease.challenge_nonce ||
            m_clock_runtime.PairUptime()!=staged.lease.pair_uptime_msc)
            return AZFail(error,"operating_runtime_unanchored","recovery Confirm requires an anchored runtime whose service, challenge and pair match the staged lease");
         long utc_msc=0; if(!m_clock_runtime.Now(staged.lease,m_account.quote,utc_msc,error)) return false;
         if(utc_msc<staged.lease.observed_utc*1000 || utc_msc>=staged.lease.expires_utc*1000)
            return AZFail(error,"operating_lease_expired","candidate lease expired before Confirm");
         next=candidate;
         uchar trailer[]; if(!AZOperatingTrailerEncode(staged,trailer,error)) return false;
         if(!m_journal.SetOperatingTrailer(trailer,error)) return false;
         operating_commit=true; operating_staged=staged;
      }
      else if(request.action=="configuration" || request.action=="clock_extension")
      {
         // Bare clock_extension with operating history refuses: the
         // explicit Review/Confirm clock_recovery path is required.
         if(request.action=="clock_extension" && m_operating_present)
            return AZFail(error,"clock_recovery_required","operating history requires explicit clock_recovery, not clock_extension");
         AZLocalConfiguration c=request.configuration; datetime mapped=0; string digest;
         bool build_adoption=request.action=="configuration" && ConfigurationBuildPending();
         if(build_adoption)
         {
            if(!AZConfigurationBuildOnly(next.controls.configuration,c))
               return AZFail(error,"configuration_build_review_only","new-build adoption may change only build identity; all other configuration bytes must remain exact");
            if(next.controls.requested_mode!="Observe" || !AZSnapshotValid(m_account,error) ||
               ArraySize(m_account.positions)>0 || ArraySize(m_account.orders)>0 || ArraySize(next.positions)>0)
               return AZFail(error,"configuration_build_observe_flat","new-build adoption requires Observe, flat account and resolved execution");
         }
         if(!AZBindingSame(c.binding,request.binding) || StringLen(c.id)==0 || StringLen(c.version)==0 || StringLen(c.source_id)==0 ||
            c.build_hash!=m_build || c.reference_hash!=m_reference || !AZBindingSame(c.clock.envelope.binding,request.binding) ||
            (!build_adoption && !AZMapTime(m_account.server_epoch,c.clock,mapped,error)) || ArraySize(c.economics)==0 ||
            !AZBindingSame(c.anchor.envelope.binding,request.binding) || !c.anchor.complete || !c.anchor.synchronized || !c.anchor.flat_at_start ||
            !AZHistoryDigest(c.anchor,digest) || digest!=c.anchor.ledger_digest || StringLen(c.anchor.coverage_id)==0)
            return AZFail(error,"configuration_evidence","bound versioned build/clock/economics/complete ledger evidence required");
         if(!AZManagementExecutionResolved(m_state.value,error)) return false;
         bool extending=request.action=="clock_extension";
         if(extending)
         {
            if(!next.strategy.configured || !next.controls.configuration.confirmed || next.controls.requested_mode!="Observe" ||
               !AZSnapshotValid(m_account,error) || ArraySize(m_account.positions)>0 || ArraySize(m_account.orders)>0 || ArraySize(next.positions)>0)
               return AZFail(error,"clock_extension_observe_flat","clock maintenance requires confirmed Observe configuration and reconciled flat account");
            if(!AZConfigurationClockAppend(next.controls.configuration,c,error)) return false;
            next.strategy.map=c.clock;
         }
         if(!extending && next.strategy.configured && (next.strategy.map.id!=c.clock.id || next.strategy.map.map_version!=c.clock.map_version))
            return AZFail(error,"configuration_clock_change","consumed native clock lineage requires separate reviewed reconciliation");
         if(!extending && next.strategy.configured)
         {
            AZClockMap original=next.strategy.map,proposed=c.clock; CAZBinaryIO one,two; uchar a[],b[]; string x,y;
            if(!AZStateCodeAZClockMap(one,original) || !AZStateCodeAZClockMap(two,proposed) || !one.Bytes(a) || !two.Bytes(b) ||
               !AZBinaryDigest(a,x) || !AZBinaryDigest(b,y) || x!=y || c.economics[0].spec.tick_size!=next.strategy.spec.tick_size)
               return AZFail(error,"configuration_clock_change","same ID/version cannot conceal changed mapping or strategy tick evidence");
         }
         // Only native-confirmed configuration identity/version transition can
         // open a new service sequence scope. Rejected files cannot reset it.
         if(next.controls.configuration.id!=c.id || next.controls.configuration.version!=c.version)
         {
            next.controller.service_sequence=0; next.controller.service_digest="";
            next.controller.service_config_id=c.id; next.controller.service_config_version=c.version;
         }
         c.confirmed=true; next.controls.configuration=c;
         // Exact identity adoption preserves original expired clock/cost bytes;
         // runtime trading still independently requires fresh operating evidence.
         if(!PreflightConfiguration(next,error,extending || build_adoption)) return false;
      }
      else if(request.action=="baseline")
      {
         AZDailyEvidence e=request.baseline; AZBrokerHistory h; AZDailyLimit limit;
         if(!e.official || !e.verified || e.method!="the5ers_official" || e.source_id!="The5ers" || e.daily_fraction!=0.03 || e.total_floor!=90000 || e.operational_buffer!=200 ||
            !m_broker.History((datetime)next.controls.configuration.anchor.from_server,(datetime)m_account.server_epoch,h,error) || !AZDailyBaseline(h,m_account,e,limit,error))
            return AZFail(error,"official_daily_evidence_required","same bound account/server day and complete ledger must validate official evidence");
         next.controls.baseline=e;
      }
      else if(request.action=="adopt")
      {
         AZError reconciled; bool fresh_receipt=false; bool settled=Reconcile(reconciled,fresh_receipt);
         if(!fresh_receipt) { error=reconciled; return false; }
         AZError ready; if(!RefreshReadiness(ready)) { error=ready; return false; }
         if(!settled)
         {
            Status("reconciliation","entry_and_management","waiting",reconciled.code,"current native receipt retained; refresh independent readiness without discarding target errors");
            if(!FlushStatus(error) || !RefreshReadiness(ready)) { if(StringLen(ready.code)>0) error=ready; return false; }
         }
         AZManualConsent c=request.consent; AZBEPolicy configured=m_state.value.controls.configuration.be_policy;
         if(c.be_policy.id!=configured.id || c.be_policy.version!=configured.version || c.be_policy.source_id!=configured.source_id ||
            !c.be_policy.reserve_per_lot.present || !configured.reserve_per_lot.present || c.be_policy.reserve_per_lot.value!=configured.reserve_per_lot.value)
            return AZFail(error,"manual_policy_confirmation","confirm exact current versioned configured reserve; never infer from entry lots");
         c.confirmed=true; c.confirmed_server=request.confirmed_server; c.expires_server=request.expires_server;
         return m_manual.AdoptReconciled(c,m_account,error);
      }
      else if(request.action=="release") return m_manual.Release(request.consent_id,error);
      else if(request.action=="activation")
      {
         // ROUND29 Item 2 (C7 Apply branch, AFTER the generic guard
         // above). Confirm revalidates the STAGED slot against live
         // state; any failure drops BOTH staging halves (the Panel
         // half is already consumed by Confirm; the slot is cleared
         // on every refusal path below). No new Confirm entry point
         // is invented: this branch is reached via Panel Confirm.
         if(!m_staged_activation.present || m_staged_activation.slot.capability.id!=request.activation_id)
         { AZStagedActivation empty_staged; m_staged_activation=empty_staged; return AZFail(error,"control_unconfirmed_or_expired","staged activation does not match the Panel request"); }
         // RUL-L1 (re-review section 5): refuse if and ONLY if the
         // latch state CHANGED since staging. A fresh install staged
         // WHILE latched is the E7(a) clearing path: it proceeds
         // below and clears the latch on install. The restrictive
         // reading (refuse any Confirm while latched) is FORBIDDEN.
         if(m_production_latched!=m_staged_activation.latched_at_stage)
         { AZStagedActivation empty_staged; m_staged_activation=empty_staged; return AZFail(error,"control_unconfirmed_or_expired","revocation latch changed since staging"); }
         if(m_production_activation.installed)
         { AZStagedActivation empty_staged; m_staged_activation=empty_staged; return AZFail(error,"activation_already_active","revoke the active activation before installing another"); }
         string trust_text; AZActivationTrust trust;
         if(!AZActivationReadOwnerText(m_owner.Directory(),"activation-trust.txt","activation_trust_missing",trust_text,error))
         { AZStagedActivation empty_staged; m_staged_activation=empty_staged; return false; }
         if(!AZActivationParseTrust(trust_text,trust,error))
         { AZStagedActivation empty_staged; m_staged_activation=empty_staged; return false; }
         AZLocalConfiguration c=m_state.value.controls.configuration;
         AZActivationCapability staged_cap=m_staged_activation.slot.capability;
         bool revoked_cap=false,revoked_key=false;
         for(int r=0;r<ArraySize(trust.revoked_capability_ids);r++) if(trust.revoked_capability_ids[r]==staged_cap.id) revoked_cap=true;
         for(int r=0;r<ArraySize(trust.revoked_key_ids);r++) if(trust.revoked_key_ids[r]==m_staged_activation.slot.review_key_id) revoked_key=true;
         if(revoked_cap) { AZStagedActivation empty_staged; m_staged_activation=empty_staged; return AZFail(error,"activation_capability_revoked","capability id is revoked"); }
         if(revoked_key) { AZStagedActivation empty_staged; m_staged_activation=empty_staged; return AZFail(error,"activation_review_key_revoked","review key id is revoked"); }
         if(trust.verifier_source_sha256!=m_staged_activation.slot.verifier_source_sha256)
         { AZStagedActivation empty_staged; m_staged_activation=empty_staged; return AZFail(error,"activation_verifier_mismatch","trust verifier hash changed since staging"); }
         if(!AZBindingSame(staged_cap.binding,m_state.value.envelope.binding))
         { AZStagedActivation empty_staged; m_staged_activation=empty_staged; return AZFail(error,"activation_binding_mismatch","staged capability binding no longer matches live binding"); }
         if(staged_cap.config_id!=c.id || staged_cap.config_version!=c.version)
         { AZStagedActivation empty_staged; m_staged_activation=empty_staged; return AZFail(error,"activation_config_mismatch","staged capability config no longer matches live config"); }
         if(staged_cap.build_hash!=m_build)
         { AZStagedActivation empty_staged; m_staged_activation=empty_staged; return AZFail(error,"activation_build_mismatch","staged capability build no longer matches live build"); }
         if(staged_cap.reference_hash!=m_reference)
         { AZStagedActivation empty_staged; m_staged_activation=empty_staged; return AZFail(error,"activation_reference_mismatch","staged capability reference no longer matches live reference"); }
         if(staged_cap.owner_generation!=m_owner.Generation())
         { AZStagedActivation empty_staged; m_staged_activation=empty_staged; return AZFail(error,"activation_generation_mismatch","staged capability generation no longer matches live generation"); }
         if(!AZActivationIsIdValid(staged_cap.id) || !AZActivationIsIdValid(staged_cap.evidence_id))
         { AZStagedActivation empty_staged; m_staged_activation=empty_staged; return AZFail(error,"activation_capability_malformed","staged capability id form invalid"); }
         if(m_account.server_epoch>=staged_cap.expires_server)
         { AZStagedActivation empty_staged; m_staged_activation=empty_staged; return AZFail(error,"activation_capability_expired","staged capability expired before Confirm"); }
         if(!AZActivationWindowOk(staged_cap.expires_server,m_account.server_epoch))
         { AZStagedActivation empty_staged; m_staged_activation=empty_staged; return AZFail(error,"activation_validity_window","staged capability window exceeds 7 days at install"); }
         if(!m_clock_runtime.ObservationSourceBound())
         { AZStagedActivation empty_staged; m_staged_activation=empty_staged; return AZFail(error,"operating_source_unbound","production observation source must be bound before install"); }
         // Install into the C4 production slot and CLEAR the latch
         // (the E7(a) fresh-install clearing path, RUL-L1). The
         // journal event (C5) records the compared FULL verifier
         // hash plus the comparison attestation; it is queued into
         // `next` and committed by the tail below, together with
         // the generic control event. The C6 consume rename runs
         // only after that commit succeeds (see post-tail block).
         m_production_activation=m_staged_activation.slot; m_production_activation.installed=true;
         m_production_trust=trust; m_production_trust_present=true;
         m_production_latched=false; m_production_latch_reason=""; m_production_reason="";
         activation_commit=true; activation_commit_id=staged_cap.id;
         AZEvent activation_event; Event(activation_event,"activation_confirmed","activation-"+staged_cap.id,"trust_comparison_attested=true verifier="+m_staged_activation.slot.verifier_source_sha256);
         if(!AZQueueEvent(next,activation_event,error)) return false;
         AZStagedActivation empty_staged; m_staged_activation=empty_staged;
      }
      else if(request.action=="activation_revoke")
      {
         m_operator_approval.Revoke();
         // ROUND29 Item 2 (E5/C7): stageable and confirmable WITHOUT
         // any staged capability pending. Clears the C4 slot
         // immediately (same Drive), drops any staged capability
         // (both halves), journals a revoke event, and does NOT set
         // the latch — and does NOT clear a latched flag either
         // (E7: the latch is never cleared by Revoke). With no
         // activation active this is a journaled no-op success.
         string revoked_id=m_production_activation.installed ? m_production_activation.capability.id : "none";
         AZProductionActivationSlot empty_slot; m_production_activation=empty_slot;
         AZStagedActivation empty_staged; m_staged_activation=empty_staged;
         AZEvent revoke_event; Event(revoke_event,"activation_revoked","activation-"+revoked_id,"operator_revoke");
         if(!AZQueueEvent(next,revoke_event,error)) return false;
      }
      else return AZFail(error,"control_action","unsupported local action");
      AZEvent event; Event(event,"blocked","control-"+request.action+"-"+IntegerToString(next.journal.sequence+1),"native confirmed "+request.action+"; release permission remains independent");
      if(!AZQueueEvent(next,event,error) || !Commit(next,error))
      { if(operator_commit) m_operator_approval.Revoke(); return false; }
      if(operating_commit) { m_operating=operating_staged; m_operating_present=true;
         m_observe.SetOperatingLineages(m_operating.lineages,error); m_broker_driver.SetOperatingLineages(m_operating.lineages,error);
         m_observe.SetOperatingCheckpoint(m_operating); m_broker_driver.SetOperatingCheckpoint(m_operating); }
      // ROUND16 Section C (task 3): export the ALREADY committed
      // authority (policy file, then descriptor LAST) only after the
      // journal commit above succeeded. A failed export poisons,
      // exactly like a failed migration publication: the committed
      // policy stays committed, but no partial export is presented
      // as current, and RepairPolicyExportFromJournal can re-export
      // it from the journal tip without another Confirm.
      if(operating_commit && !AZPublishAuthorizedPolicy(m_owner.Directory(),operating_staged,m_journal.Sequence(),m_owner.Generation(),m_journal.Digest(),error)) { m_poisoned=true; return false; }
      // Task 14: publish migration proof only after the journal commit.
      // The checkpoint file is the exact checkpoint bytes of the committed
      // state; the receipt keeps the ORIGINAL commit identity forever.
      if(migration_import && !AZMigrationWriteCheckpoint(m_owner.Directory(),next.migration,error)) { m_poisoned=true; return false; }
      if(migration_commit && (!AZMigrationWriteCheckpoint(m_owner.Directory(),next.migration,error) ||
         !AZWriteMigrationReceipt(m_owner.Directory(),next,m_build,m_journal.Digest(),error))) { m_poisoned=true; return false; }
      // ROUND29 Item 2 (C6): consume rename AFTER the commit above
      // succeeded. Best-effort: authority is the in-memory slot, so
      // a failed rename never un-installs, but a warning event MUST
      // be journaled (a second commit; its failure poisons, exactly
      // like a failed migration publication above). The consumed
      // file is never re-read as an activation input (C1 reads only
      // the exact basename).
      if(activation_commit && !AZActivationConsumeFile(m_owner.Directory(),activation_commit_id))
      {
         AZEvent warning; Event(warning,"activation_consume_warning","activation-"+activation_commit_id,"capability consume rename failed; in-memory slot remains authority");
         AZState warn=m_state.value; if(!AZQueueEvent(warn,warning,error) || !Commit(warn,error)) { m_poisoned=true; return false; }
      }
      if((request.action=="configuration" || request.action=="clock_extension") && !ConfigureRuntime(error)) { m_poisoned=true; return false; }
      AZError ready; RefreshReadiness(ready); return true;
   }
   bool Stage(const AZControlRequest &request,AZError &error)
   {
      // Dependency injection / file proposals never create chart approval.
      m_operator_approval.Cancel();
      // ROUND29 Item 2 (C7): activation staging is ONLY via
      // ReviewProductionActivation (Panel ReviewActivation route):
      // a direct Stage would create a Panel half without a
      // Controller staged slot. A new non-revoke stage supersedes
      // any staged activation: the Controller half is dropped here
      // (the Panel half is replaced by Stage itself), so no stale
      // slot stays Confirmable.
      if(request.action=="activation") return AZFail(error,"panel_request","activation staging requires Panel ReviewActivation");
      if(request.action!="activation_revoke") { AZStagedActivation empty_staged; m_staged_activation=empty_staged; }
      return m_panel.Stage(request,m_account.server_epoch,error);
   }
   // ROUND29 Item 2 (C1/C2/C3): the ONLY production loader trigger
   // — the operator Panel ReviewActivation action, in-terminal.
   // The EA NEVER polls for appearing files and NEVER auto-loads:
   // a file sitting in the owner directory stages nothing until
   // this runs, and staging grants nothing until Panel Confirm
   // (Apply branch). Check order follows design C2: Tester mode,
   // ownership held, trust presence, trust parse, capability
   // validation (existing reader, untouched order/codes), revoked
   // capability, id form, 7-day window, bound source, already
   // active. Staging WHILE latched is allowed: it is the E7(a)
   // clearing path, decided at Confirm under RUL-L1. The Panel half
   // is staged first and the Controller slot second; if Panel
   // staging fails, no slot is written, and Confirm refuses any
   // half-stage by id mismatch (Apply branch).
   bool ReviewProductionActivation(AZError &error)
   {
      if(!AZProductionLoaderModeOk(MQLInfoInteger(MQL_TESTER)!=0,error)) return false;
      if(!m_owner.Held()) return AZFail(error,"owner_not_held","exclusive local ownership required");
      string trust_text,capability_text;
      if(!AZActivationReadOwnerText(m_owner.Directory(),"activation-trust.txt","activation_trust_missing",trust_text,error)) return false;
      AZActivationTrust trust; if(!AZActivationParseTrust(trust_text,trust,error)) return false;
      if(!AZActivationReadOwnerText(m_owner.Directory(),"activation-capability.txt","activation_capability_missing",capability_text,error)) return false;
      AZLocalConfiguration c=m_state.value.controls.configuration;
      AZActivationCapability out; AZActivationEvidence evidence;
      if(!AZActivationValidateCapability(capability_text,m_state.value.envelope.binding,c.id,c.version,m_build,m_reference,m_owner.Generation(),trust.verifier_source_sha256,trust.revoked_key_ids,m_account.server_epoch,out,evidence,error)) return false;
      for(int r=0;r<ArraySize(trust.revoked_capability_ids);r++) if(trust.revoked_capability_ids[r]==out.id)
         return AZFail(error,"activation_capability_revoked","capability id is revoked");
      if(!AZActivationIsIdValid(out.id) || !AZActivationIsIdValid(out.evidence_id))
         return AZFail(error,"activation_capability_malformed","id/evidence_id must match [A-Za-z0-9_-]+ length 1-128");
      if(!AZActivationWindowOk(out.expires_server,m_account.server_epoch))
         return AZFail(error,"activation_validity_window","capability window exceeds 7 days at install");
      if(!m_clock_runtime.ObservationSourceBound())
         return AZFail(error,"operating_source_unbound","production observation source must be bound before install");
      if(m_production_activation.installed)
         return AZFail(error,"activation_already_active","revoke the active activation before installing another");
      AZProductionActivationSlot slot; slot.capability=out; slot.verifier_source_sha256=evidence.verifier_source_sha256; slot.review_key_id=evidence.review_key_id; slot.installed=false;
      AZStagedActivation staged; staged.slot=slot; staged.trust=trust; staged.latched_at_stage=m_production_latched; staged.staged_server=m_account.server_epoch; staged.present=true;
      AZControlRequest request; request.binding=m_state.value.envelope.binding; request.action="activation"; request.activation_id=out.id;
      request.activation_preview=AZProductionActivationPreview(slot,trust,m_account.server_epoch);
      if(!m_panel.Stage(request,m_account.server_epoch,error)) return false;
      m_staged_activation=staged; return true;
   }
   // ROUND29 Item 2 (E5/C7): stage an explicit Revoke. Reachable
   // WITHOUT any staged capability pending; the preview names the
   // currently active id (or "none active"). Confirm clears the
   // slot immediately and does NOT set the latch (Apply branch).
   bool StageProductionRevoke(AZError &error)
   {
      AZControlRequest request; request.binding=m_state.value.envelope.binding; request.action="activation_revoke";
      request.activation_preview="Revoke activation id="+(m_production_activation.installed ? m_production_activation.capability.id : "none active")+"; clears the production slot immediately on Confirm; does not set the revocation latch; UNCONFIRMED until Confirm";
      return m_panel.Stage(request,m_account.server_epoch,error);
   }
   // ROUND18 Item 2 (a): THE production Panel route for clock
   // actions. Bare Stage() stages in memory only and is the legacy
   // Panel-direct path; the EA program must call this method for a
   // clock_lease_policy or clock_recovery action when it wants the
   // candidate ceremony. It stages the action in the Panel AND
   // publishes the evidence-only candidate request file (with the
   // current challenge, journal sequence/generation/digest and a
   // 60000 ms expiry) in one operator step, so the service can
   // acquire the request before either HTTP request and Confirm
   // can validate it. The staged policy stays unconfirmed; only
   // Confirm (with flat/Observe/resolved guards and full candidate
   // validation) can commit it. If publication fails, the stage is
   // still held in the Panel but the candidate flag is clear, so a
   // failed publication never masquerades as published: Confirm
   // then treats any file left behind as an ordinary present
   // candidate (validated in full) or, if no file exists and no
   // publication was attempted, as the legacy path — while a
   // failed publication sets the attempted-publish latch (Item 3
   // (g)), so absent-after-failed-publish refuses instead of
   // falling back to legacy. CORRECTION (Item 2 finding F1):
   // StageClockCandidate itself has zero callers and is NOT a
   // production route; it is an available API that would publish
   // via PublishClockCandidateRequest if ever wired. The real
   // production route is ChartEvent ->
   // PublishStagedClockCandidateRequest below.
   bool StageClockCandidate(const AZControlRequest &request,AZError &error)
   {
      if(!Stage(request,error)) return false;
      return PublishClockCandidateRequest(request,error);
   }
   // ROUND18 Item 2 (a): the production route for the ReviewFile
   // path. ReviewFile stages a clock action from a local input file
   // (Panel.Stage, in memory only); the EA program then calls this
   // to publish the candidate request for that staged action, using
   // the current configuration clock map for a lease policy. This
   // is the only way a file-reviewed clock action enters the
   // candidate ceremony: ReviewFile alone never publishes.
   bool PublishStagedClockCandidateRequest(AZError &error)
   {
      AZControlRequest staged; if(!m_panel.StagedRequest(staged,error)) return false;
      return PublishClockCandidateRequest(staged,error);
   }
   // ROUND16 Section C (task 1): publish the evidence-only candidate
   // request for a Panel-staged clock action. Stage alone is
   // in-memory; this is the file publication the service matches
   // before either HTTP request. It grants no authority: the staged
   // policy stays unconfirmed until Confirm revalidates everything.
   bool PublishClockCandidateRequest(const AZControlRequest &request,AZError &error)
   {
      if(request.action!="clock_lease_policy" && request.action!="clock_recovery")
         return AZFail(error,"panel_request","candidate publication requires a clock action");
      AZClockChallenge challenge; if(!m_clock_runtime.Challenge(challenge,error)) return false;
      AZClockCandidateRequest cand; cand.binding=request.binding;
      cand.request_id="candidate-"+IntegerToString((long)GetTickCount64())+"-"+challenge.nonce;
      cand.action=request.action; cand.challenge=challenge;
      cand.staged_journal_sequence=m_journal.Sequence(); cand.staged_owner_generation=m_owner.Generation();
      cand.expires_uptime_msc=(long)GetTickCount64()+60000; cand.staged_state_digest=m_journal.Digest();
      if(request.action=="clock_lease_policy") { cand.historical=m_state.value.controls.configuration.clock; cand.policy=request.lease_policy; }
      else { cand.historical=request.recovery_proposal.historical; cand.policy=request.recovery_proposal.policy; }
      string digest; return m_panel.PublishCandidateRequest(cand,digest,error);
   }
   bool Confirm(AZError &error) { AZControlRequest request; return m_panel.Confirm(m_account.server_epoch,request,error) && Apply(request,error); }
   bool Tick(AZError &error)
   {
      if(m_busy) return AZFail(error,"controller_busy","callback already active"); long now=(long)GetTickCount64();
      if(m_last_drive>0 && now-m_last_drive<250 && !m_trade_dirty) return true;
      m_last_drive=now; m_trade_dirty=false; m_busy=true; ulong started=GetMicrosecondCount(); bool ok=Drive(error);
      m_health.callback_ms=(GetMicrosecondCount()-started)/1000.0; m_max_callback=MathMax(m_max_callback,m_health.callback_ms); m_busy=false; return ok;
   }
   // ROUND16 Section B: one bounded operating-replay step for Timer.
   // Returns 1 = staged frame verified, coverage proven from the
   // committed checkpoint, and (when a new sequence will commit) the
   // journal trailer already staged after a commit-time freshness
   // recheck; 0 = PENDING (call Timer again; nothing installed, the
   // previous service view is kept, no journal mutation); -1 =
   // blocked (m_replay_reason holds the refusal; the caller empties
   // the service view). At most one cursor Advance runs per call,
   // i.e. at most one batch (<=256 records) is walked or folded,
   // including any uncached dependency batch: a coalesce reference
   // outside the verified group refuses instead of pulling extra
   // records beyond the budget. No ResetAndVerify loop exists here:
   // the persistent cursor verifies from genesis in scratch slices
   // after a restart, from the committed head in phase 1, and from
   // the adopted head as a suffix in phase 2. MarkAccepted for the
   // NEW head happens only after the caller's journal Commit (see
   // Timer); MarkAccepted for the COMMITTED head happens in phase 1
   // because ProvesCoverageAdvance requires an accepted state, and
   // it records cursor state only, granting no capability by itself.
   // A pre-commit freshness failure (marker changed, quote stale or
   // absent) discards the attempt WITHOUT poisoning: the frame is
   // simply not adopted. Poisoning is reserved for post-commit
   // inconsistency in Timer, where state already changed.
   int TimerOperatingReplay(const AZServiceSnapshot &staged,AZError &error)
   {
      m_replay_needs_commit=false;
      AZError op_error; AZClockProcessMarker marker;
      if(!m_operating_present) { m_replay_reason="operating_checkpoint_absent"; return -1; }
      if(!AZReadClockProcessMarker(m_owner.Directory(),marker,op_error)) { m_replay_reason=op_error.code; return -1; }
      if(m_replay_phase!=0 && (!AZBindingSame(marker.binding,m_replay_marker.binding) || marker.service_instance!=m_replay_marker.service_instance || marker.started_uptime_msc!=m_replay_marker.started_uptime_msc))
      { m_replay_reason="operating_runtime_marker"; m_replay_phase=0; m_replay_cursor.Reset(); return -1; }
      // Refresh the runtime from the latest scoped frame on every slice.
      // Proof work below is pinned independently and grants no authority.
      if(!m_clock_runtime.Accept(staged,marker,op_error)) { m_replay_reason=op_error.code; return -1; }
      if(!m_account.quote_ready) { m_replay_reason="operating_service_runtime"; return -1; }
      long pre_utc=0;
      if(!m_clock_runtime.Now(staged.lease,m_account.quote,pre_utc,op_error)) { m_replay_reason=op_error.code; return -1; }
      if(m_replay_phase==0)
      {
         m_replay_staged=staged; m_replay_marker=marker;
         AZClockProofHead accepted_head;
         bool accepted_known=m_replay_cursor.AcceptedHead(accepted_head) && accepted_head.last_sequence==m_operating.proof_head.last_sequence && accepted_head.manifest_digest==m_operating.proof_head.manifest_digest;
         m_replay_phase=(m_operating.proof_head.last_sequence==0 || accepted_known) ? 2 : 1;
      }
      CAZFileProofStore proof_store;
      if(!proof_store.Configure(m_owner.Directory(),op_error)) { m_replay_reason=op_error.code; m_replay_phase=0; m_replay_cursor.Reset(); return -1; }
      AZClockProofHead step_head; if(m_replay_phase==1) step_head=m_operating.proof_head; else step_head=m_replay_staged.proof_head;
      // ROUND20 Item 2 FIX (I1 diagnostic, bounded and nonsecret):
      // capture the replay phase BEFORE Advance, because the ERROR
      // branch below resets it. The print there logs ONLY the phase,
      // the error code and the staged/committed sequences (never
      // payloads, digests, bindings, paths or keys). Combined with
      // the Advance stage lines, the Windows re-run can tell
      // whether a Timer operating_head_digest came from the
      // committed-head replay (phase 1) or the staged-head replay
      // (phase 2), and whether Advance printed a manifest or a
      // chain-end stage at all; a Timer line with neither Advance
      // line points outside Advance (load/phase-0/proof stages).
      // No gate, error code or return value is changed.
      int replay_phase_before=m_replay_phase;
      int replay_status=m_replay_cursor.Advance(step_head,proof_store,m_operating.lineages,op_error);
      if(replay_status==AZ_CLOCK_REPLAY_PENDING) return 0;
      if(replay_status==AZ_CLOCK_REPLAY_ERROR)
      {
         PrintFormat("AZ03 replay diagnostic stage=timer_advance_error phase=%d code=%s staged_seq=%I64d committed_seq=%I64d",replay_phase_before,op_error.code,staged.sequence,m_operating.proof_head.last_sequence);
         m_replay_reason=StringLen(op_error.code)>0 ? op_error.code : "operating_replay_error";
         m_replay_phase=0; m_replay_cursor.Reset(); return -1;
      }
      if(m_replay_phase==1)
      {
         if(!m_replay_cursor.MarkAccepted(m_operating.proof_head,m_operating.coverage,op_error))
         {
            m_replay_reason=StringLen(op_error.code)>0 ? op_error.code : "operating_accepted_state_mismatch";
            m_replay_phase=0; m_replay_cursor.Reset(); return -1;
         }
         m_replay_staged=staged; m_replay_phase=2; return 0;
      }
      AZClockCoverage verified; bool verified_ok=m_replay_cursor.VerifiedCoverage(verified,op_error);
      bool coverage_match=verified_ok && AZClockCoverageEqual(verified,m_replay_staged.coverage);
      bool proves_ok=false;
      if(coverage_match)
      {
         if(m_operating.proof_head.last_sequence==0) proves_ok=true;
         else proves_ok=m_replay_cursor.ProvesCoverageAdvance(m_operating.proof_head,m_operating.coverage,m_replay_staged.proof_head,op_error);
      }
      if(!coverage_match || !proves_ok)
      {
         m_replay_reason=StringLen(op_error.code)>0 ? op_error.code : "operating_coverage_advance_unproven";
         m_replay_phase=0; m_replay_cursor.Reset(); return -1;
      }
      // Keep the verified prefix as evidence if publication advanced during
      // replay. Catch up to the latest exact frame before any journal stage.
      string target_digest="",latest_digest="";
      if(!AZServiceDigestV2(m_replay_staged,target_digest) || !AZServiceDigestV2(staged,latest_digest))
      { m_replay_reason="service_publish_encode"; m_replay_phase=0; m_replay_cursor.Reset(); return -1; }
      if(target_digest!=latest_digest)
      {
         if(staged.sequence<=m_replay_staged.sequence)
         { m_replay_reason="service_binding_sequence_or_time"; m_replay_phase=0; m_replay_cursor.Reset(); return -1; }
         m_replay_staged=staged; return 0;
      }
      m_replay_verified=verified;
      AZOperatingClockCheckpoint adopted=m_operating;
      adopted.coverage=verified; adopted.proof_head=m_replay_staged.proof_head; adopted.lease=m_replay_staged.lease; adopted.accepted_service_sequence=m_replay_staged.sequence;
      if(ArraySize(verified.rows)>0) { adopted.last_server=verified.rows[ArraySize(verified.rows)-1].server_until; adopted.last_utc=verified.rows[ArraySize(verified.rows)-1].utc_until; }
      m_replay_adopted=adopted;
      m_replay_phase=0;
      // ROUND16 Section C (Section B M2 decision, implemented):
      // the completion freshness recheck runs for EVERY frame that
      // reaches this point — advancing AND repeat. A repeat frame
      // carries no new authority, but Timer still exposes it as the
      // ready service view, so a marker swap or stale quote during
      // its replay must discard it exactly like an advancing frame.
      // Only the trailer staging differs: advancing frames stage
      // the adopted checkpoint for the caller's journal commit
      // (m_replay_needs_commit=true); repeat frames stage nothing
      // and commit nothing. The Python mirror was aligned to the
      // same rule (repeat = ready with unchanged state, no commit;
      // same-sequence changed lease/head blocks).
      // Commit-time freshness recheck, BEFORE any journal mutation
      // (or, for repeats, before any service exposure): the marker
      // must be byte-identical (binding, instance, start uptime) to
      // the marker read when this attempt started, and Now must
      // still pass on the current bound quote. A service restart or
      // a stale quote during a long replay therefore discards the
      // attempt instead of committing or exposing a stale frame; the
      // next attempt re-verifies from the retained cursor state.
      AZClockProcessMarker marker_now; AZError re_error; long re_utc=0;
      if(!AZReadClockProcessMarker(m_owner.Directory(),marker_now,re_error) || !AZBindingSame(marker_now.binding,m_replay_marker.binding) ||
         marker_now.service_instance!=m_replay_marker.service_instance || marker_now.started_uptime_msc!=m_replay_marker.started_uptime_msc)
      { m_replay_reason="operating_runtime_marker"; m_replay_cursor.Reset(); return -1; }
      if(!m_account.quote_ready || !m_clock_runtime.Now(m_replay_staged.lease,m_account.quote,re_utc,re_error))
      { m_replay_reason=StringLen(re_error.code)>0 ? re_error.code : "operating_service_runtime"; m_replay_cursor.Reset(); return -1; }
      if(m_replay_staged.sequence>m_state.value.controller.service_sequence)
      {
         uchar trailer[];
         if(!AZOperatingTrailerEncode(adopted,trailer,op_error) || !m_journal.SetOperatingTrailer(trailer,op_error))
         { m_replay_reason=op_error.code; m_replay_cursor.Reset(); return -1; }
         m_replay_needs_commit=true;
      }
      return 1;
   }
   bool Timer(AZError &error)
   {
      if(!m_initialized || m_busy) return AZFail(error,"controller_unavailable","initialized serialized callback required");
      long now=(long)GetTickCount64();
      // ROUND16 Section B: the service refresh runs on its 1000 ms
      // throttle, but a pending bounded replay ALSO steps on every
      // Timer call (without refreshing m_last_service, so the refresh
      // cadence is unchanged). Pending proof work retains its target while
      // each slice validates the newest scoped frame and current quote.
      bool service_due=(now-m_last_service>=1000);
      if(service_due || m_replay_phase!=0)
      {
         AZServiceSnapshot staged; AZError service; bool have_staged=false; bool fresh=false;
         if(service_due)
         {
            m_last_service=now;
            if(m_services.LoadOperating(staged,service)) { have_staged=true; fresh=true; }
            else Status("service","calendar","waiting",service.code,"start independent native service; Tick never loads it");
         }
         else { staged=m_replay_latest; have_staged=true; }
         if(have_staged)
         {
            AZControllerCheckpoint accepted=m_state.value.controller; AZLocalConfiguration config=m_state.value.controls.configuration;
            string digest; bool encoded=AZServiceDigestAny(staged,digest);
            bool scope=config.confirmed && accepted.service_config_id==config.id && accepted.service_config_version==config.version;
            bool reused=staged.sequence==accepted.service_sequence && digest!=accepted.service_digest;
            bool scope_failed=fresh && (!scope || !encoded || !AZBindingSame(staged.binding,m_state.value.envelope.binding) || StringLen(staged.id)==0 || staged.sequence<=0 || staged.sequence<accepted.service_sequence || reused || staged.produced_server<=0 || staged.produced_server>m_account.server_epoch || staged.expires_server<=staged.produced_server);
            if(scope_failed)
            {
               // A fresh frame that fails scope abandons any pending
               // attempt for an older frame; the retained cursor is
               // kept (its partial progress resumes if the same head
               // is staged again, and it is Reset on ERROR only).
               m_replay_phase=0;
               AZServiceSnapshot empty; m_service=empty; Status("service","calendar","blocked","service_binding_sequence_or_time","repair bound committed service evidence");
            }
            else
            {
               // ROUND14 Task 4 adoption, ROUND16 Section B bounded
               // form: operating frames additionally require the
               // bound process marker, a runtime Accept echoing the
               // current challenge, a completely verified cursor
               // replay of the frame exact retained head (in <=256
               // record slices across Timer calls, via
               // TimerOperatingReplay), and ProvesCoverageAdvance
               // against the committed accepted state -- all BEFORE
               // any journal/feed mutation. The adopted checkpoint
               // (byte-for-byte equal to target C) is staged as the
               // journal trailer and committed ONCE with the
               // service-sequence transaction; only then is
               // MarkAccepted called for the new head and the
               // service/effective view exposed. A failed or pending
               // proof or commit cannot advance the accepted cursor,
               // feed, regions or attempts; the verified suffix cache
               // stays evidence-only. Any failure blocks adoption;
               // the previous service snapshot is discarded, never
               // reused. PENDING is not a failure: the previous
               // service view is kept and the service component
               // reports waiting, not blocked.
               if(AZServiceHasOperating(staged))
               {
                  m_replay_latest=staged;
                  AZError replay_error;
                  int replay_result=TimerOperatingReplay(staged,replay_error);
                  if(replay_result<0) { AZServiceSnapshot empty; m_service=empty; Status("service","calendar","blocked",m_replay_reason,"repair bound committed service evidence"); }
                  else if(replay_result==0) { Status("service","calendar","waiting","operating_replay_pending","bounded replay continues on a later Timer call; no capability installed"); }
                  else
                  {
                     if(m_replay_needs_commit)
                     { AZState next=m_state.value; next.controller.service_sequence=staged.sequence; next.controller.service_digest=digest; if(!Commit(next,error)) return false; }
                     if(m_replay_needs_commit)
                     {
                        m_operating=m_replay_adopted; m_operating_present=true;
                        // MarkAccepted ONLY after the journal commit
                        // above. The persistent cursor already
                        // verified this head in phase 2, so no
                        // post-commit full re-replay runs here.
                        AZError post_error;
                        if(!m_replay_cursor.MarkAccepted(staged.proof_head,m_replay_verified,post_error)) { m_poisoned=true; return false; }
                        long post_utc=0;
                        if(!AZClockCoverageEqual(m_operating.coverage,staged.coverage) || m_operating.proof_head.last_digest!=staged.proof_head.last_digest ||
                           m_operating.proof_head.last_sequence!=staged.proof_head.last_sequence || m_operating.lease.id!=staged.lease.id ||
                           !m_account.quote_ready || !m_clock_runtime.Now(staged.lease,m_account.quote,post_utc,post_error)) { m_poisoned=true; return false; }
                        // Marker-after: the bound process marker must
                        // be byte-identical (binding, instance,
                        // start uptime) to the marker read when this
                        // attempt started (and rechecked before the
                        // commit). A race that replaces the service
                        // process mid-adoption poisons instead of
                        // exposing the frame.
                        AZClockProcessMarker marker_after; AZError marker_error;
                        if(!AZReadClockProcessMarker(m_owner.Directory(),marker_after,marker_error) || !AZBindingSame(marker_after.binding,m_replay_marker.binding) ||
                           marker_after.service_instance!=m_replay_marker.service_instance || marker_after.started_uptime_msc!=m_replay_marker.started_uptime_msc) { m_poisoned=true; return false; }
                     }
                     else
                     {
                        // ROUND16 Section C (Section B M2): repeat
                        // frames commit nothing and need no
                        // MarkAccepted (already accepted), but they
                        // ARE exposed as the ready service view, so
                        // the marker-after check applies to them too:
                        // a swap after the completion recheck poisons
                        // instead of exposing a stale ready frame.
                        // The mid-Timer race itself (a swap between
                        // this final read and the assignment below)
                        // remains code-reviewed only: one assignment
                        // wide, no deterministic harness trigger.
                        AZClockProcessMarker marker_after; AZError marker_error;
                        if(!AZReadClockProcessMarker(m_owner.Directory(),marker_after,marker_error) || !AZBindingSame(marker_after.binding,m_replay_marker.binding) ||
                           marker_after.service_instance!=m_replay_marker.service_instance || marker_after.started_uptime_msc!=m_replay_marker.started_uptime_msc) { m_poisoned=true; return false; }
                     }
                     m_service=staged; Status("service","calendar","ready",staged.id,"independent service refresh");
                  }
               }
               else
               {
                  if(m_replay_phase!=0) m_replay_phase=0;
                  // ROUND20 Item 3 FIX: a scope-passing non-operating
                  // frame MUST durably advance the accepted service
                  // floor (sequence + digest), exactly as the
                  // operating path commits on adoption. Before this
                  // fix the frame was only exposed in memory
                  // (m_service), so state.service_sequence/digest
                  // stayed at the configuration-reset value forever:
                  // every later floor check (corrupt/different-body/
                  // future/lower/newer/restart/extension) read the
                  // wrong floor. Scope acceptance is not clock
                  // capability: AZServiceClock in Drive/
                  // RefreshReadiness still decides readiness
                  // separately, so capability-rejected frames (absent,
                  // stale, map-changed, expired) advance the floor
                  // but grant no clock. A repeat frame (same sequence
                  // and digest) commits nothing, so no spurious
                  // journal record is appended; a same-sequence
                  // different body never reaches here (reused scope
                  // failure above). A lower sequence never reaches
                  // here either (sequence floor scope failure).
                  if(staged.sequence>accepted.service_sequence)
                  { AZState next=m_state.value; next.controller.service_sequence=staged.sequence; next.controller.service_digest=digest; if(!Commit(next,error)) return false; }
                  m_service=staged; Status("service","calendar","ready",staged.id,"independent service refresh");
               }
            }
         }
      }
      bool ok=Tick(error); AZError heartbeat; if(!m_owner.Heartbeat(heartbeat)) { error=heartbeat; return false; }
      AZError observation; bool collecting=false;
      if(m_waiting_account || m_poisoned) { m_observe.Suspend(); observation.code="observe_account_unavailable"; }
      else collecting=m_observe.Pump(m_service,m_account,observation);
      Status("observe_collection","release_evidence",collecting ? "ready" : "waiting",collecting ? "native_bound_chain" : observation.code,"retain original evidence; restore confirmed clock/config/migration; never backfill coverage");
      // Broker sessions run only after Observe in the same Timer tick, so
      // the driver's Observe-archive gate (BrokerSessionsDriver.mqh)
      // sees the archive Observe just verified. A driver failure never
      // poisons the Controller: it is a waiting evidence component, and
      // its Pump samples distinct actual bound quotes from the snapshot.
      // Timer/server-clock progress alone never creates symbol activity.
      // Explicit NoteTick is not wired in Controller.Tick.
      // ROUND6 Stage 3 F4 (one-directional coupling, stated
      // explicitly): the driver Pump below runs even when the Observe
      // Pump in the same tick returned false (only waiting/poisoned
      // suppresses it); the driver gate checks only the Observe
      // archive pair and, at finalize, the trailing kind, not
      // Observe writer health. Driver records written while Observe
      // is failing are therefore NOT evidence on their own: the
      // broker_sessions adapter still verifies the chain and fails
      // any day whose trade session an Observe gap overlaps.
      AZError broker_driver_error; bool broker_collecting=false;
      if(m_waiting_account || m_poisoned) { m_broker_driver.Suspend(); broker_driver_error.code="broker_driver_account_unavailable"; }
      else broker_collecting=m_broker_driver.Pump(m_service,m_account,broker_driver_error);
      Status("broker_sessions","release_evidence",broker_collecting ? "ready" : "waiting",broker_collecting ? "native_bound_broker_sessions" : broker_driver_error.code,"retain original evidence; restore confirmed clock/config/migration; never backfill broker days");
      long through=m_state.value.published_sequence; AZError publication; bool published=m_telemetry.Pump(through,publication);
      if(through>m_state.value.published_sequence)
      {
         AZState next=m_state.value; int removed=(int)(through-next.published_sequence),remaining=ArraySize(next.pending_events)-removed;
         for(int i=0;i<remaining;i++) next.pending_events[i]=next.pending_events[i+removed]; ArrayResize(next.pending_events,remaining); next.published_sequence=through;
         if(!Commit(next,error)) return false;
      }
      Status("telemetry","monitoring",published ? "ready" : "waiting",published ? "local_committed_prefix" : publication.code,"retry local publication from durable pending prefix; trade proof remains in journal");
      // Publish observed activation state without evaluating clock authority
      // again. Monitoring must not mutate runtime freshness or grant Live.
      bool tester=MQLInfoInteger(MQL_TESTER)!=0;
      AZControlRequest pending_activation; AZError preview_error;
      bool staged=!tester && m_staged_activation.present && m_panel.StagedRequest(pending_activation,preview_error) &&
         pending_activation.action=="activation" && pending_activation.activation_id==m_staged_activation.slot.capability.id;
      staged=staged || (!tester && m_operator_approval.Pending() && m_panel.StagedRequest(pending_activation,preview_error) && pending_activation.action=="Live");
      bool installed=tester ? m_activation.verified : (m_production_activation.installed || m_operator_approval.Active());
      long expires=installed ? (tester ? m_activation.expires_server : (m_operator_approval.Active() ? m_operator_approval.ExpiresServer() : m_production_activation.capability.expires_server)) : 0;
      string activation_reason=staged ? "activation_not_confirmed" : (!tester && m_operator_approval.Active() ? "operator-approved; release uncertified; clears on restart" : (!tester && StringLen(m_production_reason)>0 ? m_production_reason : ""));
      if(!installed && !staged && StringLen(activation_reason)==0) activation_reason="observe_release_pending";
      m_telemetry.SetActivationEvidence(installed,!tester && m_production_latched,staged,expires,activation_reason);
      if(!FlushStatus(error) || !m_telemetry.Publish(m_state.value,m_health,error)) return false;
      m_panel.Render(m_state.value,m_health); return ok;
   }
   void TradeChanged() { m_trade_dirty=true; }
   bool ChartEvent(const int id,const string object,AZError &error)
   {
      AZControlRequest request; bool confirmed=false;
      if(id==CHARTEVENT_OBJECT_CLICK && object!="AZ03.Confirm") m_operator_approval.Cancel();
      if(!m_panel.ChartEvent(id,object,m_account.server_epoch,request,confirmed,error)) { m_operator_approval.Cancel(); return false; }
      if(confirmed) return Apply(request,error);
      if(id==CHARTEVENT_OBJECT_CLICK && object=="AZ03.Live" && MQLInfoInteger(MQL_TESTER)==0)
      {
         if(!m_operator_approval.Stage(m_state.value.envelope.binding,m_state.value.controls.configuration,m_build,m_reference,m_owner.Generation(),(long)GetTickCount64(),error)) { m_panel.Cancel(); return false; }
         AZControlRequest staged;
         if(!m_panel.StagedRequest(staged,error)) { m_operator_approval.Cancel(); return false; }
         staged.activation_preview="Request Live: operator-approved, NOT release certified; USD1000 price risk, costs additional; TP2.25R; all trading guards retained; expires on restart or7days. Confirm within60seconds.";
         if(!m_panel.Stage(staged,m_account.server_epoch,error)) { m_operator_approval.Cancel(); return false; }
         AZStagedActivation empty_staged; m_staged_activation=empty_staged; return true;
      }
      // ROUND29 Item 2 (N-2): the distinct activation routes. The
      // Panel stages nothing for these itself — ReviewActivation
      // runs the C1 loader (owner-directory exact basename only,
      // never ReviewFile's inputs/ wrapper path) and RevokeActivation
      // stages the revoke request; Cancel drops the Controller
      // staged half as well as the Panel half.
      if(request.activation_review) return ReviewProductionActivation(error);
      if(request.activation_revoke_review) return StageProductionRevoke(error);
      if(object=="AZ03.Cancel") { AZStagedActivation empty_staged; m_staged_activation=empty_staged; return true; }
      // ROUND18 Item 2 (a): the EA-program end of the production
      // candidate route. Clock actions reach the Panel only through
      // ReviewFile (the Review button with a local input filename);
      // there is no clock button. A successful Review that staged
      // a clock action therefore publishes its candidate request
      // HERE, immediately, so the service can acquire it before
      // either HTTP request and before Confirm. Non-clock reviews
      // publish nothing, and a failed Review publishes nothing
      // (the early return above). If publication fails, the stage
      // is kept in the Panel but the failure is reported to the EA
      // program: the operator retries Review, and Confirm can never
      // mistake the failed publication for a published candidate
      // (the Panel flag is clear on failure).
      if(object=="AZ03.Review")
      {
         AZControlRequest staged; AZError staged_error;
         if(m_panel.StagedRequest(staged,staged_error) &&
            (staged.action=="clock_lease_policy" || staged.action=="clock_recovery") &&
            !PublishStagedClockCandidateRequest(error)) return false;
      }
      return true;
   }
   void State(AZState &state) { state=m_state.value; }
   void Health(AZHealth &health) { health=m_health; }
   bool Readiness(AZReadiness &ready,AZError &error) { bool ok=RefreshReadiness(error); ready=m_ready; return ok; }
   long Processed() { return m_processed; }
   double MaxCallbackMs() { return m_max_callback; }
   string Directory() { return m_owner.Directory(); }
   long OwnerGeneration() { return m_owner.Generation(); }
   void Shutdown()
   {
      m_operator_approval.Revoke();
      // No stop timestamp from cached state or machine time. If the fresh
      // bound broker/clock evidence is absent, leave an unclosed session for
      // restart-gap handling. A stop never manufactures the missing interval.
      if(m_initialized && m_owner.Held() && !m_poisoned && CheckPointer(m_broker)!=POINTER_INVALID)
      {
         AZAccountSnapshot current; AZError observation;
         if(m_broker.Snapshot(current,observation))
         {
            m_observe.Stop(m_service,current,observation);
            // Best effort only, in this exact order (ROUND6 Stage 3
            // F1 correction; Shutdown order is NOT reordered here,
            // because reordering is a behaviour change needing
            // Windows evidence): Observe Stop() is called FIRST, and
            // its Pump converts a trailing gap into gap + heartbeat
            // + stop, so the driver's FinalizeActive trailing-kind
            // check then sees "stop", not "gap", and CAN finalize
            // the day. A stale clock still leaves the day unclosed
            // (the driver gate fails), but an Observe gap at shutdown
            // does NOT reliably leave it unclosed. That is still
            // fail-closed at the adapter: the gap record stays in
            // the Observe chain, and the broker_sessions adapter
            // fails any day whose trade session the gap overlaps, so
            // a shutdown-finalized day overlapping a gap cannot
            // count as a verified trading day. A restart will not
            // backfill any day left unclosed.
            AZError broker_driver_shutdown; m_broker_driver.Finalize(m_service,current,broker_driver_shutdown);
         }
      }
      // ROUND29 Item 2 (J3): process-lifetime production state is
      // explicitly cleared at shutdown; a restart always returns
      // the EA to Observe until a fresh P3 + C1-C3 install.
      { AZProductionActivationSlot empty_slot; m_production_activation=empty_slot; }
      { AZStagedActivation empty_staged; m_staged_activation=empty_staged; }
      m_production_latched=false; m_production_latch_reason=""; m_production_reason=""; m_production_trust_present=false;
      m_panel.Shutdown();
      if(CheckPointer(m_manual)==POINTER_DYNAMIC) delete m_manual; m_manual=NULL;
      if(CheckPointer(m_bot)==POINTER_DYNAMIC) delete m_bot; m_bot=NULL;
      if(CheckPointer(m_executor)==POINTER_DYNAMIC) delete m_executor; m_executor=NULL;
      m_journal.Close(); AZError ignored; if(m_owner.Held() && !m_poisoned) m_owner.Release(ignored); m_initialized=false;
   }
};
#endif
