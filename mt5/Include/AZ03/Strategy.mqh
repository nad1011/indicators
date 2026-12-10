#ifndef AZ03_STRATEGY_MQH
#define AZ03_STRATEGY_MQH
#include "M5Protection.mqh"
#include "OperatingClock.mqh"
struct AZStrategyStages
{ AZSetup source[],s04[],opening[],prepared[],trend[],required[],final_setups[]; };
bool AZPrepareSource(const AZSetup &parent,const AZBar &history[],const AZSymbolSpec &spec,const string family,AZSetup &child,AZError &error)
{
   if(family!="s04" && family!="opening") return AZFail(error,"strategy_family","matching original source family required");
   AZSetup p=parent;
   if(family=="s04" && !AZAnnotateS04(parent,history,spec,p,error)) return false;
   if(!p.s04.regional_present || !p.s04.annotated) return AZFail(error,"strategy_prepare","original region and structure required");
   int sign=p.direction=="long" ? 1 : -1;
   if(!AZOutwardChecked((sign==1 ? p.s04.regional.low : p.s04.regional.high)-sign*MathMax(spec.tick_size,.25*p.atr),spec.tick_size,sign==-1,p.stop,error)) return false;
   AZIdentityPart ids[]; ArrayResize(ids,4); AZPart(ids[0],"str","shared-source-book-v1"); AZPart(ids[1],"str",parent.id); AZPart(ids[2],"str",family); AZFixedRule(ids[3],"BookRule");
   if(!AZStableId(ids,p.id,error)) return false;
   p.target=p.entry+2.25*(p.entry-p.stop); p.shared.family=family; p.shared.parent_id=parent.id; p.s04.buffer_atr=.25;
   p.s04.campaign=p.s04.regional; p.structure_id=p.s04.structure_id;
   ArrayResize(p.parent_ids,1); p.parent_ids[0]=parent.id; ArrayResize(p.region_ids,1); p.region_ids[0]=p.s04.regional.id;
   if(!AZPreparedValid(p,spec,error)) return false; child=p; return true;
}
bool AZEnhance(const AZSetup &parents[],const AZStrategyCheckpoint &s,const AZH1Context &context,AZStrategyStages &stages,AZDecision &decisions[],AZError &error)
{
   AZSetup ordered[],selected[],unused[]; AZDecision merge[],ds[];
   ArrayResize(ordered,ArraySize(parents)); for(int i=0;i<ArraySize(parents);i++) ordered[i]=parents[i]; AZPhysicalOrder(ordered);
   // Gate journals are independent of intermediate merged output.
   for(int i=0;i<ArraySize(ordered);i++)
   {
      AZSetup p=ordered[i]; if(!AZPreparedValid(p,s.spec,error)) return false;
      AZDecision d; d.stream="trend"; d.known_at=AZH1Epoch(p.inversion_time); d.setup_id=p.id; d.source_family=p.shared.family;
      d.gate_enabled=p.shared.family=="opening"; d.fresh=context.observed_at>0 && context.observed_at>=d.known_at/3600*3600;
      if(context.observed_at>d.known_at) return AZFail(error,"strategy_trend","causal H1 required");
      d.aligned=d.fresh && context.dual_direction==p.direction; d.allowed=!d.gate_enabled || d.aligned; d.trend=context;
      d.reason=!d.gate_enabled ? "h1_consensus_disabled" : d.aligned ? "h1_consensus_pass" : "h1_consensus_rejected";
      AZPushDecision(decisions,d); if(d.allowed) AZPushSetup(selected,p);
   }
   if(!AZMergePhysical(selected,s.spec,"trend_merge",stages.trend,merge,error)) return false;
   for(int i=0;i<ArraySize(merge);i++) AZPushDecision(decisions,merge[i]);
   if(!AZProtectSources(selected,s,"s04_required",stages.required,ds,error)) return false;
   // Required child IDs never become optional parents; allowed ORIGINAL IDs do.
   AZSetup originals[];
   for(int i=0;i<ArraySize(selected);i++) for(int j=0;j<ArraySize(ds);j++)
      if(ds[j].stream=="required_protection" && ds[j].allowed && ds[j].parent_id==selected[i].id) AZPushSetup(originals,selected[i]);
   for(int i=0;i<ArraySize(ds);i++) AZPushDecision(decisions,ds[i]);
   if(!AZProtectSources(originals,s,"both_optional",stages.final_setups,ds,error)) return false;
   for(int i=0;i<ArraySize(ds);i++) AZPushDecision(decisions,ds[i]);
   for(int i=0;i<ArraySize(stages.final_setups);i++)
   {
      stages.final_setups[i].region_ids[0]=stages.final_setups[i].s04.regional.id;
      if(!AZPreparedValid(stages.final_setups[i],s.spec,error)) return false;
   }
   return true;
}
bool AZStrategySameBar(const AZBar &a,const AZBar &b)
{
   if(a.id!=b.id || a.timeframe!=b.timeframe || a.envelope.binding.symbol!=b.envelope.binding.symbol ||
      a.server_open!=b.server_open || a.server_close!=b.server_close || AZH1Epoch(a.utc_open.value)!=AZH1Epoch(b.utc_open.value) ||
      AZH1Epoch(a.utc_close.value)!=AZH1Epoch(b.utc_close.value) || a.open!=b.open || a.high!=b.high || a.low!=b.low || a.close!=b.close ||
      a.volume!=b.volume || a.spread.present!=b.spread.present || (a.spread.present && a.spread.value!=b.spread.value) || ArraySize(a.quality_flags)!=ArraySize(b.quality_flags)) return false;
   for(int i=0;i<ArraySize(a.quality_flags);i++) if(a.quality_flags[i]!=b.quality_flags[i]) return false; return true;
}
bool AZStrategyRegionSame(const AZSourceRegion &a,const AZSourceRegion &b)
{ return a.id==b.id && a.name==b.name && a.low==b.low && a.high==b.high && a.first_open==b.first_open && a.known_at==b.known_at && a.candle_time==b.candle_time; }
bool AZOpeningRangeValid(const AZOpeningRange &r,const AZBar &history[],AZError &error)
{
   string id; if(!AZSourceId("fixed-session-range-v1",r.start,"",id,error)) return false;
   if(r.id!=id || r.known_at!=r.start+900 || !MathIsValidNumber(r.low) || !MathIsValidNumber(r.high) || r.low<=0 || r.high<r.low ||
      r.low_at<=r.start || r.low_at>r.known_at || r.high_at<=r.start || r.high_at>r.known_at) return AZFail(error,"strategy_range","original completed range evidence required");
   int first=-1; for(int i=0;i<ArraySize(history);i++) if(AZH1Epoch(history[i].utc_open.value)==r.start) first=i;
   // Expired, consumed windows may predate bounded retention. Their identity and
   // original clocks remain checked; active/final windows must have actual bars.
   if(first<0) return true;
   if(first+2>=ArraySize(history)) return AZFail(error,"strategy_range","three original range observations required");
   double low=history[first].low,high=history[first].high; long low_at=r.start+300,high_at=low_at;
   for(int i=0;i<3;i++)
   {
      AZBar b=history[first+i]; long close=AZH1Epoch(b.utc_close.value);
      if(AZH1Epoch(b.utc_open.value)!=r.start+i*300) return AZFail(error,"strategy_range","contiguous range evidence required");
      if(b.low<low) { low=b.low; low_at=close; } if(b.high>high) { high=b.high; high_at=close; }
   }
   return r.low==low && r.high==high && r.low_at==low_at && r.high_at==high_at ? true : AZFail(error,"strategy_range","actual first extrema required");
}
bool AZOpeningLifecycleValid(const AZStrategyCheckpoint &s,AZError &error)
{
   AZOpeningCheckpoint rebuilt; AZH1Context no_h1; AZBar prefix[];
   int n=ArraySize(s.history);
   for(int i=0;i<n;i++)
   {
      ArrayResize(prefix,i+1); prefix[i]=s.history[i]; AZSetup ignored_setups[]; AZDecision ignored_decisions[];
      // The first qualifying break consumes before H1 eligibility, so empty H1
      // reconstructs accepted and rejected lifecycle without emitting a setup.
      if(!AZOpeningStep(rebuilt,prefix[i],prefix,no_h1,s.spec,s.map,ignored_setups,ignored_decisions,error)) return false;
   }
   bool full_prefix=s.index+1==n;
   int windows[]={180,570,840};
   for(int i=0;i<3;i++)
   {
      if(!full_prefix && s.opening.day>0)
      {
         long start; if(!AZNYWallUTC(s.opening.day+windows[i]*60,s.map,start,error)) return false;
         // Retain old expired state when its original range/ATR predates the
         // bounded history. All active90minute windows plus14prior M5 fit200.
         if(n<=14 || start<AZH1Epoch(s.history[14].utc_open.value))
         {
            if(s.opening.last_close<start+5400) return AZFail(error,"strategy_state","active opening lifecycle evidence required");
            continue;
         }
      }
      AZOpeningWindow a=s.opening.windows[i],b=rebuilt.windows[i];
      if(a.phase!=b.phase || a.count!=b.count || a.range.id!=b.range.id || a.range.start!=b.range.start ||
         a.range.known_at!=b.range.known_at || a.range.low!=b.range.low || a.range.high!=b.range.high ||
         a.range.low_at!=b.range.low_at || a.range.high_at!=b.range.high_at)
         return AZFail(error,"strategy_state","actual original opening lifecycle required");
   }
   return true;
}
bool AZStrategyFinalValid(const AZSetup &p,const AZStrategyCheckpoint &s,AZError &error)
{
   if(!AZPreparedValid(p,s.spec,error)) return false;
   AZSetup raw=p,widened,base; AZS04Evidence blank; string priority;
   if(p.shared.family=="s04")
   {
      raw.id=p.s04.parent_id; raw.s04=blank;
      if(!AZPrepareS04(raw,s.history,s.spec,widened,error) || !AZPrepareSource(widened,s.history,s.spec,"s04",base,error)) return false;
   }
   else
   {
      if(!AZOpeningRangeValid(p.opening,s.history,error)) return false;
      int first=-1,end=-1; for(int i=0;i<ArraySize(s.history);i++)
      { if(AZH1Epoch(s.history[i].utc_open.value)==p.opening.start) first=i; if(AZH1Epoch(s.history[i].utc_close.value)==AZH1Epoch(p.inversion_time)) end=i; }
      if(first<0 || end<first+3) return AZFail(error,"strategy_final","actual original opening leg required");
      raw.s04=blank; raw.s04.annotated=true; raw.s04.regional_present=true; raw.s04.regional.low=s.history[first].low; raw.s04.regional.high=s.history[first].high;
      for(int i=first;i<=end;i++) { raw.s04.regional.low=MathMin(raw.s04.regional.low,s.history[i].low); raw.s04.regional.high=MathMax(raw.s04.regional.high,s.history[i].high); }
      AZIdentityPart ids[]; ArrayResize(ids,5); AZPart(ids[0],"str","opening-range-signal-v1"); AZFixedRule(ids[1],"RangeRule"); AZPart(ids[2],"str",p.opening.id); AZPart(ids[3],"str",p.direction); AZPart(ids[4],"datetime",p.inversion_time);
      if(!AZStableId(ids,raw.id,error) || !AZOBId("opening-range-region-v1",raw.id,"str","","","","",raw.s04.regional.id,error) ||
         !AZOBId("completed-session-range-structure-v1",p.opening.id,"str",p.direction,"str","","",raw.s04.structure_id,error)) return false;
      raw.s04.regional.first_open=p.opening.start; raw.s04.regional.known_at=AZH1Epoch(p.inversion_time);
      raw.s04.structure_known_at=raw.s04.regional.known_at; raw.s04.structure_kind="completed_session_range_break_or_rejection";
      bool up=p.direction=="long"; raw.s04.broken=up ? p.opening.high : p.opening.low; raw.s04.broken_at=up ? p.opening.high_at : p.opening.low_at;
      raw.s04.protected_price=up ? p.opening.low : p.opening.high; raw.s04.protected_at=up ? p.opening.low_at : p.opening.high_at;
      raw.s04.evidence_id=p.opening.id; raw.s04.campaign_known_at=raw.s04.regional.known_at;
      ArrayResize(raw.s04.components,1); raw.s04.components[0]=raw.s04.regional; raw.s04.components[0].name="whole_session_range_leg";
      ArrayResize(ids,6); AZPart(ids[0],"str","recent-physical-priority-v1"); AZPart(ids[1],"str","opening_range"); AZPart(ids[2],"str",p.direction); AZPart(ids[3],"null",""); AZPart(ids[4],"null",""); AZPart(ids[5],"datetime",p.inversion_time);
      if(!AZStableId(ids,raw.priority,error) || !AZPrepareSource(raw,s.history,s.spec,"opening",base,error)) return false;
   }
   if(base.shared.parent_id!=p.shared.parent_id || base.priority!=p.priority || base.structure_id!=p.structure_id || base.s04.structure_id!=p.s04.structure_id ||
      base.s04.structure_kind!=p.s04.structure_kind || base.s04.structure_known_at!=p.s04.structure_known_at || base.s04.broken!=p.s04.broken || base.s04.broken_at!=p.s04.broken_at ||
      base.s04.protected_price!=p.s04.protected_price || base.s04.protected_at!=p.s04.protected_at || base.s04.evidence_id!=p.s04.evidence_id ||
      base.s04.campaign_known_at!=p.s04.campaign_known_at || base.s04.campaign_policy!=p.s04.campaign_policy)
      return AZFail(error,"strategy_final","original structure and physical identity required");
   AZSetup parents[],expected[]; ArrayResize(parents,1); parents[0]=base; AZDecision ds[];
   if(!AZProtectSources(parents,s,"both_optional",expected,ds,error) || ArraySize(expected)!=1) return AZFail(error,"strategy_final","exact final protection required");
   AZSetup e=expected[0];
   if(ArraySize(p.s04.components)!=ArraySize(e.s04.components)) return AZFail(error,"strategy_final","all original region components required");
   for(int i=0;i<ArraySize(p.s04.components);i++) if(!AZStrategyRegionSame(p.s04.components[i],e.s04.components[i])) return AZFail(error,"strategy_final","actual original region components required");
   if(p.id!=e.id || p.stop!=e.stop || p.target!=e.target || p.s04.regional.id!=e.s04.regional.id || p.s04.regional.low!=e.s04.regional.low || p.s04.regional.high!=e.s04.regional.high ||
      p.s04.regional.first_open!=e.s04.regional.first_open || p.s04.regional.known_at!=e.s04.regional.known_at || p.shared.protection.present!=e.shared.protection.present ||
      !AZStrategyRegionSame(p.s04.campaign,e.s04.campaign) || p.shared.regional_mode!=e.shared.regional_mode ||
      (p.shared.protection.present && (!AZProtectPivotSame(p.shared.protection.pivot,e.shared.protection.pivot) || p.shared.protection.low!=e.shared.protection.low ||
      p.shared.protection.high!=e.shared.protection.high || p.shared.protection.first_open!=e.shared.protection.first_open || p.shared.protection.known_at!=e.shared.protection.known_at)) ||
      ArraySize(p.region_ids)!=1 || p.region_ids[0]!=p.s04.regional.id || ArraySize(p.parent_ids)!=1 || p.parent_ids[0]!=p.shared.parent_id)
      return AZFail(error,"strategy_final","actual final identity/region/price required");
   return true;
}
class CAZStrategy
{
private:
   AZState m; AZStrategyStages m_stages;
   // Operating view: Init/Restore keep validating retained bars against
   // the historical checkpoint map; Advance maps NEW H1 validation,
   // liquidity and opening steps through the effective map when set.
   AZClockMap m_effective; bool m_use_effective;
   void Append(AZDecision &out[],const AZDecision &in[],const string stream)
   { for(int i=0;i<ArraySize(in);i++) { AZDecision d=in[i]; if(stream!="") d.stream=stream; AZPushDecision(out,d); } }
   bool Modules(AZState &s,CAZH1 &h1,CAZLiquidity &liquidity,CAZIfvg &ifvg,CAZOrderBlock &ob,AZError &error)
   { return h1.Restore(s,error) && liquidity.Restore(s,error) && ifvg.Restore(s,error) && ob.Restore(s,error); }
   bool Advance(AZState &next,const AZBar &m5,const AZBar &new_h1[],AZDecision &ds[],AZStrategyStages &stages,AZError &error)
   {
      CAZH1 h1; CAZLiquidity liquidity; CAZIfvg ifvg; CAZOrderBlock ob;
      if(!Modules(next,h1,liquidity,ifvg,ob,error)) return false;
      AZDecision local[]; long cutoff=AZH1Epoch(m5.utc_close.value);
      AZClockMap use_map=m_use_effective ? m_effective : next.strategy.map;
      for(int i=0;i<ArraySize(new_h1);i++)
      {
         datetime mapped;
         if(!AZH1BarValid(new_h1[i],next.strategy.spec.envelope.binding.symbol) || AZH1Epoch(new_h1[i].utc_close.value)>cutoff ||
            !AZMapTime(new_h1[i].server_open,use_map,mapped,error) || (long)mapped!=AZH1Epoch(new_h1[i].utc_open.value) ||
            !AZMapTime(new_h1[i].server_close,use_map,mapped,error) || (long)mapped!=AZH1Epoch(new_h1[i].utc_close.value))
            return AZFail(error,"strategy_h1","causal mapped original H1 required");
         if(!h1.Step(new_h1[i],local,error)) return false; Append(ds,local,"h1");
      }
      AZH1Context context; h1.Context(context);
      if(context.observed_at>cutoff) return AZFail(error,"strategy_h1","H1 later than consumer");
      if(!liquidity.Step(m5,use_map,local,error)) return false; Append(ds,local,"liquidity");
      AZSetup iv[],blocks[];
      if(!ifvg.Step(m5,context,liquidity,iv,local,error)) return false; Append(ds,local,"ifvg");
      if(!ob.Step(m5,context,liquidity,blocks,local,error)) return false; Append(ds,local,"order_block");
      next.strategy.index++; if(next.strategy.index<0) return AZFail(error,"strategy_range","index overflow");
      int n=ArraySize(next.strategy.history); if(n==200) { for(int k=1;k<n;k++) next.strategy.history[k-1]=next.strategy.history[k]; n--; }
      ArrayResize(next.strategy.history,n+1); next.strategy.history[n]=m5;
      if(!AZMergeS04Sources(iv,blocks,stages.source,error)) return false;
      for(int i=0;i<ArraySize(stages.source);i++)
      { AZSetup p; if(!AZPrepareS04(stages.source[i],next.strategy.history,next.strategy.spec,p,error)) return false; AZPushSetup(stages.s04,p); }
      if(!AZOpeningStep(next.strategy.opening,m5,next.strategy.history,context,next.strategy.spec,use_map,stages.opening,local,error)) return false;
      Append(ds,local,"");
      if(!AZProtectTimeline(next.strategy,local,error)) return false; Append(ds,local,"");
      for(int family=0;family<2;family++)
      {
         int size=family==0 ? ArraySize(stages.s04) : ArraySize(stages.opening);
         for(int i=0;i<size;i++)
         { AZSetup p,child; if(family==0) p=stages.s04[i]; else p=stages.opening[i];
           if(!AZPrepareSource(p,next.strategy.history,next.strategy.spec,family==0 ? "s04" : "opening",child,error)) return false; AZPushSetup(stages.prepared,child); }
      }
      if(!AZEnhance(stages.prepared,next.strategy,context,stages,ds,error)) return false;
      ArrayResize(next.strategy.selected,ArraySize(stages.final_setups));
      for(int i=0;i<ArraySize(stages.final_setups);i++)
      { if(!AZStrategyFinalValid(stages.final_setups[i],next.strategy,error)) return false; next.strategy.selected[i]=stages.final_setups[i]; }
      return h1.Save(next,error) && liquidity.Save(next,error) && ifvg.Save(next,error) && ob.Save(next,error);
   }
public:
   bool Init(const AZSymbolSpec &spec,const AZClockMap &map,AZError &error)
   {
      AZState next; CAZH1 h1; CAZLiquidity liquidity; CAZIfvg ifvg; CAZOrderBlock ob;
      if(ArraySize(map.rows)==0 || ArraySize(map.ny_rows)==0) return AZFail(error,"strategy_clock","explicit complete map required");
      datetime utc; int offset;
      for(int i=0;i<ArraySize(map.rows);i++) if(!AZMapTime(map.rows[i].server_from,map,utc,error)) return false;
      for(int i=0;i<ArraySize(map.ny_rows);i++) if(!AZNewYorkOffset(map.ny_rows[i].utc_from,map,offset,error)) return false;
      string symbol=spec.envelope.binding.symbol;
      if(!h1.Configure(symbol,spec.tick_size,error) || !liquidity.Configure(symbol,spec.tick_size,error) || !ifvg.Configure(symbol,spec.tick_size,error) || !ob.Configure(symbol,spec.tick_size,error)) return false;
      next.strategy.configured=true; next.strategy.spec=spec; next.strategy.map=map;
      if(!h1.Save(next,error) || !liquidity.Save(next,error) || !ifvg.Save(next,error) || !ob.Save(next,error)) return false;
      m=next; AZStrategyStages empty; m_stages=empty;
      // ROUND23 Item 3: Init must establish the whole Step invariant.
      // Advance reads m_use_effective before any other write (line
      // 182): when true it maps new H1 bars through the default
      // unverified row-less m_effective instead of the checkpoint
      // map, so AZMapTime fails and the first seeded Step fails
      // with strategy_h1 even though Init returned true. Only
      // SetOperatingView may set the flag, and ConfigureRuntime
      // re-applies it after Init/Restore only when an operating
      // view is present (Controller.mqh:176-178); when absent,
      // false is the correct map selection, so resetting here
      // changes no correct flow (Feed.Configure already resets
      // its own flag the same way).
      m_use_effective=false; return true;
   }
   bool Step(const AZBar &m5,const AZBar &new_h1[],AZDecision &decisions[],AZSetup &setups[],AZError &error)
   {
      ArrayResize(decisions,0); ArrayResize(setups,0); AZStrategyStages empty; m_stages=empty; error.code=""; error.message="";
      if(!m.strategy.configured || !AZM5BarValid(m5,m.strategy.spec.envelope.binding.symbol)) return AZFail(error,"strategy_input","configured mapped M5 required");
      AZState next=m; AZDecision ds[]; AZStrategyStages stages;
      if(!Advance(next,m5,new_h1,ds,stages,error)) return false;
      m=next; m_stages=stages; ArrayResize(decisions,ArraySize(ds)); for(int i=0;i<ArraySize(ds);i++) decisions[i]=ds[i];
      ArrayResize(setups,ArraySize(stages.final_setups)); for(int i=0;i<ArraySize(setups);i++) setups[i]=stages.final_setups[i]; return true;
   }
   // Effective operating view from the restored checkpoint map plus
   // retained lineages. Requires a configured strategy (Init/Restore
   // first); the checkpoint map itself is never rewritten.
   bool SetOperatingView(const AZClockLineage &lineages[],AZError &error)
   {
      if(!m.strategy.configured) return AZFail(error,"strategy_unconfigured","operating view requires a configured strategy");
      AZClockMap effective; if(!AZOperatingView(m.strategy.map,lineages,effective,error)) return false;
      m_effective=effective; m_use_effective=true; return true;
   }
   void Stages(AZStrategyStages &stages) { stages=m_stages; }
   bool Save(AZState &state,AZError &error)
   {
      if(!m.strategy.configured) return AZFail(error,"strategy_state","unconfigured strategy");
      state.strategy=m.strategy; state.h1=m.h1; state.liquidity=m.liquidity; state.ifvg=m.ifvg; state.order_block=m.order_block; return true;
   }
   bool Restore(AZState &state,AZError &error)
   {
      AZState s=state; AZStrategyCheckpoint c=s.strategy; int n=ArraySize(c.history);
      CAZH1 h1; CAZLiquidity liquidity; CAZIfvg ifvg; CAZOrderBlock ob;
      if(!c.configured || c.index< -1 || c.segment<0 || c.segment>c.index+1 || n!=MathMin(200,c.index+1) ||
         c.index!=s.liquidity.index || c.index!=s.ifvg.index || c.index!=s.order_block.index || ArraySize(c.pivots)>26 || ArraySize(c.opening.ranges)>14 ||
         c.spec.envelope.binding.symbol!=s.h1.symbol || c.spec.tick_size!=s.h1.tick_size || c.spec.envelope.binding.symbol!=s.liquidity.symbol ||
         c.spec.tick_size!=s.liquidity.tick_size || c.spec.envelope.binding.symbol!=s.ifvg.symbol || c.spec.tick_size!=s.ifvg.tick_size ||
         c.spec.envelope.binding.symbol!=s.order_block.symbol || c.spec.tick_size!=s.order_block.tick_size ||
         (m.strategy.configured && (m.strategy.spec.envelope.binding.symbol!=c.spec.envelope.binding.symbol || m.strategy.spec.tick_size!=c.spec.tick_size ||
         m.strategy.map.id!=c.map.id || m.strategy.map.map_version!=c.map.map_version))) return AZFail(error,"strategy_state","checkpoint bounds/binding mismatch");
      CAZStrategy check; if(!check.Init(c.spec,c.map,error) || !Modules(s,h1,liquidity,ifvg,ob,error)) return false;
      for(int i=0;i<n;i++)
      {
         AZBar b=c.history[i]; datetime mapped;
         if(!AZM5BarValid(b,c.spec.envelope.binding.symbol) || (i>0 && (b.server_open<c.history[i-1].server_close || AZH1Epoch(b.utc_open.value)<AZH1Epoch(c.history[i-1].utc_close.value))) ||
            !AZMapTime(b.server_open,c.map,mapped,error) || (long)mapped!=AZH1Epoch(b.utc_open.value) || !AZMapTime(b.server_close,c.map,mapped,error) || (long)mapped!=AZH1Epoch(b.utc_close.value))
            return AZFail(error,"strategy_state","invalid retained original M5");
      }
      long cutoff=n>0 ? AZH1Epoch(c.history[n-1].utc_close.value) : 0;
      if(ArraySize(c.selected)>2) return AZFail(error,"strategy_state","bounded final selection required");
      for(int i=0;i<ArraySize(c.selected);i++)
         if(!AZStrategyFinalValid(c.selected[i],c,error) || AZH1Epoch(c.selected[i].inversion_time)!=cutoff)
            return AZFail(error,"strategy_state","original final-stage identities required");
      if(c.opening.last_close!=cutoff || s.h1.context.observed_at>cutoff || (n>0 &&
         (s.liquidity.previous[ArraySize(s.liquidity.previous)-1].id!=c.history[n-1].id || s.ifvg.previous[ArraySize(s.ifvg.previous)-1].id!=c.history[n-1].id ||
          s.order_block.previous[ArraySize(s.order_block.previous)-1].id!=c.history[n-1].id))) return AZFail(error,"strategy_state","module consumer clocks mismatch");
      if(n>0)
      {
         int offset; long open=AZH1Epoch(c.history[n-1].utc_open.value); if(!AZNewYorkOffset(open,c.map,offset,error)) return false;
         long local=open+offset; MqlDateTime date; TimeToStruct((datetime)local,date); long day=date.day_of_week==0 || date.day_of_week==6 ? 0 : local/86400*86400;
         if(c.opening.day!=day) return AZFail(error,"strategy_state","original observed NY day required");
         AZBar tails[]; ArrayResize(tails,3); tails[0]=s.liquidity.previous[ArraySize(s.liquidity.previous)-1]; tails[1]=s.ifvg.previous[ArraySize(s.ifvg.previous)-1]; tails[2]=s.order_block.previous[ArraySize(s.order_block.previous)-1];
         for(int i=0;i<3;i++) if(!AZStrategySameBar(tails[i],c.history[n-1])) return AZFail(error,"strategy_state","exact original module input required");
      }
      int ranges=(int)MathMin(14,c.index-c.segment+1);
      if(ArraySize(c.opening.ranges)!=ranges) return AZFail(error,"strategy_state","original opening ATR lineage required");
      for(int i=0;i<ranges;i++)
      {
         int k=n-ranges+i; double previous=k>0 && c.index-n+1+k>c.segment ? c.history[k-1].close : c.history[k].open;
         double tr=MathMax(c.history[k].high-c.history[k].low,MathMax(MathAbs(c.history[k].high-previous),MathAbs(c.history[k].low-previous)));
         if(!MathIsValidNumber(c.opening.ranges[i]) || c.opening.ranges[i]!=tr) return AZFail(error,"strategy_state","actual binary opening ATR required");
      }
      for(int i=0;i<3;i++)
      {
         AZOpeningWindow w=c.opening.windows[i];
         if(w.range.id!="" && !AZOpeningRangeValid(w.range,c.history,error)) return false;
         if(w.phase<0 || w.phase>3 || w.count<0 || w.count>3 || (w.range.known_at>cutoff) ||
            (w.phase==2 && (w.count!=3 || w.range.id=="" || w.range.known_at!=w.range.start+900 || w.range.low<=0 || w.range.high<w.range.low ||
             !MathIsValidNumber(w.range.low) || !MathIsValidNumber(w.range.high)))) return AZFail(error,"strategy_state","invalid opening range checkpoint");
      }
      if(!AZOpeningLifecycleValid(c,error)) return false;
      for(int i=0;i<ArraySize(c.pivots);i++)
      {
         AZProtectPivot p=c.pivots[i]; int center=-1; string id;
         for(int j=0;j<n;j++) if(AZH1Epoch(c.history[j].utc_close.value)==p.formed_at) center=j;
         if(p.side!="low" && p.side!="high") return AZFail(error,"strategy_state","invalid pivot side");
         if(!AZPivotId(p.side,p.formed_at,id,error)) return false;
         if(center<2 || center+2>=n || p.id!=id || p.index!=c.index-n+1+center || p.index<c.segment || cutoff-p.formed_at>3600 ||
            p.known_at!=AZH1Epoch(c.history[center+2].utc_close.value) || p.center_open!=AZH1Epoch(c.history[center].utc_open.value) ||
            p.center_low!=c.history[center].low || p.center_high!=c.history[center].high || p.price!=(p.side=="low" ? p.center_low : p.center_high))
            return AZFail(error,"strategy_state","invalid original pivot lineage");
         for(int j=center-2;j<n;j++)
         { if(j>center-2 && AZH1Epoch(c.history[j-1].utc_close.value)!=AZH1Epoch(c.history[j].utc_open.value)) return AZFail(error,"strategy_state","gapped pivot lineage");
           if(j<=center+2 && j!=center && (p.side=="low" ? p.price>=c.history[j].low : p.price<=c.history[j].high)) return AZFail(error,"strategy_state","nonstrict pivot");
           if(j>center+2 && (p.side=="low" ? c.history[j].close<p.price : c.history[j].close>p.price)) return AZFail(error,"strategy_state","broken pivot"); }
         for(int j=0;j<i;j++) if(c.pivots[j].id==p.id) return AZFail(error,"strategy_state","duplicate pivot");
      }
      // 200 retained inputs cover all active60minute pivots plus both wings.
      // Rebuild to detect missing pivots as well as corrupt supplied pivots.
      AZStrategyCheckpoint rebuilt; rebuilt.index=c.index-n; rebuilt.segment=rebuilt.index+1;
      for(int i=0;i<n;i++)
      {
         rebuilt.index++; ArrayResize(rebuilt.history,i+1); rebuilt.history[i]=c.history[i]; AZDecision ignored[];
         if(!AZProtectTimeline(rebuilt,ignored,error)) return false;
      }
      if(ArraySize(rebuilt.pivots)!=ArraySize(c.pivots)) return AZFail(error,"strategy_state","complete active pivot evidence required");
      for(int i=0;i<ArraySize(c.pivots);i++) if(!AZProtectPivotSame(c.pivots[i],rebuilt.pivots[i])) return AZFail(error,"strategy_state","exact active pivot evidence required");
      m=s; AZStrategyStages empty; m_stages=empty;
      // ROUND23 Item 3: same invariant as Init above — a restored
      // object must validate against its checkpoint map until
      // SetOperatingView is explicitly called again after Restore
      // (ConfigureRuntime does exactly that, but only when an
      // operating view is present, Controller.mqh:176-178; when
      // absent, false is the correct map selection); a stale flag
      // from a
      // previous life of this object must not survive Restore.
      m_use_effective=false; return true;
   }
};
#endif
