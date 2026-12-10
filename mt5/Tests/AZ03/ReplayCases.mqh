#ifndef AZ03_REPLAY_CASES_MQH
#define AZ03_REPLAY_CASES_MQH
#include "ReplayStream.mqh"
bool AZReplayOpeningAPICases()
{
   AZClockMap map=AZFixtureClock(); AZSymbolSpec spec; spec.envelope.binding.symbol="NAS100"; spec.tick_size=.1;
   AZOpeningCheckpoint state; AZH1Context context; AZError error; AZBar history[]; AZDecision ds[]; AZSetup ps[];
   long times[]={(long)D'2026.01.06 10:00',(long)D'2026.01.06 10:05',(long)D'2026.01.06 20:00'};
   bool ok=true; for(int i=0;i<3 && ok;i++)
   { ArrayResize(history,i+1); AZIfvgInput(history[i],times[i],100,101,99,100);
     ok=AZOpeningStep(state,history[i],history,context,spec,map,ps,ds,error); }
   bool missing=ok && ArraySize(ds)==2 && ArraySize(ps)==0 && ds[0].known_at==(long)D'2026.01.06 16:00' &&
      ds[0].reason=="no_observed_session_window" && ds[1].known_at==(long)D'2026.01.06 20:05' && ds[1].reason=="incomplete_or_gapped_session_range";
   AZAssert(missing,"replay_opening_missingwindow_direct_api_order");
   AZOpeningCheckpoint weekend; ArrayResize(history,1); AZIfvgInput(history[0],(long)D'2026.01.10 08:00',100,101,99,100);
   bool week=AZOpeningStep(weekend,history[0],history,context,spec,map,ps,ds,error) && ArraySize(ds)==0 && ArraySize(ps)==0 && weekend.day==0 && ArraySize(weekend.ranges)==1;
   AZAssert(week,"replay_opening_weekend_direct_api_control");
   AZOpeningCheckpoint roll; AZIfvgInput(history[0],(long)D'2026.01.06 10:00',100,101,99,100);
   bool day=AZOpeningStep(roll,history[0],history,context,spec,map,ps,ds,error);
   ArrayResize(history,2); AZIfvgInput(history[1],(long)D'2026.01.07 06:00',100,101,99,100);
   day=day && AZOpeningStep(roll,history[1],history,context,spec,map,ps,ds,error) && ArraySize(ds)==2 && ArraySize(ps)==0 &&
      ds[0].known_at==(long)D'2026.01.06 16:00' && ds[1].known_at==(long)D'2026.01.06 20:30';
   AZAssert(day,"replay_opening_dayroll_original_clock_control");
   ArrayResize(ds,0); AZOpeningRange empty;
   AZOpeningDecision(ds,20,"range","first_tie",0,empty); AZOpeningDecision(ds,10,"range","earlier",0,empty); AZOpeningDecision(ds,20,"range","second_tie",0,empty);
   bool ties=ArraySize(ds)==3 && ds[0].reason=="earlier" && ds[1].reason=="first_tie" && ds[2].reason=="second_tie";
   AZAssert(ties,"replay_opening_stable_tie_control");
   return missing && week && day && ties;
}
bool AZReplayIOProbe()
{
   CAZReplayIO io; AZBinding defaults; string empty="",text="exact:9007199254740993";
   string unicode=ShortToString(0x0111)+ShortToString(0x03A9); long identity=9007199254740993;
   bool opened=io.Open(AZReplayRoot()+"replay-io-probe.bin",false);
   bool empty_ok=opened && io.Text(empty),default_ok=empty_ok && io.Text(defaults.server),text_ok=default_ok && io.Text(text) && io.Text(unicode) && io.Long(identity);
   Print("AZ03 codec probe empty=",empty_ok," default=",default_ok," text=",text_ok," default_len=",StringLen(defaults.server)," default_equals_empty=",defaults.server=="");
   io.Close(); AZBinding decoded; string read_empty="seed",read_text="seed",read_unicode="seed"; long read_identity=0;
   bool restored=io.Open(AZReplayRoot()+"replay-io-probe.bin",true) && io.Text(read_empty) && io.Text(decoded.server) && io.Text(read_text) && io.Text(read_unicode) && io.Long(read_identity) && io.End();
   io.Close(); int invalid_length=-2; bool negative=io.Open(AZReplayRoot()+"replay-io-negative.bin",false) && io.Int(invalid_length); io.Close();
   string unchanged="unchanged"; negative=negative && io.Open(AZReplayRoot()+"replay-io-negative.bin",true) && !io.Text(unchanged) && unchanged=="unchanged"; io.Close();
   return opened && empty_ok && default_ok && text_ok && restored && negative && read_empty==empty && decoded.server==defaults.server && read_text==text && read_unicode==unicode && read_identity==identity;
}
bool AZReplayCorruptCheck()
{
   const string original=AZReplayRoot()+"replay-checkpoint-200.bin",bad=AZReplayRoot()+"replay-truncated.bin";
   int source_handle=FileOpen(original,FILE_READ|FILE_BIN|FILE_COMMON),output=FileOpen(bad,FILE_WRITE|FILE_BIN|FILE_COMMON);
   if(source_handle==INVALID_HANDLE || output==INVALID_HANDLE) { if(source_handle!=INVALID_HANDLE) FileClose(source_handle); if(output!=INVALID_HANDLE) FileClose(output); return false; }
   uchar bytes[]; int size=(int)FileSize(source_handle); ArrayResize(bytes,size);
   bool ok=FileReadArray(source_handle,bytes,0,size)==size && FileWriteArray(output,bytes,0,size-1)==size-1;
   FileClose(source_handle); FileClose(output);
   AZState fresh,before; long a=123,b=456,c=789,d=999;
   ok=ok && !AZReplayCheckpoint("replay-truncated.bin",true,fresh,a,b,c,d) && a==123 && b==456 && c==789 && d==999 && AZReplayEqualState(fresh,before);
   CAZReplayIO io; string wrong="foreign-version";
   ok=ok && io.Open(AZReplayRoot()+"replay-wrong-version.bin",false) && io.Text(wrong); io.Close();
   return ok && !AZReplayCheckpoint("replay-wrong-version.bin",true,fresh,a,b,c,d) && a==123 && b==456 && c==789 && d==999;
}
bool AZReplaySynthetic(AZReplayTiming &timing)
{
   bool ok=true; AZError error; AZSymbolSpec spec; spec.envelope.binding.symbol="NAS100"; spec.tick_size=.1;
   AZClockMap map=AZFixtureClock();
   for(int fixture=0;fixture<AZ_STRATEGY_FIXTURE_COUNT && ok;fixture++)
   {
      string name,expected[]; AZBar bars[],h1[]; AZStrategyVector(fixture,name,bars,h1,expected);
      string baseline[]; ArrayResize(baseline,ArraySize(bars));
      for(int mode=0;mode<2 && ok;mode++)
      {
         CAZStrategy *strategy=new CAZStrategy; ok=strategy.Init(spec,map,error); int pointer=0;
         int trace=AZReplayTrace("replay-synthetic-"+name+(mode==0 ? "-baseline" : "-restored")+".jsonl","{}");
         if(trace==INVALID_HANDLE) ok=false;
         for(int i=0;i<ArraySize(bars) && ok;i++)
         {
            bars[i].id=IntegerToString((long)9007199254740993+i);
            if(mode==1 && i==ArraySize(bars)/2)
            {
               ulong started=GetMicrosecondCount(); AZState saved,decoded;
               long a=i,b=pointer,c=0,d=0;
               ok=strategy.Save(saved,error) && AZReplayCheckpoint("replay-synthetic-"+name+".bin",false,saved,a,b,c,d);
               delete strategy; strategy=new CAZStrategy;
               long aa=0,bb=0,cc=0,dd=0;
               ok=ok && AZReplayCheckpoint("replay-synthetic-"+name+".bin",true,decoded,aa,bb,cc,dd) &&
                  aa==a && bb==b && AZReplayEqualState(saved,decoded) && strategy.Restore(decoded,error);
               timing.restart+=(long)(GetMicrosecondCount()-started);
            }
            AZBar supplied[]; while(pointer<ArraySize(h1) && h1[pointer].server_close<=bars[i].server_close)
            { int n=ArraySize(supplied); ArrayResize(supplied,n+1); supplied[n]=h1[pointer++]; }
            AZDecision ds[]; AZSetup ps[];
            // Closed input available with an empty queue; no live feed/network claim.
            ulong available=GetMicrosecondCount(); ok=ok && strategy.Step(bars[i],supplied,ds,ps,error);
            long delay=(long)(GetMicrosecondCount()-available);
            if(mode==0) for(int p=0;p<ArraySize(ps);p++)
            {
               timing.eligible++; timing.eligible_max=MathMax(timing.eligible_max,delay);
               ok=ok && AZH1Epoch(ps[p].inversion_time)==bars[i].server_close && delay<=15000000 && delay<300000000;
            }
            AZStrategyStages stages; strategy.Stages(stages);
            string row=AZReplayRow(bars[i],i,pointer,stages,ds);
            if(mode==0) baseline[i]=row; else ok=ok && row==baseline[i];
            ok=ok && FileWriteString(trace,row+"\n")>0;
         }
         if(ok) AZReplayFooter(trace,ArraySize(bars),pointer); else if(trace!=INVALID_HANDLE) FileClose(trace);
         delete strategy;
      }
      if(!ok) Print("replay synthetic failure ",name," ",error.code," ",error.message);
   }
   return ok && timing.eligible>0;
}
string AZReplayCases()
{
   ulong all_started=GetMicrosecondCount(); AZSymbolSpec spec; AZClockMap map; AZReplayTiming timing;
   bool probe=AZReplayIOProbe(); AZAssert(probe,"replay_empty_default_string_codec");
   bool opening_api=AZReplayOpeningAPICases();
   bool configured=probe && opening_api && AZReplayConfigure(spec,map); AZAssert(configured,"replay_input_clock_spec");
   bool baseline=configured && AZReplayRun("replay-baseline.jsonl",spec,map,129092,0,timing); AZAssert(baseline,"replay_complete_baseline");
   bool incremental=baseline && AZReplayRun("replay-incremental.jsonl",spec,map,256,0,timing); AZAssert(incremental,"replay_complete_incremental");
   int points[]={200,64546,120000}; bool restarts=baseline;
   for(int i=0;i<3 && restarts;i++) restarts=AZReplayRun("replay-restored-"+IntegerToString(points[i])+".jsonl",spec,map,256,points[i],timing);
   AZAssert(restarts,"replay_all_serialized_restart_suffixes");
   bool corrupt=baseline && AZReplayCorruptCheck(); AZAssert(corrupt,"replay_corrupt_checkpoint_transactional");
   bool synthetic=probe && opening_api && AZReplaySynthetic(timing); AZAssert(synthetic,"replay_synthetic_serialized_restore");
   bool timely=synthetic && timing.count==129092 && timing.eligible>0 && timing.eligible_max<=15000000;
   AZAssert(timely,"replay_eligible_setup_15_second_gate");
   ArraySort(timing.samples); long p95=ArraySize(timing.samples)>0 ? timing.samples[(int)MathCeil(.95*ArraySize(timing.samples))-1] : 0;
   long overall=(long)(GetMicrosecondCount()-all_started);
   string result="{\"count\":"+IntegerToString(timing.count)+",\"step_total_us\":"+IntegerToString(timing.total)+",\"step_max_us\":"+IntegerToString(timing.maximum)+
      ",\"step_p95_us\":"+IntegerToString(p95)+",\"percentile\":\"nearest rank ceil(0.95*N)\",\"parse_us\":"+IntegerToString(timing.parsing)+
      ",\"encode_write_us\":"+IntegerToString(timing.encoding)+",\"checkpoint_us\":"+IntegerToString(timing.checkpoint)+",\"restart_us\":"+IntegerToString(timing.restart)+
      ",\"baseline_elapsed_us\":"+IntegerToString(timing.elapsed)+",\"all_elapsed_us\":"+IntegerToString(overall)+",\"eligible_setups\":"+IntegerToString(timing.eligible)+
      ",\"eligible_max_delay_us\":"+IntegerToString(timing.eligible_max)+",\"eligibility_window_us\":300000000,\"eligibility_gate_us\":15000000,"+
      "\"eligibility_assumption\":\"closed synthetic input available with empty queue; historical replay is not live feed latency proof\"}";
   int handle=FileOpen(AZReplayRoot()+"replay-timing.json",FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_COMMON,0,CP_UTF8);
   if(handle!=INVALID_HANDLE) { FileWriteString(handle,result); FileClose(handle); }
   return "\"replay_complete\":"+AZH1Bool(baseline && incremental && restarts && corrupt && synthetic && timely)+",\"replay_timing\":"+result;
}
#endif
