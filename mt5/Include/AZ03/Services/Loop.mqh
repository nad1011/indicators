#ifndef AZ03_SERVICES_LOOP_MQH
#define AZ03_SERVICES_LOOP_MQH
#include "../Types.mqh"
#include "../ServiceInputs.mqh"
#include "Outbox.mqh"
#include "Telegram.mqh"
#include "DeliveryMode.mqh"
#include "Calendar.mqh"
#include "ClockEvidence.mqh"
#include "ClockProducer.mqh"
#include "../ClockProvisioning.mqh"
// S3 service loop — FROZEN wire contracts (see the S3 wire-contract freeze).
// One Step() performs at most one bounded HTTP request: a clock sample, a
// calendar fetch, or one delivery attempt. Requests are never retried
// inside a step, never unbounded, and the loop always returns between
// calls so a terminal stop is honoured promptly. Fairness: while a clock
// pair is being collected it completes first (at most two requests); any
// other due actions rotate in the fixed cycle delivery -> clock ->
// calendar, so a failing calendar (retry after 60 seconds) can never
// starve delivery, and a failing clock (retry after 60 seconds) can never
// starve the calendar. Outbox probing follows the S2 rotating scan; an
// event is only claimed inside Telegram delivery, never by probing.
// Durability: service-state.json (an Outbox-style schema/sha envelope)
// stores the published sequence/digest, the verified calendar (including
// its USD High windows), clock summary, config and next-attempt hints.
// service.bin itself is rebuilt from that checkpoint when it is missing
// or differs, so a crash between publication and checkpointing never
// silently restarts the sequence. Schedule hints are best-effort: after
// a restart every action whose hint has passed is simply due at once.
// The loop never writes credentials, never logs a secret, and never
// calls a trading API; the service program only publishes status and
// telemetry (service.bin + service-status.json).
// Provisioning files in the bound home (all fail-closed, last-good kept):
//   az03-services.config  key=value: server,login,symbol,magic,
//                         config_id,config_version (no secrets). Config
//                         ids/versions reject DEL (127) and stray spaces;
//                         every field rejects control characters.
// When delivery is enabled, credentials are reloaded in Step's config block
// (every 300 s, retry
// +60 s on any config/credential failure): file I/O only, no HTTP, so
// the one-request-per-Step rule is unaffected, and a failed reload
// keeps the last-good credentials (Credentials.mqh parses into locals
// and assigns only on success). Credential rotation therefore takes
// effect at the next config-block reload, not only at service restart.
// Checkpoint rebuild: either rebuild path attaches the loadable
// clockmap.bin whenever it loads and lets the full-snapshot digest
// check arbitrate. This matters because BuildSnapshot attaches the map
// whenever it is loaded, regardless of validation, while the checkpoint
// records only the validated-evidence map digest (empty until the
// first successful validation): a publication made after the first
// clock/calendar Step but before the first validation must still be
// rebuildable from a loadable map, and a substituted map cannot
// reproduce the published digest, so the genuinely unreproducible
// case still fails closed with service_state_recovery.
//   clockmap.bin          AZReadCommittedBinary wrapper, format
//                         "az03-clockmap-v1", payload = AZClockMap codec
//                         bytes. Clock readiness requires this map; the
//                         loop validates measurements against it and never
//                         rewrites it or derives an offset from machine UTC.
//   clock-policy.bin      AZReadCommittedBinary wrapper, format
//                         "az03-clock-policy-v1", payload =
//                         AZClockLeasePolicy codec bytes, confirmed=true,
//                         binding/config/map matching the loaded state.
//                         When present and valid, Step's clock action
//                         additionally acquires an operating lease per
//                         pair, flushes proof batches/head, and publishes
//                         v2 frames (pair -> lease -> proof flush -> head
//                         -> v2 frame, 300 s renew / 60 s failure retry);
//                         when absent or invalid, only the historical
//                         path runs. The service program must call
//                         SetBoundQuote with the latest bound quote before
//                         each Step for operating pairs.
//   az03-services.credentials  existing S1/S2 credential file (secrets).
// Published files:
//   service.bin           AZReadCommittedBinary wrapper, format
//                         "az03-service-v1", payload = AZServiceCode bytes
//                         (field order in ServiceInputs.mqh, frozen).
//   service.status.json   M1 monitor JSON, schema 1, positive sequence,
//                         exact binding; .json.commit carries schema 1,
//                         sequence and SHA256 of the exact body bytes.
struct AZServiceLoopStatus
{
   string outbox_status;
   string calendar_status;
   string clock_status;
   bool calendar_verified;
   bool clock_verified;
   bool stopping;
   long sequence;
   string last_error;
   string action;
   string config_id;
   string config_version;
   AZServiceLoopStatus() { outbox_status=""; calendar_status="waiting"; clock_status="waiting"; calendar_verified=false; clock_verified=false; stopping=false; sequence=0; last_error=""; action="idle"; config_id=""; config_version=""; }
};
struct AZServiceConfig
{
   AZBinding binding;
   string config_id;
   string config_version;
   bool loaded;
   AZServiceConfig() { config_id=""; config_version=""; loaded=false; }
};
bool AZPublishServiceSnapshot(const string home,const AZServiceSnapshot &snapshot,AZError &error)
{
   AZServiceSnapshot copy=snapshot; CAZBinaryIO io; uchar payload[];
   if(!AZServiceCode(io,copy) || !io.Bytes(payload)) return AZFail(error,"service_publish_encode","service snapshot encoding failed");
   string digest; if(!AZBinaryDigest(payload,digest)) return AZFail(error,"service_publish_encode","service snapshot digest failed");
   string hex=""; for(int i=0;i<ArraySize(payload);i++) hex+=StringFormat("%02x",payload[i]);
   CAZBinaryIO wrap; string format="az03-service-v1"; int n=ArraySize(payload); string marker="COMMITTED";
   if(!wrap.Text(format) || !wrap.Int(n) || !wrap.Text(hex) || !wrap.Text(digest) || !wrap.Text(marker)) return AZFail(error,"service_publish_encode","service snapshot wrapper failed");
   uchar bytes[]; if(!wrap.Bytes(bytes)) return AZFail(error,"service_publish_encode","service snapshot wrapper failed");
   int h=FileOpen(home+"service.bin.tmp",FILE_COMMON|FILE_WRITE|FILE_BIN);
   if(h==INVALID_HANDLE) return AZFail(error,"service_publish_write","service publication unavailable");
   ResetLastError(); bool ok=FileWriteArray(h,bytes,0,ArraySize(bytes))==(uint)ArraySize(bytes); FileFlush(h); ok=ok && GetLastError()==0; FileClose(h);
   if(!ok || !FileMove(home+"service.bin.tmp",FILE_COMMON,home+"service.bin",FILE_COMMON|FILE_REWRITE))
      return AZFail(error,"service_publish_write","service publication replacement failed");
   return true;
}
// Operating frame builder for the service program's operating Step:
// attach the lease, coverage and proof head (already flushed as
// immutable batches + head manifest, in that order) to a v1 base
// snapshot, with the current challenge echoed only when the pair began
// after that challenge was published. The caller owns pair acquisition
// (AZClockLeaseAcquire with bound before/after quotes), proof flushing
// and the 300 s renew / 60 s retry cadence; this builder only assembles
// the frame the EA runtime validates. It never adopts a different
// offset: the lease already binds the authorized policy offset.
bool AZServiceOperatingFrame(const AZServiceSnapshot &base,const AZClockLease &lease,const AZClockCoverage &coverage,const AZClockProofHead &proof_head,const string service_instance,const string consumer_instance,const string challenge_nonce,const long produced_uptime_msc,const long pair_uptime_msc,AZServiceSnapshot &frame,AZError &error)
{
   if(StringLen(service_instance)==0 || StringLen(consumer_instance)==0 || StringLen(challenge_nonce)==0 ||
      produced_uptime_msc<pair_uptime_msc || lease.service_instance!=service_instance || lease.consumer_instance!=consumer_instance ||
      lease.challenge_nonce!=challenge_nonce || lease.pair_uptime_msc!=pair_uptime_msc || proof_head.last_sequence<1)
      return AZFail(error,"operating_frame","frame must echo the current challenge and its own lease pair");
   frame=base; frame.service_instance=service_instance; frame.consumer_instance=consumer_instance; frame.challenge_nonce=challenge_nonce;
   frame.produced_uptime_msc=produced_uptime_msc; frame.pair_uptime_msc=pair_uptime_msc;
   frame.lease=lease; frame.coverage=coverage; frame.proof_head=proof_head;
   frame.clock_source_id=AZ03_CLOCK_LEASE_SOURCE_ID; frame.clock_source_version=AZ03_CLOCK_LEASE_SOURCE_VERSION;
   frame.clock_status="ready"; return true;
}
bool AZLoopEnvelopeRead(const string name,string &body)
{
   string raw,digest,actual; long schema; CAZServiceJson j;
   if(!AZServiceRead(name,raw) || !j.Parse(raw) || j.Type(0)!="object" || !j.Only(0,"schema|sha256|state_json") ||
      !j.Integer(0,"schema",schema) || schema!=1 || !j.String(0,"sha256",digest) || !j.String(0,"state_json",body) ||
      !AZServiceHash(body,actual) || digest!=actual) return false;
   return true;
}
// Binary file write for operating proof artifacts (batch/head files).
// Atomicity comes from content addressing plus the head commit point:
// a batch written without its head is an orphan no reader follows, and
// the head is written only after its batch and artifacts are on disk.
bool AZLoopWriteBinary(const string path,const uchar &bytes[],AZError &error)
{
   int h=FileOpen(path,FILE_COMMON|FILE_WRITE|FILE_BIN);
   if(h==INVALID_HANDLE) return AZFail(error,"operating_publish_write","operating proof publication unavailable");
   ResetLastError(); bool ok=FileWriteArray(h,bytes,0,ArraySize(bytes))==(uint)ArraySize(bytes); FileFlush(h); ok=ok && GetLastError()==0; FileClose(h);
   if(!ok) return AZFail(error,"operating_publish_write","operating proof publication failed");
   return true;
}
class CAZServiceLoop
{
private:
   IAZHttp *m_cloudflare;
   IAZHttp *m_google;
   IAZHttp *m_calendar_http;
   CAZCredentials *m_credentials;
   CAZOutbox *m_outbox;
   CAZTelegram *m_telegram;
   AZDeliveryMode m_delivery_mode;
   string m_home;
   AZBinding m_binding;
   AZServiceConfig m_config;
   AZServiceSnapshot m_snapshot;
   AZCalendar m_calendar;
   AZClockEvidence m_evidence;
   AZClockMap m_map;
   bool m_map_loaded;
   string m_map_digest;
   string m_evidence_map_digest;
   AZClockSample m_samples[];
   bool m_collecting;
   bool m_stop;
   bool m_clock_resolved;
   bool m_calendar_resolved;
   string m_calendar_fetch_status;
   long m_next_calendar;
   long m_next_clock;
   long m_next_config;
   long m_sequence;
   string m_digest;
   long m_calendar_verified_utc;
   long m_calendar_server_at_fetch;
   string m_last_action;
   string m_last_error;
   string m_last_served;
   // Operating process identity: a fresh instance and start uptime per
   // service start, published as clock-process.bin for the EA runtime.
   // The operating acquisition Step (pair -> lease -> proof flush ->
   // v2 frame) is wired in Step's clock action below; the service
   // program must call SetBoundQuote before Step for operating pairs
   // (production MT5 tick plumbing is the residual: Loop.Step receives
   // only server time today). While no operating policy is provisioned,
   // or no operating lease is held, the frozen Step cycle is unchanged
   // and keeps publishing v1 frames. Operating state is process-local
   // (like the EA runtime): on service restart the instance changes, so
   // the old lease cannot be reused and operating lease/coverage/head
   // are deliberately NOT persisted in service-state.json (whose
   // LoadCheckpoint Only() check enforces an exact 23-field body); the
   // first Step after restart republishes v1 until a fresh pair
   // completes, and the old v2 publication is superseded, never reused.
   string m_service_instance;
   long m_service_started_uptime;
   // Bound broker quote injection (SetBoundQuote): the latest quote the
   // service program observed. The clock pair's bracketing quotes are
   // the Step-level quotes at the first and second sample Steps.
   // ROUND14 Task 2: SetBoundQuote is HARNESS-COMPATIBILITY ONLY. It
   // can never satisfy per-request production proof: production proof
   // comes from the bound IAZClockObservationSource below (one fresh
   // SymbolInfoTick quote before and after EACH HTTP request). The
   // legacy pair-wide path that uses these quotes is kept only for
   // configurations without a bound observation source.
   AZQuote m_bound_quote; bool m_bound_quote_set;
   // ROUND14 Task 2/3: per-request production observation and proof.
   // NULL means the legacy pair-wide path is in use (harness and
   // unprovisioned configurations). When bound (via the Configure
   // overload), the clock action is owned by the producer and the
   // every-Step continuity poll runs on non-clock Steps too.
   IAZClockObservationSource *m_observation_source;
   CAZNativeClockObservationSource m_native_source;
   CAZClockProducer m_producer; bool m_producer_configured;
   AZClockChallenge m_producer_challenge;
   CAZFileProofStore m_proof_store; CAZClockProofWriter m_proof_writer;
   // Operator-provisioned operating policy (clock-policy.bin) and the
   // current-process operating acquisition. Assigned only on full
   // success (lease + coverage append + proof flush); any failure keeps
   // the previous lease/coverage/head and its original expiry.
   AZClockLeasePolicy m_operating_policy; bool m_operating_policy_loaded;
   // ROUND18 Item 2 (a): the candidate request this service process
   // acquired through AcquireClockCandidateRequest, and whether
   // acquisition happened. A result may only be published for an
   // acquired request, and acquisition is fail-closed on absence.
   AZClockCandidateRequest m_candidate_request; string m_candidate_digest; bool m_candidate_acquired;
   // ROUND20 Item 1: producer candidate mode (Section C L5, initial
   // ceremony). The candidate producer is a SEPARATE producer/writer
   // pair from the operating producer: it Configures under the
   // staged UNCONFIRMED policy (never a confirmed policy), runs a
   // pair only (PairStep, never Poll, so its coverage stays zero
   // rows), and its frame is published through the existing gated
   // PublishClockCandidateResult. m_candidate_published is set
   // only by a successful result publication; m_candidate_failed
   // records a terminal linkage failure for the current acquired
   // request (a fresh acquisition clears it). m_candidate_result
   // holds a built-but-unpublished frame so a failed publication
   // retries the SAME frame while it is still fresh (<=3000 ms);
   // once it ages past freshness the next step re-pairs instead
   // of republishing a frame Confirm must refuse as stale.
   CAZClockProducer m_candidate_producer; bool m_candidate_producer_configured;
   CAZFileProofStore m_candidate_store; CAZClockProofWriter m_candidate_writer;
   bool m_candidate_published; bool m_candidate_in_progress; bool m_candidate_failed;
   AZClockCandidateResult m_candidate_result; bool m_candidate_result_ready;
   // ROUND18 Item 2 (c): true when the last ConfigureProducer pass
   // needed the journal-tip repair to verify the export. It is
   // observability only: a repaired export still passed the full
   // tip verification before any acquisition.
   bool m_operating_policy_repaired;
   // ROUND16 Section C: true only when the loaded policy was verified
   // against a committed journal tip (journal.bin present in this
   // home). Descriptor-only loads (journal absent, e.g. standalone
   // service test homes) keep this false; production EA homes always
   // carry journal.bin because the service home IS the EA owner
   // directory (AZ03Network uses the same AZStorageDirectory root),
   // so production acquisition always journal-verifies. Tightening
   // journal-absent homes to refuse is RETAINED-OPEN by ROUND18
   // Item 2 (c) with the Windows lane (see ConfigureProducer):
   // standalone fixture behaviour is not proof of the production
   // authority gate, and the closure condition is confirmation of
   // the deployment-home equality on the real service host.
   bool m_operating_policy_journal_verified;
   AZClockLease m_operating_lease; AZClockCoverage m_operating_coverage; AZClockProofHead m_operating_head; bool m_operating_lease_valid;
   long m_operating_lease_sequence; long m_operating_next_sequence; string m_operating_last_digest;
   string m_operating_prev_batch_name; string m_operating_prev_batch_sha;
   string m_operating_consumer; string m_operating_nonce; long m_operating_pair_uptime; long m_operating_produced_uptime;
   // Pair-in-progress bracketing state for the operating proof flush.
   AZQuote m_pair_before_quote; long m_pair_before_uptime; bool m_pair_before_set; AZHttpReply m_pair_replies[2];
   bool ReloadOperatingPolicy(AZError &error)
   {
      uchar payload[]; AZClockLeasePolicy staged;
      if(!AZReadCommittedBinary(m_home+"clock-policy.bin","az03-clock-policy-v1",payload,error)) return false;
      CAZBinaryIO io; io.Decode(payload);
      if(!AZOperatingCodeAZClockLeasePolicy(io,staged) || !io.End()) return AZFail(error,"operating_policy_decode","complete bound clock policy required");
      if(!AZClockLeasePolicyValid(staged,error)) return false;
      if(!staged.confirmed) return AZFail(error,"operating_policy_unconfirmed","clock policy must be confirmed by the operator");
      if(!AZBindingSame(staged.binding,m_binding)) return AZFail(error,"operating_policy_binding","clock policy binding mismatch");
      if(m_map_loaded && staged.historical_digest!=m_map_digest) return AZFail(error,"operating_policy_map","clock policy must bind the loaded clock map");
      if(m_config.loaded && (staged.config_id!=m_config.config_id || staged.config_version!=m_config.config_version)) return AZFail(error,"operating_policy_config","clock policy must identify the loaded configuration");
      // ROUND16 Section C (task 4): a confirmed=true policy file
      // alone is INSUFFICIENT. The authority descriptor must exist
      // and must name the exact policy bytes, binding, configuration
      // and (when a map is loaded) history. Absent, torn and foreign
      // descriptors refuse BEFORE any acquisition; the journal-tip
      // check runs at ConfigureProducer (acquisition gate) below.
      uchar authority_payload[]; AZClockPolicyAuthority authority; AZError authority_error;
      if(!AZReadCommittedBinary(m_home+"clock-policy-authority.bin",AZ03_CLOCK_POLICY_AUTHORITY_WRAPPER,authority_payload,authority_error))
         return AZFail(error,"operating_policy_authority_absent","committed policy authority descriptor unavailable");
      CAZBinaryIO aio; aio.Decode(authority_payload);
      if(!AZProvisioningCodeAZClockPolicyAuthority(aio,authority) || !aio.End())
         return AZFail(error,"operating_policy_torn","complete policy authority descriptor required");
      if(!AZVerifyPolicyAuthorityDescriptor(staged,authority,m_binding,m_config.loaded ? m_config.config_id : "",m_config.loaded ? m_config.config_version : "",m_map_loaded ? m_map_digest : "",error)) return false;
      m_operating_policy=staged; m_operating_policy_loaded=true; m_operating_policy_journal_verified=false; return true;
   }
   bool OperatingProofPayload(const AZClockQuoteProof &q,uchar &payload[],AZError &error)
   {
      CAZBinaryIO io; AZClockQuoteProof copy=q;
      if(!AZOperatingCodeAZClockQuoteProof(io,copy) || !io.Bytes(payload)) return AZFail(error,"operating_encode","quote proof encoding failed");
      return true;
   }
   bool OperatingProofPayload(const AZClockHttpProof &h,uchar &payload[],AZError &error)
   {
      CAZBinaryIO io; AZClockHttpProof copy=h;
      if(!AZOperatingCodeAZClockHttpProof(io,copy) || !io.Bytes(payload)) return AZFail(error,"operating_encode","HTTP proof encoding failed");
      return true;
   }
   bool OperatingProofPayload(const AZClockLeaseProof &l,uchar &payload[],AZError &error)
   {
      CAZBinaryIO io; AZClockLeaseProof copy=l;
      if(!AZOperatingCodeAZClockLeaseProof(io,copy) || !io.Bytes(payload)) return AZFail(error,"operating_encode","lease proof encoding failed");
      return true;
   }
   bool OperatingProofPayload(const AZClockStepProof &s,uchar &payload[],AZError &error)
   {
      CAZBinaryIO io; AZClockStepProof copy=s;
      if(!AZOperatingCodeAZClockStepProof(io,copy) || !io.Bytes(payload)) return AZFail(error,"operating_encode","step proof encoding failed");
      return true;
   }
   // Operating acquisition for one completed pair, in design order:
   // lease -> coverage append -> proof flush (batch, artifacts, head)
   // -> memory commit. Nothing is assigned until the head is written,
   // so any failure keeps the old lease/coverage/head and the original
   // expiry; a retry can never extend it (leases are immutable structs
   // and expiry is always observed_utc + 600).
   // Residual, stated honestly: per-request bracketing quotes are not
   // available in Loop.Step's current signature, so the wired Step uses
   // the two Step-level quotes as the pair's bracketing quotes for both
   // HTTP proofs. That satisfies AZClockLeaseAcquire's pair-level
   // bracket check but does not prove per-request bracketing to the
   // same standard as the design's "fresh tick before and after each
   // request"; production MT5 tick plumbing is the outstanding design
   // decision. Service-side build/reference binding is likewise an
   // operator-provisioning responsibility: the Loop has no build or
   // reference constants to compare policy.build_hash/reference_hash
   // against (the EA side still checks them in its Controller policy
   // branch); only the 64-hex format is checked by policy validation.
   bool TryOperatingAcquire(const long now_server,AZError &error)
   {
      if(!m_operating_policy_loaded) return AZFail(error,"operating_policy_absent","operating policy not provisioned");
      if(!m_pair_before_set || !m_bound_quote_set) return AZFail(error,"operating_quote","bound bracketing quotes required for operating acquisition");
      AZClockLeasePolicy policy=m_operating_policy;
      if(!AZClockLeasePolicyValid(policy,error)) return false;
      if(!policy.confirmed || !AZBindingSame(policy.binding,m_binding)) return AZFail(error,"operating_policy_binding","operating policy must be confirmed and bound");
      if(!m_map_loaded || policy.historical_digest!=m_map_digest) return AZFail(error,"operating_policy_map","operating policy must bind the loaded clock map");
      if(m_config.loaded && (policy.config_id!=m_config.config_id || policy.config_version!=m_config.config_version)) return AZFail(error,"operating_policy_config","operating policy must identify the loaded configuration");
      AZClockChallenge challenge; if(!AZReadClockChallenge(m_home,challenge,error)) return false;
      if(!AZBindingSame(challenge.binding,m_binding)) return AZFail(error,"operating_challenge_binding","clock challenge binding mismatch");
      long observed_utc=MathMin(m_samples[0].reference_utc,m_samples[1].reference_utc);
      long pair_uptime=(long)GetTickCount64();
      string prev_digest="";
      if(m_operating_lease_valid && !AZOperatingLeaseDigest(m_operating_lease,prev_digest,error)) return false;
      AZClockLease lease;
      if(!AZClockLeaseAcquire(m_samples,m_pair_before_quote,m_bound_quote,policy,m_map,m_binding,m_service_instance,challenge.consumer_instance,challenge.nonce,pair_uptime,observed_utc,m_operating_lease_sequence+1,prev_digest,lease,error)) return false;
      AZClockRow row; row.server_from=m_pair_before_quote.server_epoch; row.server_until=m_bound_quote.server_epoch;
      row.utc_from=row.server_from-policy.offset_seconds; row.utc_until=row.server_until-policy.offset_seconds;
      row.offset_seconds=policy.offset_seconds; row.provenance="operating"; row.version="v1";
      if(!AZClockRowValid(row,error)) return false;
      // Predicted sequences: quote, http, http, lease, quote, step.
      long base_seq=m_operating_next_sequence, lease_seq=base_seq+3, step_seq=base_seq+5;
      // ROUND14 Task 4: records must carry the digest-qualified
      // lineage id (AZClockLineageId), or the cursor refuses them as
      // unknown and the anti-aliasing check at OperatingClock 1426
      // refuses the active lease record. The bare generation form
      // never replays against a producer lineage.
      string lineage_id=""; if(!AZClockLineageId(policy,lineage_id,error)) return false;
      AZClockQuoteProof before_proof,after_proof;
      before_proof.symbol=m_binding.symbol; before_proof.server_msc=m_pair_before_quote.server_epoch*1000; before_proof.observed_uptime_msc=m_pair_before_uptime; before_proof.active_lease_record=lease_seq; before_proof.bid=m_pair_before_quote.bid; before_proof.ask=m_pair_before_quote.ask;
      after_proof.symbol=m_binding.symbol; after_proof.server_msc=m_bound_quote.server_epoch*1000; after_proof.observed_uptime_msc=pair_uptime; after_proof.active_lease_record=lease_seq; after_proof.bid=m_bound_quote.bid; after_proof.ask=m_bound_quote.ask;
      AZClockHttpProof proofs[2];
      for(int i=0;i<2;i++)
      {
         uchar body_bytes[]; int body_len=StringToCharArray(m_pair_replies[i].body,body_bytes,0,WHOLE_ARRAY,CP_UTF8)-1;
         if(body_len<0) body_len=0; ArrayResize(body_bytes,body_len);
         string body_sha=""; if(!AZBinaryDigest(body_bytes,body_sha)) return AZFail(error,"operating_encode","HTTP body digest failed");
         proofs[i].source=m_samples[i].source; proofs[i].status=m_pair_replies[i].status; proofs[i].response_headers=m_pair_replies[i].headers;
         proofs[i].response_body_sha256=body_sha; proofs[i].request_start_uptime_msc=m_pair_replies[i].start_msc; proofs[i].request_end_uptime_msc=m_pair_replies[i].end_msc;
         proofs[i].before=before_proof; proofs[i].after=after_proof;
      }
      AZClockLeaseProof lease_proof; lease_proof.lease=lease; lease_proof.cloudflare_http_record=base_seq+1; lease_proof.google_http_record=base_seq+2;
      AZClockStepProof step_proof; step_proof.from_quote_record=base_seq; step_proof.to_quote_record=base_seq+4; step_proof.lease_record=lease_seq; step_proof.row=row;
      AZClockProofRecord records[]; ArrayResize(records,6); string prev=m_operating_last_digest;
      string kinds[6]={"quote","http","http","lease","quote","step"};
      for(int i=0;i<6;i++)
      {
         records[i].binding=m_binding; records[i].sequence=base_seq+i; records[i].lineage_id=lineage_id; records[i].kind=kinds[i]; records[i].previous_digest=prev;
         uchar payload[];
         if(i==0) { if(!OperatingProofPayload(before_proof,payload,error)) return false; }
         else if(i==1 || i==2) { if(!OperatingProofPayload(proofs[i-1],payload,error)) return false; }
         else if(i==3) { if(!OperatingProofPayload(lease_proof,payload,error)) return false; }
         else if(i==4) { if(!OperatingProofPayload(after_proof,payload,error)) return false; }
         else if(!OperatingProofPayload(step_proof,payload,error)) return false;
         ArrayCopy(records[i].payload,payload);
         if(!AZOperatingProofRecordDigest(records[i],records[i].digest,error)) return false;
         prev=records[i].digest;
      }
      AZClockCoverage original;
      if(m_operating_lease_valid) original=m_operating_coverage;
      else { original.binding=m_binding; original.historical_digest=m_map_digest; original.previous_digest=""; original.policy_generation=policy.generation; original.sequence=0; original.digest=""; }
      AZClockCoverage proposed=original;
      int on=ArraySize(original.rows);
      proposed.previous_digest=on>0 ? original.digest : "";
      ArrayResize(proposed.rows,on+1); proposed.rows[on]=row;
      ArrayResize(proposed.row_proof_records,on+1); proposed.row_proof_records[on]=step_seq;
      ArrayResize(proposed.proof_chain_digests,on+1); proposed.proof_chain_digests[on]=records[5].digest;
      proposed.sequence=on+1;
      string proposed_digest=""; if(!AZOperatingCoverageDigest(proposed,proposed_digest,error)) return false;
      proposed.digest=proposed_digest;
      if(!AZClockCoverageAppend(original,proposed,m_map,error)) return false;
      uchar wrapped[]; string batch_name="";
      if(!AZOperatingEncodeProofBatch(records,m_operating_prev_batch_name,m_operating_prev_batch_sha,wrapped,batch_name,error)) return false;
      string batch_sha=""; if(!AZBinaryDigest(wrapped,batch_sha)) return AZFail(error,"operating_encode","proof batch digest failed");
      string absolute_home=TerminalInfoString(TERMINAL_COMMONDATA_PATH)+"\\Files\\"+m_home;
      if(!AZOperatingProofPathCapacity(absolute_home,error)) return false;
      FolderCreate(m_home+"clock-proof",FILE_COMMON); FolderCreate(m_home+"clock-proof/artifacts",FILE_COMMON);
      if(!AZLoopWriteBinary(m_home+"clock-proof/"+batch_name,wrapped,error)) return false;
      for(int i=0;i<2;i++)
      {
         uchar body_bytes[]; int body_len=StringToCharArray(m_pair_replies[i].body,body_bytes,0,WHOLE_ARRAY,CP_UTF8)-1;
         if(body_len<0) body_len=0; ArrayResize(body_bytes,body_len);
         string body_sha=""; AZBinaryDigest(body_bytes,body_sha);
         if(!AZLoopWriteBinary(m_home+"clock-proof/artifacts/"+body_sha,body_bytes,error)) return false;
      }
      AZClockProofHead head; head.binding=m_binding;
      head.first_sequence=m_operating_lease_valid ? m_operating_head.first_sequence : base_seq;
      head.last_sequence=step_seq; head.last_digest=records[5].digest; head.last_batch_name=batch_name; head.last_batch_sha256=batch_sha;
      head.retained_record_count=(m_operating_lease_valid ? m_operating_head.retained_record_count : 0)+6;
      head.retained_byte_count=(m_operating_lease_valid ? m_operating_head.retained_byte_count : 0)+ArraySize(wrapped);
      AZClockProofHead full; uchar head_wrapped[];
      if(!AZOperatingEncodeProofHead(head,head_wrapped,full,error)) return false;
      if(!AZLoopWriteBinary(m_home+"clock-proof-head.bin",head_wrapped,error)) return false;
      m_operating_lease=lease; m_operating_coverage=proposed; m_operating_head=full; m_operating_lease_valid=true;
      m_operating_lease_sequence=lease.sequence; m_operating_next_sequence=step_seq+1; m_operating_last_digest=records[5].digest;
      m_operating_prev_batch_name=batch_name; m_operating_prev_batch_sha=batch_sha;
      m_operating_consumer=challenge.consumer_instance; m_operating_nonce=challenge.nonce;
      m_operating_pair_uptime=pair_uptime; m_operating_produced_uptime=(long)GetTickCount64();
      return true;
   }
   string m_outbox_status;
   bool ParseConfig(const string text,AZServiceConfig &config,AZError &error)
   {
      AZServiceConfig parsed; string lines[]; int n=StringSplit(text,'\n',lines),seen=0;
      for(int i=0;i<n;i++)
      {
         string line=lines[i]; int len=StringLen(line);
         if(len>0 && StringSubstr(line,len-1)=="\r") line=StringSubstr(line,0,len-1);
         if(StringLen(line)==0 && i==n-1) continue;
         int eq=StringFind(line,"=");
         if(eq<=0) return AZFail(error,"service_config_malformed","malformed service config line");
         string key=StringSubstr(line,0,eq),value=StringSubstr(line,eq+1); int bit=0;
         if(key=="server") { bit=1; parsed.binding.server=value; }
         else if(key=="login") { bit=2; parsed.binding.login=value; }
         else if(key=="symbol") { bit=4; parsed.binding.symbol=value; }
         else if(key=="magic") { bit=8; parsed.binding.magic=value; }
         else if(key=="config_id") { bit=16; parsed.config_id=value; }
         else if(key=="config_version") { bit=32; parsed.config_version=value; }
         else return AZFail(error,"service_config_malformed","unknown service config key");
         if((seen&bit)!=0 || StringLen(value)==0) return AZFail(error,"service_config_malformed","duplicate or empty service config field");
         seen|=bit;
         for(int j=0;j<StringLen(value);j++)
         {
            ushort c=StringGetCharacter(value,j);
            if(c<32 || c==127) return AZFail(error,"service_config_malformed","control character in service config field");
            if((key=="config_id" || key=="config_version") && c==32) return AZFail(error,"service_config_malformed","whitespace in service config id or version");
         }
      }
      if(seen!=63 || !AZBindingValid(parsed.binding)) return AZFail(error,"service_config_incomplete","complete service config binding required");
      if(!AZServiceBindingMatches(parsed.binding,m_binding)) return AZFail(error,"service_config_binding","service config binding differs from loop binding");
      parsed.loaded=true; config=parsed; return true;
   }
   bool ReloadClockMap(AZError &error)
   {
      uchar payload[]; AZClockMap staged;
      if(!AZReadCommittedBinary(m_home+"clockmap.bin","az03-clockmap-v1",payload,error)) return false;
      CAZBinaryIO io; io.Decode(payload);
      if(!AZStateCodeAZClockMap(io,staged) || !io.End() || !staged.verified || StringLen(staged.id)==0 || StringLen(staged.map_version)==0)
         return AZFail(error,"service_clock_map","provisioned clock map is incomplete");
      string digest; if(!AZClockMapDigest(staged,digest)) return AZFail(error,"service_clock_map","provisioned clock map digest failed");
      m_map=staged; m_map_loaded=true; m_map_digest=digest; return true;
   }
   long UtcNowEstimate(const long now_server)
   {
      if(m_map_loaded)
      {
         datetime mapped=0; AZError ignored;
         if(AZMapTime(now_server,m_map,mapped,ignored)) return (long)mapped;
      }
      if(m_calendar.verified && m_calendar_server_at_fetch>0 && m_calendar_verified_utc>0)
         return m_calendar_verified_utc+(now_server-m_calendar_server_at_fetch);
      return -1;
   }
   string CalendarStatusNow(const long now_server)
   {
      if(m_calendar.verified)
      {
         long utc=UtcNowEstimate(now_server);
         if(utc>=0 && utc>=m_calendar.from_utc && utc<m_calendar.until_utc && utc>=m_calendar_verified_utc &&
            utc-m_calendar_verified_utc<=43200) return "ready";
         if(!m_calendar_resolved && m_sequence>0) return m_snapshot.calendar_status;
         return "stale";
      }
      if(!m_calendar_resolved && m_sequence>0) return m_snapshot.calendar_status;
      if(m_calendar_fetch_status=="empty") return "empty";
      if(m_calendar_fetch_status=="failed") return "failed";
      return "waiting";
   }
   string ClockStatusNow(const long now_server)
   {
      if(m_evidence.verified && m_map_loaded && m_map_digest==m_evidence_map_digest && now_server<m_evidence.expires_server)
         return "ready";
      if(!m_clock_resolved && m_sequence>0) return m_snapshot.clock_status;
      if(m_evidence.verified && now_server>=m_evidence.expires_server) return "stale";
      return "waiting";
   }
   AZCalendarEvidence CalendarEvidence()
   {
      AZCalendarEvidence e; e.binding=m_binding; e.id=""; e.source_id="";
      if(StringLen(m_calendar.week_id)>0) { e.id=m_calendar.week_id; e.source_id=m_calendar.source_id; e.from_utc=m_calendar.from_utc; e.until_utc=m_calendar.until_utc; ArrayResize(e.events,ArraySize(m_calendar.events)); for(int i=0;i<ArraySize(m_calendar.events);i++) e.events[i]=m_calendar.events[i]; }
      return e;
   }
   AZServiceSnapshot BuildSnapshot(const long now_server)
   {
      AZServiceSnapshot s; s.binding=m_binding; s.id="az03-service-v1"; s.sequence=m_sequence; s.clock_proof_id="";
      s.produced_server=m_snapshot.produced_server; s.expires_server=m_snapshot.expires_server;
      s.clock_status=ClockStatusNow(now_server); s.calendar_status=CalendarStatusNow(now_server);
      if(m_map_loaded) s.clock=m_map;
      s.calendar=CalendarEvidence();
      s.clock_source_id=AZ03_CLOCK_SOURCE_ID; s.clock_source_version=AZ03_CLOCK_SOURCE_VERSION;
      if(m_evidence.verified && m_map_loaded && m_map_digest==m_evidence_map_digest)
      {
         s.clock_proof_id=m_evidence.proof_id; s.clock_observed_server=m_evidence.observed_server; s.clock_expires_server=m_evidence.expires_server;
      }
      if(m_config.loaded) { s.config_id=m_config.config_id; s.config_version=m_config.config_version; }
      // Operating attach (current-process acquisition only): only when
      // a valid lease is held and the snapshot server time is inside
      // its half-open server window. Otherwise the v1 historical base
      // above is published unchanged, preserving the historical path
      // and the full-flat clock_extension behaviour. A builder failure
      // likewise falls back to v1 rather than blocking publication.
      if(m_operating_lease_valid && now_server>=m_operating_lease.observed_server && now_server<m_operating_lease.expires_server)
      {
         AZServiceSnapshot frame; AZError op_error;
         if(AZServiceOperatingFrame(s,m_operating_lease,m_operating_coverage,m_operating_head,m_service_instance,m_operating_consumer,m_operating_nonce,m_operating_produced_uptime,m_operating_pair_uptime,frame,op_error)) s=frame;
      }
      return s;
   }
   bool WriteStatus(const long now_server)
   {
      // Before the first committed service publication, status remains
      // unavailable. The monitor requires a positive committed sequence.
      if(m_sequence<=0) return true;
      string json="{\"schema\":1,\"producer_schema\":\"az03.service.status.v1\",\"binding\":"+AZServiceBindingJSON(m_binding)+
         ",\"sequence\":"+IntegerToString(m_sequence)+",\"clock_status\":"+AZJsonString(ClockStatusNow(now_server))+
         ",\"calendar_status\":"+AZJsonString(CalendarStatusNow(now_server))+",\"outbox\":"+AZJsonString(m_outbox_status)+
         ",\"delivery_mode\":"+AZJsonString(m_delivery_mode==AZ_DELIVERY_TELEGRAM ? "telegram" : "disabled")+
         ",\"config_id\":"+AZJsonString(m_config.loaded ? m_config.config_id : "")+",\"config_version\":"+AZJsonString(m_config.loaded ? m_config.config_version : "")+
         ",\"clock_proof_id\":"+AZJsonString(m_evidence.proof_id)+",\"calendar_id\":"+AZJsonString(m_calendar.week_id)+
         ",\"produced_server\":"+IntegerToString(m_snapshot.produced_server)+",\"expires_server\":"+IntegerToString(m_snapshot.expires_server)+
         ",\"last_error\":"+AZJsonString(m_last_error)+",\"stopping\":"+(m_stop ? "true" : "false")+",\"action\":"+AZJsonString(m_last_action)+"}";
      string digest;
      if(!AZServiceHash(json,digest) || !AZServiceWrite(m_home+"service.status.json",json)) return false;
      // Each replacement is atomic; publish the commit marker last. A
      // crash between them leaves a checksum mismatch for the reader,
      // never a partly published status accepted as current evidence.
      string marker="{\"schema\":1,\"sequence\":"+IntegerToString(m_sequence)+",\"sha256\":"+AZJsonString(digest)+"}";
      return AZServiceWrite(m_home+"service.status.json.commit",marker);
   }
   string CheckpointJson()
   {
      string events="[";
      for(int i=0;i<ArraySize(m_calendar.events);i++)
      {
         AZCalendarEvent e=m_calendar.events[i]; if(i>0) events+=",";
         events+="{\"id\":"+AZJsonString(e.id)+",\"currency\":"+AZJsonString(e.currency)+",\"from_utc\":"+IntegerToString(e.from_utc)+",\"until_utc\":"+IntegerToString(e.until_utc)+"}";
      }
      events+="]";
      return "{\"binding\":"+AZServiceBindingJSON(m_binding)+",\"sequence\":"+IntegerToString(m_sequence)+",\"digest\":"+AZJsonString(m_digest)+
         ",\"produced_server\":"+IntegerToString(m_snapshot.produced_server)+",\"expires_server\":"+IntegerToString(m_snapshot.expires_server)+
         ",\"config_id\":"+AZJsonString(m_config.loaded ? m_config.config_id : "")+",\"config_version\":"+AZJsonString(m_config.loaded ? m_config.config_version : "")+
         ",\"next_calendar_server\":"+IntegerToString(m_next_calendar)+",\"next_clock_server\":"+IntegerToString(m_next_clock)+",\"next_config_server\":"+IntegerToString(m_next_config)+
         ",\"calendar_id\":"+AZJsonString(m_calendar.week_id)+",\"calendar_source_id\":"+AZJsonString(m_calendar.source_id)+
         ",\"calendar_from_utc\":"+IntegerToString(m_calendar.from_utc)+",\"calendar_until_utc\":"+IntegerToString(m_calendar.until_utc)+
         ",\"calendar_verified_utc\":"+IntegerToString(m_calendar_verified_utc)+",\"calendar_server_at_fetch\":"+IntegerToString(m_calendar_server_at_fetch)+
         ",\"calendar_status\":"+AZJsonString(m_snapshot.calendar_status)+",\"clock_status\":"+AZJsonString(m_snapshot.clock_status)+
         ",\"clock_proof_id\":"+AZJsonString(m_evidence.proof_id)+",\"clock_observed_server\":"+IntegerToString(m_evidence.observed_server)+
         ",\"clock_expires_server\":"+IntegerToString(m_evidence.expires_server)+",\"clock_map_digest\":"+AZJsonString(m_evidence_map_digest)+
         ",\"calendar_events\":"+events+"}";
   }
   bool SaveCheckpoint()
   {
      string body=CheckpointJson(),digest;
      return AZServiceHash(body,digest) && AZServiceWrite(m_home+"service-state.json",
         "{\"schema\":1,\"sha256\":"+AZJsonString(digest)+",\"state_json\":"+AZJsonString(body)+"}");
   }
   bool LoadCheckpoint(AZError &error)
   {
      string body; CAZServiceJson j;
      if(!AZLoopEnvelopeRead(m_home+"service-state.json",body) || !j.Parse(body) || j.Type(0)!="object" ||
         !j.Only(0,"binding|sequence|digest|produced_server|expires_server|config_id|config_version|next_calendar_server|next_clock_server|next_config_server|calendar_id|calendar_source_id|calendar_from_utc|calendar_until_utc|calendar_verified_utc|calendar_server_at_fetch|calendar_status|clock_status|clock_proof_id|clock_observed_server|clock_expires_server|clock_map_digest|calendar_events") ||
         !AZServiceBindingJSONMatches(j,j.Find(0,"binding"),m_binding))
         return AZFail(error,"service_state_corrupt","durable service checkpoint refused; never reset");
      long sequence=0,produced=0,expires=0,next_cal=0,next_clock=0,next_cfg=0,cal_from=0,cal_until=0,cal_verified=0,cal_server=0,clk_obs=0,clk_exp=0;
      string digest,config_id,config_version,cal_id,cal_source,cal_status,clk_status,clk_proof,clk_digest;
      if(!j.Integer(0,"sequence",sequence) || sequence<0 || !j.String(0,"digest",digest) ||
         !j.Integer(0,"produced_server",produced) || !j.Integer(0,"expires_server",expires) ||
         !j.String(0,"config_id",config_id) || !j.String(0,"config_version",config_version) ||
         !j.Integer(0,"next_calendar_server",next_cal) || !j.Integer(0,"next_clock_server",next_clock) || !j.Integer(0,"next_config_server",next_cfg) ||
         !j.String(0,"calendar_id",cal_id) || !j.String(0,"calendar_source_id",cal_source) ||
         !j.Integer(0,"calendar_from_utc",cal_from) || !j.Integer(0,"calendar_until_utc",cal_until) ||
         !j.Integer(0,"calendar_verified_utc",cal_verified) || !j.Integer(0,"calendar_server_at_fetch",cal_server) ||
         !j.String(0,"calendar_status",cal_status) || !j.String(0,"clock_status",clk_status) ||
         !j.String(0,"clock_proof_id",clk_proof) || !j.Integer(0,"clock_observed_server",clk_obs) || !j.Integer(0,"clock_expires_server",clk_exp) ||
         !j.String(0,"clock_map_digest",clk_digest))
         return AZFail(error,"service_state_corrupt","durable service checkpoint fields refused");
      int events_node=j.Find(0,"calendar_events");
      if(j.Type(events_node)!="array") return AZFail(error,"service_state_corrupt","checkpoint calendar events refused");
      AZCalendar cal; cal.week_id=cal_id; cal.source_id=cal_source; cal.from_utc=cal_from; cal.until_utc=cal_until;
      cal.verified_utc=cal_verified; cal.verified=(cal_status=="ready" && StringLen(cal_id)>0);
      int count=j.ChildCount(events_node);
      if(count>256) return AZFail(error,"service_state_corrupt","checkpoint calendar events exceed bound");
      ArrayResize(cal.events,count);
      for(int i=0;i<count;i++)
      {
         int node=j.Child(events_node,i); string id,currency; long from=0,until=0;
         if(j.Type(node)!="object" || !j.Only(node,"id|currency|from_utc|until_utc") || !j.String(node,"id",id) ||
            !j.String(node,"currency",currency) || !j.Integer(node,"from_utc",from) || !j.Integer(node,"until_utc",until))
            return AZFail(error,"service_state_corrupt","checkpoint calendar event refused");
         cal.events[i].id=id; cal.events[i].currency=currency; cal.events[i].from_utc=from; cal.events[i].until_utc=until;
      }
      cal.event_count=count;
      m_sequence=sequence; m_digest=digest; m_next_calendar=next_cal; m_next_clock=next_clock; m_next_config=next_cfg;
      m_calendar=cal; m_calendar_verified_utc=cal_verified; m_calendar_server_at_fetch=cal_server;
      m_evidence_map_digest=clk_digest;
      if(StringLen(clk_proof)>0) { m_evidence.verified=true; m_evidence.proof_id=clk_proof; m_evidence.observed_server=clk_obs; m_evidence.expires_server=clk_exp; m_evidence.source_id=AZ03_CLOCK_SOURCE_ID; m_evidence.source_version=AZ03_CLOCK_SOURCE_VERSION; }
      if(StringLen(config_id)>0) { m_config.loaded=true; m_config.binding=m_binding; m_config.config_id=config_id; m_config.config_version=config_version; }
      m_clock_resolved=true; m_calendar_resolved=true;
      // The checkpoint is the durable truth for the last publication, so
      // the in-memory snapshot is restored from it (clock map bytes live
      // in clockmap.bin and are re-attached by either rebuild path below
      // whenever the map loads; the digest check there arbitrates).
      m_snapshot.binding=m_binding; m_snapshot.id="az03-service-v1"; m_snapshot.sequence=sequence;
      m_snapshot.produced_server=produced; m_snapshot.expires_server=expires;
      m_snapshot.clock_status=clk_status; m_snapshot.calendar_status=cal_status;
      m_snapshot.calendar.binding=m_binding; m_snapshot.calendar.id=cal_id; m_snapshot.calendar.source_id=cal_source;
      m_snapshot.calendar.from_utc=cal_from; m_snapshot.calendar.until_utc=cal_until;
      ArrayResize(m_snapshot.calendar.events,ArraySize(cal.events));
      for(int i=0;i<ArraySize(cal.events);i++) m_snapshot.calendar.events[i]=cal.events[i];
      m_snapshot.clock_proof_id=clk_proof; m_snapshot.clock_observed_server=clk_obs; m_snapshot.clock_expires_server=clk_exp;
      m_snapshot.clock_source_id=AZ03_CLOCK_SOURCE_ID; m_snapshot.clock_source_version=AZ03_CLOCK_SOURCE_VERSION;
      m_snapshot.config_id=config_id; m_snapshot.config_version=config_version;
      return true;
   }
   bool PublishIfChanged(const long now_server,AZError &error)
   {
      if(now_server<=0) return AZFail(error,"service_clock_unavailable","broker server time required for publication");
      AZServiceSnapshot candidate=BuildSnapshot(now_server);
      if(m_sequence>0)
      {
         string compared; if(!AZServiceDigestAny(candidate,compared)) return AZFail(error,"service_publish_encode","service snapshot digest failed");
         bool extend=m_snapshot.expires_server>0 && now_server>=m_snapshot.expires_server-3600;
         if(compared==m_digest && !extend) return true;
         candidate.sequence=m_sequence+1;
      }
      else candidate.sequence=1;
      candidate.produced_server=now_server; candidate.expires_server=now_server+43200;
      // Operating frames publish under the v2 wrapper; historical frames
      // keep the frozen v1 publication byte-for-byte.
      if(AZServiceHasOperating(candidate)) { if(!AZPublishServiceSnapshotV2(m_home,candidate,error)) return false; }
      else if(!AZPublishServiceSnapshot(m_home,candidate,error)) return false;
      m_sequence=candidate.sequence; m_snapshot=candidate;
      if(!AZServiceDigestAny(candidate,m_digest)) return AZFail(error,"service_publish_encode","service snapshot digest failed");
      m_outbox_status=m_delivery_mode==AZ_DELIVERY_TELEGRAM ? m_outbox.StatusSummary() : "disabled";
      if(!SaveCheckpoint()) return AZFail(error,"service_state_write","service checkpoint failed after publication");
      if(!WriteStatus(now_server)) return AZFail(error,"service_state_write","service status publication failed");
      return true;
   }
public:
   CAZServiceLoop() { m_cloudflare=NULL; m_google=NULL; m_calendar_http=NULL; m_credentials=NULL; m_outbox=NULL; m_telegram=NULL; m_delivery_mode=AZ_DELIVERY_DISABLED; m_home=""; m_map_loaded=false; m_map_digest=""; m_evidence_map_digest=""; m_collecting=false; m_stop=false; m_clock_resolved=false; m_calendar_resolved=false; m_calendar_fetch_status=""; m_next_calendar=0; m_next_clock=0; m_next_config=0; m_sequence=0; m_digest=""; m_calendar_verified_utc=0; m_calendar_server_at_fetch=0; m_last_action="idle"; m_last_error=""; m_last_served=""; m_outbox_status=""; m_bound_quote_set=false; m_operating_policy_loaded=false; m_operating_policy_journal_verified=false; m_operating_policy_repaired=false; m_candidate_acquired=false; m_candidate_digest=""; m_candidate_producer_configured=false; m_candidate_published=false; m_candidate_in_progress=false; m_candidate_failed=false; m_candidate_result_ready=false; m_operating_lease_valid=false; m_operating_lease_sequence=0; m_operating_next_sequence=1; m_operating_last_digest=""; m_operating_prev_batch_name=""; m_operating_prev_batch_sha=""; m_operating_pair_uptime=0; m_operating_produced_uptime=0; m_pair_before_set=false; m_pair_before_uptime=0; m_observation_source=NULL; m_producer_configured=false; }
   bool Configure(const AZDeliveryMode delivery_mode,IAZHttp *cloudflare,IAZHttp *google,IAZHttp *calendar_http,CAZCredentials *credentials,CAZOutbox *outbox,CAZTelegram *telegram,const string home,const AZBinding &binding,AZError &error)
   {
      // ROUND18 Item 3 (d): the root is reconstructed from the
      // home by segment parsing (AZStorageRootFromHome), never by
      // fixed offsets: this accepts the long fixture root, the
      // short fixture root, and the production root alike, and
      // AZStorageDirectory below still enforces the namespace.
      string root="",expected_home;
      if(!AZStorageRootFromHome(home,root,error)) return AZFail(error,"service_loop_config","explicit delivery mode, bound home and clock/calendar transports required");
      if(CheckPointer(cloudflare)==POINTER_INVALID || CheckPointer(google)==POINTER_INVALID || CheckPointer(calendar_http)==POINTER_INVALID ||
         (delivery_mode!=AZ_DELIVERY_DISABLED && delivery_mode!=AZ_DELIVERY_TELEGRAM) ||
         !AZStorageDirectory(root,binding,expected_home,error) || expected_home!=home)
         return AZFail(error,"service_loop_config","explicit delivery mode, bound home and clock/calendar transports required");
      if(delivery_mode==AZ_DELIVERY_TELEGRAM &&
         (CheckPointer(credentials)==POINTER_INVALID || CheckPointer(outbox)==POINTER_INVALID || CheckPointer(telegram)==POINTER_INVALID ||
          !credentials.BindingMatches(binding) || !outbox.BindingMatches(binding) || home!=outbox.Home() || !telegram.BindingMatches(binding,credentials,outbox)))
         return AZFail(error,"service_loop_config","bound credentials, durable outbox and delivery session required");
      m_delivery_mode=delivery_mode;
      m_cloudflare=cloudflare; m_google=google; m_calendar_http=calendar_http;
      m_credentials=delivery_mode==AZ_DELIVERY_TELEGRAM ? credentials : NULL;
      m_outbox=delivery_mode==AZ_DELIVERY_TELEGRAM ? outbox : NULL;
      m_telegram=delivery_mode==AZ_DELIVERY_TELEGRAM ? telegram : NULL;
      m_outbox_status=delivery_mode==AZ_DELIVERY_TELEGRAM ? "" : "disabled";
      m_home=home; m_binding=binding;
      bool have_checkpoint=FileIsExist(home+"service-state.json",FILE_COMMON);
      bool have_bin=FileIsExist(home+"service.bin",FILE_COMMON);
      if(have_checkpoint && !LoadCheckpoint(error)) return false;
      if(have_bin)
      {
         CAZServiceInputs inputs; AZServiceSnapshot staged; AZError load_error;
         if(!inputs.Configure(home,binding,load_error) || !inputs.LoadOperating(staged,load_error))
         {
            if(!have_checkpoint || m_sequence==0) return AZFail(error,"service_state_recovery","committed service publication corrupt without a usable checkpoint; never reset");
            // Checkpoint is the durable truth: rebuild the publication
            // from it byte-exactly (same sequence, produced and digest).
            // Attach the loadable clock map whenever it loads and let
            // the digest check below arbitrate: the published snapshot
            // carries the map whenever it was loaded (BuildSnapshot),
            // even before any clock validation, while the checkpoint's
            // evidence map digest is empty until the first validation,
            // so gating on that digest would make the common
            // unvalidated-clock rebuild unreproducible. A substituted
            // map cannot reproduce m_digest, and a publication whose
            // snapshot carried a map cannot reproduce its digest without
            // one, so both genuinely unreproducible cases still fail
            // closed below instead of resetting the sequence.
            AZServiceSnapshot candidate=m_snapshot;
            {
               AZError map_error;
               if(ReloadClockMap(map_error)) candidate.clock=m_map;
            }
            string rebuilt_digest;
            if(!AZServiceDigestAny(candidate,rebuilt_digest) || rebuilt_digest!=m_digest)
               return AZFail(error,"service_state_recovery","checkpoint snapshot does not reproduce the published digest; never republish a different snapshot under the same sequence");
            if(!AZPublishServiceSnapshot(home,candidate,error)) return false;
            m_snapshot=candidate;
            if(!SaveCheckpoint()) return AZFail(error,"service_state_write","service checkpoint repair failed");
         }
         else
         {
         string digest; if(!AZServiceDigestAny(staged,digest)) return AZFail(error,"service_publish_encode","service snapshot digest failed");
         if(have_checkpoint && (m_sequence!=staged.sequence || m_digest!=digest))
         {
            // Published artifact is newer than the checkpoint (crash window):
            // adopt it, never restart its sequence. Calendar age is then
            // estimated from the publication time until the next fetch.
            m_sequence=staged.sequence; m_digest=digest; m_snapshot=staged;
            m_calendar.week_id=staged.calendar.id; m_calendar.source_id=staged.calendar.source_id;
            m_calendar.from_utc=staged.calendar.from_utc; m_calendar.until_utc=staged.calendar.until_utc;
            m_calendar.verified=staged.calendar_status=="ready";
            ArrayResize(m_calendar.events,ArraySize(staged.calendar.events));
            for(int i=0;i<ArraySize(staged.calendar.events);i++) m_calendar.events[i]=staged.calendar.events[i];
            m_calendar.event_count=ArraySize(m_calendar.events);
            if(staged.clock_proof_id!="") { m_evidence.verified=true; m_evidence.proof_id=staged.clock_proof_id; m_evidence.observed_server=staged.clock_observed_server; m_evidence.expires_server=staged.clock_expires_server; }
            if(staged.config_id!="") { m_config.loaded=true; m_config.binding=binding; m_config.config_id=staged.config_id; m_config.config_version=staged.config_version; }
            m_calendar_verified_utc=0; m_calendar_server_at_fetch=0; m_next_calendar=0; m_next_clock=0; m_next_config=0;
            m_calendar_resolved=false; m_clock_resolved=false;
            if(!SaveCheckpoint()) return AZFail(error,"service_state_write","service checkpoint repair failed");
         }
         else if(!have_checkpoint)
         {
            m_sequence=staged.sequence; m_digest=digest; m_snapshot=staged;
            m_calendar.week_id=staged.calendar.id; m_calendar.source_id=staged.calendar.source_id;
            m_calendar.from_utc=staged.calendar.from_utc; m_calendar.until_utc=staged.calendar.until_utc;
            m_calendar.verified=staged.calendar_status=="ready";
            ArrayResize(m_calendar.events,ArraySize(staged.calendar.events));
            for(int i=0;i<ArraySize(staged.calendar.events);i++) m_calendar.events[i]=staged.calendar.events[i];
            m_calendar.event_count=ArraySize(m_calendar.events);
            if(staged.clock_proof_id!="") { m_evidence.verified=true; m_evidence.proof_id=staged.clock_proof_id; m_evidence.observed_server=staged.clock_observed_server; m_evidence.expires_server=staged.clock_expires_server; }
            if(staged.config_id!="") { m_config.loaded=true; m_config.binding=binding; m_config.config_id=staged.config_id; m_config.config_version=staged.config_version; }
            m_calendar_verified_utc=0; m_calendar_server_at_fetch=0; m_next_calendar=0; m_next_clock=0; m_next_config=0;
            m_calendar_resolved=false; m_clock_resolved=false;
            if(!SaveCheckpoint()) return AZFail(error,"service_state_write","service checkpoint repair failed");
         }
         else
         {
            m_snapshot=staged;
            AZError map_error; if(ReloadClockMap(map_error)) { /* map available for later validation */ }
         }
         }
      }
      else if(have_checkpoint && m_sequence>0)
      {
         // Checkpoint without a publication: rebuild it byte-exactly from
         // the checkpoint snapshot (same sequence, produced and digest).
         // Same attach-and-arbitrate rule as the corrupt-bin path above:
         // a loadable map is attached whenever it loads (including the
         // unvalidated-clock case, where the evidence map digest is
         // empty), and the digest check below refuses a substituted map
         // or a missing map that the publication actually carried.
         AZServiceSnapshot candidate=m_snapshot;
         {
            AZError map_error;
            if(ReloadClockMap(map_error)) candidate.clock=m_map;
         }
         string rebuilt_digest;
         if(!AZServiceDigestAny(candidate,rebuilt_digest) || rebuilt_digest!=m_digest)
            return AZFail(error,"service_state_recovery","checkpoint snapshot does not reproduce the published digest; never republish a different snapshot under the same sequence");
         if(!AZPublishServiceSnapshot(home,candidate,error)) return false;
         m_snapshot=candidate;
         if(!SaveCheckpoint()) return AZFail(error,"service_state_write","service checkpoint repair failed");
      }
      // Fresh process identity per service start. The marker is published
      // before any frame so the EA runtime can distinguish a service
      // restart (new instance) from a replayed old frame.
      m_service_started_uptime=(long)GetTickCount64();
      // F-B1: seed explicitly before drawing the instance suffix (same
      // freshness note as CAZClockRuntime.Init: MT5 has no cryptographic
      // RNG, so this is per-process freshness, not unpredictability).
      MathSrand((int)(m_service_started_uptime ^ GetMicrosecondCount()));
      m_service_instance="svc-"+IntegerToString(m_service_started_uptime)+"-"+IntegerToString(MathRand());
      AZClockProcessMarker marker; marker.binding=binding; marker.service_instance=m_service_instance; marker.started_uptime_msc=m_service_started_uptime;
      if(!AZPublishClockProcessMarker(home,marker,error)) return false;
      return true;
   }
   // ROUND14 Task 2: Configure overload with an optional observation
   // source. NULL binds the native SymbolInfoTick provider (the
   // production path); a non-NULL source is used as given (harness
   // fakes). The base Configure runs exactly once inside this
   // overload, so the process marker is still published before any
   // frame. The proof writer is begun lazily on the first operating
   // Step (ConfigureProducer), once the policy and map are loaded,
   // so that startup restore verifies the full retained prefix.
   bool Configure(const AZDeliveryMode delivery_mode,IAZHttp *cloudflare,IAZHttp *google,IAZHttp *calendar_http,CAZCredentials *credentials,CAZOutbox *outbox,CAZTelegram *telegram,const string home,const AZBinding &binding,IAZClockObservationSource *source,AZError &error)
   {
      if(!Configure(delivery_mode,cloudflare,google,calendar_http,credentials,outbox,telegram,home,binding,error)) return false;
      if(source==NULL)
      {
         if(!m_native_source.Configure(binding,error)) return false;
         AZClockProcessMarker marker; marker.binding=binding; marker.service_instance=m_service_instance; marker.started_uptime_msc=m_service_started_uptime;
         m_native_source.SetMarker(marker);
         m_observation_source=GetPointer(m_native_source);
      }
      else m_observation_source=source;
      return true;
   }
   bool ObservationSourceBound() { return m_observation_source!=NULL; }
   bool ConfigureProducer(AZError &error)
   {
      if(!m_operating_policy_loaded || !m_map_loaded) return AZFail(error,"operating_producer_config","producer requires a loaded policy and map");
      // ROUND16 Section C (task 4, acquisition gate) as repaired by
      // ROUND18 Item 2 (c): when this home carries a committed
      // journal, the loaded policy must verify against its tip
      // (exact descriptor/journal/binding/generation/policy/config/
      // history links) BEFORE acquisition. Verification that fails
      // only because an ordinary later commit advanced the tip is
      // repaired from the tip itself (AZVerifyOrRepair...), never
      // by a new Confirm and never from caller bytes; a config
      // change, a corrupt journal, or a tip that authorizes a
      // different policy still refuses after the repair attempt.
      // When no journal exists in this home (standalone test
      // homes), the descriptor verification in
      // ReloadOperatingPolicy is the load gate and this flag stays
      // false. That journal-absent behaviour is RETAINED-OPEN by
      // ROUND18 Item 2 (c) (owner: Windows lane): tightening it to
      // refuse would brick standalone/test homes and any deployment
      // whose journal lives outside the service home, and the
      // production-home equality (service home IS the EA owner
      // directory, which always carries journal.bin) is still
      // unconfirmed on the real host. The closure condition is
      // that confirmation on the real host, after which the else
      // branch below must refuse instead of setting the flag
      // false. Until then, descriptor verification plus
      // binding/config/map linkage is the journal-absent gate, and
      // it must never be presented as journal-tip proof.
      if(FileIsExist(m_home+"journal.bin",FILE_COMMON))
      {
         bool repaired=false;
         if(!AZVerifyOrRepairCommittedPolicyAuthority(m_home,m_binding,m_config.loaded ? m_config.config_id : m_operating_policy.config_id,m_config.loaded ? m_config.config_version : m_operating_policy.config_version,m_map_digest,repaired,error)) return false;
         m_operating_policy_journal_verified=true; m_operating_policy_repaired=repaired;
      }
      else { m_operating_policy_journal_verified=false; m_operating_policy_repaired=false; }
      AZClockChallenge challenge; if(!AZReadClockChallenge(m_home,challenge,error)) return false;
      if(!AZBindingSame(challenge.binding,m_binding)) return AZFail(error,"operating_challenge_binding","clock challenge binding mismatch");
      if(!m_proof_store.Configure(m_home,error)) return false;
      if(!m_proof_writer.Configure(m_proof_store,m_home,m_binding,error)) return false;
      AZClockLineage lineages[]; ArrayResize(lineages,1);
      string lineage_id=""; if(!AZClockLineageId(m_operating_policy,lineage_id,error)) return false;
      lineages[0].id=lineage_id; lineages[0].historical_digest=m_operating_policy.historical_digest; lineages[0].historical=m_map; lineages[0].policy=m_operating_policy;
      lineages[0].coverage.binding=m_binding; lineages[0].proof_head.binding=m_binding; lineages[0].transition_digest="";
      if(!m_proof_writer.Begin(lineages,error)) return false;
      if(!m_producer.Configure(m_binding,m_operating_policy,m_map,m_service_instance,challenge,m_proof_writer,m_observation_source,m_cloudflare,m_google,error)) return false;
      // ROUND18 Item 2 (b): production restart restore. The writer
      // Begin above already verified the retained prefix and
      // installed the retained head; the producer view is still
      // empty at this point, and NO pair has been established yet
      // (the producer holds no lease, and RestoreView refuses if
      // one ever exists). When a retained head exists, drive a
      // fresh replay cursor to READY over that head with the same
      // lineages and restore the view DIRECTLY from the cursor's
      // verified coverage — never from a rebuilt coverage. This
      // preserves retained rows exactly, forces the next pair to be
      // a NEW pair under the fresh challenge frozen at Configure
      // (the restored producer is in gap with an empty coalesce
      // group), preserves the outage gap between the last retained
      // row and the next fresh-pair step (nothing is backfilled),
      // and never revives a lease. A retained head under a
      // different policy/generation refuses here (unknown lineage),
      // so a policy change cannot silently restore under the wrong
      // policy; that case needs the recovery path, not a restore.
      // A fresh home (no retained head) skips the restore. On any
      // restore failure m_producer_configured stays false, so the
      // producer is unusable until the next ConfigureProducer
      // attempt; the writer head is untouched by the failure.
      // Note: this cursor re-verifies the retained prefix the
      // writer Begin just verified. That double verification at
      // startup is deliberate: the writer exposes no verified
      // coverage, and only the cursor's READY output may restore.
      if(m_proof_writer.HasHead())
      {
         AZClockProofHead retained_head; if(!m_proof_writer.Head(retained_head)) return AZFail(error,"operating_producer_restore","retained proof head unavailable for view restore");
         CAZClockReplayCursor restore_cursor; int restore_status=restore_cursor.Advance(retained_head,m_proof_store,lineages,error); int restore_guard=0;
         while(restore_status==AZ_CLOCK_REPLAY_PENDING && restore_guard++<1000000)
            restore_status=restore_cursor.Advance(retained_head,m_proof_store,lineages,error);
         if(restore_status!=AZ_CLOCK_REPLAY_READY)
            return AZFail(error,StringLen(error.code)>0 ? error.code : "operating_replay_error","retained proof replay did not reach READY before view restore");
         if(!m_producer.RestoreViewFromCursor(restore_cursor,retained_head,error)) return false;
      }
      m_producer_challenge=challenge;
      m_producer_configured=true; error.code=""; error.message=""; return true;
   }
   void InvalidateOperatingSession(const long now_server)
   {
      m_producer.ResetSession(); m_producer_configured=false; m_operating_lease_valid=false;
      m_collecting=false; m_next_clock=now_server;
   }
   bool RefreshOperatingChallenge(const long now_server,AZError &error)
   {
      AZClockChallenge current;
      if(!AZReadClockChallenge(m_home,current,error))
      { InvalidateOperatingSession(now_server); return false; }
      if(!AZBindingSame(current.binding,m_binding))
      { InvalidateOperatingSession(now_server); return AZFail(error,"operating_challenge_binding","clock challenge binding mismatch"); }
      if(current.owner_generation<=0 || current.issued_uptime_msc<=0 || StringLen(current.consumer_instance)==0 || StringLen(current.nonce)==0)
      { InvalidateOperatingSession(now_server); return AZFail(error,"operating_challenge","complete current consumer challenge required"); }
      if(m_producer_configured &&
         (current.owner_generation!=m_producer_challenge.owner_generation || current.issued_uptime_msc!=m_producer_challenge.issued_uptime_msc ||
          current.consumer_instance!=m_producer_challenge.consumer_instance || current.nonce!=m_producer_challenge.nonce))
         InvalidateOperatingSession(now_server);
      error.code=""; error.message=""; return true;
   }
   // ROUND18 Item 2 (a): production candidate acquisition for the
   // service. Step's config block calls this when a candidate
   // ceremony is in progress, BEFORE
   // any pair request for that ceremony. It is FAIL-CLOSED on
   // absence: unlike the EA Controller's legacy Panel-direct path
   // (where no file means no ceremony), a service acquisition with
   // no request file refuses with operating_candidate_absent —
   // the test-only absent-returns-true behaviour must never leak
   // into this path, because here "no request" means the operator
   // ceremony was lost, not that no ceremony exists. A present
   // request must also be bound to this service, carry a clock
   // action, and not be expired against system uptime
   // (GetTickCount64 is machine uptime, comparable across the EA
   // and service processes on the same host); the retained
   // artifact must be byte-identical or the read refuses. Only a
   // successful acquisition arms PublishClockCandidateResult.
   bool AcquireClockCandidateRequest(AZClockCandidateRequest &request,string &digest,AZError &error)
   {
      if(!FileIsExist(m_home+"clock-candidate-request.bin",FILE_COMMON))
         return AZFail(error,"operating_candidate_absent","no candidate request to acquire; production service acquisition never passes on an absent request");
      AZClockCandidateRequest acquired; string acquired_digest="";
      if(!AZReadCandidateRequestFile(m_home,acquired,acquired_digest,error)) return false;
      if(!AZBindingSame(acquired.binding,m_binding))
         return AZFail(error,"operating_candidate_binding","acquired candidate binding mismatch");
      if(acquired.action!="clock_lease_policy" && acquired.action!="clock_recovery")
         return AZFail(error,"operating_candidate_action","acquired candidate action must be a clock action");
      if((long)GetTickCount64()>acquired.expires_uptime_msc)
         return AZFail(error,"operating_candidate_stale","acquired candidate request expired before service acquisition");
      m_candidate_request=acquired; m_candidate_digest=acquired_digest; m_candidate_acquired=true;
      // ROUND20 Item 1: a fresh acquisition supersedes any earlier
      // candidate attempt in this process: a failed or published
      // attempt never blocks a newly published request, and the
      // candidate producer must be reconfigured for the new
      // request (its frozen policy/challenge are per-request).
      m_candidate_published=false; m_candidate_failed=false; m_candidate_producer_configured=false;
      m_candidate_in_progress=false; m_candidate_result_ready=false;
      request=acquired; digest=acquired_digest; return true;
   }
   bool CandidateRequestAcquired() { return m_candidate_acquired; }
   // ROUND18 Item 2 (a), completed by ROUND20 Item 1: production
   // candidate-result publication for the service. Publishes
   // clock-candidate-result.bin for an ALREADY ACQUIRED request
   // only: the result must name the acquired request id and
   // digest, share its binding, and pass candidate-result shape
   // validation (candidate status, evidence-local sequence 1,
   // zero coverage). This method does NOT mint a result from a
   // ready frame — a ready frame fails shape validation here —
   // and it never fabricates result files externally: its only
   // legitimate caller for a fresh frame is CandidateProducerStep
   // via BuildCandidateResult, which builds the frame from a real
   // candidate-producer pair (never from a ready snapshot).
   bool PublishClockCandidateResult(const AZClockCandidateResult &result,AZError &error)
   {
      if(!m_candidate_acquired)
         return AZFail(error,"operating_candidate_absent","candidate result requires an acquired candidate request");
      if(result.request_id!=m_candidate_request.request_id || result.request_digest!=m_candidate_digest)
         return AZFail(error,"operating_candidate_request","candidate result must name the acquired request id and digest");
      if(!AZProvisioningCandidateResultValid(result,error)) return false;
      uchar payload[]; if(!AZProvisioningEncodeCandidateResult(result,payload,error)) return false;
      return AZPublishCommittedFile(m_home+"clock-candidate-result.bin",AZ03_CLOCK_CANDIDATE_RESULT_WRAPPER,payload,error);
   }
   bool CandidatePublished() { return m_candidate_published; }
   bool CandidateFailed() { return m_candidate_failed; }
   bool CandidateInProgress() { return m_candidate_in_progress; }
   // ROUND20 Item 1: fresh linkage re-verification for the acquired
   // candidate, run at configure time AND before every pair step
   // and before publication. Nothing is trusted from acquisition
   // time: the request file is re-read (artifact byte-identity
   // included, via AZReadCandidateRequestFile) and its digest
   // must still equal the acquired digest, so a substituted file
   // refuses with operating_candidate_digest; the current
   // challenge file must still equal the request challenge, so a
   // replaced challenge refuses with
   // operating_candidate_challenge; the process marker file must
   // still name this service instance, so a foreign marker
   // refuses with operating_runtime_marker; expiry is checked
   // against live uptime, so an expired request refuses with
   // operating_candidate_stale; the staged policy must still be
   // unconfirmed, bound, configured (loaded config identity) and
   // bound to the provisioned clock map (loaded map digest), so a
   // config or history substitution refuses. Any failure here is
   // terminal for this acquired request: the caller clears the
   // acquisition so the next config pass (or a re-Review) can
   // acquire afresh, and no pair or publication follows.
   bool VerifyCandidateLinkage(AZClockCandidateRequest &request,string &digest,AZClockChallenge &challenge,AZClockProcessMarker &marker,AZError &error)
   {
      if(!m_candidate_acquired)
         return AZFail(error,"operating_candidate_absent","candidate linkage requires an acquired candidate request");
      if(!AZReadCandidateRequestFile(m_home,request,digest,error)) return false;
      if(digest!=m_candidate_digest)
         return AZFail(error,"operating_candidate_digest","candidate request on disk is not the acquired request");
      if(request.request_id!=m_candidate_request.request_id)
         return AZFail(error,"operating_candidate_request","candidate request id differs from the acquired request");
      if(!AZProvisioningCandidateRequestValid(request,error)) return false;
      if(!AZBindingSame(request.binding,m_binding))
         return AZFail(error,"operating_candidate_binding","candidate request binding mismatch");
      if(request.action!="clock_lease_policy" && request.action!="clock_recovery")
         return AZFail(error,"operating_candidate_action","candidate action must be a clock action");
      if((long)GetTickCount64()>request.expires_uptime_msc)
         return AZFail(error,"operating_candidate_stale","candidate request expired before production");
      if(!m_config.loaded)
         return AZFail(error,"operating_candidate_config","candidate production requires a loaded service configuration");
      if(request.policy.config_id!=m_config.config_id || request.policy.config_version!=m_config.config_version)
         return AZFail(error,"operating_candidate_config","candidate policy must identify the loaded configuration");
      if(!ReloadClockMap(error)) return false;
      if(m_map_digest!=request.policy.historical_digest)
         return AZFail(error,"operating_candidate_history","candidate policy must bind the provisioned clock map");
      if(!AZReadClockChallenge(m_home,challenge,error)) return false;
      if(!AZBindingSame(challenge.binding,m_binding) || challenge.owner_generation!=request.challenge.owner_generation ||
         challenge.consumer_instance!=request.challenge.consumer_instance || challenge.nonce!=request.challenge.nonce ||
         challenge.issued_uptime_msc!=request.challenge.issued_uptime_msc)
         return AZFail(error,"operating_candidate_challenge","current clock challenge differs from the candidate challenge");
      if(!AZReadClockProcessMarker(m_home,marker,error)) return false;
      if(!AZBindingSame(marker.binding,m_binding) || marker.service_instance!=m_service_instance)
         return AZFail(error,"operating_runtime_marker","current process marker differs from this service instance");
      return true;
   }
   void ClearCandidateAcquisition()
   {
      // Abort any staged (uncommitted) pair first: the producer
      // object survives for the next ceremony, and its Configure
      // does not reset pair staging, so a leftover first request
      // must never be mistaken for the next ceremony's first
      // request. AbortPair touches no committed state.
      // Also clear a failed ceremony's uncommitted retry deadline.
      // AbortPair never touches a committed lease, view or writer head.
      m_candidate_producer.AbortPair();
      m_candidate_acquired=false; m_candidate_digest=""; m_candidate_producer_configured=false;
      m_candidate_in_progress=false; m_candidate_result_ready=false; m_candidate_failed=true; m_candidate_published=false;
   }
   // Review has a60s lifetime, independent of the300s config cadence.
   // Read one bounded request per Step. A replacement during an unfinished
   // pair is still rejected by VerifyCandidateLinkage before its next HTTP;
   // a new Review after publication can start a fresh pair without restart.
   bool PollCandidateRequest(AZError &error)
   {
      error.code=""; error.message="";
      if(!FileIsExist(m_home+"clock-candidate-request.bin",FILE_COMMON))
      { if(m_candidate_acquired) ClearCandidateAcquisition(); return true; }
      AZClockCandidateRequest request; string digest;
      if(!AZReadCandidateRequestFile(m_home,request,digest,error))
      { if(m_candidate_acquired) ClearCandidateAcquisition(); return false; }
      // Confirm keeps the request as evidence. Once the exact policy has
      // been loaded through its authority descriptor, that initial policy
      // request is consumed, even after its operator deadline. Compare all
      // encoded policy fields; never suppress recovery or a different policy.
      if(m_operating_policy_loaded && request.action=="clock_lease_policy" && AZBindingSame(request.binding,m_binding))
      {
         AZClockLeasePolicy confirmed=request.policy; confirmed.confirmed=true;
         string requested_policy,loaded_policy;
         if(!AZOperatingPolicyDigest(confirmed,requested_policy,error) || !AZOperatingPolicyDigest(m_operating_policy,loaded_policy,error)) return false;
         if(requested_policy==loaded_policy)
         { if(m_candidate_acquired) ClearCandidateAcquisition(); return true; }
      }
      if(m_candidate_acquired)
      {
         if(digest==m_candidate_digest || m_candidate_producer.PairInProgress()) return true;
         ClearCandidateAcquisition();
      }
      return AcquireClockCandidateRequest(request,digest,error);
   }
   // A published candidate stays reviewable through the ORIGINAL request
   // lifetime. Freshness is refreshed only from an actual bound observation;
   // lease/pair/expiry/proof/map bytes never change and no HTTP is performed.
   // Failed observations leave the last published bytes unchanged; neither
   // file existence nor wall time can manufacture a fresh candidate.
   bool RefreshPublishedCandidate(AZError &error)
   {
      if(!m_candidate_published) return true;
      AZClockCandidateRequest request; string digest; AZClockChallenge challenge; AZClockProcessMarker marker;
      if(!VerifyCandidateLinkage(request,digest,challenge,marker,error))
      { ClearCandidateAcquisition(); return false; }
      if(m_observation_source==NULL) return AZFail(error,"operating_candidate_source","bound observation source required for candidate refresh");
      AZClockQuoteProof quote;
      if(!m_observation_source.Quote(m_binding,quote,error)) return false;
      long now=(long)GetTickCount64();
      AZClockCandidateResult refreshed=m_candidate_result;
      AZClockLease lease=refreshed.frame.lease;
      if(!AZClockLeaseStructural(lease,request.policy,error)) return false;
      if(quote.symbol!=m_binding.symbol || quote.server_msc<=0 || quote.bid<=0 || quote.ask<quote.bid ||
         !MathIsValidNumber(quote.bid) || !MathIsValidNumber(quote.ask) ||
         now<quote.observed_uptime_msc || now-quote.observed_uptime_msc>3000 ||
         quote.observed_uptime_msc<refreshed.frame.produced_uptime_msc || quote.observed_uptime_msc<refreshed.frame.pair_uptime_msc ||
         now<refreshed.frame.pair_uptime_msc || now-refreshed.frame.pair_uptime_msc>=600000)
         return AZFail(error,"operating_candidate_quote","fresh exact-symbol monotonic quote required for candidate refresh");
      long derived=lease.observed_utc*1000+(quote.observed_uptime_msc-refreshed.frame.pair_uptime_msc);
      long difference=quote.server_msc-(long)lease.offset_seconds*1000-derived;
      if(difference>2000 || difference< -2000 || derived<lease.observed_utc*1000 || derived>=lease.expires_utc*1000)
         return AZFail(error,"operating_candidate_quote","current quote must agree with the original independently acquired lease");
      refreshed.frame.produced_uptime_msc=quote.observed_uptime_msc;
      if(!PublishClockCandidateResult(refreshed,error)) return false;
      m_candidate_result=refreshed; return true;
   }
   // ROUND20 Item 1: configure the candidate producer for the
   // acquired request. Idempotent for the same acquired digest:
   // a second call after a pair is already in progress returns
   // true without reconfiguring (reconfiguring would discard the
   // staged pair). Fails terminally (caller clears the
   // acquisition) on any linkage failure, on an operating home
   // (a confirmed operating policy is loaded: that ceremony is a
   // recovery/transition case, which needs a transition record
   // committed before any candidate pair — see Limitations —
   // and must never run as a fresh candidate stream on top of
   // the operating stream), and on a retained stream that does
   // not verify under the candidate lineage alone. A retained
   // head that DOES verify under the candidate lineage is kept:
   // it is an earlier candidate pair for this same staged policy
   // (e.g. a service restart after the pair but before
   // publication), and the new pair appends to it; its records
   // are pair evidence only (no steps), so the candidate
   // segment coverage stays zero rows.
   bool ConfigureCandidateProducer(AZError &error)
   {
      AZClockCandidateRequest request; string digest=""; AZClockChallenge challenge; AZClockProcessMarker marker;
      if(!VerifyCandidateLinkage(request,digest,challenge,marker,error)) return false;
      if(m_candidate_producer_configured) return true;
      if(m_operating_policy_loaded)
         return AZFail(error,"operating_candidate_transition_required","candidate production on an operating home requires a committed transition before any candidate pair");
      if(m_observation_source==NULL)
         return AZFail(error,"operating_candidate_source","candidate production requires a bound per-request observation source; SetBoundQuote alone never satisfies it");
      if(!m_candidate_store.Configure(m_home,error)) return false;
      if(!m_candidate_writer.Configure(m_candidate_store,m_home,m_binding,error)) return false;
      string lineage_id=""; if(!AZClockLineageId(request.policy,lineage_id,error)) return false;
      AZClockLineage lineages[]; ArrayResize(lineages,1);
      lineages[0].id=lineage_id; lineages[0].historical_digest=request.policy.historical_digest; lineages[0].historical=request.historical; lineages[0].policy=request.policy;
      lineages[0].coverage.binding=m_binding; lineages[0].proof_head.binding=m_binding; lineages[0].transition_digest="";
      if(!m_candidate_writer.Begin(lineages,error)) return false;
      if(!m_candidate_producer.Configure(m_binding,request.policy,request.historical,m_service_instance,challenge,m_candidate_writer,m_observation_source,m_cloudflare,m_google,error)) return false;
      m_candidate_producer_configured=true; m_candidate_in_progress=false; m_candidate_result_ready=false;
      error.code=""; error.message=""; return true;
   }
   // ROUND20 Item 1: build the candidate result from the
   // candidate producer's completed pair ONLY. Never builds from
   // a ready snapshot, a service snapshot, or caller bytes: the
   // lease, coverage and head come from the producer, the map
   // from the staged request history, and the frame is marked
   // candidate with evidence-local sequence 1. Any coverage row
   // (a poll/step after the pair) refuses with
   // operating_candidate_coverage, so a stepped producer can
   // never be mistaken for a candidate producer. Linkage is
   // re-verified fresh before building.
   bool BuildCandidateResult(AZClockCandidateResult &result,AZError &error)
   {
      AZClockCandidateRequest request; string digest=""; AZClockChallenge challenge; AZClockProcessMarker marker;
      if(!VerifyCandidateLinkage(request,digest,challenge,marker,error)) return false;
      if(!m_candidate_producer_configured)
         return AZFail(error,"operating_producer_config","candidate producer requires Configure before result construction");
      AZClockLease lease; if(!m_candidate_producer.Lease(lease))
         return AZFail(error,"operating_candidate_lease","candidate result requires a completed candidate pair lease");
      AZClockCoverage coverage; if(!m_candidate_producer.Coverage(coverage,error)) return false;
      if(ArraySize(coverage.rows)!=0 || ArraySize(coverage.row_proof_records)!=0 || ArraySize(coverage.proof_chain_digests)!=0)
         return AZFail(error,"operating_candidate_coverage","candidate coverage is zero rows, references and digests");
      AZClockProofHead head; if(!m_candidate_producer.Head(head))
         return AZFail(error,"operating_candidate_proof_head","candidate result requires a published candidate proof head");
      if(head.last_sequence<1 || !AZOperatingIsHex64(head.last_digest))
         return AZFail(error,"operating_candidate_proof_head","candidate proof head required");
      if(!AZClockLeaseStructural(lease,request.policy,error)) return false;
      if(lease.service_instance!=m_service_instance || lease.consumer_instance!=challenge.consumer_instance ||
         lease.challenge_nonce!=challenge.nonce || lease.pair_uptime_msc!=m_candidate_producer.PairUptime())
         return AZFail(error,"operating_candidate_lease","candidate lease must bind this service, the current challenge and its pair");
      AZClockCandidateResult out; out.binding=m_binding; out.request_id=request.request_id; out.request_digest=digest;
      AZServiceSnapshot frame; frame.binding=m_binding; frame.id="az03-candidate-1"; frame.sequence=1;
      frame.produced_server=lease.observed_server; frame.expires_server=lease.observed_server+600;
      frame.config_id=request.policy.config_id; frame.config_version=request.policy.config_version; frame.clock_status="candidate";
      frame.clock_source_id=AZ03_CLOCK_LEASE_SOURCE_ID; frame.clock_source_version=AZ03_CLOCK_LEASE_SOURCE_VERSION;
      frame.service_instance=m_service_instance; frame.consumer_instance=challenge.consumer_instance; frame.challenge_nonce=challenge.nonce;
      frame.produced_uptime_msc=m_candidate_producer.ProducedUptime(); frame.pair_uptime_msc=m_candidate_producer.PairUptime();
      frame.lease=lease; frame.coverage=coverage; frame.proof_head=head; frame.clock=request.historical;
      out.frame=frame;
      if(!AZProvisioningCandidateResultValid(out,error)) return false;
      result=out; return true;
   }
   bool CandidateWorkDue()
   {
      if(!m_candidate_acquired || m_candidate_published) return false;
      if(!m_candidate_producer_configured) return true;
      if(m_candidate_result_ready) return true;
      if(m_candidate_producer.PairInProgress()) return true;
      if(m_observation_source==NULL) return true;
      long retry=m_candidate_producer.NextRetryUptime();
      if(retry<=0) return true;
      return m_observation_source.UptimeMsc()>=retry;
   }
   bool CandidateStepIsTerminal(const string code)
   {
      return code=="operating_candidate_stale" || code=="operating_candidate_challenge" || code=="operating_candidate_digest" ||
         code=="operating_candidate_request" || code=="operating_candidate_binding" || code=="operating_candidate_config" ||
         code=="operating_candidate_history" || code=="operating_candidate_action" || code=="operating_candidate_source" ||
         code=="operating_candidate_transition_required" || code=="operating_runtime_marker" || code=="operating_candidate_unconfirmed" ||
         code=="operating_candidate_lease" || code=="operating_candidate_coverage" || code=="operating_candidate_proof_head";
   }
   // ROUND20 Item 1: one candidate Step. Exactly one producer
   // PairStep request at most (the producer itself stages one
   // request per call), or one result publication (file I/O
   // only). Returns true when the step executed without refusal:
   // pair in progress, result published, or stored-result
   // republished. Returns false on refusal/failure; the Step
   // caller schedules a 60 s retry for transient failures, while
   // terminal linkage failures clear the acquisition (the next
   // config pass or a re-Review acquires afresh). A pair that
   // fails keeps the configured producer and retries after the
   // producer's 60 s retry uptime; an expired pair is aborted
   // (AbortPair discards only uncommitted staged requests, never
   // a committed view or lease) and the acquisition is cleared.
   // Poll is never called on the candidate producer: any
   // coverage would make BuildCandidateResult refuse.
   bool CandidateProducerStep(AZError &error)
   {
      if(m_candidate_published) { error.code=""; error.message=""; return true; }
      if(!m_candidate_acquired)
         return AZFail(error,"operating_candidate_absent","candidate production requires an acquired candidate request");
      if(!m_candidate_producer_configured && !ConfigureCandidateProducer(error))
      {
         ClearCandidateAcquisition();
         return false;
      }
      AZClockCandidateRequest request; string digest=""; AZClockChallenge challenge; AZClockProcessMarker marker;
      if(!VerifyCandidateLinkage(request,digest,challenge,marker,error))
      {
         if((long)GetTickCount64()>m_candidate_request.expires_uptime_msc && m_candidate_producer.PairInProgress())
            m_candidate_producer.AbortPair();
         ClearCandidateAcquisition();
         return false;
      }
      if(m_candidate_result_ready)
      {
         if((long)GetTickCount64()-m_candidate_result.frame.produced_uptime_msc>3000)
         {
            m_candidate_result_ready=false;
         }
         else
         {
            if(PublishClockCandidateResult(m_candidate_result,error))
            {
               m_candidate_published=true; m_candidate_in_progress=false; m_candidate_result_ready=false;
               error.code=""; error.message=""; return true;
            }
            return false;
         }
      }
      if(!m_candidate_producer.PairInProgress() && m_candidate_producer.NextRetryUptime()>0 &&
         m_observation_source!=NULL && m_observation_source.UptimeMsc()<m_candidate_producer.NextRetryUptime())
         return AZFail(error,"operating_pair_retry","candidate pair retry not yet due");
      int stage=0;
      if(!m_candidate_producer.PairStep(false,stage,error)) return false;
      if(stage==0) { m_candidate_in_progress=true; error.code=""; error.message=""; return true; }
      m_candidate_in_progress=false;
      AZClockCandidateResult built;
      if(!BuildCandidateResult(built,error))
      {
         if(CandidateStepIsTerminal(error.code)) ClearCandidateAcquisition();
         return false;
      }
      m_candidate_result=built; m_candidate_result_ready=true;
      if(!PublishClockCandidateResult(built,error)) return false;
      m_candidate_published=true; m_candidate_result_ready=false;
      error.code=""; error.message=""; return true;
   }
   // ROUND18 Item 2 (c): a callable repair method, NOT an
   // operator-invokable step. CORRECTION (ROUND18 Item 3, Item 2
   // finding F3): the service program never calls this method —
   // AZ03Network calls only Step — so there is no operator
   // trigger (button, CLI, or service-program call) for this
   // standalone step. The executable repair path in reality is
   // ConfigureProducer's AUTOMATIC verify-or-repair sequence at
   // startup (and on every restart, which re-runs
   // ConfigureProducer); this method is an unwired callable that
   // a future service owner may wire to a real trigger. It
   // re-exports the ALREADY committed journal tip and nothing
   // else: it is not a Confirm, it stages no policy, and it
   // fabricates no record. A home with no journal tip, or a
   // corrupt tip, refuses.
   bool RepairPolicyExport(AZError &error)
   {
      return AZRepairPolicyExportFromJournal(m_home,error);
   }
   bool OperatingPolicyRepaired() { return m_operating_policy_repaired; }
   // Read-only producer state for the production startup tests and
   // for service observability. These expose no lease revival: the
   // producer's lease after a restore is absent by construction.
   bool ProducerConfigured() { return m_producer_configured; }
   bool ProducerHasLease() { return m_producer.HasLease(); }
   bool ProducerGap() { return m_producer.Gap(); }
   bool ProducerCoverage(AZClockCoverage &coverage,AZError &error)
   {
      if(!m_producer_configured) return AZFail(error,"operating_producer_config","producer not configured");
      return m_producer.Coverage(coverage,error);
   }
   bool SyncOperatingFromProducer(AZError &error)
   {
      if(!m_producer.Lease(m_operating_lease)) return AZFail(error,"operating_producer_lease","producer lease unavailable");
      if(!m_producer.Coverage(m_operating_coverage,error)) return false;
      if(!m_producer.Head(m_operating_head)) return AZFail(error,"operating_producer_head","producer proof head unavailable");
      // The producer freezes the challenge at Configure. Publish that
      // exact lease identity, as the legacy acquisition path already does.
      m_operating_consumer=m_operating_lease.consumer_instance;
      m_operating_nonce=m_operating_lease.challenge_nonce;
      m_operating_lease_valid=true; m_operating_lease_sequence=m_producer.LeaseSequence();
      m_operating_pair_uptime=m_producer.PairUptime(); m_operating_produced_uptime=m_producer.ProducedUptime();
      return true;
   }
   // One producer interaction for a clock Step: a staged pair request
   // when a pair is due (renewal, gap recovery, or first pair), else
   // a continuity poll. Renewal is by provider uptime inside the
   // producer; m_next_clock here is only a server-second scheduling
   // hint, never the renewal deadline. A failed pair keeps the old
   // lease and retries after 60 s; a pair in progress keeps the clock
   // action selected for the next Step (m_collecting).
   bool OperatingProducerStep(const long now_server,AZError &error)
   {
      if(!m_producer_configured && !ConfigureProducer(error)) return false;
      long uptime=m_observation_source.UptimeMsc();
      if(m_producer.PairDue(uptime))
      {
         bool renewal=m_producer.HasLease() && !m_producer.Gap();
         int stage=0;
         if(!m_producer.PairStep(renewal,stage,error)) { m_next_clock=now_server+60; m_collecting=false; return false; }
         if(stage==0) { m_collecting=true; m_next_clock=now_server; return true; }
         if(!SyncOperatingFromProducer(error)) return false;
         m_collecting=false; m_next_clock=now_server+m_operating_policy.renew_seconds; return true;
      }
      bool stepped=false;
      if(!m_producer.PollFromSource(stepped,error)) { m_next_clock=now_server+60; return false; }
      if(!SyncOperatingFromProducer(error)) return false;
      m_next_clock=now_server+300; return true;
   }
   string ServiceInstance() { return m_service_instance; }
   long ServiceStartedUptime() { return m_service_started_uptime; }
   // Bound-quote injection for operating pairs. The service program
   // must call this with the latest bound broker quote before each
   // Step; the clock pair's bracketing quotes are the quotes present at
   // its first and second sample Steps. Without it, operating
   // acquisition fails closed (historical path intact, no v2 frame).
   void SetBoundQuote(const AZQuote &quote) { m_bound_quote=quote; m_bound_quote_set=true; }
   bool OperatingLeaseValid() { return m_operating_lease_valid; }
   bool OperatingPolicyLoaded() { return m_operating_policy_loaded; }
   bool OperatingPolicyJournalVerified() { return m_operating_policy_journal_verified; }
   bool ReloadConfig(AZError &error)
   {
      string text; AZServiceConfig parsed;
      if(!AZServiceRead(m_home+"az03-services.config",text)) return AZFail(error,"service_config_missing","service config unavailable; last-good config kept");
      if(!ParseConfig(text,parsed,error)) return false;
      m_config=parsed; return true;
   }
   void RequestStop() { m_stop=true; }
   void Snapshot(AZServiceSnapshot &snapshot) { snapshot=m_snapshot; }
   long Sequence() { return m_sequence; }
   string LastAction() { return m_last_action; }
   string LastError() { return m_last_error; }
   string ConfigId() { return m_config.loaded ? m_config.config_id : ""; }
   string ConfigVersion() { return m_config.loaded ? m_config.config_version : ""; }
   string Home() { return m_home; }
   bool Step(const datetime now,AZServiceSnapshot &snapshot,AZError &error)
   {
      snapshot=m_snapshot; error.code=""; error.message="";
      if(m_stop) { m_last_action="stopped"; snapshot=m_snapshot; return true; }
      long now_server=(long)now;
      if(now_server<=0) { m_last_error="service_clock_unavailable"; m_last_action="idle"; return true; }
      if(now_server>=m_next_config)
      {
         // Config reload and credential reload share this block. Both
         // are file I/O only (no HTTP), so the one-request-per-Step
         // rule is unaffected; a failed credential reload keeps the
         // last-good credentials and retries after 60 s with config.
         AZError config_error;
         bool config_ok=ReloadConfig(config_error);
         AZError credential_error; bool credential_ok=true;
         if(m_delivery_mode==AZ_DELIVERY_TELEGRAM) credential_ok=m_credentials.Reload(credential_error);
         if(!credential_ok) m_last_error=credential_error.code;
         // Operating policy provisioning (file I/O only, no HTTP, so
         // the one-request-per-Step rule is unaffected). A missing
         // file simply leaves operating unprovisioned; a present but
         // invalid file keeps the last-good policy and retries in 60 s,
         // exactly like config/credential reloads. Policy removal does
         // not unprovision a loaded policy until restart (last-good
         // semantics); the lease still expires 600 s after observation.
         AZError policy_error; bool policy_ok=true;
         if(FileIsExist(m_home+"clock-policy.bin",FILE_COMMON)) policy_ok=ReloadOperatingPolicy(policy_error);
         if(!policy_ok) m_last_error=policy_error.code;
         m_next_config=now_server+(config_ok && credential_ok && policy_ok ? 300 : 60);
         SaveCheckpoint();
      }
      // Observe EA restart/challenge loss before ANY operating poll or pair,
      // not just during the five-minute configuration reload.
      AZError challenge_error; bool challenge_ok=true;
      if(m_observation_source!=NULL && m_operating_policy_loaded)
         challenge_ok=RefreshOperatingChallenge(now_server,challenge_error);
      // Candidate file work is bounded and separate from HTTP scheduling.
      // Calendar/delivery retain their ordinary rotation while a published
      // candidate is kept fresh. Neither call extends the60s operator stage.
      AZError candidate_error;
      if(!PollCandidateRequest(candidate_error)) m_last_error=candidate_error.code;
      if(m_candidate_published && !RefreshPublishedCandidate(candidate_error)) m_last_error=candidate_error.code;
      AZEvent delivery_event; AZError delivery_error;
      bool have_delivery=false;
      if(m_delivery_mode==AZ_DELIVERY_TELEGRAM) have_delivery=m_outbox.Next((datetime)now_server,delivery_event,delivery_error);
      bool clock_due=m_collecting || now_server>=m_next_clock;
      bool calendar_due=now_server>=m_next_calendar;
      string action="";
      if(m_collecting) action="clock";
      else
      {
         string cycle[]={"delivery","clock","calendar"};
         int start=0;
         for(int i=0;i<3;i++) if(cycle[i]==m_last_served) start=i+1;
         for(int k=0;k<3;k++)
         {
            string kind=cycle[(start+k)%3];
            if(kind=="delivery" && have_delivery) { action="delivery"; break; }
            if(kind=="clock" && clock_due) { action="clock"; break; }
            if(kind=="calendar" && calendar_due) { action="calendar"; break; }
         }
      }
      m_last_action=action=="" ? "idle" : action;
      // ROUND20 Item 1: candidate work takes the Step's single
      // request slot when it is due (acquired, unpublished, and
      // either unconfigured, holding a publishable frame, in a
      // pair, or past its retry uptime). During a retry wait the
      // candidate action is NOT selected, so delivery, clock and
      // calendar keep their normal cycle instead of starving
      // behind a waiting pair. A candidate Step performs at most
      // one PairStep request (or a file-only publication), never
      // both a pair request and a clock/calendar/delivery request.
      if(CandidateWorkDue()) { action="candidate"; m_last_action="candidate"; }
      // ROUND14 Task 3: continuity polls run on EVERY Step (including
      // calendar/idle Steps) when a producer is configured and holds a
      // lease. Polls make no HTTP request, so they do not consume the
      // Step's one-request slot and do not disturb the scheduler.
      // Clock Steps poll inside the producer branch below instead, so
      // a clock Step never polls twice.
      if(challenge_ok && action!="clock" && m_observation_source!=NULL && m_producer_configured && m_producer.HasLease())
      {
         AZError poll_error; bool stepped=false;
         if(!m_producer.PollFromSource(stepped,poll_error)) m_last_error=poll_error.code;
         else { AZError sync_error; if(!SyncOperatingFromProducer(sync_error)) m_last_error=sync_error.code; }
      }
      if(action=="candidate")
      {
         // ROUND20 Item 1: the production candidate clock action.
         // Pair in progress -> the next clock Step is due at once
         // so the staged pair completes promptly (freshness at
         // Confirm is 3000 ms from production, so a pair must not
         // idle behind the 300 s cadence); published -> normal
         // 300 s cadence resumes; any failure -> 60 s retry, with
         // terminal linkage failures already cleared by
         // CandidateProducerStep (next config pass re-acquires).
         AZError cand_error; bool cand_ok=CandidateProducerStep(cand_error);
         if(cand_ok)
         {
            if(m_candidate_published) m_next_clock=now_server+300;
            else if(m_candidate_in_progress) m_next_clock=now_server;
            else m_next_clock=now_server+300;
            m_last_error="";
         }
         else { m_next_clock=now_server+60; m_last_error=cand_error.code; }
         m_clock_resolved=true; m_last_served="candidate";
      }
      else if(action=="clock")
      {
         AZError clock_error;
         // ROUND14 Task 2/3: when an observation source is bound and
         // an operating policy is provisioned, the clock action is
         // owned by the per-request producer (staged pair Steps +
         // continuity polls); the legacy pair-wide sample flow below
         // is skipped for this Step. Producer failure keeps the old
         // lease/coverage/head (the producer assigns only on full
         // success) and retries after 60 s.
         bool producer_clock=false;
         if(m_observation_source!=NULL && m_operating_policy_loaded)
         {
            producer_clock=true;
            if(!challenge_ok)
            {
               m_next_clock=now_server+60; m_last_error=challenge_error.code; m_clock_resolved=true;
            }
            else if(!ReloadClockMap(clock_error))
            {
               m_next_clock=now_server+60; m_collecting=false; ArrayResize(m_samples,0); m_last_error=clock_error.code; m_clock_resolved=true;
            }
            else
            {
               AZError op_error;
               if(OperatingProducerStep(now_server,op_error)) m_last_error="";
               else { m_next_clock=now_server+60; m_last_error=op_error.code; }
               m_clock_resolved=true;
            }
         }
         if(!producer_clock && !ReloadClockMap(clock_error))
         {
            m_next_clock=now_server+60; m_collecting=false; ArrayResize(m_samples,0); m_last_error=clock_error.code; m_clock_resolved=true;
         }
         else if(!producer_clock)
         {
            if(m_evidence.verified && m_map_digest!=m_evidence_map_digest)
            {
               AZClockEvidence cleared; m_evidence=cleared; m_evidence_map_digest=""; ArrayResize(m_samples,0); m_collecting=false;
            }
            int count=ArraySize(m_samples);
            IAZHttp *http=(count==0 ? m_cloudflare : m_google);
            string source=(count==0 ? "cloudflare_trace" : "google_generate_204");
            string endpoint=(count==0 ? "https://www.cloudflare.com/cdn-cgi/trace?az03="+IntegerToString(now_server)
                                      : "https://www.google.com/generate_204?az03="+IntegerToString(now_server));
            uchar empty_body[]; AZHttpReply reply;
            if(!http.Request("GET",endpoint,empty_body,3000,reply,clock_error))
            {
               m_next_clock=now_server+60; m_collecting=false; ArrayResize(m_samples,0); m_last_error=clock_error.code; m_clock_resolved=true;
            }
            else
            {
               AZClockSample sample;
               if(!AZClockSampleFromReply(source,now_server,reply,sample,clock_error))
               {
                  m_next_clock=now_server+60; m_collecting=false; ArrayResize(m_samples,0); m_last_error=clock_error.code; m_clock_resolved=true;
               }
               else
               {
                  // Pair-in-progress bracketing state for the operating
                  // proof flush: the first sample's Step-level quote and
                  // uptime, plus each Step's raw HTTP reply.
                  if(count==0) { m_pair_before_quote=m_bound_quote; m_pair_before_uptime=(long)GetTickCount64(); m_pair_before_set=m_bound_quote_set; }
                  m_pair_replies[count]=reply;
                  ArrayResize(m_samples,count+1); m_samples[count]=sample;
                  if(ArraySize(m_samples)>=2)
                  {
                     // Historical validation runs unchanged and its
                     // evidence is kept whatever the operating outcome:
                     // an operating failure leaves the historical path
                     // intact and publishes no v2 frame.
                     AZClockEvidence validated;
                     bool historical_ok=AZValidateClockAgainstMap(m_samples,m_map,validated,clock_error);
                     if(historical_ok) { m_evidence=validated; m_evidence_map_digest=m_map_digest; }
                     else m_last_error=clock_error.code;
                     if(m_operating_policy_loaded)
                     {
                        // Operating cadence governs when provisioned:
                        // renew every policy.renew_seconds (300) on
                        // success, retry after 60 s on failure. A retry
                        // can never extend the original expiry:
                        // TryOperatingAcquire assigns new state only on
                        // full success (lease + append + flush), and a
                        // failed renewal keeps the old lease, coverage,
                        // head and expiry untouched.
                        AZError op_error;
                        if(TryOperatingAcquire(now_server,op_error)) { m_next_clock=now_server+m_operating_policy.renew_seconds; m_last_error=""; }
                        else { m_next_clock=now_server+60; m_last_error=op_error.code; }
                     }
                     else
                     {
                        m_next_clock=now_server+(historical_ok ? 300 : 60);
                        if(historical_ok) m_last_error="";
                     }
                     m_collecting=false; ArrayResize(m_samples,0); m_clock_resolved=true;
                  }
                  else m_collecting=true;
               }
            }
         }
         m_last_served="clock";
      }
      else if(action=="calendar")
      {
         AZError calendar_error;
         if(!ReloadClockMap(calendar_error))
         {
            m_next_calendar=now_server+60; m_last_error=calendar_error.code; m_calendar_resolved=true;
         }
         else
         {
            datetime utc_dt=0;
            if(!AZMapTime(now_server,m_map,utc_dt,calendar_error))
            {
               m_next_calendar=now_server+60; m_last_error=calendar_error.code; m_calendar_resolved=true;
            }
            else
            {
               uchar empty_body[]; AZHttpReply reply;
               if(!m_calendar_http.Request("GET",AZ03_CALENDAR_URL,empty_body,3000,reply,calendar_error))
               {
                  m_next_calendar=now_server+60; m_last_error=calendar_error.code; m_calendar_resolved=true;
               }
               else
               {
                  AZCalendar parsed;
                  if(AZParseCalendar(reply,(long)utc_dt,parsed,calendar_error))
                  {
                     m_calendar=parsed; m_calendar_verified_utc=(long)utc_dt; m_calendar_server_at_fetch=now_server;
                     m_next_calendar=now_server+3600; m_calendar_resolved=true; m_calendar_fetch_status="ok"; m_last_error="";
                  }
                  else
                  {
                     m_next_calendar=now_server+60; m_last_error=calendar_error.code; m_calendar_resolved=true;
                     m_calendar_fetch_status=(parsed.status=="empty" ? "empty" : "failed");
                  }
               }
            }
         }
         m_last_served="calendar";
      }
      else if(action=="delivery")
      {
         AZDelivery result; AZError delivery_attempt_error;
         if(!m_telegram.DeliverAt(delivery_event,(datetime)now_server,result,delivery_attempt_error)) m_last_error=delivery_attempt_error.code;
         else m_last_error="";
         m_outbox_status=m_outbox.StatusSummary();
         WriteStatus(now_server);
         m_last_served="delivery";
      }
      // HTTP may have blocked while the EA replaced its challenge. Preserve
      // any committed old proof, but never publish its lease as current authority.
      if(m_observation_source!=NULL && m_operating_policy_loaded)
      {
         AZError latest_challenge_error;
         if(!RefreshOperatingChallenge(now_server,latest_challenge_error))
         { challenge_ok=false; challenge_error=latest_challenge_error; }
      }
      if(!challenge_ok) m_last_error=challenge_error.code;
      AZError publish_error;
      if(!PublishIfChanged(now_server,publish_error)) m_last_error=publish_error.code;
      snapshot=m_snapshot; return true;
   }
};
#endif
