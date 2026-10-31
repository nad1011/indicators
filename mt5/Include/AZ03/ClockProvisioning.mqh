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
#endif
