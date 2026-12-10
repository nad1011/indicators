#ifndef AZ03_TESTS_CLOCK_EMPTY_SECOND_CASES_MQH
#define AZ03_TESTS_CLOCK_EMPTY_SECOND_CASES_MQH
// Synthetic old-native proof: empty step, real step, empty step, coalesce,
// then an empty tail. All bytes go through the real immutable proof writer.
bool AZCPLegacyEmptyFixture(const string home,const string mutation,const AZClockLeasePolicy &policy,const AZClockMap &map,AZClockProofHead &head,AZClockProofHead &before_coalesce,AZError &error)
{
   AZBinding b; AZCPBinding(b); AZCPMakeDirs(home);
   CAZFileProofStore store; CAZClockProofWriter writer; AZClockLineage lineages[]; AZCPLineages(lineages,policy,map);
   if(!store.Configure(home,error) || !writer.Configure(store,home,b,error) || !writer.Begin(lineages,error)) return false;
   CAZCPFakeSource source;
   source.AddQuote(1700010799900,9950); source.AddQuote(1700010800100,10150);
   source.AddQuote(1700010800900,10950); source.AddQuote(1700010802450,12500);
   source.AddQuote(1700010803000,13500);
   CAZCPFakeTransport cf,go;
   cf.AddReply(200,"Date: Tue, 14 Nov 2023 22:13:20 GMT\r\n","trace",10000,10100,false);
   go.AddReply(204,"Date: Tue, 14 Nov 2023 22:13:21 GMT\r\n","",11000,11100,false);
   AZClockChallenge challenge; AZCPChallenge(challenge); CAZClockProducer producer; int stage=0; bool stepped=false;
   if(!producer.Configure(b,policy,map,"legacy",challenge,writer,GetPointer(source),GetPointer(cf),GetPointer(go),error) ||
      !producer.PairStep(false,stage,error) || !producer.PairStep(false,stage,error) || !producer.PollFromSource(stepped,error)) return false;
   AZClockProofHead seed_head; if(!writer.Head(seed_head)) return false;
   long previous_seq=seed_head.last_sequence;
   AZClockCoverage raw; raw.binding=b; raw.historical_digest=policy.historical_digest; raw.policy_generation=policy.generation;
   raw.previous_digest=""; raw.sequence=3;
   ArrayResize(raw.rows,3); ArrayResize(raw.row_proof_records,3); ArrayResize(raw.proof_chain_digests,3);
   long times[4]={1700010803100,1700010804000,1700010804500,1700010804800};
   long uptimes[4]={13600,14500,15000,15300}; long prior_server=1700010803000;
   for(int i=0;i<4;i++)
   {
      AZClockQuoteProof q; q.symbol=b.symbol; q.server_msc=times[i]; q.observed_uptime_msc=uptimes[i];
      q.bid=1.0; q.ask=1.1; q.active_lease_record=producer.LeaseSequence();
      uchar payload[]; long qseq=writer.NextSequence();
      if(!AZCPEncodeQuote(q,payload,error) || !AZCPCommitOne(writer,"quote",lineages[0].id,payload,error)) return false;
      AZClockStepProof sp; sp.from_quote_record=previous_seq; sp.to_quote_record=qseq; sp.lease_record=producer.LeaseSequence();
      sp.row.server_from=prior_server/1000+1; sp.row.server_until=q.server_msc/1000+1;
      sp.row.utc_from=sp.row.server_from-policy.offset_seconds; sp.row.utc_until=sp.row.server_until-policy.offset_seconds;
      sp.row.offset_seconds=policy.offset_seconds; sp.row.provenance="operating"; sp.row.version="observed-second-v1";
      if(i==0 && mutation=="offset") sp.row.offset_seconds=7200;
      if(i==0 && mutation=="version") sp.row.version="forged";
      if(i==0 && mutation=="span") sp.row.server_until++;
      CAZBinaryIO io;
      if(!AZOperatingCodeAZClockStepProof(io,sp) || !io.Bytes(payload) || !AZCPCommitOne(writer,"step",lineages[0].id,payload,error)) return false;
      if(i<3)
      {
         AZClockProofHead step_head; if(!writer.Head(step_head)) return false;
         raw.rows[i]=sp.row; raw.row_proof_records[i]=step_head.last_sequence; raw.proof_chain_digests[i]=step_head.last_digest;
      }
      previous_seq=qseq; prior_server=q.server_msc;
      if(i==2)
      {
         if(!writer.Head(before_coalesce)) return false;
         AZClockCoalesceProof cp; cp.row=raw.rows[0]; cp.row.server_until=raw.rows[2].server_until; cp.row.utc_until=raw.rows[2].utc_until;
         ArrayResize(cp.step_records,3); for(int k=0;k<3;k++) cp.step_records[k]=raw.row_proof_records[k];
         if(!AZOperatingCoverageDigest(raw,cp.prior_coverage_digest,error)) return false;
         if(mutation=="prior") cp.prior_coverage_digest="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
         CAZBinaryIO cio;
         if(!AZOperatingCodeAZClockCoalesceProof(cio,cp) || !cio.Bytes(payload) || !AZCPCommitOne(writer,"coalesce",lineages[0].id,payload,error)) return false;
      }
   }
   return writer.Head(head);
}
void AZClockEmptySecondRenewalCases()
{
   AZError error; AZBinding b; AZCPBinding(b); AZClockMap map; AZCPMap(map,1700011800);
   AZClockLeasePolicy policy; AZCPPolicy(policy); AZClockMapDigest(map,policy.historical_digest,error);
   AZClockLineage lineages[]; AZCPLineages(lineages,policy,map);
   string home=AZCPHome("empty-renewal"); AZCPMakeDirs(home);
   CAZFileProofStore store; CAZClockProofWriter writer; CAZCPFakeSource source; CAZCPFakeTransport cf,go;
   source.AddQuote(1700010799900,9950); source.AddQuote(1700010800100,10150);
   source.AddQuote(1700010800900,10950); source.AddQuote(1700010802450,12500);
   source.AddQuote(1700010805000,13500); source.AddQuote(1700010806000,14500);
   source.AddQuote(1700010806300,15450); source.AddQuote(1700010806700,15650);
   source.AddQuote(1700010807300,16450); source.AddQuote(1700010807700,16600);
   source.AddQuote(1700010806900,17500); source.AddQuote(1700010807900,18500);
   cf.AddReply(200,"Date: Tue, 14 Nov 2023 22:13:20 GMT\r\n","trace",10000,10100,false);
   go.AddReply(204,"Date: Tue, 14 Nov 2023 22:13:21 GMT\r\n","",11000,11100,false);
   cf.AddReply(200,"Date: Tue, 14 Nov 2023 22:13:26 GMT\r\n","trace",15500,15600,false);
   go.AddReply(204,"Date: Tue, 14 Nov 2023 22:13:27 GMT\r\n","",16500,16600,false);
   AZClockChallenge challenge; AZCPChallenge(challenge); CAZClockProducer producer; int stage=0; bool stepped=false;
   bool ready=store.Configure(home,error) && writer.Configure(store,home,b,error) && writer.Begin(lineages,error) &&
      producer.Configure(b,policy,map,"renew",challenge,writer,GetPointer(source),GetPointer(cf),GetPointer(go),error) &&
      producer.PairStep(false,stage,error) && producer.PairStep(false,stage,error) &&
      producer.PollFromSource(stepped,error) && producer.PollFromSource(stepped,error) &&
      producer.PairStep(true,stage,error) && producer.PairStep(true,stage,error);
   long lease_seq=producer.LeaseSequence(); AZClockProofHead before,after; AZClockCoverage coverage;
   bool quote_only=ready && producer.Head(before) && producer.PollFromSource(stepped,error) && producer.Head(after);
   AZAssert(quote_only && !stepped && after.last_sequence==before.last_sequence+1 && producer.LeaseSequence()==lease_seq,"empty_second_renewal_quote_seeds_new_lease_without_step");
   bool advanced=producer.PollFromSource(stepped,error) && producer.Head(after) && producer.Coverage(coverage,error);
   AZAssert(advanced && stepped && ArraySize(coverage.rows)==2,"empty_second_renewal_next_second_advances");
   CAZClockReplayCursor cursor; int status=advanced ? cursor.ResetAndVerify(after,store,lineages,error) : AZ_CLOCK_REPLAY_ERROR; AZClockCoverage verified;
   AZAssert(status==AZ_CLOCK_REPLAY_READY && cursor.VerifiedCoverage(verified,error) && AZClockCoverageEqual(verified,coverage),"empty_second_renewal_next_step_uses_new_lease");
}
void AZClockEmptySecondCases()
{
   AZError error; AZBinding b; AZCPBinding(b); AZClockMap map; AZCPMap(map,1700011800);
   AZClockLeasePolicy policy; AZCPPolicy(policy); AZClockMapDigest(map,policy.historical_digest,error);
   AZClockLineage lineages[]; AZCPLineages(lineages,policy,map);
   string home=AZCPHome("empty-prevention"); AZCPMakeDirs(home);
   CAZFileProofStore store; CAZClockProofWriter writer;
   bool setup=store.Configure(home,error) && writer.Configure(store,home,b,error) && writer.Begin(lineages,error);
   CAZCPFakeSource source;
   source.AddQuote(1700010799900,9950); source.AddQuote(1700010800100,10150);
   source.AddQuote(1700010800900,10950); source.AddQuote(1700010802450,12500);
   source.AddQuote(1700010803000,13500); source.AddQuote(1700010803100,13600); source.AddQuote(1700010804000,14500);
   CAZCPFakeTransport cf,go;
   cf.AddReply(200,"Date: Tue, 14 Nov 2023 22:13:20 GMT\r\n","trace",10000,10100,false);
   go.AddReply(204,"Date: Tue, 14 Nov 2023 22:13:21 GMT\r\n","",11000,11100,false);
   AZClockChallenge challenge; AZCPChallenge(challenge); CAZClockProducer producer; int stage=0; bool stepped=false;
   setup=setup && producer.Configure(b,policy,map,"fresh",challenge,writer,GetPointer(source),GetPointer(cf),GetPointer(go),error) &&
      producer.PairStep(false,stage,error) && producer.PairStep(false,stage,error) && producer.PollFromSource(stepped,error);
   AZClockProofHead seeded,subsecond; AZClockCoverage coverage;
   bool polled=setup && producer.Head(seeded) && producer.PollFromSource(stepped,error) && producer.Head(subsecond) && producer.Coverage(coverage,error);
   AZAssert(polled && !stepped && subsecond.last_sequence==seeded.last_sequence+1 && ArraySize(coverage.rows)==0,"empty_second_new_ticks_are_quote_only");
   bool advanced=producer.PollFromSource(stepped,error) && producer.Coverage(coverage,error) && producer.Head(subsecond);
   AZAssert(advanced && stepped && ArraySize(coverage.rows)==1 && coverage.rows[0].server_from<coverage.rows[0].server_until,"empty_second_next_boundary_creates_positive_span");
   CAZClockReplayCursor fresh_cursor; int fresh_status=fresh_cursor.ResetAndVerify(subsecond,store,lineages,error); AZClockCoverage fresh;
   AZAssert(fresh_status==AZ_CLOCK_REPLAY_READY && fresh_cursor.VerifiedCoverage(fresh,error) && AZClockCoverageEqual(fresh,coverage),"empty_second_new_stream_replays_exactly");

   string old_home=AZCPHome("empty-legacy"); AZClockProofHead retained,pre;
   bool built=AZCPLegacyEmptyFixture(old_home,"",policy,map,retained,pre,error); CAZFileProofStore old_store;
   built=built && old_store.Configure(old_home,error); CAZClockReplayCursor cursor; int status=built ? cursor.ResetAndVerify(retained,old_store,lineages,error) : AZ_CLOCK_REPLAY_ERROR;
   AZClockCoverage canonical; bool ready=status==AZ_CLOCK_REPLAY_READY && cursor.VerifiedCoverage(canonical,error);
   AZAssert(ready && ArraySize(canonical.rows)==1 && canonical.sequence==1 && canonical.rows[0].server_from==1700010804 && canonical.rows[0].server_until==1700010805,"empty_second_old_coalesce_and_tail_grant_only_real_span");
   AZClockCoverage segment;
   AZAssert(ready && cursor.VerifiedCoverageForLineage(lineages[0].id,policy.historical_digest,policy.generation,segment,error) && AZClockCoverageEqual(segment,canonical),"empty_second_segment_excludes_empty_tail");
   CAZClockReplayCursor incremental; int inc=built ? incremental.ResetAndVerify(pre,old_store,lineages,error) : AZ_CLOCK_REPLAY_ERROR; int guard=0;
   if(inc==AZ_CLOCK_REPLAY_READY) { inc=incremental.Advance(retained,old_store,lineages,error); while(inc==AZ_CLOCK_REPLAY_PENDING && guard++<1000) inc=incremental.Advance(retained,old_store,lineages,error); }
   AZClockCoverage inc_cov;
   AZAssert(ready && inc==AZ_CLOCK_REPLAY_READY && incremental.VerifiedCoverage(inc_cov,error) && AZClockCoverageEqual(inc_cov,canonical),"empty_second_incremental_replay_keeps_legacy_prior_digest");
   CAZClockProofWriter restored_writer; bool restored=restored_writer.Configure(old_store,old_home,b,error) && restored_writer.Begin(lineages,error);
   AZClockProofHead restored_head; restored=restored && restored_writer.Head(restored_head);
   AZAssert(restored && restored_head.last_sequence==retained.last_sequence && restored_head.last_digest==retained.last_digest,"empty_second_writer_restore_preserves_original_head");
   AZClockRow empty; empty.server_from=1700010804; empty.server_until=1700010804; empty.utc_from=1700000004; empty.utc_until=1700000004; empty.offset_seconds=10800; empty.provenance="operating"; empty.version="observed-second-v1";
   AZAssert(!AZClockRowValid(empty,error) && error.code=="operating_row_invalid","empty_second_public_row_validation_stays_strict");
   AZClockProofHead bad,bad_pre; CAZClockReplayCursor bad_cursor; CAZFileProofStore bad_store;
   string bad_home=AZCPHome("empty-forged-offset"); bool bad_built=AZCPLegacyEmptyFixture(bad_home,"offset",policy,map,bad,bad_pre,error) && bad_store.Configure(bad_home,error);
   int bad_status=bad_built ? bad_cursor.ResetAndVerify(bad,bad_store,lineages,error) : AZ_CLOCK_REPLAY_READY;
   AZAssert(bad_built && bad_status==AZ_CLOCK_REPLAY_ERROR,"empty_second_forged_offset_refused");
   bad_home=AZCPHome("empty-forged-version"); bad_built=AZCPLegacyEmptyFixture(bad_home,"version",policy,map,bad,bad_pre,error) && bad_store.Configure(bad_home,error);
   bad_status=bad_built ? bad_cursor.ResetAndVerify(bad,bad_store,lineages,error) : AZ_CLOCK_REPLAY_READY;
   AZAssert(bad_built && bad_status==AZ_CLOCK_REPLAY_ERROR,"empty_second_forged_version_refused");
   bad_home=AZCPHome("empty-forged-span"); bad_built=AZCPLegacyEmptyFixture(bad_home,"span",policy,map,bad,bad_pre,error) && bad_store.Configure(bad_home,error);
   bad_status=bad_built ? bad_cursor.ResetAndVerify(bad,bad_store,lineages,error) : AZ_CLOCK_REPLAY_READY;
   AZAssert(bad_built && bad_status==AZ_CLOCK_REPLAY_ERROR,"empty_second_forged_span_refused");
   bad_home=AZCPHome("empty-forged-prior"); bad_built=AZCPLegacyEmptyFixture(bad_home,"prior",policy,map,bad,bad_pre,error) && bad_store.Configure(bad_home,error);
   bad_status=bad_built ? bad_cursor.ResetAndVerify(bad,bad_store,lineages,error) : AZ_CLOCK_REPLAY_READY;
   AZAssert(bad_built && bad_status==AZ_CLOCK_REPLAY_ERROR && error.code=="operating_coalesce_proof","empty_second_forged_coalesce_digest_refused");
   AZClockEmptySecondRenewalCases();
}
#endif
