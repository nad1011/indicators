#ifndef AZ03_ORDER_BLOCK_CASES_MQH
#define AZ03_ORDER_BLOCK_CASES_MQH
#include "S04Regions.mqh"
#include "OrderBlockExpectedVectors.mqh"
string AZOBTime(const long stamp) { return stamp>0 ? AZJsonString(AZH1Stamp(stamp)) : "null"; }
string AZOBRegionJSON(const AZSourceRegion &r,const bool named=false)
{
   string s="{";
   if(r.candle_time>0) s+="\"candle_time\":"+AZOBTime(r.candle_time)+",";
   if(r.first_open>0) s+="\"first_open\":"+AZOBTime(r.first_open)+",";
   s+="\"high\":"+AZH1Num(r.high)+",\"id\":"+AZJsonString(r.id)+",\"known_at\":"+AZOBTime(r.known_at)+",\"low\":"+AZH1Num(r.low);
   if(named) s+=",\"name\":"+AZJsonString(r.name); return s+"}";
}
string AZOBRawSweepJSON(const AZSweep &s)
{
   if(!s.present) return "null";
   return "{\"direction\":"+AZJsonString(s.level.side=="low" ? "long" : "short")+",\"high\":"+AZH1Num(s.high)+
      ",\"index\":"+IntegerToString(s.index)+",\"known_at\":"+AZOBTime(s.known_at)+",\"level\":{\"known_at\":"+AZOBTime(s.level.known_at)+
      ",\"price\":"+AZH1Num(s.level.price)+",\"range_first_open\":"+AZOBTime(s.level.range_first_open)+",\"side\":"+AZJsonString(s.level.side)+
      "},\"low\":"+AZH1Num(s.low)+",\"source\":\"range6_sweep\"}";
}
string AZOBEvidenceJSON(const AZOBEvidence &z,const bool external=false)
{
   if(!z.present) return "null";
   string s="{\"block\":"+AZOBRegionJSON(z.block)+",\"break_level\":{\"known_at\":"+AZOBTime(z.break_known_at)+",\"price\":"+
      AZH1Num(z.break_price)+",\"range_first_open\":"+AZOBTime(z.range_first_open)+"}";
   if(z.confirmation>0) s+=",\"confirmation_known_at\":"+AZOBTime(z.confirmation);
   s+=",\"direction\":"+AZJsonString(z.direction)+",\"displacement_atr\":"+AZH1Num(z.atr)+",\"displacement_atr_exact\":"+AZJsonString(z.atr_exact)+
      ",\"displacement_body\":"+AZH1Num(z.body)+",\"displacement_close\":"+AZH1Num(z.displacement_close)+",\"entry_level\":"+AZH1Num(z.entry_level)+
      ",\"entry_level_exact\":"+AZJsonString(AZH1Num(z.entry_level))+",\"formation_known_at\":"+AZOBTime(z.formation)+",\"id\":"+AZJsonString(z.id)+
      ",\"origin\":"+AZOBRegionJSON(z.origin)+",\"rule\":{\"entry\":\"near\"}";
   if(z.confirmation>0) s+=",\"sweep\":"+(external ? AZSweepJSON(z.sweep) : AZOBRawSweepJSON(z.raw_sweep));
   return s+",\"touch_known_at\":"+AZOBTime(z.touch)+"}";
}
string AZOBContextJSON(const AZH1Context &c)
{
   return "{\"direction\":"+AZJsonString(c.direction)+",\"observed_at\":"+AZOBTime(c.observed_at)+",\"protected_level\":"+AZH1Num(c.active.far_edge)+
      ",\"structure_known_at\":"+AZOBTime(c.active.respect_known_at)+"}";
}
string AZOBSetupJSON(const AZSetup &p)
{
   bool ob=p.ob.present,wrapped=p.source=="order_block"; AZS04Evidence e=p.s04;
   string regions="{";
   if(ob) regions+="\"block\":"+AZOBRegionJSON(p.ob.block)+",\"origin\":"+AZOBRegionJSON(p.ob.origin);
   else { regions+="\"ifvg\":"+AZIfvgRegionJSON(p.ifvg.ifvg_region); if(p.ifvg.origin.id!="") regions+=",\"origin\":"+AZIfvgRegionJSON(p.ifvg.origin); }
   if(e.regional_present) regions+=",\"regional\":"+AZOBRegionJSON(e.regional);
   if(wrapped)
   { AZSourceRegion r; r.low=p.ob.sweep.low; r.high=p.ob.sweep.high; r.known_at=p.ob.sweep.known_at; AZError error;
     AZSourceId("ob-sweep-region",r.known_at,p.direction,r.id,error); regions+=",\"sweep\":"+AZOBRegionJSON(r); }
   else if(!ob) regions+=",\"sweep\":"+AZIfvgRegionJSON(p.ifvg.sweep_region);
   regions+="}";
   string regional="null";
   if(e.regional_present)
   {
      string cs=""; for(int i=0;i<ArraySize(e.components);i++) AZAppendJSON(cs,AZOBRegionJSON(e.components[i],true));
      regional="{\"buffer_atr\":"+AZH1Num(e.buffer_atr)+",\"components\":["+cs+"],\"lookback\":6,\"mode\":\"union\",\"original_atr\":"+AZH1Num(p.atr);
      if(e.original_regional_id!="") regional+=",\"original_regional_setup_id\":"+AZJsonString(e.original_regional_id);
      regional+=",\"tick_size\":"+AZH1Num(e.tick_size)+"}";
   }
   string structure="null",campaign="null",campaign_ev="null",policy="null";
   if(e.annotated)
   {
      structure="{\"broken\":{\"formed_at\":"+AZOBTime(e.broken_at)+",\"price\":"+AZH1Num(e.broken)+"},\"id\":"+AZJsonString(e.structure_id)+
         ",\"kind\":"+AZJsonString(e.structure_kind)+",\"known_at\":"+AZOBTime(e.structure_known_at)+",\"protected\":{\"formed_at\":"+
         AZOBTime(e.protected_at)+",\"price\":"+AZH1Num(e.protected_price)+"}}";
      campaign=AZOBRegionJSON(e.campaign); campaign_ev="{\"id\":"+AZJsonString(e.evidence_id)+",\"known_at\":"+AZOBTime(e.campaign_known_at)+"}";
      policy=AZJsonString(e.campaign_policy);
   }
   string sweep=ob ? (wrapped ? AZSweepJSON(p.ob.sweep) : AZOBRawSweepJSON(p.ob.raw_sweep)) : AZSweepJSON(p.ifvg.sweep);
   return "{\"atr\":"+AZH1Num(p.atr)+",\"buffer\":"+(e.regional_present ? AZH1Num(e.buffer_atr) : "null")+
      ",\"campaign_evidence\":"+campaign_ev+",\"campaign_policy\":"+policy+",\"campaign_region\":"+campaign+
      ",\"direction\":"+AZJsonString(p.direction)+",\"entry\":"+AZH1Num(p.entry)+",\"fvg_time\":"+(p.fvg_time.present ? AZJsonString(p.fvg_time.value) : "null")+
      ",\"h1\":"+AZOBContextJSON(p.ifvg.context)+",\"id\":"+AZJsonString(p.id)+",\"inversion_time\":"+AZJsonString(p.inversion_time)+
      ",\"mss_time\":"+(ob ? AZOBTime(p.ob.formation) : "null")+",\"ob\":"+AZOBEvidenceJSON(p.ob,wrapped)+
      ",\"parent\":"+(e.regional_present ? AZJsonString(e.parent_id) : "null")+",\"priority\":"+(p.priority!="" ? AZJsonString(p.priority) : "null")+
      ",\"regional\":"+regional+",\"regions\":"+regions+",\"source\":"+AZJsonString(p.source)+",\"stop\":"+AZH1Num(p.stop)+
      ",\"structure\":"+structure+",\"sweep\":"+sweep+",\"target\":"+AZH1Num(p.target)+",\"zone_high\":"+AZH1Num(ob ? p.ob.block.high : p.ifvg.zone.high)+
      ",\"zone_low\":"+AZH1Num(ob ? p.ob.block.low : p.ifvg.zone.low)+"}";
}
string AZOBDecisionJSON(const AZDecision &d)
{
   if(d.stage=="source") return "{\"allowed\":"+AZH1Bool(d.allowed)+",\"decision_time\":"+AZOBTime(d.known_at)+",\"reason\":"+AZJsonString(d.reason)+",\"setup_id\":"+AZJsonString(d.setup_id)+"}";
   string s="{\"allowed\":"+AZH1Bool(d.allowed);
   if(d.stage=="sweep" && d.allowed) s+=",\"evidence\":"+AZOBRawSweepJSON(d.raw_sweep);
   else if((d.stage=="formation" && d.allowed) || d.stage=="entry") s+=",\"evidence\":"+AZOBEvidenceJSON(d.ob);
   s+=",\"known_at\":"+AZOBTime(d.known_at)+",\"reason\":"+AZJsonString(d.reason);
   if(d.stage=="entry") s+=",\"setup_id\":"+AZJsonString(d.setup_id);
   s+=",\"stage\":"+AZJsonString(d.stage);
   if(d.ob.present) s+=",\"zone_id\":"+AZJsonString(d.id); return s+"}";
}
bool AZRunOB(const string name,const AZBar &bars[],const AZH1Context &contexts[],const bool restart,string &out[])
{
   ArrayResize(out,11); for(int i=0;i<11;i++) out[i]="";
   CAZOrderBlock *source=new CAZOrderBlock; CAZLiquidity *liquidity=new CAZLiquidity; CAZIfvg *ifvg=new CAZIfvg;
   AZClockMap map=AZFixtureClock(); AZSymbolSpec spec; spec.envelope.binding.symbol="NAS100"; spec.tick_size=0.1;
   AZError error; bool ok=source.Configure("NAS100",0.1,error) && liquidity.Configure("NAS100",0.1,error) && ifvg.Configure("NAS100",0.1,error);
   AZSetup all_ob[],all_ifvg[]; AZH1Context available; int pointer=0;
   for(int i=0;i<ArraySize(bars) && ok;i++)
   {
      if(restart && i==ArraySize(bars)/2)
      {
         AZState saved; ok=source.Save(saved,error) && liquidity.Save(saved,error) && ifvg.Save(saved,error);
         delete source; delete liquidity; delete ifvg; source=new CAZOrderBlock; liquidity=new CAZLiquidity; ifvg=new CAZIfvg;
         ok=ok && source.Restore(saved,error) && liquidity.Restore(saved,error) && ifvg.Restore(saved,error);
      }
      while(pointer<ArraySize(contexts) && contexts[pointer].observed_at<=AZH1Epoch(bars[i].utc_close.value)) available=contexts[pointer++];
      AZSetup ps[],raw[],iv[]; AZDecision ds[];
      ok=ok && liquidity.Step(bars[i],map,ds,error) && source.Step(bars[i],available,liquidity,ps,ds,error);
      source.RawParents(raw);
      for(int j=0;j<ArraySize(raw);j++) AZAppendJSON(out[0],AZOBSetupJSON(raw[j]));
      for(int j=0;j<ArraySize(ds);j++) AZAppendJSON(out[ds[j].stage=="source" ? 2 : 1],AZOBDecisionJSON(ds[j]));
      ok=ok && ifvg.Step(bars[i],available,liquidity,iv,ds,error);
      for(int j=0;j<ArraySize(iv);j++) { int k=ArraySize(all_ifvg); ArrayResize(all_ifvg,k+1); all_ifvg[k]=iv[j]; AZAppendJSON(out[8],AZOBSetupJSON(iv[j])); }
      for(int j=0;j<ArraySize(ps);j++) { int k=ArraySize(all_ob); ArrayResize(all_ob,k+1); all_ob[k]=ps[j]; }
      if(name=="ifvg_regions") { ArrayResize(ps,ArraySize(iv)); for(int j=0;j<ArraySize(iv);j++) ps[j]=iv[j]; }
      for(int j=0;j<ArraySize(ps);j++)
      {
         AZSetup regional,wide,annotated,prepared;
         ok=ok && AZRegionalizeS04(ps[j],bars,spec,regional,error) && AZWidenS04(regional,wide,error) &&
            AZPrepareS04(ps[j],bars,spec,prepared,error) && AZAnnotateS04(wide,bars,spec,annotated,error) && AZOBSetupJSON(prepared)==AZOBSetupJSON(wide);
         AZAppendJSON(out[3],AZOBSetupJSON(ps[j])); AZAppendJSON(out[4],AZOBSetupJSON(regional));
         AZAppendJSON(out[5],AZOBSetupJSON(wide)); AZAppendJSON(out[6],AZOBSetupJSON(annotated));
         // Diagnostic only: Task7 owns the returned final stop/shared identity.
         int sign=wide.direction=="long" ? 1 : -1; double stop;
         ok=ok && AZOutwardChecked((sign==1 ? wide.s04.regional.low : wide.s04.regional.high)-sign*MathMax(spec.tick_size,.25*wide.atr),spec.tick_size,sign==-1,stop,error);
         AZAppendJSON(out[9],AZH1Num(stop));
         if(out[10]=="")
         {
            AZSetup a=ps[j],b=ps[j],c=ps[j],d=ps[j]; a.id="a"; b.id="b"; c.id="c"; d.id="d";
            a.source=b.source="order_block"; c.source=d.source="ifvg";
            AZSetup blocks[],inversions[],merged_collision[]; ArrayResize(blocks,2); blocks[0]=b; blocks[1]=a;
            ok=ok && AZMergeS04Sources(inversions,blocks,merged_collision,error); string ids="";
            for(int k=0;k<ArraySize(merged_collision);k++) AZAppendJSON(ids,AZJsonString(merged_collision[k].id)); AZAppendJSON(out[10],"["+ids+"]");
            ArrayResize(inversions,2); inversions[0]=d; inversions[1]=c;
            ok=ok && AZMergeS04Sources(inversions,blocks,merged_collision,error); ids="";
            for(int k=0;k<ArraySize(merged_collision);k++) AZAppendJSON(ids,AZJsonString(merged_collision[k].id)); AZAppendJSON(out[10],"["+ids+"]");
            inversions[0]=c; inversions[1]=d; blocks[0]=a; blocks[1]=b;
            ok=ok && AZMergeS04Sources(inversions,blocks,merged_collision,error); ids="";
            for(int k=0;k<ArraySize(merged_collision);k++) AZAppendJSON(ids,AZJsonString(merged_collision[k].id)); AZAppendJSON(out[10],"["+ids+"]");
         }
      }
   }
   AZSetup merged[]; ok=ok && AZMergeS04Sources(all_ifvg,all_ob,merged,error);
   for(int i=0;i<ArraySize(merged);i++) AZAppendJSON(out[7],AZJsonString(merged[i].id));
   if(!ok) Print("OB checked failure ",name," ",error.code," ",error.message);
   for(int i=0;i<11;i++) out[i]="["+out[i]+"]";
   delete source; delete liquidity; delete ifvg; return ok;
}
string AZOBCheckpointText(const AZState &state)
{
   AZOBCheckpoint s=state.order_block; string text=s.symbol+AZH1Num(s.tick_size)+IntegerToString(s.index)+IntegerToString(s.segment)+IntegerToString(s.decimal_places)+AZOBContextJSON(s.context);
   for(int i=0;i<ArraySize(s.previous);i++) text+=AZH1BarJSON(s.previous[i]);
   for(int i=0;i<ArraySize(s.ranges);i++) text+=IntegerToString(s.ranges[i])+":"+IntegerToString(s.range_places[i])+";";
   for(int i=0;i<ArraySize(s.zones);i++) text+=AZOBEvidenceJSON(s.zones[i]);
   for(int i=0;i<ArraySize(s.sweeps);i++) text+=AZOBRawSweepJSON(s.sweeps[i]);
   for(int i=0;i<ArraySize(s.used);i++) text+=IntegerToString(s.used[i].candle_time)+s.used[i].direction;
   return text;
}
string AZOBGuardCases()
{
   string name,expected[]; AZBar bars[]; AZH1Context contexts[]; AZOBVector(0,name,bars,contexts,expected);
   AZClockMap map=AZFixtureClock(); AZError error; CAZOrderBlock seed; CAZLiquidity liq;
   bool ready=seed.Configure("NAS100",0.1,error) && liq.Configure("NAS100",0.1,error); AZSetup ps[]; AZDecision ds[];
   for(int i=0;i<19 && ready;i++) { AZH1Context context=contexts[i<12 ? 0 : 1]; ready=liq.Step(bars[i],map,ds,error) && seed.Step(bars[i],context,liq,ps,ds,error); }
   AZState saved; ready=ready && seed.Save(saved,error) && liq.Save(saved,error);
   string observations=""; bool all=true;
   for(int variant=0;variant<12;variant++)
   {
      AZState corrupt=saved;
      if(variant==0) corrupt.order_block.zones[0].block.low=MathArcsin(2.0);
      if(variant==1) corrupt.order_block.zones[0].displacement_close=MathArcsin(2.0);
      if(variant==2) corrupt.order_block.zones[0].atr_exact="garbage";
      if(variant==3) corrupt.order_block.zones[0].body=-1;
      if(variant==4) corrupt.order_block.zones[0].break_price=-1;
      if(variant==5) corrupt.order_block.zones[0].id="unrelated";
      if(variant==6) corrupt.order_block.index++;
      if(variant==7) corrupt.order_block.ranges[0]=LONG_MAX;
      if(variant==8) corrupt.order_block.context.observed_at=bars[19].server_close;
      if(variant==9) corrupt.order_block.sweeps[0].known_at=bars[19].server_close;
      if(variant==10) corrupt.order_block.used[0].direction="up";
      if(variant==11) corrupt.order_block.previous[0].close=0;
      CAZOrderBlock target; CAZLiquidity liquidity; bool loaded=ready && target.Restore(saved,error) && liquidity.Restore(saved,error);
      bool rejected=loaded && !target.Restore(corrupt,error); AZState after; target.Save(after,error);
      bool unchanged=AZOBCheckpointText(after)==AZOBCheckpointText(saved);
      bool continued=liquidity.Step(bars[19],map,ds,error) && target.Step(bars[19],contexts[1],liquidity,ps,ds,error);
      string parents=""; if(rejected) for(int j=0;j<ArraySize(ps);j++) AZAppendJSON(parents,AZOBSetupJSON(ps[j]));
      continued=continued && "["+parents+"]"==expected[3];
      AZAssert(rejected,"ob_restore_rejected_"+IntegerToString(variant)); AZAssert(unchanged,"ob_restore_transactional_"+IntegerToString(variant));
      AZAssert(continued,"ob_restore_valid_continuation_"+IntegerToString(variant)); all=all && rejected && unchanged && continued;
      AZAppendJSON(observations,"{\"variant\":"+IntegerToString(variant)+",\"rejected\":"+AZH1Bool(rejected)+",\"unchanged\":"+AZH1Bool(unchanged)+",\"continued\":"+AZH1Bool(continued)+",\"setups\":["+parents+"]}");
   }
   string input_observations="";
   for(int variant=0;variant<4;variant++)
   {
      CAZOrderBlock target; CAZLiquidity liquidity;
      bool loaded=target.Restore(saved,error) && liquidity.Restore(saved,error); AZBar invalid=bars[19]; AZH1Context context=contexts[1];
      if(variant==0) invalid.volume=-1;
      if(variant==1) invalid.id="unrelated";
      if(variant==2) context.observed_at=bars[19].server_close+1;
      if(variant==3) invalid.server_open-=300;
      bool stepped=liquidity.Step(bars[19],map,ds,error);
      bool rejected=loaded && stepped && !target.Step(invalid,context,liquidity,ps,ds,error);
      AZState after; target.Save(after,error); bool unchanged=AZOBCheckpointText(after)==AZOBCheckpointText(saved);
      bool continued=target.Step(bars[19],contexts[1],liquidity,ps,ds,error); string parents="";
      for(int j=0;j<ArraySize(ps);j++) AZAppendJSON(parents,AZOBSetupJSON(ps[j])); continued=continued && "["+parents+"]"==expected[3];
      AZAssert(rejected,"ob_invalid_input_reject_"+IntegerToString(variant)); AZAssert(unchanged,"ob_invalid_input_transactional_"+IntegerToString(variant));
      AZAssert(continued,"ob_invalid_input_continued_"+IntegerToString(variant)); all=all && rejected && unchanged && continued;
      AZAppendJSON(input_observations,"{\"variant\":"+IntegerToString(variant)+",\"rejected\":"+AZH1Bool(rejected)+",\"unchanged\":"+AZH1Bool(unchanged)+",\"continued\":"+AZH1Bool(continued)+"}");
   }
   return "\"ob_guards\":{\"passed\":"+AZH1Bool(all)+",\"observations\":["+observations+"],\"invalid_inputs\":["+input_observations+"]}";
}
string AZOBFix1Cases()
{
   string name,expected[]; AZBar bars[]; AZH1Context contexts[]; AZOBVector(0,name,bars,contexts,expected);
   AZClockMap map=AZFixtureClock(); AZError error; CAZOrderBlock seed; CAZLiquidity liq;
   AZSetup ps[]; AZDecision ds[]; bool ready=seed.Configure("NAS100",0.1,error) && liq.Configure("NAS100",0.1,error);
   for(int i=0;i<19 && ready;i++) ready=liq.Step(bars[i],map,ds,error) && seed.Step(bars[i],contexts[i<12 ? 0 : 1],liq,ps,ds,error);
   AZState saved; ready=ready && seed.Save(saved,error) && liq.Save(saved,error);
   string original=saved.order_block.zones[0].atr_exact;
   string invalid[]={" "+original,"\t"+original,original+"junk",original+" ",original+"\n","+"+original,original+"E+0x"};
   string observations="",valid_observations=""; bool all=true;
   for(int variant=0;variant<8;variant++)
   {
      AZState corrupt=saved;
      if(variant<7) corrupt.order_block.zones[0].atr_exact=invalid[variant];
      else corrupt.order_block.zones[0].origin.first_open-=300;
      bool same_double=StringToDouble(corrupt.order_block.zones[0].atr_exact)==saved.order_block.zones[0].atr;
      CAZOrderBlock target; CAZLiquidity liquidity; bool loaded=ready && target.Restore(saved,error) && liquidity.Restore(saved,error);
      bool rejected=loaded && !target.Restore(corrupt,error); AZState after; target.Save(after,error);
      bool unchanged=AZOBCheckpointText(after)==AZOBCheckpointText(saved);
      bool continued=liquidity.Step(bars[19],map,ds,error) && target.Step(bars[19],contexts[1],liquidity,ps,ds,error);
      string parents=""; for(int j=0;j<ArraySize(ps);j++) AZAppendJSON(parents,AZOBSetupJSON(ps[j]));
      continued=continued && "["+parents+"]"==expected[3];
      AZAssert(same_double,"ob_fix1_same_double_"+IntegerToString(variant));
      AZAssert(rejected,"ob_fix1_reject_"+IntegerToString(variant)); AZAssert(unchanged,"ob_fix1_unchanged_"+IntegerToString(variant));
      AZAssert(continued,"ob_fix1_exact_continuation_"+IntegerToString(variant)); all=all && same_double && rejected && unchanged && continued;
      AZAppendJSON(observations,"{\"variant\":"+IntegerToString(variant)+",\"input_atr_text\":"+AZJsonString(corrupt.order_block.zones[0].atr_exact)+
         ",\"input_origin_first_open\":"+AZOBTime(corrupt.order_block.zones[0].origin.first_open)+",\"same_double\":"+AZH1Bool(same_double)+
         ",\"rejected\":"+AZH1Bool(rejected)+",\"unchanged\":"+AZH1Bool(unchanged)+",\"continued\":"+AZH1Bool(continued)+",\"setups\":["+parents+"]}");
   }
   // Grammar coverage only: retain each supplied valid Decimal lexeme unchanged.
   // These altered checkpoint scalars are not new frozen source/history vectors.
   string valid[]={original,"2.0","2.107142857142857142857142857E+0","2.000000000000000000000000000E-7"};
   for(int variant=0;variant<4;variant++)
   {
      AZState value=saved; value.order_block.zones[0].atr_exact=valid[variant]; value.order_block.zones[0].atr=StringToDouble(valid[variant]);
      CAZOrderBlock target; CAZLiquidity liquidity; bool restored=ready && target.Restore(value,error) && liquidity.Restore(value,error);
      AZState after; bool preserved=restored && target.Save(after,error) && after.order_block.zones[0].atr_exact==valid[variant];
      bool continued=liquidity.Step(bars[19],map,ds,error) && target.Step(bars[19],contexts[1],liquidity,ps,ds,error);
      AZSetup raw[]; target.RawParents(raw); continued=continued && ArraySize(raw)==1 && raw[0].ob.atr_exact==valid[variant];
      AZAssert(restored,"ob_fix1_valid_restore_"+IntegerToString(variant)); AZAssert(preserved,"ob_fix1_valid_text_"+IntegerToString(variant));
      AZAssert(continued,"ob_fix1_valid_continuation_"+IntegerToString(variant)); all=all && restored && preserved && continued;
      AZAppendJSON(valid_observations,"{\"variant\":"+IntegerToString(variant)+",\"input_atr_text\":"+AZJsonString(valid[variant])+
         ",\"restored\":"+AZH1Bool(restored)+",\"preserved\":"+AZH1Bool(preserved)+",\"continued\":"+AZH1Bool(continued)+
         ",\"actual_atr_text\":"+AZJsonString(ArraySize(raw)==1 ? raw[0].ob.atr_exact : "")+"}");
   }
   return "\"ob_fix1_checkpoint_evidence\":{\"passed\":"+AZH1Bool(all)+",\"original_atr_text\":"+AZJsonString(original)+
      ",\"observations\":["+observations+"],\"valid_observations\":["+valid_observations+"]}";
}
string AZOrderBlockCases()
{
   string output=""; bool restarts=true;
   for(int f=0;f<AZ_OB_FIXTURE_COUNT;f++)
   {
      string name,expected[],actual[],restarted[]; AZBar bars[]; AZH1Context contexts[];
      AZOBVector(f,name,bars,contexts,expected);
      bool ok=AZRunOB(name,bars,contexts,false,actual);
      AZAssert(ok,name+"_checked_steps");
      for(int field=0;field<11;field++)
      {
         if(actual[field]!=expected[field]) Print(name," field",field," actual=",actual[field]," expected=",expected[field]);
         AZAssert(actual[field]==expected[field],name+"_exact_stage_"+IntegerToString(field));
      }
      bool match=AZRunOB(name,bars,contexts,true,restarted);
      for(int field=0;field<11;field++) match=match && actual[field]==restarted[field];
      AZAssert(match,name+"_fresh_midpoint_restart"); restarts=restarts && match;
      string item=""; string fields[]={"raw","block_decisions","decisions","setups","regional","widened","annotated","merged_ids","ifvg","diagnostic_stops","collision_ids"};
      for(int i=0;i<11;i++) AZAppendJSON(item,AZJsonString(fields[i])+":"+actual[i]);
      AZAppendJSON(output,AZJsonString(name)+":{"+item+"}");
   }
   AZAppendJSON(output,"\"ob_restart\":{\"matches\":"+AZH1Bool(restarts)+"}");
   AZAppendJSON(output,AZOBGuardCases()); AZAppendJSON(output,AZOBFix1Cases()); return output;
}
#endif
