#ifndef AZ03_CANDIDATE_USABILITY_CASES_MQH
#define AZ03_CANDIDATE_USABILITY_CASES_MQH
class CAZCandidateRefreshSource : public CAZR20CandSource
{
public:
   bool follow,wrong_symbol; long anchor_server,anchor_uptime;
   CAZCandidateRefreshSource() { follow=false; wrong_symbol=false; anchor_server=0; anchor_uptime=0; }
   virtual bool Quote(const AZBinding &binding,AZClockQuoteProof &quote,AZError &error) override
   {
      if(!follow) return CAZR20CandSource::Quote(binding,quote,error);
      quote.symbol=wrong_symbol ? "OTHER" : binding.symbol; quote.observed_uptime_msc=(long)GetTickCount64();
      quote.server_msc=anchor_server+quote.observed_uptime_msc-anchor_uptime;
      quote.active_lease_record=0; quote.bid=999; quote.ask=1000; return true;
   }
};
class CAZCandidateCountTransport : public CAZR20CandTransport
{
public:
   int calls; CAZCandidateCountTransport() { calls=0; }
   virtual bool Request(const string method,const string endpoint,const uchar &body[],const int timeout_ms,AZHttpReply &reply,AZError &error) override
   { calls++; return CAZR20CandTransport::Request(method,endpoint,body,timeout_ms,reply,error); }
};
void AZCandidateUsabilityCases()
{
   AZError error; string home=""; AZBinding binding; AZClockMap map; AZClockLeasePolicy policy; AZClockChallenge ignored;
   bool setup=AZR20CandidateHome("9852",home,binding,map,policy,ignored,error);
   CAZClockRuntime runtime; runtime.SetUptimeForTest((long)GetTickCount64());
   AZClockChallenge challenge; setup=setup && runtime.Init(binding,1,error) && runtime.Challenge(challenge,error) && AZPublishClockChallenge(home,challenge,error);
   CAZCandidateRefreshSource source;
   source.AddQuote(1767671995900); source.AddQuote(1767671996100); source.AddQuote(1767671996900); source.AddQuote(1767671998450);
   CAZCandidateCountTransport cloud,google,calendar;
   cloud.t_status=200; cloud.t_headers="Date: Tue, 06 Jan 2026 00:59:56 GMT\r\n"; cloud.t_body="trace-body";
   google.t_status=204; google.t_headers="Date: Tue, 06 Jan 2026 00:59:57 GMT\r\n";
   calendar.t_status=500;
   CAZServiceLoop loop; AZServiceSnapshot snapshot; long t0=1767672000;
   setup=setup && loop.Configure(AZ_DELIVERY_DISABLED,GetPointer(cloud),GetPointer(google),GetPointer(calendar),NULL,NULL,NULL,home,binding,GetPointer(source),error);
   setup=setup && loop.Step((datetime)t0,snapshot,error);
   AZAssert(setup && !loop.CandidateRequestAcquired(),"candidate_review_after_successful_config_reload_fixture");
   AZClockCandidateRequest request; request.binding=binding; request.request_id="late-review"; request.action="clock_lease_policy"; request.challenge=challenge;
   request.staged_journal_sequence=0; request.staged_owner_generation=1; request.expires_uptime_msc=(long)GetTickCount64()+60000;
   request.staged_state_digest=AZOperatingRuntimeHex("d"); request.historical=map; request.policy=policy;
   string digest; bool published=AZPublishCandidateRequest(home,request,digest,error);
   loop.Step((datetime)(t0+1),snapshot,error);
   AZAssert(published && loop.CandidateRequestAcquired(),"candidate_review_acquired_without_waiting_for_config_reload");
   for(int i=2;i<=5;i++) loop.Step((datetime)(t0+i),snapshot,error);
   AZClockCandidateResult first; bool first_ok=AZReadCandidateResultFile(home,first,error);
   AZAssert(first_ok && loop.CandidatePublished() && first.request_id=="late-review","candidate_late_review_produces_real_pair");
   source.follow=first_ok; source.anchor_server=first.frame.lease.observed_server*1000; source.anchor_uptime=first.frame.pair_uptime_msc;
   // Tester Sleep advances market time; cross the actual monotonic boundary.
   ulong start=GetTickCount64(); while(!IsStopped() && GetTickCount64()-start<3101) { }
   int before=cloud.calls+google.calls+calendar.calls;
   loop.Step((datetime)(t0+6),snapshot,error);
   int used=cloud.calls+google.calls+calendar.calls-before;
   AZClockCandidateResult refreshed; bool refreshed_ok=AZReadCandidateResultFile(home,refreshed,error);
   string lease_before,lease_after; AZOperatingLeaseDigest(first.frame.lease,lease_before,error); AZOperatingLeaseDigest(refreshed.frame.lease,lease_after,error);
   AZAssert(first_ok && refreshed_ok && refreshed.frame.produced_uptime_msc-first.frame.produced_uptime_msc>=3101 &&
      lease_before==lease_after && first.frame.pair_uptime_msc==refreshed.frame.pair_uptime_msc &&
      first.frame.proof_head.last_digest==refreshed.frame.proof_head.last_digest && first.frame.proof_head.last_sequence==refreshed.frame.proof_head.last_sequence &&
      refreshed.frame.sequence==1 && ArraySize(refreshed.frame.coverage.rows)==0,"candidate_refresh_updates_freshness_without_renewing_lease_or_proof");
   AZClockProcessMarker marker; bool marker_ok=AZReadClockProcessMarker(home,marker,error);
   runtime.SetUptimeForTest(refreshed.frame.produced_uptime_msc+100);
   AZQuote quote; quote.envelope.binding=binding; quote.bid=999; quote.ask=1000;
   quote.server_epoch=refreshed.frame.lease.observed_server+(refreshed.frame.produced_uptime_msc+100-refreshed.frame.pair_uptime_msc)/1000;
   long utc=0; bool old_ok=runtime.ValidateCandidate(first.frame,marker,quote,utc,error);
   bool fresh_ok=runtime.ValidateCandidate(refreshed.frame,marker,quote,utc,error);
   AZAssert(marker_ok && !old_ok && fresh_ok,"candidate_operator_can_confirm_after_original_three_second_window");
   AZAssert(used<=1 && loop.LastAction()!="candidate","candidate_file_refresh_preserves_http_limit_and_calendar_scheduler");
   source.wrong_symbol=true;
   loop.Step((datetime)(t0+7),snapshot,error);
   AZClockCandidateResult rejected; bool rejected_ok=AZReadCandidateResultFile(home,rejected,error);
   AZAssert(rejected_ok && rejected.frame.produced_uptime_msc==refreshed.frame.produced_uptime_msc,"candidate_wrong_symbol_cannot_refresh_published_frame");
   source.wrong_symbol=false;
   request.request_id="second-review"; request.expires_uptime_msc=(long)GetTickCount64()+60000;
   published=AZPublishCandidateRequest(home,request,digest,error); before=cloud.calls;
   loop.Step((datetime)(t0+8),snapshot,error);
   AZAssert(published && loop.CandidateRequestAcquired() && !loop.CandidatePublished() && cloud.calls==before+1,"candidate_second_review_supersedes_published_request_without_restart");
   bool removed=FileDelete(home+"clock-candidate-request.bin",FILE_COMMON);
   loop.Step((datetime)(t0+9),snapshot,error);
   AZAssert(removed && !loop.CandidateRequestAcquired() && !loop.CandidatePublished(),"candidate_request_removal_clears_pending_production");

   // An HTTP failure arms a producer retry; a distinct Review must not
   // inherit that old ceremony's wait (or its nearly expired request).
   string retry_home; AZBinding retry_binding; AZClockMap retry_map; AZClockLeasePolicy retry_policy; AZClockChallenge retry_challenge;
   bool retry_setup=AZR20CandidateHome("9853",retry_home,retry_binding,retry_map,retry_policy,retry_challenge,error);
   CAZCandidateRefreshSource retry_source;
   retry_source.AddQuote(1767671995900); retry_source.AddQuote(1767671996100);
   CAZCandidateCountTransport retry_cloud,retry_google,retry_calendar;
   retry_cloud.t_status=500; retry_google.t_status=204; retry_calendar.t_status=500;
   retry_cloud.t_headers=cloud.t_headers; retry_google.t_headers=google.t_headers;
   CAZServiceLoop retry_loop; AZServiceSnapshot retry_snapshot;
   retry_setup=retry_setup && retry_loop.Configure(AZ_DELIVERY_DISABLED,GetPointer(retry_cloud),GetPointer(retry_google),GetPointer(retry_calendar),NULL,NULL,NULL,retry_home,retry_binding,GetPointer(retry_source),error);
   AZClockCandidateRequest retry_request=request; retry_request.binding=retry_binding; retry_request.historical=retry_map; retry_request.policy=retry_policy;
   retry_request.challenge=retry_challenge; retry_request.request_id="failed-review"; retry_request.expires_uptime_msc=(long)GetTickCount64()+60000;
   retry_setup=retry_setup && AZPublishCandidateRequest(retry_home,retry_request,digest,error) && retry_loop.Step((datetime)t0,retry_snapshot,error);
   AZAssert(retry_setup && retry_loop.CandidateRequestAcquired() && !retry_loop.CandidatePublished() && retry_cloud.calls==1 && retry_loop.LastError()!="","candidate_failed_http_pair_waits_for_retry_fixture");
   retry_request.request_id="replacement-after-failure"; retry_request.expires_uptime_msc=(long)GetTickCount64()+60000;
   retry_source.q_index=0; retry_cloud.t_status=200;
   bool retry_replaced=AZPublishCandidateRequest(retry_home,retry_request,digest,error);
   retry_loop.Step((datetime)(t0+1),retry_snapshot,error);
   AZAssert(retry_replaced && retry_loop.CandidateRequestAcquired() && retry_cloud.calls==2 && retry_loop.LastError()=="","candidate_new_review_during_retry_starts_pair_immediately");

   // Standalone descriptor fixture models the files exported by Confirm;
   // it is not production journal-authority proof. The exact already-loaded
   // policy retires only its original policy request, leaving evidence intact.
   string done_home; AZBinding done_binding; AZClockMap done_map; AZClockLeasePolicy done_policy; AZClockChallenge done_challenge;
   bool done_setup=AZR20CandidateHome("9854",done_home,done_binding,done_map,done_policy,done_challenge,error);
   AZClockCandidateRequest done_request=request; done_request.binding=done_binding; done_request.historical=done_map; done_request.policy=done_policy;
   done_request.challenge=done_challenge; done_request.request_id="already-confirmed-review"; done_request.expires_uptime_msc=(long)GetTickCount64()-1;
   string done_digest; done_setup=done_setup && AZPublishCandidateRequest(done_home,done_request,done_digest,error);
   done_policy.confirmed=true; uchar done_bytes[];
   done_setup=done_setup && AZOperatingEncodePolicy(done_policy,done_bytes,error) && AZRuntimeWriteCommitted(done_home+"clock-policy.bin","az03-clock-policy-v1",done_bytes) && AZRuntimeWritePolicyAuthority(done_home,done_policy);
   CAZServiceLoop done_loop; CAZRuntimeFakeObservationSource done_source;
   done_setup=done_setup && done_loop.Configure(AZ_DELIVERY_DISABLED,GetPointer(cloud),GetPointer(google),GetPointer(calendar),NULL,NULL,NULL,done_home,done_binding,GetPointer(done_source),error);
   done_loop.Step((datetime)t0,snapshot,error);
   AZError done_error; bool retired=done_loop.PollCandidateRequest(done_error);
   AZClockCandidateRequest retained; string retained_digest;
   bool retained_ok=AZReadCandidateRequestFile(done_home,retained,retained_digest,error);
   PrintFormat("AZ03 candidate consumed fixture setup=%s loaded=%s retired=%s acquired=%s error=%s retained=%s digest_equal=%s",done_setup ? "true" : "false",done_loop.OperatingPolicyLoaded() ? "true" : "false",retired ? "true" : "false",done_loop.CandidateRequestAcquired() ? "true" : "false",done_error.code,retained_ok ? "true" : "false",retained_digest==done_digest ? "true" : "false");
   AZAssert(done_setup && done_loop.OperatingPolicyLoaded() && retired && !done_loop.CandidateRequestAcquired() && done_error.code=="" && retained_ok && retained_digest==done_digest,"candidate_confirmed_policy_retires_expired_request_without_deleting_evidence");
   done_request.policy.generation++; done_request.request_id="different-policy-review"; done_request.expires_uptime_msc=(long)GetTickCount64()+60000;
   bool different=AZPublishCandidateRequest(done_home,done_request,digest,error) && done_loop.PollCandidateRequest(error);
   bool different_step=done_loop.CandidateProducerStep(error);
   AZAssert(different && !different_step && error.code=="operating_candidate_transition_required","candidate_different_policy_is_not_silently_retired");
   done_request.policy=done_policy; done_request.policy.confirmed=false; done_request.action="clock_recovery"; done_request.request_id="recovery-review";
   bool recovery=AZPublishCandidateRequest(done_home,done_request,digest,error) && done_loop.PollCandidateRequest(error);
   bool recovery_step=done_loop.CandidateProducerStep(error);
   AZAssert(recovery && !recovery_step && error.code=="operating_candidate_transition_required","candidate_recovery_review_is_not_silently_retired");
}
#endif
