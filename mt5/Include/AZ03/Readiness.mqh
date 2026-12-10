#ifndef AZ03_READINESS_MQH
#define AZ03_READINESS_MQH
#include "Broker.mqh"
#include "StateCodec.mqh"
#include "Numeric.mqh"
#include "OperatingClock.mqh"
bool AZPlanDigest(const AZPlan &plan,string &digest)
{
   AZPlan p=plan; CAZBinaryIO io;
   if(!AZEncodeBinding(io,p.envelope.binding) || !io.Text(p.id) || !io.Text(p.setup_id) || !io.Text(p.quote_id) || !io.Text(p.direction) ||
      !io.Double(p.entry) || !io.Double(p.stop) || !io.Double(p.target) || !io.Double(p.lots) || !io.Double(p.planned_price_loss) ||
      !io.Text(p.snapshot_id) || !io.Text(p.economics_id) || !io.Long(p.server_epoch) || !io.Double(p.cost_reserve) ||
      !io.Double(p.required_margin) || !AZStateCodeAZSetup(io,p.setup) || !AZEncodeBinding(io,p.costs.envelope.binding) ||
      !io.Double(p.costs.spread) || !io.Bool(p.costs.commission.present) || !io.Double(p.costs.commission.value) ||
      !io.Bool(p.costs.slippage.present) || !io.Double(p.costs.slippage.value) || !io.Bool(p.costs.financing.present) ||
      !io.Double(p.costs.financing.value) || !io.Bool(p.costs.proxy) || !io.Text(p.costs.economics_id) ||
      !io.Long(p.costs.valid_from) || !io.Long(p.costs.valid_until)) return false;
   uchar bytes[]; return io.Bytes(bytes) && AZBinaryDigest(bytes,digest);
}
bool AZReadinessDeny(string &reasons[],const string reason)
{ int n=ArraySize(reasons); ArrayResize(reasons,n+1); reasons[n]=reason; return false; }
bool AZExecutionStateDigest(const AZState &state,string &digest)
{ AZState copy=state; CAZBinaryIO io; uchar bytes[]; return AZStateCodeAZState(io,copy) && io.Bytes(bytes) && AZBinaryDigest(bytes,digest); }
bool AZLiveClockReady(const AZAccountSnapshot &snapshot,const AZReadiness &r,AZError &error)
{
   if(StringLen(r.live_clock_id)==0 || r.live_clock_expires_server<=0)
      return AZFail(error,"clock_live_missing","independent current clock acquisition required");
   if(snapshot.server_epoch>=r.live_clock_expires_server)
      return AZFail(error,"clock_live_expired","clock acquisition expires at the actual native sample boundary");
   return true;
}
bool AZReadinessComponents(const AZAccountSnapshot &snapshot,const AZState &state,const AZReadiness &r,string &reasons[],const string send_token="",const string send_digest="",const long send_sequence=0,const long send_generation=0,const string manual_token="")
{
   ArrayResize(reasons,0); AZError error; string state_digest;
   if(!AZSnapshotValid(snapshot,error)) return AZReadinessDeny(reasons,error.code);
   if(!AZBindingSame(snapshot.envelope.binding,r.envelope.binding) || !AZBindingSame(state.envelope.binding,r.envelope.binding) ||
      r.snapshot_id!=snapshot.id || r.snapshot_digest!=snapshot.content_digest ||
      !AZExecutionStateDigest(state,state_digest) || r.state_digest!=state_digest)
      return AZReadinessDeny(reasons,"readiness_binding_or_snapshot_changed");
   if(!snapshot.trade_allowed || !snapshot.expert_allowed) return AZReadinessDeny(reasons,"broker_permissions");
   if(!AZBindingSame(r.ownership.binding,r.envelope.binding) || StringLen(r.ownership.id)==0 || !r.ownership.held ||
      r.ownership.generation<=0 || r.ownership.generation!=state.journal.owner_generation)
      return AZReadinessDeny(reasons,"ownership_unproved");
   if(!AZBindingSame(r.reconciliation.binding,r.envelope.binding) || StringLen(r.reconciliation.id)==0 ||
      r.reconciliation.snapshot_digest!=snapshot.content_digest || r.reconciliation.owner_generation!=r.ownership.generation ||
      r.reconciliation.state_sequence!=state.journal.sequence ||
      (ArraySize(r.reconciliation.pending_intents)>0 && (send_token=="" || ArraySize(r.reconciliation.pending_intents)!=1 || r.reconciliation.pending_intents[0]!=send_token)) ||
      ArraySize(r.reconciliation.position_tickets)!=ArraySize(snapshot.positions))
      return AZReadinessDeny(reasons,"execution_unreconciled");
   for(int i=0;i<ArraySize(snapshot.positions);i++)
   {
      int matches=0; for(int j=0;j<ArraySize(r.reconciliation.position_tickets);j++) if(snapshot.positions[i].ticket==r.reconciliation.position_tickets[j]) matches++;
      if(matches!=1) return AZReadinessDeny(reasons,"execution_ticket_unreconciled");
      if(snapshot.positions[i].magic==r.envelope.binding.magic)
      {
         matches=0; for(int j=0;j<ArraySize(state.positions);j++) if(state.positions[j].ticket==snapshot.positions[i].ticket) matches++;
         if(matches!=1) return AZReadinessDeny(reasons,"owned_ticket_without_original_state");
      }
   }
   for(int i=0;i<ArraySize(state.positions);i++)
   {
      int matches=0; for(int j=0;j<ArraySize(snapshot.positions);j++) if(state.positions[i].ticket==snapshot.positions[j].ticket && snapshot.positions[j].magic==r.envelope.binding.magic) matches++;
      if(matches!=1) return AZReadinessDeny(reasons,"state_ticket_without_owned_position");
   }
   int authorized=0;
   for(int i=0;i<ArraySize(state.intents);i++)
      if(state.intents[i].status!="filled" && state.intents[i].status!="rejected" && state.intents[i].status!="cancelled")
      {
         AZIntent intent=state.intents[i]; string digest;
         if(send_token=="" || intent.id!=send_token || intent.action!="entry" || intent.status!="prepared" ||
            intent.plan.proof_digest!=send_digest || !AZPlanDigest(intent.plan,digest) || digest!=send_digest ||
            state.journal.sequence!=send_sequence || state.journal.owner_generation!=send_generation || ++authorized!=1)
            return AZReadinessDeny(reasons,"unresolved_intent_or_amendment");
      }
   if(send_token!="" && authorized!=1) return AZReadinessDeny(reasons,"send_token_without_intent");
   int manual_authorized=0;
   for(int i=0;i<ArraySize(state.manual);i++) if(state.manual[i].amendment_phase=="unknown")
   {
      AZManualRecord record=state.manual[i];
      if(manual_token=="" || record.amendment_id!=manual_token || record.status!="watching" ||
         state.journal.sequence!=send_sequence || state.journal.owner_generation!=send_generation || ++manual_authorized!=1)
         return AZReadinessDeny(reasons,"unresolved_manual_amendment");
   }
   if(manual_token!="" && manual_authorized!=1) return AZReadinessDeny(reasons,"manual_token_without_amendment");
   if(!AZLiveClockReady(snapshot,r,error)) return AZReadinessDeny(reasons,error.code);
   if(!AZBindingSame(r.clock.envelope.binding,r.envelope.binding) || StringLen(r.clock.id)==0 || StringLen(r.clock.map_version)==0 ||
      !r.clock.evidence_id.present || StringLen(r.clock.evidence_id.value)==0)
      return AZReadinessDeny(reasons,"clock_evidence_missing");
   for(int i=0;i<ArraySize(r.clock.rows);i++) if(StringLen(r.clock.rows[i].provenance)==0 || StringLen(r.clock.rows[i].version)==0)
      return AZReadinessDeny(reasons,"clock_evidence_missing");
   for(int i=0;i<ArraySize(r.clock.ny_rows);i++) if(StringLen(r.clock.ny_rows[i].provenance)==0 || StringLen(r.clock.ny_rows[i].version)==0)
      return AZReadinessDeny(reasons,"clock_evidence_missing");
   datetime utc=0; int ny=0;
   if(!AZMapTime(snapshot.server_epoch,r.clock,utc,error) || !AZNewYorkOffset((long)utc,r.clock,ny,error))
      return AZReadinessDeny(reasons,"clock_mapping_invalid");
   long now=(long)GetTickCount64();
   if(!AZBindingSame(r.inputs.binding,r.envelope.binding) || StringLen(r.inputs.id)==0 || StringLen(r.inputs.last_bar_id)==0 ||
      !r.inputs.stable || !r.inputs.synchronized || r.inputs.observed_msc<=0 || r.inputs.observed_msc>now || now-r.inputs.observed_msc>15000 ||
      r.inputs.completed_server<=0 || r.inputs.completed_server>snapshot.server_epoch || snapshot.server_epoch-r.inputs.completed_server>315 ||
      r.inputs.map_id!=r.clock.id || r.inputs.map_version!=r.clock.map_version || state.feed.map_id!=r.clock.id ||
      state.feed.map_version!=r.clock.map_version || ArraySize(state.feed.m5)==0)
      return AZReadinessDeny(reasons,"input_evidence_missing_or_stale");
   int last=ArraySize(state.feed.m5)-1;
   if(state.feed.m5[last].id!=r.inputs.last_bar_id || state.feed.m5[last].server_close!=r.inputs.completed_server || state.feed.integrity_revision.present ||
      state.feed.blocked_reason.present) return AZReadinessDeny(reasons,"input_revision_or_lineage");
   if(!AZBindingSame(r.calendar.binding,r.envelope.binding) || StringLen(r.calendar.id)==0 || StringLen(r.calendar.source_id)==0 ||
      r.calendar.from_utc<=0 || (long)utc<r.calendar.from_utc || (long)utc>=r.calendar.until_utc)
      return AZReadinessDeny(reasons,"calendar_evidence_missing_or_expired");
   for(int i=0;i<ArraySize(r.calendar.events);i++)
   {
      AZCalendarEvent e=r.calendar.events[i];
      if(StringLen(e.id)==0 || StringLen(e.currency)==0 || e.from_utc>=e.until_utc || e.from_utc<r.calendar.from_utc || e.until_utc>r.calendar.until_utc)
         return AZReadinessDeny(reasons,"calendar_event_invalid");
      if(e.currency=="USD" && (long)utc>=e.from_utc && (long)utc<e.until_utc) return AZReadinessDeny(reasons,"calendar_news_restriction");
   }
   return true;
}
bool AZPrepareReadiness(const AZAccountSnapshot &snapshot,const AZState &state,AZReadiness &readiness,AZError &error,const string send_token="",const string send_digest="",const long send_sequence=0,const long send_generation=0,const string manual_token="")
{
   readiness.id=""; readiness.snapshot_id=snapshot.id; readiness.snapshot_digest=snapshot.content_digest;
   if(!AZExecutionStateDigest(state,readiness.state_digest)) return AZFail(error,"readiness_state","cannot bind complete reconciled execution state");
   readiness.evaluated_msc=((long)GetTickCount64()); string reasons[];
   if(!AZReadinessComponents(snapshot,state,readiness,reasons,send_token,send_digest,send_sequence,send_generation,manual_token)) return AZFail(error,reasons[0],"independent component evidence incomplete");
   readiness.id="readiness-"+snapshot.content_digest+"-"+readiness.state_digest; error.code=""; error.message=""; return true;
}
// Operating readiness: the historical preparation above runs unchanged
// (configuration comparisons never use the effective view). On success,
// the effective operating map is attached in memory only; AZReadiness is
// never journal-encoded, so this cannot change durable configuration.
// Note: AZLiveClockReady in this tree performs no map call (it checks
// live acquisition identity/expiry); the readiness map check in
// AZReadinessComponents deliberately stays on r.clock.
bool AZPrepareReadinessOperating(const AZAccountSnapshot &snapshot,const AZState &state,const AZClockLineage &lineages[],AZReadiness &readiness,AZError &error)
{
   if(!AZPrepareReadiness(snapshot,state,readiness,error)) return false;
   AZClockMap effective;
   if(!AZOperatingView(state.controls.configuration.clock,lineages,effective,error)) return false;
   readiness.operating_clock=effective; readiness.operating_present=true; return true;
}
bool AZManagementReady(const AZAccountSnapshot &snapshot,const AZState &state,const AZReadiness &readiness,string &reasons[])
{
   if(!AZReadinessComponents(snapshot,state,readiness,reasons)) return false;
   if(readiness.observe) return AZReadinessDeny(reasons,"observe_mode"); return true;
}
// Per-ticket stop-improvement checks; no daily baseline or entry economics gate.
bool AZStopImprovementReady(const AZAccountSnapshot &snapshot,const AZState &state,const AZReadiness &readiness,
   const AZPositionState &position,const double new_stop,string &reasons[])
{
   if(!AZManagementReady(snapshot,state,readiness,reasons)) return false;
   if(position.be_signal_close>0 && (snapshot.server_epoch<position.be_signal_close || snapshot.server_epoch-position.be_signal_close>15))
      return AZReadinessDeny(reasons,"be_signal_expired");
   if(!AZBindingSame(position.envelope.binding,readiness.envelope.binding) || !AZPositive(position.original_atr) || !AZPositive(position.lots) ||
      !AZPositive(position.entry) || !AZPositive(position.initial_stop) || !AZPositive(position.current_stop) || !position.be_armed ||
      !position.prior_above_one || position.original_atr!=position.setup.atr || !AZPositive(new_stop))
      return AZReadinessDeny(reasons,"original_be_risk_evidence_missing");
   int found=-1; for(int i=0;i<ArraySize(snapshot.positions);i++) if(snapshot.positions[i].ticket==position.ticket) found=i;
   if(found<0) return AZReadinessDeny(reasons,"management_position_missing");
   AZBrokerPosition p=snapshot.positions[found];
   if(p.magic!=readiness.envelope.binding.magic || p.direction!=position.direction || p.lots!=position.lots || p.entry!=position.entry || p.stop!=position.current_stop)
      return AZReadinessDeny(reasons,"management_position_changed");
   if(!p.quote_ready || !p.spec_ready || p.symbol!=readiness.envelope.binding.symbol ||
      !AZQuoteValid(p.quote,p.symbol,snapshot.server_epoch) || !AZBindingSame(p.quote.envelope.binding,position.envelope.binding) ||
      !AZBindingSame(p.spec.envelope.binding,position.envelope.binding) || !AZPositive(p.spec.tick_size) || !AZPositive(p.spec.point) ||
      p.spec.digits<0 || p.spec.digits>8)
      return AZReadinessDeny(reasons,"target_management_quote_or_spec_unavailable");
   bool buy=position.direction=="long";
   if(AZOrderType(position.direction)<0 || (buy ? position.initial_stop>=position.entry || new_stop<=p.stop || new_stop>=p.quote.bid :
      position.initial_stop<=position.entry || new_stop>=p.stop || new_stop<=p.quote.ask)) return AZReadinessDeny(reasons,"stop_not_improved_or_not_executable");
   return true;
}
// Fresh native adverse price-unit conversion; entry economics/daily expiry is irrelevant.
bool AZBECostPoints(IAZBroker *broker,const AZBrokerPosition &p,const AZBEPolicy &policy,const AZBinding &binding,double &points,AZError &error)
{
   points=0;
   if(!AZBEPolicyValid(policy,binding)) return AZFail(error,"be_reserve_policy_missing","original configured value, binding and provenance required");
   if(!p.spec_ready || !p.quote_ready || !AZPositive(p.spec.tick_size) || !AZPositive(p.lots) || !MathIsValidNumber(p.accrued_swap) ||
      !AZBindingSame(p.spec.envelope.binding,binding) || !AZBindingSame(p.quote.envelope.binding,binding))
      return AZFail(error,"be_target_conversion_unavailable","fresh target tick/quote/lot required");
   int sign=p.direction=="long" ? 1 : -1; double loss=0;
   double probe=p.entry-sign*MathMax(1,p.spec.tick_size),distance=MathAbs(probe-p.entry);
   if(!AZPositive(probe) || !AZPositive(distance)) return AZFail(error,"be_money_conversion_failed","native price-unit probe unrepresentable");
   if(!broker.CalcProfit(AZOrderType(p.direction),p.symbol,1,p.entry,probe,loss,error) || !MathIsValidNumber(loss) || loss>=0)
      return AZFail(error,"be_money_conversion_failed","native target adverse price-unit USD conversion failed");
   points=(MathMax(0,-p.accrued_swap)/p.lots+policy.reserve_per_lot.value)/(-loss/distance);
   return AZNonnegative(points) || AZFail(error,"be_money_conversion_failed","invalid native converted BE cost");
}
bool AZBECostStop(IAZBroker *broker,const AZBrokerPosition &p,const AZBEPolicy &policy,const AZBinding &binding,double &stop,AZError &error)
{
   double points=0; int sign=p.direction=="long" ? 1 : -1;
   return AZBECostPoints(broker,p,policy,binding,points,error) && AZOutwardChecked(p.entry+sign*points,p.spec.tick_size,sign==1,stop,error);
}
bool AZManualStopImprovementReady(const AZAccountSnapshot &a,const AZState &state,const AZReadiness &ready,const AZManualRecord &r,
   const double sl,string &reasons[],const string token="",const long sequence=0,const long generation=0)
{
   if(!AZReadinessComponents(a,state,ready,reasons,"","",sequence,generation,token)) return false;
   AZManualConsent c=r.consent;
   if(ready.observe || r.status!="watching" || !r.earned || !c.confirmed || !AZBindingSame(c.envelope.binding,a.envelope.binding) ||
      c.magic==a.envelope.binding.magic || !AZPositive(c.original_atr) || !AZPositive(c.original_tick_size) || !AZPositive(c.initial_stop) ||
      !AZBEPolicyValid(c.be_policy,a.envelope.binding) || r.amendment_close<=0 || a.server_epoch<r.amendment_close || a.server_epoch-r.amendment_close>15)
      return AZReadinessDeny(reasons,"manual_be_evidence_or_mode");
   for(int i=0;i<ArraySize(a.positions);i++) if(AZManualSelectionSame(r,a.positions[i],r.expected_stop))
   {
      AZBrokerPosition p=a.positions[i]; bool buy=c.direction=="long";
      if(!p.quote_ready || !p.spec_ready || p.symbol!=a.envelope.binding.symbol || !AZQuoteValid(p.quote,p.symbol,a.server_epoch) ||
         !AZBindingSame(p.quote.envelope.binding,a.envelope.binding) || !AZBindingSame(p.spec.envelope.binding,a.envelope.binding) ||
         p.spec.tick_size!=c.original_tick_size || !AZPositive(sl) || (buy ? c.initial_stop>=c.entry || sl<=p.stop || sl<c.entry || p.quote.bid-sl<p.spec.tick_size :
         c.initial_stop<=c.entry || sl>=p.stop || sl>c.entry || sl-p.quote.ask<p.spec.tick_size))
         return AZReadinessDeny(reasons,"manual_stop_not_executable");
      return true;
   }
   return AZReadinessDeny(reasons,"manual_position_changed");
}
#endif
