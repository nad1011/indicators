#ifndef AZ03_OPENING_MQH
#define AZ03_OPENING_MQH
#include "S04Regions.mqh"
void AZPart(AZIdentityPart &p,const string kind,const string value)
{ ArrayResize(p.tokens,1); p.tokens[0].kind=kind; p.tokens[0].value=value; }
void AZFixedRule(AZIdentityPart &p,const string name,const string mode="")
{
   string fields[],kinds[],values[];
   if(name=="RangeRule")
   { ArrayResize(fields,2); ArrayResize(kinds,2); ArrayResize(values,2);
     fields[0]="entry"; kinds[0]="str"; values[0]="break"; fields[1]="trend_filter"; kinds[1]="bool"; values[1]="True"; }
   else if(name=="BookRule")
   { ArrayResize(fields,3); ArrayResize(kinds,3); ArrayResize(values,3);
     fields[0]="sources"; kinds[0]="str"; values[0]="both";
     fields[1]="full_sweep"; kinds[1]="bool"; values[1]="False"; fields[2]="cash_only"; kinds[2]="bool"; values[2]="False"; }
   else
   { ArrayResize(fields,1); ArrayResize(kinds,1); ArrayResize(values,1); fields[0]="mode"; kinds[0]="str"; values[0]=mode; }
   int n=ArraySize(fields); ArrayResize(p.tokens,2+2*n); p.tokens[0].kind="rule"; p.tokens[0].value=name;
   for(int i=0;i<n;i++) { p.tokens[1+i*2].kind="field"; p.tokens[1+i*2].value=fields[i]; p.tokens[2+i*2].kind=kinds[i]; p.tokens[2+i*2].value=values[i]; }
   p.tokens[1+2*n].kind="end"; p.tokens[1+2*n].value="";
}
void AZPushDecision(AZDecision &out[],const AZDecision &d)
{ int n=ArraySize(out); ArrayResize(out,n+1); out[n]=d; }
void AZPushSetup(AZSetup &out[],const AZSetup &p)
{ int n=ArraySize(out); ArrayResize(out,n+1); out[n]=p; }
void AZOpeningDecision(AZDecision &out[],long clock,const string stage,const string reason,const long start,const AZOpeningRange &range,const bool allowed=false,const string id="")
{
   AZDecision d; d.stream="opening"; d.known_at=clock; d.stage=stage; d.reason=reason; d.allowed=allowed; d.start=start; d.opening=range; d.setup_id=id;
   AZPushDecision(out,d);
   // Frozen opening.scan returns a stable known_at ordered journal. Delayed
   // absence evidence may precede a current close decision; preserve ties.
   int i=ArraySize(out)-1;
   while(i>0 && out[i-1].known_at>d.known_at) { out[i]=out[i-1]; i--; }
   out[i]=d;
}
// Fixed break/trend policy. All state is owned by the composite transaction.
bool AZOpeningStep(AZOpeningCheckpoint &s,const AZBar &bar,const AZBar &history[],const AZH1Context &context,const AZSymbolSpec &spec,const AZClockMap &map,AZSetup &setups[],AZDecision &ds[],AZError &error)
{
   ArrayResize(setups,0); ArrayResize(ds,0);
   long open=AZH1Epoch(bar.utc_open.value),close=AZH1Epoch(bar.utc_close.value);
   bool gap=s.last_close>0 && s.last_close!=open;
   if(gap) ArrayResize(s.ranges,0);
   int n=ArraySize(s.ranges); double sum=0; for(int i=0;i<n;i++) sum+=s.ranges[i];
   double atr=n==14 ? sum/14 : 0,previous=bar.open;
   int h=ArraySize(history); if(!gap && h>1) previous=history[h-2].close;
   double tr=MathMax(bar.high-bar.low,MathMax(MathAbs(bar.high-previous),MathAbs(bar.low-previous)));
   if(!MathIsValidNumber(tr) || !MathIsValidNumber(sum)) return AZFail(error,"opening_numeric","finite binary ATR required");
   if(n==14) { for(int i=1;i<14;i++) s.ranges[i-1]=s.ranges[i]; s.ranges[13]=tr; }
   else { ArrayResize(s.ranges,n+1); s.ranges[n]=tr; }
   s.last_close=close;
   int offset; if(!AZNewYorkOffset(open,map,offset,error)) return false;
   long local=open+offset,day=(local/86400)*86400;
   MqlDateTime date; TimeToStruct((datetime)local,date);
   int windows[]={180,570,840}; AZOpeningRange empty;
   // Complete absence evidence for the previous observed weekday, even across gaps.
   if(s.day>0 && day!=s.day)
   {
      for(int j=0;j<3;j++) if(s.windows[j].phase==0)
      { long anchor; if(!AZNYWallUTC(s.day+windows[j]*60,map,anchor,error)) return false;
        if(anchor+5400<=close) AZOpeningDecision(ds,anchor+5400,"range","no_observed_session_window",anchor,empty); }
      s.day=0; for(int j=0;j<3;j++) { AZOpeningWindow clean; s.windows[j]=clean; }
   }
   if(date.day_of_week==0 || date.day_of_week==6) return true;
   if(s.day==0) s.day=day;
   int minute=date.hour*60+date.min,slot=-1;
   for(int j=0;j<3;j++) if(minute>=windows[j] && minute<windows[j]+90) slot=j;
   if(slot>=0)
   {
      long start; if(!AZNYWallUTC(day+windows[slot]*60,map,start,error)) return false;
      AZOpeningWindow w=s.windows[slot];
      if(w.phase==0)
      {
         w.phase=1; w.range.start=start;
         if(open!=start) { w.phase=3; AZOpeningDecision(ds,close,"range","incomplete_or_gapped_session_range",start,empty); }
      }
      if(w.phase!=3)
      {
         if(gap && open!=start)
         { w.phase=3; AZOpeningDecision(ds,close,"cancelled","incomplete_or_gapped_session_range",start,empty); }
         else if(w.phase==1)
         {
            if(w.count==0 || bar.high>w.range.high) { w.range.high=bar.high; w.range.high_at=close; }
            if(w.count==0 || bar.low<w.range.low) { w.range.low=bar.low; w.range.low_at=close; }
            w.count++;
            if(close==start+900 && w.count==3)
            {
               w.phase=2; w.range.known_at=close;
               if(!AZSourceId("fixed-session-range-v1",start,"",w.range.id,error)) return false;
               AZOpeningDecision(ds,close,"range","observed_complete_session_range",0,w.range,true);
            }
            else if(close>=start+900)
            { w.phase=3; AZOpeningDecision(ds,close,"range","incomplete_or_gapped_session_range",start,empty); }
         }
         else if(close>=start+5400)
         { w.phase=3; AZOpeningDecision(ds,close,"cancelled","session_entry_window_expired",start,empty); }
         else if(n!=14) AZOpeningDecision(ds,close,"formation","atr_warmup",0,w.range);
         else
         {
            bool up,down; if(!AZBeyondChecked(bar.close,w.range.high,spec.tick_size,1,up,error) || !AZBeyondChecked(bar.close,w.range.low,spec.tick_size,-1,down,error)) return false;
            int sign=up ? 1 : down ? -1 : 0; double body=sign*(bar.close-bar.open);
            if(sign!=0 && body>=0.5*atr && body>0)
            {
               string direction=sign==1 ? "long" : "short"; w.phase=3;
               if(context.observed_at<close/3600*3600 || context.slope_direction!=direction)
                  AZOpeningDecision(ds,close,"formation","first_break_missing_completed_h1_trend",0,w.range);
               else
               {
                  AZSetup p; p.source="opening_range"; p.family="opening-range-v1"; p.direction=direction; p.inversion_time=AZH1ISO(close);
                  p.envelope.binding.symbol=spec.envelope.binding.symbol; p.atr=atr; p.entry=bar.close; p.opening=w.range; p.ifvg.context=context;
                  AZIdentityPart ids[]; ArrayResize(ids,5); AZPart(ids[0],"str","opening-range-signal-v1"); AZFixedRule(ids[1],"RangeRule");
                  AZPart(ids[2],"str",w.range.id); AZPart(ids[3],"str",direction); AZPart(ids[4],"datetime",p.inversion_time);
                  if(!AZStableId(ids,p.id,error) || !AZOBId("opening-range-region-v1",p.id,"str","","","","",p.s04.regional.id,error) ||
                     !AZOBId("completed-session-range-structure-v1",w.range.id,"str",direction,"str","","",p.s04.structure_id,error)) return false;
                  AZSourceRegion r=p.s04.regional; r.first_open=start; r.known_at=close;
                  int first=-1; for(int k=0;k<h;k++) if(AZH1Epoch(history[k].utc_open.value)==start) first=k;
                  if(first<0) return AZFail(error,"opening_history","whole original session leg unavailable");
                  r.low=history[first].low; r.high=history[first].high;
                  for(int k=first;k<h;k++) { r.low=MathMin(r.low,history[k].low); r.high=MathMax(r.high,history[k].high); }
                  p.s04.regional=r; p.s04.regional_present=true; ArrayResize(p.s04.components,1); p.s04.components[0]=r; p.s04.components[0].name="whole_session_range_leg";
                  p.s04.buffer_atr=.25; p.s04.campaign=r; p.s04.annotated=true; p.s04.evidence_id=w.range.id; p.s04.campaign_known_at=close;
                  p.s04.structure_kind="completed_session_range_break_or_rejection"; p.s04.structure_known_at=close;
                  p.s04.broken=sign==1 ? w.range.high : w.range.low; p.s04.broken_at=sign==1 ? w.range.high_at : w.range.low_at;
                  p.s04.protected_price=sign==1 ? w.range.low : w.range.high; p.s04.protected_at=sign==1 ? w.range.low_at : w.range.high_at;
                  p.structure_id=p.s04.structure_id; p.stop=(sign==1 ? r.low : r.high)-sign*MathMax(spec.tick_size,.25*atr);
                  p.target=bar.close+sign*2.25*MathAbs(bar.close-p.stop);
                  ArrayResize(ids,6); AZPart(ids[0],"str","recent-physical-priority-v1"); AZPart(ids[1],"str","opening_range"); AZPart(ids[2],"str",direction);
                  AZPart(ids[3],"null",""); AZPart(ids[4],"null",""); AZPart(ids[5],"datetime",p.inversion_time);
                  if(!AZStableId(ids,p.priority,error)) return false;
                  AZPushSetup(setups,p); AZOpeningDecision(ds,close,"entry","completed_session_range_confirmation",0,w.range,true,p.id);
               }
            }
         }
      }
      s.windows[slot]=w;
   }
   for(int j=0;j<3;j++) if(s.windows[j].phase==0)
   {
      long anchor; if(!AZNYWallUTC(day+windows[j]*60,map,anchor,error)) return false;
      if(anchor+5400<=close) { s.windows[j].phase=3; AZOpeningDecision(ds,anchor+5400,"range","no_observed_session_window",anchor,empty); }
   }
   return true;
}
#endif
