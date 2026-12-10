#ifndef AZ03_CLOCK_PROVISIONING_CASES_MQH
#define AZ03_CLOCK_PROVISIONING_CASES_MQH
#include "ClockProvisioning.mqh"
// ROUND14 Task A / C1b native cases. NOT RUN on Linux: this machine has
// no MT5/MetaEditor, so every assertion below is WINDOWS-PENDING.
// Positive cross-language vectors (request/result/authority/descriptor
// payload hex) were produced by the Python mirror in
// src/az03_native/service_contracts.py from the same fixture values
// built natively below; they are independent bytes, not re-encodings
// by the header under test. Negative cases mutate native encodings.
// Nothing here stages, confirms, or grants readiness: ceremony
// behavior (fresh candidate, stale confirm, pending order, committed
// journal export, crash repair) is Task 4 and is explicitly pending.
string AZProvRepeat(const int count,const int code)
{
   string s; StringInit(s,count,(ushort)code); return s;
}
void AZProvBinding(AZBinding &b)
{
   b.server="fixture"; b.login="1"; b.symbol="NAS100"; b.magic="9713";
}
void AZProvMap(AZClockMap &map)
{
   AZBinding b; AZProvBinding(b);
   map.envelope.version="az03-native-v1"; map.envelope.kind="clock_map";
   map.envelope.time_basis="broker"; map.envelope.binding=b;
   map.envelope.utc.present=true; map.envelope.utc.value="2026-01-01T00:00:00+00:00";
   map.id="clock-1"; map.server_from=1699996400; map.server_until=1700003600;
   map.offset_seconds=10800; map.verified=true;
   map.evidence_id.present=true; map.evidence_id.value="ev-1"; map.map_version="1";
   ArrayResize(map.rows,2);
   map.rows[0].server_from=1699996400; map.rows[0].server_until=1700000000;
   map.rows[0].utc_from=1699985600; map.rows[0].utc_until=1699989200;
   map.rows[0].offset_seconds=10800; map.rows[0].provenance="broker"; map.rows[0].version="v1";
   map.rows[1].server_from=1700000000; map.rows[1].server_until=1700003600;
   map.rows[1].utc_from=1699989200; map.rows[1].utc_until=1699992800;
   map.rows[1].offset_seconds=10800; map.rows[1].provenance="broker"; map.rows[1].version="v1";
   ArrayResize(map.ny_rows,0);
}
void AZProvPolicy(AZClockLeasePolicy &policy,const bool confirmed)
{
   AZBinding b; AZProvBinding(b); AZClockMap map; AZProvMap(map); AZError error; string digest;
   AZClockMapDigest(map,digest,error);
   policy.binding=b; policy.id="pol-1"; policy.config_id="cfg-1"; policy.config_version="1";
   policy.build_hash=AZProvRepeat(64,97); policy.reference_hash=AZProvRepeat(64,98);
   policy.historical_digest=digest; policy.generation=1; policy.offset_seconds=10800;
   policy.max_lease_seconds=600; policy.renew_seconds=300; policy.max_observation_gap_msc=3000;
   policy.confirmed=confirmed;
}
void AZProvChallenge(AZClockChallenge &challenge)
{
   AZBinding b; AZProvBinding(b);
   challenge.binding=b; challenge.owner_generation=7;
   challenge.consumer_instance="ea-1"; challenge.nonce="nonce-1"; challenge.issued_uptime_msc=500000;
}
void AZProvRequest(AZClockCandidateRequest &request)
{
   AZBinding b; AZProvBinding(b); AZProvChallenge(request.challenge); AZProvMap(request.historical);
   AZProvPolicy(request.policy,false);
   request.binding=b; request.request_id="req-1"; request.action="clock_lease_policy";
   request.staged_journal_sequence=42; request.staged_owner_generation=7;
   request.expires_uptime_msc=560000; request.staged_state_digest=AZProvRepeat(64,99);
}
void AZProvLease(AZClockLease &lease)
{
   AZBinding b; AZProvBinding(b); AZClockMap map; AZProvMap(map); AZError error; string digest;
   AZClockMapDigest(map,digest,error);
   lease.binding=b; lease.id="az03-clock-lease-1699989200-pol-1"; lease.policy_id="pol-1";
   lease.historical_digest=digest; lease.source_id="cloudflare_trace+google_generate_204";
   lease.source_version="az03-clock-lease-v1"; lease.previous_digest="";
   lease.service_instance="svc-1"; lease.consumer_instance="ea-1"; lease.challenge_nonce="nonce-1";
   lease.policy_generation=1; lease.sequence=1; lease.observed_server=1700000001;
   lease.observed_utc=1699989200; lease.expires_server=1700000601; lease.expires_utc=1699989800;
   lease.pair_uptime_msc=500000; lease.offset_seconds=10800;
   lease.cloudflare_sample_digest="56afe4f7897633ab4b5e57cc74252aa1b77d5b841eb500af637d43af5cd9de27";
   lease.google_sample_digest="559fb4057b33985a2f7bc861742d1185b47081b0a826e4e5cbe5a4c575d46477";
   lease.quote_sample_digest="b1c65730c46418a09b173669e5a3c06abda94968a8417757a90822d0d5113c30";
}
void AZProvFrame(AZServiceSnapshot &frame)
{
   AZBinding b; AZProvBinding(b); AZProvMap(frame.clock); AZProvLease(frame.lease);
   frame.binding=b; frame.id="svc-snap-1"; frame.sequence=1;
   frame.produced_server=1700000000; frame.expires_server=1700043200;
   frame.clock_status="candidate"; frame.calendar_status="ready";
   frame.calendar.binding=b; frame.calendar.id="cal-1"; frame.calendar.source_id="ff";
   frame.calendar.from_utc=1699989200; frame.calendar.until_utc=1700594000;
   ArrayResize(frame.calendar.events,0);
   frame.clock_proof_id="proof-1"; frame.clock_source_id="cloudflare_trace+google_generate_204";
   frame.clock_source_version="az03-clock-lease-v1"; frame.config_id="cfg-1"; frame.config_version="1";
   frame.clock_observed_server=1700000000; frame.clock_expires_server=1700000600;
   frame.service_instance="svc-1"; frame.consumer_instance="ea-1"; frame.challenge_nonce="nonce-1";
   frame.produced_uptime_msc=500100; frame.pair_uptime_msc=500000;
   frame.coverage.binding.server=""; frame.coverage.binding.login="";
   frame.coverage.binding.symbol=""; frame.coverage.binding.magic="";
   frame.coverage.historical_digest=""; frame.coverage.previous_digest=""; frame.coverage.digest="";
   frame.coverage.policy_generation=0; frame.coverage.sequence=0;
   ArrayResize(frame.coverage.rows,0); ArrayResize(frame.coverage.row_proof_records,0);
   ArrayResize(frame.coverage.proof_chain_digests,0);
   frame.proof_head.binding.server=""; frame.proof_head.binding.login="";
   frame.proof_head.binding.symbol=""; frame.proof_head.binding.magic="";
   frame.proof_head.first_sequence=0; frame.proof_head.last_sequence=0;
   frame.proof_head.last_digest=""; frame.proof_head.last_batch_name="";
   frame.proof_head.last_batch_sha256=""; frame.proof_head.retained_record_count=0;
   frame.proof_head.retained_byte_count=0; frame.proof_head.manifest_digest="";
}
void AZProvResult(AZClockCandidateResult &result)
{
   AZBinding b; AZProvBinding(b); AZProvFrame(result.frame);
   result.binding=b; result.request_id="req-1";
   result.request_digest="fbd67e738aa81da9674c08e3d891b609e2402e3493a100a5532dfa8087c5ff93";
}
void AZProvAuthority(AZClockPolicyAuthority &authority)
{
   AZBinding b; AZProvBinding(b);
   authority.binding=b; authority.authorization_sequence=42; authority.authorization_owner_generation=7;
   authority.authorization_record_digest=AZProvRepeat(64,101);
   authority.policy_digest="7c899ffe0f208a30bbd3e4de92e56796b640258a1c2d8c8885a1cb5b2c03a323";
}
void AZProvDescriptor(AZClockTransitionDescriptor &descriptor)
{
   AZBinding b; AZProvBinding(b); AZProvMap(descriptor.proposal.historical);
   AZProvPolicy(descriptor.proposal.policy,false); AZProvLease(descriptor.proposal.candidate_lease);
   descriptor.binding=b; descriptor.request_digest=AZProvRepeat(64,98);
   descriptor.old_authorization_sequence=41;
   descriptor.old_authorization_record_digest=AZProvRepeat(64,101);
   descriptor.proposal.proof_head.binding=b; descriptor.proposal.proof_head.first_sequence=1;
   descriptor.proposal.proof_head.last_sequence=1;
   descriptor.proposal.proof_head.last_digest=AZProvRepeat(64,102);
   descriptor.proposal.proof_head.last_batch_name="v2-"+AZProvRepeat(64,102)+".bin";
   descriptor.proposal.proof_head.last_batch_sha256=AZProvRepeat(64,102);
   descriptor.proposal.proof_head.retained_record_count=1;
   descriptor.proposal.proof_head.retained_byte_count=100;
   descriptor.proposal.proof_head.manifest_digest=AZProvRepeat(64,48);
   descriptor.transition.binding=b; descriptor.transition.old_lineage_root="lineage-0";
   descriptor.transition.new_lineage_root="lineage-1-075d2d7aedaa46a577a892355a3a0f345a26517f3607acbf71a15e29044c993f";
   descriptor.transition.old_historical_digest=AZProvRepeat(64,97);
   descriptor.transition.new_historical_digest="effc5d99678fe7f086593cb1324a3b9c2bc7b0849c8622390d0c62fd9c29a07c";
   descriptor.transition.old_policy_generation=0; descriptor.transition.new_policy_generation=1;
   descriptor.transition.old_proof_sequence=1;
   descriptor.transition.old_proof_digest=AZProvRepeat(64,102);
   descriptor.transition.new_policy_digest="075d2d7aedaa46a577a892355a3a0f345a26517f3607acbf71a15e29044c993f";
   descriptor.transition.candidate_lease_digest="214b17ed4448f29c728a4bc124a2b87082a5f6801c8b4fd517612e335060d7c0";
   descriptor.transition.preserved_state_digest=AZProvRepeat(64,99);
   descriptor.transition.consumed_mapping_digest=AZProvRepeat(64,100);
}
// ROUND18 Item 2 (d) helper (no asserts inside): grow a pad segment
// under a tester root until the RESOLVED home is exactly `target`
// UTF16 units, mirroring AZPathPadRelative in ClockProducerCases.
string AZProvPadRelative(const string root,const int target,string &resolved)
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
string AZClockProvisioningCases()
{
   int before=az_failures; AZError error;
   AZAssert(AZ03_CLOCK_CANDIDATE_REQUEST_WRAPPER=="az03-clock-candidate-request-v1" &&
            AZ03_CLOCK_CANDIDATE_RESULT_WRAPPER=="az03-clock-candidate-result-v1" &&
            AZ03_CLOCK_POLICY_AUTHORITY_WRAPPER=="az03-clock-policy-authority-v1","c1b_sidecar_wrapper_names");
   AZClockCandidateRequest request; AZProvRequest(request);
   uchar request_bytes[],request_wrapped[],python_request[];
   string request_digest="";
   AZAssert(AZProvisioningEncodeCandidateRequest(request,request_bytes,error) &&
            ArraySize(request_bytes)==787,"c1b_candidate_request_native_length");
   AZAssert(AZProvisioningCandidateRequestDigest(request,request_digest,error) &&
            request_digest=="fbd67e738aa81da9674c08e3d891b609e2402e3493a100a5532dfa8087c5ff93","c1b_candidate_request_python_digest");
   AZAssert(AZOperatingHexToBytes(("07000000666978747572650100000031060000004e41533130300400000039373133050000007265712d3112000000636c6f636b5f6c656173655f706f6c696379070000006669787475726501000000"
             "31060000004e4153313030040000003937313307000000000000000400000065612d31070000006e6f6e63652d3120a10700000000002a000000000000000700000000000000808b0800000000004000"
             "0000636363636363636363636363636363636363636363636363636363636363636363636363636363636363636363636363636363636363636363636363636363630e000000617a30332d6e61746976"
             "652d763109000000636c6f636b5f6d61700600000062726f6b657207000000666978747572650100000031060000004e415331303004000000393731330100000019000000323032362d30312d303154"
             "30303a30303a30302b30303a303007000000636c6f636b2d31f0e253650000000010ff536500000000302a000001000000010000000400000065762d31010000003102000000f0e253650000000000f1"
             "536500000000c0b8536500000000d0c6536500000000302a00000600000062726f6b657202000000763100f153650000000010ff536500000000d0c6536500000000e0d4536500000000302a00000600"
             "000062726f6b65720200000076310000000007000000666978747572650100000031060000004e4153313030040000003937313305000000706f6c2d31050000006366672d3101000000314000000061"
             "6161616161616161616161616161616161616161616161616161616161616161616161616161616161616161616161616161616161616161616161616161614000000062626262626262626262626262"
             "6262626262626262626262626262626262626262626262626262626262626262626262626262626262626262626262626262624000000065666663356439393637386665376630383635393363623133"
             "3234613362396332626337623038343963383632323339306430633632666439633239613037630100000000000000302a0000580200002c010000b80b000000000000"),python_request,error) &&
            AZProvisioningDecodeCandidateRequest(python_request,request,error) &&
            request.request_id=="req-1" && request.action=="clock_lease_policy" &&
            request.staged_journal_sequence==42 && request.expires_uptime_msc==560000 &&
            request.policy.confirmed==false,"c1b_candidate_request_python_bytes_decode");
   uchar request_reencoded[];
   AZAssert(AZProvisioningEncodeCandidateRequest(request,request_reencoded,error) &&
            ArraySize(request_reencoded)==ArraySize(python_request),"c1b_candidate_request_python_bytes_exact");
   AZClockCandidateRequest decoded_request;
   AZAssert(AZProvisioningEncodeCandidateRequestFile(request,request_wrapped,error) &&
            AZProvisioningDecodeCandidateRequestFile(request_wrapped,decoded_request,error) &&
            decoded_request.request_id=="req-1" &&
            decoded_request.staged_owner_generation==7,"c1b_candidate_request_wrapped_roundtrip");
   AZClockCandidateRequest bad=request; bad.action="clock_live";
   AZAssert(!AZProvisioningEncodeCandidateRequest(bad,request_bytes,error),"c1b_candidate_request_unknown_action_refused");
   bad=request; bad.policy.confirmed=true;
   AZAssert(!AZProvisioningEncodeCandidateRequest(bad,request_bytes,error),"c1b_candidate_request_confirmed_policy_refused");
   bad=request; bad.staged_owner_generation=8;
   AZAssert(!AZProvisioningEncodeCandidateRequest(bad,request_bytes,error),"c1b_candidate_request_staged_owner_mismatch_refused");
   bad=request; bad.policy.historical_digest=AZProvRepeat(64,48);
   AZAssert(!AZProvisioningEncodeCandidateRequest(bad,request_bytes,error),"c1b_candidate_request_wrong_history_digest_refused");
   bad=request; bad.challenge.binding.server="other";
   AZAssert(!AZProvisioningEncodeCandidateRequest(bad,request_bytes,error),"c1b_candidate_request_wrong_nested_binding_refused");
   bad=request; bad.request_id="";
   AZAssert(!AZProvisioningEncodeCandidateRequest(bad,request_bytes,error),"c1b_candidate_request_empty_id_refused");
   bad=request; bad.expires_uptime_msc=0;
   AZAssert(!AZProvisioningEncodeCandidateRequest(bad,request_bytes,error),"c1b_candidate_request_zero_expiry_refused");
   AZClockCandidateRequest good_request; AZProvRequest(good_request);
   uchar good_request_bytes[]; AZProvisioningEncodeCandidateRequest(good_request,good_request_bytes,error);
   uchar cut[]; ArrayCopy(cut,good_request_bytes); ArrayResize(cut,ArraySize(cut)-1);
   AZAssert(!AZProvisioningDecodeCandidateRequest(cut,decoded_request,error),"c1b_candidate_request_partial_refused");
   ArrayCopy(cut,good_request_bytes); ArrayResize(cut,ArraySize(good_request_bytes)+1); cut[ArraySize(good_request_bytes)]=0;
   AZAssert(!AZProvisioningDecodeCandidateRequest(cut,decoded_request,error),"c1b_candidate_request_trailing_refused");
   uchar good_request_wrapped[]; AZProvisioningEncodeCandidateRequestFile(good_request,good_request_wrapped,error);
   ArrayCopy(cut,good_request_wrapped); ArrayResize(cut,ArraySize(cut)-1);
   AZAssert(!AZProvisioningDecodeCandidateRequestFile(cut,decoded_request,error),"c1b_candidate_request_partial_wrapper_refused");
   ArrayCopy(cut,good_request_wrapped); ArrayResize(cut,ArraySize(good_request_wrapped)+1); cut[ArraySize(good_request_wrapped)]=0;
   AZAssert(!AZProvisioningDecodeCandidateRequestFile(cut,decoded_request,error),"c1b_candidate_request_trailing_wrapper_refused");
   uchar foreign_wrapped[];
   AZAssert(AZOperatingWrapCommitted("az03-clock-candidate-request-v9",good_request_bytes,foreign_wrapped,error) &&
            !AZProvisioningDecodeCandidateRequestFile(foreign_wrapped,decoded_request,error),"c1b_candidate_request_unknown_wrapper_refused");
   AZAssert(AZOperatingWrapCommitted("az03-clock-proof-batch-v1",good_request_bytes,foreign_wrapped,error) &&
            !AZProvisioningDecodeCandidateRequestFile(foreign_wrapped,decoded_request,error),"c1b_candidate_request_prototype_wrapper_refused");
   AZClockCandidateResult result; AZProvResult(result);
   uchar result_bytes[],result_wrapped[],python_result[];
   AZAssert(AZProvisioningEncodeCandidateResult(result,result_bytes,error) &&
            ArraySize(result_bytes)==1321,"c1b_candidate_result_native_length");
   AZAssert(AZOperatingHexToBytes(("07000000666978747572650100000031060000004e41533130300400000039373133050000007265712d3140000000666264363765373338616138316461393637346330386533643839316236303965"
             "3234303265333439336131303061353533326466613830383763356666393307000000666978747572650100000031060000004e415331303004000000393731330a0000007376632d736e61702d3101"
             "0000000000000000f1536500000000c0995465000000000900000063616e6469646174650500000072656164790e000000617a30332d6e61746976652d763109000000636c6f636b5f6d617006000000"
             "62726f6b657207000000666978747572650100000031060000004e415331303004000000393731330100000019000000323032362d30312d30315430303a30303a30302b30303a303007000000636c6f"
             "636b2d31f0e253650000000010ff536500000000302a000001000000010000000400000065762d31010000003102000000f0e253650000000000f1536500000000c0b8536500000000d0c65365000000"
             "00302a00000600000062726f6b657202000000763100f153650000000010ff536500000000d0c6536500000000e0d4536500000000302a00000600000062726f6b657202000000763100000000070000"
             "00666978747572650100000031060000004e415331303004000000393731330500000063616c2d31020000006666d0c653650000000050015d6500000000000000000700000070726f6f662d31240000"
             "00636c6f7564666c6172655f74726163652b676f6f676c655f67656e65726174655f32303413000000617a30332d636c6f636b2d6c656173652d7631050000006366672d31010000003100f153650000"
             "000058f3536500000000050000007376632d310400000065612d31070000006e6f6e63652d3184a107000000000020a107000000000007000000666978747572650100000031060000004e4153313030"
             "040000003937313321000000617a30332d636c6f636b2d6c656173652d313639393938393230302d706f6c2d3105000000706f6c2d314000000065666663356439393637386665376630383635393363"
             "62313332346133623963326263376230383439633836323233393064306336326664396332396130376324000000636c6f7564666c6172655f74726163652b676f6f676c655f67656e65726174655f32"
             "303413000000617a30332d636c6f636b2d6c656173652d763100000000050000007376632d310400000065612d31070000006e6f6e63652d310100000000000000010000000000000001f15365000000"
             "00d0c653650000000059f353650000000028c953650000000020a1070000000000302a000040000000353661666534663738393736333361623462356535376363373432353261613162373764356238"
             "3431656235303061663633376434336166356364396465323740000000353539666234303537623333393835613266376263383631373432643131383562343730383162306138323665346535636265"
             "3561346335373564343634373740000000623163363537333063343634313861303962313733363639653561336330366162646139343936386138343137373537613930383232643064353131336333"
             "3000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
             "0000000000000000000000000000000000000000000000000000000000000000000000000000000000"),python_result,error) &&
            AZProvisioningDecodeCandidateResult(python_result,result,error) &&
            result.frame.clock_status=="candidate" && result.frame.sequence==1 &&
            ArraySize(result.frame.coverage.rows)==0 &&
            ArraySize(result.frame.coverage.row_proof_records)==0 &&
            ArraySize(result.frame.coverage.proof_chain_digests)==0 &&
            result.request_digest=="fbd67e738aa81da9674c08e3d891b609e2402e3493a100a5532dfa8087c5ff93","c1b_candidate_result_python_bytes_decode");
   uchar result_reencoded[]; string result_digest="";
   AZAssert(AZProvisioningEncodeCandidateResult(result,result_reencoded,error) &&
            ArraySize(result_reencoded)==ArraySize(python_result) &&
            AZBinaryDigest(result_reencoded,result_digest) &&
            result_digest=="65376130bac4d01683a8d297a7a622dfd5452c00ad6137759d7a66c93d4f030b","c1b_candidate_result_python_bytes_exact");
   AZClockCandidateResult decoded_result;
   AZAssert(AZProvisioningEncodeCandidateResultFile(result,result_wrapped,error) &&
            AZProvisioningDecodeCandidateResultFile(result_wrapped,decoded_result,error) &&
            decoded_result.frame.clock_status=="candidate" &&
            decoded_result.frame.sequence==1,"c1b_candidate_result_wrapped_roundtrip");
   uchar service_payload[];
   AZAssert(!AZOperatingUnwrapCommitted(result_wrapped,"az03-service-v2",service_payload,error),"c1b_candidate_result_not_service_bin");
   AZClockCandidateResult bad_result=result; bad_result.frame.clock_status="ready";
   AZAssert(!AZProvisioningEncodeCandidateResult(bad_result,result_bytes,error),"c1b_candidate_result_ready_status_refused");
   bad_result=result; bad_result.frame.sequence=2;
   AZAssert(!AZProvisioningEncodeCandidateResult(bad_result,result_bytes,error),"c1b_candidate_result_sequence_refused");
   bad_result=result; ArrayResize(bad_result.frame.coverage.rows,1);
   bad_result.frame.coverage.rows[0].server_from=1700000000; bad_result.frame.coverage.rows[0].server_until=1700000001;
   bad_result.frame.coverage.rows[0].utc_from=1699989200; bad_result.frame.coverage.rows[0].utc_until=1699989201;
   bad_result.frame.coverage.rows[0].offset_seconds=10800; bad_result.frame.coverage.rows[0].provenance="operating";
   bad_result.frame.coverage.rows[0].version="observed-second-v1";
   AZAssert(!AZProvisioningEncodeCandidateResult(bad_result,result_bytes,error),"c1b_candidate_result_nonzero_coverage_refused");
   bad_result=result; bad_result.request_digest=AZProvRepeat(64,68);
   AZAssert(!AZProvisioningEncodeCandidateResult(bad_result,result_bytes,error),"c1b_candidate_result_uppercase_digest_refused");
   AZClockCandidateResult good_result; AZProvResult(good_result);
   uchar good_result_bytes[]; AZProvisioningEncodeCandidateResult(good_result,good_result_bytes,error);
   ArrayCopy(cut,good_result_bytes); ArrayResize(cut,ArraySize(cut)-1);
   AZAssert(!AZProvisioningDecodeCandidateResult(cut,decoded_result,error),"c1b_candidate_result_partial_refused");
   ArrayCopy(cut,good_result_bytes); ArrayResize(cut,ArraySize(good_result_bytes)+1); cut[ArraySize(good_result_bytes)]=0;
   AZAssert(!AZProvisioningDecodeCandidateResult(cut,decoded_result,error),"c1b_candidate_result_trailing_refused");
   AZLocalConfiguration config; config.confirmed=true; AZProvBinding(config.binding);
   config.id="cfg-1"; config.version="1";
   AZAssert(!AZServiceClock(good_result.frame,config,1700000000,error),"c1b_candidate_result_rejected_by_service_clock");
   AZClockPolicyAuthority authority; AZProvAuthority(authority);
   uchar authority_bytes[],authority_wrapped[],python_authority[];
   AZAssert(AZProvisioningEncodePolicyAuthority(authority,authority_bytes,error) &&
            ArraySize(authority_bytes)==186,"c1b_policy_authority_native_length");
   AZAssert(AZOperatingHexToBytes(("07000000666978747572650100000031060000004e415331303004000000393731332a000000000000000700000000000000400000006565656565656565656565656565656565656565656565656565"
             "6565656565656565656565656565656565656565656565656565656565656565656565656565400000003763383939666665306632303861333062626433653464653932653536373936623634303235"
             "3861316332643863383838356131636235623263303361333233"),python_authority,error) &&
            AZProvisioningDecodePolicyAuthority(python_authority,authority,error) &&
            authority.authorization_sequence==42 &&
            authority.policy_digest=="7c899ffe0f208a30bbd3e4de92e56796b640258a1c2d8c8885a1cb5b2c03a323","c1b_policy_authority_python_bytes_decode");
   uchar authority_reencoded[]; string authority_digest="";
   AZAssert(AZProvisioningEncodePolicyAuthority(authority,authority_reencoded,error) &&
            ArraySize(authority_reencoded)==ArraySize(python_authority) &&
            AZBinaryDigest(authority_reencoded,authority_digest) &&
            authority_digest=="b4feaef57e462665fd2998e0a9dbbe89ab1b18ae2e40882d643dad155ce2409a","c1b_policy_authority_python_bytes_exact");
   AZClockPolicyAuthority decoded_authority;
   AZAssert(AZProvisioningEncodePolicyAuthorityFile(authority,authority_wrapped,error) &&
            AZProvisioningDecodePolicyAuthorityFile(authority_wrapped,decoded_authority,error) &&
            decoded_authority.authorization_sequence==42,"c1b_policy_authority_wrapped_roundtrip");
   AZClockLeasePolicy confirmed_policy; AZProvPolicy(confirmed_policy,true);
   uchar confirmed_policy_bytes[]; string confirmed_policy_digest="";
   AZAssert(AZOperatingEncodePolicy(confirmed_policy,confirmed_policy_bytes,error) &&
            ArraySize(confirmed_policy_bytes)==289 &&
            AZOperatingPolicyDigest(confirmed_policy,confirmed_policy_digest,error) &&
            confirmed_policy_digest=="7c899ffe0f208a30bbd3e4de92e56796b640258a1c2d8c8885a1cb5b2c03a323","c1b_clock_policy_v1_bytes_unchanged");
   AZClockPolicyAuthority bad_authority=authority; bad_authority.authorization_sequence=0;
   AZAssert(!AZProvisioningEncodePolicyAuthority(bad_authority,authority_bytes,error),"c1b_policy_authority_zero_sequence_refused");
   bad_authority=authority; bad_authority.policy_digest=AZProvRepeat(64,70);
   AZAssert(!AZProvisioningEncodePolicyAuthority(bad_authority,authority_bytes,error),"c1b_policy_authority_uppercase_digest_refused");
   bad_authority=authority; bad_authority.authorization_record_digest="short";
   AZAssert(!AZProvisioningEncodePolicyAuthority(bad_authority,authority_bytes,error),"c1b_policy_authority_short_digest_refused");
   AZClockPolicyAuthority good_authority; AZProvAuthority(good_authority);
   uchar good_authority_bytes[]; AZProvisioningEncodePolicyAuthority(good_authority,good_authority_bytes,error);
   ArrayCopy(cut,good_authority_bytes); ArrayResize(cut,ArraySize(cut)-1);
   AZAssert(!AZProvisioningDecodePolicyAuthority(cut,decoded_authority,error),"c1b_policy_authority_partial_refused");
   ArrayCopy(cut,good_authority_bytes); ArrayResize(cut,ArraySize(good_authority_bytes)+1); cut[ArraySize(good_authority_bytes)]=0;
   AZAssert(!AZProvisioningDecodePolicyAuthority(cut,decoded_authority,error),"c1b_policy_authority_trailing_refused");
   uchar good_authority_wrapped[]; AZProvisioningEncodePolicyAuthorityFile(good_authority,good_authority_wrapped,error);
   AZAssert(AZOperatingWrapCommitted("az03-clock-policy-authority-v9",good_authority_bytes,foreign_wrapped,error) &&
            !AZProvisioningDecodePolicyAuthorityFile(foreign_wrapped,decoded_authority,error),"c1b_policy_authority_unknown_wrapper_refused");
   AZClockTransitionDescriptor descriptor; AZProvDescriptor(descriptor);
   uchar descriptor_bytes[],python_descriptor[]; string descriptor_digest="",lineage="";
   AZAssert(AZProvisioningEncodeTransitionDescriptor(descriptor,descriptor_bytes,error) &&
            ArraySize(descriptor_bytes)==2216,"c1b_transition_descriptor_native_length");
   AZAssert(AZOperatingHexToBytes(("07000000666978747572650100000031060000004e4153313030040000003937313340000000626262626262626262626262626262626262626262626262626262626262626262626262626262626262"
             "6262626262626262626262626262626262626262626229000000000000004000000065656565656565656565656565656565656565656565656565656565656565656565656565656565656565656565"
             "6565656565656565656565656565656565650e000000617a30332d6e61746976652d763109000000636c6f636b5f6d61700600000062726f6b657207000000666978747572650100000031060000004e"
             "415331303004000000393731330100000019000000323032362d30312d30315430303a30303a30302b30303a303007000000636c6f636b2d31f0e253650000000010ff536500000000302a0000010000"
             "00010000000400000065762d31010000003102000000f0e253650000000000f1536500000000c0b8536500000000d0c6536500000000302a00000600000062726f6b657202000000763100f153650000"
             "000010ff536500000000d0c6536500000000e0d4536500000000302a00000600000062726f6b65720200000076310000000007000000666978747572650100000031060000004e415331303004000000"
             "3937313305000000706f6c2d31050000006366672d3101000000314000000061616161616161616161616161616161616161616161616161616161616161616161616161616161616161616161616161"
             "6161616161616161616161616161614000000062626262626262626262626262626262626262626262626262626262626262626262626262626262626262626262626262626262626262626262626262"
             "6262624000000065666663356439393637386665376630383635393363623133323461336239633262633762303834396338363232333930643063363266643963323961303763010000000000000030"
             "2a0000580200002c010000b80b00000000000007000000666978747572650100000031060000004e4153313030040000003937313321000000617a30332d636c6f636b2d6c656173652d313639393938"
             "393230302d706f6c2d3105000000706f6c2d3140000000656666633564393936373866653766303836353933636231333234613362396332626337623038343963383632323339306430633632666439"
             "6332396130376324000000636c6f7564666c6172655f74726163652b676f6f676c655f67656e65726174655f32303413000000617a30332d636c6f636b2d6c656173652d763100000000050000007376"
             "632d310400000065612d31070000006e6f6e63652d310100000000000000010000000000000001f1536500000000d0c653650000000059f353650000000028c953650000000020a1070000000000302a"
             "0000400000003536616665346637383937363333616234623565353763633734323532616131623737643562383431656235303061663633376434336166356364396465323740000000353539666234"
             "3035376233333938356132663762633836313734326431313835623437303831623061383236653465356362653561346335373564343634373740000000623163363537333063343634313861303962"
             "3137333636396535613363303661626461393439363861383431373735376139303832326430643531313363333007000000666978747572650100000031060000004e41533130300400000039373133"
             "0100000000000000010000000000000040000000666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666"
             "666666664700000076322d666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666662e62696e40"
             "0000006666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666601000000000000006400000000"
             "0000004000000030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030070000006669787475"
             "72650100000031060000004e41533130300400000039373133090000006c696e656167652d304a0000006c696e656167652d312d30373564326437616564616134366135373761383932333535613361"
             "3066333435613236353137663336303761636266373161313565323930343463393933664000000061616161616161616161616161616161616161616161616161616161616161616161616161616161"
             "6161616161616161616161616161616161616161616161614000000065666663356439393637386665376630383635393363623133323461336239633262633762303834396338363232333930643063"
             "3632666439633239613037630000000000000000010000000000000001000000000000004000000066666666666666666666666666666666666666666666666666666666666666666666666666666666"
             "6666666666666666666666666666666666666666666666664000000030373564326437616564616134366135373761383932333535613361306633343561323635313766333630376163626637316131"
             "3565323930343463393933664000000032313462313765643434343866323963373238613462633132346132623837303832613566363830316338623466643531373631326533333530363064376330"
             "4000000063636363636363636363636363636363636363636363636363636363636363636363636363636363636363636363636363636363636363636363636363636363400000006464646464646464"
             "6464646464646464646464646464646464646464646464646464646464646464646464646464646464646464646464646464646464646464"),python_descriptor,error) &&
            AZProvisioningDecodeTransitionDescriptor(python_descriptor,descriptor,error) &&
            descriptor.request_digest==AZProvRepeat(64,98) &&
            descriptor.old_authorization_sequence==41 &&
            descriptor.transition.new_policy_digest=="075d2d7aedaa46a577a892355a3a0f345a26517f3607acbf71a15e29044c993f","c1b_transition_descriptor_python_bytes_decode");
   uchar descriptor_reencoded[];
   AZAssert(AZProvisioningEncodeTransitionDescriptor(descriptor,descriptor_reencoded,error) &&
            ArraySize(descriptor_reencoded)==ArraySize(python_descriptor),"c1b_transition_descriptor_python_bytes_exact");
   AZAssert(AZProvisioningTransitionDescriptorDigest(descriptor,descriptor_digest,error) &&
            descriptor_digest=="d9d0fdf9bc16ccbc6b36df2d074c28a18f04e3e97a6f9f721af6558157dc62cc" &&
            AZProvisioningTransitionLineageId(descriptor,lineage,error) &&
            lineage=="transition-d9d0fdf9bc16ccbc6b36df2d074c28a18f04e3e97a6f9f721af6558157dc62cc","c1b_transition_descriptor_lineage_suffix");
   AZClockTransitionDescriptor bad_descriptor=descriptor;
   bad_descriptor.transition.new_policy_digest=AZProvRepeat(64,48);
   AZAssert(!AZProvisioningEncodeTransitionDescriptor(bad_descriptor,descriptor_bytes,error),"c1b_transition_descriptor_wrong_policy_digest_refused");
   bad_descriptor=descriptor; bad_descriptor.transition.candidate_lease_digest=AZProvRepeat(64,48);
   AZAssert(!AZProvisioningEncodeTransitionDescriptor(bad_descriptor,descriptor_bytes,error),"c1b_transition_descriptor_wrong_lease_digest_refused");
   bad_descriptor=descriptor; bad_descriptor.proposal.policy.binding.server="other";
   AZAssert(!AZProvisioningEncodeTransitionDescriptor(bad_descriptor,descriptor_bytes,error),"c1b_transition_descriptor_wrong_nested_binding_refused");
   bad_descriptor=descriptor; bad_descriptor.request_digest="not-hex";
   AZAssert(!AZProvisioningEncodeTransitionDescriptor(bad_descriptor,descriptor_bytes,error),"c1b_transition_descriptor_bad_request_digest_refused");
   bad_descriptor=descriptor; bad_descriptor.old_authorization_sequence=0;
   AZAssert(!AZProvisioningEncodeTransitionDescriptor(bad_descriptor,descriptor_bytes,error),"c1b_transition_descriptor_zero_old_sequence_refused");
   AZClockTransitionDescriptor good_descriptor; AZProvDescriptor(good_descriptor);
   uchar good_descriptor_bytes[]; AZProvisioningEncodeTransitionDescriptor(good_descriptor,good_descriptor_bytes,error);
   AZClockTransitionDescriptor decoded_descriptor;
   ArrayCopy(cut,good_descriptor_bytes); ArrayResize(cut,ArraySize(cut)-1);
   AZAssert(!AZProvisioningDecodeTransitionDescriptor(cut,decoded_descriptor,error),"c1b_transition_descriptor_partial_refused");
   ArrayCopy(cut,good_descriptor_bytes); ArrayResize(cut,ArraySize(good_descriptor_bytes)+1); cut[ArraySize(good_descriptor_bytes)]=0;
   AZAssert(!AZProvisioningDecodeTransitionDescriptor(cut,decoded_descriptor,error),"c1b_transition_descriptor_trailing_refused");
   AZAssert(AZOperatingWrapCommitted("az03-clock-policy-authority-v1",good_descriptor_bytes,foreign_wrapped,error) &&
            !AZProvisioningDecodeTransitionDescriptor(foreign_wrapped,decoded_descriptor,error),"c1b_transition_descriptor_wrapped_form_refused");
   AZClockProofRecord r; r.binding.server="s"; r.binding.login="l"; r.binding.symbol="x"; r.binding.magic="m";
   r.sequence=1; r.lineage_id="lin"; r.kind="quote"; r.previous_digest="";
   ArrayResize(r.payload,4); r.payload[0]=0; r.payload[1]=255; r.payload[2]=128; r.payload[3]=65;
   string record_digest="",record_hex=""; uchar record_encoded[];
   AZAssert(AZOperatingProofRecordDigest(r,record_digest,error) &&
            record_digest=="9a735fca1da47b23ddc8a8a08528b0acc26e14ae87e335cb16f58ce22c0ed68d","c1b_raw_v2_record_digest_reused");
   r.digest="9a735fca1da47b23ddc8a8a08528b0acc26e14ae87e335cb16f58ce22c0ed68d";
   AZAssert(AZOperatingEncodeProofRecord(r,record_encoded,error) && AZOperatingBytesToHex(record_encoded,record_hex) &&
            record_hex=="0100000073010000006c0100000078010000006d0100000000000000030000006c696e0500000071756f7465000000000400000000ff80414000000039613733356663613164613437623233646463386138613038353238623061636332366531346165383765333335636231366635386365323263306564363864","c1b_raw_v2_record_exact_bytes_reused");
   AZClockProofRecord record_decoded;
   AZAssert(AZOperatingDecodeProofRecord(record_encoded,record_decoded,error) &&
            ArraySize(record_decoded.payload)==4 && record_decoded.payload[1]==255,"c1b_raw_v2_record_roundtrip_reused");
   ArrayCopy(cut,record_encoded); ArrayResize(cut,ArraySize(cut)-1);
   AZAssert(!AZOperatingDecodeProofRecord(cut,record_decoded,error),"c1b_raw_v2_record_partial_refused");
   ArrayCopy(cut,record_encoded); ArrayResize(cut,ArraySize(record_encoded)+1); cut[ArraySize(record_encoded)]=0;
   AZAssert(!AZOperatingDecodeProofRecord(cut,record_decoded,error),"c1b_raw_v2_record_trailing_refused");
   uchar prototype_payload[]; ArrayResize(prototype_payload,1); prototype_payload[0]=0xff;
   uchar prototype_wrapped[]; AZClockProofHead prototype_head;
   AZAssert(AZOperatingWrapCommitted("az03-clock-proof-head-v1",prototype_payload,prototype_wrapped,error) &&
            !AZOperatingDecodeProofHead(prototype_wrapped,prototype_head,error) &&
            error.code=="operating_proof_prototype_version","c1b_prototype_hex_v1_refuses_authority");
   // ============ ROUND16 Section A: absent optional-text (F2, resolved) ============
   // Native StateCodec is UNCHANGED: AZStateCodeAZOptionalText always
   // encodes Bool AND Text, so absent is 8 zero bytes. The Python mirror
   // now encodes the same canonical form (legacy Python bytes, which
   // omitted the Text when absent, remain decodable only by the Python
   // legacy decoder and must be migrated, never sent to native as-is).
   // Cross-language vectors below were produced by the Python mirror's
   // canonical encoder from the same fixture values; native cases are
   // NOT RUN on Linux (no MT5/MetaEditor) and are WINDOWS-PENDING.
   AZOptionalText absent_opt; absent_opt.present=false; absent_opt.value="";
   CAZBinaryIO absent_io; uchar absent_bytes[]; string absent_digest="";
   AZAssert(AZStateCodeAZOptionalText(absent_io,absent_opt) && absent_io.Bytes(absent_bytes) &&
            ArraySize(absent_bytes)==8 && AZBinaryDigest(absent_bytes,absent_digest) &&
            absent_digest=="af5570f5a1810b7af78caf4bc70a660f0df51e42baf91d4de5b2328de0e83dfc","sectionA_absent_optional_eight_zero_bytes");
   CAZBinaryIO absent_rio; AZOptionalText absent_decoded;
   absent_rio.Decode(absent_bytes);
   AZAssert(AZStateCodeAZOptionalText(absent_rio,absent_decoded) && absent_rio.End() &&
            !absent_decoded.present && absent_decoded.value=="","sectionA_absent_optional_decode_roundtrip");
   AZOptionalText present_opt; present_opt.present=true; present_opt.value="ev-1";
   CAZBinaryIO present_io; uchar present_bytes[]; string present_digest="";
   AZAssert(AZStateCodeAZOptionalText(present_io,present_opt) && present_io.Bytes(present_bytes) &&
            ArraySize(present_bytes)==12 && AZBinaryDigest(present_bytes,present_digest) &&
            present_digest=="fc43c8fccdb5d5104e540534ed846326283f02e93d0dd0abd1d3a58fa1235aef","sectionA_present_optional_bytes_unchanged");
   CAZBinaryIO present_rio; AZOptionalText present_decoded;
   present_rio.Decode(present_bytes);
   AZAssert(AZStateCodeAZOptionalText(present_rio,present_decoded) && present_rio.End() &&
            present_decoded.present && present_decoded.value=="ev-1","sectionA_present_optional_decode_roundtrip");
   uchar absent_trailing[]; ArrayCopy(absent_trailing,absent_bytes); ArrayResize(absent_trailing,ArraySize(absent_bytes)+1); absent_trailing[ArraySize(absent_bytes)]=0;
   CAZBinaryIO trailing_rio; AZOptionalText trailing_decoded;
   trailing_rio.Decode(absent_trailing);
   AZAssert(AZStateCodeAZOptionalText(trailing_rio,trailing_decoded) && !trailing_rio.End(),"sectionA_absent_optional_trailing_refused");
   uchar absent_cut[]; ArrayCopy(absent_cut,absent_bytes); ArrayResize(absent_cut,ArraySize(absent_bytes)-1);
   CAZBinaryIO cut_rio; AZOptionalText cut_decoded;
   cut_rio.Decode(absent_cut);
   AZAssert(!AZStateCodeAZOptionalText(cut_rio,cut_decoded),"sectionA_absent_optional_truncated_refused");
   AZClockMap absent_map; AZProvMap(absent_map);
   absent_map.envelope.utc.present=false; absent_map.envelope.utc.value="";
   absent_map.evidence_id.present=false; absent_map.evidence_id.value="";
   string absent_map_digest="";
   AZAssert(AZClockMapDigest(absent_map,absent_map_digest,error) &&
            absent_map_digest=="2e8ed8dd2a1508a7f8f5ad6f516291938eb19012f4dc86d813592462b6490fea","sectionA_nested_absent_map_python_digest");
   CAZBinaryIO absent_map_io; AZClockMap absent_map_copy=absent_map; uchar absent_map_bytes[];
   AZAssert(AZStateCodeAZClockMap(absent_map_io,absent_map_copy) && absent_map_io.Bytes(absent_map_bytes) &&
            ArraySize(absent_map_bytes)==243,"sectionA_nested_absent_map_native_length");
   CAZBinaryIO absent_map_rio; AZClockMap absent_map_decoded;
   absent_map_rio.Decode(absent_map_bytes);
   AZAssert(AZStateCodeAZClockMap(absent_map_rio,absent_map_decoded) && absent_map_rio.End() &&
            !absent_map_decoded.envelope.utc.present && !absent_map_decoded.evidence_id.present &&
            absent_map_decoded.id=="clock-1" && ArraySize(absent_map_decoded.rows)==2,"sectionA_nested_absent_map_decode_roundtrip");
   AZClockMap present_map; AZProvMap(present_map); string present_map_digest="";
   AZAssert(AZClockMapDigest(present_map,present_map_digest,error) &&
            present_map_digest=="effc5d99678fe7f086593cb1324a3b9c2bc7b0849c8622390d0c62fd9c29a07c","sectionA_present_map_digest_unchanged");
   // ============ ROUND16 Section A: wrapped-head 768 decision (I2) ============
   // Measured from ACTUAL encodings with the Python measure fixture
   // binding (round14-fixture/1/NAS100/1): raw head payload 350 bytes,
   // wrapped (stored) head 817 bytes. 817 > 768, so the plan's 768
   // figure FAILS under the stored-head reading; this assert records
   // the measurement, it does not pass a 768 bound and no bound was
   // changed to hide it. The decision (raise the stored-head bound
   // with production margin, or change the head format) is OPEN with
   // the design owner. 48 h total on wrapped heads is 983184128 bytes
   // (172800*(4096+817)+134217728), still under 1 GiB by 90557696;
   // that total is asserted by the Python mirror test, not here.
   AZClockProofHead measure_head;
   measure_head.binding.server="round14-fixture"; measure_head.binding.login="1";
   measure_head.binding.symbol="NAS100"; measure_head.binding.magic="1";
   measure_head.first_sequence=1; measure_head.last_sequence=1048576;
   measure_head.last_digest=AZProvRepeat(64,48);
   measure_head.last_batch_name="v2-"+AZProvRepeat(64,48)+".bin";
   measure_head.last_batch_sha256=AZProvRepeat(64,48);
   measure_head.retained_record_count=1048576; measure_head.retained_byte_count=1073741824;
   uchar measure_wrapped[]; AZClockProofHead measure_full;
   AZAssert(AZOperatingEncodeProofHead(measure_head,measure_wrapped,measure_full,error) &&
            ArraySize(measure_wrapped)==817,"sectionA_wrapped_head_817_exceeds_768_open");
   CAZBinaryIO measure_io; AZClockProofHead measure_copy=measure_full; uchar measure_payload[];
   AZClockProofHead measure_decoded;
   AZAssert(AZOperatingCodeAZClockProofHead(measure_io,measure_copy) && measure_io.Bytes(measure_payload) &&
            ArraySize(measure_payload)==350 &&
            AZOperatingDecodeProofHead(measure_wrapped,measure_decoded,error) &&
            measure_decoded.last_sequence==1048576 && measure_decoded.retained_record_count==1048576 &&
            measure_decoded.retained_byte_count==1073741824,"sectionA_wrapped_head_raw_350_decode_roundtrip");
   // ============ ROUND16 Section C: authority descriptor verification ============
   // Pure descriptor linkage (no journal): the confirmed policy bytes,
   // binding, configuration and history must match the descriptor.
   // Journal-tip linkage (sequence/generation/record) is verified by
   // AZVerifyCommittedPolicyAuthority (Python mirror tests cover the
   // full absent/torn/foreign/stale/revoked matrix; the native
   // journal-tip path runs on the Windows lane with a real journal).
   AZClockLeasePolicy sectionC_policy; AZProvPolicy(sectionC_policy,true);
   AZClockPolicyAuthority sectionC_authority; AZProvAuthority(sectionC_authority);
   AZBinding sectionC_binding; AZProvBinding(sectionC_binding);
   AZClockMap sectionC_map; AZProvMap(sectionC_map); string sectionC_map_digest="";
   AZClockMapDigest(sectionC_map,sectionC_map_digest,error);
   AZAssert(AZVerifyPolicyAuthorityDescriptor(sectionC_policy,sectionC_authority,sectionC_binding,"cfg-1","1",sectionC_map_digest,error),"sectionC_policy_authority_descriptor_valid");
   AZClockPolicyAuthority sectionC_torn=sectionC_authority; sectionC_torn.policy_digest=AZProvRepeat(64,102);
   AZAssert(!AZVerifyPolicyAuthorityDescriptor(sectionC_policy,sectionC_torn,sectionC_binding,"cfg-1","1",sectionC_map_digest,error),"sectionC_policy_authority_descriptor_torn_refused");
   AZClockPolicyAuthority sectionC_foreign=sectionC_authority; sectionC_foreign.binding.server="other";
   AZAssert(!AZVerifyPolicyAuthorityDescriptor(sectionC_policy,sectionC_foreign,sectionC_binding,"cfg-1","1",sectionC_map_digest,error),"sectionC_policy_authority_descriptor_foreign_refused");
   // ============ ROUND18 Item 2 (d): candidate publication store
   // boundary, and (a): the published-candidate gate. NOT RUN on
   // Linux; WINDOWS-PENDING. The overlimit home (resolved 173,
   // artifact destination 259) must refuse BEFORE any publication:
   // no request file and no artifact file may appear. The at-limit
   // home (resolved 172, destination 258) must accept with the
   // full 64-hex artifact name and a read-back that reproduces the
   // published digest. The gate must pass for the published digest,
   // refuse a substituted digest, and refuse (absent, not legacy)
   // once the published request file is deleted.
   string r18_root="AZ03-Test/"+AZ03_RUN_NONCE+"/";
   string r18_over_resolved=""; string r18_over_home=AZProvPadRelative(r18_root,173,r18_over_resolved);
   AZClockCandidateRequest r18_req; AZProvRequest(r18_req);
   string r18_digest=""; AZError r18_error;
   bool r18_over_pub=AZPublishCandidateRequest(r18_over_home,r18_req,r18_digest,r18_error);
   AZAssert(!r18_over_pub && r18_error.code=="operating_path_capacity" && StringLen(r18_over_resolved)==173 && StringLen(r18_digest)==64 && !FileIsExist(r18_over_home+"clock-candidate-request.bin",FILE_COMMON) && !FileIsExist(r18_over_home+"clock-proof/artifacts/"+r18_digest,FILE_COMMON),"round18_candidate_overlimit_refuses_before_publication");
   string r18_ok_resolved=""; string r18_ok_home=AZProvPadRelative(r18_root,172,r18_ok_resolved);
   FolderCreate(r18_ok_home,FILE_COMMON); FolderCreate(r18_ok_home+"clock-proof",FILE_COMMON); FolderCreate(r18_ok_home+"clock-proof/artifacts",FILE_COMMON);
   string r18_ok_digest=""; AZError r18_ok_error;
   bool r18_ok_pub=AZPublishCandidateRequest(r18_ok_home,r18_req,r18_ok_digest,r18_ok_error);
   AZClockCandidateRequest r18_read; string r18_read_digest="";
   bool r18_read_ok=r18_ok_pub && AZReadCandidateRequestFile(r18_ok_home,r18_read,r18_read_digest,r18_ok_error);
   AZAssert(r18_ok_pub && StringLen(r18_ok_resolved)==172 && AZOperatingIsHex64(r18_ok_digest) && FileIsExist(r18_ok_home+"clock-candidate-request.bin",FILE_COMMON) && FileIsExist(r18_ok_home+"clock-proof/artifacts/"+r18_ok_digest,FILE_COMMON) && r18_read_ok && r18_read_digest==r18_ok_digest && r18_read.request_id=="req-1","round18_candidate_atlimit_publishes_full_digest_with_readback");
   AZClockCandidateRequest r18_gate_req; string r18_gate_digest=""; AZError r18_gate_error;
   bool r18_gate_ok=AZVerifyPublishedCandidateRequest(r18_ok_home,r18_ok_digest,r18_gate_req,r18_gate_digest,r18_gate_error);
   AZAssert(r18_gate_ok && r18_gate_digest==r18_ok_digest && r18_gate_req.request_id=="req-1","round18_published_candidate_gate_pass");
   AZClockCandidateRequest r18_wrong_req; string r18_wrong_digest=""; AZError r18_wrong_error;
   bool r18_wrong=AZVerifyPublishedCandidateRequest(r18_ok_home,AZProvRepeat(64,48),r18_wrong_req,r18_wrong_digest,r18_wrong_error);
   AZAssert(!r18_wrong && r18_wrong_error.code=="operating_candidate_digest","round18_published_candidate_substituted_refused");
   bool r18_del=FileDelete(r18_ok_home+"clock-candidate-request.bin",FILE_COMMON);
   AZClockCandidateRequest r18_abs_req; string r18_abs_digest=""; AZError r18_abs_error;
   bool r18_abs=AZVerifyPublishedCandidateRequest(r18_ok_home,r18_ok_digest,r18_abs_req,r18_abs_digest,r18_abs_error);
   AZAssert(r18_del && !r18_abs && r18_abs_error.code=="operating_candidate_absent","round18_published_candidate_deleted_refused");
   return "\"clock_provisioning\":{\"passed\":"+(az_failures==before ? "true" : "false")+"}";
}
#endif
