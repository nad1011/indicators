#ifndef AZ03_STRATEGY_CASES_MQH
#define AZ03_STRATEGY_CASES_MQH
#include "Strategy.mqh"
string AZStrategyLevel(const double price,const long formed,const long known=0)
{ return "{\"formed_at\":"+AZOBTime(formed)+(known>0 ? ",\"known_at\":"+AZOBTime(known) : "")+",\"price\":"+AZH1Num(price)+"}"; }
string AZOpeningJSON(const AZOpeningRange &r)
{
   if(r.id=="") return "null";
   return "{\"high\":"+AZH1Num(r.high)+",\"high_level\":"+AZStrategyLevel(r.high,r.high_at,r.known_at)+",\"id\":"+AZJsonString(r.id)+
      ",\"known_at\":"+AZOBTime(r.known_at)+",\"low\":"+AZH1Num(r.low)+",\"low_level\":"+AZStrategyLevel(r.low,r.low_at,r.known_at)+",\"start\":"+AZOBTime(r.start)+"}";
}
string AZProtectPivotJSON(const AZProtectPivot &p)
{
   return "{\"center_high\":"+AZH1Num(p.center_high)+",\"center_low\":"+AZH1Num(p.center_low)+",\"center_open\":"+AZOBTime(p.center_open)+
      ",\"formed_at\":"+AZOBTime(p.formed_at)+",\"id\":"+AZJsonString(p.id)+",\"index\":"+IntegerToString(p.index)+",\"known_at\":"+AZOBTime(p.known_at)+
      ",\"pivot_time\":"+AZOBTime(p.formed_at)+",\"price\":"+AZH1Num(p.price)+",\"side\":"+AZJsonString(p.side)+",\"timeframe\":\"M5\"}";
}
string AZProtectionJSON(const AZProtectionEvidence &e)
{
   if(!e.present) return "null";
   return "{\"first_open\":"+AZOBTime(e.first_open)+",\"high\":"+AZH1Num(e.high)+",\"known_at\":"+AZOBTime(e.known_at)+",\"low\":"+AZH1Num(e.low)+
      ",\"name\":\"m5_center_to_source\",\"pivot\":"+AZProtectPivotJSON(e.pivot)+"}";
}
string AZStrategySetupJSON(const AZSetup &p)
{
   bool opening=p.source=="opening_range",ob=p.ob.present; AZS04Evidence e=p.s04;
   string cs=""; for(int i=0;i<ArraySize(e.components);i++) AZAppendJSON(cs,AZOBRegionJSON(e.components[i],true));
   if(p.shared.protection.present) AZAppendJSON(cs,AZProtectionJSON(p.shared.protection));
   string regional="{\"buffer_atr\":0.25,\"components\":["+cs+"]";
   if(!opening) regional+=",\"lookback\":6";
   if(!opening || p.shared.protection.present) regional+=",\"mode\":"+AZJsonString(p.shared.regional_mode);
   regional+=",\"original_atr\":"+AZH1Num(p.atr);
   if(!opening) regional+=",\"original_regional_setup_id\":"+AZJsonString(e.original_regional_id)+",\"tick_size\":"+AZH1Num(e.tick_size);
   regional+="}";
   string regions="{";
   if(ob) regions+="\"block\":"+AZOBRegionJSON(p.ob.block)+",\"origin\":"+AZOBRegionJSON(p.ob.origin)+",";
   else if(!opening) { regions+="\"ifvg\":"+AZIfvgRegionJSON(p.ifvg.ifvg_region)+","; if(p.ifvg.origin.id!="") regions+="\"origin\":"+AZIfvgRegionJSON(p.ifvg.origin)+","; }
   regions+="\"regional\":"+AZOBRegionJSON(e.regional);
   if(ob) { AZSourceRegion r; r.low=p.ob.sweep.low; r.high=p.ob.sweep.high; r.known_at=p.ob.sweep.known_at; AZError error;
      AZSourceId("ob-sweep-region",r.known_at,p.direction,r.id,error); regions+=",\"sweep\":"+AZOBRegionJSON(r); }
   else if(!opening) regions+=",\"sweep\":"+AZIfvgRegionJSON(p.ifvg.sweep_region);
   regions+="}";
   string structure="null",campaign="null",campaign_ev="null";
   if(e.annotated)
   {
      structure="{"; if(opening) structure+="\"atr\":"+AZH1Num(p.atr)+",";
      structure+="\"broken\":"+AZStrategyLevel(e.broken,e.broken_at,opening ? p.opening.known_at : 0);
      if(opening) structure+=",\"direction\":"+AZJsonString(p.direction);
      structure+=",\"id\":"+AZJsonString(e.structure_id)+",\"kind\":"+AZJsonString(e.structure_kind)+",\"known_at\":"+AZOBTime(e.structure_known_at)+
         ",\"protected\":"+AZStrategyLevel(e.protected_price,e.protected_at,opening ? p.opening.known_at : 0)+"}";
      campaign=AZOBRegionJSON(e.campaign); campaign_ev="{\"id\":"+AZJsonString(e.evidence_id)+",\"known_at\":"+AZOBTime(e.campaign_known_at)+"}";
   }
   return "{\"atr\":"+AZH1Num(p.atr)+",\"campaign_evidence\":"+campaign_ev+",\"campaign_policy\":"+AZH1Nullable(e.campaign_policy)+",\"campaign_region\":"+campaign+
      ",\"direction\":"+AZJsonString(p.direction)+",\"entry\":"+AZH1Num(p.entry)+",\"fvg_time\":"+(p.fvg_time.present ? AZOBTime(AZH1Epoch(p.fvg_time.value)) : "null")+
      ",\"h1\":"+(opening ? AZH1TrendJSON(p.ifvg.context,true) : AZH1ContextJSON(p.ifvg.context))+",\"id\":"+AZJsonString(p.id)+",\"inversion_time\":"+AZOBTime(AZH1Epoch(p.inversion_time))+
      ",\"mss_time\":"+(opening ? AZOBTime(AZH1Epoch(p.inversion_time)) : ob ? AZOBTime(p.ob.formation) : "null")+",\"ob\":"+AZOBEvidenceJSON(p.ob,true)+
      ",\"opening\":"+AZOpeningJSON(p.opening)+",\"parent\":"+AZH1Nullable(e.parent_id)+",\"priority\":"+AZH1Nullable(p.priority)+",\"protection\":"+AZProtectionJSON(p.shared.protection)+
      ",\"regional\":"+regional+",\"regions\":"+regions+",\"shared_parent\":"+AZH1Nullable(p.shared.parent_id)+",\"source\":"+AZJsonString(p.source)+",\"source_family\":"+AZH1Nullable(p.shared.family)+
      ",\"stop\":"+AZH1Num(p.stop)+",\"structure\":"+structure+",\"sweep\":"+(opening ? "null" : AZSweepJSON(ob ? p.ob.sweep : p.ifvg.sweep))+
      ",\"sweep_time\":"+(opening ? "null" : AZOBTime(ob ? p.ob.sweep.known_at : p.ifvg.sweep.known_at))+",\"target\":"+AZH1Num(p.target)+",\"version\":"+AZJsonString(p.family)+"}";
}
string AZStrategyDecisionJSON(const AZDecision &d)
{
   if(d.stream=="opening")
   {
      string s="{\"allowed\":"+AZH1Bool(d.allowed)+",\"known_at\":"+AZOBTime(d.known_at);
      if(d.reason=="observed_complete_session_range") s+=",\"range\":"+AZOpeningJSON(d.opening);
      else if(d.start>0) s+=",\"range_start\":"+AZOBTime(d.start);
      else s+=",\"range_id\":"+AZJsonString(d.opening.id);
      s+=",\"reason\":"+AZJsonString(d.reason); if(d.setup_id!="") s+=",\"setup_id\":"+AZJsonString(d.setup_id);
      return s+",\"stage\":"+AZJsonString(d.stage)+"}";
   }
   if(d.stream=="protection_timeline")
   {
      string s="{";
      if(d.reason=="m5_protection_gap_reset") { string ps=""; for(int i=0;i<ArraySize(d.consumed);i++) AZAppendJSON(ps,AZProtectPivotJSON(d.consumed[i])); s+="\"consumed\":["+ps+"],"; }
      s+="\"known_at\":"+AZOBTime(d.known_at);
      if(d.start>0) s+=",\"missing_from\":"+AZOBTime(d.start);
      if(d.pivot.id!="") s+=",\"pivot\":"+AZProtectPivotJSON(d.pivot);
      return s+",\"reason\":"+AZJsonString(d.reason)+"}";
   }
   if(d.stream=="trend") return "{\"aligned\":"+AZH1Bool(d.aligned)+",\"allowed\":"+AZH1Bool(d.allowed)+",\"fresh\":"+AZH1Bool(d.fresh)+
      ",\"gate_enabled\":"+AZH1Bool(d.gate_enabled)+",\"h1_context\":"+(d.trend.observed_at>0 ? AZH1TrendJSON(d.trend,true) : "null")+
      ",\"known_at\":"+AZOBTime(d.known_at)+",\"reason\":"+AZJsonString(d.reason)+",\"setup_id\":"+AZJsonString(d.setup_id)+",\"source_family\":"+AZJsonString(d.source_family)+"}";
   if(d.stream=="required_protection" || d.stream=="optional_protection") return "{\"allowed\":"+AZH1Bool(d.allowed)+",\"known_at\":"+AZOBTime(d.known_at)+
      ",\"parent_setup_id\":"+AZJsonString(d.parent_id)+",\"protection_evidence\":"+AZProtectionJSON(d.protection)+",\"reason\":"+AZJsonString(d.reason)+
      ",\"setup_id\":"+AZH1Nullable(d.setup_id)+",\"source_family\":"+AZJsonString(d.source_family)+"}";
   return "{\"allowed\":"+AZH1Bool(d.allowed)+",\"known_at\":"+AZOBTime(d.known_at)+",\"reason\":"+AZJsonString(d.reason)+",\"selected_setup_id\":"+AZJsonString(d.selected_id)+
      ",\"setup_id\":"+AZJsonString(d.setup_id)+",\"source_family\":"+AZJsonString(d.source_family)+"}";
}
#include "StrategyExpectedVectors.mqh"
bool AZRunStrategy(const AZBar &bars[],const AZBar &h1[],const bool restart,string &out[])
{
   ArrayResize(out,14); for(int i=0;i<14;i++) out[i]="";
   CAZStrategy *strategy=new CAZStrategy; AZError error; AZSymbolSpec spec; spec.envelope.binding.symbol="NAS100"; spec.tick_size=.1;
   AZClockMap map=AZFixtureClock(); bool ok=strategy.Init(spec,map,error); int pointer=0;
   AZDecision opening_ds[];
   for(int i=0;i<ArraySize(bars) && ok;i++)
   {
      if(restart && i==ArraySize(bars)/2)
      { AZState state; ok=strategy.Save(state,error); delete strategy; strategy=new CAZStrategy; ok=ok && strategy.Restore(state,error); }
      AZBar supplied[]; while(pointer<ArraySize(h1) && AZH1Epoch(h1[pointer].utc_close.value)<=AZH1Epoch(bars[i].utc_close.value))
      { int n=ArraySize(supplied); ArrayResize(supplied,n+1); supplied[n]=h1[pointer++]; }
      AZDecision ds[]; AZSetup ps[];
      ok=ok && strategy.Step(bars[i],supplied,ds,ps,error);
      if(!ok) { Print("strategy step failed i=",i," ",error.code," ",error.message); break; }
      AZStrategyStages stages; strategy.Stages(stages);
      for(int j=0;j<ArraySize(stages.s04);j++) AZAppendJSON(out[0],AZStrategySetupJSON(stages.s04[j]));
      for(int j=0;j<ArraySize(stages.opening);j++) AZAppendJSON(out[1],AZStrategySetupJSON(stages.opening[j]));
      for(int j=0;j<ArraySize(stages.prepared);j++) AZAppendJSON(out[2],AZStrategySetupJSON(stages.prepared[j]));
      for(int j=0;j<ArraySize(stages.trend);j++) AZAppendJSON(out[3],AZStrategySetupJSON(stages.trend[j]));
      for(int j=0;j<ArraySize(stages.required);j++) AZAppendJSON(out[4],AZStrategySetupJSON(stages.required[j]));
      for(int j=0;j<ArraySize(ps);j++) AZAppendJSON(out[5],AZStrategySetupJSON(ps[j]));
      string streams[]={"opening","protection_timeline","trend","trend_merge","required_protection","required_merge","optional_protection","optional_merge"};
      for(int j=0;j<ArraySize(ds);j++) for(int k=0;k<8;k++) if(ds[j].stream==streams[k])
      { if(k==0) AZPushDecision(opening_ds,ds[j]); else AZAppendJSON(out[k+6],AZStrategyDecisionJSON(ds[j])); }
   }
   // Batch opening.scan sorts late absence evidence by known_at, stably.
   for(int i=1;i<ArraySize(opening_ds);i++) { AZDecision d=opening_ds[i]; int j=i-1;
      while(j>=0 && opening_ds[j].known_at>d.known_at) { opening_ds[j+1]=opening_ds[j]; j--; } opening_ds[j+1]=d; }
   for(int i=0;i<ArraySize(opening_ds);i++) AZAppendJSON(out[6],AZStrategyDecisionJSON(opening_ds[i]));
   for(int i=0;i<14;i++) out[i]="["+out[i]+"]";
   delete strategy; return ok;
}
string AZStrategyStateText(const AZState &s)
{
   AZStrategyCheckpoint c=s.strategy;
   string out=IntegerToString(c.index)+":"+IntegerToString(c.segment)+":"+IntegerToString(c.opening.day)+":"+IntegerToString(c.opening.last_close)+AZOBCheckpointText(s);
   out+=AZH1ContextJSON(s.h1.context)+AZH1TrendJSON(s.h1.context,true)+IntegerToString(s.h1.segment_hours)+IntegerToString(s.h1.prior_atr_sum);
   for(int i=0;i<ArraySize(s.h1.previous);i++) out+=AZH1BarJSON(s.h1.previous[i]);
   for(int i=0;i<ArraySize(s.h1.ranges);i++) out+=IntegerToString(s.h1.ranges[i])+":"+IntegerToString(s.h1.range_places[i])+";";
   out+=IntegerToString(s.liquidity.index)+":"+IntegerToString(s.liquidity.segment)+":"+IntegerToString(s.liquidity.day_start)+":"+IntegerToString(s.liquidity.day_end)+AZH1Num(s.liquidity.day_low)+AZH1Num(s.liquidity.day_high);
   for(int i=0;i<ArraySize(s.liquidity.levels);i++) out+=AZLiquidityLevelJSON(s.liquidity.levels[i]);
   out+=AZSweepJSON(s.liquidity.ifvg_long)+AZSweepJSON(s.liquidity.ifvg_short)+AZSweepJSON(s.liquidity.ob_long)+AZSweepJSON(s.liquidity.ob_short);
   out+=IntegerToString(s.ifvg.index)+":"+IntegerToString(s.ifvg.segment)+":"+IntegerToString(s.ifvg.context_floor)+AZH1ContextJSON(s.ifvg.context);
   for(int i=0;i<ArraySize(s.ifvg.zones);i++) out+=s.ifvg.zones[i].id+AZH1Num(s.ifvg.zones[i].low)+AZH1Num(s.ifvg.zones[i].high);
   for(int i=0;i<ArraySize(s.ifvg.ranges);i++) out+=AZH1Num(s.ifvg.ranges[i])+";";
   for(int i=0;i<ArraySize(c.history);i++) out+=AZH1BarJSON(c.history[i])+c.history[i].id+IntegerToString(c.history[i].server_open)+AZH1Num(c.history[i].volume);
   for(int i=0;i<ArraySize(c.opening.ranges);i++) out+=AZH1Num(c.opening.ranges[i])+";";
   for(int i=0;i<3;i++) out+=IntegerToString(c.opening.windows[i].phase)+":"+IntegerToString(c.opening.windows[i].count)+AZOpeningJSON(c.opening.windows[i].range);
   for(int i=0;i<ArraySize(c.pivots);i++) out+=AZProtectPivotJSON(c.pivots[i]);
   for(int i=0;i<ArraySize(c.selected);i++) out+=AZStrategySetupJSON(c.selected[i]);
   return out;
}
string AZStrategyStepText(const AZDecision &ds[],const AZSetup &ps[])
{
   string out="";
   for(int i=0;i<ArraySize(ds);i++)
   {
      out+=ds[i].stream+":";
      if(ds[i].stream=="h1") out+=AZH1DecisionJSON(ds[i]);
      else if(ds[i].stream=="liquidity") out+=AZDailyDecisionJSON(ds[i]);
      else if(ds[i].stream=="ifvg") out+=AZIfvgDecisionJSON(ds[i]);
      else if(ds[i].stream=="order_block") out+=AZOBDecisionJSON(ds[i]);
      else out+=AZStrategyDecisionJSON(ds[i]);
   }
   for(int i=0;i<ArraySize(ps);i++) out+=AZStrategySetupJSON(ps[i]); return out;
}
bool AZStrategySeed(const int f,const int stop,AZState &saved,AZBar &bars[],AZBar &h1[],AZError &error)
{
   string name,expected[]; AZStrategyVector(f,name,bars,h1,expected); CAZStrategy strategy;
   AZSymbolSpec spec; spec.envelope.binding.symbol="NAS100"; spec.tick_size=.1; AZClockMap map=AZFixtureClock();
   bool ok=strategy.Init(spec,map,error); int pointer=0;
   for(int i=0;i<=stop && ok;i++)
   {
      AZBar supplied[]; while(pointer<ArraySize(h1) && AZH1Epoch(h1[pointer].utc_close.value)<=AZH1Epoch(bars[i].utc_close.value))
      { int n=ArraySize(supplied); ArrayResize(supplied,n+1); supplied[n]=h1[pointer++]; }
      AZDecision ds[]; AZSetup ps[]; ok=strategy.Step(bars[i],supplied,ds,ps,error);
   }
   return ok && strategy.Save(saved,error);
}
string AZStrategyGuards()
{
   string steps="",restores=""; bool all=true; AZError error;
   for(int variant=0;variant<7;variant++)
   {
      AZState saved; AZBar bars[],h1[],supplied[],bad_h1[]; bool ready=AZStrategySeed(8,variant>=5 ? 17 : -1,saved,bars,h1,error);
      AZBar good=bars[0]; if(variant>=5) AZIfvgInput(good,bars[17].server_close,103,104,102,103);
      for(int k=0;k<ArraySize(h1) && variant<5;k++) if(AZH1Epoch(h1[k].utc_close.value)<=AZH1Epoch(good.utc_close.value))
      { int n=ArraySize(supplied); ArrayResize(supplied,n+1); supplied[n]=h1[k]; }
      ArrayResize(bad_h1,ArraySize(supplied)); for(int k=0;k<ArraySize(supplied);k++) bad_h1[k]=supplied[k];
      AZBar bad=good;
      if(variant==0) bad_h1[ArraySize(bad_h1)-1].close=0;
      if(variant==1) bad.close=0;
      if(variant==2) { bad.server_open+=3600; bad.server_close+=3600; }
      if(variant==3) { bad.high=1e20; bad.close=1e20; }
      if(variant==4) { int n=ArraySize(bad_h1); ArrayResize(bad_h1,n+1); AZH1Input(bad_h1[n],bad.server_open,100,101,99,100); }
      if(variant==5) { bad.high=1e20; bad.close=1e20; }
      if(variant==6) { bad.server_open+=3600; bad.server_close+=3600; }
      CAZStrategy target,clean; bool loaded=ready && target.Restore(saved,error) && clean.Restore(saved,error);
      AZDecision ds[],clean_ds[]; AZSetup ps[],clean_ps[]; ArrayResize(ds,1); ArrayResize(ps,1);
      bool rejected=loaded && !target.Step(bad,bad_h1,ds,ps,error) && ArraySize(ds)==0 && ArraySize(ps)==0;
      AZState after; target.Save(after,error); bool unchanged=AZStrategyStateText(after)==AZStrategyStateText(saved);
      bool continued=target.Step(good,supplied,ds,ps,error) && clean.Step(good,supplied,clean_ds,clean_ps,error) && AZStrategyStepText(ds,ps)==AZStrategyStepText(clean_ds,clean_ps);
      AZState a,b; target.Save(a,error); clean.Save(b,error); continued=continued && AZStrategyStateText(a)==AZStrategyStateText(b);
      AZAssert(rejected,"strategy_bad_step_rejected_"+IntegerToString(variant)); AZAssert(unchanged,"strategy_bad_step_rollback_"+IntegerToString(variant)); AZAssert(continued,"strategy_bad_step_valid_retry_"+IntegerToString(variant));
      all=all && rejected && unchanged && continued; AZAppendJSON(steps,"{\"variant\":"+IntegerToString(variant)+",\"rejected\":"+AZH1Bool(rejected)+",\"unchanged\":"+AZH1Bool(unchanged)+",\"continued\":"+AZH1Bool(continued)+"}");
   }
   for(int variant=0;variant<17;variant++)
   {
      AZState saved; AZBar bars[],h1[]; bool ready=AZStrategySeed(8,variant==14 ? 16 : 17,saved,bars,h1,error); AZState corrupt=saved;
      int n=ArraySize(corrupt.strategy.history);
      if(variant==0) corrupt.strategy.map.rows[0].offset_seconds=3600;
      if(variant==1) corrupt.strategy.history[n-1].high+=1;
      if(variant==2) corrupt.strategy.opening.ranges[0]+=1;
      if(variant==3) corrupt.strategy.opening.windows[0].range.id="unrelated";
      if(variant==4) corrupt.strategy.opening.day-=86400;
      if(variant==5) corrupt.strategy.pivots[0].price+=.1;
      if(variant==6) corrupt.strategy.index++;
      if(variant==7) corrupt.h1.context.ema20=MathArcsin(2.0);
      if(variant==8) corrupt.ifvg.previous[ArraySize(corrupt.ifvg.previous)-1].id="unrelated";
      if(variant==9) corrupt.strategy.selected[0].priority="";
      if(variant==10) corrupt.strategy.selected[0].structure_id="";
      if(variant==11) corrupt.strategy.selected[0].priority="unrelated";
      if(variant==12) corrupt.strategy.selected[0].s04.broken_at-=300;
      if(variant==13) corrupt.strategy.opening.last_close+=300;
      if(variant==14) ArrayResize(corrupt.strategy.pivots,0);
      if(variant==15) corrupt.strategy.selected[0].shared.protection.pivot.price+=.1;
      if(variant==16) corrupt.strategy.selected[0].atr+=1;
      CAZStrategy target,clean; bool loaded=ready && target.Restore(saved,error) && clean.Restore(saved,error);
      bool rejected=loaded && !target.Restore(corrupt,error); AZState after; target.Save(after,error); bool unchanged=AZStrategyStateText(after)==AZStrategyStateText(saved);
      AZBar next,none[]; AZIfvgInput(next,bars[17].server_close,103,104,102,103); AZDecision ds[],clean_ds[]; AZSetup ps[],clean_ps[];
      if(variant==14) next=bars[17];
      bool continued=target.Step(next,none,ds,ps,error) && clean.Step(next,none,clean_ds,clean_ps,error) && AZStrategyStepText(ds,ps)==AZStrategyStepText(clean_ds,clean_ps);
      AZState a,b; target.Save(a,error); clean.Save(b,error); continued=continued && (variant==14 || ArraySize(a.strategy.selected)==0) && AZStrategyStateText(a)==AZStrategyStateText(b);
      AZAssert(rejected,"strategy_corrupt_restore_rejected_"+IntegerToString(variant)); AZAssert(unchanged,"strategy_corrupt_restore_rollback_"+IntegerToString(variant)); AZAssert(continued,"strategy_corrupt_restore_valid_continuation_"+IntegerToString(variant));
      all=all && rejected && unchanged && continued; AZAppendJSON(restores,"{\"variant\":"+IntegerToString(variant)+",\"rejected\":"+AZH1Bool(rejected)+",\"unchanged\":"+AZH1Bool(unchanged)+",\"continued\":"+AZH1Bool(continued)+"}");
   }
   return "\"strategy_guards\":{\"passed\":"+AZH1Bool(all)+",\"steps\":["+steps+"],\"restores\":["+restores+"]}";
}
bool AZLifecycleContinue(CAZStrategy &target,CAZStrategy &clean,const AZState &saved,const AZBar &bars[],const int variant,int &openings)
{
   AZError error; bool matches=true; openings=0;
   long cutoff=saved.strategy.opening.last_close,boundary=(cutoff/3600+1)*3600;
   int count=variant==1 ? (int)((boundary-cutoff)/300)+1 : variant==3 ? 3 : 1;
   for(int i=0;i<count;i++)
   {
      AZBar next,supplied[];
      if(variant==2) next=bars[17];
      else if(variant==3) next=bars[15+i];
      else AZIfvgInput(next,cutoff+i*300,103,variant==1 && i<count-1 ? 104 : 106,102,variant==1 && i<count-1 ? 103 : 105);
      if(variant==1 && next.server_close==boundary)
      { ArrayResize(supplied,1); AZH1Input(supplied[0],boundary-3600,99,151,98,150); }
      AZDecision ds[],expected_ds[]; AZSetup ps[],expected_ps[];
      bool a=target.Step(next,supplied,ds,ps,error),b=clean.Step(next,supplied,expected_ds,expected_ps,error);
      matches=matches && a && b && AZStrategyStepText(ds,ps)==AZStrategyStepText(expected_ds,expected_ps);
      for(int j=0;j<ArraySize(ps);j++) if(ps[j].shared.family=="opening") openings++;
      AZState actual,expected; target.Save(actual,error); clean.Save(expected,error);
      matches=matches && AZStrategyStateText(actual)==AZStrategyStateText(expected);
   }
   return matches;
}
string AZStrategyLifecycleCases()
{
   AZError error; bool all=true; string forged="",valid="";
   string names[]={"accepted_consumed_to_ready","rejected_consumed_to_ready","ready_to_consumed","partial_to_consumed"};
   for(int variant=0;variant<4;variant++)
   {
      AZState saved; AZBar bars[],h1[];
      bool seeded=AZStrategySeed(variant==1 ? 4 : 8,variant<2 ? 17 : variant==2 ? 16 : 14,saved,bars,h1,error);
      int original_phase=saved.strategy.opening.windows[0].phase;
      AZState corrupt=saved; corrupt.strategy.opening.windows[0].phase=variant<2 ? 2 : 3;
      CAZStrategy target,clean; bool loaded=seeded && target.Restore(saved,error) && clean.Restore(saved,error);
      bool setup=loaded && original_phase==(variant<2 ? 3 : variant==2 ? 2 : 1);
      bool rejected=loaded && !target.Restore(corrupt,error); AZState after; target.Save(after,error);
      bool unchanged=AZStrategyStateText(after)==AZStrategyStateText(saved); int openings=0;
      bool continued=AZLifecycleContinue(target,clean,saved,bars,variant,openings); int expected=variant<2 ? 0 : 1;
      AZAssert(setup,"strategy_lifecycle_original_"+names[variant]); AZAssert(rejected,"strategy_lifecycle_reject_"+names[variant]);
      AZAssert(unchanged,"strategy_lifecycle_unchanged_"+names[variant]); AZAssert(continued,"strategy_lifecycle_continue_"+names[variant]);
      AZAssert(openings==expected,"strategy_lifecycle_openings_"+names[variant]);
      all=all && setup && rejected && unchanged && continued && openings==expected;
      AZAppendJSON(forged,"{\"name\":"+AZJsonString(names[variant])+",\"original_phase\":"+IntegerToString(original_phase)+
         ",\"forged_phase\":"+IntegerToString(corrupt.strategy.opening.windows[0].phase)+",\"setup\":"+AZH1Bool(setup)+",\"rejected\":"+AZH1Bool(rejected)+
         ",\"unchanged\":"+AZH1Bool(unchanged)+",\"continued\":"+AZH1Bool(continued)+",\"actual_openings\":"+IntegerToString(openings)+",\"expected_openings\":"+IntegerToString(expected)+"}");
   }
   string controls[]={"accepted","rejected","ready","partial","expired","gap","retained_200"};
   int fixtures[]={8,4,8,8,14,12,28},stops[]={17,17,16,14,31,16,229},phases[]={3,3,2,1,3,3,3};
   for(int i=0;i<7;i++)
   {
      AZState saved; AZBar bars[],h1[]; bool seeded=AZStrategySeed(fixtures[i],stops[i],saved,bars,h1,error);
      CAZStrategy target,clean; bool restored=seeded && saved.strategy.opening.windows[i==6 ? 2 : 0].phase==phases[i] && target.Restore(saved,error) && clean.Restore(saved,error);
      AZState after; target.Save(after,error); bool preserved=restored && AZStrategyStateText(saved)==AZStrategyStateText(after);
      AZBar next,none[]; AZIfvgInput(next,bars[stops[i]].server_close,100,101,99,100); AZDecision ds[],expected_ds[]; AZSetup ps[],expected_ps[];
      bool continued=restored && target.Step(next,none,ds,ps,error) && clean.Step(next,none,expected_ds,expected_ps,error) && AZStrategyStepText(ds,ps)==AZStrategyStepText(expected_ds,expected_ps);
      AZState a,b; target.Save(a,error); clean.Save(b,error); continued=continued && AZStrategyStateText(a)==AZStrategyStateText(b);
      AZAssert(restored,"strategy_lifecycle_valid_restore_"+controls[i]); AZAssert(preserved,"strategy_lifecycle_valid_preserved_"+controls[i]); AZAssert(continued,"strategy_lifecycle_valid_continue_"+controls[i]);
      all=all && restored && preserved && continued;
      AZAppendJSON(valid,"{\"name\":"+AZJsonString(controls[i])+",\"restored\":"+AZH1Bool(restored)+",\"preserved\":"+AZH1Bool(preserved)+",\"continued\":"+AZH1Bool(continued)+"}");
   }
   return "\"strategy_lifecycle\":{\"passed\":"+AZH1Bool(all)+",\"forged\":["+forged+"],\"valid\":["+valid+"]}";
}
string AZStrategyCases()
{
   string output=""; bool restarts=true;
   string fields[]={"s04","opening","prepared","trend","required","setups","opening_decisions","protection_timeline","trend_decisions","trend_merge","required_protection","required_merge","optional_protection","optional_merge"};
   for(int f=0;f<AZ_STRATEGY_FIXTURE_COUNT;f++)
   {
      string name,expected[],actual[],restarted[]; AZBar bars[],h1[]; AZStrategyVector(f,name,bars,h1,expected);
      bool ok=AZRunStrategy(bars,h1,false,actual); AZAssert(ok,name+"_checked_steps");
      for(int field=0;field<14;field++)
      { if(actual[field]!=expected[field]) Print(name," field",field," actual=",actual[field]," expected=",expected[field]);
        AZAssert(actual[field]==expected[field],name+"_stage_"+IntegerToString(field)); }
      bool match=AZRunStrategy(bars,h1,true,restarted); for(int field=0;field<14;field++) match=match && actual[field]==restarted[field];
      AZAssert(match,name+"_fresh_midpoint_restart"); restarts=restarts && match;
      string item=""; for(int i=0;i<14;i++) AZAppendJSON(item,AZJsonString(fields[i])+":"+actual[i]); AZAppendJSON(output,AZJsonString(name)+":{"+item+"}");
   }
   AZAppendJSON(output,"\"strategy_restart\":{\"matches\":"+AZH1Bool(restarts)+"}"); AZAppendJSON(output,AZStrategyGuards()); AZAppendJSON(output,AZStrategyLifecycleCases()); return output;
}
#endif
