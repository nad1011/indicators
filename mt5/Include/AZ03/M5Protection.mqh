#ifndef AZ03_M5_PROTECTION_MQH
#define AZ03_M5_PROTECTION_MQH
#include "Opening.mqh"
bool AZProtectPivotSame(const AZProtectPivot &a,const AZProtectPivot &b)
{
   return a.id==b.id && a.side==b.side && a.price==b.price && a.center_low==b.center_low && a.center_high==b.center_high &&
      a.index==b.index && a.formed_at==b.formed_at && a.known_at==b.known_at && a.center_open==b.center_open;
}
bool AZProtectTimeline(AZStrategyCheckpoint &s,AZDecision &ds[],AZError &error)
{
   ArrayResize(ds,0); int n=ArraySize(s.history); AZBar bar=s.history[n-1]; long close=AZH1Epoch(bar.utc_close.value);
   if(n>1 && AZH1Epoch(s.history[n-2].utc_close.value)!=AZH1Epoch(bar.utc_open.value))
   {
      AZDecision d; d.stream="protection_timeline"; d.known_at=close; d.reason="m5_protection_gap_reset";
      d.start=AZH1Epoch(s.history[n-2].utc_close.value); ArrayResize(d.consumed,ArraySize(s.pivots));
      for(int j=0;j<ArraySize(s.pivots);j++) d.consumed[j]=s.pivots[j]; AZPushDecision(ds,d);
      ArrayResize(s.pivots,0); s.segment=s.index;
   }
   AZProtectPivot retained[];
   for(int i=0;i<ArraySize(s.pivots);i++)
   {
      AZProtectPivot p=s.pivots[i]; int sign=p.side=="low" ? 1 : -1;
      string reason=close-p.formed_at>3600 ? "m5_protective_age_expired" : sign*(bar.close-p.price)<0 ? "m5_protective_close_broken" : "";
      if(reason!="") { AZDecision d; d.stream="protection_timeline"; d.known_at=close; d.reason=reason; d.pivot=p; AZPushDecision(ds,d); }
      else { int k=ArraySize(retained); ArrayResize(retained,k+1); retained[k]=p; }
   }
   ArrayResize(s.pivots,ArraySize(retained)); for(int i=0;i<ArraySize(retained);i++) s.pivots[i]=retained[i];
   if(s.index-s.segment>=4 && n>=5)
   {
      AZBar center=s.history[n-3];
      for(int side=0;side<2;side++)
      {
         bool strict=true; for(int k=n-5;k<n;k++) if(k!=n-3 && (side==0 ? center.high<=s.history[k].high : center.low>=s.history[k].low)) strict=false;
         if(!strict) continue;
         AZProtectPivot p; p.side=side==0 ? "high" : "low"; p.price=side==0 ? center.high : center.low;
         p.index=s.index-2; p.formed_at=AZH1Epoch(center.utc_close.value); p.known_at=close; p.center_open=AZH1Epoch(center.utc_open.value); p.center_low=center.low; p.center_high=center.high;
         if(!AZPivotId(p.side,p.formed_at,p.id,error)) return false;
         int k=ArraySize(s.pivots); ArrayResize(s.pivots,k+1); s.pivots[k]=p;
         AZDecision d; d.stream="protection_timeline"; d.known_at=close; d.reason="completed_m5_protective_pivot"; d.pivot=p; AZPushDecision(ds,d);
      }
   }
   return true;
}
bool AZPreparedValid(const AZSetup &s,const AZSymbolSpec &spec,AZError &error)
{
   if((s.shared.family!="s04" && s.shared.family!="opening") || s.envelope.binding.symbol!=spec.envelope.binding.symbol ||
      (s.shared.family=="opening" ? s.source!="opening_range" : s.source!="ifvg" && s.source!="order_block") ||
      s.id=="" || s.priority=="" || s.shared.parent_id=="" || (s.direction!="long" && s.direction!="short") ||
      !AZH1SecondUTC(s.inversion_time) || s.structure_id=="" || !s.s04.annotated || s.s04.structure_id!=s.structure_id ||
      s.s04.structure_known_at<=0 || s.s04.structure_known_at>AZH1Epoch(s.inversion_time) || s.s04.evidence_id=="" ||
      !s.s04.regional_present || s.s04.regional.id=="" || s.s04.regional.known_at>AZH1Epoch(s.inversion_time) ||
      !MathIsValidNumber(s.s04.regional.low) || !MathIsValidNumber(s.s04.regional.high) || s.s04.regional.low<=0 || s.s04.regional.high<s.s04.regional.low ||
      !MathIsValidNumber(s.atr) || s.atr<0 || !MathIsValidNumber(s.entry) || s.entry<=0 || !MathIsValidNumber(s.stop) || !MathIsValidNumber(s.target))
      return AZFail(error,"strategy_parent","original prepared identity/structure/priority required");
   return true;
}
void AZPhysicalOrder(AZSetup &ps[])
{
   for(int i=0;i<ArraySize(ps);i++) for(int j=i+1;j<ArraySize(ps);j++)
      if(ps[j].inversion_time<ps[i].inversion_time || (ps[j].inversion_time==ps[i].inversion_time && ps[j].priority<ps[i].priority))
      { AZSetup p=ps[i]; ps[i]=ps[j]; ps[j]=p; }
}
bool AZMergePhysical(const AZSetup &parents[],const AZSymbolSpec &spec,const string stream,AZSetup &selected[],AZDecision &ds[],AZError &error)
{
   ArrayResize(selected,0); ArrayResize(ds,0); AZSetup ordered[]; ArrayResize(ordered,ArraySize(parents));
   for(int i=0;i<ArraySize(parents);i++)
   {
      if(!AZPreparedValid(parents[i],spec,error)) return false; ordered[i]=parents[i];
      for(int j=0;j<i;j++) if(parents[i].id==parents[j].id || (parents[i].inversion_time==parents[j].inversion_time && parents[i].priority==parents[j].priority))
         return AZFail(error,"strategy_merge","duplicate physical source identity");
   }
   AZPhysicalOrder(ordered);
   for(int i=0;i<ArraySize(ordered);i++)
   {
      AZSetup p=ordered[i]; int found=-1;
      for(int j=0;j<ArraySize(selected);j++) if(selected[j].inversion_time==p.inversion_time && selected[j].direction==p.direction) found=j;
      AZDecision d; d.stream=stream; d.known_at=AZH1Epoch(p.inversion_time); d.setup_id=p.id; d.source_family=p.shared.family; d.allowed=found<0;
      d.reason=d.allowed ? "physical_priority_selected" : "same_direction_source_collision"; d.selected_id=found<0 ? p.id : selected[found].id;
      AZPushDecision(ds,d); if(found<0) AZPushSetup(selected,p);
   }
   return true;
}
bool AZProtectSources(const AZSetup &parents[],const AZStrategyCheckpoint &s,const string mode,AZSetup &selected[],AZDecision &ds[],AZError &error)
{
   ArrayResize(selected,0); ArrayResize(ds,0); AZSetup unused[],ordered[],accepted[]; AZDecision ignored[];
   if(mode!="s04_required" && mode!="both_optional") return AZFail(error,"protection_rule","fixed declared mode required");
   if(!AZMergePhysical(parents,s.spec,"",unused,ignored,error)) return false;
   ArrayResize(ordered,ArraySize(parents)); for(int i=0;i<ArraySize(parents);i++) ordered[i]=parents[i]; AZPhysicalOrder(ordered);
   for(int i=0;i<ArraySize(ordered);i++)
   {
      AZSetup p=ordered[i],child=p; long clock=AZH1Epoch(p.inversion_time); int end=-1,sign=p.direction=="long" ? 1 : -1,chosen=-1;
      for(int k=0;k<ArraySize(s.history);k++) if(AZH1Epoch(s.history[k].utc_close.value)==clock) end=k;
      if(end<0 || end!=ArraySize(s.history)-1) return AZFail(error,"protection_history","exact current observed M5 source close required");
      bool enabled=mode=="both_optional" || p.shared.family=="s04";
      if(enabled) for(int k=0;k<ArraySize(s.pivots);k++)
      {
         AZProtectPivot v=s.pivots[k]; bool beyond;
         if(v.side!=(sign==1 ? "low" : "high") || v.known_at>clock || clock-v.formed_at<0 || clock-v.formed_at>3600 || v.index<s.segment) continue;
         if(!AZBeyondChecked(s.history[end].close,v.price,s.spec.tick_size,sign,beyond,error)) return false;
         if(!beyond) continue;
         if(chosen<0 || v.formed_at>s.pivots[chosen].formed_at || (v.formed_at==s.pivots[chosen].formed_at &&
            (v.known_at>s.pivots[chosen].known_at || (v.known_at==s.pivots[chosen].known_at && v.id<s.pivots[chosen].id)))) chosen=k;
      }
      AZProtectionEvidence ev;
      if(chosen>=0)
      {
         AZProtectPivot v=s.pivots[chosen]; int left=-1,known=-1;
         for(int k=0;k<=end;k++) { long close=AZH1Epoch(s.history[k].utc_close.value); if(close==v.formed_at) left=k; if(close==v.known_at) known=k; }
         if(left<2 || known!=left+2 || known>end) return AZFail(error,"protection_pivot","observed strict two-wing M5 pivot required");
         AZBar center=s.history[left]; string id;
         if(!AZPivotId(v.side,v.formed_at,id,error)) return false;
         if(v.id!=id || v.center_open!=AZH1Epoch(center.utc_open.value) || v.center_low!=center.low || v.center_high!=center.high || v.price!=(sign==1 ? center.low : center.high))
            return AZFail(error,"protection_pivot","actual confirmed M5 pivot geometry required");
         for(int k=left-2;k<=end;k++)
         {
            if(k>left-2 && AZH1Epoch(s.history[k-1].utc_close.value)!=AZH1Epoch(s.history[k].utc_open.value)) return AZFail(error,"protection_leg","contiguous original pivot/source leg required");
            if(k<=known && k!=left && (sign==1 ? center.low>=s.history[k].low : center.high<=s.history[k].high)) return AZFail(error,"protection_pivot","strict pivot geometry required");
            if(k>known && sign*(s.history[k].close-v.price)<0) return AZFail(error,"protection_pivot","invalidated pivot cannot survive");
         }
         AZIdentityPart ids[]; ArrayResize(ids,4); AZPart(ids[0],"str","shared-source-m5-protection-v1"); AZPart(ids[1],"str",p.id); AZFixedRule(ids[2],"M5ProtectionRule",mode); AZPart(ids[3],"str",v.id);
         if(!AZStableId(ids,child.id,error) || !AZOBId("m5-protective-union",child.id,"str","","","","",child.s04.regional.id,error)) return false;
         ev.present=true; ev.pivot=v; ev.first_open=v.center_open; ev.known_at=clock; ev.low=center.low; ev.high=center.high;
         for(int k=left;k<=end;k++) { ev.low=MathMin(ev.low,s.history[k].low); ev.high=MathMax(ev.high,s.history[k].high); }
         child.s04.regional.low=MathMin(p.s04.regional.low,ev.low); child.s04.regional.high=MathMax(p.s04.regional.high,ev.high);
         child.s04.regional.first_open=v.center_open; child.s04.regional.known_at=clock; child.s04.campaign=child.s04.regional;
         child.shared.protection=ev; child.shared.regional_mode="m5_protective_full_leg";
         if(!AZOutwardChecked((sign==1 ? child.s04.regional.low : child.s04.regional.high)-sign*MathMax(s.spec.tick_size,.25*p.atr),s.spec.tick_size,sign==-1,child.stop,error)) return false;
         child.target=p.entry+2.25*(p.entry-child.stop);
      }
      AZDecision d; d.stream=mode=="s04_required" ? "required_protection" : "optional_protection"; d.known_at=clock; d.parent_id=p.id; d.source_family=p.shared.family;
      d.allowed=!(mode=="s04_required" && p.shared.family=="s04" && chosen<0); d.setup_id=d.allowed ? child.id : "";
      d.reason=!enabled ? "m5_protection_disabled" : chosen>=0 ? "m5_protective_leg_applied" : "no_eligible_m5_protection"; d.protection=ev;
      AZPushDecision(ds,d); if(d.allowed) AZPushSetup(accepted,child);
   }
   AZDecision merged[];
   if(!AZMergePhysical(accepted,s.spec,mode=="s04_required" ? "required_merge" : "optional_merge",selected,merged,error)) return false;
   for(int i=0;i<ArraySize(merged);i++) AZPushDecision(ds,merged[i]); return true;
}
#endif
