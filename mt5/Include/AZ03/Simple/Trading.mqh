#ifndef AZ03_SIMPLE_TRADING_MQH
#define AZ03_SIMPLE_TRADING_MQH
#include "Broker.mqh"
#include "Store.mqh"
#include "ClockCalendar.mqh"
#include "../Risk.mqh"
#include "../DailyLimits.mqh"
#include "../Management.mqh"
bool AZSimpleAccountFlat(const AZAccountSnapshot &a) { return ArraySize(a.positions)==0 && ArraySize(a.orders)==0; }
bool AZSimpleTradingUnresolved(const AZSimpleState &s)
{
   for(int i=0;i<ArraySize(s.engine.intents);i++) if(s.engine.intents[i].status!="filled" &&
      s.engine.intents[i].status!="rejected" && s.engine.intents[i].status!="cancelled") return true;
   return false;
}
bool AZSimpleCosts(const AZAccountSnapshot &a,const string symbol,AZCosts &c,AZError &e)
{
   int at=AZEconomicsIndex(a,symbol); if(at<0 || !AZEconomicsValid(a.economics[at],a.server_epoch))
      return AZFail(e,"simple_costs","current evidenced economics required");
   AZExecutionEconomics value=a.economics[at]; AZCosts out; out.envelope.binding=a.envelope.binding;
   out.economics_id=value.id; out.valid_from=value.valid_from; out.valid_until=value.valid_until; out.spread=a.quote.spread;
   out.commission.present=true; out.commission.value=value.commission_per_lot;
   out.slippage.present=true; out.slippage.value=value.deviation_per_lot;
   out.financing.present=true; out.financing.value=value.future_swap_per_lot; c=out; return true;
}
bool AZSimpleEntrySourceFresh(const AZSetup &setup,const AZSimpleState &s,const long server,AZError &e)
{
   datetime now=0,startup=0; long source=AZH1Epoch(setup.inversion_time);
   if(!AZMapTime(server,s.clock,now,e) || source<=0 || (long)now<source || (long)now-source>15 ||
      !AZMapTime(s.startup_cutoff,s.clock,startup,e) || source<=(long)startup)
      return AZFail(e,"entry_source_window_expired","new source close must be after startup and at most 15 seconds old");
   return true;
}
bool AZSimpleDaily(const AZBrokerHistory &h,const AZAccountSnapshot &a,const AZDailyEvidence &saved,AZDailyEvidence &evidence,AZDailyLimit &day,AZError &e)
{
   AZLedgerProof proof; if(!AZLedgerCoherent(h,a,proof,e)) return false;
   AZDailyEvidence current=saved;
   if(!proof.boundary_exposure)
   {
      AZDailyEvidence flat; flat.envelope.binding=a.envelope.binding; flat.id="flat-"+a.day;
      flat.source_id=h.coverage_id; flat.day=a.day; flat.method="flat_ledger"; flat.verified=true;
      flat.boundary_server=AZServerMidnight(a.server_epoch); flat.valid_until_server=flat.boundary_server+86400;
      flat.starting_balance=proof.starting_balance; flat.starting_equity=proof.starting_balance;
      flat.daily_fraction=.03; flat.total_floor=90000; flat.operational_buffer=200; current=flat;
   }
   // Official midnight observations cannot be rebound to a different ledger by
   // inference. Flat recomputation alone is a factual consequence of proof.
   if(!proof.boundary_exposure)
   { current.history_id=h.id; current.ledger_digest=proof.digest; current.current_ledger_balance=proof.current_balance; }
   if(!AZDailyBaseline(h,a,current,day,e)) return false; evidence=current; return true;
}
// Pure financial part of AZAdmission, with real snapshot/day inputs and no
// legacy ownership/readiness objects. Source/cache/region are checked by caller.
bool AZSimpleAdmission(const AZPlan &p,const AZAccountSnapshot &a,const AZState &s,const AZDailyLimit &d,AZError &e)
{
   if(!a.trade_allowed || !a.expert_allowed || !a.connected || !a.hedge || a.currency!="USD" ||
      !AZBindingSame(p.envelope.binding,a.envelope.binding) || !AZBindingSame(d.envelope.binding,a.envelope.binding) ||
      d.snapshot_id!=a.id || d.day!=a.day || d.boundary_server!=AZServerMidnight(a.server_epoch) ||
      d.valid_until_server!=d.boundary_server+86400 || a.server_epoch>=d.valid_until_server ||
      d.history_id=="" || StringLen(d.ledger_digest)!=64 || d.daily_fraction!=.03 || d.total_floor!=90000 ||
      d.operational_buffer!=200 || !AZPositive(d.starting_balance) || !AZPositive(d.starting_equity) ||
      MathAbs(d.loss_floor-.97*MathMax(d.starting_balance,d.starting_equity))>1e-7 ||
      !AZPositive(p.planned_price_loss) || p.planned_price_loss>1000+1e-8 || !AZNonnegative(p.cost_reserve) ||
      !AZNonnegative(p.required_margin)) return AZFail(e,"simple_admission_inputs","genuine same-day baseline and fixed original risk required");
   string reason; if(!AZRegionCheck(p.setup,s,reason)) return AZFail(e,reason,"original region lock");
   if(ArraySize(a.orders)>0) return AZFail(e,"pending_orders_unknown_risk","account-wide pending exposure prevents admission");
   double remaining=0,future=0,margins=0;
   for(int i=0;i<ArraySize(a.positions);i++)
   {
      AZBrokerPosition live=a.positions[i]; int at=AZEconomicsIndex(a,live.symbol);
      if(at<0 || !AZEconomicsValid(a.economics[at],a.server_epoch) || !live.valuation_ready || !live.quote_ready || !live.spec_ready ||
         live.economics_id!=a.economics[at].id || !AZDecimalID(live.ticket) || !AZDecimalID(live.identifier) || !AZDecimalID(live.magic) ||
         AZOrderType(live.direction)<0 || !AZPositive(live.lots) || !AZPositive(live.stop) || !AZPositive(live.entry) ||
         !AZQuoteValid(live.quote,live.symbol,a.server_epoch) || !AZNonnegative(live.remaining_price_loss) ||
         !AZNonnegative(live.future_cost_reserve) || !AZNonnegative(live.margin) ||
         (live.direction=="long" ? live.stop>=live.quote.bid : live.stop<=live.quote.ask) ||
         MathAbs(live.future_cost_reserve-live.lots*AZFutureCosts(a.economics[at]))>1e-7)
         return AZFail(e,"unknown_unprotected_or_unsupported_exposure","all account exposure requires native adverse risk and reserves");
      for(int j=0;j<i;j++) if(a.positions[j].ticket==live.ticket || a.positions[j].identifier==live.identifier)
         return AZFail(e,"duplicate_native_position","duplicate account inventory");
      remaining+=live.remaining_price_loss; future+=live.future_cost_reserve; margins+=live.margin;
   }
   double conservative=MathMin(a.balance,a.equity),required=remaining+future+p.planned_price_loss+p.cost_reserve;
   double floor=MathMax(d.total_floor,d.loss_floor)+d.operational_buffer;
   if(conservative-required<floor-1e-8) return AZFail(e,"aggregate_daily_or_total_floor","aggregate adverse risk breaches floor");
   double existing=MathMax(a.margin,margins),projected=existing+p.required_margin;
   if(conservative-required-projected<d.operational_buffer-1e-8 ||
      MathMin(a.free_margin,conservative-existing)<p.required_margin+required+d.operational_buffer-1e-8)
      return AZFail(e,"aggregate_margin_headroom","native margin and free-margin headroom required");
   return true;
}
class CAZSimpleTrading
{
private:
   AZSimpleProfile m_profile; IAZBroker *m_broker; CAZSimpleStore *m_store;
   AZAccountSnapshot m_account; AZBrokerHistory m_history; AZDailyLimit m_daily;
   bool m_configured,m_reconciled,m_storage_failed,m_candidate; string m_baseline_error;
   bool Available(AZSimpleState &s,AZError &e)
   {
      if(!m_configured || CheckPointer(m_broker)==POINTER_INVALID || CheckPointer(m_store)==POINTER_INVALID ||
         !AZBindingSame(s.binding,m_profile.binding) || s.profile_id!=m_profile.id || s.profile_version!=m_profile.version)
         return AZFail(e,"simple_trading_binding","bound profile, broker and genuine store required");
      return AZSimpleStateValid(s,m_profile.binding,e);
   }
   bool Save(AZSimpleState &next,AZSimpleState &s,AZError &e)
   {
      if(!m_store.Save(next,e)) { m_storage_failed=true; m_reconciled=false; return false; }
      s=next; return true;
   }
   bool Changed(const AZSimpleState &a,const AZSimpleState &b)
   {
      // Compare only compact trading components, never the strategy/feed history.
      CAZBinaryIO x,y; AZState l=a.engine,r=b.engine; uchar lb[],rb[];
      int n=ArraySize(l.positions),k=ArraySize(r.positions); x.Int(n); y.Int(k);
      for(int i=0;i<n;i++) AZStateCodeAZPositionState(x,l.positions[i]);
      for(int i=0;i<k;i++) AZStateCodeAZPositionState(y,r.positions[i]);
      n=ArraySize(l.intents); k=ArraySize(r.intents); x.Int(n); y.Int(k);
      for(int i=0;i<n;i++) AZStateCodeAZIntent(x,l.intents[i]);
      for(int i=0;i<k;i++) AZStateCodeAZIntent(y,r.intents[i]);
      n=ArraySize(l.consumed_regions); k=ArraySize(r.consumed_regions); x.Int(n); y.Int(k);
      for(int i=0;i<n;i++) AZStateCodeAZConsumedRegion(x,l.consumed_regions[i]);
      for(int i=0;i<k;i++) AZStateCodeAZConsumedRegion(y,r.consumed_regions[i]);
      AZStateCodeAZDailyEvidence(x,l.controls.baseline); AZStateCodeAZDailyEvidence(y,r.controls.baseline);
      if(!x.Bytes(lb) || !y.Bytes(rb) || ArraySize(lb)!=ArraySize(rb)) return true;
      for(int i=0;i<ArraySize(lb);i++) if(lb[i]!=rb[i]) return true;
      return false;
   }
   int Request(const AZSimpleState &s,const string id)
   { for(int i=0;i<ArraySize(s.requests);i++) if(s.requests[i].intent_id==id) return i; return -1; }
   bool TicketUnknown(const AZSimpleState &s,const string identifier)
   {
      for(int i=0;i<ArraySize(s.engine.intents);i++) if(s.engine.intents[i].action!="entry" &&
         s.engine.intents[i].position_id==identifier && s.engine.intents[i].status!="filled" &&
         s.engine.intents[i].status!="rejected" && s.engine.intents[i].status!="cancelled") return true;
      return false;
   }
   bool Fresh(const AZSetup &setup,const AZSimpleState &s,const AZAccountSnapshot &a,AZError &e)
   {
      if(!AZEntrySnapshotValid(a,e) || !AZBindingSame(a.envelope.binding,s.binding) || !AZBindingSame(setup.envelope.binding,s.binding)) return false;
      CAZSimpleClockCalendar cache; string reason; datetime now=0;
      if(!cache.Configure(m_profile,NULL,e) || !cache.Restore(s,e) || !cache.Ready(a.server_epoch,reason))
         return AZFail(e,reason=="" ? "simple_entry_cache" : reason,"current sourced clock/calendar/news unavailable");
      if(!AZSimpleEntrySourceFresh(setup,s,a.server_epoch,e) || !AZMapTime(a.server_epoch,s.clock,now,e)) return false;
      if((long)now<m_profile.created_utc || (long)now>=m_profile.expires_utc)
         return AZFail(e,"simple_profile_expired","current bound entry profile expired");
      return true;
   }
   string ID(const string prefix,const string key)
   { uchar bytes[]; string digest; StringToCharArray(key,bytes,0,StringLen(key),CP_UTF8); if(!AZBinaryDigest(bytes,digest)) return ""; return prefix+StringSubstr(digest,0,28); }
   bool CancelNoSend(const int at,AZSimpleState &s,AZError &e)
   {
      AZError cause=e; AZSimpleState next=s; next.engine.intents[at].status="cancelled";
      next.engine.intents[at].result_comment="No OrderSend: "+cause.code+": "+cause.message;
      for(int i=0;i<ArraySize(next.engine.attempts);i++) if(next.engine.attempts[i].id==next.engine.intents[at].id)
         next.engine.attempts[i].status="cancelled";
      m_reconciled=false;
      if(!Save(next,s,e)) return false; e=cause;
      if(e.code=="") AZFail(e,"simple_no_send","locally proved no-send abort; immutable request/attempt retained");
      return false;
   }
   bool Submit(AZIntent &intent,const MqlTradeRequest &request,AZSimpleState &s,AZError &e)
   {
      AZSimpleState next=s; int at=ArraySize(next.engine.intents); ArrayResize(next.engine.intents,at+1);
      intent.status="unknown"; next.engine.intents[at]=intent;
      int n=ArraySize(next.requests); ArrayResize(next.requests,n+1); next.requests[n].intent_id=intent.id; next.requests[n].request=request;
      if(intent.action=="entry")
      {
         n=ArraySize(next.engine.attempts); ArrayResize(next.engine.attempts,n+1);
         next.engine.attempts[n].id=intent.id; next.engine.attempts[n].setup_id=intent.setup_id;
         next.engine.attempts[n].status="unknown"; AZUTCText(AZH1Epoch(intent.plan.setup.inversion_time),next.engine.attempts[n].utc,e);
      }
      next.reconciliation_phase="unknown";
      // Intent and every native field are durable BEFORE the external effect.
      if(!Save(next,s,e)) return false;
      MqlTradeCheckResult check;
      if(!m_broker.Check(request,check,e) || (check.retcode!=0 && check.retcode!=TRADE_RETCODE_DONE))
      {
         AZFail(e,"simple_check_denied","no send occurred; durable attempt retained"); return CancelNoSend(at,s,e);
      }
      // A final real snapshot must preserve all material native facts. Never
      // silently resize/reprice the frozen durable request.
      if(intent.action=="entry")
      {
         double profit=0,margin=0;
         if(!m_broker.CalcProfit((int)request.type,request.symbol,request.volume,request.price,request.sl,profit,e) ||
            !m_broker.CalcMargin((int)request.type,request.symbol,request.volume,request.price,margin,e) ||
            profit!=-intent.plan.planned_price_loss || margin!=intent.plan.required_margin)
         { AZFail(e,"simple_send_conversion_changed","frozen native risk/margin conversion changed; no send"); return CancelNoSend(at,s,e); }
      }
      AZAccountSnapshot boundary; if(!m_broker.Snapshot(boundary,e) || !AZSnapshotValid(boundary,e)) return CancelNoSend(at,s,e);
      if(intent.action=="entry")
      {
         if(!Fresh(intent.plan.setup,s,boundary,e)) return CancelNoSend(at,s,e);
         AZAccountSnapshot reference=m_account,comparison=boundary;
         comparison.server_epoch=reference.server_epoch; comparison.day=reference.day; comparison.observed_msc=reference.observed_msc;
         string digest; if(!AZSnapshotDigest(comparison,digest) || digest!=reference.content_digest)
         { AZFail(e,"simple_send_boundary_changed","frozen plan account/quote/economics changed; no send"); return CancelNoSend(at,s,e); }
      }
      else
      {
         bool matches=false;
         for(int i=0;i<ArraySize(boundary.positions);i++)
         {
            AZBrokerPosition p=boundary.positions[i];
            if(p.ticket!=intent.ticket.value || p.identifier!=intent.position_id || p.symbol!=s.binding.symbol || p.magic!=s.binding.magic) continue;
            for(int j=0;j<ArraySize(m_account.positions);j++)
            {
               AZBrokerPosition previous=m_account.positions[j];
               if(previous.ticket==p.ticket && previous.identifier==p.identifier && previous.entry==p.entry && previous.lots==p.lots &&
                  previous.stop==p.stop && previous.target==p.target && p.quote_ready && p.spec_ready &&
                  AZQuoteValid(p.quote,p.symbol,boundary.server_epoch) && AZBindingSame(p.spec.envelope.binding,s.binding) &&
                  previous.spec.tick_size==p.spec.tick_size) matches=true;
            }
         }
         if(!matches) { AZFail(e,"simple_amend_boundary_changed","selected own position changed after durable amendment; no send"); return CancelNoSend(at,s,e); }
         if(intent.action=="sltp")
         {
            long source=0;
            for(int i=0;i<ArraySize(s.engine.positions);i++) if(s.engine.positions[i].identifier==intent.position_id)
               source=s.engine.positions[i].be_signal_close;
            if(source<=0 || boundary.server_epoch<source || boundary.server_epoch-source>15)
            { AZFail(e,"simple_be_signal_expired","latest genuine reversal is more than 15 seconds old; no send"); return CancelNoSend(at,s,e); }
         }
      }
      MqlTradeResult result; AZError send_error; bool returned=m_broker.Send(request,result,send_error); e=send_error;
      if(!returned && send_error.code==AZ_SIMPLE_NATIVE_NO_ORDER_SEND) return CancelNoSend(at,s,e);
      next=s; AZIntent observed=next.engine.intents[at]; observed.send_returned=returned; observed.result_seen=true;
      observed.result_retcode=result.retcode; observed.result_comment=result.comment;
      if(result.order>0) observed.order_id=(string)result.order;
      if(result.deal>0) observed.result_deal_id=(string)result.deal;
      observed.result_request_id=(string)result.request_id; next.engine.intents[at]=observed;
      m_reconciled=false;
      if(!Save(next,s,e)) return false;
      // Result is a hint, never ownership/filled/rejected proof. History decides.
      if(!returned) { e=send_error; if(e.code=="") AZFail(e,"simple_send_unknown","outcome requires reconciliation"); return false; }
      return true;
   }
   bool ReconcileEntry(const int index,AZSimpleState &next,const AZAccountSnapshot &a,const AZBrokerHistory &h,
      string &closed_ids[],string &closed_setups[],AZError &e)
   {
      AZIntent intent=next.engine.intents[index]; if(intent.status=="cancelled" || intent.status=="rejected") return true;
      int order=-1;
      for(int j=0;j<ArraySize(h.orders);j++) if(h.orders[j].comment==intent.id || (StringLen(intent.order_id)>0 && h.orders[j].ticket==intent.order_id))
      { if(order>=0) return AZFail(e,"simple_order_ambiguous","multiple native orders for one intent"); order=j; }
      if(order<0) return StringLen(intent.position_id)==0 && intent.status!="filled" ? true : AZFail(e,"simple_order_missing","retained filled order proof missing");
      AZHistoryOrder o=h.orders[order]; string digest; int request=Request(next,intent.id);
      if(!AZPlanDigest(intent.plan,digest) || digest!=intent.plan.proof_digest || !AZDecimalID(o.ticket) ||
         o.symbol!=next.binding.symbol || o.magic!=next.binding.magic || o.comment!=intent.id ||
         o.direction!=intent.plan.direction || o.created_server<intent.created_server ||
         o.initial_lots!=intent.plan.lots || o.stop!=intent.plan.stop || o.target!=intent.plan.target ||
         (StringLen(intent.order_id)>0 && intent.order_id!=o.ticket)) return AZFail(e,"simple_order_conflict","native order disagrees with immutable original intent");
      if(request>=0)
      {
         MqlTradeRequest r=next.requests[request].request;
         if(r.action!=TRADE_ACTION_DEAL || r.comment!=intent.id || r.symbol!=o.symbol || (string)r.magic!=o.magic ||
            r.volume!=o.initial_lots || r.sl!=o.stop || r.tp!=o.target || r.price!=intent.plan.entry ||
            (int)r.type!=AZOrderType(o.direction) || r.type_filling!=ORDER_FILLING_FOK)
            return AZFail(e,"simple_request_conflict","saved native request differs from proved lineage");
      }
      double filled=0,closed=0,value=0; string identifier=""; long first=0;
      for(int j=0;j<ArraySize(h.deals);j++) if(h.deals[j].kind=="open" && h.deals[j].order_id==o.ticket)
      {
         AZCashDeal d=h.deals[j];
         if(!AZDecimalID(d.id) || !AZDecimalID(d.position_id) || d.symbol!=o.symbol || d.magic!=o.magic || d.direction!=o.direction ||
            !AZPositive(d.lots) || !AZPositive(d.price) || d.server_epoch<intent.created_server ||
            (identifier!="" && identifier!=d.position_id)) return AZFail(e,"simple_fill_conflict","native fill ownership/geometry conflict");
         identifier=d.position_id; filled+=d.lots; value+=d.lots*d.price; if(first==0 || d.server_epoch<first) first=d.server_epoch;
      }
      if(filled==0)
      { if(o.status=="rejected" || o.status=="cancelled") next.engine.intents[index].status=o.status; return true; }
      if(filled>o.initial_lots+1e-8 || identifier!=o.position_id || !AZNonnegative(o.remaining_lots) ||
         MathAbs(filled+o.remaining_lots-o.initial_lots)>1e-8 || (o.status=="filled" && o.remaining_lots>1e-8))
         return AZFail(e,"simple_volume_conflict","native fills and residual volume disagree");
      for(int j=0;j<ArraySize(h.deals);j++) if(h.deals[j].position_id==identifier && h.deals[j].kind=="close")
      {
         AZCashDeal d=h.deals[j];
         if(d.symbol!=o.symbol || d.direction==o.direction || !AZPositive(d.lots) || d.server_epoch<first)
            return AZFail(e,"simple_exit_conflict","native exit does not belong to original position");
         closed+=d.lots;
      }
      if(closed>filled+1e-8) return AZFail(e,"simple_exit_volume","exit exceeds original fills");
      bool consumed=false; for(int j=0;j<ArraySize(next.engine.consumed_regions);j++)
         if(next.engine.consumed_regions[j].setup_id==intent.setup_id) consumed=true;
      datetime utc; if(!consumed && (!AZMapTime(first,next.clock,utc,e) || !AZRegionConsume(intent.plan.setup,utc,next.engine,e))) return false;
      int live=-1,tracked=-1;
      for(int j=0;j<ArraySize(a.positions);j++) if(a.positions[j].identifier==identifier)
      { if(live>=0) return AZFail(e,"simple_duplicate_position","repeated native stable identifier"); live=j; }
      for(int j=0;j<ArraySize(next.engine.positions);j++) if(next.engine.positions[j].identifier==identifier) tracked=j;
      double remaining=filled-closed;
      if(remaining>1e-8)
      {
         if(live<0) return AZFail(e,"simple_position_missing","absence is not native exit proof");
         AZBrokerPosition p=a.positions[live];
         if(p.magic!=o.magic || p.symbol!=o.symbol || p.direction!=o.direction || MathAbs(p.lots-remaining)>1e-8 ||
            MathAbs(p.entry-value/filled)>1e-7 || !p.spec_ready)
            return AZFail(e,"simple_position_conflict","selected live position differs from proved lineage");
         AZPositionState own;
         if(tracked>=0) own=next.engine.positions[tracked];
         else
         {
            own.envelope.binding=next.binding; own.setup=intent.plan.setup; own.setup_id=intent.setup_id; own.plan_id=intent.plan_id;
            own.original_atr=intent.plan.setup.atr; own.initial_stop=intent.plan.stop; own.current_stop=intent.plan.stop;
            own.original_tick_size=p.spec.tick_size; own.management_start=first; own.managed_close=first; own.be_policy=intent.be_policy;
            own.direction=intent.plan.direction;
         }
         // Unknown SLTP belongs only to its selected ticket. Keep expected stop
         // rather than silently accepting a manual/foreign protection change.
         own.identifier=identifier; own.ticket=p.ticket; own.order_id=o.ticket; own.entry=value/filled;
         own.lots=remaining; own.filled_lots=filled; own.closed_lots=closed;
         own.target=AZSimpleTarget(own.direction,own.entry,own.initial_stop,p.spec);
         double price=0; if(!m_broker.CalcProfit(AZOrderType(own.direction),p.symbol,filled,own.entry,own.initial_stop,price,e) ||
            !MathIsValidNumber(price) || price>=0) return AZFail(e,"simple_original_risk","original fill/SL conversion unavailable");
         own.price_loss=-price;
         if(tracked<0) { tracked=ArraySize(next.engine.positions); ArrayResize(next.engine.positions,tracked+1); }
         next.engine.positions[tracked]=own;
      }
      else if(tracked>=0)
      { for(int j=tracked+1;j<ArraySize(next.engine.positions);j++) next.engine.positions[j-1]=next.engine.positions[j]; ArrayResize(next.engine.positions,ArraySize(next.engine.positions)-1); }
      next.engine.intents[index].order_id=o.ticket; next.engine.intents[index].position_id=identifier;
      next.engine.intents[index].status=(o.status=="filled" || o.status=="cancelled" || o.status=="rejected") ? "filled" : "unknown";
      if(remaining<=1e-8 && next.engine.intents[index].status=="filled")
      {
         bool pending=false; for(int j=0;j<ArraySize(a.orders);j++) if(a.orders[j].ticket==o.ticket) pending=true;
         if(!pending) { int n=ArraySize(closed_ids); ArrayResize(closed_ids,n+1); ArrayResize(closed_setups,n+1);
            closed_ids[n]=identifier; closed_setups[n]=intent.setup_id; }
      }
      return true;
   }
   bool Amendment(const int at,const double sl,const double tp,const string action,AZSimpleState &s,AZError &e)
   {
      AZPositionState p=s.engine.positions[at]; AZIntent intent; intent.envelope.binding=s.binding; intent.action=action;
      intent.position_id=p.identifier; intent.ticket.present=true; intent.ticket.value=p.ticket; intent.setup_id=p.setup_id;
      intent.created_server=m_account.server_epoch; intent.requested_sl=sl; intent.requested_tp=tp; intent.observed_sl=p.current_stop;
      intent.id=ID(action=="tp_correction" ? "T3" : "B3",p.identifier+":"+IntegerToString(p.managed_close)+":"+DoubleToString(sl,8)+":"+DoubleToString(tp,8));
      for(int i=0;i<ArraySize(s.engine.intents);i++) if(s.engine.intents[i].id==intent.id)
      {
         // A locally proved no-send correction can be attempted afresh after
         // new reconciliation. Unknown amendments never reach this path.
         if(action!="tp_correction" || s.engine.intents[i].status!="cancelled" ||
            StringFind(s.engine.intents[i].result_comment,"No OrderSend: ")!=0)
            return AZFail(e,"simple_amendment_attempted","same immutable amendment already attempted");
         intent.id=ID("T3",intent.id+":"+IntegerToString(s.generation));
      }
      MqlTradeRequest r; ZeroMemory(r); r.action=TRADE_ACTION_SLTP; r.symbol=s.binding.symbol;
      r.magic=(ulong)StringToInteger(s.binding.magic); r.position=(ulong)StringToInteger(p.ticket);
      r.sl=sl; r.tp=tp; r.comment=intent.id; return Submit(intent,r,s,e);
   }
public:
   CAZSimpleTrading() { m_broker=NULL; m_store=NULL; m_configured=false; m_reconciled=false; m_storage_failed=false; m_candidate=false; }
   bool Configure(const AZSimpleProfile &profile,IAZBroker *broker,CAZSimpleStore *store,AZError &e)
   {
      m_configured=false; if(CheckPointer(broker)==POINTER_INVALID || CheckPointer(store)==POINTER_INVALID ||
         !AZSimpleProfileValid(profile,profile.binding,e)) return false;
      m_profile=profile; m_broker=broker; m_store=store; m_reconciled=false; m_storage_failed=false; m_candidate=false; m_configured=true; return true;
   }
   bool IdleForNetwork(const AZSimpleState &s)
   {
      return m_configured && !m_storage_failed && m_reconciled && !m_candidate && !AZSimpleTradingUnresolved(s) &&
         AZSimpleAccountFlat(m_account) && s.reconciliation_phase=="ready";
   }
   bool NetworkObservation(const AZSimpleState &s,AZAccountSnapshot &snapshot,AZError &e)
   {
      if(!m_configured || m_storage_failed || !m_reconciled || m_candidate || AZSimpleTradingUnresolved(s) ||
         s.reconciliation_phase!="ready" || CheckPointer(m_broker)==POINTER_INVALID ||
         !AZBindingSame(s.binding,m_profile.binding) || s.profile_id!=m_profile.id || s.profile_version!=m_profile.version) return false;
      // Cached reconciliation/status never authorizes networking. Observe the
      // complete bound inventory here even when raw protection bars are absent.
      AZAccountSnapshot current;
      if(!m_broker.Snapshot(current,e) || !AZSnapshotValid(current,e)) return false;
      if(!AZBindingSame(current.envelope.binding,s.binding))
         return AZFail(e,"simple_network_binding","fresh bound account inventory required");
      m_account=current; snapshot=current;
      return AZSimpleAccountFlat(current);
   }
   bool Observation(AZAccountSnapshot &snapshot)
   {
      AZError e; if(!m_configured || !AZSnapshotValid(m_account,e)) return false;
      snapshot=m_account; return true;
   }
   bool EntryReady(const AZSimpleState &s,string &reason)
   {
      reason="simple_execution_unreconciled";
      if(!m_configured || !m_reconciled || m_storage_failed || s.generation<=0 ||
         !AZBindingSame(s.binding,m_profile.binding) || s.profile_id!=m_profile.id || s.profile_version!=m_profile.version ||
         s.reconciliation_phase!="ready") return false;
      if(AZSimpleTradingUnresolved(s)) { reason="simple_execution_unknown"; return false; }
      if(m_baseline_error!="") { reason=m_baseline_error; return false; }
      if(m_daily.day!=m_account.day || m_daily.boundary_server!=AZServerMidnight(m_account.server_epoch) ||
         m_account.server_epoch>=m_daily.valid_until_server) { reason="daily_baseline_missing_or_expired"; return false; }
      AZError e; if(!AZEntrySnapshotValid(m_account,e)) { reason=e.code; return false; }
      if(!m_account.trade_allowed || !m_account.expert_allowed) { reason="broker_permissions"; return false; }
      if(ArraySize(m_account.orders)>0) { reason="pending_orders_unknown_risk"; return false; }
      CAZSimpleClockCalendar cache;
      if(!cache.Configure(m_profile,NULL,e) || !cache.Restore(s,e)) { reason=e.code; return false; }
      if(!cache.Ready(m_account.server_epoch,reason)) return false;
      datetime utc; if(!AZMapTime(m_account.server_epoch,s.clock,utc,e)) { reason=e.code; return false; }
      if((long)utc<m_profile.created_utc || (long)utc>=m_profile.expires_utc) { reason="simple_profile_expired"; return false; }
      reason=""; return true;
   }
   bool Reconcile(AZSimpleState &s,AZError &e)
   {
      m_reconciled=false; if(!Available(s,e) || m_storage_failed) return false;
      AZAccountSnapshot a; AZBrokerHistory h;
      if(!m_broker.Snapshot(a,e) || !AZSnapshotValid(a,e) || !AZBindingSame(a.envelope.binding,s.binding) ||
         !m_broker.History((datetime)m_profile.anchor.from_server,(datetime)a.server_epoch,h,e)) return false;
      if(!h.complete || !h.synchronized) return AZFail(e,"simple_history_incomplete","only complete synchronized broker history can resolve execution");
      AZBrokerHistory anchored;
      if(!AZHistoryExtension(m_profile.anchor,h,h,anchored,e)) return false;
      AZLedgerProof proof; if(!AZLedgerCoherent(anchored,a,proof,e)) return false; h=anchored;
      AZSimpleState next=s; AZError first; bool good=true; string closed_ids[],closed_setups[];
      // Every known independent ticket is reconciled even when another intent
      // conflicts; no global protection freeze is introduced.
      for(int i=0;i<ArraySize(next.engine.intents);i++) if(next.engine.intents[i].action=="entry")
      { AZError one; if(!ReconcileEntry(i,next,a,h,closed_ids,closed_setups,one)) { if(good) first=one; good=false; } }
      for(int i=0;i<ArraySize(next.engine.intents);i++) if(next.engine.intents[i].action!="entry" && next.engine.intents[i].status=="unknown")
      {
         AZIntent amend=next.engine.intents[i];
         int frozen=Request(next,amend.id);
         if(frozen>=0 && amend.ticket.present)
         {
            MqlTradeRequest r=next.requests[frozen].request;
            bool exact=r.action==TRADE_ACTION_SLTP && r.position==(ulong)StringToInteger(amend.ticket.value) &&
               r.symbol==s.binding.symbol && r.magic==(ulong)StringToInteger(s.binding.magic) && r.comment==amend.id &&
               r.sl==amend.requested_sl && r.tp==amend.requested_tp;
            if(exact) for(int j=0;j<ArraySize(closed_ids);j++) if(closed_ids[j]==amend.position_id && closed_setups[j]==amend.setup_id)
            { next.engine.intents[i].status="cancelled"; next.engine.intents[i].result_comment="Superseded by proved full position exit; originating order terminal"; }
         }
         if(next.engine.intents[i].status=="cancelled") continue;
         for(int j=0;j<ArraySize(a.positions);j++)
         {
            AZBrokerPosition p=a.positions[j];
            if(p.symbol!=s.binding.symbol || p.magic!=s.binding.magic || !amend.ticket.present || p.ticket!=amend.ticket.value ||
               p.identifier!=amend.position_id || p.stop!=amend.requested_sl || p.target!=amend.requested_tp) continue;
            int request=Request(next,amend.id); if(request<0) continue;
            MqlTradeRequest r=next.requests[request].request;
            if(r.position!=(ulong)StringToInteger(p.ticket) || r.comment!=amend.id || r.sl!=p.stop || r.tp!=p.target || r.action!=TRADE_ACTION_SLTP) continue;
            next.engine.intents[i].status="filled";
            for(int k=0;k<ArraySize(next.engine.positions);k++) if(next.engine.positions[k].identifier==p.identifier)
               next.engine.positions[k].current_stop=p.stop;
         }
      }
      for(int i=0;i<ArraySize(a.positions);i++) if(a.positions[i].symbol==s.binding.symbol && a.positions[i].magic==s.binding.magic)
      {
         bool known=false; for(int j=0;j<ArraySize(next.engine.positions);j++) if(next.engine.positions[j].identifier==a.positions[i].identifier &&
            next.engine.positions[j].ticket==a.positions[i].ticket) known=true;
         if(!known) { if(good) AZFail(first,"simple_unexplained_own_position","own position lacks original durable lineage"); good=false; }
      }
      for(int i=0;i<ArraySize(next.engine.positions);i++)
      {
         bool known=false; for(int j=0;j<ArraySize(a.positions);j++) if(a.positions[j].symbol==s.binding.symbol &&
            a.positions[j].magic==s.binding.magic && a.positions[j].identifier==next.engine.positions[i].identifier &&
            a.positions[j].ticket==next.engine.positions[i].ticket)
         {
            known=true; AZPositionState own=next.engine.positions[i]; AZBrokerPosition live=a.positions[j];
            bool original_target=false;
            for(int k=0;k<ArraySize(next.engine.intents);k++) if(own.current_stop==own.initial_stop && next.engine.intents[k].action=="entry" &&
               next.engine.intents[k].position_id==own.identifier && next.engine.intents[k].plan.target==live.target)
               original_target=true;
            if((live.stop!=own.current_stop || (live.target!=own.target && !original_target)) && !TicketUnknown(next,own.identifier))
            { if(good) AZFail(first,"simple_own_protection_conflict","actual own SL/TP differs from durable original protection"); good=false; }
         }
         if(!known) { if(good) AZFail(first,"simple_exit_unproved","tracked own ticket absent without proved exit"); good=false; }
      }
      AZDailyEvidence baseline; AZError day_error; m_baseline_error="";
      AZDailyEvidence supplied=s.engine.controls.baseline; if(supplied.id=="") supplied=m_profile.baseline;
      if(!AZSimpleDaily(h,a,supplied,baseline,m_daily,day_error)) m_baseline_error=day_error.code;
      else
      {
         AZDailyEvidence old=s.engine.controls.baseline;
         if(old.day!=baseline.day || old.method!=baseline.method || old.source_id!=baseline.source_id ||
            old.starting_balance!=baseline.starting_balance || old.starting_equity!=baseline.starting_equity ||
            old.current_ledger_balance!=baseline.current_ledger_balance) next.engine.controls.baseline=baseline;
      }
      if(Changed(s,next) && !Save(next,s,e)) return false;
      m_account=a; m_history=h; m_reconciled=good;
      // Transient receipts are never rewritten each scheduler turn.
      s.reconciled_server=a.server_epoch; s.reconciliation_phase=good && !AZSimpleTradingUnresolved(s) ? "ready" : "unknown";
      if(!good) { e=first; return false; }
      // A proven slippage fill retains the initial broker target until this
      // distinct durable TP-only correction is independently reconciled.
      for(int i=0;i<ArraySize(s.engine.positions);i++) if(!TicketUnknown(s,s.engine.positions[i].identifier))
         for(int j=0;j<ArraySize(a.positions);j++) if(a.positions[j].identifier==s.engine.positions[i].identifier &&
            a.positions[j].ticket==s.engine.positions[i].ticket && a.positions[j].symbol==s.binding.symbol &&
            a.positions[j].magic==s.binding.magic && a.positions[j].stop==s.engine.positions[i].current_stop &&
            a.positions[j].target!=s.engine.positions[i].target)
            return Amendment(i,a.positions[j].stop,s.engine.positions[i].target,"tp_correction",s,e);
      if(AZSimpleTradingUnresolved(s)) return AZFail(e,"simple_execution_unknown","preserve unresolved execution; never resend");
      e.code=""; e.message=""; return true;
   }
   bool Consider(const AZSetup &setup,const bool entries_enabled,AZSimpleState &s,AZError &e)
   {
      if(!entries_enabled) return AZFail(e,"simple_entries_paused","entries paused");
      if(!Available(s,e) || m_storage_failed || !m_reconciled || AZSimpleTradingUnresolved(s))
         return AZFail(e,"simple_execution_unreconciled","current genuine reconciliation and durable storage required");
      for(int i=0;i<ArraySize(s.engine.attempts);i++) if(s.engine.attempts[i].setup_id==setup.id)
         return AZFail(e,"simple_setup_attempted","original setup already attempted");
      m_candidate=true;
      bool reconciled=Reconcile(s,e); m_candidate=false; if(!reconciled) return false;
      if(m_baseline_error!="") return AZFail(e,m_baseline_error,"genuine midnight baseline unavailable");
      if(!Fresh(setup,s,m_account,e)) return false;
      AZCosts costs; AZPlan plan;
      if(!AZSimpleCosts(m_account,s.binding.symbol,costs,e) ||
         !AZSizeFromSnapshot(setup,m_account.quote,costs,m_account,m_broker,plan,e) ||
         !AZSimpleAdmission(plan,m_account,s.engine,m_daily,e)) return false;
      AZIntent intent; intent.envelope.binding=s.binding; intent.id=ID("E3",setup.id+":"+setup.priority);
      intent.setup_id=setup.id; intent.action="entry"; intent.plan_id=plan.id; intent.plan=plan;
      intent.be_policy=m_profile.be_policy; intent.created_server=m_account.server_epoch; intent.snapshot_digest=m_account.content_digest;
      MqlTradeRequest r; ZeroMemory(r); r.action=TRADE_ACTION_DEAL; r.symbol=s.binding.symbol; r.magic=(ulong)StringToInteger(s.binding.magic);
      r.type=(ENUM_ORDER_TYPE)AZOrderType(plan.direction); r.type_filling=ORDER_FILLING_FOK; r.volume=plan.lots;
      r.price=plan.entry; r.sl=plan.stop; r.tp=plan.target; r.comment=intent.id;
      return Submit(intent,r,s,e);
   }
   bool Protect(const AZBar &bars[],AZSimpleState &s,AZError &e)
   {
      if(!Available(s,e) || m_storage_failed) return false;
      AZAccountSnapshot a; if(!m_broker.Snapshot(a,e) || !AZSnapshotValid(a,e) || !AZBindingSame(a.envelope.binding,s.binding)) return false;
      m_account=a; bool good=true; AZError first;
      for(int i=0;i<ArraySize(s.engine.positions);i++)
      {
         AZPositionState p=s.engine.positions[i]; if(TicketUnknown(s,p.identifier)) continue;
         int at=-1; for(int j=0;j<ArraySize(a.positions);j++) if(a.positions[j].identifier==p.identifier && a.positions[j].ticket==p.ticket &&
            a.positions[j].symbol==s.binding.symbol && a.positions[j].magic==s.binding.magic) at=j;
         if(at<0) { if(good) AZFail(first,"simple_protection_position_missing","retain existing broker protection"); good=false; continue; }
         AZBrokerPosition live=a.positions[at];
         if(live.entry!=p.entry || live.lots!=p.lots || live.stop!=p.current_stop || live.target!=p.target ||
            !live.quote_ready || !live.spec_ready || !AZQuoteValid(live.quote,live.symbol,a.server_epoch) ||
            live.spec.tick_size!=p.original_tick_size || p.original_atr!=p.setup.atr)
         { if(good) AZFail(first,"simple_protection_changed","original own position, ATR, fresh tick and exact SL/TP required"); good=false; continue; }
         double costs=0,sl=0; AZError one;
         if(!AZBECostPoints(m_broker,live,p.be_policy,s.binding,costs,one) || !AZBEWalk(bars,p,live,costs,a.server_epoch,sl,one))
         { if(good) first=one; good=false; continue; }
         AZSimpleState next=s; next.engine.positions[i]=p;
         if(Changed(s,next) && !Save(next,s,e)) return false;
         if(sl>0 && !Amendment(i,sl,p.target,"sltp",s,one))
         { if(good) first=one; good=false; if(m_storage_failed) break; }
      }
      if(!good) { e=first; return false; } e.code=""; e.message=""; return true;
   }
};
#endif
