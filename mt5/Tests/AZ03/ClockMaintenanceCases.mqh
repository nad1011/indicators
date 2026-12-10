#ifndef AZ03_CLOCK_MAINTENANCE_CASES_MQH
#define AZ03_CLOCK_MAINTENANCE_CASES_MQH
#include "Services/ClockEvidence.mqh"
AZClockMap AZClockExtensionFixture(const AZClockMap &original)
{
   AZClockMap map=original; int n=ArraySize(map.rows); ArrayResize(map.rows,n+1);
   AZClockRow row=map.rows[n-1]; row.server_from=row.server_until; row.utc_from=row.utc_until;
   row.server_until+=86400; row.utc_until+=86400; row.provenance="new independent fixture acquisition";
   map.rows[n]=row; map.server_until=row.server_until; map.evidence_id.value="fixture-extension-1"; return map;
}
string AZClockStateDigest(AZState &state)
{ CAZBinaryIO io; uchar bytes[]; string digest; return AZStateCodeAZState(io,state) && io.Bytes(bytes) && AZBinaryDigest(bytes,digest) ? digest : ""; }
void AZClockAppendBoundaryCases()
{
   AZError error; AZClockMap original=AZFixtureClock(),valid=AZClockExtensionFixture(original);
   for(int mode=0;mode<6;mode++)
   {
      AZClockMap changed=valid;
      if(mode==0) { changed.rows[1].offset_seconds=3600; changed.rows[1].utc_from-=3600; changed.rows[1].utc_until-=3600; }
      if(mode==1) { changed.rows[1].offset_seconds=-3600; changed.rows[1].server_from-=3600; changed.rows[1].server_until-=3600; changed.server_until-=3600; }
      if(mode==2) changed.rows[1].provenance="";
      if(mode==3) { ArrayResize(changed.ny_rows,4); changed.ny_rows[3]=changed.ny_rows[2]; changed.ny_rows[3].utc_from=changed.ny_rows[2].utc_until-1; changed.ny_rows[3].utc_until+=86400; }
      if(mode==4) ArrayResize(changed.rows,513);
      if(mode==5) ArrayResize(changed.ny_rows,2);
      AZAssert(!AZClockAppend(original,changed,error),"clock_extension_interval_boundary_rejected_"+IntegerToString(mode));
   }
   AZClockMap gap=valid; gap.rows[1].server_from+=7200; gap.rows[1].server_until+=7200;
   gap.rows[1].offset_seconds=3600; gap.rows[1].utc_from+=3600; gap.rows[1].utc_until+=3600; gap.server_until+=7200;
   datetime mapped=0; bool accepted=AZClockAppend(original,gap,error);
   AZAssert(accepted && !AZMapTime(original.server_until,gap,mapped,error),"clock_extension_explicit_gap_stays_unmapped");
   AZAssert(accepted && AZMapTime(gap.rows[1].server_from,gap,mapped,error) && (long)mapped==gap.rows[1].utc_from,"clock_extension_new_offset_requires_explicit_forward_evidence");
}
string AZClockConsumedDigest(const AZState &state)
{
   AZState copy=state; copy.strategy.map=AZFixtureClock(); CAZBinaryIO io; uchar bytes[]; string digest;
   bool ok=AZStateCodeAZFeedCheckpoint(io,copy.feed) && AZStateCodeAZStrategyCheckpoint(io,copy.strategy) &&
      AZStateCodeAZH1Checkpoint(io,copy.h1) && AZStateCodeAZLiquidityCheckpoint(io,copy.liquidity) &&
      AZStateCodeAZIfvgCheckpoint(io,copy.ifvg) && AZStateCodeAZOBCheckpoint(io,copy.order_block) && io.Long(copy.controller.last_strategy_close);
   for(int i=0;i<ArraySize(copy.consumed_regions);i++) ok=ok && AZStateCodeAZConsumedRegion(io,copy.consumed_regions[i]);
   for(int i=0;i<ArraySize(copy.attempts);i++) ok=ok && AZStateCodeAZAttempt(io,copy.attempts[i]);
   return ok && io.Bytes(bytes) && AZBinaryDigest(bytes,digest) ? digest : "";
}
void AZClockPopulatedControllerCases()
{
   for(int mode=0;mode<4;mode++)
   {
      AZError error; CAZExecutionBroker broker; CAZMutableState shared; AZSetup setup; AZReadiness ready;
      AZControllerFixture(broker,shared,setup,ready,IntegerToString(9811+mode)); broker.refresh_uptime=true; AZBinding b=shared.value.envelope.binding;
      AZState seeded; seeded.envelope.binding=b; seeded.controls.configuration=AZControllerConfiguration(broker,b); seeded.controls.configuration.confirmed=true;
      if(mode==3) seeded.controls.configuration.economics[0].valid_until=broker.account.server_epoch;
      CAZFixtureRates rates; AZFixtureSource(rates);
      for(int i=0;i<ArraySize(rates.five);i++) rates.five[i].envelope.binding=b;
      for(int i=0;i<ArraySize(rates.hour);i++) rates.hour[i].envelope.binding=b;
      CAZFeed feed; CAZStrategy strategy; AZBar five[],hours[]; AZHealth health;
      bool populated=feed.Configure(b.symbol,seeded.controls.configuration.clock,GetPointer(rates),error) &&
         AZFixtureReady(feed,rates,five,hours,health,error) && strategy.Init(broker.account.economics[0].spec,seeded.controls.configuration.clock,error);
      int used=0;
      for(int i=0;i<ArraySize(five) && populated;i++)
      {
         AZBar new_hours[]; int n=0;
         while(used<ArraySize(hours) && hours[used].server_close<=five[i].server_close)
         { ArrayResize(new_hours,n+1); new_hours[n++]=hours[used++]; }
         AZDecision decisions[]; AZSetup selected[]; populated=strategy.Step(five[i],new_hours,decisions,selected,error);
      }
      feed.Checkpoint(seeded); populated=populated && strategy.Save(seeded,error) && AZRegionConsume(setup,(datetime)(broker.account.server_epoch-300),seeded,error);
      seeded.controller.last_strategy_close=broker.account.server_epoch;
      ArrayResize(seeded.attempts,1); seeded.attempts[0].id="original-attempt"; seeded.attempts[0].setup_id=setup.id; seeded.attempts[0].status="filled";
      if(mode==1) { ArrayResize(seeded.intents,1); seeded.intents[0].id="unresolved-entry"; seeded.intents[0].envelope.binding=b; seeded.intents[0].status="unknown"; }
      if(mode==2)
      {
         AZManualRecord r; r.consent.envelope.binding=b; r.consent.id="manual-consent"; r.consent.ticket="777"; r.consent.identifier="778"; r.consent.magic="0";
         r.consent.symbol=b.symbol; r.consent.direction="long"; r.consent.lots=1; r.consent.entry=1000; r.consent.initial_stop=950; r.consent.target=1112.5;
         r.consent.original_atr=4; r.consent.original_tick_size=0.01; r.consent.confirmed=true; r.status="watching"; r.expected_stop=950;
         r.adopted_server=broker.account.server_epoch-300; r.managed_close=r.adopted_server; r.amendment_phase="unknown"; r.amendment_id="unresolved-manual";
         r.pending_sl=1010; r.amendment_close=broker.account.server_epoch; ArrayResize(seeded.manual,1); seeded.manual[0]=r;
      }
      shared.value=seeded; CAZOwnership owner; CAZJournal journal;
      AZAssert(populated && ArraySize(seeded.feed.m5)==200 && ArraySize(seeded.strategy.history)==200 && AZControllerOpen(owner,journal,shared,error),"clock_extension_populated_checkpoint_"+IntegerToString(mode));
      journal.Close(); owner.Release(error); CAZController controller;
      AZAssert(controller.Init(AZStateRoot(),b,az_controller_build,az_controller_reference,error,GetPointer(broker),GetPointer(rates),NULL,false),"clock_extension_populated_init_"+IntegerToString(mode));
      AZState before,after; controller.State(before); string original=AZClockConsumedDigest(before),full=AZClockStateDigest(before);
      AZControlRequest request; request.binding=b; request.action="clock_extension"; request.configuration=before.controls.configuration;
      request.configuration.confirmed=false; request.configuration.clock=AZClockExtensionFixture(before.strategy.map);
      bool extended=controller.Stage(request,error) && controller.Confirm(error); controller.State(after);
      bool success=mode==0 || mode==3;
      AZAssert(success ? extended && StringLen(original)==64 && AZClockConsumedDigest(after)==original &&
         (mode!=3 || !AZEconomicsValid(after.controls.configuration.economics[0],broker.account.server_epoch)) :
         !extended && error.code=="management_waits_reconciliation" && AZClockStateDigest(after)==full,"clock_extension_populated_preservation_or_unresolved_refusal_"+IntegerToString(mode));
      if(success)
      {
         controller.Shutdown(); CAZController restart;
         bool restored=restart.Init(AZStateRoot(),b,az_controller_build,az_controller_reference,error,GetPointer(broker),GetPointer(rates),NULL,false); restart.State(after);
         AZAssert(restored && AZClockConsumedDigest(after)==original && broker.sends==0,"clock_extension_populated_literal_restart"); restart.Shutdown();
      }
      else controller.Shutdown();
   }
}
// AZ03 operating clock native cases (Task 2, subplan B/C). Straight-line
// AZAssert calls only, so suites.json counts grow by exactly the number
// of AZAssert calls below. Fixture values mirror the Python operating
// fixtures (server 1700000000/1700000001, references 1699989200/
// 1699989201, offset 10800, observed 1699989200, expiry +600).
string AZOperatingTestHex(const string digit)
{ string out=""; for(int i=0;i<64;i++) out+=digit; return out; }
AZBinding AZOperatingTestBinding()
{ AZBinding b; b.server="fixture"; b.login="1"; b.symbol="NAS100"; b.magic="9713"; return b; }
AZClockMap AZOperatingTestMap()
{
   AZClockMap map; map.envelope.kind="clock_map"; map.envelope.binding=AZOperatingTestBinding();
   map.id="fixture-clock"; map.map_version="v1"; map.verified=true; map.evidence_id.present=true; map.evidence_id.value="fixture-evidence";
   map.offset_seconds=10800; map.server_from=1699996400; map.server_until=1700003600;
   ArrayResize(map.rows,2);
   map.rows[0].server_from=1699996400; map.rows[0].server_until=1700000000; map.rows[0].utc_from=1699985600; map.rows[0].utc_until=1699989200; map.rows[0].offset_seconds=10800; map.rows[0].provenance="broker"; map.rows[0].version="v1";
   map.rows[1].server_from=1700000000; map.rows[1].server_until=1700003600; map.rows[1].utc_from=1699989200; map.rows[1].utc_until=1699992800; map.rows[1].offset_seconds=10800; map.rows[1].provenance="broker"; map.rows[1].version="v1";
   return map;
}
AZClockLeasePolicy AZOperatingTestPolicy(const string digest,const long generation,const int offset)
{
   AZClockLeasePolicy p; p.binding=AZOperatingTestBinding(); p.id="policy-1"; p.config_id="cfg-1"; p.config_version="v1";
   p.build_hash=AZOperatingTestHex("a"); p.reference_hash=AZOperatingTestHex("b"); p.historical_digest=digest;
   p.generation=generation; p.offset_seconds=offset; p.max_lease_seconds=600; p.renew_seconds=300; p.max_observation_gap_msc=3000; p.confirmed=false; return p;
}
void AZOperatingTestSamples(AZClockSample &samples[])
{
   ArrayResize(samples,2);
   samples[0].source="cloudflare_trace"; samples[0].server_epoch=1700000000; samples[0].reference_utc=1699989200; samples[0].duration_msc=100; samples[0].cached=false; samples[0].local_msc=1700000000000; samples[0].reference_msc=1699989200000;
   samples[1].source="google_generate_204"; samples[1].server_epoch=1700000001; samples[1].reference_utc=1699989201; samples[1].duration_msc=120; samples[1].cached=false; samples[1].local_msc=1700000001000; samples[1].reference_msc=1699989201000;
}
AZQuote AZOperatingTestQuote(const long server)
{ AZQuote q; q.envelope.binding=AZOperatingTestBinding(); q.server_epoch=server; q.bid=100; q.ask=100.01; return q; }
AZClockLease AZOperatingTestLease(const string consumer,const string nonce,const string historical_digest)
{
   AZClockLease lease; lease.binding=AZOperatingTestBinding(); lease.id="az03-clock-lease-1699989200-policy-1"; lease.policy_id="policy-1";
   lease.historical_digest=historical_digest; lease.source_id="cloudflare_trace+google_generate_204"; lease.source_version="az03-clock-lease-v1";
   lease.previous_digest=""; lease.service_instance="svc-1"; lease.consumer_instance=consumer; lease.challenge_nonce=nonce;
   lease.policy_generation=1; lease.sequence=1; lease.observed_server=1700000001; lease.observed_utc=1699989200;
   lease.expires_server=1700000601; lease.expires_utc=1699989800; lease.pair_uptime_msc=500000; lease.offset_seconds=10800;
   lease.cloudflare_sample_digest=AZOperatingTestHex("c"); lease.google_sample_digest=AZOperatingTestHex("d"); lease.quote_sample_digest=AZOperatingTestHex("e");
   return lease;
}
bool AZOperatingTestQuotePayload(const AZClockQuoteProof &q,uchar &payload[])
{ AZClockQuoteProof copy=q; CAZBinaryIO io; return AZOperatingCodeAZClockQuoteProof(io,copy) && io.Bytes(payload); }
bool AZOperatingTestHttpPayload(const AZClockHttpProof &h,uchar &payload[])
{ AZClockHttpProof copy=h; CAZBinaryIO io; return AZOperatingCodeAZClockHttpProof(io,copy) && io.Bytes(payload); }
bool AZOperatingTestLeaseProofPayload(const AZClockLeaseProof &l,uchar &payload[])
{ AZClockLeaseProof copy=l; CAZBinaryIO io; return AZOperatingCodeAZClockLeaseProof(io,copy) && io.Bytes(payload); }
bool AZOperatingTestStepPayload(const AZClockStepProof &s,uchar &payload[])
{ AZClockStepProof copy=s; CAZBinaryIO io; return AZOperatingCodeAZClockStepProof(io,copy) && io.Bytes(payload); }
bool AZOperatingTestCoalescePayload(const AZClockCoalesceProof &c,uchar &payload[])
{ AZClockCoalesceProof copy=c; CAZBinaryIO io; return AZOperatingCodeAZClockCoalesceProof(io,copy) && io.Bytes(payload); }
void AZOperatingClockCases()
{
   AZError error; AZBinding b=AZOperatingTestBinding(); AZClockMap map=AZOperatingTestMap();
   string map_digest=""; AZAssert(AZClockMapDigest(map,map_digest,error) && StringLen(map_digest)==64,"operating_map_digest");
   AZClockLeasePolicy policy=AZOperatingTestPolicy(map_digest,1,10800);
   AZClockSample samples[]; AZOperatingTestSamples(samples);
   AZQuote before=AZOperatingTestQuote(1700000000),after=AZOperatingTestQuote(1700000001);
   AZClockLease lease;
   bool acquired=AZClockLeaseAcquire(samples,before,after,policy,map,b,"svc-1","ea-1","n-1",500000,1699989200,1,"",lease,error);
   AZAssert(acquired && lease.id=="az03-clock-lease-1699989200-policy-1","operating_lease_acquire_identity");
   AZAssert(acquired && lease.expires_utc==1699989800 && lease.expires_server==1700000601 && lease.offset_seconds==10800 && lease.source_version=="az03-clock-lease-v1","operating_lease_acquire_spans");
   string cf_digest=""; AZOperatingTextDigest("cloudflare_trace|1700000000|1699989200|100",cf_digest);
   AZAssert(acquired && lease.cloudflare_sample_digest==cf_digest,"operating_lease_sample_digest_preimage");
   AZClockSample cached_samples[]; AZOperatingTestSamples(cached_samples); cached_samples[0].cached=true;
   AZAssert(!AZClockLeaseAcquire(cached_samples,before,after,policy,map,b,"svc-1","ea-1","n-1",500000,1699989200,1,"",lease,error),"operating_lease_cached_refused");
   AZClockSample slow_samples[]; AZOperatingTestSamples(slow_samples); slow_samples[1].duration_msc=3001;
   AZAssert(!AZClockLeaseAcquire(slow_samples,before,after,policy,map,b,"svc-1","ea-1","n-1",500000,1699989200,1,"",lease,error),"operating_lease_slow_refused");
   AZClockSample skew_samples[]; AZOperatingTestSamples(skew_samples); skew_samples[1].reference_utc+=10;
   AZAssert(!AZClockLeaseAcquire(skew_samples,before,after,policy,map,b,"svc-1","ea-1","n-1",500000,1699989200,1,"",lease,error),"operating_lease_skew_refused");
   AZClockLeasePolicy wrong_offset=AZOperatingTestPolicy(map_digest,1,7200);
   AZAssert(!AZClockLeaseAcquire(samples,before,after,wrong_offset,map,b,"svc-1","ea-1","n-1",500000,1699989200,1,"",lease,error),"operating_lease_wrong_offset_refused");
   AZQuote late_after=AZOperatingTestQuote(1699999999);
   AZAssert(!AZClockLeaseAcquire(samples,before,late_after,policy,map,b,"svc-1","ea-1","n-1",500000,1699989200,1,"",lease,error),"operating_lease_bracket_refused");
   AZClockLeasePolicy wrong_digest=AZOperatingTestPolicy(AZOperatingTestHex("c"),1,10800);
   AZAssert(!AZClockLeaseAcquire(samples,before,after,wrong_digest,map,b,"svc-1","ea-1","n-1",500000,1699989200,1,"",lease,error),"operating_lease_map_digest_refused");
   // Runtime: fake monotonic time, challenge handshake, freshness bounds.
   CAZClockRuntime runtime; runtime.SetUptimeForTest(500000);
   AZAssert(runtime.Init(b,1,error) && StringLen(runtime.ConsumerInstance())>0 && StringLen(runtime.ChallengeNonce())>0,"operating_runtime_init_challenge");
   AZClockChallenge challenge; AZAssert(runtime.Challenge(challenge,error) && challenge.consumer_instance==runtime.ConsumerInstance() && challenge.nonce==runtime.ChallengeNonce(),"operating_runtime_challenge_fields");
   AZServiceSnapshot frame; frame.binding=b; frame.service_instance="svc-1"; frame.consumer_instance=runtime.ConsumerInstance(); frame.challenge_nonce=runtime.ChallengeNonce();
   frame.produced_uptime_msc=500000; frame.pair_uptime_msc=500000; frame.proof_head.last_sequence=1; frame.proof_head.last_digest=AZOperatingTestHex("a");
   AZClockProcessMarker marker; marker.binding=b; marker.service_instance="svc-1"; marker.started_uptime_msc=499000;
   AZAssert(runtime.Accept(frame,marker,error) && runtime.Anchored(),"operating_runtime_accept");
   AZClockLease live_lease=AZOperatingTestLease(runtime.ConsumerInstance(),runtime.ChallengeNonce(),map_digest);
   long utc_msc=0;
   AZAssert(runtime.Now(live_lease,AZOperatingTestQuote(1700000000),utc_msc,error) && utc_msc==1699989200000,"operating_runtime_now_anchor");
   // ROUND14 Task 4 fix (failure 1): the quote must ADVANCE with
   // uptime. At +3000 ms the advancing quote (server 1700000003)
   // agrees with derived UTC exactly, so Now succeeds for the right
   // reason; the frozen quote below still refuses under the unchanged
   // 2000 ms agreement rule.
   runtime.SetUptimeForTest(503000);
   AZAssert(runtime.Now(live_lease,AZOperatingTestQuote(1700000003),utc_msc,error) && utc_msc==1699989203000,"operating_runtime_now_3000_allowed");
   AZAssert(!runtime.Now(live_lease,AZOperatingTestQuote(1700000000),utc_msc,error) && error.code=="operating_quote_stale","operating_runtime_frozen_quote_3000_refused");
   runtime.SetUptimeForTest(506001);
   AZAssert(!runtime.Now(live_lease,AZOperatingTestQuote(1700000003),utc_msc,error) && error.code=="operating_runtime_stale_check","operating_runtime_now_3001_blocked");
   // ROUND14 Task 4 fix (failure 2): a fresh frame from the OLD pair
   // cannot clear the already observed 3001 ms gap. Accept may install
   // the fresh frame, but Now still refuses with stale_check and the
   // gap stays uncovered; only a fresh pair restores Now.
   AZServiceSnapshot fresh_frame=frame; fresh_frame.produced_uptime_msc=506001;
   AZAssert(runtime.Accept(fresh_frame,marker,error) && !runtime.Now(live_lease,AZOperatingTestQuote(1700000003),utc_msc,error) && error.code=="operating_runtime_stale_check","operating_runtime_fresh_frame_gap_preserved");
   AZServiceSnapshot fresh_pair_frame=frame; fresh_pair_frame.produced_uptime_msc=506001; fresh_pair_frame.pair_uptime_msc=506001;
   AZClockLease fresh_pair_lease=live_lease; fresh_pair_lease.pair_uptime_msc=506001; fresh_pair_lease.observed_utc=1699989206; fresh_pair_lease.observed_server=1700000006; fresh_pair_lease.expires_utc=1699989806; fresh_pair_lease.expires_server=1700000606;
   AZAssert(runtime.Accept(fresh_pair_frame,marker,error),"operating_runtime_fresh_pair_accepts");
   AZAssert(runtime.Now(fresh_pair_lease,AZOperatingTestQuote(1700000006),utc_msc,error) && utc_msc==1699989206000,"operating_runtime_fresh_pair_now_ok");
   AZServiceSnapshot stale_frame=frame; stale_frame.produced_uptime_msc=500000;
   runtime.SetUptimeForTest(506001);
   AZAssert(!runtime.Accept(stale_frame,marker,error),"operating_runtime_frozen_frame_refused");
   runtime.SetUptimeForTest(1100000);
   AZServiceSnapshot pair_old=frame; pair_old.produced_uptime_msc=1100000;
   AZAssert(!runtime.Accept(pair_old,marker,error),"operating_runtime_pair_600000_refused");
   CAZClockRuntime restarted; restarted.SetUptimeForTest(1100000);
   AZAssert(restarted.Init(b,2,error) && !restarted.Accept(frame,marker,error),"operating_runtime_ea_restart_new_challenge");
   AZClockProcessMarker other_marker=marker; other_marker.service_instance="svc-2";
   AZAssert(!runtime.Accept(frame,other_marker,error),"operating_runtime_marker_race_refused");
   AZServiceSnapshot old_nonce_frame=frame; old_nonce_frame.challenge_nonce="stale-nonce";
   AZAssert(!runtime.Accept(old_nonce_frame,marker,error),"operating_runtime_old_challenge_refused");
   runtime.SetUptimeForTest(503000);
   AZAssert(!runtime.Now(live_lease,AZOperatingTestQuote(1700000000),utc_msc,error) && error.code=="operating_runtime_clock_jump","operating_runtime_clock_jump_refused");
   // Lease validation against the confirmed policy and current quote.
   AZClockLeasePolicy confirmed_policy=AZOperatingTestPolicy(map_digest,1,10800); confirmed_policy.confirmed=true;
   CAZClockRuntime validate_runtime; validate_runtime.SetUptimeForTest(500000);
   AZAssert(validate_runtime.Init(b,1,error),"operating_validate_runtime_init");
   AZClockLease validate_lease=AZOperatingTestLease(validate_runtime.ConsumerInstance(),validate_runtime.ChallengeNonce(),map_digest);
   AZAssert(AZClockLeaseValidate(validate_lease,confirmed_policy,map,validate_runtime,AZOperatingTestQuote(1700000000),error),"operating_lease_validate_ok");
   AZAssert(!AZClockLeaseValidate(validate_lease,confirmed_policy,map,validate_runtime,AZOperatingTestQuote(1700000100),error),"operating_lease_validate_quote_refused");
   AZClockLeasePolicy unconfirmed_policy=AZOperatingTestPolicy(map_digest,1,10800);
   AZAssert(!AZClockLeaseValidate(validate_lease,unconfirmed_policy,map,validate_runtime,AZOperatingTestQuote(1700000000),error),"operating_lease_validate_unconfirmed_refused");
   // Coverage append, effective view and bar readiness.
   AZClockCoverage empty_cov; empty_cov.binding=b; empty_cov.historical_digest=map_digest; empty_cov.previous_digest=""; empty_cov.digest="";
   empty_cov.policy_generation=1; empty_cov.sequence=0;
   AZClockCoverage one_cov; one_cov.binding=b; one_cov.historical_digest=map_digest; one_cov.previous_digest=""; one_cov.policy_generation=1; one_cov.sequence=1;
   ArrayResize(one_cov.rows,1); one_cov.rows[0].server_from=1700000000; one_cov.rows[0].server_until=1700000001; one_cov.rows[0].utc_from=1699989200; one_cov.rows[0].utc_until=1699989201; one_cov.rows[0].offset_seconds=10800; one_cov.rows[0].provenance="broker"; one_cov.rows[0].version="v1";
   ArrayResize(one_cov.row_proof_records,1); one_cov.row_proof_records[0]=5;
   ArrayResize(one_cov.proof_chain_digests,1); one_cov.proof_chain_digests[0]=AZOperatingTestHex("a");
   string one_digest=""; AZAssert(AZOperatingCoverageDigest(one_cov,one_digest,error),"operating_coverage_digest");
   one_cov.digest=one_digest;
   AZAssert(AZClockCoverageAppend(empty_cov,one_cov,map,error),"operating_coverage_append_first");
   AZClockCoverage two_cov; two_cov.binding=b; two_cov.historical_digest=map_digest; two_cov.previous_digest=one_digest; two_cov.policy_generation=1; two_cov.sequence=2;
   ArrayResize(two_cov.rows,2); two_cov.rows[0]=one_cov.rows[0];
   two_cov.rows[1].server_from=1700000000; two_cov.rows[1].server_until=1700000002; two_cov.rows[1].utc_from=1699989200; two_cov.rows[1].utc_until=1699989202; two_cov.rows[1].offset_seconds=10800; two_cov.rows[1].provenance="broker"; two_cov.rows[1].version="v1";
   ArrayResize(two_cov.row_proof_records,2); two_cov.row_proof_records[0]=5; two_cov.row_proof_records[1]=6;
   ArrayResize(two_cov.proof_chain_digests,2); two_cov.proof_chain_digests[0]=AZOperatingTestHex("a"); two_cov.proof_chain_digests[1]=AZOperatingTestHex("b");
   string two_digest=""; AZOperatingCoverageDigest(two_cov,two_digest,error); two_cov.digest=two_digest;
   AZAssert(!AZClockCoverageAppend(one_cov,two_cov,map,error),"operating_coverage_overlap_refused");
   AZClockCoverage chain_cov=one_cov; chain_cov.previous_digest=AZOperatingTestHex("f");
   AZAssert(!AZClockCoverageAppend(one_cov,chain_cov,map,error),"operating_coverage_chain_refused");
   AZClockCoverage wide_cov; wide_cov.binding=b; wide_cov.historical_digest=map_digest; wide_cov.previous_digest=""; wide_cov.policy_generation=1; wide_cov.sequence=1;
   ArrayResize(wide_cov.rows,513); ArrayResize(wide_cov.row_proof_records,513); ArrayResize(wide_cov.proof_chain_digests,513);
   for(int i=0;i<513;i++)
   {
      wide_cov.rows[i].server_from=1700000000+i; wide_cov.rows[i].server_until=1700000001+i; wide_cov.rows[i].utc_from=1699989200+i; wide_cov.rows[i].utc_until=1699989201+i;
      wide_cov.rows[i].offset_seconds=10800; wide_cov.rows[i].provenance="broker"; wide_cov.rows[i].version="v1";
      wide_cov.row_proof_records[i]=i+1; wide_cov.proof_chain_digests[i]=AZOperatingTestHex("a");
   }
   string wide_digest=""; AZOperatingCoverageDigest(wide_cov,wide_digest,error); wide_cov.digest=wide_digest;
   AZAssert(!AZClockCoverageAppend(empty_cov,wide_cov,map,error),"operating_coverage_512_exhaustion_blocks");
   AZClockLineage lineage; lineage.id="lineage-1"; lineage.historical_digest=map_digest; lineage.historical=map; lineage.policy=confirmed_policy;
   lineage.coverage.binding=b; lineage.coverage.historical_digest=map_digest; lineage.coverage.policy_generation=1; lineage.coverage.sequence=1;
   ArrayResize(lineage.coverage.rows,1); lineage.coverage.rows[0].server_from=1700003600; lineage.coverage.rows[0].server_until=1700007200; lineage.coverage.rows[0].utc_from=1699992800; lineage.coverage.rows[0].utc_until=1699996400; lineage.coverage.rows[0].offset_seconds=10800; lineage.coverage.rows[0].provenance="broker"; lineage.coverage.rows[0].version="v1";
   ArrayResize(lineage.coverage.row_proof_records,1); lineage.coverage.row_proof_records[0]=9;
   ArrayResize(lineage.coverage.proof_chain_digests,1); lineage.coverage.proof_chain_digests[0]=AZOperatingTestHex("a");
   string lineage_cov_digest=""; AZOperatingCoverageDigest(lineage.coverage,lineage_cov_digest,error); lineage.coverage.digest=lineage_cov_digest;
   AZClockLineage lineages[]; ArrayResize(lineages,1); lineages[0]=lineage;
   AZClockMap effective;
   AZAssert(AZOperatingView(map,lineages,effective,error) && ArraySize(effective.rows)==3 && effective.rows[2].server_until==1700007200,"operating_view_adjacent_rows_preserved");
   AZClockLineage conflict_lineage=lineage; conflict_lineage.coverage.rows[0].server_from=1700000000; conflict_lineage.coverage.rows[0].server_until=1700003600; conflict_lineage.coverage.rows[0].utc_from=1699992800; conflict_lineage.coverage.rows[0].utc_until=1699996400; conflict_lineage.coverage.rows[0].offset_seconds=7200;
   AZClockLineage conflict_lineages[]; ArrayResize(conflict_lineages,1); conflict_lineages[0]=conflict_lineage;
   AZAssert(!AZOperatingView(map,conflict_lineages,effective,error),"operating_view_offset_conflict_refused");
   AZAssert(AZOperatingBarReady(effective,"M5",1700000000,1700000300,1700000300,error),"operating_bar_m5_ready");
   AZClockMap gap_map=map; ArrayResize(gap_map.rows,2);
   gap_map.rows[0].server_from=1700000000; gap_map.rows[0].server_until=1700000100; gap_map.rows[0].utc_from=1699989200; gap_map.rows[0].utc_until=1699989300; gap_map.rows[0].offset_seconds=10800; gap_map.rows[0].provenance="broker"; gap_map.rows[0].version="v1";
   gap_map.rows[1].server_from=1700000200; gap_map.rows[1].server_until=1700000400; gap_map.rows[1].utc_from=1699989400; gap_map.rows[1].utc_until=1699989600; gap_map.rows[1].offset_seconds=10800; gap_map.rows[1].provenance="broker"; gap_map.rows[1].version="v1";
   AZAssert(!AZOperatingBarReady(gap_map,"M5",1700000000,1700000300,1700000300,error),"operating_bar_internal_gap_refused");
   AZAssert(AZOperatingBarReady(effective,"H1",1700000000,0,0,error,true),"operating_bar_developing_h1_exempt");
   AZAssert(AZOperatingBarReady(effective,"H1",1700000000,1700003600,1700003600,error),"operating_bar_h1_ready");
   // I2 proof replay with coalescing over three steps, plus negatives.
   AZClockProofRecord records[]; ArrayResize(records,11);
   AZClockQuoteProof q1; q1.symbol="NAS100"; q1.server_msc=1700000000000; q1.observed_uptime_msc=500000; q1.active_lease_record=4; q1.bid=100; q1.ask=100.01;
   AZClockQuoteProof q1b; q1b.symbol="NAS100"; q1b.server_msc=1700000001000; q1b.observed_uptime_msc=500100; q1b.active_lease_record=4; q1b.bid=100; q1b.ask=100.01;
   AZClockQuoteProof q2; q2.symbol="NAS100"; q2.server_msc=1700000001000; q2.observed_uptime_msc=501000; q2.active_lease_record=4; q2.bid=100; q2.ask=100.01;
   AZClockQuoteProof q3; q3.symbol="NAS100"; q3.server_msc=1700000002000; q3.observed_uptime_msc=502000; q3.active_lease_record=4; q3.bid=100; q3.ask=100.01;
   AZClockQuoteProof q4; q4.symbol="NAS100"; q4.server_msc=1700000003000; q4.observed_uptime_msc=503000; q4.active_lease_record=4; q4.bid=100; q4.ask=100.01;
   uchar cf_body[]; StringToCharArray("cf-body",cf_body,0,WHOLE_ARRAY,CP_UTF8); ArrayResize(cf_body,ArraySize(cf_body)-1);
   uchar g_body[]; StringToCharArray("g-body",g_body,0,WHOLE_ARRAY,CP_UTF8); ArrayResize(g_body,ArraySize(g_body)-1);
   string cf_sha="",g_sha=""; AZBinaryDigest(cf_body,cf_sha); AZBinaryDigest(g_body,g_sha);
   string prev="";
   records[0].binding=b; records[0].sequence=1; records[0].lineage_id="lineage-1"; records[0].kind="quote"; records[0].previous_digest=prev; AZOperatingTestQuotePayload(q1,records[0].payload);
   AZOperatingProofRecordDigest(records[0],records[0].digest,error); prev=records[0].digest;
   AZClockHttpProof hcf; hcf.source="cloudflare_trace"; hcf.status=200; hcf.response_headers="Date: Fri, 01 Dec 2023 00:00:00 GMT"; hcf.response_body_sha256=cf_sha; hcf.request_start_uptime_msc=500000; hcf.request_end_uptime_msc=500100; hcf.before=q1; hcf.after=q1b;
   records[1].binding=b; records[1].sequence=2; records[1].lineage_id="lineage-1"; records[1].kind="http"; records[1].previous_digest=prev; AZOperatingTestHttpPayload(hcf,records[1].payload);
   AZOperatingProofRecordDigest(records[1],records[1].digest,error); prev=records[1].digest;
   AZClockHttpProof hg; hg.source="google_generate_204"; hg.status=204; hg.response_headers="Date: Fri, 01 Dec 2023 00:00:01 GMT"; hg.response_body_sha256=g_sha; hg.request_start_uptime_msc=500100; hg.request_end_uptime_msc=500200; hg.before=q1; hg.after=q1b;
   records[2].binding=b; records[2].sequence=3; records[2].lineage_id="lineage-1"; records[2].kind="http"; records[2].previous_digest=prev; AZOperatingTestHttpPayload(hg,records[2].payload);
   AZOperatingProofRecordDigest(records[2],records[2].digest,error); prev=records[2].digest;
   AZClockLeaseProof lp; lp.lease=AZOperatingTestLease("ea-1","n-1",map_digest); lp.cloudflare_http_record=2; lp.google_http_record=3;
   records[3].binding=b; records[3].sequence=4; records[3].lineage_id="lineage-1"; records[3].kind="lease"; records[3].previous_digest=prev; AZOperatingTestLeaseProofPayload(lp,records[3].payload);
   AZOperatingProofRecordDigest(records[3],records[3].digest,error); prev=records[3].digest;
   records[4].binding=b; records[4].sequence=5; records[4].lineage_id="lineage-1"; records[4].kind="quote"; records[4].previous_digest=prev; AZOperatingTestQuotePayload(q2,records[4].payload);
   AZOperatingProofRecordDigest(records[4],records[4].digest,error); prev=records[4].digest;
   AZClockStepProof sp1; sp1.from_quote_record=1; sp1.to_quote_record=5; sp1.lease_record=4;
   sp1.row.server_from=1700000000; sp1.row.server_until=1700000001; sp1.row.utc_from=1699989200; sp1.row.utc_until=1699989201; sp1.row.offset_seconds=10800; sp1.row.provenance="broker"; sp1.row.version="v1";
   records[5].binding=b; records[5].sequence=6; records[5].lineage_id="lineage-1"; records[5].kind="step"; records[5].previous_digest=prev; AZOperatingTestStepPayload(sp1,records[5].payload);
   AZOperatingProofRecordDigest(records[5],records[5].digest,error); prev=records[5].digest;
   records[6].binding=b; records[6].sequence=7; records[6].lineage_id="lineage-1"; records[6].kind="quote"; records[6].previous_digest=prev; AZOperatingTestQuotePayload(q3,records[6].payload);
   AZOperatingProofRecordDigest(records[6],records[6].digest,error); prev=records[6].digest;
   AZClockStepProof sp2; sp2.from_quote_record=5; sp2.to_quote_record=7; sp2.lease_record=4;
   sp2.row.server_from=1700000001; sp2.row.server_until=1700000002; sp2.row.utc_from=1699989201; sp2.row.utc_until=1699989202; sp2.row.offset_seconds=10800; sp2.row.provenance="broker"; sp2.row.version="v1";
   records[7].binding=b; records[7].sequence=8; records[7].lineage_id="lineage-1"; records[7].kind="step"; records[7].previous_digest=prev; AZOperatingTestStepPayload(sp2,records[7].payload);
   AZOperatingProofRecordDigest(records[7],records[7].digest,error); prev=records[7].digest;
   records[8].binding=b; records[8].sequence=9; records[8].lineage_id="lineage-1"; records[8].kind="quote"; records[8].previous_digest=prev; AZOperatingTestQuotePayload(q4,records[8].payload);
   AZOperatingProofRecordDigest(records[8],records[8].digest,error); prev=records[8].digest;
   AZClockStepProof sp3; sp3.from_quote_record=7; sp3.to_quote_record=9; sp3.lease_record=4;
   sp3.row.server_from=1700000002; sp3.row.server_until=1700000003; sp3.row.utc_from=1699989202; sp3.row.utc_until=1699989203; sp3.row.offset_seconds=10800; sp3.row.provenance="broker"; sp3.row.version="v1";
   records[9].binding=b; records[9].sequence=10; records[9].lineage_id="lineage-1"; records[9].kind="step"; records[9].previous_digest=prev; AZOperatingTestStepPayload(sp3,records[9].payload);
   AZOperatingProofRecordDigest(records[9],records[9].digest,error); prev=records[9].digest;
   // F-C6c: the prior digest is the coverage digest of the three step
   // rows exactly as they stood before this coalesce (binding b,
   // historical map_digest, generation 1, proofs 6/8/10, step digests).
   AZClockCoverage pre_cov; pre_cov.binding=b; pre_cov.historical_digest=map_digest; pre_cov.previous_digest="";
   pre_cov.policy_generation=1; pre_cov.sequence=3; pre_cov.digest="";
   ArrayResize(pre_cov.rows,3); pre_cov.rows[0]=sp1.row; pre_cov.rows[1]=sp2.row; pre_cov.rows[2]=sp3.row;
   ArrayResize(pre_cov.row_proof_records,3); pre_cov.row_proof_records[0]=6; pre_cov.row_proof_records[1]=8; pre_cov.row_proof_records[2]=10;
   ArrayResize(pre_cov.proof_chain_digests,3); pre_cov.proof_chain_digests[0]=records[5].digest; pre_cov.proof_chain_digests[1]=records[7].digest; pre_cov.proof_chain_digests[2]=records[9].digest;
   string pre_cov_digest=""; AZOperatingCoverageDigest(pre_cov,pre_cov_digest,error);
   AZClockCoalesceProof cp; cp.prior_coverage_digest=pre_cov_digest;
   ArrayResize(cp.step_records,3); cp.step_records[0]=6; cp.step_records[1]=8; cp.step_records[2]=10;
   cp.row.server_from=1700000000; cp.row.server_until=1700000003; cp.row.utc_from=1699989200; cp.row.utc_until=1699989203; cp.row.offset_seconds=10800; cp.row.provenance="broker"; cp.row.version="v1";
   records[10].binding=b; records[10].sequence=11; records[10].lineage_id="lineage-1"; records[10].kind="coalesce"; records[10].previous_digest=prev; AZOperatingTestCoalescePayload(cp,records[10].payload);
   AZOperatingProofRecordDigest(records[10],records[10].digest,error);
   uchar wrapped[]; string batch_name="";
   bool batch_encoded=AZOperatingEncodeProofBatch(records,"","",wrapped,batch_name,error);
   string expected_batch_sha=""; AZBinaryDigest(wrapped,expected_batch_sha);
   AZAssert(batch_encoded && batch_name=="v2-"+expected_batch_sha+".bin","operating_proof_batch_name");
   string batch_sha=""; AZBinaryDigest(wrapped,batch_sha);
   CAZMemoryProofStore store; store.PutBatch(batch_name,wrapped);
   AZAssert(store.PutArtifact(cf_sha,cf_body,error) && store.PutArtifact(g_sha,g_body,error),"operating_proof_artifacts");
   AZClockProofHead head; head.binding=b; head.first_sequence=1; head.last_sequence=11; head.last_digest=records[10].digest;
   head.last_batch_name=batch_name; head.last_batch_sha256=batch_sha; head.retained_record_count=11; head.retained_byte_count=ArraySize(wrapped);
   string head_manifest=""; AZOperatingProofHeadDigest(head,head_manifest,error); head.manifest_digest=head_manifest;
   AZClockLineage no_lineages[]; AZClockCoverage replayed;
   AZAssert(AZClockProofReplay(head,store,no_lineages,replayed,error) && ArraySize(replayed.rows)==1 && replayed.rows[0].server_from==1700000000 && replayed.rows[0].server_until==1700000003 && replayed.row_proof_records[0]==11,"operating_proof_replay_coalesced");
   CAZMemoryProofStore missing_store;
   AZAssert(!AZClockProofReplay(head,missing_store,no_lineages,replayed,error),"operating_proof_missing_batch_refused");
   AZClockProofRecord corrupt_records[]; ArrayResize(corrupt_records,11);
   for(int i=0;i<11;i++) corrupt_records[i]=records[i];
   AZClockQuoteProof bad_q=q1; bad_q.bid=101;
   AZOperatingTestQuotePayload(bad_q,corrupt_records[0].payload);
   uchar corrupt_wrapped[]; string corrupt_name="";
   AZAssert(AZOperatingEncodeProofBatch(corrupt_records,"","",corrupt_wrapped,corrupt_name,error),"operating_proof_corrupt_batch_encodes");
   string corrupt_sha=""; AZBinaryDigest(corrupt_wrapped,corrupt_sha);
   CAZMemoryProofStore corrupt_store; corrupt_store.PutBatch(corrupt_name,corrupt_wrapped);
   corrupt_store.PutArtifact(cf_sha,cf_body,error); corrupt_store.PutArtifact(g_sha,g_body,error);
   AZClockProofHead corrupt_head=head; corrupt_head.last_batch_name=corrupt_name; corrupt_head.last_batch_sha256=corrupt_sha; corrupt_head.retained_byte_count=ArraySize(corrupt_wrapped);
   string corrupt_manifest=""; AZOperatingProofHeadDigest(corrupt_head,corrupt_manifest,error); corrupt_head.manifest_digest=corrupt_manifest;
   AZAssert(!AZClockProofReplay(corrupt_head,corrupt_store,no_lineages,replayed,error),"operating_proof_corrupt_quote_refused");
   AZClockProofRecord skip_records[]; ArrayResize(skip_records,3);
   skip_records[0]=records[0]; skip_records[1]=records[1];
   AZClockProofRecord skipped=records[3]; skipped.sequence=4; skipped.previous_digest=records[1].digest;
   AZOperatingProofRecordDigest(skipped,skipped.digest,error); skip_records[2]=skipped;
   uchar skip_wrapped[]; string skip_name="";
   AZOperatingEncodeProofBatch(skip_records,"","",skip_wrapped,skip_name,error);
   string skip_sha=""; AZBinaryDigest(skip_wrapped,skip_sha);
   CAZMemoryProofStore skip_store; skip_store.PutBatch(skip_name,skip_wrapped); skip_store.PutArtifact(cf_sha,cf_body,error); skip_store.PutArtifact(g_sha,g_body,error);
   AZClockProofHead skip_head; skip_head.binding=b; skip_head.first_sequence=1; skip_head.last_sequence=4; skip_head.last_digest=skipped.digest;
   skip_head.last_batch_name=skip_name; skip_head.last_batch_sha256=skip_sha; skip_head.retained_record_count=3; skip_head.retained_byte_count=ArraySize(skip_wrapped);
   string skip_manifest=""; AZOperatingProofHeadDigest(skip_head,skip_manifest,error); skip_head.manifest_digest=skip_manifest;
   AZAssert(!AZClockProofReplay(skip_head,skip_store,no_lineages,replayed,error),"operating_proof_skipped_sequence_refused");
   AZClockProofRecord many[]; ArrayResize(many,257);
   for(int i=0;i<257;i++) { many[i].binding=b; many[i].sequence=i+1; many[i].lineage_id="lineage-1"; many[i].kind="quote"; ArrayResize(many[i].payload,0); many[i].digest=AZOperatingTestHex("a"); }
   uchar many_wrapped[]; string many_name="";
   AZAssert(!AZOperatingEncodeProofBatch(many,"","",many_wrapped,many_name,error),"operating_proof_batch_256_limit");
   // I3 recovery stage (pure candidate construction).
   AZState original_state; original_state.controls.configuration.binding=b; original_state.controls.configuration.id="cfg-1"; original_state.controls.configuration.version="v1";
   original_state.controls.configuration.clock=map; original_state.controls.configuration.confirmed=true;
   AZOperatingClockCheckpoint checkpoint; checkpoint.policy=confirmed_policy; checkpoint.last_server=1700000000; checkpoint.last_utc=1699989200; checkpoint.accepted_service_sequence=7;
   AZClockMap new_map=map; ArrayResize(new_map.rows,3);
   new_map.rows[2].server_from=1700003600; new_map.rows[2].server_until=1700007200; new_map.rows[2].utc_from=1699992800; new_map.rows[2].utc_until=1699996400; new_map.rows[2].offset_seconds=10800; new_map.rows[2].provenance="broker"; new_map.rows[2].version="v1";
   new_map.server_until=1700007200;
   string new_map_digest=""; AZClockMapDigest(new_map,new_map_digest,error);
   AZClockLeasePolicy new_policy=AZOperatingTestPolicy(new_map_digest,2,10800); new_policy.id="policy-2";
   AZClockRecoveryProposal proposal; proposal.historical=new_map; proposal.policy=new_policy;
   proposal.candidate_lease=AZOperatingTestLease("ea-1","n-1",new_map_digest); proposal.candidate_lease.policy_id="policy-2"; proposal.candidate_lease.policy_generation=2;
   AZClockProofHead empty_head; empty_head.binding=b; empty_head.first_sequence=0; empty_head.last_sequence=0;
   proposal.proof_head=empty_head;
   CAZMemoryProofStore recovery_store; CAZClockRuntime recovery_runtime;
   AZState candidate; AZOperatingClockCheckpoint staged;
   bool staged_ok=AZClockRecoveryStageWithCheckpoint(original_state,checkpoint,proposal,recovery_store,recovery_runtime,candidate,staged,error);
   AZAssert(staged_ok && ArraySize(candidate.controls.configuration.clock.rows)==3 && ArraySize(staged.lineages)==2 && staged.lineages[1].policy.generation==2 && staged.accepted_service_sequence==7 && staged.last_server==1700000000,"operating_recovery_stage_candidate");
   // ROUND14 Task 4: recovery lineage ids are digest-qualified.
   string expected_lineage_2=""; AZClockLineageId(new_policy,expected_lineage_2,error);
   AZAssert(staged_ok && StringLen(staged.lineage_root)==64 && staged.lineages[1].id==expected_lineage_2,"operating_recovery_stage_lineage");
   AZClockLineage conflict_old; conflict_old.id="lineage-1"; conflict_old.historical_digest=map_digest; conflict_old.historical=map; conflict_old.policy=confirmed_policy;
   conflict_old.coverage.binding=b; conflict_old.coverage.historical_digest=map_digest; conflict_old.coverage.policy_generation=1; conflict_old.coverage.sequence=1;
   ArrayResize(conflict_old.coverage.rows,1); conflict_old.coverage.rows[0].server_from=1700003600; conflict_old.coverage.rows[0].server_until=1700007200; conflict_old.coverage.rows[0].utc_from=1699996400; conflict_old.coverage.rows[0].utc_until=1700000000; conflict_old.coverage.rows[0].offset_seconds=7200; conflict_old.coverage.rows[0].provenance="broker"; conflict_old.coverage.rows[0].version="v1";
   ArrayResize(conflict_old.coverage.row_proof_records,1); conflict_old.coverage.row_proof_records[0]=9;
   ArrayResize(conflict_old.coverage.proof_chain_digests,1); conflict_old.coverage.proof_chain_digests[0]=AZOperatingTestHex("a");
   string conflict_cov_digest=""; AZOperatingCoverageDigest(conflict_old.coverage,conflict_cov_digest,error); conflict_old.coverage.digest=conflict_cov_digest;
   AZOperatingClockCheckpoint conflict_checkpoint=checkpoint; ArrayResize(conflict_checkpoint.lineages,1); conflict_checkpoint.lineages[0]=conflict_old;
   AZState conflict_candidate; AZOperatingClockCheckpoint conflict_staged;
   AZAssert(!AZClockRecoveryStageWithCheckpoint(original_state,conflict_checkpoint,proposal,recovery_store,recovery_runtime,conflict_candidate,conflict_staged,error),"operating_recovery_conflict_refused");
   // Controller policy authorization: Stage/Confirm, no-change refusal,
   // bare extension refusal, and restart persistence of operating state.
   AZError cerror; CAZExecutionBroker broker; CAZMutableState unused; AZSetup setup; AZReadiness ready;
   AZControllerFixture(broker,unused,setup,ready,"9820"); broker.refresh_uptime=true; AZBinding cb=unused.value.envelope.binding;
   CAZFixtureRates rates; AZFixtureSource(rates); rates.fail_read=true; CAZController controller;
   AZAssert(controller.Init(AZStateRoot(),cb,az_controller_build,az_controller_reference,cerror,GetPointer(broker),GetPointer(rates),NULL,false),"operating_controller_init");
   AZControlRequest request; request.binding=cb; request.action="configuration"; request.configuration=AZControllerConfiguration(broker,cb);
   AZAssert(controller.Stage(request,cerror) && controller.Confirm(cerror),"operating_controller_configuration");
   AZState configured; controller.State(configured);
   string configured_digest=""; AZClockMapDigest(configured.controls.configuration.clock,configured_digest,cerror);
   AZClockLeasePolicy controller_policy; controller_policy.binding=cb; controller_policy.id="policy-1";
   controller_policy.config_id=configured.controls.configuration.id; controller_policy.config_version=configured.controls.configuration.version;
   controller_policy.build_hash=az_controller_build; controller_policy.reference_hash=az_controller_reference; controller_policy.historical_digest=configured_digest;
   controller_policy.generation=1; controller_policy.offset_seconds=10800; controller_policy.max_lease_seconds=600; controller_policy.renew_seconds=300; controller_policy.max_observation_gap_msc=3000; controller_policy.confirmed=false;
   request.action="clock_lease_policy"; request.lease_policy=controller_policy;
   AZAssert(controller.Stage(request,cerror) && controller.Confirm(cerror),"operating_controller_policy_authorized");
   AZState after_policy; controller.State(after_policy);
   AZAssert(after_policy.controls.configuration.id==configured.controls.configuration.id && after_policy.controls.configuration.version==configured.controls.configuration.version,"operating_controller_policy_preserves_configuration");
   string policy_state_digest=AZClockStateDigest(after_policy);
   AZClockLeasePolicy same_offset=controller_policy; same_offset.generation=2;
   request.action="clock_lease_policy"; request.lease_policy=same_offset;
   AZState after_refusal; bool no_change_denied=!(controller.Stage(request,cerror) && controller.Confirm(cerror)); controller.State(after_refusal);
   AZAssert(no_change_denied && cerror.code=="clock_lease_policy_no_change" && AZClockStateDigest(after_refusal)==policy_state_digest,"operating_controller_same_offset_refused_without_mutation");
   request.action="clock_extension"; request.configuration=after_policy.controls.configuration; request.configuration.confirmed=false;
   bool extension_denied=!(controller.Stage(request,cerror) && controller.Confirm(cerror)); controller.State(after_refusal);
   AZAssert(extension_denied && cerror.code=="clock_recovery_required" && AZClockStateDigest(after_refusal)==policy_state_digest,"operating_controller_bare_extension_refused_without_mutation");
   controller.Shutdown(); CAZController restart;
   AZAssert(restart.Init(AZStateRoot(),cb,az_controller_build,az_controller_reference,cerror,GetPointer(broker),GetPointer(rates),NULL,false),"operating_controller_restart_init");
   request.action="clock_extension"; request.configuration=after_policy.controls.configuration; request.configuration.confirmed=false;
   bool restart_denied=!(restart.Stage(request,cerror) && restart.Confirm(cerror));
   AZAssert(restart_denied && cerror.code=="clock_recovery_required" && broker.sends==0,"operating_controller_restart_keeps_operating_guard");
   restart.Shutdown();
}
// Task 2 FIX native cases (UNCOMPILED on Linux; Windows gate pending).
// Straight-line AZAssert calls only. Helper builds a minimal replay
// fixture: quote, Cloudflare http, Google http, lease, quote, quote,
// step, and optionally a coalesce over the step. The step row and its
// bracketing quote servers are parameters so the lease-window case can
// use a step whose servers map to the lease expiry boundary.
bool AZOperatingFixBuildReplay(const AZClockRow &step_row,const long from_server,const long to_server,const string coalesce_prior,const bool use_coalesce,AZClockProofRecord &records[],CAZMemoryProofStore &store,AZClockProofHead &head,AZError &error)
{
   AZBinding b=AZOperatingTestBinding(); AZClockMap map=AZOperatingTestMap(); string map_digest=""; if(!AZClockMapDigest(map,map_digest,error)) return false;
   AZClockQuoteProof q1; q1.symbol="NAS100"; q1.server_msc=1700000000000; q1.observed_uptime_msc=500000; q1.active_lease_record=4; q1.bid=100; q1.ask=100.01;
   AZClockQuoteProof q1b; q1b.symbol="NAS100"; q1b.server_msc=1700000001000; q1b.observed_uptime_msc=500100; q1b.active_lease_record=4; q1b.bid=100; q1b.ask=100.01;
   uchar cf_body[]; StringToCharArray("cf-body",cf_body,0,WHOLE_ARRAY,CP_UTF8); ArrayResize(cf_body,ArraySize(cf_body)-1);
   uchar g_body[]; StringToCharArray("g-body",g_body,0,WHOLE_ARRAY,CP_UTF8); ArrayResize(g_body,ArraySize(g_body)-1);
   string cf_sha="",g_sha=""; AZBinaryDigest(cf_body,cf_sha); AZBinaryDigest(g_body,g_sha);
   if(!store.PutArtifact(cf_sha,cf_body,error) || !store.PutArtifact(g_sha,g_body,error)) return false;
   int count=use_coalesce ? 8 : 7; ArrayResize(records,count); string prev="";
   records[0].binding=b; records[0].sequence=1; records[0].lineage_id="lineage-1"; records[0].kind="quote"; records[0].previous_digest=prev; AZOperatingTestQuotePayload(q1,records[0].payload);
   AZOperatingProofRecordDigest(records[0],records[0].digest,error); prev=records[0].digest;
   AZClockHttpProof hcf; hcf.source="cloudflare_trace"; hcf.status=200; hcf.response_headers="Date: Fri, 01 Dec 2023 00:00:00 GMT"; hcf.response_body_sha256=cf_sha; hcf.request_start_uptime_msc=500000; hcf.request_end_uptime_msc=500100; hcf.before=q1; hcf.after=q1b;
   records[1].binding=b; records[1].sequence=2; records[1].lineage_id="lineage-1"; records[1].kind="http"; records[1].previous_digest=prev; AZOperatingTestHttpPayload(hcf,records[1].payload);
   AZOperatingProofRecordDigest(records[1],records[1].digest,error); prev=records[1].digest;
   AZClockHttpProof hg; hg.source="google_generate_204"; hg.status=204; hg.response_headers="Date: Fri, 01 Dec 2023 00:00:01 GMT"; hg.response_body_sha256=g_sha; hg.request_start_uptime_msc=500100; hg.request_end_uptime_msc=500200; hg.before=q1; hg.after=q1b;
   records[2].binding=b; records[2].sequence=3; records[2].lineage_id="lineage-1"; records[2].kind="http"; records[2].previous_digest=prev; AZOperatingTestHttpPayload(hg,records[2].payload);
   AZOperatingProofRecordDigest(records[2],records[2].digest,error); prev=records[2].digest;
   AZClockLeaseProof lp; lp.lease=AZOperatingTestLease("ea-1","n-1",map_digest); lp.cloudflare_http_record=2; lp.google_http_record=3;
   records[3].binding=b; records[3].sequence=4; records[3].lineage_id="lineage-1"; records[3].kind="lease"; records[3].previous_digest=prev; AZOperatingTestLeaseProofPayload(lp,records[3].payload);
   AZOperatingProofRecordDigest(records[3],records[3].digest,error); prev=records[3].digest;
   AZClockQuoteProof qf; qf.symbol="NAS100"; qf.server_msc=from_server*1000; qf.observed_uptime_msc=500000; qf.active_lease_record=4; qf.bid=100; qf.ask=100.01;
   records[4].binding=b; records[4].sequence=5; records[4].lineage_id="lineage-1"; records[4].kind="quote"; records[4].previous_digest=prev; AZOperatingTestQuotePayload(qf,records[4].payload);
   AZOperatingProofRecordDigest(records[4],records[4].digest,error); prev=records[4].digest;
   AZClockQuoteProof qt; qt.symbol="NAS100"; qt.server_msc=to_server*1000; qt.observed_uptime_msc=500001; qt.active_lease_record=4; qt.bid=100; qt.ask=100.01;
   records[5].binding=b; records[5].sequence=6; records[5].lineage_id="lineage-1"; records[5].kind="quote"; records[5].previous_digest=prev; AZOperatingTestQuotePayload(qt,records[5].payload);
   AZOperatingProofRecordDigest(records[5],records[5].digest,error); prev=records[5].digest;
   AZClockStepProof sp; sp.from_quote_record=5; sp.to_quote_record=6; sp.lease_record=4; sp.row=step_row;
   records[6].binding=b; records[6].sequence=7; records[6].lineage_id="lineage-1"; records[6].kind="step"; records[6].previous_digest=prev; AZOperatingTestStepPayload(sp,records[6].payload);
   AZOperatingProofRecordDigest(records[6],records[6].digest,error); prev=records[6].digest;
   if(use_coalesce)
   {
      AZClockCoalesceProof cp; cp.prior_coverage_digest=coalesce_prior; ArrayResize(cp.step_records,1); cp.step_records[0]=7; cp.row=step_row;
      records[7].binding=b; records[7].sequence=8; records[7].lineage_id="lineage-1"; records[7].kind="coalesce"; records[7].previous_digest=prev; AZOperatingTestCoalescePayload(cp,records[7].payload);
      AZOperatingProofRecordDigest(records[7],records[7].digest,error);
   }
   uchar wrapped[]; string batch_name="";
   if(!AZOperatingEncodeProofBatch(records,"","",wrapped,batch_name,error)) return false;
   string batch_sha=""; AZBinaryDigest(wrapped,batch_sha); store.PutBatch(batch_name,wrapped);
   head.binding=b; head.first_sequence=1; head.last_sequence=count; head.last_digest=records[count-1].digest;
   head.last_batch_name=batch_name; head.last_batch_sha256=batch_sha; head.retained_record_count=count; head.retained_byte_count=ArraySize(wrapped);
   string manifest=""; AZOperatingProofHeadDigest(head,manifest,error); head.manifest_digest=manifest; return true;
}
void AZOperatingFixCases()
{
   AZError error; AZBinding b=AZOperatingTestBinding(); AZClockMap map=AZOperatingTestMap(); string map_digest=""; AZClockMapDigest(map,map_digest,error);
   // F-C1: the exact five-argument form refuses explicitly, with no
   // state change, even for a generation-1 proposal (where the old
   // delegating wrapper would have failed closed only indirectly).
   AZState fix_original; fix_original.controls.configuration.binding=b; fix_original.controls.configuration.id="cfg-1"; fix_original.controls.configuration.version="v1";
   fix_original.controls.configuration.clock=map; fix_original.controls.configuration.confirmed=true;
   AZClockLeasePolicy fix_policy=AZOperatingTestPolicy(map_digest,1,10800);
   AZClockRecoveryProposal fix_proposal; fix_proposal.historical=map; fix_proposal.policy=fix_policy;
   fix_proposal.candidate_lease=AZOperatingTestLease("ea-1","n-1",map_digest);
   AZClockProofHead fix_empty_head; fix_empty_head.binding=b; fix_empty_head.first_sequence=0; fix_empty_head.last_sequence=0; fix_proposal.proof_head=fix_empty_head;
   CAZMemoryProofStore fix_store; CAZClockRuntime fix_runtime; AZState fix_candidate;
   fix_candidate.controls.configuration.id="unmodified-candidate";
   AZAssert(!AZClockRecoveryStage(fix_original,fix_proposal,fix_store,fix_runtime,fix_candidate,error) && error.code=="clock_recovery_checkpoint_required" && fix_candidate.controls.configuration.id=="unmodified-candidate","operating_fix_recovery_stage_five_arg_refuses");
   // F-C3: preserved digest covers contents, not counts. One feed bar,
   // one region and one attempt; changing any content changes the
   // digest at the same counts, and the canonical text carries the
   // version line and the collection identity.
   AZState preserved_state=fix_original;
   preserved_state.controls.configuration.source_id="src-1"; preserved_state.controls.configuration.build_hash=AZOperatingTestHex("a"); preserved_state.controls.configuration.reference_hash=AZOperatingTestHex("b");
   ArrayResize(preserved_state.feed.m5,1); preserved_state.feed.m5[0].id="bar-1"; preserved_state.feed.m5[0].timeframe="M5"; preserved_state.feed.m5[0].server_open=1700000000; preserved_state.feed.m5[0].server_close=1700000300; preserved_state.feed.m5[0].open=100; preserved_state.feed.m5[0].high=101; preserved_state.feed.m5[0].low=99; preserved_state.feed.m5[0].close=100.5; preserved_state.feed.m5[0].volume=10;
   ArrayResize(preserved_state.consumed_regions,1); preserved_state.consumed_regions[0].region_id="region-1"; preserved_state.consumed_regions[0].structure_id="struct-1"; preserved_state.consumed_regions[0].utc="2023-11-14T22:13:20Z"; preserved_state.consumed_regions[0].setup_id="setup-1"; preserved_state.consumed_regions[0].low=99; preserved_state.consumed_regions[0].high=101; preserved_state.consumed_regions[0].entered=1699989200;
   ArrayResize(preserved_state.attempts,1); preserved_state.attempts[0].id="attempt-1"; preserved_state.attempts[0].setup_id="setup-1"; preserved_state.attempts[0].utc="2023-11-14T22:13:20Z"; preserved_state.attempts[0].status="filled";
   preserved_state.controller.last_strategy_close=1700000300;
   AZOperatingClockCheckpoint preserved_checkpoint; preserved_checkpoint.last_server=1700000000; preserved_checkpoint.last_utc=1699989200; preserved_checkpoint.accepted_service_sequence=7;
   string preserved_text=AZOperatingPreservedStateText(preserved_state,preserved_checkpoint); string preserved_digest=""; AZOperatingTextDigest(preserved_text,preserved_digest);
   AZState changed_region=preserved_state; changed_region.consumed_regions[0].low=98; string changed_region_digest=""; AZOperatingTextDigest(AZOperatingPreservedStateText(changed_region,preserved_checkpoint),changed_region_digest);
   AZAssert(changed_region_digest!=preserved_digest,"operating_fix_preserved_region_content_changes_digest");
   AZState changed_bar=preserved_state; changed_bar.feed.m5[0].close=100.6; string changed_bar_digest=""; AZOperatingTextDigest(AZOperatingPreservedStateText(changed_bar,preserved_checkpoint),changed_bar_digest);
   AZAssert(changed_bar_digest!=preserved_digest,"operating_fix_preserved_bar_content_changes_digest");
   AZState changed_collection=preserved_state; changed_collection.controls.configuration.id="cfg-2"; string changed_collection_digest=""; AZOperatingTextDigest(AZOperatingPreservedStateText(changed_collection,preserved_checkpoint),changed_collection_digest);
   AZAssert(changed_collection_digest!=preserved_digest,"operating_fix_preserved_collection_changes_digest");
   AZAssert(StringFind(preserved_text,"az03-preserved-v1")==0 && StringFind(preserved_text,"collection|cfg-1")>=0,"operating_fix_preserved_text_markers");
   // F-C5: a consumed region entered inside the new view passes; one
   // entered far outside it refuses with operating_recovery_consumed_region.
   AZClockLeasePolicy confirmed_policy=AZOperatingTestPolicy(map_digest,1,10800); confirmed_policy.confirmed=true;
   AZOperatingClockCheckpoint recovery_checkpoint; recovery_checkpoint.policy=confirmed_policy; recovery_checkpoint.last_server=1700000000; recovery_checkpoint.last_utc=1699989200; recovery_checkpoint.accepted_service_sequence=7;
   AZClockMap recovery_map=map; ArrayResize(recovery_map.rows,3);
   recovery_map.rows[2].server_from=1700003600; recovery_map.rows[2].server_until=1700007200; recovery_map.rows[2].utc_from=1699992800; recovery_map.rows[2].utc_until=1699996400; recovery_map.rows[2].offset_seconds=10800; recovery_map.rows[2].provenance="broker"; recovery_map.rows[2].version="v1";
   recovery_map.server_until=1700007200;
   string recovery_map_digest=""; AZClockMapDigest(recovery_map,recovery_map_digest,error);
   AZClockLeasePolicy recovery_policy=AZOperatingTestPolicy(recovery_map_digest,2,10800); recovery_policy.id="policy-2";
   AZClockRecoveryProposal recovery_proposal; recovery_proposal.historical=recovery_map; recovery_proposal.policy=recovery_policy;
   recovery_proposal.candidate_lease=AZOperatingTestLease("ea-1","n-1",recovery_map_digest); recovery_proposal.candidate_lease.policy_id="policy-2"; recovery_proposal.candidate_lease.policy_generation=2;
   recovery_proposal.proof_head=fix_empty_head;
   AZState inside_state=preserved_state; inside_state.controls.configuration.clock=map;
   ArrayResize(inside_state.consumed_regions,1); inside_state.consumed_regions[0].entered=1699989200;
   AZState inside_candidate; AZOperatingClockCheckpoint inside_staged;
   AZAssert(AZClockRecoveryStageWithCheckpoint(inside_state,recovery_checkpoint,recovery_proposal,fix_store,fix_runtime,inside_candidate,inside_staged,error),"operating_fix_consumed_region_inside_view_passes");
   AZState outside_state=inside_state; outside_state.consumed_regions[0].entered=1800000000;
   AZState outside_candidate; AZOperatingClockCheckpoint outside_staged;
   AZAssert(!AZClockRecoveryStageWithCheckpoint(outside_state,recovery_checkpoint,recovery_proposal,fix_store,fix_runtime,outside_candidate,outside_staged,error) && error.code=="operating_recovery_consumed_region","operating_fix_consumed_region_outside_view_refused");
   // F-C6a: replay Date parsing and cache detection mirror AZParseHttpDate.
   long parsed_date=0; AZAssert(AZOperatingReplayHttpDate("Date: Fri, 01 Dec 2023 00:00:00 GMT",parsed_date,error) && parsed_date==1701388800,"operating_fix_replay_http_date_parses");
   AZAssert(AZOperatingReplayCached("Date: Fri, 01 Dec 2023 00:00:00 GMT\nAge: 5") && !AZOperatingReplayCached("Date: Fri, 01 Dec 2023 00:00:00 GMT\nAge: 0"),"operating_fix_replay_http_cache_detected");
   // F-C6b: a step inside its lease window replays; a step whose UTC
   // span starts exactly at lease expiry refuses (window check, not a
   // quote-agreement failure: its quotes agree with each other).
   AZClockRow valid_row; valid_row.server_from=1700000000; valid_row.server_until=1700000001; valid_row.utc_from=1699989200; valid_row.utc_until=1699989201; valid_row.offset_seconds=10800; valid_row.provenance="broker"; valid_row.version="v1";
   AZClockProofRecord valid_records[]; CAZMemoryProofStore valid_store; AZClockProofHead valid_head; AZClockLineage no_lineages[]; AZClockCoverage valid_replayed;
   AZAssert(AZOperatingFixBuildReplay(valid_row,1700000000,1700000001,"",false,valid_records,valid_store,valid_head,error) && AZClockProofReplay(valid_head,valid_store,no_lineages,valid_replayed,error) && ArraySize(valid_replayed.rows)==1,"operating_fix_replay_step_inside_window");
   AZClockRow expired_row; expired_row.server_from=1700000600; expired_row.server_until=1700000601; expired_row.utc_from=1699989800; expired_row.utc_until=1699989801; expired_row.offset_seconds=10800; expired_row.provenance="broker"; expired_row.version="v1";
   AZClockProofRecord expired_records[]; CAZMemoryProofStore expired_store; AZClockProofHead expired_head; AZClockCoverage expired_replayed;
   AZAssert(AZOperatingFixBuildReplay(expired_row,1700000600,1700000601,"",false,expired_records,expired_store,expired_head,error) && !AZClockProofReplay(expired_head,expired_store,no_lineages,expired_replayed,error) && error.code=="operating_step_proof","operating_fix_replay_step_at_expiry_refused");
   // F-C6c: a coalesce with a wrong prior digest refuses; with the
   // pre-coverage digest over the single step row it replays to one row.
   AZClockProofRecord wrong_records[]; CAZMemoryProofStore wrong_store; AZClockProofHead wrong_head; AZClockCoverage wrong_replayed;
   AZAssert(AZOperatingFixBuildReplay(valid_row,1700000000,1700000001,AZOperatingTestHex("0"),true,wrong_records,wrong_store,wrong_head,error) && !AZClockProofReplay(wrong_head,wrong_store,no_lineages,wrong_replayed,error) && error.code=="operating_coalesce_proof","operating_fix_replay_coalesce_wrong_prior_refused");
   AZClockCoverage pre_cov; pre_cov.binding=b; pre_cov.historical_digest=map_digest; pre_cov.previous_digest=""; pre_cov.policy_generation=1; pre_cov.sequence=1; pre_cov.digest="";
   ArrayResize(pre_cov.rows,1); pre_cov.rows[0]=valid_row; ArrayResize(pre_cov.row_proof_records,1); pre_cov.row_proof_records[0]=7;
   AZClockProofRecord probe_records[]; CAZMemoryProofStore probe_store; AZClockProofHead probe_head;
   AZOperatingFixBuildReplay(valid_row,1700000000,1700000001,"",false,probe_records,probe_store,probe_head,error);
   ArrayResize(pre_cov.proof_chain_digests,1); pre_cov.proof_chain_digests[0]=probe_records[6].digest;
   string correct_prior=""; AZOperatingCoverageDigest(pre_cov,correct_prior,error);
   AZClockProofRecord good_records[]; CAZMemoryProofStore good_store; AZClockProofHead good_head; AZClockCoverage good_replayed;
   AZAssert(AZOperatingFixBuildReplay(valid_row,1700000000,1700000001,correct_prior,true,good_records,good_store,good_head,error) && AZClockProofReplay(good_head,good_store,no_lineages,good_replayed,error) && ArraySize(good_replayed.rows)==1 && good_replayed.row_proof_records[0]==8,"operating_fix_replay_coalesce_correct_prior");
   // F-C7: first recovery from a generation-0 checkpoint appends no
   // degenerate lineage-0; the new lineage is the only lineage.
   AZOperatingClockCheckpoint first_checkpoint; first_checkpoint.policy=AZOperatingTestPolicy(map_digest,0,10800); first_checkpoint.policy.confirmed=true;
   first_checkpoint.last_server=1700000000; first_checkpoint.last_utc=1699989200; first_checkpoint.accepted_service_sequence=0;
   AZAssert(first_checkpoint.proof_head.last_sequence==0 && ArraySize(first_checkpoint.coverage.rows)==0 && ArraySize(first_checkpoint.lineages)==0,"operating_empty_checkpoint_has_no_authority");
   AZClockLeasePolicy first_policy=AZOperatingTestPolicy(recovery_map_digest,1,10800); first_policy.id="policy-1";
   AZClockRecoveryProposal first_proposal; first_proposal.historical=recovery_map; first_proposal.policy=first_policy;
   first_proposal.candidate_lease=AZOperatingTestLease("ea-1","n-1",recovery_map_digest); first_proposal.candidate_lease.policy_id="policy-1"; first_proposal.candidate_lease.policy_generation=1;
   first_proposal.proof_head=fix_empty_head;
   AZState first_candidate; AZOperatingClockCheckpoint first_staged;
   string expected_lineage_1=""; AZClockLineageId(first_policy,expected_lineage_1,error);
   Print("AZ03 recovery first input generation=",first_checkpoint.policy.generation," rows=",ArraySize(first_checkpoint.coverage.rows)," proof_sequence=",first_checkpoint.proof_head.last_sequence," prior_lineages=",ArraySize(first_checkpoint.lineages));
   bool first_recovered=AZClockRecoveryStageWithCheckpoint(preserved_state,first_checkpoint,first_proposal,fix_store,fix_runtime,first_candidate,first_staged,error);
   Print("AZ03 recovery first ok=",first_recovered," code=",error.code," lineages=",ArraySize(first_staged.lineages)," expected_id_match=",ArraySize(first_staged.lineages)==1 && first_staged.lineages[0].id==expected_lineage_1);
   AZAssert(first_recovered && ArraySize(first_staged.lineages)==1 && first_staged.lineages[0].id==expected_lineage_1,"operating_fix_first_recovery_single_lineage");
}
void AZControllerClockExtensionCases()
{
   AZClockAppendBoundaryCases();
   AZClockPopulatedControllerCases();
   AZError error; CAZExecutionBroker broker; CAZMutableState unused; AZSetup setup; AZReadiness ready;
   AZControllerFixture(broker,unused,setup,ready,"9810"); broker.refresh_uptime=true; AZBinding b=unused.value.envelope.binding;
   CAZFixtureRates rates; AZFixtureSource(rates); rates.fail_read=true; CAZControllerService service; CAZController controller;
   AZAssert(controller.Init(AZStateRoot(),b,az_controller_build,az_controller_reference,error,GetPointer(broker),GetPointer(rates),GetPointer(service),false),"clock_extension_init");
   AZControlRequest request; request.binding=b; request.action="configuration"; request.configuration=AZControllerConfiguration(broker,b);
   AZAssert(controller.Stage(request,error) && controller.Confirm(error),"clock_extension_initial_configuration");
   service.absent=false; service.value.binding=b; service.value.id="extension-service"; service.value.calendar_status="ready"; service.value.calendar=ready.calendar;
   AZControllerClockProof(service.value,b,broker.account.server_epoch); service.value.sequence=7;
   service.value.produced_server=broker.account.server_epoch; service.value.expires_server=broker.account.server_epoch+600;
   AZControllerRefreshService(controller,error);
   AZState original,after; controller.State(original); request.action="clock_extension";
   request.configuration=original.controls.configuration; request.configuration.confirmed=false;
   request.configuration.clock=AZClockExtensionFixture(original.strategy.map);
   AZControlRequest valid=request;
   for(int mode=0;mode<13;mode++)
   {
      request=valid;
      if(mode==0) request.configuration.clock.rows[0].offset_seconds++;
      if(mode==1) request.configuration.clock.ny_rows[0].offset_seconds=-14400;
      if(mode==2) request.configuration.version="changed-collection-identity";
      if(mode==3) request.configuration.be_policy.reserve_per_lot.value++;
      if(mode==4) request.configuration.clock.rows[1].server_from--;
      if(mode==5) { request.configuration.clock.rows[1].utc_from--; request.configuration.clock.rows[1].server_from--; }
      if(mode==6) request.configuration.clock.map_version="changed-lineage";
      if(mode==7) request.configuration.clock.evidence_id=original.strategy.map.evidence_id;
      if(mode==8) request.configuration.clock=original.strategy.map;
      if(mode==9) request.action="configuration";
      if(mode==10) request.configuration.clock.envelope.time_basis="utc";
      if(mode==11) { ArrayResize(broker.account.orders,1); broker.account.orders[0].ticket="555"; AZSealSnapshot(broker.account,error); }
      if(mode==12)
      {
         AZBrokerPosition p; p.ticket="556"; p.identifier="557"; p.magic="0"; p.symbol=b.symbol; p.direction="long";
         p.entry=1000; p.lots=1; p.stop=950; p.target=1112.5; p.quote=broker.account.quote; p.spec=broker.account.economics[0].spec;
         p.quote_ready=true; p.spec_ready=true; p.valuation_ready=true; p.remaining_price_loss=49; p.future_cost_reserve=42; p.margin=100;
         p.economics_id=broker.account.economics[0].id; ArrayResize(broker.account.positions,1); broker.account.positions[0]=p;
         AZSealSnapshot(broker.account,error); AZAssert(AZSnapshotValid(broker.account,error),"clock_extension_exposure_fixture_is_valid_snapshot");
      }
      AZState before; controller.State(before); string digest=AZClockStateDigest(before);
      bool denied=!(controller.Stage(request,error) && controller.Confirm(error)); controller.State(after);
      AZAssert(denied && StringLen(digest)==64 && AZClockStateDigest(after)==digest,"clock_extension_reject_without_mutation_"+IntegerToString(mode));
      ArrayResize(broker.account.orders,0); ArrayResize(broker.account.positions,0); AZSealSnapshot(broker.account,error);
   }
   request.action="Live"; bool requested=controller.Stage(request,error) && controller.Confirm(error);
   AZState before_live; controller.State(before_live); string live_digest=AZClockStateDigest(before_live); request=valid;
   bool live_denied=!(controller.Stage(request,error) && controller.Confirm(error)); controller.State(after);
   AZAssert(requested && live_denied && AZClockStateDigest(after)==live_digest,"clock_extension_refuses_requested_live_even_without_activation");
   request.action="Observe"; AZAssert(controller.Stage(request,error) && controller.Confirm(error),"clock_extension_restore_requested_observe");
   request=valid; bool extended=controller.Stage(request,error) && controller.Confirm(error); controller.State(after);
   AZAssert(extended && ArraySize(after.strategy.map.rows)==2 && after.controls.configuration.id==original.controls.configuration.id &&
      after.controls.configuration.version==original.controls.configuration.version && after.controller.service_sequence==7 &&
      after.controller.service_digest==original.controller.service_digest,"clock_extension_preserves_collection_and_service_floor");
   controller.Readiness(ready,error);
   AZAssert(extended && StringLen(ready.clock.id)==0,"clock_extension_old_service_map_loses_clock_capability");
   service.value.clock=request.configuration.clock; service.value.sequence=8; AZControllerRefreshService(controller,error); controller.Readiness(ready,error); controller.State(after);
   AZAssert(extended && StringLen(ready.clock.id)>0 && after.controller.service_sequence==8,"clock_extension_requires_matching_newer_service");
   string ext_digest=""; AZServiceDigest(service.value,ext_digest);
   controller.Shutdown(); CAZController restart;
   bool restored=restart.Init(AZStateRoot(),b,az_controller_build,az_controller_reference,error,GetPointer(broker),GetPointer(rates),GetPointer(service),false); restart.State(after);
   AZAssert(extended && restored && ArraySize(after.strategy.map.rows)==2 && after.controller.service_sequence==8 && broker.sends==0,"clock_extension_literal_restart_without_send");
   AZAssert(extended && restored && after.controller.service_digest==ext_digest && StringLen(ext_digest)==64,"round20_item3_extension_service_digest_persists_across_restart"); restart.Shutdown();
   AZOperatingClockCases();
   AZOperatingFixCases();
}
#endif
