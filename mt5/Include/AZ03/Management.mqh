#ifndef AZ03_MANAGEMENT_MQH
#define AZ03_MANAGEMENT_MQH
#include "Execution.mqh"
// Same geometry as frozen be_stop: earned SELL uses ask, geometry/final distance use bid.
bool AZBEProposal(const AZBar &bars[],const AZPositionState &position,const double costs_points,const double closing_spread,double &sl,bool &earned)
{
   sl=0; earned=position.prior_above_one; int n=ArraySize(bars),sign=position.direction=="long" ? 1 : -1;
   double tick=position.original_tick_size; AZError error;
   if(n==0 || AZOrderType(position.direction)<0 || !AZPositive(tick) || !AZPositive(position.original_atr) ||
      !AZPositive(position.entry) || !AZPositive(position.initial_stop) || position.entry==position.initial_stop ||
      !AZPositive(position.current_stop) || !AZNonnegative(costs_points) || !AZNonnegative(closing_spread)) return false;
   AZBar current=bars[n-1]; AZDecimal q,e,s,spread;
   if(!AZDecimalFromDouble(current.close,q,error) || !AZDecimalFromDouble(position.entry,e,error) ||
      !AZDecimalFromDouble(position.initial_stop,s,error) || !AZDecimalFromDouble(sign==-1 ? closing_spread : 0,spread,error) ||
      !AZDecimalAlign(q,e,error) || !AZDecimalAlign(q,s,error) || !AZDecimalAlign(q,spread,error) ||
      !AZDecimalAlign(q,e,error) || !AZDecimalAlign(q,s,error)) return false;
   // Coefficients are nonnegative prices; guard all signed operations.
   if(q.coefficient<0 || e.coefficient<0 || s.coefficient<0 || spread.coefficient<0 || q.coefficient>LONG_MAX-spread.coefficient) return false;
   long quote=q.coefficient+spread.coefficient,risk=e.coefficient>=s.coefficient ? e.coefficient-s.coefficient : s.coefficient-e.coefficient;
   earned=earned || (sign==1 ? quote>e.coefficient && quote-e.coefficient>risk : quote<e.coefficient && e.coefficient-quote>risk);
   if(!position.prior_above_one || n<7) return false;
   for(int i=n-7;i<n-1;i++) if(bars[i].server_close!=bars[i+1].server_open || bars[i].server_close-bars[i].server_open!=300) return false;
   if(current.server_close-current.server_open!=300) return false;
   double level=sign==1 ? bars[n-7].high : bars[n-7].low;
   for(int i=n-6;i<n-1;i++) level=sign==1 ? MathMax(level,bars[i].high) : MathMin(level,bars[i].low);
   bool swept=false;
   if(!AZBeyondChecked(sign==1 ? current.high : current.low,level,tick,sign,swept,error)) return false;
   bool rejected=sign*(current.close-level)<0 && sign*(current.close-current.open)<=-0.25*position.original_atr;
   double proposed=0;
   if(!AZOutwardChecked(position.entry+sign*costs_points,tick,sign==1,proposed,error)) return false;
   if(swept && rejected && sign*(proposed-position.current_stop)>0 && sign*(current.close-proposed)>tick)
   { sl=proposed; return true; }
   return false;
}
// Walk only previously unobserved closes. Old closes can earn, never resend a rejection.
bool AZBEWalk(const AZBar &bars[],AZPositionState &p,const AZBrokerPosition &live,const double costs,const long now,double &sl,AZError &error,const bool manual_whole_bar=false)
{
   sl=0; int n=ArraySize(bars); if(n==0) return AZFail(error,"be_bars_missing","completed M5 history required");
   for(int i=0;i<n;i++)
   {
      AZBar b=bars[i];
      if(b.timeframe!="M5" || b.server_close-b.server_open!=300 || b.server_close>now ||
         (i>0 && b.server_open<=bars[i-1].server_open) || !AZPositive(b.low) || b.high<b.low || b.open<b.low || b.open>b.high || b.close<b.low || b.close>b.high)
         return AZFail(error,"be_bars_invalid","ordered completed bid M5 OHLC required");
      if(b.server_close<=p.managed_close || (manual_whole_bar && b.server_open<p.management_start)) continue;
      double spread=0;
      if(p.direction=="short")
      {
         if(i==n-1) spread=live.quote.spread;
         else if(b.spread.present && AZNonnegative(b.spread.value)) spread=b.spread.value;
         else return AZFail(error,"historical_short_close_spread_unavailable","retain original earned state; no zero spread substitution");
      }
      AZBar window[]; int first=MathMax(0,i-6); ArrayResize(window,i-first+1);
      for(int j=first;j<=i;j++) window[j-first]=bars[j];
      bool earned=p.prior_above_one; double proposed=0;
      bool eligible=AZBEProposal(window,p,costs,spread,proposed,earned);
      p.prior_above_one=earned; p.managed_close=b.server_close; p.last_bar_id.present=true; p.last_bar_id.value=b.id;
      if(i==n-1 && eligible && now>=b.server_close && now-b.server_close<=15)
      { sl=proposed; p.be_armed=true; p.be_signal_close=b.server_close; }
   }
   return true;
}
// Preserve unsent closes until explicit reconciliation resolves every request.
bool AZManagementExecutionResolved(const AZState &state,AZError &error)
{
   for(int i=0;i<ArraySize(state.intents);i++)
   {
      string status=state.intents[i].status;
      if(status!="filled" && status!="rejected" && status!="cancelled")
         return AZFail(error,"management_waits_reconciliation","retain unsent management close until execution is explicitly reconciled");
   }
   for(int i=0;i<ArraySize(state.manual);i++) if(state.manual[i].amendment_phase=="unknown")
      return AZFail(error,"management_waits_reconciliation","retain unsent management close until manual SLTP is explicitly reconciled");
   return true;
}
bool AZManagementCommit(CAZJournal *journal,CAZMutableState *state,AZState &next,AZError &error)
{
   if(CheckPointer(journal)==POINTER_INVALID || CheckPointer(state)==POINTER_INVALID) return AZFail(error,"management_unbound","shared holder and journal required");
   if(!journal.Commit(next,error)) return false; journal.Stamp(next); state.value=next; return true;
}
void AZManagementEvent(const AZBinding &binding,const string name,const string id,const string ticket,const datetime now,AZEvent &events[],AZError &error)
{
   AZEvent event; event.binding=binding; event.name=name; event.id=id; event.ticket=ticket;
   AZUTCText((long)now,event.utc,error); int n=ArraySize(events); ArrayResize(events,n+1); events[n]=event;
}
bool AZBEInputsMatch(const AZState &state,const AZBar &bars[],AZError &error)
{
   int n=ArraySize(bars),count=ArraySize(state.feed.m5);
   if(n==0 || count<n) return AZFail(error,"be_input_lineage","exact completed shared-feed bars required");
   for(int i=0;i<n;i++)
   {
      AZBar left=bars[i],right=state.feed.m5[count-n+i]; CAZBinaryIO a,b; uchar x[],y[];
      if(!AZStateCodeAZBar(a,left) || !AZStateCodeAZBar(b,right) || !a.Bytes(x) || !b.Bytes(y) || ArraySize(x)!=ArraySize(y))
         return AZFail(error,"be_input_lineage","bar encoding mismatch");
      for(int j=0;j<ArraySize(x);j++) if(x[j]!=y[j]) return AZFail(error,"be_input_lineage","management bars differ from original shared-feed evidence");
   }
   return true;
}
// A controller phase consumes one exact independently reconciled receipt. Do
// not sample again here: observation uptime/epoch is part of its exact digest.
// Executor amendment paths still reconcile and sample the final send boundary.
bool AZManagementPhaseSnapshot(CAZExecutor *executor,CAZMutableState *state,const AZReadiness &ready,
   const AZAccountSnapshot &sample,datetime &utc,AZError &error)
{
   AZAccountSnapshot reconciled;
   if(CheckPointer(executor)==POINTER_INVALID || CheckPointer(state)==POINTER_INVALID ||
      !executor.LastReconciled(reconciled,error) || !AZSnapshotValid(sample,error) ||
      !AZBindingSame(sample.envelope.binding,state.value.envelope.binding) || reconciled.content_digest!=sample.content_digest ||
      !AZBindingSame(ready.reconciliation.binding,sample.envelope.binding) || StringLen(ready.reconciliation.id)==0 ||
      ready.reconciliation.snapshot_digest!=sample.content_digest || ready.reconciliation.state_sequence!=state.value.journal.sequence ||
      ready.reconciliation.owner_generation!=state.value.journal.owner_generation)
      return AZFail(error,"management_phase_unreconciled","exact independent executor receipt and current owner/state sequence required");
   AZClockMap use_map; AZReadinessClock(ready,use_map); return AZMapTime(sample.server_epoch,use_map,utc,error);
}
class CAZManagement
{
private:
   IAZBroker *m_broker; CAZJournal *m_journal; CAZMutableState *m_state; CAZExecutor *m_executor; AZReadiness m_ready;
public:
   CAZManagement(IAZBroker *broker,CAZJournal *journal,CAZMutableState *state,CAZExecutor *executor)
   { m_broker=broker; m_journal=journal; m_state=state; m_executor=executor; }
   void SetReadiness(const AZReadiness &ready) { m_ready=ready; }
   bool Process(const AZBar &bars[],datetime now_utc,AZEvent &events[],AZError &error)
   {
      ArrayResize(events,0);
      if(CheckPointer(m_broker)==POINTER_INVALID || CheckPointer(m_state)==POINTER_INVALID || CheckPointer(m_executor)==POINTER_INVALID)
         return AZFail(error,"management_unbound","shared execution dependencies required");
      AZAccountSnapshot a; datetime utc=0; AZClockMap use_map; AZReadinessClock(m_ready,use_map);
      if(!m_broker.Snapshot(a,error) || !AZSnapshotValid(a,error) || !AZBindingSame(a.envelope.binding,m_state.value.envelope.binding) ||
         !AZMapTime(a.server_epoch,use_map,utc,error) || utc!=now_utc) return AZFail(error,"management_clock_or_snapshot","bound mapped current snapshot required");
      return ProcessSample(bars,a,now_utc,events,error);
   }
   bool ProcessReconciled(const AZBar &bars[],const AZAccountSnapshot &sample,AZEvent &events[],AZError &error)
   {
      ArrayResize(events,0); datetime utc=0;
      if(CheckPointer(m_broker)==POINTER_INVALID || !AZManagementPhaseSnapshot(m_executor,m_state,m_ready,sample,utc,error)) return false;
      return ProcessSample(bars,sample,utc,events,error);
   }
private:
   bool ProcessSample(const AZBar &bars[],const AZAccountSnapshot &a,const datetime now_utc,AZEvent &events[],AZError &error)
   {
      if(!AZBEInputsMatch(m_state.value,bars,error)) return false;
      bool all=true; AZError first; string identifiers[];
      ArrayResize(identifiers,ArraySize(m_state.value.positions));
      for(int i=0;i<ArraySize(identifiers);i++) identifiers[i]=m_state.value.positions[i].identifier;
      for(int target=0;target<ArraySize(identifiers);target++)
      {
         int i=-1; for(int j=0;j<ArraySize(m_state.value.positions);j++) if(m_state.value.positions[j].identifier==identifiers[target]) i=j;
         if(i<0) continue; // A preceding serialized reconciliation may prove an exit.
         string ticket=m_state.value.positions[i].ticket; AZError target_error;
         if(!ProcessOne(i,bars,a,now_utc,events,target_error))
         {
            if(all) first=target_error; all=false; AZError event_error;
            AZManagementEvent(a.envelope.binding,"be_blocked_"+target_error.code,"be-blocked-"+identifiers[target]+"-"+IntegerToString(m_state.value.journal.sequence),
               ticket,now_utc,events,event_error);
            if(StringFind(target_error.code,"journal_")==0) break;
         }
      }
      if(!all) { error=first; return false; }
      return true;
   }
private:
   bool ProcessOne(const int i,const AZBar &bars[],const AZAccountSnapshot &a,const datetime now_utc,AZEvent &events[],AZError &error)
   {
      if(!AZManagementExecutionResolved(m_state.value,error)) return false;
      AZPositionState p=m_state.value.positions[i]; AZBrokerPosition live; bool found=false;
      for(int j=0;j<ArraySize(a.positions);j++) if(a.positions[j].identifier==p.identifier && a.positions[j].ticket==p.ticket) { live=a.positions[j]; found=true; }
      if(!found || live.magic!=p.envelope.binding.magic || live.entry!=p.entry || live.stop!=p.current_stop || live.target!=p.target || live.lots!=p.lots)
         return AZFail(error,"be_position_changed","exact original owned position required");
      if(!AZQuoteValid(live.quote,live.symbol,a.server_epoch) || live.spec.tick_size!=p.original_tick_size || p.original_atr!=p.setup.atr)
         return AZFail(error,"be_original_or_target_evidence","original ATR/tick and fresh executable quote required");
      double costs=0,sl=0;
      if(!AZBECostPoints(m_broker,live,p.be_policy,p.envelope.binding,costs,error) || !AZBEWalk(bars,p,live,costs,a.server_epoch,sl,error)) return false;
      AZState next=m_state.value; next.positions[i]=p;
      string before,after;
      if(!AZExecutionStateDigest(next,after) || !AZExecutionStateDigest(m_state.value,before)) return AZFail(error,"management_digest","state encoding failed");
      if(before!=after && !AZManagementCommit(m_journal,m_state,next,error)) return false;
      if(sl>0)
      {
         if(!m_executor.Amend(p.identifier,sl,p.target,error)) return false;
         AZManagementEvent(p.envelope.binding,"be_amendment_pending","be-"+p.identifier+"-"+IntegerToString(p.managed_close),p.ticket,now_utc,events,error);
      }
      return true;
   }

};
#endif
