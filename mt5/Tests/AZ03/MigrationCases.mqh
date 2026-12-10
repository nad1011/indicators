//+------------------------------------------------------------------+
//| MigrationCases.mqh — Task 14 native cases, fix round              |
//| Executed by the guarded MetaEditor runner in the Windows lane     |
//| (scripts/test_az03_mql5.ps1 -Suite migration); the harness        |
//| dispatches this function under AZ03_MIGRATION_SUITE. Exactly      |
//| 27 AZAssert calls run here, one per native case MIG-01..MIG-27.   |
//| The twenty-eighth case is Python-only (wrong account/build/map   |
//| in the Python verifier) and is deliberately NOT a native          |
//| assertion and NOT counted here; it is documented in the Task 14   |
//| fix-round report, not listed as a native case in this file.       |
//| Import/commit actions are explicit Panel actions (Panel.mqh)     |
//| confirmed in MT5; no script commits, no Live is granted by any    |
//| case here. Each case uses its own bound directory (distinct       |
//| magic), except MIG-23..MIG-27, which are one commit chain:       |
//| commit, restart republication, changed-identity refusal, and     |
//| journal-suffix proof must share one journal and one receipt.     |
//+------------------------------------------------------------------+
#ifndef AZ03_MIGRATION_CASES_MQH
#define AZ03_MIGRATION_CASES_MQH
#include "Migration.mqh"
#include "Journal.mqh"
#include "Clock.mqh"
string AZMigration64(const string ch)
{
   string s="";
   for(int i=0;i<64;i++) s+=ch;
   return s;
}
string AZMigrationRoot() { return "AZ03-Test/"+AZ03_RUN_NONCE+"/"; }
AZBinding AZMigrationBinding(const string magic)
{
   AZBinding b; b.server="fixture-"+AZ03_RUN_NONCE; b.login="1"; b.symbol="AZ03-FIXTURE"; b.magic=magic; return b;
}
bool AZMigrationDir(const AZBinding &b,string &dir,AZError &error)
{
   return AZStorageDirectory(AZMigrationRoot(),b,dir,error);
}
AZState AZMigrationFresh(const AZBinding &b,const string mode="Observe")
{
   AZState s; s.envelope.binding=b; s.id="migration-case"; s.controls.requested_mode=mode; return s;
}
bool AZMigrationUnchanged(const AZState &s)
{
   return s.migration.phase=="" && ArraySize(s.consumed_regions)==0 && ArraySize(s.attempts)==0 &&
      s.migration.imported_sequence==0 && s.migration.commit_sequence==0;
}
// Typed projection bytes in the exact AZMigrationDecodeProjection order:
// version, binding, source identity, consumed rows, attempt rows,
// last-close tail. No ID is rewritten.
bool AZMigrationProjection(const AZBinding &b,const string home,const string ref,const string archive,
   const string version,const bool dup,const string attempt_status,const bool tail_present,const bool trailing,
   uchar &bytes[],AZError &error)
{
   string srv=b.server,log=b.login,sym=b.symbol,mag=b.magic;
   long entered=(long)D'2026.01.06 02:00'; string utc;
   if(!AZUTCText(entered,utc,error)) return false;
   CAZBinaryIO io;
   string ver=version,hm=home,rf=ref,ar=archive;
   if(!io.Text(ver) || !io.Text(srv) || !io.Text(log) || !io.Text(sym) || !io.Text(mag) ||
      !io.Text(hm) || !io.Text(rf) || !io.Text(ar)) return false;
   int n_consumed=dup ? 2 : 1;
   if(!io.Int(n_consumed)) return false;
   for(int i=0;i<n_consumed;i++)
   {
      string region="legacy-region-1",setup="legacy-setup-1",evidence="legacy-evidence-1",structure="legacy-structure-1";
      bool was_null=false; double low=100.0,high=101.0; long ent=entered; string u=utc;
      if(!io.Text(region) || !io.Text(setup) || !io.Text(evidence) || !io.Text(structure) ||
         !io.Bool(was_null) || !io.Double(low) || !io.Double(high) || !io.Long(ent) || !io.Text(u)) return false;
   }
   int n_attempts=1;
   if(!io.Int(n_attempts)) return false;
   {
      string aid="legacy-attempt-1",asetup="legacy-setup-1",aempty="",astatus=attempt_status;
      if(!io.Text(aid) || !io.Text(asetup) || !io.Text(aempty) || !io.Text(astatus)) return false;
   }
   bool present=tail_present; string original=tail_present ? "{\"last_close\":true}" : "null";
   string utc_text=tail_present ? utc : ""; long utc_long=tail_present ? entered : 0;
   long server_long=tail_present ? entered : 0;
   string clock_id=tail_present ? "clock-map-1" : ""; string clock_hash=tail_present ? AZMigration64("c") : "";
   if(!io.Bool(present) || !io.Text(original) || !io.Text(utc_text) || !io.Long(utc_long) ||
      !io.Long(server_long) || !io.Text(clock_id) || !io.Text(clock_hash)) return false;
   if(trailing) { int extra=1; if(!io.Int(extra)) return false; }
   return io.Good() && io.Bytes(bytes);
}
// Stages artifact + projection + staged marker into dir, in that order
// (marker last, as the guard does). Empty override strings mean "use the
// real digest / default value". halt_mode: 0 absent, 1 empty, 2 compact
// "stop", 3 spaced "stop".
bool AZMigrationStage(const string dir,const AZBinding &marker_binding,const string schema,const string state_val,
   const string mode_val,const int halt_mode,const string home_override,const string proj_version,
   const AZBinding &proj_binding,const string proj_home,const string proj_ref,const string proj_archive,
   const bool dup,const string attempt_status,const bool tail_present,const bool trailing,
   const string artifact_override,const string proj_override,AZError &error,const string extra="")
{
   FolderCreate(dir,FILE_COMMON);
   uchar artifact[]; string art_text="az03-migration-artifact-v1";
   StringToCharArray(art_text,artifact,0,WHOLE_ARRAY,CP_UTF8);
   if(ArraySize(artifact)>0) ArrayResize(artifact,ArraySize(artifact)-1);
   if(!AZMigrationWriteBytes(dir+"migration.artifact.json",artifact,error)) return false;
   string art_hash; if(!AZBinaryDigest(artifact,art_hash)) return AZFail(error,"migration_hash","artifact digest failed");
   uchar proj[];
   if(!AZMigrationProjection(proj_binding,proj_home,proj_ref,proj_archive,proj_version,dup,attempt_status,tail_present,trailing,proj,error)) return false;
   if(!AZMigrationWriteBytes(dir+"migration.projection.bin",proj,error)) return false;
   string proj_hash; if(!AZBinaryDigest(proj,proj_hash)) return AZFail(error,"migration_hash","projection digest failed");
   string home=StringLen(home_override)>0 ? home_override : "legacy-home";
   string art=StringLen(artifact_override)>0 ? artifact_override : art_hash;
   string prj=StringLen(proj_override)>0 ? proj_override : proj_hash;
   string marker="{\"schema\":"+AZJsonString(schema)+",\"state\":"+AZJsonString(state_val)+
      ",\"binding\":{\"server\":"+AZJsonString(marker_binding.server)+",\"login\":"+AZJsonString(marker_binding.login)+
      ",\"symbol\":"+AZJsonString(marker_binding.symbol)+",\"magic\":"+AZJsonString(marker_binding.magic)+
      "},\"artifact_hash\":"+AZJsonString(art)+",\"projection_sha256\":"+AZJsonString(prj)+
      ",\"source_home\":"+AZJsonString(home)+",\"reference_sha256\":"+AZJsonString(proj_ref)+
      ",\"source_archive_sha256\":"+AZJsonString(proj_archive)+",\"mode\":"+AZJsonString(mode_val);
   if(halt_mode==1) marker+=",\"halt\":\"\"";
   else if(halt_mode==2) marker+=",\"halt\":\"stop\"";
   else if(halt_mode==3) marker+=",\"halt\": \"stop\"";
   if(StringLen(extra)>0) marker+=extra;
   marker+="}";
   return AZMigrationWriteText(dir+"migration.staged.json",marker,error);
}
bool AZMigrationStageValid(const string dir,const AZBinding &b,AZError &error)
{
   return AZMigrationStage(dir,b,"az03.migration.v1","staged","Observe",0,"","az03-migration-projection-v1",
      b,"legacy-home",AZMigration64("2"),AZMigration64("3"),false,"legacy_recorded",false,false,"","",error);
}
bool AZMigrationBytesEqual(const uchar &a[],const uchar &b[])
{
   if(ArraySize(a)!=ArraySize(b)) return false;
   for(int i=0;i<ArraySize(a);i++) if(a[i]!=b[i]) return false;
   return true;
}
string AZMigrationCases()
{
   AZError error;
   string parsed_home="",windows_home="C:\\Users\\Trader\\AZ03";
   AZAssert(AZMigrationJsonText("{\"source_home\":"+AZJsonString(windows_home)+"}","source_home",parsed_home,error) && parsed_home==windows_home,
      "migration_json_windows_path_unescaped");
   string parsed_state="";
   AZAssert(AZMigrationJsonText("{\"audit\":{\"state\":\"staged\"},\"state\":\"prepared\"}","state",parsed_state,error) && parsed_state=="prepared",
      "migration_json_nested_decoy_cannot_override_root");
   AZAssert(!AZMigrationJsonText("{\"state\":\"staged\",\"state\":\"prepared\"}","state",parsed_state,error),
      "migration_json_duplicate_key_refused");
   string quoted="source\"name";
   AZAssert(AZMigrationJsonText("{\"source_home\":"+AZJsonString(quoted)+"}","source_home",parsed_home,error) && parsed_home==quoted,
      "migration_json_escaped_quote_roundtrip");
   long parsed_sequence=0;
   AZAssert(!AZMigrationJsonLong("{\"commit_sequence\":3.5}","commit_sequence",parsed_sequence,error),
      "migration_json_fractional_sequence_refused");
   // Chain state for MIG-23..MIG-27 (one journal, one receipt).
   AZBinding chain_binding=AZMigrationBinding("9801");
   string chain_dir=""; AZState chain_next; uchar chain_checkpoint[];
   // MIG-01: journal at sequence 1, import anticipates sequence 2, and
   // the committed record's sequence equals imported_sequence (I2).
   bool mig01=false;
   {
      AZBinding b=AZMigrationBinding("9800"); string dir="";
      CAZOwnership owner; CAZJournal journal;
      AZState state=AZMigrationFresh(b);
      bool ok=AZMigrationDir(b,dir,error) && owner.Configure(AZMigrationRoot(),error) && owner.Acquire(b,error) &&
         journal.Configure(AZMigrationRoot(),b,GetPointer(owner),error) && journal.Create(state,error) &&
         journal.Sequence()==1 && AZMigrationStageValid(dir,b,error) && AZImportMigration(dir,state,error);
      bool imported=false;
      if(ok) imported=state.migration.phase=="imported_observe" && ArraySize(state.consumed_regions)==1 &&
         state.consumed_regions[0].region_id=="legacy-region-1" && ArraySize(state.attempts)==1 &&
         state.migration.imported_sequence==2 && state.migration.import_generation==owner.Generation() &&
         state.migration.commit_sequence==0 && state.migration.commit_generation==0;
      bool committed=false; AZState disk;
      if(imported)
      {
         AZState next=state;
         committed=journal.Commit(next,error);
         if(committed) { journal.Stamp(next); state=next; }
      }
      bool reloaded=false;
      if(committed)
      {
         journal.Close(); CAZJournal reader;
         reloaded=reader.Configure(AZMigrationRoot(),b,GetPointer(owner),error) && reader.Load(disk,error) &&
            disk.journal.sequence==2 && disk.migration.imported_sequence==2 &&
            disk.migration.phase=="imported_observe";
         reader.Close();
      }
      journal.Close(); owner.Release(error);
      mig01=imported && committed && reloaded;
   }
   AZAssert(mig01,"migration_01_import_anticipates_next_journal_sequence");
   // MIG-02: missing staged marker -> false, state unchanged.
   bool mig02=false;
   {
      AZBinding b=AZMigrationBinding("9810"); string dir="";
      AZState state=AZMigrationFresh(b);
      mig02=AZMigrationDir(b,dir,error) && !AZImportMigration(dir,state,error) && AZMigrationUnchanged(state);
   }
   AZAssert(mig02,"migration_02_missing_staged_marker_refused");
   // MIG-03 (I1): wrong schema, with the correct schema string embedded
   // in source_home only -> false, state unchanged.
   bool mig03=false;
   {
      AZBinding b=AZMigrationBinding("9811"); string dir="";
      AZState state=AZMigrationFresh(b);
      mig03=AZMigrationDir(b,dir,error) &&
         AZMigrationStage(dir,b,"other-schema","staged","Observe",0,"home-az03.migration.v1-embedded",
            "az03-migration-projection-v1",b,"legacy-home",AZMigration64("2"),AZMigration64("3"),
            false,"legacy_recorded",false,false,"","",error) &&
         !AZImportMigration(dir,state,error) && AZMigrationUnchanged(state);
   }
   AZAssert(mig03,"migration_03_wrong_schema_with_embedded_schema_string_refused");
   // MIG-04 (I1): state "prepared", with a quoted "staged" value in an
   // unrelated extra field only -> false, state unchanged. The old
   // substring gate searched for "\"staged\"" anywhere and passed
   // this marker; the exact state-field gate refuses it.
   bool mig04=false;
   {
      AZBinding b=AZMigrationBinding("9812"); string dir="";
      AZState state=AZMigrationFresh(b);
      mig04=AZMigrationDir(b,dir,error) &&
         AZMigrationStage(dir,b,"az03.migration.v1","prepared","Observe",0,"","az03-migration-projection-v1",
            b,"legacy-home",AZMigration64("2"),AZMigration64("3"),
            false,"legacy_recorded",false,false,"","",error,",\"note\":\"staged\"") &&
         !AZImportMigration(dir,state,error) && AZMigrationUnchanged(state);
   }
   AZAssert(mig04,"migration_04_wrong_state_with_embedded_staged_string_refused");
   // MIG-05: halt FILE present -> false, state unchanged.
   bool mig05=false;
   {
      AZBinding b=AZMigrationBinding("9813"); string dir="";
      AZState state=AZMigrationFresh(b);
      mig05=AZMigrationDir(b,dir,error) && AZMigrationStageValid(dir,b,error) &&
         AZMigrationWriteText(dir+"migration.halt","halted",error) &&
         !AZImportMigration(dir,state,error) && AZMigrationUnchanged(state);
   }
   AZAssert(mig05,"migration_05_halt_file_refused");
   // MIG-06 (B2): compact halt "stop" refused, spaced halt "stop"
   // refused, empty halt allowed (import succeeds).
   bool mig06=false;
   {
      AZBinding a=AZMigrationBinding("9814"); string da="";
      AZState sa=AZMigrationFresh(a);
      bool compact=AZMigrationDir(a,da,error) &&
         AZMigrationStage(da,a,"az03.migration.v1","staged","Observe",2,"","az03-migration-projection-v1",
            a,"legacy-home",AZMigration64("2"),AZMigration64("3"),false,"legacy_recorded",false,false,"","",error) &&
         !AZImportMigration(da,sa,error) && AZMigrationUnchanged(sa);
      AZBinding c=AZMigrationBinding("9815"); string dc="";
      AZState sc=AZMigrationFresh(c);
      bool spaced=AZMigrationDir(c,dc,error) &&
         AZMigrationStage(dc,c,"az03.migration.v1","staged","Observe",3,"","az03-migration-projection-v1",
            c,"legacy-home",AZMigration64("2"),AZMigration64("3"),false,"legacy_recorded",false,false,"","",error) &&
         !AZImportMigration(dc,sc,error) && AZMigrationUnchanged(sc);
      AZBinding e=AZMigrationBinding("9816"); string de="";
      AZState se=AZMigrationFresh(e);
      bool empty=AZMigrationDir(e,de,error) &&
         AZMigrationStage(de,e,"az03.migration.v1","staged","Observe",1,"","az03-migration-projection-v1",
            e,"legacy-home",AZMigration64("2"),AZMigration64("3"),false,"legacy_recorded",false,false,"","",error) &&
         AZImportMigration(de,se,error) && se.migration.phase=="imported_observe";
      mig06=compact && spaced && empty;
   }
   AZAssert(mig06,"migration_06_halt_field_nonempty_refused_empty_allowed");
   // MIG-07: staged binding differs from native binding -> false.
   bool mig07=false;
   {
      AZBinding b=AZMigrationBinding("9817"); AZBinding other=AZMigrationBinding("9818"); string dir="";
      AZState state=AZMigrationFresh(b);
      mig07=AZMigrationDir(b,dir,error) &&
         AZMigrationStage(dir,other,"az03.migration.v1","staged","Observe",0,"","az03-migration-projection-v1",
            other,"legacy-home",AZMigration64("2"),AZMigration64("3"),false,"legacy_recorded",false,false,"","",error) &&
         !AZImportMigration(dir,state,error) && AZMigrationUnchanged(state);
   }
   AZAssert(mig07,"migration_07_staged_binding_mismatch_refused");
   // MIG-08: staged artifact SHA256 changed -> false.
   bool mig08=false;
   {
      AZBinding b=AZMigrationBinding("9819"); string dir="";
      AZState state=AZMigrationFresh(b);
      mig08=AZMigrationDir(b,dir,error) &&
         AZMigrationStage(dir,b,"az03.migration.v1","staged","Observe",0,"","az03-migration-projection-v1",
            b,"legacy-home",AZMigration64("2"),AZMigration64("3"),false,"legacy_recorded",false,false,AZMigration64("0"),"",error) &&
         !AZImportMigration(dir,state,error) && AZMigrationUnchanged(state);
   }
   AZAssert(mig08,"migration_08_artifact_hash_changed_refused");
   // MIG-09: staged projection SHA256 changed -> false.
   bool mig09=false;
   {
      AZBinding b=AZMigrationBinding("9820"); string dir="";
      AZState state=AZMigrationFresh(b);
      mig09=AZMigrationDir(b,dir,error) &&
         AZMigrationStage(dir,b,"az03.migration.v1","staged","Observe",0,"","az03-migration-projection-v1",
            b,"legacy-home",AZMigration64("2"),AZMigration64("3"),false,"legacy_recorded",false,false,"",AZMigration64("0"),error) &&
         !AZImportMigration(dir,state,error) && AZMigrationUnchanged(state);
   }
   AZAssert(mig09,"migration_09_projection_hash_changed_refused");
   // MIG-10: projection version wrong -> false.
   bool mig10=false;
   {
      AZBinding b=AZMigrationBinding("9821"); string dir="";
      AZState state=AZMigrationFresh(b);
      mig10=AZMigrationDir(b,dir,error) &&
         AZMigrationStage(dir,b,"az03.migration.v1","staged","Observe",0,"","other-projection-v1",
            b,"legacy-home",AZMigration64("2"),AZMigration64("3"),false,"legacy_recorded",false,false,"","",error) &&
         !AZImportMigration(dir,state,error) && AZMigrationUnchanged(state);
   }
   AZAssert(mig10,"migration_10_projection_version_refused");
   // MIG-11: projection binding differs from staged marker -> false.
   bool mig11=false;
   {
      AZBinding b=AZMigrationBinding("9822"); AZBinding other=AZMigrationBinding("9823"); string dir="";
      AZState state=AZMigrationFresh(b);
      mig11=AZMigrationDir(b,dir,error) &&
         AZMigrationStage(dir,b,"az03.migration.v1","staged","Observe",0,"","az03-migration-projection-v1",
            other,"legacy-home",AZMigration64("2"),AZMigration64("3"),false,"legacy_recorded",false,false,"","",error) &&
         !AZImportMigration(dir,state,error) && AZMigrationUnchanged(state);
   }
   AZAssert(mig11,"migration_11_projection_binding_mismatch_refused");
   // MIG-12: duplicate consumed region ID in projection -> false.
   bool mig12=false;
   {
      AZBinding b=AZMigrationBinding("9824"); string dir="";
      AZState state=AZMigrationFresh(b);
      mig12=AZMigrationDir(b,dir,error) &&
         AZMigrationStage(dir,b,"az03.migration.v1","staged","Observe",0,"","az03-migration-projection-v1",
            b,"legacy-home",AZMigration64("2"),AZMigration64("3"),true,"legacy_recorded",false,false,"","",error) &&
         !AZImportMigration(dir,state,error) && AZMigrationUnchanged(state);
   }
   AZAssert(mig12,"migration_12_duplicate_consumed_region_refused");
   // MIG-13: attempt status not legacy_recorded -> false.
   bool mig13=false;
   {
      AZBinding b=AZMigrationBinding("9825"); string dir="";
      AZState state=AZMigrationFresh(b);
      mig13=AZMigrationDir(b,dir,error) &&
         AZMigrationStage(dir,b,"az03.migration.v1","staged","Observe",0,"","az03-migration-projection-v1",
            b,"legacy-home",AZMigration64("2"),AZMigration64("3"),false,"recorded",false,false,"","",error) &&
         !AZImportMigration(dir,state,error) && AZMigrationUnchanged(state);
   }
   AZAssert(mig13,"migration_13_nonlegacy_attempt_status_refused");
   // MIG-14: absent last-close tail exact -> import true, absent fields exact.
   bool mig14=false;
   {
      AZBinding b=AZMigrationBinding("9826"); string dir="";
      AZState state=AZMigrationFresh(b);
      mig14=AZMigrationDir(b,dir,error) && AZMigrationStageValid(dir,b,error) &&
         AZImportMigration(dir,state,error) && state.migration.phase=="imported_observe" &&
         !state.migration.has_last_close && state.migration.original_last_close_json=="null" &&
         state.migration.last_close_utc_text=="" && state.migration.last_close_utc==0 &&
         state.migration.last_close_server==0 && state.migration.clock_map_id=="" &&
         state.migration.clock_map_hash=="";
   }
   AZAssert(mig14,"migration_14_absent_last_close_exact");
   // MIG-15: present last-close tail preserved exactly.
   bool mig15=false;
   {
      AZBinding b=AZMigrationBinding("9827"); string dir="";
      AZState state=AZMigrationFresh(b); long entered=(long)D'2026.01.06 02:00'; string utc="";
      mig15=AZMigrationDir(b,dir,error) && AZUTCText(entered,utc,error) &&
         AZMigrationStage(dir,b,"az03.migration.v1","staged","Observe",0,"","az03-migration-projection-v1",
            b,"legacy-home",AZMigration64("2"),AZMigration64("3"),false,"legacy_recorded",true,false,"","",error) &&
         AZImportMigration(dir,state,error) && state.migration.has_last_close &&
         state.migration.original_last_close_json=="{\"last_close\":true}" &&
         state.migration.last_close_utc_text==utc && state.migration.last_close_utc==entered &&
         state.migration.last_close_server==entered && state.migration.clock_map_id=="clock-map-1" &&
         state.migration.clock_map_hash==AZMigration64("c");
   }
   AZAssert(mig15,"migration_15_present_last_close_preserved");
   // MIG-16: second import with phase imported_observe -> false, unchanged.
   bool mig16=false;
   {
      AZBinding b=AZMigrationBinding("9828"); string dir="";
      AZState state=AZMigrationFresh(b);
      bool first=AZMigrationDir(b,dir,error) && AZMigrationStageValid(dir,b,error) &&
         AZImportMigration(dir,state,error) && state.migration.phase=="imported_observe";
      long imported_seq=state.migration.imported_sequence;
      mig16=first && !AZImportMigration(dir,state,error) && state.migration.phase=="imported_observe" &&
         state.migration.imported_sequence==imported_seq && ArraySize(state.consumed_regions)==1;
   }
   AZAssert(mig16,"migration_16_second_import_refused");
   // MIG-17: existing migration.checkpoint.bin refuses import even when
   // the in-memory phase is fresh -> false, unchanged.
   bool mig17=false;
   {
      AZBinding b=AZMigrationBinding("9829"); string dir="";
      AZState state=AZMigrationFresh(b); uchar dummy[];
      StringToCharArray("dummy-checkpoint",dummy,0,WHOLE_ARRAY,CP_UTF8);
      if(ArraySize(dummy)>0) ArrayResize(dummy,ArraySize(dummy)-1);
      mig17=AZMigrationDir(b,dir,error) && AZMigrationStageValid(dir,b,error) &&
         AZMigrationWriteBytes(dir+"migration.checkpoint.bin",dummy,error) &&
         !AZImportMigration(dir,state,error) && AZMigrationUnchanged(state);
   }
   AZAssert(mig17,"migration_17_existing_checkpoint_refused");
   // MIG-18: requested mode not Observe -> false, state unchanged.
   bool mig18=false;
   {
      AZBinding b=AZMigrationBinding("9830"); string dir="";
      AZState state=AZMigrationFresh(b,"Live");
      mig18=AZMigrationDir(b,dir,error) && AZMigrationStageValid(dir,b,error) &&
         !AZImportMigration(dir,state,error) && AZMigrationUnchanged(state);
   }
   AZAssert(mig18,"migration_18_non_observe_mode_refused");
   // MIG-19: non-flat native state (position present) -> false.
   bool mig19=false;
   {
      AZBinding b=AZMigrationBinding("9831"); string dir="";
      AZState state=AZMigrationFresh(b); ArrayResize(state.positions,1);
      mig19=AZMigrationDir(b,dir,error) && AZMigrationStageValid(dir,b,error) &&
         !AZImportMigration(dir,state,error) && state.migration.phase=="" &&
         ArraySize(state.consumed_regions)==0 && ArraySize(state.attempts)==0;
   }
   AZAssert(mig19,"migration_19_nonflat_state_refused");
   // MIG-20: Panel commit without a prior Observe import -> false.
   bool mig20=false;
   {
      AZBinding b=AZMigrationBinding("9832");
      AZState state=AZMigrationFresh(b); AZAccountSnapshot account;
      mig20=!AZMigrationCommitReady(state,account,error);
   }
   AZAssert(mig20,"migration_20_commit_without_import_refused");
   // MIG-21: Panel commit with an open broker position -> false.
   bool mig21=false;
   {
      AZBinding b=AZMigrationBinding("9833"); string dir="";
      AZState state=AZMigrationFresh(b); AZAccountSnapshot account;
      bool imported=AZMigrationDir(b,dir,error) && AZMigrationStageValid(dir,b,error) &&
         AZImportMigration(dir,state,error);
      ArrayResize(account.positions,1);
      mig21=imported && !AZMigrationCommitReady(state,account,error);
   }
   AZAssert(mig21,"migration_21_commit_with_broker_position_refused");
   // MIG-22: Panel commit with an unresolved manual amendment -> false.
   bool mig22=false;
   {
      AZBinding b=AZMigrationBinding("9834"); string dir="";
      AZState state=AZMigrationFresh(b); AZAccountSnapshot account;
      bool imported=AZMigrationDir(b,dir,error) && AZMigrationStageValid(dir,b,error) &&
         AZImportMigration(dir,state,error);
      if(imported) { ArrayResize(state.manual,1); state.manual[0].amendment_phase="unknown"; }
      mig22=imported && !AZMigrationCommitReady(state,account,error);
   }
   AZAssert(mig22,"migration_22_commit_with_unresolved_amendment_refused");
   // MIG-23: commit chain start — imported_observe, flat, Observe ->
   // committed_native, commit_sequence/generation set, receipt +
   // checkpoint written. (Controller's Apply step, without a broker:
   // AZMigrationCommitReady is the same gate Apply uses.)
   bool mig23=false;
   {
      AZBinding b=chain_binding;
      CAZOwnership owner; CAZJournal journal;
      AZState state=AZMigrationFresh(b);
      bool ok=AZMigrationDir(b,chain_dir,error) && owner.Configure(AZMigrationRoot(),error) && owner.Acquire(b,error) &&
         journal.Configure(AZMigrationRoot(),b,GetPointer(owner),error) && journal.Create(state,error) &&
         AZMigrationStageValid(chain_dir,b,error) && AZImportMigration(chain_dir,state,error);
      AZAccountSnapshot account;
      bool ready=ok && AZMigrationCommitReady(state,account,error);
      bool committed=false; string build=AZMigration64("a");
      if(ready)
      {
         AZState next=state; next.migration.phase="committed_native";
         next.migration.commit_sequence=journal.Sequence()+1; next.migration.commit_generation=owner.Generation();
         committed=journal.Commit(next,error);
         if(committed)
         {
            journal.Stamp(next); state=next; chain_next=next;
            committed=committed && AZMigrationWriteCheckpoint(chain_dir,next.migration,error) &&
               AZWriteMigrationReceipt(chain_dir,next,build,journal.Digest(),error);
         }
      }
      bool proof=false;
      if(committed)
      {
         uchar checkpoint_bytes[],file_bytes[]; string checkpoint_digest="",receipt_text="";
         long receipt_commit=0,receipt_journal=0; string receipt_checkpoint="";
         proof=AZMigrationCheckpointBytes(chain_next.migration,checkpoint_bytes,error) &&
            AZMigrationReadCommon(chain_dir+"migration.checkpoint.bin",file_bytes,error) &&
            AZMigrationBytesEqual(checkpoint_bytes,file_bytes) &&
            AZBinaryDigest(checkpoint_bytes,checkpoint_digest) &&
            AZMigrationReadText(chain_dir+"migration.commit.json",receipt_text,error) &&
            AZMigrationJsonLong(receipt_text,"commit_sequence",receipt_commit,error) && receipt_commit==2 &&
            AZMigrationJsonLong(receipt_text,"journal_sequence",receipt_journal,error) && receipt_journal==2 &&
            AZMigrationJsonText(receipt_text,"checkpoint_sha256",receipt_checkpoint,error) &&
            receipt_checkpoint==checkpoint_digest &&
            FileIsExist(chain_dir+"migration.commit.json.commit",FILE_COMMON);
         if(proof) ArrayCopy(chain_checkpoint,checkpoint_bytes);
      }
      // MIG-24 reopens from disk with a new owner generation, so this
      // session must be cleanly released here, not merely closed.
      journal.Close(); owner.Release(error);
      mig23=ready && committed && proof && chain_next.migration.phase=="committed_native" &&
         chain_next.migration.commit_sequence==2 && chain_next.migration.commit_generation==1;
   }
   AZAssert(mig23,"migration_23_panel_commit_writes_receipt_and_checkpoint");
   // MIG-24: restart republication keeps ORIGINAL commit identity and
   // artifact hash; only journal_sequence, owner_generation and the
   // payload digest advance.
   bool mig24=false;
   {
      CAZOwnership owner; CAZJournal journal;
      AZState disk, next; string build=AZMigration64("a");
      bool ok=owner.Configure(AZMigrationRoot(),error) && owner.Acquire(chain_binding,error) &&
         journal.Configure(AZMigrationRoot(),chain_binding,GetPointer(owner),error) && journal.Load(disk,error) &&
         disk.journal.sequence==2 && disk.migration.phase=="committed_native" &&
         disk.migration.commit_sequence==2 && disk.migration.commit_generation==1;
      bool republished=false; string receipt_text=""; long rc=0,rg=0,rj=0,ro=0;
      if(ok)
      {
         next=disk; journal.Stamp(next);
         republished=journal.Commit(next,error);
         if(republished)
         {
            journal.Stamp(next); chain_next=next;
            republished=republished && AZMigrationWriteCheckpoint(chain_dir,next.migration,error) &&
               AZWriteMigrationReceipt(chain_dir,next,build,journal.Digest(),error) &&
               AZMigrationReadText(chain_dir+"migration.commit.json",receipt_text,error) &&
               AZMigrationJsonLong(receipt_text,"commit_sequence",rc,error) && rc==2 &&
               AZMigrationJsonLong(receipt_text,"commit_generation",rg,error) && rg==1 &&
               AZMigrationJsonLong(receipt_text,"journal_sequence",rj,error) && rj==3 &&
               AZMigrationJsonLong(receipt_text,"owner_generation",ro,error) && ro==2;
         }
      }
      uchar checkpoint_bytes[];
      bool same_checkpoint=false;
      if(republished) same_checkpoint=AZMigrationCheckpointBytes(chain_next.migration,checkpoint_bytes,error) &&
         AZMigrationBytesEqual(checkpoint_bytes,chain_checkpoint);
      journal.Close(); owner.Release(error);
      mig24=ok && republished && same_checkpoint && chain_next.journal.sequence==3;
   }
   AZAssert(mig24,"migration_24_restart_republishes_original_commit_identity");
   // MIG-25: receipt with a changed commit identity -> false, never rewritten.
   bool mig25=false;
   {
      string before="";
      bool read=AZMigrationReadText(chain_dir+"migration.commit.json",before,error);
      AZState bad1=chain_next; bad1.migration.commit_sequence=99;
      AZState bad2=chain_next; bad2.migration.artifact_hash=AZMigration64("9");
      string build=AZMigration64("a"), after="";
      bool refused1=!AZWriteMigrationReceipt(chain_dir,bad1,build,AZMigration64("b"),error);
      bool refused2=!AZWriteMigrationReceipt(chain_dir,bad2,build,AZMigration64("b"),error);
      bool unchanged=AZMigrationReadText(chain_dir+"migration.commit.json",after,error) && after==before;
      mig25=read && refused1 && refused2 && unchanged;
   }
   AZAssert(mig25,"migration_25_changed_commit_identity_receipt_refused");
   // MIG-26: journal schema-1 payload rejected on load; no silent reset.
   bool mig26=false;
   {
      AZBinding b=AZMigrationBinding("9835"); string dir="";
      CAZOwnership owner;
      bool ok=AZMigrationDir(b,dir,error) && owner.Configure(AZMigrationRoot(),error) && owner.Acquire(b,error);
      AZState crafted=AZMigrationFresh(b); crafted.id="migration-v1";
      crafted.journal.schema=1; crafted.journal.sequence=1; crafted.journal.owner_generation=owner.Generation();
      CAZBinaryIO io; uchar payload[]; string digest="";
      bool encoded=ok && AZStateCodeAZState(io,crafted) && io.Bytes(payload) && AZBinaryDigest(payload,digest);
      int handle=INVALID_HANDLE;
      if(encoded)
      {
         handle=FileOpen(dir+"journal.bin",FILE_BIN|FILE_COMMON|FILE_WRITE);
         if(handle!=INVALID_HANDLE)
         {
            long tag=0x415A30334A4E4C31,seq=1,gen=owner.Generation(),marker=0x415A3033434F4D31;
            int size=ArraySize(payload); uchar hashbytes[];
            StringToCharArray(digest,hashbytes,0,64,CP_UTF8);
            FileWriteLong(handle,tag); FileWriteLong(handle,seq); FileWriteLong(handle,gen);
            FileWriteInteger(handle,size,INT_VALUE); FileWriteArray(handle,hashbytes,0,64);
            FileWriteArray(handle,payload,0,size); FileWriteLong(handle,marker); FileWriteLong(handle,seq);
            FileFlush(handle); FileClose(handle); handle=INVALID_HANDLE;
            int check=FileOpen(dir+"journal.bin",FILE_BIN|FILE_COMMON|FILE_READ);
            if(check!=INVALID_HANDLE) { encoded=FileSize(check)==(ulong)(108+size); FileClose(check); }
            else encoded=false;
         }
         else encoded=false;
      }
      AZState untouched=AZMigrationFresh(b); untouched.id="migration-v1-unchanged";
      CAZJournal reader; AZState target=untouched;
      bool loaded=false; string load_code="";
      if(encoded) loaded=reader.Configure(AZMigrationRoot(),b,GetPointer(owner),error) && reader.Load(target,error);
      load_code=error.code;
      reader.Close(); owner.Release(error);
      mig26=encoded && !loaded && load_code=="journal_corrupt" && target.id=="migration-v1-unchanged" &&
         reader.Sequence()==0;
   }
   AZAssert(mig26,"migration_26_schema1_journal_rejected_no_reset");
   // MIG-27: committed journal payload ends with the exact checkpoint
   // bytes (AZMigrationCheckpoint is the last AZState field).
   bool mig27=false;
   {
      string path=chain_dir+"journal.bin";
      int handle=FileOpen(path,FILE_BIN|FILE_COMMON|FILE_READ);
      uchar last[]; long last_seq=0; bool valid=true;
      if(handle==INVALID_HANDLE) valid=false;
      while(valid && FileTell(handle)<FileSize(handle))
      {
         long tag=FileReadLong(handle),seq=FileReadLong(handle),gen=FileReadLong(handle);
         int n=FileReadInteger(handle,INT_VALUE); uchar hashbytes[];
         ArrayResize(hashbytes,64);
         if(FileReadArray(handle,hashbytes,0,64)!=64) { valid=false; break; }
         uchar payload[]; ArrayResize(payload,n);
         if(FileReadArray(handle,payload,0,n)!=(uint)n) { valid=false; break; }
         long marker=FileReadLong(handle),committed=FileReadLong(handle);
         if(tag!=0x415A30334A4E4C31 || marker!=0x415A3033434F4D31 || committed!=seq) { valid=false; break; }
         ArrayCopy(last,payload); last_seq=seq;
      }
      if(handle!=INVALID_HANDLE) FileClose(handle);
      bool suffix=false;
      if(valid && ArraySize(last)>=ArraySize(chain_checkpoint))
      {
         suffix=true;
         int off=ArraySize(last)-ArraySize(chain_checkpoint);
         for(int i=0;i<ArraySize(chain_checkpoint);i++) if(last[off+i]!=chain_checkpoint[i]) suffix=false;
      }
      mig27=valid && suffix && last_seq==3;
   }
   AZAssert(mig27,"migration_27_committed_payload_ends_with_checkpoint_bytes");
   // Operator authority must not skip the handoff previously required by
   // the certified Observe pipeline. Use the real import/commit/restart chain.
   AZState denied=AZMigrationFresh(chain_next.envelope.binding);
   string reference=AZMigration64("2");
   AZAssert(!AZMigrationLiveReady(denied,reference,error),"operator_migration_empty_phase_refused");
   denied=chain_next; denied.migration.phase="imported_observe";
   AZAssert(!AZMigrationLiveReady(denied,reference,error),"operator_migration_import_alone_refused");
   denied=chain_next; denied.migration.commit_sequence=0;
   AZAssert(!AZMigrationLiveReady(denied,reference,error),"operator_migration_zero_commit_sequence_refused");
   denied=chain_next; denied.migration.commit_generation=0;
   AZAssert(!AZMigrationLiveReady(denied,reference,error),"operator_migration_zero_commit_generation_refused");
   denied=chain_next; denied.migration.commit_sequence=9007199254740992;
   AZAssert(!AZMigrationLiveReady(denied,reference,error),"operator_migration_unsafe_commit_sequence_refused");
   denied=chain_next; denied.migration.commit_generation=9007199254740992;
   AZAssert(!AZMigrationLiveReady(denied,reference,error),"operator_migration_unsafe_commit_generation_refused");
   denied=chain_next; denied.migration.artifact_hash="";
   AZAssert(!AZMigrationLiveReady(denied,reference,error),"operator_migration_missing_artifact_refused");
   denied=chain_next; denied.migration.projection_sha256="bad";
   AZAssert(!AZMigrationLiveReady(denied,reference,error),"operator_migration_bad_projection_refused");
   denied=chain_next; denied.migration.source_archive_sha256="bad";
   AZAssert(!AZMigrationLiveReady(denied,reference,error),"operator_migration_bad_archive_refused");
   AZAssert(!AZMigrationLiveReady(chain_next,AZMigration64("9"),error),"operator_migration_other_reference_refused");
   denied=chain_next; denied.migration.source_home="";
   AZAssert(!AZMigrationLiveReady(denied,reference,error),"operator_migration_missing_source_home_refused");
   denied=chain_next; denied.migration.version="unsupported";
   AZAssert(!AZMigrationLiveReady(denied,reference,error),"operator_migration_unknown_checkpoint_version_refused");
   CAZBinaryIO before_io,after_io; uchar before_guard[],after_guard[];
   bool before_encoded=AZStateCodeAZState(before_io,chain_next) && before_io.Bytes(before_guard);
   bool allowed=AZMigrationLiveReady(chain_next,reference,error);
   bool after_encoded=AZStateCodeAZState(after_io,chain_next) && after_io.Bytes(after_guard);
   AZAssert(allowed && before_encoded && after_encoded && AZMigrationBytesEqual(before_guard,after_guard) && ArraySize(chain_next.consumed_regions)==1 && ArraySize(chain_next.attempts)==1,"operator_migration_real_committed_chain_ready_without_mutating_history");
   return "\"migration\":{\"native\":27,\"python_only_mig28\":true}";
}
#endif
