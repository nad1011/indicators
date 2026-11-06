#ifndef AZ03_SIMPLE_SESSION_CASES_MQH
#define AZ03_SIMPLE_SESSION_CASES_MQH
#include "SimpleControllerCases.mqh"
// Reproduce the production rollover: genuine native bars have a 75-minute
// M5 gap, while three supplied nominal endpoints lack historical UTC coverage.
void AZSimpleSessionFixture(AZSimpleProfile &p,CAZFixtureRates &rates)
{
   const long reopen=(long)D'2026.01.06 04:05';
   AZClockRow left=p.clock.rows[0],right=left;
   left.server_until=(long)D'2026.01.06 02:56:04'; left.utc_until=left.server_until-7200;
   left.version="simple-current-v1"; left.provenance="cloudflare_trace+google_generate_204 current bracket";
   right.server_from=reopen+1; right.utc_from=right.server_from-7200;
   right.version=left.version; right.provenance=left.provenance;
   ArrayResize(p.clock.rows,2); p.clock.rows[0]=left; p.clock.rows[1]=right;
   p.current_checked_server=reopen+300; p.current_checked_utc=p.current_checked_server-7200;
   p.current_expires_server=p.current_checked_server+600;
   p.current_offset_seconds=7200;
   rates.observation.connected=true; rates.observation.synchronized=true;
   rates.observation.server_epoch=reopen+303; rates.observation.monotonic_ms=10000;
   ArrayResize(rates.five,202);
   for(int i=0;i<200;i++) AZFixtureBar(rates.five[i],reopen-4800-(199-i)*300,300);
   AZFixtureBar(rates.five[200],reopen,300); AZFixtureBar(rates.five[201],reopen+300,300);
   ArrayResize(rates.hour,103);
   for(int i=0;i<103;i++) AZFixtureBar(rates.hour[i],(long)D'2026.01.06 04:00'-(102-i)*3600,3600);
}
void AZSimpleSessionControllerCases()
{
   AZError e; CAZSimpleControllerFixtureBroker broker; AZSimpleProfile p; AZSimpleState state; AZSetup ignored;
   AZSimpleTradingReviewBinding(broker,p,state,ignored,"93301");
   // Sufficient explicitly mapped historical warmup; only the reopening gap
   // differs from the existing genuine account/controller fixture.
   p.clock.rows[0].server_from=(long)D'2025.12.01';
   p.clock.rows[0].utc_from=p.clock.rows[0].server_from-7200;
   p.clock.ny_rows[0].utc_from=(long)D'2025.12.01';
   CAZFixtureRates rates; AZSimpleSessionFixture(p,rates);
   broker.account.server_epoch=rates.observation.server_epoch;
   broker.account.quote.server_epoch=broker.account.server_epoch;
   broker.history.until_server=broker.account.server_epoch;
   AZSealSnapshot(broker.account,e); AZHistoryDigest(broker.history,broker.history.ledger_digest);
   CAZSimpleControllerFixtureHttp http; CAZSimpleControllerFixtureObservation observation;
   observation.server=broker.account.server_epoch;
   CAZSimpleControllerFixtureTime time; CAZSimpleStore store;
   bool ok=AZSimpleControllerSeed(store,p,state,rates,e); CAZSimpleController controller;
   controller.Dependencies(p.binding,GetPointer(store),GetPointer(rates),GetPointer(broker),
      GetPointer(http),GetPointer(observation),GetPointer(time));
   ok=ok && controller.Init("profile.bin",e);
   AZAssert(ok,"simple_session_controller_real_seed");
   controller.ToggleEntries();
   for(int turn=0;turn<400 && ok;turn++)
   {
      ulong step=turn==1 ? 2000 : 200; time.now+=step; rates.observation.monotonic_ms+=step; observation.mono+=step; controller.Timer();
      controller.Snapshot(state); if(state.last_strategy_close==(long)D'2026.01.06 02:10') break;
   }
   AZSimpleStatus status; controller.Status(status); controller.Snapshot(state);
   Print("AZ03_SESSION_REPLAY ready=",status.ready," cursor=",state.m5_cursor,"/",ArraySize(state.pending_m5),
      " reason=",status.reason," rows=",ArraySize(state.clock.rows));
   AZAssert(ok && status.ready && status.entries_enabled && state.reconciliation_phase=="ready" &&
      state.last_strategy_close==(long)D'2026.01.06 02:10' && ArraySize(state.clock.rows)==5,
      "simple_session_controller_recovers_three_endpoints_and_catches_up");
   AZAssert(broker.sends==0 && ArraySize(state.engine.intents)==0 &&
      state.startup_cutoff>=rates.observation.server_epoch && http.calls==0,
      "simple_session_recovery_suppresses_replay_without_extra_http");
   controller.Shutdown();
}
string AZSimpleSessionMapDigest(const AZClockMap &map)
{
   AZClockMap copy=map; CAZBinaryIO io; uchar bytes[]; string digest;
   if(!AZStateCodeAZClockMap(io,copy) || !io.Bytes(bytes) || !AZBinaryDigest(bytes,digest)) return "";
   return digest;
}
void AZSimpleSessionEndpointCases()
{
   AZSimpleProfile p=AZSimpleMarketProfile(); CAZFixtureRates rates;
   p.clock.rows[0].offset_seconds=7200;
   p.clock.rows[0].utc_from=p.clock.rows[0].server_from-7200;
   p.clock.rows[0].utc_until=p.clock.rows[0].server_until-7200;
   AZSimpleSessionFixture(p,rates);
   for(int i=0;i<ArraySize(rates.five);i++) rates.five[i].envelope.binding=p.binding;
   for(int i=0;i<ArraySize(rates.hour);i++) rates.hour[i].envelope.binding=p.binding;
   AZSimpleState original; original.binding=p.binding; original.clock=p.clock;
   original.current_checked_server=p.current_checked_server; original.current_checked_utc=p.current_checked_utc;
   original.current_expires_server=p.current_expires_server; original.current_offset_seconds=7200;
   original.utc_source_a="cloudflare_trace"; original.utc_source_b="google_generate_204";
   AZBar five_before[],hour_before[]; AZCopyBars(rates.five,five_before); AZCopyBars(rates.hour,hour_before);
   AZError e; int added; AZSimpleState candidate=original;
   bool ok=AZSimpleRecoverSessionEndpoints(candidate,rates.five,rates.hour,rates.observation,added,e);
   AZAssert(ok && added==3 && ArraySize(candidate.clock.rows)==5,"simple_session_exact_three_native_points");
   datetime utc; bool singleton=ok;
   for(int i=2;i<ArraySize(candidate.clock.rows);i++)
      singleton=singleton && candidate.clock.rows[i].server_until-candidate.clock.rows[i].server_from==1 &&
         StringFind(candidate.clock.rows[i].provenance,"Operator-approved unchanged-offset assumption")>=0;
   AZClockMap retained=candidate.clock; ArrayResize(retained.rows,2);
   AZAssert(singleton && AZSimpleSessionMapDigest(retained)==AZSimpleSessionMapDigest(original.clock) &&
      AZSimpleRowsExact(rates.five,five_before) && AZSimpleRowsExact(rates.hour,hour_before),
      "simple_session_preserves_all_existing_map_and_raw_bytes");
   AZAssert(!AZMapTime((long)D'2026.01.06 03:30:01',candidate.clock,utc,e),
      "simple_session_never_maps_unobserved_gap_interval");
   string digest=AZSimpleSessionMapDigest(candidate.clock);
   AZAssert(AZSimpleRecoverSessionEndpoints(candidate,rates.five,rates.hour,rates.observation,added,e) && added==0 &&
      digest==AZSimpleSessionMapDigest(candidate.clock),"simple_session_recovery_idempotent");
   for(int mode=0;mode<8;mode++)
   {
      candidate=original; AZRateObservation observed=rates.observation; AZBar five[],hour[];
      AZCopyBars(rates.five,five); AZCopyBars(rates.hour,hour);
      if(mode==0) { candidate.clock.rows[1].offset_seconds=3600;
         candidate.clock.rows[1].utc_from=candidate.clock.rows[1].server_from-3600;
         candidate.clock.rows[1].utc_until=candidate.clock.rows[1].server_until-3600; }
      if(mode==1) { candidate.clock.rows[0].server_until=candidate.clock.rows[1].server_from-6601;
         candidate.clock.rows[0].utc_until=candidate.clock.rows[0].server_until-7200; }
      if(mode==2) candidate.clock.rows[0].version="historical-only";
      if(mode==3) candidate.current_expires_server=observed.server_epoch;
      if(mode==4) candidate.utc_source_b="missing";
      if(mode==5) five[0].envelope.binding.magic="foreign";
      if(mode==6) five[0].server_close++;
      if(mode==7) observed.synchronized=false;
      digest=AZSimpleSessionMapDigest(candidate.clock);
      AZAssert(!AZSimpleRecoverSessionEndpoints(candidate,five,hour,observed,added,e) && added==0 &&
         digest==AZSimpleSessionMapDigest(candidate.clock),"simple_session_atomic_refusal_"+IntegerToString(mode));
   }
   candidate=original; candidate.clock.rows[0].server_until=candidate.clock.rows[1].server_from-6600;
   candidate.clock.rows[0].utc_until=candidate.clock.rows[0].server_until-7200;
   AZAssert(AZSimpleRecoverSessionEndpoints(candidate,rates.five,rates.hour,rates.observation,added,e) && added>0,
      "simple_session_exact_two_hour_observation_bound");
   candidate=original; ArrayResize(candidate.clock.rows,3);
   candidate.clock.rows[2].server_from=(long)D'2026.01.06 04:05';
   candidate.clock.rows[2].server_until=candidate.clock.rows[2].server_from+1;
   candidate.clock.rows[2].utc_from=candidate.clock.rows[2].server_from-7200;
   candidate.clock.rows[2].utc_until=candidate.clock.rows[2].utc_from+1;
   candidate.clock.rows[2].offset_seconds=7200; candidate.clock.rows[2].version="simple-session-endpoint-v1";
   candidate.clock.rows[2].provenance="previously approved endpoint singleton";
   AZAssert(AZSimpleRecoverSessionEndpoints(candidate,rates.five,rates.hour,rates.observation,added,e) && added==2,
      "simple_session_incremental_history_uses_original_live_brackets");
   AZClockMap denied=original.clock; AZClockRow point;
   long shift=4*86400;
   for(int i=0;i<ArraySize(denied.rows);i++)
   { denied.rows[i].server_from+=shift; denied.rows[i].server_until+=shift;
     denied.rows[i].utc_from+=shift; denied.rows[i].utc_until+=shift; }
   AZAssert(!AZSimpleSessionPoint((long)D'2026.01.06 04:05'+shift,denied,7200,point,e) &&
      e.code=="simple_clock_session_weekend","simple_session_weekend_refused");
   denied=original.clock; ArrayResize(denied.ny_rows,2);
   denied.ny_rows[0].utc_until=(long)D'2026.01.06 01:00'; denied.ny_rows[1]=denied.ny_rows[0];
   denied.ny_rows[1].utc_from=denied.ny_rows[0].utc_until; denied.ny_rows[1].utc_until=(long)D'2026.02.01';
   denied.ny_rows[1].offset_seconds=-14400;
   AZAssert(!AZSimpleSessionPoint((long)D'2026.01.06 04:05',denied,7200,point,e) &&
      e.code=="simple_clock_session_transition","simple_session_dated_ny_transition_refused");
   denied=original.clock; ArrayResize(denied.rows,3); denied.rows[2]=denied.rows[0];
   denied.rows[2].server_from=(long)D'2026.01.06 03:15'; denied.rows[2].server_until=denied.rows[2].server_from+1;
   denied.rows[2].offset_seconds=3600; denied.rows[2].utc_from=denied.rows[2].server_from-3600;
   denied.rows[2].utc_until=denied.rows[2].utc_from+1; denied.rows[2].version="dated-independent-point";
   AZAssert(!AZSimpleSessionPoint((long)D'2026.01.06 04:05',denied,7200,point,e) &&
      e.code=="simple_clock_session_conflict","simple_session_intervening_conflicting_evidence_refused");
}
void AZSimpleSessionRealSignalCase()
{
   AZError e; CAZSimpleControllerFixtureBroker b; AZSimpleProfile p; AZSimpleState state; AZSetup ignored;
   AZSimpleTradingReviewBinding(b,p,state,ignored,"93302");
   string name,want[]; AZBar inputs[],hours[]; AZStrategyVector(0,name,inputs,hours,want);
   long source=inputs[17].server_close,now=source+3;
   p.clock=AZFixtureClock(); p.clock.envelope.binding=p.binding;
   AZClockRow left=p.clock.rows[0],right=left;
   left.server_until=source; left.utc_until=source;
   left.version="simple-current-v1"; left.provenance="cloudflare_trace+google_generate_204 current bracket";
   right.server_from=source+1; right.utc_from=source+1; right.version=left.version; right.provenance=left.provenance;
   ArrayResize(p.clock.rows,2); p.clock.rows[0]=left; p.clock.rows[1]=right;
   p.spec.tick_size=.1; p.spec.tick_value=10; p.economics[0].spec=p.spec;
   b.account.economics[0].spec=p.spec; b.dollars_per_point=100;
   p.current_checked_server=source+2; p.current_checked_utc=source+2; p.current_expires_server=source+602;
   p.current_offset_seconds=0; p.calendar_checked_utc=now;
   p.calendar.from_utc=now-86400; p.calendar.until_utc=now+86400; ArrayResize(p.calendar.events,0);
   b.account.server_epoch=now; b.account.quote.server_epoch=now;
   b.account.quote.bid=102; b.account.quote.ask=103; b.history.until_server=now;
   AZSealSnapshot(b.account,e); AZHistoryDigest(b.history,b.history.ledger_digest);
   CAZFixtureRates rates; rates.observation.connected=true; rates.observation.synchronized=true;
   rates.observation.server_epoch=now; rates.observation.monotonic_ms=10000;
   ArrayResize(rates.five,202);
   for(int i=0;i<183;i++) AZFixtureBar(rates.five[i],inputs[0].server_open-(183-i)*300,300);
   for(int i=0;i<18;i++) rates.five[183+i]=inputs[i];
   AZFixtureBar(rates.five[201],source,300);
   AZCopyBars(hours,rates.hour); int n=ArraySize(rates.hour); ArrayResize(rates.hour,n+1);
   AZFixtureBar(rates.hour[n],hours[n-1].server_close,3600);
   CAZSimpleControllerFixtureHttp http; CAZSimpleControllerFixtureObservation observation;
   observation.server=now; CAZSimpleControllerFixtureTime time; CAZSimpleStore store;
   bool ok=AZSimpleControllerSeed(store,p,state,rates,e); CAZSimpleController controller;
   controller.Dependencies(p.binding,GetPointer(store),GetPointer(rates),GetPointer(b),
      GetPointer(http),GetPointer(observation),GetPointer(time));
   ok=ok && controller.Init("profile.bin",e); controller.ToggleEntries();
   for(int turn=0;turn<400 && ok;turn++)
   {
      ulong step=turn==1 ? 2000 : 200; time.now+=step; rates.observation.monotonic_ms+=step; controller.Timer();
      controller.Snapshot(state); if(state.last_strategy_close==source) break;
   }
   bool generated=ArraySize(state.engine.strategy.selected)==1;
   if(generated) generated=AZStrategySetupJSON(state.engine.strategy.selected[0])==StringSubstr(want[5],1,StringLen(want[5])-2);
   AZAssert(ok && state.last_strategy_close==source && generated,"simple_session_actual_strategy_candidate_generated_during_replay");
   AZAssert(generated && state.startup_cutoff>=now && b.sends==0 && ArraySize(state.engine.intents)==0,
      "simple_session_actual_recent_signal_never_sent_after_recovery");
   controller.Shutdown();
}
#endif
