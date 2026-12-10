#ifndef AZ03_ORDER_BLOCK_MQH
#define AZ03_ORDER_BLOCK_MQH
#include "Ifvg.mqh"
// Whole-string Decimal lexeme grammar, without narrowing its coefficient to int64
// or rewriting retained precision, exponent or trailing-zero evidence.
bool AZOBATRTextValid(const string text)
{
   int n=StringLen(text),i=0;
   while(i<n && StringGetCharacter(text,i)>='0' && StringGetCharacter(text,i)<='9') i++;
   if(i==0) return false;
   if(i<n && StringGetCharacter(text,i)=='.')
   {
      int first=++i;
      while(i<n && StringGetCharacter(text,i)>='0' && StringGetCharacter(text,i)<='9') i++;
      if(i==first) return false;
   }
   if(i<n && StringGetCharacter(text,i)=='E')
   {
      i++;
      if(i<n && (StringGetCharacter(text,i)=='+' || StringGetCharacter(text,i)=='-')) i++;
      int first=i;
      while(i<n && StringGetCharacter(text,i)>='0' && StringGetCharacter(text,i)<='9') i++;
      if(i==first) return false;
   }
   return i==n;
}
// Explicit identity part kinds preserve Python str/rule/datetime construction.
bool AZOBId(const string label,const string a,const string ak,const string b,const string bk,
            const string c,const string ck,string &id,AZError &error)
{
   AZIdentityPart p[]; int n=1+(ak!="" ? 1 : 0)+(bk!="" ? 1 : 0)+(ck!="" ? 1 : 0); ArrayResize(p,n);
   for(int i=0;i<n;i++) ArrayResize(p[i].tokens,1);
   p[0].tokens[0].kind="str"; p[0].tokens[0].value=label;
   string values[]={a,b,c},kinds[]={ak,bk,ck};
   for(int i=1;i<n;i++) { p[i].tokens[0].kind=kinds[i-1]; p[i].tokens[0].value=values[i-1]; }
   return AZStableId(p,id,error);
}
bool AZOBSignalId(const AZOBEvidence &z,const long close,string &id,AZError &error)
{
   AZIdentityPart p[]; ArrayResize(p,4); for(int i=0;i<4;i++) ArrayResize(p[i].tokens,1);
   p[0].tokens[0].kind="str"; p[0].tokens[0].value="order-block-signal-v1";
   p[1].tokens[0].kind="str"; p[1].tokens[0].value=z.id;
   ArrayResize(p[2].tokens,4); p[2].tokens[0].kind="rule"; p[2].tokens[0].value="BlockRule";
   p[2].tokens[1].kind="field"; p[2].tokens[1].value="entry";
   p[2].tokens[2].kind="str"; p[2].tokens[2].value="near";
   p[2].tokens[3].kind="end"; p[2].tokens[3].value="";
   p[3].tokens[0].kind="datetime"; p[3].tokens[0].value=AZH1ISO(close);
   return AZStableId(p,id,error);
}
bool AZOBAligned(const AZH1Context &c,const string direction,const long clock)
{
   return c.observed_at>0 && c.direction==direction && c.active.present &&
      c.active.respect_known_at>0 && c.observed_at>=clock-clock%3600 &&
      clock>=c.active.respect_known_at && clock-c.active.respect_known_at<=86400;
}
class CAZOrderBlock
{
private:
   AZOBCheckpoint m; AZSetup raw[];
   void Record(AZDecision &ds[],const string stage,const long clock,const bool allowed,
               const string reason,const AZOBEvidence &z,const AZSweep &sweep)
   {
      int n=ArraySize(ds); ArrayResize(ds,n+1); ds[n].stage=stage; ds[n].known_at=clock;
      ds[n].allowed=allowed; ds[n].reason=reason; ds[n].id=z.id; ds[n].ob=z; ds[n].raw_sweep=sweep;
   }
   bool Advance(AZOBCheckpoint &s,const AZBar &bar,const AZH1Context &context,const CAZLiquidity &liquidity,
                AZSetup &parents[],AZSetup &raw_parents[],AZDecision &ds[],AZError &error)
   {
      int n=ArraySize(s.previous); long open=AZH1Epoch(bar.utc_open.value),clock=AZH1Epoch(bar.utc_close.value);
      s.index++; AZOBEvidence empty; AZSweep no_sweep;
      bool gap=n>0 && AZH1Epoch(s.previous[n-1].utc_close.value)!=open;
      if(gap)
      {
         for(int i=0;i<ArraySize(s.zones);i++) Record(ds,"cancelled",open,false,"m5_gap",s.zones[i],no_sweep);
         ArrayResize(s.previous,0); ArrayResize(s.ranges,0); ArrayResize(s.range_places,0);
         ArrayResize(s.zones,0); ArrayResize(s.sweeps,0); ArrayResize(s.used,0); s.segment=s.index; s.decimal_places=0; n=0;
      }
      // Unlike IFVG, gaps neither discard context nor impose a context floor.
      if(context.observed_at>s.context.observed_at) s.context=context;
      double previous=n>0 ? s.previous[n-1].close : bar.open;
      double prices[]={bar.open,bar.high,bar.low,bar.close,previous,s.tick_size};
      int scale=s.decimal_places,places[6]; long units[6];
      for(int i=0;i<6;i++) { if(!AZH1Decimal(prices[i],units[i],places[i],error)) return false; scale=MathMax(scale,places[i]); }
      for(int i=0;i<6;i++) if(!AZH1Scale(units[i],places[i],scale,units[i],error)) return false;
      for(int i=0;i<ArraySize(s.ranges);i++) if(!AZH1Scale(s.ranges[i],s.decimal_places,scale,s.ranges[i],error)) return false;
      s.decimal_places=scale;
      bool ready=ArraySize(s.ranges)==14; long sum=0; int inherited=0;
      for(int i=0;i<ArraySize(s.ranges);i++)
      { if(sum>LONG_MAX-s.ranges[i]) return AZFail(error,"ob_arithmetic","ATR sum overflow"); sum+=s.ranges[i]; inherited=MathMax(inherited,s.range_places[i]); }
      if(sum>LONG_MAX/2) return AZFail(error,"ob_arithmetic","ATR comparison overflow");
      string exact=ready ? AZH1ATRText(sum,scale,inherited) : "";
      long range=units[1]-units[2],high_prior=MathAbs(units[1]-units[4]),low_prior=MathAbs(units[2]-units[4]);
      int rp=MathMax(places[1],places[2]),r=ArraySize(s.ranges);
      // Decimal max returns its first equal term, including that term's exponent.
      if(high_prior>range) { range=high_prior; rp=MathMax(places[1],places[4]); }
      if(low_prior>range) { range=low_prior; rp=MathMax(places[2],places[4]); }
      if(r==14) { for(int i=0;i<13;i++) { s.ranges[i]=s.ranges[i+1]; s.range_places[i]=s.range_places[i+1]; } r=13; }
      ArrayResize(s.ranges,r+1); ArrayResize(s.range_places,r+1); s.ranges[r]=range; s.range_places[r]=rp;
      AZSweep retained_sweeps[];
      for(int i=0;i<ArraySize(s.sweeps);i++) if(s.index-s.sweeps[i].index<=12)
      { int j=ArraySize(retained_sweeps); ArrayResize(retained_sweeps,j+1); retained_sweeps[j]=s.sweeps[i]; }
      AZSweep hits[];
      if(n==6)
      {
         double low=s.previous[0].low,high=s.previous[0].high;
         for(int i=1;i<6;i++) { low=MathMin(low,s.previous[i].low); high=MathMax(high,s.previous[i].high); }
         for(int side=0;side<2;side++)
         {
            int sign=side==0 ? 1 : -1; double level=side==0 ? low : high; bool hit;
            if(!AZBeyondChecked(side==0 ? bar.low : bar.high,level,s.tick_size,-sign,hit,error)) return false;
            if(hit && sign*(bar.close-level)>0)
            {
               int j=ArraySize(hits); ArrayResize(hits,j+1); hits[j].present=true; hits[j].known_at=clock;
               hits[j].index=s.index; hits[j].low=bar.low; hits[j].high=bar.high;
               hits[j].level.price=level; hits[j].level.side=side==0 ? "low" : "high";
               hits[j].level.known_at=open; hits[j].level.range_first_open=AZH1Epoch(s.previous[0].utc_open.value);
            }
         }
      }
      if(ArraySize(hits)==2) Record(ds,"sweep",clock,false,"ambiguous_two_sided_sweep",empty,no_sweep);
      else if(ArraySize(hits)==1)
      { int j=ArraySize(retained_sweeps); ArrayResize(retained_sweeps,j+1); retained_sweeps[j]=hits[0];
        Record(ds,"sweep",clock,true,"completed_range_sweep",empty,hits[0]); }
      ArrayResize(s.sweeps,ArraySize(retained_sweeps)); for(int i=0;i<ArraySize(retained_sweeps);i++) s.sweeps[i]=retained_sweeps[i];
      AZOBEvidence retained[];
      for(int i=0;i<ArraySize(s.zones);i++)
      {
         AZOBEvidence z=s.zones[i]; int sign=z.direction=="long" ? 1 : -1;
         double distal=sign==1 ? z.block.low : z.block.high; string reason="";
         if(!AZOBAligned(s.context,z.direction,clock)) reason="h1_context_cancelled";
         else if(s.index-z.index>12) reason="retest_expired";
         else if(sign*(bar.close-distal)<0) reason="block_close_invalidated";
         if(reason!="") { Record(ds,"cancelled",clock,false,reason,z,no_sweep); continue; }
         if(z.touch==0 && sign*((sign==1 ? bar.low : bar.high)-z.entry_level)<=0) z.touch=clock;
         bool beyond; if(!AZBeyondChecked(bar.close,z.entry_level,s.tick_size,sign,beyond,error)) return false;
         bool qualifies=z.touch>0 && beyond && sign*(bar.close-bar.open)>0 && sign*(bar.close-z.displacement_close)<0;
         if(!qualifies)
         {
            Record(ds,"confirmation",clock,false,"waiting_block_reclaim",z,no_sweep);
            if(s.index-z.index==12) Record(ds,"cancelled",clock,false,"retest_expired",z,no_sweep);
            else { int j=ArraySize(retained); ArrayResize(retained,j+1); retained[j]=z; }
            continue;
         }
         z.confirmation=clock;
         for(int j=0;j<ArraySize(s.sweeps);j++) if((s.sweeps[j].level.side=="low")== (sign==1)) z.raw_sweep=s.sweeps[j];
         z.sweep=z.raw_sweep;
         AZSetup p; p.source="order_block_raw"; p.family="order-block-v1"; p.direction=z.direction; p.ob=z;
         p.inversion_time=AZH1ISO(clock); p.envelope.binding.symbol=s.symbol;
         if(!AZOBSignalId(z,clock,p.id,error)) return false;
         p.atr=z.atr; p.entry=bar.close; p.stop=distal-sign*MathMax(s.tick_size,0.05*z.atr);
         p.target=bar.close+sign*MathAbs(bar.close-p.stop)*2.25; p.ifvg.context=s.context;
         int j=ArraySize(raw_parents); ArrayResize(raw_parents,j+1); raw_parents[j]=p;
         Record(ds,"entry",clock,true,"order_block_reclaimed",z,no_sweep); ds[ArraySize(ds)-1].setup_id=p.id;

      }
      ArrayResize(s.zones,ArraySize(retained)); for(int i=0;i<ArraySize(retained);i++) s.zones[i]=retained[i];
      string direction=s.context.direction,reason=""; int sign=direction=="long" ? 1 : -1; double level=0;
      if((direction!="long" && direction!="short") || !AZOBAligned(s.context,direction,clock)) reason="missing_aligned_h1";
      else if(!ready || n!=6) reason="insufficient_contiguous_atr";
      else
      {
         long body=sign*(units[3]-units[0]);
         if(body<0 || body>LONG_MAX/28) { if(body>LONG_MAX/28) return AZFail(error,"ob_arithmetic","body comparison overflow"); reason="weak_displacement_body"; }
         else if(body*28<sum) reason="weak_displacement_body";
         else
         {
            level=sign==1 ? s.previous[0].high : s.previous[0].low;
            for(int i=1;i<6;i++) level=sign==1 ? MathMax(level,s.previous[i].high) : MathMin(level,s.previous[i].low);
            bool beyond; if(!AZBeyondChecked(bar.close,level,s.tick_size,sign,beyond,error)) return false;
            if(!beyond || sign*(previous-level)>0) reason="missing_new_range_break";
         }
      }
      int k=-1;
      if(reason=="") { for(int i=n-1;i>=0;i--) if(sign*(s.previous[i].close-s.previous[i].open)<0) { k=i; break; }
         if(k<0) reason="missing_opposing_block"; }
      if(reason=="") for(int i=0;i<ArraySize(s.used);i++) if(s.used[i].candle_time==AZH1Epoch(s.previous[k].utc_close.value) && s.used[i].direction==direction)
      { reason="block_already_used"; break; }
      if(reason!="") Record(ds,"formation",clock,false,reason,empty,no_sweep);
      else
      {
         AZOBEvidence z; z.present=true; z.direction=direction; z.index=s.index; z.formation=clock;
         z.block.low=s.previous[k].low; z.block.high=s.previous[k].high; z.block.known_at=clock;
         z.block.candle_time=AZH1Epoch(s.previous[k].utc_close.value);
         if(!AZSourceId("order-block-region-v1",z.block.candle_time,direction,z.block.id,error) ||
            !AZSourceId("order-block-origin-v1",clock,direction,z.origin.id,error) ||
            !AZOBId("order-block-zone-v1",z.block.id,"str",AZH1ISO(clock),"datetime","","",z.id,error)) return false;
         z.origin.low=bar.low; z.origin.high=bar.high; z.origin.known_at=clock; z.origin.first_open=AZH1Epoch(s.previous[k].utc_open.value);
         for(int i=k;i<n;i++) { z.origin.low=MathMin(z.origin.low,s.previous[i].low); z.origin.high=MathMax(z.origin.high,s.previous[i].high); }
         z.atr_exact=exact; z.atr=StringToDouble(exact); z.displacement_close=bar.close;
         z.body=(double)(sign*(units[3]-units[0]))/MathPow(10,scale);
         z.entry_level=sign==1 ? z.block.high : z.block.low;
         z.break_price=level; z.break_known_at=open; z.range_first_open=AZH1Epoch(s.previous[0].utc_open.value);
         int j=ArraySize(s.zones); ArrayResize(s.zones,j+1); s.zones[j]=z;
         j=ArraySize(s.used); ArrayResize(s.used,j+1); s.used[j].candle_time=z.block.candle_time; s.used[j].direction=direction;
         Record(ds,"formation",clock,true,"order_block_frozen",z,no_sweep);
      }
      // Used candle identities cannot recur after leaving the six-candle candidate window.
      AZOBUsed used[]; for(int i=0;i<ArraySize(s.used);i++) if(s.used[i].candle_time>=open-1800)
      { int j=ArraySize(used); ArrayResize(used,j+1); used[j]=s.used[i]; }
      ArrayResize(s.used,ArraySize(used)); for(int i=0;i<ArraySize(used);i++) s.used[i]=used[i];
      if(n==6) { for(int i=0;i<5;i++) s.previous[i]=s.previous[i+1]; s.previous[5]=bar; }
      else { ArrayResize(s.previous,n+1); s.previous[n]=bar; }
      // Frozen scan sorts emitted setups by (confirmation time, original zone ID).
      // Wrapper decisions iterate those sorted raw setups; raw decisions keep scan order.
      for(int i=0;i<ArraySize(raw_parents);i++) for(int j=i+1;j<ArraySize(raw_parents);j++)
         if(raw_parents[j].ob.id<raw_parents[i].ob.id) { AZSetup tmp=raw_parents[i]; raw_parents[i]=raw_parents[j]; raw_parents[j]=tmp; }
      for(int i=0;i<ArraySize(raw_parents);i++)
      {
         AZSetup p=raw_parents[i]; AZSweep external; bool ambiguous; long index;
         if(!liquidity.View(true,p.direction,external,ambiguous,index) || index!=s.index) return AZFail(error,"ob_liquidity","matching sweep index required");
         bool allowed=external.present && !ambiguous;
         Record(ds,"source",clock,allowed,allowed ? "order_block_sweep" : "missing_unambiguous_recent_sweep",empty,no_sweep);
         ds[ArraySize(ds)-1].setup_id=p.id;
         if(allowed)
         { p.source="order_block"; p.ob.sweep=external; int j=ArraySize(parents); ArrayResize(parents,j+1); parents[j]=p; }
      }
      return true;
   }
public:
   bool Configure(const string symbol,const double tick,AZError &error)
   { AZDecimal d; if(symbol=="" || tick<=0 || !AZDecimalFromDouble(tick,d,error)) return AZFail(error,"ob_config","positive supported symbol/tick required");
     AZOBCheckpoint next; next.configured=true; next.symbol=symbol; next.tick_size=tick; m=next; ArrayResize(raw,0); return true; }
   bool Step(const AZBar &bar,const AZH1Context &context,const CAZLiquidity &liquidity,
             AZSetup &parents[],AZDecision &decisions[],AZError &error)
   {
      ArrayResize(parents,0); ArrayResize(decisions,0); error.code=""; error.message="";
      int n=ArraySize(m.previous);
      if(!m.configured || !AZM5BarValid(bar,m.symbol) || (n>0 && (bar.server_open<m.previous[n-1].server_close ||
         AZH1Epoch(bar.utc_open.value)<AZH1Epoch(m.previous[n-1].utc_close.value)))) return AZFail(error,"ob_input","ordered original M5 required");
      AZSweep sweep; bool ambiguous; long index;
      if(!liquidity.Matches(bar,m.symbol,m.tick_size) || !liquidity.View(true,"long",sweep,ambiguous,index) || index!=m.index+1)
         return AZFail(error,"ob_liquidity","step matching liquidity first");
      if(!AZIfvgContextValid(context,AZH1Epoch(bar.utc_close.value))) return AZFail(error,"ob_context","causal valid H1 required");
      AZOBCheckpoint next=m; AZSetup ps[],rs[]; AZDecision ds[];
      if(!Advance(next,bar,context,liquidity,ps,rs,ds,error)) return false;
      m=next; ArrayResize(raw,ArraySize(rs)); for(int i=0;i<ArraySize(rs);i++) raw[i]=rs[i];
      ArrayResize(parents,ArraySize(ps)); for(int i=0;i<ArraySize(ps);i++) parents[i]=ps[i];
      ArrayResize(decisions,ArraySize(ds)); for(int i=0;i<ArraySize(ds);i++) decisions[i]=ds[i]; return true;
   }
   void RawParents(AZSetup &parents[]) const
   { ArrayResize(parents,ArraySize(raw)); for(int i=0;i<ArraySize(raw);i++) parents[i]=raw[i]; }
   bool Save(AZState &state,AZError &error) const
   { if(!m.configured) return AZFail(error,"ob_state","unconfigured source"); state.order_block=m; return true; }
   bool Restore(const AZState &state,AZError &error)
   {
      AZOBCheckpoint s=state.order_block; int n=ArraySize(s.previous),r=ArraySize(s.ranges);
      AZDecimal tick;
      if(!s.configured || s.symbol=="" || s.tick_size<=0 || !AZDecimalFromDouble(s.tick_size,tick,error) || s.index< -1 ||
         s.segment<0 || s.segment>s.index+1 || n>6 || r>14 || r!=ArraySize(s.range_places) || s.decimal_places<0 || s.decimal_places>17 ||
         ArraySize(s.zones)>13 || ArraySize(s.sweeps)>13 || ArraySize(s.used)>7 ||
         (s.index>=0 && (n==0 || r==0)) || (s.index<0 && (n!=0 || r!=0))) return AZFail(error,"ob_state","invalid bounded source checkpoint");
      for(int i=0;i<n;i++) if(!AZM5BarValid(s.previous[i],s.symbol) || (i>0 &&
         (s.previous[i].server_open!=s.previous[i-1].server_close || AZH1Epoch(s.previous[i].utc_open.value)!=AZH1Epoch(s.previous[i-1].utc_close.value))))
         return AZFail(error,"ob_state","invalid retained original bars");
      for(int i=0;i<r;i++) if(s.ranges[i]<0 || s.range_places[i]<0 || s.range_places[i]>s.decimal_places)
         return AZFail(error,"ob_state","invalid retained decimal ranges");
      long sum=0; for(int i=0;i<r;i++)
      { if(s.ranges[i]>LONG_MAX/2-sum) return AZFail(error,"ob_state","retained ATR sum overflow"); sum+=s.ranges[i]; }
      long cutoff=n>0 ? AZH1Epoch(s.previous[n-1].utc_close.value) : 0;
      if(!AZIfvgContextValid(s.context,cutoff)) return AZFail(error,"ob_state","invalid retained context");
      for(int i=0;i<ArraySize(s.zones);i++)
      {
         AZOBEvidence z=s.zones[i];
         if(!z.present || z.id=="" || (z.direction!="long" && z.direction!="short") || z.index<s.segment || z.index>s.index ||
            s.index-z.index>12 || cutoff-z.formation!=(s.index-z.index)*300 ||
            z.block.low<=0 || !MathIsValidNumber(z.block.low) || z.block.high<=z.block.low || !MathIsValidNumber(z.block.high) ||
            z.block.candle_time<=0 || z.block.candle_time>=z.formation || z.formation>cutoff || z.block.known_at!=z.formation ||
            z.origin.known_at!=z.formation || z.origin.first_open<=0 || z.origin.low>z.block.low || z.origin.high<z.block.high ||
            !MathIsValidNumber(z.origin.low) || !MathIsValidNumber(z.origin.high) || z.origin.low<=0 ||
            !AZOBATRTextValid(z.atr_exact) || !MathIsValidNumber(z.atr) || z.atr<0 || StringToDouble(z.atr_exact)!=z.atr ||
            !MathIsValidNumber(z.displacement_close) || z.displacement_close<=0 || !MathIsValidNumber(z.body) || z.body<0 ||
            !MathIsValidNumber(z.break_price) || z.break_price<=0 || z.break_known_at!=z.formation-300 ||
            z.range_first_open!=z.formation-2100 || z.origin.first_open!=z.block.candle_time-300 ||
            z.entry_level!=(z.direction=="long" ? z.block.high : z.block.low) ||
            z.touch<0 || z.touch>cutoff || (z.touch>0 && z.touch<=z.formation) || z.confirmation!=0)
            return AZFail(error,"ob_state","invalid frozen block evidence");
         string block_id,origin_id,zone_id;
         if(!AZSourceId("order-block-region-v1",z.block.candle_time,z.direction,block_id,error) || block_id!=z.block.id ||
            !AZSourceId("order-block-origin-v1",z.formation,z.direction,origin_id,error) || origin_id!=z.origin.id ||
            !AZOBId("order-block-zone-v1",z.block.id,"str",AZH1ISO(z.formation),"datetime","","",zone_id,error) || zone_id!=z.id)
            return AZFail(error,"ob_state","invalid original block identity");
      }
      for(int i=0;i<ArraySize(s.sweeps);i++)
      { AZSweep sw=s.sweeps[i]; if(!sw.present || sw.index<s.segment || sw.index>s.index || s.index-sw.index>12 ||
          sw.known_at<=0 || sw.known_at>cutoff || sw.low<=0 || sw.high<sw.low || !MathIsValidNumber(sw.low) || !MathIsValidNumber(sw.high) ||
          (sw.level.side!="low" && sw.level.side!="high") || sw.level.price<=0 || !MathIsValidNumber(sw.level.price) || sw.level.known_at>=sw.known_at)
          return AZFail(error,"ob_state","invalid retained raw sweep"); }
      for(int i=0;i<ArraySize(s.used);i++) if(s.used[i].candle_time<=0 || s.used[i].candle_time>cutoff ||
         (s.used[i].direction!="long" && s.used[i].direction!="short")) return AZFail(error,"ob_state","invalid used candle identity");
      if(m.configured && (m.symbol!=s.symbol || m.tick_size!=s.tick_size)) return AZFail(error,"ob_state","binding mismatch");
      m=s; ArrayResize(raw,0); return true;
   }
};
#endif
