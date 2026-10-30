#ifndef AZ03_OBSERVE_CASES_MQH
#define AZ03_OBSERVE_CASES_MQH
#include "Observe.mqh"
#include "ControllerCases.mqh"
// Synthetic native fixture only. These epochs/rollovers/setups are NOT forward Observe.
class CAZObserveFailFile : public CAZObserveFile
{
public:
   bool fail; int append_count,fail_on; CAZObserveFailFile() { fail=false; append_count=0; fail_on=0; }
   virtual bool Append(const string name,const string text)
   { append_count++; if(fail || append_count==fail_on) { fail=false; return false; } return CAZObserveFile::Append(name,text); }
};
void AZObserveAt(AZServiceSnapshot &service,AZAccountSnapshot &account,const long epoch)
{
   account.server_epoch=epoch; service.produced_server=epoch; service.expires_server=epoch+600;
   service.clock_observed_server=epoch; service.clock_expires_server=epoch+600;
   service.clock_proof_id="synthetic-clock-"+IntegerToString(epoch);
}
bool AZObserveCommit(CAZJournal &journal,CAZMutableState &shared,AZError &error)
{ AZState next=shared.value; if(!journal.Commit(next,error)) return false; journal.Stamp(next); shared.value=next; return true; }
void AZObserveProvenanceCases()
{
   for(int mode=0;mode<3;mode++)
   {
      AZError error; CAZExecutionBroker broker; CAZMutableState shared; AZSetup setup; AZReadiness ready;
      AZControllerFixture(broker,shared,setup,ready,IntegerToString(9751+mode)); CAZOwnership owner; CAZJournal journal;
      AZState next=shared.value; next.controls.configuration=AZControllerConfiguration(broker,next.envelope.binding); next.controls.configuration.confirmed=true;
      next.migration.phase="committed_native"; next.migration.commit_sequence=1; next.migration.commit_generation=1;
      next.migration.artifact_hash=mode==1 ? "bad" : az_controller_build; next.migration.reference_sha256=mode==0 ? az_controller_build : az_controller_reference;
      next.migration.source_home=mode==2 ? "" : "synthetic-only"; next.migration.projection_sha256=az_controller_build; next.migration.source_archive_sha256=az_controller_reference;
      shared.value=next; CAZObserveWriter writer; AZServiceSnapshot service; service.binding=next.envelope.binding; service.clock=next.controls.configuration.clock;
      service.config_id=next.controls.configuration.id; service.config_version=next.controls.configuration.version;
      service.clock_status="ready"; service.clock_source_id="cloudflare_trace+google_generate_204"; service.clock_source_version="az03-clock-v1";
      AZObserveAt(service,broker.account,(long)D'2026.02.17 12:00');
      AZAssert(AZControllerOpen(owner,journal,shared,error) && AZWriteMigrationReceipt(owner.Directory(),shared.value,az_controller_build,journal.Digest(),error) &&
         writer.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error),"observe_bad_provenance_fixture_"+IntegerToString(mode));
      AZAssert(!writer.Pump(service,broker.account,error),"observe_bad_provenance_refused_"+IntegerToString(mode));
      AZAssert(!FileIsExist(owner.Directory()+"observe/manifest.json",FILE_COMMON) && !FileIsExist(owner.Directory()+"observe/migration.receipt.json",FILE_COMMON),"observe_bad_provenance_writes_nothing_"+IntegerToString(mode));
      journal.Close(); owner.Release(error);
   }
}
string AZObserveCases()
{
   int before=az_failures; AZError error; CAZExecutionBroker broker; CAZMutableState shared; AZSetup setup; AZReadiness ready;
   AZControllerFixture(broker,shared,setup,ready,"9750"); CAZOwnership owner; CAZJournal journal;
   shared.value.controls.configuration=AZControllerConfiguration(broker,shared.value.envelope.binding);
   shared.value.controls.configuration.id="synthetic-cfg-"+ShortToString(0x1ec7)+ShortToString(10); shared.value.controls.configuration.confirmed=true;
   shared.value.migration.phase="committed_native"; shared.value.migration.commit_sequence=1; shared.value.migration.commit_generation=1;
   shared.value.migration.artifact_hash=az_controller_build; shared.value.migration.reference_sha256=az_controller_reference;
   shared.value.migration.projection_sha256=az_controller_build; shared.value.migration.source_archive_sha256=az_controller_reference;
   shared.value.migration.source_home="synthetic-fixture-only";
   AZAssert(AZControllerOpen(owner,journal,shared,error),"observe_owned_committed_fixture");
   AZAssert(AZWriteMigrationReceipt(owner.Directory(),shared.value,az_controller_build,journal.Digest(),error),"observe_current_native_receipt");
   AZServiceSnapshot service; service.binding=shared.value.envelope.binding; service.clock=shared.value.controls.configuration.clock;
   service.config_id=shared.value.controls.configuration.id; service.config_version=shared.value.controls.configuration.version;
   service.clock_status="ready"; service.clock_source_id="cloudflare_trace+google_generate_204"; service.clock_source_version="az03-clock-v1";
   long base=20500*86400; AZObserveAt(service,broker.account,base+86340);
   CAZObserveFailFile file; CAZObserveWriter writer;
   AZAssert(writer.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error,GetPointer(file)),"observe_writer_configured");
   AZServiceSnapshot absent; AZAssert(!writer.Pump(absent,broker.account,error),"observe_absent_clock_refuses_collection");
   AZAssert(!FileIsExist(owner.Directory()+"observe/manifest.json",FILE_COMMON),"observe_refusal_creates_no_manifest");
   AZAssert(writer.Pump(service,broker.account,error),"observe_initial_start");
   string manifest,initial; file.Read(owner.Directory()+"observe/manifest.json",manifest); file.Read(owner.Directory()+"observe/records.jsonl",initial);
   AZAssert(StringFind(manifest,"\\u001e")<0 && StringFind(manifest,"\\u1ec7\\n")>=0,"observe_python_ascii_unicode_and_short_escape");
   AZAssert(writer.Pump(service,broker.account,error),"observe_same_epoch_no_extra_heartbeat");
   string same; file.Read(owner.Directory()+"observe/records.jsonl",same); AZAssert(same==initial,"observe_heartbeat_throttle_preserves_bytes");
   AZLocalConfiguration extended=shared.value.controls.configuration; extended.clock=AZClockExtensionFixture(extended.clock);
   bool appended=AZConfigurationClockAppend(shared.value.controls.configuration,extended,error); shared.value.controls.configuration=extended;
   service.clock=extended.clock;
   AZAssert(appended && AZObserveCommit(journal,shared,error) && writer.Pump(service,broker.account,error),"observe_existing_collection_accepts_explicit_clock_append");
   string unchanged_manifest; file.Read(owner.Directory()+"observe/manifest.json",unchanged_manifest); file.Read(owner.Directory()+"observe/records.jsonl",same);
   AZAssert(unchanged_manifest==manifest && same==initial,"observe_append_preserves_manifest_and_record_prefix");
   AZObserveAt(service,broker.account,base+86400); AZAssert(writer.Pump(service,broker.account,error),"observe_real_callback_boundary_records_rollover");
   AZAccountSnapshot wrong=broker.account; wrong.envelope.binding.login="999";
   AZAssert(!writer.Pump(service,wrong,error),"observe_account_binding_refused");
   AZObserveAt(service,broker.account,base+86460); AZAssert(writer.Pump(service,broker.account,error),"observe_evidence_recovers_without_backfill");
   string boundary; file.Read(owner.Directory()+"observe/records.jsonl",boundary);
   AZAssert(StringFind(boundary,"\"kind\":\"rollover\"")>=0 && StringFind(boundary,"\"kind\":\"gap\"")>=0,"observe_invalid_evidence_interval_explicit_gap");
   AZAssert(!writer.AcceptedSetup(service,broker.account,"invented",error),"observe_uncommitted_setup_refused");
   AZEvent selected; selected.binding=shared.value.envelope.binding; selected.id="synthetic-selected"; selected.name="setup_selected";
   selected.setup_id="synthetic-accepted-\x1ec7"; selected.server_msc=broker.account.server_epoch*1000;
   selected.proof_basis="decision"; selected.time_basis="broker";
   AZState next=shared.value; AZAssert(AZQueueEvent(next,selected,error) && journal.Commit(next,error),"observe_setup_selection_durable_commit"); journal.Stamp(next); shared.value=next;
   AZAssert(writer.AcceptedSetup(service,broker.account,selected.setup_id,error),"observe_only_committed_setup_recorded");
   AZAssert(writer.AcceptedSetup(service,broker.account,selected.setup_id,error),"observe_duplicate_setup_is_idempotent");
   file.Read(owner.Directory()+"observe/records.jsonl",same); int found=StringFind(same,"\"kind\":\"accepted_setup\"");
   AZAssert(found>=0 && StringFind(same,"\"kind\":\"accepted_setup\"",found+1)<0,"observe_one_setup_annotation");
   CAZObserveWriter crashed; AZObserveAt(service,broker.account,base+87000);
   AZAssert(crashed.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error) && crashed.Pump(service,broker.account,error),"observe_unclean_restart_verifies_and_resumes");
   file.Read(owner.Directory()+"observe/records.jsonl",same);
   AZAssert(StringFind(same,"\"reason\":\"restart_unclosed\"")>=0 && StringFind(same,"\"restarted\":true")>=0,"observe_restart_never_backfills_outage");
   AZAssert(crashed.Stop(service,broker.account,error),"observe_clean_stop");
   long old_generation=owner.Generation(); journal.Close(); AZState disk;
   AZAssert(owner.Release(error) && owner.Acquire(shared.value.envelope.binding,error) && owner.Generation()>old_generation &&
      journal.Configure(AZStateRoot(),shared.value.envelope.binding,GetPointer(owner),error) && journal.Load(disk,error),"observe_actual_ownership_restart_loads_journal");
   journal.Stamp(disk); shared.value=disk;
   AZAssert(AZObserveCommit(journal,shared,error) && AZWriteMigrationReceipt(owner.Directory(),shared.value,az_controller_build,journal.Digest(),error),"observe_new_owner_receipt_publication_advances");
   CAZObserveWriter restarted; AZObserveAt(service,broker.account,base+87060);
   AZAssert(restarted.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error,GetPointer(file)) && restarted.Pump(service,broker.account,error),"observe_rolling_receipt_preserves_original_identity");
   file.Read(owner.Directory()+"observe/manifest.json",same); AZAssert(same==manifest,"observe_manifest_immutable_on_restart");
   file.Read(owner.Directory()+"observe/records.jsonl",same); file.fail=true; AZObserveAt(service,broker.account,base+87120);
   AZAssert(!restarted.Pump(service,broker.account,error),"observe_uncertain_append_refuses");
   string after; file.Read(owner.Directory()+"observe/records.jsonl",after); AZAssert(after==same,"observe_failed_append_preserves_existing_bytes");
   CAZObserveWriter recovered; AZObserveAt(service,broker.account,base+87180);
   AZAssert(recovered.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error) && recovered.Pump(service,broker.account,error),"observe_failed_writer_recovery_verifies_chain");
   AZObserveAt(service,broker.account,base+87240); service.clock_expires_server=broker.account.server_epoch;
   AZAssert(!recovered.Pump(service,broker.account,error),"observe_expired_clock_cannot_extend_coverage");
   AZObserveAt(service,broker.account,base+87300); AZAssert(recovered.Pump(service,broker.account,error),"observe_clock_recovery_records_gap");
   CAZObserveFailFile pending_file; pending_file.fail_on=2; CAZObserveWriter pending;
   AZObserveAt(service,broker.account,base+87360);
   AZAssert(pending.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error,GetPointer(pending_file)) &&
      !pending.Pump(service,broker.account,error) && error.code=="observe_append","observe_restart_gap_commits_before_failed_start");
   file.Read(owner.Directory()+"observe/records.jsonl",same); int last_line=StringLen(same)-2;
   while(last_line>0 && StringGetCharacter(same,last_line)!='\n') last_line--;
   AZAssert(StringFind(StringSubstr(same,last_line+1),"\"kind\":\"gap\"")>=0,"observe_failed_start_preserves_pending_gap");
   CAZObserveWriter gap_resumed; AZObserveAt(service,broker.account,base+87420);
   AZAssert(gap_resumed.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error) && gap_resumed.Pump(service,broker.account,error),"observe_trailing_gap_recovers_without_second_gap");
   AZAssert(gap_resumed.Stop(service,broker.account,error),"observe_fixture_final_stop");
   string fixture=owner.Directory()+"observe/";
   // Preserve one valid literal-byte fixture for the Python verifier before destructive cases.
   string retained="AZ03-Test/"+AZ03_RUN_NONCE+"/observe-fixture/"; FolderCreate(retained,FILE_COMMON);
   string names[]={"manifest.json","manifest.commit.json","records.jsonl","migration.receipt.json","migration.receipt.commit.json"};
   bool copied=true; for(int i=0;i<ArraySize(names);i++) copied=FileCopy(fixture+names[i],FILE_COMMON,retained+names[i],FILE_COMMON) && copied;
   AZAssert(copied,"observe_literal_mql5_bytes_retained");
   CAZObserveWriter invalid; shared.value.controls.configuration.confirmed=false;
   AZAssert(invalid.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error) && !invalid.Pump(service,broker.account,error),"observe_unconfirmed_config_refused"); shared.value.controls.configuration.confirmed=true;
   shared.value.migration.artifact_hash=az_controller_reference;
   AZAssert(!invalid.Pump(service,broker.account,error),"observe_changed_migration_artifact_refused"); shared.value.migration.artifact_hash=az_controller_build;
   CAZObserveWriter badhash; AZAssert(!badhash.Configure(GetPointer(shared),GetPointer(owner),"bad",az_controller_reference,error),"observe_invalid_build_hash_refused");
   file.Read(fixture+"records.jsonl",same); file.Write(fixture+"records.jsonl",same+"{torn"); CAZObserveWriter corrupt;
   AZAssert(corrupt.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error) && !corrupt.Pump(service,broker.account,error),"observe_corrupt_chain_refused_without_repair");
   file.Read(fixture+"records.jsonl",after); AZAssert(after==same+"{torn","observe_corrupt_bytes_preserved");
   journal.Close(); owner.Release(error);
   AZObserveProvenanceCases();
   return "\"observe_writer\":{\"synthetic_fixture\":true,\"retained\":\"observe-fixture\",\"passed\":"+(az_failures==before ? "true" : "false")+"}";
}
#endif
