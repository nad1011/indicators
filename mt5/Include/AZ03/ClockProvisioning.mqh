#ifndef AZ03_CLOCK_PROVISIONING_MQH
#define AZ03_CLOCK_PROVISIONING_MQH
#include "ServiceInputs.mqh"
// ROUND14 Task A / C1b: candidate/export/transition sidecar codecs ONLY.
// This header performs pure byte encode/decode and shape validation. It
// owns no file, journal, HTTP, controller, Panel or readiness behavior:
// it cannot read journal authority, stage or confirm a policy, grant
// operating readiness, or resolve an authority descriptor against the
// latest committed checkpoint. Those are Task 4 caller-context steps.
// Shape validity here is never authorization and never evidence replay.
// clock-policy-v1 payload bytes (AZOperatingEncodePolicy of a confirmed
// policy) are unchanged by this header. No trading APIs are used here.
#define AZ03_CLOCK_CANDIDATE_REQUEST_WRAPPER "az03-clock-candidate-request-v1"
#define AZ03_CLOCK_CANDIDATE_RESULT_WRAPPER "az03-clock-candidate-result-v1"
#define AZ03_CLOCK_POLICY_AUTHORITY_WRAPPER "az03-clock-policy-authority-v1"
struct AZClockCandidateRequest
{
   AZBinding binding;
   string request_id,action;
   AZClockChallenge challenge;
   long staged_journal_sequence,staged_owner_generation,expires_uptime_msc;
   string staged_state_digest;
   AZClockMap historical;
   AZClockLeasePolicy policy;
};
struct AZClockCandidateResult
{
   AZBinding binding;
   string request_id,request_digest;
   AZServiceSnapshot frame;
};
struct AZClockPolicyAuthority
{
   AZBinding binding;
   long authorization_sequence,authorization_owner_generation;
   string authorization_record_digest,policy_digest;
};
struct AZClockTransitionDescriptor
{
   AZBinding binding;
   string request_digest;
   long old_authorization_sequence;
   string old_authorization_record_digest;
   AZClockRecoveryProposal proposal;
   AZClockTransitionProof transition;
};
bool AZProvisioningCodeAZClockCandidateRequest(CAZBinaryIO &io,AZClockCandidateRequest &v)
{
   if(!AZStateCodeAZBinding(io,v.binding) || !io.Text(v.request_id) || !io.Text(v.action) ||
      !AZOperatingCodeAZClockChallenge(io,v.challenge) || !io.Long(v.staged_journal_sequence) ||
      !io.Long(v.staged_owner_generation) || !io.Long(v.expires_uptime_msc) || !io.Text(v.staged_state_digest) ||
      !AZStateCodeAZClockMap(io,v.historical) || !AZOperatingCodeAZClockLeasePolicy(io,v.policy)) return false;
   return io.Good();
}
bool AZProvisioningCodeAZClockCandidateResult(CAZBinaryIO &io,AZClockCandidateResult &v)
{
   if(!AZStateCodeAZBinding(io,v.binding) || !io.Text(v.request_id) || !io.Text(v.request_digest) ||
      !AZServiceCodeV2(io,v.frame)) return false;
   return io.Good();
}
bool AZProvisioningCodeAZClockPolicyAuthority(CAZBinaryIO &io,AZClockPolicyAuthority &v)
{
   if(!AZStateCodeAZBinding(io,v.binding) || !io.Long(v.authorization_sequence) ||
      !io.Long(v.authorization_owner_generation) || !io.Text(v.authorization_record_digest) ||
      !io.Text(v.policy_digest)) return false;
   return io.Good();
}
bool AZProvisioningCodeAZClockTransitionDescriptor(CAZBinaryIO &io,AZClockTransitionDescriptor &v)
{
   if(!AZStateCodeAZBinding(io,v.binding) || !io.Text(v.request_digest) || !io.Long(v.old_authorization_sequence) ||
      !io.Text(v.old_authorization_record_digest) || !AZOperatingCodeAZClockRecoveryProposal(io,v.proposal) ||
      !AZOperatingCodeAZClockTransitionProof(io,v.transition)) return false;
   return io.Good();
}
bool AZProvisioningCandidateRequestValid(const AZClockCandidateRequest &v,AZError &error)
{
   if(!AZBindingValid(v.binding)) return AZFail(error,"operating_candidate_binding","bound candidate binding required");
   if(StringLen(v.request_id)==0) return AZFail(error,"operating_candidate_request_id","nonempty candidate request id required");
   if(v.action!="clock_lease_policy" && v.action!="clock_recovery")
      return AZFail(error,"operating_candidate_action","candidate action must be clock_lease_policy or clock_recovery");
   if(!AZBindingSame(v.challenge.binding,v.binding) || v.challenge.owner_generation<0 ||
      StringLen(v.challenge.consumer_instance)==0 || StringLen(v.challenge.nonce)==0 || v.challenge.issued_uptime_msc<0)
      return AZFail(error,"operating_candidate_challenge","bound current challenge required");
   if(v.staged_journal_sequence<0 || v.staged_owner_generation<0 ||
      v.staged_owner_generation!=v.challenge.owner_generation || v.expires_uptime_msc<=0 ||
      StringLen(v.staged_state_digest)==0)
      return AZFail(error,"operating_candidate_stage","staged owner, sequence and positive expiry required");
   // Expiry is Stage uptime + 60000 ms, never challenge issuance + 60000.
   // This codec holds no Stage uptime, so exact Stage-lifetime
   // verification stays Task 4; only a non-positive expiry refuses here.
   if(!AZBindingSame(v.historical.envelope.binding,v.binding))
      return AZFail(error,"operating_candidate_binding","historical map must share the candidate binding");
   if(!AZClockLeasePolicyValid(v.policy,error)) return false;
   if(v.policy.confirmed) return AZFail(error,"operating_candidate_unconfirmed","candidate policy must stay unconfirmed");
   if(!AZBindingSame(v.policy.binding,v.binding))
      return AZFail(error,"operating_candidate_binding","candidate policy must share the candidate binding");
   string digest; if(!AZClockMapDigest(v.historical,digest,error) || digest!=v.policy.historical_digest)
      return AZFail(error,"operating_candidate_history","candidate policy must bind the exact historical map bytes");
   return true;
}
bool AZProvisioningCandidateResultValid(const AZClockCandidateResult &v,AZError &error)
{
   if(!AZBindingValid(v.binding)) return AZFail(error,"operating_candidate_binding","bound candidate binding required");
   if(StringLen(v.request_id)==0) return AZFail(error,"operating_candidate_request_id","nonempty candidate request id required");
   if(!AZOperatingIsHex64(v.request_digest)) return AZFail(error,"operating_candidate_digest","lowercase request digest required");
   if(!AZBindingSame(v.frame.binding,v.binding))
      return AZFail(error,"operating_candidate_binding","candidate frame must share the candidate binding");
   if(v.frame.clock_status!="candidate") return AZFail(error,"operating_candidate_status","candidate frame status must be candidate");
   if(v.frame.sequence!=1) return AZFail(error,"operating_candidate_sequence","candidate frame sequence is evidence-local 1");
   if(ArraySize(v.frame.coverage.rows)!=0 || ArraySize(v.frame.coverage.row_proof_records)!=0 ||
      ArraySize(v.frame.coverage.proof_chain_digests)!=0)
      return AZFail(error,"operating_candidate_coverage","candidate coverage is zero rows, references and digests");
   if(!AZBindingSame(v.frame.clock.envelope.binding,v.binding))
      return AZFail(error,"operating_candidate_binding","candidate frame map must share the candidate binding");
   if(StringLen(v.frame.service_instance)==0 || StringLen(v.frame.consumer_instance)==0 ||
      StringLen(v.frame.challenge_nonce)==0 || v.frame.pair_uptime_msc<=0 ||
      v.frame.produced_uptime_msc<v.frame.pair_uptime_msc)
      return AZFail(error,"operating_candidate_frame","fresh candidate frame instances, challenge and pair required");
   // Coverage/proof-head bindings are deliberately not constrained here:
   // the Python mirror's empty coverage/head fixtures carry empty
   // bindings, and tightening them is a Task 4 caller-context decision.
   // Matching this result against a live request/challenge is likewise
   // not a codec step: these bytes alone cannot prove freshness.
   return true;
}
bool AZProvisioningPolicyAuthorityValid(const AZClockPolicyAuthority &v,AZError &error)
{
   if(!AZBindingValid(v.binding)) return AZFail(error,"operating_policy_authority","bound authority binding required");
   if(v.authorization_sequence<=0 || v.authorization_owner_generation<0 ||
      !AZOperatingIsHex64(v.authorization_record_digest) || !AZOperatingIsHex64(v.policy_digest))
      return AZFail(error,"operating_policy_authority","positive authorization sequence and lowercase digests required");
   return true;
}
bool AZProvisioningTransitionDescriptorValid(const AZClockTransitionDescriptor &v,AZError &error)
{
   if(!AZBindingValid(v.binding)) return AZFail(error,"operating_transition_binding","bound descriptor binding required");
   if(!AZOperatingIsHex64(v.request_digest)) return AZFail(error,"operating_transition_digest","lowercase request digest required");
   if(v.old_authorization_sequence<=0 || !AZOperatingIsHex64(v.old_authorization_record_digest))
      return AZFail(error,"operating_transition_authority","positive old authorization sequence and record digest required");
   if(!AZBindingSame(v.proposal.historical.envelope.binding,v.binding))
      return AZFail(error,"operating_transition_binding","proposal history must share the descriptor binding");
   if(!AZClockLeasePolicyValid(v.proposal.policy,error)) return false;
   if(v.proposal.policy.confirmed) return AZFail(error,"operating_transition_unconfirmed","proposal policy must stay unconfirmed");
   if(!AZBindingSame(v.proposal.policy.binding,v.binding))
      return AZFail(error,"operating_transition_binding","proposal policy must share the descriptor binding");
   string map_digest; if(!AZClockMapDigest(v.proposal.historical,map_digest,error) || map_digest!=v.proposal.policy.historical_digest)
      return AZFail(error,"operating_transition_history","proposal policy must bind the exact historical map bytes");
   if(!AZBindingSame(v.proposal.candidate_lease.binding,v.binding) || !AZBindingSame(v.proposal.proof_head.binding,v.binding))
      return AZFail(error,"operating_transition_binding","proposal lease and head must share the descriptor binding");
   if(!AZBindingSame(v.transition.binding,v.binding))
      return AZFail(error,"operating_transition_binding","transition proof must share the descriptor binding");
   if(StringLen(v.transition.old_lineage_root)==0 || StringLen(v.transition.new_lineage_root)==0 ||
      !AZOperatingIsHex64(v.transition.old_historical_digest) || !AZOperatingIsHex64(v.transition.old_proof_digest) ||
      !AZOperatingIsHex64(v.transition.preserved_state_digest) || !AZOperatingIsHex64(v.transition.consumed_mapping_digest))
      return AZFail(error,"operating_transition_proof","transition lineage roots and digests required");
   string policy_digest,lease_digest;
   if(!AZOperatingPolicyDigest(v.proposal.policy,policy_digest,error) || policy_digest!=v.transition.new_policy_digest ||
      map_digest!=v.transition.new_historical_digest ||
      !AZOperatingLeaseDigest(v.proposal.candidate_lease,lease_digest,error) || lease_digest!=v.transition.candidate_lease_digest)
      return AZFail(error,"operating_transition_proof","transition must name the exact proposal policy, map and lease digests");
   return true;
}
bool AZProvisioningEncodeCandidateRequest(const AZClockCandidateRequest &v,uchar &bytes[],AZError &error)
{
   if(!AZProvisioningCandidateRequestValid(v,error)) return false;
   AZClockCandidateRequest copy=v; CAZBinaryIO io;
   if(!AZProvisioningCodeAZClockCandidateRequest(io,copy) || !io.Bytes(bytes)) return AZFail(error,"operating_encode","candidate request encoding failed");
   return true;
}
bool AZProvisioningDecodeCandidateRequest(const uchar &bytes[],AZClockCandidateRequest &v,AZError &error)
{
   CAZBinaryIO io; io.Decode(bytes); AZClockCandidateRequest staged;
   if(!AZProvisioningCodeAZClockCandidateRequest(io,staged) || !io.End()) return AZFail(error,"operating_candidate_decode","complete candidate request required");
   if(!AZProvisioningCandidateRequestValid(staged,error)) return false;
   v=staged; return true;
}
bool AZProvisioningCandidateRequestDigest(const AZClockCandidateRequest &v,string &digest,AZError &error)
{
   uchar bytes[]; if(!AZProvisioningEncodeCandidateRequest(v,bytes,error)) return false;
   return AZBinaryDigest(bytes,digest);
}
bool AZProvisioningEncodeCandidateRequestFile(const AZClockCandidateRequest &v,uchar &wrapped[],AZError &error)
{
   uchar payload[]; if(!AZProvisioningEncodeCandidateRequest(v,payload,error)) return false;
   return AZOperatingWrapCommitted(AZ03_CLOCK_CANDIDATE_REQUEST_WRAPPER,payload,wrapped,error);
}
bool AZProvisioningDecodeCandidateRequestFile(const uchar &wrapped[],AZClockCandidateRequest &v,AZError &error)
{
   uchar payload[]; if(!AZOperatingUnwrapCommitted(wrapped,AZ03_CLOCK_CANDIDATE_REQUEST_WRAPPER,payload,error)) return false;
   return AZProvisioningDecodeCandidateRequest(payload,v,error);
}
bool AZProvisioningEncodeCandidateResult(const AZClockCandidateResult &v,uchar &bytes[],AZError &error)
{
   if(!AZProvisioningCandidateResultValid(v,error)) return false;
   AZClockCandidateResult copy=v; CAZBinaryIO io;
   if(!AZProvisioningCodeAZClockCandidateResult(io,copy) || !io.Bytes(bytes)) return AZFail(error,"operating_encode","candidate result encoding failed");
   return true;
}
bool AZProvisioningDecodeCandidateResult(const uchar &bytes[],AZClockCandidateResult &v,AZError &error)
{
   CAZBinaryIO io; io.Decode(bytes); AZClockCandidateResult staged;
   if(!AZProvisioningCodeAZClockCandidateResult(io,staged) || !io.End()) return AZFail(error,"operating_candidate_decode","complete candidate result required");
   if(!AZProvisioningCandidateResultValid(staged,error)) return false;
   v=staged; return true;
}
bool AZProvisioningEncodeCandidateResultFile(const AZClockCandidateResult &v,uchar &wrapped[],AZError &error)
{
   uchar payload[]; if(!AZProvisioningEncodeCandidateResult(v,payload,error)) return false;
   return AZOperatingWrapCommitted(AZ03_CLOCK_CANDIDATE_RESULT_WRAPPER,payload,wrapped,error);
}
bool AZProvisioningDecodeCandidateResultFile(const uchar &wrapped[],AZClockCandidateResult &v,AZError &error)
{
   uchar payload[]; if(!AZOperatingUnwrapCommitted(wrapped,AZ03_CLOCK_CANDIDATE_RESULT_WRAPPER,payload,error)) return false;
   return AZProvisioningDecodeCandidateResult(payload,v,error);
}
bool AZProvisioningEncodePolicyAuthority(const AZClockPolicyAuthority &v,uchar &bytes[],AZError &error)
{
   if(!AZProvisioningPolicyAuthorityValid(v,error)) return false;
   AZClockPolicyAuthority copy=v; CAZBinaryIO io;
   if(!AZProvisioningCodeAZClockPolicyAuthority(io,copy) || !io.Bytes(bytes)) return AZFail(error,"operating_encode","policy authority encoding failed");
   return true;
}
bool AZProvisioningDecodePolicyAuthority(const uchar &bytes[],AZClockPolicyAuthority &v,AZError &error)
{
   CAZBinaryIO io; io.Decode(bytes); AZClockPolicyAuthority staged;
   if(!AZProvisioningCodeAZClockPolicyAuthority(io,staged) || !io.End()) return AZFail(error,"operating_authority_decode","complete policy authority required");
   if(!AZProvisioningPolicyAuthorityValid(staged,error)) return false;
   v=staged; return true;
}
bool AZProvisioningEncodePolicyAuthorityFile(const AZClockPolicyAuthority &v,uchar &wrapped[],AZError &error)
{
   uchar payload[]; if(!AZProvisioningEncodePolicyAuthority(v,payload,error)) return false;
   return AZOperatingWrapCommitted(AZ03_CLOCK_POLICY_AUTHORITY_WRAPPER,payload,wrapped,error);
}
bool AZProvisioningDecodePolicyAuthorityFile(const uchar &wrapped[],AZClockPolicyAuthority &v,AZError &error)
{
   uchar payload[]; if(!AZOperatingUnwrapCommitted(wrapped,AZ03_CLOCK_POLICY_AUTHORITY_WRAPPER,payload,error)) return false;
   return AZProvisioningDecodePolicyAuthority(payload,v,error);
}
bool AZProvisioningEncodeTransitionDescriptor(const AZClockTransitionDescriptor &v,uchar &bytes[],AZError &error)
{
   if(!AZProvisioningTransitionDescriptorValid(v,error)) return false;
   AZClockTransitionDescriptor copy=v; CAZBinaryIO io;
   if(!AZProvisioningCodeAZClockTransitionDescriptor(io,copy) || !io.Bytes(bytes)) return AZFail(error,"operating_encode","transition descriptor encoding failed");
   return true;
}
bool AZProvisioningDecodeTransitionDescriptor(const uchar &bytes[],AZClockTransitionDescriptor &v,AZError &error)
{
   CAZBinaryIO io; io.Decode(bytes); AZClockTransitionDescriptor staged;
   if(!AZProvisioningCodeAZClockTransitionDescriptor(io,staged) || !io.End()) return AZFail(error,"operating_transition_decode","complete transition descriptor required");
   if(!AZProvisioningTransitionDescriptorValid(staged,error)) return false;
   v=staged; return true;
}
bool AZProvisioningTransitionDescriptorDigest(const AZClockTransitionDescriptor &v,string &digest,AZError &error)
{
   uchar bytes[]; if(!AZProvisioningEncodeTransitionDescriptor(v,bytes,error)) return false;
   return AZBinaryDigest(bytes,digest);
}
bool AZProvisioningTransitionLineageId(const AZClockTransitionDescriptor &v,string &lineage,AZError &error)
{
   string digest; if(!AZProvisioningTransitionDescriptorDigest(v,digest,error)) return false;
   lineage="transition-"+digest; return true;
}
// ================= ROUND16 Section C: ceremony (Task 4) =================
// These functions own the candidate/authority FILE behavior that C1b
// deliberately left out. They still grant nothing on their own: a
// published candidate request is evidence only, ValidateClockCandidate
// proves retained evidence but commits nothing, and export/repair
// only re-publish an ALREADY committed journal checkpoint. Only the
// Controller's Confirm (with flat/Observe/resolved guards) commits
// policy, and only Timer adoption grants clock use. No function here
// accepts a caller summary digest as proof: candidate validation
// replays the retained proof stream through the cursor, and authority
// verification re-reads the committed journal tip.
bool AZProvisioningBytesEqual(const uchar &a[],const uchar &b[])
{
   if(ArraySize(a)!=ArraySize(b)) return false;
   for(int i=0;i<ArraySize(a);i++) if(a[i]!=b[i]) return false;
   return true;
}
bool AZPublishRawArtifact(const string path,const uchar &payload[],AZError &error)
{
   string staged=AZPublishStagingPath(path);
   int h=FileOpen(staged,FILE_COMMON|FILE_WRITE|FILE_BIN);
   if(h==INVALID_HANDLE) return AZFail(error,"operating_publish_write","committed publication unavailable");
   ResetLastError(); bool ok=FileWriteArray(h,payload,0,ArraySize(payload))==(uint)ArraySize(payload); FileFlush(h); ok=ok && GetLastError()==0; FileClose(h);
   if(!ok || !FileMove(staged,FILE_COMMON,path,FILE_COMMON|FILE_REWRITE))
      return AZFail(error,"operating_publish_write","committed publication replacement failed");
   // ROUND18 Item 2 (d): canonical read-back, inlined here because
   // AZReadRawFile is defined below this helper. A publication that
   // the store reports as successful but whose final bytes differ
   // (the build-6230 FileMove truncation behaviour on overlimit
   // paths) is a failed publication, never a success: the caller
   // must not use the returned name/digest. The path-capacity
   // preflight lives with the caller, which knows the resolved
   // home; this read-back is the final-bytes check for every raw
   // artifact.
   int rh=FileOpen(path,FILE_COMMON|FILE_BIN|FILE_READ|FILE_SHARE_READ|FILE_SHARE_WRITE);
   if(rh==INVALID_HANDLE) return AZFail(error,"operating_publish_readback","published artifact unavailable for read-back");
   ulong rsize=FileSize(rh); bool rok=rsize==(ulong)ArraySize(payload); uchar readback[];
   if(rok && rsize>0) { ArrayResize(readback,(int)rsize); rok=FileReadArray(rh,readback,0,(int)rsize)==rsize; }
   FileClose(rh);
   if(!rok || !AZProvisioningBytesEqual(payload,readback))
      return AZFail(error,"operating_publish_readback","published artifact bytes differ from the payload");
   return true;
}
bool AZReadRawFile(const string path,uchar &payload[],AZError &error)
{
   int h=FileOpen(path,FILE_COMMON|FILE_BIN|FILE_READ|FILE_SHARE_READ|FILE_SHARE_WRITE);
   if(h==INVALID_HANDLE) return AZFail(error,"local_input_absent","committed local input unavailable");
   ulong size=FileSize(h); bool ok=size>0 && size<=1048576; ArrayResize(payload,0);
   if(ok) { ArrayResize(payload,(int)size); ok=FileReadArray(h,payload,0,(int)size)==size; }
   FileClose(h); if(!ok) return AZFail(error,"local_input_size","local input absent, incomplete or over1MiB");
   return true;
}
// Panel candidate-request publication (Section C task 1, repaired
// ROUND18 Item 2 (d)). Stage alone is in-memory only; this publishes
// the evidence-only request file AND retains the immutable request
// payload at clock-proof/artifacts/<request_digest>. The request
// digest is the SHA256 of the exact request payload; the service
// matches it before either HTTP request and the Confirm re-checks
// it. Boundary order is deliberate and is the P1 store/writer fix
// applied to this route: (1) the resolved-home 258-unit capacity
// preflight runs BEFORE any publication, so an overlimit home
// refuses with nothing written (no request file, no artifact);
// (2) the artifact name is the full 64-hex digest, never
// truncated to fit; (3) the request file is read back and
// byte-compared, and the retained artifact is read back through
// AZReadCandidateRequestFile (wrapped file + artifact identity)
// before success is returned. A failed read-back is a failed
// publication even though files may remain on disk: the caller
// must not use the digest, and the home is torn until repaired.
bool AZPublishCandidateRequest(const string home,const AZClockCandidateRequest &request,string &digest,AZError &error)
{
   uchar payload[]; if(!AZProvisioningEncodeCandidateRequest(request,payload,error)) return false;
   if(!AZBinaryDigest(payload,digest)) return AZFail(error,"operating_encode","candidate request digest failed");
   if(!AZOperatingIsHex64(digest)) return AZFail(error,"operating_encode","candidate request digest must be a full lowercase SHA256");
   if(!AZOperatingProofHomeCapacity(home,error)) return false;
   if(!AZPublishCommittedFile(home+"clock-candidate-request.bin",AZ03_CLOCK_CANDIDATE_REQUEST_WRAPPER,payload,error)) return false;
   uchar request_readback[]; if(!AZReadCommittedBinary(home+"clock-candidate-request.bin",AZ03_CLOCK_CANDIDATE_REQUEST_WRAPPER,request_readback,error)) return false;
   if(!AZProvisioningBytesEqual(payload,request_readback))
      return AZFail(error,"operating_publish_readback","published candidate request bytes differ from the payload");
   FolderCreate(home+"clock-proof",FILE_COMMON); FolderCreate(home+"clock-proof/artifacts",FILE_COMMON);
   if(!AZPublishRawArtifact(home+"clock-proof/artifacts/"+digest,payload,error)) return false;
   AZClockCandidateRequest verify_request; string verify_digest="";
   if(!AZReadCandidateRequestFile(home,verify_request,verify_digest,error)) return false;
   if(verify_digest!=digest)
      return AZFail(error,"operating_publish_readback","published candidate request digest differs on read-back");
   return true;
}
// ROUND18 Item 2 (a): published-candidate gate. The legacy
// Panel-direct Confirm path (no candidate ever published for the
// staged action) is handled by the Controller, not here: this helper
// covers ONLY the production candidate route, where the Panel has
// already published a request for the staged action. On that route
// an absent request file is a hard refusal
// (operating_candidate_absent): a request deleted after publish
// must never silently fall back to the legacy path, and a request
// file whose digest differs from the published digest is a
// substituted file (operating_candidate_digest). The caller still
// runs its full candidate validation after this gate; this gate
// only proves the file on disk is the file that was published.
bool AZVerifyPublishedCandidateRequest(const string home,const string published_digest,AZClockCandidateRequest &request,string &digest,AZError &error)
{
   if(!AZOperatingIsHex64(published_digest))
      return AZFail(error,"operating_candidate_digest","published candidate digest must be a full lowercase SHA256");
   if(!FileIsExist(home+"clock-candidate-request.bin",FILE_COMMON))
      return AZFail(error,"operating_candidate_absent","published candidate request is absent; deleted-after-publish must not fall back to the legacy path");
   if(!AZReadCandidateRequestFile(home,request,digest,error)) return false;
   if(digest!=published_digest)
      return AZFail(error,"operating_candidate_digest","candidate request on disk is not the published request");
   return true;
}
bool AZReadCandidateRequestFile(const string home,AZClockCandidateRequest &request,string &digest,AZError &error)
{
   uchar payload[]; if(!AZReadCommittedBinary(home+"clock-candidate-request.bin",AZ03_CLOCK_CANDIDATE_REQUEST_WRAPPER,payload,error)) return false;
   if(!AZProvisioningDecodeCandidateRequest(payload,request,error)) return false;
   if(!AZBinaryDigest(payload,digest)) return AZFail(error,"operating_encode","candidate request digest failed");
   // The retained artifact must be byte-identical to the request
   // payload: a torn or substituted artifact refuses, even when the
   // wrapped request file itself decodes.
   uchar artifact[]; if(!AZReadRawFile(home+"clock-proof/artifacts/"+digest,artifact,error)) return AZFail(error,"operating_candidate_artifact","retained candidate artifact unavailable");
   if(!AZProvisioningBytesEqual(payload,artifact)) return AZFail(error,"operating_candidate_artifact","retained candidate artifact mismatch");
   return true;
}
bool AZReadCandidateResultFile(const string home,AZClockCandidateResult &result,AZError &error)
{
   uchar payload[]; if(!AZReadCommittedBinary(home+"clock-candidate-result.bin",AZ03_CLOCK_CANDIDATE_RESULT_WRAPPER,payload,error)) return false;
   return AZProvisioningDecodeCandidateResult(payload,result,error);
}
// Native candidate validation (Section C tasks 1-2). Uses the REAL
// producer stream (via the store + replay cursor), the REAL runtime
// challenge/freshness (via ValidateCandidate, which mutates nothing)
// and the REAL retained request artifact — never hand-built dicts
// and never caller summary digests. Order: shape, request/result
// linkage, expiry, frame freshness, candidate lineage presence,
// cursor replay to READY, verified-head equality, replayed
// candidate-segment coverage equality with the frame coverage
// (ROUND18 Item 3 (a)). Any failure
// refuses before any commit; this function itself commits nothing.
// Candidate-lineage naming note: the plan's candidate-<request_digest>
// lineage id requires a producer candidate mode that does not exist
// yet (service-side OPEN). Validation therefore binds records to the
// lineage id of the UNCONFIRMED staged policy
// (lineage-<generation>-<policy_digest>), which no confirmed active
// policy can alias (confirmed bytes digest differently). A candidate
// result whose records replay under any other lineage refuses.
bool AZValidateClockCandidate(const string home,IAZClockProofStore &store,CAZClockReplayCursor &cursor,const AZClockLineage &lineages[],const AZClockProcessMarker &marker,CAZClockRuntime &runtime,const AZQuote &quote,const AZClockCandidateRequest &request,const AZClockCandidateResult &result,long &utc_msc,AZError &error)
{
   utc_msc=0;
   if(!AZProvisioningCandidateRequestValid(request,error)) return false;
   if(!AZProvisioningCandidateResultValid(result,error)) return false;
   if(!AZBindingSame(request.binding,result.binding) || !AZBindingSame(request.binding,result.frame.binding))
      return AZFail(error,"operating_candidate_binding","candidate request, result and frame must share one binding");
   if(result.request_id!=request.request_id) return AZFail(error,"operating_candidate_request","candidate result must name its request");
   string digest; if(!AZProvisioningCandidateRequestDigest(request,digest,error)) return false;
   if(digest!=result.request_digest) return AZFail(error,"operating_candidate_digest","candidate result must name the exact request digest");
   string map_digest; if(!AZClockMapDigest(request.historical,map_digest,error) || map_digest!=request.policy.historical_digest)
      return AZFail(error,"operating_candidate_history","candidate policy must bind the exact historical map bytes");
   if(!AZClockMapDigest(result.frame.clock,map_digest,error) || map_digest!=request.policy.historical_digest)
      return AZFail(error,"operating_candidate_history","candidate frame map must bind the staged policy history");
   // Expiry is checked BEFORE frame freshness so a stale candidate
   // reports its expiry even when its frame is also stale.
   if(runtime.CurrentUptime()>request.expires_uptime_msc)
      return AZFail(error,"operating_candidate_stale","candidate request expired before Confirm");
   if(!runtime.ValidateCandidate(result.frame,marker,quote,utc_msc,error)) return false;
   string lineage_id; if(!AZClockLineageId(request.policy,lineage_id,error)) return false;
   bool lineage_found=false; string cand_historical=""; long cand_generation=0;
   for(int i=0;i<ArraySize(lineages);i++)
   {
      if(lineages[i].id!=lineage_id) continue;
      string policy_digest; if(!AZOperatingPolicyDigest(lineages[i].policy,policy_digest,error)) return false;
      string staged_digest; if(!AZOperatingPolicyDigest(request.policy,staged_digest,error)) return false;
      if(policy_digest!=staged_digest) return AZFail(error,"operating_candidate_lineage","candidate lineage must carry the exact staged policy");
      cand_historical=lineages[i].historical_digest; cand_generation=lineages[i].policy.generation;
      lineage_found=true;
   }
   if(!lineage_found) return AZFail(error,"operating_candidate_lineage","candidate lineage descriptor required for proof replay");
   // Confirm-time replay: slices to completion in this one Confirm
   // call (once per ceremony, not per Timer). The bounded Timer path
   // is unchanged; this loop never installs capability — READY only
   // proves the retained stream, and the caller still needs the full
   // Confirm guards before any commit.
   int status=cursor.Advance(result.frame.proof_head,store,lineages,error);
   int guard=0;
   while(status==AZ_CLOCK_REPLAY_PENDING && guard++<1000000)
      status=cursor.Advance(result.frame.proof_head,store,lineages,error);
   if(status!=AZ_CLOCK_REPLAY_READY)
      return AZFail(error,StringLen(error.code)>0 ? error.code : "operating_replay_error","candidate proof replay did not reach READY");
   AZClockProofHead verified_head; if(!cursor.VerifiedHead(verified_head)) return AZFail(error,"operating_candidate_proof_head","candidate replay produced no verified head");
   if(verified_head.last_digest!=result.frame.proof_head.last_digest || verified_head.last_sequence!=result.frame.proof_head.last_sequence)
      return AZFail(error,"operating_candidate_proof_head","candidate frame head must equal the replay-verified head");
   AZClockCoverage verified_coverage; if(!cursor.VerifiedCoverage(verified_coverage,error)) return false;
   // ROUND18 Item 3 (a) — Section C M1, closed: the replayed
   // coverage is no longer discarded. An empty replayed coverage
   // carrying proof references refuses unconditionally, and the
   // replayed coverage created under the CANDIDATE lineage must
   // equal the frame's claimed coverage exactly (digest, sequence,
   // rows, proof references and chain digests, via
   // AZClockCoverageEqual). A stepped stream under the candidate
   // lineage therefore refuses even though the frame claims empty
   // coverage: it proves MORE evidence than claimed, and minting
   // authority on a coverage gap is never permitted. The
   // comparison is deliberately candidate-segment, not
   // whole-stream: a recovery candidate's retained stream
   // legitimately still holds frozen operating rows from before
   // the transition, and whole-stream equality would falsely
   // refuse it. Steps or coalesces under the candidate lineage
   // itself are still caught, because they land in the segment.
   if(ArraySize(verified_coverage.rows)==0 && (ArraySize(verified_coverage.row_proof_records)>0 || ArraySize(verified_coverage.proof_chain_digests)>0))
      return AZFail(error,"operating_candidate_coverage","empty replayed coverage must not carry proof references");
   AZClockCoverage segment_coverage; if(!cursor.VerifiedCoverageForLineage(lineage_id,cand_historical,cand_generation,segment_coverage,error)) return false;
   if(!AZClockCoverageEqual(segment_coverage,result.frame.coverage))
      return AZFail(error,"operating_candidate_coverage","replayed candidate-segment coverage must equal the claimed frame coverage");
   return true;
}
// Pure descriptor verification (no journal): the authority must name
// the exact policy bytes, binding, configuration and history. A
// confirmed=true policy file alone never passes: without a matching
// descriptor this refuses.
bool AZVerifyPolicyAuthorityDescriptor(const AZClockLeasePolicy &policy,const AZClockPolicyAuthority &authority,const AZBinding &binding,const string config_id,const string config_version,const string map_digest,AZError &error)
{
   if(!AZBindingSame(authority.binding,binding) || !AZBindingSame(policy.binding,binding))
      return AZFail(error,"operating_policy_foreign","policy authority binding mismatch");
   if(!policy.confirmed) return AZFail(error,"operating_policy_unconfirmed","clock policy must be confirmed by the operator");
   // Configuration is checked only when the caller supplies a loaded
   // configuration identity (empty means "not loaded yet", mirroring
   // the Loop's existing loaded-only config check); the journal-tip
   // byte-equality check always binds config via the checkpoint.
   if(StringLen(config_id)>0 && (policy.config_id!=config_id || policy.config_version!=config_version))
      return AZFail(error,"operating_policy_foreign","policy authority configuration mismatch");
   if(StringLen(map_digest)>0 && policy.historical_digest!=map_digest)
      return AZFail(error,"operating_policy_foreign","policy authority history mismatch");
   // Owner generation is a journal property, not a policy property:
   // it is NOT checked here. The journal-tip check in
   // AZVerifyCommittedPolicyAuthority owns it, so a descriptor alone
   // can never claim a generation.
   string digest; if(!AZOperatingPolicyDigest(policy,digest,error)) return false;
   if(digest!=authority.policy_digest) return AZFail(error,"operating_policy_torn","policy authority digest mismatch");
   if(authority.authorization_sequence<=0 || !AZOperatingIsHex64(authority.authorization_record_digest))
      return AZFail(error,"operating_policy_torn","policy authority sequence and record digest required");
   return true;
}
// Read-only committed-journal reader: streams journal.bin record by
// record (tag/sequence/generation/length/digest/payload/COMMITTED
// marker), verifies the whole chain, and returns the LATEST record's
// trailer checkpoint with its sequence, generation and payload
// digest. It takes no ownership, writes nothing, and never searches
// backward for an older authority: only the tip authorizes.
bool AZReadCommittedOperatingCheckpoint(const string home,AZOperatingClockCheckpoint &checkpoint,long &sequence,long &generation,string &digest,AZError &error)
{
   string path=home+"journal.bin";
   int h=FileOpen(path,FILE_COMMON|FILE_BIN|FILE_READ|FILE_SHARE_READ|FILE_SHARE_WRITE);
   if(h==INVALID_HANDLE) return AZFail(error,"operating_policy_authority_absent","no committed journal; no policy authority exists");
   long seq=0,prior_gen=0,last_seq=0,last_gen=0; string last_digest=""; uchar last_payload[];
   bool ok=true;
   while(FileTell(h)<FileSize(h) && ok)
   {
      long tag=FileReadLong(h),next=FileReadLong(h),gen=FileReadLong(h);
      int n=FileReadInteger(h,INT_VALUE); uchar digestbytes[]; ArrayResize(digestbytes,64);
      if(FileReadArray(h,digestbytes,0,64)!=64 || tag!=0x415A30334A4E4C31 || next!=seq+1 || gen<=0 || gen<prior_gen || n<=0 || n>67108864 ||
         FileSize(h)-FileTell(h)<(ulong)n+16) { ok=false; break; }
      string actual_digest=CharArrayToString(digestbytes,0,64,CP_UTF8); uchar payload[]; ArrayResize(payload,n);
      if(FileReadArray(h,payload,0,n)!=(uint)n) { ok=false; break; }
      long marker=FileReadLong(h),committed=FileReadLong(h); string actual;
      if(marker!=0x415A3033434F4D31 || committed!=next || !AZBinaryDigest(payload,actual) || actual!=actual_digest) { ok=false; break; }
      ArrayResize(last_payload,ArraySize(payload)); ArrayCopy(last_payload,payload,0,0,ArraySize(payload));
      last_seq=next; last_gen=gen; last_digest=actual_digest; seq=next; prior_gen=gen;
   }
   FileClose(h);
   if(!ok || seq==0) return AZFail(error,"operating_journal_corrupt","incomplete/corrupt/foreign journal; preserved state requires reconciliation");
   bool present=false; AZOperatingClockCheckpoint staged;
   if(!AZOperatingTrailerDecode(last_payload,staged,present,error)) return false;
   if(!present) return AZFail(error,"operating_policy_authority_absent","latest committed journal carries no operating trailer");
   checkpoint=staged; sequence=last_seq; generation=last_gen; digest=last_digest; return true;
}
// Authorized export (Section C task 3). Controller order: fresh
// candidate Confirm validation; single state+trailer commit; atomic
// clock-policy.bin; atomic authority descriptor LAST. The descriptor
// is published last so a crash mid-export leaves either no new
// descriptor (old descriptor still names the old tip and refuses as
// stale) or the complete new pair — never a new policy file with an
// old descriptor presented as current.
bool AZPublishAuthorizedPolicy(const string home,const AZOperatingClockCheckpoint &checkpoint,const long sequence,const long generation,const string record_digest,AZError &error)
{
   if(!checkpoint.policy.confirmed) return AZFail(error,"operating_policy_unconfirmed","export requires a confirmed committed policy");
   uchar policy_bytes[]; string policy_digest;
   if(!AZOperatingEncodePolicy(checkpoint.policy,policy_bytes,error) || !AZOperatingPolicyDigest(checkpoint.policy,policy_digest,error)) return false;
   if(!AZPublishCommittedFile(home+"clock-policy.bin","az03-clock-policy-v1",policy_bytes,error)) return false;
   AZClockPolicyAuthority authority; authority.binding=checkpoint.policy.binding;
   authority.authorization_sequence=sequence; authority.authorization_owner_generation=generation;
   authority.authorization_record_digest=record_digest; authority.policy_digest=policy_digest;
   uchar authority_bytes[]; if(!AZProvisioningEncodePolicyAuthority(authority,authority_bytes,error)) return false;
   return AZPublishCommittedFile(home+"clock-policy-authority.bin",AZ03_CLOCK_POLICY_AUTHORITY_WRAPPER,authority_bytes,error);
}
// Crash repair (Section C task 3): re-export from the ALREADY
// committed journal tip. This is NOT another Confirm and fabricates
// no record: if the journal tip carries no trailer, or the export
// files cannot be published, it refuses and the service stays
// without current authority.
bool AZRepairPolicyExportFromJournal(const string home,AZError &error)
{
   AZOperatingClockCheckpoint checkpoint; long sequence=0,generation=0; string digest="";
   if(!AZReadCommittedOperatingCheckpoint(home,checkpoint,sequence,generation,digest,error)) return false;
   return AZPublishAuthorizedPolicy(home,checkpoint,sequence,generation,digest,error);
}
// ROUND18 Item 2 (c): the production startup/restart authority
// sequence. Verify the export against the CURRENT journal tip; if
// (and only if) that verification fails, repair the export from the
// journal tip and verify again, exactly once. This is what makes
// an ordinary later commit survivable: the commit preserves the
// committed trailer but advances the journal sequence and record
// digest, so the old descriptor becomes stale (not revoked, not
// foreign) and acquisition would otherwise stay blocked until an
// operator happened to re-run a Confirm. Repair is NOT a Confirm
// and fabricates nothing: its only source is the journal tip, so
// a torn, stale, foreign or revoked export is replaced by the
// tip-authorized export, never by caller bytes. A config-change-
// after-commit still refuses on re-verification (repair publishes
// the same policy, so the config link still fails), a corrupt
// journal still refuses (repair itself fails), and a revoked
// export is repaired to the CURRENT policy, never restored to the
// superseded one. repaired is true only when the repair path
// produced the passing verification; it is false on a first-try
// pass and on every refusal. Committed authority is never
// relaxed: the function returns true only after a full
// AZVerifyCommittedPolicyAuthority pass against the tip.
bool AZVerifyOrRepairCommittedPolicyAuthority(const string home,const AZBinding &binding,const string config_id,const string config_version,const string map_digest,bool &repaired,AZError &error)
{
   repaired=false;
   if(AZVerifyCommittedPolicyAuthority(home,binding,config_id,config_version,map_digest,error)) return true;
   if(!AZRepairPolicyExportFromJournal(home,error)) return false;
   if(!AZVerifyCommittedPolicyAuthority(home,binding,config_id,config_version,map_digest,error)) return false;
   repaired=true; return true;
}
// Service policy loading verification (Section C task 4). Verifies
// the committed authority AND the exact descriptor/journal/binding/
// generation/policy/config/history links, in the same order as the
// Python mirror: absent, torn, foreign, stale, revoked. An operator
// file with confirmed=true alone is INSUFFICIENT: without a matching
// descriptor AND a journal tip naming the same policy, this refuses
// BEFORE any acquisition. Revoked means the descriptor is
// self-consistent with the file policy but the journal tip
// authorizes a different policy (a superseded export).
bool AZVerifyCommittedPolicyAuthority(const string home,const AZBinding &binding,const string config_id,const string config_version,const string map_digest,AZError &error)
{
   uchar policy_payload[]; AZError read_error;
   if(!AZReadCommittedBinary(home+"clock-policy.bin","az03-clock-policy-v1",policy_payload,read_error))
      return AZFail(error,read_error.code=="local_input_absent" ? "operating_policy_authority_absent" : "operating_policy_torn","committed clock policy unavailable");
   CAZBinaryIO pio; pio.Decode(policy_payload); AZClockLeasePolicy policy;
   if(!AZOperatingCodeAZClockLeasePolicy(pio,policy) || !pio.End())
      return AZFail(error,"operating_policy_torn","complete bound clock policy required");
   if(!AZClockLeasePolicyValid(policy,error)) return false;
   if(!policy.confirmed) return AZFail(error,"operating_policy_unconfirmed","clock policy must be confirmed by the operator");
   uchar authority_payload[];
   if(!AZReadCommittedBinary(home+"clock-policy-authority.bin",AZ03_CLOCK_POLICY_AUTHORITY_WRAPPER,authority_payload,read_error))
      return AZFail(error,read_error.code=="local_input_absent" ? "operating_policy_authority_absent" : "operating_policy_torn","committed policy authority descriptor unavailable");
   CAZBinaryIO aio; aio.Decode(authority_payload); AZClockPolicyAuthority authority;
   if(!AZProvisioningCodeAZClockPolicyAuthority(aio,authority) || !aio.End())
      return AZFail(error,"operating_policy_torn","complete policy authority descriptor required");
   if(!AZVerifyPolicyAuthorityDescriptor(policy,authority,binding,config_id,config_version,map_digest,error)) return false;
   AZOperatingClockCheckpoint checkpoint; long sequence=0,generation=0; string record_digest="";
   if(!AZReadCommittedOperatingCheckpoint(home,checkpoint,sequence,generation,record_digest,error)) return false;
   string checkpoint_digest; if(!AZOperatingPolicyDigest(checkpoint.policy,checkpoint_digest,error)) return false;
   if(checkpoint_digest!=authority.policy_digest)
      return AZFail(error,"operating_policy_revoked","journal tip authorizes a different policy than this export");
   if(authority.authorization_sequence!=sequence || authority.authorization_owner_generation!=generation || authority.authorization_record_digest!=record_digest)
      return AZFail(error,"operating_policy_stale","policy authority does not name the current committed journal tip");
   uchar checkpoint_bytes[]; if(!AZOperatingEncodePolicy(checkpoint.policy,checkpoint_bytes,error)) return false;
   if(!AZProvisioningBytesEqual(policy_payload,checkpoint_bytes))
      return AZFail(error,"operating_policy_torn","committed policy bytes differ from the journal checkpoint policy");
   if(!checkpoint.policy.confirmed) return AZFail(error,"operating_policy_unconfirmed","journal checkpoint policy must be confirmed");
   return true;
}
#endif
