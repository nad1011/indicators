#ifndef AZ03_IFVG_CASES_MQH
#define AZ03_IFVG_CASES_MQH
#include "Ifvg.mqh"
void AZIfvgInput(AZBar &bar,const long stamp,const double o,const double h,const double l,const double c)
{
   AZH1Input(bar,stamp,o,h,l,c); bar.id="M5:"+IntegerToString(stamp);
   bar.timeframe="M5"; bar.server_close=stamp+300; bar.utc_close.value=AZH1Stamp(stamp+300);
}
string AZLiquidityLevelJSON(const AZLiquidityLevel &l)
{
   string s="{\"id\":"+AZJsonString(l.id);
   if(l.valid_until>0) s+=",\"internal_gaps\":"+IntegerToString(l.internal_gaps)+",\"kind\":\"observed_previous_day_extreme\"";
   else s+=",\"index\":"+IntegerToString(l.index);
   s+=",\"known_at\":"+AZJsonString(AZH1Stamp(l.known_at));
   if(l.valid_until>0) s+=",\"observed_bars\":"+IntegerToString(l.observed_bars);
   else s+=",\"pivot_time\":"+AZJsonString(AZH1Stamp(l.pivot_time));
   s+=",\"price\":"+AZH1Num(l.price);
   if(l.valid_until>0) s+=",\"range_first_open\":"+AZJsonString(AZH1Stamp(l.range_first_open));
   s+=",\"side\":"+AZJsonString(l.side);
   if(l.valid_until>0) s+=",\"source\":"+AZJsonString("previous_trading_day_"+l.side)+",\"valid_until\":"+AZJsonString(AZH1Stamp(l.valid_until));
   return s+"}";
}
string AZSweepJSON(const AZSweep &s)
{
   return "{\"high\":"+AZH1Num(s.high)+",\"index\":"+IntegerToString(s.index)+",\"known_at\":"+
      AZJsonString(AZH1Stamp(s.known_at))+",\"level\":"+AZLiquidityLevelJSON(s.level)+",\"low\":"+AZH1Num(s.low)+"}";
}
string AZSweepViewJSON(const CAZLiquidity &liquidity,const AZBar &bar,const bool ob)
{
   AZSweep lo,hi; bool ambiguous; long index;
   liquidity.View(ob,"long",lo,ambiguous,index); liquidity.View(ob,"short",hi,ambiguous,index);
   string seen="{\"ambiguous\":"+AZH1Bool(ambiguous)+",\"known_at\":"+AZJsonString(bar.utc_close.value)+",\"sweeps\":{";
   if(lo.present) seen+="\"long\":"+AZSweepJSON(lo);
   if(hi.present) { if(lo.present) seen+=","; seen+="\"short\":"+AZSweepJSON(hi); }
   return seen+"}}";
}
string AZIfvgRegionJSON(const AZEvidence &e)
{
   return "{\"high\":"+AZH1Num(e.high.value)+",\"id\":"+AZJsonString(e.id)+",\"known_at\":"+
      AZJsonString(AZH1Stamp(AZH1Epoch(e.known_at)))+",\"low\":"+AZH1Num(e.low.value)+"}";
}
string AZIfvgSetupJSON(const AZSetup &p)
{
   string regions="{\"ifvg\":"+AZIfvgRegionJSON(p.ifvg.ifvg_region);
   if(p.ifvg.origin.id!="") regions+=",\"origin\":"+AZIfvgRegionJSON(p.ifvg.origin);
   regions+=",\"sweep\":"+AZIfvgRegionJSON(p.ifvg.sweep_region)+"}";
   return "{\"actual_rr\":2.25,\"config\":{},\"details\":{\"atr_inversion\":"+AZH1Num(p.atr)+
      ",\"h1_structure\":"+AZH1ContextJSON(p.ifvg.context)+",\"stop_regions\":"+regions+
      ",\"sweep\":"+AZSweepJSON(p.ifvg.sweep)+"},\"direction\":"+AZJsonString(p.direction)+
      ",\"eligible\":true,\"entry\":"+AZH1Num(p.entry)+",\"fvg_time\":"+AZJsonString(AZH1Stamp(p.ifvg.zone.known_at))+
      ",\"h1_status\":\"aligned\",\"inversion_time\":"+AZJsonString(AZH1Stamp(AZH1Epoch(p.inversion_time)))+
      ",\"level_sources\":[],\"mss_time\":null,\"quality\":\"valid\",\"score\":{},\"sessions\":[],\"setup_id\":"+AZJsonString(p.id)+
      ",\"smt_status\":\"not_applicable\",\"stop_loss\":"+AZH1Num(p.stop)+",\"sweep_time\":"+AZJsonString(AZH1Stamp(p.ifvg.sweep.known_at))+
      ",\"symbol\":"+AZJsonString(p.envelope.binding.symbol)+",\"take_profit\":"+AZH1Num(p.target)+
      ",\"tier\":null,\"total\":null,\"version\":"+AZJsonString(p.family)+",\"warnings\":[],\"zone_high\":"+
      AZH1Num(p.ifvg.zone.high)+",\"zone_low\":"+AZH1Num(p.ifvg.zone.low)+"}";
}
string AZIfvgDecisionJSON(const AZDecision &d)
{
   string reasons="["; for(int i=0;i<ArraySize(d.reasons);i++) { if(i>0) reasons+=","; reasons+=AZJsonString(d.reasons[i]); }
   return "{\"allowed\":"+AZH1Bool(d.allowed)+",\"decision_time\":"+AZJsonString(AZH1Stamp(d.known_at))+
      ",\"direction\":"+AZJsonString(d.direction)+",\"reasons\":"+reasons+"],\"stage\":"+AZJsonString(d.stage)+",\"zone_id\":"+AZJsonString(d.id)+"}";
}
string AZDailyDecisionJSON(const AZDecision &d)
{
   return "{\"allowed\":"+AZH1Bool(d.allowed)+",\"end\":"+AZJsonString(AZH1Stamp(d.end))+
      ",\"internal_gaps\":"+IntegerToString(d.internal_gaps)+",\"known_at\":"+AZJsonString(AZH1Stamp(d.known_at))+
      ",\"observed_bars\":"+IntegerToString(d.observed_bars)+",\"observed_extrema_only\":true,\"reason\":"+
      AZJsonString(d.reason)+",\"start\":"+AZJsonString(AZH1Stamp(d.start))+"}";
}
void AZAppendJSON(string &target,const string item) { if(target!="") target+=","; target+=item; }
#include "IfvgExpectedVectors.mqh"
// Each invocation creates a fresh instance. Restart deletes the original pair before Restore.
bool AZRunIfvg(const AZBar &bars[],const AZH1Context &context,const bool restart,
              string &setups,string &decisions,string &levels,string &daily,string &sweeps,string &ifvg)
{
   CAZIfvg *source=new CAZIfvg; CAZLiquidity *liquidity=new CAZLiquidity;
   AZClockMap map=AZFixtureClock(); AZError error; bool ok=source.Configure("NAS100",0.1,error) && liquidity.Configure("NAS100",0.1,error);
   setups=""; decisions=""; levels=""; daily=""; sweeps=""; ifvg="";
   for(int i=0;i<ArraySize(bars) && ok;i++)
   {
      if(restart && i==ArraySize(bars)/2)
      { AZState saved; ok=source.Save(saved,error) && liquidity.Save(saved,error);
        delete source; delete liquidity; source=new CAZIfvg; liquidity=new CAZLiquidity;
        ok=ok && source.Restore(saved,error) && liquidity.Restore(saved,error); }
      AZSetup parents[]; AZDecision ds[]; AZLiquidityLevel published[];
      ok=ok && liquidity.Step(bars[i],map,ds,error);
      for(int j=0;j<ArraySize(ds);j++) AZAppendJSON(daily,AZDailyDecisionJSON(ds[j]));
      liquidity.Published(published);
      for(int j=0;j<ArraySize(published);j++) AZAppendJSON(levels,AZLiquidityLevelJSON(published[j]));
      AZAppendJSON(sweeps,AZSweepViewJSON(liquidity,bars[i],true));
      AZAppendJSON(ifvg,AZSweepViewJSON(liquidity,bars[i],false));
      AZH1Context available; if(context.observed_at<=AZH1Epoch(bars[i].utc_close.value)) available=context;
      ok=ok && source.Step(bars[i],available,liquidity,parents,ds,error);
      for(int j=0;j<ArraySize(parents);j++) AZAppendJSON(setups,AZIfvgSetupJSON(parents[j]));
      for(int j=0;j<ArraySize(ds);j++) AZAppendJSON(decisions,AZIfvgDecisionJSON(ds[j]));
   }
   if(!ok) Print("IFVG source failure ",error.code," ",error.message);
   delete source; delete liquidity;
   setups="["+setups+"]"; decisions="["+decisions+"]"; levels="["+levels+"]"; daily="["+daily+"]"; sweeps="["+sweeps+"]"; ifvg="["+ifvg+"]"; return ok;
}
string AZIfvgCheckpointText(const AZState &s)
{
   string text=IntegerToString(s.ifvg.index)+"|"+IntegerToString(s.ifvg.segment)+"|"+IntegerToString(s.ifvg.context_floor)+AZH1ContextJSON(s.ifvg.context);
   for(int i=0;i<ArraySize(s.ifvg.previous);i++) text+=AZH1BarJSON(s.ifvg.previous[i]);
   for(int i=0;i<ArraySize(s.ifvg.ranges);i++) text+=AZH1Num(s.ifvg.ranges[i]);
   for(int i=0;i<ArraySize(s.ifvg.zones);i++) text+=s.ifvg.zones[i].id+AZH1Num(s.ifvg.zones[i].low)+AZH1Num(s.ifvg.zones[i].high);
   return text;
}
string AZIfvgGuardCases()
{
   AZError error; AZClockMap map=AZFixtureClock(); AZBar first,second;
   AZIfvgInput(first,(long)D'2026.01.06',100,101,99,100); AZIfvgInput(second,first.server_close,100,101,99,100);
   CAZLiquidity liquidity; CAZIfvg source; AZH1Context context; AZSetup parents[]; AZDecision ds[];
   AZAssert(!liquidity.Step(first,map,ds,error) && !source.Step(first,context,liquidity,parents,ds,error),"ifvg_unconfigured_sources_reject");
   AZAssert(!liquidity.Configure("NAS100",0,error) && !source.Configure("NAS100",-0.1,error),"ifvg_invalid_tick_reject");
   liquidity.Configure("NAS100",0.1,error); source.Configure("NAS100",0.1,error);
   AZState initial; liquidity.Save(initial,error); source.Save(initial,error);
   CAZLiquidity restored_liquidity; CAZIfvg restored_source;
   AZAssert(restored_liquidity.Restore(initial,error) && restored_source.Restore(initial,error),"ifvg_restore_before_first_input");
   AZAssert(!source.Step(first,context,liquidity,parents,ds,error),"ifvg_requires_matching_liquidity_step");
   AZClockMap missing=map; ArrayResize(missing.ny_rows,0);
   AZAssert(!liquidity.Step(first,missing,ds,error),"ifvg_missing_dated_ny_evidence_reject");
   AZBar bad=first; bad.utc_close.value=AZH1Stamp(first.server_close+1);
   AZAssert(!liquidity.Step(bad,map,ds,error),"ifvg_original_clock_mismatch_reject");
   bad=first; bad.open=0;
   AZAssert(!liquidity.Step(bad,map,ds,error) && !source.Step(bad,context,liquidity,parents,ds,error),"ifvg_nonpositive_input_reject");
   bool seeded=liquidity.Step(first,map,ds,error) && source.Step(first,context,liquidity,parents,ds,error);
   AZState saved,after; liquidity.Save(saved,error); source.Save(saved,error);
   AZAssert(seeded && !liquidity.Step(first,map,ds,error) && !source.Step(first,context,liquidity,parents,ds,error),"ifvg_overlap_reject");
   source.Save(after,error); AZAssert(AZIfvgCheckpointText(after)==AZIfvgCheckpointText(saved),"ifvg_failed_step_transactional");
   AZState corrupt=saved; corrupt.ifvg.ranges[0]=-1;
   AZAssert(!source.Restore(corrupt,error),"ifvg_negative_checkpoint_range_reject");
   corrupt=saved; ArrayResize(corrupt.ifvg.ranges,0);
   AZAssert(!source.Restore(corrupt,error),"ifvg_missing_checkpoint_atr_reject");
   corrupt=saved; corrupt.ifvg.context.direction="invalid";
   AZAssert(!source.Restore(corrupt,error),"ifvg_invalid_checkpoint_context_reject");
   corrupt=saved; corrupt.liquidity.ifvg_long.present=true; corrupt.liquidity.ifvg_long.index=1000;
   AZAssert(!liquidity.Restore(corrupt,error),"ifvg_future_checkpoint_sweep_reject");
   corrupt=saved; corrupt.liquidity.day_observed=1000;
   AZAssert(!liquidity.Restore(corrupt,error),"ifvg_impossible_checkpoint_day_count_reject");
   source.Save(after,error); AZAssert(AZIfvgCheckpointText(after)==AZIfvgCheckpointText(saved),"ifvg_failed_restore_transactional");
   liquidity.Restore(saved,error);
   bool next=liquidity.Step(second,map,ds,error);
   AZH1Context future; future.observed_at=second.server_close+1;
   AZAssert(next && !source.Step(second,future,liquidity,parents,ds,error),"ifvg_future_h1_reject");
   bad=second; bad.id="unrelated-original-bar";
   AZAssert(!source.Step(bad,context,liquidity,parents,ds,error),"ifvg_liquidity_original_identity_reject");
   AZAssert(source.Step(second,context,liquidity,parents,ds,error),"ifvg_continue_after_failed_input");
   return "\"ifvg_guards\":{\"exercised\":true}";
}

string AZLiquidityCheckpointText(const AZState &s)
{
   string text=AZH1Num(s.liquidity.day_low)+"|"+AZH1Num(s.liquidity.day_high)+"|"+
      IntegerToString(s.liquidity.day_start)+"|"+IntegerToString(s.liquidity.day_end)+"|"+
      IntegerToString(s.liquidity.day_last_close)+"|"+AZH1Bool(s.liquidity.day_published)+"|"+
      IntegerToString(s.liquidity.index)+"|"+IntegerToString(s.liquidity.day_observed);
   for(int i=0;i<ArraySize(s.liquidity.previous);i++) text+=AZH1BarJSON(s.liquidity.previous[i]);
   for(int i=0;i<ArraySize(s.liquidity.levels);i++) text+=AZLiquidityLevelJSON(s.liquidity.levels[i]);
   return text;
}
string AZIfvgFix1Cases()
{
   AZBar bars[]; AZH1Context context; string name,es,ed,el,dd,ob[],iv[]; AZError error;
   AZIfvgVector(0,name,bars,context,es,ed,el,dd,ob,iv);
   AZClockMap map=AZFixtureClock(); CAZIfvg seed; CAZLiquidity seed_liquidity;
   seed.Configure("NAS100",0.1,error); seed_liquidity.Configure("NAS100",0.1,error);
   AZDecision ds[]; AZSetup parents[]; bool ready=true;
   for(int i=0;i<ArraySize(bars)-1;i++)
      ready=ready && seed_liquidity.Step(bars[i],map,ds,error) && seed.Step(bars[i],context,seed_liquidity,parents,ds,error);
   AZState saved; seed.Save(saved,error); seed_liquidity.Save(saved,error);
   bool context_rejects=true,context_unchanged=true,context_steps=true,context_continues=true;
   string context_observations="";
   for(int variant=0;variant<5;variant++)
   {
      AZState corrupt=saved; AZH1Context bad=context;
      if(variant==0) bad.active.respect_known_at=bars[ArraySize(bars)-1].server_close+3600;
      if(variant==1) bad.active.formation_known_at=bad.active.respect_known_at+3600;
      if(variant==2) bad.active.present=false;
      if(variant==3) bad.active.respected=false;
      if(variant==4) bad.active.respect_known_at=0;
      corrupt.ifvg.context=bad;
      CAZIfvg target; CAZLiquidity liquidity; bool loaded=ready && target.Restore(saved,error) && liquidity.Restore(saved,error);
      bool rejected=loaded && !target.Restore(corrupt,error); AZState after; target.Save(after,error);
      bool unchanged=AZIfvgCheckpointText(after)==AZIfvgCheckpointText(saved);
      bool next=liquidity.Step(bars[ArraySize(bars)-1],map,ds,error);
      bool step_rejected=next && !target.Step(bars[ArraySize(bars)-1],bad,liquidity,parents,ds,error);
      bool continued=target.Step(bars[ArraySize(bars)-1],context,liquidity,parents,ds,error) &&
         ArraySize(parents)==1 && "["+AZIfvgSetupJSON(parents[0])+"]"==es;
      AZAssert(rejected,"ifvg_fix1_context_restore_reject_"+IntegerToString(variant));
      AZAssert(unchanged,"ifvg_fix1_context_restore_transactional_"+IntegerToString(variant));
      AZAssert(step_rejected,"ifvg_fix1_context_step_same_predicate_"+IntegerToString(variant));
      AZAssert(continued,"ifvg_fix1_context_valid_continuation_exact_parent_"+IntegerToString(variant));
      context_rejects=context_rejects && rejected; context_unchanged=context_unchanged && unchanged;
      context_steps=context_steps && step_rejected; context_continues=context_continues && continued;
      AZAppendJSON(context_observations,"{\"variant\":"+IntegerToString(variant)+",\"restore_rejected\":"+AZH1Bool(rejected)+
         ",\"unchanged\":"+AZH1Bool(unchanged)+",\"step_rejected\":"+AZH1Bool(step_rejected)+
         ",\"continued_exact_parent\":"+AZH1Bool(continued)+",\"actual_parent_count\":"+IntegerToString(ArraySize(parents))+"}");
   }
   for(int f=0;f<AZ_IFVG_FIXTURE_COUNT;f++)
   { AZIfvgVector(f,name,bars,context,es,ed,el,dd,ob,iv); if(name=="ny17_daily_extrema") break; }
   CAZLiquidity day; day.Configure("NAS100",0.1,error); ready=name=="ny17_daily_extrema";
   for(int i=0;i<ArraySize(bars)-1;i++) ready=ready && day.Step(bars[i],map,ds,error);
   day.Save(saved,error); string daily_observations=""; bool day_rejects=true,day_unchanged=true,day_continues=true;
   for(int variant=0;variant<8;variant++)
   {
      AZState corrupt=saved;
      if(variant==0) corrupt.liquidity.day_low=-1;
      if(variant==1) corrupt.liquidity.day_high=0;
      if(variant==2) corrupt.liquidity.day_low=corrupt.liquidity.day_high+1;
      if(variant==3) corrupt.liquidity.day_low=MathArcsin(2.0);
      if(variant==4) corrupt.liquidity.day_high=MathArcsin(2.0);
      if(variant==5) corrupt.liquidity.day_last_close-=300;
      if(variant==6) corrupt.liquidity.day_low=100;
      if(variant==7) corrupt.liquidity.day_start=corrupt.liquidity.day_last_close;
      CAZLiquidity target; bool loaded=ready && target.Restore(saved,error);
      bool rejected=loaded && !target.Restore(corrupt,error); AZState after; target.Save(after,error);
      bool unchanged=AZLiquidityCheckpointText(after)==AZLiquidityCheckpointText(saved);
      AZLiquidityLevel published[]; bool continued=target.Step(bars[ArraySize(bars)-1],map,ds,error);
      target.Published(published); string actual="";
      for(int i=0;i<ArraySize(published);i++) AZAppendJSON(actual,AZLiquidityLevelJSON(published[i]));
      continued=continued && "["+actual+"]"==el;
      AZAssert(rejected,"ifvg_fix1_daily_restore_reject_"+IntegerToString(variant));
      AZAssert(unchanged,"ifvg_fix1_daily_restore_transactional_"+IntegerToString(variant));
      AZAssert(continued,"ifvg_fix1_daily_valid_continuation_exact_levels_"+IntegerToString(variant));
      day_rejects=day_rejects && rejected; day_unchanged=day_unchanged && unchanged; day_continues=day_continues && continued;
      AZAppendJSON(daily_observations,"{\"variant\":"+IntegerToString(variant)+",\"restore_rejected\":"+AZH1Bool(rejected)+
         ",\"unchanged\":"+AZH1Bool(unchanged)+",\"continued_exact_levels\":"+AZH1Bool(continued)+
         ",\"published_levels\":["+actual+"]}");
   }
   // An observed M5 may cross NY17: reference grouping uses its open.
   AZBar crossing,following; AZIfvgInput(crossing,(long)D'2026.01.06 21:57',100,101,99,100);
   AZIfvgInput(following,crossing.server_close,100,101,99,100);
   CAZLiquidity boundary,restored_boundary; boundary.Configure("NAS100",0.1,error);
   AZState boundary_saved; bool boundary_seed=boundary.Step(crossing,map,ds,error) && boundary.Save(boundary_saved,error);
   bool boundary_restored=boundary_seed && restored_boundary.Restore(boundary_saved,error);
   bool boundary_continued=boundary_restored && restored_boundary.Step(following,map,ds,error);
   AZAssert(boundary_restored && boundary_continued,"ifvg_fix1_crossing_ny17_bar_valid_restore_continuation");
   return "\"ifvg_fix1_context_restore\":{\"rejected\":"+AZH1Bool(context_rejects)+",\"unchanged\":"+AZH1Bool(context_unchanged)+
      ",\"step_rejected\":"+AZH1Bool(context_steps)+",\"continued\":"+AZH1Bool(context_continues)+",\"observations\":["+context_observations+"]},"+
      "\"ifvg_fix1_daily_restore\":{\"rejected\":"+AZH1Bool(day_rejects)+",\"unchanged\":"+AZH1Bool(day_unchanged)+
      ",\"continued\":"+AZH1Bool(day_continues)+",\"observations\":["+daily_observations+"]},"+
      "\"ifvg_fix1_crossing_boundary\":{\"restored\":"+AZH1Bool(boundary_restored)+",\"continued\":"+AZH1Bool(boundary_continued)+
      ",\"open_time\":"+AZJsonString(crossing.utc_open.value)+",\"close_time\":"+AZJsonString(crossing.utc_close.value)+
      ",\"day_end\":"+AZJsonString(AZH1Stamp(boundary_saved.liquidity.day_end))+"}";
}

string AZIfvgCases()
{
   string output=""; bool restarts=true;
   for(int f=0;f<AZ_IFVG_FIXTURE_COUNT;f++)
   {
      AZBar bars[]; AZH1Context context; string name,es,ed,el,dd,ob[],iv[];
      AZIfvgVector(f,name,bars,context,es,ed,el,dd,ob,iv);
      string ss,ds,ls,dday,sw,iw,expected_ob="",expected_ifvg="";
      for(int i=0;i<ArraySize(ob);i++) { AZAppendJSON(expected_ob,ob[i]); AZAppendJSON(expected_ifvg,iv[i]); }
      bool ok=AZRunIfvg(bars,context,false,ss,ds,ls,dday,sw,iw);
      AZAssert(ok,name+"_checked_steps");
      if(ss!=es) Print(name," SETUPS actual=",ss," expected=",es);
      if(ds!=ed) Print(name," DECISIONS actual=",ds," expected=",ed);
      AZAssert(ss==es,name+"_all_parent_fields"); AZAssert(ds==ed,name+"_all_decisions");
      AZAssert(ls==el && dday==dd,name+"_daily_levels_decisions");
      AZAssert(sw=="["+expected_ob+"]",name+"_ob_sweep_view");
      AZAssert(iw=="["+expected_ifvg+"]",name+"_ifvg_sweep_view");
      string rs,rd,rl,rr,rw,ri; bool match=AZRunIfvg(bars,context,true,rs,rd,rl,rr,rw,ri) && rs==ss && rd==ds && rl==ls && rr==dday && rw==sw && ri==iw;
      AZAssert(match,name+"_midpoint_fresh_restart"); restarts=restarts && match;
      AZAppendJSON(output,AZJsonString(name)+":{\"setups\":"+ss+",\"decisions\":"+ds+",\"published_levels\":"+ls+
         ",\"daily_decisions\":"+dday+",\"ob_sweeps\":"+sw+",\"ifvg_sweeps\":"+iw+"}");
   }
   AZAppendJSON(output,"\"ifvg_restart\":{\"matches\":"+AZH1Bool(restarts)+"}");
   AZAppendJSON(output,AZIfvgGuardCases());
   AZAppendJSON(output,AZIfvgFix1Cases());
   return output;
}
#endif
