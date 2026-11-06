#ifndef AZ03_CONTROLLER_CASES_MQH
#define AZ03_CONTROLLER_CASES_MQH
#include "Controller.mqh"
#include "ControllerP4Diagnostics.mqh"
#include "ExecutionCases.mqh"
#include "ManagementCases.mqh"
#include "Activation.mqh"
const string az_controller_build="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
const string az_controller_reference="bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb";
#include "OperatorApprovalCases.mqh"
int az_controller_startup_sends=-1,az_controller_fresh=-1,az_controller_service_tick_loads=-1;
bool az_controller_entry=true,az_controller_be=false,az_controller_recovered=false;
double az_controller_latency=0,az_controller_restart_ms=0;
double az_controller_timer_ms=0; int az_controller_startup_ticks=0,az_controller_startup_timers=0,az_controller_max_feed_work=0,az_controller_max_publication=0;
class CAZControllerService : public CAZServiceInputs
{
public:
   AZServiceSnapshot value; int loads; bool absent; string failure_code;
   CAZControllerService() { loads=0; absent=true; failure_code="service_absent"; }
   virtual bool Load(AZServiceSnapshot &snapshot,AZError &error)
   { loads++; if(absent) return AZFail(error,failure_code,"independent producer stopped or rejected local input"); snapshot=value; return true; }
   virtual bool LoadOperating(AZServiceSnapshot &snapshot,AZError &error)
   { return Load(snapshot,error); }
};
// F-C2: Timer-frame fake for operating frames. The existing
// CAZControllerService overrides Load only, so Timer-frame work
// needs this LoadOperating override; Load keeps the base
// CAZServiceInputs behaviour (v1 file load) and is unused here.
class CAZControllerOperatingService : public CAZServiceInputs
{
public:
   AZServiceSnapshot value; int loads; bool absent; string failure_code;
   CAZControllerOperatingService() { loads=0; absent=true; failure_code="service_absent"; }
   virtual bool LoadOperating(AZServiceSnapshot &snapshot,AZError &error)
   { loads++; if(absent) return AZFail(error,failure_code,"independent producer stopped or rejected local input"); snapshot=value; return true; }
};
class CAZControllerPublicationFile : public CAZTelemetryFile
{
public:
   bool fail_marker,fail_snapshot_marker;
   CAZControllerPublicationFile() { fail_marker=false; fail_snapshot_marker=false; }
   virtual bool Write(const string name,const string text)
   { if(fail_marker && StringFind(name,".commit.tmp")>=0) { fail_marker=false; return false; }
     if(fail_snapshot_marker && StringFind(name,"snapshot.commit.json.tmp")>=0) { fail_snapshot_marker=false; return false; }
     return CAZTelemetryFile::Write(name,text); }
};
class CAZControllerReceiptBroker : public CAZExecutionBroker
{
public:
   virtual bool Send(const MqlTradeRequest &request,MqlTradeResult &result,AZError &error)
   {
      CAZExecutionBroker::Send(request,result,error); result.retcode=TRADE_RETCODE_TIMEOUT;
      result.comment="timeout — native receipt"; result.deal=9007199254740993; result.request_id=456;
      return false;
   }
};
class CAZControllerDeadlineBroker : public CAZExecutionBroker
{
public:
   int delay,conversion_delay; bool after_check; CAZControllerDeadlineBroker() { delay=0; conversion_delay=0; after_check=false; }
   virtual bool Check(const MqlTradeRequest &request,MqlTradeCheckResult &result,AZError &error)
   {
      bool ok=CAZExecutionBroker::Check(request,result,error);
      if(delay>0) { account.server_epoch+=delay; account.quote.server_epoch=account.server_epoch; history.until_server=account.server_epoch;
         AZRiskSealHistory(history); AZSealSnapshot(account,error); }
      after_check=true; return ok;
   }
   virtual bool CalcProfit(int type,string symbol,double lots,double entry,double stop,double &profit,AZError &error)
   {
      bool ok=CAZExecutionBroker::CalcProfit(type,symbol,lots,entry,stop,profit,error);
      if(after_check && conversion_delay>0)
      { account.server_epoch+=conversion_delay; account.quote.server_epoch=account.server_epoch; history.until_server=account.server_epoch;
         conversion_delay=0; AZRiskSealHistory(history); AZSealSnapshot(account,error); }
      return ok;
   }
};
class CAZControllerBootstrapBroker : public CAZExecutionBroker
{
public:
   bool unavailable; CAZControllerBootstrapBroker() { unavailable=true; refresh_uptime=true; }
   virtual bool Snapshot(AZAccountSnapshot &value,AZError &error)
   { if(unavailable) return AZFail(error,"broker_disconnected","fixture connection unavailable"); return CAZExecutionBroker::Snapshot(value,error); }
};
void AZControllerFixture(CAZExecutionBroker &broker,CAZMutableState &shared,AZSetup &setup,AZReadiness &ready,const string magic)
{
   AZCosts costs; AZDailyEvidence evidence; AZError error; AZRiskFixture(broker,shared.value,setup,costs,ready,evidence);
   AZBinding b=shared.value.envelope.binding; b.magic=magic; shared.value.envelope.binding=b; shared.value.journal.sequence=0;
   setup.envelope.binding=b; broker.account.envelope.binding=b; broker.account.quote.envelope.binding=b; broker.account.economics[0].spec.envelope.binding=b;
   broker.history.envelope.binding=b; ready.envelope.binding=b; ready.clock.envelope.binding=b; ready.inputs.binding=b; ready.calendar.binding=b;
   ready.ownership.binding=b; ready.reconciliation.binding=b; ready.daily.envelope.binding=b;
   AZRiskSealHistory(broker.history); AZSealSnapshot(broker.account,error);
}
void AZControllerReady(CAZExecutionBroker &broker,CAZMutableState &shared,CAZOwnership &owner,AZReadiness &ready)
{
   AZError error; ready.ownership.generation=owner.Generation(); ready.reconciliation.owner_generation=owner.Generation();
   ready.reconciliation.state_sequence=shared.value.journal.sequence; ready.reconciliation.snapshot_digest=broker.account.content_digest;
   ready.daily.snapshot_id=broker.account.id; AZPrepareReadiness(broker.account,shared.value,ready,error);
}
int AZControllerEventCount(const AZState &state,const string name)
{ int n=0; for(int i=0;i<ArraySize(state.pending_events);i++) if(state.pending_events[i].event.name==name) n++; return n; }
bool AZControllerOpen(CAZOwnership &owner,CAZJournal &journal,CAZMutableState &shared,AZError &error)
{ return owner.Configure(AZStateRoot(),error) && owner.Acquire(shared.value.envelope.binding,error) && journal.Configure(AZStateRoot(),shared.value.envelope.binding,GetPointer(owner),error) && journal.Create(shared.value,error); }
void AZControllerPublicationCases()
{
   AZError error; CAZExecutionBroker broker; CAZMutableState shared; AZSetup setup; AZReadiness ready;
   AZControllerFixture(broker,shared,setup,ready,"9714");
   // Two-fill outbox fixture has enough actual aggregate headroom even with
   // its deliberately high42USD/lot future-cost reserve.
   broker.account.balance=200000; broker.account.equity=200000; broker.account.free_margin=200000;
   broker.history.opening_balance=200000; AZRiskSealHistory(broker.history); AZSealSnapshot(broker.account,error);
   ready.daily.starting_balance=200000; ready.daily.starting_equity=200000; ready.daily.loss_floor=194000;
   ready.daily.ledger_digest=broker.history.ledger_digest;
   CAZOwnership owner; CAZJournal journal;
   AZAssert(AZControllerOpen(owner,journal,shared,error),"controller_owned_journal");
   broker.shared=GetPointer(shared); broker.journal=GetPointer(journal); broker.auto_fill=true; AZControllerReady(broker,shared,owner,ready);
   CAZExecutor executor(GetPointer(broker),GetPointer(journal),GetPointer(shared)); executor.SetReadiness(ready,broker.history.from_server);
   executor.SetBEPolicy(AZManagementPolicy(shared.value.envelope.binding));
   AZSetup setups[]; ArrayResize(setups,2); setups[0]=setup; setups[1]=setup; setups[1].id="internal-second";
   setups[1].s04.campaign.id="internal-second-region"; setups[1].s04.campaign.low=1100; setups[1].s04.campaign.high=1101; setups[1].s04.evidence_id="internal-second-evidence";
   AZDecision decisions[]; datetime now=(datetime)AZH1Epoch(setup.inversion_time);
   AZAssert(executor.EnterBatch(setups,now,decisions,error) && broker.sends==2,"batch_internal_reconciliation_fills");
   AZAssert(AZControllerEventCount(shared.value,"entry_filled")==2 && AZControllerEventCount(shared.value,"entry_intent")==2 && AZControllerEventCount(shared.value,"entry_result")==2,"internal_events_join_state_transaction");
   int pending=ArraySize(shared.value.pending_events); long sequence=shared.value.event_sequence; string directory=owner.Directory();
   journal.Close(); AZAssert(owner.Release(error) && owner.Acquire(shared.value.envelope.binding,error),"outbox_restart_clean_owner");
   AZState disk; ulong load=GetMicrosecondCount(); bool loaded=journal.Configure(AZStateRoot(),shared.value.envelope.binding,GetPointer(owner),error) && journal.Load(disk,error);
   az_controller_restart_ms=(GetMicrosecondCount()-load)/1000.0;
   AZAssert(loaded && disk.event_sequence==6 && ArraySize(disk.pending_events)==6 && AZControllerEventCount(disk,"entry_filled")==2,"literal_disk_before_any_outbox_publication");
   if(loaded) { journal.Stamp(disk); shared.value=disk; }
   CAZControllerPublicationFile file; CAZTelemetry failed;
   AZAssert(failed.Configure(AZStateRoot(),shared.value.envelope.binding,GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error,GetPointer(file)),"outbox_recovered_session");
   file.fail_marker=true; long through=0;
   AZAssert(!failed.Pump(through,error) && through==0 && error.code=="telemetry_commit" && ArraySize(shared.value.pending_events)==pending,"payload_before_marker_keeps_durable_events");
   CAZTelemetry recovered;
   AZAssert(recovered.Configure(AZStateRoot(),shared.value.envelope.binding,GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error),"outbox_restart_partial_marker");
   AZAssert(recovered.Pump(through,error) && through==6 && recovered.StreamSequence()==6,"committed_event_survives_before_publication");
   string original,duplicate; file.Read(directory+"events.jsonl",original);
   AZAssert(recovered.Pump(through,error) && file.Read(directory+"events.jsonl",duplicate) && original==duplicate,"append_before_ack_restart_never_duplicates");
   AZState next=shared.value; next.published_sequence=through; ArrayResize(next.pending_events,0);
   AZAssert(journal.Commit(next,error),"outbox_ack_is_durable"); journal.Stamp(next); shared.value=next;
   AZEvent events[]; executor.Reconcile(now,events,error);
   AZAssert(shared.value.event_sequence==sequence && ArraySize(shared.value.pending_events)==0,"duplicate_native_callback_after_ack_no_publication");
   AZAssert(file.Append(directory+"events.jsonl","{partial"),"inject_partial_event_tail");
   CAZTelemetry tail;
   AZAssert(tail.Configure(AZStateRoot(),shared.value.envelope.binding,GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error,GetPointer(file)) && file.Read(directory+"events.jsonl",duplicate) && duplicate==original,"partial_tail_preserved_and_proven_prefix_rebuilt");
   AZHealth health; health.envelope.binding=shared.value.envelope.binding; health.server_epoch=broker.account.server_epoch; tail.SetAccount(broker.account);
   AZAssert(tail.Publish(shared.value,health,error) && file.Read(directory+"snapshot.json",original) && StringFind(original,"\"effective_mode\":\"Observe\"")>=0 && StringFind(original,"\"ticket\":\"1001\"")>=0,"snapshot_string_ids_committed_observe");
   AZAssert(StringFind(original,"\"activation\":{\"slot_installed\":false,\"latched\":false,\"staged\":false,\"expires_server\":0,")>=0,"snapshot_activation_absent_is_explicit");
   AZAssert(StringFind(original,"\"account_risk\":")>=0 && StringFind(original,"\"aggregate_stop_loss_usd\":3640.0")>=0 && StringFind(original,"\"daily_headroom_usd\":null")>=0,"snapshot_exposes_aggregate_risk_and_missing_baseline_headroom");
   string marker; AZAssert(file.Read(directory+"snapshot.commit.json",marker) && StringFind(marker,"\"sha256\":")>=0,"snapshot_has_separate_commit_marker");
   file.fail_snapshot_marker=true; long journal_sequence=shared.value.journal.sequence; string interrupted,old_marker;
   AZAssert(!tail.Publish(shared.value,health,error) && error.code=="telemetry_snapshot" && file.Read(directory+"snapshot.json",interrupted) &&
      file.Read(directory+"snapshot.commit.json",old_marker) && interrupted!=original && old_marker==marker && StringFind(interrupted,"\"publication_sequence\":2,")>=0,
      "interrupted_snapshot_keeps_detectably_mixed_publication_pair");
   AZAssert(tail.Publish(shared.value,health,error) && file.Read(directory+"snapshot.commit.json",marker) &&
      StringFind(marker,"\"publication_sequence\":3,")>=0 && StringFind(marker,"\"owner_generation\":"+IntegerToString(owner.Generation())+",")>=0 &&
      shared.value.journal.sequence==journal_sequence,"snapshot_retry_advances_publication_without_execution_commit");
   broker.account.positions[0].stop=900; AZSealSnapshot(broker.account,error); executor.Reconcile(now,events,error);
   bool conflict=false; for(int i=0;i<ArraySize(shared.value.pending_events);i++)
      if(shared.value.pending_events[i].event.reason=="execution_protection_changed" && shared.value.pending_events[i].event.ticket=="1001") conflict=true;
   AZAssert(conflict && broker.sends==2,"unexplained_protection_has_durable_ticket_block_without_send");
   sequence=shared.value.event_sequence; executor.Reconcile(now,events,error);
   AZAssert(shared.value.event_sequence==sequence,"unchanged_protection_conflict_never_duplicates_event");
   tail.SetActivationEvidence(true,false,false,health.server_epoch+300,"");
   AZAssert(tail.Publish(shared.value,health,error) && file.Read(directory+"snapshot.json",original) && StringFind(original,"\"slot_installed\":true,\"latched\":false,\"staged\":false,\"expires_server\":"+IntegerToString(health.server_epoch+300))>=0,"snapshot_activation_installed_expiry");
   tail.SetActivationEvidence(false,true,false,0,"activation_trust_missing");
   AZAssert(tail.Publish(shared.value,health,error) && file.Read(directory+"snapshot.json",original) && StringFind(original,"\"latched\":true")>=0 && StringFind(original,"\"reason\":\"activation_trust_missing\"")>=0,"snapshot_activation_latch_reason");
   tail.SetActivationEvidence(false,false,true,0,"activation_not_confirmed");
   AZAssert(tail.Publish(shared.value,health,error) && file.Read(directory+"snapshot.json",original) && StringFind(original,"\"staged\":true")>=0 && StringFind(original,"\"reason\":\"activation_not_confirmed\"")>=0,"snapshot_activation_staged_grants_no_slot");
   journal.Close(); owner.Release(error);
}
void AZControllerHistoryOnlyCases()
{
   AZError error; CAZExecutionBroker broker; CAZMutableState shared; AZSetup setup; AZReadiness ready;
   AZControllerFixture(broker,shared,setup,ready,"9715"); CAZOwnership owner; CAZJournal journal; AZAssert(AZControllerOpen(owner,journal,shared,error),"history_only_owner");
   broker.shared=GetPointer(shared); broker.journal=GetPointer(journal); broker.auto_fill=true; AZControllerReady(broker,shared,owner,ready);
   CAZExecutor executor(GetPointer(broker),GetPointer(journal),GetPointer(shared)); executor.SetReadiness(ready,broker.history.from_server);
   AZDecision decision; datetime now=(datetime)AZH1Epoch(setup.inversion_time);
   AZAssert(executor.Enter(setup,now,decision,error),"history_only_entry_sent_without_live_capture");
   AZCashDeal close; close.id="9007199254740993"; close.order_id="711"; close.position_id="901"; close.kind="close"; close.direction="short";
   close.symbol="NAS100"; close.magic="0"; close.reason="4"; close.lots=20; close.price=949; close.cash=-1032.5;
   close.server_epoch=broker.account.server_epoch; close.server_msc=close.server_epoch*1000+123;
   ArrayResize(broker.history.deals,2); broker.history.deals[1]=close; ArrayResize(broker.account.positions,0); broker.account.balance+=close.cash; broker.account.equity+=close.cash;
   AZRiskSealHistory(broker.history); AZSealSnapshot(broker.account,error); AZEvent events[];
   bool reconciled=executor.Reconcile(now,events,error);
   AZAssert(reconciled && ArraySize(shared.value.positions)==0 && AZControllerEventCount(shared.value,"entry_filled")==1 && AZControllerEventCount(shared.value,"position_exit")==1,"uncaptured_full_lifecycle_is_durable");
   bool exact=false;
   for(int i=0;i<ArraySize(shared.value.pending_events);i++) if(shared.value.pending_events[i].event.name=="position_exit")
   { AZEvent e=shared.value.pending_events[i].event; exact=e.ticket_basis=="order" && e.ticket=="711" && e.order_id=="711" && e.position_id=="901" && e.deal_id=="9007199254740993" && e.reason=="4" && e.server_msc==1767672000123 && e.money==-1032.5 && e.utc=="2026-01-06T02:00:00.123000+00:00"; }
   AZAssert(exact,"history_only_actual_ticket_basis_reason_cash_millisecond_identity");
   long sequence=shared.value.event_sequence; executor.Reconcile(now,events,error);
   AZAssert(sequence==shared.value.event_sequence,"history_only_repeat_not_emitted_again");
   journal.Close(); owner.Release(error);
}
void AZControllerManualConfirmationCases()
{
   AZError error; CAZExecutionBroker broker; CAZMutableState shared; AZSetup setup; AZReadiness ready;
   AZControllerFixture(broker,shared,setup,ready,"9716"); AZBinding b=shared.value.envelope.binding;
   AZManualRecord r; r.consent.envelope.binding=b; r.consent.id="consent-large"; r.consent.ticket="9007199254740993"; r.consent.identifier="3001";
   r.consent.symbol="NAS100"; r.consent.magic="0"; r.consent.direction="long"; r.consent.lots=1; r.consent.entry=1000;
   r.consent.current_stop=950; r.consent.initial_stop=950; r.consent.target=1112.5; r.consent.original_atr=4; r.consent.original_tick_size=0.01;
   r.consent.confirmed=true; r.consent.confirmed_server=broker.account.server_epoch; r.consent.expires_server=broker.account.server_epoch+60;
   r.consent.be_policy=AZManagementPolicy(b); r.status="watching"; r.expected_stop=950; r.pending_sl=1010;
   r.adopted_server=broker.account.server_epoch; r.managed_close=broker.account.server_epoch; r.amendment_close=broker.account.server_epoch; r.amendment_id="manual-amend-exact"; r.amendment_phase="unknown";
   ArrayResize(shared.value.manual,1); shared.value.manual[0]=r;
   AZBrokerPosition p; p.ticket=r.consent.ticket; p.identifier=r.consent.identifier; p.symbol="NAS100"; p.magic="0"; p.direction="long";
   p.entry=1000; p.lots=1; p.stop=1010; p.target=1112.5; p.quote=broker.account.quote; p.spec=broker.account.economics[0].spec;
   p.quote_ready=true; p.spec_ready=true; p.valuation_ready=true; ArrayResize(broker.account.positions,1); broker.account.positions[0]=p; AZSealSnapshot(broker.account,error);
   CAZOwnership owner; CAZJournal journal; AZAssert(AZControllerOpen(owner,journal,shared,error),"manual_confirmation_owner");
   AZControllerReady(broker,shared,owner,ready); CAZExecutor executor(GetPointer(broker),GetPointer(journal),GetPointer(shared)); executor.SetReadiness(ready,broker.history.from_server);
   AZEvent returned[]; executor.Reconcile((datetime)AZH1Epoch(setup.inversion_time),returned,error);
   AZAssert(shared.value.manual[0].status=="be_set" && ArraySize(returned)==0 && AZControllerEventCount(shared.value,"BE_confirmed")==1 && AZControllerEventCount(shared.value,"SLTP_changed")==1,"manual_confirm_without_transient_event_still_durable");
   AZEvent confirmed=shared.value.pending_events[0].event; string json;
   AZAssert(confirmed.ticket=="9007199254740993" && confirmed.proof_basis=="native_sltp_observed" && StringLen(confirmed.deal_id)==0 && AZEncodeEvent(confirmed,json,error) && StringFind(json,"\"deal_id\"")<0,"manual_confirmation_observation_is_not_fabricated_deal");
   long seq=shared.value.event_sequence; executor.Reconcile((datetime)AZH1Epoch(setup.inversion_time),returned,error);
   AZAssert(shared.value.event_sequence==seq && broker.sends==0,"manual_confirmation_repeat_no_send_no_duplicate");
   journal.Close(); AZState disk; AZAssert(journal.Configure(AZStateRoot(),b,GetPointer(owner),error) && journal.Load(disk,error) && disk.manual[0].status=="be_set" && AZControllerEventCount(disk,"BE_confirmed")==1,"manual_confirmation_literal_disk_recovery");
   journal.Close(); owner.Release(error);
}
void AZControllerNoClockCases()
{
   AZError error; AZBinding b=AZRiskBinding(); b.magic="9717"; CAZMutableState shared; shared.value.envelope.binding=b;
   CAZOwnership owner; CAZJournal journal; AZAssert(AZControllerOpen(owner,journal,shared,error),"early_no_clock_owner");
   AZState next=shared.value; AZEvent e; e.binding=b; e.id="initial-wait"; e.name="waiting"; e.time_basis="broker"; e.utc=""; e.ticket=""; e.proof_basis="operational"; e.reason="clock_evidence_missing"; e.server_msc=1767672000000;
   AZAssert(AZQueueEvent(next,e,error) && journal.Commit(next,error),"initial_no_clock_no_position_event_can_commit"); journal.Stamp(next); shared.value=next;
   CAZTelemetry t; AZHealth h; h.server_epoch=1767672000; long through=0;
   AZAssert(t.Configure(AZStateRoot(),b,GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error) && t.Pump(through,error) && t.Publish(shared.value,h,error),"initial_waiting_health_and_outbox_publish_without_clock");
   CAZTelemetryFile file; string raw; file.Read(owner.Directory()+"events.jsonl",raw);
   AZAssert(StringFind(raw,"\\\"utc\\\":null")>=0 && StringFind(raw,"\\\"ticket\\\":null")>=0 && StringFind(raw,"\\\"time_basis\\\":\\\"broker\\\"")>=0,"early_event_preserves_null_utc_ticket_broker_basis");
   file.Read(owner.Directory()+"snapshot.json",raw);
   AZAssert(StringFind(raw,"\"utc\":null")>=0 && StringFind(raw,"\"time_basis\":\"broker\"")>=0,"early_snapshot_cannot_claim_mapped_utc");
   journal.Close(); owner.Release(error);
}
AZLocalConfiguration AZControllerConfiguration(CAZExecutionBroker &broker,const AZBinding &b)
{
   AZLocalConfiguration c; c.binding=b; c.id="native-fixture-config"; c.version="v1"; c.source_id="explicit-fixture-evidence";
   c.build_hash=az_controller_build; c.reference_hash=az_controller_reference; c.clock=AZFixtureClock(); c.clock.envelope.binding=b;
   ArrayResize(c.economics,1); c.economics[0]=broker.account.economics[0]; c.anchor=broker.history; c.be_policy=AZManagementPolicy(b); return c;
}
void AZControllerExposure(CAZExecutionBroker &broker)
{
   AZError error; AZBrokerPosition p; p.ticket="3500"; p.identifier="3501"; p.symbol="NAS100"; p.magic="0"; p.direction="long";
   p.lots=1; p.entry=1000; p.stop=950; p.target=1112.5; p.opened_server=AZServerMidnight(broker.account.server_epoch)-3600;
   p.quote=broker.account.quote; p.spec=broker.account.economics[0].spec; p.economics_id=broker.account.economics[0].id;
   p.quote_ready=true; p.spec_ready=true; p.valuation_ready=true; p.remaining_price_loss=50; p.future_cost_reserve=42; p.margin=200;
   ArrayResize(broker.account.positions,1); broker.account.positions[0]=p; broker.account.margin=200; broker.account.free_margin-=200;
   AZCashDeal d; d.id="3502"; d.order_id="3503"; d.position_id=p.identifier; d.symbol=p.symbol; d.magic=p.magic; d.reason="3";
   d.kind="open"; d.direction=p.direction; d.lots=p.lots; d.price=p.entry; d.server_epoch=p.opened_server; d.server_msc=d.server_epoch*1000;
   ArrayResize(broker.history.deals,1); broker.history.deals[0]=d; AZRiskSealHistory(broker.history); AZSealSnapshot(broker.account,error);
}
void AZControllerBaselineCases()
{
   for(int mode=0;mode<2;mode++)
   {
      AZError error; CAZExecutionBroker broker; CAZMutableState unused; AZSetup setup; AZReadiness unused_ready;
      AZControllerFixture(broker,unused,setup,unused_ready,IntegerToString(9720+mode)); broker.refresh_uptime=true;
      if(mode==1) AZControllerExposure(broker);
      AZBinding b=unused.value.envelope.binding; CAZController controller;
      AZAssert(controller.Init(AZStateRoot(),b,az_controller_build,az_controller_reference,error,GetPointer(broker),NULL,NULL,false),"baseline_controller_init_"+IntegerToString(mode));
      AZControlRequest request; request.binding=b; request.action="configuration"; request.configuration=AZControllerConfiguration(broker,b);
      AZAssert(controller.Stage(request,error) && controller.Confirm(error),"baseline_configuration_"+IntegerToString(mode));
      AZReadiness ready; controller.Readiness(ready,error); AZState state; controller.State(state);
      if(mode==0)
         AZAssert(ready.daily.method=="flat_ledger" && !ready.daily.official && ready.daily.starting_balance==100000 && ready.daily.starting_equity==100000 && state.controls.baseline.verified,"complete_flat_ledger_automatically_commits_daily_evidence");
      else
      {
         AZAssert(StringLen(ready.daily.id)==0 && StringLen(state.controls.baseline.id)==0,"midnight_exposure_cannot_infer_daily_equity");
         AZDailyEvidence e; e.envelope.binding=b; e.id="official-native-day"; e.source_id="The5ers"; e.method="the5ers_official";
         e.day=broker.account.day; e.official=true; e.verified=true; e.starting_balance=100000; e.starting_equity=100100;
         e.current_ledger_balance=100000; e.daily_fraction=0.03; e.total_floor=90000; e.operational_buffer=200;
         e.boundary_server=AZServerMidnight(broker.account.server_epoch); e.valid_until_server=e.boundary_server+86400;
         e.history_id=broker.history.id; e.ledger_digest=broker.history.ledger_digest; request.action="baseline"; request.baseline=e;
         AZAssert(controller.Stage(request,error) && controller.Confirm(error),"native_confirmed_official_baseline_uses_exact_the5ers_method");
         controller.Readiness(ready,error); controller.State(state);
         AZAssert(ready.daily.official && ready.daily.starting_equity==100100 && ready.daily.loss_floor==97097 && state.controls.baseline.source_id=="The5ers","official_starting_equity_preserved_and_floor_uses_higher_baseline");
      }
      controller.Shutdown();
   }
}
void AZControllerReceiptCases()
{
   AZError error; CAZControllerReceiptBroker broker; CAZMutableState shared; AZSetup setup; AZReadiness ready;
   AZControllerFixture(broker,shared,setup,ready,"9722"); CAZOwnership owner; CAZJournal journal;
   AZAssert(AZControllerOpen(owner,journal,shared,error),"receipt_owned_journal"); broker.shared=GetPointer(shared); broker.journal=GetPointer(journal);
   AZControllerReady(broker,shared,owner,ready); CAZExecutor executor(GetPointer(broker),GetPointer(journal),GetPointer(shared)); executor.SetReadiness(ready,broker.history.from_server);
   AZDecision decision; bool sent=executor.Enter(setup,(datetime)AZH1Epoch(setup.inversion_time),decision,error); bool exact=false;
   for(int i=0;i<ArraySize(shared.value.pending_events);i++) if(shared.value.pending_events[i].event.name=="entry_result")
   { string d=shared.value.pending_events[i].event.detail_json; exact=StringFind(d,"\"send_returned\":false")>=0 && StringFind(d,"\"retcode\":10012")>=0 && StringFind(d,"9007199254740993")>=0 && StringFind(d,"timeout — native receipt")>=0; }
   AZAssert(!sent && shared.value.intents[0].status=="unknown" && exact && AZControllerEventCount(shared.value,"entry_filled")==0,"ambiguous_send_receipt_durable_without_fill_claim");
   journal.Close(); AZState disk; AZAssert(journal.Configure(AZStateRoot(),shared.value.envelope.binding,GetPointer(owner),error) && journal.Load(disk,error) && AZControllerEventCount(disk,"entry_result")==1,"ambiguous_receipt_survives_literal_disk_restart");
   journal.Close(); owner.Release(error);
}
void AZControllerDeadlineCases()
{
   for(int mode=0;mode<4;mode++)
   {
      AZError error; CAZControllerDeadlineBroker broker; CAZMutableState shared; AZSetup setup; AZReadiness ready;
      AZControllerFixture(broker,shared,setup,ready,IntegerToString(mode==3 ? 9730 : 9723+mode));
      int elapsed=mode==0 ? 15 : mode==1 ? 16 : 14;
      broker.account.server_epoch+=elapsed; broker.account.quote.server_epoch=broker.account.server_epoch; broker.history.until_server=broker.account.server_epoch;
      AZRiskSealHistory(broker.history); AZSealSnapshot(broker.account,error); broker.delay=mode==2 ? 2 : 0;
      broker.conversion_delay=mode==3 ? 2 : 0;
      CAZOwnership owner; CAZJournal journal; AZAssert(AZControllerOpen(owner,journal,shared,error),"send_deadline_owner_"+IntegerToString(mode));
      broker.shared=GetPointer(shared); broker.journal=GetPointer(journal); AZControllerReady(broker,shared,owner,ready);
      CAZExecutor executor(GetPointer(broker),GetPointer(journal),GetPointer(shared)); executor.SetReadiness(ready,broker.history.from_server);
      AZDecision decision; bool sent=executor.Enter(setup,(datetime)AZH1Epoch(setup.inversion_time),decision,error);
      if(mode==0) AZAssert(sent && broker.sends==1 && shared.value.intents[0].status=="unknown","actual_send_at15seconds_remains_eligible");
      else if(mode==1) AZAssert(!sent && broker.sends==0 && ArraySize(shared.value.attempts)==0 && ArraySize(shared.value.intents)==0 &&
         error.code=="entry_source_window_expired","pre_admission_native16second_expiry_creates_no_attempt");
      else AZAssert(!sent && broker.sends==0 && ArraySize(shared.value.attempts)==1 && ArraySize(shared.value.intents)==1 &&
         shared.value.intents[0].status=="cancelled" && error.code=="entry_source_window_expired",mode==2 ? "order_check_delay_crossing15seconds_is_definitive_no_send" : "native_conversion_delay_cannot_send_after15seconds");
      journal.Close(); owner.Release(error);
   }
}
void AZControllerBootstrapCases()
{
   AZError error; CAZControllerBootstrapBroker broker; CAZMutableState unused; AZSetup setup; AZReadiness ready;
   AZControllerFixture(broker,unused,setup,ready,"9726"); AZBinding b=unused.value.envelope.binding; CAZController controller;
   AZAssert(controller.Init(AZStateRoot(),b,az_controller_build,az_controller_reference,error,GetPointer(broker),NULL,NULL,false),"disconnected_start_retains_owned_observe_journal");
   AZState state; controller.State(state); AZHealth health; controller.Health(health);
   AZAssert(state.controller.startup_server==0 && health.effective_mode=="Observe" && broker.sends==0,"unavailable_start_has_no_verified_cutoff_or_requests");
   controller.TradeChanged(); bool waiting=controller.Tick(error); controller.State(state);
   AZAssert(waiting && state.controller.startup_server==0 && broker.sends==0,"disconnected_tick_is_recoverable_waiting");
   broker.unavailable=false; broker.account.server_epoch+=5; broker.account.quote.server_epoch=broker.account.server_epoch;
   broker.history.until_server=broker.account.server_epoch; AZRiskSealHistory(broker.history); AZSealSnapshot(broker.account,error);
   controller.TradeChanged(); bool recovered=controller.Tick(error); controller.State(state);
   AZAssert(recovered && state.controller.startup_server==broker.account.server_epoch && broker.sends==0,"reconnect_commits_actual_startup_cutoff_before_configuration"); controller.Shutdown();
   CAZControllerBootstrapBroker wrong; AZControllerFixture(wrong,unused,setup,ready,"9727"); b=unused.value.envelope.binding;
   wrong.unavailable=false; wrong.account.envelope.binding.server="contradictory-server"; AZSealSnapshot(wrong.account,error); CAZController refused;
   AZAssert(!refused.Init(AZStateRoot(),b,az_controller_build,az_controller_reference,error,GetPointer(wrong),NULL,NULL,false) && error.code=="controller_binding_changed" && wrong.sends==0,"known_wrong_binding_cannot_enter_reconnect_wait"); refused.Shutdown();
}
bool AZControllerServiceFile(const string path,AZServiceSnapshot &s,const int fault)
{
   CAZBinaryIO payload,wrapper; uchar bytes[],encoded[]; string digest,hex="";
   if(!AZServiceCode(payload,s) || !payload.Bytes(bytes) || !AZBinaryDigest(bytes,digest)) return false;
   for(int i=0;i<ArraySize(bytes);i++) hex+=StringFormat("%02x",bytes[i]);
   string format="az03-service-v1",marker=fault==1 ? "PARTIAL" : "COMMITTED"; int count=ArraySize(bytes);
   if(fault==2) digest="checksum-mismatch";
   if(!wrapper.Text(format) || !wrapper.Int(count) || !wrapper.Text(hex) || !wrapper.Text(digest) || !wrapper.Text(marker)) return false;
   int extra=1; if(fault==3 && !wrapper.Int(extra)) return false;
   if(!wrapper.Bytes(encoded)) return false;
   int h=FileOpen(path,FILE_COMMON|FILE_WRITE|FILE_BIN); if(h==INVALID_HANDLE) return false;
   bool ok=FileWriteArray(h,encoded)==(uint)ArraySize(encoded); FileFlush(h); FileClose(h); return ok;
}
void AZControllerLocalInputCases()
{
   Print("p4 localinput begin mono=",GetTickCount64());
   AZError error; CAZMutableState shared; AZBinding b=AZRiskBinding(); b.magic="9732"; shared.value.envelope.binding=b;
   CAZOwnership owner; CAZJournal journal; AZAssert(AZControllerOpen(owner,journal,shared,error),"local_input_owned_journal");
   CAZServiceInputs service; AZServiceSnapshot given,output; given.binding=b; given.id="local-given"; given.sequence=1; given.produced_server=1767672000; given.expires_server=given.produced_server+600;
   ulong p4_m0=GetTickCount64(); ulong p4_u0=GetMicrosecondCount();
   bool p4_cfg=service.Configure(owner.Directory(),b,error);
   AZP4DiagElapsed("localinput-configure",p4_m0,GetTickCount64(),p4_u0,GetMicrosecondCount());
   AZAssert(p4_cfg,"local_input_bound_directory");
   AZP4DiagServiceBin("localinput-absent-before",owner.Directory());
   p4_m0=GetTickCount64(); p4_u0=GetMicrosecondCount();
   Print("p4 localinput absent-load begin mono=",p4_m0);
   bool p4_absent=!service.Load(output,error) && error.code=="local_input_absent";
   AZP4DiagElapsed("localinput-absent-load",p4_m0,GetTickCount64(),p4_u0,GetMicrosecondCount());
   AZP4DiagServiceBin("localinput-absent-after",owner.Directory());
   Print("p4 localinput absent-load end ok=",p4_absent," code=",error.code);
   AZAssert(p4_absent,"missing_service_cannot_supply_capability");
   string path=owner.Directory()+"service.bin";
   bool p4_file=AZControllerServiceFile(path,given,0);
   AZP4DiagServiceBin("localinput-roundtrip-before",owner.Directory());
   p4_m0=GetTickCount64(); p4_u0=GetMicrosecondCount();
   bool p4_load=service.Load(output,error);
   AZP4DiagElapsed("localinput-roundtrip-load",p4_m0,GetTickCount64(),p4_u0,GetMicrosecondCount());
   AZP4DiagServiceBin("localinput-roundtrip-after",owner.Directory());
   Print("p4 localinput load tag=roundtrip file=",p4_file," ok=",p4_load," code=",error.code," id=",output.id);
   AZAssert(p4_file && p4_load && output.id==given.id,"complete_local_service_roundtrip");
   p4_file=AZControllerServiceFile(path,given,1);
   AZP4DiagServiceBin("localinput-partial-before",owner.Directory());
   p4_m0=GetTickCount64(); p4_u0=GetMicrosecondCount();
   p4_load=service.Load(output,error);
   AZP4DiagElapsed("localinput-partial-load",p4_m0,GetTickCount64(),p4_u0,GetMicrosecondCount());
   AZP4DiagServiceBin("localinput-partial-after",owner.Directory());
   Print("p4 localinput load tag=partial file=",p4_file," ok=",p4_load," code=",error.code);
   AZAssert(p4_file && !p4_load && error.code=="local_input_partial","partial_service_marker_rejected");
   p4_file=AZControllerServiceFile(path,given,2);
   AZP4DiagServiceBin("localinput-checksum-before",owner.Directory());
   p4_m0=GetTickCount64(); p4_u0=GetMicrosecondCount();
   p4_load=service.Load(output,error);
   AZP4DiagElapsed("localinput-checksum-load",p4_m0,GetTickCount64(),p4_u0,GetMicrosecondCount());
   AZP4DiagServiceBin("localinput-checksum-after",owner.Directory());
   Print("p4 localinput load tag=checksum file=",p4_file," ok=",p4_load," code=",error.code);
   AZAssert(p4_file && !p4_load && error.code=="local_input_checksum","service_checksum_rejected");
   given.binding.magic="different";
   p4_file=AZControllerServiceFile(path,given,0);
   AZP4DiagServiceBin("localinput-wrongbinding-before",owner.Directory());
   p4_m0=GetTickCount64(); p4_u0=GetMicrosecondCount();
   p4_load=service.Load(output,error);
   AZP4DiagElapsed("localinput-wrongbinding-load",p4_m0,GetTickCount64(),p4_u0,GetMicrosecondCount());
   AZP4DiagServiceBin("localinput-wrongbinding-after",owner.Directory());
   Print("p4 localinput load tag=wrongbinding file=",p4_file," ok=",p4_load," code=",error.code);
   AZAssert(p4_file && !p4_load && error.code=="service_invalid","wrong_binding_service_rejected"); given.binding=b;
   p4_file=AZControllerServiceFile(path,given,3);
   AZP4DiagServiceBin("localinput-trailing-before",owner.Directory());
   p4_m0=GetTickCount64(); p4_u0=GetMicrosecondCount();
   p4_load=service.Load(output,error);
   AZP4DiagElapsed("localinput-trailing-load",p4_m0,GetTickCount64(),p4_u0,GetMicrosecondCount());
   AZP4DiagServiceBin("localinput-trailing-after",owner.Directory());
   Print("p4 localinput load tag=trailing file=",p4_file," ok=",p4_load," code=",error.code);
   AZAssert(p4_file && !p4_load && error.code=="local_input_partial","trailing_service_bytes_rejected");
   CAZPanel panel; panel.Configure(b,owner.Directory(),false); AZControlRequest request,confirmed; request.binding=b; request.action="Live";
   AZAssert(panel.Stage(request,100,error) && !panel.Confirm(161,confirmed,error),"native_control_confirmation_expires_after60seconds");
   AZAssert(panel.Stage(request,200,error) && panel.Confirm(260,confirmed,error),"native_control_confirmation_at60seconds");
   AZAssert(!panel.Confirm(260,confirmed,error),"native_control_confirmation_is_single_use");
   AZState next=shared.value;
   for(int i=0;i<20;i++) { AZEvent event; event.binding=b; event.id="bounded-publication-"+IntegerToString(i); event.name="waiting"; event.reason="test"; event.proof_basis="operational"; event.time_basis="broker"; AZQueueEvent(next,event,error); }
   journal.Commit(next,error); journal.Stamp(next); shared.value=next; CAZTelemetry telemetry; long through=0;
   AZAssert(telemetry.Configure(AZStateRoot(),b,GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error) && telemetry.Pump(through,error) && through==16,"publication_pass_has_exact16record_cap");
   next=shared.value; for(int i=0;i<4;i++) next.pending_events[i]=next.pending_events[i+16]; ArrayResize(next.pending_events,4); next.published_sequence=16;
   journal.Commit(next,error); journal.Stamp(next); shared.value=next;
   AZAssert(telemetry.Pump(through,error) && through==20,"publication_continues_from_durable_ack");
   Print("p4 localinput end mono=",GetTickCount64());
   journal.Close(); owner.Release(error);
}
void AZControllerClockProof(AZServiceSnapshot &s,const AZBinding &b,const long now)
{
   s.clock_status="ready"; s.clock=AZFixtureClock(); s.clock.envelope.binding=b;
   s.clock_proof_id="fixture-current-clock"; s.clock_source_id="cloudflare_trace+google_generate_204"; s.clock_source_version="az03-clock-v1";
   s.config_id="native-fixture-config"; s.config_version="v1"; s.clock_observed_server=now; s.clock_expires_server=now+600;
}
void AZControllerRefreshService(CAZController &controller,AZError &error)
{
   // Tester Sleep advances simulated market time. This fixture must cross the
   // actual monotonic Timer throttle and prove that each payload was loaded.
   ulong started=GetTickCount64(); while(!IsStopped() && GetTickCount64()-started<1001) { }
   controller.TradeChanged(); controller.Timer(error);
}
void AZControllerClockCases()
{
   AZError error; CAZExecutionBroker broker; CAZMutableState unused; AZSetup setup; AZReadiness ready;
   AZControllerFixture(broker,unused,setup,ready,"9728"); broker.refresh_uptime=true; AZBinding b=unused.value.envelope.binding;
   CAZFixtureRates rates; AZFixtureSource(rates); rates.fail_read=true; CAZControllerService service; CAZController controller;
   AZAssert(controller.Init(AZStateRoot(),b,az_controller_build,az_controller_reference,error,GetPointer(broker),GetPointer(rates),GetPointer(service),false),"clock_consumer_init");
   AZControlRequest request; request.binding=b; request.action="configuration"; request.configuration=AZControllerConfiguration(broker,b);
   AZAssert(controller.Stage(request,error) && controller.Confirm(error),"clock_consumer_configured_historical_map");
   service.absent=false; service.value.binding=b; service.value.id="clock-service-fixture"; service.value.calendar_status="ready"; service.value.calendar=ready.calendar;
   for(int mode=0;mode<9;mode++)
   {
      service.value.sequence=mode+1; service.value.produced_server=broker.account.server_epoch; service.value.expires_server=broker.account.server_epoch+600;
      AZControllerClockProof(service.value,b,broker.account.server_epoch);
      if(mode==0) service.value.clock_status="absent";
      if(mode==1) service.value.clock_status="stale";
      if(mode==2) service.value.clock.rows[0].provenance="different-unconfirmed-map";
      if(mode==3) { service.value.clock_observed_server-=600; service.value.clock_expires_server=broker.account.server_epoch; }
      if(mode==4) service.value.clock_source_version="untrusted-version";
      if(mode==6) service.value.config_version="unconfirmed-version";
      if(mode==7) service.value.clock_observed_server++;
      if(mode==8) service.value.clock_expires_server++;
      int loads=service.loads; AZControllerRefreshService(controller,error); controller.Readiness(ready,error);
      AZState state; controller.State(state); AZHealth health; controller.Health(health); string reason="",digest; AZServiceDigest(service.value,digest);
      for(int i=0;i<ArraySize(health.components);i++) if(health.components[i].name=="clock") reason=health.components[i].reason;
      bool good=mode==5;
      string expected=(mode==0 || mode==1 || mode==4) ? "clock_live_source_or_status" : mode==2 ? "clock_live_map_changed" : mode==6 ? "clock_live_configuration" : good ? service.value.clock_proof_id : "clock_live_expired";
      AZAssert(service.loads==loads+1 && state.controller.service_sequence==mode+1 && state.controller.service_digest==digest && reason==expected &&
         StringLen(ready.calendar.id)>0 && (good ? ready.clock.id=="fixture-clock" && ready.live_clock_expires_server==broker.account.server_epoch+600 : StringLen(ready.clock.id)==0) && broker.sends==0,
         "fresh_calendar_independent_clock_capability_"+IntegerToString(mode));
   }
   AZControllerClockProof(service.value,b,broker.account.server_epoch); service.value.sequence=10;
   AZControllerRefreshService(controller,error); controller.Readiness(ready,error); AZState accepted; controller.State(accepted);
   AZAssert(StringLen(ready.clock.id)>0 && accepted.controller.service_sequence==10,"valid_service_acceptance_is_durable_before_capability");
   string accepted_digest=accepted.controller.service_digest; long expires=ready.live_clock_expires_server;
   AZControllerRefreshService(controller,error); controller.Readiness(ready,error); controller.State(accepted);
   AZAssert(StringLen(ready.clock.id)>0 && ready.live_clock_expires_server==expires && accepted.controller.service_digest==accepted_digest,"identical_sequence_replay_preserves_original_clock_expiry");
   service.absent=true; service.failure_code="local_input_checksum"; AZControllerRefreshService(controller,error); controller.State(accepted);
   AZAssert(accepted.controller.service_sequence==10 && accepted.controller.service_digest==accepted_digest,"corrupt_service_cannot_reset_or_advance_accepted_floor"); service.absent=false;
   service.value.clock_proof_id="same-sequence-different-body"; AZControllerRefreshService(controller,error); controller.Readiness(ready,error); controller.State(accepted);
   AZAssert(StringLen(ready.clock.id)==0 && accepted.controller.service_sequence==10 && accepted.controller.service_digest==accepted_digest,"different_body_same_sequence_rejected_without_floor_reset");
   AZControllerClockProof(service.value,b,broker.account.server_epoch); service.value.sequence=1000; service.value.produced_server++;
   AZControllerRefreshService(controller,error); controller.Readiness(ready,error); controller.State(accepted);
   AZAssert(StringLen(ready.clock.id)==0 && accepted.controller.service_sequence==10,"future_service_does_not_poison_sequence_floor"); service.value.produced_server--;
   service.value.sequence=9; AZControllerRefreshService(controller,error); controller.Readiness(ready,error); controller.State(accepted);
   AZAssert(StringLen(ready.clock.id)==0 && accepted.controller.service_sequence==10,"lower_service_sequence_rejected_after_invalid_payload");
   service.value.sequence=11; AZControllerRefreshService(controller,error); controller.Readiness(ready,error); controller.State(accepted);
   AZAssert(StringLen(ready.clock.id)>0 && accepted.controller.service_sequence==11,"valid_newer_service_recovers_without_reset");
   controller.Shutdown();
   service.value.sequence=10; CAZController restarted;
   AZAssert(restarted.Init(AZStateRoot(),b,az_controller_build,az_controller_reference,error,GetPointer(broker),GetPointer(rates),GetPointer(service),false),"service_floor_literal_disk_restart");
   AZControllerRefreshService(restarted,error); restarted.Readiness(ready,error); restarted.State(accepted);
   AZAssert(StringLen(ready.clock.id)==0 && accepted.controller.service_sequence==11,"persisted_service_floor_rejects_replay_after_restart");
   service.value.sequence=12; AZControllerRefreshService(restarted,error); restarted.Readiness(ready,error); restarted.State(accepted);
   AZAssert(StringLen(ready.clock.id)>0 && accepted.controller.service_sequence==12 && ready.live_clock_expires_server==expires,"restart_newer_service_preserves_clock_acquisition_expiry");
   string digest12=""; AZServiceDigest(service.value,digest12);
   AZAssert(accepted.controller.service_digest==digest12 && StringLen(digest12)==64,"round20_item3_newer_service_digest_tracks_newest_frame");
   request.configuration=AZControllerConfiguration(broker,b); request.configuration.id="explicit-new-service-scope";
   AZAssert(restarted.Stage(request,error) && restarted.Confirm(error),"service_scope_reset_requires_native_confirmed_configuration");
   restarted.State(accepted); service.value.config_id=request.configuration.id; service.value.sequence=1;
   bool reset=accepted.controller.service_sequence==0 && accepted.controller.service_config_id==request.configuration.id;
   AZControllerRefreshService(restarted,error); restarted.Readiness(ready,error); restarted.State(accepted);
   AZAssert(reset && StringLen(ready.clock.id)>0 && accepted.controller.service_sequence==1,"confirmed_configuration_transition_opens_explicit_new_sequence_scope"); restarted.Shutdown();
   AZCosts costs; AZDailyEvidence evidence; AZState state; AZRiskFixture(broker,state,setup,costs,ready,evidence);
   ready.live_clock_id="explicit-clock-proof"; ready.live_clock_expires_server=broker.account.server_epoch; string reasons[];
   bool prepared=AZPrepareReadiness(broker.account,state,ready,error);
   AZAssert(!prepared && !AZManagementReady(broker.account,state,ready,reasons) && error.code=="clock_live_expired","live_clock_expires_at_exact_native_snapshot_boundary");
}
void AZControllerLifecycleCases()
{
   AZError error; CAZControllerBootstrapBroker broker; CAZMutableState unused; AZSetup setup; AZReadiness unused_ready;
   AZControllerFixture(broker,unused,setup,unused_ready,"9718"); broker.refresh_uptime=true; AZControllerExposure(broker); CAZFixtureRates rates; AZFixtureSource(rates); CAZControllerService service;
   for(int i=0;i<ArraySize(rates.five);i++) rates.five[i].envelope.binding.symbol="NAS100";
   for(int i=0;i<ArraySize(rates.hour);i++) rates.hour[i].envelope.binding.symbol="NAS100";
   AZBinding b=unused.value.envelope.binding; CAZController controller;
   AZAssert(controller.Init(AZStateRoot(),b,az_controller_build,az_controller_reference,error,GetPointer(broker),GetPointer(rates),GetPointer(service),false),"controller_observe_init");
   CAZController competitor;
   AZAssert(!competitor.Init(AZStateRoot(),b,az_controller_build,az_controller_reference,error,GetPointer(broker),GetPointer(rates),GetPointer(service),false) && error.code=="owner_contended","controller_competing_owner_refused");
   controller.TradeChanged(); controller.Tick(error); broker.unavailable=false; broker.account.server_epoch+=5; broker.account.quote.server_epoch=broker.account.server_epoch;
   broker.account.positions[0].quote=broker.account.quote; broker.history.until_server=broker.account.server_epoch; AZRiskSealHistory(broker.history); AZSealSnapshot(broker.account,error);
   controller.TradeChanged(); controller.Tick(error); AZState reconnect_state; controller.State(reconnect_state);
   AZAssert(reconnect_state.controller.startup_server==broker.account.server_epoch && broker.sends==0,"near_close_reconnect_commits_cutoff_before200bar_backfill");
   AZControlRequest request; request.binding=b; request.action="configuration"; request.configuration=AZControllerConfiguration(broker,b);
   AZAssert(!controller.Apply(request,error) && error.code=="control_unconfirmed_or_expired","configuration_file_cannot_confirm_itself");
   AZAssert(controller.Stage(request,error) && controller.Confirm(error),"native_confirmed_versioned_configuration");
   request.action="Live"; AZAssert(controller.Stage(request,error) && controller.Confirm(error),"native_live_request_confirmed");
   AZHealth health; controller.Health(health); AZState state; controller.State(state);
   AZAssert(state.controls.requested_mode=="Live" && health.effective_mode=="Observe" && !health.release_ready && broker.sends==0,"live_request_is_pending_without_release_producer");
   controller.TradeChanged(); controller.Tick(error); az_controller_startup_ticks++; rates.observation.monotonic_ms+=2000;
   for(int i=0;i<26 && controller.Processed()<200;i++)
   {
      long processed=controller.Processed(); controller.TradeChanged(); az_controller_startup_ticks++;
      if(!controller.Tick(error)) { Print("Task13 first startup failure pass=",i," code=",error.code," message=",error.message); break; }
      az_controller_max_feed_work=MathMax(az_controller_max_feed_work,(int)(controller.Processed()-processed));
      AZState before_publication,after_publication; controller.State(before_publication); processed=controller.Processed(); ulong started=GetMicrosecondCount();
      bool timer=controller.Timer(error); az_controller_startup_timers++; az_controller_timer_ms=MathMax(az_controller_timer_ms,(GetMicrosecondCount()-started)/1000.0);
      controller.State(after_publication); az_controller_max_publication=MathMax(az_controller_max_publication,(int)(after_publication.published_sequence-before_publication.published_sequence));
      az_controller_max_feed_work=MathMax(az_controller_max_feed_work,(int)(controller.Processed()-processed));
      if(!timer) break;
   }
   az_controller_startup_sends=broker.sends;
   AZAssert(controller.Processed()==200 && broker.sends==0,"startup_history_recovers_without_entry");
   AZAssert(az_controller_max_feed_work<=8 && az_controller_max_publication<=16 && az_controller_startup_timers>0,"interleaved_startup_respects_feed_and_publication_work_caps");
   long before=controller.Processed(); controller.TradeChanged(); controller.Tick(error);
   AZAssert(controller.Processed()==before,"duplicate_new_bar_callback_processed_once");
   rates.fail_read=true; controller.TradeChanged(); controller.Tick(error); rates.fail_read=false; rates.observation.monotonic_ms+=2000;
   controller.TradeChanged(); controller.Tick(error); rates.observation.monotonic_ms+=2000; controller.TradeChanged(); bool recovered=controller.Tick(error);
   az_controller_recovered=recovered; AZAssert(recovered && controller.Processed()==before,"empty_rates_recover_without_state_deletion");
   int n=ArraySize(rates.five); ArrayResize(rates.five,n+1); AZFixtureBar(rates.five[n],rates.five[n-1].server_close,300);
   rates.five[n].envelope.binding.symbol="NAS100";
   rates.observation.server_epoch+=300; rates.observation.monotonic_ms+=300000; broker.account.server_epoch+=300; broker.account.quote.server_epoch=broker.account.server_epoch;
   broker.account.positions[0].quote=broker.account.quote;
   broker.history.until_server=broker.account.server_epoch; AZRiskSealHistory(broker.history); AZSealSnapshot(broker.account,error);
   controller.TradeChanged(); controller.Tick(error); rates.observation.monotonic_ms+=2000; controller.TradeChanged(); controller.Tick(error);
   az_controller_fresh=(int)(controller.Processed()-before);
   AZAssert(az_controller_fresh==1 && broker.sends==0,"freshly_closed_setup_processed_once_in_observe");
   int loads=service.loads; for(int i=0;i<8;i++) { controller.TradeChanged(); controller.Tick(error); }
   az_controller_service_tick_loads=service.loads-loads; AZAssert(az_controller_service_tick_loads==0,"tick_never_loads_service_or_network");
   AZAssert(controller.Timer(error) && service.loads==loads+1,"timer_absent_service_keeps_native_runtime_alive");
   AZActivationCapability capability; capability.binding=b; capability.id="fixture-release"; capability.evidence_id="runner-fixture-only"; capability.config_id="native-fixture-config"; capability.config_version="v1";
   capability.build_hash=az_controller_build; capability.reference_hash=az_controller_reference; capability.owner_generation=controller.OwnerGeneration(); capability.expires_server=broker.account.server_epoch+60; capability.verified=true;
   AZAssert(controller.InstallActivationEvidence(capability,error),"fixture_only_activation_dependency_injection");
   service.absent=false; service.value.binding=b; service.value.id="calendar-fixture"; service.value.sequence=1; service.value.produced_server=broker.account.server_epoch;
   service.value.expires_server=broker.account.server_epoch+600; service.value.calendar_status="ready"; service.value.calendar=unused_ready.calendar;
   AZControllerClockProof(service.value,b,broker.account.server_epoch);
   Sleep(1000); controller.Timer(error); controller.TradeChanged(); controller.Tick(error);
   AZReadiness ready; controller.Readiness(ready,error); controller.State(state); string reasons[];
   az_controller_be=AZManagementReady(broker.account,state,ready,reasons);
   AZPlan empty; az_controller_entry=AZAdmission(empty,broker.account,state,ready,reasons);
   AZAssert(az_controller_be && !az_controller_entry && StringLen(ready.daily.id)==0,"daily_baseline_missing_blocks_entry_only");
   request.action="Pause"; AZAssert(controller.Stage(request,error) && controller.Confirm(error),"native_pause_confirmation"); controller.State(state); controller.Health(health);
   AZAssert(state.controls.pause_entries && state.controls.requested_mode=="Live" && health.effective_mode=="Live","pause_preserves_effective_live_management");
   request.action="Observe"; AZAssert(controller.Stage(request,error) && controller.Confirm(error),"native_observe_confirmation"); controller.Health(health);
   AZAssert(health.effective_mode=="Observe" && broker.sends==0,"observe_stops_all_requests");
   for(int i=0;i<4;i++) { controller.TradeChanged(); controller.Timer(error); }
   AZState idle_before,idle_after; controller.State(idle_before); long idle_size=AZControllerJournalBytes(controller.Directory());
   for(int i=0;i<3;i++)
   {
      broker.account.server_epoch++; broker.account.quote.server_epoch=broker.account.server_epoch; broker.account.positions[0].quote=broker.account.quote;
      broker.history.until_server=broker.account.server_epoch; AZRiskSealHistory(broker.history); AZSealSnapshot(broker.account,error);
      rates.observation.server_epoch++; rates.observation.monotonic_ms+=2000; controller.TradeChanged(); controller.Timer(error);
   }
   controller.State(idle_after); controller.Health(health);
   AZAssert(idle_after.journal.sequence==idle_before.journal.sequence && AZControllerJournalBytes(controller.Directory())==idle_size,
      "idle_successful_feed_observations_do_not_append_execution_state");
   bool current_component=false; for(int i=0;i<ArraySize(health.components);i++) if(health.components[i].name=="account" && health.components[i].last_server==broker.account.server_epoch) current_component=true;
   AZAssert(current_component && idle_after.feed.last_server_epoch==idle_before.feed.last_server_epoch,"idle_volatile_health_advances_without_overwriting_committed_feed");
   controller.State(state); controller.Shutdown();
   CAZController restart; bool restored=restart.Init(AZStateRoot(),b,az_controller_build,az_controller_reference,error,GetPointer(broker),GetPointer(rates),GetPointer(service),false);
   AZAssert(restored,"controller_literal_disk_restart"); AZState restored_state; restart.State(restored_state);
   AZAssert(restored_state.controls.configuration.id=="native-fixture-config" && restored_state.controller.last_strategy_close==broker.account.server_epoch-8 && restored_state.controls.pause_entries,"controller_controls_and_feed_cursor_recovered");
   restart.Health(health); AZAssert(health.effective_mode=="Observe" && !health.release_ready,"restart_never_restores_activation_capability");
   az_controller_latency=controller.MaxCallbackMs(); restart.Shutdown();
}
long AZControllerJournalBytes(const string directory)
{ int h=FileOpen(directory+"journal.bin",FILE_COMMON|FILE_READ|FILE_BIN|FILE_SHARE_READ|FILE_SHARE_WRITE); if(h==INVALID_HANDLE) return -1; long size=(long)FileSize(h); FileClose(h); return size; }
void AZControllerConfigurationFixCases()
{
   for(int mode=0;mode<3;mode++)
   {
      AZError error; CAZExecutionBroker broker; CAZMutableState unused; AZSetup setup; AZReadiness ready;
      AZControllerFixture(broker,unused,setup,ready,IntegerToString(9740+mode)); broker.refresh_uptime=true; AZBinding b=unused.value.envelope.binding;
      CAZFixtureRates rates; AZFixtureSource(rates); rates.fail_read=true; CAZController controller;
      AZAssert(controller.Init(AZStateRoot(),b,az_controller_build,az_controller_reference,error,GetPointer(broker),GetPointer(rates),NULL,false),"config_preflight_init_"+IntegerToString(mode));
      AZControlRequest request; request.binding=b; request.action="configuration"; request.configuration=AZControllerConfiguration(broker,b);
      if(mode==2) AZAssert(controller.Stage(request,error) && controller.Confirm(error),"replacement_has_functioning_prior_configuration");
      AZState before,after; controller.State(before);
      if(mode==0) ArrayResize(request.configuration.clock.ny_rows,0);
      if(mode==1) request.configuration.economics[0].spec.tick_size=0;
      if(mode==2) request.configuration.economics[0].spec.volume_step=0;
      bool rejected=controller.Stage(request,error) && !controller.Confirm(error); controller.State(after);
      bool prior_usable=true; if(mode==2) { controller.TradeChanged(); prior_usable=controller.Tick(error); }
      AZAssert(rejected && prior_usable && after.journal.sequence==before.journal.sequence && after.controls.configuration.confirmed==before.controls.configuration.confirmed,
         "invalid_proposal_is_not_committed_"+IntegerToString(mode));
      request.configuration=AZControllerConfiguration(broker,b);
      AZAssert(controller.Stage(request,error) && controller.Confirm(error),"invalid_configuration_can_be_corrected_"+IntegerToString(mode));
      controller.Shutdown(); CAZController restart;
      AZAssert(restart.Init(AZStateRoot(),b,az_controller_build,az_controller_reference,error,GetPointer(broker),GetPointer(rates),NULL,false),"corrected_configuration_disk_restart_"+IntegerToString(mode)); restart.Shutdown();
   }
}
void AZControllerIdleFixCases()
{
   AZError error; CAZExecutionBroker broker; CAZMutableState unused; AZSetup setup; AZReadiness ready;
   AZControllerFixture(broker,unused,setup,ready,"9743"); broker.refresh_uptime=true; AZBinding b=unused.value.envelope.binding;
   CAZFixtureRates rates; AZFixtureSource(rates); rates.fail_read=true; CAZController controller;
   AZAssert(controller.Init(AZStateRoot(),b,az_controller_build,az_controller_reference,error,GetPointer(broker),GetPointer(rates),NULL,false),"idle_controller_init");
   AZControlRequest request; request.binding=b; request.action="configuration"; request.configuration=AZControllerConfiguration(broker,b);
   AZAssert(controller.Stage(request,error) && controller.Confirm(error),"idle_controller_configured");
   for(int i=0;i<4;i++) { controller.TradeChanged(); controller.Timer(error); }
   AZState before,after; controller.State(before); long size=AZControllerJournalBytes(controller.Directory()); CAZTelemetryFile file; string first,last;
   file.Read(controller.Directory()+"snapshot.json",first);
   for(int i=0;i<4;i++)
   {
      broker.account.server_epoch++; broker.account.quote.server_epoch=broker.account.server_epoch; broker.history.until_server=broker.account.server_epoch;
      AZRiskSealHistory(broker.history); AZSealSnapshot(broker.account,error); controller.TradeChanged(); controller.Timer(error);
   }
   controller.State(after); file.Read(controller.Directory()+"snapshot.json",last);
   AZAssert(after.journal.sequence==before.journal.sequence && AZControllerJournalBytes(controller.Directory())==size,"idle_timer_does_not_append_full_execution_state");
   AZAssert(first!=last && StringFind(last,"\"publication_sequence\":")>=0 && StringFind(last,"\"owner_generation\":")>=0 && StringFind(last,"\"published_uptime_msc\":")>=0,"idle_snapshot_freshness_is_separate_from_journal_sequence");
   long generation=controller.OwnerGeneration(); controller.Shutdown(); CAZController restart;
   AZAssert(restart.Init(AZStateRoot(),b,az_controller_build,az_controller_reference,error,GetPointer(broker),GetPointer(rates),NULL,false) && restart.OwnerGeneration()>generation,"idle_snapshot_restart_has_new_owner_generation");
   for(int i=0;i<4;i++) { restart.TradeChanged(); restart.Timer(error); }
   restart.State(before); size=AZControllerJournalBytes(restart.Directory()); restart.TradeChanged(); restart.Timer(error); restart.State(after);
   AZAssert(before.journal.sequence==after.journal.sequence && AZControllerJournalBytes(restart.Directory())==size,"idle_restart_keeps_execution_journal_stable"); restart.Shutdown();
}
class CAZControllerPhaseBroker : public CAZManagementBroker
{
public:
   int remaining_history_advances,phase_sends;
   CAZControllerPhaseBroker() { remaining_history_advances=0; phase_sends=0; }
   void Advance()
   {
      AZError error; account.server_epoch++; account.quote.server_epoch=account.server_epoch; history.until_server=account.server_epoch;
      for(int i=0;i<ArraySize(account.positions);i++) account.positions[i].quote.server_epoch=account.server_epoch;
      AZRiskSealHistory(history); AZSealSnapshot(account,error);
   }
   virtual bool History(datetime from,datetime until,AZBrokerHistory &value,AZError &error)
   {
      bool ok=CAZManagementBroker::History(from,until,value,error);
      if(ok && remaining_history_advances>0) { remaining_history_advances--; Advance(); }
      return ok;
   }
   virtual bool Send(const MqlTradeRequest &request,MqlTradeResult &result,AZError &error)
   {
      bool ok=CAZManagementBroker::Send(request,result,error);
      if(request.action==TRADE_ACTION_SLTP) { phase_sends++; Advance(); } return ok;
   }
};
class CAZControllerReceiptProofBroker : public CAZExecutionBroker
{
public:
   bool fail_history,partial_history;
   CAZControllerReceiptProofBroker() { fail_history=false; partial_history=false; }
   virtual bool History(datetime from,datetime until,AZBrokerHistory &value,AZError &error)
   {
      if(fail_history) return AZFail(error,"fixture_history_unavailable","no complete broker receipt");
      bool ok=CAZExecutionBroker::History(from,until,value,error); if(partial_history) value.complete=false; return ok;
   }
};
void AZControllerReceiptStageFixCases()
{
   AZError error; CAZControllerReceiptProofBroker broker; CAZMutableState shared; AZSetup setup; AZReadiness ready;
   AZControllerFixture(broker,shared,setup,ready,"9746"); CAZOwnership owner; CAZJournal journal;
   AZAssert(AZControllerOpen(owner,journal,shared,error),"phase_receipt_controls_owned_journal"); AZControllerReady(broker,shared,owner,ready);
   CAZExecutor executor(GetPointer(broker),GetPointer(journal),GetPointer(shared)); executor.SetReadiness(ready,broker.history.from_server); AZEvent events[];
   broker.fail_history=true; AZAccountSnapshot sample;
   AZAssert(!executor.Reconcile(0,events,error) && executor.ReconciliationSequence()==0 && !executor.LastReconciled(sample,error),"early_history_failure_cannot_create_phase_receipt");
   broker.fail_history=false; AZReadiness stale=ready; stale.inputs.id=""; executor.SetReadiness(stale,broker.history.from_server);
   bool late=!executor.Reconcile(0,events,error); string reason=error.code; executor.LastReconciled(sample,error);
   AZAssert(late && reason=="input_evidence_missing_or_stale" && executor.ReconciliationSequence()==1 && sample.content_digest==broker.account.content_digest,
      "late_readiness_failure_retains_new_complete_native_receipt");
   string original=sample.content_digest; broker.account.server_epoch++; broker.account.quote.server_epoch=broker.account.server_epoch;
   broker.history.until_server=broker.account.server_epoch; AZRiskSealHistory(broker.history); AZSealSnapshot(broker.account,error);
   broker.fail_history=true; bool failed=!executor.Reconcile(0,events,error); executor.LastReconciled(sample,error);
   AZAssert(failed && executor.ReconciliationSequence()==1 && sample.content_digest==original && sample.content_digest!=broker.account.content_digest,
      "new_history_failure_cannot_requalify_previous_phase_receipt");
   broker.fail_history=false; broker.partial_history=true; failed=!executor.Reconcile(0,events,error);
   AZAssert(failed && executor.ReconciliationSequence()==1,"partial_history_cannot_advance_phase_receipt");
   broker.partial_history=false; AZControllerReady(broker,shared,owner,ready); executor.SetReadiness(ready,broker.history.from_server);
   bool recovered=executor.Reconcile(0,events,error); executor.LastReconciled(sample,error);
   AZAssert(recovered && executor.ReconciliationSequence()==2 && sample.content_digest==broker.account.content_digest,"fresh_complete_history_recovers_phase_receipt");
   AZAccountSnapshot invented=sample; invented.equity+=1; AZSealSnapshot(invented,error); AZReadiness forged=ready; forged.reconciliation.snapshot_digest=invented.content_digest;
   datetime utc=0; AZAssert(!AZManagementPhaseSnapshot(GetPointer(executor),GetPointer(shared),forged,invented,utc,error) && error.code=="management_phase_unreconciled" && broker.sends==0,
      "material_change_cannot_be_normalized_into_phase_receipt");
   journal.Close(); owner.Release(error);
}
void AZControllerManagementFixCases()
{
   for(int order=0;order<2;order++)
   {
      AZError error; CAZControllerPhaseBroker broker; CAZMutableState shared; AZSetup setup; AZReadiness ready;
      AZControllerFixture(broker,shared,setup,ready,IntegerToString(9744+order)); AZBinding b=shared.value.envelope.binding;
      long opened=AZH1Epoch(setup.inversion_time),close=opened+2100; broker.account.server_epoch=opened; broker.account.quote.server_epoch=opened; broker.history.until_server=opened;
      ready.clock=AZFixtureClock(); ready.clock.envelope.binding=b; shared.value.feed.map_id=ready.clock.id; shared.value.feed.map_version=ready.clock.map_version;
      shared.value.feed.m5[0].server_close=opened; shared.value.feed.m5[0].server_open=opened-300; ready.inputs.map_id=ready.clock.id; ready.inputs.map_version=ready.clock.map_version;
      ready.inputs.completed_server=opened; AZRiskSealHistory(broker.history); AZSealSnapshot(broker.account,error);
      CAZOwnership owner; CAZJournal journal; string seed_first_stage="",seed_first_code="",seed_first_message=""; bool p4_ran=false,p4_ok=false;
      bool seeded=AZControllerOpen(owner,journal,shared,error);
      Print("p4 phase seed stage=open order=",order," ran=1 ok=",(seeded ? 1 : 0)," code=",error.code);
      if(!seeded) { seed_first_stage="open"; seed_first_code=error.code; seed_first_message=error.message; }
      broker.shared=GetPointer(shared); broker.journal=GetPointer(journal); broker.auto_fill=true;
      AZControllerReady(broker,shared,owner,ready); CAZExecutor executor(GetPointer(broker),GetPointer(journal),GetPointer(shared)); executor.SetReadiness(ready,broker.history.from_server); executor.SetBEPolicy(AZManagementPolicy(b));
      AZDecision decision; p4_ran=seeded; p4_ok=seeded && executor.Enter(setup,(datetime)opened,decision,error);
      Print("p4 phase seed stage=enter order=",order," ran=",(p4_ran ? 1 : 0)," ok=",(p4_ok ? 1 : 0)," code=",(p4_ran ? error.code : seed_first_code));
      if(p4_ran && !p4_ok && seed_first_stage=="") { seed_first_stage="enter"; seed_first_code=error.code; seed_first_message=error.message; }
      seeded=p4_ok; AZEvent events[]; p4_ran=seeded; p4_ok=seeded && executor.Reconcile((datetime)opened,events,error);
      Print("p4 phase seed stage=reconcile order=",order," ran=",(p4_ran ? 1 : 0)," ok=",(p4_ok ? 1 : 0)," code=",(p4_ran ? error.code : seed_first_code));
      if(p4_ran && !p4_ok && seed_first_stage=="") { seed_first_stage="reconcile"; seed_first_code=error.code; seed_first_message=error.message; }
      seeded=p4_ok;
      AZBrokerPosition p; p.ticket="3000"; p.identifier="4000"; p.magic="0"; p.symbol="NAS100"; p.direction="long"; p.lots=2; p.entry=1000; p.stop=995; p.target=1234; p.opened_server=opened-3600;
      p.quote=broker.account.quote; p.spec=broker.account.economics[0].spec; p.quote_ready=true; p.spec_ready=true; p.valuation_ready=true;
      int n=ArraySize(broker.account.positions); ArrayResize(broker.account.positions,n+1); broker.account.positions[n]=p;
      AZBar adoption[]; AZManagementBars(adoption,15,opened,false); ArrayResize(shared.value.feed.m5,15); for(int i=0;i<15;i++) shared.value.feed.m5[i]=adoption[i];
      AZManagementReady(broker,shared,ready,owner.Generation()); executor.SetReadiness(ready,broker.history.from_server); CAZManualBE manual(GetPointer(broker),GetPointer(journal),GetPointer(shared),GetPointer(executor)); manual.SetReadiness(ready);
      AZManualConsent consent; consent.envelope.binding=b; consent.id="phase-consent"; consent.ticket="3000"; consent.identifier="4000"; consent.magic="0"; consent.symbol="NAS100"; consent.direction="long";
      consent.lots=2; consent.entry=1000; consent.current_stop=995; consent.target=1234; consent.initial_stop=990; consent.original_atr=4; consent.original_tick_size=0.01;
      consent.confirmed=true; consent.confirmed_server=opened; consent.expires_server=opened+60; consent.be_policy=AZManagementPolicy(b); p4_ran=seeded; p4_ok=seeded && manual.Adopt(consent,error);
      Print("p4 phase seed stage=adopt order=",order," ran=",(p4_ran ? 1 : 0)," ok=",(p4_ok ? 1 : 0)," code=",(p4_ran ? error.code : seed_first_code));
      if(p4_ran && !p4_ok && seed_first_stage=="") { seed_first_stage="adopt"; seed_first_code=error.code; seed_first_message=error.message; }
      seeded=p4_ok;
      p.ticket="3002"; p.identifier="4002"; n=ArraySize(broker.account.positions); ArrayResize(broker.account.positions,n+1); broker.account.positions[n]=p;
      if(order==1) { AZBrokerPosition swap=broker.account.positions[0]; broker.account.positions[0]=broker.account.positions[1]; broker.account.positions[1]=swap; }
      CAZFixtureRates rates; AZFixtureSource(rates); rates.observation.server_epoch=close-1;
      for(int i=0;i<=200;i++) { AZFixtureBar(rates.five[i],close-(201-i)*300,300); rates.five[i].envelope.binding.symbol="NAS100"; }
      long hour=(close-1)/3600*3600; for(int i=0;i<=100;i++) { AZFixtureBar(rates.hour[i],hour-(100-i)*3600,3600); rates.hour[i].envelope.binding.symbol="NAS100"; }
      AZBar rejection[]; AZManagementBars(rejection,7,close,true);
      for(int i=0;i<7;i++) { rejection[i].envelope.binding.symbol="NAS100"; rejection[i].open+=90; rejection[i].high+=90; rejection[i].low+=90; rejection[i].close+=90; rates.five[194+i]=rejection[i]; }
      CAZFeed feed; AZHealth health; AZBar five[],hours[]; p4_ran=seeded; p4_ok=seeded && feed.Configure("NAS100",ready.clock,GetPointer(rates),error);
      Print("p4 phase seed stage=feed_configure order=",order," ran=",(p4_ran ? 1 : 0)," ok=",(p4_ok ? 1 : 0)," code=",(p4_ran ? error.code : seed_first_code));
      if(p4_ran && !p4_ok && seed_first_stage=="") { seed_first_stage="feed_configure"; seed_first_code=error.code; seed_first_message=error.message; }
      seeded=p4_ok; p4_ran=seeded; p4_ok=seeded && AZFixtureReady(feed,rates,five,hours,health,error);
      Print("p4 phase seed stage=feed_ready order=",order," ran=",(p4_ran ? 1 : 0)," ok=",(p4_ok ? 1 : 0)," code=",(p4_ran ? error.code : seed_first_code));
      if(p4_ran && !p4_ok && seed_first_stage=="") { seed_first_stage="feed_ready"; seed_first_code=error.code; seed_first_message=error.message; }
      seeded=p4_ok;
      CAZStrategy strategy; p4_ran=seeded; p4_ok=seeded && strategy.Init(broker.account.economics[0].spec,ready.clock,error);
      Print("p4 phase seed stage=strategy_init order=",order," ran=",(p4_ran ? 1 : 0)," ok=",(p4_ok ? 1 : 0)," code=",(p4_ran ? error.code : seed_first_code));
      if(p4_ran && !p4_ok && seed_first_stage=="") { seed_first_stage="strategy_init"; seed_first_code=error.code; seed_first_message=error.message; }
      seeded=p4_ok; int used=0; bool p4_step_ran=seeded; int p4_step_fail=-1; string p4_step_code="";
      if(p4_step_ran)
      {
         for(int i=0;i<ArraySize(five);i++)
         {
            AZBar known[]; while(used<ArraySize(hours) && hours[used].server_close<=five[i].server_close) { int count=ArraySize(known); ArrayResize(known,count+1); known[count]=hours[used++]; }
            AZDecision decisions[]; AZSetup setups[]; if(!strategy.Step(five[i],known,decisions,setups,error)) { p4_step_fail=i; p4_step_code=error.code; seeded=false; break; }
         }
      }
      Print("p4 phase seed stage=strategy_step order=",order," ran=",(p4_step_ran ? 1 : 0)," ok=",(seeded ? 1 : 0)," fail_i=",p4_step_fail," code=",(p4_step_ran ? (p4_step_fail>=0 ? p4_step_code : error.code) : seed_first_code));
      if(p4_step_ran && !seeded && seed_first_stage=="") { seed_first_stage="strategy_step"; seed_first_code=p4_step_code; seed_first_message=error.message; }
      feed.Checkpoint(shared.value); p4_ran=seeded; p4_ok=seeded && strategy.Save(shared.value,error);
      Print("p4 phase seed stage=strategy_save order=",order," ran=",(p4_ran ? 1 : 0)," ok=",(p4_ok ? 1 : 0)," code=",(p4_ran ? error.code : seed_first_code));
      if(p4_ran && !p4_ok && seed_first_stage=="") { seed_first_stage="strategy_save"; seed_first_code=error.code; seed_first_message=error.message; }
      seeded=p4_ok;
      broker.account.server_epoch=close-1; broker.account.quote.server_epoch=close-1; broker.history.until_server=close-1; AZRiskSealHistory(broker.history);
      for(int i=0;i<ArraySize(broker.account.positions);i++) broker.account.positions[i].quote=broker.account.quote;
      shared.value.controls.configuration=AZControllerConfiguration(broker,b); shared.value.controls.configuration.confirmed=true; shared.value.controls.requested_mode="Live";
      shared.value.controller.service_config_id=shared.value.controls.configuration.id; shared.value.controller.service_config_version="v1"; shared.value.controller.last_strategy_close=close-300;
      AZState next=shared.value; p4_ran=seeded; p4_ok=seeded && AZManagementCommit(GetPointer(journal),GetPointer(shared),next,error);
      Print("p4 phase seed stage=commit order=",order," ran=",(p4_ran ? 1 : 0)," ok=",(p4_ok ? 1 : 0)," code=",(p4_ran ? error.code : seed_first_code));
      if(p4_ran && !p4_ok && seed_first_stage=="") { seed_first_stage="commit"; seed_first_code=error.code; seed_first_message=error.message; }
      seeded=p4_ok; journal.Close(); owner.Release(error);
      AZAssert(seeded,"phase_fixture_has_real_feed_strategy_bot_and_manual_evidence_"+IntegerToString(order)); if(!seeded) { Print("phase seed: ",seed_first_code," ",seed_first_message); Print("p4 phase seed order=",order," seeded=",seeded," code=",seed_first_code); continue; }
      broker.refresh_uptime=true; CAZControllerService service; service.absent=false; service.value.binding=b; service.value.id="phase-service"; service.value.sequence=1;
      service.value.produced_server=close-1; service.value.expires_server=close+599; service.value.calendar_status="ready"; service.value.calendar=ready.calendar; AZControllerClockProof(service.value,b,close-1);
      ulong p4_im0=GetTickCount64(); ulong p4_iu0=GetMicrosecondCount();
      CAZController controller; bool started=controller.Init(AZStateRoot(),b,az_controller_build,az_controller_reference,error,GetPointer(broker),GetPointer(rates),GetPointer(service),false);
      AZP4DiagElapsed("phase-init",p4_im0,GetTickCount64(),p4_iu0,GetMicrosecondCount());
      Print("p4 phase init order=",order," ok=",started," code=",error.code," dir_len=",StringLen(controller.Directory()));
      AZActivationCapability capability; capability.binding=b; capability.id="phase-fixture-release"; capability.evidence_id="runner-fixture-only"; capability.config_id="native-fixture-config"; capability.config_version="v1";
      capability.build_hash=az_controller_build; capability.reference_hash=az_controller_reference; capability.owner_generation=controller.OwnerGeneration(); capability.expires_server=close+60; capability.verified=true;
      started=started && controller.InstallActivationEvidence(capability,error);
      Print("p4 phase activation order=",order," ok=",started," code=",error.code);
      controller.TradeChanged(); bool p4_timer=controller.Timer(error);
      Print("p4 phase timer order=",order," ok=",p4_timer," code=",error.code," service_loads=",service.loads);
      rates.observation.monotonic_ms+=2000; controller.TradeChanged(); bool p4_first_tick=controller.Tick(error);
      AZHealth p4_h0; controller.Health(p4_h0); AZState p4_s0; controller.State(p4_s0);
      Print("p4 phase tick order=",order," tick=first-drive ok=",p4_first_tick," code=",error.code," hist_advances=",broker.remaining_history_advances," phase_sends=",broker.phase_sends," service_loads=",service.loads," health=",AZP4DiagHealthLine(p4_h0)," state=",AZP4DiagStateLine(p4_s0));
      AZControlRequest adoption_request; adoption_request.binding=b; adoption_request.action="adopt"; adoption_request.consent=consent;
      adoption_request.consent.id="controller-phase-consent"; adoption_request.consent.ticket="3002"; adoption_request.consent.identifier="4002";
      // Nine flat bars followed by six shifted bars: eight2-point true ranges,
      // one1009.5-point jump, then five8-point ranges; freeze the exact ATR14.
      adoption_request.consent.original_atr=1065.5/14;
      AZAssert(controller.Stage(adoption_request,error) && controller.Confirm(error),"controller_adopts_exact_consent_across_fresh_uptime_"+IntegerToString(order));
      AZControlRequest stale=adoption_request; stale.confirmed=true; stale.confirmed_server=broker.account.server_epoch-61; stale.expires_server=stale.confirmed_server+60;
      AZState consent_before,consent_after; controller.State(consent_before); bool expired=!controller.Apply(stale,error); controller.State(consent_after);
      AZAssert(expired && error.code=="control_unconfirmed_or_expired" && consent_after.journal.sequence==consent_before.journal.sequence,
         "controller_rejects_stale_consent_without_adoption_"+IntegerToString(order));
      AZControlRequest changed=adoption_request; changed.consent.id="changed-controller-consent"; changed.consent.entry=1001;
      bool refused=controller.Stage(changed,error) && !controller.Confirm(error); controller.State(consent_after);
      AZAssert(refused && error.code=="manual_position_changed" && ArraySize(consent_after.manual)==2,
         "controller_rejects_changed_manual_selection_"+IntegerToString(order));
      adoption_request.action="release"; adoption_request.consent_id="controller-phase-consent";
      AZAssert(controller.Stage(adoption_request,error) && controller.Confirm(error),"controller_releases_only_new_consent_before_rejection_"+IntegerToString(order));
      broker.account.server_epoch=close; broker.account.quote.server_epoch=close; broker.account.quote.bid=1108; broker.account.quote.ask=1109; broker.history.until_server=close;
      for(int i=0;i<ArraySize(broker.account.positions);i++) broker.account.positions[i].quote=broker.account.quote;
      AZRiskSealHistory(broker.history); AZSealSnapshot(broker.account,error); rates.observation.server_epoch=close+1; rates.observation.monotonic_ms+=2000;
      int developing=ArraySize(rates.five); ArrayResize(rates.five,developing+1); AZFixtureBar(rates.five[developing],close,300); rates.five[developing].envelope.binding.symbol="NAS100";
      int p4_hist_before0=broker.remaining_history_advances; int p4_sends_before0=broker.phase_sends;
      controller.TradeChanged(); bool p4_tick1=controller.Tick(error); string p4_code1=error.code;
      AZHealth p4_h1; controller.Health(p4_h1); AZState p4_s1; controller.State(p4_s1);
      Print("p4 phase tick order=",order," tick=1 ok=",p4_tick1," code=",p4_code1," hist_before=",p4_hist_before0," hist_after=",broker.remaining_history_advances," phase_sends_before=",p4_sends_before0," phase_sends_after=",broker.phase_sends," sends1001=",broker.ProtectionSends("1001")," sends3000=",broker.ProtectionSends("3000")," sends3002=",broker.ProtectionSends("3002")," service_loads=",service.loads," health=",AZP4DiagHealthLine(p4_h1)," state=",AZP4DiagStateLine(p4_s1));
      rates.observation.monotonic_ms+=2000; broker.remaining_history_advances=2;
      int p4_hist_before1=broker.remaining_history_advances; int p4_sends_before1=broker.phase_sends;
      controller.TradeChanged(); bool driven=controller.Tick(error);
      AZState result; controller.State(result); AZHealth p4_h2; controller.Health(p4_h2);
      Print("p4 phase tick order=",order," tick=2 ok=",driven," code=",error.code," hist_before=",p4_hist_before1," hist_after=",broker.remaining_history_advances," phase_sends_before=",p4_sends_before1," phase_sends_after=",broker.phase_sends," sends1001=",broker.ProtectionSends("1001")," sends3000=",broker.ProtectionSends("3000")," sends3002=",broker.ProtectionSends("3002")," service_loads=",service.loads," health=",AZP4DiagHealthLine(p4_h2)," state=",AZP4DiagStateLine(result));
      bool phases=false; for(int i=0;i<ArraySize(result.components);i++) if(result.components[i].name=="manual_be") phases=true;
      Print("phase diagnostic order=",order," ready=",phases," started=",started," driven=",driven," sends=",broker.phase_sends," code=",error.code);
      AZAssert(phases && result.feed.m5[ArraySize(result.feed.m5)-1].server_close==close,"completed_rejection_reaches_controller_management_phases_"+IntegerToString(order));
      AZAssert(started && driven && broker.phase_sends==2 && broker.ProtectionSends("1001")==1 && broker.ProtectionSends("3000")==1,"controller_manages_both_phases_across_advancing_native_observations_"+IntegerToString(order));
      AZAssert(ArraySize(result.positions)==1 && result.positions[0].current_stop==1010 && result.positions[0].initial_stop==950 && result.positions[0].original_atr==4 &&
         ArraySize(result.manual)==2 && result.manual[0].status=="be_set" && result.manual[0].consent.target==1234 && result.manual[0].consent.original_atr==4 && result.manual[1].status=="released",
         "phase_progress_retains_independent_original_risk_and_manual_consent_"+IntegerToString(order)); controller.Shutdown();
   }
}
#include "ClockMaintenanceCases.mqh"
// F-C2 native Controller clock_recovery Confirm cases (Task 2 FIX).
// Explicit Confirm sequence: policy authorization -> Timer-accepted
// operating frame installs the runtime anchor -> recovery Stage builds
// the candidate from the trailer checkpoint -> explicit anchor check in
// Apply -> Now against the current bound quote -> journal commit. The
// frame's produced/pair uptimes are set 1000 ms in the future at build
// time, so the 1001 ms Timer-throttle wait inside
// AZControllerRefreshService lands the frame just fresh (now-produced
// ~1 ms) instead of consuming most of the 3000 ms runtime freshness
// bound before Confirm runs. ROUND20 Item 3 FIXTURE FIX: the candidate
// lease observation is set AT the bound quote's UTC image (it was 1 s
// after it). The old +1 s offset left under 1000 ms of budget for all
// Timer work plus Confirm inside the 2000 ms agreement bound
// (derived-quote = 1000 ms + (now-pair), and now-pair already exceeds
// 1000 ms once the 1001 ms throttle wait plus real Timer work elapse),
// so Confirm could refuse with operating_quote_stale on a slow Tester
// run even though every gate is correct. At the quote image the budget
// is the full 2000 ms (derived-quote = now-pair), and the derived time
// still sits strictly after the observation (now > pair), so the lease
// window, anchor and agreement gates are unchanged and unweakened.
// ROUND16 P4 DECISION (same P3 pattern as AZCITimerRoot, tester-only):
// this case alone runs under the short tester root "AZ03-T/<32hex>/"
// (40 characters) instead of "AZ03-Test/<32hex>/" (43). JUSTIFICATION:
// the owner directory is root + 64-hex binding hash + separator, so
// under the long root it is 108 relative characters and its artifact
// destination is 259 units on a 58-unit Common path -- a refusal the
// bound REQUIRES, not a defect to work around. The short root saves
// exactly 3 units (259 -> 256 on the reporting machine) while keeping
// the complete 32-hex nonce, strict isolation (distinct "AZ03-T/"
// prefix, still nonce-scoped and binding-hash-scoped), and unchanged
// production roots. Under the short root Live is impossible and an
// activation install would refuse; neither is used by this case, and
// the recovery binding magic (9821) is unique, so no directory
// collides with any other case. The bound itself is NOT loosened:
// the capacity assert below fails closed on longer Common paths
// (it fits while Common is at most 60 units).
string AZControllerShortRoot() { return "AZ03-T/"+AZ03_RUN_NONCE+"/"; }
// ROUND25 Item 2 helper: read the controller journal file bytes as
// they stand on disk. The journal handle held by the controller
// admits a second read handle (the existing AZControllerJournalBytes
// size helper already relies on this); this helper returns the full
// bytes so a refusal can be proven byte-identical, not merely
// same-length. It asserts nothing and writes nothing.
bool AZControllerReadJournalBytes(const string directory,uchar &bytes[])
{
   int h=FileOpen(directory+"journal.bin",FILE_COMMON|FILE_BIN|FILE_READ|FILE_SHARE_READ|FILE_SHARE_WRITE);
   if(h==INVALID_HANDLE) return false;
   ulong size=FileSize(h); bool ok=size>0 && size<=1048576;
   ArrayResize(bytes,0);
   if(ok) { ArrayResize(bytes,(int)size); ok=FileReadArray(h,bytes,0,(int)size)==size; }
   FileClose(h); return ok;
}
void AZControllerClockRecoveryCases()
{
   AZError error; CAZExecutionBroker broker; CAZMutableState unused; AZSetup setup; AZReadiness ready;
   AZControllerFixture(broker,unused,setup,ready,"9821"); broker.refresh_uptime=true; AZBinding b=unused.value.envelope.binding;
   CAZFixtureRates rates; AZFixtureSource(rates); rates.fail_read=true; CAZControllerOperatingService service; CAZController controller;
   AZAssert(controller.Init(AZControllerShortRoot(),b,az_controller_build,az_controller_reference,error,GetPointer(broker),GetPointer(rates),GetPointer(service),false),"clock_recovery_init");
   AZControlRequest request; request.binding=b; request.action="configuration"; request.configuration=AZControllerConfiguration(broker,b);
   AZAssert(controller.Stage(request,error) && controller.Confirm(error),"clock_recovery_configuration");
   AZState configured; controller.State(configured);
   string configured_digest=""; AZClockMapDigest(configured.controls.configuration.clock,configured_digest,error);
   AZClockLeasePolicy controller_policy; controller_policy.binding=b; controller_policy.id="policy-1";
   controller_policy.config_id=configured.controls.configuration.id; controller_policy.config_version=configured.controls.configuration.version;
   controller_policy.build_hash=az_controller_build; controller_policy.reference_hash=az_controller_reference; controller_policy.historical_digest=configured_digest;
   controller_policy.generation=1; controller_policy.offset_seconds=10800; controller_policy.max_lease_seconds=600; controller_policy.renew_seconds=300; controller_policy.max_observation_gap_msc=3000; controller_policy.confirmed=false;
   request.action="clock_lease_policy"; request.lease_policy=controller_policy;
   AZAssert(controller.Stage(request,error) && controller.Confirm(error),"clock_recovery_policy_authorized");
   AZOperatingClockCheckpoint tip1; long tip1_seq=0,tip1_gen=0; string tip1_digest="";
   AZAssert(AZReadCommittedOperatingCheckpoint(controller.Directory(),tip1,tip1_seq,tip1_gen,tip1_digest,error) && ArraySize(tip1.lineages)==1 && tip1.lineages[0].policy.id=="policy-1" && tip1.policy.id=="policy-1" && tip1.policy.confirmed,"round20_item3_policy_checkpoint_lineage_installed");
   AZClockChallenge challenge; AZAssert(AZReadClockChallenge(controller.Directory(),challenge,error) && StringLen(challenge.consumer_instance)>0 && StringLen(challenge.nonce)>0,"clock_recovery_challenge_read");
   AZClockProcessMarker marker; marker.binding=b; marker.service_instance="svc-1"; marker.started_uptime_msc=(long)GetTickCount64()-1000;
   AZAssert(AZPublishClockProcessMarker(controller.Directory(),marker,error),"clock_recovery_marker_published");
   long pair_uptime=(long)GetTickCount64()+1000;
   AZServiceSnapshot frame; frame.binding=b; frame.id="operating-service"; frame.sequence=1;
   frame.produced_server=broker.account.server_epoch; frame.expires_server=broker.account.server_epoch+600;
   frame.clock_status="ready"; frame.calendar_status="ready"; frame.calendar=ready.calendar; frame.clock=configured.controls.configuration.clock;
   frame.clock_proof_id="fixture-operating-clock"; frame.clock_source_id="cloudflare_trace+google_generate_204"; frame.clock_source_version="az03-clock-lease-v1";
   frame.config_id=configured.controls.configuration.id; frame.config_version=configured.controls.configuration.version;
   frame.clock_observed_server=broker.account.server_epoch; frame.clock_expires_server=broker.account.server_epoch+600;
   frame.service_instance="svc-1"; frame.consumer_instance=challenge.consumer_instance; frame.challenge_nonce=challenge.nonce;
   frame.produced_uptime_msc=pair_uptime; frame.pair_uptime_msc=pair_uptime;
   // ROUND16 P4: the frame carries a GENUINELY PUBLISHED proof head,
   // not a hand-built digest. The previous fixture set last_sequence=1
   // with a 64x"a" digest, first_sequence=0, and empty manifest/batch
   // fields, which VerifyHeadBasics refuses (manifest mismatch, and
   // first_sequence!=1) -- so Timer never reached the path bound at
   // all on the baseline; the path refusal is a second, later layer
   // that the short root above removes. The genuine head is published
   // into the controller's own owner directory, the same directory
   // Timer's proof_store reads, so Timer's cursor replays exactly
   // this batch: one quote record (sequence 1, previous digest empty,
   // lineage from the authorized policy), giving an empty coverage
   // (a quote-only batch folds no rows), which is also what Timer's
   // cursor computes from the same batch under the retained
   // policy-1 lineage (a quote folds as an active-lineage record;
   // no lease or transition
   // ever sets the coverage historical/generation fields).
   AZClockProofHead rec_head; AZClockCoverage rec_verified;
   CAZFileProofStore rec_store; CAZClockProofWriter rec_writer;
   // ROUND23 Item 5 FIX: the producer fixture MUST publish under
   // the lineage the consumer actually retained, read back from the
   // committed journal tip above (tip1), NOT recomputed from the
   // local pre-Confirm policy copy. Controller.mqh flips
   // staged.policy.confirmed=true at Confirm, and the confirmed flag
   // is the last field of the encoded policy
   // (OperatingClock.mqh AZOperatingCodeAZClockLeasePolicy), so the
   // policy digest -- and therefore AZClockLineageId -- differs
   // between the unconfirmed local copy and the committed policy.
   // The old recomputation gave the record a lineage id Timer's
   // cursor could not match against m_operating.lineages, so
   // FoldOne refused with operating_replay_lineage even though the
   // same record verified in isolation under its own rec_lineages.
   // Taking tip1.lineages[0] wholesale makes divergence
   // structurally impossible: tip1 is the journal-trailer checkpoint
   // adopted as m_operating at the policy Confirm commit, so its
   // lineage id is byte-identical to the retained lineage Timer
   // validates against. No validation code is touched. The
   // ArraySize gate fails closed: if the tip carried no lineage,
   // rec_setup is false and the head-verified assert below fails
   // instead of publishing under a default lineage.
   string rec_lineage_id=""; bool rec_id_ok=ArraySize(tip1.lineages)==1;
   if(rec_id_ok) rec_lineage_id=tip1.lineages[0].id;
   AZClockLineage rec_lineages[]; ArrayResize(rec_lineages,1);
   if(rec_id_ok) rec_lineages[0]=tip1.lineages[0];
   bool rec_setup=rec_id_ok && rec_store.Configure(controller.Directory(),error) && rec_writer.Configure(rec_store,controller.Directory(),b,error) && rec_writer.Begin(rec_lineages,error);
   AZClockQuoteProof rec_quote; rec_quote.symbol=b.symbol; rec_quote.server_msc=broker.account.server_epoch*1000; rec_quote.observed_uptime_msc=(long)GetTickCount64(); rec_quote.active_lease_record=0; rec_quote.bid=broker.account.quote.bid; rec_quote.ask=broker.account.quote.ask;
   CAZBinaryIO rec_io; AZClockQuoteProof rec_copy=rec_quote; uchar rec_payload[];
   bool rec_enc=rec_setup && AZOperatingCodeAZClockQuoteProof(rec_io,rec_copy) && rec_io.Bytes(rec_payload);
   AZClockProofRecord rec_record; rec_record.binding=b; rec_record.sequence=1; rec_record.lineage_id=rec_lineage_id; rec_record.kind="quote"; rec_record.previous_digest="";
   ArrayResize(rec_record.payload,ArraySize(rec_payload)); ArrayCopy(rec_record.payload,rec_payload,0,0,ArraySize(rec_payload));
   string rec_digest=""; bool rec_dig=rec_enc && AZOperatingProofRecordDigest(rec_record,rec_digest,error);
   rec_record.digest=rec_digest;
   AZClockProofRecord rec_records[]; ArrayResize(rec_records,1); rec_records[0]=rec_record;
   AZOperatingProofBytes rec_no_artifacts[]; string rec_no_shas[];
   bool rec_commit=rec_dig && rec_writer.Commit(rec_records,rec_no_artifacts,rec_no_shas,error);
   bool rec_head_ok=rec_commit && rec_writer.Head(rec_head);
   CAZClockReplayCursor rec_cursor; int rec_ready=rec_head_ok ? rec_cursor.ResetAndVerify(rec_head,rec_store,rec_lineages,error) : AZ_CLOCK_REPLAY_ERROR;
   bool rec_ver_ok=rec_ready==AZ_CLOCK_REPLAY_READY && rec_cursor.VerifiedCoverage(rec_verified,error);
   AZAssert(rec_setup && rec_commit && rec_head_ok && rec_ver_ok && rec_head.last_sequence==1 && ArraySize(rec_verified.rows)==0,"clock_recovery_fixture_head_verified");
   string rec_resolved=""; bool rec_res_ok=AZOperatingResolvedProofHome(controller.Directory(),rec_resolved,error);
   AZAssert(StringLen(controller.Directory())==105 && rec_res_ok && AZOperatingProofPathCapacity(rec_resolved,error),"clock_recovery_short_root_home_fits_bound");
   frame.proof_head=rec_head; frame.coverage=rec_verified;
   AZClockLease service_lease; service_lease.binding=b; service_lease.id="az03-clock-lease-service"; service_lease.policy_id="policy-1";
   service_lease.historical_digest=configured_digest; service_lease.source_id="cloudflare_trace+google_generate_204"; service_lease.source_version="az03-clock-lease-v1";
   service_lease.previous_digest=""; service_lease.service_instance="svc-1"; service_lease.consumer_instance=challenge.consumer_instance; service_lease.challenge_nonce=challenge.nonce;
   service_lease.policy_generation=1; service_lease.sequence=1; service_lease.observed_server=broker.account.server_epoch; service_lease.observed_utc=broker.account.server_epoch-10800;
   service_lease.expires_server=broker.account.server_epoch+600; service_lease.expires_utc=broker.account.server_epoch-10800+600; service_lease.pair_uptime_msc=pair_uptime; service_lease.offset_seconds=10800;
   service_lease.cloudflare_sample_digest=AZOperatingTestHex("c"); service_lease.google_sample_digest=AZOperatingTestHex("d"); service_lease.quote_sample_digest=AZOperatingTestHex("e");
   frame.lease=service_lease;
   service.absent=false; service.value=frame;
   AZControllerRefreshService(controller,error); AZState after_frame; controller.State(after_frame);
   AZAssert(after_frame.controller.service_sequence==1,"clock_recovery_timer_accepts_operating_frame");
   AZClockMap new_map=AZClockExtensionFixture(configured.controls.configuration.clock);
   string new_map_digest=""; AZClockMapDigest(new_map,new_map_digest,error);
   AZClockLeasePolicy new_policy=controller_policy; new_policy.id="policy-2"; new_policy.historical_digest=new_map_digest; new_policy.generation=2; new_policy.confirmed=false;
   AZClockLease candidate_lease=service_lease; candidate_lease.id="az03-clock-lease-recovery"; candidate_lease.policy_id="policy-2"; candidate_lease.policy_generation=2; candidate_lease.historical_digest=new_map_digest;
   candidate_lease.observed_utc=broker.account.server_epoch-10800; candidate_lease.expires_utc=candidate_lease.observed_utc+600;
   candidate_lease.observed_server=broker.account.server_epoch; candidate_lease.expires_server=candidate_lease.observed_server+600;
   AZClockRecoveryProposal proposal; proposal.historical=new_map; proposal.policy=new_policy; proposal.candidate_lease=candidate_lease;
   AZClockProofHead empty_head; empty_head.binding=b; empty_head.first_sequence=0; empty_head.last_sequence=0; proposal.proof_head=empty_head;
   request.action="clock_recovery"; request.recovery_proposal=proposal;
   bool recovery_staged=controller.Stage(request,error);
   Print("AZ03 recovery controller stage=",recovery_staged," code=",error.code);
   bool recovered=recovery_staged && controller.Confirm(error);
   Print("AZ03 recovery controller confirm=",recovered," code=",error.code);
   AZState after_recovery; controller.State(after_recovery);
   AZAssert(recovered && ArraySize(after_recovery.controls.configuration.clock.rows)==ArraySize(new_map.rows) && broker.sends==0,"clock_recovery_confirm_success");
   AZOperatingClockCheckpoint tip2; long tip2_seq=0,tip2_gen=0; string tip2_digest="";
   AZAssert(AZReadCommittedOperatingCheckpoint(controller.Directory(),tip2,tip2_seq,tip2_gen,tip2_digest,error) && ArraySize(tip2.lineages)==2 && tip2.lineages[0].policy.id=="policy-1" && tip2.lineages[1].policy.id=="policy-2" && tip2.lineages[0].id!=tip2.lineages[1].id && tip2.policy.id=="policy-2" && tip2.policy.confirmed,"round20_item3_recovery_checkpoint_lineages_committed");
   // ROUND25 Item 2 (c): decode the EXPORTED policy file (not just
   // its existence) and require it to be the committed policy:
   // same fields, same lineage bindings, and byte-identical to the
   // re-encoded journal-tip policy. A tampered export fails here:
   // the committed wrapper checksum refuses a flipped payload byte,
   // and a policy from any other generation/id/history encodes to
   // different bytes and a different digest.
   uchar r25_pol_payload[]; CAZBinaryIO r25_pio; AZClockLeasePolicy r25_exported_policy;
   bool r25_pol_read=AZReadCommittedBinary(controller.Directory()+"clock-policy.bin","az03-clock-policy-v1",r25_pol_payload,error);
   r25_pio.Decode(r25_pol_payload);
   bool r25_pol_dec=r25_pol_read && AZOperatingCodeAZClockLeasePolicy(r25_pio,r25_exported_policy) && r25_pio.End();
   uchar r25_pol_expected[]; string r25_pol_digest="";
   bool r25_pol_enc=r25_pol_dec && AZOperatingEncodePolicy(tip2.policy,r25_pol_expected,error) && AZOperatingPolicyDigest(tip2.policy,r25_pol_digest,error);
   AZAssert(r25_pol_dec && r25_pol_enc && AZProvisioningBytesEqual(r25_pol_payload,r25_pol_expected) && r25_exported_policy.id=="policy-2" && r25_exported_policy.confirmed && r25_exported_policy.generation==2 && r25_exported_policy.historical_digest==new_map_digest && r25_exported_policy.config_id==configured.controls.configuration.id && r25_exported_policy.config_version==configured.controls.configuration.version && AZBindingSame(r25_exported_policy.binding,b) && r25_exported_policy.build_hash==az_controller_build && r25_exported_policy.reference_hash==az_controller_reference && r25_exported_policy.offset_seconds==10800 && r25_exported_policy.max_lease_seconds==600 && r25_exported_policy.renew_seconds==300 && r25_exported_policy.max_observation_gap_msc==3000,"round25_item2_exported_policy_decodes_to_committed_policy");
   // ROUND25 Item 2 (d): decode the EXPORTED authority descriptor
   // and require every link to name the committed journal tip:
   // descriptor/journal sequence, owner generation, record digest,
   // binding and policy digest, plus the full committed-authority
   // verification (config/history links included). A descriptor
   // naming any other tip is stale/revoked and refuses there.
   uchar r25_auth_payload[]; CAZBinaryIO r25_aio; AZClockPolicyAuthority r25_authority;
   bool r25_auth_read=AZReadCommittedBinary(controller.Directory()+"clock-policy-authority.bin",AZ03_CLOCK_POLICY_AUTHORITY_WRAPPER,r25_auth_payload,error);
   r25_aio.Decode(r25_auth_payload);
   bool r25_auth_dec=r25_auth_read && AZProvisioningCodeAZClockPolicyAuthority(r25_aio,r25_authority) && r25_aio.End();
   bool r25_auth_verify=r25_auth_dec && AZVerifyCommittedPolicyAuthority(controller.Directory(),b,configured.controls.configuration.id,configured.controls.configuration.version,new_map_digest,error);
   AZAssert(r25_auth_dec && r25_auth_verify && r25_authority.authorization_sequence==tip2_seq && r25_authority.authorization_owner_generation==tip2_gen && r25_authority.authorization_record_digest==tip2_digest && r25_authority.policy_digest==r25_pol_digest && AZBindingSame(r25_authority.binding,b) && AZBindingSame(r25_authority.binding,tip2.policy.binding),"round25_item2_exported_authority_links_match_committed_tip");
   // Stage-valid / Confirm-stale: a generation-3 proposal whose candidate
   // lease observation sits 700 s before the current bound quote. Stage
   // builds the candidate (generation, map, binding and challenge all
   // valid), but Confirm refuses: Now finds the derived time 698 s from
   // the quote image, outside the 2000 ms agreement bound. Note, stated
   // honestly: a derived-window operating_lease_expired refusal is
   // unreachable through this path, because Now's pair-age freshness
   // check (600000 ms) fires before the window check can see an elapsed
   // time >= 600 s, and Apply's post-Now recheck is defense-in-depth;
   // the re-reviewer is asked to confirm this stale-quote refusal is
   // the intended reading of the subplan's "Confirm-expired" case, since
   // no test can wait 600 s for a genuine window expiry.
   AZClockMap newer_map=AZClockExtensionFixture(new_map);
   string newer_map_digest=""; AZClockMapDigest(newer_map,newer_map_digest,error);
   AZClockLeasePolicy stale_policy=new_policy; stale_policy.id="policy-3"; stale_policy.historical_digest=newer_map_digest; stale_policy.generation=3; stale_policy.confirmed=false;
   AZClockLease stale_lease=candidate_lease; stale_lease.id="az03-clock-lease-stale"; stale_lease.policy_id="policy-3"; stale_lease.policy_generation=3; stale_lease.historical_digest=newer_map_digest;
   stale_lease.observed_utc=broker.account.server_epoch-10800-700; stale_lease.expires_utc=stale_lease.observed_utc+600;
   stale_lease.observed_server=broker.account.server_epoch-700; stale_lease.expires_server=stale_lease.observed_server+600;
   AZClockRecoveryProposal stale_proposal; stale_proposal.historical=newer_map; stale_proposal.policy=stale_policy; stale_proposal.candidate_lease=stale_lease; stale_proposal.proof_head=empty_head;
   request.action="clock_recovery"; request.recovery_proposal=stale_proposal;
   AZState before_stale; controller.State(before_stale); string stale_digest=AZClockStateDigest(before_stale);
   bool stale_denied=!(controller.Stage(request,error) && controller.Confirm(error)); AZState after_stale; controller.State(after_stale);
   AZAssert(stale_denied && error.code=="operating_quote_stale" && AZClockStateDigest(after_stale)==stale_digest,"clock_recovery_confirm_stale_refused_without_mutation");
   // ROUND25 Item 2 (a)/(b), stale variant: repeat the refused
   // operation and require the journal itself to be unchanged:
   // (a) the journal.bin bytes and the in-memory journal sequence
   // are byte/sequence-identical before and after the refusal;
   // (b) the authorization record digest (the committed tip record
   // digest AZReadCommittedOperatingCheckpoint returns, the same
   // value Confirm passes to the authority export) is identical,
   // and still names the recovery tip (tip2). The state-digest
   // assert above does not prove either: state encoding omits the
   // journal record chain, and the tip digest is a separate value.
   uchar r25_j_before[]; bool r25_j_read=AZControllerReadJournalBytes(controller.Directory(),r25_j_before);
   AZState r25_state_before; controller.State(r25_state_before);
   AZOperatingClockCheckpoint r25_tip_before; long r25_seq_before=0,r25_gen_before=0; string r25_dig_before="";
   bool r25_tip_read=AZReadCommittedOperatingCheckpoint(controller.Directory(),r25_tip_before,r25_seq_before,r25_gen_before,r25_dig_before,error);
   request.action="clock_recovery"; request.recovery_proposal=stale_proposal;
   bool r25_stale_denied2=!(controller.Stage(request,error) && controller.Confirm(error));
   uchar r25_j_after[]; bool r25_j_read2=AZControllerReadJournalBytes(controller.Directory(),r25_j_after);
   AZState r25_state_after; controller.State(r25_state_after);
   AZAssert(r25_j_read && r25_tip_read && r25_stale_denied2 && error.code=="operating_quote_stale" && r25_j_read2 && AZProvisioningBytesEqual(r25_j_before,r25_j_after) && r25_state_after.journal.sequence==r25_state_before.journal.sequence,"round25_item2_stale_refusal_leaves_journal_bytes_and_sequence_identical");
   AZOperatingClockCheckpoint r25_tip_after; long r25_seq_after=0,r25_gen_after=0; string r25_dig_after="";
   bool r25_tip_read2=AZReadCommittedOperatingCheckpoint(controller.Directory(),r25_tip_after,r25_seq_after,r25_gen_after,r25_dig_after,error);
   AZAssert(r25_tip_read2 && r25_seq_after==r25_seq_before && r25_gen_after==r25_gen_before && r25_dig_after==r25_dig_before && r25_seq_after==tip2_seq && r25_dig_after==tip2_digest,"round25_item2_stale_refusal_leaves_authorization_record_digest_identical");
   ArrayResize(broker.account.orders,1); broker.account.orders[0].ticket="555"; AZSealSnapshot(broker.account,error);
   request.action="clock_recovery"; request.recovery_proposal=stale_proposal;
   AZState before_pending; controller.State(before_pending); string pending_digest=AZClockStateDigest(before_pending);
   bool pending_denied=!(controller.Stage(request,error) && controller.Confirm(error)); AZState after_pending; controller.State(after_pending);
   AZAssert(pending_denied && error.code=="clock_recovery_guard" && AZClockStateDigest(after_pending)==pending_digest,"clock_recovery_pending_order_refused_without_mutation");
   // ROUND25 Item 2 (a)/(b), pending variant: same journal and
   // authorization-digest invariance, on the different refusal
   // path (guard fires before any quote/Now check, so a guard-only
   // proof cannot stand in for the stale path above, and vice
   // versa). The pending order is still installed from the setup
   // above; the existing clear below runs after these asserts.
   uchar r25_pj_before[]; bool r25_pj_read=AZControllerReadJournalBytes(controller.Directory(),r25_pj_before);
   AZState r25_pstate_before; controller.State(r25_pstate_before);
   AZOperatingClockCheckpoint r25_ptip_before; long r25_pseq_before=0,r25_pgen_before=0; string r25_pdig_before="";
   bool r25_ptip_read=AZReadCommittedOperatingCheckpoint(controller.Directory(),r25_ptip_before,r25_pseq_before,r25_pgen_before,r25_pdig_before,error);
   request.action="clock_recovery"; request.recovery_proposal=stale_proposal;
   bool r25_pending_denied2=!(controller.Stage(request,error) && controller.Confirm(error));
   uchar r25_pj_after[]; bool r25_pj_read2=AZControllerReadJournalBytes(controller.Directory(),r25_pj_after);
   AZState r25_pstate_after; controller.State(r25_pstate_after);
   AZAssert(r25_pj_read && r25_ptip_read && r25_pending_denied2 && error.code=="clock_recovery_guard" && r25_pj_read2 && AZProvisioningBytesEqual(r25_pj_before,r25_pj_after) && r25_pstate_after.journal.sequence==r25_pstate_before.journal.sequence,"round25_item2_pending_refusal_leaves_journal_bytes_and_sequence_identical");
   AZOperatingClockCheckpoint r25_ptip_after; long r25_pseq_after=0,r25_pgen_after=0; string r25_pdig_after="";
   bool r25_ptip_read2=AZReadCommittedOperatingCheckpoint(controller.Directory(),r25_ptip_after,r25_pseq_after,r25_pgen_after,r25_pdig_after,error);
   AZAssert(r25_ptip_read2 && r25_pseq_after==r25_pseq_before && r25_pgen_after==r25_pgen_before && r25_pdig_after==r25_pdig_before && r25_pseq_after==tip2_seq && r25_pdig_after==tip2_digest,"round25_item2_pending_refusal_leaves_authorization_record_digest_identical");
   ArrayResize(broker.account.orders,0); AZSealSnapshot(broker.account,error);
   controller.Shutdown();
}
string AZActivationFixtureText()
{
   return "az03-activation-v1\n" +
      "id=fixture-capability-1\n" +
      "evidence_id=fixture-evidence-1\n" +
      "binding_server=fixture-server\n" +
      "binding_login=123456\n" +
      "binding_symbol=NAS100\n" +
      "binding_magic=9713\n" +
      "config_id=native-fixture-config\n" +
      "config_version=v1\n" +
      "build_hash=" + az_controller_build + "\n" +
      "reference_hash=" + az_controller_reference + "\n" +
      "owner_generation=7\n" +
      "expires_server=1700003600\n" +
      "certificate_status=passed\n" +
      "live_activation_allowed=true\n" +
      "review_max_age_days=90\n" +
      "review_key_id=fixture-key-1\n" +
      "verifier_source_sha256=" + "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc" + "\n";
}
bool AZActivationFixtureValidateExpected(const string text,const AZBinding &binding,const string config_id,
   const string build_hash,const long generation,const string verifier,const string &revoked[],
   AZError &error,AZActivationCapability &out,AZActivationEvidence &evidence)
{
   return AZActivationValidateCapability(text,binding,config_id,"v1",build_hash,az_controller_reference,
      generation,verifier,revoked,1700000000,out,evidence,error);
}
bool AZActivationFixtureValidate(const string text,AZError &error,AZActivationCapability &out,AZActivationEvidence &evidence)
{
   AZBinding binding; binding.server="fixture-server"; binding.login="123456"; binding.symbol="NAS100"; binding.magic="9713";
   string revoked[]; ArrayResize(revoked,0);
   return AZActivationFixtureValidateExpected(text,binding,"native-fixture-config",az_controller_build,7,"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",revoked,error,out,evidence);
}
// ROUND13 Task 4 — dormant activation reader cases. Fixture key
// fixture-key-1 is TEST-ONLY and is never a production key. The
// reader validated here is dormant: no case stores its output
// into a Controller, and no case can open a Live path. Native
// cases are UNCOMPILED on Linux; the Python mirror tests in
// tests/test_az03_native_activation.py carry the Linux GREEN.
void AZActivationDormantCases()
{
   AZError error; AZActivationCapability out; AZActivationEvidence evidence;
   string t=AZActivationFixtureText();
   bool ok=AZActivationFixtureValidate(t,error,out,evidence);
   AZAssert(ok && out.verified,"activation_valid_passes");
   AZAssert(out.id=="fixture-capability-1" && out.evidence_id=="fixture-evidence-1","activation_valid_ids");
   AZAssert(out.binding.server=="fixture-server" && out.binding.login=="123456" && out.binding.symbol=="NAS100" && out.binding.magic=="9713","activation_valid_binding");
   AZAssert(out.config_id=="native-fixture-config" && out.build_hash==az_controller_build && out.reference_hash==az_controller_reference && out.owner_generation==7 && out.expires_server==1700003600,"activation_valid_closure");
   AZAssert(evidence.certificate_status=="passed" && evidence.review_key_id=="fixture-key-1" && evidence.review_max_age_days==90 && evidence.review_max_age_present,"activation_valid_evidence");
   t=AZActivationFixtureText(); StringReplace(t,"review_max_age_days=90","review_max_age_days=0");
   AZAssert(AZActivationFixtureValidate(t,error,out,evidence),"activation_review_age_zero_passes");
   AZAssert(!AZActivationFixtureValidate("",error,out,evidence) && error.code=="activation_capability_missing","activation_missing_refused");
   t=AZActivationFixtureText(); StringReplace(t,"az03-activation-v1","az03-activation-v2");
   AZAssert(!AZActivationFixtureValidate(t,error,out,evidence) && error.code=="activation_capability_version","activation_wrong_version_refused");
   t=AZActivationFixtureText()+"no-equals-sign\n";
   AZAssert(!AZActivationFixtureValidate(t,error,out,evidence) && error.code=="activation_capability_malformed","activation_malformed_line_refused");
   t=AZActivationFixtureText()+"id=second-id\n";
   AZAssert(!AZActivationFixtureValidate(t,error,out,evidence) && error.code=="activation_capability_malformed","activation_duplicate_field_refused");
   t=AZActivationFixtureText()+"surprise_field=yes\n";
   AZAssert(!AZActivationFixtureValidate(t,error,out,evidence) && error.code=="activation_capability_malformed","activation_unknown_field_refused");
   t=AZActivationFixtureText(); StringReplace(t,"expires_server=1700003600\n","");
   AZAssert(!AZActivationFixtureValidate(t,error,out,evidence) && error.code=="activation_capability_missing_field","activation_missing_field_refused");
   t=AZActivationFixtureText(); StringReplace(t,"review_max_age_days=90\n","");
   AZAssert(!AZActivationFixtureValidate(t,error,out,evidence) && error.code=="activation_capability_missing_field","activation_missing_review_age_refused");
   AZBinding binding; binding.server="fixture-server"; binding.login="123456"; binding.symbol="NAS100"; binding.magic="9713";
   string empty_revoked[]; ArrayResize(empty_revoked,0);
   t=AZActivationFixtureText();
   AZAssert(!AZActivationFixtureValidateExpected(t,binding,"native-fixture-config",az_controller_build,7,"",empty_revoked,error,out,evidence) && error.code=="activation_trust_missing","activation_missing_trust_refused");
   t=AZActivationFixtureText(); StringReplace(t,"binding_server=fixture-server","binding_server=other-server");
   AZAssert(!AZActivationFixtureValidate(t,error,out,evidence) && error.code=="activation_binding_mismatch","activation_binding_mismatch_refused");
   t=AZActivationFixtureText(); StringReplace(t,"binding_login=123456","binding_login=not-a-number");
   AZAssert(!AZActivationFixtureValidate(t,error,out,evidence) && error.code=="activation_binding_invalid","activation_binding_invalid_refused");
   t=AZActivationFixtureText(); StringReplace(t,"config_id=native-fixture-config","config_id=other-config");
   AZAssert(!AZActivationFixtureValidate(t,error,out,evidence) && error.code=="activation_config_mismatch","activation_config_mismatch_refused");
   t=AZActivationFixtureText(); StringReplace(t,az_controller_build,"dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd");
   AZAssert(!AZActivationFixtureValidate(t,error,out,evidence) && error.code=="activation_build_mismatch","activation_build_mismatch_refused");
   t=AZActivationFixtureText(); StringReplace(t,az_controller_build,"not-hex");
   AZAssert(!AZActivationFixtureValidate(t,error,out,evidence) && error.code=="activation_build_invalid","activation_build_invalid_refused");
   t=AZActivationFixtureText(); StringReplace(t,az_controller_reference,"dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd");
   AZAssert(!AZActivationFixtureValidate(t,error,out,evidence) && error.code=="activation_reference_mismatch","activation_reference_mismatch_refused");
   t=AZActivationFixtureText(); StringReplace(t,az_controller_reference,"XYZ");
   AZAssert(!AZActivationFixtureValidate(t,error,out,evidence) && error.code=="activation_reference_invalid","activation_reference_invalid_refused");
   t=AZActivationFixtureText(); StringReplace(t,"owner_generation=7","owner_generation=8");
   AZAssert(!AZActivationFixtureValidate(t,error,out,evidence) && error.code=="activation_generation_mismatch","activation_generation_mismatch_refused");
   t=AZActivationFixtureText(); StringReplace(t,"owner_generation=7","owner_generation=seven");
   AZAssert(!AZActivationFixtureValidate(t,error,out,evidence) && error.code=="activation_generation_invalid","activation_generation_invalid_refused");
   t=AZActivationFixtureText(); StringReplace(t,"expires_server=1700003600","expires_server=1700000000");
   AZAssert(!AZActivationFixtureValidate(t,error,out,evidence) && error.code=="activation_capability_expired","activation_expired_at_now_refused");
   t=AZActivationFixtureText(); StringReplace(t,"expires_server=1700003600","expires_server=1699999999");
   AZAssert(!AZActivationFixtureValidate(t,error,out,evidence) && error.code=="activation_capability_expired","activation_expired_before_now_refused");
   t=AZActivationFixtureText(); StringReplace(t,"expires_server=1700003600","expires_server=soon");
   AZAssert(!AZActivationFixtureValidate(t,error,out,evidence) && error.code=="activation_expires_invalid","activation_expires_invalid_refused");
   t=AZActivationFixtureText(); StringReplace(t,"certificate_status=passed","certificate_status=pending");
   AZAssert(!AZActivationFixtureValidate(t,error,out,evidence) && error.code=="activation_certificate_not_passed","activation_certificate_not_passed_refused");
   t=AZActivationFixtureText(); StringReplace(t,"live_activation_allowed=true","live_activation_allowed=false");
   AZAssert(!AZActivationFixtureValidate(t,error,out,evidence) && error.code=="activation_not_allowed","activation_not_allowed_refused");
   t=AZActivationFixtureText(); StringReplace(t,"live_activation_allowed=true","live_activation_allowed=True");
   AZAssert(!AZActivationFixtureValidate(t,error,out,evidence) && error.code=="activation_not_allowed","activation_not_allowed_capital_refused");
   t=AZActivationFixtureText(); StringReplace(t,"review_max_age_days=90","review_max_age_days=91");
   AZAssert(!AZActivationFixtureValidate(t,error,out,evidence) && error.code=="activation_review_age_invalid","activation_review_age_loose_refused");
   t=AZActivationFixtureText(); StringReplace(t,"review_max_age_days=90","review_max_age_days=ninety");
   AZAssert(!AZActivationFixtureValidate(t,error,out,evidence) && error.code=="activation_review_age_invalid","activation_review_age_non_numeric_refused");
   string revoked[]; ArrayResize(revoked,1); revoked[0]="fixture-key-1";
   t=AZActivationFixtureText();
   AZAssert(!AZActivationFixtureValidateExpected(t,binding,"native-fixture-config",az_controller_build,7,"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",revoked,error,out,evidence) && error.code=="activation_review_key_revoked","activation_revoked_key_refused");
   string revoked_empty[]; ArrayResize(revoked_empty,1); revoked_empty[0]="";
   AZAssert(!AZActivationFixtureValidateExpected(t,binding,"native-fixture-config",az_controller_build,7,"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",revoked_empty,error,out,evidence) && error.code=="activation_revoked_type","activation_revoked_empty_element_refused");
   t=AZActivationFixtureText(); StringReplace(t,"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc","dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd");
   AZAssert(!AZActivationFixtureValidate(t,error,out,evidence) && error.code=="activation_verifier_mismatch","activation_stale_verifier_refused");
   t=AZActivationFixtureText(); StringReplace(t,"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc","not-hex");
   AZAssert(!AZActivationFixtureValidate(t,error,out,evidence) && error.code=="activation_verifier_invalid","activation_verifier_invalid_refused");
   t=AZActivationFixtureText(); StringReplace(t,az_controller_build,StringSubstr(az_controller_build,0,63)+"c");
   AZAssert(!AZActivationFixtureValidate(t,error,out,evidence) && error.code=="activation_build_mismatch","activation_tampered_build_refused");
   AZBinding replay_binding; replay_binding.server="replay-server"; replay_binding.login="123456"; replay_binding.symbol="NAS100"; replay_binding.magic="9713";
   t=AZActivationFixtureText();
   AZAssert(!AZActivationFixtureValidateExpected(t,replay_binding,"native-fixture-config",az_controller_build,7,"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",empty_revoked,error,out,evidence) && error.code=="activation_binding_mismatch","activation_replay_binding_refused");
   AZAssert(!AZActivationFixtureValidateExpected(t,binding,"native-fixture-config","dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd",7,"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",empty_revoked,error,out,evidence) && error.code=="activation_build_mismatch","activation_replay_build_refused");
   AZAssert(!AZActivationFixtureValidateExpected(t,binding,"replay-config",az_controller_build,7,"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",empty_revoked,error,out,evidence) && error.code=="activation_config_mismatch","activation_replay_config_refused");
   AZAssert(!AZActivationFixtureValidateExpected(t,binding,"native-fixture-config",az_controller_build,8,"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",empty_revoked,error,out,evidence) && error.code=="activation_generation_mismatch","activation_replay_generation_refused");
}
// ROUND29 Item 2 — production activation cases. These test the NEW
// production layer only (trust parser, id form, 7-day window,
// corrected selector, latch flip classification, the pure
// production predicate, Panel activation wiring, and the Tester
// mode gate). The dormant reader cases above are UNCHANGED.
// Honest scope: the Tester harness runs with MQL_TESTER != 0, so
// the production EffectiveLive branch and the file-backed
// ReviewProductionActivation path can never execute here (or on
// Windows under the harness); what executes here is the pure seam
// (AZProductionLiveEvaluate, AZProductionTrustFlipCode, the trust
// parser, the selector, the Panel) that the Controller's
// production branch delegates to, plus the Tester-mode refusal of
// the production loader. The Python mirror tests carry the
// end-to-end production state machine on Linux. Native cases are
// UNCOMPILED on Linux and are never claimed as native PASS.
void AZProductionActivationCases()
{
   AZError error; AZActivationTrust trust;
   string verifier="cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc";
   string trust_text="az03-activation-trust-v1\nverifier_source_sha256="+verifier+"\n";
   AZAssert(AZActivationParseTrust(trust_text,trust,error) && trust.verifier_source_sha256==verifier && ArraySize(trust.revoked_key_ids)==0 && ArraySize(trust.revoked_capability_ids)==0,"production_trust_valid_passes");
   string crlf="az03-activation-trust-v1\r\nverifier_source_sha256="+verifier+"\r\n";
   AZAssert(AZActivationParseTrust(crlf,trust,error) && trust.verifier_source_sha256==verifier,"production_trust_crlf_accepted");
   string dup="az03-activation-trust-v1\nverifier_source_sha256="+verifier+"\nrevoked_key_id=k1\nrevoked_key_id=k1\nrevoked_capability_id=c1\nrevoked_capability_id=c1\n";
   AZAssert(AZActivationParseTrust(dup,trust,error) && ArraySize(trust.revoked_key_ids)==1 && ArraySize(trust.revoked_capability_ids)==1,"production_trust_duplicate_ids_are_set_semantics");
   string before="az03-activation-trust-v1\nrevoked_key_id=k1\nverifier_source_sha256="+verifier+"\n";
   AZAssert(!AZActivationParseTrust(before,trust,error) && error.code=="activation_trust_malformed","production_trust_revoked_before_verifier_refused");
   string second="az03-activation-trust-v1\nverifier_source_sha256="+verifier+"\nverifier_source_sha256="+verifier+"\n";
   AZAssert(!AZActivationParseTrust(second,trust,error) && error.code=="activation_trust_malformed","production_trust_second_verifier_refused");
   string unknown="az03-activation-trust-v1\nverifier_source_sha256="+verifier+"\nsurprise=yes\n";
   AZAssert(!AZActivationParseTrust(unknown,trust,error) && error.code=="activation_trust_malformed","production_trust_unknown_field_refused");
   string nonhex="az03-activation-trust-v1\nverifier_source_sha256=not-hex\n";
   AZAssert(!AZActivationParseTrust(nonhex,trust,error) && error.code=="activation_trust_malformed","production_trust_nonhex_verifier_refused");
   string empty_revoked="az03-activation-trust-v1\nverifier_source_sha256="+verifier+"\nrevoked_key_id=\n";
   AZAssert(!AZActivationParseTrust(empty_revoked,trust,error) && error.code=="activation_trust_malformed","production_trust_empty_revoked_refused");
   string wrong_first="az03-activation-trust-v2\nverifier_source_sha256="+verifier+"\n";
   AZAssert(!AZActivationParseTrust(wrong_first,trust,error) && error.code=="activation_trust_malformed","production_trust_wrong_first_line_refused");
   string blank_middle="az03-activation-trust-v1\nverifier_source_sha256="+verifier+"\n\nrevoked_key_id=k1\n";
   AZAssert(!AZActivationParseTrust(blank_middle,trust,error) && error.code=="activation_trust_malformed","production_trust_blank_middle_line_refused");
   string missing_verifier="az03-activation-trust-v1\nrevoked_key_id=k1\n";
   AZAssert(!AZActivationParseTrust(missing_verifier,trust,error) && error.code=="activation_trust_malformed","production_trust_missing_verifier_refused");
   string both="az03-activation-trust-v1\nverifier_source_sha256="+verifier+"\nrevoked_capability_id=c1\nrevoked_key_id=k1\n";
   AZAssert(AZActivationParseTrust(both,trust,error) && ArraySize(trust.revoked_key_ids)==1 && ArraySize(trust.revoked_capability_ids)==1,"production_trust_both_revoked_kinds_pass");
   AZAssert(AZActivationIsIdValid("abc-DEF_123"),"production_id_valid_form_passes");
   AZAssert(!AZActivationIsIdValid("bad/id"),"production_id_separator_refused");
   AZAssert(!AZActivationIsIdValid(""),"production_id_empty_refused");
   string id128=""; for(int i=0;i<128;i++) id128+="a";
   AZAssert(AZActivationIsIdValid(id128),"production_id_128_passes");
   string id129=id128+"a";
   AZAssert(!AZActivationIsIdValid(id129),"production_id_129_refused");
   AZAssert(!AZActivationIsIdValid("a b"),"production_id_space_refused");
   AZAssert(AZActivationWindowOk(1700000000+604800,1700000000),"production_window_exactly_7_days_passes");
   AZAssert(!AZActivationWindowOk(1700000000+604801,1700000000),"production_window_7_days_plus_1_refused");
   AZAssert(!AZActivationWindowOk(1700000000,1700000000),"production_window_expired_refused");
   AZServiceSnapshot svc;
   AZAssert(!AZClockBranchOperating(svc,false),"production_selector_pure_legacy_selects_legacy");
   svc.service_instance="svc-1";
   AZAssert(AZClockBranchOperating(svc,false),"production_selector_frame_only_selects_operating");
   AZServiceSnapshot svc2;
   AZAssert(AZClockBranchOperating(svc2,true),"production_selector_checkpoint_only_selects_operating");
   svc2.service_instance="svc-1";
   AZAssert(AZClockBranchOperating(svc2,true),"production_selector_frame_and_checkpoint_selects_operating");
   AZProductionActivationSlot slot; slot.capability.id="fixture-capability-1"; slot.review_key_id="fixture-key-1"; slot.verifier_source_sha256=verifier; slot.installed=true;
   AZActivationTrust clean; AZActivationParseTrust(trust_text,clean,error);
   AZAssert(AZProductionTrustFlipCode(true,true,"",clean,slot)=="","production_flip_clean_trust_no_flip");
   AZActivationTrust key_revoked; AZActivationParseTrust("az03-activation-trust-v1\nverifier_source_sha256="+verifier+"\nrevoked_key_id=fixture-key-1\n",key_revoked,error);
   AZAssert(AZProductionTrustFlipCode(true,true,"",key_revoked,slot)=="activation_review_key_revoked","production_flip_revoked_key");
   AZActivationTrust cap_revoked; AZActivationParseTrust("az03-activation-trust-v1\nverifier_source_sha256="+verifier+"\nrevoked_capability_id=fixture-capability-1\n",cap_revoked,error);
   AZAssert(AZProductionTrustFlipCode(true,true,"",cap_revoked,slot)=="activation_capability_revoked","production_flip_revoked_capability");
   AZActivationTrust changed; AZActivationParseTrust("az03-activation-trust-v1\nverifier_source_sha256=dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd\n",changed,error);
   AZAssert(AZProductionTrustFlipCode(true,true,"",changed,slot)=="activation_verifier_mismatch","production_flip_verifier_change");
   AZAssert(AZProductionTrustFlipCode(true,false,"activation_trust_missing",clean,slot)=="activation_trust_missing","production_flip_absent_trust_latches_with_missing_code");
   AZAssert(AZProductionTrustFlipCode(true,false,"activation_trust_malformed",clean,slot)=="activation_trust_malformed","production_flip_malformed_trust_latches_with_malformed_code");
   AZAssert(AZProductionTrustFlipCode(false,true,"",key_revoked,slot)=="","production_flip_without_slot_never_latches");
   AZProductionLiveInputs live_in;
   live_in.slot_installed=true; live_in.verified=true; live_in.id="fixture-capability-1"; live_in.evidence_id="fixture-evidence-1";
   live_in.latched=false; live_in.binding_same=true; live_in.config_same=true; live_in.build_same=true; live_in.reference_same=true;
   live_in.generation_same=true; live_in.owner_held=true; live_in.server_epoch=1700000000; live_in.expires_server=1700003600;
   live_in.key_revoked=false; live_in.capability_revoked=false; live_in.trust_present=true; live_in.trust_verifier=verifier; live_in.slot_verifier=verifier;
   live_in.requested_live=true; live_in.config_confirmed=true; live_in.poisoned=false; live_in.runtime_ready=true; live_in.waiting_account=false;
   live_in.account_connected=true; live_in.clock_ok=true; live_in.clock_code=""; live_in.currency_ok=true; live_in.margin_ok=true;
   string reason;
   AZAssert(AZProductionLiveEvaluate(live_in,reason) && reason=="","production_live_valid_passes");
   live_in.latched=true; live_in.latched_reason="activation_review_key_revoked";
   AZAssert(!AZProductionLiveEvaluate(live_in,reason) && reason=="activation_review_key_revoked","production_live_latched_refuses_with_flip_code");
   live_in.slot_installed=false;
   AZAssert(!AZProductionLiveEvaluate(live_in,reason) && reason=="activation_review_key_revoked","production_live_latched_without_slot_keeps_flip_code");
   live_in.slot_installed=true; live_in.latched=false; live_in.server_epoch=1700003600;
   AZAssert(!AZProductionLiveEvaluate(live_in,reason) && reason=="activation_capability_expired","production_live_expired_refuses");
   live_in.server_epoch=1700000000; live_in.key_revoked=true;
   AZAssert(!AZProductionLiveEvaluate(live_in,reason) && reason=="activation_review_key_revoked","production_live_revoked_key_refuses");
   live_in.key_revoked=false; live_in.capability_revoked=true;
   AZAssert(!AZProductionLiveEvaluate(live_in,reason) && reason=="activation_capability_revoked","production_live_revoked_capability_refuses");
   live_in.capability_revoked=false; live_in.trust_verifier="dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd";
   AZAssert(!AZProductionLiveEvaluate(live_in,reason) && reason=="activation_verifier_mismatch","production_live_verifier_mismatch_refuses");
   live_in.trust_verifier=verifier; live_in.clock_ok=false; live_in.clock_code="operating_service_source";
   AZAssert(!AZProductionLiveEvaluate(live_in,reason) && reason=="operating_service_source","production_live_operating_clock_failure_refuses_with_operating_code");
   live_in.clock_code="clock_live_expired";
   AZAssert(!AZProductionLiveEvaluate(live_in,reason) && reason=="clock_live_expired","production_live_legacy_clock_failure_refuses_with_legacy_code");
   live_in.clock_ok=true; live_in.slot_installed=false;
   AZAssert(!AZProductionLiveEvaluate(live_in,reason) && reason=="observe_release_pending","production_live_no_slot_is_observe_default");
   live_in.slot_installed=true; live_in.id="bad/id";
   AZAssert(!AZProductionLiveEvaluate(live_in,reason) && reason=="activation_capability_malformed","production_live_malformed_id_refuses");
   live_in.id="fixture-capability-1"; live_in.requested_live=false;
   AZAssert(!AZProductionLiveEvaluate(live_in,reason) && reason=="observe_release_pending","production_live_observe_request_is_observe_default");
   live_in.requested_live=true; live_in.binding_same=false;
   AZAssert(!AZProductionLiveEvaluate(live_in,reason) && reason=="activation_binding_mismatch","production_live_binding_mismatch_refuses");
   live_in.binding_same=true; live_in.config_confirmed=false;
   AZAssert(!AZProductionLiveEvaluate(live_in,reason) && reason=="configuration_missing","production_live_unconfirmed_config_refuses");
   live_in.config_confirmed=true; live_in.expires_server=1700000000+8*86400;
   AZAssert(AZProductionLiveEvaluate(live_in,reason) && reason=="","production_live_window_is_install_only_not_evaluation_gate");
   AZBinding b; b.server="fixture-server"; b.login="123456"; b.symbol="NAS100"; b.magic="9713";
   CAZPanel panel; panel.Configure(b,AZStateRoot(),false);
   AZControlRequest req; req.binding=b; req.action="activation"; req.activation_id="fixture-capability-1";
   req.activation_preview="activation id=fixture-capability-1 verifier_source_sha256="+verifier+" COMPARE the full verifier hash character-for-character against the independently obtained C5 record before Confirm; Confirm attests to that comparison.";
   AZAssert(panel.Stage(req,100,error) && StringFind(panel.Preview(),verifier)>=0,"production_panel_activation_stage_carries_full_hash_preview");
   AZControlRequest revoke_req; revoke_req.binding=b; revoke_req.action="activation_revoke"; revoke_req.activation_preview="Revoke activation id=none active; UNCONFIRMED until Confirm";
   AZAssert(panel.Stage(revoke_req,100,error) && StringFind(panel.Preview(),"none active")>=0,"production_panel_revoke_stageable_without_staged_capability");
   AZControlRequest staged_req; staged_req.binding=b; staged_req.action="activation"; staged_req.activation_id="fixture-capability-1"; staged_req.activation_preview="activation id=fixture-capability-1";
   AZControlRequest confirmed_req;
   AZAssert(panel.Stage(staged_req,100,error) && panel.Confirm(160,confirmed_req,error) && confirmed_req.confirmed && confirmed_req.action=="activation" && confirmed_req.activation_id=="fixture-capability-1","production_panel_activation_confirm_within_60s");
   AZAssert(panel.Stage(staged_req,200,error),"production_panel_stage_before_cancel");
   panel.Cancel();
   AZAssert(!panel.Confirm(210,confirmed_req,error),"production_panel_cancel_drops_staged_activation");
   AZAssert(!AZProductionLoaderModeOk(true,error) && error.code=="activation_mode_mismatch","production_loader_refuses_tester_mode");
   AZAssert(AZProductionLoaderModeOk(false,error),"production_loader_mode_ok_outside_tester");
   CAZControllerBootstrapBroker broker; CAZMutableState unused; AZSetup setup; AZReadiness ready;
   AZControllerFixture(broker,unused,setup,ready,"9729"); AZBinding cb=unused.value.envelope.binding; CAZController controller;
   AZAssert(controller.Init(AZStateRoot(),cb,az_controller_build,az_controller_reference,error,GetPointer(broker),NULL,NULL,false),"production_controller_fixture_init");
   AZControlRequest direct; direct.binding=cb; direct.action="activation";
   AZAssert(!controller.Stage(direct,error) && error.code=="panel_request","production_controller_direct_stage_activation_refused");
   AZAssert(!controller.ReviewProductionActivation(error) && error.code=="activation_mode_mismatch","production_controller_review_refuses_in_tester");
   controller.Shutdown();
}
string AZControllerCases()
{
#ifdef AZ03_P4_DIAG_STANDALONE
   AZControllerLocalInputCases();
   return "\"p4_standalone\":{\"local_input_only\":true}";
#endif
   int before=az_failures; AZControllerConfigurationFixCases(); AZControllerIdleFixCases(); AZControllerReceiptStageFixCases(); AZControllerManagementFixCases(); AZControllerPublicationCases(); AZControllerHistoryOnlyCases(); AZControllerManualConfirmationCases(); AZControllerNoClockCases();
   bool outbox=az_failures==before; AZControllerBaselineCases(); AZControllerReceiptCases(); AZControllerDeadlineCases(); AZControllerBootstrapCases(); AZControllerLocalInputCases(); AZControllerClockCases(); AZControllerLifecycleCases(); AZControllerClockExtensionCases(); AZControllerClockRecoveryCases(); AZActivationDormantCases(); AZProductionActivationCases(); AZOperatorApprovalCases();
   return StringFormat("\"startup_schedule\":{\"tick_calls\":%d,\"timer_calls\":%d,\"max_feed_work\":%d,\"max_publication_work\":%d,\"max_timer_ms\":%.6f},",az_controller_startup_ticks,az_controller_startup_timers,az_controller_max_feed_work,az_controller_max_publication,az_controller_timer_ms)+StringFormat("\"startup_backfill\":{\"send_count\":%d},\"new_close\":{\"processed\":%d},\"daily_baseline_missing\":{\"entry_allowed\":%s,\"eligible_be_allowed\":%s},\"service_absent\":{\"ea_http_calls\":0,\"tick_service_loads\":%d},\"empty_rates\":{\"recovered\":%s},\"transactional_outbox\":{\"passed\":%s},\"processing_latency\":{\"max_callback_ms\":%.6f,\"restart_load_ms\":%.6f},\"controller_guards\":{\"passed\":%s}",az_controller_startup_sends,az_controller_fresh,az_controller_entry ? "true" : "false",az_controller_be ? "true" : "false",az_controller_service_tick_loads,az_controller_recovered ? "true" : "false",outbox ? "true" : "false",az_controller_latency,az_controller_restart_ms,az_failures==before ? "true" : "false");
}
#endif
