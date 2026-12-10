#ifndef AZ03_STATE_CASES_MQH
#define AZ03_STATE_CASES_MQH
#include "Journal.mqh"
#include "StateVectors.mqh"
#include "FeedCases.mqh"
AZBinding AZStateBinding(const string magic="9009")
{ AZBinding b; b.server="fixture-"+AZ03_RUN_NONCE; b.login="1"; b.symbol="AZ03-FIXTURE"; b.magic=magic; return b; }
string AZStateRoot() { return "AZ03-Test/"+AZ03_RUN_NONCE+"/"; }
bool AZStateBytes(const AZState &state,uchar &bytes[])
{ AZState copy=state; CAZBinaryIO io; if(!AZStateCodeAZState(io,copy)) return false; io.Bytes(bytes); return true; }
bool AZStateEqual(const AZState &a,const AZState &b)
{
   uchar x[],y[]; if(!AZStateBytes(a,x) || !AZStateBytes(b,y) || ArraySize(x)!=ArraySize(y)) return false;
   for(int i=0;i<ArraySize(x);i++) if(x[i]!=y[i]) return false; return true;
}
void AZStateSignal(const string name,const string value="ready")
{ int h=FileOpen(AZStateRoot()+name,FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_COMMON,0,CP_UTF8); if(h!=INVALID_HANDLE) { FileWriteString(h,value); FileFlush(h); FileClose(h); } }
bool AZStateWait(const string name)
{ ulong deadline=GetTickCount64()+8000; while(!FileIsExist(AZStateRoot()+name,FILE_COMMON) && GetTickCount64()<deadline) Sleep(20); return FileIsExist(AZStateRoot()+name,FILE_COMMON); }
AZSetup AZStateSetup(const string suffix,const double low,const double high,const long clock)
{
   AZSetup s; s.envelope.binding=AZStateBinding(); s.id="setup-"+suffix; s.priority="original-physical-"+suffix;
   s.structure_id="structure-"+suffix; s.s04.structure_id=s.structure_id; s.s04.annotated=true;
   s.s04.evidence_id="evidence-"+suffix; s.s04.campaign_known_at=clock-1;
   s.s04.structure_known_at=clock-1; s.s04.broken_at=clock-2; s.s04.protected_at=clock-3;
   s.s04.campaign.id="campaign-"+suffix; s.s04.campaign.low=low; s.s04.campaign.high=high;
   s.s04.regional=s.s04.campaign; s.direction="long"; AZError error; AZUTCText(clock,s.inversion_time,error); return s;
}
class CAZStateFaultFile : public CAZJournalFile
{
public:
   int writes,flushes,fail_write,fail_flush; bool partial;
   CAZStateFaultFile() { writes=0; flushes=0; fail_write=0; fail_flush=0; partial=false; }
   virtual bool Write(const uchar &bytes[])
   {
      writes++; if(writes==fail_write)
      { if(partial) { uchar prefix[]; ArrayCopy(prefix,bytes,0,0,ArraySize(bytes)/2); CAZJournalFile::Write(prefix); } return false; }
      return CAZJournalFile::Write(bytes);
   }
   virtual bool Flush()
   { flushes++; if(flushes==fail_flush) return false; return CAZJournalFile::Flush(); }
   void DamageHeldFile(const bool size)
   {
      FileSeek(m_handle,size ? 0 : -16,SEEK_END);
      FileWriteInteger(m_handle,7,CHAR_VALUE); FileFlush(m_handle);
   }
};
string AZOperatingTrailerHex(const string digit)
{ string out=""; for(int i=0;i<64;i++) out+=digit; return out; }
void AZOperatingTrailerCases()
{
   AZError error; AZBinding b=AZStateBinding("9009");
   AZOperatingClockCheckpoint checkpoint;
   checkpoint.policy.binding=b; checkpoint.policy.id="policy-1"; checkpoint.policy.config_id="cfg-1"; checkpoint.policy.config_version="v1";
   checkpoint.policy.build_hash=AZOperatingTrailerHex("a"); checkpoint.policy.reference_hash=AZOperatingTrailerHex("b"); checkpoint.policy.historical_digest=AZOperatingTrailerHex("c");
   checkpoint.policy.generation=1; checkpoint.policy.offset_seconds=10800; checkpoint.policy.max_lease_seconds=600; checkpoint.policy.renew_seconds=300; checkpoint.policy.max_observation_gap_msc=3000; checkpoint.policy.confirmed=true;
   checkpoint.lease.binding=b; checkpoint.lease.id="lease-1"; checkpoint.lease.policy_id="policy-1"; checkpoint.lease.historical_digest=AZOperatingTrailerHex("c");
   checkpoint.coverage.binding=b; checkpoint.coverage.historical_digest=AZOperatingTrailerHex("c"); checkpoint.coverage.policy_generation=1; checkpoint.coverage.sequence=0;
   checkpoint.proof_head.binding=b;
   checkpoint.lineage_root=AZOperatingTrailerHex("d"); checkpoint.last_server=1700000000; checkpoint.last_utc=1699989200; checkpoint.accepted_service_sequence=7;
   uchar trailer[]; AZAssert(AZOperatingTrailerEncode(checkpoint,trailer,error),"operating_trailer_encode");
   uchar legacy[]; StringToCharArray("legacy-state-bytes",legacy,0,WHOLE_ARRAY,CP_UTF8); ArrayResize(legacy,ArraySize(legacy)-1);
   uchar split_legacy[],split_trailer[]; bool present=false;
   bool absent_ok=AZOperatingTrailerSplit(legacy,split_legacy,split_trailer,present,error) && !present;
   bool absent_equal=ArraySize(split_legacy)==ArraySize(legacy);
   for(int i=0;i<ArraySize(legacy) && absent_equal;i++) if(split_legacy[i]!=legacy[i]) absent_equal=false;
   AZAssert(absent_ok,"operating_trailer_absent_present_false");
   AZAssert(absent_equal,"operating_trailer_absent_legacy_equal");
   uchar payload[]; ArrayResize(payload,ArraySize(legacy)+ArraySize(trailer)); ArrayCopy(payload,legacy,0,0,ArraySize(legacy)); ArrayCopy(payload,trailer,ArraySize(legacy),0,ArraySize(trailer));
   bool complete_ok=AZOperatingTrailerSplit(payload,split_legacy,split_trailer,present,error) && present;
   bool complete_equal=ArraySize(split_legacy)==ArraySize(legacy);
   for(int i=0;i<ArraySize(legacy) && complete_equal;i++) if(split_legacy[i]!=legacy[i]) complete_equal=false;
   AZAssert(complete_ok,"operating_trailer_complete_present");
   AZAssert(complete_equal,"operating_trailer_complete_legacy_equal");
   AZOperatingClockCheckpoint decoded; bool decoded_present=false;
   AZAssert(AZOperatingTrailerDecode(payload,decoded,decoded_present,error) && decoded_present && decoded.policy.id=="policy-1" && decoded.last_server==1700000000 && decoded.accepted_service_sequence==7,"operating_trailer_complete_decode");
   uchar partial[]; ArrayResize(partial,ArraySize(payload)-5); ArrayCopy(partial,payload,0,0,ArraySize(partial));
   AZOperatingClockCheckpoint partial_decoded; bool partial_present=false;
   AZAssert(!AZOperatingTrailerDecode(partial,partial_decoded,partial_present,error),"operating_trailer_partial_refused");
   uchar mutated[]; ArrayResize(mutated,ArraySize(payload)); ArrayCopy(mutated,payload,0,0,ArraySize(payload)); mutated[ArraySize(mutated)-1]^=1;
   AZOperatingClockCheckpoint mutated_decoded; bool mutated_present=false;
   AZAssert(!AZOperatingTrailerDecode(mutated,mutated_decoded,mutated_present,error),"operating_trailer_unknown_refused");
   AZState plain; plain.envelope.binding=b; uchar state_bytes[];
   bool state_ok=AZStateBytes(plain,state_bytes) && AZOperatingTrailerSplit(state_bytes,split_legacy,split_trailer,present,error) && !present && ArraySize(split_legacy)==ArraySize(state_bytes);
   for(int i=0;i<ArraySize(state_bytes) && state_ok;i++) if(split_legacy[i]!=state_bytes[i]) state_ok=false;
   AZAssert(state_ok,"operating_trailer_old_state_exact_reencoding");
   // F-T1: true unknown-format / unknown-version cases. The existing
   // "unknown" test above only mutates the last byte (marker/checksum
   // mismatch); these two reach the format/version branch itself. The
   // format flip keeps the body length and the checkpoint checksum
   // intact, so only the format comparison can refuse; the version
   // case rebuilds the body with version 2 and the original hex,
   // digest and marker, so only the version comparison can refuse.
   uchar fmt_bytes[]; StringToCharArray("az03-state-operating-trailer-v1",fmt_bytes,0,WHOLE_ARRAY,CP_UTF8); ArrayResize(fmt_bytes,ArraySize(fmt_bytes)-1);
   int fmt_at=-1;
   for(int i=0;i+ArraySize(fmt_bytes)<=ArraySize(payload) && fmt_at<0;i++)
   {
      bool match=true; for(int j=0;j<ArraySize(fmt_bytes);j++) if(payload[i+j]!=fmt_bytes[j]) { match=false; break; }
      if(match) fmt_at=i;
   }
   uchar unknown_format[]; ArrayResize(unknown_format,ArraySize(payload)); ArrayCopy(unknown_format,payload,0,0,ArraySize(payload));
   if(fmt_at>=0) unknown_format[fmt_at+ArraySize(fmt_bytes)-1]='2';
   AZOperatingClockCheckpoint unknown_decoded; bool unknown_present=false;
   AZAssert(fmt_at>=0 && !AZOperatingTrailerDecode(unknown_format,unknown_decoded,unknown_present,error) && error.code=="operating_trailer_partial","operating_trailer_unknown_format_refused");
   uchar magic_bytes[]; StringToCharArray("AZ03-OPERATING-TRAILER-V1",magic_bytes,0,WHOLE_ARRAY,CP_UTF8); ArrayResize(magic_bytes,ArraySize(magic_bytes)-1);
   int body_start=ArraySize(legacy)+ArraySize(magic_bytes)+4; int body_len=ArraySize(payload)-body_start;
   uchar body_bytes[]; ArrayResize(body_bytes,body_len); ArrayCopy(body_bytes,payload,0,body_start,body_len);
   CAZBinaryIO bio; bio.Decode(body_bytes); string bfmt,bhex,bdigest,bmarker; int bversion=0;
   bool body_ok=bio.Text(bfmt) && bio.Int(bversion) && bio.Text(bhex) && bio.Text(bdigest) && bio.Text(bmarker) && bio.End();
   int unknown_version=2;
   CAZBinaryIO rebuilt; rebuilt.Text(bfmt); rebuilt.Int(unknown_version); rebuilt.Text(bhex); rebuilt.Text(bdigest); rebuilt.Text(bmarker);
   uchar rebuilt_body[]; rebuilt.Bytes(rebuilt_body);
   uchar version_payload[]; int total2=ArraySize(legacy)+ArraySize(magic_bytes)+4+ArraySize(rebuilt_body); ArrayResize(version_payload,total2);
   ArrayCopy(version_payload,legacy,0,0,ArraySize(legacy)); ArrayCopy(version_payload,magic_bytes,ArraySize(legacy),0,ArraySize(magic_bytes));
   AZBinaryLong packed; packed.value=ArraySize(rebuilt_body); uchar len_bytes[]; ArrayResize(len_bytes,4);
   for(int i=0;i<4;i++) len_bytes[i]=packed.bytes[i];
   ArrayCopy(version_payload,len_bytes,ArraySize(legacy)+ArraySize(magic_bytes),0,4);
   ArrayCopy(version_payload,rebuilt_body,ArraySize(legacy)+ArraySize(magic_bytes)+4,0,ArraySize(rebuilt_body));
   AZOperatingClockCheckpoint version_decoded; bool version_present=false;
   AZAssert(body_ok && !AZOperatingTrailerDecode(version_payload,version_decoded,version_present,error) && error.code=="operating_trailer_partial","operating_trailer_unknown_version_refused");
}
bool AZJournalTrailerEquals(CAZJournal &journal,const uchar &wanted[])
{
   uchar actual[];
   if(!journal.TrailerPresent() || !journal.Trailer(actual) || ArraySize(actual)!=ArraySize(wanted)) return false;
   for(int i=0;i<ArraySize(wanted);i++) if(actual[i]!=wanted[i]) return false;
   return true;
}
void AZJournalLifecycleTrailer(const AZBinding &binding,const string id,uchar &trailer[],AZError &error)
{
   AZOperatingClockCheckpoint checkpoint; checkpoint.policy.binding=binding; checkpoint.policy.id=id;
   checkpoint.policy.config_id="cfg-1"; checkpoint.policy.config_version="v1";
   checkpoint.policy.build_hash=AZOperatingTrailerHex("a"); checkpoint.policy.reference_hash=AZOperatingTrailerHex("b");
   checkpoint.policy.historical_digest=AZOperatingTrailerHex("c"); checkpoint.policy.generation=1;
   checkpoint.policy.offset_seconds=10800; checkpoint.policy.max_lease_seconds=600; checkpoint.policy.renew_seconds=300;
   checkpoint.policy.max_observation_gap_msc=3000; checkpoint.policy.confirmed=true;
   checkpoint.lease.binding=binding; checkpoint.lease.id=id; checkpoint.lease.policy_id=id;
   checkpoint.lease.historical_digest=AZOperatingTrailerHex("c"); checkpoint.coverage.binding=binding;
   checkpoint.coverage.historical_digest=AZOperatingTrailerHex("c"); checkpoint.coverage.policy_generation=1;
   checkpoint.proof_head.binding=binding; checkpoint.lineage_root=AZOperatingTrailerHex("d");
   AZOperatingTrailerEncode(checkpoint,trailer,error);
}
void AZJournalOperatingLifecycleCases()
{
   AZError error; CAZJournal journal; uchar empty[];
   AZAssert(!journal.TrailerPresent() && !journal.Trailer(empty) && ArraySize(empty)==0,"journal_trailer_fresh_instance_absent");
   AZBinding binding=AZStateBinding("9450"); CAZOwnership owner; owner.Configure(AZStateRoot(),error);
   AZState state; state.envelope.binding=binding;
   AZAssert(owner.Acquire(binding,error) && journal.Configure(AZStateRoot(),binding,GetPointer(owner),error) && journal.Create(state,error),"journal_trailer_lifecycle_created");
   uchar first[],second[]; AZJournalLifecycleTrailer(binding,"lease-first",first,error); AZJournalLifecycleTrailer(binding,"lease-second",second,error);
   AZAssert(ArraySize(first)>0 && journal.SetOperatingTrailer(first,error) && !journal.TrailerPresent(),"journal_trailer_staging_not_published");
   bool committed=journal.Commit(state,error); journal.Stamp(state);
   AZAssert(committed && AZJournalTrailerEquals(journal,first),"journal_trailer_commit_publishes_current_exact_bytes");
   state.id="ordinary-after-operating"; bool ordinary=journal.Commit(state,error); journal.Stamp(state);
   AZAssert(ordinary && AZJournalTrailerEquals(journal,first),"journal_trailer_ordinary_commit_preserves_current");
   journal.Close(); CAZJournal reader; AZState loaded;
   bool restarted=reader.Configure(AZStateRoot(),binding,GetPointer(owner),error) && reader.Load(loaded,error);
   AZAssert(restarted && AZJournalTrailerEquals(reader,first) && AZStateEqual(state,loaded),"journal_trailer_restart_after_ordinary_exact");
   AZAssert(reader.SetOperatingTrailer(second,error),"journal_trailer_reconfigure_pending_staged");
   AZBinding fresh_binding=AZStateBinding("9451"); CAZOwnership fresh_owner; fresh_owner.Configure(AZStateRoot(),error);
   bool reconfigured=fresh_owner.Acquire(fresh_binding,error) && reader.Configure(AZStateRoot(),fresh_binding,GetPointer(fresh_owner),error);
   uchar cleared[];
   AZAssert(reconfigured && !reader.TrailerPresent() && !reader.Trailer(cleared) && ArraySize(cleared)==0,"journal_trailer_reconfigure_clears_current_and_pending");
   AZState fresh; fresh.envelope.binding=fresh_binding; bool fresh_created=reader.Create(fresh,error); reader.Close();
   CAZJournal fresh_restart; AZState fresh_loaded;
   AZAssert(fresh_created && fresh_restart.Configure(AZStateRoot(),fresh_binding,GetPointer(fresh_owner),error) && fresh_restart.Load(fresh_loaded,error) && !fresh_restart.TrailerPresent(),"journal_trailer_reconfigured_create_has_no_old_authority");
   fresh_restart.Close(); fresh_owner.Release(error); owner.Release(error);

   AZBinding fault_binding=AZStateBinding("9452"); CAZOwnership fault_owner; fault_owner.Configure(AZStateRoot(),error);
   CAZStateFaultFile file; CAZJournal fault; AZState current; current.envelope.binding=fault_binding;
   uchar stable[],candidate[]; AZJournalLifecycleTrailer(fault_binding,"stable",stable,error); AZJournalLifecycleTrailer(fault_binding,"candidate",candidate,error);
   bool prepared=fault_owner.Acquire(fault_binding,error) && fault.Configure(AZStateRoot(),fault_binding,GetPointer(fault_owner),error,GetPointer(file)) && fault.Create(current,error) && fault.SetOperatingTrailer(stable,error) && fault.Commit(current,error); fault.Stamp(current);
   AZAssert(prepared && AZJournalTrailerEquals(fault,stable),"journal_trailer_fault_baseline_durable");
   bool valid_staged=fault.SetOperatingTrailer(candidate,error); uchar invalid[]={1,2,3};
   bool invalid_refused=!fault.SetOperatingTrailer(invalid,error) && error.code=="operating_trailer_partial";
   bool after_invalid=fault.Commit(current,error); fault.Stamp(current); fault.Close();
   bool invalid_reloaded=fault.Configure(AZStateRoot(),fault_binding,GetPointer(fault_owner),error,GetPointer(file)) && fault.Load(current,error);
   AZAssert(valid_staged && invalid_refused && after_invalid && invalid_reloaded && AZJournalTrailerEquals(fault,stable),"journal_trailer_invalid_replacement_cancels_prior_pending");
   AZState stale=current; stale.journal.sequence--;
   bool stale_refused=fault.SetOperatingTrailer(candidate,error) && !fault.Commit(stale,error) && error.code=="journal_stale";
   bool after_stale=fault.Commit(current,error); fault.Stamp(current);
   AZAssert(stale_refused && after_stale && AZJournalTrailerEquals(fault,stable),"journal_trailer_early_refusal_consumes_staged_authority");
   AZAssert(fault.SetOperatingTrailer(candidate,error),"journal_trailer_write_failure_candidate_staged");
   file.writes=0; file.fail_write=1; long prior=fault.Sequence();
   bool refused=!fault.Commit(current,error) && error.code=="journal_write";
   AZAssert(refused && fault.Sequence()==prior && AZJournalTrailerEquals(fault,stable),"journal_trailer_failed_write_preserves_committed_cache");
   AZAssert(!fault.Commit(current,error) && error.code=="journal_unavailable" && AZJournalTrailerEquals(fault,stable),"journal_trailer_poisoned_retry_never_publishes_candidate");
   fault.Close(); file.fail_write=0;
   bool recovered=fault.Configure(AZStateRoot(),fault_binding,GetPointer(fault_owner),error,GetPointer(file)) && fault.Load(current,error);
   AZAssert(recovered && AZJournalTrailerEquals(fault,stable),"journal_trailer_refused_write_restart_preserves_prior");
   bool final_commit=fault.Commit(current,error); fault.Stamp(current); fault.Close();
   CAZJournal final_reader; AZState final_state;
   AZAssert(final_commit && final_reader.Configure(AZStateRoot(),fault_binding,GetPointer(fault_owner),error) && final_reader.Load(final_state,error) && AZJournalTrailerEquals(final_reader,stable),"journal_trailer_recovery_ordinary_commit_has_no_stale_candidate");
   final_reader.Close(); fault_owner.Release(error);
}
string AZStateCases()
{
   AZError error; const long clock=(long)D'2026.01.06 04:00'; string reason;
   AZBinding binding=AZStateBinding(); string directory;
   AZAssert(!AZStorageDirectory("AZ03-Native/",binding,directory,error),"tester_production_namespace_refused");
   AZAssert(!AZStorageDirectory(AZStateRoot()+"../",binding,directory,error),"fixture_namespace_escape_refused");
   AZStorageDirectory(AZStateRoot(),binding,directory,error);
   string local_key="AZ03."+StringSubstr(directory,StringLen(AZStateRoot()),48);
   AZAssert(!GlobalVariableCheck(local_key),"fresh_terminal_local_owner_key");
   CAZOwnership owner; owner.Configure(AZStateRoot(),error);
   bool competing=owner.Acquire(binding,error);
   AZAssert(!competing && error.code=="owner_contended","helper_held_commonfiles_native_refused");
   AZStateSignal("state-lock-release-request"); bool released=AZStateWait("state-lock-released");
   bool acquired=released && owner.Acquire(binding,error);
   AZAssert(acquired && owner.Generation()==1,"native_acquires_after_actual_helper_release");
   AZStateSignal("state-lock-native-held"); bool probed=AZStateWait("state-lock-probed");
   string helper=""; int h=INVALID_HANDLE; ulong signal_deadline=GetTickCount64()+2000;
   while(helper=="" && GetTickCount64()<signal_deadline)
   {
      h=FileOpen(AZStateRoot()+"state-lock-probed",FILE_READ|FILE_TXT|FILE_ANSI|FILE_COMMON,0,CP_UTF8);
      if(h!=INVALID_HANDLE) { helper=FileReadString(h); FileClose(h); }
      if(helper=="") Sleep(20);
   }
   AZAssert(probed && helper=="refused","native_held_commonfiles_helper_refused");
   CAZOwnership competitor; competitor.Configure(AZStateRoot(),error);
   AZAssert(!competitor.Acquire(binding,error) && error.code=="owner_contended","native_competing_owner_refused");
   AZAssert(owner.Heartbeat(error),"durable_owner_heartbeat");
   AZState state; state.envelope.binding=binding; state.id="state-original";
   AZSetup a=AZStateSetup("a",99,101,clock),b=AZStateSetup("b",110,112,clock);
   for(int invalid=0;invalid<4;invalid++)
   {
      AZSetup missing=a;
      if(invalid==0) missing.priority=NULL;
      if(invalid==1) missing.structure_id=NULL;
      if(invalid==2) missing.id=NULL;
      if(invalid==3) missing.s04.evidence_id=NULL;
      AZAssert(!AZRegionSetupValid(missing),"null_original_execution_evidence_refused_"+IntegerToString(invalid));
   }
   AZAssert(AZRegionCheck(a,state,reason) && AZRegionConsume(a,(datetime)clock,state,error),"consume_first_campaign");
   AZAssert(AZRegionCheck(b,state,reason) && AZRegionConsume(b,(datetime)clock,state,error),"consume_second_disjoint_campaign");
   ArrayResize(state.positions,2);
   for(int i=0;i<2;i++) { state.positions[i].ticket=IntegerToString(9007199254740993+i); state.positions[i].envelope.binding=binding;
      state.positions[i].setup=i==0 ? a : b; state.positions[i].setup_id=state.positions[i].setup.id; }
   AZSetup candidate=AZStateSetup("c",110.5,111.5,clock+10);
   AZAssert(!AZRegionCheck(candidate,state,reason) && reason=="live_region_overlap","overlap_second_live_position_denied");
   candidate=AZStateSetup("c",101,103,clock+10);
   AZAssert(!AZRegionCheck(candidate,state,reason) && reason=="live_region_overlap","inclusive_boundary_overlap_denied");
   candidate=AZStateSetup("c",120,121,clock+10);
   AZAssert(AZRegionCheck(candidate,state,reason),"multiple_disjoint_positions_no_numeric_cap");
   AZState many; ArrayResize(many.positions,32);
   for(int i=0;i<32;i++) many.positions[i].setup=AZStateSetup(IntegerToString(i),200+i*3,201+i*3,clock);
   AZAssert(AZRegionCheck(candidate,many,reason),"no_replacement_position_cap_32_live");
   candidate=AZStateSetup("c",293,294,clock+10);
   AZAssert(!AZRegionCheck(candidate,many,reason) && reason=="live_region_overlap","last_of_32_live_positions_checked");
   AZState exited=state; ArrayResize(exited.positions,0);
   candidate=a; AZAssert(!AZRegionCheck(candidate,exited,reason) && reason=="consumed_evidence","consumed_evidence_after_exit");
   candidate=AZStateSetup("fresh",99.5,100.5,clock+10); bool fresh=AZRegionCheck(candidate,exited,reason);
   AZAssert(fresh,"fresh_original_structure_unlocks_after_exit");
   for(int field=0;field<6;field++)
   {
      AZSetup stale=candidate;
      if(field==0) stale.s04.structure_id=a.s04.structure_id;
      if(field==1) stale.s04.structure_known_at=clock;
      if(field==2) stale.s04.broken_at=clock;
      if(field==3) stale.s04.protected_at=clock;
      if(field==4) stale.s04.campaign_known_at=clock;
      if(field==5) stale.s04.structure_known_at=clock+11;
      AZAssert(!AZRegionCheck(stale,exited,reason) && reason=="consumed_region","original_freshness_predicate_"+IntegerToString(field));
   }
   candidate.shared.protection.present=true; candidate.shared.protection.known_at=clock+9; candidate.s04.protected_at=clock;
   AZAssert(!AZRegionCheck(candidate,exited,reason),"protective_pivot_does_not_refresh_original_age");
   candidate=AZStateSetup("fresh",120,121,clock+10); candidate.s04.regional.low=99; candidate.s04.regional.high=101;
   AZAssert(AZRegionCheck(candidate,state,reason),"campaign_region_precedes_display_region");
   candidate=AZStateSetup("fresh",99,101,clock+10); candidate.s04.campaign.id="";
   AZAssert(!AZRegionCheck(candidate,state,reason) && reason=="live_region_overlap","missing_campaign_uses_original_regional");
   int consumed=ArraySize(state.consumed_regions);
   AZAssert(!AZRegionConsume(b,(datetime)(clock-1),state,error) && ArraySize(state.consumed_regions)==consumed,"fill_before_confirmation_transactional");
   AZState sentinel; AZStateFixtureAZState(sentinel); uchar fixture_bytes[]; AZStateBytes(sentinel,fixture_bytes); string digest;
   AZBinaryDigest(fixture_bytes,digest);
   AZAssert(ArraySize(fixture_bytes)==AZ03_STATE_VECTOR_SIZE && digest==AZ03_STATE_VECTOR_SHA256,"full_member_independent_binary_oracle");
   CAZBinaryIO decode; decode.Decode(fixture_bytes); AZState decoded;
   AZAssert(AZStateCodeAZState(decode,decoded) && decode.End() && AZStateEqual(sentinel,decoded),"full_member_exact_decode");
   CAZBinaryIO short_array; int excessive=2,body=0; short_array.Int(excessive); short_array.Int(body);
   uchar short_bytes[]; short_array.Bytes(short_bytes); CAZBinaryIO bounded; bounded.Decode(short_bytes); int length=0;
   AZAssert(!bounded.Length(length,8),"array_allocation_requires_enough_encoded_element_bytes");
   CAZBinaryIO reused; reused.Decode(fixture_bytes); reused.Decode(short_bytes); int first=0,second=0;
   AZAssert(reused.Int(first) && reused.Int(second) && reused.End() && first==2 && second==0,"decoder_reuse_drops_prior_buffer_tail");
   state.h1=sentinel.h1; state.liquidity=sentinel.liquidity; state.ifvg=sentinel.ifvg;
   state.order_block=sentinel.order_block; state.strategy=sentinel.strategy;
   state.last_event_id.present=true; state.last_event_id.value="event-exact";
   ArrayResize(state.attempts,1); state.attempts[0].id="attempt-original"; state.attempts[0].status="uncertain";
   ArrayResize(state.intents,1); state.intents[0].envelope.binding=binding; state.intents[0].id="intent-original";
   state.intents[0].plan=sentinel.intents[0].plan; state.intents[0].order_id="9007199254740995"; state.intents[0].position_id="9007199254740997";
   state.intents[0].created_server=123456789; state.intents[0].requested_sl=99.125; state.intents[0].requested_tp=103.875;
   state.intents[0].observed_sl=98.75; state.intents[0].observed_tp=104.25; state.intents[0].snapshot_digest="bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb";
   for(int i=0;i<ArraySize(state.positions);i++)
   { state.positions[i].identifier="9007199254740999"; state.positions[i].order_id="9007199254740995"; state.positions[i].filled_lots=2.125; state.positions[i].closed_lots=0.125; state.positions[i].price_loss=100.125; }
   state.intents[0].ticket.present=true; state.intents[0].ticket.value="9007199254740993"; state.intents[0].status="sent-unknown";
   for(int invalid=0;invalid<3;invalid++)
   {
      AZState missing=state;
      if(invalid==0) missing.attempts[0].id=NULL;
      if(invalid==1) missing.intents[0].id=NULL;
      if(invalid==2) missing.consumed_regions[0].evidence_id=NULL;
      AZAssert(!AZJournalStateValid(missing,binding,error),"null_ledger_identity_refused_"+IntegerToString(invalid));
   }
   CAZJournal journal; bool configured=journal.Configure(AZStateRoot(),binding,GetPointer(owner),error); AZState untouched=state;
   AZAssert(configured && !journal.Load(state,error) && error.code=="journal_missing" && AZStateEqual(state,untouched),"missing_journal_requires_explicit_creation");
   AZAssert(journal.Create(state,error) && journal.Sequence()==1,"first_complete_durable_snapshot");
   h=FileOpen(journal.Path(),FILE_BIN|FILE_READ|FILE_WRITE|FILE_COMMON);
   bool external_denied=h==INVALID_HANDLE; if(h!=INVALID_HANDLE) FileClose(h);
   AZAssert(external_denied,"active_session_refuses_external_journal_writer");
   CAZJournal duplicate; duplicate.Configure(AZStateRoot(),binding,GetPointer(owner),error); AZState duplicate_target;
   AZAssert(!duplicate.Load(duplicate_target,error),"duplicate_writable_session_refused"); duplicate.Close(); journal.Close();
   CAZJournal reopened; reopened.Configure(AZStateRoot(),binding,GetPointer(owner),error); AZState loaded;
   bool equal=reopened.Load(loaded,error) && AZStateEqual(state,loaded);
   AZAssert(equal,"closed_reopened_full_state_exact");
   AZAssert(loaded.intents[0].order_id=="9007199254740995" && loaded.intents[0].position_id=="9007199254740997" &&
      loaded.intents[0].created_server==123456789 && loaded.intents[0].requested_sl==99.125 && loaded.intents[0].requested_tp==103.875 &&
      loaded.intents[0].observed_sl==98.75 && loaded.intents[0].observed_tp==104.25 && loaded.intents[0].snapshot_digest=="bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb" &&
      loaded.positions[0].identifier=="9007199254740999" && loaded.positions[0].filled_lots==2.125 && loaded.positions[0].closed_lots==0.125 && loaded.positions[0].price_loss==100.125,
      "fresh_disk_execution_members_independent_literals");
   bool two=ArraySize(loaded.consumed_regions)==2;
   AZAssert(two && loaded.consumed_regions[0].region_id=="campaign-a" && loaded.consumed_regions[1].region_id=="campaign-b","ledger_restart_preserves_two_consumed_regions");
   state.id="state-second"; AZAssert(reopened.Commit(state,error) && reopened.Sequence()==2,"append_next_committed_sequence");
   AZAssert(!reopened.Commit(loaded,error) && error.code=="journal_stale","stale_snapshot_cannot_reuse_sequence");
   reopened.Stamp(state); reopened.Close(); AZAssert(owner.Release(error),"clean_durable_owner_release");
   CAZOwnership next; next.Configure(AZStateRoot(),error);
   bool next_acquired=next.Acquire(binding,error);
   if(!next_acquired) Print("AZ03 owner restart diagnosis code=",error.code," message=",error.message," native=",GetLastError());
   AZAssert(next_acquired && next.Generation()==2,"clean_restart_increments_owner_generation");
   CAZJournal restart; restart.Configure(AZStateRoot(),binding,GetPointer(next),error);
   AZAssert(restart.Load(loaded,error) && loaded.journal.sequence==2,"new_owner_loads_prior_generation_without_reset");
   restart.Stamp(loaded); AZAssert(restart.Commit(loaded,error) && restart.Sequence()==3,"restart_continues_sequence"); restart.Close(); next.Release(error);
   AZBinding orphan_binding=AZStateBinding("9010"); string orphan_key;
   { CAZOwnership abrupt; abrupt.Configure(AZStateRoot(),error); AZAssert(abrupt.Acquire(orphan_binding,error),"abrupt_owner_acquired"); orphan_key=abrupt.LocalKey(); }
   GlobalVariableDel(orphan_key);
   CAZOwnership orphan; orphan.Configure(AZStateRoot(),error); bool orphan_acquired=orphan.Acquire(orphan_binding,error);
   AZOwnershipRecovery recovery; orphan.Recovery(recovery);
   AZAssert(!orphan_acquired && error.code=="ownership_reconciliation_required" && recovery.required && recovery.generation==1,"abrupt_loss_requires_broker_reconciliation");
   bool faults=true;
   for(int mode=0;mode<6;mode++)
   {
      AZBinding fb=AZStateBinding(IntegerToString(9100+mode)); CAZOwnership fo; fo.Configure(AZStateRoot(),error);
      CAZStateFaultFile file; CAZJournal fj; AZState fs; fs.envelope.binding=fb; fs.id="before";
      bool prepared=fo.Acquire(fb,error) && fj.Configure(AZStateRoot(),fb,GetPointer(fo),error,GetPointer(file)) && fj.Create(fs,error);
      file.writes=0; file.flushes=0;
      if(mode==0) file.fail_write=1;
      if(mode==1) { file.fail_write=1; file.partial=true; }
      if(mode==2) file.fail_flush=1;
      if(mode==3) file.fail_write=3;
      if(mode==4) file.fail_flush=2;
      fs.id="after"; bool committed=prepared && fj.Commit(fs,error);
      if(mode<5)
      {
         bool poisoned=fj.Sequence()==1 && !fj.Commit(fs,error) && error.code=="journal_unavailable";
         AZAssert(poisoned,"failed_commit_poisoned_cursor_"+IntegerToString(mode)); faults=faults && poisoned;
      }
      fj.Close();
      AZState target; target.envelope.binding=fb; target.id="unchanged"; AZState original=target;
      CAZJournal reader; reader.Configure(AZStateRoot(),fb,GetPointer(fo),error);
      bool read=reader.Load(target,error),expected=(mode==0 || mode>=4);
      bool observation=prepared && committed==(mode==5) && read==expected &&
         (read ? target.id==(mode==0 ? "before" : "after") && target.journal.sequence==(mode==0 ? 1 : 2) : AZStateEqual(target,original) && reader.Sequence()==0);
      AZAssert(observation,"real_disk_fault_stage_"+IntegerToString(mode)); faults=faults && observation; fo.Release(error);
   }
   for(int damage=0;damage<2;damage++)
   {
      AZBinding db=AZStateBinding(IntegerToString(9400+damage)); CAZOwnership durable; durable.Configure(AZStateRoot(),error);
      CAZStateFaultFile disk; CAZJournal session; AZState checkpoint; checkpoint.envelope.binding=db;
      bool ready=durable.Acquire(db,error) && session.Configure(AZStateRoot(),db,GetPointer(durable),error,GetPointer(disk)) && session.Create(checkpoint,error);
      disk.DamageHeldFile(damage==0);
      bool denied=ready && !session.Commit(checkpoint,error) && error.code=="journal_session_changed" && session.Sequence()==1 &&
         !session.Commit(checkpoint,error) && error.code=="journal_unavailable";
      AZAssert(denied,"held_session_size_or_tail_fault_"+IntegerToString(damage)); faults=faults && denied;
      session.Close(); durable.Release(error);
   }
   AZBinding cb=AZStateBinding("9200"); CAZOwnership co; co.Configure(AZStateRoot(),error); co.Acquire(cb,error);
   CAZJournal cj; cj.Configure(AZStateRoot(),cb,GetPointer(co),error); AZState cs; cs.envelope.binding=cb;
   bool created=cj.Create(cs,error); string corrupt_path=cj.Path(); cj.Close(); h=FileOpen(corrupt_path,FILE_BIN|FILE_READ|FILE_WRITE|FILE_COMMON);
   if(h!=INVALID_HANDLE) { FileSeek(h,100,SEEK_SET); int old=FileReadInteger(h,CHAR_VALUE); FileSeek(h,100,SEEK_SET); FileWriteInteger(h,old^1,CHAR_VALUE); FileFlush(h); FileClose(h); }
   AZState original=cs; CAZJournal corrupt; corrupt.Configure(AZStateRoot(),cb,GetPointer(co),error);
   bool refused=created && !corrupt.Load(cs,error) && AZStateEqual(cs,original) && corrupt.Sequence()==0;
   AZAssert(refused,"corrupt_checksum_load_transactional"); faults=faults && refused;
   AZAssert(!cj.Load(cs,error) && AZStateEqual(cs,original) && cj.Sequence()==1,"failed_load_preserves_existing_committed_cursor");
   AZBinding foreign=cb; foreign.login="2"; AZState wrong=original; wrong.envelope.binding=foreign;
   AZAssert(!AZJournalStateValid(wrong,cb,error),"foreign_account_binding_refused"); co.Release(error);
   // A full checksum-valid foreign snapshot copied to a different bound journal
   // is rejected by actual Load, preserving caller state and journal sequence.
   AZBinding foreign_binding=AZStateBinding("9201"); CAZOwnership foreign_owner;
   foreign_owner.Configure(AZStateRoot(),error); bool foreign_ready=foreign_owner.Acquire(foreign_binding,error) && foreign_owner.Release(error) && foreign_owner.Acquire(foreign_binding,error);
   CAZJournal foreign_journal; foreign_ready=foreign_ready && foreign_journal.Configure(AZStateRoot(),foreign_binding,GetPointer(foreign_owner),error);
   bool copied=FileCopy(journal.Path(),FILE_COMMON,foreign_journal.Path(),FILE_COMMON);
   AZState foreign_target; foreign_target.id="unchanged-foreign"; AZState foreign_original=foreign_target;
   AZAssert(foreign_ready && copied && !foreign_journal.Load(foreign_target,error) && AZStateEqual(foreign_target,foreign_original) &&
      foreign_journal.Sequence()==0,"checksum_valid_foreign_journal_load_transactional"); foreign_owner.Release(error);
   AZBinding feedbinding=AZStateBinding("9300"); CAZOwnership feedowner; feedowner.Configure(AZStateRoot(),error); feedowner.Acquire(feedbinding,error);
   CAZStateFaultFile feedfile; CAZJournal feedjournal; feedjournal.Configure(AZStateRoot(),feedbinding,GetPointer(feedowner),error,GetPointer(feedfile));
   AZState feedstate; feedstate.envelope.binding=feedbinding; feedjournal.Create(feedstate,error);
   CAZFixtureRates rates; AZFixtureSource(rates); AZClockMap map=AZFixtureClock(); CAZFeed feed;
   feed.Configure("AZ03-FIXTURE",map,GetPointer(rates),error); AZHealth health; AZBar m5[],h1[];
   bool feedok=AZFixtureReady(feed,rates,m5,h1,health,error);
   rates.five[199].volume=5; rates.observation.monotonic_ms+=2000; feed.Poll(m5,h1,health,error);
   feedfile.writes=0; feedfile.fail_write=1;
   bool failed=!feedjournal.CommitFeed(feed,feedstate,error); AZState pending; feed.Checkpoint(pending);
   AZAssert(failed && pending.feed.last_acknowledged_revision==0 && ArraySize(pending.feed.volume_revisions)==1,"failed_write_never_acknowledges_feed");
   feedfile.fail_write=0; CAZJournal feedretry; feedretry.Configure(AZStateRoot(),feedbinding,GetPointer(feedowner),error);
   AZState previous; bool handoff=feedretry.Load(previous,error); feedretry.Stamp(feedstate); handoff=handoff && feedretry.CommitFeed(feed,feedstate,error); feedretry.Close();
   CAZJournal feedreader; feedreader.Configure(AZStateRoot(),feedbinding,GetPointer(feedowner),error); AZState acked;
   handoff=handoff && feedreader.Load(acked,error) && acked.feed.last_acknowledged_revision==1 && ArraySize(acked.feed.volume_revisions)==0;
   AZAssert(handoff,"feed_pending_committed_then_ack_then_persist_ack");
   for(int i=0;i<390 && feedok;i++)
   {
      rates.five[199].volume=6+i; rates.observation.monotonic_ms+=1; feedok=feed.Poll(m5,h1,health,error);
      if(i==299 || i==389) feedok=feedok && feedreader.CommitFeed(feed,feedstate,error);
   }
   feed.Checkpoint(pending);
   AZAssert(feedok && pending.feed.last_acknowledged_revision==391 && ArraySize(pending.feed.volume_revisions)==0,"feed_no_lifetime_384_revision_ceiling");
   CAZFeed restored; restored.Configure("AZ03-FIXTURE",map,GetPointer(rates),error); bool feedrestored=restored.Restore(feedstate,error);
   AZAssert(feedrestored,"durable_feed_checkpoint_restores_actual_feed"); feedreader.Close(); feedowner.Release(error);
   AZOperatingTrailerCases();
   AZJournalOperatingLifecycleCases();
   string regions=two ? "\""+loaded.consumed_regions[0].region_id+"\",\""+loaded.consumed_regions[1].region_id+"\"" : "";
   return "\"ledger_restart\":{\"consumed\":["+regions+"]},\"fresh_original_structure\":{\"allowed\":"+(fresh ? "true" : "false")+
      "},\"competing_owner\":{\"acquired\":"+(competing ? "true" : "false")+"},\"full_state_roundtrip\":{\"equal\":"+(equal ? "true" : "false")+
      "},\"state_faults\":{\"passed\":"+(faults ? "true" : "false")+"},\"feed_handoff\":{\"passed\":"+(handoff && feedok && feedrestored ? "true" : "false")+"}";
}
#endif
