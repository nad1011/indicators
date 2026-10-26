#ifndef AZ03_LIQUIDITY_MQH
#define AZ03_LIQUIDITY_MQH
#include "Types.mqh"
#include "H1Context.mqh"
#include "Numeric.mqh"
bool AZM5BarValid(const AZBar &bar,const string symbol)
{
   AZBar test=bar; test.timeframe="H1"; test.server_close=test.server_open+3600;
   test.utc_close.value=AZH1ISO(AZH1Epoch(bar.utc_open.value)+3600);
   return bar.timeframe=="M5" && bar.server_close-bar.server_open==300 &&
      bar.utc_close.present && AZH1SecondUTC(bar.utc_close.value) &&
      AZH1Epoch(bar.utc_close.value)-AZH1Epoch(bar.utc_open.value)==300 && AZH1BarValid(test,symbol);
}
bool AZSourceId(const string kind,const long known,const string suffix,string &id,AZError &error)
{
   AZIdentityPart parts[]; ArrayResize(parts,suffix=="" ? 2 : 3);
   ArrayResize(parts[0].tokens,1); parts[0].tokens[0].kind="str"; parts[0].tokens[0].value=kind;
   ArrayResize(parts[1].tokens,1); parts[1].tokens[0].kind="datetime"; parts[1].tokens[0].value=AZH1ISO(known);
   if(suffix!="") { ArrayResize(parts[2].tokens,1); parts[2].tokens[0].kind="str"; parts[2].tokens[0].value=suffix; }
   return AZStableId(parts,id,error);
}
bool AZPivotId(const string side,const long known,string &id,AZError &error)
{
   AZIdentityPart p[]; ArrayResize(p,3);
   for(int i=0;i<3;i++) ArrayResize(p[i].tokens,1);
   p[0].tokens[0].kind="str"; p[0].tokens[0].value="M5";
   p[1].tokens[0].kind="str"; p[1].tokens[0].value=side;
   p[2].tokens[0].kind="datetime"; p[2].tokens[0].value=AZH1ISO(known);
   return AZStableId(p,id,error);
}
// A local wall clock is converted only by a matching explicit dated NY row.
bool AZNYWallUTC(const long wall,const AZClockMap &map,long &utc,AZError &error)
{
   int found=0; utc=0;
   for(int i=0;i<ArraySize(map.ny_rows);i++)
   {
      long candidate=wall-map.ny_rows[i].offset_seconds; int offset;
      if(candidate>=map.ny_rows[i].utc_from && candidate<map.ny_rows[i].utc_until)
      { if(!AZNewYorkOffset(candidate,map,offset,error)) return false; utc=candidate; found++; }
   }
   return found==1 ? true : AZFail(error,"liquidity_ny_mapping","unique dated NY boundary required");
}
class CAZLiquidity
{
private:
   AZLiquidityCheckpoint m;
   bool Bounds(const long utc,const AZClockMap &map,long &start,long &end,AZError &error)
   {
      int offset; if(!AZNewYorkOffset(utc,map,offset,error)) return false;
      long local=utc+offset,wall=(local/86400)*86400+17*3600;
      if(local>=wall) wall+=86400;
      return AZNYWallUTC(wall-86400,map,start,error) && AZNYWallUTC(wall,map,end,error);
   }
   bool Publish(AZLiquidityCheckpoint &s,AZDecision &decisions[],AZError &error)
   {
      if(!s.day_present || s.day_published) return true;
      s.day_published=true;
      // Weekday belongs to the NY date of the ending boundary, even across DST.
      MqlDateTime date; TimeToStruct((datetime)(s.day_end-12*3600),date);
      if(date.day_of_week==0 || date.day_of_week==6) return true;
      AZDecision d; d.stage="previous_day"; d.known_at=s.day_end; d.start=s.day_start; d.end=s.day_end;
      d.allowed=s.first_open<=s.day_start; d.reason=d.allowed ? "observed_completed_day" : "partial_first_day";
      d.observed_bars=s.day_observed; d.internal_gaps=s.day_gaps;
      int n=ArraySize(decisions); ArrayResize(decisions,n+1); decisions[n]=d;
      if(!d.allowed) return true;
      AZLiquidityLevel added[2];
      for(int i=0;i<2;i++)
      {
         added[i].side=i==0 ? "low" : "high"; added[i].price=i==0 ? s.day_low : s.day_high;
         added[i].known_at=s.day_end; added[i].valid_until=s.day_end+96*3600;
         added[i].range_first_open=s.day_start; added[i].observed_bars=s.day_observed;
         added[i].internal_gaps=s.day_gaps;
         if(!AZSourceId("previous-trading-day-v1",s.day_end,added[i].side,added[i].id,error)) return false;
      }
      // External scan activation sorts (known_at,id), whereas published output is low/high.
      for(int i=0;i<2;i++) { n=ArraySize(s.published); ArrayResize(s.published,n+1); s.published[n]=added[i]; }
      if(added[0].id>added[1].id) { AZLiquidityLevel swap=added[0]; added[0]=added[1]; added[1]=swap; }
      for(int i=0;i<2;i++) { n=ArraySize(s.levels); ArrayResize(s.levels,n+1); s.levels[n]=added[i]; }
      return true;
   }
   bool Advance(AZLiquidityCheckpoint &s,const AZBar &bar,const AZClockMap &map,
                AZDecision &decisions[],AZError &error)
   {
      long open=AZH1Epoch(bar.utc_open.value),close=AZH1Epoch(bar.utc_close.value),start,end;
      if(!Bounds(open,map,start,end,error)) return false;
      datetime mapped;
      if(!AZMapTime(bar.server_open,map,mapped,error) || (long)mapped!=open ||
         !AZMapTime(bar.server_close,map,mapped,error) || (long)mapped!=close)
         return AZFail(error,"liquidity_mapping","original server/UTC clock mismatch");
      if(s.map_id!="" && (s.map_id!=map.id || s.map_version!=map.map_version))
         return AZFail(error,"liquidity_mapping","checkpoint clock binding changed");
      s.map_id=map.id; s.map_version=map.map_version;
      s.index++; ArrayResize(s.published,0);
      bool gap=ArraySize(s.previous)>0 && AZH1Epoch(s.previous[ArraySize(s.previous)-1].utc_close.value)!=open;
      if(s.index==0) s.first_open=open;
      if(s.day_present && s.day_end!=end)
      { if(!Publish(s,decisions,error)) return false; s.day_present=false; }
      if(!s.day_present)
      {
         s.day_present=true; s.day_published=false; s.day_start=start; s.day_end=end;
         s.day_low=bar.low; s.day_high=bar.high; s.day_observed=0; s.day_gaps=0; s.day_last_close=open;
      }
      if(s.day_observed>0 && s.day_last_close!=open) s.day_gaps++;
      s.day_observed++; s.day_last_close=close; s.day_low=MathMin(s.day_low,bar.low); s.day_high=MathMax(s.day_high,bar.high);
      if(gap)
      {
         s.segment=s.index; ArrayResize(s.previous,0);
         AZSweep empty; s.ifvg_long=empty; s.ifvg_short=empty; s.ob_long=empty; s.ob_short=empty;
      }
      long latest=0;
      for(int i=0;i<ArraySize(s.levels);i++)
         if(s.levels[i].valid_until>0 && s.levels[i].known_at<=open) latest=MathMax(latest,s.levels[i].known_at);
      AZLiquidityLevel retained[];
      for(int i=0;i<ArraySize(s.levels);i++)
      {
         AZLiquidityLevel l=s.levels[i];
         if(l.valid_until>0 ? (open>=l.valid_until || (l.known_at<=open && l.known_at!=latest)) :
            (gap || s.index-l.index>72)) continue;
         int n=ArraySize(retained); ArrayResize(retained,n+1); retained[n]=l;
      }
      ArrayResize(s.levels,ArraySize(retained)); for(int k=0;k<ArraySize(retained);k++) s.levels[k]=retained[k];
      AZSweep il,is,ol,os; string consumed[];
      for(int i=0;i<ArraySize(s.levels);i++)
      {
         AZLiquidityLevel l=s.levels[i]; if(l.known_at>open) continue;
         bool longside=l.side=="low",beyond;
         if(!AZBeyondChecked(longside ? bar.low : bar.high,l.price,s.tick_size,longside ? -1 : 1,beyond,error)) return false;
         bool hit=beyond && (longside ? bar.close>l.price : bar.close<l.price);
         if(!hit) continue;
         int n=ArraySize(consumed); ArrayResize(consumed,n+1); consumed[n]=l.id;
         AZSweep next; next.present=true; next.level=l; next.known_at=close; next.index=s.index; next.low=bar.low; next.high=bar.high;
         if(longside)
         {
            if(!il.present || l.valid_until>0 || il.level.valid_until==0) il=next;
            if(!ol.present || l.valid_until>0) ol=next;
         }
         else
         {
            if(!is.present || l.valid_until>0 || is.level.valid_until==0) is=next;
            if(!os.present || l.valid_until>0) os=next;
         }
      }
      s.ambiguous=il.present && is.present;
      if(!s.ambiguous)
      { if(il.present) s.ifvg_long=il; if(is.present) s.ifvg_short=is;
        if(ol.present) s.ob_long=ol; if(os.present) s.ob_short=os; }
      ArrayResize(retained,0);
      for(int i=0;i<ArraySize(s.levels);i++)
      {
         bool used=false; for(int j=0;j<ArraySize(consumed);j++) if(s.levels[i].id==consumed[j]) used=true;
         if(!used) { int n=ArraySize(retained); ArrayResize(retained,n+1); retained[n]=s.levels[i]; }
      }
      ArrayResize(s.levels,ArraySize(retained)); for(int k=0;k<ArraySize(retained);k++) s.levels[k]=retained[k];
      if(ArraySize(s.previous)==4)
      {
         AZBar center=s.previous[2]; bool high=center.high>bar.high,low=center.low<bar.low;
         for(int j=0;j<4;j++) if(j!=2) { high=high && center.high>s.previous[j].high; low=low && center.low<s.previous[j].low; }
         for(int j=0;j<2;j++)
         {
            if(j==0 ? !high : !low) continue;
            AZLiquidityLevel pivot; pivot.side=j==0 ? "high" : "low"; pivot.price=j==0 ? center.high : center.low;
            pivot.pivot_time=AZH1Epoch(center.utc_close.value); pivot.known_at=close; pivot.index=s.index-2;
            if(!AZPivotId(pivot.side,pivot.pivot_time,pivot.id,error)) return false;
            int n=ArraySize(s.levels); ArrayResize(s.levels,n+1); s.levels[n]=pivot;
         }
      }
      int size=ArraySize(s.previous);
      if(size==4) { for(int i=0;i<3;i++) s.previous[i]=s.previous[i+1]; s.previous[3]=bar; }
      else { ArrayResize(s.previous,size+1); s.previous[size]=bar; }
      if(close>=s.day_end && !Publish(s,decisions,error)) return false;
      return true;
   }
public:
   bool Matches(const AZBar &bar,const string symbol,const double tick) const
   {
      int n=ArraySize(m.previous); if(!m.configured || n==0 || m.symbol!=symbol || m.tick_size!=tick) return false;
      AZBar last=m.previous[n-1];
      if(last.id!=bar.id || last.server_open!=bar.server_open || last.server_close!=bar.server_close ||
         AZH1Epoch(last.utc_open.value)!=AZH1Epoch(bar.utc_open.value) ||
         AZH1Epoch(last.utc_close.value)!=AZH1Epoch(bar.utc_close.value) ||
         last.open!=bar.open || last.high!=bar.high || last.low!=bar.low || last.close!=bar.close ||
         last.volume!=bar.volume || last.spread.present!=bar.spread.present ||
         (last.spread.present && last.spread.value!=bar.spread.value) ||
         ArraySize(last.quality_flags)!=ArraySize(bar.quality_flags)) return false;
      for(int i=0;i<ArraySize(last.quality_flags);i++) if(last.quality_flags[i]!=bar.quality_flags[i]) return false;
      return true;
   }
   bool Configure(const string symbol,const double tick,AZError &error)
   {
      AZDecimal value;
      if(symbol=="" || tick<=0 || !AZDecimalFromDouble(tick,value,error)) return AZFail(error,"liquidity_config","supported symbol/tick required");
      AZLiquidityCheckpoint next; next.configured=true; next.symbol=symbol; next.tick_size=tick; m=next; return true;
   }
   bool Step(const AZBar &bar,const AZClockMap &clock,AZDecision &decisions[],AZError &error)
   {
      ArrayResize(decisions,0); error.code=""; error.message="";
      int n=ArraySize(m.previous);
      if(!m.configured || !AZM5BarValid(bar,m.symbol) || (n>0 &&
         (bar.server_open<m.previous[n-1].server_close || AZH1Epoch(bar.utc_open.value)<AZH1Epoch(m.previous[n-1].utc_close.value))))
         return AZFail(error,"liquidity_input","configured ordered mapped M5 observations required");
      AZLiquidityCheckpoint next=m; AZDecision ds[];
      if(!Advance(next,bar,clock,ds,error)) return false;
      m=next; ArrayResize(decisions,ArraySize(ds)); for(int k=0;k<ArraySize(ds);k++) decisions[k]=ds[k]; return true;
   }
   bool View(const bool order_block,const string direction,AZSweep &sweep,bool &ambiguous,long &index) const
   {
      index=m.index; ambiguous=m.ambiguous;
      if(direction!="long" && direction!="short") return false;
      if(order_block) sweep=direction=="long" ? m.ob_long : m.ob_short;
      else sweep=direction=="long" ? m.ifvg_long : m.ifvg_short;
      if(order_block && sweep.present && m.index-sweep.index>12) { AZSweep empty; sweep=empty; }
      return m.configured;
   }
   void Published(AZLiquidityLevel &levels[]) const { ArrayResize(levels,ArraySize(m.published)); for(int k=0;k<ArraySize(levels);k++) levels[k]=m.published[k]; }
   bool Save(AZState &state,AZError &error) const
   { if(!m.configured) return AZFail(error,"liquidity_state","unconfigured source"); state.liquidity=m; return true; }
   bool Restore(const AZState &state,AZError &error)
   {
      AZLiquidityCheckpoint s=state.liquidity; int n=ArraySize(s.previous);
      if(!s.configured || s.symbol=="" || s.tick_size<=0 || !MathIsValidNumber(s.tick_size) || s.index< -1 ||
         n>4 || ArraySize(s.levels)>150 || ArraySize(s.published)>4 || (s.index>=0 && (n==0 || !s.day_present ||
         s.map_id=="" || s.map_version=="" || s.day_start>=s.day_end || s.day_observed<1 ||
         s.day_observed>s.index+1 || s.day_gaps<0 || s.day_gaps>=s.day_observed)))
         return AZFail(error,"liquidity_state","invalid bounded checkpoint");
      for(int i=0;i<n;i++) if(!AZM5BarValid(s.previous[i],s.symbol) || (i>0 &&
         (s.previous[i].server_open!=s.previous[i-1].server_close ||
          AZH1Epoch(s.previous[i].utc_open.value)!=AZH1Epoch(s.previous[i-1].utc_close.value))))
         return AZFail(error,"liquidity_state","invalid original retained bars");
      if(s.day_present && (n==0 || !MathIsValidNumber(s.day_low) || !MathIsValidNumber(s.day_high) ||
         s.day_low<=0 || s.day_high<=0 || s.day_low>s.day_high ||
         s.day_last_close!=AZH1Epoch(s.previous[n-1].utc_close.value) ||
         AZH1Epoch(s.previous[n-1].utc_open.value)<s.day_start ||
         AZH1Epoch(s.previous[n-1].utc_open.value)>=s.day_end ||
         s.day_low>s.previous[n-1].low || s.day_high<s.previous[n-1].high))
         return AZFail(error,"liquidity_state","invalid observed daily extrema or last-observation lineage");
      for(int i=0;i<ArraySize(s.levels);i++)
         if(s.levels[i].id=="" || (s.levels[i].side!="low" && s.levels[i].side!="high") ||
            !MathIsValidNumber(s.levels[i].price) || s.levels[i].price<=0 || s.levels[i].known_at<=0)
            return AZFail(error,"liquidity_state","invalid retained level");
      AZSweep sweeps[4]; sweeps[0]=s.ifvg_long; sweeps[1]=s.ifvg_short; sweeps[2]=s.ob_long; sweeps[3]=s.ob_short;
      for(int i=0;i<4;i++) if(sweeps[i].present && (sweeps[i].index<0 || sweeps[i].index>s.index ||
         sweeps[i].known_at<=0 || n==0 || sweeps[i].known_at>AZH1Epoch(s.previous[n-1].utc_close.value) ||
         sweeps[i].level.id=="" || sweeps[i].level.known_at>=sweeps[i].known_at ||
         sweeps[i].level.side!=(i%2==0 ? "low" : "high") ||
         !MathIsValidNumber(sweeps[i].low) || !MathIsValidNumber(sweeps[i].high) ||
         sweeps[i].low<=0 || sweeps[i].low>sweeps[i].high))
         return AZFail(error,"liquidity_state","invalid original sweep evidence");
      if(m.configured && (s.symbol!=m.symbol || s.tick_size!=m.tick_size)) return AZFail(error,"liquidity_state","symbol/tick binding mismatch");
      m=s; return true;
   }
};
#endif
