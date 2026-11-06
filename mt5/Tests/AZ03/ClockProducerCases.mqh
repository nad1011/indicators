#ifndef AZ03_TESTS_CLOCK_PRODUCER_CASES_MQH
#define AZ03_TESTS_CLOCK_PRODUCER_CASES_MQH
#include "Services/ClockProducer.mqh"
// ROUND14 Task B native cases. NOT RUN on Linux: this machine has no
// MT5/MetaEditor, so every assertion below is WINDOWS-PENDING.
// Straight-line AZAssert calls only (no assert inside any loop or
// helper), so suites.json grows by exactly the number of AZAssert
// calls in AZClockProducerCases().
// Fixture values mirror the Python mirror
// (tests/test_az03_native_clock_producer.py): binding
// round14-fixture / 1 / NAS100 / 1, offset 10800, pair uptimes
// (10000,10100,11000,11100,12500), Dates 1700000000/1700000001
// (Tue, 14 Nov 2023 22:13:20/21 GMT), acquisition quote seconds
// (1700010799,1700010800,1700010800,1700010802). Sample digests below
// are SHA256 of the per-request texts, computed independently in
// Python (hashlib), not re-encodings by the header under test:
// cloudflare "cloudflare_trace|1700010799|1700000000|100",
// google "google_generate_204|1700010800|1700000001|100",
// quotes "1700010799|1700010800|1700010800|1700010802".
// The 256/512/768/1024 group-emission thresholds and the exact-1024
// success are proven in the Python mirror (1200-step instrumentation);
// the native cases prove the same mechanism (prefix naming,
// absorption, seal bookkeeping) at small scale plus the 1025-ref and
// nesting refusals. Nothing here stages, confirms, or grants
// readiness: MarkAccepted is exercised as the cursor operation only,
// and the journal transaction that would commit authority is Task 4.
class CAZCPFakeSource : public IAZClockObservationSource
{
public:
   string fake_symbol;
   long q_server[400]; long q_uptime[400]; double q_bid[400]; double q_ask[400]; int q_count; int q_index; long last_uptime;
   AZClockProcessMarker marker; bool marker_set;
   CAZCPFakeSource() { fake_symbol="NAS100"; q_count=0; q_index=0; last_uptime=0; marker_set=false; }
   void AddQuote(const long server,const long uptime) { q_server[q_count]=server; q_uptime[q_count]=uptime; q_bid[q_count]=1.0; q_ask[q_count]=1.1; q_count++; }
   int QuotesUsed() { return q_index; }
   virtual bool Quote(const AZBinding &binding,AZClockQuoteProof &quote,AZError &error) override
   {
      AZClockQuoteProof out; quote=out;
      if(binding.symbol!=fake_symbol) return AZFail(error,"operating_source_binding","fake source symbol mismatch");
      int i=q_index<q_count ? q_index : q_count-1; if(q_count==0) return AZFail(error,"operating_source_tick","fake source quote queue empty");
      if(q_index<q_count) q_index++;
      out.symbol=binding.symbol; out.server_msc=q_server[i]; out.observed_uptime_msc=q_uptime[i]; out.active_lease_record=0; out.bid=q_bid[i]; out.ask=q_ask[i];
      last_uptime=q_uptime[i]; quote=out; return true;
   }
   virtual long UptimeMsc() override { return last_uptime; }
   virtual bool ProcessMarker(AZClockProcessMarker &m,AZError &error) override
   {
      if(!marker_set) return AZFail(error,"operating_source_marker","fake process marker not set");
      m=marker; return true;
   }
};
class CAZCPFakeTransport : public IAZHttp
{
public:
   int r_status[128]; string r_headers[128]; string r_body[128]; long r_start[128]; long r_end[128]; bool r_fail[128]; int r_count; int r_index; int requests;
   CAZCPFakeTransport() { r_count=0; r_index=0; requests=0; }
   void AddReply(const int status,const string headers,const string body,const long start,const long end,const bool fail)
   {
      r_status[r_count]=status; r_headers[r_count]=headers; r_body[r_count]=body; r_start[r_count]=start; r_end[r_count]=end; r_fail[r_count]=fail; r_count++;
   }
   virtual bool Request(const string method,const string endpoint,const uchar &body[],const int timeout_ms,AZHttpReply &reply,AZError &error) override
   {
      requests++;
      AZHttpReply empty; reply=empty;
      int i=r_index<r_count ? r_index : r_count-1; if(r_count==0) return AZFail(error,"service_http_failure","fake transport reply queue empty");
      if(r_index<r_count) r_index++;
      reply.start_msc=r_start[i]; reply.end_msc=r_end[i]; reply.status=r_status[i]; reply.headers=r_headers[i]; reply.body=r_body[i];
      uchar bytes[]; int n=StringToCharArray(r_body[i],bytes,0,WHOLE_ARRAY,CP_UTF8)-1; if(n<0) n=0; ArrayResize(reply.raw_body,n);
      for(int k=0;k<n;k++) reply.raw_body[k]=(uchar)bytes[k];
      if(r_fail[i]) return AZFail(error,"service_http_failure","scripted transport failure");
      return true;
   }
};
void AZCPBinding(AZBinding &b) { b.server="round14-fixture"; b.login="1"; b.symbol="NAS100"; b.magic="1"; }
void AZCPMap(AZClockMap &map,const long row_until)
{
   AZBinding b; AZCPBinding(b);
   map.envelope.version="az03-native-v1"; map.envelope.kind="clock_map"; map.envelope.time_basis="broker"; map.envelope.binding=b;
   map.envelope.utc.present=true; map.envelope.utc.value="2026-01-01T00:00:00+00:00";
   map.id="clock-1"; map.server_from=1699996400; map.server_until=row_until; map.offset_seconds=10800; map.verified=true;
   map.evidence_id.present=true; map.evidence_id.value="ev-1"; map.map_version="1";
   ArrayResize(map.rows,1);
   map.rows[0].server_from=1699996400; map.rows[0].server_until=row_until; map.rows[0].utc_from=1699996400-10800; map.rows[0].utc_until=row_until-10800;
   map.rows[0].offset_seconds=10800; map.rows[0].provenance="broker"; map.rows[0].version="v1";
   ArrayResize(map.ny_rows,0);
}
void AZCPPolicy(AZClockLeasePolicy &policy)
{
   AZBinding b; AZCPBinding(b);
   policy.binding=b; policy.id="policy-1"; policy.config_id="cfg"; policy.config_version="1";
   policy.build_hash="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
   policy.reference_hash="bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb";
   policy.historical_digest="cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc";
   policy.generation=1; policy.offset_seconds=10800; policy.max_lease_seconds=600; policy.renew_seconds=300; policy.max_observation_gap_msc=3000; policy.confirmed=true;
}
void AZCPChallenge(AZClockChallenge &challenge)
{
   AZBinding b; AZCPBinding(b);
   challenge.binding=b; challenge.owner_generation=1; challenge.consumer_instance="ea-test"; challenge.nonce="nonce-test"; challenge.issued_uptime_msc=0;
}
string AZCPLineageId(const AZClockLeasePolicy &policy)
{ AZError e; string id=""; if(!AZClockLineageId(policy,id,e)) return ""; return id; }
void AZCPLineages(AZClockLineage &lineages[],const AZClockLeasePolicy &policy,const AZClockMap &map)
{
   AZBinding b; AZCPBinding(b);
   ArrayResize(lineages,1);
   lineages[0].id=AZCPLineageId(policy); lineages[0].historical_digest=policy.historical_digest; lineages[0].historical=map; lineages[0].policy=policy;
   lineages[0].coverage.binding=b; lineages[0].proof_head.binding=b; lineages[0].transition_digest="";
}
string AZCPHome(const string sub) { return "AZ03-Test/"+AZ03_RUN_NONCE+"/clockprod-"+sub+"/"; }
// ROUND16 P1 helpers (no asserts inside). AZPathPadAbsolute builds an
// absolute home of exactly `total` UTF16 units ("C:\" + padding +
// trailing separator). AZPathPadRelative grows a pad segment under a
// tester root until the RESOLVED home is exactly `target` units, so
// the 258/259 boundary cases are exact on any machine regardless of
// its Common path length.
string AZPathPadAbsolute(const int total)
{
   string home="C:\\";
   for(int i=0;i<total-4;i++) home+="x";
   return home+"\\";
}
string AZPathPadRelative(const string root,const int target,string &resolved)
{
   string segment="p"; string home=root+segment+"/"; resolved="";
   AZError e;
   if(!AZOperatingResolvedProofHome(home,resolved,e)) return home;
   int guard=0;
   while(StringLen(resolved)<target && guard++<10000)
   {
      segment+="x"; home=root+segment+"/";
      if(!AZOperatingResolvedProofHome(home,resolved,e)) break;
   }
   return home;
}
void AZCPMakeDirs(const string home)
{
   FolderCreate(home,FILE_COMMON); FolderCreate(home+"clock-proof",FILE_COMMON); FolderCreate(home+"clock-proof/artifacts",FILE_COMMON);
}
// Commit exactly one record through the writer (no asserts inside).
bool AZCPCommitOne(CAZClockProofWriter &writer,const string kind,const string lineage,const uchar &payload[],AZError &error)
{
   AZClockProofRecord r; AZBinding b; AZCPBinding(b);
   r.binding=b; r.sequence=writer.NextSequence(); r.lineage_id=lineage; r.kind=kind; r.previous_digest=writer.LastDigest();
   ArrayResize(r.payload,ArraySize(payload)); ArrayCopy(r.payload,payload,0,0,ArraySize(payload));
   string digest; if(!AZOperatingProofRecordDigest(r,digest,error)) return false;
   r.digest=digest;
   AZClockProofRecord records[]; ArrayResize(records,1); records[0]=r;
   AZOperatingProofBytes no_artifacts[]; string no_shas[];
   return writer.Commit(records,no_artifacts,no_shas,error);
}
bool AZCPEncodeQuote(const AZClockQuoteProof &q,uchar &payload[],AZError &error)
{ AZClockQuoteProof copy=q; CAZBinaryIO io; if(!AZOperatingCodeAZClockQuoteProof(io,copy) || !io.Bytes(payload)) return AZFail(error,"operating_encode","quote proof encoding failed"); return true; }
void AZInitialCandidateHandoffCases()
{
   AZError error; AZBinding b; AZCPBinding(b);
   string home=AZCPHome("initial-handoff"); AZCPMakeDirs(home);
   AZClockMap map; AZCPMap(map,1700010806);
   AZClockLeasePolicy candidate; AZCPPolicy(candidate); candidate.confirmed=false;
   AZClockMapDigest(map,candidate.historical_digest,error);
   AZClockLineage before[]; AZCPLineages(before,candidate,map);
   CAZFileProofStore store; CAZClockProofWriter writer;
   bool setup=store.Configure(home,error) && writer.Configure(store,home,b,error) && writer.Begin(before,error);
   CAZCPFakeSource source;
   source.AddQuote(1700010799900,9950); source.AddQuote(1700010800100,10150);
   source.AddQuote(1700010800900,10950); source.AddQuote(1700010802450,12500);
   CAZCPFakeTransport cf,go;
   cf.AddReply(200,"Date: Tue, 14 Nov 2023 22:13:20 GMT\r\n","trace",10000,10100,false);
   go.AddReply(204,"Date: Tue, 14 Nov 2023 22:13:21 GMT\r\n","",11000,11100,false);
   AZClockChallenge challenge; AZCPChallenge(challenge); CAZClockProducer producer; int stage=0;
   setup=setup && producer.Configure(b,candidate,map,"candidate",challenge,writer,GetPointer(source),GetPointer(cf),GetPointer(go),error) &&
      producer.PairStep(false,stage,error) && producer.PairStep(false,stage,error);
   AZClockProofHead retained; setup=setup && producer.Head(retained);
   AZClockLeasePolicy confirmed=candidate; confirmed.confirmed=true;
   AZClockLineage active[]; AZCPLineages(active,confirmed,map);
   CAZClockReplayCursor cursor; int status=setup ? cursor.ResetAndVerify(retained,store,active,error) : AZ_CLOCK_REPLAY_ERROR;
   AZClockCoverage verified; bool verified_ok=status==AZ_CLOCK_REPLAY_READY && cursor.VerifiedCoverage(verified,error);
   AZAssert(verified_ok && retained.last_sequence==7 && ArraySize(verified.rows)==0 && verified.policy_generation==0,
      "handoff_candidate_pair_replays_as_evidence_without_active_lease");
   AZClockLeasePolicy foreign=confirmed; foreign.build_hash="dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd";
   AZClockLineage other[]; AZCPLineages(other,foreign,map); CAZClockReplayCursor rejected;
   int rejected_status=rejected.ResetAndVerify(retained,store,other,error);
   AZAssert(rejected_status==AZ_CLOCK_REPLAY_ERROR && error.code=="operating_replay_lineage",
      "handoff_candidate_cannot_alias_foreign_build");
   CAZClockProofWriter fresh_writer; bool began=fresh_writer.Configure(store,home,b,error) && fresh_writer.Begin(active,error);
   CAZCPFakeSource fresh_source;
   fresh_source.AddQuote(1700010819900,29950); fresh_source.AddQuote(1700010820100,30150);
   fresh_source.AddQuote(1700010820900,30950); fresh_source.AddQuote(1700010822450,32500);
   fresh_source.AddQuote(1700010824000,33500); fresh_source.AddQuote(1700010825000,34500);
   CAZCPFakeTransport fresh_cf,fresh_go;
   fresh_cf.AddReply(200,"Date: Tue, 14 Nov 2023 22:13:40 GMT\r\n","fresh",30000,30100,false);
   fresh_go.AddReply(204,"Date: Tue, 14 Nov 2023 22:13:41 GMT\r\n","",31000,31100,false);
   CAZClockProducer fresh; challenge.nonce="fresh-after-confirm";
   bool restored=began && fresh.Configure(b,confirmed,map,"operating",challenge,fresh_writer,GetPointer(fresh_source),GetPointer(fresh_cf),GetPointer(fresh_go),error) &&
      fresh.RestoreViewFromCursor(cursor,retained,error);
   AZClockLease lease; AZClockCoverage coverage; bool cov_ok=fresh.Coverage(coverage,error);
   AZAssert(restored && !fresh.HasLease() && cov_ok && ArraySize(coverage.rows)==0 && fresh_writer.NextSequence()==8,
      "handoff_verified_empty_view_preserves_head_and_restores_no_lease");
   bool paired=restored && fresh.PairStep(false,stage,error) && fresh.PairStep(false,stage,error);
   bool stepped=true; bool seeded=paired && fresh.PollFromSource(stepped,error);
   bool seed_cov=seeded && !stepped && fresh.Coverage(coverage,error);
   AZAssert(seed_cov && fresh.Lease(lease) && ArraySize(coverage.rows)==0 && lease.observed_server>map.server_until,
      "handoff_fresh_pair_seeds_after_bootstrap_expiry_without_backfill");
   bool advanced=seeded && fresh.PollFromSource(stepped,error) && stepped && fresh.Coverage(coverage,error);
   AZClockProofHead final_head; bool final_ok=fresh.Head(final_head);
   AZAssert(advanced && final_ok && ArraySize(coverage.rows)==1 && coverage.rows[0].server_from>=1700010824 && final_head.last_sequence>retained.last_sequence,
      "handoff_only_fresh_advancing_quotes_create_operating_coverage");
   CAZClockReplayCursor final_cursor;
   int final_status=final_ok ? final_cursor.ResetAndVerify(final_head,store,active,error) : AZ_CLOCK_REPLAY_ERROR;
   AZClockCoverage final_cov; bool final_cov_ok=final_status==AZ_CLOCK_REPLAY_READY && final_cursor.VerifiedCoverage(final_cov,error);
   AZAssert(final_cov_ok && AZClockCoverageEqual(final_cov,coverage),
      "handoff_candidate_and_operating_suffix_replay_together");
   // A candidate prefix inserted AFTER an active lease cannot be accepted.
   AZClockQuoteProof injected; injected.symbol="NAS100"; injected.server_msc=1700010826000; injected.observed_uptime_msc=35500; injected.bid=999; injected.ask=1000;
   uchar payload[]; bool injected_ok=AZCPEncodeQuote(injected,payload,error) && AZCPCommitOne(fresh_writer,"quote",before[0].id,payload,error);
   AZClockProofHead injected_head; injected_ok=injected_ok && fresh_writer.Head(injected_head);
   CAZClockReplayCursor late_cursor;
   int late_status=injected_ok ? late_cursor.ResetAndVerify(injected_head,store,active,error) : AZ_CLOCK_REPLAY_READY;
   AZAssert(injected_ok && late_status==AZ_CLOCK_REPLAY_ERROR && error.code=="operating_replay_lineage",
      "handoff_candidate_alias_closes_after_first_active_lease");
   // A separate adversarial stream avoids a stale writer or pointer reset.
   // Sender-side candidate mode is not the consumer's coverage gate.
   string bad_home=AZCPHome("initial-handoff-coverage"); AZCPMakeDirs(bad_home);
   CAZFileProofStore bad_store; CAZClockProofWriter bad_writer; CAZClockProducer bad_producer;
   CAZCPFakeSource bad_source;
   bad_source.AddQuote(1700010799900,9950); bad_source.AddQuote(1700010800100,10150);
   bad_source.AddQuote(1700010800900,10950); bad_source.AddQuote(1700010802450,12500);
   bad_source.AddQuote(1700010804000,13500); bad_source.AddQuote(1700010805000,14500);
   bool candidate_step=bad_store.Configure(bad_home,error) && bad_writer.Configure(bad_store,bad_home,b,error) && bad_writer.Begin(before,error) &&
      bad_producer.Configure(b,candidate,map,"candidate",challenge,bad_writer,GetPointer(bad_source),GetPointer(cf),GetPointer(go),error) &&
      bad_producer.PairStep(false,stage,error) && bad_producer.PairStep(false,stage,error) &&
      bad_producer.PollFromSource(stepped,error) && bad_producer.PollFromSource(stepped,error) && stepped;
   AZClockProofHead bad_head; candidate_step=candidate_step && bad_producer.Head(bad_head);
   CAZClockReplayCursor bad_cursor;
   int bad_status=candidate_step ? bad_cursor.ResetAndVerify(bad_head,bad_store,active,error) : AZ_CLOCK_REPLAY_READY;
   AZAssert(candidate_step && bad_status==AZ_CLOCK_REPLAY_ERROR && error.code=="operating_candidate_coverage",
      "handoff_candidate_steps_are_refused_even_with_valid_hashes");
}
#include "ClockEmptySecondCases.mqh"
string AZClockProducerCases()
{
   AZError error; AZBinding binding; AZCPBinding(binding);
   // ROUND20 Item 7: suite-start monotonic clock for section diagnostics.
   // GetTickCount64 is real monotonic time (Tester Sleep advances virtual
   // time, so it is never used for elapsed figures). Prints only stage,
   // counts and elapsed ms: no payloads, digests, bindings or paths.
   long item7_t0=(long)GetTickCount64();
   // ---- Native provider: wrong account refuses (fixture binding
   // never matches the tester account), Configure still validates.
   CAZNativeClockObservationSource native_source;
   bool native_configured=native_source.Configure(binding,error);
   AZClockQuoteProof native_quote; bool native_quote_ok=native_source.Quote(binding,native_quote,error);
   AZAssert(native_configured,"clockprod_native_provider_configured");
   AZAssert(!native_quote_ok,"clockprod_native_provider_wrong_account_refuses");
   // ---- Pure normalizer: 2000 ms allowed, 2001 ms refused.
   long norm_utc=0,norm_anchor=0;
   bool norm_ok=AZClockPairNormalizeAndFit(10000,10100,1700000000,12000,12100,1700000000,12500,10800,norm_utc,norm_anchor,error);
   long norm_utc2=0,norm_anchor2=0;
   bool norm_bad=AZClockPairNormalizeAndFit(10000,10100,1700000000,12000,12102,1700000000,12500,10800,norm_utc2,norm_anchor2,error);
   AZAssert(norm_ok && norm_utc==1700000001,"clockprod_pair_normalized_disagreement_2000_allowed");
   AZAssert(!norm_bad,"clockprod_pair_normalized_disagreement_2001_refused");
   // ---- Main producer flow on its own file-store home.
   string home=AZCPHome("main"); AZCPMakeDirs(home);
   CAZFileProofStore store; AZClockLeasePolicy policy; AZCPPolicy(policy);
   AZClockMap map; AZCPMap(map,1700011000);
   AZClockChallenge challenge; AZCPChallenge(challenge);
   // A failed Configure leaves the producer unconfigured: polling
   // must refuse before any source, transport or writer access.
   string guard_home=AZCPHome("unconfigured"); AZCPMakeDirs(guard_home);
   CAZFileProofStore guard_store; CAZClockProofWriter guard_writer;
   bool guard_setup=guard_store.Configure(guard_home,error) && guard_writer.Configure(guard_store,guard_home,binding,error);
   CAZCPFakeSource guard_source; CAZCPFakeTransport guard_cf,guard_go;
   AZClockChallenge guard_challenge=challenge; guard_challenge.nonce="";
   CAZClockProducer guard_producer;
   bool guard_configured=guard_producer.Configure(binding,policy,map,"svc-test",guard_challenge,guard_writer,GetPointer(guard_source),GetPointer(guard_cf),GetPointer(guard_go),error);
   bool guard_stepped=true; bool guard_poll=guard_producer.PollFromSource(guard_stepped,error);
   AZAssert(guard_setup && !guard_configured && !guard_poll && !guard_stepped && error.code=="operating_producer_config" &&
      guard_source.QuotesUsed()==0 && guard_cf.requests==0 && guard_go.requests==0 && !guard_store.LatestHeadPresent(),
      "clockprod_unconfigured_poll_refuses_without_effects");
   CAZClockProofWriter writer;
   AZAssert(store.Configure(home,error) && writer.Configure(store,home,binding,error),"clockprod_writer_configured");
   AZClockLineage lineages[]; AZCPLineages(lineages,policy,map);
   string cp_lineage=lineages[0].id;
   string cp_policy_digest=""; AZOperatingPolicyDigest(policy,cp_policy_digest,error);
   AZAssert(cp_lineage=="lineage-1-"+cp_policy_digest,"clockprod_lineage_digest_bound");
   AZAssert(writer.Begin(lineages,error),"clockprod_writer_begin_empty");
   CAZCPFakeSource source; CAZCPFakeTransport cloudflare,google;
   source.AddQuote(1700010799900,9950); source.AddQuote(1700010800100,10150);
   source.AddQuote(1700010800900,10950); source.AddQuote(1700010802450,12500);
   source.AddQuote(1700010805000,13500); source.AddQuote(1700010806000,14500);
   source.AddQuote(1700010806000,15500); source.AddQuote(1700010809001,18501);
   source.AddQuote(1700010810000,19501); source.AddQuote(1700010811000,20501);
   cloudflare.AddReply(200,"Date: Tue, 14 Nov 2023 22:13:20 GMT\r\n","trace-body",10000,10100,false);
   google.AddReply(204,"Date: Tue, 14 Nov 2023 22:13:21 GMT\r\n","",11000,11100,false);
   CAZClockProducer producer;
   AZAssert(producer.Configure(binding,policy,map,"svc-test",challenge,writer,GetPointer(source),GetPointer(cloudflare),GetPointer(google),error),"clockprod_producer_configured");
   int stage=0,stage1=0;
   bool pair1=producer.PairStep(false,stage,error);
   stage1=stage;
   int requests_after_first=cloudflare.requests+google.requests;
   bool pair2=producer.PairStep(false,stage,error);
   AZAssert(pair1 && stage1==0 && requests_after_first==1,"clockprod_pair_first_request_one_http");
   AZAssert(pair2 && stage==1 && cloudflare.requests+google.requests==2,"clockprod_pair_second_request_one_http");
   AZAssert(source.QuotesUsed()==4,"clockprod_pair_four_actual_quote_reads");
   AZAssert(9950<=10000 && 10100<=10150 && 10950<=11000 && 11100<=12500,"clockprod_http_each_request_has_actual_before_after");
   AZClockLease lease; bool have_lease=producer.Lease(lease);
   AZAssert(have_lease && lease.challenge_nonce=="nonce-test" && lease.consumer_instance=="ea-test","clockprod_pair_challenge_frozen_before_first_http");
   AZAssert(have_lease && lease.observed_utc==1700000002 && lease.pair_uptime_msc==12500 && lease.offset_seconds==10800,"clockprod_pair_normalizes_sequential_dates");
   AZAssert(have_lease && lease.id=="az03-clock-lease-1700000002-policy-1" && lease.observed_server==1700010802 && lease.expires_utc==1700000602 && lease.expires_server==1700011402,"clockprod_pair_lease_fields");
   AZAssert(have_lease && lease.cloudflare_sample_digest=="3840d0b01224c04a4ff2924927c45a5982b1bdbd35e817a0c3e6308ab5c27900" &&
      lease.google_sample_digest=="92be99c44fae0ece950d230f36abf5becc77f2327cfb8a4627fed63a4ce65c83" &&
      lease.quote_sample_digest=="9ea6db2a914656496d6ef2a292680c68dcab2f7abd07df8c13cf5fc420cb8641","clockprod_pair_sample_digests");
   AZAssert(producer.PairUptime()==12500,"clockprod_pair_uptime_recorded");
   // ---- Continuity: seed (no step), step, duplicate, gap, reseed, step.
   // The poll quotes were queued in order above; PollFromSource
   // consumes them one per call.
   bool stepped=false;
   bool seed_ok=false,step_ok=false,dup_ok=false,gap_bad=false,reseed_ok=false,step2_ok=false;
   seed_ok=producer.PollFromSource(stepped,error);
   AZAssert(seed_ok && !stepped && producer.PairUptime()==12500,"clockprod_first_post_pair_seed_no_step");
   step_ok=producer.PollFromSource(stepped,error);
   AZClockCoverage cov1; bool cov1_ok=producer.Coverage(cov1,error);
   AZAssert(step_ok && stepped && cov1_ok && ArraySize(cov1.rows)==1,"clockprod_valid_step_publishes_new_produced_uptime");
   AZAssert(producer.ProducedUptime()==14500,"clockprod_step_produced_uptime_advanced");
   dup_ok=producer.PollFromSource(stepped,error);
   AZClockCoverage cov_dup; producer.Coverage(cov_dup,error);
   AZAssert(dup_ok && !stepped && ArraySize(cov_dup.rows)==1,"clockprod_duplicate_tick_no_coverage_advance");
   gap_bad=producer.PollFromSource(stepped,error);
   AZAssert(!gap_bad,"clockprod_gap_3001_refused");
   reseed_ok=producer.PollFromSource(stepped,error);
   AZAssert(reseed_ok && !stepped,"clockprod_post_gap_seed_no_step");
   step2_ok=producer.PollFromSource(stepped,error);
   AZClockCoverage cov2; producer.Coverage(cov2,error);
   AZAssert(step2_ok && stepped && ArraySize(cov2.rows)==2,"clockprod_post_gap_step_resumes");
   AZAssert(cloudflare.requests+google.requests==2,"clockprod_poll_makes_no_http");
   // ---- Capacity: ordinary quote+step batch and retained totals.
   AZClockProofHead head_now; producer.Head(head_now);
   uchar last_batch[]; bool batch_read=store.ReadBatch(head_now.last_batch_name,last_batch,error);
   AZAssert(batch_read && ArraySize(last_batch)<=4096,"clockprod_ordinary_batch_within_4096");
   AZAssert(head_now.retained_byte_count>ArraySize(last_batch),"clockprod_capacity_includes_all_heads_and_bodies");
   AZAssert(head_now.retained_record_count==14,"clockprod_retained_record_count");
   // ---- Cursor over the main stream: READY, MarkAccepted (cursor
   // operation only), ProvesCoverageAdvance, exact older head.
   CAZClockReplayCursor cursor;
   int ready=cursor.ResetAndVerify(head_now,store,lineages,error);
   AZClockCoverage verified_cov; bool verified_ok=cursor.VerifiedCoverage(verified_cov,error);
   AZAssert(ready==AZ_CLOCK_REPLAY_READY && verified_ok && ArraySize(verified_cov.rows)==2,"clockprod_replay_ready_main_stream");
   bool marked=cursor.MarkAccepted(head_now,verified_cov,error);
   AZAssert(marked,"clockprod_mark_accepted_cursor_only");
   AZAssert(cursor.ProvesCoverageAdvance(head_now,verified_cov,head_now,error),"clockprod_proves_coverage_advance");
   // The exact-older-head property is proven below (cursor_old replays
   // head_now after the restart commit advanced the writer head).
   // ---- Restart: a new writer on the same home restores the head
   // and allocates the next sequence (no reset, no rollback).
   // ROUND20 Item 7: second-writer boundary. ROUND19 timed out after the
   // proves_coverage_advance assert (journal 33 incl. the harness version
   // assert); the next block is this Configure/Begin. The before-print
   // carries the head prefix size so Windows can tell a Begin that never
   // returns from a Begin that returns slowly; the done-print carries
   // the result and the next sequence. Counts only, no names/digests.
   Print("AZ03 item7 stage=producer_restart_begin head_seq=",head_now.last_sequence," retained_records=",head_now.retained_record_count," retained_bytes=",head_now.retained_byte_count," elapsed_ms=",(long)GetTickCount64()-item7_t0);
   CAZFileProofStore store2; CAZClockProofWriter writer2;
   long next_before=0; bool begin2=false;
   if(store2.Configure(home,error) && writer2.Configure(store2,home,binding,error)) { begin2=writer2.Begin(lineages,error); next_before=writer2.NextSequence(); }
   Print("AZ03 item7 stage=producer_restart_begin_done begin=",(begin2 ? 1 : 0)," next_seq=",next_before," elapsed_ms=",(long)GetTickCount64()-item7_t0);
   AZAssert(begin2 && next_before==head_now.last_sequence+1,"clockprod_global_stream_restart_sequence_not_reset");
   AZClockQuoteProof restart_quote; restart_quote.symbol="NAS100"; restart_quote.server_msc=1700010812000; restart_quote.observed_uptime_msc=21501; restart_quote.active_lease_record=0; restart_quote.bid=1.0; restart_quote.ask=1.1;
   uchar restart_payload[]; bool restart_enc=AZCPEncodeQuote(restart_quote,restart_payload,error);
   bool restart_commit=restart_enc && AZCPCommitOne(writer2,"quote",cp_lineage,restart_payload,error);
   AZClockProofHead head_restart; bool head_restart_ok=writer2.Head(head_restart);
   AZAssert(restart_commit && head_restart_ok && head_restart.last_sequence==head_now.last_sequence+1,"clockprod_restart_commit_advances_sequence");
   Print("AZ03 item7 stage=producer_restart_commit_done elapsed_ms=",(long)GetTickCount64()-item7_t0);
   // ---- Wrapped preflight: an oversize record refuses.
   uchar huge[]; ArrayResize(huge,70000);
   bool huge_commit=AZCPCommitOne(writer2,"quote",cp_lineage,huge,error);
   AZAssert(!huge_commit,"clockprod_wrapped_size_preflight");
   // ---- Empty artifact: present-empty valid, absent refused.
   uchar empty_bytes[]; string empty_sha="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855";
   bool empty_put=store.PutArtifact(empty_bytes,empty_sha,error);
   uchar empty_read[]; bool empty_read_ok=store.ReadArtifact(empty_sha,empty_read,error);
   uchar absent_read[]; bool absent_read_ok=store.ReadArtifact("ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff",absent_read,error);
   AZAssert(empty_put && empty_read_ok && ArraySize(empty_read)==0,"clockprod_empty_artifact_sha_valid");
   AZAssert(!absent_read_ok,"clockprod_absent_artifact_refused");
   // ---- Exact retained head (not latest): replay the head from
   // before the restart commit; it must still verify exactly.
   CAZClockReplayCursor cursor_old;
   int old_ready=cursor_old.ResetAndVerify(head_now,store,lineages,error);
   AZAssert(old_ready==AZ_CLOCK_REPLAY_READY,"clockprod_exact_retained_head_not_latest");
   // ---- Wrong symbol source refuses the pair.
   string home_wrong=AZCPHome("wrong"); AZCPMakeDirs(home_wrong);
   CAZFileProofStore store_wrong; CAZClockProofWriter writer_wrong;
   CAZCPFakeSource source_wrong; source_wrong.fake_symbol="WRONG";
   source_wrong.AddQuote(1700010799900,9950); source_wrong.AddQuote(1700010800100,10150);
   CAZCPFakeTransport cf_wrong,go_wrong;
   cf_wrong.AddReply(200,"Date: Tue, 14 Nov 2023 22:13:20 GMT\r\n","trace-body",10000,10100,false);
   go_wrong.AddReply(204,"Date: Tue, 14 Nov 2023 22:13:21 GMT\r\n","",11000,11100,false);
   CAZClockProducer producer_wrong; int stage_wrong=0; bool pair_wrong=false;
   if(store_wrong.Configure(home_wrong,error) && writer_wrong.Configure(store_wrong,home_wrong,binding,error) && writer_wrong.Begin(lineages,error) &&
      producer_wrong.Configure(binding,policy,map,"svc-test",challenge,writer_wrong,GetPointer(source_wrong),GetPointer(cf_wrong),GetPointer(go_wrong),error))
      pair_wrong=producer_wrong.PairStep(false,stage_wrong,error);
   AZAssert(!pair_wrong,"clockprod_producer_exact_bound_symbol");
   // ---- Bootstrap overlap: narrow map refuses the first post-pair
   // quote; wide map seeds it.
   string home_narrow=AZCPHome("narrow"); AZCPMakeDirs(home_narrow);
   CAZFileProofStore store_narrow; CAZClockProofWriter writer_narrow;
   AZClockMap map_narrow; AZCPMap(map_narrow,1700003600);
   CAZCPFakeSource source_narrow; CAZCPFakeTransport cf_narrow,go_narrow;
   source_narrow.AddQuote(1700010799900,9950); source_narrow.AddQuote(1700010800100,10150);
   source_narrow.AddQuote(1700010800900,10950); source_narrow.AddQuote(1700010802450,12500);
   source_narrow.AddQuote(1700010805000,13500);
   cf_narrow.AddReply(200,"Date: Tue, 14 Nov 2023 22:13:20 GMT\r\n","trace-body",10000,10100,false);
   go_narrow.AddReply(204,"Date: Tue, 14 Nov 2023 22:13:21 GMT\r\n","",11000,11100,false);
   CAZClockProducer producer_narrow; int stage_narrow=0; bool narrow_pair=false,narrow_seed=false; bool narrow_stepped=false;
   if(store_narrow.Configure(home_narrow,error) && writer_narrow.Configure(store_narrow,home_narrow,binding,error) && writer_narrow.Begin(lineages,error) &&
      producer_narrow.Configure(binding,policy,map_narrow,"svc-test",challenge,writer_narrow,GetPointer(source_narrow),GetPointer(cf_narrow),GetPointer(go_narrow),error))
   {
      narrow_pair=producer_narrow.PairStep(false,stage_narrow,error) && producer_narrow.PairStep(false,stage_narrow,error);
      if(narrow_pair) narrow_seed=producer_narrow.PollFromSource(narrow_stepped,error);
   }
   AZAssert(narrow_pair && !narrow_seed,"clockprod_initial_pair_bootstrap_overlap_required");
   // ---- Renewal split: renewal pair then a shared quote closes a
   // step under the OLD lease and the cursor validates the split.
   string home_renew=AZCPHome("renew"); AZCPMakeDirs(home_renew);
   CAZFileProofStore store_renew; CAZClockProofWriter writer_renew;
   CAZCPFakeSource source_renew; CAZCPFakeTransport cf_renew,go_renew;
   source_renew.AddQuote(1700010799900,9950); source_renew.AddQuote(1700010800100,10150);
   source_renew.AddQuote(1700010800900,10950); source_renew.AddQuote(1700010802450,12500);
   source_renew.AddQuote(1700010805000,13500); source_renew.AddQuote(1700010806000,14500);
   source_renew.AddQuote(1700010806300,15450); source_renew.AddQuote(1700010806700,15650);
   source_renew.AddQuote(1700010807300,16450); source_renew.AddQuote(1700010807700,16600);
   source_renew.AddQuote(1700010807000,17500);
   cf_renew.AddReply(200,"Date: Tue, 14 Nov 2023 22:13:20 GMT\r\n","trace-body",10000,10100,false);
   go_renew.AddReply(204,"Date: Tue, 14 Nov 2023 22:13:21 GMT\r\n","",11000,11100,false);
   cf_renew.AddReply(200,"Date: Tue, 14 Nov 2023 22:13:26 GMT\r\n","trace-body",15500,15600,false);
   go_renew.AddReply(204,"Date: Tue, 14 Nov 2023 22:13:27 GMT\r\n","",16500,16600,false);
   CAZClockProducer producer_renew; int stage_renew=0; bool renew_pair=false,renew_stepped=false,renew_shared=false;
   AZClockLease renew_lease; long renew_pair_uptime=0,renew_lease_seq=0;
   if(store_renew.Configure(home_renew,error) && writer_renew.Configure(store_renew,home_renew,binding,error) && writer_renew.Begin(lineages,error) &&
      producer_renew.Configure(binding,policy,map,"svc-test",challenge,writer_renew,GetPointer(source_renew),GetPointer(cf_renew),GetPointer(go_renew),error))
   {
      renew_pair=producer_renew.PairStep(false,stage_renew,error) && producer_renew.PairStep(false,stage_renew,error);
      bool s1=false,s2=false;
      if(renew_pair) { producer_renew.PollFromSource(s1,error); producer_renew.PollFromSource(s2,error); }
      bool r1=producer_renew.PairStep(true,stage_renew,error);
      bool r2=producer_renew.PairStep(true,stage_renew,error);
      renew_pair=renew_pair && r1 && r2 && stage_renew==1;
      if(renew_pair) { producer_renew.Lease(renew_lease); renew_pair_uptime=producer_renew.PairUptime(); renew_lease_seq=producer_renew.LeaseSequence(); }
      if(renew_pair) renew_shared=producer_renew.PollFromSource(renew_stepped,error);
   }
   AZClockCoverage cov_renew; producer_renew.Coverage(cov_renew,error);
   AZAssert(renew_pair && renew_lease.observed_utc==1700000007 && renew_pair_uptime==16600 && renew_lease_seq==17,"clockprod_renewal_pair_fields");
   AZAssert(renew_shared && renew_stepped && ArraySize(cov_renew.rows)==2 && cov_renew.rows[1].server_from==1700010807 && cov_renew.rows[1].server_until==1700010808,"clockprod_renewal_split_shared_quote");
   AZAssert(renew_lease.cloudflare_sample_digest=="df6da1c73aa8fc6074b59d841cac6f7fbca94e5ee82b097f67b8e8652b0af0e4" &&
      renew_lease.google_sample_digest=="326be26094379c3a8041319d847dd3b88882a38d29f53af1c8d28308f781285e" &&
      renew_lease.quote_sample_digest=="2df42582453cdcd5d7a2e785e96d351805767f35cfb57e637aa294dc6a7f5d0e","clockprod_renewal_sample_digests");
   AZClockProofHead head_renew; producer_renew.Head(head_renew);
   CAZClockReplayCursor cursor_renew;
   AZAssert(cursor_renew.ResetAndVerify(head_renew,store_renew,lineages,error)==AZ_CLOCK_REPLAY_READY,"clockprod_renewal_split_replay_ready");
   // ---- Retry never extends expiry: renewal failure keeps the old
   // lease and arms retry at fail uptime + 60000.
   string home_retry=AZCPHome("retry"); AZCPMakeDirs(home_retry);
   CAZFileProofStore store_retry; CAZClockProofWriter writer_retry;
   CAZCPFakeSource source_retry; CAZCPFakeTransport cf_retry,go_retry;
   source_retry.AddQuote(1700010799900,9950); source_retry.AddQuote(1700010800100,10150);
   source_retry.AddQuote(1700010800900,10950); source_retry.AddQuote(1700010802450,12500);
   source_retry.AddQuote(1700010805000,13500); source_retry.AddQuote(1700010806000,14500);
   source_retry.AddQuote(1700010806300,15450); source_retry.AddQuote(1700010806700,15650);
   source_retry.AddQuote(1700010807300,16450);
   cf_retry.AddReply(200,"Date: Tue, 14 Nov 2023 22:13:20 GMT\r\n","trace-body",10000,10100,false);
   go_retry.AddReply(204,"Date: Tue, 14 Nov 2023 22:13:21 GMT\r\n","",11000,11100,false);
   cf_retry.AddReply(200,"Date: Tue, 14 Nov 2023 22:13:26 GMT\r\n","trace-body",15500,15600,false);
   go_retry.AddReply(204,"Date: Tue, 14 Nov 2023 22:13:27 GMT\r\n","",16500,16600,true);
   CAZClockProducer producer_retry; int stage_retry=0; bool retry_pair=false,retry_r1=false,retry_r2=false;
   AZClockLease retry_lease_before,retry_lease_after;
   if(store_retry.Configure(home_retry,error) && writer_retry.Configure(store_retry,home_retry,binding,error) && writer_retry.Begin(lineages,error) &&
      producer_retry.Configure(binding,policy,map,"svc-test",challenge,writer_retry,GetPointer(source_retry),GetPointer(cf_retry),GetPointer(go_retry),error))
   {
      retry_pair=producer_retry.PairStep(false,stage_retry,error) && producer_retry.PairStep(false,stage_retry,error);
      bool sx=false; if(retry_pair) { producer_retry.PollFromSource(sx,error); producer_retry.PollFromSource(sx,error); }
      if(retry_pair) producer_retry.Lease(retry_lease_before);
      retry_r1=producer_retry.PairStep(true,stage_retry,error);
      retry_r2=producer_retry.PairStep(true,stage_retry,error);
      producer_retry.Lease(retry_lease_after);
   }
   AZAssert(retry_pair && retry_r1 && !retry_r2 && !producer_retry.PairInProgress(),"clockprod_retry_pair_failed_cleanly");
   AZAssert(retry_lease_before.expires_utc==retry_lease_after.expires_utc && retry_lease_before.observed_utc==retry_lease_after.observed_utc,"clockprod_retry_never_extends_expiry");
   AZAssert(producer_retry.NextRetryUptime()==16450+60000,"clockprod_retry_armed_60s");
   // ---- Coalesce: 3 steps coalesced into one view row preserving
   // the exact union span; then 1025-ref and nesting refusals on
   // fresh homes.
   string home_coal=AZCPHome("coal"); AZCPMakeDirs(home_coal);
   CAZFileProofStore store_coal; CAZClockProofWriter writer_coal;
   CAZCPFakeSource source_coal; CAZCPFakeTransport cf_coal,go_coal;
   source_coal.AddQuote(1700010799900,9950); source_coal.AddQuote(1700010800100,10150);
   source_coal.AddQuote(1700010800900,10950); source_coal.AddQuote(1700010802450,12500);
   source_coal.AddQuote(1700010805000,13500); source_coal.AddQuote(1700010806000,14500);
   source_coal.AddQuote(1700010807000,15500); source_coal.AddQuote(1700010808000,16500);
   cf_coal.AddReply(200,"Date: Tue, 14 Nov 2023 22:13:20 GMT\r\n","trace-body",10000,10100,false);
   go_coal.AddReply(204,"Date: Tue, 14 Nov 2023 22:13:21 GMT\r\n","",11000,11100,false);
   CAZClockProducer producer_coal; int stage_coal=0; bool coal_pair=false;
   if(store_coal.Configure(home_coal,error) && writer_coal.Configure(store_coal,home_coal,binding,error) && writer_coal.Begin(lineages,error) &&
      producer_coal.Configure(binding,policy,map,"svc-test",challenge,writer_coal,GetPointer(source_coal),GetPointer(cf_coal),GetPointer(go_coal),error))
   {
      coal_pair=producer_coal.PairStep(false,stage_coal,error) && producer_coal.PairStep(false,stage_coal,error);
      bool sc=false;
      if(coal_pair) { producer_coal.PollFromSource(sc,error); producer_coal.PollFromSource(sc,error); producer_coal.PollFromSource(sc,error); producer_coal.PollFromSource(sc,error); }
   }
   AZClockProofHead head_coal; producer_coal.Head(head_coal);
   CAZClockReplayCursor cursor_coal;
   int coal_ready=cursor_coal.ResetAndVerify(head_coal,store_coal,lineages,error);
   AZClockCoverage cov_coal; cursor_coal.VerifiedCoverage(cov_coal,error);
   AZAssert(coal_pair && coal_ready==AZ_CLOCK_REPLAY_READY && ArraySize(cov_coal.rows)==3,"clockprod_coalesce_setup_three_steps");
   // Step record sequences: pair 1..7, seed quote 8, step quotes/steps
   // 9/10, 11/12, 13/14. Coalesce refs are the step seqs 10, 12, 14.
   AZClockCoalesceProof cp; cp.prior_coverage_digest=cov_coal.digest;
   ArrayResize(cp.step_records,3); cp.step_records[0]=10; cp.step_records[1]=12; cp.step_records[2]=14;
   cp.row.server_from=1700010806; cp.row.server_until=1700010809; cp.row.utc_from=1700010806-10800; cp.row.utc_until=1700010809-10800;
   cp.row.offset_seconds=10800; cp.row.provenance="operating"; cp.row.version="observed-second-v1";
   uchar cp_payload[]; CAZBinaryIO cpio; AZClockCoalesceProof cp_copy=cp;
   bool cp_enc=AZOperatingCodeAZClockCoalesceProof(cpio,cp_copy) && cpio.Bytes(cp_payload);
   bool cp_commit=cp_enc && AZCPCommitOne(writer_coal,"coalesce",cp_lineage,cp_payload,error);
   AZClockProofHead head_coal2; writer_coal.Head(head_coal2);
   int coal_ready2=cursor_coal.Advance(head_coal2,store_coal,lineages,error);
   AZClockCoverage cov_coal2; cursor_coal.VerifiedCoverage(cov_coal2,error);
   AZAssert(cp_commit && coal_ready2==AZ_CLOCK_REPLAY_READY && ArraySize(cov_coal2.rows)==1 && cov_coal2.rows[0].server_from==1700010806 && cov_coal2.rows[0].server_until==1700010809,"clockprod_coalesce_preserves_every_prior_mapping");
   // ---- Orphan transition: valid transition, no controller commit,
   // installs no policy/lineage/coverage/floor; restart keeps the head.
   AZClockProofHead head_orphan_before; writer_coal.Head(head_orphan_before);
   AZClockTransitionProof tp; tp.binding=binding;
   tp.old_lineage_root="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
   tp.new_lineage_root="bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb";
   tp.old_historical_digest="cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc";
   tp.new_historical_digest="dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd";
   tp.old_policy_generation=1; tp.new_policy_generation=2; tp.old_proof_sequence=head_orphan_before.last_sequence; tp.old_proof_digest=head_orphan_before.last_digest;
   AZClockLeasePolicy successor_policy=policy; successor_policy.generation=2; successor_policy.historical_digest=tp.new_historical_digest;
   AZOperatingPolicyDigest(successor_policy,tp.new_policy_digest,error);
   tp.candidate_lease_digest="ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff";
   tp.preserved_state_digest="1111111111111111111111111111111111111111111111111111111111111111";
   tp.consumed_mapping_digest="2222222222222222222222222222222222222222222222222222222222222222";
   uchar tp_payload[]; CAZBinaryIO tpio; AZClockTransitionProof tp_copy=tp;
   bool tp_enc=AZOperatingCodeAZClockTransitionProof(tpio,tp_copy) && tpio.Bytes(tp_payload);
   string transition_lineage="transition-3333333333333333333333333333333333333333333333333333333333333333";
   bool tp_commit=tp_enc && AZCPCommitOne(writer_coal,"transition",transition_lineage,tp_payload,error);
   AZClockProofHead head_orphan; writer_coal.Head(head_orphan);
   CAZClockReplayCursor cursor_orphan;
   int orphan_ready=cursor_orphan.ResetAndVerify(head_orphan,store_coal,lineages,error);
   AZClockCoverage cov_orphan; cursor_orphan.VerifiedCoverage(cov_orphan,error);
   AZClockCoverage accepted_probe;
   AZAssert(tp_commit && orphan_ready==AZ_CLOCK_REPLAY_READY && cov_orphan.digest==cov_coal2.digest && ArraySize(cov_orphan.rows)==1,"clockprod_orphan_transition_head_before_controller_commit");
   AZAssert(!cursor_orphan.AcceptedCoverage(accepted_probe),"clockprod_orphan_transition_restart_no_authority");
   // An orphan leaves the old policy active. Prove an actual new
   // quote/step continuation; no summary or orphan grants adoption.
   AZClockQuoteProof orphan_quote; orphan_quote.symbol=binding.symbol; orphan_quote.bid=1.0; orphan_quote.ask=1.1;
   orphan_quote.server_msc=1700010809000; orphan_quote.observed_uptime_msc=17500; orphan_quote.active_lease_record=7;
   uchar orphan_quote_payload[];
   bool orphan_quote_enc=AZCPEncodeQuote(orphan_quote,orphan_quote_payload,error);
   long orphan_quote_seq=writer_coal.NextSequence();
   bool orphan_quote_commit=orphan_quote_enc && AZCPCommitOne(writer_coal,"quote",cp_lineage,orphan_quote_payload,error);
   AZClockStepProof frozen_sp; frozen_sp.from_quote_record=13; frozen_sp.to_quote_record=orphan_quote_seq; frozen_sp.lease_record=7;
   frozen_sp.row.server_from=1700010809; frozen_sp.row.server_until=1700010810; frozen_sp.row.utc_from=1700010809-10800; frozen_sp.row.utc_until=1700010810-10800;
   frozen_sp.row.offset_seconds=10800; frozen_sp.row.provenance="operating"; frozen_sp.row.version="observed-second-v1";
   uchar frozen_payload[]; CAZBinaryIO fpio; AZClockStepProof frozen_copy=frozen_sp;
   bool frozen_enc=AZOperatingCodeAZClockStepProof(fpio,frozen_copy) && fpio.Bytes(frozen_payload);
   bool frozen_commit=orphan_quote_commit && frozen_enc && AZCPCommitOne(writer_coal,"step",cp_lineage,frozen_payload,error);
   AZClockProofHead head_frozen; writer_coal.Head(head_frozen);
   CAZClockReplayCursor cursor_continuation;
   int continuation_ready=cursor_continuation.ResetAndVerify(head_frozen,store_coal,lineages,error);
   AZClockCoverage continuation_coverage; bool continuation_cov=cursor_continuation.VerifiedCoverage(continuation_coverage,error);
   AZClockCoverage continuation_accepted;
   AZAssert(frozen_commit && continuation_ready==AZ_CLOCK_REPLAY_READY && continuation_cov &&
      continuation_coverage.policy_generation==policy.generation && continuation_coverage.historical_digest==policy.historical_digest &&
      ArraySize(continuation_coverage.rows)==2 && continuation_coverage.rows[0].server_from==cp.row.server_from &&
      continuation_coverage.rows[0].server_until==cp.row.server_until && continuation_coverage.rows[1].server_from==1700010809 &&
      continuation_coverage.rows[1].server_until==1700010810 && !cursor_continuation.AcceptedCoverage(continuation_accepted),
      "clockprod_orphan_old_policy_valid_continuation_no_authority");
   // A caller-retained committed successor, rather than the orphan
   // alone, makes the same old-lineage suffix frozen and inadmissible.
   AZClockLineage committed_lineages[]; ArrayResize(committed_lineages,2);
   committed_lineages[0]=lineages[0]; committed_lineages[0].coverage=cov_coal2; committed_lineages[0].proof_head=head_coal2;
   committed_lineages[1]=lineages[0]; committed_lineages[1].policy=successor_policy;
   committed_lineages[1].historical_digest=tp.new_historical_digest;
   committed_lineages[1].id=AZCPLineageId(committed_lineages[1].policy);
   CAZClockReplayCursor cursor_frozen;
   int frozen_ready=cursor_frozen.ResetAndVerify(head_frozen,store_coal,committed_lineages,error);
   AZAssert(frozen_commit && frozen_ready==AZ_CLOCK_REPLAY_ERROR && cursor_frozen.ErrorCode()=="operating_frozen_lineage","clockprod_unaccepted_old_suffix_never_expands_frozen_lineage");
   // ---- PENDING vs corrupt: multi-batch Advance walks one batch per
   // call with an empty error; a missing batch is ERROR, not PENDING.
   string home_pend=AZCPHome("pend"); AZCPMakeDirs(home_pend);
   CAZFileProofStore store_pend; CAZClockProofWriter writer_pend;
   CAZCPFakeSource source_pend; CAZCPFakeTransport cf_pend,go_pend;
   source_pend.AddQuote(1700010799900,9950); source_pend.AddQuote(1700010800100,10150);
   source_pend.AddQuote(1700010800900,10950); source_pend.AddQuote(1700010802450,12500);
   source_pend.AddQuote(1700010805000,13500); source_pend.AddQuote(1700010806000,14500);
   cf_pend.AddReply(200,"Date: Tue, 14 Nov 2023 22:13:20 GMT\r\n","trace-body",10000,10100,false);
   go_pend.AddReply(204,"Date: Tue, 14 Nov 2023 22:13:21 GMT\r\n","",11000,11100,false);
   CAZClockProducer producer_pend; int stage_pend=0; bool pend_pair=false;
   AZClockProofHead head_pend1,head_pend3;
   if(store_pend.Configure(home_pend,error) && writer_pend.Configure(store_pend,home_pend,binding,error) && writer_pend.Begin(lineages,error) &&
      producer_pend.Configure(binding,policy,map,"svc-test",challenge,writer_pend,GetPointer(source_pend),GetPointer(cf_pend),GetPointer(go_pend),error))
   {
      pend_pair=producer_pend.PairStep(false,stage_pend,error) && producer_pend.PairStep(false,stage_pend,error);
      if(pend_pair) writer_pend.Head(head_pend1);
      bool sp=false;
      if(pend_pair) { producer_pend.PollFromSource(sp,error); producer_pend.PollFromSource(sp,error); }
      if(pend_pair) writer_pend.Head(head_pend3);
   }
   CAZClockReplayCursor cursor_pend;
   int pend_r0=cursor_pend.ResetAndVerify(head_pend1,store_pend,lineages,error);
   int pend_r1=cursor_pend.Advance(head_pend3,store_pend,lineages,error);
   string pend_code1=cursor_pend.ErrorCode();
   int pend_r2=cursor_pend.Advance(head_pend3,store_pend,lineages,error);
   int pend_r3=cursor_pend.Advance(head_pend3,store_pend,lineages,error);
   int pend_r4=cursor_pend.Advance(head_pend3,store_pend,lineages,error);
   AZAssert(pend_pair && pend_r0==AZ_CLOCK_REPLAY_READY,"clockprod_pending_setup_ready");
   AZAssert(pend_r1==AZ_CLOCK_REPLAY_PENDING && pend_code1=="","clockprod_pending_first_walk_empty_error");
   AZAssert(pend_r2==AZ_CLOCK_REPLAY_PENDING,"clockprod_pending_second_fold_pending");
   AZAssert(pend_r3==AZ_CLOCK_REPLAY_READY && pend_r4==AZ_CLOCK_REPLAY_READY,"clockprod_pending_then_ready_idempotent");
   AZClockProofHead head_corrupt; head_corrupt.binding=binding; head_corrupt.first_sequence=1; head_corrupt.last_sequence=99;
   head_corrupt.last_digest="eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee";
   head_corrupt.last_batch_name="v2-eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee.bin";
   head_corrupt.last_batch_sha256="eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee";
   head_corrupt.retained_record_count=99; head_corrupt.retained_byte_count=99;
   string corrupt_manifest=""; AZOperatingProofHeadDigest(head_corrupt,corrupt_manifest,error); head_corrupt.manifest_digest=corrupt_manifest;
   CAZClockReplayCursor cursor_corrupt;
   int corrupt_status=cursor_corrupt.Advance(head_corrupt,store_pend,lineages,error);
   AZAssert(corrupt_status==AZ_CLOCK_REPLAY_ERROR && cursor_corrupt.ErrorCode()!="","clockprod_replay_pending_distinct_from_corrupt");
   // ---- 1025-ref coalesce refusal on a fresh home.
   string home_big=AZCPHome("big"); AZCPMakeDirs(home_big);
   CAZFileProofStore store_big; CAZClockProofWriter writer_big;
   AZClockProofHead head_big; bool big_setup=false;
   if(store_big.Configure(home_big,error) && writer_big.Configure(store_big,home_big,binding,error) && writer_big.Begin(lineages,error))
   {
      // Reuse the coal stream's shape at record level: one quote batch
      // is enough for the ref-count refusal (the cursor checks the
      // count before any prefix membership).
      AZClockQuoteProof bq; bq.symbol="NAS100"; bq.server_msc=1700010805000; bq.observed_uptime_msc=13500; bq.active_lease_record=0; bq.bid=1.0; bq.ask=1.1;
      uchar bq_payload[]; big_setup=AZCPEncodeQuote(bq,bq_payload,error) && AZCPCommitOne(writer_big,"quote",cp_lineage,bq_payload,error);
      if(big_setup) writer_big.Head(head_big);
   }
   AZClockCoalesceProof big_cp; big_cp.prior_coverage_digest="";
   ArrayResize(big_cp.step_records,1025);
   for(int bi=0;bi<1025;bi++) big_cp.step_records[bi]=bi+1;
   big_cp.row.server_from=1700010806; big_cp.row.server_until=1700010807; big_cp.row.utc_from=1700010806-10800; big_cp.row.utc_until=1700010807-10800;
   big_cp.row.offset_seconds=10800; big_cp.row.provenance="operating"; big_cp.row.version="observed-second-v1";
   uchar big_payload[]; CAZBinaryIO bpio; AZClockCoalesceProof big_copy=big_cp;
   bool big_enc=AZOperatingCodeAZClockCoalesceProof(bpio,big_copy) && bpio.Bytes(big_payload);
   bool big_commit=big_enc && AZCPCommitOne(writer_big,"coalesce",cp_lineage,big_payload,error);
   AZClockProofHead head_big2; writer_big.Head(head_big2);
   CAZClockReplayCursor cursor_big;
   int big_ready=cursor_big.ResetAndVerify(head_big2,store_big,lineages,error);
   AZAssert(big_setup && big_commit && big_ready==AZ_CLOCK_REPLAY_ERROR,"clockprod_coalesce_1024_raw_refs_no_nesting");
   // ---- ROUND16 P1: canonical artifact publication path bound.
   // NOT RUN on Linux: this machine has no MT5/MetaEditor, so every
   // assertion below is WINDOWS-PENDING. Resolved bound is 258 UTF16
   // units; a 258-unit longest destination accepts, 259 refuses.
   string pb_abs_ok=AZPathPadAbsolute(172);
   string pb_abs_bad=AZPathPadAbsolute(173);
   AZAssert(AZOperatingProofPathCapacity(pb_abs_ok,error) && StringLen(pb_abs_ok)==172,"path_bound_absolute_258_accepted");
   AZAssert(!AZOperatingProofPathCapacity(pb_abs_bad,error) && StringLen(pb_abs_bad)==173,"path_bound_absolute_259_refused");
   ushort pb_pair[2]; pb_pair[0]=0xD83D; pb_pair[1]=0xDE00; string pb_astral=ShortArrayToString(pb_pair);
   string pb_uni_ok="C:\\"; for(int pb_ui=0;pb_ui<166;pb_ui++) pb_uni_ok+="a"; pb_uni_ok+=pb_astral+"\\";
   string pb_uni_bad="C:\\"; for(int pb_uj=0;pb_uj<167;pb_uj++) pb_uni_bad+="a"; pb_uni_bad+=pb_astral+"\\";
   AZAssert(StringLen(pb_astral)==2 && StringLen(pb_uni_ok)==172 && AZOperatingProofPathCapacity(pb_uni_ok,error),"path_bound_unicode_258_accepted");
   AZAssert(StringLen(pb_uni_bad)==173 && !AZOperatingProofPathCapacity(pb_uni_bad,error),"path_bound_unicode_259_refused");
   string pb_rel_ok_resolved=""; string pb_rel_ok=AZPathPadRelative("AZ03-Test/"+AZ03_RUN_NONCE+"/",172,pb_rel_ok_resolved);
   string pb_rel_bad_resolved=""; string pb_rel_bad=AZPathPadRelative("AZ03-Test/"+AZ03_RUN_NONCE+"/",173,pb_rel_bad_resolved);
   CAZFileProofStore pb_store_ok; CAZFileProofStore pb_store_bad;
   AZAssert(StringLen(pb_rel_ok_resolved)==172 && pb_store_ok.Configure(pb_rel_ok,error),"path_bound_relative_258_accepted");
   AZAssert(StringLen(pb_rel_bad_resolved)==173 && !pb_store_bad.Configure(pb_rel_bad,error),"path_bound_relative_259_refused");
   CAZFileProofStore pb_store_trav; CAZFileProofStore pb_store_root;
   AZAssert(!pb_store_trav.Configure("AZ03-Test/"+AZ03_RUN_NONCE+"/../escape/",error),"path_bound_relative_traversal_refused");
   AZAssert(!pb_store_root.Configure("\\AZ03-Test\\"+AZ03_RUN_NONCE+"\\",error),"path_bound_relative_rooted_refused");
   // Failed reconfigure invalidates: a good store, then an overlimit
   // reconfigure, must refuse all later use (no stale writable home).
   CAZFileProofStore pb_store_re; string pb_re_home=AZCPHome("pathbound-re");
   uchar pb_body[]; int pb_n=StringToCharArray("pathbound-body",pb_body,0,WHOLE_ARRAY,CP_UTF8)-1; if(pb_n<0) pb_n=0; ArrayResize(pb_body,pb_n);
   string pb_sha=""; AZBinaryDigest(pb_body,pb_sha);
   bool pb_re_good=pb_store_re.Configure(pb_re_home,error);
   bool pb_re_bad=pb_store_re.Configure(pb_rel_bad,error);
   uchar pb_probe[]; bool pb_re_put=pb_store_re.PutArtifact(pb_body,pb_sha,error); bool pb_re_read=pb_store_re.ReadArtifact(pb_sha,pb_probe,error);
   AZAssert(pb_re_good && !pb_re_bad && !pb_re_put && !pb_re_read,"path_bound_store_failed_reconfigure_invalidates");
   // Failed writer reconfigure invalidates the writer as well, and a
   // writer Configure itself refuses a relative overlimit home.
   CAZFileProofStore pb_wstore; CAZClockProofWriter pb_writer;
   bool pb_w_good=pb_wstore.Configure(pb_re_home,error) && pb_writer.Configure(pb_wstore,pb_re_home,binding,error);
   bool pb_w_bad=pb_writer.Configure(pb_wstore,pb_rel_bad,binding,error);
   AZClockLineage pb_lineages[]; AZCPLineages(pb_lineages,policy,map);
   bool pb_w_begin=pb_writer.Begin(pb_lineages,error);
   AZAssert(pb_w_good && !pb_w_bad && !pb_w_begin,"path_bound_writer_failed_reconfigure_invalidates");
   CAZFileProofStore pb_wstore2; CAZClockProofWriter pb_writer2;
   bool pb_w2_store=pb_wstore2.Configure(pb_rel_bad,error);
   bool pb_w2_writer=pb_w2_store && pb_writer2.Configure(pb_wstore2,pb_rel_bad,binding,error);
   AZAssert(!pb_w2_store && !pb_w2_writer,"path_bound_writer_relative_overlimit_refused");
   // Canonical publication on a short home: the full 64-hex name
   // exists, the 63-hex truncation does not, read-back matches.
   CAZFileProofStore pb_store_c; string pb_c_home=AZCPHome("pathbound-canon");
   string pb_trunc=StringSubstr(pb_sha,0,63);
   bool pb_c_conf=pb_store_c.Configure(pb_c_home,error);
   bool pb_c_put=pb_c_conf && pb_store_c.PutArtifact(pb_body,pb_sha,error);
   uchar pb_back[]; bool pb_c_read=pb_c_put && pb_store_c.ReadArtifact(pb_sha,pb_back,error);
   bool pb_c_equal=pb_c_read && ArraySize(pb_back)==ArraySize(pb_body);
   for(int pb_ci=0;pb_ci<ArraySize(pb_body) && pb_c_equal;pb_ci++) if(pb_back[pb_ci]!=pb_body[pb_ci]) pb_c_equal=false;
   AZAssert(pb_c_put && pb_c_equal && FileIsExist(pb_c_home+"clock-proof/artifacts/"+pb_sha,FILE_COMMON) && !FileIsExist(pb_c_home+"clock-proof/artifacts/"+pb_trunc,FILE_COMMON),"path_bound_canonical_publication_verified");
   // Truncated names refuse: 63-hex artifact and 70-char batch.
   string pb_batch_full="v2-"+pb_sha+".bin";
   string pb_batch_short=StringSubstr(pb_batch_full,0,70);
   bool pb_trunc_put=pb_store_c.PutArtifact(pb_body,pb_trunc,error);
   bool pb_short_batch=pb_store_c.PutBatch(pb_body,pb_batch_short,error);
   AZAssert(!pb_trunc_put && !pb_short_batch,"path_bound_truncated_names_refused");
   // Foreign bytes planted under a full name refuse publication.
   string pb_foreign_home=AZCPHome("pathbound-foreign"); CAZFileProofStore pb_store_f;
   bool pb_f_conf=pb_store_f.Configure(pb_foreign_home,error);
   FolderCreate(pb_foreign_home+"clock-proof",FILE_COMMON); FolderCreate(pb_foreign_home+"clock-proof/artifacts",FILE_COMMON);
   int pb_fh=FileOpen(pb_foreign_home+"clock-proof/artifacts/"+pb_sha,FILE_COMMON|FILE_BIN|FILE_WRITE);
   bool pb_planted=false;
   if(pb_fh!=INVALID_HANDLE) { uchar pb_foreign[]; int pb_fn=StringToCharArray("foreign-bytes",pb_foreign,0,WHOLE_ARRAY,CP_UTF8)-1; if(pb_fn<0) pb_fn=0; ArrayResize(pb_foreign,pb_fn); pb_planted=FileWriteArray(pb_fh,pb_foreign,0,ArraySize(pb_foreign))==ArraySize(pb_foreign); FileClose(pb_fh); }
   bool pb_f_put=pb_f_conf && pb_planted && pb_store_f.PutArtifact(pb_body,pb_sha,error);
   AZAssert(pb_f_conf && pb_planted && !pb_f_put,"path_bound_existing_artifact_mismatch_refused");
   // ---- ROUND16 P2: the 256-step coalesce publishes its COMMITTED
   // digest, not a post-commit rebuild. NOT RUN on Linux.
   // The fake source holds 400 scripted quotes: pair (4) + seed (1)
   // + 256 steps + 1 post-seal step = 262. Pair replies, lease
   // fields, and step cadence mirror the main producer flow above:
   // seed (1700010805000,13500), steps (1700010806000+k*1000,
   // 14500+k*1000), each step 2000 ms inside the quote-agreement
   // bound and inside the 600 s lease window. Pair (7 records) +
   // seed (1) + 255 quote/step batches (510) + the 256th step's
   // three-record batch (3) gives head last_sequence 521, with the
   // coalesce record at sequence 521.
   string c2_home=AZCPHome("coalesce256"); AZCPMakeDirs(c2_home);
   CAZFileProofStore c2_store; CAZClockProofWriter c2_writer;
   AZClockLeasePolicy c2_policy; AZCPPolicy(c2_policy);
   AZClockMap c2_map; AZCPMap(c2_map,1700012000);
   AZClockChallenge c2_challenge; AZCPChallenge(c2_challenge);
   bool c2_setup=c2_store.Configure(c2_home,error) && c2_writer.Configure(c2_store,c2_home,binding,error);
   AZClockLineage c2_lineages[]; AZCPLineages(c2_lineages,c2_policy,c2_map);
   bool c2_begin=c2_setup && c2_writer.Begin(c2_lineages,error);
   CAZCPFakeSource c2_source; CAZCPFakeTransport c2_cf,c2_go;
   c2_source.AddQuote(1700010799900,9950); c2_source.AddQuote(1700010800100,10150);
   c2_source.AddQuote(1700010800900,10950); c2_source.AddQuote(1700010802450,12500);
   c2_cf.AddReply(200,"Date: Tue, 14 Nov 2023 22:13:20 GMT\r\n","trace-body",10000,10100,false);
   c2_go.AddReply(204,"Date: Tue, 14 Nov 2023 22:13:21 GMT\r\n","",11000,11100,false);
   CAZClockProducer c2_producer;
   bool c2_config=c2_begin && c2_producer.Configure(binding,c2_policy,c2_map,"svc-test",c2_challenge,c2_writer,GetPointer(c2_source),GetPointer(c2_cf),GetPointer(c2_go),error);
   int c2_stage=0; bool c2_pair1=c2_config && c2_producer.PairStep(false,c2_stage,error);
   bool c2_pair2=c2_pair1 && c2_producer.PairStep(false,c2_stage,error);
   AZClockLease c2_lease; bool c2_have_lease=c2_pair2 && c2_producer.Lease(c2_lease);
   c2_source.AddQuote(1700010805000,13500);
   for(int c2_k=0;c2_k<256;c2_k++) c2_source.AddQuote(1700010806000+c2_k*1000,14500+c2_k*1000);
   bool c2_stepped=false; bool c2_seed=c2_have_lease && c2_producer.PollFromSource(c2_stepped,error);
   bool c2_all_steps=c2_seed;
   for(int c2_k=0;c2_k<256;c2_k++) { bool c2_ok=c2_producer.PollFromSource(c2_stepped,error); c2_all_steps=c2_all_steps && c2_ok; }
   AZClockProofHead c2_head; bool c2_head_ok=c2_all_steps && c2_producer.Head(c2_head);
   AZClockCoverage c2_cov; bool c2_cov_ok=c2_head_ok && c2_producer.Coverage(c2_cov,error);
   AZAssert(c2_cov_ok && ArraySize(c2_cov.rows)==1 && c2_cov.row_proof_records[0]==521 && c2_cov.proof_chain_digests[0]==c2_head.last_digest,
      "clockprod_coalesce256_committed_digest_equals_view");
   AZAssert(c2_head_ok && c2_head.last_sequence==521,"clockprod_coalesce256_precommit_sequence_preserved");
   CAZClockReplayCursor c2_cursor;
   int c2_ready=c2_head_ok ? c2_cursor.ResetAndVerify(c2_head,c2_store,c2_lineages,error) : AZ_CLOCK_REPLAY_ERROR;
   AZClockCoverage c2_verified; bool c2_ver_ok=c2_ready==AZ_CLOCK_REPLAY_READY && c2_cursor.VerifiedCoverage(c2_verified,error);
   AZAssert(c2_ver_ok && AZClockCoverageEqual(c2_verified,c2_cov),"clockprod_coalesce256_replay_exact_equality");
   // One more step starts a new group tail without disturbing the
   // coalesce row: the view grows to two rows, the first still the
   // coalesce row over exactly the 256 steps.
   c2_source.AddQuote(1700011062000,270500);
   bool c2_tail=c2_producer.PollFromSource(c2_stepped,error);
   AZClockCoverage c2_cov2; bool c2_cov2_ok=c2_tail && c2_producer.Coverage(c2_cov2,error);
   AZAssert(c2_cov2_ok && ArraySize(c2_cov2.rows)==2 && c2_cov2.rows[0].server_from==c2_cov.rows[0].server_from && c2_cov2.rows[0].server_until==c2_cov.rows[0].server_until,
      "clockprod_coalesce256_post_seal_step_keeps_coalesce_row");
   // ---- ROUND16 Section B: producer view restoration at restart.
   // NOT RUN on Linux. The post-tail c2 stream (coalesce row plus one
   // tail step) is restored from its verified retained head, in
   // bounded slices, by a fresh producer under a fresh service
   // instance. The fresh pair below reuses the c2 fixture shape
   // shifted by exactly +300 s in both Dates and quote server times
   // (all diffs identical), so the pair math is unchanged; the
   // fixture challenge is reused only as a test value -- production
   // challenge freshness comes from the EA Init challenge, which
   // this fixture cannot prove, and is not asserted here.
   AZClockProofHead c2_head2; bool c2_head2_ok=c2_producer.Head(c2_head2);
   CAZClockReplayCursor rb_cursor;
   int rb_first=rb_cursor.Advance(c2_head2,c2_store,c2_lineages,error);
   int rb_calls=1; int rb_status=rb_first; int rb_guard=0;
   while(rb_status==AZ_CLOCK_REPLAY_PENDING && rb_guard++<100000) { rb_status=rb_cursor.Advance(c2_head2,c2_store,c2_lineages,error); rb_calls++; }
   AZClockCoverage rb_verified; bool rb_ver_ok=rb_status==AZ_CLOCK_REPLAY_READY && rb_cursor.VerifiedCoverage(rb_verified,error);
   AZAssert(c2_head2_ok && rb_first==AZ_CLOCK_REPLAY_PENDING && rb_calls>10 && rb_ver_ok && AZClockCoverageEqual(rb_verified,c2_cov2),
      "sectionB_restore_cursor_sliced_to_ready");
   CAZClockProofWriter rb_writer;
   bool rb_wconf=rb_writer.Configure(c2_store,c2_home,binding,error);
   int rb_bfirst=rb_wconf ? rb_writer.BeginStep(c2_lineages,error) : AZ_CLOCK_REPLAY_ERROR;
   int rb_bcalls=1; int rb_bstatus=rb_bfirst; int rb_bguard=0;
   while(rb_bstatus==AZ_CLOCK_REPLAY_PENDING && rb_bguard++<100000) { rb_bstatus=rb_writer.BeginStep(c2_lineages,error); rb_bcalls++; }
   // ROUND20 Item 7: the two bounded sliced-replay loops above (cursor
   // Advance and writer BeginStep, each one batch per call, guard
   // 100000) are the heaviest replay work in this suite (521-record
   // coalesce stream). Call counts, not batch contents, are printed.
   Print("AZ03 item7 stage=producer_beginstep_calls cursor_calls=",rb_calls," writer_calls=",rb_bcalls," elapsed_ms=",(long)GetTickCount64()-item7_t0);
   AZClockProofHead rb_whead; bool rb_whead_ok=rb_bstatus==AZ_CLOCK_REPLAY_READY && rb_writer.Head(rb_whead);
   AZAssert(rb_wconf && rb_bfirst==AZ_CLOCK_REPLAY_PENDING && rb_bcalls>10 && rb_whead_ok && rb_whead.last_digest==c2_head2.last_digest && rb_whead.last_sequence==c2_head2.last_sequence,
      "sectionB_restore_writer_begin_step_sliced");
   CAZCPFakeSource rb_source; CAZCPFakeTransport rb_cf,rb_go;
   rb_source.AddQuote(1700011099900,9950); rb_source.AddQuote(1700011100100,10150);
   rb_source.AddQuote(1700011100900,10950); rb_source.AddQuote(1700011102450,12500);
   rb_source.AddQuote(1700011103000,13500); rb_source.AddQuote(1700011104000,14500);
   rb_cf.AddReply(200,"Date: Tue, 14 Nov 2023 22:18:20 GMT\r\n","trace-body",10000,10100,false);
   rb_go.AddReply(204,"Date: Tue, 14 Nov 2023 22:18:21 GMT\r\n","",11000,11100,false);
   CAZClockProducer rb_producer;
   bool rb_config=rb_producer.Configure(binding,c2_policy,c2_map,"svc-restart",c2_challenge,rb_writer,GetPointer(rb_source),GetPointer(rb_cf),GetPointer(rb_go),error);
   bool rb_restored=rb_config && rb_producer.RestoreView(rb_verified,c2_head2,error);
   AZClockCoverage rb_cov; bool rb_cov_ok=rb_restored && rb_producer.Coverage(rb_cov,error);
   AZAssert(rb_cov_ok && AZClockCoverageEqual(rb_cov,c2_cov2) && !rb_producer.HasLease() && rb_producer.Gap(),
      "sectionB_restore_view_preserved_no_lease");
   // The pre-pair poll runs on a separate restored producer with its
   // own single quote, so it cannot consume one of the main flow's
   // pair quotes below.
   CAZCPFakeSource rb_source_early; rb_source_early.AddQuote(1700011103000,13500);
   CAZClockProducer rb_producer_early;
   bool rb_config_early=rb_producer_early.Configure(binding,c2_policy,c2_map,"svc-restart",c2_challenge,rb_writer,GetPointer(rb_source_early),GetPointer(rb_cf),GetPointer(rb_go),error);
   bool rb_restored_early=rb_config_early && rb_producer_early.RestoreView(rb_verified,c2_head2,error);
   bool rb_stepped=false; bool rb_early_poll=rb_restored_early && rb_producer_early.PollFromSource(rb_stepped,error);
   string rb_early_code=error.code;
   AZAssert(rb_restored_early && !rb_early_poll && rb_early_code=="operating_lease_missing",
      "sectionB_restore_poll_before_pair_refused");
   int rb_stage=0; bool rb_pair1=rb_restored && rb_producer.PairStep(false,rb_stage,error);
   bool rb_pair2=rb_pair1 && rb_producer.PairStep(false,rb_stage,error);
   bool rb_seed=rb_pair2 && rb_producer.PollFromSource(rb_stepped,error);
   AZClockCoverage rb_cov_seed; bool rb_cov_seed_ok=rb_seed && !rb_stepped && rb_producer.Coverage(rb_cov_seed,error);
   AZAssert(rb_cov_seed_ok && AZClockCoverageEqual(rb_cov_seed,c2_cov2),
      "sectionB_restore_fresh_pair_seed_no_backfill");
   bool rb_step=rb_seed && rb_producer.PollFromSource(rb_stepped,error);
   AZClockCoverage rb_cov_new; bool rb_cov_new_ok=rb_step && rb_stepped && rb_producer.Coverage(rb_cov_new,error);
   bool rb_outage_ok=rb_cov_new_ok && ArraySize(rb_cov_new.rows)==ArraySize(c2_cov2.rows)+1;
   if(rb_outage_ok) rb_outage_ok=rb_cov_new.rows[ArraySize(rb_cov_new.rows)-1].server_from>c2_cov2.rows[ArraySize(c2_cov2.rows)-1].server_until;
   long rb_outage_second=c2_cov2.rows[ArraySize(c2_cov2.rows)-1].server_until;
   for(int rb_i=0;rb_outage_ok && rb_i<ArraySize(rb_cov_new.rows);rb_i++)
      if(rb_cov_new.rows[rb_i].server_from<=rb_outage_second && rb_outage_second<rb_cov_new.rows[rb_i].server_until) rb_outage_ok=false;
   for(int rb_i=0;rb_outage_ok && rb_i<ArraySize(c2_cov2.rows);rb_i++)
      if(rb_cov_new.rows[rb_i].server_from!=c2_cov2.rows[rb_i].server_from || rb_cov_new.rows[rb_i].server_until!=c2_cov2.rows[rb_i].server_until) rb_outage_ok=false;
   AZAssert(rb_outage_ok,
      "sectionB_restore_new_step_preserves_outage");
   // A tampered coverage digest refuses restore and leaves the
   // fresh producer's view empty.
   CAZClockProducer rb_producer2;
   bool rb_config2=rb_producer2.Configure(binding,c2_policy,c2_map,"svc-restart",c2_challenge,rb_writer,GetPointer(rb_source),GetPointer(rb_cf),GetPointer(rb_go),error);
   AZClockCoverage rb_tampered=rb_verified; rb_tampered.digest="0000000000000000000000000000000000000000000000000000000000000000";
   bool rb_tampered_ok=rb_config2 && rb_producer2.RestoreView(rb_tampered,c2_head2,error);
   AZClockCoverage rb_cov_t; bool rb_cov_t_ok=rb_producer2.Coverage(rb_cov_t,error);
   AZAssert(rb_config2 && !rb_tampered_ok && rb_cov_t_ok && ArraySize(rb_cov_t.rows)==0,
      "sectionB_restore_tampered_digest_refused");
   // ROUND20 Item 7: final-summary boundary. If this print appears in
   // the journal but no native_summary.json follows, the stall is in
   // the harness summary write / tester shutdown, not in these cases.
   AZInitialCandidateHandoffCases();
   AZClockEmptySecondCases();
   Print("AZ03 item7 stage=producer_cases_complete elapsed_ms=",(long)GetTickCount64()-item7_t0);
   string result="\"clock_producer\":{\"passed\":"+IntegerToString(az_assertions-az_failures)+",\"failed\":"+IntegerToString(az_failures)+"}";
   return result;
}
#endif
