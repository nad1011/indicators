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
// ROUND23 Item 3: seed-stage diagnostics. The ROUND22 Windows runs show
// AZStrategySeed(8,17) returning false (guard variants 5/6 ready=false,
// seed_index=-1), but the seed error was overwritten by the guard's own
// Restore/Step calls before its Print, so the first failing stage and
// its error code were never logged. These prints close that gap: one
// line per stage (Init, each Step, final outcome) carrying only
// nonsecret data — fixture/stop/step indices, booleans, error codes,
// array sizes and the saved index. No prices, setup ids, bindings,
// paths or key material. Step lines are bounded by the fixture size
// (seed calls only, never a production tick loop).
bool AZStrategySeed(const int f,const int stop,AZState &saved,AZBar &bars[],AZBar &h1[],AZError &error)
{
   string name,expected[]; AZStrategyVector(f,name,bars,h1,expected); CAZStrategy strategy;
   AZSymbolSpec spec; spec.envelope.binding.symbol="NAS100"; spec.tick_size=.1; AZClockMap map=AZFixtureClock();
   bool ok=strategy.Init(spec,map,error);
   Print("strategy_seed_stage stage=init fixture=",f," stop=",stop," ok=",(ok ? 1 : 0)," error=",error.code);
   int pointer=0;
   for(int i=0;i<=stop && ok;i++)
   {
      AZBar supplied[]; while(pointer<ArraySize(h1) && AZH1Epoch(h1[pointer].utc_close.value)<=AZH1Epoch(bars[i].utc_close.value))
      { int n=ArraySize(supplied); ArrayResize(supplied,n+1); supplied[n]=h1[pointer++]; }
      AZDecision ds[]; AZSetup ps[]; ok=strategy.Step(bars[i],supplied,ds,ps,error);
      Print("strategy_seed_stage stage=step fixture=",f," i=",i," ok=",(ok ? 1 : 0)," error=",error.code," supplied=",ArraySize(supplied));
   }
   bool ready=ok && strategy.Save(saved,error);
   Print("strategy_seed_stage stage=done fixture=",f," stop=",stop," ready=",(ready ? 1 : 0)," error=",error.code," seed_index=",saved.strategy.index," bars=",ArraySize(bars)," history=",ArraySize(saved.strategy.history)," map_rows=",ArraySize(saved.strategy.map.rows));
   return ready;
}
// ROUND20 Item 4: isolated seeded-state guards for the two Windows-failing
// variants (5 and 6). These duplicate the original guard's seed/good/bad
// construction exactly, but test each requirement on a FRESH object pair
// without any preceding bad step (retry) or clean-restore conjunct (bad).
// That separation is the diagnosis: the original rejected assert differs
// from isolated_bad_rejected ONLY by the clean_restore conjunct, and the
// original valid_retry differs from isolated_retry_step ONLY by running
// the retry on the same target that already attempted the bad step.
// Isolated step_equal/state_equal are vacuous-true when either retry Step
// fails, so a failure of step_equal/state_equal alone means both Steps
// succeeded but their outputs/states diverged. CAUTION: retry_step conjoins
// restores AND Steps (retry_target_restored && retry_clean_restored &&
// retry_target && retry_clean), and bad_rejected likewise includes
// bad_restored, so a retry_step / bad_rejected failure alone does NOT prove
// a Step failure: check the restore booleans and error fields first.
// All diagnostics below are nonsecret:
// variant, seed/restore/step booleans, guard error codes, array sizes
// and the seed index only. No prices, setup ids, bindings or paths.
// Straight-line (no loop): each AZAssert below executes exactly once
// per variant block, so literal count equals executed count.
string AZStrategyItem4Isolated(bool &isolated_all)
{
   string out=""; AZError error;
   {
      int variant=5;
      AZState saved; AZBar bars[],h1[]; bool ready=AZStrategySeed(8,17,saved,bars,h1,error);
      AZBar good=bars[0]; AZIfvgInput(good,bars[17].server_close,103,104,102,103);
      AZBar bad=good; bad.high=1e20; bad.close=1e20; AZBar empty[];
      CAZStrategy bad_target; bool bad_restored=bad_target.Restore(saved,error);
      AZDecision ds[]; AZSetup ps[]; ArrayResize(ds,1); ArrayResize(ps,1);
      bool bad_ok=bad_target.Step(bad,empty,ds,ps,error); string bad_error=error.code;
      bool bad_rejected=bad_restored && !bad_ok && ArraySize(ds)==0 && ArraySize(ps)==0;
      AZState after; bad_target.Save(after,error); bool bad_rollback=AZStrategyStateText(after)==AZStrategyStateText(saved);
      Print("strategy_item4_isolated variant=",variant," ready=",ready," bad_restored=",bad_restored," bad_ok=",bad_ok,
         " bad_ds=",ArraySize(ds)," bad_ps=",ArraySize(ps)," bad_error=",bad_error," seed_index=",saved.strategy.index);
      AZAssert(bad_rejected,"round20_item4_isolated_bad_rejected_5"); AZAssert(bad_rollback,"round20_item4_isolated_bad_rollback_5");
      CAZStrategy target,clean;
      bool retry_target_restored=target.Restore(saved,error); bool retry_clean_restored=clean.Restore(saved,error);
      AZDecision rds[],cds[]; AZSetup rps[],cps[]; AZBar none[];
      bool retry_target=target.Step(good,none,rds,rps,error); string retry_target_error=error.code;
      bool retry_clean=clean.Step(good,none,cds,cps,error); string retry_clean_error=error.code;
      bool retry_step=retry_target_restored && retry_clean_restored && retry_target && retry_clean;
      bool retry_step_equal=(!retry_target || !retry_clean) ? true : AZStrategyStepText(rds,rps)==AZStrategyStepText(cds,cps);
      AZState a,b; target.Save(a,error); clean.Save(b,error);
      bool retry_state_equal=(!retry_target || !retry_clean) ? true : AZStrategyStateText(a)==AZStrategyStateText(b);
      Print("strategy_item4_isolated variant=",variant," retry_target_restored=",retry_target_restored," retry_clean_restored=",retry_clean_restored,
         " retry_target=",retry_target," retry_clean=",retry_clean," retry_target_error=",retry_target_error," retry_clean_error=",retry_clean_error,
         " retry_step_equal=",retry_step_equal," retry_state_equal=",retry_state_equal," seed_index=",saved.strategy.index);
      AZAssert(retry_step,"round20_item4_isolated_retry_step_5"); AZAssert(retry_step_equal,"round20_item4_isolated_retry_step_equal_5"); AZAssert(retry_state_equal,"round20_item4_isolated_retry_state_equal_5");
      isolated_all=isolated_all && bad_rejected && bad_rollback && retry_step && retry_step_equal && retry_state_equal;
      AZAppendJSON(out,"{\"variant\":5,\"ready\":"+AZH1Bool(ready)+",\"bad_target_restore\":"+AZH1Bool(bad_restored)+",\"bad_rejected\":"+AZH1Bool(bad_rejected)+
         ",\"bad_rollback\":"+AZH1Bool(bad_rollback)+",\"bad_error\":"+AZJsonString(bad_error)+",\"retry_target_restore\":"+AZH1Bool(retry_target_restored)+
         ",\"retry_clean_restore\":"+AZH1Bool(retry_clean_restored)+",\"retry_step\":"+AZH1Bool(retry_step)+",\"retry_step_equal\":"+AZH1Bool(retry_step_equal)+
         ",\"retry_state_equal\":"+AZH1Bool(retry_state_equal)+",\"retry_target_error\":"+AZJsonString(retry_target_error)+",\"retry_clean_error\":"+AZJsonString(retry_clean_error)+"}");
   }
   {
      int variant=6;
      AZState saved; AZBar bars[],h1[]; bool ready=AZStrategySeed(8,17,saved,bars,h1,error);
      AZBar good=bars[0]; AZIfvgInput(good,bars[17].server_close,103,104,102,103);
      AZBar bad=good; bad.server_open+=3600; bad.server_close+=3600; AZBar empty[];
      CAZStrategy bad_target; bool bad_restored=bad_target.Restore(saved,error);
      AZDecision ds[]; AZSetup ps[]; ArrayResize(ds,1); ArrayResize(ps,1);
      bool bad_ok=bad_target.Step(bad,empty,ds,ps,error); string bad_error=error.code;
      bool bad_rejected=bad_restored && !bad_ok && ArraySize(ds)==0 && ArraySize(ps)==0;
      AZState after; bad_target.Save(after,error); bool bad_rollback=AZStrategyStateText(after)==AZStrategyStateText(saved);
      Print("strategy_item4_isolated variant=",variant," ready=",ready," bad_restored=",bad_restored," bad_ok=",bad_ok,
         " bad_ds=",ArraySize(ds)," bad_ps=",ArraySize(ps)," bad_error=",bad_error," seed_index=",saved.strategy.index);
      AZAssert(bad_rejected,"round20_item4_isolated_bad_rejected_6"); AZAssert(bad_rollback,"round20_item4_isolated_bad_rollback_6");
      CAZStrategy target,clean;
      bool retry_target_restored=target.Restore(saved,error); bool retry_clean_restored=clean.Restore(saved,error);
      AZDecision rds[],cds[]; AZSetup rps[],cps[]; AZBar none[];
      bool retry_target=target.Step(good,none,rds,rps,error); string retry_target_error=error.code;
      bool retry_clean=clean.Step(good,none,cds,cps,error); string retry_clean_error=error.code;
      bool retry_step=retry_target_restored && retry_clean_restored && retry_target && retry_clean;
      bool retry_step_equal=(!retry_target || !retry_clean) ? true : AZStrategyStepText(rds,rps)==AZStrategyStepText(cds,cps);
      AZState a,b; target.Save(a,error); clean.Save(b,error);
      bool retry_state_equal=(!retry_target || !retry_clean) ? true : AZStrategyStateText(a)==AZStrategyStateText(b);
      Print("strategy_item4_isolated variant=",variant," retry_target_restored=",retry_target_restored," retry_clean_restored=",retry_clean_restored,
         " retry_target=",retry_target," retry_clean=",retry_clean," retry_target_error=",retry_target_error," retry_clean_error=",retry_clean_error,
         " retry_step_equal=",retry_step_equal," retry_state_equal=",retry_state_equal," seed_index=",saved.strategy.index);
      AZAssert(retry_step,"round20_item4_isolated_retry_step_6"); AZAssert(retry_step_equal,"round20_item4_isolated_retry_step_equal_6"); AZAssert(retry_state_equal,"round20_item4_isolated_retry_state_equal_6");
      isolated_all=isolated_all && bad_rejected && bad_rollback && retry_step && retry_step_equal && retry_state_equal;
      AZAppendJSON(out,"{\"variant\":6,\"ready\":"+AZH1Bool(ready)+",\"bad_target_restore\":"+AZH1Bool(bad_restored)+",\"bad_rejected\":"+AZH1Bool(bad_rejected)+
         ",\"bad_rollback\":"+AZH1Bool(bad_rollback)+",\"bad_error\":"+AZJsonString(bad_error)+",\"retry_target_restore\":"+AZH1Bool(retry_target_restored)+
         ",\"retry_clean_restore\":"+AZH1Bool(retry_clean_restored)+",\"retry_step\":"+AZH1Bool(retry_step)+",\"retry_step_equal\":"+AZH1Bool(retry_step_equal)+
         ",\"retry_state_equal\":"+AZH1Bool(retry_state_equal)+",\"retry_target_error\":"+AZJsonString(retry_target_error)+",\"retry_clean_error\":"+AZJsonString(retry_clean_error)+"}");
   }
   return out;
}
string AZStrategyGuards()
{
   string steps="",restores=""; bool all=true; AZError error;
   // ROUND20 Item 7: guards-section monotonic clock (GetTickCount64 is
   // real monotonic time). Prints carry variant + booleans + elapsed
   // ms only: no prices, setup ids, bindings or paths.
   long item7_guard_t0=(long)GetTickCount64();
   for(int variant=0;variant<7;variant++)
   {
      AZState saved; AZBar bars[],h1[],supplied[],bad_h1[]; bool ready=AZStrategySeed(8,variant>=5 ? 17 : -1,saved,bars,h1,error); string seed_error=error.code;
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
      // ROUND20 Item 4: decomposed evaluation of the same three requirements.
      // The original single-expression booleans hid which component failed:
      // loaded conflated target+clean Restore, rejected conflated loaded /
      // bad-step / output sizes, and continued short-circuited clean.Step
      // whenever target.Step failed. The booleans below are computed from
      // separately captured components with no short-circuit masking, but
      // their final values are IDENTICAL to the original formulas by AND
      // associativity: rejected is still loaded && !bad && ds==0 && ps==0,
      // unchanged is still state-text equality, and continued is still
      // good_target && good_clean && step_equal && state_equal. Evaluating
      // clean.Restore/clean.Step even when the target side fails cannot
      // turn a false continued/rejected into true, and it cannot change
      // unchanged (target.Save only). No requirement is weakened and no
      // production code is touched. Diagnostics are nonsecret only:
      // variant, seed/restore/step booleans, guard error codes, output
      // sizes and the seed index. No prices, setup ids, bindings or paths.
      CAZStrategy target,clean;
      bool target_restored=target.Restore(saved,error); bool clean_restored=clean.Restore(saved,error);
      bool loaded=ready && target_restored && clean_restored;
      AZDecision ds[],clean_ds[]; AZSetup ps[],clean_ps[]; ArrayResize(ds,1); ArrayResize(ps,1);
      bool bad_ok=target.Step(bad,bad_h1,ds,ps,error); string bad_error=error.code;
      bool rejected=loaded && !bad_ok && ArraySize(ds)==0 && ArraySize(ps)==0;
      AZState after; target.Save(after,error); bool unchanged=AZStrategyStateText(after)==AZStrategyStateText(saved);
      bool good_target=target.Step(good,supplied,ds,ps,error); string good_target_error=error.code;
      bool good_clean=clean.Step(good,supplied,clean_ds,clean_ps,error); string good_clean_error=error.code;
      bool step_equal=AZStrategyStepText(ds,ps)==AZStrategyStepText(clean_ds,clean_ps);
      AZState a,b; target.Save(a,error); clean.Save(b,error); bool state_equal=AZStrategyStateText(a)==AZStrategyStateText(b);
      bool continued=good_target && good_clean && step_equal && state_equal;
      Print("strategy_guard_diag variant=",variant," ready=",ready," seed_error=",seed_error," target_restore=",target_restored," clean_restore=",clean_restored,
         " bad_ok=",bad_ok," bad_ds=",ArraySize(ds)," bad_ps=",ArraySize(ps)," bad_error=",bad_error,
         " good_target=",good_target," good_clean=",good_clean," good_target_error=",good_target_error," good_clean_error=",good_clean_error," step_equal=",step_equal," state_equal=",state_equal,
         " seed_index=",saved.strategy.index);
      AZAssert(rejected,"strategy_bad_step_rejected_"+IntegerToString(variant)); AZAssert(unchanged,"strategy_bad_step_rollback_"+IntegerToString(variant)); AZAssert(continued,"strategy_bad_step_valid_retry_"+IntegerToString(variant));
      all=all && rejected && unchanged && continued; AZAppendJSON(steps,"{\"variant\":"+IntegerToString(variant)+",\"rejected\":"+AZH1Bool(rejected)+",\"unchanged\":"+AZH1Bool(unchanged)+",\"continued\":"+AZH1Bool(continued)+
         ",\"ready\":"+AZH1Bool(ready)+",\"target_restore\":"+AZH1Bool(target_restored)+",\"clean_restore\":"+AZH1Bool(clean_restored)+",\"bad_ok\":"+AZH1Bool(bad_ok)+
         ",\"bad_ds\":"+IntegerToString(ArraySize(ds))+ ",\"bad_ps\":"+IntegerToString(ArraySize(ps))+ ",\"bad_error\":"+AZJsonString(bad_error)+
         ",\"good_target\":"+AZH1Bool(good_target)+",\"good_clean\":"+AZH1Bool(good_clean)+",\"good_target_error\":"+AZJsonString(good_target_error)+",\"good_clean_error\":"+AZJsonString(good_clean_error)+",\"step_equal\":"+AZH1Bool(step_equal)+",\"state_equal\":"+AZH1Bool(state_equal)+
         ",\"seed_index\":"+IntegerToString(saved.strategy.index)+"}");
   }
   // ROUND20 Item 7: ROUND19 timed out after the bad-step guard loop
   // (journal 486 incl. the harness version assert = file assert 485,
   // strategy_bad_step_valid_retry_6); the next work is this
   // corrupt-restore loop. One print per variant bounds the stall to
   // a single variant (or shows the loop never reaching variant 0).
   Print("AZ03 item7 stage=strategy_corrupt_start elapsed_ms=",(long)GetTickCount64()-item7_guard_t0);
   for(int variant=0;variant<17;variant++)
   {
      AZState saved; AZBar bars[],h1[]; bool ready=AZStrategySeed(8,variant==14 ? 16 : 17,saved,bars,h1,error); string seed_error=error.code; AZState corrupt=saved;
      int n=ArraySize(corrupt.strategy.history);
      // ROUND23 Item 3: never index a possibly unseeded array. When the
      // seed fails, `saved` is still the caller's default state, so
      // map.rows, history, opening.ranges, pivots, ifvg.previous and
      // selected are all empty, and the variant-0 rows[0] write below
      // (fatal "array out of range" at old line 332 in both ROUND22
      // runs) stops the tester before the isolated assertions and the
      // lifecycle section. The corruption is therefore built ONLY
      // when the seed succeeded and every array the variant touches
      // is non-empty; otherwise corrupt==saved, the rejected assert
      // fails loudly instead of fataling, and the suite continues.
      // windows[3] is a fixed-size member (Types.mqh) and day/index/
      // ema20/last_close are scalars, so variants 3, 4, 6, 7 and 13
      // need no size check beyond the seed itself, and variant 14
      // only resizes. When seeded, every precondition below is true
      // (fixture 8 seeds 18 history bars, 1 map row, 14 opening
      // ranges, at least 1 pivot, 1 selected setup and a non-empty
      // ifvg previous list), so the built corruption is identical
      // to the pre-change corruption and no variant is weakened.
      // The assert formulas below are untouched.
      bool corrupt_built=ready;
      if(variant==0) corrupt_built=corrupt_built && ArraySize(corrupt.strategy.map.rows)>0;
      if(variant==1) corrupt_built=corrupt_built && n>0;
      if(variant==2) corrupt_built=corrupt_built && ArraySize(corrupt.strategy.opening.ranges)>0;
      if(variant==5) corrupt_built=corrupt_built && ArraySize(corrupt.strategy.pivots)>0;
      if(variant==8) corrupt_built=corrupt_built && ArraySize(corrupt.ifvg.previous)>0;
      if((variant>=9 && variant<=13) || variant==15 || variant==16) corrupt_built=corrupt_built && ArraySize(corrupt.strategy.selected)>0;
      if(corrupt_built)
      {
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
      }
      CAZStrategy target,clean; bool loaded=ready && target.Restore(saved,error) && clean.Restore(saved,error);
      bool rejected=loaded && !target.Restore(corrupt,error); AZState after; target.Save(after,error); bool unchanged=AZStrategyStateText(after)==AZStrategyStateText(saved);
      AZBar next,none[]; AZIfvgInput(next,bars[17].server_close,103,104,102,103); AZDecision ds[],clean_ds[]; AZSetup ps[],clean_ps[];
      if(variant==14) next=bars[17];
      bool continued=target.Step(next,none,ds,ps,error) && clean.Step(next,none,clean_ds,clean_ps,error) && AZStrategyStepText(ds,ps)==AZStrategyStepText(clean_ds,clean_ps);
      AZState a,b; target.Save(a,error); clean.Save(b,error); continued=continued && (variant==14 || ArraySize(a.strategy.selected)==0) && AZStrategyStateText(a)==AZStrategyStateText(b);
      AZAssert(rejected,"strategy_corrupt_restore_rejected_"+IntegerToString(variant)); AZAssert(unchanged,"strategy_corrupt_restore_rollback_"+IntegerToString(variant)); AZAssert(continued,"strategy_corrupt_restore_valid_continuation_"+IntegerToString(variant));
      Print("AZ03 item7 stage=strategy_corrupt_variant variant=",variant," ready=",(ready ? 1 : 0)," seed_error=",seed_error," built=",(corrupt_built ? 1 : 0)," rejected=",(rejected ? 1 : 0)," unchanged=",(unchanged ? 1 : 0)," continued=",(continued ? 1 : 0)," map_rows=",ArraySize(saved.strategy.map.rows)," history=",ArraySize(saved.strategy.history)," pivots=",ArraySize(saved.strategy.pivots)," selected=",ArraySize(saved.strategy.selected)," opening_ranges=",ArraySize(saved.strategy.opening.ranges)," ifvg_previous=",ArraySize(saved.ifvg.previous)," elapsed_ms=",(long)GetTickCount64()-item7_guard_t0);
      all=all && rejected && unchanged && continued; AZAppendJSON(restores,"{\"variant\":"+IntegerToString(variant)+",\"rejected\":"+AZH1Bool(rejected)+",\"unchanged\":"+AZH1Bool(unchanged)+",\"continued\":"+AZH1Bool(continued)+"}");
   }
   // ROUND20 Item 4 fix note: AZStrategyItem4Isolated takes all by reference
   // and ANDs the isolated outcomes into it, so strategy_guards.passed
   // conjoins the isolated results: an isolated-only failure fails passed
   // even if all original guards pass. Original failures still fail passed
   // independently, so nothing is masked. Logic unchanged.
   string isolated=AZStrategyItem4Isolated(all);
   return "\"strategy_guards\":{\"passed\":"+AZH1Bool(all)+",\"steps\":["+steps+"],\"restores\":["+restores+"],\"item4_isolated\":["+isolated+"]}";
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
   // ROUND20 Item 7: suite-start monotonic clock (see Guards note).
   long item7_t0=(long)GetTickCount64();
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
   AZAppendJSON(output,"\"strategy_restart\":{\"matches\":"+AZH1Bool(restarts)+"}");
   // ROUND20 Item 7: section boundaries. Statement split only; the
   // appended JSON order (restart, guards, lifecycle) is unchanged.
   // If fixtures_done prints but guards_done does not, the stall is
   // inside AZStrategyGuards (see its corrupt-variant prints); if
   // cases_complete prints but no summary follows, the stall is in
   // the harness summary write / tester shutdown, not in these cases.
   Print("AZ03 item7 stage=strategy_fixtures_done elapsed_ms=",(long)GetTickCount64()-item7_t0);
   string item7_guards_json=AZStrategyGuards();
   Print("AZ03 item7 stage=strategy_guards_done elapsed_ms=",(long)GetTickCount64()-item7_t0);
   AZAppendJSON(output,item7_guards_json);
   string item7_lifecycle_json=AZStrategyLifecycleCases();
   Print("AZ03 item7 stage=strategy_cases_complete elapsed_ms=",(long)GetTickCount64()-item7_t0);
   AZAppendJSON(output,item7_lifecycle_json); return output;
}
#endif
