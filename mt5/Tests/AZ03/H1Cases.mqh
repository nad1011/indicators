#ifndef AZ03_H1_CASES_MQH
#define AZ03_H1_CASES_MQH
#include "H1Context.mqh"
#include "Wire.mqh"
string AZH1Stamp(const long stamp)
{
   string text; AZError error; AZUTCText(stamp,text,error);
   return StringSubstr(text,0,19)+"+00:00";
}
string AZH1Num(const double value)
{ string text; AZError error; AZPythonFloat(value,text,error); return text; }
string AZH1Bool(const bool value) { return value ? "true" : "false"; }
string AZH1Nullable(const string value) { return value=="" ? "null" : AZJsonString(value); }
void AZH1Input(AZBar &bar,const long stamp,const double o,const double h,
                const double l,const double c)
{
   bar.id="H1:"+IntegerToString(stamp); bar.timeframe="H1";
   bar.envelope.binding.symbol="NAS100"; bar.envelope.time_basis="utc";
   bar.server_open=stamp; bar.server_close=stamp+3600;
   bar.utc_open.present=true; bar.utc_open.value=AZH1Stamp(stamp);
   bar.utc_close.present=true; bar.utc_close.value=AZH1Stamp(stamp+3600);
   bar.open=o; bar.high=h; bar.low=l; bar.close=c;
}
string AZH1BarJSON(const AZBar &b)
{
   return "{\"close\":"+AZH1Num(b.close)+",\"close_time\":"+AZJsonString(b.utc_close.value)+
      ",\"high\":"+AZH1Num(b.high)+",\"low\":"+AZH1Num(b.low)+",\"open\":"+AZH1Num(b.open)+
      ",\"open_time\":"+AZJsonString(b.utc_open.value)+"}";
}
string AZH1ZoneJSON(const AZH1Zone &z)
{
   if(!z.present) return "null";
   string s="{\"direction\":"+AZJsonString(z.direction)+",\"far_edge\":"+AZH1Num(z.far_edge)+
      ",\"formation_bars\":[";
   for(int i=0;i<3;i++) { if(i>0) s+=","; s+=AZH1BarJSON(z.formation_bars[i]); }
   s+="],\"formation_known_at\":"+AZJsonString(AZH1Stamp(z.formation_known_at))+
      ",\"high\":"+AZH1Num(z.high)+",\"id\":"+AZJsonString(z.id)+",\"low\":"+AZH1Num(z.low)+
      ",\"middle_prior_atr_exact\":"+(z.middle_prior_atr_exact=="" ? "null" :
      AZJsonString(z.middle_prior_atr_exact))+",\"near_edge\":"+AZH1Num(z.near_edge);
   if(z.respected) s+=",\"respect_bar\":"+AZH1BarJSON(z.respect_bar);
   return s+",\"respect_known_at\":"+(z.respected ? AZJsonString(AZH1Stamp(z.respect_known_at)) :
      "null")+",\"rule\":{\"activation\":\"respected\"}}";
}
string AZH1ClosureJSON(const AZH1Closure &c)
{
   if(!c.present) return "null";
   return "{\"end\":"+AZJsonString(AZH1Stamp(c.end))+",\"known_at\":"+
      AZJsonString(AZH1Stamp(c.known_at))+",\"recognized\":"+AZH1Bool(c.recognized)+
      ",\"start\":"+AZJsonString(AZH1Stamp(c.start))+"}";
}
string AZH1ContextJSON(const AZH1Context &c)
{
   string s="{\"continuity_policy\":\"retain_respected_until_confirmed_replacement\","+
      "\"direction\":"+AZH1Nullable(c.direction)+",\"h1_closure\":"+AZH1ClosureJSON(c.closure);
   if(c.active.present || c.pending.present)
      s+=",\"h1_fvg\":"+AZH1ZoneJSON(c.active.present ? c.active : c.pending);
   if(c.pending.present) s+=",\"h1_pending_fvg\":"+AZH1ZoneJSON(c.pending);
   return s+",\"observed_at\":"+AZJsonString(AZH1Stamp(c.observed_at))+
      ",\"protected_level\":"+(c.active.present ? AZH1Num(c.active.far_edge) : "null")+
      ",\"structure_known_at\":"+(c.active.present ? AZJsonString(AZH1Stamp(c.active.respect_known_at)) :
      "null")+"}";
}
string AZH1TrendJSON(const AZH1Context &c,const bool diagnostic=false)
{
   string s="{\"context_kind\":\"observed_h1_ema_trend\",\"dual_direction\":"+
      AZH1Nullable(c.dual_direction);
   if(diagnostic) s+=",\"ema20\":"+AZH1Num(c.ema20)+",\"ema50\":"+AZH1Num(c.ema50);
   return s+",\"observed_at\":"+AZJsonString(AZH1Stamp(c.observed_at))+
      ",\"observed_hours\":"+IntegerToString(c.observed_hours)+",\"slope_direction\":"+
      AZH1Nullable(c.slope_direction)+",\"structure_known_at\":"+
      AZJsonString(AZH1Stamp(c.observed_at))+"}";
}
string AZH1DecisionJSON(const AZDecision &d)
{
   string e="{";
   if(d.stage=="closure") e+="\"closure\":"+AZH1ClosureJSON(d.h1.closure);
   if(d.stage=="formation") e+="\"formation\":"+AZH1ZoneJSON(d.h1.formation);
   if(d.stage=="invalidation")
   {
      e+="\"active\":"+AZH1ZoneJSON(d.h1.active);
      if(d.reason!="opposite_qualified_fvg") e+=",\"pending\":"+AZH1ZoneJSON(d.h1.pending);
   }
   if(d.stage=="pending_invalidation" || d.stage=="pending_superseded")
      e+="\"pending\":"+AZH1ZoneJSON(d.h1.pending);
   if(d.stage=="continuity") e+="\"active\":"+AZH1ZoneJSON(d.h1.active)+
      ",\"newest\":"+AZH1ZoneJSON(d.h1.newest);
   if(d.stage=="first_touch") e+="\"pending\":"+AZH1ZoneJSON(d.h1.pending)+
      ",\"previous_active\":"+AZH1ZoneJSON(d.h1.previous_active)+
      ",\"touch_close\":"+AZH1Num(d.h1.touch.close)+",\"touch_high\":"+AZH1Num(d.h1.touch.high)+
      ",\"touch_low\":"+AZH1Num(d.h1.touch.low)+",\"touch_open\":"+AZH1Num(d.h1.touch.open);
   return "{\"allowed\":"+AZH1Bool(d.allowed)+",\"evidence\":"+e+"},\"known_at\":"+
      AZJsonString(d.envelope.utc.value)+",\"reason\":"+AZJsonString(d.reason)+
      ",\"stage\":"+AZJsonString(d.stage)+"}";
}
string AZH1DecisionsJSON(const AZDecision &ds[])
{
   string s="[";
   for(int i=0;i<ArraySize(ds);i++) { if(i>0) s+=","; s+=AZH1DecisionJSON(ds[i]); }
   return s+"]";
}
string AZH1Snapshot(const AZState &state)
{
   AZH1Checkpoint s=state.h1;
   string v=AZH1ContextJSON(s.context)+AZH1TrendJSON(s.context,true)+s.symbol+
      AZH1Bool(s.configured)+AZH1Num(s.tick_size)+IntegerToString(s.decimal_places)+IntegerToString(s.segment_hours)+
      IntegerToString(s.prior_atr_places)+IntegerToString(s.atr_observed_hours)+
      IntegerToString(s.prior_atr_sum)+AZH1Bool(s.prior_atr_ready);
   for(int i=0;i<ArraySize(s.ranges);i++) v+="|"+IntegerToString(s.ranges[i])+":"+IntegerToString(s.range_places[i]);
   v+="|"+IntegerToString(s.context.active.middle_atr_sum)+":"+IntegerToString(s.context.active.middle_atr_scale)+":"+
      IntegerToString(s.context.active.middle_atr_places)+"|"+IntegerToString(s.context.pending.middle_atr_sum)+":"+
      IntegerToString(s.context.pending.middle_atr_scale)+":"+IntegerToString(s.context.pending.middle_atr_places);
   for(int i=0;i<ArraySize(s.previous);i++) v+="|"+AZH1BarJSON(s.previous[i]);
   for(int i=0;i<ArraySize(s.closures);i++) v+="|"+s.closures[i].signature+":"+
      IntegerToString(s.closures[i].count);
   return v;
}
#include "H1ExpectedVectors.mqh"

string AZH1CanonicalTestText(string text)
{ StringReplace(text,"Z\"","+00:00\""); return text; }
string AZH1MixedUTCCases()
{
   AZBar bars[]; string expected[],expected_ds[],expected_trend[],name;
   double fast[],slow[];
   for(int f=0;f<AZ_H1_FIXTURE_COUNT;f++)
   { AZH1Vector(f,name,bars,expected,expected_ds,expected_trend,fast,slow);
      if(name=="continuity_long") break; }
   AZError error; CAZH1 engine; engine.Configure("NAS100",0.1,error);
   AZDecision ds[]; bool seeded=name=="continuity_long" && ArraySize(bars)>17;
   for(int i=0;i<=16 && seeded;i++) seeded=engine.Step(bars[i],ds,error);
   AZState saved; engine.Save(saved,error);
   seeded=seeded && saved.h1.context.pending.present;
   bool matches[2]; matches[0]=false; matches[1]=false;
   for(int variant=0;variant<2;variant++)
   {
      AZState mixed=saved;
      if(variant==0) StringReplace(mixed.h1.previous[1].utc_close.value,"+00:00","Z");
      else StringReplace(mixed.h1.context.pending.formation_bars[0].utc_close.value,"+00:00","Z");
      CAZH1 restored; bool ok=seeded && restored.Restore(mixed,error);
      // Compare every subsequent frozen decision/context, canonicalizing only
      // test output clocks. Original evidence spellings and IDs remain intact.
      for(int i=17;i<ArraySize(bars) && ok;i++)
      {
         AZH1Context c; ok=restored.Step(bars[i],ds,error) && restored.Context(c);
         ok=ok && AZH1CanonicalTestText(AZH1ContextJSON(c))==expected[i] &&
            AZH1CanonicalTestText(AZH1DecisionsJSON(ds))==expected_ds[i];
      }
      matches[variant]=ok;
   }
   AZAssert(matches[0],"h1_restore_mixed_utc_pending_contiguous_no_false_closure");
   AZAssert(matches[1],"h1_restore_mixed_utc_formation_edges_compare_instants");
   return "\"h1_mixed_utc_restore\":{\"contiguous_restart_matches\":"+AZH1Bool(matches[0])+
      ",\"formation_restart_matches\":"+AZH1Bool(matches[1])+"}";
}

string AZH1GuardCases()
{
   AZError error; AZBar first,second; AZH1Input(first,(long)D'2026.01.05',100,101,99,100);
   AZH1Input(second,first.server_close,100,101,99,100);
   CAZH1 engine,control; engine.Configure("NAS100",0.1,error); control.Configure("NAS100",0.1,error);
   AZDecision ds[]; AZH1Context context; AZState saved,observed;
   engine.Save(saved,error); CAZH1 empty;
   AZAssert(empty.Restore(saved,error),"h1_restore_before_first_observation");
   bool seeded=engine.Step(first,ds,error) && control.Step(first,ds,error); engine.Save(saved,error);
   bool future=engine.ContextAt(first.server_close-1,context,error);
   AZAssert(seeded && !future && error.code=="h1_unavailable","h1_context_never_future");
   bool at=engine.ContextAt(first.server_close,context,error);
   AZAssert(at && context.observed_at==first.server_close && error.code=="","h1_context_at_exact_closed_clock");
   AZAssert(engine.ContextAt(first.server_close+300,context,error) &&
      context.observed_at==first.server_close,"h1_context_at_later_m5_boundary");
   AZState corrupt=saved; corrupt.h1.prior_atr_ready=true;
   bool rejected=!engine.Restore(corrupt,error); engine.Save(observed,error);
   AZAssert(rejected && AZH1Snapshot(saved)==AZH1Snapshot(observed),"h1_reject_impossible_prior_atr_without_mutation");
   corrupt=saved; corrupt.h1.context.observed_hours=-1;
   rejected=!engine.Restore(corrupt,error); engine.Save(observed,error);
   AZAssert(rejected && AZH1Snapshot(saved)==AZH1Snapshot(observed),"h1_reject_corrupt_count_without_mutation");
   corrupt=saved; corrupt.h1.symbol="OTHER";
   AZAssert(!engine.Restore(corrupt,error),"h1_restore_binding_rejects_symbol_change");
   AZBar invalid=second; invalid.open=0;
   rejected=!engine.Step(invalid,ds,error); engine.Save(observed,error);
   AZAssert(rejected && ArraySize(ds)==0 && AZH1Snapshot(saved)==AZH1Snapshot(observed),"h1_reject_invalid_ohlc_without_mutation");
   invalid=second; invalid.utc_close.present=false;
   AZAssert(!engine.Step(invalid,ds,error) && ArraySize(ds)==0,"h1_reject_unmapped_observation");
   AZAssert(!engine.Step(first,ds,error) && ArraySize(ds)==0,"h1_reject_overlap_duplicate");
   AZH1Input(invalid,second.server_open,1e18,1e18,1e18,1e18);
   rejected=!engine.Step(invalid,ds,error); string arithmetic_error=error.code; engine.Save(observed,error);
   AZAssert(rejected && arithmetic_error=="h1_decimal_range" && ArraySize(ds)==0 &&
      AZH1Snapshot(saved)==AZH1Snapshot(observed),"h1_checked_arithmetic_failure_rolls_back");
   bool resumed=engine.Step(second,ds,error) && control.Step(second,ds,error);
   AZState expected; engine.Save(observed,error); control.Save(expected,error);
   AZAssert(resumed && AZH1Snapshot(observed)==AZH1Snapshot(expected),"h1_continue_after_failed_input_matches_clean_run");
   CAZH1 seconds; seconds.Configure("NAS100",0.1,error); invalid=first;
   invalid.utc_open.value="2026-01-05T00:00:00.000001+00:00";
   invalid.utc_close.value="2026-01-05T01:00:00.000001+00:00";
   rejected=!seconds.Step(invalid,ds,error);
   AZAssert(rejected && error.code=="h1_input" && ArraySize(ds)==0,
      "h1_reject_subsecond_clock_instead_of_truncating");
   CAZObservedCalendar calendar; AZClosureCount counts[]; bool recognized;
   long close=(long)D'2026.01.05 18:00',open=(long)D'2026.01.06';
   bool causal=!calendar.Known(counts,close,open);
   calendar.Observe(counts,close,open,recognized,error); causal=causal && !recognized;
   calendar.Observe(counts,close+86400,open+86400,recognized,error); causal=causal && !recognized;
   causal=causal && !calendar.Known(counts,close+172800,open+172800);
   calendar.Observe(counts,close+172800,open+172800,recognized,error);
   AZAssert(causal && recognized && calendar.Known(counts,close,open),"h1_calendar_causal_third_recognition");
   AZAssert(calendar.Signature((long)D'2026.01.09 22:00',(long)D'2026.01.12 04:00')==
      "4:22:00:04:00:194400","h1_weekly_signature_uses_start_weekday_duration");
   return "\"h1_error_rollback\":{\"arithmetic_error\":"+AZJsonString(arithmetic_error)+
      ",\"continued_after_error\":"+AZH1Bool(resumed)+"}";
}

string AZH1Cases()
{
   string output="",continuous="[]",restarted="[]";
   for(int f=0;f<AZ_H1_FIXTURE_COUNT;f++)
   {
      AZBar bars[]; string expected[],expected_ds[],expected_trend[],name;
      double fast[],slow[]; AZH1Vector(f,name,bars,expected,expected_ds,expected_trend,fast,slow);
      AZError error; CAZH1 engine; CAZH1 *resumed=new CAZH1; engine.Configure("NAS100",0.1,error);
      resumed.Configure("NAS100",0.1,error);
      bool contexts=true,decisions=true,trends=true,restart=true;
      string events="[",resume_events="[",ds_all="[",trend_all="[",recognized="[";
      int eligible=0,n=ArraySize(bars),closure_count=0;
      for(int i=0;i<n;i++)
      {
         if(i==n/2) { AZState midpoint; bool saved=resumed.Save(midpoint,error);
            delete resumed; resumed=new CAZH1;
            restart=restart && saved && resumed.Restore(midpoint,error); }
         AZDecision ds[],rd[]; AZH1Context c,r;
         bool ok=engine.Step(bars[i],ds,error);
         if(!ok) Print("H1 STEP failed ",name," index=",i," code=",error.code," message=",error.message);
         bool rok=resumed.Step(bars[i],rd,error);
         engine.Context(c); resumed.Context(r);
         string actual=AZH1ContextJSON(c),decision=AZH1DecisionsJSON(ds),trend=AZH1TrendJSON(c);
         if(!ok || actual!=expected[i]) { contexts=false;
            if(ok) Print("H1 CONTEXT mismatch ",name," index=",i," actual=",actual," expected=",expected[i]); }
         if(!ok || decision!=expected_ds[i]) { decisions=false;
            if(ok) Print("H1 DECISION mismatch ",name," index=",i," actual=",decision," expected=",expected_ds[i]); }
         trends=trends && ok && trend==expected_trend[i] &&
            MathAbs(c.ema20-fast[i])<=1e-12 && MathAbs(c.ema50-slow[i])<=1e-12;
         AZState a,b; engine.Save(a,error); resumed.Save(b,error);
         restart=restart && rok && actual==AZH1ContextJSON(r) && decision==AZH1DecisionsJSON(rd) &&
            AZH1Snapshot(a)==AZH1Snapshot(b);
         if(i>0) { events+=","; resume_events+=","; ds_all+=","; trend_all+=","; }
         events+=actual; resume_events+=AZH1ContextJSON(r); ds_all+=decision;
         trend_all+=AZH1TrendJSON(c,true);
         if(eligible==0 && c.dual_direction!="") eligible=(int)c.observed_hours;
         if(c.closure.present) { if(closure_count++>0) recognized+=","; recognized+=AZH1Bool(c.closure.recognized); }
      }
      events+="]"; resume_events+="]"; ds_all+="]"; trend_all+="]"; recognized+="]";
      AZAssert(contexts,name+"_full_context_timeline"); AZAssert(decisions,name+"_full_decision_evidence");
      AZAssert(trends,name+"_trend_clocks_directions_ema"); AZAssert(restart,name+"_midpoint_restart_snapshot");
      if(output!="") output+=",";
      output+=AZJsonString(name)+":{\"events\":"+events+",\"decisions\":"+ds_all+
         ",\"trend\":"+trend_all+",\"recognized\":"+recognized+
         ",\"eligible_at_observed_hours\":"+IntegerToString(eligible)+"}";
      if(name=="recurring_closure") { continuous=events; restarted=resume_events; }
      delete resumed;
   }
   return output+","+AZH1GuardCases()+","+AZH1MixedUTCCases()+",\"h1_continuous\":{\"events\":"+continuous+"},\"h1_restart\":{\"events\":"+restarted+"}";
}
#endif
