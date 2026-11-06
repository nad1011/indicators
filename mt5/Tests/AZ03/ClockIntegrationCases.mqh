#ifndef AZ03_TESTS_CLOCK_INTEGRATION_CASES_MQH
#define AZ03_TESTS_CLOCK_INTEGRATION_CASES_MQH
#include "Services/ClockProducer.mqh"
#include "ServiceInputs.mqh"
#include "Journal.mqh"
#include "ControllerCases.mqh"
// ROUND14 Task 4 native cases. NOT RUN on Linux: this machine has no
// MT5/MetaEditor, so every assertion below is WINDOWS-PENDING.
// Straight-line AZAssert calls only (no assert inside any loop or
// helper), so suites.json grows by exactly the number of AZAssert
// calls in AZClockIntegrationCases().
//
// SCOPE, STATED HONESTLY: timer_replays_producer_frame (plus its
// repeat and restart companions) drives the REAL CAZController.Timer
// with a REAL CAZServiceInputs on the controller owner directory, a
// REAL CAZClockProducer publishing through the REAL file proof
// store, a REAL journal trailer commit for policy authorization, and
// the REAL bound challenge/marker files. All other names exercise
// the exact adoption decision chain Timer wires (producer -> file
// store -> replay cursor -> runtime -> journal trailer -> post-commit
// AZServiceClock) at component level with the same real classes; they
// are NOT Timer executions and must never be reported as such. The
// marker-after race inside Timer cannot be triggered deterministically
// from the harness (it would require replacing the marker file between
// two reads inside one Timer call), so it is code-reviewed only.
// Timing note: the Timer block scripts fake uptimes from the live
// GetTickCount64() because the controller runtime cannot use test
// uptime; the whole Timer block must run inside the 3000 ms freshness
// window, which is inherent to the production rule, not the test.
// Fake quote server seconds follow the Task B pattern shifted to the
// 2026 fixture epoch (broker server 1767672000, offset 10800):
// pair dates Tue, 06 Jan 2026 00:59:56/57 GMT, pair quote seconds
// 1767671995/1767671996/1767671996/1767671998, lease observed
// 1767661198/1767671998, poll seconds 1767671999 (seed) and
// 1767672000 (step). Nothing here stages, confirms, or grants
// readiness except the explicit Panel Stage/Confirm policy
// authorization in the Timer block; MarkAccepted is exercised as the
// cursor operation only, and every journal commit is a test journal.
class CAZCIFakeSource : public IAZClockObservationSource
{
public:
   string fake_symbol;
   long q_server[2048]; long q_uptime[2048]; double q_bid[2048]; double q_ask[2048]; int q_count; int q_index; long last_uptime;
   AZClockProcessMarker marker; bool marker_set;
   CAZCIFakeSource() { fake_symbol="NAS100"; q_count=0; q_index=0; last_uptime=0; marker_set=false; }
   void AddQuote(const long server,const long uptime) { q_server[q_count]=server; q_uptime[q_count]=uptime; q_bid[q_count]=999; q_ask[q_count]=1000; q_count++; }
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
class CAZCIFakeTransport : public IAZHttp
{
public:
   int r_status[64]; string r_headers[64]; string r_body[64]; long r_start[64]; long r_end[64]; bool r_fail[64]; int r_count; int r_index; int requests;
   CAZCIFakeTransport() { r_count=0; r_index=0; requests=0; }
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
void AZCIBinding(AZBinding &b) { b.server="round14-fixture"; b.login="1"; b.symbol="NAS100"; b.magic="1"; }
// ROUND20 Item 1 live fake source/transport for the integration
// Confirm block (no asserts inside): same live-uptime rationale
// as the services CAZR20Cand* fakes — fixed Section C servers and
// dates, live GetTickCount64() uptimes, zero-duration requests —
// because the Loop marker and the request expiry are live. The
// scripted CAZCIFakeSource/Transport cannot serve a Loop pair:
// their small scripted uptimes predate the Loop marker and would
// fail freshness on sight. ROUND23 Item 6: fake_symbol defaults to
// NAS100 and the integration block sets it to the Loop binding
// before Configure, as a harmless generalization only: the bound
// symbol here is NAS100 (RiskCases.mqh:8 override), so the old
// hardcoded NAS100 check would have passed, not refused.
class CAZR20CILiveSource : public IAZClockObservationSource
{
public:
   long q_server[16]; int q_count; int q_index; string fake_symbol;
   CAZR20CILiveSource() { q_count=0; q_index=0; fake_symbol="NAS100"; }
   void AddQuote(const long server) { q_server[q_count]=server; q_count++; }
   virtual bool Quote(const AZBinding &binding,AZClockQuoteProof &quote,AZError &error) override
   {
      AZClockQuoteProof out; quote=out;
      if(binding.symbol!=fake_symbol) return AZFail(error,"operating_source_binding","fake candidate source symbol mismatch");
      if(q_count==0) return AZFail(error,"operating_source_tick","fake candidate source quote queue empty");
      int i=q_index<q_count ? q_index : q_count-1; if(q_index<q_count) q_index++;
      out.symbol=binding.symbol; out.server_msc=q_server[i]; out.observed_uptime_msc=(long)GetTickCount64(); out.active_lease_record=0; out.bid=999; out.ask=1000; quote=out; return true;
   }
   virtual long UptimeMsc() override { return (long)GetTickCount64(); }
   virtual bool ProcessMarker(AZClockProcessMarker &marker,AZError &error) override
   {
      return AZFail(error,"operating_source_marker","fake candidate source has no marker");
   }
};
class CAZR20CILiveTransport : public IAZHttp
{
public:
   int t_status; string t_headers; string t_body;
   CAZR20CILiveTransport() { t_status=200; t_headers=""; t_body=""; }
   virtual bool Request(const string method,const string endpoint,const uchar &body[],const int timeout_ms,AZHttpReply &reply,AZError &error) override
   {
      AZHttpReply empty; reply=empty;
      long now=(long)GetTickCount64();
      reply.start_msc=now; reply.end_msc=now; reply.status=t_status; reply.headers=t_headers; reply.body=t_body;
      uchar bytes[]; int n=StringToCharArray(t_body,bytes,0,WHOLE_ARRAY,CP_UTF8)-1; if(n<0) n=0; ArrayResize(reply.raw_body,n);
      for(int k=0;k<n;k++) reply.raw_body[k]=(uchar)bytes[k];
      return true;
   }
};
void AZCIMap(AZClockMap &map)
{
   AZBinding b; AZCIBinding(b);
   map.envelope.version="az03-native-v1"; map.envelope.kind="clock_map"; map.envelope.time_basis="broker"; map.envelope.binding=b;
   map.envelope.utc.present=true; map.envelope.utc.value="2026-01-06T00:00:00+00:00";
   map.id="clock-1"; map.server_from=1767660000; map.server_until=1767680000; map.offset_seconds=10800; map.verified=true;
   map.evidence_id.present=true; map.evidence_id.value="ev-1"; map.map_version="v1";
   ArrayResize(map.rows,1);
   map.rows[0].server_from=1767660000; map.rows[0].server_until=1767680000; map.rows[0].utc_from=1767660000-10800; map.rows[0].utc_until=1767680000-10800;
   map.rows[0].offset_seconds=10800; map.rows[0].provenance="broker"; map.rows[0].version="v1";
   // Explicit synthetic dated NY evidence, never a broker DST inference.
   ArrayResize(map.ny_rows,1);
   map.ny_rows[0].utc_from=1767660000-10800; map.ny_rows[0].utc_until=1767680000-10800;
   map.ny_rows[0].offset_seconds=-18000; map.ny_rows[0].provenance="synthetic-fixture"; map.ny_rows[0].version="v1";
}
void AZCIPolicy(AZClockLeasePolicy &policy,const string map_digest)
{
   AZBinding b; AZCIBinding(b);
   policy.binding=b; policy.id="policy-1"; policy.config_id="cfg"; policy.config_version="1";
   policy.build_hash="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
   policy.reference_hash="bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb";
   policy.historical_digest=map_digest;
   policy.generation=1; policy.offset_seconds=10800; policy.max_lease_seconds=600; policy.renew_seconds=300; policy.max_observation_gap_msc=3000; policy.confirmed=true;
}
void AZCIChallenge(AZClockChallenge &challenge)
{
   AZBinding b; AZCIBinding(b);
   challenge.binding=b; challenge.owner_generation=1; challenge.consumer_instance="ea-ci"; challenge.nonce="nonce-ci"; challenge.issued_uptime_msc=0;
}
void AZCILineages(AZClockLineage &lineages[],const AZClockLeasePolicy &policy,const AZClockMap &map)
{
   AZBinding b; AZCIBinding(b);
   ArrayResize(lineages,1);
   AZError e; string id=""; AZClockLineageId(policy,id,e);
   lineages[0].id=id; lineages[0].historical_digest=policy.historical_digest; lineages[0].historical=map; lineages[0].policy=policy;
   lineages[0].coverage.binding=b; lineages[0].proof_head.binding=b; lineages[0].transition_digest="";
}
void AZCIMakeDirs(const string home)
{
   FolderCreate(home,FILE_COMMON); FolderCreate(home+"clock-proof",FILE_COMMON); FolderCreate(home+"clock-proof/artifacts",FILE_COMMON);
}
string AZCIHome(const string sub) { return "AZ03-Test/"+AZ03_RUN_NONCE+"/clockint-"+sub+"/"; }
// ROUND16 P3: tester-only short root for the positive Timer block
// ONLY (decision comment in Ownership.mqh AZStorageDirectory). The
// exact 43-character root fixes the controller owner directory at 108
// relative characters, which resolves to a 259-unit artifact
// destination on the reporting machine (Common 58 units) and must
// refuse; the 40-character short root keeps the complete 32-hex nonce
// and saves exactly 3 units (259 -> 256). Every other block in this
// file keeps AZStateRoot().
string AZCITimerRoot() { return "AZ03-T/"+AZ03_RUN_NONCE+"/"; }
// Component producer run on small fake uptimes (Task B pattern): one
// pair (cloudflare+google) plus seed and step polls. Returns the
// producer coverage/head/lease for the caller to verify. No asserts.
// The caller supplies the challenge so runtime tests can echo the
// runtime's own challenge (Accept refuses any other echo).
bool AZCIFrame(const string home,const AZClockLeasePolicy &policy,const AZClockMap &map,const string svc,const AZClockChallenge &challenge,AZClockCoverage &coverage,AZClockProofHead &head,AZClockLease &lease,AZError &error)
{
   AZBinding b; AZCIBinding(b);
   AZCIMakeDirs(home);
   CAZFileProofStore store; CAZClockProofWriter writer;
   if(!store.Configure(home,error) || !writer.Configure(store,home,b,error)) return false;
   AZClockLineage lineages[]; AZCILineages(lineages,policy,map);
   if(!writer.Begin(lineages,error)) return false;
   CAZCIFakeSource source; CAZCIFakeTransport cloudflare,google;
   source.AddQuote(1767671995900,9950); source.AddQuote(1767671996100,10150);
   source.AddQuote(1767671996900,10950); source.AddQuote(1767671998450,12500);
   source.AddQuote(1767671999000,13500); source.AddQuote(1767672000000,14500);
   cloudflare.AddReply(200,"Date: Tue, 06 Jan 2026 00:59:56 GMT\r\n","trace-body",10000,10100,false);
   google.AddReply(204,"Date: Tue, 06 Jan 2026 00:59:57 GMT\r\n","",11000,11100,false);
   CAZClockProducer producer;
   if(!producer.Configure(b,policy,map,svc,challenge,writer,GetPointer(source),GetPointer(cloudflare),GetPointer(google),error)) return false;
   int stage=0; bool stepped=false;
   if(!producer.PairStep(false,stage,error) || !producer.PairStep(false,stage,error)) return false;
   if(!producer.PollFromSource(stepped,error) || stepped) return false;
   if(!producer.PollFromSource(stepped,error) || !stepped) return false;
   if(!producer.Coverage(coverage,error) || !producer.Head(head) || !producer.Lease(lease)) return false;
   return true;
}
// Bounded cursor replay to READY (or to a terminal non-READY state).
// No asserts: the caller asserts on the returned status.
int AZCIReplay(const AZClockProofHead &head,CAZFileProofStore &store,const AZClockLineage &lineages[],CAZClockReplayCursor &cursor,AZError &error)
{
   int status=cursor.ResetAndVerify(head,store,lineages,error);
   int guard=0;
   while(status==AZ_CLOCK_REPLAY_PENDING && guard++<100000)
      status=cursor.Advance(head,store,lineages,error);
   return status;
}
string AZCIHex64(const string ch)
{
   string out="";
   for(int i=0;i<64;i++) out+=ch;
   return out;
}
void AZCICheckpoint(AZOperatingClockCheckpoint &cp,const AZClockLeasePolicy &policy,const AZClockMap &map)
{
   AZBinding b; AZCIBinding(b);
   AZClockLineage lineages[]; AZCILineages(lineages,policy,map);
   cp.policy=policy; cp.coverage.binding=b; cp.proof_head.binding=b;
   ArrayResize(cp.lineages,1); cp.lineages[0]=lineages[0];
   cp.lineage_root=AZCIHex64("r"); cp.last_server=1767671998; cp.last_utc=1767661198; cp.accepted_service_sequence=0;
}
#include "ClockCatchupCases.mqh"
string AZClockIntegrationCases()
{
   AZError error;
   // ROUND20 Item 7: suite-start monotonic clock (GetTickCount64 is real
   // monotonic time; Tester Sleep advances virtual time and is never
   // used for elapsed figures). Section prints carry stage + elapsed
   // ms + counts only: no payloads, digests, bindings or paths.
   long item7_t0=(long)GetTickCount64();
   // ============ REAL Timer block ============
   CAZExecutionBroker broker; CAZMutableState unused; AZSetup setup; AZReadiness ready;
   AZControllerFixture(broker,unused,setup,ready,"9799"); broker.refresh_uptime=true;
   AZBinding b=unused.value.envelope.binding;
   CAZFixtureRates rates; AZFixtureSource(rates); rates.fail_read=true;
   string home=""; AZStorageDirectory(AZCITimerRoot(),b,home,error);
   AZCIMakeDirs(home);
   CAZServiceInputs inputs;
   AZClockMap ci_map; AZCIMap(ci_map); ci_map.envelope.binding=b;
   string ci_map_digest=""; AZClockMapDigest(ci_map,ci_map_digest,error);
   AZClockLeasePolicy ci_policy; AZCIPolicy(ci_policy,ci_map_digest); ci_policy.binding=b;
   ci_policy.config_id="native-fixture-config"; ci_policy.config_version="v1";
   ci_policy.build_hash=az_controller_build; ci_policy.reference_hash=az_controller_reference; ci_policy.confirmed=false;
   AZLocalConfiguration ci_config; ci_config.binding=b; ci_config.id="native-fixture-config"; ci_config.version="v1"; ci_config.source_id="explicit-fixture-evidence";
   ci_config.build_hash=az_controller_build; ci_config.reference_hash=az_controller_reference; ci_config.clock=ci_map;
   ArrayResize(ci_config.economics,1); ci_config.economics[0]=broker.account.economics[0]; ci_config.anchor=broker.history; ci_config.be_policy=AZManagementPolicy(b);
   CAZController controller;
   AZAssert(inputs.Configure(home,b,error),"clockint_inputs_configured");
   AZAssert(controller.Init(AZCITimerRoot(),b,az_controller_build,az_controller_reference,error,GetPointer(broker),GetPointer(rates),GetPointer(inputs),false),"clockint_controller_init");
   AZControlRequest request; request.binding=b; request.action="configuration"; request.configuration=ci_config;
   bool config_staged=controller.Stage(request,error); bool config_confirmed=config_staged && controller.Confirm(error);
   if(!config_confirmed) PrintFormat("AZ03 clockint configuration stage=%s error=%s detail=%s",config_staged ? "true" : "false",error.code,error.message);
   AZAssert(config_confirmed,"clockint_config_confirmed");
   request.action="clock_lease_policy"; request.lease_policy=ci_policy;
   bool policy_staged=controller.Stage(request,error); bool policy_confirmed=policy_staged && controller.Confirm(error);
   if(!policy_confirmed) PrintFormat("AZ03 clockint policy stage=%s error=%s detail=%s",policy_staged ? "true" : "false",error.code,error.message);
   AZAssert(policy_confirmed,"clockint_policy_confirmed");
   // ============ ROUND18 Item 2 (c): ordinary-commit repair ============
   // The policy export above (clock-policy.bin + descriptor LAST)
   // names the journal tip at Confirm time. An ordinary later
   // commit preserves the committed trailer but advances the
   // journal sequence and record digest, so the old descriptor
   // becomes STALE (not revoked: the tip still authorizes the same
   // policy). A Pause commit is such an ordinary commit: it stages
   // no operating trailer. After it, full tip verification must
   // refuse stale, the production verify-or-repair sequence must
   // repair from the tip itself (no new Confirm) and report
   // repaired=true, and tip verification must then pass again.
   // NOT RUN on Linux; WINDOWS-PENDING.
   AZControlRequest r18_pause; r18_pause.binding=b; r18_pause.action="Pause";
   bool r18_pause_staged=controller.Stage(r18_pause,error); bool r18_pause_confirmed=r18_pause_staged && controller.Confirm(error);
   AZError r18_stale_error; bool r18_stale_ok=AZVerifyCommittedPolicyAuthority(home,b,"native-fixture-config","v1",ci_map_digest,r18_stale_error);
   AZAssert(r18_pause_confirmed && !r18_stale_ok && r18_stale_error.code=="operating_policy_stale","round18_ordinary_commit_makes_export_stale");
   bool r18_repaired=false; AZError r18_repair_error;
   bool r18_repair_ok=AZVerifyOrRepairCommittedPolicyAuthority(home,b,"native-fixture-config","v1",ci_map_digest,r18_repaired,r18_repair_error);
   AZAssert(r18_repair_ok && r18_repaired,"round18_startup_repairs_stale_export_from_tip");
   AZError r18_after_error; bool r18_after_ok=AZVerifyCommittedPolicyAuthority(home,b,"native-fixture-config","v1",ci_map_digest,r18_after_error);
   AZAssert(r18_after_ok,"round18_repaired_export_verifies_against_new_tip");
   AZClockChallenge challenge;
   AZAssert(AZReadClockChallenge(home,challenge,error),"clockint_challenge_read");
   long B0=(long)GetTickCount64();
   AZClockProcessMarker marker; marker.binding=b; marker.service_instance="svc-ci"; marker.started_uptime_msc=B0;
   AZAssert(AZPublishClockProcessMarker(home,marker,error),"clockint_marker_published");
   CAZFileProofStore store; CAZClockProofWriter writer;
   AZAssert(store.Configure(home,error) && writer.Configure(store,home,b,error),"clockint_writer_configured");
   AZClockLeasePolicy prod_policy=ci_policy; prod_policy.confirmed=true;
   AZClockLineage lineages[]; AZCILineages(lineages,prod_policy,ci_map);
   lineages[0].coverage.binding=b; lineages[0].proof_head.binding=b;
   AZAssert(writer.Begin(lineages,error),"clockint_writer_begin");
   CAZCIFakeSource source; CAZCIFakeTransport cloudflare,google;
   source.AddQuote(1767671995900,B0); source.AddQuote(1767671996100,B0+200);
   source.AddQuote(1767671996900,B0+1000); source.AddQuote(1767671998450,B0+2500);
   source.AddQuote(1767671999000,B0+3500); source.AddQuote(1767672000000,B0+4500);
   cloudflare.AddReply(200,"Date: Tue, 06 Jan 2026 00:59:56 GMT\r\n","trace-body",B0+50,B0+150,false);
   google.AddReply(204,"Date: Tue, 06 Jan 2026 00:59:57 GMT\r\n","",B0+1050,B0+1150,false);
   CAZClockProducer producer;
   bool producer_configured=producer.Configure(b,prod_policy,ci_map,"svc-ci",challenge,writer,GetPointer(source),GetPointer(cloudflare),GetPointer(google),error);
   AZAssert(producer_configured,"clockint_producer_configured");
   int stage=0; bool stepped=false;
   bool pair1=producer.PairStep(false,stage,error); int stage1=stage;
   bool pair2=producer.PairStep(false,stage,error);
   AZAssert(pair1 && stage1==0 && pair2 && stage==1 && cloudflare.requests+google.requests==2,"clockint_pair_complete");
   AZClockLease lease; bool have_lease=producer.Lease(lease);
   AZAssert(have_lease && lease.observed_utc==1767661198 && lease.observed_server==1767671998 && lease.pair_uptime_msc==B0+2500 && lease.consumer_instance==challenge.consumer_instance && lease.challenge_nonce==challenge.nonce,"clockint_lease_fields");
   bool seed_ok=producer_configured && have_lease && producer.PollFromSource(stepped,error); bool seed_stepped=stepped;
   bool step_ok=seed_ok && producer.PollFromSource(stepped,error);
   AZClockCoverage coverage; bool cov_ok=producer.Coverage(coverage,error);
   AZClockProofHead head; bool head_ok=producer_configured && producer.Head(head);
   AZAssert(seed_ok && !seed_stepped && step_ok && stepped && cov_ok && head_ok && ArraySize(coverage.rows)==1,"clockint_poll_step");
   AZServiceSnapshot frame; frame.binding=b; frame.id="ci-service-1"; frame.sequence=1;
   frame.produced_server=lease.observed_server; frame.expires_server=lease.observed_server+600;
   frame.config_id="native-fixture-config"; frame.config_version="v1"; frame.clock_status="ready";
   frame.clock_source_id=AZ03_CLOCK_LEASE_SOURCE_ID; frame.clock_source_version=AZ03_CLOCK_LEASE_SOURCE_VERSION;
   frame.service_instance="svc-ci"; frame.consumer_instance=challenge.consumer_instance; frame.challenge_nonce=challenge.nonce;
   frame.produced_uptime_msc=producer.ProducedUptime(); frame.pair_uptime_msc=producer.PairUptime();
   frame.lease=lease; frame.coverage=coverage; frame.proof_head=head;
   string frame_digest=""; AZServiceDigestV2(frame,frame_digest);
   // CPU-only test wait: MT5 tester Sleep advances virtual time,
   // so use real monotonic time with a 4500 ms deadline and stop abort.
   // Never publish a future observation or backdate the challenge.
   long wait_deadline=(long)GetTickCount64()+4500;
   while(!IsStopped() && (long)GetTickCount64()<frame.produced_uptime_msc && (long)GetTickCount64()<wait_deadline) { }
   bool observation_reached=!IsStopped() && (long)GetTickCount64()>=frame.produced_uptime_msc;
   if(!observation_reached) PrintFormat("AZ03 clockint observation wait expired now=%I64d produced=%I64d",(long)GetTickCount64(),frame.produced_uptime_msc);
   AZServiceSnapshot loaded; bool published=observation_reached && AZPublishServiceSnapshotV2(home,frame,error);
   bool load_ok=false; if(published) load_ok=inputs.LoadOperating(loaded,error);
   AZAssert(published && load_ok && loaded.sequence==1 && AZClockCoverageEqual(loaded.coverage,coverage) && loaded.proof_head.last_digest==head.last_digest,"clockint_frame_published_load_operating");
   // ROUND16 Section B: bounded adoption. The frame's stream is
   // three batches (pair, seed, step), so ONE Timer call cannot adopt
   // it: the first call walks one batch and stays PENDING, installing
   // nothing (sequence 0, service waiting, not blocked). Later Timer
   // calls advance the retained cursor one batch each (pending steps
   // run even while the 1000 ms service refresh is throttled) until
   // the frame adopts. No assert lives inside the drive loop.
   controller.TradeChanged(); bool timer_ok=controller.Timer(error);
   string timer_error_code=error.code,timer_error_message=error.message;
   AZState state; controller.State(state); AZHealth health; controller.Health(health);
   string service_reason=""; string service_status="";
   for(int i=0;i<ArraySize(health.components);i++) if(health.components[i].name=="service") { service_status=health.components[i].status; service_reason=health.components[i].reason; }
   AZAssert(timer_ok && state.controller.service_sequence==0 && service_status=="waiting" && service_reason=="operating_replay_pending",
      "sectionB_timer_first_call_pending_not_adopted");
   int timer_calls=1; bool timer_adopted=false;
   for(int ti=0;ti<50 && !timer_adopted;ti++)
   {
      controller.TradeChanged(); timer_ok=controller.Timer(error); timer_calls++;
      controller.State(state); controller.Health(health);
      service_status=""; service_reason="";
      for(int i=0;i<ArraySize(health.components);i++) if(health.components[i].name=="service") { service_status=health.components[i].status; service_reason=health.components[i].reason; }
      timer_adopted=timer_ok && state.controller.service_sequence==1 && state.controller.service_digest==frame_digest && service_status=="ready";
   }
   if(!timer_adopted) PrintFormat("AZ03 clockint Timer ok=%s error=%s detail=%s service=%s reason=%s sequence=%I64d calls=%d",timer_ok ? "true" : "false",timer_error_code,timer_error_message,service_status,service_reason,state.controller.service_sequence,timer_calls);
   AZAssert(timer_adopted && timer_calls>1 && timer_calls<=50,"timer_replays_producer_frame");
   AZControllerRefreshService(controller,error); controller.State(state);
   AZAssert(state.controller.service_sequence==1 && state.controller.service_digest==frame_digest,"repeat_frame_idempotent");
   controller.Shutdown();
   CAZServiceInputs inputs2; inputs2.Configure(home,b,error);
   CAZController restarted;
   AZAssert(restarted.Init(AZCITimerRoot(),b,az_controller_build,az_controller_reference,error,GetPointer(broker),GetPointer(rates),GetPointer(inputs2),false),"clockint_restart_init");
   // ROUND20 Item 2: an EA restart invalidates the old runtime
   // challenge. Init above published a FRESH challenge, so the
   // repeat frame (still echoing the original challenge) must be
   // refused by TimerOperatingReplay phase 0 with
   // operating_runtime_challenge -- it can never become ready by
   // looping Timer on the old frame, and the journal sequence/digest
   // are preserved through the refusal. A restart therefore
   // requires a NEW PAIR under the fresh challenge (the production
   // re-pair path); only its frame can adopt. The production Accept
   // gate is NOT loosened and the old challenge is NOT reused.
   // NOT RUN on Linux; WINDOWS-PENDING.
   bool stale_blocked=false; int stale_calls=0;
   for(int ri=0;ri<10 && !stale_blocked;ri++)
   {
      restarted.TradeChanged(); restarted.Timer(error); stale_calls++;
      restarted.State(state); AZHealth stale_health; restarted.Health(stale_health);
      for(int i=0;i<ArraySize(stale_health.components);i++) if(stale_health.components[i].name=="service") stale_blocked=stale_health.components[i].status=="blocked" && stale_health.components[i].reason=="operating_runtime_challenge";
   }
   AZAssert(stale_blocked && state.controller.service_sequence==1 && state.controller.service_digest==frame_digest,"sectionB_restart_stale_frame_challenge_refused");
   AZAssert(state.controller.service_sequence==1 && state.controller.service_digest==frame_digest,"restart_requires_new_pair_and_preserves_mapping");
   // Fresh pair under the restarted EA challenge. Reconfiguration
   // discards process-local authority; restore only verified coverage,
   // exactly as the production service's restart path does. The
   // fresh pair's scripted uptimes continue the anchor arithmetic
   // of the first pair (same Date replies, windows enclosed by the
   // new bracketing quotes, servers within 2000 ms of prediction),
   // so the new lease observes the same second (1767661198). The
   // first post-renewal poll gaps (uptime jump past the 3000 ms
   // observation window) -- the outage gap is preserved, never
   // backfilled -- the next poll seeds, and the following poll steps
   // one new row, so coverage grows from 1 row to 2 rows.
   AZClockChallenge challenge2;
   AZAssert(AZReadClockChallenge(home,challenge2,error),"clockint_restart_challenge_read");
   source.AddQuote(1767671997000,B0+3900); source.AddQuote(1767671997000,B0+4100);
   source.AddQuote(1767671998000,B0+5500); source.AddQuote(1767672000000,B0+6700);
   cloudflare.AddReply(200,"Date: Tue, 06 Jan 2026 00:59:56 GMT\r\n","trace-body",B0+3950,B0+4050,false);
   google.AddReply(204,"Date: Tue, 06 Jan 2026 00:59:57 GMT\r\n","",B0+5550,B0+5650,false);
   bool rprod_configured=producer.Configure(b,prod_policy,ci_map,"svc-ci",challenge2,writer,GetPointer(source),GetPointer(cloudflare),GetPointer(google),error) && producer.RestoreView(coverage,head,error);
   int rstage=0; bool rpair1=rprod_configured && producer.PairStep(false,rstage,error); int rstage1=rstage;
   bool rpair2=rpair1 && producer.PairStep(false,rstage,error);
   AZAssert(rpair1 && rstage1==0 && rpair2 && rstage==1 && cloudflare.requests+google.requests==4,"clockint_restart_renewal_pair_complete");
   AZClockLease lease2; bool have_lease2=producer.Lease(lease2);
   AZAssert(have_lease2 && lease2.observed_utc==1767661198 && lease2.observed_server==1767672000 && lease2.pair_uptime_msc==B0+6700 && lease2.consumer_instance==challenge2.consumer_instance && lease2.challenge_nonce==challenge2.nonce,"clockint_restart_lease_fields");
   source.AddQuote(1767672002000,B0+7700);
   bool rgap_stepped=false; bool rgap_ok=producer.PollFromSource(rgap_stepped,error);
   source.AddQuote(1767672000000,B0+8700);
   bool rseed_stepped=false; bool rseed_ok=!rgap_ok && producer.PollFromSource(rseed_stepped,error);
   source.AddQuote(1767672001000,B0+9700);
   bool rstep_stepped=false; bool rstep_ok=rseed_ok && producer.PollFromSource(rstep_stepped,error);
   AZClockCoverage coverage2; bool cov2_ok=rstep_ok && producer.Coverage(coverage2,error);
   AZClockProofHead head2; bool head2_ok=cov2_ok && producer.Head(head2);
   AZAssert(!rgap_ok && rseed_ok && !rseed_stepped && rstep_ok && rstep_stepped && cov2_ok && head2_ok && ArraySize(coverage2.rows)==2 && head2.last_sequence==20,"clockint_restart_renewal_coverage");
   AZServiceSnapshot frame2; frame2.binding=b; frame2.id="ci-service-2"; frame2.sequence=2;
   frame2.produced_server=lease2.observed_server; frame2.expires_server=lease2.observed_server+600;
   frame2.config_id="native-fixture-config"; frame2.config_version="v1"; frame2.clock_status="ready";
   frame2.clock_source_id=AZ03_CLOCK_LEASE_SOURCE_ID; frame2.clock_source_version=AZ03_CLOCK_LEASE_SOURCE_VERSION;
   frame2.service_instance="svc-ci"; frame2.consumer_instance=challenge2.consumer_instance; frame2.challenge_nonce=challenge2.nonce;
   frame2.produced_uptime_msc=producer.ProducedUptime(); frame2.pair_uptime_msc=producer.PairUptime();
   frame2.lease=lease2; frame2.coverage=coverage2; frame2.proof_head=head2;
   string frame2_digest=""; AZServiceDigestV2(frame2,frame2_digest);
   long r2_deadline=(long)GetTickCount64()+4500;
   while(!IsStopped() && (long)GetTickCount64()<frame2.produced_uptime_msc && (long)GetTickCount64()<r2_deadline) { }
   bool r2_reached=!IsStopped() && (long)GetTickCount64()>=frame2.produced_uptime_msc;
   if(!r2_reached) PrintFormat("AZ03 clockint renewal observation wait expired now=%I64d produced=%I64d",(long)GetTickCount64(),frame2.produced_uptime_msc);
   AZServiceSnapshot loaded2; bool r2_published=r2_reached && AZPublishServiceSnapshotV2(home,frame2,error);
   bool r2_load_ok=false; if(r2_published) r2_load_ok=inputs2.LoadOperating(loaded2,error);
   AZAssert(r2_published && r2_load_ok && loaded2.sequence==2 && AZClockCoverageEqual(loaded2.coverage,coverage2) && loaded2.proof_head.last_digest==head2.last_digest,"clockint_restart_frame_published_load_operating");
   // ROUND16 Section B, ROUND20 Item 2: the restarted controller
   // re-verifies the committed head in bounded slices (phase 1)
   // before the renewal frame's suffix (phase 2) can adopt, so it
   // needs several Timer calls; phase 1 is 5 calls (walk 3 + fold 3
   // over the frame-1 head, the last walk call also folds the first
   // batch) and phase 2 is 5 calls over the 3 new batches.
   bool restart_ready=false; int restart_calls=0;
   for(int ri=0;ri<50 && !restart_ready;ri++)
   {
      restarted.TradeChanged(); bool restart_timer=restarted.Timer(error); restart_calls++;
      restarted.State(state); AZHealth restart_health; restarted.Health(restart_health);
      for(int i=0;i<ArraySize(restart_health.components);i++) if(restart_health.components[i].name=="service") restart_ready=restart_health.components[i].status=="ready";
      if(!restart_timer) break;
   }
   AZAssert(restart_ready && restart_calls>1 && restart_calls<=50 && state.controller.service_sequence==2 && state.controller.service_digest==frame2_digest,"sectionB_restart_bounded_calls_service_ready");
   // ROUND16 Section B marker change BETWEEN Timer calls, ROUND20
   // Item 2 rework: the marker frame must come from a FRESH pair,
   // not from polls on the renewal lease. The bound quote is fixed
   // (server 1767672000), so Now agreement (|derived - quote_utc|
   // <= 2000 ms) only holds while (now - pair_uptime) stays within
   // [0, 4000] ms; the renewal pair (B0+6700) is already ~5000 ms
   // behind the marker sequence's real time, and the 1001 ms
   // service-refresh wait pushes any marker attempt past the window.
   // A second renewal pair under the same fresh challenge (pair
   // B0+12100, same anchor arithmetic, observed 1767661198 again)
   // re-anchors the window at marker time. The marker frame is
   // pair plus a post-gap seed quote (coverage stays 2 rows). The
   // two suffix batches force a pending slice even when the already
   // verified committed head is cached. Publish it, start its bounded
   // adoption, then replace the marker mid-replay: the recheck must
   // refuse the frame (sequence stays 2, service blocked), and
   // restoring the original marker must let a fresh bounded attempt
   // adopt it. NOTE: restarted is still initialized here; its
   // Shutdown below was moved after this block.
   source.AddQuote(1767671997000,B0+9200); source.AddQuote(1767671997000,B0+9400);
   source.AddQuote(1767671999000,B0+11300); source.AddQuote(1767672000000,B0+12100);
   cloudflare.AddReply(200,"Date: Tue, 06 Jan 2026 00:59:56 GMT\r\n","trace-body",B0+9250,B0+9350,false);
   google.AddReply(204,"Date: Tue, 06 Jan 2026 00:59:57 GMT\r\n","",B0+11400,B0+11600,false);
   int mstage=0; bool mpair1=producer.PairStep(true,mstage,error); int mstage1=mstage;
   bool mpair2=mpair1 && producer.PairStep(true,mstage,error);
   AZClockLease lease3; bool have_lease3=mpair2 && producer.Lease(lease3);
   AZAssert(mpair1 && mstage1==0 && mpair2 && mstage==1 && cloudflare.requests+google.requests==6 && have_lease3 && lease3.observed_utc==1767661198 && lease3.observed_server==1767672000 && lease3.pair_uptime_msc==B0+12100 && lease3.consumer_instance==challenge2.consumer_instance && lease3.challenge_nonce==challenge2.nonce,"clockint_marker_pair_complete");
   // Last continuity quote was B0+9700. Explicitly preserve the
   // observation gap; the next quote only seeds, never covers it.
   source.AddQuote(1767672001000,B0+13101); bool mk_stepped=false;
   bool mk_gap=!producer.PollFromSource(mk_stepped,error) && error.code=="operating_observation_gap";
   source.AddQuote(1767672001000,B0+13102);
   bool mk_poll=mk_gap && producer.PollFromSource(mk_stepped,error) && !mk_stepped;
   AZClockCoverage mk_cov3; AZClockProofHead mk_head3;
   bool mk_ok=mk_poll && producer.Coverage(mk_cov3,error) && producer.Head(mk_head3);
   AZServiceSnapshot frame3; frame3.binding=b; frame3.id="ci-service-3"; frame3.sequence=3;
   frame3.produced_server=lease3.observed_server; frame3.expires_server=lease3.observed_server+600;
   frame3.config_id="native-fixture-config"; frame3.config_version="v1"; frame3.clock_status="ready";
   frame3.clock_source_id=AZ03_CLOCK_LEASE_SOURCE_ID; frame3.clock_source_version=AZ03_CLOCK_LEASE_SOURCE_VERSION;
   frame3.service_instance="svc-ci"; frame3.consumer_instance=challenge2.consumer_instance; frame3.challenge_nonce=challenge2.nonce;
   frame3.produced_uptime_msc=producer.ProducedUptime(); frame3.pair_uptime_msc=producer.PairUptime();
   frame3.lease=lease3; frame3.coverage=mk_cov3; frame3.proof_head=mk_head3;
   string frame3_digest=""; AZServiceDigestV2(frame3,frame3_digest);
   long rb_deadline=(long)GetTickCount64()+4500;
   while(!IsStopped() && (long)GetTickCount64()<frame3.produced_uptime_msc && (long)GetTickCount64()<rb_deadline) { }
   bool rb_reached=!IsStopped() && (long)GetTickCount64()>=frame3.produced_uptime_msc;
   if(!rb_reached) PrintFormat("AZ03 clockint marker observation wait expired now=%I64d produced=%I64d",(long)GetTickCount64(),frame3.produced_uptime_msc);
   AZServiceSnapshot loaded3; bool rb_published=mk_ok && rb_reached && AZPublishServiceSnapshotV2(home,frame3,error);
   bool rb_load_ok=false; if(rb_published) rb_load_ok=inputs2.LoadOperating(loaded3,error);
   AZAssert(rb_published && rb_load_ok && loaded3.sequence==3 && AZClockCoverageEqual(loaded3.coverage,mk_cov3) && loaded3.proof_head.last_digest==mk_head3.last_digest,"clockint_marker_frame_published_load_operating");
   // Settle 150 ms past produced so the marker loop's phase-0 Now
   // sits mid-window ((now - pair) ~= 150, agreement diff ~= 1850)
   // instead of exactly on the 2000 ms agreement boundary, and so
   // the loop's first call is service-due (last due call was the
   // frame-2 adoption, over 2000 ms earlier): no RefreshService is
   // needed or wanted before the marker loop.
   { long settle=(long)GetTickCount64()+150; while(!IsStopped() && (long)GetTickCount64()<settle) { } }
   bool rb_blocked=false; int rb_calls=0;
   for(int ri=0;ri<50 && !rb_blocked;ri++)
   {
      // Swap the marker after the first bounded step, so the attempt
      // is genuinely mid-replay when the marker changes.
      if(ri==1)
      {
         AZClockProcessMarker changed_marker; changed_marker.binding=b; changed_marker.service_instance="svc-ci"; changed_marker.started_uptime_msc=B0+1;
         AZPublishClockProcessMarker(home,changed_marker,error);
      }
      restarted.TradeChanged(); restarted.Timer(error); rb_calls++;
      restarted.State(state); AZHealth rb_health; restarted.Health(rb_health);
      for(int i=0;i<ArraySize(rb_health.components);i++) if(rb_health.components[i].name=="service") rb_blocked=rb_health.components[i].status=="blocked" && rb_health.components[i].reason=="operating_runtime_marker";
   }
   AZAssert(rb_published && rb_blocked && state.controller.service_sequence==2,
      "sectionB_timer_marker_change_at_commit_refused");
   AZPublishClockProcessMarker(home,marker,error);
   // NO RefreshService here. The marker refusal resets the attempt
   // and cursor, so the restored attempt must first wait out the
   // 1000 ms service throttle (Timer calls
   // made while not service-due and with no pending replay do
   // nothing), then replay in bounded slices: phase 1 is 11 calls
   // over the frame-2 head from the Reset cursor, phase 2 is 1 call
   // (12 stepping calls in total, NOT the 13 calls a direct scratch
   // over the frame-3 head would take) -- and that attempt must
   // commit inside the frame's 3000 ms produced freshness. A tight
   // 50-iteration loop would exhaust itself spinning on not-due
   // calls before the throttle elapses, while a 1001 ms
   // RefreshService first would push the commit past produced+3000.
   // ROUND20 Item 2 FIX (I3 de-fragilization, no constant changed):
   // settle 50 ms ONLY while the service component is NOT waiting
   // (no replay in progress: still blocked on the refusal, or a
   // fresh attempt discarded). Once a Timer call reports waiting /
   // operating_replay_pending, replay is stepping and further
   // Timer calls step it even while throttled, so settling there
   // only burns freshness budget. The commit now lands near
   // produced+1150-1200 (throttle crossing plus 12 fast stepping
   // calls) instead of ~produced+1850, leaving ~1800 ms of slack
   // to produced+3000 instead of ~1150 ms. The loop bound (50),
   // the adoption target and the assert are unchanged.
   bool rb_adopted2=false; int rb_calls2=0;
   for(int ri=0;ri<50 && !rb_adopted2;ri++)
   {
      restarted.TradeChanged(); restarted.Timer(error); rb_calls2++;
      restarted.State(state);
      rb_adopted2=state.controller.service_sequence==3 && state.controller.service_digest==frame3_digest;
      if(!rb_adopted2)
      {
         AZHealth rb_health2; restarted.Health(rb_health2);
         string rb_status2="";
         for(int i=0;i<ArraySize(rb_health2.components);i++) if(rb_health2.components[i].name=="service") rb_status2=rb_health2.components[i].status;
         if(rb_status2!="waiting") { long settle=(long)GetTickCount64()+50; while(!IsStopped() && (long)GetTickCount64()<settle) { } }
      }
   }
   AZAssert(rb_adopted2 && rb_calls2<=50,"sectionB_timer_marker_restored_adopts");
   restarted.Shutdown();
   // The adopted checkpoint is durable in the journal before any feed
   // step runs on it: reload the journal after both controllers shut
   // down and compare the committed trailer with the LAST adopted
   // frame. ROUND20 Item 2: the target is frame3 (the marker frame,
   // sequence 3), not frame1 -- comparing against frame1 was only
   // correct while frame1 was the last adoption, and would now fail
   // because the trailer holds the frame3 checkpoint.
   CAZOwnership wowner; CAZJournal wjournal;
   bool wopen=wowner.Configure(AZCITimerRoot(),error) && wowner.Acquire(b,error) && wjournal.Configure(AZCITimerRoot(),b,GetPointer(wowner),error);
   AZState wstate; bool wload=false; if(wopen) wload=wjournal.Load(wstate,error);
   uchar wtrailer[]; bool wpresent=wjournal.TrailerPresent(); bool wget=false; if(wpresent) wget=wjournal.Trailer(wtrailer);
   AZOperatingClockCheckpoint wdecoded; bool wdpresent=false; bool wdec=false;
   if(wget) wdec=AZOperatingTrailerDecode(wtrailer,wdecoded,wdpresent,error);
   AZAssert(wopen && wload && wpresent && wget && wdec && wdpresent && AZClockCoverageEqual(wdecoded.coverage,mk_cov3) && wdecoded.proof_head.last_digest==mk_head3.last_digest,"checkpoint_commit_before_feed_watermark");
   // ROUND20 Item 2 (D1) cursor-level regression: a fresh cursor
   // over the 3-batch frame-1 head must reach READY in exactly 5
   // Advance calls (walk last, walk middle, walk first + fold first,
   // fold second, fold third). Before the fix, every unverified
   // Advance re-ran BeginScratch and reset the walk, so the replay
   // read only the last batch forever and never reached READY.
   CAZClockReplayCursor r20_cur; CAZFileProofStore r20_store;
   bool r20_store_ok=r20_store.Configure(home,error);
   int r20_status=AZ_CLOCK_REPLAY_PENDING; int r20_calls=0;
   while(r20_store_ok && r20_status==AZ_CLOCK_REPLAY_PENDING && r20_calls<20)
   {
      r20_status=r20_cur.Advance(head,r20_store,lineages,error); r20_calls++;
   }
   AZAssert(r20_store_ok && r20_status==AZ_CLOCK_REPLAY_READY && r20_calls==5,"round20_item2_advance_scratch_multibatch_reaches_ready_in_five_calls");
   wjournal.Close(); wowner.Release(error);
   // ---- ROUND16 P3: short-root decision cases (NOT RUN on Linux).
   // The Timer block above now runs under the short root; these
   // cases prove the decision properties on the Timer binding itself.
   // The positive case fits only while the machine's Common path is
   // at most 60 units (reporting machine: 58); beyond that the Timer
   // block itself must refuse, fail-closed, like any overlimit home.
   string pb3_short_home=""; bool pb3_short_dir=AZStorageDirectory(AZCITimerRoot(),b,pb3_short_home,error);
   string pb3_short_resolved=""; bool pb3_short_res=pb3_short_dir && AZOperatingResolvedProofHome(pb3_short_home,pb3_short_resolved,error);
   CAZFileProofStore pb3_store_short;
   AZAssert(pb3_short_dir && StringLen(AZCITimerRoot())==40 && StringSubstr(pb3_short_home,7,32)==AZ03_RUN_NONCE && StringLen(pb3_short_home)==105 && pb3_short_res && StringLen(pb3_short_resolved)+86<=258 && pb3_store_short.Configure(pb3_short_home,error),"timer_short_root_home_fits_bound");
   // The original 43-character-root home is exactly 3 units longer;
   // its store Configure accepts exactly when it fits the bound, so
   // on the reporting machine (259) this evaluates to a refusal.
   string pb3_long_home=""; bool pb3_long_dir=AZStorageDirectory(AZStateRoot(),b,pb3_long_home,error);
   string pb3_long_resolved=""; bool pb3_long_res=pb3_long_dir && AZOperatingResolvedProofHome(pb3_long_home,pb3_long_resolved,error);
   CAZFileProofStore pb3_store_long;
   bool pb3_long_conf=pb3_long_res && pb3_store_long.Configure(pb3_long_home,error);
   AZAssert(pb3_long_dir && StringLen(pb3_long_home)==108 && pb3_long_res && StringLen(pb3_long_resolved)==StringLen(pb3_short_resolved)+3 && pb3_long_conf==(StringLen(pb3_long_resolved)+86<=258),"timer_original_home_bound_consistent");
   // Explicit rejection, even in the tester namespace: a short-root
   // home padded to a 259-unit destination refuses.
   string pb3_over_seg="p"; string pb3_over_home=AZCITimerRoot()+pb3_over_seg+"/"; string pb3_over_resolved="";
   AZError pb3_e; bool pb3_over_res=AZOperatingResolvedProofHome(pb3_over_home,pb3_over_resolved,pb3_e);
   int pb3_guard=0;
   while(pb3_over_res && StringLen(pb3_over_resolved)<173 && pb3_guard++<10000) { pb3_over_seg+="x"; pb3_over_home=AZCITimerRoot()+pb3_over_seg+"/"; pb3_over_res=AZOperatingResolvedProofHome(pb3_over_home,pb3_over_resolved,pb3_e); }
   CAZFileProofStore pb3_store_over;
   AZAssert(pb3_over_res && StringLen(pb3_over_resolved)==173 && !pb3_store_over.Configure(pb3_over_home,error),"timer_short_root_overlimit_still_refused");
   // Malformed short roots refuse; the long root still works.
   string pb3_bad_home=""; bool pb3_bad1=AZStorageDirectory("AZ03-T/"+StringSubstr(AZ03_RUN_NONCE,0,31)+"/",b,pb3_bad_home,error);
   string pb3_bad_home2=""; bool pb3_bad2=AZStorageDirectory("AZ03-X/"+AZ03_RUN_NONCE+"/",b,pb3_bad_home2,error);
   string pb3_ok_home=""; bool pb3_ok_long=AZStorageDirectory(AZStateRoot(),b,pb3_ok_home,error);
   AZAssert(!pb3_bad1 && !pb3_bad2 && pb3_ok_long,"timer_short_root_malformed_refused_long_root_kept");
   // ============ Component adoption chain ============
   AZBinding cb; AZCIBinding(cb);
   AZClockMap cmap; AZCIMap(cmap);
   string cmap_digest=""; AZClockMapDigest(cmap,cmap_digest,error);
   AZClockLeasePolicy cpolicy; AZCIPolicy(cpolicy,cmap_digest);
   CAZClockRuntime crt; crt.Init(cb,1,error);
   AZClockChallenge cchallenge; crt.Challenge(cchallenge,error);
   string chome=AZCIHome("chain");
   AZClockCoverage ccov; AZClockProofHead chead; AZClockLease clease;
   bool cframe=AZCIFrame(chome,cpolicy,cmap,"svc-ci",cchallenge,ccov,chead,clease,error);
   AZServiceSnapshot csnap; csnap.binding=cb; csnap.id="ci-chain-1"; csnap.sequence=1;
   csnap.produced_server=clease.observed_server; csnap.expires_server=clease.observed_server+600;
   csnap.config_id="cfg"; csnap.config_version="1"; csnap.clock_status="ready";
   csnap.clock_source_id=AZ03_CLOCK_LEASE_SOURCE_ID; csnap.clock_source_version=AZ03_CLOCK_LEASE_SOURCE_VERSION;
   csnap.service_instance="svc-ci"; csnap.consumer_instance=cchallenge.consumer_instance; csnap.challenge_nonce=cchallenge.nonce;
   csnap.produced_uptime_msc=14500; csnap.pair_uptime_msc=12500;
   csnap.lease=clease; csnap.coverage=ccov; csnap.proof_head=chead;
   AZClockLineage clin[]; AZCILineages(clin,cpolicy,cmap);
   CAZFileProofStore cstore; cstore.Configure(chome,error);
   CAZClockReplayCursor ccursor; int cstatus=AZCIReplay(chead,cstore,clin,ccursor,error);
   AZClockCoverage cverified; bool cver_ok=false; if(cstatus==AZ_CLOCK_REPLAY_READY) cver_ok=ccursor.VerifiedCoverage(cverified,error);
   AZAssert(cframe && cstatus==AZ_CLOCK_REPLAY_READY && cver_ok && AZClockCoverageEqual(cverified,ccov),"clockint_chain_replay_verified");
   uchar tbody[]; int tn=StringToCharArray("trace-body",tbody,0,WHOLE_ARRAY,CP_UTF8)-1; if(tn<0) tn=0; ArrayResize(tbody,tn);
   string tbody_sha=""; AZBinaryDigest(tbody,tbody_sha);
   bool tbody_deleted=FileDelete(chome+"clock-proof/artifacts/"+tbody_sha,FILE_COMMON);
   CAZClockReplayCursor bcur; int bstatus=AZCIReplay(chead,cstore,clin,bcur,error);
   AZAssert(tbody_deleted && bstatus!=AZ_CLOCK_REPLAY_READY,"missing_interior_body_blocks_before_feed");
   AZClockProofHead forged=chead; forged.last_digest=AZCIHex64("f");
   CAZClockReplayCursor fcur; int fstatus=AZCIReplay(forged,cstore,clin,fcur,error);
   AZAssert(fstatus!=AZ_CLOCK_REPLAY_READY,"arbitrary_summary_head_refused");
   // ============ Skipped frames A/B/C ============
   string shome=AZCIHome("skipped");
   AZCIMakeDirs(shome);
   CAZFileProofStore sstore; CAZClockProofWriter swriter;
   bool ssetup=sstore.Configure(shome,error) && swriter.Configure(sstore,shome,cb,error);
   AZClockLineage slin[]; AZCILineages(slin,cpolicy,cmap);
   bool sbegin=false; if(ssetup) sbegin=swriter.Begin(slin,error);
   CAZCIFakeSource ssource; CAZCIFakeTransport scloud,sgoogle;
   ssource.AddQuote(1767671995900,9950); ssource.AddQuote(1767671996100,10150);
   ssource.AddQuote(1767671996900,10950); ssource.AddQuote(1767671998450,12500);
   ssource.AddQuote(1767671999000,13500); ssource.AddQuote(1767672000000,14500);
   ssource.AddQuote(1767672001000,15500); ssource.AddQuote(1767672002000,16500);
   scloud.AddReply(200,"Date: Tue, 06 Jan 2026 00:59:56 GMT\r\n","trace-body",10000,10100,false);
   sgoogle.AddReply(204,"Date: Tue, 06 Jan 2026 00:59:57 GMT\r\n","",11000,11100,false);
   CAZClockProducer sprod;
   bool sconf=sprod.Configure(cb,cpolicy,cmap,"svc-ci",cchallenge,swriter,GetPointer(ssource),GetPointer(scloud),GetPointer(sgoogle),error);
   int sstage=0; bool sstepped=false;
   bool sp1=sprod.PairStep(false,sstage,error); bool sp2=sprod.PairStep(false,sstage,error);
   bool sseed=sprod.PollFromSource(sstepped,error); bool sseed_stepped=sstepped;
   bool sA=sprod.PollFromSource(sstepped,error); bool stepA_stepped=sstepped;
   AZClockCoverage covA; AZClockProofHead headA; bool covA_ok=false;
   if(sA) covA_ok=sprod.Coverage(covA,error) && sprod.Head(headA);
   bool sB=sprod.PollFromSource(sstepped,error);
   AZClockCoverage covB; AZClockProofHead headB; bool covB_ok=false;
   if(sB) covB_ok=sprod.Coverage(covB,error) && sprod.Head(headB);
   bool sC=sprod.PollFromSource(sstepped,error);
   AZClockCoverage covC; AZClockProofHead headC; AZClockLease slease; bool covC_ok=false;
   if(sC) covC_ok=sprod.Coverage(covC,error) && sprod.Head(headC) && sprod.Lease(slease);
   AZAssert(ssetup && sbegin && sconf && sp1 && sp2 && sseed && !sseed_stepped && sA && stepA_stepped && sB && sC && covA_ok && covB_ok && covC_ok && ArraySize(covA.rows)==1 && ArraySize(covB.rows)==2 && ArraySize(covC.rows)==3,"skipped_frame_setup_chain");
   // B is never replayed on its own: only the C replay runs, and it
   // must verify the complete A/B/C evidence with exact C bytes.
   CAZClockReplayCursor scur; int sstatus=AZCIReplay(headC,sstore,slin,scur,error);
   AZClockCoverage sverified; bool sver_ok=false; if(sstatus==AZ_CLOCK_REPLAY_READY) sver_ok=scur.VerifiedCoverage(sverified,error);
   AZAssert(sstatus==AZ_CLOCK_REPLAY_READY && sver_ok && AZClockCoverageEqual(sverified,covC),"skipped_frame_chain_continuation");
   AZClockProofHead forgedC=headC; forgedC.last_digest=AZCIHex64("f");
   bool mark_forged=false; if(sstatus==AZ_CLOCK_REPLAY_READY) mark_forged=scur.MarkAccepted(forgedC,covC,error);
   AZAssert(!mark_forged,"skipped_frame_forged_summary_wrong_accepted_head_refused");
   AZClockProofHead badHead=headC; badHead.last_batch_name="v2-"+AZCIHex64("0")+".bin"; badHead.last_batch_sha256=AZCIHex64("0");
   CAZClockReplayCursor tcur; int tstatus=AZCIReplay(badHead,sstore,slin,tcur,error);
   AZAssert(tstatus!=AZ_CLOCK_REPLAY_READY,"skipped_frame_target_not_ready_refused");
   CAZClockReplayCursor acur; int astatus=AZCIReplay(headA,sstore,slin,acur,error);
   bool markA=false; if(astatus==AZ_CLOCK_REPLAY_READY) markA=acur.MarkAccepted(headA,covA,error);
   int adv=AZ_CLOCK_REPLAY_ERROR; if(markA) adv=acur.Advance(headC,sstore,slin,error);
   int aguard=0; while(adv==AZ_CLOCK_REPLAY_PENDING && aguard++<100000) adv=acur.Advance(headC,sstore,slin,error);
   AZClockProofHead tamperedA=headA; tamperedA.last_digest=AZCIHex64("e");
   bool proves_bad=false; if(adv==AZ_CLOCK_REPLAY_READY) proves_bad=acur.ProvesCoverageAdvance(tamperedA,covA,headC,error);
   AZAssert(astatus==AZ_CLOCK_REPLAY_READY && markA && adv==AZ_CLOCK_REPLAY_READY && !proves_bad,"skipped_frame_proves_tampered_accepted_refused");
   // ============ Coalesced frame (300 steps, multi-batch) ============
   string khome=AZCIHome("coalesced");
   AZCIMakeDirs(khome);
   CAZFileProofStore kstore; CAZClockProofWriter kwriter;
   bool ksetup=kstore.Configure(khome,error) && kwriter.Configure(kstore,khome,cb,error);
   AZClockLineage klin[]; AZCILineages(klin,cpolicy,cmap);
   bool kbegin=false; if(ksetup) kbegin=kwriter.Begin(klin,error);
   CAZCIFakeSource ksource; CAZCIFakeTransport kcloud,kgoogle;
   ksource.AddQuote(1767671995900,9950); ksource.AddQuote(1767671996100,10150);
   ksource.AddQuote(1767671996900,10950); ksource.AddQuote(1767671998450,12500);
   ksource.AddQuote(1767671999000,13500);
   for(int qi=0;qi<300;qi++) ksource.AddQuote(1767672000000+qi*1000,14500+qi*1000);
   kcloud.AddReply(200,"Date: Tue, 06 Jan 2026 00:59:56 GMT\r\n","trace-body",10000,10100,false);
   kgoogle.AddReply(204,"Date: Tue, 06 Jan 2026 00:59:57 GMT\r\n","",11000,11100,false);
   CAZClockProducer kprod;
   bool kconf=kprod.Configure(cb,cpolicy,cmap,"svc-ci",cchallenge,kwriter,GetPointer(ksource),GetPointer(kcloud),GetPointer(kgoogle),error);
   int kstage=0; bool kstepped=false;
   bool kp1=kprod.PairStep(false,kstage,error); bool kp2=kprod.PairStep(false,kstage,error);
   bool kseed=kprod.PollFromSource(kstepped,error);
   int ksteps=0; bool kpoll_ok=true; string kpoll_error="";
   for(int pi=0;pi<300;pi++) { bool ok=kprod.PollFromSource(kstepped,error); if(!ok || !kstepped) { kpoll_ok=false; if(StringLen(kpoll_error)==0) kpoll_error=error.code; } else ksteps++; }
   AZClockCoverage kcov; AZClockProofHead khead; AZClockLease klease;
   bool kcov_ok=kprod.Coverage(kcov,error) && kprod.Head(khead) && kprod.Lease(klease);
   CAZClockReplayCursor kcur; int kstatus=AZCIReplay(khead,kstore,klin,kcur,error);
   AZClockCoverage kverified; bool kver_ok=false; if(kstatus==AZ_CLOCK_REPLAY_READY) kver_ok=kcur.VerifiedCoverage(kverified,error);
   string kdigest=""; bool kdig_ok=AZOperatingCoverageDigest(kcov,kdigest,error);
   // The 256-step coalesce plus 44 single-step tail rows must
   // represent all 300 seconds exactly in producer and replay.
   bool kmapping=ArraySize(kcov.rows)==45 && ArraySize(kverified.rows)==45;
   if(kmapping) kmapping=kcov.rows[0].server_from==1767672000 && kcov.rows[0].server_until==1767672256;
   for(int ri=1;kmapping && ri<45;ri++)
      kmapping=kcov.rows[ri].server_from==kcov.rows[ri-1].server_until && kcov.rows[ri].server_until==kcov.rows[ri].server_from+1;
   if(kmapping) kmapping=kcov.rows[44].server_until==1767672300;
   for(int second=0;kmapping && second<300;second++)
   {
      long server_second=1767672000+second; int producer_matches=0,replay_matches=0;
      for(int ri=0;ri<ArraySize(kcov.rows);ri++)
         if(kcov.rows[ri].server_from<=server_second && server_second<kcov.rows[ri].server_until)
         { producer_matches++; if(kcov.rows[ri].offset_seconds!=10800 || kcov.rows[ri].utc_from+server_second-kcov.rows[ri].server_from!=server_second-10800) kmapping=false; }
      for(int ri=0;ri<ArraySize(kverified.rows);ri++)
         if(kverified.rows[ri].server_from<=server_second && server_second<kverified.rows[ri].server_until)
         { replay_matches++; if(kverified.rows[ri].offset_seconds!=10800 || kverified.rows[ri].utc_from+server_second-kverified.rows[ri].server_from!=server_second-10800) kmapping=false; }
      if(producer_matches!=1 || replay_matches!=1) kmapping=false;
   }
   bool kready=ksetup && kbegin && kconf && kp1 && kp2 && kseed && kpoll_ok && ksteps==300 && kcov_ok && kstatus==AZ_CLOCK_REPLAY_READY && kver_ok && AZClockCoverageEqual(kverified,kcov) && kdig_ok && kdigest==kcov.digest && kmapping;
   if(!kready) PrintFormat("AZ03 clockint coalesced setup=%s begin=%s configured=%s pair=%s seed=%s steps=%d poll_error=%s replay=%d replay_error=%s rows=%d mappings=%s",ksetup ? "true" : "false",kbegin ? "true" : "false",kconf ? "true" : "false",(kp1 && kp2) ? "true" : "false",kseed ? "true" : "false",ksteps,kpoll_error,kstatus,kcur.ErrorCode(),ArraySize(kcov.rows),kmapping ? "true" : "false");
   AZAssert(kready,"coalesced_frame_postcommit_readiness");
   // ---- ROUND16 Section B: bounded cursor slices on the coalesced
   // stream (NOT RUN on Linux). A fresh cursor must NOT verify the
   // 300-step multi-batch stream in one call: the first Advance is
   // PENDING (one batch walked), and repeated Advances -- one batch
   // each, counted here -- reach READY with the exact producer
   // coverage. A forged head driven the same way must end in ERROR
   // with a refusal code, never PENDING and never READY. No assert
   // lives inside either drive loop.
   CAZClockReplayCursor sb_cur;
   int sb_first=sb_cur.Advance(khead,kstore,klin,error);
   int sb_calls=1; int sb_status=sb_first; int sb_guard=0;
   while(sb_status==AZ_CLOCK_REPLAY_PENDING && sb_guard++<100000) { sb_status=sb_cur.Advance(khead,kstore,klin,error); sb_calls++; }
   AZClockCoverage sb_verified; bool sb_ver_ok=sb_status==AZ_CLOCK_REPLAY_READY && sb_cur.VerifiedCoverage(sb_verified,error);
   AZAssert(sb_first==AZ_CLOCK_REPLAY_PENDING && sb_calls>10 && sb_ver_ok && AZClockCoverageEqual(sb_verified,kcov),
      "sectionB_cursor_sliced_to_ready_exact");
   CAZClockReplayCursor sb_fcur;
   AZClockProofHead sb_forged=khead; sb_forged.last_digest=AZCIHex64("f");
   int sb_fstatus=sb_fcur.Advance(sb_forged,kstore,klin,error);
   int sb_fguard=0;
   while(sb_fstatus==AZ_CLOCK_REPLAY_PENDING && sb_fguard++<100000) sb_fstatus=sb_fcur.Advance(sb_forged,kstore,klin,error);
   AZAssert(sb_fstatus==AZ_CLOCK_REPLAY_ERROR && StringLen(sb_fcur.ErrorCode())>0,
      "sectionB_cursor_forged_head_error_not_pending");
   int kbatch_count=0; string kother_batch="";
   string kfound="";
   long kfh=FileFindFirst(khome+"clock-proof/v2-*.bin",kfound,FILE_COMMON);
   if(kfh>=0)
   {
      do { kbatch_count++; if(kfound!=khead.last_batch_name) kother_batch=kfound; } while(FileFindNext(kfh,kfound));
      FileFindClose(kfh);
   }
   bool kdeleted=false;
   if(StringLen(kother_batch)>0) kdeleted=FileDelete(khome+"clock-proof/"+kother_batch,FILE_COMMON);
   CAZClockReplayCursor mcur; int mstatus=AZCIReplay(khead,kstore,klin,mcur,error);
   AZAssert(kbatch_count>=2 && kdeleted && mstatus!=AZ_CLOCK_REPLAY_READY,"skipped_frame_missing_middle_refused");
   // ============ Post-commit readiness and fresh same coverage ============
   // The chain home lost its cloudflare artifact above; AZServiceClock
   // does not replay, so the adopted-checkpoint checks still run here.
   AZClockProcessMarker cmarker; cmarker.binding=cb; cmarker.service_instance="svc-ci"; cmarker.started_uptime_msc=9950;
   crt.SetUptimeForTest(14600);
   bool caccept=crt.Accept(csnap,cmarker,error);
   AZOperatingClockCheckpoint cadopt; cadopt.policy=cpolicy; cadopt.lease=clease; cadopt.coverage=ccov; cadopt.proof_head=chead;
   ArrayResize(cadopt.lineages,1); cadopt.lineages[0]=clin[0]; cadopt.lineage_root=AZCIHex64("r"); cadopt.last_server=1767672000; cadopt.last_utc=1767661200; cadopt.accepted_service_sequence=1;
   AZLocalConfiguration cconfig; cconfig.confirmed=true; cconfig.binding=cb; cconfig.id="cfg"; cconfig.version="1"; cconfig.clock=cmap;
   AZQuote cquote; cquote.server_epoch=1767672000; cquote.bid=999; cquote.ask=1000;
   bool cclock_ok=false; if(caccept) cclock_ok=AZServiceClock(csnap,cconfig,cadopt,crt,cquote,error);
   AZClockMap ceff; bool ceff_ok=AZOperatingView(cmap,cadopt.lineages,ceff,error);
   AZAssert(cframe && caccept && cclock_ok && ceff_ok,"postcommit_operating_readiness");
   AZServiceSnapshot csnap2=csnap; csnap2.sequence=2;
   crt.SetUptimeForTest(15600);
   bool caccept2=crt.Accept(csnap2,cmarker,error);
   bool cclock2=false; if(caccept2) cclock2=AZServiceClock(csnap2,cconfig,cadopt,crt,cquote,error);
   AZAssert(caccept2 && cclock2,"new_fresh_frame_same_coverage");
   // ============ ROUND16 Section A: same-head lease equality restored (I-2) ============
   // Valid same-head reuse is new_fresh_frame_same_coverage above (same
   // lease, sequence bump only). The ROUND14 AZServiceClock removal is
   // reversed in OperatingClock.mqh: a different lease id against the
   // same committed coverage/head is refused, even though the lease is
   // structurally valid and runtime-fresh (Now does not check the id).
   // A renewal passes only AFTER the checkpoint is updated to the new
   // lease, i.e. after Timer adoption. All cases below are NOT RUN on
   // Linux (no MT5/MetaEditor) and are WINDOWS-PENDING.
   AZServiceSnapshot csnap_renewed=csnap; csnap_renewed.sequence=3; csnap_renewed.produced_uptime_msc=15600; csnap_renewed.lease.id="az03-clock-lease-renewed-ci";
   AZError rerror; bool cclock_renewed_old=AZServiceClock(csnap_renewed,cconfig,cadopt,crt,cquote,rerror);
   AZAssert(!cclock_renewed_old && rerror.code=="operating_service_lease","sectionA_same_head_changed_lease_id_refused");
   AZServiceSnapshot csnap_head=csnap; csnap_head.proof_head.last_digest=AZCIHex64("f");
   bool cclock_head=AZServiceClock(csnap_head,cconfig,cadopt,crt,cquote,rerror);
   AZAssert(!cclock_head && rerror.code=="operating_service_head","sectionA_same_head_changed_proof_digest_refused");
   AZServiceSnapshot csnap_seq=csnap; csnap_seq.proof_head.last_sequence=chead.last_sequence+1;
   bool cclock_seq=AZServiceClock(csnap_seq,cconfig,cadopt,crt,cquote,rerror);
   AZAssert(!cclock_seq && rerror.code=="operating_service_head","sectionA_same_head_changed_proof_sequence_refused");
   AZOperatingClockCheckpoint cadopt_renewed=cadopt; cadopt_renewed.lease=csnap_renewed.lease;
   bool caccept_renewed=crt.Accept(csnap_renewed,cmarker,error);
   bool cclock_renewed=false; if(caccept_renewed) cclock_renewed=AZServiceClock(csnap_renewed,cconfig,cadopt_renewed,crt,cquote,error);
   AZAssert(caccept_renewed && cclock_renewed,"sectionA_renewal_after_checkpoint_update_passes");
   // ============ Check-gap preservation ============
   CAZClockRuntime grt; grt.Init(cb,1,error);
   AZClockChallenge gchallenge; grt.Challenge(gchallenge,error);
   string ghome=AZCIHome("gap");
   AZClockCoverage gcov; AZClockProofHead ghead; AZClockLease glease;
   bool gframe=AZCIFrame(ghome,cpolicy,cmap,"svc-ci",gchallenge,gcov,ghead,glease,error);
   AZServiceSnapshot gsnap; gsnap.binding=cb; gsnap.id="ci-gap-1"; gsnap.sequence=1;
   gsnap.produced_server=glease.observed_server; gsnap.expires_server=glease.observed_server+600;
   gsnap.config_id="cfg"; gsnap.config_version="1"; gsnap.clock_status="ready";
   gsnap.clock_source_id=AZ03_CLOCK_LEASE_SOURCE_ID; gsnap.clock_source_version=AZ03_CLOCK_LEASE_SOURCE_VERSION;
   gsnap.service_instance="svc-ci"; gsnap.consumer_instance=gchallenge.consumer_instance; gsnap.challenge_nonce=gchallenge.nonce;
   gsnap.produced_uptime_msc=14500; gsnap.pair_uptime_msc=12500;
   gsnap.lease=glease; gsnap.coverage=gcov; gsnap.proof_head=ghead;
   AZClockProcessMarker gmarker; gmarker.binding=cb; gmarker.service_instance="svc-ci"; gmarker.started_uptime_msc=9950;
   AZQuote gquote; gquote.server_epoch=1767672000; gquote.bid=999; gquote.ask=1000;
   grt.SetUptimeForTest(14600);
   bool gaccept=grt.Accept(gsnap,gmarker,error);
   long gutc=0; bool gnow1=false; if(gaccept) gnow1=grt.Now(glease,gquote,gutc,error);
   grt.SetUptimeForTest(17601);
   long gutc2=0; bool gnow_gap=grt.Now(glease,gquote,gutc2,error);
   AZServiceSnapshot gold=gsnap; gold.produced_uptime_msc=17601;
   bool gold_accept=grt.Accept(gold,gmarker,error);
   long gutc3=0; bool gnow_old=false; if(gold_accept) gnow_old=grt.Now(glease,gquote,gutc3,error);
   AZAssert(gframe && gaccept && gnow1 && !gnow_gap && gold_accept && !gnow_old,"new_frame_old_pair_cannot_clear_check_gap");
   AZServiceSnapshot gnew=gsnap; gnew.pair_uptime_msc=17601; gnew.produced_uptime_msc=17601; gnew.lease.pair_uptime_msc=17601;
   grt.SetUptimeForTest(17601);
   bool gnew_accept=grt.Accept(gnew,gmarker,error);
   grt.SetUptimeForTest(18601);
   long gutc4=0; bool gnow_new=false; if(gnew_accept) gnow_new=grt.Now(gnew.lease,gquote,gutc4,error);
   AZAssert(gnew_accept && gnow_new,"clockint_fresh_pair_recovers_gap");
   // ============ Marker race ============
   CAZClockRuntime mrt; mrt.Init(cb,1,error);
   AZClockChallenge mchallenge; mrt.Challenge(mchallenge,error);
   string mhome=AZCIHome("marker");
   AZClockCoverage mcov; AZClockProofHead mhead; AZClockLease mlease;
   bool mframe=AZCIFrame(mhome,cpolicy,cmap,"svc-ci",mchallenge,mcov,mhead,mlease,error);
   AZServiceSnapshot msnap; msnap.binding=cb; msnap.id="ci-marker-1"; msnap.sequence=1;
   msnap.produced_server=mlease.observed_server; msnap.expires_server=mlease.observed_server+600;
   msnap.config_id="cfg"; msnap.config_version="1"; msnap.clock_status="ready";
   msnap.clock_source_id=AZ03_CLOCK_LEASE_SOURCE_ID; msnap.clock_source_version=AZ03_CLOCK_LEASE_SOURCE_VERSION;
   msnap.service_instance="svc-ci"; msnap.consumer_instance=mchallenge.consumer_instance; msnap.challenge_nonce=mchallenge.nonce;
   msnap.produced_uptime_msc=14500; msnap.pair_uptime_msc=12500;
   msnap.lease=mlease; msnap.coverage=mcov; msnap.proof_head=mhead;
   AZClockProcessMarker mx; mx.binding=cb; mx.service_instance="svc-ci"; mx.started_uptime_msc=9950;
   AZQuote mquote; mquote.server_epoch=1767672000; mquote.bid=999; mquote.ask=1000;
   mrt.SetUptimeForTest(14600);
   bool maccept=mrt.Accept(msnap,mx,error);
   long mutc=0; bool mnow=false; if(maccept) mnow=mrt.Now(mlease,mquote,mutc,error);
   AZClockProcessMarker my; my.binding=cb; my.service_instance="svc-other"; my.started_uptime_msc=9950;
   bool marker_changed=mrt.ObserveMarker(my,error);
   long mutc2=0; bool mnow2=false; if(marker_changed) mnow2=mrt.Now(mlease,mquote,mutc2,error);
   string marker_refusal=error.code;
   bool marker_refused=mframe && maccept && mnow && marker_changed && !mnow2 && marker_refusal=="operating_runtime_marker" && !mrt.Anchored();
   if(!marker_refused) PrintFormat("AZ03 clockint marker frame=%s accept=%s initial_now=%s changed=%s final_now=%s error=%s anchored=%s",mframe ? "true" : "false",maccept ? "true" : "false",mnow ? "true" : "false",marker_changed ? "true" : "false",mnow2 ? "true" : "false",marker_refusal,mrt.Anchored() ? "true" : "false");
   AZAssert(marker_refused,"marker_race_refused");
   // ============ Candidate never operating-ready ============
   AZLocalConfiguration uconfig; uconfig.confirmed=false; uconfig.binding=cb; uconfig.id="cfg"; uconfig.version="1"; uconfig.clock=cmap;
   bool cand_clock=AZServiceClock(csnap,uconfig,cadopt,crt,cquote,error);
   CAZClockRuntime urt; urt.Init(cb,1,error);
   long uutc=0; bool cand_now=urt.Now(clease,cquote,uutc,error);
   AZAssert(!cand_clock && !cand_now,"candidate_never_operating_ready");
   // ============ Journal lifecycle ============
   CAZExecutionBroker jbroker; CAZMutableState jshared; AZSetup jsetup; AZReadiness jready;
   AZControllerFixture(jbroker,jshared,jsetup,jready,"9781");
   AZBinding jb=jshared.value.envelope.binding;
   CAZOwnership jowner; CAZJournal jjournal;
   bool jopen=jowner.Configure(AZStateRoot(),error) && jowner.Acquire(jb,error) && jjournal.Configure(AZStateRoot(),jb,GetPointer(jowner),error);
   AZState jstate=jshared.value; jstate.journal.owner_generation=jowner.Generation();
   bool jcreate=false; if(jopen) jcreate=jjournal.Create(jstate,error);
   AZOperatingClockCheckpoint jcp; AZCICheckpoint(jcp,cpolicy,cmap);
   uchar jt1[],jt2[]; bool jenc1=AZOperatingTrailerEncode(jcp,jt1,error); bool jenc2=AZOperatingTrailerEncode(jcp,jt2,error);
   string jd1="",jd2=""; bool jdig1=false,jdig2=false;
   if(jenc1) jdig1=AZBinaryDigest(jt1,jd1); if(jenc2) jdig2=AZBinaryDigest(jt2,jd2);
   AZAssert(jopen && jcreate && !jjournal.TrailerPresent() && jenc1 && jenc2 && jdig1 && jdig2 && jd1==jd2,"fresh_journal_flags_deterministic");
   CAZExecutionBroker jbroker2; CAZMutableState jshared2; AZSetup jsetup2; AZReadiness jready2;
   AZControllerFixture(jbroker2,jshared2,jsetup2,jready2,"9782");
   AZBinding jb2=jshared2.value.envelope.binding;
   CAZOwnership jowner2; CAZJournal jjournal2;
   bool jopen2=jowner2.Configure(AZStateRoot(),error) && jowner2.Acquire(jb2,error) && jjournal2.Configure(AZStateRoot(),jb2,GetPointer(jowner2),error);
   AZState jstate2=jshared2.value; jstate2.journal.owner_generation=jowner2.Generation();
   bool jcreate2=false; if(jopen2) jcreate2=jjournal2.Create(jstate2,error);
   AZOperatingClockCheckpoint jcp2; AZCICheckpoint(jcp2,cpolicy,cmap);
   uchar jt[]; bool jenc=AZOperatingTrailerEncode(jcp2,jt,error);
   bool jstage=false; if(jenc) jstage=jjournal2.SetOperatingTrailer(jt,error);
   AZState js2=jstate2; js2.journal.sequence=jjournal2.Sequence(); js2.journal.owner_generation=jowner2.Generation();
   bool jcommit1=false; if(jstage) jcommit1=jjournal2.Commit(js2,error);
   jjournal2.Close();
   CAZJournal jjournal2b; jjournal2b.Configure(AZStateRoot(),jb2,GetPointer(jowner2),error);
   AZState jrstate2; bool jrload2=jjournal2b.Load(jrstate2,error);
   uchar jread1[]; bool jpresent1=jjournal2b.TrailerPresent(); bool jget1=false; if(jpresent1) jget1=jjournal2b.Trailer(jread1);
   string jrd1=""; bool jrdd1=false; if(jget1) jrdd1=AZBinaryDigest(jread1,jrd1);
   string jtd=""; bool jtdd=AZBinaryDigest(jt,jtd);
   AZAssert(jopen2 && jcreate2 && jcommit1 && jrload2 && jpresent1 && jget1 && jrdd1 && jrd1==jtd,"confirm_then_ordinary_commits_keep_trailer");
   AZState js3=jrstate2; js3.journal.sequence=jjournal2b.Sequence(); js3.journal.owner_generation=jowner2.Generation();
   bool jcommit2=jjournal2b.Commit(js3,error);
   jjournal2b.Close();
   CAZJournal jjournal2c; jjournal2c.Configure(AZStateRoot(),jb2,GetPointer(jowner2),error);
   AZState jrstate2c; bool jrload2c=jjournal2c.Load(jrstate2c,error);
   uchar jread2[]; bool jpresent2=jjournal2c.TrailerPresent(); bool jget2=false; if(jpresent2) jget2=jjournal2c.Trailer(jread2);
   string jrd2=""; bool jrdd2=false; if(jget2) jrdd2=AZBinaryDigest(jread2,jrd2);
   AZAssert(jcommit2 && jrload2c && jpresent2 && jget2 && jrdd2 && jrd2==jtd,"clockint_ordinary_commit_preserves_trailer");
   jjournal2c.Close();
   CAZExecutionBroker jbroker3; CAZMutableState jshared3; AZSetup jsetup3; AZReadiness jready3;
   AZControllerFixture(jbroker3,jshared3,jsetup3,jready3,"9783");
   AZBinding jb3=jshared3.value.envelope.binding;
   CAZOwnership jowner3; CAZJournal jjournal3;
   bool jopen3=jowner3.Configure(AZStateRoot(),error) && jowner3.Acquire(jb3,error) && jjournal3.Configure(AZStateRoot(),jb3,GetPointer(jowner3),error);
   AZState jstate3=jshared3.value; jstate3.journal.owner_generation=jowner3.Generation();
   bool jcreate3=false; if(jopen3) jcreate3=jjournal3.Create(jstate3,error);
   AZOperatingClockCheckpoint jcp3; AZCICheckpoint(jcp3,cpolicy,cmap);
   jcp3.coverage=ccov; jcp3.proof_head=chead; jcp3.lease=clease; jcp3.accepted_service_sequence=1;
   uchar jt3[]; bool jenc3=AZOperatingTrailerEncode(jcp3,jt3,error);
   bool jstage3=false; if(jenc3) jstage3=jjournal3.SetOperatingTrailer(jt3,error);
   AZState js3b=jstate3; js3b.journal.sequence=jjournal3.Sequence(); js3b.journal.owner_generation=jowner3.Generation();
   bool jcommit3=false; if(jstage3) jcommit3=jjournal3.Commit(js3b,error);
   AZState js3c=js3b; js3c.journal.sequence=jjournal3.Sequence(); js3c.journal.owner_generation=jowner3.Generation();
   bool jcommit3b=false; if(jcommit3) jcommit3b=jjournal3.Commit(js3c,error);
   jjournal3.Close();
   CAZJournal jjournal3b; jjournal3b.Configure(AZStateRoot(),jb3,GetPointer(jowner3),error);
   AZState jrstate3; bool jrload3=jjournal3b.Load(jrstate3,error);
   uchar jread3[]; bool jpresent3=jjournal3b.TrailerPresent(); bool jget3=false; if(jpresent3) jget3=jjournal3b.Trailer(jread3);
   AZOperatingClockCheckpoint jdec3; bool dpresent3=false; bool jdecoded3=false;
   if(jget3) jdecoded3=AZOperatingTrailerDecode(jread3,jdec3,dpresent3,error);
   AZAssert(jopen3 && jcreate3 && jcommit3 && jcommit3b && jrload3 && jpresent3 && jget3 && jdecoded3 && dpresent3 && jdec3.policy.generation==1 && ArraySize(jdec3.coverage.rows)==1 && jdec3.proof_head.last_digest==chead.last_digest,"coverage_then_ordinary_commit_restart_keeps_checkpoint");
   jjournal3b.Close();
   CAZExecutionBroker jbroker4; CAZMutableState jshared4; AZSetup jsetup4; AZReadiness jready4;
   AZControllerFixture(jbroker4,jshared4,jsetup4,jready4,"9784");
   AZBinding jb4=jshared4.value.envelope.binding;
   CAZOwnership jowner4; CAZJournal jjournal4;
   bool jopen4=jowner4.Configure(AZStateRoot(),error) && jowner4.Acquire(jb4,error) && jjournal4.Configure(AZStateRoot(),jb4,GetPointer(jowner4),error);
   AZState jstate4=jshared4.value; jstate4.journal.owner_generation=jowner4.Generation();
   bool jcreate4=false; if(jopen4) jcreate4=jjournal4.Create(jstate4,error);
   AZOperatingClockCheckpoint jcp4; AZCICheckpoint(jcp4,cpolicy,cmap);
   uchar jt4[]; AZOperatingTrailerEncode(jcp4,jt4,error);
   bool jstage4=jjournal4.SetOperatingTrailer(jt4,error);
   AZState js4=jstate4; js4.journal.sequence=jjournal4.Sequence(); js4.journal.owner_generation=jowner4.Generation();
   bool jcommit4=false; if(jstage4) jcommit4=jjournal4.Commit(js4,error);
   AZOperatingClockCheckpoint jcp4b; AZCICheckpoint(jcp4b,cpolicy,cmap); jcp4b.accepted_service_sequence=99;
   uchar jt4b[]; AZOperatingTrailerEncode(jcp4b,jt4b,error);
   bool jstage4b=jjournal4.SetOperatingTrailer(jt4b,error);
   AZState js4bad=js4; js4bad.journal.sequence=jjournal4.Sequence()+99; js4bad.journal.owner_generation=jowner4.Generation();
   bool jbad=false; if(jstage4b) jbad=jjournal4.Commit(js4bad,error);
   AZState js4c=js4; js4c.journal.sequence=jjournal4.Sequence(); js4c.journal.owner_generation=jowner4.Generation();
   bool jcommit4c=false; if(!jbad) jcommit4c=jjournal4.Commit(js4c,error);
   jjournal4.Close();
   CAZJournal jjournal4b; jjournal4b.Configure(AZStateRoot(),jb4,GetPointer(jowner4),error);
   AZState jrstate4; bool jrload4=jjournal4b.Load(jrstate4,error);
   uchar jread4[]; bool jpresent4=jjournal4b.TrailerPresent(); bool jget4=false; if(jpresent4) jget4=jjournal4b.Trailer(jread4);
   string jrd4=""; bool jrdd4=false; if(jget4) jrdd4=AZBinaryDigest(jread4,jrd4);
   string jtd4=""; bool jtdd4=AZBinaryDigest(jt4,jtd4);
   AZAssert(jopen4 && jcreate4 && jcommit4 && !jbad && jcommit4c && jrload4 && jpresent4 && jget4 && jrdd4 && jrd4==jtd4,"failed_staged_commit_keeps_old_authority");
   jjournal4b.Close();
   CAZExecutionBroker jbroker5; CAZMutableState jshared5; AZSetup jsetup5; AZReadiness jready5;
   AZControllerFixture(jbroker5,jshared5,jsetup5,jready5,"9785");
   AZBinding jb5=jshared5.value.envelope.binding;
   CAZOwnership jowner5; CAZJournal jjournal5;
   bool jopen5=jowner5.Configure(AZStateRoot(),error) && jowner5.Acquire(jb5,error) && jjournal5.Configure(AZStateRoot(),jb5,GetPointer(jowner5),error);
   AZState jstate5=jshared5.value; jstate5.journal.owner_generation=jowner5.Generation();
   bool jcreate5=false; if(jopen5) jcreate5=jjournal5.Create(jstate5,error);
   AZOperatingClockCheckpoint jcp5; AZCICheckpoint(jcp5,cpolicy,cmap);
   uchar jt5[]; AZOperatingTrailerEncode(jcp5,jt5,error);
   bool jstage5=jjournal5.SetOperatingTrailer(jt5,error);
   AZState js5=jstate5; js5.journal.sequence=jjournal5.Sequence(); js5.journal.owner_generation=jowner5.Generation();
   bool jcommit5=false; if(jstage5) jcommit5=jjournal5.Commit(js5,error);
   AZOperatingClockCheckpoint jcp5b; AZCICheckpoint(jcp5b,cpolicy,cmap); jcp5b.accepted_service_sequence=99;
   uchar jt5b[]; AZOperatingTrailerEncode(jcp5b,jt5b,error);
   bool jstage5b=jjournal5.SetOperatingTrailer(jt5b,error);
   jjournal5.Close();
   CAZJournal jjournal5b; jjournal5b.Configure(AZStateRoot(),jb5,GetPointer(jowner5),error);
   AZState jrstate5; bool jrload5=jjournal5b.Load(jrstate5,error);
   uchar jread5[]; bool jpresent5=jjournal5b.TrailerPresent(); bool jget5=false; if(jpresent5) jget5=jjournal5b.Trailer(jread5);
   string jrd5=""; bool jrdd5=false; if(jget5) jrdd5=AZBinaryDigest(jread5,jrd5);
   string jtd5=""; bool jtdd5=AZBinaryDigest(jt5,jtd5);
   AZAssert(jopen5 && jcreate5 && jcommit5 && jstage5b && jrload5 && jpresent5 && jget5 && jrdd5 && jrd5==jtd5,"abandoned_stage_not_applied_later");
   jjournal5b.Close();
   CAZExecutionBroker jbroker6; CAZMutableState jshared6; AZSetup jsetup6; AZReadiness jready6;
   AZControllerFixture(jbroker6,jshared6,jsetup6,jready6,"9786");
   AZBinding jb6=jshared6.value.envelope.binding;
   CAZOwnership jowner6; CAZJournal jjournal6;
   bool jopen6=jowner6.Configure(AZStateRoot(),error) && jowner6.Acquire(jb6,error) && jjournal6.Configure(AZStateRoot(),jb6,GetPointer(jowner6),error);
   AZState jstate6=jshared6.value; jstate6.journal.owner_generation=jowner6.Generation();
   bool jcreate6=false; if(jopen6) jcreate6=jjournal6.Create(jstate6,error);
   AZState js6=jstate6; js6.journal.sequence=jjournal6.Sequence(); js6.journal.owner_generation=jowner6.Generation();
   bool jcommit6=false; if(jcreate6) jcommit6=jjournal6.Commit(js6,error);
   jjournal6.Close();
   CAZJournal jjournal6b; jjournal6b.Configure(AZStateRoot(),jb6,GetPointer(jowner6),error);
   AZState jrstate6; bool jrload6=jjournal6b.Load(jrstate6,error);
   AZAssert(jopen6 && jcreate6 && jcommit6 && jrload6 && !jjournal6b.TrailerPresent() && jrstate6.id==jstate6.id,"legacy_no_trailer_exact_bytes");
   jjournal6b.Close();
   // ============ Bar boundaries ============
   AZClockLineage blin[]; ArrayResize(blin,1);
   AZError be; string blid=""; AZClockLineageId(cpolicy,blid,be);
   blin[0].id=blid; blin[0].historical_digest=cmap_digest; blin[0].historical=cmap; blin[0].policy=cpolicy;
   blin[0].coverage.binding=cb; blin[0].coverage.historical_digest=cmap_digest; blin[0].coverage.policy_generation=1; blin[0].coverage.sequence=1;
   ArrayResize(blin[0].coverage.rows,1);
   blin[0].coverage.rows[0].server_from=1767680000; blin[0].coverage.rows[0].server_until=1767683601;
   blin[0].coverage.rows[0].utc_from=1767680000-10800; blin[0].coverage.rows[0].utc_until=1767683601-10800;
   blin[0].coverage.rows[0].offset_seconds=10800; blin[0].coverage.rows[0].provenance="operating"; blin[0].coverage.rows[0].version="v1";
   ArrayResize(blin[0].coverage.row_proof_records,1); blin[0].coverage.row_proof_records[0]=9;
   ArrayResize(blin[0].coverage.proof_chain_digests,1); blin[0].coverage.proof_chain_digests[0]=AZCIHex64("a");
   string blcd=""; AZOperatingCoverageDigest(blin[0].coverage,blcd,error); blin[0].coverage.digest=blcd;
   blin[0].proof_head.binding=cb; blin[0].transition_digest="";
   AZClockMap beff; bool bview=AZOperatingView(cmap,blin,beff,error);
   bool m5bar=AZOperatingBarReady(beff,"M5",1767680000,1767680300,1767680300,error);
   AZAssert(bview && m5bar,"clockint_bar_m5_completed");
   bool h1bar=AZOperatingBarReady(beff,"H1",1767680000,1767683600,1767683600,error);
   if(!h1bar) PrintFormat("AZ03 clockint H1 successor error=%s detail=%s",error.code,error.message);
   AZAssert(h1bar,"clockint_bar_h1_completed_successor");
   AZClockLineage glin[]; ArrayResize(glin,1);
   glin[0].id=blid; glin[0].historical_digest=cmap_digest; glin[0].historical=cmap; glin[0].policy=cpolicy;
   glin[0].coverage.binding=cb; glin[0].coverage.historical_digest=cmap_digest; glin[0].coverage.policy_generation=1; glin[0].coverage.sequence=2;
   ArrayResize(glin[0].coverage.rows,2);
   glin[0].coverage.rows[0].server_from=1767680000; glin[0].coverage.rows[0].server_until=1767681000;
   glin[0].coverage.rows[0].utc_from=1767680000-10800; glin[0].coverage.rows[0].utc_until=1767681000-10800;
   glin[0].coverage.rows[0].offset_seconds=10800; glin[0].coverage.rows[0].provenance="operating"; glin[0].coverage.rows[0].version="v1";
   glin[0].coverage.rows[1].server_from=1767682000; glin[0].coverage.rows[1].server_until=1767683601;
   glin[0].coverage.rows[1].utc_from=1767682000-10800; glin[0].coverage.rows[1].utc_until=1767683601-10800;
   glin[0].coverage.rows[1].offset_seconds=10800; glin[0].coverage.rows[1].provenance="operating"; glin[0].coverage.rows[1].version="v1";
   ArrayResize(glin[0].coverage.row_proof_records,2); glin[0].coverage.row_proof_records[0]=9; glin[0].coverage.row_proof_records[1]=10;
   ArrayResize(glin[0].coverage.proof_chain_digests,2); glin[0].coverage.proof_chain_digests[0]=AZCIHex64("a"); glin[0].coverage.proof_chain_digests[1]=AZCIHex64("b");
   string glcd=""; AZOperatingCoverageDigest(glin[0].coverage,glcd,error); glin[0].coverage.digest=glcd;
   glin[0].proof_head.binding=cb; glin[0].transition_digest="";
   AZClockMap geff; bool gview=AZOperatingView(cmap,glin,geff,error);
   bool gapbar=AZOperatingBarReady(geff,"H1",1767680000,1767683600,1767683600,error);
   bool internal_gap_refused=gview && !gapbar && error.code=="operating_bar_gap";
   if(!internal_gap_refused) PrintFormat("AZ03 clockint internal H1 gap error=%s detail=%s",error.code,error.message);
   AZAssert(internal_gap_refused,"clockint_bar_internal_gap_refused");
   bool devbar=AZOperatingBarReady(beff,"H1",1767680000,0,0,error,true);
   AZAssert(devbar,"clockint_bar_developing_h1_exemption");
   bool latebar=AZOperatingBarReady(beff,"H1",1767680000,1767683600,1767690000,error);
   AZAssert(!latebar,"clockint_bar_no_late_signal");
   // ROUND20 Item 7: ROUND19 timed out after the bar section (journal
   // 72 incl. the harness version assert = file assert 71, the
   // developing-H1 assert; the next file assert is the latebar
   // assert, clockint_bar_no_late_signal, and the orphan asserts
   // follow after the bar-done print below). CORRECTED by ROUND20
   // Item 8 (review M-3): the previous wording wrongly said the
   // next file assert after developing-H1 was the orphan assert.
   // This print marks the bar-section boundary; the orphan prints
   // below mark what runs next, so a re-run shows whether the stall
   // is in the orphan frame, its replay, or a later section.
   Print("AZ03 item7 stage=clockint_bar_done elapsed_ms=",(long)GetTickCount64()-item7_t0);
   // ============ Orphan crash case ============
   Print("AZ03 item7 stage=clockint_orphan_start elapsed_ms=",(long)GetTickCount64()-item7_t0);
   CAZExecutionBroker obroker; CAZMutableState oshared; AZSetup osetup; AZReadiness oready;
   AZControllerFixture(obroker,oshared,osetup,oready,"9787");
   AZBinding ob=oshared.value.envelope.binding;
   CAZOwnership oowner; CAZJournal ojournal;
   bool oopen=oowner.Configure(AZStateRoot(),error) && oowner.Acquire(ob,error) && ojournal.Configure(AZStateRoot(),ob,GetPointer(oowner),error);
   AZState ostate=oshared.value; ostate.journal.owner_generation=oowner.Generation();
   bool ocreate=false; if(oopen) ocreate=ojournal.Create(ostate,error);
   AZOperatingClockCheckpoint ocp; AZCICheckpoint(ocp,cpolicy,cmap);
   uchar ot[]; AZOperatingTrailerEncode(ocp,ot,error);
   bool ostage=ojournal.SetOperatingTrailer(ot,error);
   AZState os2=ostate; os2.journal.sequence=ojournal.Sequence(); os2.journal.owner_generation=oowner.Generation();
   bool ocommit=false; if(ostage) ocommit=ojournal.Commit(os2,error);
   string ohome=AZCIHome("orphan");
   AZClockCoverage ocov; AZClockProofHead ohead; AZClockLease olease;
   AZClockChallenge och; AZCIChallenge(och);
   bool oframe=AZCIFrame(ohome,cpolicy,cmap,"svc-ci",och,ocov,ohead,olease,error);
   ojournal.Close();
   CAZJournal ojournal2; ojournal2.Configure(AZStateRoot(),ob,GetPointer(oowner),error);
   AZState orstate; bool orload=ojournal2.Load(orstate,error);
   uchar ort[]; bool orpresent=ojournal2.TrailerPresent(); bool orget=false; if(orpresent) orget=ojournal2.Trailer(ort);
   string ord="",otd=""; bool ordd=false,otdd=false;
   if(orget) ordd=AZBinaryDigest(ort,ord); otdd=AZBinaryDigest(ot,otd);
   AZAssert(ocreate && ocommit && oframe && orload && orpresent && orget && ordd && otdd && ord==otd,"orphan_restart_keeps_old_checkpoint");
   CAZFileProofStore ostore; ostore.Configure(ohome,error);
   AZClockLineage olin[]; AZCILineages(olin,cpolicy,cmap);
   CAZClockReplayCursor ocur; int ostatus=AZCIReplay(ohead,ostore,olin,ocur,error);
   // Status codes: READY=1, PENDING=0, ERROR=-1. The replay here is the
   // single-shot ResetAndVerify path (walk + fold of the orphan stream),
   // not a Timer Advance loop.
   Print("AZ03 item7 stage=clockint_orphan_replay status=",ostatus," head_seq=",ohead.last_sequence," retained_records=",ohead.retained_record_count," elapsed_ms=",(long)GetTickCount64()-item7_t0);
   AZClockCoverage overified; bool over_ok=false; if(ostatus==AZ_CLOCK_REPLAY_READY) over_ok=ocur.VerifiedCoverage(overified,error);
   AZOperatingClockCheckpoint oadopted=ocp; oadopted.coverage=overified; oadopted.proof_head=ohead; oadopted.lease=olease; oadopted.accepted_service_sequence=1;
   uchar oat[]; bool oaenc=AZOperatingTrailerEncode(oadopted,oat,error);
   bool oastage=false; if(oaenc) oastage=ojournal2.SetOperatingTrailer(oat,error);
   AZState os3=orstate; os3.journal.sequence=ojournal2.Sequence(); os3.journal.owner_generation=oowner.Generation();
   bool oacommit=false; if(oastage) oacommit=ojournal2.Commit(os3,error);
   ojournal2.Close();
   CAZJournal ojournal3; ojournal3.Configure(AZStateRoot(),ob,GetPointer(oowner),error);
   AZState orstate3; bool orload3=ojournal3.Load(orstate3,error);
   uchar ort3[]; bool orpresent3=ojournal3.TrailerPresent(); bool orget3=false; if(orpresent3) orget3=ojournal3.Trailer(ort3);
   AZOperatingClockCheckpoint odecoded; bool odpresent=false; bool odec=false;
   if(orget3) odec=AZOperatingTrailerDecode(ort3,odecoded,odpresent,error);
   AZAssert(ostatus==AZ_CLOCK_REPLAY_READY && over_ok && AZClockCoverageEqual(overified,ocov) && oacommit && orload3 && odec && odpresent && odecoded.policy.generation==1 && ArraySize(odecoded.coverage.rows)==1 && odecoded.proof_head.last_digest==ohead.last_digest,"orphan_old_policy_append_adopts_without_activation");
   ojournal3.Close();
   // ============ ROUND16 Section C: candidate ceremony (native) ============
   // A REAL pair-only producer stream (not hand-built dicts): the
   // producer runs PairStep twice under an UNCONFIRMED policy (the
   // staged candidate policy; producer Configure does not require
   // confirmed), so its coverage is genuinely zero rows and its head
   // is genuinely published. The candidate result frame is that
   // producer frame marked candidate with evidence-local sequence 1
   // — the candidate-publication marking, not hand-built proof.
   // Candidate-lineage note: the plan's candidate-<request_digest>
   // lineage id needs a producer candidate mode that does not exist
   // yet (service-side OPEN). Validation binds records to the
   // lineage id of the unconfirmed staged policy, which no confirmed
   // active policy can alias. All asserts below are NOT RUN on Linux
   // (no MT5/MetaEditor) and are WINDOWS-PENDING.
   Print("AZ03 item7 stage=clockint_candidate_start elapsed_ms=",(long)GetTickCount64()-item7_t0);
   CAZClockRuntime scrt; scrt.Init(cb,1,error);
   AZClockChallenge scchallenge; scrt.Challenge(scchallenge,error);
   AZClockLeasePolicy scpolicy=cpolicy; scpolicy.confirmed=false;
   string schome=AZCIHome("candidate"); AZCIMakeDirs(schome);
   CAZFileProofStore scstore; CAZClockProofWriter scwriter;
   bool scsetup=scstore.Configure(schome,error) && scwriter.Configure(scstore,schome,cb,error);
   AZClockLineage scpre[]; AZCILineages(scpre,scpolicy,cmap);
   if(scsetup) scsetup=scwriter.Begin(scpre,error);
   CAZCIFakeSource scsource; CAZCIFakeTransport sccloud,scgoogle;
   scsource.AddQuote(1767671995900,9950); scsource.AddQuote(1767671996100,10150);
   scsource.AddQuote(1767671996900,10950); scsource.AddQuote(1767671998450,12500);
   scsource.AddQuote(1767671999000,13500); scsource.AddQuote(1767672000000,14500);
   sccloud.AddReply(200,"Date: Tue, 06 Jan 2026 00:59:56 GMT\r\n","trace-body",10000,10100,false);
   scgoogle.AddReply(204,"Date: Tue, 06 Jan 2026 00:59:57 GMT\r\n","",11000,11100,false);
   CAZClockProducer scproducer;
   bool scconf=scsetup && scproducer.Configure(cb,scpolicy,cmap,"svc-ci",scchallenge,scwriter,GetPointer(scsource),GetPointer(sccloud),GetPointer(scgoogle),error);
   int scstage=0; bool scpair=scconf && scproducer.PairStep(false,scstage,error) && scproducer.PairStep(false,scstage,error);
   AZClockCoverage sccov; AZClockProofHead schead; AZClockLease sclease;
   bool scvals=scpair && scproducer.Coverage(sccov,error) && scproducer.Head(schead) && scproducer.Lease(sclease);
   AZServiceSnapshot scframe; scframe.binding=cb; scframe.id="ci-candidate-1"; scframe.sequence=1;
   scframe.produced_server=sclease.observed_server; scframe.expires_server=sclease.observed_server+600;
   scframe.config_id="cfg"; scframe.config_version="1"; scframe.clock_status="candidate";
   scframe.clock_source_id=AZ03_CLOCK_LEASE_SOURCE_ID; scframe.clock_source_version=AZ03_CLOCK_LEASE_SOURCE_VERSION;
   scframe.service_instance="svc-ci"; scframe.consumer_instance=scchallenge.consumer_instance; scframe.challenge_nonce=scchallenge.nonce;
   scframe.produced_uptime_msc=sclease.pair_uptime_msc; scframe.pair_uptime_msc=sclease.pair_uptime_msc;
   scframe.lease=sclease; scframe.coverage=sccov; scframe.proof_head=schead; scframe.clock=cmap;
   AZClockCandidateRequest screq; screq.binding=cb; screq.request_id="req-ci"; screq.action="clock_lease_policy"; screq.challenge=scchallenge;
   screq.staged_journal_sequence=0; screq.staged_owner_generation=1; screq.expires_uptime_msc=sclease.pair_uptime_msc+60000; screq.staged_state_digest=AZCIHex64("d");
   screq.historical=cmap; screq.policy=scpolicy;
   string scdigest=""; bool scpub=scvals && AZPublishCandidateRequest(schome,screq,scdigest,error);
   AZClockCandidateRequest scread; string screaddigest="";
   bool scread_ok=scpub && AZReadCandidateRequestFile(schome,scread,screaddigest,error);
   AZAssert(scpub && scread_ok && scread.request_id=="req-ci" && screaddigest==scdigest,"sectionC_candidate_publish_read_digest");
   int scth=FileOpen(schome+"clock-proof/artifacts/"+scdigest,FILE_COMMON|FILE_WRITE|FILE_BIN);
   bool sctorn_write=false;
   if(scth!=INVALID_HANDLE) { uchar torn_byte[]; ArrayResize(torn_byte,1); torn_byte[0]=0; sctorn_write=FileWriteArray(scth,torn_byte,0,1)==1; FileClose(scth); }
   AZClockCandidateRequest sctorn; string sctdig="";
   bool sctorn_ok=AZReadCandidateRequestFile(schome,sctorn,sctdig,error);
   AZAssert(scpub && sctorn_write && !sctorn_ok,"sectionC_candidate_artifact_torn_refused");
   bool screpub=AZPublishCandidateRequest(schome,screq,scdigest,error);
   AZClockCandidateResult scresult; scresult.binding=cb; scresult.request_id="req-ci"; scresult.request_digest=scdigest; scresult.frame=scframe;
   uchar scresult_payload[]; bool scresult_enc=AZProvisioningEncodeCandidateResult(scresult,scresult_payload,error);
   bool scresult_pub=scresult_enc && AZPublishCommittedFile(schome+"clock-candidate-result.bin",AZ03_CLOCK_CANDIDATE_RESULT_WRAPPER,scresult_payload,error);
   AZClockCandidateResult scresult_read; bool scresult_ok=scresult_pub && AZReadCandidateResultFile(schome,scresult_read,error);
   string sc_lineage_id=""; AZClockLineageId(scpolicy,sc_lineage_id,error);
   AZClockLineage scval[]; ArrayResize(scval,1);
   scval[0].id=sc_lineage_id; scval[0].historical_digest=scpolicy.historical_digest; scval[0].historical=cmap; scval[0].policy=scpolicy;
   scval[0].coverage.binding=cb; scval[0].proof_head=schead; scval[0].transition_digest="";
   AZClockProcessMarker scmarker; scmarker.binding=cb; scmarker.service_instance="svc-ci"; scmarker.started_uptime_msc=9950;
   AZQuote scquote; scquote.envelope.binding=cb; scquote.server_epoch=sclease.observed_server; scquote.bid=999; scquote.ask=1000;
   scrt.SetUptimeForTest(sclease.pair_uptime_msc+1000);
   CAZClockReplayCursor sccursor; long scutc=0;
   bool scvalid=screpub && scresult_ok && AZValidateClockCandidate(schome,scstore,sccursor,scval,scmarker,scrt,scquote,screq,scresult,scutc,error);
   AZAssert(scvals && ArraySize(sccov.rows)==0 && scvalid && scutc==sclease.observed_utc*1000+1000,"sectionC_candidate_validate_pass");
   AZServiceSnapshot scframe_tampered=scframe; scframe_tampered.challenge_nonce="nonce-tampered";
   AZClockCandidateResult scresult_tampered=scresult; scresult_tampered.frame=scframe_tampered;
   AZError scerr_tampered; CAZClockReplayCursor sccursor_tampered; long scutc_tampered=0;
   bool sctamper=AZValidateClockCandidate(schome,scstore,sccursor_tampered,scval,scmarker,scrt,scquote,screq,scresult_tampered,scutc_tampered,scerr_tampered);
   AZAssert(!sctamper && scerr_tampered.code=="operating_candidate_challenge","sectionC_candidate_tampered_challenge_refused");
   scrt.SetUptimeForTest(sclease.pair_uptime_msc+61000);
   AZError scerr_stale; CAZClockReplayCursor sccursor_stale; long scutc_stale=0;
   bool scstale=AZValidateClockCandidate(schome,scstore,sccursor_stale,scval,scmarker,scrt,scquote,screq,scresult,scutc_stale,scerr_stale);
   AZAssert(!scstale && scerr_stale.code=="operating_candidate_stale","sectionC_candidate_stale_expiry_refused");
   scrt.SetUptimeForTest(sclease.pair_uptime_msc+1000);
   AZServiceSnapshot scframe_cov=csnap; scframe_cov.clock_status="candidate"; scframe_cov.sequence=1; scframe_cov.clock=cmap;
   AZClockCandidateResult scresult_cov=scresult; scresult_cov.frame=scframe_cov;
   AZError scerr_cov; CAZClockReplayCursor sccursor_cov; long scutc_cov=0;
   bool sccov_refused=AZValidateClockCandidate(schome,scstore,sccursor_cov,scval,scmarker,scrt,scquote,screq,scresult_cov,scutc_cov,scerr_cov);
   AZAssert(!sccov_refused && scerr_cov.code=="operating_candidate_coverage","sectionC_candidate_coverage_refused");
   // ============ Section C: cursor output straight into RestoreView (B M1) ============
   // The gap stream is intact (no batch/artifact deletion touched it).
   AZClockLineage glin2[]; AZCILineages(glin2,cpolicy,cmap);
   CAZFileProofStore gstore2; bool gstore2_ok=gstore2.Configure(ghome,error);
   CAZClockReplayCursor rcur2; int rstatus2=0; if(gstore2_ok) rstatus2=AZCIReplay(ghead,gstore2,glin2,rcur2,error);
   CAZClockProofWriter gwriter; bool gwriter_ok=gstore2_ok && gwriter.Configure(gstore2,ghome,cb,error) && gwriter.Begin(glin2,error);
   CAZCIFakeSource rsource; CAZCIFakeTransport rcloud,rgoogle; AZClockChallenge rchallenge; AZCIChallenge(rchallenge);
   CAZClockProducer rproducer;
   bool rconf=gwriter_ok && rproducer.Configure(cb,cpolicy,cmap,"svc-ci",rchallenge,gwriter,GetPointer(rsource),GetPointer(rcloud),GetPointer(rgoogle),error);
   bool rrestored=false; AZClockCoverage rcov;
   if(rconf) rrestored=rproducer.RestoreViewFromCursor(rcur2,ghead,error);
   bool rcov_ok=false; if(rrestored) rcov_ok=rproducer.Coverage(rcov,error);
   AZAssert(rstatus2==AZ_CLOCK_REPLAY_READY && rrestored && rcov_ok && AZClockCoverageEqual(rcov,gcov),"sectionC_restore_from_cursor");
   AZError rerr2; bool ragain=rproducer.RestoreViewFromCursor(rcur2,ghead,rerr2);
   AZAssert(!ragain,"sectionC_restore_from_cursor_nonempty_refused");
   // ============ ROUND18 Item 2 (a): Panel staged publication ============
   // The production Panel route: Stage a clock action in the Panel,
   // then publish the candidate for that staged action (the
   // Controller supplies the journal/challenge context here via
   // the Panel method's arguments). Publication must record the
   // published digest in the Panel, the request file must exist,
   // and a fresh Stage must clear the published flag (a new stage
   // supersedes any earlier publication). NOT RUN on Linux.
   CAZPanel r18_panel; r18_panel.Configure(cb,schome,false);
   AZControlRequest r18_stage; r18_stage.binding=cb; r18_stage.action="clock_lease_policy"; r18_stage.lease_policy=scpolicy;
   bool r18_stage_ok=r18_panel.Stage(r18_stage,1767672000,error);
   string r18_panel_digest=""; AZError r18_panel_error;
   bool r18_panel_pub=r18_stage_ok && r18_panel.PublishStagedCandidateRequest(scchallenge,42,1,AZCIHex64("d"),cmap,r18_panel_digest,r18_panel_error);
   string r18_flag_digest=""; bool r18_flag=r18_panel.CandidatePublished(r18_flag_digest);
   AZClockCandidateRequest r18_panel_read; string r18_panel_read_digest="";
   bool r18_panel_read_ok=r18_panel_pub && AZReadCandidateRequestFile(schome,r18_panel_read,r18_panel_read_digest,r18_panel_error);
   AZAssert(r18_panel_pub && r18_flag && r18_flag_digest==r18_panel_digest && FileIsExist(schome+"clock-candidate-request.bin",FILE_COMMON) && r18_panel_read_ok && r18_panel_read_digest==r18_panel_digest && r18_panel_read.action=="clock_lease_policy" && r18_panel_read.policy.id=="policy-1","round18_panel_staged_candidate_published");
   AZControlRequest r18_next; r18_next.binding=cb; r18_next.action="Pause";
   bool r18_next_ok=r18_panel.Stage(r18_next,1767672000,error);
   string r18_cleared_digest=""; bool r18_cleared=r18_panel.CandidatePublished(r18_cleared_digest);
   AZAssert(r18_next_ok && !r18_cleared,"round18_panel_new_stage_clears_published_flag");
   // ============ ROUND18 Item 2 (b): production startup order ============
   // The exact CAZServiceLoop.ConfigureProducer restore order at
   // component level (the Loop method itself is exercised in the
   // services suite): writer Begin verifies the retained prefix
   // and installs the head, a FRESH producer Configures under a
   // new service instance and a fresh challenge, a fresh cursor is
   // driven to READY over the retained head, and the view is
   // restored DIRECTLY from the cursor output. The restored
   // producer must hold the retained coverage, no lease, and be
   // in gap: the next pair is a new pair, never a revived lease,
   // and the outage gap is never backfilled. NOT RUN on Linux.
   CAZFileProofStore r18_store; bool r18_store_ok=r18_store.Configure(ghome,error);
   CAZClockProofWriter r18_writer; bool r18_writer_ok=r18_store_ok && r18_writer.Configure(r18_store,ghome,cb,error) && r18_writer.Begin(glin2,error);
   AZClockChallenge r18_challenge; AZCIChallenge(r18_challenge); r18_challenge.consumer_instance="ea-ci-2"; r18_challenge.nonce="nonce-ci-2";
   CAZCIFakeSource r18_source; CAZCIFakeTransport r18_cloud,r18_google;
   CAZClockProducer r18_producer;
   bool r18_conf=r18_writer_ok && r18_producer.Configure(cb,cpolicy,cmap,"svc-ci-2",r18_challenge,r18_writer,GetPointer(r18_source),GetPointer(r18_cloud),GetPointer(r18_google),error);
   CAZClockReplayCursor r18_cursor; int r18_status=0; if(r18_conf) r18_status=AZCIReplay(ghead,r18_store,glin2,r18_cursor,error);
   bool r18_restored=false; if(r18_status==AZ_CLOCK_REPLAY_READY) r18_restored=r18_producer.RestoreViewFromCursor(r18_cursor,ghead,error);
   AZClockCoverage r18_cov; bool r18_cov_ok=false; if(r18_restored) r18_cov_ok=r18_producer.Coverage(r18_cov,error);
   AZAssert(r18_status==AZ_CLOCK_REPLAY_READY && r18_restored && r18_cov_ok && AZClockCoverageEqual(r18_cov,gcov) && !r18_producer.HasLease() && r18_producer.Gap(),"round18_production_startup_restore_preserves_rows_without_lease");
   // ============ ROUND18 Item 3 (a): replayed/frame coverage equality ============
   // Section C M1, closed. A REAL stepped producer stream (pair +
   // polls, via AZCIFrame) whose frame claims the pair-time EMPTY
   // coverage but whose proof head is the stepped head: the frame
   // passes ValidateCandidate's empty-coverage shape check, but
   // the replayed candidate-segment coverage holds the stepped
   // row, so validation must now refuse with
   // operating_candidate_coverage instead of discarding the
   // verified coverage. The claimed empty coverage here is built
   // with the real coverage encoder, not hand-waved: it is the
   // claim being tested, while the stream is real. NOT RUN.
   string r18a_home=AZCIHome("candidate-stepped");
   AZClockCoverage r18a_stepped_cov; AZClockProofHead r18a_stepped_head; AZClockLease r18a_stepped_lease;
   bool r18a_frame=AZCIFrame(r18a_home,scpolicy,cmap,"svc-ci",scchallenge,r18a_stepped_cov,r18a_stepped_head,r18a_stepped_lease,error);
   AZClockCoverage r18a_empty; r18a_empty.binding=cb; r18a_empty.historical_digest=scpolicy.historical_digest; r18a_empty.previous_digest=""; r18a_empty.policy_generation=scpolicy.generation; r18a_empty.sequence=0;
   string r18a_empty_digest=""; bool r18a_empty_dig=AZOperatingCoverageDigest(r18a_empty,r18a_empty_digest,error); r18a_empty.digest=r18a_empty_digest;
   AZClockCandidateRequest r18a_req; r18a_req.binding=cb; r18a_req.request_id="req-stepped"; r18a_req.action="clock_lease_policy"; r18a_req.challenge=scchallenge;
   r18a_req.staged_journal_sequence=0; r18a_req.staged_owner_generation=1; r18a_req.expires_uptime_msc=r18a_stepped_lease.pair_uptime_msc+60000; r18a_req.staged_state_digest=AZCIHex64("d");
   r18a_req.historical=cmap; r18a_req.policy=scpolicy;
   string r18a_digest=""; bool r18a_pub=r18a_frame && r18a_empty_dig && AZPublishCandidateRequest(r18a_home,r18a_req,r18a_digest,error);
   AZServiceSnapshot r18a_snap; r18a_snap.binding=cb; r18a_snap.id="ci-stepped-1"; r18a_snap.sequence=1;
   r18a_snap.produced_server=r18a_stepped_lease.observed_server; r18a_snap.expires_server=r18a_stepped_lease.observed_server+600;
   r18a_snap.config_id="cfg"; r18a_snap.config_version="1"; r18a_snap.clock_status="candidate";
   r18a_snap.clock_source_id=AZ03_CLOCK_LEASE_SOURCE_ID; r18a_snap.clock_source_version=AZ03_CLOCK_LEASE_SOURCE_VERSION;
   r18a_snap.service_instance="svc-ci"; r18a_snap.consumer_instance=scchallenge.consumer_instance; r18a_snap.challenge_nonce=scchallenge.nonce;
   r18a_snap.produced_uptime_msc=r18a_stepped_lease.pair_uptime_msc; r18a_snap.pair_uptime_msc=r18a_stepped_lease.pair_uptime_msc;
   r18a_snap.lease=r18a_stepped_lease; r18a_snap.coverage=r18a_empty; r18a_snap.proof_head=r18a_stepped_head; r18a_snap.clock=cmap;
   AZClockCandidateResult r18a_result; r18a_result.binding=cb; r18a_result.request_id="req-stepped"; r18a_result.request_digest=r18a_digest; r18a_result.frame=r18a_snap;
   AZClockLineage r18a_val[]; AZCILineages(r18a_val,scpolicy,cmap); r18a_val[0].proof_head=r18a_stepped_head;
   AZQuote r18a_quote=scquote; r18a_quote.server_epoch=r18a_stepped_lease.observed_server;
   scrt.SetUptimeForTest(r18a_stepped_lease.pair_uptime_msc+1000);
   CAZFileProofStore r18a_store; bool r18a_store_ok=r18a_store.Configure(r18a_home,error);
   CAZClockReplayCursor r18a_cursor; long r18a_utc=0; AZError r18a_error;
   bool r18a_valid=r18a_pub && r18a_store_ok && AZValidateClockCandidate(r18a_home,r18a_store,r18a_cursor,r18a_val,scmarker,scrt,r18a_quote,r18a_req,r18a_result,r18a_utc,r18a_error);
   AZAssert(r18a_frame && ArraySize(r18a_stepped_cov.rows)==1 && !r18a_valid && r18a_error.code=="operating_candidate_coverage","round18_item3_stepped_candidate_coverage_refused");
   // ============ ROUND18 Item 3 (b): recovery-branch candidate ============
   // A REAL recovery-branch-shape candidate validation: an
   // operating producer stream (pair + step, one coverage row)
   // under the confirmed generation-1 policy, then a REAL
   // transition record committed through the writer, then a REAL
   // candidate pair (no polls) under the unconfirmed
   // generation-2 policy on the SAME store, validated with BOTH
   // lineages present. The replayed whole-stream coverage holds
   // the operating row, so whole-stream equality would falsely
   // refuse; the candidate-segment coverage is empty and equals
   // the frame's claimed empty coverage, so validation passes.
   // The companion negative case below proves the transition is
   // load-bearing: without it the candidate records replay as
   // unknown-lineage and refuse. NOT RUN.
   AZClockChallenge r18r_op_challenge; AZCIChallenge(r18r_op_challenge);
   string r18r_home=AZCIHome("candidate-recovery");
   AZClockCoverage r18r_op_cov; AZClockProofHead r18r_op_head; AZClockLease r18r_op_lease;
   bool r18r_op_frame=AZCIFrame(r18r_home,cpolicy,cmap,"svc-ci",r18r_op_challenge,r18r_op_cov,r18r_op_head,r18r_op_lease,error);
   CAZFileProofStore r18r_store; CAZClockProofWriter r18r_writer;
   AZClockLineage r18r_op_lin[]; AZCILineages(r18r_op_lin,cpolicy,cmap);
   bool r18r_begin=r18r_op_frame && r18r_store.Configure(r18r_home,error) && r18r_writer.Configure(r18r_store,r18r_home,cb,error) && r18r_writer.Begin(r18r_op_lin,error);
   AZClockLeasePolicy r18r_cand_policy=cpolicy; r18r_cand_policy.confirmed=false; r18r_cand_policy.id="policy-2"; r18r_cand_policy.generation=2;
   string r18r_cand_policy_digest=""; bool r18r_cand_dig=r18r_begin && AZOperatingPolicyDigest(r18r_cand_policy,r18r_cand_policy_digest,error);
   AZClockTransitionProof r18r_tp; r18r_tp.binding=cb;
   r18r_tp.old_lineage_root=AZCIHex64("a"); r18r_tp.new_lineage_root=AZCIHex64("b");
   r18r_tp.old_historical_digest=cpolicy.historical_digest; r18r_tp.new_historical_digest=cpolicy.historical_digest;
   r18r_tp.old_policy_generation=1; r18r_tp.new_policy_generation=2; r18r_tp.old_proof_sequence=r18r_op_head.last_sequence; r18r_tp.old_proof_digest=r18r_op_head.last_digest;
   r18r_tp.new_policy_digest=r18r_cand_policy_digest; r18r_tp.candidate_lease_digest=AZCIHex64("e"); r18r_tp.preserved_state_digest=AZCIHex64("f"); r18r_tp.consumed_mapping_digest=AZCIHex64("a");
   uchar r18r_tp_payload[]; CAZBinaryIO r18r_tpio; AZClockTransitionProof r18r_tp_copy=r18r_tp;
   bool r18r_tp_enc=r18r_cand_dig && AZOperatingCodeAZClockTransitionProof(r18r_tpio,r18r_tp_copy) && r18r_tpio.Bytes(r18r_tp_payload);
   AZClockProofRecord r18r_trec; r18r_trec.binding=cb; r18r_trec.sequence=r18r_writer.NextSequence(); r18r_trec.lineage_id="transition-recovery"; r18r_trec.kind="transition"; r18r_trec.previous_digest=r18r_writer.LastDigest();
   ArrayResize(r18r_trec.payload,ArraySize(r18r_tp_payload)); ArrayCopy(r18r_trec.payload,r18r_tp_payload,0,0,ArraySize(r18r_tp_payload));
   string r18r_trec_digest=""; bool r18r_trec_dig=r18r_tp_enc && AZOperatingProofRecordDigest(r18r_trec,r18r_trec_digest,error); r18r_trec.digest=r18r_trec_digest;
   AZClockProofRecord r18r_trecs[]; ArrayResize(r18r_trecs,1); r18r_trecs[0]=r18r_trec;
   AZOperatingProofBytes r18r_no_art[]; string r18r_no_shas[];
   bool r18r_tcommit=r18r_trec_dig && r18r_writer.Commit(r18r_trecs,r18r_no_art,r18r_no_shas,error);
   CAZCIFakeSource r18r_source; CAZCIFakeTransport r18r_cloud,r18r_google;
   r18r_source.AddQuote(1767671995900,9950); r18r_source.AddQuote(1767671996100,10150);
   r18r_source.AddQuote(1767671996900,10950); r18r_source.AddQuote(1767671998450,12500);
   r18r_source.AddQuote(1767671999000,13500); r18r_source.AddQuote(1767672000000,14500);
   r18r_cloud.AddReply(200,"Date: Tue, 06 Jan 2026 00:59:56 GMT\r\n","trace-body",10000,10100,false);
   r18r_google.AddReply(204,"Date: Tue, 06 Jan 2026 00:59:57 GMT\r\n","",11000,11100,false);
   CAZClockProducer r18r_producer;
   bool r18r_conf=r18r_tcommit && r18r_producer.Configure(cb,r18r_cand_policy,cmap,"svc-ci",scchallenge,r18r_writer,GetPointer(r18r_source),GetPointer(r18r_cloud),GetPointer(r18r_google),error);
   int r18r_stage=0; bool r18r_pair=r18r_conf && r18r_producer.PairStep(false,r18r_stage,error) && r18r_producer.PairStep(false,r18r_stage,error);
   AZClockCoverage r18r_cand_cov; AZClockProofHead r18r_cand_head; AZClockLease r18r_cand_lease;
   bool r18r_vals=r18r_pair && r18r_producer.Coverage(r18r_cand_cov,error) && r18r_producer.Head(r18r_cand_head) && r18r_producer.Lease(r18r_cand_lease);
   AZClockCandidateRequest r18r_req; r18r_req.binding=cb; r18r_req.request_id="req-rec"; r18r_req.action="clock_recovery"; r18r_req.challenge=scchallenge;
   r18r_req.staged_journal_sequence=0; r18r_req.staged_owner_generation=1; r18r_req.expires_uptime_msc=r18r_cand_lease.pair_uptime_msc+60000; r18r_req.staged_state_digest=AZCIHex64("d");
   r18r_req.historical=cmap; r18r_req.policy=r18r_cand_policy;
   string r18r_digest=""; bool r18r_pub=r18r_vals && AZPublishCandidateRequest(r18r_home,r18r_req,r18r_digest,error);
   AZServiceSnapshot r18r_frame; r18r_frame.binding=cb; r18r_frame.id="ci-rec-1"; r18r_frame.sequence=1;
   r18r_frame.produced_server=r18r_cand_lease.observed_server; r18r_frame.expires_server=r18r_cand_lease.observed_server+600;
   r18r_frame.config_id="cfg"; r18r_frame.config_version="1"; r18r_frame.clock_status="candidate";
   r18r_frame.clock_source_id=AZ03_CLOCK_LEASE_SOURCE_ID; r18r_frame.clock_source_version=AZ03_CLOCK_LEASE_SOURCE_VERSION;
   r18r_frame.service_instance="svc-ci"; r18r_frame.consumer_instance=scchallenge.consumer_instance; r18r_frame.challenge_nonce=scchallenge.nonce;
   r18r_frame.produced_uptime_msc=r18r_cand_lease.pair_uptime_msc; r18r_frame.pair_uptime_msc=r18r_cand_lease.pair_uptime_msc;
   r18r_frame.lease=r18r_cand_lease; r18r_frame.coverage=r18r_cand_cov; r18r_frame.proof_head=r18r_cand_head; r18r_frame.clock=cmap;
   AZClockCandidateResult r18r_result; r18r_result.binding=cb; r18r_result.request_id="req-rec"; r18r_result.request_digest=r18r_digest; r18r_result.frame=r18r_frame;
   string r18r_cand_lin_id=""; AZClockLineageId(r18r_cand_policy,r18r_cand_lin_id,error);
   AZClockLineage r18r_val[]; ArrayResize(r18r_val,2);
   r18r_val[0]=r18r_op_lin[0]; r18r_val[0].proof_head=r18r_op_head;
   r18r_val[1].id=r18r_cand_lin_id; r18r_val[1].historical_digest=cpolicy.historical_digest; r18r_val[1].historical=cmap; r18r_val[1].policy=r18r_cand_policy;
   r18r_val[1].coverage.binding=cb; r18r_val[1].proof_head=r18r_cand_head; r18r_val[1].transition_digest="";
   AZQuote r18r_quote=scquote; r18r_quote.server_epoch=r18r_cand_lease.observed_server;
   scrt.SetUptimeForTest(r18r_cand_lease.pair_uptime_msc+1000);
   CAZClockReplayCursor r18r_cursor; long r18r_utc=0;
   bool r18r_valid=r18r_pub && AZValidateClockCandidate(r18r_home,r18r_store,r18r_cursor,r18r_val,scmarker,scrt,r18r_quote,r18r_req,r18r_result,r18r_utc,error);
   AZClockCoverage r18r_whole; bool r18r_whole_ok=r18r_valid && r18r_cursor.VerifiedCoverage(r18r_whole,error);
   AZAssert(r18r_op_frame && ArraySize(r18r_op_cov.rows)==1 && r18r_valid && ArraySize(r18r_cand_cov.rows)==0 && r18r_utc==r18r_cand_lease.observed_utc*1000+1000 && r18r_whole_ok && ArraySize(r18r_whole.rows)==1,"round18_item3_recovery_candidate_validate_pass");
   // Negative companion: the same operating stream and candidate
   // pair, but NO transition record. The candidate records then
   // replay under no retained lineage (the active lineage is
   // still the operating one) and must refuse closed with
   // operating_replay_lineage, never validate.
   string r18n_home=AZCIHome("candidate-recovery-notrans");
   AZClockCoverage r18n_op_cov; AZClockProofHead r18n_op_head; AZClockLease r18n_op_lease;
   bool r18n_op_frame=AZCIFrame(r18n_home,cpolicy,cmap,"svc-ci",r18r_op_challenge,r18n_op_cov,r18n_op_head,r18n_op_lease,error);
   CAZFileProofStore r18n_store; CAZClockProofWriter r18n_writer;
   AZClockLineage r18n_op_lin[]; AZCILineages(r18n_op_lin,cpolicy,cmap);
   bool r18n_begin=r18n_op_frame && r18n_store.Configure(r18n_home,error) && r18n_writer.Configure(r18n_store,r18n_home,cb,error) && r18n_writer.Begin(r18n_op_lin,error);
   CAZCIFakeSource r18n_source; CAZCIFakeTransport r18n_cloud,r18n_google;
   r18n_source.AddQuote(1767671995900,9950); r18n_source.AddQuote(1767671996100,10150);
   r18n_source.AddQuote(1767671996900,10950); r18n_source.AddQuote(1767671998450,12500);
   r18n_source.AddQuote(1767671999000,13500); r18n_source.AddQuote(1767672000000,14500);
   r18n_cloud.AddReply(200,"Date: Tue, 06 Jan 2026 00:59:56 GMT\r\n","trace-body",10000,10100,false);
   r18n_google.AddReply(204,"Date: Tue, 06 Jan 2026 00:59:57 GMT\r\n","",11000,11100,false);
   CAZClockProducer r18n_producer;
   bool r18n_conf=r18n_begin && r18n_producer.Configure(cb,r18r_cand_policy,cmap,"svc-ci",scchallenge,r18n_writer,GetPointer(r18n_source),GetPointer(r18n_cloud),GetPointer(r18n_google),error);
   int r18n_stage=0; bool r18n_pair=r18n_conf && r18n_producer.PairStep(false,r18n_stage,error) && r18n_producer.PairStep(false,r18n_stage,error);
   AZClockCoverage r18n_cand_cov; AZClockProofHead r18n_cand_head; AZClockLease r18n_cand_lease;
   bool r18n_vals=r18n_pair && r18n_producer.Coverage(r18n_cand_cov,error) && r18n_producer.Head(r18n_cand_head) && r18n_producer.Lease(r18n_cand_lease);
   AZClockCandidateRequest r18n_req; r18n_req.binding=cb; r18n_req.request_id="req-rec-nt"; r18n_req.action="clock_recovery"; r18n_req.challenge=scchallenge;
   r18n_req.staged_journal_sequence=0; r18n_req.staged_owner_generation=1; r18n_req.expires_uptime_msc=r18n_cand_lease.pair_uptime_msc+60000; r18n_req.staged_state_digest=AZCIHex64("d");
   r18n_req.historical=cmap; r18n_req.policy=r18r_cand_policy;
   string r18n_digest=""; bool r18n_pub=r18n_vals && AZPublishCandidateRequest(r18n_home,r18n_req,r18n_digest,error);
   AZServiceSnapshot r18n_frame; r18n_frame.binding=cb; r18n_frame.id="ci-rec-nt-1"; r18n_frame.sequence=1;
   r18n_frame.produced_server=r18n_cand_lease.observed_server; r18n_frame.expires_server=r18n_cand_lease.observed_server+600;
   r18n_frame.config_id="cfg"; r18n_frame.config_version="1"; r18n_frame.clock_status="candidate";
   r18n_frame.clock_source_id=AZ03_CLOCK_LEASE_SOURCE_ID; r18n_frame.clock_source_version=AZ03_CLOCK_LEASE_SOURCE_VERSION;
   r18n_frame.service_instance="svc-ci"; r18n_frame.consumer_instance=scchallenge.consumer_instance; r18n_frame.challenge_nonce=scchallenge.nonce;
   r18n_frame.produced_uptime_msc=r18n_cand_lease.pair_uptime_msc; r18n_frame.pair_uptime_msc=r18n_cand_lease.pair_uptime_msc;
   r18n_frame.lease=r18n_cand_lease; r18n_frame.coverage=r18n_cand_cov; r18n_frame.proof_head=r18n_cand_head; r18n_frame.clock=cmap;
   AZClockCandidateResult r18n_result; r18n_result.binding=cb; r18n_result.request_id="req-rec-nt"; r18n_result.request_digest=r18n_digest; r18n_result.frame=r18n_frame;
   AZClockLineage r18n_val[]; ArrayResize(r18n_val,2);
   r18n_val[0]=r18n_op_lin[0]; r18n_val[0].proof_head=r18n_op_head;
   r18n_val[1].id=r18r_cand_lin_id; r18n_val[1].historical_digest=cpolicy.historical_digest; r18n_val[1].historical=cmap; r18n_val[1].policy=r18r_cand_policy;
   r18n_val[1].coverage.binding=cb; r18n_val[1].proof_head=r18n_cand_head; r18n_val[1].transition_digest="";
   AZQuote r18n_quote=scquote; r18n_quote.server_epoch=r18n_cand_lease.observed_server;
   scrt.SetUptimeForTest(r18n_cand_lease.pair_uptime_msc+1000);
   CAZClockReplayCursor r18n_cursor; long r18n_utc=0; AZError r18n_error;
   bool r18n_valid=r18n_pub && AZValidateClockCandidate(r18n_home,r18n_store,r18n_cursor,r18n_val,scmarker,scrt,r18n_quote,r18n_req,r18n_result,r18n_utc,r18n_error);
   AZAssert(r18n_op_frame && !r18n_valid && r18n_error.code=="operating_replay_lineage","round18_item3_recovery_candidate_without_transition_refused");
   // ============ ROUND18 Item 3 (g): attempted-publish latch ============
   // A Panel publication that fails (here: an over-limit home,
   // grown by padding until the resolved home is exactly 173, so
   // the artifact destination is 259 and the capacity preflight
   // refuses before any write) must set the latch while leaving
   // the published flag clear. Cancel clears the latch (explicit
   // abandonment) and a new Stage clears it (a new stage
   // supersedes the attempt). The Controller-side consequence —
   // a bare Confirm with the latch set refuses with
   // operating_candidate_publish_failed instead of falling back
   // to legacy — is a three-line check in ClockCandidateCheck,
   // code-reviewed here and WINDOWS-PENDING end-to-end like every
   // native case in this file. NOT RUN.
   string r18l_seg="p"; string r18l_home=""; string r18l_resolved=""; bool r18l_res=false; int r18l_guard=0;
   while((!r18l_res || StringLen(r18l_resolved)<173) && r18l_guard++<10000) { r18l_home=AZCIHome(r18l_seg); r18l_res=AZOperatingResolvedProofHome(r18l_home,r18l_resolved,error); if(StringLen(r18l_resolved)<173) r18l_seg+="x"; }
   CAZPanel r18l_panel; r18l_panel.Configure(cb,r18l_home,false);
   AZControlRequest r18l_stage; r18l_stage.binding=cb; r18l_stage.action="clock_lease_policy"; r18l_stage.lease_policy=scpolicy;
   bool r18l_stage_ok=r18l_panel.Stage(r18l_stage,1767672000,error);
   string r18l_digest=""; AZError r18l_error;
   bool r18l_pub=r18l_stage_ok && r18l_panel.PublishStagedCandidateRequest(scchallenge,42,1,AZCIHex64("d"),cmap,r18l_digest,r18l_error);
   string r18l_flag_digest=""; bool r18l_flag=r18l_panel.CandidatePublished(r18l_flag_digest);
   AZAssert(r18l_res && StringLen(r18l_resolved)==173 && !r18l_pub && r18l_error.code=="operating_path_capacity" && !r18l_flag && r18l_panel.CandidatePublishFailed(),"round18_item3_panel_failed_publish_sets_latch");
   r18l_panel.Cancel();
   AZAssert(!r18l_panel.CandidatePublishFailed(),"round18_item3_panel_cancel_clears_latch");
   bool r18l_stage2_ok=r18l_panel.Stage(r18l_stage,1767672000,error);
   string r18l_digest2=""; AZError r18l_error2;
   bool r18l_pub2=r18l_stage2_ok && r18l_panel.PublishStagedCandidateRequest(scchallenge,42,1,AZCIHex64("d"),cmap,r18l_digest2,r18l_error2);
   AZAssert(!r18l_pub2 && r18l_error2.code=="operating_path_capacity" && r18l_panel.CandidatePublishFailed(),"round18_item3_panel_failed_publish_sets_latch_again");
   // ROUND20 Item 8: the remaining latch escape — a successful
   // republication clears the latch. Configure only retargets
   // the panel directory (it touches no latch/pending state),
   // so the still-pending stage2 publishes on a fitting home:
   // AZCIHome("ok") resolves far below the 258 bound on the
   // reporting machine (relative 55 + 65 Common/Files + 86
   // artifact = 206), and the assert fails closed rather than
   // passing vacuously if a longer-Common machine refuses it.
   string r18l_ok_home=AZCIHome("ok"); AZCIMakeDirs(r18l_ok_home);
   r18l_panel.Configure(cb,r18l_ok_home,false);
   string r18l_digest3=""; AZError r18l_error3; string r18l_flag3_digest="";
   bool r18l_pub3=r18l_panel.PublishStagedCandidateRequest(scchallenge,42,1,AZCIHex64("d"),cmap,r18l_digest3,r18l_error3);
   bool r18l_flag3=r18l_panel.CandidatePublished(r18l_flag3_digest);
   AZAssert(r18l_pub3 && r18l_flag3 && !r18l_panel.CandidatePublishFailed(),"round18_item3_panel_success_clears_latch");
   AZControlRequest r18l_next; r18l_next.binding=cb; r18l_next.action="Pause";
   bool r18l_next_ok=r18l_panel.Stage(r18l_next,1767672000,error);
   AZAssert(r18l_next_ok && !r18l_panel.CandidatePublishFailed(),"round18_item3_panel_new_stage_clears_latch");
   // ============ ROUND20 Item 1: Loop candidate -> Confirm ============
   // The first TRUE end-to-end candidate ceremony: a fresh
   // controller stages clock_lease_policy (NOT confirmed), the
   // Panel publishes the candidate request, the real Loop
   // candidate mode pairs and publishes the candidate result,
   // and the controller Confirm validates that result through
   // ClockCandidateCheck and commits the operating policy with
   // its authority export. The result file itself is untouched
   // by Confirm (evidence stays candidate-shaped). NOT RUN on
   // this machine (no MT5/MetaEditor): WINDOWS-PENDING like every
   // native case in this file. ROUND25 Item 1 timeline fix
   // (fixture only; no guard, production, or assertion change):
   // the old live pair used HTTP Dates 00:59:56/57 GMT with
   // broker ticks 1767671995/1996/1996/1998.45, whose pair
   // normalization anchored at observed UTC 1767661197, while
   // the Confirm broker quote stayed at server 1767672000
   // (UTC 1767661200): a 3000 ms lead, so the 2000 ms quote
   // agreement check refused whenever the pair-to-Confirm
   // elapsed delta was under 1000 ms. The new pair uses HTTP
   // Dates 00:59:58/59 GMT with broker ticks 1767671997.9/
   // 1998.1/1998.9/1999.45. Each HTTP Date second equals the
   // UTC second of its bracketing ticks (cloudflare between
   // 1997.9 and 1998.1, google between 1998.9 and 1999.45),
   // the pair normalization anchors at observed UTC
   // 1767661199 for any realistic Step 1 to Step 2 gap
   // (anchor 1767661199000 + half that gap; a degenerate
   // near-zero gap anchors at 1767661199 and still passes),
   // the lease observed server 1767671999 maps to that same
   // UTC second at offset 10800, and the unchanged Confirm
   // broker quote (server 1767672000, UTC 1767661200) is
   // simply the next tick after the pair's last tick. At
   // Confirm, derived UTC is 1767661199 + delta, so quote
   // agreement is |1000 - delta| ms, inside 2000 ms for
   // every delta the 3000 ms freshness bound already
   // allows, and the request stays inside its 60 s expiry.
   // The timing prints below bound the true pair-to-Confirm
   // delta (ValidateCandidate runs inside Confirm, between
   // the before/after monotonic stamps) instead of leaving
   // it to be guessed from stage booleans.
   // The clock map is written to clockmap.bin and READ BACK
   // before config/policy construction, so the config clock, the
   // policy historical digest and the Loop's loaded map are the
   // same decoded bytes (no codec round-trip assumption).
   // ROUND23 Item 6: the services config below is built from the
   // Loop binding, and the live source symbol is set to that
   // binding as a harmless generalization. The pre-fix text copied
   // the services tests' binding (delivery-fixture / NAS100),
   // which differs from this block's controller binding in server
   // only (login, symbol NAS100, and magic 9798 already matched),
   // so the Loop's config reload refused with
   // service_config_binding, the candidate linkage then refused
   // with operating_candidate_config (the config was never
   // loaded), and the pair never ran. No second symbol barrier
   // existed: the bound symbol is NAS100, so the old hardcoded
   // NAS100 check would have passed. One fixture defect, fixed:
   // no Loop, guard, freshness or linkage rule is changed, and
   // publication still requires the real Loop pair plus the real
   // Confirm validation. Stage diagnostics (booleans + error
   // codes only, one line per stage) are printed before the
   // three assertions so a Windows rerun shows exactly which
   // stage first fails.
   CAZExecutionBroker broker2; CAZMutableState unused2; AZSetup setup2; AZReadiness ready2;
   AZControllerFixture(broker2,unused2,setup2,ready2,"9798"); broker2.refresh_uptime=true;
   AZBinding b2=unused2.value.envelope.binding;
   CAZFixtureRates rates2; AZFixtureSource(rates2); rates2.fail_read=true;
   string home2=""; AZStorageDirectory(AZCITimerRoot(),b2,home2,error);
   AZCIMakeDirs(home2);
   CAZServiceInputs inputs3;
   bool r20_svc_cfg=AZServiceWrite(home2+"az03-services.config","server="+b2.server+"\nlogin="+b2.login+"\nsymbol="+b2.symbol+"\nmagic="+b2.magic+"\nconfig_id=native-fixture-config\nconfig_version=v1\n");
   AZClockMap ci_map2; AZCIMap(ci_map2); ci_map2.envelope.binding=b2;
   CAZBinaryIO r20_enc; uchar r20_enc_payload[];
   bool r20_enc_ok=r20_svc_cfg && AZStateCodeAZClockMap(r20_enc,ci_map2) && r20_enc.Bytes(r20_enc_payload) && AZPublishCommittedFile(home2+"clockmap.bin","az03-clockmap-v1",r20_enc_payload,error);
   uchar r20_dec_payload[]; AZClockMap ci_map2r; string ci_map2r_digest="";
   bool r20_dec_ok=r20_enc_ok && AZReadCommittedBinary(home2+"clockmap.bin","az03-clockmap-v1",r20_dec_payload,error);
   CAZBinaryIO r20_dec; r20_dec.Decode(r20_dec_payload);
   bool r20_dec2_ok=r20_dec_ok && AZStateCodeAZClockMap(r20_dec,ci_map2r) && r20_dec.End() && AZClockMapDigest(ci_map2r,ci_map2r_digest,error);
   AZClockLeasePolicy ci_policy2; AZCIPolicy(ci_policy2,ci_map2r_digest); ci_policy2.binding=b2;
   ci_policy2.config_id="native-fixture-config"; ci_policy2.config_version="v1";
   ci_policy2.build_hash=az_controller_build; ci_policy2.reference_hash=az_controller_reference; ci_policy2.confirmed=false;
   AZLocalConfiguration ci_config2; ci_config2.binding=b2; ci_config2.id="native-fixture-config"; ci_config2.version="v1"; ci_config2.source_id="explicit-fixture-evidence";
   ci_config2.build_hash=az_controller_build; ci_config2.reference_hash=az_controller_reference; ci_config2.clock=ci_map2r;
   ArrayResize(ci_config2.economics,1); ci_config2.economics[0]=broker2.account.economics[0]; ci_config2.anchor=broker2.history; ci_config2.be_policy=AZManagementPolicy(b2);
   CAZController controller2;
   // ROUND23 Item 6 stage diagnostics: the shared error value is
   // reset before each stage call and its code captured right
   // after, so each printed code belongs to that stage alone; a
   // stage skipped by a failed prerequisite prints ok=false with
   // an empty code, and its prerequisite's own line names the
   // failure. Prints carry booleans and error codes only: no
   // binding, server, digest, path or message payload. One line
   // per stage, printed once before the assertions below; the
   // Loop's per-Step last error is the acquisition/linkage
   // signal, because a terminal linkage refusal clears the
   // acquisition inside the Step itself. ROUND25 Item 1
   // adds two timing lines AFTER the stage lines below;
   // the stage lines themselves stay booleans + codes
   // only, and the timing lines carry fixture epochs and
   // monotonic uptimes only (see their own comment).
   error.code=""; error.message="";
   bool r20_init_ok=r20_dec2_ok && inputs3.Configure(home2,b2,error) && controller2.Init(AZCITimerRoot(),b2,az_controller_build,az_controller_reference,error,GetPointer(broker2),GetPointer(rates2),GetPointer(inputs3),false);
   string r20_diag_init=error.code;
   AZControlRequest r20_cfg; r20_cfg.binding=b2; r20_cfg.action="configuration"; r20_cfg.configuration=ci_config2;
   error.code=""; error.message="";
   bool r20_cfg_staged=r20_init_ok && controller2.Stage(r20_cfg,error); string r20_diag_cfg_stage=error.code;
   error.code=""; error.message="";
   bool r20_cfg_conf=r20_cfg_staged && controller2.Confirm(error); string r20_diag_cfg_conf=error.code;
   AZControlRequest r20_pol; r20_pol.binding=b2; r20_pol.action="clock_lease_policy"; r20_pol.lease_policy=ci_policy2;
   error.code=""; error.message="";
   bool r20_pol_staged=r20_cfg_conf && controller2.Stage(r20_pol,error); string r20_diag_pol_stage=error.code;
   error.code=""; error.message="";
   bool r20_pub_req=r20_pol_staged && controller2.PublishStagedClockCandidateRequest(error); string r20_diag_pub_req=error.code;
   bool r20_pub_req_file=FileIsExist(home2+"clock-candidate-request.bin",FILE_COMMON);
   // ROUND25 Item 1: coherent pair ticks and HTTP Dates (see the
   // block comment above). Cloudflare is bracketed by the first
   // two ticks, google by the last two; the live source stamps
   // each tick with the real monotonic uptime at consumption,
   // and each live transport stamps a zero-duration request at
   // its own call, so the pair anchor follows from the ticks
   // and Dates above by construction, not from a scripted
   // uptime table. The Confirm broker quote is intentionally
   // NOT changed here: server 1767672000 is the next tick
   // after the pair's last tick (1999.45) in this timeline.
   CAZR20CILiveSource r20_src; r20_src.fake_symbol=b2.symbol; r20_src.AddQuote(1767671997900); r20_src.AddQuote(1767671998100); r20_src.AddQuote(1767671998900); r20_src.AddQuote(1767671999450);
   CAZR20CILiveTransport r20_cloud2; r20_cloud2.t_status=200; r20_cloud2.t_headers="Date: Tue, 06 Jan 2026 00:59:58 GMT\r\n"; r20_cloud2.t_body="trace-body";
   CAZR20CILiveTransport r20_google2; r20_google2.t_status=204; r20_google2.t_headers="Date: Tue, 06 Jan 2026 00:59:59 GMT\r\n"; r20_google2.t_body="";
   CAZR20CILiveTransport r20_cal2; r20_cal2.t_status=500; r20_cal2.t_headers=""; r20_cal2.t_body="";
   CAZServiceLoop r20_loop2;
   // ROUND25 Item 1 instrumentation (prints only, no new
   // assertion): monotonic stamps around the candidate stages,
   // so the Step-to-Confirm delta is measured, not guessed.
   // The candidate result file is read back after Step 3 with
   // its own error value, so the shared error used for the
   // Confirm capture below is untouched by this read.
   error.code=""; error.message="";
   long r20_t_before_loop_conf=(long)GetTickCount64();
   bool r20_loop_conf=r20_pub_req && r20_loop2.Configure(AZ_DELIVERY_DISABLED,GetPointer(r20_cloud2),GetPointer(r20_google2),GetPointer(r20_cal2),NULL,NULL,NULL,home2,b2,GetPointer(r20_src),error);
   long r20_t_after_loop_conf=(long)GetTickCount64();
   string r20_diag_loop_conf=error.code;
   AZServiceSnapshot r20_snap2;
   error.code=""; error.message="";
   long r20_t_before_l1=(long)GetTickCount64();
   bool r20_l1=r20_loop_conf && r20_loop2.Step((datetime)1767672000,r20_snap2,error);
   long r20_t_after_l1=(long)GetTickCount64();
   string r20_diag_l1=error.code; string r20_diag_l1_last=r20_loop2.LastError(); bool r20_diag_l1_acq=r20_loop2.CandidateRequestAcquired(); bool r20_diag_l1_pub=r20_loop2.CandidatePublished();
   error.code=""; error.message="";
   long r20_t_before_l2=(long)GetTickCount64();
   bool r20_l2=r20_l1 && r20_loop2.Step((datetime)1767672001,r20_snap2,error);
   long r20_t_after_l2=(long)GetTickCount64();
   string r20_diag_l2=error.code; string r20_diag_l2_last=r20_loop2.LastError(); bool r20_diag_l2_acq=r20_loop2.CandidateRequestAcquired(); bool r20_diag_l2_pub=r20_loop2.CandidatePublished();
   error.code=""; error.message="";
   long r20_t_before_l3=(long)GetTickCount64();
   bool r20_l3=r20_l2 && r20_loop2.Step((datetime)1767672002,r20_snap2,error);
   long r20_t_after_l3=(long)GetTickCount64();
   string r20_diag_l3=error.code; string r20_diag_l3_last=r20_loop2.LastError(); bool r20_diag_l3_acq=r20_loop2.CandidateRequestAcquired(); bool r20_diag_l3_pub=r20_loop2.CandidatePublished(); bool r20_diag_l3_failed=r20_loop2.CandidateFailed();
   bool r20_published=r20_diag_l3_pub;
   AZClockCandidateResult r20_pair_result; AZError r20_pair_error; bool r20_pair_ok=AZReadCandidateResultFile(home2,r20_pair_result,r20_pair_error);
   long r20_pair_uptime=r20_pair_ok ? r20_pair_result.frame.pair_uptime_msc : (long)0;
   long r20_pair_obs_utc=r20_pair_ok ? r20_pair_result.frame.lease.observed_utc : (long)0;
   long r20_pair_obs_server=r20_pair_ok ? r20_pair_result.frame.lease.observed_server : (long)0;
   long r20_pair_offset=r20_pair_ok ? r20_pair_result.frame.lease.offset_seconds : 10800;
   long r20_quote_server=broker2.account.quote.server_epoch;
   long r20_quote_utc=r20_quote_server-r20_pair_offset;
   error.code=""; error.message="";
   long r20_t_before_confirm=(long)GetTickCount64();
   bool r20_confirm=r20_published && controller2.Confirm(error); string r20_diag_confirm=error.code;
   long r20_t_after_confirm=(long)GetTickCount64();
   // ValidateCandidate runs inside Confirm, so its monotonic
   // now lies between the two Confirm stamps: the derived
   // UTC and quote difference at Confirm are bounded by
   // these two endpoint values (zero when the pair read
   // failed, in which case Confirm already cannot pass).
   long r20_derived_lo=r20_pair_ok ? r20_pair_obs_utc*1000+(r20_t_before_confirm-r20_pair_uptime) : (long)0;
   long r20_derived_hi=r20_pair_ok ? r20_pair_obs_utc*1000+(r20_t_after_confirm-r20_pair_uptime) : (long)0;
   long r20_diff_lo=r20_pair_ok ? r20_quote_utc*1000-r20_derived_lo : (long)0; if(r20_diff_lo<0) r20_diff_lo=-r20_diff_lo;
   long r20_diff_hi=r20_pair_ok ? r20_quote_utc*1000-r20_derived_hi : (long)0; if(r20_diff_hi<0) r20_diff_hi=-r20_diff_hi;
   bool r20_diag_policy_file=FileIsExist(home2+"clock-policy.bin",FILE_COMMON); bool r20_diag_authority_file=FileIsExist(home2+"clock-policy-authority.bin",FILE_COMMON);
   AZClockCandidateResult r20_after; error.code=""; error.message="";
   bool r20_after_ok=AZReadCandidateResultFile(home2,r20_after,error); string r20_diag_after=error.code;
   Print("AZ03 item6 stage=init ok=",(r20_init_ok ? "true" : "false")," code=",r20_diag_init);
   Print("AZ03 item6 stage=cfg_stage ok=",(r20_cfg_staged ? "true" : "false")," code=",r20_diag_cfg_stage);
   Print("AZ03 item6 stage=cfg_confirm ok=",(r20_cfg_conf ? "true" : "false")," code=",r20_diag_cfg_conf);
   Print("AZ03 item6 stage=pol_stage ok=",(r20_pol_staged ? "true" : "false")," code=",r20_diag_pol_stage);
   Print("AZ03 item6 stage=pub_req ok=",(r20_pub_req ? "true" : "false")," code=",r20_diag_pub_req," request_file=",(r20_pub_req_file ? "true" : "false"));
   Print("AZ03 item6 stage=loop_configure ok=",(r20_loop_conf ? "true" : "false")," code=",r20_diag_loop_conf);
   Print("AZ03 item6 stage=step1 ok=",(r20_l1 ? "true" : "false")," code=",r20_diag_l1," loop_last_error=",r20_diag_l1_last," acquired=",(r20_diag_l1_acq ? "true" : "false")," published=",(r20_diag_l1_pub ? "true" : "false"));
   Print("AZ03 item6 stage=step2 ok=",(r20_l2 ? "true" : "false")," code=",r20_diag_l2," loop_last_error=",r20_diag_l2_last," acquired=",(r20_diag_l2_acq ? "true" : "false")," published=",(r20_diag_l2_pub ? "true" : "false"));
   Print("AZ03 item6 stage=step3 ok=",(r20_l3 ? "true" : "false")," code=",r20_diag_l3," loop_last_error=",r20_diag_l3_last," acquired=",(r20_diag_l3_acq ? "true" : "false")," published=",(r20_diag_l3_pub ? "true" : "false")," failed=",(r20_diag_l3_failed ? "true" : "false"));
   Print("AZ03 item6 stage=confirm ok=",(r20_confirm ? "true" : "false")," code=",r20_diag_confirm," policy_file=",(r20_diag_policy_file ? "true" : "false")," authority_file=",(r20_diag_authority_file ? "true" : "false"));
   Print("AZ03 item6 stage=after_read ok=",(r20_after_ok ? "true" : "false")," code=",r20_diag_after);
   // ROUND25 Item 1 timing lines (nonsecret fixture epochs and
   // monotonic uptimes only; no binding, digest, path or
   // message payload). pair_to_confirm_lo/hi bound the true
   // ValidateCandidate delta; derived/diff lo/hi are the
   // guard's own arithmetic at those two bounds. Expected
   // on a prompt Windows rerun: pair_ok=true, lease
   // observed 1767661199/1767671999, quote 1767672000/
   // 1767661200, pair_to_confirm in the tens to low
   // hundreds of ms, and both diffs near 1000 ms or below.
   Print("AZ03 item6 timing loop_conf_ms=",r20_t_after_loop_conf-r20_t_before_loop_conf," step1_ms=",r20_t_after_l1-r20_t_before_l1," step2_ms=",r20_t_after_l2-r20_t_before_l2," step3_ms=",r20_t_after_l3-r20_t_before_l3," step2_to_confirm_ms=",r20_t_before_confirm-r20_t_after_l2," confirm_ms=",r20_t_after_confirm-r20_t_before_confirm," pair_to_confirm_lo_ms=",r20_pair_ok ? r20_t_before_confirm-r20_pair_uptime : (long)0," pair_to_confirm_hi_ms=",r20_pair_ok ? r20_t_after_confirm-r20_pair_uptime : (long)0);
   Print("AZ03 item6 timing pair_ok=",(r20_pair_ok ? "true" : "false")," lease_obs_utc=",r20_pair_obs_utc," lease_obs_server=",r20_pair_obs_server," lease_offset=",r20_pair_offset," pair_uptime=",r20_pair_uptime," quote_server=",r20_quote_server," quote_utc=",r20_quote_utc," derived_lo=",r20_derived_lo," derived_hi=",r20_derived_hi," diff_lo=",r20_diff_lo," diff_hi=",r20_diff_hi);
   AZAssert(r20_init_ok && r20_cfg_conf && r20_pol_staged && r20_pub_req && r20_loop_conf && r20_l1 && r20_l2 && r20_l3 && r20_published,"round20_candidate_loop_published");
   AZAssert(r20_confirm && r20_diag_policy_file && r20_diag_authority_file,"round20_candidate_confirm_commits_policy");
   AZAssert(r20_after_ok && r20_after.frame.clock_status=="candidate" && r20_after.frame.sequence==1 && ArraySize(r20_after.frame.coverage.rows)==0,"round20_candidate_result_unchanged_after_confirm");
   // ROUND33: an honest new binary must allow explicit identity-only
   // configuration adoption without repeating an authorized clock ceremony.
   // All account/rates below are isolated synthetic fixtures.
   CAZExecutionBroker up_broker; CAZMutableState up_unused; AZSetup up_setup; AZReadiness up_ready;
   AZControllerFixture(up_broker,up_unused,up_setup,up_ready,"9833"); up_broker.refresh_uptime=true;
   AZBinding up_b=up_unused.value.envelope.binding;
   CAZFixtureRates up_rates; AZFixtureSource(up_rates); up_rates.fail_read=true;
   CAZController up_old;
   bool up_seed=up_old.Init(AZCITimerRoot(),up_b,az_controller_build,az_controller_reference,error,GetPointer(up_broker),GetPointer(up_rates),NULL,false);
   AZControlRequest up_request; up_request.binding=up_b; up_request.action="configuration";
   up_request.configuration=AZControllerConfiguration(up_broker,up_b);
   up_request.configuration.clock=ci_map; up_request.configuration.clock.envelope.binding=up_b;
   up_request.configuration.economics[0].valid_until=up_broker.account.server_epoch+60;
   up_seed=up_seed && up_old.Stage(up_request,error) && up_old.Confirm(error);
   AZState up_initial; up_old.State(up_initial);
   AZClockLeasePolicy up_policy; AZCIPolicy(up_policy,""); up_policy.binding=up_b;
   up_policy.config_id=up_initial.controls.configuration.id; up_policy.config_version=up_initial.controls.configuration.version;
   up_policy.confirmed=false; AZClockMapDigest(up_initial.controls.configuration.clock,up_policy.historical_digest,error);
   up_request.action="clock_lease_policy"; up_request.lease_policy=up_policy;
   up_seed=up_seed && up_old.Stage(up_request,error) && up_old.Confirm(error);
   string up_home=up_old.Directory(); AZOperatingClockCheckpoint up_checkpoint;
   long up_seq=0,up_gen=0; string up_record="",up_policy_digest="";
   bool up_authorized=up_seed && AZReadCommittedOperatingCheckpoint(up_home,up_checkpoint,up_seq,up_gen,up_record,error) &&
      AZOperatingPolicyDigest(up_checkpoint.policy,up_policy_digest,error);
   AZAssert(up_authorized,"upgrade_seed_has_real_confirmed_clock_checkpoint");
   up_old.Shutdown();
   // Deliberately outlive historical bootstrap AND economics validity.
   up_broker.account.server_epoch=up_initial.controls.configuration.clock.server_until+1;
   up_broker.account.day=AZServerDay(up_broker.account.server_epoch);
   up_broker.account.quote.server_epoch=up_broker.account.server_epoch;
   up_broker.history.until_server=up_broker.account.server_epoch;
   AZRiskSealHistory(up_broker.history); AZSealSnapshot(up_broker.account,error);
   string up_new_build=AZCIHex64("d"); CAZController up_new;
   bool up_open=up_new.Init(AZCITimerRoot(),up_b,up_new_build,az_controller_reference,error,GetPointer(up_broker),GetPointer(up_rates),NULL,false);
   AZAssert(up_open,"upgrade_old_build_opens_panel_in_observe");
   AZState up_before,up_after; up_new.State(up_before); AZHealth up_health; up_new.Health(up_health);
   AZAssert(up_health.effective_mode=="Observe" && up_before.controls.configuration.build_hash==az_controller_build && up_broker.sends==0,
      "upgrade_startup_never_adopts_build_or_grants_live");
   up_request.action="configuration"; up_request.configuration=up_before.controls.configuration;
   up_request.configuration.build_hash=up_new_build; up_request.configuration.confirmed=false;
   AZControlRequest up_valid=up_request;
   up_request.configuration.be_policy.reserve_per_lot.value+=1;
   bool up_bad=up_new.Stage(up_request,error) && !up_new.Confirm(error); up_new.State(up_after);
   AZAssert(up_bad && up_after.journal.sequence==up_before.journal.sequence,"upgrade_changed_risk_configuration_refused_without_commit");
   up_request=up_valid; up_request.configuration.clock.rows[0].provenance+="changed";
   up_bad=up_new.Stage(up_request,error) && !up_new.Confirm(error); up_new.State(up_after);
   AZAssert(up_bad && up_after.journal.sequence==up_before.journal.sequence,"upgrade_changed_clock_bytes_refused_without_commit");
   AZAccountSnapshot up_account=up_broker.account; AZBrokerHistory up_history=up_broker.history;
   AZControllerExposure(up_broker); up_request=up_valid;
   up_bad=up_new.Stage(up_request,error) && !up_new.Confirm(error); up_new.State(up_after);
   AZAssert(up_bad && up_after.journal.sequence==up_before.journal.sequence,"upgrade_open_exposure_refused_without_commit");
   up_broker.account=up_account; up_broker.history=up_history;
   up_request=up_valid; bool up_staged=up_new.Stage(up_request,error); up_new.State(up_after);
   AZAssert(up_staged && up_after.controls.configuration.build_hash==az_controller_build && up_after.journal.sequence==up_before.journal.sequence,
      "upgrade_review_alone_does_not_adopt_build");
   bool up_confirm=up_staged && up_new.Confirm(error); string up_code=error.code; up_new.State(up_after);
   if(!up_confirm) Print("AZ03 build upgrade diagnostic code=",up_code);
   AZAssert(up_confirm && up_after.controls.configuration.build_hash==up_new_build && up_after.controls.configuration.confirmed && up_broker.sends==0,
      "upgrade_explicit_confirm_adopts_only_new_build_after_bootstrap_expiry");
   AZOperatingClockCheckpoint up_after_checkpoint; string up_after_digest="";
   bool up_retained=AZReadCommittedOperatingCheckpoint(up_home,up_after_checkpoint,up_seq,up_gen,up_record,error) &&
      AZOperatingPolicyDigest(up_after_checkpoint.policy,up_after_digest,error);
   AZAssert(up_confirm && up_retained && up_after_digest==up_policy_digest &&
      up_after_checkpoint.proof_head.last_sequence==up_checkpoint.proof_head.last_sequence &&
      up_after.controls.configuration.clock.server_until==up_initial.controls.configuration.clock.server_until &&
      up_after.controls.configuration.economics[0].valid_until==up_initial.controls.configuration.economics[0].valid_until,
      "upgrade_preserves_clock_authority_proof_and_original_expiries");
   up_new.Shutdown(); CAZController up_restart;
   bool up_restarted=up_restart.Init(AZCITimerRoot(),up_b,up_new_build,az_controller_reference,error,GetPointer(up_broker),GetPointer(up_rates),NULL,false);
   up_restart.Health(up_health);
   AZAssert(up_confirm && up_restarted && up_health.effective_mode=="Observe" && up_broker.sends==0,
      "upgrade_literal_restart_keeps_new_build_without_live");
   up_restart.Shutdown(); CAZController up_foreign;
   bool up_foreign_open=up_foreign.Init(AZCITimerRoot(),up_b,AZCIHex64("e"),AZCIHex64("f"),error,GetPointer(up_broker),GetPointer(up_rates),NULL,false);
   AZAssert(!up_foreign_open && error.code=="configuration_build_or_binding","upgrade_changed_reference_still_refuses_startup");
   up_foreign.Shutdown();
   AZClockCatchupCases();
   // ROUND20 Item 7: final-summary boundary. If this print appears but
   // no native_summary.json follows, the stall is in the harness
   // summary write / tester shutdown, not in these cases.
   Print("AZ03 item7 stage=clockint_cases_complete elapsed_ms=",(long)GetTickCount64()-item7_t0);
   string result="\"clock_integration\":{\"passed\":"+IntegerToString(az_assertions-az_failures)+",\"failed\":"+IntegerToString(az_failures)+"}";
   return result;
}
#endif
