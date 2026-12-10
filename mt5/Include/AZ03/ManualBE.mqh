#ifndef AZ03_MANUAL_BE_MQH
#define AZ03_MANUAL_BE_MQH
#include "Management.mqh"
class CAZManualBE
{
private:
   IAZBroker *m_broker; CAZJournal *m_journal; CAZMutableState *m_state; CAZExecutor *m_executor; AZReadiness m_ready;
   bool Bound(AZError &error)
   {
      return (CheckPointer(m_broker)!=POINTER_INVALID && CheckPointer(m_journal)!=POINTER_INVALID && CheckPointer(m_state)!=POINTER_INVALID &&
         CheckPointer(m_executor)!=POINTER_INVALID) || AZFail(error,"manual_unbound","shared broker/journal/state/executor required");
   }
   bool Ready(const AZAccountSnapshot &a,AZError &error)
   {
      // Rebind only the already independently reconciled same material snapshot;
      // never create reconciliation provenance or invent manual entry history.
      AZReadiness ready=m_ready;
      if(ready.reconciliation.snapshot_digest!=a.content_digest || StringLen(ready.reconciliation.id)==0)
         return AZFail(error,"manual_unreconciled","independent current account reconciliation required");
      ready.reconciliation.state_sequence=m_state.value.journal.sequence;
      if(!AZPrepareReadiness(a,m_state.value,ready,error)) return false;
      string reasons[]; if(!AZManagementReady(a,m_state.value,ready,reasons)) return AZFail(error,reasons[0],"manual adoption/management disabled");
      return true;
   }
public:
   CAZManualBE(IAZBroker *broker,CAZJournal *journal,CAZMutableState *state,CAZExecutor *executor)
   { m_broker=broker; m_journal=journal; m_state=state; m_executor=executor; }
   void SetReadiness(const AZReadiness &ready) { m_ready=ready; }
   bool Adopt(const AZManualConsent &consent,AZError &error)
   {
      if(!Bound(error)) return false;
      AZAccountSnapshot a;
      if(!m_broker.Snapshot(a,error) || !AZSnapshotValid(a,error)) return false;
      return AdoptSample(consent,a,error);
   }
   bool AdoptReconciled(const AZManualConsent &consent,const AZAccountSnapshot &sample,AZError &error)
   {
      datetime utc=0; if(!Bound(error) || !AZManagementPhaseSnapshot(m_executor,m_state,m_ready,sample,utc,error)) return false;
      return AdoptSample(consent,sample,error);
   }
private:
   bool AdoptSample(const AZManualConsent &consent,const AZAccountSnapshot &a,AZError &error)
   {
      if(!Ready(a,error)) return false;
      AZManualConsent c=consent; int sign=c.direction=="long" ? 1 : -1;
      if(!c.confirmed || !AZBindingSame(c.envelope.binding,a.envelope.binding) || StringLen(c.id)==0 ||
         !AZDecimalID(c.ticket) || !AZDecimalID(c.identifier) || !AZDecimalID(c.magic) || c.magic==a.envelope.binding.magic ||
         c.symbol!=a.envelope.binding.symbol || AZOrderType(c.direction)<0 || !AZPositive(c.lots) || !AZPositive(c.entry) ||
         !AZPositive(c.current_stop) || !AZNonnegative(c.target) || !AZPositive(c.initial_stop) || sign*(c.entry-c.initial_stop)<=0 ||
         c.confirmed_server<=0 || a.server_epoch<c.confirmed_server || a.server_epoch-c.confirmed_server>60 ||
         c.expires_server!=c.confirmed_server+60 || a.server_epoch>c.expires_server || !AZBEPolicyValid(c.be_policy,a.envelope.binding))
         return AZFail(error,"manual_consent_invalid_or_expired","complete bound explicit confirmation/original SL/configured reserve required within60seconds");
      AZManualRecord record; record.consent=c; record.expected_stop=c.current_stop; bool matched=false;
      for(int i=0;i<ArraySize(a.positions);i++) if(AZManualSelectionSame(record,a.positions[i],record.expected_stop))
      {
         if(!a.positions[i].spec_ready || !a.positions[i].quote_ready || !AZQuoteValid(a.positions[i].quote,c.symbol,a.server_epoch) ||
            a.positions[i].spec.tick_size!=c.original_tick_size || !AZPositive(c.original_tick_size))
            return AZFail(error,"manual_target_unavailable","current executable target tick/quote required");
         matched=true;
      }
      if(!matched) return AZFail(error,"manual_position_changed","complete selection tuple must still match");
      for(int i=0;i<ArraySize(m_state.value.manual);i++)
      {
         AZManualRecord previous=m_state.value.manual[i];
         if(previous.consent.id==c.id || ((previous.consent.ticket==c.ticket || previous.consent.identifier==c.identifier) &&
            (previous.status!="released" || previous.amendment_phase=="unknown")))
            return AZFail(error,"manual_consent_already_registered","release prior consent and resolve unknown before explicit re-adoption");
      }
      int n=ArraySize(m_state.value.feed.m5); if(n<15) return AZFail(error,"manual_atr_history","fifteen contiguous complete M5 bars required");
      double sum=0;
      for(int i=n-15;i<n;i++)
      {
         AZBar b=m_state.value.feed.m5[i];
         if(b.timeframe!="M5" || b.server_close-b.server_open!=300 || b.server_close>a.server_epoch || !AZPositive(b.low) || b.high<b.low ||
            b.open<b.low || b.open>b.high || b.close<b.low || b.close>b.high || (i>n-15 && m_state.value.feed.m5[i-1].server_close!=b.server_open))
            return AZFail(error,"manual_atr_history","invalid or noncontiguous complete M5 history");
         if(i>n-15) { double previous=m_state.value.feed.m5[i-1].close; sum+=MathMax(b.high-b.low,MathMax(MathAbs(b.high-previous),MathAbs(b.low-previous))); }
      }
      long last=m_state.value.feed.m5[n-1].server_close;
      double atr=sum/14;
      if(a.server_epoch-last>315 || !AZPositive(atr) || c.original_atr!=atr) return AZFail(error,"manual_atr_history","confirmed frozen ATR14 must match fresh fifteen-bar history");
      record.status="watching"; record.reason="prior close>1R then liquidity sweep/rejection";
      record.adopted_server=a.server_epoch; record.managed_close=a.server_epoch;
      AZState next=m_state.value; n=ArraySize(next.manual); ArrayResize(next.manual,n+1); next.manual[n]=record;
      return AZManagementCommit(m_journal,m_state,next,error);
   }
public:
   bool Release(string consent_id,AZError &error)
   {
      if(!Bound(error)) return false;
      for(int i=0;i<ArraySize(m_state.value.manual);i++) if(m_state.value.manual[i].consent.id==consent_id)
      {
         if(m_state.value.manual[i].amendment_phase=="unknown") return AZFail(error,"manual_amendment_unknown","release cannot discard uncertain send; reconcile exact server protection first");
         AZState next=m_state.value; next.manual[i].status="released"; next.manual[i].reason="explicit release; server protection retained";
         return AZManagementCommit(m_journal,m_state,next,error);
      }
      return AZFail(error,"manual_consent_unknown","durable consent ID required");
   }
   bool Process(const AZBar &bars[],datetime now_utc,AZEvent &events[],AZError &error)
   {
      ArrayResize(events,0); if(!Bound(error)) return false; AZAccountSnapshot a; datetime utc=0;
      AZClockMap use_map; AZReadinessClock(m_ready,use_map);
      if(!m_broker.Snapshot(a,error) || !AZSnapshotValid(a,error) || !AZMapTime(a.server_epoch,use_map,utc,error)) return false;
      if(utc!=now_utc) return AZFail(error,"manual_clock_mismatch","mapped current server snapshot must match processing time");
      return ProcessSample(bars,a,now_utc,events,error);
   }
   bool ProcessReconciled(const AZBar &bars[],const AZAccountSnapshot &sample,AZEvent &events[],AZError &error)
   {
      ArrayResize(events,0); datetime utc=0;
      if(!Bound(error) || !AZManagementPhaseSnapshot(m_executor,m_state,m_ready,sample,utc,error)) return false;
      return ProcessSample(bars,sample,utc,events,error);
   }
private:
   bool ProcessSample(const AZBar &bars[],const AZAccountSnapshot &a,const datetime now_utc,AZEvent &events[],AZError &error)
   {
      if(!AZBEInputsMatch(m_state.value,bars,error)) return false;
      if(!Ready(a,error)) return false;
      bool all=true; AZError first;
      for(int i=0;i<ArraySize(m_state.value.manual);i++)
      {
         AZError target_error;
         if(!ProcessOne(i,bars,a,now_utc,events,target_error))
         {
            if(all) first=target_error; all=false; AZError event_error;
            AZManagementEvent(a.envelope.binding,"manual_be_blocked_"+target_error.code,"manual-be-blocked-"+m_state.value.manual[i].consent.id+"-"+IntegerToString(m_state.value.journal.sequence),
               m_state.value.manual[i].consent.ticket,now_utc,events,event_error);
            if(StringFind(target_error.code,"journal_")==0) break;
         }
      }
      if(!all) { error=first; return false; }
      return true;
   }
private:
   bool ProcessOne(const int i,const AZBar &bars[],const AZAccountSnapshot &a,const datetime now_utc,AZEvent &events[],AZError &error)
   {
      AZManualRecord r=m_state.value.manual[i]; if(r.status=="released" || r.status=="blocked") return true;
      if(!AZManagementExecutionResolved(m_state.value,error)) return false;
      AZBrokerPosition live; bool found=false;
      for(int j=0;j<ArraySize(a.positions);j++) if(AZManualSelectionSame(r,a.positions[j],r.expected_stop)) { live=a.positions[j]; found=true; }
      if(r.amendment_phase=="unknown" || !found)
      {
         AZState blocked=m_state.value; blocked.manual[i].status="blocked";
         blocked.manual[i].reason=r.amendment_phase=="unknown" ? "unresolved manual SLTP; no retry" : "manual selection changed; explicit release/reconfirmation required";
         if(!AZManagementCommit(m_journal,m_state,blocked,error)) return false; return AZFail(error,"manual_position_changed_or_unknown",blocked.manual[i].reason);
      }
      if(r.status=="be_set") return true;
      if(!live.quote_ready || !live.spec_ready || !AZQuoteValid(live.quote,live.symbol,a.server_epoch) || live.spec.tick_size!=r.consent.original_tick_size)
         return AZFail(error,"manual_target_unavailable","fresh original target tick and executable quote required");
      AZPositionState p; p.direction=r.consent.direction; p.entry=r.consent.entry; p.initial_stop=r.consent.initial_stop;
      p.current_stop=r.expected_stop; p.original_atr=r.consent.original_atr; p.original_tick_size=r.consent.original_tick_size;
      p.prior_above_one=r.earned; p.management_start=r.adopted_server; p.managed_close=r.managed_close;
      double points=0,sl=0;
      if(!AZBECostPoints(m_broker,live,r.consent.be_policy,a.envelope.binding,points,error) || !AZBEWalk(bars,p,live,points,a.server_epoch,sl,error,true)) return false;
      if(p.managed_close==r.managed_close) return true;
      AZState next=m_state.value; next.manual[i].earned=p.prior_above_one; next.manual[i].managed_close=p.managed_close;
      if(sl>0) next.manual[i].amendment_close=p.be_signal_close;
      if(!AZManagementCommit(m_journal,m_state,next,error)) return false;
      if(sl>0)
      {
         if(!m_executor.AmendManual(r.consent.id,sl,error)) return false;
         AZManagementEvent(a.envelope.binding,"manual_be_amendment_pending","manual-be-"+r.consent.id+"-"+IntegerToString(p.managed_close),r.consent.ticket,now_utc,events,error);
      }
      return true;
   }

};
#endif
