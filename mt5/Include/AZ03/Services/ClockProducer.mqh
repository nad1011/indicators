#ifndef AZ03_SERVICES_CLOCK_PRODUCER_MQH
#define AZ03_SERVICES_CLOCK_PRODUCER_MQH
#include "../OperatingClock.mqh"
#include "../ServiceInputs.mqh"
#include "Transport.mqh"
#include "ClockEvidence.mqh"
// AZ03 ROUND14 Task 2/3: per-request pair acquisition, continuous
// coverage, and the immutable global proof writer client.
//
// Production observation MUST come from an IAZClockObservationSource
// (the native provider below, or a bound equivalent): one fresh
// SymbolInfoTick quote before AND after EACH HTTP request. A single
// quote before each Step or a pair-wide bracket cannot satisfy this,
// and there is no pair-level alternative in this plan. SetBoundQuote
// remains harness-compatibility only and can never satisfy
// per-request production proof: the ROUND13 residual (AZ03Network
// never called SetBoundQuote) is answered by this provider, not by
// calling SetBoundQuote.
//
// One HTTP request per service Step: PairStep performs exactly one
// request per call (staged: cloudflare first, google second), and
// Poll performs none. The service loop (CAZServiceLoop) owns the
// Step scheduler; this producer never schedules anything.
// No Telegram transport, credential, or outbox operation exists in
// this file or in the acquisition path.
// No Stage/Confirm/adoption/readiness wiring exists here (Task 4).
// MarkAccepted on the cursor records cursor state only.
class CAZNativeClockObservationSource : public IAZClockObservationSource
{
private:
   AZBinding m_binding; AZClockProcessMarker m_marker; bool m_marker_set; string m_marker_directory;
public:
   CAZNativeClockObservationSource() { m_marker_set=false; m_marker_directory=""; }
   bool Configure(const AZBinding &binding,AZError &error)
   {
      m_marker_set=false; m_marker_directory="";
      if(!AZBindingValid(binding)) return AZFail(error,"operating_source_binding","bound observation binding required");
      m_binding=binding; error.code=""; error.message=""; return true;
   }
   void SetMarker(const AZClockProcessMarker &marker) { m_marker_directory=""; m_marker=marker; m_marker_set=true; }
   bool BindMarkerDirectory(const string directory,AZError &error)
   {
      m_marker_set=false; m_marker_directory="";
      string root="",expected="";
      if(!AZStorageRootFromHome(directory,root,error) || !AZStorageDirectory(root,m_binding,expected,error) || expected!=directory)
         return AZFail(error,"operating_source_marker","marker home must match the bound observation account");
      // Select file mode even when the marker is temporarily absent. Every
      // runtime check rereads the committed file; cached authority is forbidden.
      m_marker_directory=directory;
      AZClockProcessMarker marker; return ProcessMarker(marker,error);
   }
   virtual bool Quote(const AZBinding &binding,AZClockQuoteProof &quote,AZError &error) override
   {
      AZClockQuoteProof out; quote=out;
      if(!AZBindingSame(binding,m_binding)) return AZFail(error,"operating_source_binding","observation source binding mismatch");
      if(AccountInfoString(ACCOUNT_SERVER)!=binding.server || IntegerToString((long)AccountInfoInteger(ACCOUNT_LOGIN))!=binding.login)
         return AZFail(error,"operating_source_account","actual server/login must match the bound account");
      MqlTick tick;
      if(!SymbolInfoTick(binding.symbol,tick)) return AZFail(error,"operating_source_tick","SymbolInfoTick failed for the exact bound symbol");
      if(tick.time_msc<=0 || tick.bid<=0 || tick.ask<tick.bid)
         return AZFail(error,"operating_source_tick","bound tick requires positive prices and a millisecond timestamp");
      out.symbol=binding.symbol; out.server_msc=tick.time_msc; out.observed_uptime_msc=(long)GetTickCount64();
      out.active_lease_record=0; out.bid=tick.bid; out.ask=tick.ask; quote=out; return true;
   }
   virtual long UptimeMsc() override { return (long)GetTickCount64(); }
   virtual bool ProcessMarker(AZClockProcessMarker &marker,AZError &error) override
   {
      if(StringLen(m_marker_directory)>0)
      {
         AZClockProcessMarker current;
         if(!AZReadClockProcessMarker(m_marker_directory,current,error)) return false;
         if(!AZBindingSame(current.binding,m_binding) || StringLen(current.service_instance)==0 || current.started_uptime_msc<=0)
            return AZFail(error,"operating_source_marker","current process marker must match the bound account");
         marker=current; return true;
      }
      if(!m_marker_set) return AZFail(error,"operating_source_marker","process marker not yet published");
      marker=m_marker; return true;
   }
};
class CAZClockProducer
{
private:
   AZBinding m_binding; AZClockLeasePolicy m_policy; AZClockMap m_map;
   string m_lineage_id; // digest-bound: lineage-<generation>-<policy_digest>
   string m_service_instance,m_consumer_instance,m_challenge_nonce;
   CAZClockProofWriter *m_writer; IAZClockObservationSource *m_source;
   IAZHttp *m_cloudflare,*m_google;
   bool m_configured,m_restored_from_proof;
   // Lease state.
   AZClockLease m_lease; long m_lease_seq; bool m_has_lease;
   AZClockLease m_old_lease; long m_old_lease_seq; bool m_has_old_lease;
   // Pair staging: one request per PairStep call.
   AZClockPairRequest m_pair_requests[2]; int m_pair_count; bool m_pair_renewal;
   AZOperatingProofBytes m_pair_raw_bodies[2];
   long m_next_retry_uptime;
   // Continuity state.
   AZClockQuoteProof m_last_quote; long m_last_quote_seq; bool m_has_last_quote;
   bool m_first_post_pair_pending; bool m_gap; long m_last_observation_uptime;
   long m_produced_uptime; long m_pair_uptime;
   // Producer view and coalesce group.
   AZClockRow m_view_rows[]; long m_view_proofs[]; string m_view_digests[];
   long m_group_steps[]; AZClockRow m_group_rows[]; long m_group_coalesce_proof;
   bool EncodePayload(const AZClockQuoteProof &q,uchar &payload[],AZError &error)
   { AZClockQuoteProof copy=q; CAZBinaryIO io; if(!AZOperatingCodeAZClockQuoteProof(io,copy) || !io.Bytes(payload)) return AZFail(error,"operating_encode","quote proof encoding failed"); return true; }
   bool EncodePayload(const AZClockHttpProof &h,uchar &payload[],AZError &error)
   { AZClockHttpProof copy=h; CAZBinaryIO io; if(!AZOperatingCodeAZClockHttpProof(io,copy) || !io.Bytes(payload)) return AZFail(error,"operating_encode","HTTP proof encoding failed"); return true; }
   bool EncodePayload(const AZClockLeaseProof &l,uchar &payload[],AZError &error)
   { AZClockLeaseProof copy=l; CAZBinaryIO io; if(!AZOperatingCodeAZClockLeaseProof(io,copy) || !io.Bytes(payload)) return AZFail(error,"operating_encode","lease proof encoding failed"); return true; }
   bool EncodePayload(const AZClockStepProof &s,uchar &payload[],AZError &error)
   { AZClockStepProof copy=s; CAZBinaryIO io; if(!AZOperatingCodeAZClockStepProof(io,copy) || !io.Bytes(payload)) return AZFail(error,"operating_encode","step proof encoding failed"); return true; }
   bool EncodePayload(const AZClockCoalesceProof &c,uchar &payload[],AZError &error)
   { AZClockCoalesceProof copy=c; CAZBinaryIO io; if(!AZOperatingCodeAZClockCoalesceProof(io,copy) || !io.Bytes(payload)) return AZFail(error,"operating_encode","coalesce proof encoding failed"); return true; }
   bool BuildRecords(const string &kinds[],const string &lineages[],const AZOperatingProofBytes &payloads[],AZClockProofRecord &records[],AZError &error)
   {
      int n=ArraySize(kinds); ArrayResize(records,n);
      long base=m_writer.NextSequence(); string prev=m_writer.LastDigest();
      for(int i=0;i<n;i++)
      {
         AZClockProofRecord r; r.binding=m_binding; r.sequence=base+i; r.lineage_id=lineages[i]; r.kind=kinds[i]; r.previous_digest=prev;
         ArrayResize(r.payload,ArraySize(payloads[i].bytes)); ArrayCopy(r.payload,payloads[i].bytes,0,0,ArraySize(payloads[i].bytes));
         string digest; if(!AZOperatingProofRecordDigest(r,digest,error)) return false;
         r.digest=digest; records[i]=r; prev=digest;
      }
      return true;
   }
   bool CommitBatch(const string &kinds[],const string &lineages[],const AZOperatingProofBytes &payloads[],const AZOperatingProofBytes &artifacts[],const string &artifact_shas[],AZError &error)
   {
      AZClockProofRecord records[]; if(!BuildRecords(kinds,lineages,payloads,records,error)) return false;
      return m_writer.Commit(records,artifacts,artifact_shas,error);
   }
   bool CoverageDigestNow(string &digest,AZError &error)
   {
      AZClockCoverage cov; cov.binding=m_binding; cov.historical_digest=m_policy.historical_digest; cov.previous_digest=""; cov.policy_generation=m_policy.generation;
      int n=ArraySize(m_view_rows); cov.sequence=n;
      ArrayResize(cov.rows,n); ArrayResize(cov.row_proof_records,n); ArrayResize(cov.proof_chain_digests,n);
      for(int i=0;i<n;i++) { cov.rows[i]=m_view_rows[i]; cov.row_proof_records[i]=m_view_proofs[i]; cov.proof_chain_digests[i]=m_view_digests[i]; }
      return AZOperatingCoverageDigest(cov,digest,error);
   }
   void ApplyCoalesceToView(const AZClockCoalesceProof &cp,const long coalesce_seq)
   {
      AZClockRow kept[]; long kept_proofs[]; string kept_digests[]; int kept_count=0;
      for(int c=0;c<ArraySize(m_view_rows);c++)
      {
         bool covered=false;
         if(m_view_proofs[c]==m_group_coalesce_proof && m_group_coalesce_proof>0) covered=true;
         else { for(int s=0;s<ArraySize(cp.step_records);s++) if(m_view_proofs[c]==cp.step_records[s]) covered=true; }
         if(!covered)
         {
            ArrayResize(kept,kept_count+1); kept[kept_count]=m_view_rows[c];
            ArrayResize(kept_proofs,kept_count+1); kept_proofs[kept_count]=m_view_proofs[c];
            ArrayResize(kept_digests,kept_count+1); kept_digests[kept_count]=m_view_digests[c];
            kept_count++;
         }
      }
      ArrayResize(m_view_rows,kept_count); ArrayResize(m_view_proofs,kept_count); ArrayResize(m_view_digests,kept_count);
      for(int c=0;c<kept_count;c++) { m_view_rows[c]=kept[c]; m_view_proofs[c]=kept_proofs[c]; m_view_digests[c]=kept_digests[c]; }
      int vn=kept_count;
      ArrayResize(m_view_rows,vn+1); m_view_rows[vn]=cp.row;
      ArrayResize(m_view_proofs,vn+1); m_view_proofs[vn]=coalesce_seq;
      // The coalesce view digest is the coalesce record digest,
      // computed by the caller from the committed batch and stored in
      // m_pending_view_digest before this call.
      ArrayResize(m_view_digests,vn+1); m_view_digests[vn]=m_pending_view_digest;
      m_group_coalesce_proof=coalesce_seq;
   }
   string m_pending_view_digest;
   bool FailPair(AZError &error,const string code,const string message)
   {
      m_pair_count=0; m_next_retry_uptime=m_source.UptimeMsc()+60000;
      return AZFail(error,code,message);
   }
   void EnterGap(const AZClockQuoteProof &quote)
   {
      m_gap=true; m_has_last_quote=false; m_has_old_lease=false;
      ArrayResize(m_group_steps,0); ArrayResize(m_group_rows,0); m_group_coalesce_proof=0;
      m_last_observation_uptime=quote.observed_uptime_msc;
   }
public:
   CAZClockProducer() { m_writer=NULL; m_source=NULL; m_cloudflare=NULL; m_google=NULL; m_configured=false; m_restored_from_proof=false; m_has_lease=false; m_has_old_lease=false; m_pair_count=0; m_pair_renewal=false; m_next_retry_uptime=0; m_has_last_quote=false; m_first_post_pair_pending=false; m_gap=false; m_last_observation_uptime=0; m_produced_uptime=0; m_pair_uptime=0; m_lease_seq=0; m_old_lease_seq=0; m_group_coalesce_proof=0; m_pending_view_digest=""; }
   void ResetSession()
   {
      // Only process-local authority is discarded. The writer/store retain
      // every committed record and Configure/restore verifies that prefix again.
      m_configured=false; m_writer=NULL; m_source=NULL; m_cloudflare=NULL; m_google=NULL;
      m_has_lease=false; m_has_old_lease=false; m_pair_count=0; m_pair_renewal=false; m_next_retry_uptime=0;
      m_has_last_quote=false; m_first_post_pair_pending=false; m_gap=false; m_restored_from_proof=false;
      m_last_observation_uptime=0; m_produced_uptime=0; m_pair_uptime=0; m_lease_seq=0; m_old_lease_seq=0;
      m_group_coalesce_proof=0; m_pending_view_digest="";
      ArrayResize(m_view_rows,0); ArrayResize(m_view_proofs,0); ArrayResize(m_view_digests,0);
      ArrayResize(m_group_steps,0); ArrayResize(m_group_rows,0);
   }
   bool Configure(const AZBinding &binding,const AZClockLeasePolicy &policy,const AZClockMap &map,const string service_instance,const AZClockChallenge &challenge,CAZClockProofWriter &writer,IAZClockObservationSource *source,IAZHttp *cloudflare,IAZHttp *google,AZError &error)
   {
      ResetSession();
      if(!AZBindingValid(binding) || !AZClockLeasePolicyValid(policy,error)) return false;
      if(!AZBindingSame(policy.binding,binding) || source==NULL || cloudflare==NULL || google==NULL) return AZFail(error,"operating_producer_config","producer requires a bound policy, observation source and both transports");
      // service_instance comes from the fresh process marker published
      // by the service program before any frame; consumer/nonce come
      // from the runtime challenge. Both are frozen at Configure,
      // before the first HTTP request, and never re-read mid-pair.
      if(StringLen(service_instance)==0 || StringLen(challenge.consumer_instance)==0 || StringLen(challenge.nonce)==0) return AZFail(error,"operating_producer_config","frozen challenge required before any pair request");
      m_binding=binding; m_policy=policy; m_map=map; m_restored_from_proof=false;
      if(!AZClockLineageId(policy,m_lineage_id,error)) return false;
      m_service_instance=service_instance; m_consumer_instance=challenge.consumer_instance; m_challenge_nonce=challenge.nonce;
      m_writer=GetPointer(writer); m_source=source; m_cloudflare=cloudflare; m_google=google; m_configured=true;
      error.code=""; error.message=""; return true;
   }
   bool HasLease() { return m_has_lease; }
   bool Gap() { return m_gap; }
   bool Lease(AZClockLease &lease) { if(!m_has_lease) return false; lease=m_lease; return true; }
   long LeaseSequence() { return m_lease_seq; }
   long ProducedUptime() { return m_produced_uptime; }
   long PairUptime() { return m_pair_uptime; }
   bool PairInProgress() { return m_pair_count>0; }
   // ROUND20 Item 1: discard an uncommitted staged pair (first
   // request stored, second not yet run). Used ONLY by the Loop
   // candidate mode when the request expires mid-pair: the staged
   // requests and raw bodies are overwritten on the next pair,
   // and no committed view, lease, writer head or coverage is
   // touched. The operating path never calls this (a failed
   // operating pair uses FailPair, which arms the 60 s retry).
   bool AbortPair() { m_pair_count=0; m_pair_renewal=false; m_next_retry_uptime=0; return true; }
   long NextRetryUptime() { return m_next_retry_uptime; }
   bool PairDue(const long uptime) { return !m_has_lease || m_gap || uptime>=m_pair_uptime+300000; }
   bool Coverage(AZClockCoverage &coverage,AZError &error)
   {
      AZClockCoverage out; coverage=out;
      out.binding=m_binding; out.historical_digest=m_policy.historical_digest; out.previous_digest=""; out.policy_generation=m_policy.generation;
      int n=ArraySize(m_view_rows); out.sequence=n;
      ArrayResize(out.rows,n); ArrayResize(out.row_proof_records,n); ArrayResize(out.proof_chain_digests,n);
      for(int i=0;i<n;i++) { out.rows[i]=m_view_rows[i]; out.row_proof_records[i]=m_view_proofs[i]; out.proof_chain_digests[i]=m_view_digests[i]; }
      string digest; if(!AZOperatingCoverageDigest(out,digest,error)) return false;
      out.digest=digest; coverage=out; return true;
   }
   bool Head(AZClockProofHead &head) { return m_writer.Head(head); }
   // ROUND16 Section B: restore the producer view from a cursor that
   // the caller already drove to READY in bounded slices (one Advance
   // per Step/Timer call; this method itself verifies nothing from
   // the store). The coverage is re-derived from the copied rows,
   // proofs and digests and must equal the supplied digest, and its
   // binding/history/generation must equal this policy's; otherwise
   // the view is refused and left untouched. The restore NEVER
   // revives a runtime anchor: the lease stays absent, the last
   // quote is cleared, the coalesce group starts empty, and the
   // producer is in gap until a fresh pair is acquired under the
   // fresh challenge frozen at Configure. Old mappings are preserved
   // exactly; the outage between the last retained row and the next
   // fresh-pair step is never backfilled (the first post-pair step
   // starts a new group, and a row discontinuity resets the group
   // before counting, as in Poll). The caller must have restored the
   // writer head (Begin/BeginStep) to the same head first.
   // ROUND16 Section C (Section B M1 wiring): restore the view from
   // a replay cursor the caller already drove to READY in bounded
   // slices. The cursor's VerifiedCoverage output is passed DIRECTLY
   // — never a re-serialized or caller-rebuilt coverage — and the
   // verified head must equal the writer head, exactly as RestoreView
   // requires. This is the only production wiring path for restore.
   bool RestoreViewFromCursor(CAZClockReplayCursor &cursor,const AZClockProofHead &head,AZError &error)
   {
      AZClockCoverage verified; if(!cursor.VerifiedCoverage(verified,error)) return false;
      AZClockProofHead verified_head; if(!cursor.VerifiedHead(verified_head)) return AZFail(error,"operating_producer_restore","cursor has no verified head for restore");
      if(verified_head.last_digest!=head.last_digest || verified_head.last_sequence!=head.last_sequence)
         return AZFail(error,"operating_producer_restore","cursor verified head must equal the retained head before view restore");
      // A candidate-only prefix has no installed lease and no operating
      // rows. Obtain the empty active segment from the verified cursor;
      // its descriptor supplies metadata, never invented coverage.
      if(ArraySize(verified.rows)==0 && StringLen(verified.historical_digest)==0 && verified.policy_generation==0)
         if(!cursor.VerifiedCoverageForLineage(m_lineage_id,m_policy.historical_digest,m_policy.generation,verified,error)) return false;
      if(!RestoreView(verified,head,error)) return false;
      m_restored_from_proof=true; return true;
   }
   bool RestoreView(const AZClockCoverage &coverage,const AZClockProofHead &head,AZError &error)
   {
      if(!m_configured) return AZFail(error,"operating_producer_config","producer requires Configure before RestoreView");
      if(m_has_lease) return AZFail(error,"operating_producer_restore","restore must precede any live lease; never revive an old pair");
      // ROUND16 Section C (Section B M1 hardening, mirroring the
      // Python restore_from_coverage fresh-view rule): restore runs
      // only on a fresh producer — no live lease AND an empty view.
      // A second restore onto a populated view refuses instead of
      // silently overwriting retained mappings.
      if(ArraySize(m_view_rows)>0) return AZFail(error,"operating_producer_restore","restore requires an empty view; never overwrite a populated view");
      if(m_writer==NULL) return AZFail(error,"operating_producer_config","producer requires a writer before RestoreView");
      AZClockProofHead writer_head;
      if(!m_writer.Head(writer_head) || writer_head.last_digest!=head.last_digest || writer_head.last_sequence!=head.last_sequence)
         return AZFail(error,"operating_producer_restore","writer head must equal the verified retained head before view restore");
      if(!AZBindingSame(coverage.binding,m_binding) || coverage.historical_digest!=m_policy.historical_digest || coverage.policy_generation!=m_policy.generation)
         return AZFail(error,"operating_producer_restore","restored coverage must match this policy binding, history and generation");
      if(ArraySize(coverage.rows)!=ArraySize(coverage.row_proof_records) || ArraySize(coverage.rows)!=ArraySize(coverage.proof_chain_digests))
         return AZFail(error,"operating_producer_restore","restored coverage rows, proofs and digests must align");
      // ROUND16 Section C (Section B M1 hardening, mirroring Python
      // _validate_row): every restored row must itself be valid
      // (ordered half-open span mapping server to UTC at a candidate
      // offset with provenance/version). A digest-valid coverage of
      // malformed rows still refuses.
      for(int ri=0;ri<ArraySize(coverage.rows);ri++)
         if(!AZClockRowValid(coverage.rows[ri],error)) return false;
      // Re-derive the digest from the copied view, exactly as
      // Coverage() does, and refuse any mismatch: the caller digest
      // is never trusted on its own.
      AZClockRow saved_rows[]; long saved_proofs[]; string saved_digests[];
      int n=ArraySize(coverage.rows);
      ArrayResize(saved_rows,n); ArrayResize(saved_proofs,n); ArrayResize(saved_digests,n);
      for(int i=0;i<n;i++) { saved_rows[i]=coverage.rows[i]; saved_proofs[i]=coverage.row_proof_records[i]; saved_digests[i]=coverage.proof_chain_digests[i]; }
      AZClockCoverage check; check.binding=m_binding; check.historical_digest=m_policy.historical_digest; check.previous_digest=""; check.policy_generation=m_policy.generation;
      check.sequence=n; ArrayResize(check.rows,n); ArrayResize(check.row_proof_records,n); ArrayResize(check.proof_chain_digests,n);
      for(int i=0;i<n;i++) { check.rows[i]=saved_rows[i]; check.row_proof_records[i]=saved_proofs[i]; check.proof_chain_digests[i]=saved_digests[i]; }
      string digest; if(!AZOperatingCoverageDigest(check,digest,error) || digest!=coverage.digest)
         return AZFail(error,"operating_producer_restore","restored coverage digest does not re-derive from its rows");
      ArrayResize(m_view_rows,n); ArrayResize(m_view_proofs,n); ArrayResize(m_view_digests,n);
      for(int i=0;i<n;i++) { m_view_rows[i]=saved_rows[i]; m_view_proofs[i]=saved_proofs[i]; m_view_digests[i]=saved_digests[i]; }
      // Fresh group: the next step after a fresh pair can never join
      // the pre-restart group (its raw-step prefix is not carried in
      // a coverage), and a row discontinuity would reset it anyway.
      // Keeping the old group would let a later coalesce name steps
      // it cannot prove; starting fresh keeps every future coalesce
      // provable from the new group's own steps.
      ArrayResize(m_group_steps,0); ArrayResize(m_group_rows,0); m_group_coalesce_proof=0;
      m_has_last_quote=false; m_last_quote_seq=0; m_gap=true; m_first_post_pair_pending=true;
      m_has_old_lease=false; m_pair_count=0;
      error.code=""; error.message=""; return true;
   }
   // Staged pair acquisition: exactly one HTTP request per call.
   // stage 0 = first request stored (pair in progress), 1 = pair
   // complete with a new lease installed. A failure leaves the
   // confirmed policy and the previous lease expiry unchanged and
   // arms a 60 s retry; pair progress is discarded (the next attempt
   // restarts the pair). The challenge is frozen at Configure, before
   // the first HTTP request, and is never re-read during the pair.
   bool PairStep(const bool renewal,int &stage,AZError &error)
   {
      stage=0;
      if(!m_configured) return AZFail(error,"operating_producer_config","producer requires Configure before PairStep");
      long now_uptime=m_source.UptimeMsc();
      if(m_pair_count==0 && m_next_retry_uptime>0 && now_uptime<m_next_retry_uptime)
         return AZFail(error,"operating_pair_retry","pair retry not yet due");
      if(m_pair_count==0) m_pair_renewal=renewal;
      int idx=m_pair_count;
      string source=idx==0 ? "cloudflare_trace" : "google_generate_204";
      string endpoint=idx==0 ? "https://www.cloudflare.com/cdn-cgi/trace?az03="+IntegerToString(now_uptime)
                             : "https://www.google.com/generate_204?az03="+IntegerToString(now_uptime);
      IAZHttp *http=idx==0 ? m_cloudflare : m_google;
      AZClockQuoteProof before,after;
      if(!m_source.Quote(m_binding,before,error)) return FailPair(error,error.code,error.message);
      before.active_lease_record=0;
      uchar empty_body[]; AZHttpReply reply;
      if(!http.Request("GET",endpoint,empty_body,3000,reply,error)) return FailPair(error,error.code,error.message);
      if(!m_source.Quote(m_binding,after,error)) return FailPair(error,error.code,error.message);
      after.active_lease_record=0;
      AZClockPairRequest request;
      if(!AZClockPairRequestFromReply(source,reply,before,after,request,error)) return FailPair(error,error.code,error.message);
      // Capture the exact raw body now: the reply is not retained
      // across staged PairStep calls, and the artifact must hash
      // exactly what the server returned (including empty 204).
      ArrayResize(m_pair_raw_bodies[idx].bytes,ArraySize(reply.raw_body));
      ArrayCopy(m_pair_raw_bodies[idx].bytes,reply.raw_body,0,0,ArraySize(reply.raw_body));
      m_pair_requests[idx]=request; m_pair_count=idx+1;
      if(m_pair_count<2) { stage=0; error.code=""; error.message=""; return true; }
      // Final after-observation freezes pair_uptime.
      long pair_uptime=m_pair_requests[1].after.observed_uptime_msc;
      AZClockPairRequest r0=m_pair_requests[0],r1=m_pair_requests[1];
      long observed_utc=0,anchor_msc=0;
      if(!AZClockPairNormalizeAndFit(r0.start_uptime_msc,r0.end_uptime_msc,r0.date_utc,r1.start_uptime_msc,r1.end_uptime_msc,r1.date_utc,pair_uptime,m_policy.offset_seconds,observed_utc,anchor_msc,error))
         return FailPair(error,error.code,error.message);
      if(!AZClockPairCandidateFit(r0.http,r1.http,r0.date_utc,r1.date_utc,pair_uptime,observed_utc,m_policy.offset_seconds,error))
         return FailPair(error,error.code,error.message);
      // Lease build. observed_server is the latest acquisition quote
      // broker second; the lease sequence is the lease record's own
      // sequence inside the pair batch (base+6).
      long base=m_writer.NextSequence();
      AZClockLease lease;
      lease.binding=m_binding; lease.id="az03-clock-lease-"+IntegerToString(observed_utc)+"-"+m_policy.id;
      lease.policy_id=m_policy.id; lease.historical_digest=m_policy.historical_digest;
      lease.source_id=AZ03_CLOCK_LEASE_SOURCE_ID; lease.source_version=AZ03_CLOCK_LEASE_SOURCE_VERSION;
      lease.previous_digest=m_writer.LastDigest();
      lease.service_instance=m_service_instance; lease.consumer_instance=m_consumer_instance; lease.challenge_nonce=m_challenge_nonce;
      lease.policy_generation=m_policy.generation; lease.sequence=base+6;
      lease.observed_server=(r0.after.server_msc>r1.after.server_msc ? r0.after.server_msc : r1.after.server_msc)/1000; lease.observed_utc=observed_utc;
      lease.expires_server=lease.observed_server+600; lease.expires_utc=observed_utc+600; lease.pair_uptime_msc=pair_uptime;
      lease.offset_seconds=m_policy.offset_seconds;
      if(!AZClockPerRequestSampleDigest("cloudflare_trace",r0.before.server_msc/1000,r0.date_utc,r0.end_uptime_msc-r0.start_uptime_msc,lease.cloudflare_sample_digest,error))
         return FailPair(error,error.code,error.message);
      if(!AZClockPerRequestSampleDigest("google_generate_204",r1.before.server_msc/1000,r1.date_utc,r1.end_uptime_msc-r1.start_uptime_msc,lease.google_sample_digest,error))
         return FailPair(error,error.code,error.message);
      if(!AZClockAcquisitionQuoteDigest(r0.before.server_msc/1000,r0.after.server_msc/1000,r1.before.server_msc/1000,r1.after.server_msc/1000,lease.quote_sample_digest,error))
         return FailPair(error,error.code,error.message);
      AZClockLeaseProof lproof; lproof.lease=lease; lproof.cloudflare_http_record=base+1; lproof.google_http_record=base+4;
      // Pair batch, per-request order: before-quote, http,
      // after-quote per request, then the lease. Acquisition quote
      // records carry active_lease_record=0.
      string kinds[7]; string lineages[7]; AZOperatingProofBytes payloads[7];
      kinds[0]="quote"; kinds[1]="http"; kinds[2]="quote"; kinds[3]="quote"; kinds[4]="http"; kinds[5]="quote"; kinds[6]="lease";
      for(int i=0;i<7;i++) lineages[i]=m_lineage_id;
      if(!EncodePayload(r0.before,payloads[0].bytes,error) || !EncodePayload(r0.http,payloads[1].bytes,error) || !EncodePayload(r0.after,payloads[2].bytes,error) ||
         !EncodePayload(r1.before,payloads[3].bytes,error) || !EncodePayload(r1.http,payloads[4].bytes,error) || !EncodePayload(r1.after,payloads[5].bytes,error) ||
         !EncodePayload(lproof,payloads[6].bytes,error)) return FailPair(error,error.code,error.message);
      AZOperatingProofBytes artifacts[2]; string artifact_shas[2];
      // Artifacts are the exact raw bodies captured at request time,
      // in request order (cloudflare, then google).
      artifacts[0]=m_pair_raw_bodies[0]; artifacts[1]=m_pair_raw_bodies[1];
      artifact_shas[0]=r0.http.response_body_sha256; artifact_shas[1]=r1.http.response_body_sha256;
      if(!CommitBatch(kinds,lineages,payloads,artifacts,artifact_shas,error)) return FailPair(error,error.code,error.message);
      if(m_pair_renewal && m_has_lease) { m_old_lease=m_lease; m_old_lease_seq=m_lease_seq; m_has_old_lease=true; }
      else m_has_old_lease=false;
      m_lease=lease; m_lease_seq=base+6; m_has_lease=true;
      m_pair_uptime=pair_uptime; m_produced_uptime=pair_uptime; m_pair_count=0;
      m_first_post_pair_pending=!m_pair_renewal; m_gap=false;
      stage=1; error.code=""; error.message=""; return true;
   }
   // Continuity poll: no HTTP. Returns stepped=true when a step (and
   // possibly a coalesce) was committed. A gap/backwards/agreement
   // refusal emits nothing, clears the last quote and the group, and
   // arms the seed path for the next poll; it never spans the gap.
   bool Poll(const AZClockQuoteProof &quote,bool &stepped,AZError &error)
   {
      stepped=false;
      if(!m_configured) return AZFail(error,"operating_producer_config","producer requires Configure before Poll");
      if(quote.symbol!=m_binding.symbol || quote.server_msc<=0 || quote.bid<=0 || quote.ask<quote.bid)
         return AZFail(error,"operating_quote_proof","poll quote must carry the bound symbol and positive prices");
      if(!m_has_lease) return AZFail(error,"operating_lease_missing","continuity poll requires an active lease");
      if(m_last_observation_uptime>0 && quote.observed_uptime_msc<m_last_observation_uptime)
      { EnterGap(quote); return AZFail(error,"operating_quote_backwards","quote observation moved backwards"); }
      long derived=m_lease.observed_utc*1000+(quote.observed_uptime_msc-m_lease.pair_uptime_msc);
      if(derived< m_lease.observed_utc*1000 || derived>=m_lease.expires_utc*1000)
         return AZFail(error,"operating_lease_expired","lease half-open window ended");
      long quote_utc_msc=quote.server_msc-(long)m_lease.offset_seconds*1000;
      long diff=quote_utc_msc-derived; if(diff<0) diff=-diff;
      if(diff>2000) { EnterGap(quote); return AZFail(error,"operating_quote_stale","poll quote disagrees with the lease anchor by more than 2000 ms"); }
      if(!m_has_last_quote)
      {
         // Seed path: first post-pair quote, or first quote after a
         // gap. No step until a subsequent advancing quote, no
         // seed/backfill record, no uncovered initial second.
         if(m_first_post_pair_pending)
         {
            long second=quote.server_msc/1000; bool overlap=false;
            for(int i=0;i<ArraySize(m_map.rows);i++)
               if(m_map.rows[i].server_from<=second && m_map.rows[i].server_until>=second+1) overlap=true;
            // Verified restart can seed after an outage under the NEW
            // independent lease; no row spans the outage. A fresh home
            // still needs the finite historical bootstrap overlap.
            if(!overlap && !(m_restored_from_proof && m_policy.confirmed)) return AZFail(error,"operating_bootstrap_overlap","first post-pair quote requires historical overlap through its second+1");
            m_first_post_pair_pending=false;
         }
         AZClockQuoteProof seed=quote; seed.active_lease_record=m_lease_seq;
         string kinds[1]; string lineages[1]; AZOperatingProofBytes payloads[1];
         kinds[0]="quote"; lineages[0]=m_lineage_id;
         if(!EncodePayload(seed,payloads[0].bytes,error)) return false;
         AZOperatingProofBytes no_artifacts[]; string no_shas[];
         long base=m_writer.NextSequence();
         if(!CommitBatch(kinds,lineages,payloads,no_artifacts,no_shas,error)) return false;
         m_last_quote=seed; m_last_quote_seq=base; m_has_last_quote=true; m_gap=false;
         m_last_observation_uptime=quote.observed_uptime_msc; m_produced_uptime=quote.observed_uptime_msc;
         error.code=""; error.message=""; return true;
      }
      // Normal path: gap, duplicate, then step.
      if(quote.observed_uptime_msc-m_last_quote.observed_uptime_msc>3000)
      { EnterGap(quote); return AZFail(error,"operating_observation_gap","observation gap over 3000 ms breaks continuation"); }
      if(quote.server_msc<m_last_quote.server_msc)
      { EnterGap(quote); return AZFail(error,"operating_quote_backwards","quote server time moved backwards"); }
      AZClockQuoteProof poll_quote=quote; poll_quote.active_lease_record=m_lease_seq;
      long base=m_writer.NextSequence();
      if(quote.server_msc/1000==m_last_quote.server_msc/1000)
      {
         // Coverage has second resolution. Distinct millisecond ticks
         // within one second are evidence only, exactly like duplicates.
         // Never emit an empty step or reset the pair age.
         string kinds[1]; string lineages[1]; AZOperatingProofBytes payloads[1];
         kinds[0]="quote"; lineages[0]=m_lineage_id;
         if(!EncodePayload(poll_quote,payloads[0].bytes,error)) return false;
         AZOperatingProofBytes no_artifacts[]; string no_shas[];
         if(!CommitBatch(kinds,lineages,payloads,no_artifacts,no_shas,error)) return false;
         m_last_quote=poll_quote; m_last_quote_seq=base; m_last_observation_uptime=quote.observed_uptime_msc; m_produced_uptime=quote.observed_uptime_msc;
         // A quote-only renewal handoff has already seeded the NEW lease.
         // The next step must close under it, never the retired old lease.
         m_has_old_lease=false;
         error.code=""; error.message=""; return true;
      }
      // Step path, with renewal split handling.
      long step_lease_seq=m_lease_seq; bool split=false;
      if(m_has_old_lease)
      {
         long derived_old=m_old_lease.observed_utc*1000+(quote.observed_uptime_msc-m_old_lease.pair_uptime_msc);
         // derived_old is UTC: compare the quote in UTC too (server
         // time minus the old lease's broker offset), or the <=2000 ms
         // condition can never hold at offsets 7200/10800.
         long quote_utc_old=quote.server_msc-(long)m_old_lease.offset_seconds*1000;
         long q_old=quote_utc_old-derived_old; if(q_old<0) q_old=-q_old;
         if(derived_old>=m_old_lease.observed_utc*1000 && derived_old<m_old_lease.expires_utc*1000 && q_old<=2000)
         { step_lease_seq=m_old_lease_seq; split=true; }
         else
         {
            // Shared quote valid under the new lease only: seed the
            // new lease, no old step, old lease retired.
            m_has_old_lease=false;
            string kinds[1]; string lineages[1]; AZOperatingProofBytes payloads[1];
            kinds[0]="quote"; lineages[0]=m_lineage_id;
            if(!EncodePayload(poll_quote,payloads[0].bytes,error)) return false;
            AZOperatingProofBytes no_artifacts[]; string no_shas[];
            if(!CommitBatch(kinds,lineages,payloads,no_artifacts,no_shas,error)) return false;
            m_last_quote=poll_quote; m_last_quote_seq=base; m_last_observation_uptime=quote.observed_uptime_msc; m_produced_uptime=quote.observed_uptime_msc;
            error.code=""; error.message=""; return true;
         }
      }
      AZClockRow row;
      row.server_from=m_last_quote.server_msc/1000+1; row.server_until=quote.server_msc/1000+1;
      row.utc_from=row.server_from-m_lease.offset_seconds; row.utc_until=row.server_until-m_lease.offset_seconds;
      row.offset_seconds=m_lease.offset_seconds; row.provenance="operating"; row.version="observed-second-v1";
      // A gap in the row stream resets the coalesce group BEFORE
      // counting the new step.
      int gn=ArraySize(m_group_steps);
      if(gn>0)
      {
         AZClockRow last=m_group_rows[gn-1];
         if(last.server_until!=row.server_from || last.utc_until!=row.utc_from || last.offset_seconds!=row.offset_seconds)
         { ArrayResize(m_group_steps,0); ArrayResize(m_group_rows,0); m_group_coalesce_proof=0; gn=0; }
      }
      AZClockStepProof sp; sp.from_quote_record=m_last_quote_seq; sp.to_quote_record=base; sp.lease_record=step_lease_seq; sp.row=row;
      // Batch: quote, step, and a coalesce when the group reaches
      // 256/512/768/1024 steps (naming the full group prefix).
      int group_after=gn+1;
      bool emit_coalesce=(group_after==256 || group_after==512 || group_after==768 || group_after==1024);
      AZClockCoalesceProof cp; long coalesce_seq=0;
      // View digest before the step is applied is not the coalesce
      // prior digest: the coalesce covers the view AFTER this step,
      // so compute it after tentatively appending the step below.
      string kinds[]; string lineages[]; AZOperatingProofBytes payloads[];
      ArrayResize(kinds,emit_coalesce ? 3 : 2); ArrayResize(lineages,emit_coalesce ? 3 : 2); ArrayResize(payloads,emit_coalesce ? 3 : 2);
      kinds[0]="quote"; kinds[1]="step"; lineages[0]=m_lineage_id; lineages[1]=m_lineage_id;
      if(!EncodePayload(poll_quote,payloads[0].bytes,error) || !EncodePayload(sp,payloads[1].bytes,error)) return false;
      // Tentative view append for the prior-coverage digest.
      int vn=ArraySize(m_view_rows);
      ArrayResize(m_view_rows,vn+1); m_view_rows[vn]=row;
      ArrayResize(m_view_proofs,vn+1); m_view_proofs[vn]=base+1;
      ArrayResize(m_view_digests,vn+1); m_view_digests[vn]="";
      // The step record digest is needed for the view; compute it
      // from the batch records built below, then fill it in.
      AZClockProofRecord step_records[];
      {
         string k2[2]; string l2[2]; AZOperatingProofBytes p2[2];
         k2[0]="quote"; k2[1]="step"; l2[0]=m_lineage_id; l2[1]=m_lineage_id; p2[0]=payloads[0]; p2[1]=payloads[1];
         if(!BuildRecords(k2,l2,p2,step_records,error)) return false;
      }
      m_view_digests[vn]=step_records[1].digest;
      if(emit_coalesce)
      {
         long refs[]; ArrayResize(refs,group_after);
         for(int s=0;s<gn;s++) refs[s]=m_group_steps[s];
         refs[gn]=base+1;
         AZClockRow first_row=gn>0 ? m_group_rows[0] : row;
         cp.row.server_from=first_row.server_from; cp.row.server_until=row.server_until;
         cp.row.utc_from=first_row.utc_from; cp.row.utc_until=row.utc_until;
         cp.row.offset_seconds=row.offset_seconds; cp.row.provenance="operating"; cp.row.version="observed-second-v1";
         ArrayResize(cp.step_records,group_after); for(int s=0;s<group_after;s++) cp.step_records[s]=refs[s];
         if(!CoverageDigestNow(cp.prior_coverage_digest,error)) return false;
         kinds[2]="coalesce"; lineages[2]=m_lineage_id;
         if(!EncodePayload(cp,payloads[2].bytes,error)) return false;
         coalesce_seq=base+2;
      }
      AZOperatingProofBytes no_artifacts[]; string no_shas[];
      if(!CommitBatch(kinds,lineages,payloads,no_artifacts,no_shas,error))
      {
         // Roll back the tentative view append: a failed commit
         // publishes nothing, so the producer view must not advance.
         ArrayResize(m_view_rows,vn); ArrayResize(m_view_proofs,vn); ArrayResize(m_view_digests,vn);
         return false;
      }
      // Commit succeeded: apply view/group state.
      ArrayResize(m_group_steps,gn+1); m_group_steps[gn]=base+1;
      ArrayResize(m_group_rows,gn+1); m_group_rows[gn]=row;
      if(emit_coalesce)
      {
         // The view currently holds the tentative step row; the
         // coalesce digest for the view row is the COMMITTED coalesce
         // record digest. The coalesce is the final record of the
         // committed batch, so the writer head digest captured
         // immediately after the successful commit is exactly that
         // digest, and the head sequence must equal the precommit
         // coalesce sequence. Rebuilding the records here would
         // describe a hypothetical later batch (advanced sequence and
         // previous digest), not the committed batch, and must never
         // be used as the view digest.
         AZClockProofHead committed_head;
         if(!m_writer.Head(committed_head) || committed_head.last_sequence!=coalesce_seq)
            return AZFail(error,"operating_coalesce_commit","committed coalesce head does not match the emitted sequence");
         m_pending_view_digest=committed_head.last_digest;
         ApplyCoalesceToView(cp,coalesce_seq);
         if(group_after==1024) { ArrayResize(m_group_steps,0); ArrayResize(m_group_rows,0); m_group_coalesce_proof=0; }
      }
      if(split) m_has_old_lease=false;
      m_last_quote=poll_quote; m_last_quote_seq=base;
      m_last_observation_uptime=quote.observed_uptime_msc; m_produced_uptime=quote.observed_uptime_msc;
      stepped=true; error.code=""; error.message=""; return true;
   }
   bool PollFromSource(bool &stepped,AZError &error)
   {
      stepped=false;
      if(!m_configured) return AZFail(error,"operating_producer_config","producer requires Configure before PollFromSource");
      AZClockQuoteProof quote;
      if(!m_source.Quote(m_binding,quote,error)) return false;
      return Poll(quote,stepped,error);
   }
};
#endif
