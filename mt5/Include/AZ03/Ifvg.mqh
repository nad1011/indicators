#ifndef AZ03_IFVG_MQH
#define AZ03_IFVG_MQH
#include "Liquidity.mqh"
bool AZIfvgId(const string zone,const long stamp,string &id,AZError &error)
{
   AZIdentityPart p[]; ArrayResize(p,4);
   for(int i=0;i<3;i++) ArrayResize(p[i].tokens,1);
   p[0].tokens[0].kind="str"; p[0].tokens[0].value="h1-m5-session-continuity-v1";
   p[1].tokens[0].kind="str"; p[1].tokens[0].value=zone;
   p[2].tokens[0].kind="datetime"; p[2].tokens[0].value=AZH1ISO(stamp);
   ArrayResize(p[3].tokens,14); p[3].tokens[0].kind="rule"; p[3].tokens[0].value="SignalRule";
   string fields[]={"h1_pivot_width","h1_hours","zone_bars","sweep_bars","sweep_required","entry_mode"};
   string kinds[]={"int","int","int","int","bool","str"};
   string values[]={"1","24","30","12","True","inversion"};
   for(int i=0;i<6;i++) { p[3].tokens[1+2*i].kind="field"; p[3].tokens[1+2*i].value=fields[i];
      p[3].tokens[2+2*i].kind=kinds[i]; p[3].tokens[2+2*i].value=values[i]; }
   p[3].tokens[13].kind="end"; p[3].tokens[13].value=""; return AZStableId(p,id,error);
}
void AZIfvgReason(AZDecision &d,const string reason)
{ int n=ArraySize(d.reasons); ArrayResize(d.reasons,n+1); d.reasons[n]=reason; }
// Both external observations and retained observations obey the same causality
// and active-structure presence contract. Empty/pending-only contexts stay valid.
bool AZIfvgContextValid(const AZH1Context &context,const long cutoff)
{
   if(context.observed_at<0 || context.observed_at>cutoff ||
      (context.direction!="" && context.direction!="long" && context.direction!="short")) return false;
   if(!context.active.present) return context.direction=="";
   return context.observed_at>0 && context.active.respected &&
      (context.active.direction=="long" || context.active.direction=="short") &&
      context.direction==context.active.direction && context.active.formation_known_at>0 &&
      context.active.respect_known_at>=context.active.formation_known_at &&
      context.active.respect_known_at<=context.observed_at;
}
class CAZIfvg
{
private:
   AZIfvgCheckpoint m;
   bool Advance(AZIfvgCheckpoint &s,const AZBar &bar,const AZH1Context &context,
                const CAZLiquidity &liquidity,AZSetup &parents[],AZDecision &decisions[],AZError &error)
   {
      long open=AZH1Epoch(bar.utc_open.value),close=AZH1Epoch(bar.utc_close.value);
      int n=ArraySize(s.previous); s.index++;
      bool gap=n>0 && AZH1Epoch(s.previous[n-1].utc_close.value)!=open;
      if(gap) { s.segment=s.index; s.context_floor=open; AZH1Context empty; s.context=empty;
         ArrayResize(s.previous,0); ArrayResize(s.ranges,0); ArrayResize(s.zones,0); n=0; }
      // Context is an observation stream. Repeated historical snapshots are not new events.
      if(context.observed_at>0 && context.observed_at>=s.context_floor &&
         context.observed_at>s.context.observed_at && context.observed_at<=close) s.context=context;
      bool ready=ArraySize(s.ranges)==14; double atr=0;
      if(ready) { for(int i=0;i<14;i++) atr+=s.ranges[i]; atr/=14; }
      double previous=n>0 ? s.previous[n-1].close : bar.open;
      double range=MathMax(bar.high-bar.low,MathMax(MathAbs(bar.high-previous),MathAbs(bar.low-previous)));
      int count=ArraySize(s.ranges);
      if(count==14) { for(int i=0;i<13;i++) s.ranges[i]=s.ranges[i+1]; s.ranges[13]=range; }
      else { ArrayResize(s.ranges,count+1); s.ranges[count]=range; }
      AZSourceZone retained[];
      for(int i=0;i<ArraySize(s.zones);i++)
      {
         AZSourceZone z=s.zones[i]; if(s.index-z.index>30) continue;
         bool up=z.direction=="long"; bool inverted=up ? bar.close>z.high : bar.close<z.low;
         if(!inverted) { int j=ArraySize(retained); ArrayResize(retained,j+1); retained[j]=z; continue; }
         AZSweep sweep; bool ambiguous; long index;
         if(!liquidity.View(false,z.direction,sweep,ambiguous,index) || index!=s.index)
            return AZFail(error,"ifvg_liquidity","matching liquidity observation required");
         bool recent=sweep.present && s.index-sweep.index<=12;
         AZDecision d; d.id=z.id; d.direction=z.direction; d.known_at=close;
         bool aligned=s.context.observed_at>0 && s.context.direction==z.direction && s.context.active.present &&
            s.context.active.respected && close-s.context.active.respect_known_at<=24*3600;
         if(!aligned) AZIfvgReason(d,"missing_aligned_recent_h1_structure");
         if(!ready) AZIfvgReason(d,"atr_warmup");
         if(ambiguous) AZIfvgReason(d,"ambiguous_two_sided_sweep");
         if(!recent) AZIfvgReason(d,"missing_recent_sweep");
         d.allowed=ArraySize(d.reasons)==0; d.stage=d.allowed ? "entry" : "rejected";
         int j=ArraySize(decisions); ArrayResize(decisions,j+1); decisions[j]=d;
         if(!d.allowed) continue;
         AZSetup p; p.source="ifvg"; p.family="h1-m5-session-continuity-v1"; p.direction=z.direction;
         if(!AZIfvgId(z.id,close,p.id,error)) return false;
         p.inversion_time=AZH1ISO(close); p.fvg_time.present=true; p.fvg_time.value=AZH1ISO(z.known_at);
         p.envelope.binding.symbol=s.symbol; p.atr=atr; p.entry=bar.close;
         int sign=up ? 1 : -1; double buffer=MathMax(s.tick_size,0.05*atr);
         p.stop=(up ? z.low : z.high)-sign*buffer; p.target=bar.close+sign*MathAbs(bar.close-p.stop)*2.25;
         p.ifvg.zone=z; p.ifvg.sweep=sweep; p.ifvg.context=s.context;
         p.ifvg.ifvg_region.id=z.id; p.ifvg.ifvg_region.known_at=AZH1ISO(z.known_at);
         p.ifvg.ifvg_region.low.present=true; p.ifvg.ifvg_region.low.value=z.low;
         p.ifvg.ifvg_region.high.present=true; p.ifvg.ifvg_region.high.value=z.high;
         if(!AZSourceId("sweep",sweep.known_at,z.direction,p.ifvg.sweep_region.id,error)) return false;
         p.ifvg.sweep_region.known_at=AZH1ISO(sweep.known_at);
         p.ifvg.sweep_region.low.present=true; p.ifvg.sweep_region.low.value=sweep.low;
         p.ifvg.sweep_region.high.present=true; p.ifvg.sweep_region.high.value=sweep.high;
         if(sign*(bar.close-bar.open)>=0.5*atr)
            for(int k=n-1;k>=0;k--) if(sign*(s.previous[k].close-s.previous[k].open)<0)
            {
               AZBar origin=s.previous[k];
               if(!AZSourceId("origin",AZH1Epoch(origin.utc_close.value),"",p.ifvg.origin.id,error)) return false;
               p.ifvg.origin.known_at=AZH1ISO(close); p.ifvg.origin.low.present=true; p.ifvg.origin.low.value=origin.low;
               p.ifvg.origin.high.present=true; p.ifvg.origin.high.value=origin.high; break;
            }
         j=ArraySize(parents); ArrayResize(parents,j+1); parents[j]=p;
      }
      ArrayResize(s.zones,ArraySize(retained)); for(int k=0;k<ArraySize(retained);k++) s.zones[k]=retained[k];
      if(n>=2)
      {
         AZBar older=s.previous[n-2]; AZSourceZone z; z.known_at=close; z.index=s.index;
         if(bar.high<older.low) { z.direction="long"; z.low=bar.high; z.high=older.low;
            if(!AZSourceId("bearish-fvg",close,"",z.id,error)) return false; }
         else if(bar.low>older.high) { z.direction="short"; z.low=older.high; z.high=bar.low;
            if(!AZSourceId("bullish-fvg",close,"",z.id,error)) return false; }
         if(z.id!="") { int j=ArraySize(s.zones); ArrayResize(s.zones,j+1); s.zones[j]=z; }
      }
      if(n==3) { s.previous[0]=s.previous[1]; s.previous[1]=s.previous[2]; s.previous[2]=bar; }
      else { ArrayResize(s.previous,n+1); s.previous[n]=bar; }
      return true;
   }
public:
   bool Configure(const string symbol,const double tick,AZError &error)
   {
      AZDecimal value;
      if(symbol=="" || tick<=0 || !AZDecimalFromDouble(tick,value,error)) return AZFail(error,"ifvg_config","positive supported tick/symbol required");
      AZIfvgCheckpoint next; next.configured=true; next.symbol=symbol; next.tick_size=tick; m=next; return true;
   }
   bool Step(const AZBar &bar,const AZH1Context &context,const CAZLiquidity &liquidity,
             AZSetup &parents[],AZDecision &decisions[],AZError &error)
   {
      ArrayResize(parents,0); ArrayResize(decisions,0); error.code=""; error.message="";
      int n=ArraySize(m.previous); AZSweep sweep; bool ambiguous; long index;
      if(!m.configured || !AZM5BarValid(bar,m.symbol) || (n>0 &&
         (bar.server_open<m.previous[n-1].server_close || AZH1Epoch(bar.utc_open.value)<AZH1Epoch(m.previous[n-1].utc_close.value))))
         return AZFail(error,"ifvg_input","configured ordered M5 required");
      if(!liquidity.Matches(bar,m.symbol,m.tick_size) || !liquidity.View(false,"long",sweep,ambiguous,index) || index!=m.index+1)
         return AZFail(error,"ifvg_liquidity","liquidity must step same original bar first");
      if(!AZIfvgContextValid(context,AZH1Epoch(bar.utc_close.value)))
         return AZFail(error,"ifvg_context","causal valid H1 observation required");
      AZIfvgCheckpoint next=m; AZSetup ps[]; AZDecision ds[];
      if(!Advance(next,bar,context,liquidity,ps,ds,error)) return false;
      m=next; ArrayResize(parents,ArraySize(ps)); for(int k=0;k<ArraySize(ps);k++) parents[k]=ps[k]; ArrayResize(decisions,ArraySize(ds)); for(int k=0;k<ArraySize(ds);k++) decisions[k]=ds[k]; return true;
   }
   bool Save(AZState &state,AZError &error) const
   { if(!m.configured) return AZFail(error,"ifvg_state","unconfigured source"); state.ifvg=m; return true; }
   bool Restore(const AZState &state,AZError &error)
   {
      AZIfvgCheckpoint s=state.ifvg; int n=ArraySize(s.previous),r=ArraySize(s.ranges);
      if(!s.configured || s.symbol=="" || s.tick_size<=0 || !MathIsValidNumber(s.tick_size) ||
         s.index< -1 || s.segment<0 || s.segment>s.index+1 || s.context_floor<0 || n>3 || r>14 || ArraySize(s.zones)>31 ||
         (s.index>=0 && (n==0 || r==0)) || (s.index<0 && (n!=0 || r!=0)))
         return AZFail(error,"ifvg_state","invalid bounded checkpoint");
      for(int i=0;i<r;i++) if(!MathIsValidNumber(s.ranges[i]) || s.ranges[i]<0)
         return AZFail(error,"ifvg_state","invalid retained range");
      for(int i=0;i<n;i++) if(!AZM5BarValid(s.previous[i],s.symbol) || (i>0 &&
         (s.previous[i].server_open!=s.previous[i-1].server_close ||
          AZH1Epoch(s.previous[i].utc_open.value)!=AZH1Epoch(s.previous[i-1].utc_close.value))))
         return AZFail(error,"ifvg_state","invalid retained original bars");
      for(int i=0;i<ArraySize(s.zones);i++) if(s.zones[i].id=="" || s.zones[i].low<=0 ||
         !MathIsValidNumber(s.zones[i].low) || !MathIsValidNumber(s.zones[i].high) || s.zones[i].low>=s.zones[i].high ||
         (s.zones[i].direction!="long" && s.zones[i].direction!="short") || s.zones[i].index>s.index ||
         s.zones[i].index<s.segment || s.index-s.zones[i].index>30)
         return AZFail(error,"ifvg_state","invalid retained source zone");
      if(!AZIfvgContextValid(s.context,n==0 ? 0 : AZH1Epoch(s.previous[n-1].utc_close.value)) ||
         (s.context.observed_at>0 && (n==0 ||
         s.context.observed_at<s.context_floor || s.context.observed_at>AZH1Epoch(s.previous[n-1].utc_close.value))))
         return AZFail(error,"ifvg_state","invalid retained context clock");
      if(m.configured && (m.symbol!=s.symbol || m.tick_size!=s.tick_size)) return AZFail(error,"ifvg_state","binding mismatch");
      m=s; return true;
   }
};
#endif
