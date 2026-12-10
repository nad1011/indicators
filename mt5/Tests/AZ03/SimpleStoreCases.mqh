#ifndef AZ03_SIMPLE_STORE_CASES_MQH
#define AZ03_SIMPLE_STORE_CASES_MQH
#include "Simple/Store.mqh"
// These tests exercise production codecs and real isolated CommonFiles.
AZBinding AZSimpleFixtureBinding()
{ AZBinding b; b.server="simple-fixture-"+AZ03_RUN_NONCE; b.login="1"; b.magic="9911"; b.symbol="FIXTURE"; return b; }
AZSimpleState AZSimpleFixtureState()
{
   AZSimpleState s; s.binding=AZSimpleFixtureBinding(); s.profile_id="profile"; s.profile_version="1";
   s.engine.envelope.binding=s.binding; s.startup_cutoff=1700000000;
   s.engine.strategy.opening.windows[1].phase=3; s.engine.strategy.opening.windows[1].count=9;
   s.engine.liquidity.index=761; s.engine.ifvg.context_floor=622; s.engine.order_block.index=761;
   ArrayResize(s.engine.consumed_regions,1); s.engine.consumed_regions[0].region_id="used-region";
   s.engine.consumed_regions[0].structure_id="structure"; s.engine.consumed_regions[0].setup_id="setup";
   s.engine.consumed_regions[0].evidence_id="evidence"; s.engine.consumed_regions[0].low=99;
   s.engine.consumed_regions[0].high=101; s.engine.consumed_regions[0].entered=1700000000;
   ArrayResize(s.engine.intents,1); s.engine.intents[0].id="uncertain"; s.engine.intents[0].envelope.binding=s.binding;
   s.engine.intents[0].status="unknown"; s.engine.intents[0].requested_sl=99; s.engine.intents[0].requested_tp=103.25;
   s.engine.intents[0].plan.setup.envelope.binding=s.binding;
   ArrayResize(s.requests,1); s.requests[0].intent_id="uncertain"; s.requests[0].request.action=TRADE_ACTION_DEAL;
   s.requests[0].request.symbol=s.binding.symbol; s.requests[0].request.magic=9911;
   s.requests[0].request.volume=0.25; s.requests[0].request.sl=99; s.requests[0].request.tp=103.25;
   s.requests[0].request.type_filling=ORDER_FILLING_FOK; s.requests[0].request.comment="az03-intent";
   s.reconciliation_phase="unknown";
   return s;
}
class CAZSimpleInterruptedFile : public CAZSimpleFile
{
public:
   bool interrupt;
   CAZSimpleInterruptedFile() { interrupt=false; }
   virtual bool Replace(const string temporary,const string destination)
   { if(interrupt) return false; return CAZSimpleFile::Replace(temporary,destination); }
};
AZSimpleProfile AZSimpleFixtureProfile()
{
   AZSimpleProfile p; p.binding=AZSimpleFixtureBinding(); p.id="profile"; p.version="1";
   p.source_id="fixture-import"; p.source_digest="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
   p.created_utc=1699990000; p.expires_utc=1700100000;
   p.spec.envelope.binding=p.binding; p.spec.tick_size=0.01; p.spec.tick_value=1; p.spec.point=0.01;
   p.spec.contract_size=100; p.spec.volume_min=0.01; p.spec.volume_max=100; p.spec.volume_step=0.01; p.spec.digits=2;
   p.clock.envelope.binding=p.binding; p.clock.id="fixture-map"; p.clock.map_version="1";
   p.clock.verified=true; p.clock.evidence_id.present=true; p.clock.evidence_id.value="fixture-dated-map";
   ArrayResize(p.clock.rows,1); p.clock.rows[0].server_from=1699900000; p.clock.rows[0].server_until=1700200000;
   p.clock.rows[0].utc_from=1699892800; p.clock.rows[0].utc_until=1700192800; p.clock.rows[0].offset_seconds=7200;
   p.clock.rows[0].provenance="fixture historical evidence"; p.clock.rows[0].version="1";
   ArrayResize(p.clock.ny_rows,1); p.clock.ny_rows[0].utc_from=1699892800; p.clock.ny_rows[0].utc_until=1700192800;
   p.clock.ny_rows[0].offset_seconds=-18000; p.clock.ny_rows[0].provenance="fixture dated NY evidence"; p.clock.ny_rows[0].version="1";
   ArrayResize(p.economics,1); p.economics[0].symbol=p.binding.symbol; p.economics[0].id="actual-policy";
   p.economics[0].source_id="fixture-policy"; p.economics[0].spec=p.spec;
   p.economics[0].valid_from=1699990000; p.economics[0].valid_until=1700100000;
   p.economics[0].commission_per_lot=3.5; p.economics[0].future_swap_per_lot=2; p.economics[0].deviation_per_lot=1;
   p.be_policy.binding=p.binding; p.be_policy.id="original-be"; p.be_policy.source_id="fixture-be";
   p.be_policy.version="1"; p.be_policy.reserve_per_lot.present=true; p.be_policy.reserve_per_lot.value=6.5;
   p.anchor.envelope.binding=p.binding; p.anchor.id="genuine-imported-anchor"; p.anchor.coverage_id="fixture-complete";
   p.anchor.from_server=1699900000; p.anchor.until_server=1699900000; p.anchor.complete=true;
   p.anchor.synchronized=true; p.anchor.flat_at_start=true; p.anchor.opening_balance=100000;
   AZHistoryDigest(p.anchor,p.anchor.ledger_digest);
   p.calendar.binding=p.binding; p.calendar.id="calendar"; p.calendar.source_id="fixture-calendar";
   p.calendar.from_utc=1699990000; p.calendar.until_utc=1700100000;
   p.baseline.envelope.binding=p.binding; p.baseline.id="actual-flat-day"; p.baseline.day="2023-11-14";
   p.baseline.source_id="fixture-ledger"; p.baseline.method="flat_ledger"; p.baseline.history_id=p.anchor.id;
   p.baseline.ledger_digest=p.anchor.ledger_digest; p.baseline.verified=true; p.baseline.boundary_server=1699920000;
   p.baseline.valid_until_server=1700006400; p.baseline.starting_balance=100000; p.baseline.starting_equity=100000;
   p.baseline.current_ledger_balance=100000; p.baseline.daily_fraction=0.03; p.baseline.total_floor=90000; p.baseline.operational_buffer=200;
   return p;
}
bool AZSimpleAbsentRecordsRoundtrip(const AZBinding &binding)
{
   // NULL is native absence; an empty string is Python's explicit absence.
   // Both must retain their exact bytes without acquiring evidence or readiness.
   for(int variant=0;variant<2;variant++)
   {
      string absent=variant==0 ? NULL : ""; AZError e; uchar bytes[],again[]; string one,two;
      AZSimpleProfile p=AZSimpleFixtureProfile(),decoded;
      AZCalendarEvidence calendar; calendar.id=absent; calendar.source_id=absent;
      calendar.binding.server=absent; calendar.binding.login=absent; calendar.binding.magic=absent; calendar.binding.symbol=absent;
      AZDailyEvidence baseline; baseline.id=absent;
      p.calendar=calendar; p.baseline=baseline; p.utc_source_a=absent; p.utc_source_b=absent;
      if(!AZSimpleProfileEncode(p,bytes,e) || !AZSimpleProfileDecode(bytes,binding,decoded,e) ||
         decoded.calendar.id!=absent || decoded.calendar.source_id!=absent || decoded.baseline.id!=absent ||
         decoded.utc_source_a!=absent || decoded.utc_source_b!=absent ||
         !AZSimpleProfileEncode(decoded,again,e) || !AZBinaryDigest(bytes,one) || !AZBinaryDigest(again,two) || one!=two) return false;
      AZSimpleState s=AZSimpleFixtureState(),out; s.engine.controls.baseline=baseline;
      s.calendar=calendar; s.clock.id=absent; s.engine.feed.map_id=absent; s.utc_source_a=absent; s.utc_source_b=absent;
      if(!AZSimpleStateEncode(s,bytes,e) || !AZSimpleStateDecode(bytes,binding,out,e) ||
         out.clock.id!=absent || out.engine.feed.map_id!=absent || out.engine.controls.baseline.id!=absent ||
         out.calendar.id!=absent || out.utc_source_a!=absent || out.utc_source_b!=absent ||
         !AZSimpleStateEncode(out,again,e) || !AZBinaryDigest(bytes,one) || !AZBinaryDigest(again,two) || one!=two) return false;
      p.calendar.source_id="partial"; if(AZSimpleProfileEncode(p,bytes,e)) return false;
      p.calendar=calendar; p.calendar.from_utc=1; if(AZSimpleProfileEncode(p,bytes,e)) return false;
      p.calendar=calendar; p.calendar.binding.server="foreign"; if(AZSimpleProfileEncode(p,bytes,e)) return false;
      p.calendar=calendar; p.baseline.verified=true; if(AZSimpleProfileEncode(p,bytes,e)) return false;
      s.current_checked_utc=1; if(AZSimpleStateEncode(s,bytes,e)) return false; s.current_checked_utc=0;
      s.engine.feed.map_id="unpaired"; if(AZSimpleStateEncode(s,bytes,e)) return false; s.engine.feed.map_id=absent;
      AZSimpleProfile present=AZSimpleFixtureProfile(); s.clock=present.clock; s.clock.id=absent;
      if(AZSimpleStateEncode(s,bytes,e)) return false;
   }
   return true;
}
void AZSimpleStoreCases()
{
   AZError e; AZBinding b=AZSimpleFixtureBinding(); AZSimpleState s=AZSimpleFixtureState(),out;
   uchar bytes[],bad[];
   AZSimpleProfile profile=AZSimpleFixtureProfile(),decoded_profile;
   bool absent_sources=profile.utc_source_a=="" && profile.utc_source_b=="" && s.utc_source_a=="" && s.utc_source_b=="";
   Print("AZ03_SIMPLE_STORE_DIAGNOSTIC stage=absent_clock_sources ok=",absent_sources,
      " profile_a_null=",profile.utc_source_a==NULL," profile_b_null=",profile.utc_source_b==NULL,
      " profile_a_length=",StringLen(profile.utc_source_a)," profile_b_length=",StringLen(profile.utc_source_b));
   bool profile_valid=AZSimpleProfileValid(profile,b,e);
   Print("AZ03_SIMPLE_STORE_DIAGNOSTIC stage=profile_valid ok=",profile_valid," code=",e.code," message=",e.message);
   bool profile_encoded=AZSimpleProfileEncode(profile,bytes,e);
   Print("AZ03_SIMPLE_STORE_DIAGNOSTIC stage=profile_encode ok=",profile_encoded," bytes=",ArraySize(bytes)," code=",e.code," message=",e.message);
   bool profile_decoded=false;
   if(profile_encoded)
   {
      profile_decoded=AZSimpleProfileDecode(bytes,b,decoded_profile,e);
      Print("AZ03_SIMPLE_STORE_DIAGNOSTIC stage=profile_decode ok=",profile_decoded," code=",e.code," message=",e.message);
      if(!profile_decoded)
      {
         uchar diagnostic_payload[]; AZError diagnostic_error;
         bool unwrapped=AZSimpleUnwrap("az03-simple-profile",bytes,diagnostic_payload,diagnostic_error);
         Print("AZ03_SIMPLE_STORE_DIAGNOSTIC stage=profile_unwrap ok=",unwrapped," bytes=",ArraySize(diagnostic_payload),
            " code=",diagnostic_error.code," message=",diagnostic_error.message);
         if(unwrapped)
         {
            AZSimpleProfile diagnostic_profile; CAZBinaryIO diagnostic_io; diagnostic_io.Decode(diagnostic_payload);
            bool coded=AZSimpleProfileCode(diagnostic_io,diagnostic_profile);
            Print("AZ03_SIMPLE_STORE_DIAGNOSTIC stage=profile_code ok=",coded," position=",diagnostic_io.Position(),
               " end=",diagnostic_io.End()," good=",diagnostic_io.Good());
            if(coded && diagnostic_io.End())
            {
               bool decoded_valid=AZSimpleProfileValid(diagnostic_profile,b,diagnostic_error);
               Print("AZ03_SIMPLE_STORE_DIAGNOSTIC stage=decoded_profile_valid ok=",decoded_valid,
                  " code=",diagnostic_error.code," message=",diagnostic_error.message);
            }
         }
      }
   }
   AZAssert(absent_sources && profile_valid && profile_decoded && ArraySize(decoded_profile.economics)==1 && ArraySize(decoded_profile.clock.rows)==1 &&
      decoded_profile.economics[0].commission_per_lot==3.5 && decoded_profile.be_policy.reserve_per_lot.value==6.5 &&
      decoded_profile.anchor.ledger_digest==profile.anchor.ledger_digest && decoded_profile.clock.rows[0].offset_seconds==7200 &&
      decoded_profile.baseline.method=="flat_ledger" && decoded_profile.baseline.starting_equity==100000,
      "simple_profile_retains_policies_anchor_map");
   // Preserve the first failed assertion; no dependent corruption fixture can
   // index bytes which the failed encoder never produced.
   if(!profile_decoded) return;
   AZSimpleProfile unchanged=decoded_profile; ArrayCopy(bad,bytes); ArrayResize(bad,ArraySize(bytes)+1);
   AZAssert(!AZSimpleProfileDecode(bad,b,decoded_profile,e) && decoded_profile.id==unchanged.id,"simple_profile_trailing_preserves_output");
   ArrayCopy(bad,bytes); bad[4+StringLen("az03-simple-profile")]=2;
   AZAssert(!AZSimpleProfileDecode(bad,b,decoded_profile,e),"simple_profile_schema_refused");
   profile.baseline.method="invented"; AZAssert(!AZSimpleProfileEncode(profile,bytes,e),"simple_invented_baseline_refused");
   profile=AZSimpleFixtureProfile();
   AZCalendarEvidence unavailable; unavailable.binding=b; profile.calendar=unavailable; profile.calendar_checked_utc=0;
   Print("AZ03_SIMPLE_STORE_DIAGNOSTIC stage=missing_calendar valid=",AZSimpleCalendarValid(profile.calendar,0,b),
      " id_null=",profile.calendar.id==NULL," id_empty=",profile.calendar.id=="",
      " source_null=",profile.calendar.source_id==NULL," source_empty=",profile.calendar.source_id=="");
   bool unavailable_encoded=AZSimpleProfileEncode(profile,bytes,e);
   Print("AZ03_SIMPLE_STORE_DIAGNOSTIC stage=missing_calendar_encode ok=",unavailable_encoded," code=",e.code," message=",e.message);
   bool unavailable_decoded=false;
   if(unavailable_encoded) unavailable_decoded=AZSimpleProfileDecode(bytes,b,decoded_profile,e);
   Print("AZ03_SIMPLE_STORE_DIAGNOSTIC stage=missing_calendar_decode attempted=",unavailable_encoded,
      " ok=",unavailable_decoded," code=",e.code," message=",e.message);
   AZAssert(unavailable_decoded && decoded_profile.calendar.id==unavailable.id &&
      AZSimpleAbsentRecordsRoundtrip(b),"simple_missing_calendar_loadable_for_refresh");
   profile.calendar.source_id="partial";
   AZAssert(!AZSimpleProfileEncode(profile,bytes,e),"simple_partial_calendar_refused");
   profile=AZSimpleFixtureProfile();
   profile.economics[0].source_id=""; AZAssert(!AZSimpleProfileEncode(profile,bytes,e),"simple_missing_policy_provenance_refused");
   profile=AZSimpleFixtureProfile(); profile.clock.rows[0].utc_from++;
   AZAssert(!AZSimpleProfileEncode(profile,bytes,e),"simple_conflicting_clock_refused");
   profile=AZSimpleFixtureProfile(); profile.calendar_checked_utc=1699999999;
   s.clock=profile.clock; s.calendar=profile.calendar; s.calendar_checked_utc=1699999999;
   s.current_checked_server=1700000000; s.current_checked_utc=1699992800; s.current_expires_server=1700000300;
   s.current_offset_seconds=7200; s.utc_source_a="fixture-a"; s.utc_source_b="fixture-b";
   bool state_valid=AZSimpleStateValid(s,b,e);
   Print("AZ03_SIMPLE_STORE_DIAGNOSTIC stage=state_valid ok=",state_valid," code=",e.code," message=",e.message);
   Print("AZ03_SIMPLE_STORE_DIAGNOSTIC stage=state_absent_fields baseline_valid=",AZSimpleBaselineValid(s.engine.controls.baseline,b),
      " baseline_id_null=",s.engine.controls.baseline.id==NULL," clock_id_null=",s.clock.id==NULL,
      " feed_map_null=",s.engine.feed.map_id==NULL," calendar_valid=",AZSimpleCalendarValid(s.calendar,s.calendar_checked_utc,b));
   bool state_encoded=AZSimpleStateEncode(s,bytes,e);
   Print("AZ03_SIMPLE_STORE_DIAGNOSTIC stage=state_encode ok=",state_encoded," bytes=",ArraySize(bytes)," code=",e.code," message=",e.message);
   bool state_decoded=false;
   if(state_encoded)
   {
      state_decoded=AZSimpleStateDecode(bytes,b,out,e);
      Print("AZ03_SIMPLE_STORE_DIAGNOSTIC stage=state_decode ok=",state_decoded," code=",e.code," message=",e.message);
      if(!state_decoded)
      {
         uchar diagnostic_payload[]; AZError diagnostic_error;
         bool unwrapped=AZSimpleUnwrap("az03-simple-state",bytes,diagnostic_payload,diagnostic_error);
         Print("AZ03_SIMPLE_STORE_DIAGNOSTIC stage=state_unwrap ok=",unwrapped," bytes=",ArraySize(diagnostic_payload),
            " code=",diagnostic_error.code," message=",diagnostic_error.message);
         if(unwrapped)
         {
            AZSimpleState diagnostic_state; CAZBinaryIO diagnostic_io; diagnostic_io.Decode(diagnostic_payload);
            bool coded=AZSimpleStateCode(diagnostic_io,diagnostic_state);
            Print("AZ03_SIMPLE_STORE_DIAGNOSTIC stage=state_code ok=",coded," position=",diagnostic_io.Position(),
               " end=",diagnostic_io.End()," good=",diagnostic_io.Good());
         }
      }
   }
   AZAssert(state_decoded,"simple_state_roundtrip");
   if(!state_decoded) return;
   AZAssert(out.clock.id=="fixture-map" && out.calendar.id=="calendar" && out.calendar_checked_utc==1699999999 &&
      out.current_checked_server==1700000000 && out.current_checked_utc==1699992800 && out.current_expires_server==1700000300 &&
      out.current_offset_seconds==7200 && out.utc_source_a=="fixture-a" && out.utc_source_b=="fixture-b","simple_atomic_cache_roundtrip");
   AZAssert(out.engine.strategy.opening.windows[1].phase==3 && out.engine.strategy.opening.windows[1].count==9 &&
      out.engine.liquidity.index==761 && out.engine.ifvg.context_floor==622 && out.engine.order_block.index==761,
      "simple_state_retains_consumed_lifecycle");
   AZAssert(out.engine.consumed_regions[0].region_id=="used-region" && out.engine.intents[0].status=="unknown" &&
      out.requests[0].request.comment=="az03-intent" && out.requests[0].request.volume==0.25 &&
      out.requests[0].request.tp==103.25 && out.startup_cutoff==1700000000,"simple_state_retains_intent_request_region");
   s.engine.controls.requested_mode="Live"; s.engine.controls.pause_entries=false;
   AZAssert(AZSimpleStateEncode(s,bytes,e) && AZSimpleStateDecode(bytes,b,out,e) && out.engine.controls.requested_mode=="Observe",
      "simple_state_never_restores_entry_authority");
   AZBinding wrong=b; wrong.login="2";
   AZAssert(!AZSimpleStateDecode(bytes,wrong,out,e),"simple_wrong_binding_refused");
   ArrayCopy(bad,bytes); bad[ArraySize(bad)-1]^=1;
   AZAssert(!AZSimpleStateDecode(bad,b,out,e),"simple_checksum_refused");
   ArrayCopy(bad,bytes); ArrayResize(bad,ArraySize(bytes)-1);
   AZAssert(!AZSimpleStateDecode(bad,b,out,e),"simple_truncation_refused");
   ArrayCopy(bad,bytes); ArrayResize(bad,ArraySize(bytes)+1); bad[ArraySize(bytes)]=0;
   AZAssert(!AZSimpleStateDecode(bad,b,out,e),"simple_trailing_refused");
   ArrayCopy(bad,bytes); bad[4]^=1;
   AZAssert(!AZSimpleStateDecode(bad,b,out,e),"simple_schema_tag_refused");
   ArrayCopy(bad,bytes); bad[4+StringLen("az03-simple-state")]=2;
   AZAssert(!AZSimpleStateDecode(bad,b,out,e),"simple_schema_version_refused");
   ArrayResize(s.pending_m5,255); ArrayResize(s.pending_h1,127);
   for(int i=0;i<255;i++) { s.pending_m5[i].envelope.binding=b; s.pending_m5[i].id="m"+IntegerToString(i); s.pending_m5[i].server_open=300*(i+1); s.pending_m5[i].server_close=300*(i+2); }
   for(int i=0;i<127;i++) { s.pending_h1[i].envelope.binding=b; s.pending_h1[i].id="h"+IntegerToString(i); s.pending_h1[i].server_open=3600*(i+1); s.pending_h1[i].server_close=3600*(i+2); }
   s.m5_cursor=93; s.h1_cursor=12;
   AZAssert(AZSimpleStateEncode(s,bytes,e) && AZSimpleStateDecode(bytes,b,out,e) && ArraySize(out.pending_m5)==255 &&
      ArraySize(out.pending_h1)==127 && out.m5_cursor==93 && out.h1_cursor==12,"simple_full_emitted_batch_survives");
   ArrayResize(s.pending_m5,256); AZAssert(!AZSimpleStateEncode(s,bytes,e),"simple_oversized_batch_refused");
   s=AZSimpleFixtureState(); ArrayResize(s.engine.attempts,4096);
   for(int i=0;i<4096;i++)
   { s.engine.attempts[i].id=StringFormat("attempt-%04d",4095-i); s.engine.attempts[i].setup_id="setup-"+IntegerToString(i); }
   AZAssert(AZSimpleAttemptIDsUnique(s.engine.attempts,e),"simple_large_reordered_attempts_unique");
   bool ordered=AZSimpleStateEncode(s,bytes,e) && AZSimpleStateDecode(bytes,b,out,e) && ArraySize(out.engine.attempts)==4096;
   for(int i=0;i<4096 && ordered;i++) if(out.engine.attempts[i].id!=StringFormat("attempt-%04d",4095-i) ||
      out.engine.attempts[i].setup_id!="setup-"+IntegerToString(i)) ordered=false;
   AZAssert(ordered,"simple_sorted_validation_preserves_original_attempt_order");
   s.engine.attempts[3072].id=s.engine.attempts[17].id;
   AZAssert(!AZSimpleAttemptIDsUnique(s.engine.attempts,e) && e.code=="simple_state_attempt" &&
      !AZSimpleStateEncode(s,bytes,e),"simple_nonadjacent_duplicate_attempt_refused");
   s=AZSimpleFixtureState(); string root="AZ03-T/"+AZ03_RUN_NONCE+"/",home;
   AZAssert(AZStorageDirectory(root,b,home,e),"simple_fixture_namespace");
   int marker=FileOpen(home+"owner.bin",FILE_BIN|FILE_COMMON|FILE_WRITE); if(marker!=INVALID_HANDLE) { FileWriteInteger(marker,71); FileClose(marker); }
   CAZSimpleInterruptedFile file; CAZSimpleStore store(GetPointer(file)),second;
   AZAssert(store.SetRoot(root,e) && second.SetRoot(root,e) && store.Acquire(b,e),"simple_owner_acquire");
   AZAssert(!second.Acquire(b,e),"simple_second_owner_refused");
   bool found=true; AZAssert(store.Load(out,found,e) && !found,"simple_missing_distinct");
   AZAssert(store.Save(s,e) && s.generation==1,"simple_first_commit");
   uchar committed[]; AZAssert(AZSimpleStateEncode(s,committed,e),"simple_committed_bytes_retained_for_fault_fixture");
   AZSimpleState stale=s; stale.generation=0;
   AZAssert(!store.Save(stale,e),"simple_generation_rollback_refused");
   file.interrupt=true; s.startup_cutoff++;
   AZAssert(!store.Save(s,e) && s.generation==1,"simple_interrupted_replace_refused");
   AZSimpleState tampered=s; uchar changed[];
   AZAssert(AZSimpleStateEncode(tampered,changed,e) && file.Write(store.Directory()+"state.bin",changed),"simple_same_generation_tamper_fixture_written");
   AZAssert(!store.Load(out,found,e) && found && e.code=="simple_generation","simple_failed_save_recovery_rejects_same_generation_tamper");
   AZAssert(!store.Save(s,e),"simple_failed_save_tamper_poisoned");
   AZAssert(file.Write(store.Directory()+"state.bin",committed),"simple_fixture_restores_original_commit");
   store.Release(); AZAssert(store.Acquire(b,e) && store.Load(out,found,e) && found && out.generation==1 &&
      out.startup_cutoff==1700000000,"simple_interrupted_replace_keeps_commit");
   string state_path=store.Directory()+"state.bin"; store.Release();
   int corrupt=FileOpen(state_path,FILE_BIN|FILE_COMMON|FILE_WRITE); if(corrupt!=INVALID_HANDLE) { FileWriteInteger(corrupt,7); FileClose(corrupt); }
   AZAssert(store.Acquire(b,e) && !store.Load(out,found,e) && found,"simple_corrupt_not_missing");
   AZAssert(!store.Save(s,e),"simple_corrupt_cannot_reset"); store.Release();
   AZAssert(store.Acquire(b,e) && !store.LoadProfile("../state.bin",profile,e),"simple_profile_path_traversal_refused"); store.Release();
   AZSimpleStatus status; AZAssert(!status.entries_enabled,"simple_status_default_disabled");
}
#endif
