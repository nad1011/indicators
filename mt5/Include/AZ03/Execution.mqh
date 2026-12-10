#ifndef AZ03_EXECUTION_MQH
#define AZ03_EXECUTION_MQH
#include "Journal.mqh"
#include "Risk.mqh"
#include "DailyLimits.mqh"
#include "Wire.mqh"
// One shared state root; feed, management and execution never retain diverging copies.
class CAZMutableState { public: AZState value; };
class CAZExecutor
{
private:
   IAZBroker *m_broker; CAZJournal *m_journal; CAZMutableState *m_state;
   AZReadiness m_ready; AZBEPolicy m_be_policy; AZAccountSnapshot m_reconciled; long m_from,m_reconciliation_sequence; bool m_busy;
   bool Commit(AZState &next,AZError &error)
   {
      // Requests and outcomes are part of the same transaction as their phase.
      // Nested reconciliation in Enter/Batch/Amend cannot bypass the outbox.
      for(int i=0;i<ArraySize(next.intents);i++)
      {
         AZIntent intent=next.intents[i]; string prior="";
         for(int j=0;j<ArraySize(m_state.value.intents);j++) if(m_state.value.intents[j].id==intent.id) prior=m_state.value.intents[j].status;
         string name="";
         if(intent.action=="entry" && prior=="" && intent.status=="prepared") name="entry_intent";
         else if(intent.action=="entry" && prior!=intent.status && (intent.status=="unknown" || intent.status=="cancelled" || intent.status=="rejected")) name="entry_result";
         else if((intent.action=="sltp" || intent.action=="tp_correction") && prior=="" && intent.status=="unknown") name="BE_pending";
         else if(intent.action=="protection_conflict")
         {
            string previous=""; for(int j=0;j<ArraySize(m_state.value.intents);j++) if(m_state.value.intents[j].id==intent.id) previous=m_state.value.intents[j].snapshot_digest;
            if(previous!=intent.snapshot_digest)
            {
               // An undated conflict event would be rejected by the outbox
               // (server_msc 0) and never delivered. Fail closed here, before
               // journal commit, instead of queueing an undeliverable event.
               if(intent.created_server<=0) return AZFail(error,"execution_request_time","observed broker creation time required; undated protection event never queued");
               AZEvent conflict; conflict.binding=next.envelope.binding; conflict.name="blocked"; conflict.id="protection-"+intent.id+"-"+intent.snapshot_digest;
               conflict.ticket=intent.ticket.value; conflict.proof_basis="operational"; conflict.time_basis="broker"; conflict.server_msc=intent.created_server*1000;
               conflict.reason="execution_protection_changed";
               conflict.detail_json="{\"position_id\":"+AZJsonString(intent.position_id)+",\"expected_sl\":"+DoubleToString(intent.requested_sl,8)+
                  ",\"expected_tp\":"+DoubleToString(intent.requested_tp,8)+",\"observed_sl\":"+DoubleToString(intent.observed_sl,8)+",\"observed_tp\":"+DoubleToString(intent.observed_tp,8)+"}";
               if(!AZQueueEvent(next,conflict,error)) return false;
            }
         }
         if(name!="")
         {
            // S2 finding (a): a request event without an observed broker
            // creation time would reach the outbox with server_msc 0 and be
            // permanently rejected there. Fail closed at the producer, before
            // journal commit, so no undeliverable request event is ever
            // queued. Never invent a UTC offset or a server clock here.
            if(intent.created_server<=0) return AZFail(error,"execution_request_time","observed broker creation time required; undated request event never queued");
            AZEvent event; event.binding=next.envelope.binding; event.name=name; event.id="request-"+name+"-"+intent.id+"-"+intent.status;
            event.ticket=intent.ticket.present ? intent.ticket.value : ""; event.setup_id=intent.setup_id; event.attempt_id=intent.id;
            event.reason=intent.status; event.proof_basis="request"; datetime utc=0; AZClockMap use_map; AZReadinessClock(m_ready,use_map);
            event.server_msc=intent.created_server*1000; // Observed broker time, independent of the explicit UTC map below.
            if(name=="entry_result") event.detail_json="{\"result_seen\":"+(intent.result_seen ? "true" : "false")+
               ",\"send_returned\":"+(intent.send_returned ? "true" : "false")+",\"retcode\":"+IntegerToString(intent.result_retcode)+
               ",\"comment\":"+AZJsonString(intent.result_comment)+",\"order_id\":"+(StringLen(intent.order_id)>0 ? AZJsonString(intent.order_id) : "null")+
               ",\"deal_id\":"+(StringLen(intent.result_deal_id)>0 ? AZJsonString(intent.result_deal_id) : "null")+
               ",\"request_id\":"+(StringLen(intent.result_request_id)>0 ? AZJsonString(intent.result_request_id) : "null")+"}";
            if(!AZMapTime(intent.created_server,use_map,utc,error) || !AZUTCText((long)utc,event.utc,error) || !AZQueueEvent(next,event,error)) return false;
         }
      }
      for(int i=0;i<ArraySize(next.manual);i++) if(next.manual[i].amendment_phase=="unknown")
      {
         bool prior=false; for(int j=0;j<ArraySize(m_state.value.manual);j++) if(m_state.value.manual[j].amendment_id==next.manual[i].amendment_id) prior=true;
         if(!prior)
         {
            // Same S2 producer rule for manual amendments: amendment_close
            // is the observed source-bar broker close (journal already
            // requires it >0 for an unknown amendment); a zero value must
            // fail here, never queue an undeliverable BE_pending event.
            if(next.manual[i].amendment_close<=0) return AZFail(error,"execution_request_time","observed broker amendment close required; undated manual request never queued");
            AZEvent event; event.binding=next.envelope.binding; event.name="BE_pending"; event.id="request-manual-"+next.manual[i].amendment_id;
            event.ticket=next.manual[i].consent.ticket; event.attempt_id=next.manual[i].amendment_id; event.reason="unknown"; event.proof_basis="request";
            event.server_msc=next.manual[i].amendment_close*1000; // Observed source-bar broker close, never inferred from UTC.
            datetime utc=0; AZClockMap use_map; AZReadinessClock(m_ready,use_map); if(!AZMapTime(next.manual[i].amendment_close,use_map,utc,error) || !AZUTCText((long)utc,event.utc,error) || !AZQueueEvent(next,event,error)) return false;
         }
      }
      if(!m_journal.Commit(next,error)) return false;
      m_journal.Stamp(next); m_state.value=next; return true;
   }
   bool Available(AZError &error)
   {
      if(CheckPointer(m_broker)==POINTER_INVALID || CheckPointer(m_journal)==POINTER_INVALID || CheckPointer(m_state)==POINTER_INVALID)
         return AZFail(error,"execution_unbound","broker, journal and shared mutable state required");
      return true;
   }
   bool Unresolved()
   { for(int i=0;i<ArraySize(m_state.value.manual);i++) if(m_state.value.manual[i].amendment_phase=="unknown") return true; for(int i=0;i<ArraySize(m_state.value.intents);i++) { string s=m_state.value.intents[i].status; if(s!="filled" && s!="rejected" && s!="cancelled") return true; } return false; }
   bool Attempted(const string id)
   { for(int i=0;i<ArraySize(m_state.value.attempts);i++) if(m_state.value.attempts[i].setup_id==id) return true; return false; }
   bool SameMaterial(const AZAccountSnapshot &before,const AZAccountSnapshot &after)
   {
      // Only observation uptime is excluded. Server/quote clocks, values and every
      // cash/margin/order/position/protection/policy/spec field remain exact.
      AZAccountSnapshot fresh=after; fresh.observed_msc=before.observed_msc; string digest;
      return AZSnapshotDigest(fresh,digest) && digest==before.content_digest;
   }
   bool Costs(const AZAccountSnapshot &a,AZCosts &c,AZError &error)
   {
      int index=AZEconomicsIndex(a,a.envelope.binding.symbol); if(index<0) return AZFail(error,"execution_economics","native policy absent");
      AZExecutionEconomics e=a.economics[index]; c.envelope.binding=a.envelope.binding;
      c.economics_id=e.id; c.valid_from=e.valid_from; c.valid_until=e.valid_until; c.spread=a.quote.spread;
      c.commission.present=true; c.commission.value=e.commission_per_lot; c.slippage.present=true; c.slippage.value=e.deviation_per_lot;
      c.financing.present=true; c.financing.value=e.future_swap_per_lot; return true;
   }
   bool EntryLedger(const AZAccountSnapshot &snapshot,AZError &error)
   {
      AZDailyLimit prior=m_ready.daily;
      if(!AZBindingSame(prior.envelope.binding,snapshot.envelope.binding) || StringLen(prior.id)==0 || StringLen(prior.source_id)==0 ||
         prior.day!=snapshot.day || prior.boundary_server!=AZServerMidnight(snapshot.server_epoch) || prior.valid_until_server<=snapshot.server_epoch)
         return AZFail(error,"daily_baseline_missing_or_expired","previous verified same-account/day provenance required; never inferred from current equity");
      AZBrokerHistory history; if(!m_broker.History((datetime)m_from,(datetime)snapshot.server_epoch,history,error)) return false;
      AZDailyEvidence evidence; evidence.envelope.binding=snapshot.envelope.binding; evidence.id=prior.id; evidence.source_id=prior.source_id;
      evidence.day=prior.day; evidence.method=prior.method; evidence.official=prior.official; evidence.verified=true;
      evidence.history_id=history.id; evidence.ledger_digest=history.ledger_digest; evidence.current_ledger_balance=snapshot.balance;
      evidence.starting_balance=prior.starting_balance; evidence.starting_equity=prior.starting_equity; evidence.daily_fraction=prior.daily_fraction;
      evidence.total_floor=prior.total_floor; evidence.operational_buffer=prior.operational_buffer;
      evidence.boundary_server=prior.boundary_server; evidence.valid_until_server=prior.valid_until_server;
      AZDailyLimit fresh; if(!AZDailyBaseline(history,snapshot,evidence,fresh,error)) return false;
      if(fresh.id!=prior.id || fresh.day!=prior.day || fresh.method!=prior.method || fresh.source_id!=prior.source_id || fresh.official!=prior.official ||
         fresh.starting_balance!=prior.starting_balance || fresh.starting_equity!=prior.starting_equity || fresh.loss_floor!=prior.loss_floor ||
         fresh.boundary_server!=prior.boundary_server || fresh.valid_until_server!=prior.valid_until_server)
         return AZFail(error,"daily_baseline_changed","original baseline, provenance and deadline must remain exact");
      m_ready.daily=fresh; return true;
   }
   bool Rebind(const AZAccountSnapshot &a,const string token,const string digest,const long sequence,AZError &error,const string manual_token="")
   {
      // Calendar/feed/clock/ownership retain their independently supplied clocks.
      m_ready.reconciliation.snapshot_digest=a.content_digest; m_ready.reconciliation.state_sequence=m_state.value.journal.sequence;
      ArrayResize(m_ready.reconciliation.position_tickets,ArraySize(a.positions));
      for(int i=0;i<ArraySize(a.positions);i++) m_ready.reconciliation.position_tickets[i]=a.positions[i].ticket;
      ArrayResize(m_ready.reconciliation.pending_intents,token=="" ? 0 : 1);
      if(token!="") m_ready.reconciliation.pending_intents[0]=token;
      return AZPrepareReadiness(a,m_state.value,m_ready,error,token,digest,sequence,m_state.value.journal.owner_generation,manual_token);
   }
   bool Status(const int index,const string status,AZError &error)
   { AZState next=m_state.value; next.intents[index].status=status; return Commit(next,error); }
   bool Deny(AZDecision &decision,AZError &error,const string reason)
   { decision.allowed=false; decision.reason=reason; return AZFail(error,reason,"serialized entry denied"); }
   bool EnterOne(const AZSetup &setup,datetime now,AZDecision &decision,AZError &error)
   {
      decision.setup_id=setup.id; decision.stage="execution"; decision.allowed=false;
      if(m_ready.observe) return Deny(decision,error,"observe_mode");
      if(Attempted(setup.id)) return Deny(decision,error,"setup_already_attempted");
      if(Unresolved()) return Deny(decision,error,"unresolved_intent_or_amendment");
      long source=AZH1Epoch(setup.inversion_time);
      if(source<=0 || (long)now<source || (long)now-source>15) return Deny(decision,error,"entry_source_window_expired");
      AZEvent settled[]; if(!ReconcileOne(now,settled,error) || Unresolved()) return false;
      AZAccountSnapshot before=m_reconciled; if(!EntryLedger(before,error)) return false;
      AZCosts costs; AZPlan plan; string reasons[];
      // First admission requires the caller's genuine independent reconciliation.
      if(!Costs(before,costs,error) || !AZSizeFromSnapshot(setup,before.quote,costs,before,m_broker,plan,error) ||
         !AZAdmission(plan,before,m_state.value,m_ready,reasons))
      { if(ArraySize(reasons)>0) return Deny(decision,error,reasons[0]); return false; }
      AZState next=m_state.value; AZIntent intent;
      intent.envelope.binding=setup.envelope.binding; intent.setup_id=setup.id; intent.action="entry"; intent.status="prepared";
      intent.plan=plan; intent.be_policy=m_be_policy; intent.plan_id=plan.id; intent.created_server=before.server_epoch;
      uchar bytes[]; StringToCharArray(setup.id+":"+IntegerToString(next.journal.sequence+1),bytes,0,WHOLE_ARRAY,CP_UTF8);
      ArrayResize(bytes,ArraySize(bytes)-1); string hash; if(!AZBinaryDigest(bytes,hash)) return AZFail(error,"execution_id","intent digest failed");
      intent.id="AZ"+StringSubstr(hash,0,24); intent.requested_sl=plan.stop; intent.requested_tp=plan.target;
      int index=ArraySize(next.intents); ArrayResize(next.intents,index+1); next.intents[index]=intent;
      AZAttempt attempt; attempt.id=intent.id; attempt.setup_id=setup.id; attempt.status="attempted";
      if(!AZUTCText((long)now,attempt.utc,error)) return false;
      int n=ArraySize(next.attempts); ArrayResize(next.attempts,n+1); next.attempts[n]=attempt;
      if(!Commit(next,error)) return false;
      // This capability is stack-local and is never reconstructed from disk.
      long sequence=m_state.value.journal.sequence,generation=m_state.value.journal.owner_generation;
      AZAccountSnapshot fresh; AZPlan checked; AZCosts fresh_costs;
      if(!m_broker.Snapshot(fresh,error) || !SameMaterial(before,fresh) || !EntryLedger(fresh,error) || !Costs(fresh,fresh_costs,error) ||
         !AZSizeFromSnapshot(setup,fresh.quote,fresh_costs,fresh,m_broker,checked,error) ||
         checked.entry!=plan.entry || checked.stop!=plan.stop || checked.target!=plan.target || checked.lots!=plan.lots ||
         checked.planned_price_loss!=plan.planned_price_loss || checked.required_margin!=plan.required_margin || checked.cost_reserve!=plan.cost_reserve ||
         !Rebind(fresh,intent.id,plan.proof_digest,sequence,error) ||
         !AZAdmission(checked,fresh,m_state.value,m_ready,reasons,intent.id,plan.proof_digest,sequence,generation))
      {
         AZError saved=error; if(!Status(index,"cancelled",error)) return false;
         return Deny(decision,error,StringLen(saved.code)==0 ? "post_commit_plan_changed" : saved.code);
      }
      MqlTradeRequest request; MqlTradeResult result; MqlTradeCheckResult check; ZeroMemory(request); ZeroMemory(result); ZeroMemory(check);
      request.action=TRADE_ACTION_DEAL; request.symbol=setup.envelope.binding.symbol; request.magic=(ulong)StringToInteger(setup.envelope.binding.magic);
      request.type=(ENUM_ORDER_TYPE)AZOrderType(plan.direction); request.type_filling=ORDER_FILLING_FOK;
      request.volume=plan.lots; request.price=plan.entry; request.sl=plan.stop; request.tp=plan.target; request.comment=intent.id;
      if(!m_broker.Check(request,check,error) || (check.retcode!=TRADE_RETCODE_DONE && check.retcode!=0))
      { AZError saved=error; if(!Status(index,"cancelled",error)) return false; return Deny(decision,error,"order_check_denied"); }
      // Check itself can race with account changes: reacquire the entire material
      // snapshot and native conversions once more before the irreversible send.
      AZAccountSnapshot at_send; double margin=0,profit=0;
      if(!m_broker.Snapshot(at_send,error))
      { if(!Status(index,"cancelled",error)) return false; return Deny(decision,error,"send_boundary_changed"); }
      datetime actual_utc=0; AZClockMap use_map; AZReadinessClock(m_ready,use_map);
      if(!AZMapTime(at_send.server_epoch,use_map,actual_utc,error) || (long)actual_utc<source || (long)actual_utc-source>15)
      { if(!Status(index,"cancelled",error)) return false; return Deny(decision,error,"entry_source_window_expired"); }
      if(!SameMaterial(fresh,at_send) ||
         !m_broker.CalcMargin((int)request.type,request.symbol,request.volume,request.price,margin,error) || margin!=plan.required_margin ||
         !m_broker.CalcProfit((int)request.type,request.symbol,request.volume,request.price,request.sl,profit,error) || profit!=-plan.planned_price_loss ||
         m_state.value.journal.sequence!=sequence || m_state.value.journal.owner_generation!=generation)
      { if(!Status(index,"cancelled",error)) return false; return Deny(decision,error,"send_boundary_changed"); }
      // Native conversions may outlast the previous guard. No conversions or
      // broker history reads occur after this final fresh boundary sample.
      AZAccountSnapshot final_sample;
      if(!m_broker.Snapshot(final_sample,error))
      { if(!Status(index,"cancelled",error)) return false; return Deny(decision,error,"send_boundary_changed"); }
      if(!AZMapTime(final_sample.server_epoch,use_map,actual_utc,error) || (long)actual_utc<source || (long)actual_utc-source>15)
      { if(!Status(index,"cancelled",error)) return false; return Deny(decision,error,"entry_source_window_expired"); }
      if(!AZLiveClockReady(final_sample,m_ready,error))
      { string reason=error.code; if(!Status(index,"cancelled",error)) return false; return Deny(decision,error,reason); }
      if(!SameMaterial(at_send,final_sample) || m_state.value.journal.sequence!=sequence || m_state.value.journal.owner_generation!=generation)
      { if(!Status(index,"cancelled",error)) return false; return Deny(decision,error,"send_boundary_changed"); }
      bool sent=m_broker.Send(request,result,error);
      // Even false/timeout/rejection responses may be acceptance-ambiguous. Keep
      // durable unknown until matching complete broker history resolves it.
      AZState outcome=m_state.value; outcome.intents[index].status="unknown";
      outcome.intents[index].result_seen=true; outcome.intents[index].send_returned=sent;
      outcome.intents[index].result_retcode=(long)result.retcode; outcome.intents[index].result_comment=result.comment;
      outcome.intents[index].result_deal_id=result.deal>0 ? (string)result.deal : "";
      outcome.intents[index].result_request_id=result.request_id>0 ? (string)result.request_id : "";
      if(result.order>0) outcome.intents[index].order_id=(string)result.order;
      if(!Commit(outcome,error)) return false;
      decision.allowed=sent && (result.retcode==TRADE_RETCODE_DONE || result.retcode==TRADE_RETCODE_DONE_PARTIAL || result.retcode==TRADE_RETCODE_PLACED);
      decision.reason=decision.allowed ? "sent_requires_reconciliation" : "acceptance_unknown";
      error.code=""; error.message=""; return decision.allowed;
   }
   bool OwnHistory(const AZBrokerHistory &h,const AZAccountSnapshot &a,AZError &error)
   {
      string digest;
      if(!h.complete || !h.synchronized || !h.flat_at_start || h.from_server!=m_from || h.until_server!=a.server_epoch ||
         !AZBindingSame(h.envelope.binding,m_state.value.envelope.binding) || !AZHistoryDigest(h,digest) || digest!=h.ledger_digest || StringLen(h.coverage_id)==0)
         return AZFail(error,"execution_history_incomplete","complete bound anchored native order/deal history required");
      for(int i=0;i<ArraySize(h.deals);i++) for(int j=0;j<i;j++) if(h.deals[i].id==h.deals[j].id)
         return AZFail(error,"execution_duplicate_deal","duplicate native history record");
      for(int i=0;i<ArraySize(h.orders);i++) for(int j=0;j<i;j++) if(h.orders[i].ticket==h.orders[j].ticket)
         return AZFail(error,"execution_duplicate_order","duplicate native order record");
      return true;
   }
   double Target(const AZIntent &intent,const double entry,const AZSymbolSpec &spec)
   {
      bool buy=intent.plan.direction=="long"; double raw=entry+(buy ? 1 : -1)*2.25*MathAbs(entry-intent.plan.stop);
      return NormalizeDouble((buy ? MathCeil(raw/spec.tick_size-1e-9) : MathFloor(raw/spec.tick_size+1e-9))*spec.tick_size,spec.digits);
   }
   // Expected protection comes only from saved requests and matched durable amendments.
   void ExpectedProtection(const AZState &state,const AZIntent &entry,double &sl,double &tp)
   {
      sl=entry.requested_sl; tp=entry.requested_tp;
      for(int i=0;i<ArraySize(state.intents);i++)
      {
         AZIntent amendment=state.intents[i];
         if((amendment.action=="sltp" || amendment.action=="tp_correction") && amendment.status=="filled" && amendment.position_id==entry.position_id)
         { sl=amendment.requested_sl; tp=amendment.requested_tp; }
      }
   }
   // Retain actual discrepancy proof without adopting or overwriting external protection.
   void Quarantine(AZState &state,const AZIntent &entry,const AZBrokerPosition &live,const AZAccountSnapshot &snapshot,const double sl,const double tp)
   {
      int found=-1;
      for(int i=0;i<ArraySize(state.intents);i++) if(state.intents[i].action=="protection_conflict" && state.intents[i].status=="unknown" && state.intents[i].position_id==live.identifier) found=i;
      if(found<0)
      {
         AZIntent conflict; conflict.envelope.binding=entry.envelope.binding; conflict.id="PC"+live.identifier+"-"+IntegerToString(state.journal.sequence+1);
         conflict.setup_id=entry.setup_id; conflict.plan_id=entry.plan_id; conflict.plan=entry.plan; conflict.order_id=entry.order_id;
         conflict.position_id=live.identifier; conflict.ticket.present=true; conflict.ticket.value=live.ticket;
         conflict.action="protection_conflict"; conflict.status="unknown"; conflict.requested_sl=sl; conflict.requested_tp=tp;
         found=ArraySize(state.intents); ArrayResize(state.intents,found+1); state.intents[found]=conflict;
      }
      if(StringLen(state.intents[found].snapshot_digest)==0 || state.intents[found].observed_sl!=live.stop || state.intents[found].observed_tp!=live.target)
      {
         state.intents[found].observed_sl=live.stop; state.intents[found].observed_tp=live.target;
         state.intents[found].snapshot_digest=snapshot.content_digest; state.intents[found].created_server=snapshot.server_epoch;
      }
   }
   // History-only transitions have native order identity, never an invented position ticket.
   bool DealEvent(const string name,const AZIntent &entry,const AZCashDeal &deal,const string position_ticket,const double money,AZEvent &pending[],AZError &error)
   {
      if(!AZDecimalID(deal.id) || !AZDecimalID(deal.order_id) || !AZDecimalID(deal.position_id) || StringLen(deal.reason)==0 ||
         deal.server_msc<deal.server_epoch*1000 || deal.server_msc>=deal.server_epoch*1000+1000 || !MathIsValidNumber(money))
         return AZFail(error,"execution_event_proof","exact native deal identity/reason/time/cash required");
      AZEvent event; event.binding=entry.envelope.binding; event.name=name;
      event.order_id=deal.order_id; event.position_id=deal.position_id; event.deal_id=deal.id; event.reason=deal.reason; event.server_msc=deal.server_msc;
      event.ticket_basis=StringLen(position_ticket)>0 ? "position" : "order"; event.ticket=StringLen(position_ticket)>0 ? position_ticket : deal.order_id;
      event.id="exec-"+name+"-"+entry.id+"-"+deal.id; event.money=money;
      event.setup_id=entry.setup_id; event.attempt_id=entry.id; event.proof_basis="native_deal";
      datetime mapped=0; AZClockMap use_map; AZReadinessClock(m_ready,use_map); if(!AZMapTime(deal.server_epoch,use_map,mapped,error) || !AZUTCText((long)mapped,event.utc,error)) return false;
      long millis=deal.server_msc-deal.server_epoch*1000;
      if(millis>0) event.utc=StringSubstr(event.utc,0,19)+StringFormat(".%06d",(int)millis*1000)+"+00:00";
      int n=ArraySize(pending); ArrayResize(pending,n+1); pending[n]=event; return true;
   }
   bool ProtectionEvents(AZState &next,const AZAccountSnapshot &a,const string id,const string ticket,const string identifier,const string order,const string setup,const bool be,AZError &error)
   {
      // Native positions expose protection; there is no SLTP execution deal.
      // Timestamp is explicitly the server observation, never a fabricated deal.
      AZEvent event; event.binding=a.envelope.binding; event.ticket=ticket; event.ticket_basis="position";
      event.position_id=identifier; event.order_id=order; event.setup_id=setup; event.attempt_id=id;
      event.proof_basis="native_sltp_observed"; event.server_msc=a.server_epoch*1000; event.reason="exact_native_sltp_observed";
      datetime utc=0; AZClockMap use_map; AZReadinessClock(m_ready,use_map); if(!AZMapTime(a.server_epoch,use_map,utc,error) || !AZUTCText((long)utc,event.utc,error)) return false;
      if(be) { event.name="BE_confirmed"; event.id="confirmed-be-"+id; if(!AZQueueEvent(next,event,error)) return false; }
      event.name="SLTP_changed"; event.id="confirmed-sltp-"+id; return AZQueueEvent(next,event,error);
   }
   bool SubmitAmend(const int position,const double sl,const double tp,const bool correction,AZError &error)
   {
      if(m_ready.observe || Unresolved()) return AZFail(error,"amend_disarmed_or_unknown","reconciliation and request mode required");
      AZAccountSnapshot a; if(!m_broker.Snapshot(a,error) || !AZSnapshotValid(a,error)) return false;
      AZPositionState p=m_state.value.positions[position]; string reasons[];
      if(!correction && (p.be_signal_close<=0 || a.server_epoch<p.be_signal_close || a.server_epoch-p.be_signal_close>15))
         return AZFail(error,"be_signal_expired","fresh rejection close required, never resend downtime signal");
      if(!Rebind(a,"","",0,error)) return false;
      if(correction)
      {
         if(!AZManagementReady(a,m_state.value,m_ready,reasons) || sl!=p.current_stop) return AZFail(error,"correction_guard","owned unchanged stop required");
      }
      else if(tp!=p.target || !AZStopImprovementReady(a,m_state.value,m_ready,p,sl,reasons))
         return AZFail(error,ArraySize(reasons)>0 ? reasons[0] : "amend_target_changed","per-target stop improvement required");
      AZBrokerPosition live; bool found=false; for(int i=0;i<ArraySize(a.positions);i++) if(a.positions[i].identifier==p.identifier && a.positions[i].ticket==p.ticket) { live=a.positions[i]; found=true; }
      if(!found || !live.quote_ready || !live.spec_ready || !AZQuoteValid(live.quote,live.symbol,a.server_epoch) || live.magic!=p.envelope.binding.magic || live.symbol!=p.envelope.binding.symbol || live.direction!=p.direction ||
         live.entry!=p.entry || live.lots!=p.lots || live.stop!=p.current_stop || !AZPositive(sl) || !AZPositive(tp)) return AZFail(error,"amend_position_changed","exact owned protected position required");
      if(!correction)
      {
         double required=0;
         if(live.spec.tick_size!=p.original_tick_size) return AZFail(error,"be_original_tick_changed","original tick specification required");
         if(!AZBECostStop(m_broker,live,p.be_policy,p.envelope.binding,required,error)) return false;
         if(sl!=required) return AZFail(error,"be_cost_stop_changed","exact original-policy cost-aware BE required");
      }
      int original=-1; for(int i=0;i<ArraySize(m_state.value.intents);i++) if(m_state.value.intents[i].action=="entry" && m_state.value.intents[i].position_id==p.identifier && m_state.value.intents[i].order_id==p.order_id) original=i;
      if(original<0) return AZFail(error,"amend_entry_missing","original durable entry proof required");
      double expected_sl=0,expected_tp=0; AZIntent entry=m_state.value.intents[original]; ExpectedProtection(m_state.value,entry,expected_sl,expected_tp);
      if(live.stop!=expected_sl || live.target!=expected_tp)
      {
         AZState blocked=m_state.value; Quarantine(blocked,entry,live,a,expected_sl,expected_tp);
         if(!Commit(blocked,error)) return false;
         return AZFail(error,"execution_protection_changed","unexplained protection requires explicit reconciliation; no amendment");
      }
      AZState next=m_state.value; AZIntent intent; intent.envelope.binding=p.envelope.binding; intent.id="AM"+p.identifier+"-"+IntegerToString(next.journal.sequence+1);
      intent.setup_id=p.setup_id; intent.plan_id=p.plan_id; intent.position_id=p.identifier; intent.ticket.present=true; intent.ticket.value=p.ticket;
      intent.action=correction ? "tp_correction" : "sltp"; intent.status="unknown"; intent.created_server=a.server_epoch;
      intent.requested_sl=sl; intent.requested_tp=tp;
      int index=ArraySize(next.intents); ArrayResize(next.intents,index+1); next.intents[index]=intent;
      if(!Commit(next,error)) return false;
      long sequence=m_state.value.journal.sequence,generation=m_state.value.journal.owner_generation;
      AZAccountSnapshot fresh; if(!m_broker.Snapshot(fresh,error) || !SameMaterial(a,fresh)) return Status(index,"cancelled",error) && AZFail(error,"amend_snapshot_changed","material state changed during durable save");
      MqlTradeRequest request; MqlTradeResult result; MqlTradeCheckResult check; ZeroMemory(request); ZeroMemory(result); ZeroMemory(check);
      request.action=TRADE_ACTION_SLTP; request.position=(ulong)StringToInteger(p.ticket); request.symbol=p.envelope.binding.symbol;
      request.magic=(ulong)StringToInteger(p.envelope.binding.magic); request.sl=sl; request.tp=tp; request.comment=intent.id;
      if(!m_broker.Check(request,check,error) || (check.retcode!=0 && check.retcode!=TRADE_RETCODE_DONE)) return Status(index,"cancelled",error) && AZFail(error,"amend_check_denied","native stops/freeze validation denied amendment");
      AZAccountSnapshot boundary; if(!m_broker.Snapshot(boundary,error) || !SameMaterial(fresh,boundary)) return Status(index,"cancelled",error) && AZFail(error,"amend_boundary_changed","material snapshot changed after check");
      if(!correction)
      {
         double final_stop=0; bool converted=false;
         for(int i=0;i<ArraySize(boundary.positions);i++) if(boundary.positions[i].identifier==p.identifier && boundary.positions[i].ticket==p.ticket)
            converted=AZBECostStop(m_broker,boundary.positions[i],p.be_policy,p.envelope.binding,final_stop,error);
         if(!converted || final_stop!=sl) return Status(index,"cancelled",error) && AZFail(error,"be_cost_stop_changed","current native BE conversion changed after check");
      }
      AZAccountSnapshot final_sample;
      if(!m_broker.Snapshot(final_sample,error)) return Status(index,"cancelled",error) && AZFail(error,"amend_boundary_changed","fresh final native sample unavailable");
      if(!correction && (final_sample.server_epoch<p.be_signal_close || final_sample.server_epoch-p.be_signal_close>15))
         return Status(index,"cancelled",error) && AZFail(error,"be_signal_expired","native conversion crossed rejection deadline");
      if(!AZLiveClockReady(final_sample,m_ready,error))
      { string reason=error.code; return Status(index,"cancelled",error) && AZFail(error,reason,"clock acquisition expired before amendment send"); }
      if(!SameMaterial(boundary,final_sample) || m_state.value.journal.sequence!=sequence || m_state.value.journal.owner_generation!=generation)
         return Status(index,"cancelled",error) && AZFail(error,"amend_boundary_changed","final native material/owner/sequence changed");
      m_broker.Send(request,result,error); // Unknown remains durable regardless of callback.
      return true;
   }
public:
   CAZExecutor(IAZBroker *broker,CAZJournal *journal,CAZMutableState *state)
   { m_broker=broker; m_journal=journal; m_state=state; m_from=0; m_reconciliation_sequence=0; m_busy=false; }
   void SetReadiness(const AZReadiness &ready,const long history_from) { m_ready=ready; m_from=history_from; }
   void SetBEPolicy(const AZBEPolicy &policy) { m_be_policy=policy; }
   long ReconciliationSequence() { return m_reconciliation_sequence; }
   bool LastReconciled(AZAccountSnapshot &snapshot,AZError &error)
   {
      if(!m_reconciled.complete || !AZBindingSame(m_reconciled.envelope.binding,m_state.value.envelope.binding))
         return AZFail(error,"execution_unreconciled","no successful native history/snapshot reconciliation");
      snapshot=m_reconciled; return true;
   }
   bool Enter(const AZSetup &setup,datetime now_utc,AZDecision &decision,AZError &error)
   {
      if(!Available(error) || m_busy) return AZFail(error,"execution_busy","serialized execution required");
      m_busy=true; bool ok=EnterOne(setup,now_utc,decision,error); m_busy=false; return ok;
   }
   bool EnterBatch(const AZSetup &setups[],datetime now_utc,AZDecision &decisions[],AZError &error)
   {
      ArrayResize(decisions,0);
      // Strategy emits S04 first, then opening; retain original order within each source.
      for(int family=0;family<2;family++) for(int i=0;i<ArraySize(setups);i++)
      {
         bool opening=setups[i].shared.family=="opening"; if(opening!=(family==1)) continue;
         AZDecision d; Enter(setups[i],now_utc,d,error); int n=ArraySize(decisions); ArrayResize(decisions,n+1); decisions[n]=d;
         AZEvent events[]; if(!Reconcile(now_utc,events,error)) return false;
         if(Unresolved()) return AZFail(error,"execution_unresolved","serial queue waits for complete broker acceptance proof");
      }
      return true;
   }
   private:
   bool ReconcileOne(datetime now_utc,AZEvent &events[],AZError &error)
   {
      ArrayResize(events,0); if(!Available(error)) return AZFail(error,"execution_busy","serialized reconciliation required");
      AZAccountSnapshot a; AZBrokerHistory h;
      if(!m_broker.Snapshot(a,error) || !AZSnapshotValid(a,error) || !AZBindingSame(a.envelope.binding,m_state.value.envelope.binding) ||
         !m_broker.History((datetime)m_from,(datetime)a.server_epoch,h,error) || !OwnHistory(h,a,error)) return false;
      AZState next=m_state.value; AZEvent pending[];
      // Manual consent has its own exact tuple; never bot source/entry history.
      for(int i=0;i<ArraySize(next.manual);i++)
      {
         AZManualRecord r=next.manual[i]; if(r.status=="released") continue;
         bool matched=false;
         for(int j=0;j<ArraySize(a.positions);j++)
         {
            if(r.amendment_phase=="unknown" && AZManualSelectionSame(r,a.positions[j],r.pending_sl))
            {
               if(!ProtectionEvents(next,a,r.amendment_id,r.consent.ticket,r.consent.identifier,"","",true,error)) return false;
               r.expected_stop=r.pending_sl; r.amendment_phase="filled"; r.status="be_set"; r.reason="exact server SLTP confirmed"; matched=true;
            }
            else if(AZManualSelectionSame(r,a.positions[j],r.expected_stop)) matched=true;
         }
         if(!matched) { r.status="blocked"; r.reason="manual position absent or changed; original consent retained"; }
         next.manual[i]=r;
      }
      // Amendments reconcile only exact owned ticket/identifier and exact server SLTP.
      for(int i=0;i<ArraySize(next.intents);i++) if(next.intents[i].action!="entry" && next.intents[i].status=="unknown")
      {
         for(int j=0;j<ArraySize(a.positions);j++) if(a.positions[j].identifier==next.intents[i].position_id &&
            next.intents[i].ticket.present && a.positions[j].ticket==next.intents[i].ticket.value && a.positions[j].magic==a.envelope.binding.magic &&
            a.positions[j].symbol==a.envelope.binding.symbol && a.positions[j].stop==next.intents[i].requested_sl && a.positions[j].target==next.intents[i].requested_tp)
         {
            if(!ProtectionEvents(next,a,next.intents[i].id,a.positions[j].ticket,a.positions[j].identifier,next.intents[i].order_id,next.intents[i].setup_id,next.intents[i].action=="sltp",error)) return false;
            next.intents[i].status="filled";
         }
      }
      for(int i=0;i<ArraySize(next.intents);i++)
      {
         AZIntent intent=next.intents[i]; if(intent.action!="entry" || intent.status=="cancelled" || intent.status=="rejected") continue;
         int order=-1;
         for(int j=0;j<ArraySize(h.orders);j++) if(h.orders[j].comment==intent.id || (StringLen(intent.order_id)>0 && h.orders[j].ticket==intent.order_id))
         { if(order>=0) return AZFail(error,"execution_order_ambiguous","multiple native orders for one durable intent"); order=j; }
         if(order<0)
         {
            if(intent.status=="filled" || StringLen(intent.position_id)>0) return AZFail(error,"execution_order_missing","owned fill requires retained complete matching native order proof");
            continue; // Absence, even an empty complete read, is not nonacceptance proof.
         }
         string saved_digest;
         if(!AZPlanDigest(intent.plan,saved_digest) || saved_digest!=intent.plan.proof_digest)
            return AZFail(error,"execution_saved_plan_mutated","immutable original plan proof changed");
         AZHistoryOrder o=h.orders[order];
         if(!AZDecimalID(o.ticket) || o.symbol!=a.envelope.binding.symbol || o.magic!=a.envelope.binding.magic || o.comment!=intent.id ||
            o.direction!=intent.plan.direction || o.created_server<intent.created_server || o.initial_lots!=intent.plan.lots || o.stop!=intent.plan.stop)
            return AZFail(error,"execution_order_conflict","native order disagrees with original bound protected intent");
         next.intents[i].order_id=o.ticket;
         double filled=0,exited=0,value=0,open_cash=0,total_cash=0; string identifier=""; long first_fill=0; int first_open=-1,last_open=-1,last_close=-1;
         for(int j=0;j<ArraySize(h.deals);j++) if(h.deals[j].kind=="open" && h.deals[j].order_id==o.ticket)
         {
            AZCashDeal d=h.deals[j];
            if(!AZDecimalID(d.id) || !AZDecimalID(d.position_id) || d.symbol!=o.symbol || d.magic!=o.magic || d.direction!=o.direction ||
               !AZPositive(d.lots) || !AZPositive(d.price) || d.server_epoch<intent.created_server || (identifier!="" && identifier!=d.position_id))
               return AZFail(error,"execution_fill_conflict","fill ownership, volume or stable identifier disagrees");
            if(first_fill==0 || d.server_epoch<first_fill) first_fill=d.server_epoch;
            if(first_open<0 || d.server_msc<h.deals[first_open].server_msc) first_open=j;
            if(last_open<0 || d.server_msc>h.deals[last_open].server_msc) last_open=j;
            identifier=d.position_id; filled+=d.lots; value+=d.lots*d.price; open_cash+=d.cash;
         }
         if(filled==0)
         { if(o.status=="rejected" || o.status=="cancelled") next.intents[i].status=o.status; continue; }
         if(filled>intent.plan.lots+1e-8 || !AZNonnegative(o.remaining_lots) || MathAbs(filled+o.remaining_lots-intent.plan.lots)>1e-8 || identifier!=o.position_id) return AZFail(error,"execution_volume_conflict","overfill or order identifier mismatch");
         datetime fill_utc=0; AZClockMap use_map; AZReadinessClock(m_ready,use_map); if(!AZMapTime(first_fill,use_map,fill_utc,error)) return false;
         for(int j=0;j<ArraySize(h.deals);j++) if(h.deals[j].position_id==identifier && h.deals[j].kind=="close")
         {
            AZCashDeal d=h.deals[j]; if(d.symbol!=o.symbol || d.direction==o.direction || !AZPositive(d.lots) || d.server_epoch<first_fill) return AZFail(error,"execution_exit_conflict","exit proof does not match owned position");
            exited+=d.lots; if(last_close<0 || d.server_msc>h.deals[last_close].server_msc) last_close=j;
         }
         for(int j=0;j<ArraySize(h.deals);j++) if(h.deals[j].position_id==identifier) total_cash+=h.deals[j].cash;
         if(exited>filled+1e-8) return AZFail(error,"execution_volume_conflict","exit volume exceeds proven fills");
         int live=-1; for(int j=0;j<ArraySize(a.positions);j++) if(a.positions[j].identifier==identifier) { if(live>=0) return AZFail(error,"execution_duplicate_position","stable identifier repeated"); live=j; }
         double remaining=filled-exited; int tracked=-1,previous=-1;
         for(int j=0;j<ArraySize(m_state.value.positions);j++) if(m_state.value.positions[j].identifier==identifier) previous=j;
         bool first_observation=StringLen(m_state.value.intents[i].position_id)==0;
         string position_ticket=live>=0 ? a.positions[live].ticket : previous>=0 ? m_state.value.positions[previous].ticket : "";
         if(first_observation && !DealEvent("position_opened",intent,h.deals[first_open],position_ticket,open_cash,pending,error)) return false;
         if(remaining<=1e-8 && (first_observation || previous>=0))
         { if(last_close<0 || !DealEvent("position_closed",intent,h.deals[last_close],position_ticket,total_cash,pending,error)) return false; }
         else if(previous>=0 && m_state.value.positions[previous].lots!=remaining)
         {
            int latest=filled>m_state.value.positions[previous].filled_lots ? last_open : last_close;
            if(latest<0 || !DealEvent("position_volume",intent,h.deals[latest],position_ticket,total_cash,pending,error)) return false;
         }
         for(int j=0;j<ArraySize(next.positions);j++) if(next.positions[j].identifier==identifier) tracked=j;
         if(remaining>1e-8 && live<0) return AZFail(error,"execution_position_missing","absence requires matched full native exit proof");
         if(live>=0)
         {
            AZBrokerPosition p=a.positions[live];
            if(p.magic!=o.magic || p.symbol!=o.symbol || p.direction!=o.direction || MathAbs(p.lots-remaining)>1e-8 || MathAbs(p.entry-value/filled)>1e-7)
               return AZFail(error,"execution_position_conflict","live ticket/identifier/volume/price/protection conflict");
            if(tracked<0)
            {
               bool consumed=false; for(int j=0;j<ArraySize(next.consumed_regions);j++) if(next.consumed_regions[j].setup_id==intent.setup_id) consumed=true;
               if(!consumed && !AZRegionConsume(intent.plan.setup,fill_utc,next,error)) return false;
               tracked=ArraySize(next.positions); ArrayResize(next.positions,tracked+1); AZPositionState pstate;
               pstate.envelope.binding=a.envelope.binding; pstate.setup=intent.plan.setup; pstate.setup_id=intent.setup_id; pstate.plan_id=intent.plan_id;
               pstate.management_start=first_fill; pstate.managed_close=first_fill; pstate.original_tick_size=p.spec.tick_size;
               pstate.be_policy=intent.be_policy;
               pstate.direction=intent.plan.direction; pstate.original_atr=intent.plan.setup.atr; pstate.initial_stop=intent.plan.stop; next.positions[tracked]=pstate;
            }
            AZPositionState owned=next.positions[tracked]; AZIntent proven=next.intents[i]; proven.position_id=identifier;
            double expected_sl=0,expected_tp=0; ExpectedProtection(next,proven,expected_sl,expected_tp);
            if(p.stop!=expected_sl || p.target!=expected_tp) Quarantine(next,proven,p,a,expected_sl,expected_tp);
            owned.identifier=identifier; owned.order_id=o.ticket; owned.ticket=p.ticket;
            owned.entry=value/filled; owned.current_stop=expected_sl; owned.lots=remaining; owned.filled_lots=filled; owned.closed_lots=exited;
            int econ=AZEconomicsIndex(a,p.symbol); AZSymbolSpec spec=p.spec;
            if(!p.spec_ready) return AZFail(error,"execution_fill_spec_missing","actual-fill target requires target tick specification");
            owned.target=Target(intent,owned.entry,spec);
            if(!m_broker.CalcProfit(AZOrderType(owned.direction),p.symbol,filled,owned.entry,owned.initial_stop,owned.price_loss,error)) return false;
            owned.price_loss=-owned.price_loss; next.positions[tracked]=owned;
         }
         else if(remaining<=1e-8)
         {
            bool consumed=false; for(int j=0;j<ArraySize(next.consumed_regions);j++) if(next.consumed_regions[j].setup_id==intent.setup_id) consumed=true;
            if(!consumed && !AZRegionConsume(intent.plan.setup,fill_utc,next,error)) return false;
            if(tracked>=0) { for(int j=tracked+1;j<ArraySize(next.positions);j++) next.positions[j-1]=next.positions[j]; ArrayResize(next.positions,ArraySize(next.positions)-1); }
         }
         next.intents[i].position_id=identifier; next.intents[i].status=(o.status=="filled" || o.status=="cancelled" || o.status=="rejected") ? "filled" : "unknown";
      }
      // Reject unexplained same-magic positions instead of silently adopting them.
      for(int i=0;i<ArraySize(a.positions);i++) if(a.positions[i].magic==a.envelope.binding.magic)
      { bool found=false; for(int j=0;j<ArraySize(next.positions);j++) if(next.positions[j].identifier==a.positions[i].identifier && next.positions[j].ticket==a.positions[i].ticket) found=true; if(!found) return AZFail(error,"execution_unexplained_owned","same-magic position lacks original durable intent/history"); }
      for(int i=0;i<ArraySize(next.positions);i++)
      { bool found=false; for(int j=0;j<ArraySize(a.positions);j++) if(next.positions[i].identifier==a.positions[j].identifier) found=true; if(!found) return AZFail(error,"execution_exit_unproven","tracked position absent without matched full exit history"); }
      for(int i=0;i<ArraySize(pending);i++)
      {
         AZEvent durable=pending[i];
         if(durable.name=="position_opened") durable.name="entry_filled";
         else if(durable.name=="position_closed") durable.name="position_exit";
         if(!AZQueueEvent(next,durable,error)) return false;
      }
      if(!AZStateEqualInternal(next,m_state.value)) { if(!Commit(next,error)) return false; }
      ArrayResize(events,ArraySize(pending)); for(int i=0;i<ArraySize(pending);i++) events[i]=pending[i];
      // Volatile receipt progress is separate from later readiness/target work.
      // No early/partial history or failed durable reconciliation advances it.
      if(m_reconciliation_sequence==LONG_MAX) return AZFail(error,"execution_receipt_exhausted","restart required before further phase receipts");
      m_reconciled=a; m_reconciliation_sequence++;
      if(Unresolved()) return AZFail(error,"execution_unknown","unresolved entry/amendment reserves exposure; no resend");
      if(!Rebind(a,"","",0,error)) return false;
      // Correct fixed TP from proven actual fill; no SL, volume or close fallback.
      if(!m_ready.observe) for(int i=0;i<ArraySize(m_state.value.positions);i++)
         for(int j=0;j<ArraySize(a.positions);j++) if(m_state.value.positions[i].identifier==a.positions[j].identifier && m_state.value.positions[i].target!=a.positions[j].target)
            return SubmitAmend(i,m_state.value.positions[i].current_stop,m_state.value.positions[i].target,true,error);
      error.code=""; error.message=""; return true;
   }
   bool AZStateEqualInternal(const AZState &a,const AZState &b)
   { string one,two; return AZExecutionStateDigest(a,one) && AZExecutionStateDigest(b,two) && one==two; }
public:
   bool Reconcile(datetime now_utc,AZEvent &events[],AZError &error)
   {
      if(!Available(error) || m_busy) return AZFail(error,"execution_busy","serialized reconciliation required");
      m_busy=true; bool ok=ReconcileOne(now_utc,events,error); m_busy=false; return ok;
   }
   bool Amend(string position_id,double sl,double tp,AZError &error)
   {
      if(!Available(error) || m_busy) return AZFail(error,"execution_busy","serialized amendment required");
      if(!AZDecimalID(position_id) || Unresolved()) return AZFail(error,"amend_disarmed_or_unknown","exact owned identifier and resolved execution required");
      AZAccountSnapshot snapshot; datetime utc=0; AZClockMap use_map; AZReadinessClock(m_ready,use_map);
      if(!m_broker.Snapshot(snapshot,error) || !AZMapTime(snapshot.server_epoch,use_map,utc,error)) return false;
      m_busy=true; AZEvent events[];
      if(!ReconcileOne(utc,events,error)) { m_busy=false; return false; }
      for(int i=0;i<ArraySize(m_state.value.positions);i++) if(m_state.value.positions[i].identifier==position_id)
      { bool ok=SubmitAmend(i,sl,tp,false,error); m_busy=false; return ok; }
      m_busy=false; return AZFail(error,"amend_position_unknown","exact owned stable identifier required");
   }
private:
   bool ManualCancel(const int index,AZError &error,const string reason)
   {
      AZState next=m_state.value; next.manual[index].amendment_phase="cancelled"; next.manual[index].reason=reason;
      return Commit(next,error) && AZFail(error,reason,"manual SLTP cancelled before send");
   }
   bool SubmitManual(const int index,const double sl,AZError &error)
   {
      if(m_ready.observe || Unresolved()) return AZFail(error,"manual_disarmed_or_unknown","resolved execution and request mode required");
      AZAccountSnapshot a; if(!m_broker.Snapshot(a,error) || !AZSnapshotValid(a,error) || !Rebind(a,"","",0,error)) return false;
      AZManualRecord r=m_state.value.manual[index]; string reasons[];
      if(!AZManualStopImprovementReady(a,m_state.value,m_ready,r,sl,reasons))
         return AZFail(error,ArraySize(reasons)>0 ? reasons[0] : "manual_guard","consent-backed BE denied");
      double expected=0; bool target=false;
      for(int i=0;i<ArraySize(a.positions);i++) if(AZManualSelectionSame(r,a.positions[i],r.expected_stop))
      { target=AZBECostStop(m_broker,a.positions[i],r.consent.be_policy,a.envelope.binding,expected,error); break; }
      if(!target || expected!=sl) return AZFail(error,"manual_be_cost_changed","exact configured cost-aware BE required");
      AZState next=m_state.value;
      r.amendment_id="MB"+r.consent.id+"-"+IntegerToString(next.journal.sequence+1); r.amendment_phase="unknown"; r.pending_sl=sl;
      next.manual[index]=r; if(!Commit(next,error)) return false;
      long sequence=m_state.value.journal.sequence,generation=m_state.value.journal.owner_generation;
      AZAccountSnapshot fresh;
      if(!m_broker.Snapshot(fresh,error) || !SameMaterial(a,fresh) || !Rebind(fresh,"","",sequence,error,r.amendment_id) ||
         !AZManualStopImprovementReady(fresh,m_state.value,m_ready,r,sl,reasons,r.amendment_id,sequence,generation))
         return ManualCancel(index,error,"manual_snapshot_changed");
      MqlTradeRequest request; MqlTradeResult result; MqlTradeCheckResult check; ZeroMemory(request); ZeroMemory(result); ZeroMemory(check);
      request.action=TRADE_ACTION_SLTP; request.position=(ulong)StringToInteger(r.consent.ticket); request.symbol=r.consent.symbol;
      request.magic=(ulong)StringToInteger(r.consent.magic); request.sl=sl; request.tp=r.consent.target; request.comment=r.amendment_id;
      if(!m_broker.CheckManual(r,request,check,error) || (check.retcode!=0 && check.retcode!=TRADE_RETCODE_DONE))
         return ManualCancel(index,error,"manual_check_denied");
      AZAccountSnapshot boundary;
      if(!m_broker.Snapshot(boundary,error) || !SameMaterial(fresh,boundary) || m_state.value.journal.sequence!=sequence ||
         m_state.value.journal.owner_generation!=generation || !Rebind(boundary,"","",sequence,error,r.amendment_id) ||
         !AZManualStopImprovementReady(boundary,m_state.value,m_ready,r,sl,reasons,r.amendment_id,sequence,generation))
         return ManualCancel(index,error,"manual_boundary_changed");
      double final_stop=0; bool converted=false;
      for(int i=0;i<ArraySize(boundary.positions);i++) if(AZManualSelectionSame(r,boundary.positions[i],r.expected_stop))
         converted=AZBECostStop(m_broker,boundary.positions[i],r.consent.be_policy,boundary.envelope.binding,final_stop,error);
      if(!converted || final_stop!=sl) return ManualCancel(index,error,"manual_be_cost_changed");
      AZAccountSnapshot final_sample;
      if(!m_broker.Snapshot(final_sample,error)) return ManualCancel(index,error,"manual_boundary_changed");
      if(final_sample.server_epoch<r.amendment_close || final_sample.server_epoch-r.amendment_close>15)
         return ManualCancel(index,error,"be_signal_expired");
      if(!AZLiveClockReady(final_sample,m_ready,error)) { string reason=error.code; return ManualCancel(index,error,reason); }
      if(!SameMaterial(boundary,final_sample) || m_state.value.journal.sequence!=sequence || m_state.value.journal.owner_generation!=generation)
         return ManualCancel(index,error,"manual_boundary_changed");
      // A timeout/false/rejected response is still acceptance-unknown. No resend.
      m_broker.SendManual(r,request,result,error); return true;
   }
public:
   bool AmendManual(const string consent_id,const double sl,AZError &error)
   {
      if(!Available(error) || m_busy) return AZFail(error,"execution_busy","serialized manual amendment required");
      m_busy=true;
      for(int i=0;i<ArraySize(m_state.value.manual);i++) if(m_state.value.manual[i].consent.id==consent_id)
      { bool ok=SubmitManual(i,sl,error); m_busy=false; return ok; }
      m_busy=false; return AZFail(error,"manual_consent_unknown","explicit durable consent ID required");
   }
};
#endif
