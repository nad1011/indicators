#ifndef AZ03_SIMPLE_CONTROLLER_CASES_MQH
#define AZ03_SIMPLE_CONTROLLER_CASES_MQH
#include "SimpleTradingCases.mqh"
#include "H1Cases.mqh"
#include "IfvgCases.mqh"
#include "StrategyExpectedVectors.mqh"
#include "Simple/Controller.mqh"
#include "Simple/Panel.mqh"
// Removing default-off, cached status, one-second reconcile throttling, or the
// real save-before-advance boundary must break these end-to-end disk fixtures.
class CAZSimpleControllerFixtureTime : public CAZSimpleControllerTime
{
public:
   ulong now;
   CAZSimpleControllerFixtureTime() { now=10000; }
   virtual ulong Milliseconds() { return now; }
};
class CAZSimpleControllerFixtureObservation : public CAZSimpleClockObservation
{
public:
   long server; ulong mono;
   CAZSimpleControllerFixtureObservation() { server=0; mono=10000; }
   virtual bool Observe(const string symbol,long &quote_msc,ulong &monotonic_ms)
   { quote_msc=server*1000; monotonic_ms=mono; return server>0; }
};
class CAZSimpleControllerFixtureHttp : public IAZHttp
{
public:
   int calls;
   CAZSimpleControllerFixtureHttp() { calls=0; }
   virtual bool Request(const string method,const string endpoint,const uchar &body[],const int timeout_ms,AZHttpReply &reply,AZError &e)
   { calls++; return AZFail(e,"fixture_http_unavailable","isolated network unavailable"); }
};
bool AZSimpleControllerMarker(const AZBinding &binding,AZError &e)
{
   if(!MQLInfoInteger(MQL_TESTER)) return false;
   string home; if(!AZStorageDirectory("AZ03-T/"+AZ03_RUN_NONCE+"/",binding,home,e)) return false;
   int marker=FileOpen(home+"owner.bin",FILE_BIN|FILE_COMMON|FILE_WRITE);
   if(marker==INVALID_HANDLE) return false; FileWriteInteger(marker,71); FileClose(marker); return true;
}
class CAZSimpleControllerFixtureFile : public CAZSimpleFile
{
public:
   int writes; bool fail;
   CAZSimpleControllerFixtureFile() { writes=0; fail=false; }
   virtual bool Write(const string path,const uchar &bytes[])
   { writes++; return !fail && CAZSimpleFile::Write(path,bytes); }
   virtual bool Replace(const string a,const string b)
   { return !fail && CAZSimpleFile::Replace(a,b); }
};
class CAZSimpleControllerFixtureBroker : public CAZSimpleTradingFixtureBroker
{
public:
   int reads; long required_source; bool market_committed;
   CAZSimpleControllerFixtureBroker() { reads=0; required_source=0; market_committed=false; }
   virtual bool Snapshot(AZAccountSnapshot &a,AZError &e)
   { reads++; return CAZFakeBroker::Snapshot(a,e); }
   virtual bool Send(const MqlTradeRequest &r,MqlTradeResult &v,AZError &e)
   {
      CAZSimpleFile file; uchar bytes[]; AZSimpleState disk;
      market_committed=file.Read(home+"state.bin",bytes) && AZSimpleStateDecode(bytes,account.envelope.binding,disk,e) &&
         disk.last_strategy_close==required_source && disk.engine.strategy.opening.last_close==required_source &&
         disk.m5_cursor>0 && disk.m5_cursor<=ArraySize(disk.pending_m5) &&
         AZH1Epoch(disk.pending_m5[disk.m5_cursor-1].utc_close.value)==required_source;
      return CAZSimpleTradingFixtureBroker::Send(r,v,e);
   }
};
void AZSimpleControllerExpire(AZSimpleProfile &p,const long now)
{
   p.current_checked_server=now-600; p.current_checked_utc=p.current_checked_server-p.current_offset_seconds;
   p.current_expires_server=now-1;
}
bool AZSimpleControllerSeed(CAZSimpleStore &store,AZSimpleProfile &p,AZSimpleState &s,CAZFixtureRates &rates,AZError &e)
{
   bool found=false; AZSimpleState loaded; uchar bytes[]; CAZSimpleFile file; CAZSimpleMarket market;
   CAZSimpleClockCalendar clock;
   bool ok=AZSimpleControllerMarker(p.binding,e) && store.SetRoot("AZ03-T/"+AZ03_RUN_NONCE+"/",e) && store.Acquire(p.binding,e) &&
      store.Load(loaded,found,e) && !found && AZSimpleProfileEncode(p,bytes,e) &&
      file.Write(store.Directory()+"profile.bin",bytes) && market.Configure(p,GetPointer(rates),e) &&
      market.Checkpoint(s,e) && clock.Configure(p,NULL,e) && clock.Export(s,e) && store.Save(s,e);
   store.Release(); return ok;
}
void AZSimpleControllerNetworkCases()
{
   for(int mode=0;mode<5;mode++)
   {
      AZError e; CAZSimpleControllerFixtureBroker b; AZSimpleProfile p; AZSimpleState s; AZSetup setup;
      AZSimpleTradingReviewBinding(b,p,s,setup,IntegerToString(93210+mode));
      AZSimpleControllerExpire(p,b.account.server_epoch);
      if(mode==1)
      { ArrayResize(b.account.orders,1); b.account.orders[0].ticket="991"; b.account.orders[0].symbol="FOREIGN"; b.account.orders[0].lots=1; }
      if(mode==2)
      {
         ArrayResize(s.engine.intents,1); s.engine.intents[0].id="imported-unknown";
         s.engine.intents[0].envelope.binding=p.binding; s.engine.intents[0].action="sltp";
         s.engine.intents[0].status="unknown"; s.engine.intents[0].position_id="998";
      }
      if(mode==3)
      {
         AZSimpleTradingReviewFill(b,p,s,setup,false,false);
         b.account.positions[0].magic="0"; b.history.orders[0].magic="0"; b.history.deals[0].magic="0";
         ArrayResize(s.engine.intents,0); ArrayResize(s.requests,0);
      }
      AZSealSnapshot(b.account,e); AZHistoryDigest(b.history,b.history.ledger_digest);
      CAZFixtureRates rates; rates.fail_read=true; CAZSimpleControllerFixtureHttp http;
      CAZSimpleControllerFixtureObservation observation; observation.server=b.account.server_epoch;
      CAZSimpleControllerFixtureTime time; CAZSimpleControllerFixtureFile file; CAZSimpleStore store(GetPointer(file));
      bool seeded=AZSimpleControllerSeed(store,p,s,rates,e); CAZSimpleController c;
      c.Dependencies(p.binding,GetPointer(store),GetPointer(rates),GetPointer(b),GetPointer(http),GetPointer(observation),GetPointer(time));
      bool initialized=seeded && c.Init("profile.bin",e); AZSimpleStatus status;
      AZAssert(initialized,"simple_controller_network_genuine_seed_"+IntegerToString(mode));
      c.ToggleEntries(); file.fail=mode==4;
      c.Tick(); int before=http.calls; c.Timer(); c.Status(status);
      AZAssert(http.calls==before+((mode==0 || mode==4) ? 1 : 0),
         mode==0 ? "simple_controller_tick_cannot_starve_eligible_timer_http" :
         (mode==1 ? "simple_controller_foreign_pending_defers_http" :
         (mode==2 ? "simple_controller_unknown_intent_defers_http" :
         (mode==3 ? "simple_controller_foreign_position_defers_http" : "simple_controller_cache_invalidation_reaches_real_save_fault"))));
      if(mode==0)
      {
         AZAssert(status.entries_enabled && !status.ready,"simple_controller_http_failure_is_wait_without_reconfirmation");
         // Each eligible timer must progress despite preceding ticks; Clock's
         // genuine failed-request backoff bounds calls to one per 30 seconds.
         for(int turn=0;turn<2;turn++)
         { time.now+=30000; observation.mono+=30000; c.Tick(); before=http.calls; c.Timer();
            AZAssert(http.calls==before+1,"simple_controller_repeated_tick_timer_refresh_progress_"+IntegerToString(turn)); }
      }
      if(mode==4)
      { file.fail=false; c.ToggleEntries(); c.Status(status);
         AZAssert(!status.entries_enabled && !status.ready && b.sends==0,"simple_controller_real_save_failure_latches_off_after_disk_recovers"); }
      c.Shutdown();
   }
}
// Real Tick->Timer sequence inside the one-second reconcile throttle. Removing
// Refresh's fresh inventory read must permit HTTP in modes 0/1 and 2/3.
void AZSimpleControllerFreshInventoryCases()
{
   for(int mode=0;mode<4;mode++)
   {
      AZError e; CAZSimpleControllerFixtureBroker b; AZSimpleProfile p; AZSimpleState s; AZSetup setup;
      AZSimpleTradingReviewBinding(b,p,s,setup,IntegerToString(93250+mode));
      AZSimpleControllerExpire(p,b.account.server_epoch);
      CAZFixtureRates rates; rates.fail_read=mode<2;
      rates.observation.connected=true; rates.observation.synchronized=true;
      rates.observation.server_epoch=b.account.server_epoch; rates.observation.monotonic_ms=10000;
      if(mode>=2)
      {
         ArrayResize(rates.five,8);
         for(int i=0;i<8;i++) AZFixtureBar(rates.five[i],b.account.server_epoch-(7-i)*300,300);
      }
      CAZSimpleControllerFixtureHttp http; CAZSimpleControllerFixtureObservation observation;
      observation.server=b.account.server_epoch;
      CAZSimpleControllerFixtureTime time; CAZSimpleStore store; CAZSimpleController c;
      bool ok=AZSimpleControllerSeed(store,p,s,rates,e);
      c.Dependencies(p.binding,GetPointer(store),GetPointer(rates),GetPointer(b),GetPointer(http),GetPointer(observation),GetPointer(time));
      ok=ok && c.Init("profile.bin",e); c.ToggleEntries(); c.Tick();
      // For modes 2/3 the second Tick sees genuine stable protection bars and
      // commits a flat reconciliation immediately before the failed Timer read.
      if(mode>=2) { time.now+=2000; rates.observation.monotonic_ms+=2000; c.Tick(); }
      AZSimpleStatus status; c.Status(status);
      AZAssert(ok && status.entries_enabled && (mode<2 || status.protection_ok) && http.calls==0 && b.reads>0,
         "simple_controller_fresh_inventory_prior_flat_tick_"+IntegerToString(mode));
      if(mode==0)
      { ArrayResize(b.account.positions,1); b.account.positions[0].ticket="995";
        b.account.positions[0].identifier="996"; b.account.positions[0].symbol="FOREIGN"; b.account.positions[0].magic="0";
        b.account.positions[0].direction="long"; b.account.positions[0].lots=1; b.account.positions[0].entry=1000;
        b.account.positions[0].quote_error.code="fixture_foreign_quote";
        b.account.positions[0].spec_error.code="fixture_foreign_spec";
        b.account.positions[0].valuation_error.code="fixture_foreign_valuation"; }
      if(mode==1)
      { ArrayResize(b.account.orders,1); b.account.orders[0].ticket="997"; b.account.orders[0].symbol="FOREIGN"; b.account.orders[0].lots=1; }
      if(mode==2) b.fail_snapshot=true;
      if(mode==3) b.account.complete=false;
      if(mode<2) AZSealSnapshot(b.account,e);
      bool exposed_valid=mode>=2 || AZSnapshotValid(b.account,e);
      int before=b.reads; c.Timer(); c.Status(status);
      AZAssert(exposed_valid && http.calls==0 && b.sends==0 && b.reads>before,
         "simple_controller_same_turn_inventory_blocks_http_"+IntegerToString(mode));
      // Recover within the SAME reconcile interval: no button or elapsed
      // one-second reconciliation is required for a new genuine flat snapshot.
      b.fail_snapshot=false; b.account.complete=true;
      ArrayResize(b.account.positions,0); ArrayResize(b.account.orders,0); AZSealSnapshot(b.account,e);
      before=b.reads; c.Timer(); c.Status(status);
      AZAssert(http.calls==1 && b.sends==0 && b.reads>before && status.entries_enabled,
         "simple_controller_fresh_flat_recovers_http_without_reconfirmation_"+IntegerToString(mode));
      c.Shutdown();
   }
}
void AZSimpleControllerProtectionCases()
{
   AZError e; CAZSimpleControllerFixtureBroker b; AZSimpleProfile p; AZSimpleState s; AZSetup setup;
   AZSimpleTradingReviewBinding(b,p,s,setup,"93220"); AZSimpleTradingReviewFill(b,p,s,setup,false,false);
   // Genuine fill precedes all management bars; no forced managed_close/earned.
   b.account.server_epoch+=2400; b.account.quote.server_epoch=b.account.server_epoch; b.history.until_server=b.account.server_epoch;
   ArrayResize(s.engine.intents,2); AZIntent unknown; unknown.envelope.binding=p.binding; unknown.id="other-ticket-unknown";
   unknown.action="sltp"; unknown.status="unknown"; unknown.position_id="998"; s.engine.intents[1]=unknown;
   AZSimpleControllerExpire(p,b.account.server_epoch);
   CAZFixtureRates rates; AZBar bars[];
   // Use actual same immutable completed bars twice. Earlier bars earn >1R;
   // the last bar supplies a real sweep/rejection, without forcing BE state.
   ArrayResize(bars,8);
   for(int i=0;i<8;i++)
   { AZFixtureBar(bars[i],b.account.server_epoch-(7-i)*300,300);
      bars[i].open=1058; bars[i].high=1060; bars[i].low=1055; bars[i].close=1059; }
   bars[6].high=1061; bars[6].open=1060; bars[6].close=1058;
   AZCopyBars(bars,rates.five); rates.observation.connected=true; rates.observation.synchronized=true;
   rates.observation.server_epoch=b.account.server_epoch; rates.observation.monotonic_ms=10000;
   b.account.quote.bid=1058; b.account.quote.ask=1059; b.account.positions[0].quote=b.account.quote;
   b.account.entry_ready=false; b.account.entry_error.code="fixture_entry_economics_missing";
   AZSealSnapshot(b.account,e); AZHistoryDigest(b.history,b.history.ledger_digest);
   CAZSimpleControllerFixtureHttp http; CAZSimpleControllerFixtureObservation observation; observation.server=b.account.server_epoch;
   CAZSimpleControllerFixtureTime time; CAZSimpleStore store;
   bool seeded=AZSimpleControllerSeed(store,p,s,rates,e); CAZSimpleController c;
   c.Dependencies(p.binding,GetPointer(store),GetPointer(rates),GetPointer(b),GetPointer(http),GetPointer(observation),GetPointer(time));
   AZAssert(seeded && c.Init("profile.bin",e),"simple_controller_known_fill_unknown_other_ticket_seed"); b.home=store.Directory();
   c.Timer(); time.now+=2000; rates.observation.monotonic_ms+=2000; c.Timer();
   AZSimpleStatus status; c.Status(status); c.Snapshot(s);
   AZAssert(!status.entries_enabled && b.sends==1 && b.sent.action==TRADE_ACTION_SLTP && b.sent.sl==1000 &&
      b.sent.tp==1112.5 && b.sent.position==882 && b.durable,
      "simple_controller_pause_expired_cache_unknown_other_ticket_still_real_liquidity_be");
   AZAssert(http.calls==0 && ArraySize(s.engine.positions)==1 && s.engine.positions[0].prior_above_one,
      "simple_controller_protection_before_network_and_unforced_earned_state");
   time.now+=1000; rates.observation.monotonic_ms+=1000; c.Timer();
   AZAssert(b.sends==1,"simple_controller_unknown_be_never_resends"); c.Shutdown();
}
void AZSimpleControllerFeedCase(const int mode)
{
   AZError e; CAZSimpleControllerFixtureBroker b; AZSimpleProfile p; AZSimpleState s; AZSetup ignored;
   AZSimpleTradingReviewBinding(b,p,s,ignored,IntegerToString(93230+mode));
   string name,expected[]; AZBar inputs[],hours[]; AZStrategyVector(0,name,inputs,hours,expected);
   long source_close=inputs[17].server_close,initial=inputs[17].server_open+1;
   p.clock=AZFixtureClock(); p.clock.envelope.binding=p.binding; p.spec.tick_size=.1; p.spec.tick_value=10;
   p.economics[0].spec=p.spec; b.account.economics[0].spec=p.spec; b.dollars_per_point=100;
   p.current_checked_server=initial; p.current_checked_utc=initial; p.current_expires_server=initial+600; p.current_offset_seconds=0;
   p.calendar_checked_utc=initial; p.calendar.from_utc=initial-86400; p.calendar.until_utc=initial+86400; ArrayResize(p.calendar.events,0);
   b.account.server_epoch=initial; b.account.quote.server_epoch=initial; b.account.quote.bid=102; b.account.quote.ask=103;
   b.account.observed_msc=(long)GetTickCount64(); b.history.until_server=initial;
   AZSealSnapshot(b.account,e); AZHistoryDigest(b.history,b.history.ledger_digest);
   CAZFixtureRates rates; rates.observation.connected=true; rates.observation.synchronized=true;
   rates.observation.server_epoch=initial; rates.observation.monotonic_ms=10000;
   ArrayResize(rates.five,201);
   for(int i=0;i<183;i++) AZFixtureBar(rates.five[i],inputs[0].server_open-(183-i)*300,300);
   for(int i=0;i<18;i++) rates.five[183+i]=inputs[i];
   AZCopyBars(hours,rates.hour); int hn=ArraySize(rates.hour); ArrayResize(rates.hour,hn+1);
   AZFixtureBar(rates.hour[hn],hours[hn-1].server_close,3600);
   CAZSimpleControllerFixtureHttp http; CAZSimpleControllerFixtureObservation observation; observation.server=initial;
   CAZSimpleControllerFixtureTime time; CAZSimpleControllerFixtureFile file; CAZSimpleStore store(GetPointer(file));
   bool seeded=AZSimpleControllerSeed(store,p,s,rates,e); CAZSimpleController c;
   c.Dependencies(p.binding,GetPointer(store),GetPointer(rates),GetPointer(b),GetPointer(http),GetPointer(observation),GetPointer(time));
   bool ok=seeded && c.Init("profile.bin",e); b.home=store.Directory(); b.required_source=source_close;
   if(mode>0) c.ToggleEntries();
   c.Timer(); time.now+=2000; rates.observation.monotonic_ms+=2000; c.Timer();
   for(int i=0;i<199;i++) { time.now+=200; c.Timer(); }
   c.Snapshot(s);
   AZAssert(ok && s.m5_cursor==200 && ArraySize(s.engine.feed.m5)==200 && ArraySize(s.engine.feed.h1)==100 && b.sends==0,
      "simple_controller_genuine_fixed_m5_h1_warmup_no_replay_entries_"+IntegerToString(mode));
   ArrayResize(rates.five,202); AZFixtureBar(rates.five[201],source_close,300);
   rates.observation.server_epoch=source_close+1; rates.observation.monotonic_ms+=300000;
   b.account.server_epoch=source_close+1; b.account.quote.server_epoch=b.account.server_epoch; b.history.until_server=b.account.server_epoch;
   observation.server=b.account.server_epoch; AZSealSnapshot(b.account,e); AZHistoryDigest(b.history,b.history.ledger_digest);
   time.now+=300000; c.Tick(); int before=http.calls;
   rates.observation.server_epoch+=2; rates.observation.monotonic_ms+=2000; time.now+=2000;
   b.account.server_epoch+=2; b.account.quote.server_epoch=b.account.server_epoch; b.history.until_server=b.account.server_epoch;
   observation.server=b.account.server_epoch; AZSealSnapshot(b.account,e); AZHistoryDigest(b.history,b.history.ledger_digest);
   if(mode==2) file.fail=true;
   if(mode==0) c.Tick(); else c.Timer();
   c.Snapshot(s); AZSimpleStatus status; c.Status(status);
   if(mode==0)
   {
      AZAssert(s.last_strategy_close==source_close && http.calls==before && b.sends==0,
         "simple_controller_real_current_candidate_defers_http_even_paused");
      AZAssert(status.ready && !status.entries_enabled,"simple_controller_true_readiness_after_actual_feed_baseline_cache");
      // Tick just emitted and committed the actual Strategy output. An empty
      // subsequent Poll must not erase its still-actionable HTTP exclusion.
      c.Timer(); c.Status(status);
      AZAssert(http.calls==before && b.sends==0 && status.setup=="Mở cửa",
         "simple_controller_tick_emitted_candidate_blocks_next_empty_timer");
      // Keep the exact raw inputs, advance only observed quote/server time.
      // At source+15 it is still actionable; at source+16 refresh may resume.
      time.now+=12000; rates.observation.monotonic_ms+=12000;
      rates.observation.server_epoch=source_close+15; b.account.server_epoch=source_close+15;
      b.account.quote.server_epoch=b.account.server_epoch; b.history.until_server=b.account.server_epoch;
      observation.server=b.account.server_epoch; observation.mono+=12000;
      AZSealSnapshot(b.account,e); AZHistoryDigest(b.history,b.history.ledger_digest); c.Timer();
      AZAssert(http.calls==before && b.sends==0,"simple_controller_retained_candidate_blocks_http_through_15_seconds");
      time.now+=1000; rates.observation.monotonic_ms+=1000;
      rates.observation.server_epoch=source_close+16; b.account.server_epoch=source_close+16;
      b.account.quote.server_epoch=b.account.server_epoch; b.history.until_server=b.account.server_epoch;
      observation.server=b.account.server_epoch; observation.mono+=1000;
      AZSealSnapshot(b.account,e); AZHistoryDigest(b.history,b.history.ledger_digest); c.Timer();
      AZAssert(http.calls==before+1 && b.sends==0,"simple_controller_expired_tick_candidate_allows_idle_refresh");
   }
   else if(mode==1)
   {
      AZAssert(b.sends==1 && b.durable && b.market_committed && http.calls==before && ArraySize(s.engine.intents)==1 &&
         s.engine.intents[0].status=="unknown","simple_controller_actual_market_and_request_durable_before_unknown_send");
      time.now+=1000; c.Timer(); AZAssert(b.sends==1 && http.calls==before,"simple_controller_unknown_send_never_retries_or_networks");
   }
   else
   {
      file.fail=false; c.ToggleEntries(); c.Status(status);
      AZAssert(b.sends==0 && !status.entries_enabled && !status.ready && http.calls==before,
         "simple_controller_market_commit_failure_blocks_candidate_and_latches_off");
   }
   // A chart period change reinitializes the same genuine saved lifecycle;
   // Controller has no chart-period parameter and Feed always uses M5/H1.
   AZSimpleState committed; uchar bytes[]; CAZSimpleFile reader;
   bool decoded=reader.Read(store.Directory()+"state.bin",bytes) && AZSimpleStateDecode(bytes,p.binding,committed,e);
   long prior_close=committed.last_strategy_close; c.ToggleEntries(); c.Shutdown(); ok=c.Init("profile.bin",e);
   c.Status(status); c.Snapshot(s);
   AZAssert(decoded && ok && !status.entries_enabled && s.last_strategy_close==prior_close && s.engine.feed.symbol==p.binding.symbol &&
      s.engine.feed.m5[0].timeframe=="M5" && s.engine.feed.h1[0].timeframe=="H1",
      "simple_controller_chart_reinit_retains_fixed_periods_and_revokes_toggle_"+IntegerToString(mode)); c.Shutdown();
}
void AZSimpleControllerCases()
{
   AZError e; CAZSimpleControllerFixtureBroker b; AZSimpleProfile p; AZSimpleState s,disk; AZSetup setup;
   AZSimpleTradingReviewBinding(b,p,s,setup,"93201");
   CAZFixtureRates rates; rates.fail_read=true; CAZSimpleControllerFixtureHttp http;
   CAZSimpleControllerFixtureObservation observation; observation.server=b.account.server_epoch;
   CAZSimpleControllerFixtureTime time; CAZSimpleControllerFixtureFile file; CAZSimpleStore store(GetPointer(file));
   AZAssert(AZSimpleControllerSeed(store,p,s,rates,e),"simple_controller_real_profile_and_lifecycle_seed");
   CAZSimpleController c;
   c.Dependencies(p.binding,GetPointer(store),GetPointer(rates),GetPointer(b),GetPointer(http),GetPointer(observation),GetPointer(time));
   AZSimpleStatus status;
   AZAssert(c.Init("profile.bin",e),"simple_controller_genuine_init"); c.Status(status);
   AZAssert(!status.entries_enabled && !status.ready && b.sends==0,"simple_controller_attach_always_disabled_waiting_feed");
   c.ToggleEntries(); c.Status(status);
   AZAssert(status.entries_enabled && !status.ready && b.sends==0,"simple_controller_explicit_enable_retained_during_wait");
   c.Timer(); c.Status(status);
   AZAssert(status.entries_enabled && !status.ready && status.reason!="" && b.sends==0,"simple_controller_feed_wait_does_not_demand_reconfirmation");
   int writes=file.writes,reads=b.reads; c.Snapshot(disk); long generation=disk.generation;
   c.Tick(); c.Tick(); c.Status(status); c.Snapshot(disk);
   AZAssert(file.writes==writes && b.reads==reads && disk.generation==generation,"simple_controller_quote_tick_no_history_or_idle_checkpoint");
   time.now+=1000; c.Timer(); c.Snapshot(disk);
   AZAssert(file.writes==writes && disk.generation==generation,"simple_controller_idle_timer_no_checkpoint_serialization");
   c.ToggleEntries(); c.Status(status);
   AZAssert(!status.entries_enabled && b.sends==0,"simple_controller_pause_explicit");
   CAZSimpleStore duplicate_store; duplicate_store.SetRoot("AZ03-T/"+AZ03_RUN_NONCE+"/",e);
   CAZSimpleController duplicate;
   duplicate.Dependencies(p.binding,GetPointer(duplicate_store),GetPointer(rates),GetPointer(b),GetPointer(http),GetPointer(observation),GetPointer(time));
   AZAssert(!duplicate.Init("profile.bin",e),"simple_controller_duplicate_owner_refused"); duplicate.Status(status);
   AZAssert(!status.ready && !status.entries_enabled && status.reason!="","simple_controller_duplicate_owner_readable_reason");
   duplicate.Shutdown(); c.ToggleEntries(); c.Shutdown(); c.Status(status);
   AZAssert(!status.entries_enabled && !status.ready,"simple_controller_shutdown_revokes_session_toggle");
   AZAssert(c.Init("profile.bin",e),"simple_controller_saved_restart_loads_real_lifecycle"); c.Status(status);
   AZAssert(!status.entries_enabled && b.sends==0,"simple_controller_restart_always_disabled");
   c.Shutdown();
   // A corrupt committed disk state must never produce a green panel or sends.
   uchar corrupt[]; ArrayResize(corrupt,3); corrupt[0]=1; file.Write(store.Directory()+"state.bin",corrupt);
   AZAssert(!c.Init("profile.bin",e),"simple_controller_real_corrupt_state_refused"); c.ToggleEntries(); c.Status(status);
   AZAssert(!status.entries_enabled && !status.ready && status.reason!="" && b.sends==0,"simple_controller_corruption_latched_readable_pause"); c.Shutdown();
   // A missing profile is a retained visible Init failure, never fake readiness.
   AZSimpleTradingReviewBinding(b,p,s,setup,"93202");
   AZAssert(AZSimpleControllerMarker(p.binding,e),"simple_controller_missing_profile_fixture_marker");
   store.SetRoot("AZ03-T/"+AZ03_RUN_NONCE+"/",e);
   c.Dependencies(p.binding,GetPointer(store),GetPointer(rates),GetPointer(b),GetPointer(http),GetPointer(observation),GetPointer(time));
   AZAssert(!c.Init("missing.bin",e),"simple_controller_missing_profile_refused"); c.Status(status);
   AZAssert(!status.entries_enabled && !status.ready && status.reason!="","simple_controller_missing_profile_visible_reason"); c.Shutdown();
   // Panel text is pure and can be verified without chart runtime/UI effects.
   AZSimpleStatus paused; paused.reason="Đang chờ dữ liệu M5/H1";
   string text=AZSimplePanelText(paused);
   AZAssert(StringFind(text,"TẠM DỪNG")>=0 && StringFind(text,paused.reason)>=0,"simple_controller_panel_pause_reason_visible");
   paused.entries_enabled=true; text=AZSimplePanelText(paused);
   AZAssert(StringFind(text,"CHỜ")>=0,"simple_controller_panel_wait_not_false_running");
   paused.ready=true; text=AZSimplePanelText(paused);
   AZAssert(StringFind(text,"ĐANG CHẠY")>=0,"simple_controller_panel_running_requires_actual_ready");
   AZSimpleControllerNetworkCases();
   AZSimpleControllerFreshInventoryCases();
   AZSimpleControllerProtectionCases();
   for(int mode=0;mode<3;mode++) AZSimpleControllerFeedCase(mode);
}
#endif
