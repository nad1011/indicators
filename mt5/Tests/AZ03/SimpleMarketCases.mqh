#ifndef AZ03_SIMPLE_MARKET_CASES_MQH
#define AZ03_SIMPLE_MARKET_CASES_MQH
#include "Simple/Market.mqh"
#include "Simple/ClockCalendar.mqh"
// Frozen vectors and formatters are independent retained oracle payloads.
bool AZSimpleRunVector(const int fixture,const bool restart,string &out[])
{
   string name,expected[]; AZBar bars[],hours[]; AZStrategyVector(fixture,name,bars,hours,expected);
   ArrayResize(out,14); for(int k=0;k<14;k++) out[k]="";
   AZSimpleProfile p; p.binding.symbol="NAS100"; p.spec.envelope.binding=p.binding; p.spec.tick_size=.1;
   p.id="vector"; p.version="1"; p.clock=AZFixtureClock(); p.clock.envelope.binding=p.binding;
   CAZFixtureRates source; CAZSimpleMarket *market=new CAZSimpleMarket; AZSimpleState s; AZError e;
   bool ok=market.Configure(p,GetPointer(source),e) && market.Checkpoint(s,e) && market.FixtureBatch(bars,hours,s,e);
   AZDecision opening[];
   for(int i=0;i<ArraySize(bars) && ok;i++)
   {
      if(restart && i==ArraySize(bars)/2)
      { delete market; market=new CAZSimpleMarket; ok=market.Configure(p,GetPointer(source),e) && market.Restore(s,e); }
      AZSetup setups[]; AZHealth health; ok=ok && market.Poll(s,setups,health,e);
      AZStrategyStages stages; AZDecision ds[]; market.Diagnostics(stages,ds);
      
      for(int j=0;j<ArraySize(stages.s04);j++) AZAppendJSON(out[0],AZStrategySetupJSON(stages.s04[j]));
      for(int j=0;j<ArraySize(stages.opening);j++) AZAppendJSON(out[1],AZStrategySetupJSON(stages.opening[j]));
      for(int j=0;j<ArraySize(stages.prepared);j++) AZAppendJSON(out[2],AZStrategySetupJSON(stages.prepared[j]));
      for(int j=0;j<ArraySize(stages.trend);j++) AZAppendJSON(out[3],AZStrategySetupJSON(stages.trend[j]));
      for(int j=0;j<ArraySize(stages.required);j++) AZAppendJSON(out[4],AZStrategySetupJSON(stages.required[j]));
      for(int j=0;j<ArraySize(stages.final_setups);j++) AZAppendJSON(out[5],AZStrategySetupJSON(stages.final_setups[j]));
      string streams[]={"opening","protection_timeline","trend","trend_merge","required_protection","required_merge","optional_protection","optional_merge"};
      for(int j=0;j<ArraySize(ds);j++) for(int k=0;k<8;k++) if(ds[j].stream==streams[k])
      { if(k==0) AZPushDecision(opening,ds[j]); else AZAppendJSON(out[k+6],AZStrategyDecisionJSON(ds[j])); }
      // In-memory commit simulation only. Store failure tests use the real store.
      s.generation++; ok=ok && market.Committed(s,e);
      if(!ok) Print("simple_vector_error fixture=",fixture," step=",i," code=",e.code);
   }
   for(int i=1;i<ArraySize(opening);i++) { AZDecision d=opening[i]; int j=i-1;
      while(j>=0 && opening[j].known_at>d.known_at) { opening[j+1]=opening[j]; j--; } opening[j+1]=d; }
   for(int i=0;i<ArraySize(opening);i++) AZAppendJSON(out[6],AZStrategyDecisionJSON(opening[i]));
   for(int k=0;k<14;k++) out[k]="["+out[k]+"]";
   delete market; return ok;
}
class CAZSimpleFixtureObservation : public CAZSimpleClockObservation
{
public:
   long server,mono; bool available;
   CAZSimpleFixtureObservation() { server=(long)D'2026.01.06 01:00'; mono=10000; available=true; }
   virtual bool Observe(const string symbol,long &quote_msc,ulong &monotonic_ms)
   { quote_msc=server*1000; monotonic_ms=(ulong)mono; return available; }
};
class CAZSimpleFixtureHttp : public IAZHttp
{
public:
   int calls; bool fail,conflict; string calendar; long server;
   CAZSimpleFixtureHttp() { server=(long)D'2026.01.06 01:00'; calls=0; fail=false; conflict=false;
      calendar="[{\"country\":\"USD\",\"date\":\"2026-01-06T01:05:00Z\",\"impact\":\"High\"}]"; }
   virtual bool Request(const string method,const string endpoint,const uchar &body[],const int timeout_ms,AZHttpReply &reply,AZError &error)
   { calls++; if(fail) return AZFail(error,"fixture_http","unavailable");
      reply.start_msc=10000; reply.end_msc=10020; reply.headers="Date: Tue, 06 Jan 2026 01:00:00 GMT\r\n";
      MqlDateTime t; TimeToStruct((datetime)server,t);
      reply.headers=StringFormat("Date: Tue, 06 Jan 2026 %02d:%02d:%02d GMT\r\n",t.hour,t.min,t.sec);
      reply.status=(StringFind(endpoint,"generate_204")>=0 ? 204 : 200);
      if(conflict && reply.status==204) reply.headers="Date: Tue, 06 Jan 2026 00:00:00 GMT\r\n";
      reply.body=calendar; return true; }
};
AZSimpleProfile AZSimpleMarketProfile()
{
   AZSimpleProfile p; p.binding.symbol="NAS100"; p.binding.server="simple-market-"+AZ03_RUN_NONCE; p.binding.login="1"; p.binding.magic="9911"; p.id="market"; p.version="1";
   p.spec.envelope.binding=p.binding; p.spec.tick_size=.1; p.spec.point=.01; p.clock=AZFixtureClock(); p.clock.envelope.binding=p.binding;
   return p;
}
void AZSimpleNativeRowShape(AZBar &bars[],const string symbol,const bool null_identity)
{
   for(int i=0;i<ArraySize(bars);i++)
   {
      bars[i].envelope.binding.symbol=symbol;
      bars[i].envelope.binding.server=null_identity ? NULL : "";
      bars[i].envelope.binding.login=null_identity ? NULL : "";
      bars[i].envelope.binding.magic=null_identity ? NULL : "";
   }
}
bool AZSimpleRowsExact(const AZBar &left[],const AZBar &right[])
{
   if(ArraySize(left)!=ArraySize(right)) return false;
   CAZBinaryIO a,b; uchar x[],y[];
   for(int i=0;i<ArraySize(left);i++)
   { AZBar first=left[i],second=right[i]; if(!AZStateCodeAZBar(a,first) || !AZStateCodeAZBar(b,second)) return false; }
   if(!a.Bytes(x) || !b.Bytes(y) || ArraySize(x)!=ArraySize(y)) return false;
   for(int i=0;i<ArraySize(x);i++) if(x[i]!=y[i]) return false;
   return true;
}
bool AZSimpleNativeBindingCases(const AZBinding &binding)
{
   CAZFixtureRates rates; AZFixtureSource(rates); ArrayResize(rates.five,1); ArrayResize(rates.hour,1);
   CAZSimpleBoundRates bound; bound.Configure(binding,GetPointer(rates)); AZBar five[],hour[]; AZRateObservation observation; AZError e;
   for(int variant=0;variant<2;variant++)
   {
      AZSimpleNativeRowShape(rates.five,binding.symbol,variant==0); AZSimpleNativeRowShape(rates.hour,binding.symbol,variant==0);
      AZBar originals_five[],originals_hour[]; AZCopyBars(rates.five,originals_five); AZCopyBars(rates.hour,originals_hour);
      if(!bound.Observe(binding.symbol,0,0,five,hour,observation,e) || ArraySize(five)!=1 || ArraySize(hour)!=1 ||
         !AZBindingSame(five[0].envelope.binding,binding) || !AZBindingSame(hour[0].envelope.binding,binding) ||
         !AZSimpleRowsExact(rates.five,originals_five) || !AZSimpleRowsExact(rates.hour,originals_hour)) return false;
      originals_five[0].envelope.binding=binding; originals_hour[0].envelope.binding=binding;
      if(!AZSimpleRowsExact(five,originals_five) || !AZSimpleRowsExact(hour,originals_hour)) return false;
   }
   for(int frame=0;frame<2;frame++) for(int field=0;field<4;field++)
   {
      AZSimpleNativeRowShape(rates.five,binding.symbol,true); AZSimpleNativeRowShape(rates.hour,binding.symbol,true);
      AZBinding foreign; foreign.symbol=binding.symbol;
      if(field==0) foreign.server="foreign"; if(field==1) foreign.login="2";
      if(field==2) foreign.magic="9912"; if(field==3) foreign.symbol="FOREIGN";
      if(frame==0) rates.five[0].envelope.binding=foreign; else rates.hour[0].envelope.binding=foreign;
      if(bound.Observe(binding.symbol,0,0,five,hour,observation,e) || e.code!="simple_rates_binding") return false;
   }
   return true;
}
bool AZSimpleOffsetPendingRestart()
{
   AZSimpleProfile p=AZSimpleMarketProfile(); AZError e; AZSimpleState checkpoint; const long offset=7200;
   // Genuine Feed/Strategy checkpoint under an explicit nonzero broker map.
   p.clock.server_from+=offset; p.clock.server_until+=offset;
   for(int i=0;i<ArraySize(p.clock.rows);i++)
   { p.clock.rows[i].server_from+=offset; p.clock.rows[i].server_until+=offset; p.clock.rows[i].offset_seconds+=(int)offset; }
   CAZFixtureRates rates; AZFixtureSource(rates); rates.observation.server_epoch+=offset;
   for(int i=0;i<ArraySize(rates.five);i++) { rates.five[i].server_open+=offset; rates.five[i].server_close+=offset; }
   for(int i=0;i<ArraySize(rates.hour);i++) { rates.hour[i].server_open+=offset; rates.hour[i].server_close+=offset; }
   CAZSimpleMarket initial; AZSetup setups[]; AZHealth health;
   if(!initial.Configure(p,GetPointer(rates),e) || !initial.Checkpoint(checkpoint,e) ||
      !initial.Poll(checkpoint,setups,health,e)) return false;
   rates.observation.monotonic_ms+=2000;
   if(!initial.Poll(checkpoint,setups,health,e) || checkpoint.m5_cursor!=1 || checkpoint.h1_cursor<1) return false;
   checkpoint.generation++; if(!initial.Committed(checkpoint,e)) return false;
   AZState legacy=checkpoint.engine;
   legacy.controller.last_strategy_close=checkpoint.last_strategy_close+offset;
   legacy.controller.startup_server=checkpoint.startup_cutoff;
   ArrayResize(legacy.controller.pending_m5,ArraySize(checkpoint.pending_m5)-checkpoint.m5_cursor);
   for(int i=0;i<ArraySize(legacy.controller.pending_m5);i++) legacy.controller.pending_m5[i]=checkpoint.pending_m5[checkpoint.m5_cursor+i];
   ArrayResize(legacy.controller.pending_h1,ArraySize(checkpoint.pending_h1)-checkpoint.h1_cursor);
   for(int i=0;i<ArraySize(legacy.controller.pending_h1);i++) legacy.controller.pending_h1[i]=checkpoint.pending_h1[checkpoint.h1_cursor+i];
   // This is the consumer contract of the independently tested Python exporter:
   // original remaining arrays at zero cursors, broker cutoff, mapped UTC last.
   AZSimpleState imported=checkpoint,decoded; datetime mapped;
   if(!AZMapTime(legacy.controller.last_strategy_close,p.clock,mapped,e)) return false;
   imported.last_strategy_close=(long)mapped; imported.startup_cutoff=legacy.controller.startup_server;
   AZCopyBars(legacy.controller.pending_m5,imported.pending_m5); AZCopyBars(legacy.controller.pending_h1,imported.pending_h1);
   imported.m5_cursor=0; imported.h1_cursor=0;
   if(imported.last_strategy_close!=legacy.strategy.opening.last_close ||
      imported.startup_cutoff!=checkpoint.startup_cutoff || ArraySize(imported.pending_m5)==0 || ArraySize(imported.pending_h1)==0) return false;
   CAZSimpleMarket resumed; if(!resumed.Configure(p,GetPointer(rates),e)) return false;
   AZSimpleState bad=imported; bad.last_strategy_close=legacy.controller.last_strategy_close;
   if(resumed.Restore(bad,e)) return false;
   bad=imported; bad.pending_m5[0].utc_close.value="2026-01-01T00:00:00Z";
   if(resumed.Restore(bad,e)) return false;
   bad=imported; bad.pending_h1[0]=checkpoint.pending_h1[checkpoint.h1_cursor-1];
   if(resumed.Restore(bad,e)) return false;
   uchar bytes[];
   if(!AZSimpleStateEncode(imported,bytes,e) || !AZSimpleStateDecode(bytes,p.binding,decoded,e) ||
      !AZSimpleRowsExact(decoded.pending_m5,legacy.controller.pending_m5) ||
      !AZSimpleRowsExact(decoded.pending_h1,legacy.controller.pending_h1) || !resumed.Restore(decoded,e) ||
      !resumed.Poll(decoded,setups,health,e) || decoded.m5_cursor!=1 || ArraySize(setups)!=0 ||
      decoded.last_strategy_close!=AZH1Epoch(imported.pending_m5[0].utc_close.value)) return false;
   decoded.generation++; if(!resumed.Committed(decoded,e)) return false;
   CAZSimpleMarket next;
   return next.Configure(p,GetPointer(rates),e) && next.Restore(decoded,e) && next.Poll(decoded,setups,health,e) &&
      decoded.m5_cursor==2 && ArraySize(setups)==0 &&
      decoded.last_strategy_close==AZH1Epoch(imported.pending_m5[1].utc_close.value) &&
      AZSimpleRowsExact(decoded.pending_m5,legacy.controller.pending_m5) &&
      AZSimpleRowsExact(decoded.pending_h1,legacy.controller.pending_h1);
}
bool AZSimpleLegacyRowsRestart(const AZSimpleProfile &profile,const AZSimpleState &checkpoint)
{
   // Genuine legacy embedded rows retain only symbol. Their NULL metadata must
   // survive compact storage and actual component restore without rewriting.
   AZSimpleState legacy=checkpoint,decoded; AZError e; uchar bytes[],again[]; string first,second;
   if(ArraySize(legacy.engine.strategy.history)<1) return false;
   AZSimpleNativeRowShape(legacy.engine.feed.m5,profile.binding.symbol,true);
   AZSimpleNativeRowShape(legacy.engine.feed.h1,profile.binding.symbol,true);
   AZSimpleNativeRowShape(legacy.engine.strategy.history,profile.binding.symbol,true);
   if(!AZSimpleStateEncode(legacy,bytes,e) || !AZSimpleStateDecode(bytes,profile.binding,decoded,e) ||
      !AZSimpleStateEncode(decoded,again,e) || !AZBinaryDigest(bytes,first) || !AZBinaryDigest(again,second) || first!=second ||
      !AZSimpleRowsExact(decoded.engine.feed.m5,legacy.engine.feed.m5) ||
      !AZSimpleRowsExact(decoded.engine.feed.h1,legacy.engine.feed.h1) ||
      !AZSimpleRowsExact(decoded.engine.strategy.history,legacy.engine.strategy.history)) return false;
   CAZFixtureRates rates; AZFixtureSource(rates);
   AZSimpleNativeRowShape(rates.five,profile.binding.symbol,true); AZSimpleNativeRowShape(rates.hour,profile.binding.symbol,true);
   CAZSimpleMarket resumed; AZSetup setups[]; AZHealth health;
   if(!resumed.Configure(profile,GetPointer(rates),e) || !resumed.Restore(decoded,e)) return false;
   int expected=decoded.m5_cursor;
   for(int step=0;step<255 && decoded.m5_cursor<ArraySize(decoded.pending_m5);step++)
   {
      if(!resumed.Poll(decoded,setups,health,e) || ArraySize(setups)!=0 || decoded.m5_cursor!=++expected) return false;
      decoded.generation++; if(!resumed.Committed(decoded,e)) return false;
   }
   if(decoded.m5_cursor!=ArraySize(decoded.pending_m5) || !resumed.Poll(decoded,setups,health,e) || ArraySize(setups)!=0) return false;
   rates.observation.monotonic_ms+=2000;
   if(!resumed.Poll(decoded,setups,health,e) || ArraySize(setups)!=0 || !resumed.Checkpoint(decoded,e) ||
      !AZSimpleRowsExact(decoded.engine.feed.m5,legacy.engine.feed.m5) ||
      !AZSimpleRowsExact(decoded.engine.feed.h1,legacy.engine.feed.h1)) return false;
   AZSetup replay; replay.inversion_time=legacy.engine.strategy.history[0].utc_close.value;
   return !resumed.CanExecute(replay,rates.observation.server_epoch,legacy.startup_cutoff);
}
bool AZSimpleBatchCodecWithinBudget(AZError &error,long &encode_us)
{
   // Exact real batch captured in the native allocation A/B: fixed fixture
   // identity keeps the independent pre-fix generation2 byte oracle stable.
   AZSimpleProfile profile=AZSimpleMarketProfile();
   profile.binding.server="simple-market-1322c1175e3a479a8f05ec6774a20058";
   profile.spec.envelope.binding=profile.binding; profile.clock.envelope.binding=profile.binding;
   CAZFixtureRates rates; AZFixtureSource(rates); CAZSimpleMarket market; AZSimpleState state,decoded;
   AZSetup setups[]; AZHealth health; uchar bytes[],again[]; string digest;
   if(!market.Configure(profile,GetPointer(rates),error) || !market.Checkpoint(state,error) ||
      !market.Poll(state,setups,health,error)) return false;
   rates.observation.monotonic_ms+=2000;
   if(!market.Poll(state,setups,health,error) || ArraySize(state.engine.feed.m5)!=200 ||
      ArraySize(state.engine.feed.h1)!=100 || ArraySize(state.pending_m5)!=200 || ArraySize(state.pending_h1)!=100 ||
      state.m5_cursor!=1 || ArraySize(setups)!=0) return false;
   state.generation=2; ulong started=GetMicrosecondCount();
   bool encoded=AZSimpleStateEncode(state,bytes,error); encode_us=(long)(GetMicrosecondCount()-started);
   bool compatible=encoded && ArraySize(bytes)==180016 && AZBinaryDigest(bytes,digest) &&
      digest=="f18d6d73caf8a8cfc6f946d27fd5f78f067cc1ac9fd8efec3f7b7d81faaf89f5" &&
      AZSimpleStateDecode(bytes,profile.binding,decoded,error) && AZSimpleStateEncode(decoded,again,error) &&
      ArraySize(bytes)==ArraySize(again);
   for(int i=0;i<ArraySize(bytes) && compatible;i++) if(bytes[i]!=again[i]) compatible=false;
   Print("AZ03_SIMPLE_CODEC_BUDGET encode_us=",encode_us," budget_us=500000 bytes=",ArraySize(bytes)," compatible=",compatible);
   return compatible && encode_us<=500000;
}
// Binary equality catches changes to any parent, region, source time, ATR,
// protective geometry or nested strategy evidence, rather than selected fields.
bool AZSimpleSetupsExact(const AZSetup &left,const AZSetup &right)
{
   AZSetup a=left,b=right; CAZBinaryIO first,second; uchar x[],y[];
   if(!AZStateCodeAZSetup(first,a) || !AZStateCodeAZSetup(second,b) ||
      !first.Bytes(x) || !second.Bytes(y) || ArraySize(x)!=ArraySize(y)) return false;
   for(int i=0;i<ArraySize(x);i++) if(x[i]!=y[i]) return false;
   return true;
}
void AZSimpleSelectedBindingCases(const AZSetup &original,const AZBinding &binding)
{
   AZError e; bool preserved=true,rejected=true;
   for(int variant=0;variant<3;variant++)
   {
      AZSetup selected=original,before,emitted;
      if(variant<2)
      { selected.envelope.binding.server=variant==0 ? NULL : "";
         selected.envelope.binding.login=variant==0 ? NULL : "";
         selected.envelope.binding.magic=variant==0 ? NULL : ""; }
      else selected.envelope.binding=binding;
      before=selected;
      bool bound=AZSimpleBindSelectedSetup(selected,binding,emitted,e);
      preserved=preserved && bound && AZBindingSame(emitted.envelope.binding,binding) && AZSimpleSetupsExact(selected,before);
      emitted.envelope.binding=before.envelope.binding;
      preserved=preserved && AZSimpleSetupsExact(emitted,before);
   }
   AZAssert(preserved,"simple_selected_binding_preserves_all_original_setup_bytes");
   for(int field=0;field<5;field++)
   {
      AZSetup selected=original,before,emitted=original;
      selected.envelope.binding=binding;
      if(field==0) selected.envelope.binding.symbol="FOREIGN";
      if(field==1) selected.envelope.binding.server="foreign";
      if(field==2) selected.envelope.binding.login="2";
      if(field==3) selected.envelope.binding.magic="9912";
      if(field==4) selected.envelope.binding.symbol="";
      before=selected;
      rejected=rejected && !AZSimpleBindSelectedSetup(selected,binding,emitted,e) &&
         e.code=="simple_setup_binding" && AZSimpleSetupsExact(selected,before) && AZSimpleSetupsExact(emitted,original);
   }
   AZAssert(rejected,"simple_selected_binding_rejects_foreign_or_missing_identity");
}
// Exercise routine adoption through real Feed stabilization and real final
// setup output, then compare the same saved lifecycle under genuine restart.
void AZSimpleMapContinuityCases()
{
   AZSimpleProfile p=AZSimpleMarketProfile(); AZError e; AZSimpleState s;
   string name,expected[]; AZBar inputs[],hours[]; AZStrategyVector(0,name,inputs,hours,expected);
   CAZFixtureRates rates; rates.observation.connected=true; rates.observation.synchronized=true;
   long signal_close=inputs[17].server_close;
   rates.observation.server_epoch=inputs[17].server_open+1; rates.observation.monotonic_ms=10000;
   ArrayResize(rates.five,201);
   for(int i=0;i<183;i++) AZFixtureBar(rates.five[i],inputs[0].server_open-(183-i)*300,300);
   for(int i=0;i<18;i++) rates.five[183+i]=inputs[i];
   AZCopyBars(hours,rates.hour); int hn=ArraySize(rates.hour); ArrayResize(rates.hour,hn+1);
   AZFixtureBar(rates.hour[hn],hours[hn-1].server_close,3600);
   CAZSimpleMarket market; AZSetup setups[]; AZHealth health;
   bool ok=market.Configure(p,GetPointer(rates),e) && market.Checkpoint(s,e) && market.Poll(s,setups,health,e);
   rates.observation.monotonic_ms+=2000;
   ok=ok && market.Poll(s,setups,health,e);
   for(int i=0;i<200 && ok;i++)
   {
      s.generation++; ok=market.Committed(s,e);
      if(i<199) ok=ok && market.Poll(s,setups,health,e);
   }
   AZAssert(ok && s.m5_cursor==200,"simple_live_refresh_actual_feed_seed");
   if(!ok) return;
   AZSimpleState before_refresh=s,candidate=s;
   candidate.clock.rows[0].server_until+=600; candidate.clock.rows[0].utc_until+=600;
   ok=market.AdoptMap(candidate,e); candidate.generation++;
   ok=ok && market.Committed(candidate,e);
   ArrayResize(rates.five,202); AZFixtureBar(rates.five[201],signal_close,300);
   rates.observation.server_epoch=signal_close+1; rates.observation.monotonic_ms+=300000;
   ok=ok && market.Poll(candidate,setups,health,e) && !health.ready;
   rates.observation.server_epoch+=2; rates.observation.monotonic_ms+=2000;
   ok=ok && market.Poll(candidate,setups,health,e);
   bool executable=ok && ArraySize(setups)==1;
   if(executable) executable=market.CanExecute(setups[0],rates.observation.server_epoch,before_refresh.startup_cutoff) &&
      AZStrategySetupJSON(setups[0])==StringSubstr(expected[5],1,StringLen(expected[5])-2);
   AZAssert(executable,"simple_live_refresh_keeps_actual_fresh_setup_output");
   AZSetup emitted; if(executable) emitted=setups[0];
   AZAssert(executable && AZBindingSame(emitted.envelope.binding,p.binding) &&
      ArraySize(candidate.engine.strategy.selected)==1 &&
      candidate.engine.strategy.selected[0].envelope.binding.symbol==p.binding.symbol &&
      StringLen(candidate.engine.strategy.selected[0].envelope.binding.server)==0 &&
      StringLen(candidate.engine.strategy.selected[0].envelope.binding.login)==0 &&
      StringLen(candidate.engine.strategy.selected[0].envelope.binding.magic)==0,
      "simple_current_emission_bound_checkpoint_original_unchanged");
   AZSimpleSelectedBindingCases(emitted,p.binding);
   candidate.generation++; bool live_committed=ok && market.Committed(candidate,e);
   // The same future source close must remain suppressed for a real loaded
   // restart, even though replay executes its complete strategy lifecycle.
   CAZSimpleMarket restart; AZSimpleState restarted=before_refresh;
   bool restored=restart.Configure(p,GetPointer(rates),e) && restart.Restore(restarted,e) &&
      restart.Poll(restarted,setups,health,e) && !health.ready;
   rates.observation.monotonic_ms+=2000; rates.observation.server_epoch+=2;
   restored=restored && restart.Poll(restarted,setups,health,e);
   AZStrategyStages stages; AZDecision decisions[]; restart.Diagnostics(stages,decisions);
   AZAssert(restored && ArraySize(stages.final_setups)==1 && ArraySize(setups)==0 &&
      !restart.CanExecute(stages.final_setups[0],rates.observation.server_epoch,before_refresh.startup_cutoff),
      "simple_genuine_restart_still_blocks_same_fresh_replay");
   rates.fail_read=true;
   bool reconnected=live_committed && market.Poll(candidate,setups,health,e) && !health.ready;
   rates.fail_read=false; reconnected=reconnected && market.Poll(candidate,setups,health,e) && !health.ready;
   rates.observation.monotonic_ms+=2000; rates.observation.server_epoch+=2;
   reconnected=reconnected && market.Poll(candidate,setups,health,e) && health.ready;
   AZAssert(reconnected && executable && rates.observation.server_epoch-signal_close<=15 &&
      !market.CanExecute(emitted,rates.observation.server_epoch,before_refresh.startup_cutoff),
      "simple_genuine_reconnect_still_blocks_recent_prior_setup");
}
void AZSimpleMarketCases()
{
   AZError budget_error; long encode_us=0;
   AZAssert(AZSimpleBatchCodecWithinBudget(budget_error,encode_us),"simple_real_batch_codec_budget_preserves_bytes");
   AZSimpleMapContinuityCases();
   for(int f=0;f<AZ_STRATEGY_FIXTURE_COUNT;f++)
   { string name,want[],plain[],resumed[]; AZBar five[],hour[]; AZStrategyVector(f,name,five,hour,want);
      bool a=AZSimpleRunVector(f,false,plain),b=AZSimpleRunVector(f,true,resumed),same=a && b;
      for(int k=0;k<14 && same;k++) same=plain[k]==want[k] && resumed[k]==want[k];
      AZAssert(same,"simple_frozen_vector_"+name); }
   AZSimpleProfile p=AZSimpleMarketProfile(); AZError e; AZSimpleState s;
   CAZFixtureRates rates; AZFixtureSource(rates); CAZSimpleMarket market; AZSetup setups[]; AZHealth h;
   bool ok=market.Configure(p,GetPointer(rates),e) && market.Checkpoint(s,e);
   AZAssert(AZSimpleNativeBindingCases(p.binding) && ok && market.Poll(s,setups,h,e) && !h.ready,"simple_real_feed_stabilizes");
   rates.observation.monotonic_ms+=2000;
   ok=market.Poll(s,setups,h,e);
   AZAssert(ok && ArraySize(s.pending_m5)==200 && s.m5_cursor==1 && ArraySize(s.pending_h1)==100,
      "simple_real_feed_pending_batch_retained");
   AZAssert(s.engine.h1.context.observed_at<=s.last_strategy_close,"simple_h1_causal_cutoff");
   AZAssert(!market.Poll(s,setups,h,e) && e.code=="simple_commit_required","simple_uncommitted_poll_refused");
   s.generation++; ok=market.Committed(s,e);
   CAZSimpleMarket resumed; ok=ok && resumed.Configure(p,GetPointer(rates),e) && resumed.Restore(s,e);
   AZAssert(AZSimpleOffsetPendingRestart() && AZSimpleLegacyRowsRestart(p,s) && ok && resumed.Poll(s,setups,h,e) && s.m5_cursor==2 && ArraySize(setups)==0,
      "simple_pending_crash_resumes_without_replay_trade");
   AZSetup old; old.inversion_time="2026-01-06T01:00:00Z";
   AZAssert(!resumed.CanExecute(old,(long)D'2026.01.06 01:00:16',0),"simple_source_close_older_15_refused");
   AZSetup fresh; fresh.inversion_time="2026-01-06T04:05:00Z";
   AZAssert(market.CanExecute(fresh,(long)D'2026.01.06 04:05:15',s.startup_cutoff) &&
      !market.CanExecute(fresh,(long)D'2026.01.06 04:05:16',s.startup_cutoff),"simple_exact_source_age_boundary");
   AZBar protection[]; s.clock.rows[0].server_until=rates.observation.server_epoch-1;
   rates.observation.monotonic_ms+=2000;
   bool first_protect=resumed.ProtectionBars(s,protection,e);
   rates.observation.monotonic_ms+=2000;
   AZAssert(!first_protect && resumed.ProtectionBars(s,protection,e) && ArraySize(protection)>0 &&
      !protection[0].utc_close.present && protection[0].spread.value==.02,
      "simple_expired_map_raw_protection_no_invented_utc");
   bool context_ok=resumed.ProtectionBars(s,protection,e) && ArraySize(protection)>=7;
   for(int i=1;i<ArraySize(protection) && context_ok;i++)
      context_ok=protection[i].server_open==protection[i-1].server_close;
   AZAssert(context_ok,"simple_consecutive_raw_protection_retains_six_predecessors");
   s.clock=p.clock;
   s.generation++; AZAssert(resumed.Committed(s,e),"simple_pending_checkpoint_commit");
   AZClockMap original=s.clock; AZSimpleState bad=s; bad.clock.rows[0].offset_seconds=3600;
   bad.clock.rows[0].utc_from-=3600; bad.clock.rows[0].utc_until-=3600;
   AZAssert(!resumed.AdoptMap(bad,e) && e.code=="simple_map_binding","simple_conflicting_map_refused");
   bad=s; bad.clock.id="replacement"; AZAssert(!resumed.AdoptMap(bad,e) && e.code=="simple_map_identity","simple_map_identity_preserved");
   bad=s; bad.clock.rows[0].server_until+=600; bad.clock.rows[0].utc_until+=600;
   bool adopted=resumed.AdoptMap(bad,e); bad.generation++;
   AZAssert(adopted && resumed.Committed(bad,e) && bad.clock.id==original.id && bad.clock.map_version==original.map_version,
      "simple_same_identity_extension_validates_lifecycle");
   CAZFixtureRates large; AZFixtureSource(large); long now=large.observation.server_epoch;
   ArrayResize(large.five,256); ArrayResize(large.hour,128);
   for(int i=0;i<256;i++) AZFixtureBar(large.five[i],now-(255-i)*300,300);
   for(int i=0;i<128;i++) AZFixtureBar(large.hour[i],now-(127-i)*3600,3600);
   CAZSimpleMarket full; AZSimpleState batch,decoded; uchar bytes[];
   bool full_ok=full.Configure(p,GetPointer(large),e) && full.Checkpoint(batch,e) && full.Poll(batch,setups,h,e);
   large.observation.monotonic_ms+=2000; large.five[254].volume=7;
   full_ok=full_ok && full.Poll(batch,setups,h,e);
   AZAssert(full_ok && ArraySize(batch.pending_m5)==255 && ArraySize(batch.pending_h1)==127 && batch.m5_cursor==1 &&
      AZSimpleStateEncode(batch,bytes,e) && AZSimpleStateDecode(bytes,p.binding,decoded,e) && decoded.m5_cursor==1,
      "simple_real_255_127_batch_atomic_codec");
   AZAssert(full_ok && ArraySize(batch.engine.feed.volume_revisions)==1 && batch.pending_m5[254].volume==4 &&
      batch.engine.feed.volume_revisions[0].observed_volume==7 && !full.Committed(batch,e),
      "simple_volume_evidence_not_acknowledged_before_commit");
   batch.generation++; bool acked=full.Committed(batch,e); AZSimpleState after_ack=batch;
   acked=acked && full.Checkpoint(after_ack,e);
   AZAssert(acked && ArraySize(batch.engine.feed.volume_revisions)==1 && ArraySize(after_ack.engine.feed.volume_revisions)==0 &&
      after_ack.pending_m5[254].volume==4,"simple_volume_ack_only_after_commit_original_kept");
   CAZSimpleMarket crash; bool crash_ok=crash.Configure(p,GetPointer(large),e) && crash.Restore(decoded,e);
   AZAssert(crash_ok && crash.Poll(decoded,setups,h,e) && decoded.m5_cursor==2 && ArraySize(setups)==0,
      "simple_real_max_batch_midpoint_resume");
   CAZSimpleFixtureHttp http; CAZSimpleFixtureObservation observed; CAZSimpleClockCalendar caches;
   string reason; ok=caches.Configure(p,GetPointer(http),e); caches.SetObservationSource(GetPointer(observed));
   AZAssert(ok && !caches.Ready(observed.server,reason),"simple_absent_caches_block");
   caches.RefreshOne(false,true,true,e); caches.RefreshOne(true,false,true,e); caches.RefreshOne(true,true,false,e);
   AZAssert(http.calls==0,"simple_network_gated_exposure_intent_candidate");
   ok=caches.RefreshOne(true,true,true,e); AZAssert(ok && http.calls==1,"simple_one_request_first_turn");
   caches.RefreshOne(true,true,true,e); AZAssert(http.calls==1,"simple_network_backoff_prevents_busy_loop");
   observed.mono+=1000; observed.server++; http.server=observed.server; ok=caches.RefreshOne(true,true,true,e);
   AZAssert(ok && http.calls==2 && !caches.Ready(observed.server,reason),"simple_two_refs_calendar_missing_blocks");
   observed.mono+=1000; observed.server++; http.server=observed.server; ok=caches.RefreshOne(true,true,true,e);
   AZAssert(ok && http.calls==3 && caches.Ready(observed.server,reason),"simple_sourced_pair_and_calendar_ready");
   AZAssert(!caches.Ready(observed.server+601,reason),"simple_clock_expiry_blocks");
   AZSimpleState cached; caches.Export(cached,e);
   AZAssert(cached.clock.id==p.clock.id && cached.calendar.events[0].from_utc==(long)D'2026.01.06 01:03',
      "simple_parser_preserves_news_restriction");
   CAZSimpleClockCalendar conflict; http.conflict=true; http.calls=0;
   conflict.Configure(p,GetPointer(http),e); conflict.SetObservationSource(GetPointer(observed));
   conflict.RefreshOne(true,true,true,e); observed.mono+=1000; observed.server++; http.server=observed.server;
   AZAssert(!conflict.RefreshOne(true,true,true,e) && !conflict.Ready(observed.server,reason),"simple_conflicting_utc_refs_block");
   CAZSimpleClockCalendar failed; http.conflict=false; http.fail=false;
   failed.Configure(p,GetPointer(http),e); failed.SetObservationSource(GetPointer(observed));
   failed.RefreshOne(true,true,true,e); observed.mono+=1000; observed.server++; http.server=observed.server; failed.RefreshOne(true,true,true,e);
   observed.mono+=1000; observed.server++; http.server=observed.server; http.fail=true;
   AZAssert(!failed.RefreshOne(true,true,true,e) && !failed.Ready(observed.server,reason),"simple_news_source_failure_blocks");
   CAZSimpleEAHttp native; uchar body[]; AZHttpReply reply;
   AZAssert(!native.Request("GET","https://www.google.com/generate_204",body,3000,reply,e),"simple_harness_native_transport_disarmed");
}
#endif


