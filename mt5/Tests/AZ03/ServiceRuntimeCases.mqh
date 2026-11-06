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
// ROUND20 Item 1 live fake observation source (no asserts inside):
// quotes carry FIXED Section C server times (1767671995..1998,
// offset 10800, dates 00:59:56/57 GMT) but LIVE uptimes from
// GetTickCount64(). The pair fit checks use uptime DIFFERENCES
// and server/date absolutes, so a live pair passes exactly like
// the scripted Section C pair as long as the two Steps run
// promptly (the same 3000 ms freshness class as the existing
// Timer block). A scripted-uptime source cannot be used here:
// Loop marker started uptime and request expiry are live
// GetTickCount64(), so scripted small uptimes would fail
// freshness (pair before marker) or expiry on sight.
class CAZR20CandSource : public IAZClockObservationSource
{
public:
   long q_server[16]; int q_count; int q_index;
   CAZR20CandSource() { q_count=0; q_index=0; }
   void AddQuote(const long server) { q_server[q_count]=server; q_count++; }
   virtual bool Quote(const AZBinding &binding,AZClockQuoteProof &quote,AZError &error) override
   {
      AZClockQuoteProof out; quote=out;
      if(binding.symbol!="NAS100") return AZFail(error,"operating_source_binding","fake candidate source symbol mismatch");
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
// ROUND20 Item 1 live fake transport (no asserts inside): one
// fixed Date header / body / status per instance (cloudflare
// 200 00:59:56, google 204 00:59:57), with request start=end=live
// uptime. A zero-duration request is enclosed by its bracketing
// quotes (before <= start, end <= after) for any prompt pair.
class CAZR20CandTransport : public IAZHttp
{
public:
   int t_status; string t_headers; string t_body;
   CAZR20CandTransport() { t_status=200; t_headers=""; t_body=""; }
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
// ROUND20 Item 1 candidate home (no asserts inside): config file,
// clock map and challenge file, but NO clock-policy.bin and NO
// proof head — the initial-ceremony home a candidate pair must
// start from. The staged policy is UNCONFIRMED (candidate), bound
// to the provisioned map digest and to config cfg-cand/1.
// ROUND23 Item 1: the magic is a parameter, and every candidate
// case passes its own magic (positive 9821, negatives 9841-9844).
// The magic is part of the binding, and the owner directory is
// root + SHA256(server, login, symbol, magic), so distinct magics
// give distinct homes. Sharing one magic across cases broke every
// negative: Configure (ServiceDeliveryCases.mqh:38) short-circuits
// at m_owner.Acquire BEFORE Journal::Configure/Create: owner.bin
// still stands ACTIVE, since the helper producer's destructor only
// closes the handle and never releases, so Ownership.mqh:156-159
// returns ownership_reconciliation_required, so provisioning failed
// before any refusal was exercised; journal_create (Journal.mqh:207) is only the second barrier, and a fresh magic clears both. The config magic below always matches the binding
// magic, and every other field (config id/version, map, policy,
// challenge) is identical across cases.
bool AZR20CandidateHome(const string magic,string &home,AZBinding &binding,AZClockMap &map,AZClockLeasePolicy &policy,AZClockChallenge &challenge,AZError &error)
{
   CAZServiceProducer producer;
   if(!producer.Configure(magic,error)) return false;
   if(!AZServiceWrite(producer.home+"az03-services.config","server=delivery-fixture\nlogin=1\nsymbol=NAS100\nmagic="+magic+"\nconfig_id=cfg-cand\nconfig_version=1\n")) return false;
   if(!AZRuntimeWriteClockMap(producer.home,producer.binding,1767672000)) return false;
   uchar map_payload[]; AZClockMap clockmap; string map_digest="";
   if(!AZReadCommittedBinary(producer.home+"clockmap.bin","az03-clockmap-v1",map_payload,error)) return false;
   CAZBinaryIO mio; mio.Decode(map_payload);
   if(!AZStateCodeAZClockMap(mio,clockmap) || !mio.End() || !AZClockMapDigest(clockmap,map_digest,error)) return false;
   AZClockLeasePolicy pol; pol.binding=producer.binding; pol.id="policy-cand"; pol.config_id="cfg-cand"; pol.config_version="1";
   pol.build_hash=AZOperatingRuntimeHex("a"); pol.reference_hash=AZOperatingRuntimeHex("b"); pol.historical_digest=map_digest;
   pol.generation=1; pol.offset_seconds=10800; pol.max_lease_seconds=600; pol.renew_seconds=300; pol.max_observation_gap_msc=3000; pol.confirmed=false;
   AZClockChallenge ch; ch.binding=producer.binding; ch.owner_generation=1; ch.consumer_instance="ea-cand"; ch.nonce="nonce-cand"; ch.issued_uptime_msc=1000;
   if(!AZPublishClockChallenge(producer.home,ch,error)) return false;
   home=producer.home; binding=producer.binding; map=clockmap; policy=pol; challenge=ch; return true;
}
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
// ROUND20 Item 2 (D3) services-local scripted fakes (no asserts
// inside): a scripted observation source and a windowed transport
// mirroring the integration fakes, so the restart helper can drive
// a per-request pair with request windows enclosed by the
// bracketing quotes. The shared services fake transport cannot
// script windows (it hardcodes start 0 / end 1), which is one of
// the reasons the legacy stream below could never replay.
class CAZR18PairSource : public IAZClockObservationSource
{
public:
   string fake_symbol;
   long q_server[2048]; long q_uptime[2048]; int q_count; int q_index; long last_uptime;
   CAZR18PairSource() { fake_symbol="NAS100"; q_count=0; q_index=0; last_uptime=0; }
   void AddQuote(const long server,const long uptime) { q_server[q_count]=server; q_uptime[q_count]=uptime; q_count++; }
   virtual bool Quote(const AZBinding &binding,AZClockQuoteProof &quote,AZError &error) override
   {
      AZClockQuoteProof out; quote=out;
      if(binding.symbol!=fake_symbol) return AZFail(error,"operating_source_binding","fake source symbol mismatch");
      int i=q_index<q_count ? q_index : q_count-1; if(q_count==0) return AZFail(error,"operating_source_tick","fake source quote queue empty");
      if(q_index<q_count) q_index++;
      out.symbol=binding.symbol; out.server_msc=q_server[i]; out.observed_uptime_msc=q_uptime[i]; out.active_lease_record=0; out.bid=999; out.ask=1000;
      last_uptime=q_uptime[i]; quote=out; return true;
   }
   virtual long UptimeMsc() override { return last_uptime; }
   virtual bool ProcessMarker(AZClockProcessMarker &marker,AZError &error) override
   {
      return AZFail(error,"operating_source_marker","pair source carries no process marker");
   }
};
class CAZR18PairTransport : public IAZHttp
{
public:
   string replace_home; AZClockChallenge replacement;
   int r_status[64]; string r_headers[64]; string r_body[64]; long r_start[64]; long r_end[64]; int r_count; int r_index; int requests;
   CAZR18PairTransport() { r_count=0; r_index=0; requests=0; replace_home=""; }
   void AddReply(const int status,const string headers,const string body,const long start,const long end)
   {
      r_status[r_count]=status; r_headers[r_count]=headers; r_body[r_count]=body; r_start[r_count]=start; r_end[r_count]=end; r_count++;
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
      if(StringLen(replace_home)>0)
      {
         string target=replace_home; replace_home="";
         if(!AZPublishClockChallenge(target,replacement,error)) return false;
      }
      return true;
   }
};
// ROUND20 Item 2 (D3) helper (no asserts inside): provision a fresh
// standalone home and drive one PER-REQUEST operating pair through
// it (CAZClockProducer pair + seed + step, 3 batches), returning
// the home, binding and retained row count. The local producer (and
// with it its journal session, which denies deletion while held)
// is destroyed on return, so the caller may delete journal.bin to
// obtain a journal-absent standalone home for the restart test.
// The legacy Loop pair is NOT used here: its single-batch stream
// carries legacy-minted lease proof (Step-epoch sample digests, a
// 2-value quote digest, MathMin observed UTC) that the current
// per-request cursor refuses at the http fold (the shared fake
// transport's hardcoded 0/1 request windows can never be bracketed
// by real-uptime quotes) and at the lease fold (digest and anchor
// mismatch by construction) -- so a legacy home can never restore
// under the current gates, and the gates are NOT loosened for it.
// The per-request stream is exactly what the cursor accepts, so the
// restart restore replays the exact retained records. Policy and
// map are decoded back from the provision files (never rebuilt by
// hand), so the restart loop's policy reload sees the provision
// policy byte-for-byte and the lineage id matches.
bool AZRound18RestartHome(string &home,AZBinding &binding,long &rows,AZError &error,const string magic="9819")
{
   CAZServiceProducer producer2;
   if(!AZOperatingLoopProvision(producer2,magic,error)) return false;
   uchar map_payload[]; AZClockMap clockmap; string map_digest="";
   if(!AZReadCommittedBinary(producer2.home+"clockmap.bin","az03-clockmap-v1",map_payload,error)) return false;
   CAZBinaryIO mio; mio.Decode(map_payload);
   if(!AZStateCodeAZClockMap(mio,clockmap) || !mio.End() || !AZClockMapDigest(clockmap,map_digest,error)) return false;
   uchar pol_payload[]; AZClockLeasePolicy policy;
   if(!AZReadCommittedBinary(producer2.home+"clock-policy.bin","az03-clock-policy-v1",pol_payload,error)) return false;
   CAZBinaryIO pio; pio.Decode(pol_payload);
   if(!AZOperatingCodeAZClockLeasePolicy(pio,policy) || !pio.End()) return false;
   AZClockChallenge challenge;
   if(!AZReadClockChallenge(producer2.home,challenge,error)) return false;
   CAZFileProofStore store; CAZClockProofWriter writer;
   if(!store.Configure(producer2.home,error) || !writer.Configure(store,producer2.home,producer2.binding,error)) return false;
   AZClockLineage lineages[];
   if(!writer.Begin(lineages,error)) return false;
   CAZR18PairSource source; CAZR18PairTransport cloudflare,google;
   source.AddQuote(1767671995900,9950); source.AddQuote(1767671996100,10150);
   source.AddQuote(1767671996900,10950); source.AddQuote(1767671998450,12500);
   source.AddQuote(1767671999000,13500); source.AddQuote(1767672000000,14500);
   cloudflare.AddReply(200,"Date: Tue, 06 Jan 2026 00:59:56 GMT\r\n","trace-body",10000,10100);
   google.AddReply(204,"Date: Tue, 06 Jan 2026 00:59:57 GMT\r\n","",11000,11100);
   CAZClockProducer producer;
   if(!producer.Configure(producer2.binding,policy,clockmap,"svc-r18",challenge,writer,GetPointer(source),GetPointer(cloudflare),GetPointer(google),error)) return false;
   int stage=0; bool pair1=producer.PairStep(false,stage,error); int stage1=stage;
   bool pair2=pair1 && producer.PairStep(false,stage,error);
   if(!pair1 || stage1!=0 || !pair2 || stage!=1) return false;
   AZClockLease lease; bool have_lease=producer.Lease(lease);
   if(!have_lease || lease.observed_utc!=1767661198 || lease.observed_server!=1767671998 || lease.pair_uptime_msc!=12500 || lease.consumer_instance!=challenge.consumer_instance || lease.challenge_nonce!=challenge.nonce) return false;
   bool stepped=false; bool seed_ok=producer.PollFromSource(stepped,error); bool seed_stepped=stepped;
   bool step_ok=seed_ok && producer.PollFromSource(stepped,error);
   if(!seed_ok || seed_stepped || !step_ok || !stepped) return false;
   AZClockCoverage coverage; bool cov_ok=producer.Coverage(coverage,error);
   AZClockProofHead head; bool head_ok=cov_ok && producer.Head(head);
   if(!head_ok || ArraySize(coverage.rows)!=1 || head.last_sequence!=10) return false;
   home=producer2.home; binding=producer2.binding; rows=ArraySize(coverage.rows);
   return true;
}
// ROUND20 Item 2 FIX (I2) helper (no asserts inside): provision a
// fresh home and drive ONE legacy Loop pair through it -- the
// production TryOperatingAcquire minting path (Loop Step sample
// flow, single 6-record batch: quote, http, http, lease, quote,
// step), returning the home, binding and retained row count. The
// minting loop and its producer (and with it its journal session,
// which denies deletion while held) are destroyed on return, so
// the caller may delete journal.bin and obtain a journal-absent
// standalone home for the restart test. The legacy stream is
// expected NOT to restore under the current per-request cursor
// (see the restart assert below); the gates are NOT loosened.
// Magic 9836 is unused elsewhere in these cases, so this home
// cannot collide with the 9817/9818/9819/9821 homes.
bool AZRound20LegacyRestartHome(string &home,AZBinding &binding,long &rows,AZError &error)
{
   CAZServiceProducer producer;
   if(!AZOperatingLoopProvision(producer,"9836",error)) return false;
   CAZRuntimeTransport fake; CAZServiceLoop loop;
   if(!loop.Configure(AZ_DELIVERY_DISABLED,GetPointer(fake),GetPointer(fake),GetPointer(fake),NULL,NULL,NULL,producer.home,producer.binding,error)) return false;
   const long t0=1767672000, utc0=1767661200;
   AZServiceSnapshot snap; int requests;
   fake.scripted_status=200; fake.scripted_body="{}"; fake.scripted_error=""; fake.scripted_headers="Date: Tue, 06 Jan 2026 01:00:00 GMT\r\n";
   loop.SetBoundQuote(AZOperatingLoopQuote(producer.binding,t0)); requests=fake.requests;
   if(!loop.Step((datetime)t0,snap,error) || fake.requests!=requests+1 || loop.LastAction()!="clock" || StringLen(snap.service_instance)!=0) return false;
   fake.scripted_headers="Date: Tue, 06 Jan 2026 01:00:01 GMT\r\n";
   loop.SetBoundQuote(AZOperatingLoopQuote(producer.binding,t0+1)); requests=fake.requests;
   if(!loop.Step((datetime)(t0+1),snap,error) || fake.requests!=requests+1 || loop.LastAction()!="clock" || snap.service_instance!=loop.ServiceInstance() || snap.lease.id!="az03-clock-lease-"+IntegerToString(utc0)+"-policy-1" || ArraySize(snap.coverage.rows)!=1 || snap.proof_head.last_sequence!=6 || !loop.OperatingLeaseValid()) return false;
   home=producer.home; binding=producer.binding; rows=ArraySize(snap.coverage.rows);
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
   // Real observation-source path: a restored producer must publish its
   // newly acquired lease under the same frozen challenge, then publish
   // advancing coverage. Merely writing proof batches is insufficient.
   string r35_home=""; AZBinding r35_binding; long r35_rows=0;
   bool r35_ready=AZRound18RestartHome(r35_home,r35_binding,r35_rows,error,"9840") && FileDelete(r35_home+"journal.bin",FILE_COMMON);
   CAZR18PairSource r35_source; CAZR18PairTransport r35_cf,r35_go;
   r35_source.AddQuote(1767672095900,19950); r35_source.AddQuote(1767672096100,20150);
   r35_source.AddQuote(1767672096900,20950); r35_source.AddQuote(1767672098450,22500);
   r35_source.AddQuote(1767672099000,23500); r35_source.AddQuote(1767672099005,23550); r35_source.AddQuote(1767672100000,24500);
   r35_cf.AddReply(200,"Date: Tue, 06 Jan 2026 01:01:36 GMT\r\n","trace-body",20000,20100);
   r35_go.AddReply(204,"Date: Tue, 06 Jan 2026 01:01:37 GMT\r\n","",21000,21100);
   CAZServiceLoop r35_loop; AZServiceSnapshot r35_snap;
   r35_ready=r35_ready && r35_loop.Configure(AZ_DELIVERY_DISABLED,GetPointer(r35_cf),GetPointer(r35_go),GetPointer(fake),NULL,NULL,NULL,r35_home,r35_binding,GetPointer(r35_source),error);
   bool r35_first=r35_ready && r35_loop.Step((datetime)(t0+96),r35_snap,error);
   AZAssert(r35_first && r35_loop.ProducerConfigured() && !r35_loop.ProducerHasLease() && StringLen(r35_snap.service_instance)==0,"producer_loop_first_request_grants_no_frame");
   bool r35_second=r35_first && r35_loop.Step((datetime)(t0+98),r35_snap,error);
   AZAssert(r35_second && r35_loop.ProducerHasLease() && r35_loop.OperatingLeaseValid() && r35_snap.service_instance==r35_loop.ServiceInstance() && r35_snap.consumer_instance=="ea-test" && r35_snap.challenge_nonce=="nonce-test" && r35_snap.lease.consumer_instance==r35_snap.consumer_instance && r35_snap.lease.challenge_nonce==r35_snap.challenge_nonce && r35_snap.clock_status=="ready","producer_loop_pair_publishes_frozen_challenge_frame");
   bool r35_seed=r35_second && r35_loop.Step((datetime)(t0+99),r35_snap,error);
   long r37_pair_time=r35_snap.pair_uptime_msc;
   long r37_seed_head=r35_snap.proof_head.last_sequence;
   bool r37_same_second=r35_seed && r35_loop.Step((datetime)(t0+99),r35_snap,error);
   AZAssert(r37_same_second && r35_snap.produced_uptime_msc==23550 && r35_snap.pair_uptime_msc==r37_pair_time && r35_snap.proof_head.last_sequence==r37_seed_head+1 && ArraySize(r35_snap.coverage.rows)==1,"restart_quote_only_poll_publishes_fresh_proof_without_coverage");
   bool r35_advance=r35_seed && r35_loop.Step((datetime)(t0+100),r35_snap,error);
   CAZServiceInputs r35_inputs; AZServiceSnapshot r35_loaded;
   bool r35_load=r35_advance && r35_inputs.Configure(r35_home,r35_binding,error) && r35_inputs.LoadOperating(r35_loaded,error);
   AZAssert(r35_load && r35_loaded.service_instance==r35_loop.ServiceInstance() && r35_loaded.consumer_instance=="ea-test" && r35_loaded.challenge_nonce=="nonce-test" && ArraySize(r35_loaded.coverage.rows)==2 && r35_loaded.proof_head.last_sequence>10,"producer_loop_advancing_coverage_reaches_service_bin");
   // EA restart while the service stays running: no old lease may be
   // relabelled. Restore the retained prefix, pair under the new challenge,
   // then seed after the outage without manufacturing coverage across it.
   AZClockChallenge r37_challenge; ZeroMemory(r37_challenge);
   r37_challenge.binding=r35_binding; r37_challenge.owner_generation=2;
   r37_challenge.consumer_instance="ea-restarted"; r37_challenge.nonce="nonce-restarted"; r37_challenge.issued_uptime_msc=25000;
   bool r37_published=AZPublishClockChallenge(r35_home,r37_challenge,error);
   AZAssert(r37_published,"restart_new_ea_challenge_committed");
   long r37_old_head=r35_loaded.proof_head.last_sequence;
   string r37_instance=r35_loop.ServiceInstance();
   int r37_cf_before=r35_cf.requests, r37_go_before=r35_go.requests;
   r35_source.AddQuote(1767672195900,119950); r35_source.AddQuote(1767672196100,120150);
   r35_source.AddQuote(1767672196900,120950); r35_source.AddQuote(1767672198450,122500);
   r35_source.AddQuote(1767672199000,123500); r35_source.AddQuote(1767672200000,124500);
   r35_cf.AddReply(200,"Date: Tue, 06 Jan 2026 01:03:16 GMT\r\n","trace-body",120000,120100);
   r35_go.AddReply(204,"Date: Tue, 06 Jan 2026 01:03:17 GMT\r\n","",121000,121100);
   bool r37_first=r37_published && r35_loop.Step((datetime)(t0+196),r35_snap,error);
   AZAssert(r37_first && r35_cf.requests==r37_cf_before+1 && r35_go.requests==r37_go_before && !r35_loop.OperatingLeaseValid() && !r35_loop.ProducerHasLease() && StringLen(r35_snap.service_instance)==0,"restart_new_challenge_first_request_revokes_old_frame");
   AZClockCoverage r37_restored; ZeroMemory(r37_restored);
   bool r37_restored_ok=r35_loop.ProducerCoverage(r37_restored,error);
   AZAssert(r37_restored_ok && ArraySize(r37_restored.rows)==2,"restart_new_challenge_retains_verified_rows");
   bool r37_second=r37_first && r35_loop.Step((datetime)(t0+198),r35_snap,error);
   AZAssert(r37_second && r35_go.requests==r37_go_before+1 && r35_loop.OperatingLeaseValid() && r35_snap.service_instance==r37_instance && r35_snap.consumer_instance==r37_challenge.consumer_instance && r35_snap.challenge_nonce==r37_challenge.nonce && r35_snap.lease.challenge_nonce==r37_challenge.nonce && r35_snap.pair_uptime_msc==122500 && r35_snap.proof_head.last_sequence==r37_old_head+7,"restart_new_challenge_requires_new_pair_and_keeps_service_identity");
   bool r37_seed=r37_second && r35_loop.Step((datetime)(t0+199),r35_snap,error);
   AZAssert(r37_seed && ArraySize(r35_snap.coverage.rows)==2 && r35_snap.produced_uptime_msc==123500,"restart_new_challenge_seed_does_not_cover_outage");
   bool r37_advanced=r37_seed && r35_loop.Step((datetime)(t0+200),r35_snap,error);
   AZAssert(r37_advanced && ArraySize(r35_snap.coverage.rows)==3 && r35_snap.coverage.rows[2].server_from==t0+200 && r35_snap.coverage.rows[2].server_until==t0+201,"restart_new_challenge_continues_after_outage_only");
   // Challenge loss/corruption/foreign binding must stop polling immediately,
   // even on a non-clock Step before the ordinary 300-second reload.
   long r37_guard_head=r35_snap.proof_head.last_sequence;
   int r37_quote_before=r35_source.q_index;
   bool r37_removed=FileDelete(r35_home+"clock-challenge.bin",FILE_COMMON);
   bool r37_missing=r37_removed && r35_loop.Step((datetime)(t0+201),r35_snap,error);
   AZAssert(r37_missing && !r35_loop.OperatingLeaseValid() && !r35_loop.ProducerConfigured() && StringLen(r35_snap.service_instance)==0 && r35_source.q_index==r37_quote_before,"restart_missing_challenge_blocks_old_producer_poll");
   AZClockChallenge r37_foreign=r37_challenge; r37_foreign.binding.login="foreign";
   bool r37_foreign_step=AZPublishClockChallenge(r35_home,r37_foreign,error) && r35_loop.Step((datetime)(t0+202),r35_snap,error);
   AZAssert(r37_foreign_step && !r35_loop.OperatingLeaseValid() && !r35_loop.ProducerConfigured() && r35_loop.LastError()=="operating_challenge_binding" && r35_source.q_index==r37_quote_before,"restart_foreign_challenge_blocks_old_producer_poll");
   bool r37_corrupt_step=AZServiceWrite(r35_home+"clock-challenge.bin","incomplete") && r35_loop.Step((datetime)(t0+203),r35_snap,error);
   AZAssert(r37_corrupt_step && !r35_loop.OperatingLeaseValid() && !r35_loop.ProducerConfigured() && r35_source.q_index==r37_quote_before,"restart_corrupt_challenge_blocks_old_producer_poll");
   CAZFileProofStore r37_store; AZClockProofHead r37_head; ZeroMemory(r37_head);
   uchar r37_head_bytes[];
   bool r37_head_ok=r37_store.Configure(r35_home,error) && r37_store.LatestHead(r37_head,r37_head_bytes,error);
   AZAssert(r37_head_ok && r37_head.last_sequence==r37_guard_head,"restart_invalid_challenges_preserve_committed_proof_head");
   CAZNativeClockObservationSource r37_native;
   AZClockProcessMarker r37_a; ZeroMemory(r37_a); r37_a.binding=r35_binding; r37_a.service_instance="marker-a"; r37_a.started_uptime_msc=1000;
   AZClockProcessMarker r37_b=r37_a; r37_b.service_instance="marker-b"; r37_b.started_uptime_msc=2000;
   AZClockProcessMarker r37_read; ZeroMemory(r37_read);
   bool r37_marker_ready=r37_native.Configure(r35_binding,error) && AZPublishClockProcessMarker(r35_home,r37_a,error) && r37_native.BindMarkerDirectory(r35_home,error);
   AZAssert(r37_marker_ready && r37_native.ProcessMarker(r37_read,error) && r37_read.service_instance=="marker-a","restart_native_marker_reads_bound_committed_file");
   bool r37_marker_changed=AZPublishClockProcessMarker(r35_home,r37_b,error);
   AZAssert(r37_marker_changed && r37_native.ProcessMarker(r37_read,error) && r37_read.service_instance=="marker-b" && r37_read.started_uptime_msc==2000,"restart_native_marker_follows_service_restart_without_rebind");
   bool r37_marker_deleted=FileDelete(r35_home+"clock-process.bin",FILE_COMMON);
   AZAssert(r37_marker_deleted && !r37_native.ProcessMarker(r37_read,error),"restart_native_missing_marker_never_falls_back_to_cache");
   bool r37_marker_corrupt=AZServiceWrite(r35_home+"clock-process.bin","incomplete");
   AZAssert(r37_marker_corrupt && !r37_native.ProcessMarker(r37_read,error),"restart_native_corrupt_marker_never_falls_back_to_cache");
   AZClockProcessMarker r37_other=r37_b; r37_other.binding.login="foreign";
   bool r37_marker_foreign=AZPublishClockProcessMarker(r35_home,r37_other,error);
   AZAssert(r37_marker_foreign && !r37_native.ProcessMarker(r37_read,error) && error.code=="operating_source_marker","restart_native_foreign_marker_refused");
   bool r37_marker_restored=AZPublishClockProcessMarker(r35_home,r37_b,error);
   AZAssert(r37_marker_restored && r37_native.ProcessMarker(r37_read,error) && r37_read.service_instance=="marker-b","restart_native_valid_marker_recovers_without_reconfigure");
   r37_native.SetMarker(r37_a);
   AZAssert(r37_native.ProcessMarker(r37_read,error) && r37_read.service_instance=="marker-a","restart_service_owned_static_marker_remains_static");
   bool r37_rebound=r37_native.BindMarkerDirectory(r35_home,error);
   AZAssert(r37_rebound && r37_native.ProcessMarker(r37_read,error) && r37_read.service_instance=="marker-b","restart_ea_marker_file_mode_overrides_static_marker");
   // Also replace the full challenge between staged requests, and once
   // inside the blocking second HTTP call. Old committed proof survives;
   // it must not produce an old-challenge authority frame after return.
   string r37_pair_home=""; AZBinding r37_pair_binding; ZeroMemory(r37_pair_binding); long r37_pair_rows=0;
   bool r37_pair_ready=AZRound18RestartHome(r37_pair_home,r37_pair_binding,r37_pair_rows,error,"9871") && FileDelete(r37_pair_home+"journal.bin",FILE_COMMON);
   CAZR18PairSource r37_pair_source; CAZR18PairTransport r37_cf,r37_go;
   r37_pair_source.AddQuote(1767672095900,19950); r37_pair_source.AddQuote(1767672096100,20150);
   r37_pair_source.AddQuote(1767672096900,20950); r37_pair_source.AddQuote(1767672097100,21150);
   r37_pair_source.AddQuote(1767672097900,21950); r37_pair_source.AddQuote(1767672099450,23500);
   r37_pair_source.AddQuote(1767672195900,119950); r37_pair_source.AddQuote(1767672196100,120150);
   r37_pair_source.AddQuote(1767672196900,120950); r37_pair_source.AddQuote(1767672198450,122500);
   r37_cf.AddReply(200,"Date: Tue, 06 Jan 2026 01:01:36 GMT\r\n","trace-body",20000,20100);
   r37_cf.AddReply(200,"Date: Tue, 06 Jan 2026 01:01:37 GMT\r\n","trace-body",21000,21100);
   r37_cf.AddReply(200,"Date: Tue, 06 Jan 2026 01:03:16 GMT\r\n","trace-body",120000,120100);
   r37_go.AddReply(204,"Date: Tue, 06 Jan 2026 01:01:38 GMT\r\n","",22000,22100);
   r37_go.AddReply(204,"Date: Tue, 06 Jan 2026 01:03:17 GMT\r\n","",121000,121100);
   CAZServiceLoop r37_loop; AZServiceSnapshot r37_snap; ZeroMemory(r37_snap);
   r37_pair_ready=r37_pair_ready && r37_loop.Configure(AZ_DELIVERY_DISABLED,GetPointer(r37_cf),GetPointer(r37_go),GetPointer(fake),NULL,NULL,NULL,r37_pair_home,r37_pair_binding,GetPointer(r37_pair_source),error);
   bool r37_stage1=r37_pair_ready && r37_loop.Step((datetime)(t0+96),r37_snap,error);
   AZAssert(r37_stage1 && r37_cf.requests==1 && r37_go.requests==0 && !r37_loop.ProducerHasLease(),"restart_staged_pair_first_request_has_no_lease");
   AZClockChallenge r37_stage_challenge; ZeroMemory(r37_stage_challenge);
   bool r37_stage_read=AZReadClockChallenge(r37_pair_home,r37_stage_challenge,error);
   r37_stage_challenge.owner_generation++; r37_stage_challenge.issued_uptime_msc=20500;
   bool r37_stage2=r37_stage_read && AZPublishClockChallenge(r37_pair_home,r37_stage_challenge,error) && r37_loop.Step((datetime)(t0+97),r37_snap,error);
   // Retain scheduler fairness: a due calendar request may run before
   // the newly due clock action; it must not consume a producer quote.
   if(r37_stage2 && r37_loop.LastAction()=="calendar") r37_stage2=r37_loop.Step((datetime)(t0+97),r37_snap,error);
   AZAssert(r37_stage2 && r37_cf.requests==2 && r37_go.requests==0 && !r37_loop.ProducerHasLease(),"restart_generation_change_discards_staged_request_even_with_same_nonce");
   r37_stage_challenge.owner_generation++; r37_stage_challenge.issued_uptime_msc=24000; r37_stage_challenge.nonce="changed-during-http";
   r37_go.replacement=r37_stage_challenge; r37_go.replace_home=r37_pair_home;
   bool r37_http_race=r37_stage2 && r37_loop.Step((datetime)(t0+99),r37_snap,error);
   AZAssert(r37_http_race && r37_go.requests==1 && !r37_loop.OperatingLeaseValid() && !r37_loop.ProducerConfigured() && !r37_loop.ProducerHasLease() && StringLen(r37_snap.service_instance)==0,"restart_challenge_changed_during_http_never_publishes_old_authority");
   CAZFileProofStore r37_race_store; AZClockProofHead r37_race_head; ZeroMemory(r37_race_head); uchar r37_race_bytes[];
   bool r37_race_head_ok=r37_race_store.Configure(r37_pair_home,error) && r37_race_store.LatestHead(r37_race_head,r37_race_bytes,error);
   AZAssert(r37_race_head_ok && r37_race_head.last_sequence==17,"restart_http_race_preserves_already_committed_old_proof");
   bool r37_repair_first=r37_loop.Step((datetime)(t0+196),r37_snap,error);
   if(r37_repair_first && r37_loop.LastAction()=="calendar") r37_repair_first=r37_loop.Step((datetime)(t0+196),r37_snap,error);
   AZAssert(r37_repair_first && r37_cf.requests==3 && r37_go.requests==1 && !r37_loop.OperatingLeaseValid(),"restart_http_race_requires_new_first_request");
   bool r37_repair_second=r37_repair_first && r37_loop.Step((datetime)(t0+198),r37_snap,error);
   AZAssert(r37_repair_second && r37_go.requests==2 && r37_loop.OperatingLeaseValid() && r37_snap.challenge_nonce=="changed-during-http" && r37_snap.proof_head.last_sequence==24 && ArraySize(r37_snap.coverage.rows)==1,"restart_http_race_recovers_with_new_pair_and_retained_coverage");
   // The real retained frame reached 452 coverage rows. Exercise the full
   // supported 512-row codec/publication size in an isolated tester home.
   // Subsecond publish/read budgets leave room for the 1-second service sleep
   // inside the unchanged 3-second freshness requirement. No trade authority
   // is adopted from this codec-only synthetic frame.
   AZServiceSnapshot r38_large=r35_loaded;
   ArrayResize(r38_large.coverage.rows,512); ArrayResize(r38_large.coverage.row_proof_records,512);
   r38_large.coverage.sequence=512;
   for(int r38_i=0;r38_i<512;r38_i++)
   {
      r38_large.coverage.rows[r38_i]=r35_loaded.coverage.rows[0];
      r38_large.coverage.rows[r38_i].server_from=t0-2000+r38_i*2;
      r38_large.coverage.rows[r38_i].server_until=t0-1999+r38_i*2;
      r38_large.coverage.rows[r38_i].utc_from=r38_large.coverage.rows[r38_i].server_from-10800;
      r38_large.coverage.rows[r38_i].utc_until=r38_large.coverage.rows[r38_i].server_until-10800;
      r38_large.coverage.row_proof_records[r38_i]=r38_i+1;
   }
   ArrayResize(r38_large.coverage.proof_chain_digests,512);
   for(int r38_i=0;r38_i<512;r38_i++) r38_large.coverage.proof_chain_digests[r38_i]=r35_loaded.coverage.proof_chain_digests[0];
   string r38_coverage_digest="";
   bool r38_coverage_ok=AZOperatingCoverageDigest(r38_large.coverage,r38_coverage_digest,error);
   r38_large.coverage.digest=r38_coverage_digest;
   CAZBinaryIO r38_io; uchar r38_payload[]; long r38_start=(long)GetMicrosecondCount();
   bool r38_encode=r38_coverage_ok && AZServiceCodeV2(r38_io,r38_large) && r38_io.Bytes(r38_payload);
   long r38_encode_ms=((long)GetMicrosecondCount()-r38_start)/1000;
   AZAssert(r38_encode && ArraySize(r38_payload)>70000,"large_frame_512_rows_payload_encodes");
   uchar r38_expected[]; r38_start=(long)GetMicrosecondCount();
   bool r38_wrap=r38_encode && AZOperatingWrapCommitted("az03-service-v2",r38_payload,r38_expected,error);
   long r38_wrap_ms=((long)GetMicrosecondCount()-r38_start)/1000;
   AZAssert(r38_wrap && ArraySize(r38_expected)>140000,"large_frame_reference_wrapper_encodes");
   r38_start=(long)GetMicrosecondCount();
   bool r38_published=r38_wrap && AZPublishServiceSnapshotV2(r35_home,r38_large,error);
   long r38_publish_ms=((long)GetMicrosecondCount()-r38_start)/1000;
   AZAssert(r38_published && r38_publish_ms<=1000,"large_frame_publication_within_one_second");
   AZServiceSnapshot r38_read; ZeroMemory(r38_read); r38_start=(long)GetMicrosecondCount();
   bool r38_loaded=r38_published && r35_inputs.LoadOperating(r38_read,error);
   long r38_read_ms=((long)GetMicrosecondCount()-r38_start)/1000;
   AZAssert(r38_loaded && r38_read_ms<=1000,"large_frame_read_within_one_second");
   string r38_before_digest="",r38_after_digest="";
   bool r38_roundtrip=r38_loaded && AZServiceDigestV2(r38_large,r38_before_digest) && AZServiceDigestV2(r38_read,r38_after_digest);
   AZAssert(r38_roundtrip && r38_before_digest==r38_after_digest && ArraySize(r38_read.coverage.rows)==512,"large_frame_roundtrip_preserves_all_fields");
   uchar r38_actual[]; int r38_handle=FileOpen(r35_home+"service.bin",FILE_COMMON|FILE_READ|FILE_BIN); bool r38_bytes_ok=false;
   if(r38_handle!=INVALID_HANDLE)
   {
      int r38_size=(int)FileSize(r38_handle); ArrayResize(r38_actual,r38_size);
      r38_bytes_ok=FileReadArray(r38_handle,r38_actual,0,r38_size)==(uint)r38_size; FileClose(r38_handle);
   }
   string r38_expected_sha="",r38_actual_sha="";
   bool r38_sha_ok=r38_bytes_ok && AZBinaryDigest(r38_expected,r38_expected_sha) && AZBinaryDigest(r38_actual,r38_actual_sha);
   AZAssert(r38_sha_ok && r38_expected_sha==r38_actual_sha,"large_frame_publication_matches_reference_bytes");
   PrintFormat("AZ03 large_frame rows=512 payload=%d encode_ms=%I64d wrap_ms=%I64d publish_ms=%I64d read_ms=%I64d",ArraySize(r38_payload),r38_encode_ms,r38_wrap_ms,r38_publish_ms,r38_read_ms);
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
   // ============ ROUND20 Item 2 FIX (I2): legacy minting-path restart ============
   // The D3 restart asserts above prove restore for the per-request
   // CAZClockProducer path only. Production Loop Step mints pairs
   // via TryOperatingAcquire (Services/Loop.mqh:1514), and that
   // legacy single-batch stream must NOT be reported as restoring:
   // its http proofs carry the shared fake transport's hardcoded
   // 0/1 request windows, which no real-uptime bracketing quote can
   // enclose, so the writer Begin fold refuses with
   // operating_http_proof and ConfigureProducer leaves the producer
   // unconfigured. This block pins that fail-closed outcome on the
   // legacy-minted home (journal deleted first, as in the r18
   // block, so the journal-tip branch cannot mask the replay
   // refusal). Step itself still returns true (it only records
   // m_last_error on a failed producer step); the refusal is in
   // ProducerConfigured()==false and the coverage failure, not in
   // the Step boolean. NOT RUN on Linux; WINDOWS-PENDING.
   // Straight-line asserts only.
   string r20leg_home=""; AZBinding r20leg_binding; long r20leg_rows=0;
   AZAssert(AZRound20LegacyRestartHome(r20leg_home,r20leg_binding,r20leg_rows,error) && r20leg_rows==1,"round20_legacy_restart_home_provisioned");
   bool r20leg_jdel=FileDelete(r20leg_home+"journal.bin",FILE_COMMON);
   AZAssert(r20leg_jdel && !FileIsExist(r20leg_home+"journal.bin",FILE_COMMON),"round20_legacy_restart_journal_absent_home");
   CAZRuntimeFakeObservationSource r20leg_source;
   CAZServiceLoop r20leg_loop;
   AZAssert(r20leg_loop.Configure(AZ_DELIVERY_DISABLED,GetPointer(fake),GetPointer(fake),GetPointer(fake),NULL,NULL,NULL,r20leg_home,r20leg_binding,GetPointer(r20leg_source),error),"round20_legacy_restart_loop_configured");
   AZServiceSnapshot r20leg_snap;
   // ROUND23 Item 2 FIX: the restart Step must run at a clock-due
   // time, not at t0. The minting loop's last checkpoint (written by
   // its Step-2 publish) restores m_next_clock=t0+301 (pair at t0+1
   // plus renew_seconds 300) and m_next_calendar=0 into this fresh
   // loop via LoadCheckpoint, and Configure's matching-recovery
   // branch does not reset them. A Step at t0 therefore skips the
   // config block (t0<t0+300, so no policy load), finds clock not
   // due but calendar due, and runs the CALENDAR action instead of
   // any producer path: ProducerConfigured() stays false and the
   // coverage lookup fails trivially, but LastError() is the
   // calendar code (service_calendar_malformed for the "{}" body),
   // never operating_http_proof. That was the single failing
   // conjunct (c) on Windows; (a), (b) and (d) held. Stepping at
   // t0+301 runs the config block (policy loads), clock is due and
   // wins the cycle before calendar, so the Step takes the producer
   // path and ConfigureProducer's writer-Begin fold refusal is what
   // is actually asserted. The expectation is unchanged: only the
   // Step time was wrong. The diagnostic print below logs every
   // conjunct separately (1/0 booleans, both error codes, and the
   // action actually selected) so a future failure names its
   // conjunct instead of failing as one opaque conjunction.
   r20leg_loop.SetBoundQuote(AZOperatingLoopQuote(r20leg_binding,t0+301));
   bool r20leg_step=r20leg_loop.Step((datetime)(t0+301),r20leg_snap,error);
   AZClockCoverage r20leg_cov; AZError r20leg_cov_error; bool r20leg_cov_ok=r20leg_loop.ProducerCoverage(r20leg_cov,r20leg_cov_error);
   Print("AZ03 round23_item2 stage=legacy_restart_conjuncts step=",(r20leg_step ? 1 : 0)," configured=",(r20leg_loop.ProducerConfigured() ? 1 : 0)," action=",r20leg_loop.LastAction()," last_error=",r20leg_loop.LastError()," coverage_ok=",(r20leg_cov_ok ? 1 : 0)," coverage_error=",r20leg_cov_error.code);
   AZAssert(r20leg_step && !r20leg_loop.ProducerConfigured() && r20leg_loop.LastError()=="operating_http_proof" && !r20leg_cov_ok,"round20_legacy_restart_producer_not_restored");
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
   // ==================== ROUND20 Item 1 ====================
   // Producer candidate mode end to end: the Loop acquires a
   // candidate request, stages a real candidate pair (live
   // uptimes, fixed Section C servers) and publishes the
   // candidate result — NOT a ready frame — which then passes
   // full ValidateCandidate. NOT RUN on this machine (no
   // MT5/MetaEditor): these asserts are literal counts for the
   // Windows lane and must not be reported as passed here.
   // Timing assumption (same class as the Timer block): the
   // five Steps run promptly, so the pair is fresh at validation
   // (3000 ms); a >3000 ms stall between pair and Confirm
   // refuses as stale by design, not as a fixture failure.
   string r20_home=""; AZBinding r20_binding; AZClockMap r20_map; AZClockLeasePolicy r20_policy; AZClockChallenge r20_challenge;
   AZAssert(AZR20CandidateHome("9821",r20_home,r20_binding,r20_map,r20_policy,r20_challenge,error),"round20_candidate_home_provisioned");
   // Validation runtime challenge: the candidate request must
   // carry the runtime's own challenge (consumer/nonce), so the
   // challenge FILE is rewritten with it before the Loop runs.
   CAZClockRuntime r20_rt; r20_rt.SetUptimeForTest((long)GetTickCount64());
   AZClockChallenge r20_rt_ch; r20_rt.Init(r20_binding,1,error); r20_rt.Challenge(r20_rt_ch,error);
   bool r20_ch_ok=AZPublishClockChallenge(r20_home,r20_rt_ch,error);
   AZClockCandidateRequest r20_req; r20_req.binding=r20_binding; r20_req.request_id="req-cand-1"; r20_req.action="clock_lease_policy"; r20_req.challenge=r20_rt_ch;
   r20_req.staged_journal_sequence=0; r20_req.staged_owner_generation=1; r20_req.expires_uptime_msc=(long)GetTickCount64()+60000; r20_req.staged_state_digest=AZOperatingRuntimeHex("d");
   r20_req.historical=r20_map; r20_req.policy=r20_policy;
   string r20_digest=""; bool r20_pub=r20_ch_ok && AZPublishCandidateRequest(r20_home,r20_req,r20_digest,error);
   AZAssert(r20_pub && AZOperatingIsHex64(r20_digest) && FileIsExist(r20_home+"clock-candidate-request.bin",FILE_COMMON),"round20_candidate_request_published");
   CAZR20CandSource r20_source; r20_source.AddQuote(1767671995900); r20_source.AddQuote(1767671996100); r20_source.AddQuote(1767671996900); r20_source.AddQuote(1767671998450);
   CAZR20CandTransport r20_cloud; r20_cloud.t_status=200; r20_cloud.t_headers="Date: Tue, 06 Jan 2026 00:59:56 GMT\r\n"; r20_cloud.t_body="trace-body";
   CAZR20CandTransport r20_google; r20_google.t_status=204; r20_google.t_headers="Date: Tue, 06 Jan 2026 00:59:57 GMT\r\n"; r20_google.t_body="";
   CAZR20CandTransport r20_cal; r20_cal.t_status=500; r20_cal.t_headers=""; r20_cal.t_body="";
   CAZServiceLoop r20_loop;
   AZAssert(r20_loop.Configure(AZ_DELIVERY_DISABLED,GetPointer(r20_cloud),GetPointer(r20_google),GetPointer(r20_cal),NULL,NULL,NULL,r20_home,r20_binding,GetPointer(r20_source),error),"round20_candidate_loop_configured");
   long r20_t0=1767672000;
   AZServiceSnapshot r20_snap;
   bool r20_s1=r20_loop.Step((datetime)r20_t0,r20_snap,error);
   bool r20_s2=r20_loop.Step((datetime)(r20_t0+1),r20_snap,error);
   bool r20_s3=r20_loop.Step((datetime)(r20_t0+2),r20_snap,error);
   bool r20_s4=r20_loop.Step((datetime)(r20_t0+3),r20_snap,error);
   bool r20_s5=r20_loop.Step((datetime)(r20_t0+4),r20_snap,error);
   AZAssert(r20_s1 && r20_s2 && r20_s3 && r20_s4 && r20_s5 && r20_loop.CandidateRequestAcquired(),"round20_candidate_acquired_via_step");
   AZAssert(r20_loop.CandidatePublished() && FileIsExist(r20_home+"clock-candidate-result.bin",FILE_COMMON),"round20_candidate_result_published");
   AZClockCandidateResult r20_result; bool r20_result_ok=AZReadCandidateResultFile(r20_home,r20_result,error);
   AZClockProcessMarker r20_marker; bool r20_marker_ok=AZReadClockProcessMarker(r20_home,r20_marker,error);
   string r20_lin_id=""; AZClockLineageId(r20_policy,r20_lin_id,error);
   AZClockLineage r20_val[]; ArrayResize(r20_val,1);
   r20_val[0].id=r20_lin_id; r20_val[0].historical_digest=r20_policy.historical_digest; r20_val[0].historical=r20_map; r20_val[0].policy=r20_policy;
   r20_val[0].coverage.binding=r20_binding; r20_val[0].proof_head=r20_result.frame.proof_head; r20_val[0].transition_digest="";
   CAZFileProofStore r20_store; bool r20_store_ok=r20_store.Configure(r20_home,error);
   AZQuote r20_quote; r20_quote.envelope.binding=r20_binding; r20_quote.server_epoch=r20_result.frame.lease.observed_server; r20_quote.bid=999; r20_quote.ask=1000;
   r20_rt.SetUptimeForTest(r20_result.frame.pair_uptime_msc+1000);
   CAZClockReplayCursor r20_cursor; long r20_utc=0; AZError r20_val_error;
   bool r20_valid=r20_result_ok && r20_marker_ok && r20_store_ok && AZValidateClockCandidate(r20_home,r20_store,r20_cursor,r20_val,r20_marker,r20_rt,r20_quote,r20_req,r20_result,r20_utc,r20_val_error);
   AZAssert(r20_valid && r20_utc==r20_result.frame.lease.observed_utc*1000+1000 && ArraySize(r20_result.frame.coverage.rows)==0,"round20_candidate_result_validates");
   AZClockCandidateResult r20_ready=r20_result; r20_ready.frame.clock_status="ready"; r20_ready.frame.sequence=7;
   AZError r20_ready_error; bool r20_ready_ok=r20_loop.PublishClockCandidateResult(r20_ready,r20_ready_error);
   AZClockCandidateResult r20_still; bool r20_still_ok=AZReadCandidateResultFile(r20_home,r20_still,error);
   AZAssert(!r20_ready_ok && r20_ready_error.code=="operating_candidate_status" && r20_still_ok && r20_still.frame.clock_status=="candidate","round20_candidate_ready_frame_refused");
   // Negatives, each on a fresh home (own magic 9841-9844, so
   // own owner directory — never the positive case's 9821 home),
   // driven through Step so the config file is loaded exactly as
   // production loads it:
   // Step 1 acquires and stages the first pair request; the
   // substitution is then applied; Step 2 must refuse terminally.
   string r20c_home=""; AZBinding r20c_binding; AZClockMap r20c_map; AZClockLeasePolicy r20c_policy; AZClockChallenge r20c_challenge;
   bool r20c_home_ok=AZR20CandidateHome("9841",r20c_home,r20c_binding,r20c_map,r20c_policy,r20c_challenge,error);
   AZClockCandidateRequest r20c_req; r20c_req.binding=r20c_binding; r20c_req.request_id="req-cand-c"; r20c_req.action="clock_lease_policy"; r20c_req.challenge=r20c_challenge;
   r20c_req.staged_journal_sequence=0; r20c_req.staged_owner_generation=1; r20c_req.expires_uptime_msc=(long)GetTickCount64()+60000; r20c_req.staged_state_digest=AZOperatingRuntimeHex("d");
   r20c_req.historical=r20c_map; r20c_req.policy=r20c_policy;
   string r20c_digest=""; bool r20c_pub=r20c_home_ok && AZPublishCandidateRequest(r20c_home,r20c_req,r20c_digest,error);
   CAZR20CandSource r20c_source; r20c_source.AddQuote(1767671995900); r20c_source.AddQuote(1767671996100); r20c_source.AddQuote(1767671996900); r20c_source.AddQuote(1767671998450);
   CAZR20CandTransport r20c_cloud; r20c_cloud.t_status=200; r20c_cloud.t_headers="Date: Tue, 06 Jan 2026 00:59:56 GMT\r\n"; r20c_cloud.t_body="trace-body";
   CAZR20CandTransport r20c_google; r20c_google.t_status=204; r20c_google.t_headers="Date: Tue, 06 Jan 2026 00:59:57 GMT\r\n"; r20c_google.t_body="";
   CAZR20CandTransport r20c_cal; r20c_cal.t_status=500; r20c_cal.t_headers=""; r20c_cal.t_body="";
   CAZServiceLoop r20c_loop; bool r20c_conf=r20c_pub && r20c_loop.Configure(AZ_DELIVERY_DISABLED,GetPointer(r20c_cloud),GetPointer(r20c_google),GetPointer(r20c_cal),NULL,NULL,NULL,r20c_home,r20c_binding,GetPointer(r20c_source),error);
   AZServiceSnapshot r20c_snap; bool r20c_s1=r20c_conf && r20c_loop.Step((datetime)r20_t0,r20c_snap,error);
   AZClockChallenge r20c_tampered=r20c_challenge; r20c_tampered.nonce="nonce-tampered";
   bool r20c_tamper=r20c_s1 && AZPublishClockChallenge(r20c_home,r20c_tampered,error);
   bool r20c_s2=r20c_tamper && r20c_loop.Step((datetime)(r20_t0+1),r20c_snap,error);
   AZAssert(r20c_home_ok && r20c_pub && r20c_conf && r20c_s1 && r20c_tamper && r20c_loop.LastError()=="operating_candidate_challenge" && r20c_loop.CandidateFailed() && !r20c_loop.CandidatePublished() && !FileIsExist(r20c_home+"clock-candidate-result.bin",FILE_COMMON),"round20_candidate_stale_challenge_refused");
   string r20m_home=""; AZBinding r20m_binding; AZClockMap r20m_map; AZClockLeasePolicy r20m_policy; AZClockChallenge r20m_challenge;
   bool r20m_home_ok=AZR20CandidateHome("9842",r20m_home,r20m_binding,r20m_map,r20m_policy,r20m_challenge,error);
   AZClockCandidateRequest r20m_req; r20m_req.binding=r20m_binding; r20m_req.request_id="req-cand-m"; r20m_req.action="clock_lease_policy"; r20m_req.challenge=r20m_challenge;
   r20m_req.staged_journal_sequence=0; r20m_req.staged_owner_generation=1; r20m_req.expires_uptime_msc=(long)GetTickCount64()+60000; r20m_req.staged_state_digest=AZOperatingRuntimeHex("d");
   r20m_req.historical=r20m_map; r20m_req.policy=r20m_policy;
   string r20m_digest=""; bool r20m_pub=r20m_home_ok && AZPublishCandidateRequest(r20m_home,r20m_req,r20m_digest,error);
   CAZR20CandSource r20m_source; r20m_source.AddQuote(1767671995900); r20m_source.AddQuote(1767671996100); r20m_source.AddQuote(1767671996900); r20m_source.AddQuote(1767671998450);
   CAZR20CandTransport r20m_cloud; r20m_cloud.t_status=200; r20m_cloud.t_headers="Date: Tue, 06 Jan 2026 00:59:56 GMT\r\n"; r20m_cloud.t_body="trace-body";
   CAZR20CandTransport r20m_google; r20m_google.t_status=204; r20m_google.t_headers="Date: Tue, 06 Jan 2026 00:59:57 GMT\r\n"; r20m_google.t_body="";
   CAZR20CandTransport r20m_cal; r20m_cal.t_status=500; r20m_cal.t_headers=""; r20m_cal.t_body="";
   CAZServiceLoop r20m_loop; bool r20m_conf=r20m_pub && r20m_loop.Configure(AZ_DELIVERY_DISABLED,GetPointer(r20m_cloud),GetPointer(r20m_google),GetPointer(r20m_cal),NULL,NULL,NULL,r20m_home,r20m_binding,GetPointer(r20m_source),error);
   AZServiceSnapshot r20m_snap; bool r20m_s1=r20m_conf && r20m_loop.Step((datetime)r20_t0,r20m_snap,error);
   AZClockProcessMarker r20m_foreign; r20m_foreign.binding=r20m_binding; r20m_foreign.service_instance="svc-foreign"; r20m_foreign.started_uptime_msc=0;
   bool r20m_swap=r20m_s1 && AZPublishClockProcessMarker(r20m_home,r20m_foreign,error);
   bool r20m_s2=r20m_swap && r20m_loop.Step((datetime)(r20_t0+1),r20m_snap,error);
   AZAssert(r20m_home_ok && r20m_pub && r20m_conf && r20m_s1 && r20m_swap && r20m_loop.LastError()=="operating_runtime_marker" && r20m_loop.CandidateFailed() && !r20m_loop.CandidatePublished() && !FileIsExist(r20m_home+"clock-candidate-result.bin",FILE_COMMON),"round20_candidate_wrong_marker_refused");
   string r20d_home=""; AZBinding r20d_binding; AZClockMap r20d_map; AZClockLeasePolicy r20d_policy; AZClockChallenge r20d_challenge;
   bool r20d_home_ok=AZR20CandidateHome("9843",r20d_home,r20d_binding,r20d_map,r20d_policy,r20d_challenge,error);
   AZClockCandidateRequest r20d_req; r20d_req.binding=r20d_binding; r20d_req.request_id="req-cand-d"; r20d_req.action="clock_lease_policy"; r20d_req.challenge=r20d_challenge;
   r20d_req.staged_journal_sequence=0; r20d_req.staged_owner_generation=1; r20d_req.expires_uptime_msc=(long)GetTickCount64()+60000; r20d_req.staged_state_digest=AZOperatingRuntimeHex("d");
   r20d_req.historical=r20d_map; r20d_req.policy=r20d_policy;
   string r20d_digest=""; bool r20d_pub=r20d_home_ok && AZPublishCandidateRequest(r20d_home,r20d_req,r20d_digest,error);
   CAZR20CandSource r20d_source; r20d_source.AddQuote(1767671995900); r20d_source.AddQuote(1767671996100); r20d_source.AddQuote(1767671996900); r20d_source.AddQuote(1767671998450);
   CAZR20CandTransport r20d_cloud; r20d_cloud.t_status=200; r20d_cloud.t_headers="Date: Tue, 06 Jan 2026 00:59:56 GMT\r\n"; r20d_cloud.t_body="trace-body";
   CAZR20CandTransport r20d_google; r20d_google.t_status=204; r20d_google.t_headers="Date: Tue, 06 Jan 2026 00:59:57 GMT\r\n"; r20d_google.t_body="";
   CAZR20CandTransport r20d_cal; r20d_cal.t_status=500; r20d_cal.t_headers=""; r20d_cal.t_body="";
   CAZServiceLoop r20d_loop; bool r20d_conf=r20d_pub && r20d_loop.Configure(AZ_DELIVERY_DISABLED,GetPointer(r20d_cloud),GetPointer(r20d_google),GetPointer(r20d_cal),NULL,NULL,NULL,r20d_home,r20d_binding,GetPointer(r20d_source),error);
   AZServiceSnapshot r20d_snap; bool r20d_s1=r20d_conf && r20d_loop.Step((datetime)r20_t0,r20d_snap,error);
   AZClockCandidateRequest r20d_sub=r20d_req; r20d_sub.request_id="req-cand-sub";
   string r20d_sub_digest=""; bool r20d_sub_pub=r20d_s1 && AZPublishCandidateRequest(r20d_home,r20d_sub,r20d_sub_digest,error);
   bool r20d_s2=r20d_sub_pub && r20d_loop.Step((datetime)(r20_t0+1),r20d_snap,error);
   AZAssert(r20d_home_ok && r20d_pub && r20d_conf && r20d_s1 && r20d_sub_pub && r20d_loop.LastError()=="operating_candidate_digest" && r20d_loop.CandidateFailed() && !r20d_loop.CandidatePublished() && !FileIsExist(r20d_home+"clock-candidate-result.bin",FILE_COMMON),"round20_candidate_substituted_digest_refused");
   string r20e_home=""; AZBinding r20e_binding; AZClockMap r20e_map; AZClockLeasePolicy r20e_policy; AZClockChallenge r20e_challenge;
   bool r20e_home_ok=AZR20CandidateHome("9844",r20e_home,r20e_binding,r20e_map,r20e_policy,r20e_challenge,error);
   AZClockCandidateRequest r20e_req; r20e_req.binding=r20e_binding; r20e_req.request_id="req-cand-e"; r20e_req.action="clock_lease_policy"; r20e_req.challenge=r20e_challenge;
   r20e_req.staged_journal_sequence=0; r20e_req.staged_owner_generation=1; r20e_req.expires_uptime_msc=(long)GetTickCount64()-1; r20e_req.staged_state_digest=AZOperatingRuntimeHex("d");
   r20e_req.historical=r20e_map; r20e_req.policy=r20e_policy;
   string r20e_digest=""; bool r20e_pub=r20e_home_ok && AZPublishCandidateRequest(r20e_home,r20e_req,r20e_digest,error);
   CAZR20CandSource r20e_source; r20e_source.AddQuote(1767671995900); r20e_source.AddQuote(1767671996100); r20e_source.AddQuote(1767671996900); r20e_source.AddQuote(1767671998450);
   CAZR20CandTransport r20e_cloud; r20e_cloud.t_status=200; r20e_cloud.t_headers="Date: Tue, 06 Jan 2026 00:59:56 GMT\r\n"; r20e_cloud.t_body="trace-body";
   CAZR20CandTransport r20e_google; r20e_google.t_status=204; r20e_google.t_headers="Date: Tue, 06 Jan 2026 00:59:57 GMT\r\n"; r20e_google.t_body="";
   CAZR20CandTransport r20e_cal; r20e_cal.t_status=500; r20e_cal.t_headers=""; r20e_cal.t_body="";
   CAZServiceLoop r20e_loop; bool r20e_conf=r20e_pub && r20e_loop.Configure(AZ_DELIVERY_DISABLED,GetPointer(r20e_cloud),GetPointer(r20e_google),GetPointer(r20e_cal),NULL,NULL,NULL,r20e_home,r20e_binding,GetPointer(r20e_source),error);
   AZServiceSnapshot r20e_snap; bool r20e_s1=r20e_conf && r20e_loop.Step((datetime)r20_t0,r20e_snap,error);
   AZAssert(r20e_home_ok && r20e_pub && r20e_conf && r20e_s1 && !r20e_loop.CandidateRequestAcquired() && r20e_loop.LastError()=="operating_candidate_stale" && !FileIsExist(r20e_home+"clock-candidate-result.bin",FILE_COMMON),"round20_candidate_expired_refused");
}
#include "CandidateUsabilityCases.mqh"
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
   AZCandidateUsabilityCases();
   return "\"s3_runtime\":{\"calendar\":true,\"clock\":true,\"loop\":true,\"fair\":true}";
}
#endif
