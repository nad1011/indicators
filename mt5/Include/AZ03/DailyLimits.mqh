#ifndef AZ03_DAILY_LIMITS_MQH
#define AZ03_DAILY_LIMITS_MQH
#include "Broker.mqh"
struct AZLedgerProof
{
   string digest; double starting_balance,current_balance; bool boundary_exposure;
   AZLedgerProof() { starting_balance=0; current_balance=0; boundary_exposure=false; }
};
// Shared native cash/volume reconciliation. No daily baseline is inferred here.
bool AZLedgerCoherent(const AZBrokerHistory &history,const AZAccountSnapshot &snapshot,AZLedgerProof &proof,AZError &error)
{
   AZLedgerProof empty; proof=empty; string digest;
   long boundary=AZServerMidnight(snapshot.server_epoch);
   if(!AZSnapshotValid(snapshot,error)) return false;
   if(!AZBindingSame(history.envelope.binding,snapshot.envelope.binding) || !history.synchronized || !history.complete || !history.flat_at_start ||
      StringLen(history.id)==0 || StringLen(history.coverage_id)==0 || history.from_server<=0 || history.from_server>=boundary ||
      history.until_server!=snapshot.server_epoch || !AZPositive(history.opening_balance) || !AZHistoryDigest(history,digest) ||
      history.ledger_digest!=digest)
      return AZFail(error,"daily_history","complete immutable native cash/exposure interval required");
   string positions[],directions[],ids[]; double volumes[]; double current=history.opening_balance,starting=current;
   bool boundary_exposure=false; long previous=history.from_server;
   long previous_msc=history.from_server*1000;
   for(int i=0;i<ArraySize(history.deals);i++)
   {
      AZCashDeal d=history.deals[i];
      if(StringLen(d.id)==0 || d.server_epoch<previous || d.server_epoch<history.from_server || d.server_epoch>history.until_server ||
         d.server_msc<previous_msc || d.server_msc/1000!=d.server_epoch || d.server_msc>=(history.until_server+1)*1000 ||
         !MathIsValidNumber(d.cash) || !AZNonnegative(d.lots)) return AZFail(error,"daily_ledger","invalid native ledger ordering/data");
      for(int j=0;j<ArraySize(ids);j++) if(ids[j]==d.id) return AZFail(error,"daily_duplicate","duplicate native deal");
      int n=ArraySize(ids); ArrayResize(ids,n+1); ids[n]=d.id;
      current+=d.cash; if(d.server_epoch<boundary) starting+=d.cash;
      if(d.kind=="open" || d.kind=="close")
      {
         if(!AZDecimalID(d.position_id) || !AZPositive(d.lots) || AZOrderType(d.direction)<0)
            return AZFail(error,"daily_lineage","missing native deal-position lineage");
         int found=-1; for(int j=0;j<ArraySize(positions);j++) if(positions[j]==d.position_id) found=j;
         if(found<0)
         {
            if(d.kind=="close") return AZFail(error,"daily_orphan","close has no proved opening ledger");
            found=ArraySize(positions); ArrayResize(positions,found+1); ArrayResize(directions,found+1); ArrayResize(volumes,found+1);
            positions[found]=d.position_id; directions[found]=d.direction; volumes[found]=0;
         }
         if((d.kind=="open" && d.direction!=directions[found]) || (d.kind=="close" && d.direction==directions[found]))
            return AZFail(error,"daily_direction_lineage","native opening/closing direction does not match position identifier");
         // Any boundary-stamped position activity is conservatively exposure evidence.
         if(d.server_epoch==boundary) boundary_exposure=true;
         if(d.server_epoch>=boundary && previous<boundary)
            for(int j=0;j<ArraySize(volumes);j++) if(volumes[j]>1e-8) boundary_exposure=true;
         volumes[found]+=d.kind=="open" ? d.lots : -d.lots;
         if(volumes[found]<-1e-8) return AZFail(error,"daily_orphan","closed volume exceeds evidenced opening");
      }
      else if(d.kind!="cash" && d.kind!="fee" && d.kind!="swap" && d.kind!="deposit" && d.kind!="withdrawal")
         return AZFail(error,"daily_unknown_cash","unknown native cash movement");
      previous=d.server_epoch; previous_msc=d.server_msc;
   }
   // Capture boundary exposure even when there are no deals after midnight.
   double boundary_volumes[]; ArrayResize(boundary_volumes,ArraySize(positions)); ArrayInitialize(boundary_volumes,0);
   for(int i=0;i<ArraySize(history.deals);i++)
   {
      AZCashDeal d=history.deals[i]; if(d.server_epoch>=boundary) break;
      if(d.kind=="open" || d.kind=="close") for(int j=0;j<ArraySize(positions);j++) if(positions[j]==d.position_id)
         boundary_volumes[j]+=d.kind=="open" ? d.lots : -d.lots;
   }
   for(int i=0;i<ArraySize(boundary_volumes);i++) if(boundary_volumes[i]>1e-8) boundary_exposure=true;
   // A complete ledger must also reproduce every current ticket's volume.
   for(int i=0;i<ArraySize(positions);i++)
   {
      double actual=0; for(int j=0;j<ArraySize(snapshot.positions);j++) if(snapshot.positions[j].identifier==positions[i])
      {
         if(snapshot.positions[j].direction!=directions[i]) return AZFail(error,"daily_direction_lineage","current position direction differs from ledger");
         actual+=snapshot.positions[j].lots;
      }
      if(MathAbs(actual-volumes[i])>1e-8) return AZFail(error,"daily_position_ledger","native current exposure does not reconcile to ledger");
   }
   for(int i=0;i<ArraySize(snapshot.positions);i++)
   {
      bool found=false; for(int j=0;j<ArraySize(positions);j++) if(positions[j]==snapshot.positions[i].identifier) found=true;
      if(!found) return AZFail(error,"daily_position_ledger","current position has no complete native ledger");
   }
   if(MathAbs(current-snapshot.balance)>0.005)
      return AZFail(error,"daily_cash_mismatch","deposits/withdrawals/fees/swaps do not reconcile");
   proof.digest=digest; proof.starting_balance=starting; proof.current_balance=current; proof.boundary_exposure=boundary_exposure;
   error.code=""; error.message=""; return true;
}
bool AZDailyBaseline(const AZBrokerHistory &history,const AZAccountSnapshot &snapshot,const AZDailyEvidence &evidence,AZDailyLimit &daily,AZError &error)
{
   AZDailyLimit empty; daily=empty; AZLedgerProof proof;
   if(!AZLedgerCoherent(history,snapshot,proof,error)) return false;
   string digest=proof.digest; long boundary=AZServerMidnight(snapshot.server_epoch);
   double current=proof.current_balance,starting=proof.starting_balance; bool boundary_exposure=proof.boundary_exposure;
   if(!AZBindingSame(evidence.envelope.binding,snapshot.envelope.binding) || !evidence.verified || StringLen(evidence.id)==0 ||
      StringLen(evidence.source_id)==0 || evidence.day!=snapshot.day || evidence.boundary_server!=boundary ||
      evidence.valid_until_server!=boundary+86400 || evidence.history_id!=history.id || evidence.ledger_digest!=digest ||
      evidence.daily_fraction!=0.03 || evidence.total_floor!=90000 || evidence.operational_buffer!=200)
      return AZFail(error,"daily_evidence","same-account/day/rules and exact ledger-bound daily evidence required");
   if(MathAbs(current-snapshot.balance)>0.005 || MathAbs(evidence.current_ledger_balance-current)>0.005 ||
      MathAbs(evidence.starting_balance-starting)>0.005)
      return AZFail(error,"daily_cash_mismatch","deposits/withdrawals/fees/swaps do not reconcile");
   if(boundary_exposure)
   {
      if(!evidence.official || evidence.method!="the5ers_official" || evidence.source_id!="The5ers" || !AZPositive(evidence.starting_equity))
         return AZFail(error,"daily_official_required","exposure at midnight requires exact same-account/day official The5ers evidence, even online");
   }
   else if(evidence.method!="flat_ledger" || evidence.official || MathAbs(evidence.starting_equity-starting)>0.005)
      return AZFail(error,"daily_flat_proof","flat boundary requires complete native cash/exposure ledger, not flat now");
   AZDailyLimit result; result.envelope.binding=snapshot.envelope.binding; result.id=evidence.id; result.day=snapshot.day;
   result.snapshot_id=snapshot.id; result.history_id=history.id; result.ledger_digest=digest; result.method=evidence.method; result.source_id=evidence.source_id; result.official=evidence.official;
   result.boundary_server=boundary; result.valid_until_server=boundary+86400; result.starting_balance=starting;
   result.starting_equity=evidence.starting_equity; result.daily_fraction=0.03; result.total_floor=90000; result.operational_buffer=200;
   result.loss_floor=MathMax(result.starting_balance,result.starting_equity)*(1-result.daily_fraction);
   daily=result; error.code=""; error.message=""; return true;
}
#endif
