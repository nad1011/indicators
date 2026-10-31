#ifndef AZ03_TESTS_SERVICE_RUNTIME_CASES_MQH
#define AZ03_TESTS_SERVICE_RUNTIME_CASES_MQH
#include "Services/Loop.mqh"
#include "ServiceDeliveryCases.mqh"
// S3 native runtime cases. 131 straight-line assertions, no assertion
// inside a loop, so the services suite grows by exactly 131
// (141 -> 272): 59 original S3 assertions + 64 fix-round assertions
// (B2 rebuild 43, I1 credential reload 17, I2 boundary calendar 1,
// M4 line-anchored header 1, M5 config id/version 2) + 2 header-case
// assertions + 3 native status publication/monitor-contract assertions
// + 3 source-specific HTTP response assertions.
// Pure calendar/clock cases use reply structs directly; the loop section
// drives a real producer/outbox/credentials/telegram stack with the fake
// transport only (no real HTTP, no trading). Broker server epochs use
// 2026-01-06 with a provisioned GMT+3-style offset of 10800 seconds:
// server 1767672000 == UTC 1767661200; the UTC week starts Monday
// 2026-01-05 (1767571200) and ends 1768176000.
class CAZRuntimeTransport : public CAZFakeTransport
{
public:
   bool Request(const string method,const string endpoint,const uchar &body[],const int timeout_ms,AZHttpReply &reply,AZError &error) override
   {
      bool ok=CAZFakeTransport::Request(method,endpoint,body,timeout_ms,reply,error);
      // Model the actual endpoint response; other replies retain their script.
      if(ok && scripted_status==200 && StringFind(endpoint,"https://www.google.com/generate_204?")==0) reply.status=204;
      return ok;
   }
};
// ROUND18 Item 2 (b) fake observation source (no asserts inside):
// ConfigureProducer only stores the source pointer during
// Configure/restore — it calls Quote only later, during PairStep.
// A Quote that always refuses therefore proves the restore path
// without ever establishing a pair: after the restart Step, the
// producer must still hold the restored view, no lease, and gap.
class CAZRuntimeFakeObservationSource : public IAZClockObservationSource
{
public:
   virtual bool Quote(const AZBinding &binding,AZClockQuoteProof &quote,AZError &error) override
   {
      AZClockQuoteProof empty; quote=empty;
      return AZFail(error,"operating_source_tick","fake observation source never quotes");
   }
   virtual long UptimeMsc() override { return 0; }
   virtual bool ProcessMarker(AZClockProcessMarker &marker,AZError &error) override
   {
      return AZFail(error,"operating_source_marker","fake observation source has no marker");
   }
};
bool AZRuntimeWriteCommitted(const string name,const string format,const uchar &payload[])
{
   string digest; if(!AZBinaryDigest(payload,digest)) return false;
   string hex=""; for(int i=0;i<ArraySize(payload);i++) hex+=StringFormat("%02x",payload[i]);
   CAZBinaryIO wrap; int n=ArraySize(payload); string wire_format=format,marker="COMMITTED";
   if(!wrap.Text(wire_format) || !wrap.Int(n) || !wrap.Text(hex) || !wrap.Text(digest) || !wrap.Text(marker)) return false;
   uchar bytes[]; if(!wrap.Bytes(bytes)) return false;
   int h=FileOpen(name,FILE_COMMON|FILE_WRITE|FILE_BIN);
   if(h==INVALID_HANDLE) return false;
   ResetLastError(); bool ok=FileWriteArray(h,bytes,0,ArraySize(bytes))==(uint)ArraySize(bytes); FileFlush(h); ok=ok && GetLastError()==0; FileClose(h); return ok;
}
bool AZRuntimeWriteClockMapWith(const string home,const AZBinding &binding,const long now_server,const int offset,const string id)
{
   AZClockMap map; map.envelope.binding=binding; map.id=id; map.map_version="az03-clock-v1";
   map.verified=true; map.offset_seconds=offset; map.server_from=now_server-86400; map.server_until=now_server+259200;
   map.evidence_id.present=true; map.evidence_id.value="fixture-clock-evidence";
   ArrayResize(map.rows,1);
   map.rows[0].server_from=map.server_from; map.rows[0].server_until=map.server_until;
   map.rows[0].utc_from=map.server_from-offset; map.rows[0].utc_until=map.server_until-offset;
   map.rows[0].offset_seconds=offset; map.rows[0].provenance="fixture"; map.rows[0].version="az03-clock-v1";
   CAZBinaryIO io; uchar payload[];
   if(!AZStateCodeAZClockMap(io,map) || !io.Bytes(payload)) return false;
   return AZRuntimeWriteCommitted(home+"clockmap.bin","az03-clockmap-v1",payload);
}
bool AZRuntimeWriteClockMap(const string home,const AZBinding &binding,const long now_server)
{
   return AZRuntimeWriteClockMapWith(home,binding,now_server,10800,"fixture-clock-map");
}
string AZRuntimeCalendarJson()
{
   return "[{\"title\":\"CPI\",\"country\":\"USD\",\"date\":\"2026-01-06T08:30:00+07:00\",\"impact\":\"High\",\"forecast\":\"\",\"previous\":\"\"},"+
      "{\"title\":\"Low\",\"country\":\"USD\",\"date\":\"2026-01-06T10:00:00+07:00\",\"impact\":\"Low\",\"forecast\":\"\",\"previous\":\"\"},"+
      "{\"title\":\"EUR\",\"country\":\"EUR\",\"date\":\"2026-01-07T09:00:00+07:00\",\"impact\":\"Medium\",\"forecast\":\"\",\"previous\":\"\"}]";
}
string AZOperatingRuntimeHex(const string digit)
{ string out=""; for(int i=0;i<64;i++) out+=digit; return out; }
void AZOperatingServiceRuntimeCases()
{
   AZError error; AZBinding b; b.server="fixture"; b.login="1"; b.symbol="NAS100"; b.magic="9713";
   AZClockMap map; map.envelope.binding=b; map.id="fixture-clock"; map.map_version="v1"; map.verified=true; map.evidence_id.present=true; map.evidence_id.value="fixture-evidence";
   map.offset_seconds=10800; map.server_from=1699996400; map.server_until=1700003600;
   ArrayResize(map.rows,2);
   map.rows[0].server_from=1699996400; map.rows[0].server_until=1700000000; map.rows[0].utc_from=1699985600; map.rows[0].utc_until=1699989200; map.rows[0].offset_seconds=10800; map.rows[0].provenance="broker"; map.rows[0].version="v1";
   map.rows[1].server_from=1700000000; map.rows[1].server_until=1700003600; map.rows[1].utc_from=1699989200; map.rows[1].utc_until=1699992800; map.rows[1].offset_seconds=10800; map.rows[1].provenance="broker"; map.rows[1].version="v1";
   string map_digest=""; AZClockMapDigest(map,map_digest,error);
   AZClockLeasePolicy policy; policy.binding=b; policy.id="policy-1"; policy.config_id="cfg-1"; policy.config_version="v1";
   policy.build_hash=AZOperatingRuntimeHex("a"); policy.reference_hash=AZOperatingRuntimeHex("b"); policy.historical_digest=map_digest;
   policy.generation=1; policy.offset_seconds=10800; policy.max_lease_seconds=600; policy.renew_seconds=300; policy.max_observation_gap_msc=3000; policy.confirmed=true;
   AZLocalConfiguration configuration; configuration.binding=b; configuration.id="cfg-1"; configuration.version="v1"; configuration.clock=map; configuration.confirmed=true;
   AZOperatingClockCheckpoint checkpoint; checkpoint.policy=policy; checkpoint.accepted_service_sequence=7;
   CAZClockRuntime runtime; runtime.SetUptimeForTest(500000); runtime.Init(b,1,error);
   AZServiceSnapshot frame; frame.binding=b; frame.service_instance="svc-1"; frame.consumer_instance=runtime.ConsumerInstance(); frame.challenge_nonce=runtime.ChallengeNonce();
   frame.produced_uptime_msc=500000; frame.pair_uptime_msc=500000; frame.proof_head.last_sequence=1; frame.proof_head.last_digest=AZOperatingRuntimeHex("a");
   AZClockProcessMarker marker; marker.binding=b; marker.service_instance="svc-1"; marker.started_uptime_msc=499000;
   runtime.Accept(frame,marker,error);
   AZServiceSnapshot service; service.binding=b; service.id="svc-op"; service.clock_status="ready"; service.clock_source_id="cloudflare_trace+google_generate_204"; service.clock_source_version="az03-clock-lease-v1"; service.sequence=7; service.config_id="cfg-1"; service.config_version="v1";
   service.service_instance="svc-1"; service.consumer_instance=runtime.ConsumerInstance(); service.challenge_nonce=runtime.ChallengeNonce();
   service.produced_uptime_msc=500000; service.pair_uptime_msc=500000;
   service.lease.binding=b; service.lease.id="az03-clock-lease-1699989200-policy-1"; service.lease.policy_id="policy-1"; service.lease.historical_digest=map_digest;
   service.lease.source_id="cloudflare_trace+google_generate_204"; service.lease.source_version="az03-clock-lease-v1";
   service.lease.service_instance="svc-1"; service.lease.consumer_instance=runtime.ConsumerInstance(); service.lease.challenge_nonce=runtime.ChallengeNonce();
   service.lease.policy_generation=1; service.lease.sequence=1; service.lease.observed_server=1700000001; service.lease.observed_utc=1699989200;
   service.lease.expires_server=1700000601; service.lease.expires_utc=1699989800; service.lease.pair_uptime_msc=500000; service.lease.offset_seconds=10800;
   service.coverage.binding=b; service.coverage.historical_digest=map_digest; service.coverage.policy_generation=1; service.coverage.sequence=0;
   AZQuote quote; quote.envelope.binding=b; quote.server_epoch=1700000001; quote.bid=100; quote.ask=100.01;
   AZAssert(AZServiceClock(service,configuration,checkpoint,runtime,quote,error),"operating_service_runtime_valid_frame");
   CAZClockRuntime unanchored; unanchored.SetUptimeForTest(500000); unanchored.Init(b,1,error);
   AZAssert(!AZServiceClock(service,configuration,checkpoint,unanchored,quote,error),"operating_service_runtime_unanchored_refused");
   AZServiceSnapshot low_seq=service; low_seq.sequence=6;
   AZAssert(!AZServiceClock(low_seq,configuration,checkpoint,runtime,quote,error),"operating_service_runtime_sequence_floor_refused");
   AZQuote stale=quote; stale.server_epoch=1699990000;
   AZAssert(!AZServiceClock(service,configuration,checkpoint,runtime,stale,error),"operating_service_runtime_stale_quote_refused");
   AZServiceSnapshot v1source=service; v1source.clock_source_version="az03-clock-v1";
   AZAssert(!AZServiceClock(v1source,configuration,checkpoint,runtime,quote,error),"operating_service_runtime_v1_source_refused");
}
bool AZRuntimeWriteClockPolicy(const string home,const AZClockLeasePolicy &policy)
{
   CAZBinaryIO io; uchar payload[]; AZClockLeasePolicy copy=policy;
   if(!AZOperatingCodeAZClockLeasePolicy(io,copy) || !io.Bytes(payload)) return false;
   return AZRuntimeWriteCommitted(home+"clock-policy.bin","az03-clock-policy-v1",payload);
}
// ROUND16 Section C: the operator provisioner must publish the
// authority descriptor with the policy file — ReloadOperatingPolicy
// now refuses a confirmed=true policy file without one. The test
// descriptor names sequence 1 / generation 1 and a fixture record
// digest; it proves descriptor linkage only, NOT journal-tip
// linkage (these standalone service homes carry no journal.bin).
bool AZRuntimeWritePolicyAuthority(const string home,const AZClockLeasePolicy &policy)
{
   AZClockPolicyAuthority authority; authority.binding=policy.binding;
   authority.authorization_sequence=1; authority.authorization_owner_generation=1;
   authority.authorization_record_digest=AZOperatingRuntimeHex("e");
   AZError error; string digest="";
   if(!AZOperatingPolicyDigest(policy,digest,error)) return false;
   authority.policy_digest=digest;
   CAZBinaryIO io; uchar payload[]; AZClockPolicyAuthority copy=authority;
   if(!AZProvisioningCodeAZClockPolicyAuthority(io,copy) || !io.Bytes(payload)) return false;
   return AZRuntimeWriteCommitted(home+"clock-policy-authority.bin","az03-clock-policy-authority-v1",payload);
}
AZQuote AZOperatingLoopQuote(const AZBinding &b,const long server)
{ AZQuote q; q.envelope.binding=b; q.server_epoch=server; q.bid=100; q.ask=100.01; return q; }
bool AZOperatingLoopProvision(CAZServiceProducer &producer,const string magic,AZError &error)
{
   if(!producer.Configure(magic,error)) return false;
   if(!AZServiceWrite(producer.home+"az03-services.config","server=delivery-fixture\nlogin=1\nsymbol=NAS100\nmagic="+magic+"\nconfig_id=cfg-v1\nconfig_version=1\n")) return false;
   if(!AZRuntimeWriteClockMap(producer.home,producer.binding,1767672000)) return false;
   uchar map_payload[]; AZClockMap clockmap; string map_digest="";
   if(!AZReadCommittedBinary(producer.home+"clockmap.bin","az03-clockmap-v1",map_payload,error)) return false;
   CAZBinaryIO mio; mio.Decode(map_payload);
   if(!AZStateCodeAZClockMap(mio,clockmap) || !mio.End() || !AZClockMapDigest(clockmap,map_digest,error)) return false;
   AZClockLeasePolicy policy; policy.binding=producer.binding; policy.id="policy-1"; policy.config_id="cfg-v1"; policy.config_version="1";
   policy.build_hash=AZOperatingRuntimeHex("a"); policy.reference_hash=AZOperatingRuntimeHex("b"); policy.historical_digest=map_digest;
   policy.generation=1; policy.offset_seconds=10800; policy.max_lease_seconds=600; policy.renew_seconds=300; policy.max_observation_gap_msc=3000; policy.confirmed=true;
   if(!AZRuntimeWriteClockPolicy(producer.home,policy)) return false;
   if(!AZRuntimeWritePolicyAuthority(producer.home,policy)) return false;
   AZClockChallenge challenge; challenge.binding=producer.binding; challenge.owner_generation=1; challenge.consumer_instance="ea-test"; challenge.nonce="nonce-test"; challenge.issued_uptime_msc=1000;
   return AZPublishClockChallenge(producer.home,challenge,error);
}
// ROUND18 Item 2 (b) helper (no asserts inside): provision a fresh
// standalone home and drive one legacy operating pair through it,
// returning the home, binding and retained row count. The local
// producer (and with it its journal session, which denies deletion
// while held) is destroyed on return, so the caller may delete
// journal.bin to obtain a journal-absent standalone home for the
// restart test. The legacy pair's proof stream stays in the home
// under this binding/policy/map, so the restart restore replays
// the exact retained records.
bool AZRound18RestartHome(string &home,AZBinding &binding,long &rows,AZError &error)
{
   CAZServiceProducer producer2;
   if(!AZOperatingLoopProvision(producer2,"9819",error)) return false;
   CAZRuntimeTransport fake2; CAZServiceLoop loop2;
   if(!loop2.Configure(AZ_DELIVERY_DISABLED,GetPointer(fake2),GetPointer(fake2),GetPointer(fake2),NULL,NULL,NULL,producer2.home,producer2.binding,error)) return false;
   AZServiceSnapshot snap2; const long t0=1767672000;
   fake2.scripted_status=200; fake2.scripted_body="{}"; fake2.scripted_error=""; fake2.scripted_headers="Date: Tue, 06 Jan 2026 01:00:00 GMT\r\n";
   loop2.SetBoundQuote(AZOperatingLoopQuote(producer2.binding,t0));
   if(!loop2.Step((datetime)t0,snap2,error)) return false;
   fake2.scripted_headers="Date: Tue, 06 Jan 2026 01:00:01 GMT\r\n";
   loop2.SetBoundQuote(AZOperatingLoopQuote(producer2.binding,t0+1));
   if(!loop2.Step((datetime)(t0+1),snap2,error)) return false;
   if(!loop2.OperatingLeaseValid() || ArraySize(snap2.coverage.rows)!=1) return false;
   home=producer2.home; binding=producer2.binding; rows=ArraySize(snap2.coverage.rows);
   return true;
}
// Task 2 FIX native Loop operating Step cases (UNCOMPILED on Linux;
// Windows gate pending). Straight-line AZAssert calls only. The fake
// transport's scripted Date header is changed between Steps (as the
// existing fair-cycle cases do) so each sample's reference matches its
// server epoch at the provisioned 10800 offset. Delivery stays disabled
// throughout: no Outbox/Telegram involvement in any assertion here.
void AZOperatingLoopCases()
{
   AZError error; const long t0=1767672000, utc0=1767661200;
   CAZServiceProducer producer;
   AZAssert(AZOperatingLoopProvision(producer,"9817",error),"operating_loop_provisioned");
   CAZRuntimeTransport fake; CAZServiceLoop loop;
   AZAssert(loop.Configure(AZ_DELIVERY_DISABLED,GetPointer(fake),GetPointer(fake),GetPointer(fake),NULL,NULL,NULL,producer.home,producer.binding,error),"operating_loop_configured");
   AZServiceSnapshot snap; int requests;
   fake.scripted_status=200; fake.scripted_body="{}"; fake.scripted_error=""; fake.scripted_headers="Date: Tue, 06 Jan 2026 01:00:00 GMT\r\n";
   loop.SetBoundQuote(AZOperatingLoopQuote(producer.binding,t0)); requests=fake.requests;
   AZAssert(loop.Step((datetime)t0,snap,error) && fake.requests==requests+1 && loop.LastAction()=="clock" && StringLen(snap.service_instance)==0 && !FileIsExist(producer.home+"clock-proof-head.bin",FILE_COMMON),"operating_loop_first_sample_no_frame");
   fake.scripted_headers="Date: Tue, 06 Jan 2026 01:00:01 GMT\r\n";
   loop.SetBoundQuote(AZOperatingLoopQuote(producer.binding,t0+1)); requests=fake.requests;
   AZAssert(loop.Step((datetime)(t0+1),snap,error) && fake.requests==requests+1 && loop.LastAction()=="clock" && snap.service_instance==loop.ServiceInstance() && snap.lease.id=="az03-clock-lease-"+IntegerToString(utc0)+"-policy-1" && ArraySize(snap.coverage.rows)==1 && snap.proof_head.last_sequence==6 && loop.OperatingLeaseValid(),"operating_loop_pair_publishes_frame");
   AZAssert(FileIsExist(producer.home+"clock-proof/"+snap.proof_head.last_batch_name,FILE_COMMON) && FileIsExist(producer.home+"clock-proof-head.bin",FILE_COMMON),"operating_loop_proof_flushed_before_publication");
   // ============ ROUND18 Item 2 (a)/(b): service restart ============
   // A NEW loop on a freshly provisioned home (see
   // AZRound18RestartHome: the helper's producer, and with it its
   // journal session, is destroyed on return, so the caller can
   // delete journal.bin and obtain a journal-absent standalone
   // home) drives the REAL CAZServiceLoop.ConfigureProducer
   // through a Step: the writer Begin verifies the retained
   // prefix, the producer Configures under the fresh marker, and
   // the restore block restores the retained view BEFORE any
   // pair. The fake observation source never quotes, so no new
   // pair can be established: the restarted producer must hold
   // the retained coverage, no lease, and gap. With no journal.bin
   // the journal-verified flag stays false — the RETAINED-OPEN
   // journal-absent behaviour, documented here as descriptor-only,
   // never journal-tip proof. Service candidate acquisition with
   // no request file must refuse absent (fail-closed production
   // acquisition), never pass silently. NOT RUN on Linux;
   // WINDOWS-PENDING. Straight-line asserts only.
   string r18_home=""; AZBinding r18_binding; long r18_retained_rows=0;
   AZAssert(AZRound18RestartHome(r18_home,r18_binding,r18_retained_rows,error),"round18_restart_home_provisioned");
   bool r18_jdel=FileDelete(r18_home+"journal.bin",FILE_COMMON);
   AZAssert(r18_jdel && !FileIsExist(r18_home+"journal.bin",FILE_COMMON),"round18_restart_journal_absent_home");
   CAZRuntimeFakeObservationSource r18_source;
   CAZServiceLoop r18_loop;
   AZAssert(r18_loop.Configure(AZ_DELIVERY_DISABLED,GetPointer(fake),GetPointer(fake),GetPointer(fake),NULL,NULL,NULL,r18_home,r18_binding,GetPointer(r18_source),error),"round18_restart_loop_configured");
   AZClockCandidateRequest r18_req; string r18_digest=""; AZError r18_acq_error;
   bool r18_acq=r18_loop.AcquireClockCandidateRequest(r18_req,r18_digest,r18_acq_error);
   AZAssert(!r18_acq && r18_acq_error.code=="operating_candidate_absent","round18_service_acquisition_absent_refused");
   AZServiceSnapshot r18_snap;
   r18_loop.SetBoundQuote(AZOperatingLoopQuote(r18_binding,t0));
   bool r18_step=r18_loop.Step((datetime)t0,r18_snap,error);
   AZClockCoverage r18_cov; AZError r18_cov_error; bool r18_cov_ok=r18_loop.ProducerCoverage(r18_cov,r18_cov_error);
   AZAssert(r18_step && r18_loop.ProducerConfigured() && !r18_loop.ProducerHasLease() && r18_loop.ProducerGap() && !r18_loop.OperatingPolicyJournalVerified(),"round18_restart_producer_restored_without_lease");
   AZAssert(r18_cov_ok && ArraySize(r18_cov.rows)==r18_retained_rows,"round18_restart_producer_coverage_preserved");
   // ============ ROUND18 Item 3 (d): services short-root fixture ============
   // The services fixture now runs under the 40-character short
   // root (CAZServiceProducer): the migrated Loop home must be
   // exactly the short-root owner directory (105 relative
   // characters) whose artifact destination fits the 258 bound on
   // this machine's resolved path, and the store must Configure
   // on it. The positive case fits only while the machine's
   // Common path is at most 60 units (reporting machine: 58),
   // exactly as for the Timer block; beyond that it refuses,
   // fail-closed, like any overlimit home. NOT RUN on Linux;
   // WINDOWS-PENDING. Straight-line asserts only.
   string r18d_short_home=""; bool r18d_short_dir=AZStorageDirectory("AZ03-T/"+AZ03_RUN_NONCE+"/",producer.binding,r18d_short_home,error);
   string r18d_short_resolved=""; bool r18d_short_res=r18d_short_dir && AZOperatingResolvedProofHome(r18d_short_home,r18d_short_resolved,error);
   CAZFileProofStore r18d_store_short; bool r18d_short_conf=r18d_short_res && r18d_store_short.Configure(r18d_short_home,error);
   AZAssert(StringLen(producer.home)==105 && r18d_short_dir && StringLen(r18d_short_home)==105 && producer.home==r18d_short_home && r18d_short_res && StringLen(r18d_short_resolved)+86<=258 && r18d_short_conf,"round18_item3_services_short_root_home_fits_bound");
   // Segment parsing (AZStorageRootFromHome) must recover BOTH
   // roots from their homes, and refuse a malformed home; the
   // old fixed-offset reconstruction recovered only the long
   // root. This is what makes the short-root migration safe for
   // Loop.Configure and Credentials.Load.
   string r18d_root_short=""; string r18d_root_long=""; string r18d_bad_root=""; AZError r18d_root_error;
   string r18d_long_home=""; bool r18d_long_dir=AZStorageDirectory("AZ03-Test/"+AZ03_RUN_NONCE+"/",producer.binding,r18d_long_home,error);
   bool r18d_root_ok=AZStorageRootFromHome(producer.home,r18d_root_short,r18d_root_error) && AZStorageRootFromHome(r18d_long_home,r18d_root_long,r18d_root_error);
   bool r18d_bad=!AZStorageRootFromHome(StringSubstr(producer.home,0,StringLen(producer.home)-1),r18d_bad_root,r18d_root_error);
   AZAssert(r18d_long_dir && StringLen(r18d_long_home)==108 && r18d_root_ok && r18d_root_short=="AZ03-T/"+AZ03_RUN_NONCE+"/" && r18d_root_long=="AZ03-Test/"+AZ03_RUN_NONCE+"/" && r18d_bad,"round18_item3_services_segment_root_parses_both_roots");
   // The long root is NOT deleted or loosened: its store
   // Configure accepts exactly when its destination fits the
   // bound, so on the reporting machine (259) this evaluates to
   // a refusal — the bound-consistency property, stated
   // machine-relatively rather than hard-coding one machine.
   string r18d_long_resolved=""; bool r18d_long_res=r18d_long_dir && AZOperatingResolvedProofHome(r18d_long_home,r18d_long_resolved,error);
   CAZFileProofStore r18d_store_long; bool r18d_long_conf=r18d_long_res && r18d_store_long.Configure(r18d_long_home,error);
   AZAssert(r18d_long_res && StringLen(r18d_long_resolved)==StringLen(r18d_short_resolved)+3 && r18d_long_conf==(StringLen(r18d_long_resolved)+86<=258),"round18_item3_services_long_root_bound_consistent");
   fake.scripted_body=AZRuntimeCalendarJson(); fake.scripted_headers="";
   AZAssert(loop.Step((datetime)(t0+2),snap,error) && loop.LastAction()=="calendar" && snap.calendar_status=="ready" && snap.service_instance==loop.ServiceInstance() && ArraySize(snap.coverage.rows)==1,"operating_loop_calendar_keeps_frame");
   requests=fake.requests;
   AZAssert(loop.Step((datetime)(t0+3),snap,error) && fake.requests==requests && loop.LastAction()=="idle","operating_loop_no_early_renewal");
   fake.scripted_body="{}"; fake.scripted_headers="Date: Tue, 06 Jan 2026 01:05:01 GMT\r\n";
   AZQuote bad=AZOperatingLoopQuote(producer.binding,t0+301); bad.bid=0; bad.ask=0; loop.SetBoundQuote(bad);
   AZAssert(loop.Step((datetime)(t0+301),snap,error) && loop.LastAction()=="clock","operating_loop_retry_first_sample");
   fake.scripted_headers="Date: Tue, 06 Jan 2026 01:05:02 GMT\r\n"; loop.SetBoundQuote(bad);
   AZAssert(loop.Step((datetime)(t0+302),snap,error) && loop.LastAction()=="clock" && snap.lease.expires_server==t0+601 && ArraySize(snap.coverage.rows)==1 && snap.proof_head.last_sequence==6,"operating_loop_failed_renewal_keeps_expiry");
   fake.scripted_headers="Date: Tue, 06 Jan 2026 01:06:02 GMT\r\n"; loop.SetBoundQuote(AZOperatingLoopQuote(producer.binding,t0+362));
   AZAssert(loop.Step((datetime)(t0+362),snap,error) && loop.LastAction()=="clock","operating_loop_retry_second_pair_first");
   fake.scripted_headers="Date: Tue, 06 Jan 2026 01:06:03 GMT\r\n"; loop.SetBoundQuote(AZOperatingLoopQuote(producer.binding,t0+363));
   AZAssert(loop.Step((datetime)(t0+363),snap,error) && loop.LastAction()=="clock" && ArraySize(snap.coverage.rows)==2 && snap.lease.sequence==2 && snap.lease.expires_server==t0+963 && snap.proof_head.last_sequence==12,"operating_loop_retry_renews");
   CAZServiceProducer producer2;
   AZAssert(AZOperatingLoopProvision(producer2,"9818",error),"operating_loop_failure_provisioned");
   CAZServiceLoop loop2;
   AZAssert(loop2.Configure(AZ_DELIVERY_DISABLED,GetPointer(fake),GetPointer(fake),GetPointer(fake),NULL,NULL,NULL,producer2.home,producer2.binding,error),"operating_loop_failure_configured");
   fake.scripted_body="{}"; fake.scripted_headers="Date: Tue, 06 Jan 2026 01:00:00 GMT\r\n";
   AZAssert(loop2.Step((datetime)t0,snap,error) && loop2.LastAction()=="clock","operating_loop_failure_first_sample");
   fake.scripted_headers="Date: Tue, 06 Jan 2026 01:00:01 GMT\r\n";
   AZAssert(loop2.Step((datetime)(t0+1),snap,error) && loop2.LastAction()=="clock" && snap.clock_status=="ready" && StringLen(snap.service_instance)==0 && !loop2.OperatingLeaseValid(),"operating_loop_no_quote_no_frame");
}
string AZServiceRuntimeCases()
{
   AZError error; AZHttpReply reply; AZCalendar calendar;
   const long t0=1767672000, utc0=1767661200;
   // C1: timezone-less row refused.
   reply.status=200; reply.body="[{\"title\":\"CPI\",\"country\":\"USD\",\"date\":\"2026-01-06T08:30:00\",\"impact\":\"High\"}]";
   AZAssert(!AZParseCalendar(reply,utc0,calendar,error) && error.code=="service_calendar_timezone","runtime_calendar_timezone_less_refused");
   // C2: row outside the current UTC week refused.
   reply.body="[{\"title\":\"Old\",\"country\":\"USD\",\"date\":\"2025-12-30T08:30:00+07:00\",\"impact\":\"High\"}]";
   AZAssert(!AZParseCalendar(reply,utc0,calendar,error) && error.code=="service_calendar_coverage","runtime_calendar_wrong_week_refused");
   // C3: malformed impact refused.
   reply.body="[{\"title\":\"CPI\",\"country\":\"USD\",\"date\":\"2026-01-06T08:30:00+07:00\",\"impact\":\"Extreme\"}]";
   AZAssert(!AZParseCalendar(reply,utc0,calendar,error) && error.code=="service_calendar_impact","runtime_calendar_impact_refused");
   // C4: malformed currency refused.
   reply.body="[{\"title\":\"CPI\",\"country\":\"US\",\"date\":\"2026-01-06T08:30:00+07:00\",\"impact\":\"High\"}]";
   AZAssert(!AZParseCalendar(reply,utc0,calendar,error) && error.code=="service_calendar_currency","runtime_calendar_currency_refused");
   // C5: empty export is unverified but distinguishable as "empty".
   reply.body="[]";
   AZAssert(!AZParseCalendar(reply,utc0,calendar,error) && error.code=="service_calendar_coverage" && calendar.status=="empty","runtime_calendar_empty_distinguished");
   // C6-C9: valid week; only USD High is published, window +/-2 minutes.
   reply.body=AZRuntimeCalendarJson();
   AZAssert(AZParseCalendar(reply,utc0,calendar,error) && calendar.verified && calendar.week_id=="ff-week-2026-01-05","runtime_calendar_valid_week");
   AZAssert(calendar.from_utc==1767571200 && calendar.until_utc==1768176000,"runtime_calendar_week_bounds");
   AZAssert(calendar.event_count==1 && ArraySize(calendar.events)==1,"runtime_calendar_usd_high_only");
   AZAssert(calendar.events[0].currency=="USD" && calendar.events[0].from_utc==1767662880 && calendar.events[0].until_utc==1767663120,"runtime_calendar_two_minute_window");
   // C10: verified week with no USD High row is a valid empty list.
   reply.body="[{\"title\":\"EUR\",\"country\":\"EUR\",\"date\":\"2026-01-07T09:00:00+07:00\",\"impact\":\"Medium\"}]";
   AZAssert(AZParseCalendar(reply,utc0,calendar,error) && calendar.verified && calendar.event_count==0 && ArraySize(calendar.events)==0,"runtime_calendar_empty_exclusion_valid");
   // C10b: USD High rows up to 120 s OUTSIDE the week are skipped, not
   // clamped into truncated in-week windows. The 06:59+07 row is 60 s
   // before Monday 00:00 UTC and the 07:01+07 row is 60 s after the
   // week end; the in-week EUR Medium row provides week coverage.
   reply.body="[{\"title\":\"EUR\",\"country\":\"EUR\",\"date\":\"2026-01-07T09:00:00+07:00\",\"impact\":\"Medium\"},"+
      "{\"title\":\"Before\",\"country\":\"USD\",\"date\":\"2026-01-05T06:59:00+07:00\",\"impact\":\"High\"},"+
      "{\"title\":\"After\",\"country\":\"USD\",\"date\":\"2026-01-12T07:01:00+07:00\",\"impact\":\"High\"}]";
   AZAssert(AZParseCalendar(reply,utc0,calendar,error) && calendar.verified && calendar.event_count==0 && ArraySize(calendar.events)==0,"runtime_calendar_outside_usd_high_skipped");
   // C11-C13: explicit-offset ISO parsing, including Z and refusal.
   long parsed=0;
   AZAssert(AZParseISOOffset("2026-01-06T08:30:00+07:00",parsed,error) && parsed==1767663000,"runtime_calendar_offset_plus");
   AZAssert(AZParseISOOffset("2026-01-06T01:30:00Z",parsed,error) && parsed==1767663000,"runtime_calendar_offset_zulu");
   AZAssert(!AZParseISOOffset("2026-01-06T01:30:00",parsed,error),"runtime_calendar_offset_missing_refused");
   // C14: UTC week Monday.
   AZAssert(AZCalendarWeekMonday(utc0)==1767571200,"runtime_calendar_week_monday");
   // Clock pure cases.
   long date_utc=0;
   AZAssert(AZParseHttpDate("Date: Tue, 06 Jan 2026 01:00:00 GMT\r\n",date_utc,error) && date_utc==utc0,"runtime_clock_date_valid");
   AZAssert(AZParseHttpDate("date: Tue, 06 Jan 2026 01:00:00 GMT\r\n",date_utc,error) && date_utc==utc0,"runtime_clock_date_lowercase_valid");
   AZAssert(AZParseHttpDate("dAtE: Tue, 06 Jan 2026 01:00:00 GMT\r\n",date_utc,error) && date_utc==utc0,"runtime_clock_date_mixedcase_valid");
   AZAssert(!AZParseHttpDate("X-Foo: bar\r\n",date_utc,error) && error.code=="service_clock_date","runtime_clock_date_missing");
   AZAssert(!AZParseHttpDate("Date: Tue, 06 Jan 2026 01:00:00 EST\r\n",date_utc,error) && error.code=="service_clock_date","runtime_clock_date_zone_refused");
   AZAssert(!AZParseHttpDate("X-Date: Tue, 06 Jan 2026 01:00:00 GMT\r\n",date_utc,error) && error.code=="service_clock_date","runtime_clock_date_substring_refused");
   AZClockSample http_sample; AZHttpReply clock_reply;
   clock_reply.status=204; clock_reply.headers="Date: Tue, 06 Jan 2026 01:00:00 GMT\r\n"; clock_reply.start_msc=0; clock_reply.end_msc=100;
   AZAssert(AZClockSampleFromReply("google_generate_204",t0,clock_reply,http_sample,error) && http_sample.reference_utc==utc0,"runtime_clock_google_204_accepted");
   AZAssert(!AZClockSampleFromReply("cloudflare_trace",t0,clock_reply,http_sample,error) && error.code=="service_clock_http","runtime_clock_cloudflare_204_refused");
   clock_reply.status=200;
   AZAssert(!AZClockSampleFromReply("untrusted",t0,clock_reply,http_sample,error) && error.code=="service_clock_source","runtime_clock_unknown_source_refused");
   AZClockSample samples[]; AZClockEvidence evidence;
   ArrayResize(samples,2);
   samples[0].source="cloudflare_trace"; samples[0].server_epoch=t0; samples[0].reference_utc=utc0; samples[0].local_msc=t0*1000; samples[0].reference_msc=utc0*1000; samples[0].duration_msc=100; samples[0].cached=true;
   samples[1].source="google_generate_204"; samples[1].server_epoch=t0; samples[1].reference_utc=utc0; samples[1].local_msc=t0*1000; samples[1].reference_msc=utc0*1000; samples[1].duration_msc=100; samples[1].cached=false;
   AZAssert(!AZValidateClock(samples,evidence,error) && error.code=="service_clock_cached","runtime_clock_cached_refused");
   samples[0].cached=false; samples[0].duration_msc=3001;
   AZAssert(!AZValidateClock(samples,evidence,error) && error.code=="service_clock_slow","runtime_clock_slow_refused");
   samples[0].duration_msc=100; ArrayResize(samples,1);
   AZAssert(!AZValidateClock(samples,evidence,error) && error.code=="service_clock_source","runtime_clock_single_source_refused");
   ArrayResize(samples,2);
   samples[1].source="google_generate_204"; samples[1].server_epoch=t0; samples[1].reference_utc=utc0+10; samples[1].local_msc=t0*1000; samples[1].reference_msc=(utc0+10)*1000; samples[1].duration_msc=100; samples[1].cached=false;
   AZAssert(!AZValidateClock(samples,evidence,error) && error.code=="service_clock_skew","runtime_clock_skew_refused");
   samples[1].reference_utc=utc0; samples[1].reference_msc=utc0*1000;
   samples[0].server_epoch=t0; samples[1].server_epoch=t0+1; samples[1].local_msc=(t0+1)*1000;
   AZClockMap wrong_map; wrong_map.id="wrong"; wrong_map.map_version="az03-clock-v1"; wrong_map.verified=true; wrong_map.offset_seconds=7200;
   wrong_map.evidence_id.present=true; wrong_map.evidence_id.value="fixture-clock-evidence";
   ArrayResize(wrong_map.rows,1);
   wrong_map.rows[0].server_from=t0-86400; wrong_map.rows[0].server_until=t0+259200; wrong_map.rows[0].utc_from=t0-86400-7200; wrong_map.rows[0].utc_until=t0+259200-7200;
   wrong_map.rows[0].offset_seconds=7200; wrong_map.rows[0].provenance="fixture"; wrong_map.rows[0].version="az03-clock-v1";
   AZAssert(!AZValidateClockAgainstMap(samples,wrong_map,evidence,error) && error.code=="service_clock_skew","runtime_clock_map_mismatch_refused");
   AZClockMap good_map; good_map.id="fixture-clock-map"; good_map.map_version="az03-clock-v1"; good_map.verified=true; good_map.offset_seconds=10800;
   good_map.evidence_id.present=true; good_map.evidence_id.value="fixture-clock-evidence";
   ArrayResize(good_map.rows,1);
   good_map.rows[0].server_from=t0-86400; good_map.rows[0].server_until=t0+259200; good_map.rows[0].utc_from=t0-86400-10800; good_map.rows[0].utc_until=t0+259200-10800;
   good_map.rows[0].offset_seconds=10800; good_map.rows[0].provenance="fixture"; good_map.rows[0].version="az03-clock-v1";
   AZAssert(AZValidateClockAgainstMap(samples,good_map,evidence,error) && evidence.verified,"runtime_clock_map_valid");
   AZAssert(evidence.observed_server==t0+1 && evidence.expires_server==t0+601,"runtime_clock_map_expiry");
   AZAssert(StringLen(evidence.proof_id)>0 && evidence.source_id=="cloudflare_trace+google_generate_204" && evidence.source_version=="az03-clock-v1","runtime_clock_map_proof");
   AZAssert(AZClockEvidenceExpiredServer(evidence,t0+601) && !AZClockEvidenceExpiredServer(evidence,t0+600),"runtime_clock_expiry_boundary");
   // Loop integration: real producer/outbox/credentials/telegram, fake HTTP.
   CAZServiceProducer producer;
   AZAssert(producer.Configure("9814",error),"runtime_loop_producer_configured");
   CAZCredentials credentials;
   AZAssert(AZServiceCredentials(producer.home,producer.binding,credentials,error),"runtime_loop_credentials");
   AZAssert(AZServiceWrite(producer.home+"az03-services.config","server=delivery-fixture\nlogin=1\nsymbol=NAS100\nmagic=9814\nconfig_id=cfg-v1\nconfig_version=1\n"),"runtime_loop_config_written");
   AZAssert(AZRuntimeWriteClockMap(producer.home,producer.binding,t0),"runtime_loop_clockmap_written");
   CAZOutbox box;
   AZAssert(box.Configure(producer.root,producer.binding,(datetime)t0,error),"runtime_loop_outbox_configured");
   CAZRuntimeTransport fake; CAZTelegram telegram;
   AZAssert(telegram.Configure(GetPointer(fake),GetPointer(credentials),GetPointer(box),producer.binding,error),"runtime_loop_telegram_configured");
   CAZServiceLoop loop;
   AZAssert(loop.Configure(AZ_DELIVERY_TELEGRAM,GetPointer(fake),GetPointer(fake),GetPointer(fake),GetPointer(credentials),GetPointer(box),GetPointer(telegram),producer.home,producer.binding,error),"runtime_loop_configured");
   AZAssert(!FileIsExist(producer.home+"service.status.json",FILE_COMMON) && !FileIsExist(producer.home+"service.status.json.commit",FILE_COMMON),"runtime_service_status_unavailable_before_publication");
   fake.scripted_status=200; fake.scripted_body="{}"; fake.scripted_error=""; fake.scripted_headers="Date: Tue, 06 Jan 2026 01:00:00 GMT\r\n";
   int requests=fake.requests; AZServiceSnapshot snap;
   AZAssert(loop.Step((datetime)t0,snap,error) && fake.requests==requests+1 && loop.LastAction()=="clock","runtime_loop_clock_sample_one");
   AZAssert(loop.Step((datetime)(t0+1),snap,error) && fake.requests==requests+2 && snap.clock_status=="ready" && snap.clock_proof_id!="" && snap.clock_observed_server==t0+1 && snap.clock_expires_server==t0+601,"runtime_loop_clock_validated");
   fake.scripted_body=AZRuntimeCalendarJson(); fake.scripted_headers="";
   AZAssert(loop.Step((datetime)(t0+2),snap,error) && fake.requests==requests+3 && loop.LastAction()=="calendar" && snap.calendar_status=="ready" && ArraySize(snap.calendar.events)==1,"runtime_loop_calendar_published");
   // Publish-on-change trace (B1 adjudication): Step t0 publishes
   // sequence 1 (first publication); Step t0+1 validates the clock and
   // publishes 2; Step t0+2 publishes the calendar and therefore 3.
   // PublishIfChanged runs at the end of every Step, so the calendar
   // Step cannot leave the sequence at 2.
   AZAssert(loop.Sequence()==3,"runtime_loop_sequence_three");
   CAZServiceInputs inputs; AZServiceSnapshot loaded;
   AZAssert(inputs.Configure(producer.home,producer.binding,error) && inputs.Load(loaded,error) && loaded.sequence==3 && loaded.calendar_status=="ready" && loaded.clock_status=="ready","runtime_loop_service_bin_loads");
   AZAssert(loaded.config_id=="cfg-v1" && loaded.config_version=="1","runtime_loop_service_bin_config");
   // Independent M1 monitor contract: read the actual producer bytes,
   // require the public filename, schema, same binding and positive
   // sequence; then verify the separately committed marker against them.
   string status_json,status_marker,status_digest,status_actual,clock_status,calendar_status;
   CAZServiceJson status_body,status_commit; long status_schema=0,status_sequence=0,marker_schema=0,marker_sequence=0;
   bool status_read=AZServiceRead(producer.home+"service.status.json",status_json);
   AZAssert(status_read && status_body.Parse(status_json) && status_body.Integer(0,"schema",status_schema) && status_schema==1 &&
      status_body.Integer(0,"sequence",status_sequence) && status_sequence==3 && AZServiceBindingJSONMatches(status_body,status_body.Find(0,"binding"),producer.binding) &&
      status_body.String(0,"clock_status",clock_status) && clock_status=="ready" && status_body.String(0,"calendar_status",calendar_status) && calendar_status=="ready","runtime_service_status_matches_monitor_contract");
   AZAssert(status_read && AZServiceRead(producer.home+"service.status.json.commit",status_marker) && status_commit.Parse(status_marker) &&
      status_commit.Only(0,"schema|sequence|sha256") && status_commit.Integer(0,"schema",marker_schema) && marker_schema==1 &&
      status_commit.Integer(0,"sequence",marker_sequence) && marker_sequence==3 && status_commit.String(0,"sha256",status_digest) &&
      AZServiceHash(status_json,status_actual) && status_digest==status_actual,"runtime_service_status_committed_digest_matches_bytes");
   AZAssert(AZServiceWrite(producer.home+"az03-services.config","server=delivery-fixture\nlogin=1\nsymbol=NAS100\nmagic=9814\nconfig_id=cfg-v2\nconfig_version=2\n"),"runtime_loop_config_rewritten");
   AZAssert(loop.ReloadConfig(error) && loop.ConfigId()=="cfg-v2" && loop.ConfigVersion()=="2","runtime_loop_config_reloaded");
   requests=fake.requests;
   // Step t0+3 makes no HTTP request (idle action) but still runs
   // PublishIfChanged, and the config change cfg-v1 -> cfg-v2 changes
   // the snapshot content, so it publishes sequence 4.
   AZAssert(loop.Step((datetime)(t0+3),snap,error) && fake.requests==requests && loop.Sequence()==4 && snap.config_id=="cfg-v2","runtime_loop_config_published");
   AZEvent urgent=AZServiceEvent(producer.binding,"runtime-urgent","blocked",t0+10);
   urgent.proof_basis="operational"; urgent.ticket=""; urgent.ticket_basis=""; urgent.position_id=""; urgent.order_id=""; urgent.deal_id="";
   AZAssert(producer.Publish(urgent,error),"runtime_loop_urgent_published");
   fake.scripted_body="{\"ok\":true,\"result\":{\"message_id\":55}}"; fake.scripted_headers="";
   requests=fake.requests; AZDelivery delivery;
   AZAssert(loop.Step((datetime)(t0+10),snap,error) && fake.requests==requests+1 && loop.LastAction()=="delivery","runtime_loop_delivery_step");
   AZAssert(box.Receipt("runtime-urgent",delivery) && delivery.status=="sent" && delivery.telegram_message_id=="55","runtime_loop_delivery_sent");
   AZEvent urgent2=AZServiceEvent(producer.binding,"runtime-urgent-2","blocked",t0+3602);
   urgent2.proof_basis="operational"; urgent2.ticket=""; urgent2.ticket_basis=""; urgent2.position_id=""; urgent2.order_id=""; urgent2.deal_id="";
   AZAssert(producer.Publish(urgent2,error),"runtime_loop_second_urgent_published");
   fake.scripted_headers="Date: Tue, 06 Jan 2026 02:00:02 GMT\r\n"; fake.scripted_body="{}";
   requests=fake.requests;
   AZAssert(loop.Step((datetime)(t0+3602),snap,error) && fake.requests==requests+1 && loop.LastAction()=="clock","runtime_loop_fair_clock_first");
   AZAssert(loop.Step((datetime)(t0+3603),snap,error) && fake.requests==requests+2 && loop.LastAction()=="clock","runtime_loop_fair_clock_second");
   fake.scripted_body=AZRuntimeCalendarJson(); fake.scripted_headers="";
   AZAssert(loop.Step((datetime)(t0+3604),snap,error) && fake.requests==requests+3 && loop.LastAction()=="calendar" && snap.calendar_status=="ready","runtime_loop_fair_calendar_next");
   AZAssert(loop.Step((datetime)(t0+3605),snap,error) && fake.requests==requests+3,"runtime_loop_fair_scan_wraps_without_extra_request");
   fake.scripted_body="{\"ok\":true,\"result\":{\"message_id\":56}}";
   AZAssert(loop.Step((datetime)(t0+3606),snap,error) && fake.requests==requests+4 && loop.LastAction()=="delivery","runtime_loop_fair_delivery_after_wrap");
   AZAssert(box.Receipt("runtime-urgent-2",delivery) && delivery.status=="sent" && delivery.telegram_message_id=="56","runtime_loop_fair_delivery_sent");
   CAZOutbox box2;
   AZAssert(box2.Configure(producer.root,producer.binding,(datetime)(t0+3607),error),"runtime_loop_restart_outbox");
   CAZCredentials credentials2;
   AZAssert(AZServiceCredentials(producer.home,producer.binding,credentials2,error),"runtime_loop_restart_credentials");
   CAZTelegram telegram2;
   AZAssert(telegram2.Configure(GetPointer(fake),GetPointer(credentials2),GetPointer(box2),producer.binding,error),"runtime_loop_restart_telegram");
   CAZServiceLoop loop2;
   AZAssert(loop2.Configure(AZ_DELIVERY_TELEGRAM,GetPointer(fake),GetPointer(fake),GetPointer(fake),GetPointer(credentials2),GetPointer(box2),GetPointer(telegram2),producer.home,producer.binding,error),"runtime_loop_restart_configured");
   AZAssert(loop2.Sequence()==loop.Sequence(),"runtime_loop_restart_sequence_preserved");
   requests=fake.requests;
   AZAssert(loop2.Step((datetime)(t0+3607),snap,error) && fake.requests==requests+1 && loop2.LastAction()=="calendar" && loop2.Sequence()==loop.Sequence(),"runtime_loop_restart_refetch_no_republish");
   // B2, validated-clock case, same home: a missing service.bin is
   // rebuilt from the checkpoint (same sequence, same digest), and a
   // corrupt service.bin is rebuilt the same way. Neither path resets
   // the sequence or republishes different content under it.
   AZAssert(FileDelete(producer.home+"service.bin",FILE_COMMON),"runtime_loop_restart_missing_bin_deleted");
   CAZOutbox box3;
   AZAssert(box3.Configure(producer.root,producer.binding,(datetime)(t0+3608),error),"runtime_loop_restart_missing_outbox");
   CAZCredentials credentials3;
   AZAssert(AZServiceCredentials(producer.home,producer.binding,credentials3,error),"runtime_loop_restart_missing_credentials");
   CAZTelegram telegram3;
   AZAssert(telegram3.Configure(GetPointer(fake),GetPointer(credentials3),GetPointer(box3),producer.binding,error),"runtime_loop_restart_missing_telegram");
   CAZServiceLoop loop3;
   AZAssert(loop3.Configure(AZ_DELIVERY_TELEGRAM,GetPointer(fake),GetPointer(fake),GetPointer(fake),GetPointer(credentials3),GetPointer(box3),GetPointer(telegram3),producer.home,producer.binding,error),"runtime_loop_restart_missing_bin_configured");
   AZAssert(loop3.Sequence()==loop.Sequence(),"runtime_loop_restart_missing_bin_sequence");
   AZAssert(inputs.Configure(producer.home,producer.binding,error) && inputs.Load(loaded,error) && loaded.sequence==loop.Sequence(),"runtime_loop_restart_missing_bin_loads");
   AZAssert(AZServiceWrite(producer.home+"service.bin","{corrupt"),"runtime_loop_restart_corrupt_bin_written");
   CAZOutbox box4;
   AZAssert(box4.Configure(producer.root,producer.binding,(datetime)(t0+3608),error),"runtime_loop_restart_corrupt_outbox");
   CAZCredentials credentials4;
   AZAssert(AZServiceCredentials(producer.home,producer.binding,credentials4,error),"runtime_loop_restart_corrupt_credentials");
   CAZTelegram telegram4;
   AZAssert(telegram4.Configure(GetPointer(fake),GetPointer(credentials4),GetPointer(box4),producer.binding,error),"runtime_loop_restart_corrupt_telegram");
   CAZServiceLoop loop4;
   AZAssert(loop4.Configure(AZ_DELIVERY_TELEGRAM,GetPointer(fake),GetPointer(fake),GetPointer(fake),GetPointer(credentials4),GetPointer(box4),GetPointer(telegram4),producer.home,producer.binding,error),"runtime_loop_restart_corrupt_bin_configured");
   AZAssert(loop4.Sequence()==loop.Sequence(),"runtime_loop_restart_corrupt_bin_sequence");
   AZAssert(inputs.Configure(producer.home,producer.binding,error) && inputs.Load(loaded,error) && loaded.sequence==loop.Sequence(),"runtime_loop_restart_corrupt_bin_loads");
   loop.RequestStop(); requests=fake.requests;
   AZAssert(loop.Step((datetime)(t0+3608),snap,error) && fake.requests==requests && loop.LastAction()=="stopped","runtime_loop_stop_between_calls");
   // B2, unvalidated-clock case, fresh home: after a single clock
   // sample (Step t0) the loop has published sequence 1 with the
   // provisioned map attached to the snapshot, but no clock validation
   // has happened yet, so the checkpoint's evidence map digest is
   // empty. A missing or corrupt service.bin must still rebuild from
   // that checkpoint, and a substituted map must fail closed.
   CAZServiceProducer producer2;
   AZAssert(producer2.Configure("9815",error),"runtime_loop_unvalidated_producer_configured");
   CAZCredentials credentials5;
   AZAssert(AZServiceCredentials(producer2.home,producer2.binding,credentials5,error),"runtime_loop_unvalidated_credentials");
   AZAssert(AZServiceWrite(producer2.home+"az03-services.config","server=delivery-fixture\nlogin=1\nsymbol=NAS100\nmagic=9815\nconfig_id=cfg-v1\nconfig_version=1\n"),"runtime_loop_unvalidated_config_written");
   AZAssert(AZRuntimeWriteClockMap(producer2.home,producer2.binding,t0),"runtime_loop_unvalidated_clockmap_written");
   CAZOutbox box5;
   AZAssert(box5.Configure(producer2.root,producer2.binding,(datetime)t0,error),"runtime_loop_unvalidated_outbox_configured");
   CAZTelegram telegram5;
   AZAssert(telegram5.Configure(GetPointer(fake),GetPointer(credentials5),GetPointer(box5),producer2.binding,error),"runtime_loop_unvalidated_telegram_configured");
   CAZServiceLoop loop5;
   AZAssert(loop5.Configure(AZ_DELIVERY_TELEGRAM,GetPointer(fake),GetPointer(fake),GetPointer(fake),GetPointer(credentials5),GetPointer(box5),GetPointer(telegram5),producer2.home,producer2.binding,error),"runtime_loop_unvalidated_configured");
   fake.scripted_status=200; fake.scripted_body="{}"; fake.scripted_error=""; fake.scripted_headers="Date: Tue, 06 Jan 2026 01:00:00 GMT\r\n";
   AZAssert(loop5.Step((datetime)t0,snap,error) && loop5.LastAction()=="clock" && loop5.Sequence()==1,"runtime_loop_unvalidated_first_publication");
   CAZServiceInputs inputs2; AZServiceSnapshot loaded2;
   AZAssert(inputs2.Configure(producer2.home,producer2.binding,error) && inputs2.Load(loaded2,error) && loaded2.sequence==1 && loaded2.clock.id=="fixture-clock-map","runtime_loop_unvalidated_bin_carries_map");
   AZAssert(FileDelete(producer2.home+"service.bin",FILE_COMMON),"runtime_loop_unvalidated_missing_bin_deleted");
   CAZOutbox box6;
   AZAssert(box6.Configure(producer2.root,producer2.binding,(datetime)t0,error),"runtime_loop_unvalidated_missing_outbox");
   CAZCredentials credentials6;
   AZAssert(AZServiceCredentials(producer2.home,producer2.binding,credentials6,error),"runtime_loop_unvalidated_missing_credentials");
   CAZTelegram telegram6;
   AZAssert(telegram6.Configure(GetPointer(fake),GetPointer(credentials6),GetPointer(box6),producer2.binding,error),"runtime_loop_unvalidated_missing_telegram");
   CAZServiceLoop loop6;
   AZAssert(loop6.Configure(AZ_DELIVERY_TELEGRAM,GetPointer(fake),GetPointer(fake),GetPointer(fake),GetPointer(credentials6),GetPointer(box6),GetPointer(telegram6),producer2.home,producer2.binding,error),"runtime_loop_unvalidated_missing_bin_configured");
   AZAssert(loop6.Sequence()==1,"runtime_loop_unvalidated_missing_bin_sequence");
   AZAssert(inputs2.Configure(producer2.home,producer2.binding,error) && inputs2.Load(loaded2,error) && loaded2.sequence==1 && loaded2.clock.id=="fixture-clock-map","runtime_loop_unvalidated_missing_bin_loads");
   AZAssert(AZServiceWrite(producer2.home+"service.bin","{corrupt"),"runtime_loop_unvalidated_corrupt_bin_written");
   CAZOutbox box7;
   AZAssert(box7.Configure(producer2.root,producer2.binding,(datetime)t0,error),"runtime_loop_unvalidated_corrupt_outbox");
   CAZCredentials credentials7;
   AZAssert(AZServiceCredentials(producer2.home,producer2.binding,credentials7,error),"runtime_loop_unvalidated_corrupt_credentials");
   CAZTelegram telegram7;
   AZAssert(telegram7.Configure(GetPointer(fake),GetPointer(credentials7),GetPointer(box7),producer2.binding,error),"runtime_loop_unvalidated_corrupt_telegram");
   CAZServiceLoop loop7;
   AZAssert(loop7.Configure(AZ_DELIVERY_TELEGRAM,GetPointer(fake),GetPointer(fake),GetPointer(fake),GetPointer(credentials7),GetPointer(box7),GetPointer(telegram7),producer2.home,producer2.binding,error),"runtime_loop_unvalidated_corrupt_bin_configured");
   AZAssert(loop7.Sequence()==1,"runtime_loop_unvalidated_corrupt_bin_sequence");
   AZAssert(inputs2.Configure(producer2.home,producer2.binding,error) && inputs2.Load(loaded2,error) && loaded2.sequence==1 && loaded2.clock.id=="fixture-clock-map","runtime_loop_unvalidated_corrupt_bin_loads");
   AZAssert(AZRuntimeWriteClockMapWith(producer2.home,producer2.binding,t0,7200,"substituted-clock-map"),"runtime_loop_substituted_clockmap_written");
   AZAssert(FileDelete(producer2.home+"service.bin",FILE_COMMON),"runtime_loop_substituted_missing_bin_deleted");
   CAZOutbox box8;
   AZAssert(box8.Configure(producer2.root,producer2.binding,(datetime)t0,error),"runtime_loop_substituted_outbox");
   CAZCredentials credentials8;
   AZAssert(AZServiceCredentials(producer2.home,producer2.binding,credentials8,error),"runtime_loop_substituted_credentials");
   CAZTelegram telegram8;
   AZAssert(telegram8.Configure(GetPointer(fake),GetPointer(credentials8),GetPointer(box8),producer2.binding,error),"runtime_loop_substituted_telegram");
   CAZServiceLoop loop8;
   AZAssert(!loop8.Configure(AZ_DELIVERY_TELEGRAM,GetPointer(fake),GetPointer(fake),GetPointer(fake),GetPointer(credentials8),GetPointer(box8),GetPointer(telegram8),producer2.home,producer2.binding,error) && error.code=="service_state_recovery","runtime_loop_substituted_map_fails_closed");
   // I1, credential reload in Step's config block, fresh home: the loop
   // validates clock (t0, t0+1) and calendar (t0+2), the credentials
   // file is then rotated on disk, and the Step at t0+301 reloads the
   // rotated credentials in its config block (file I/O only, before
   // the clock sample that Step performs). The delivery at t0+303
   // must then use the rotated token in its Telegram endpoint.
   CAZServiceProducer producer3;
   AZAssert(producer3.Configure("9816",error),"runtime_loop_rotation_producer_configured");
   CAZCredentials credentials9;
   AZAssert(AZServiceCredentials(producer3.home,producer3.binding,credentials9,error),"runtime_loop_rotation_credentials");
   AZAssert(AZServiceWrite(producer3.home+"az03-services.config","server=delivery-fixture\nlogin=1\nsymbol=NAS100\nmagic=9816\nconfig_id=cfg-v1\nconfig_version=1\n"),"runtime_loop_rotation_config_written");
   AZAssert(AZRuntimeWriteClockMap(producer3.home,producer3.binding,t0),"runtime_loop_rotation_clockmap_written");
   CAZOutbox box9;
   AZAssert(box9.Configure(producer3.root,producer3.binding,(datetime)t0,error),"runtime_loop_rotation_outbox_configured");
   CAZTelegram telegram9;
   AZAssert(telegram9.Configure(GetPointer(fake),GetPointer(credentials9),GetPointer(box9),producer3.binding,error),"runtime_loop_rotation_telegram_configured");
   CAZServiceLoop loop9;
   AZAssert(loop9.Configure(AZ_DELIVERY_TELEGRAM,GetPointer(fake),GetPointer(fake),GetPointer(fake),GetPointer(credentials9),GetPointer(box9),GetPointer(telegram9),producer3.home,producer3.binding,error),"runtime_loop_rotation_configured");
   fake.scripted_status=200; fake.scripted_body="{}"; fake.scripted_error=""; fake.scripted_headers="Date: Tue, 06 Jan 2026 01:00:00 GMT\r\n";
   AZAssert(loop9.Step((datetime)t0,snap,error) && loop9.LastAction()=="clock" && loop9.Sequence()==1,"runtime_loop_rotation_clock_sample_one");
   AZAssert(loop9.Step((datetime)(t0+1),snap,error) && loop9.LastAction()=="clock" && snap.clock_status=="ready" && loop9.Sequence()==2,"runtime_loop_rotation_clock_validated");
   fake.scripted_body=AZRuntimeCalendarJson(); fake.scripted_headers="";
   AZAssert(loop9.Step((datetime)(t0+2),snap,error) && loop9.LastAction()=="calendar" && snap.calendar_status=="ready" && loop9.Sequence()==3,"runtime_loop_rotation_calendar_published");
   AZAssert(AZServiceWrite(producer3.home+"az03-services.credentials","server=delivery-fixture\nlogin=1\nsymbol=NAS100\nmagic=9816\nbot_username=fixture\nchat_ref=84\ntoken=456:ROTATED\n"),"runtime_loop_rotation_credentials_written");
   fake.scripted_body="{}"; fake.scripted_headers="Date: Tue, 06 Jan 2026 01:05:01 GMT\r\n";
   AZAssert(loop9.Step((datetime)(t0+301),snap,error) && loop9.LastAction()=="clock" && loop9.Sequence()==3,"runtime_loop_rotation_reload_no_republish");
   AZEvent urgent3=AZServiceEvent(producer3.binding,"runtime-rotation-urgent","blocked",t0+302);
   urgent3.proof_basis="operational"; urgent3.ticket=""; urgent3.ticket_basis=""; urgent3.position_id=""; urgent3.order_id=""; urgent3.deal_id="";
   AZAssert(producer3.Publish(urgent3,error),"runtime_loop_rotation_urgent_published");
   fake.scripted_headers="Date: Tue, 06 Jan 2026 01:05:02 GMT\r\n";
   AZAssert(loop9.Step((datetime)(t0+302),snap,error) && loop9.LastAction()=="clock" && loop9.Sequence()==4,"runtime_loop_rotation_clock_revalidated");
   // The t0+302 probe already advanced the outbox scan past the urgent
   // event, so t0+303 is the documented one-iteration scan wrap (idle,
   // no request) and the delivery itself lands at t0+304.
   AZAssert(loop9.Step((datetime)(t0+303),snap,error) && loop9.LastAction()=="idle" && loop9.Sequence()==4,"runtime_loop_rotation_scan_wrap_idle");
   fake.scripted_body="{\"ok\":true,\"result\":{\"message_id\":57}}"; fake.scripted_headers="";
   AZAssert(loop9.Step((datetime)(t0+304),snap,error) && loop9.LastAction()=="delivery" && StringFind(fake.last_endpoint,"456:ROTATED")>=0,"runtime_loop_rotation_delivery_uses_rotated_token");
   AZAssert(box9.Receipt("runtime-rotation-urgent",delivery) && delivery.status=="sent" && delivery.telegram_message_id=="57","runtime_loop_rotation_delivery_sent");
   // M5: a stray space in config_id and DEL (127) in config_version are
   // both refused by ParseConfig, and the last-good config is kept.
   AZAssert(AZServiceWrite(producer.home+"az03-services.config","server=delivery-fixture\nlogin=1\nsymbol=NAS100\nmagic=9814\nconfig_id=cfg v2\nconfig_version=2\n") && !loop.ReloadConfig(error) && loop.ConfigId()=="cfg-v2","runtime_loop_config_id_space_refused");
   AZAssert(AZServiceWrite(producer.home+"az03-services.config","server=delivery-fixture\nlogin=1\nsymbol=NAS100\nmagic=9814\nconfig_id=cfg-v2\nconfig_version=2"+ShortToString(127)+"\n") && !loop.ReloadConfig(error) && loop.ConfigVersion()=="2","runtime_loop_config_version_del_refused");
   AZOperatingServiceRuntimeCases();
   AZOperatingLoopCases();
   return "\"s3_runtime\":{\"calendar\":true,\"clock\":true,\"loop\":true,\"fair\":true}";
}
#endif
