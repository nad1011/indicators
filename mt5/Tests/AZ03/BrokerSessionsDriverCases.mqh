#ifndef AZ03_BROKER_SESSIONS_DRIVER_CASES_MQH
#define AZ03_BROKER_SESSIONS_DRIVER_CASES_MQH
#include "BrokerSessionsDriver.mqh"
#include "FeedCases.mqh"
#include "ControllerCases.mqh"
#include "ObserveCases.mqh"
// Synthetic Tester fixtures only. No production session evidence or orders.
// The driver tests use the fixture custom symbol (_Symbol, AZ03-FIXTURE)
// as the bound symbol, because the bootstrap provisions its sessions:
// Monday one trade + one quote session, Wednesday nine of each (the 9th
// session refusal), other weekdays one trade session. Weekday labels
// below follow the existing broker_sessions roundtrip (2026-02-17 is a
// Tuesday in this lane), so 2026-02-16 is Monday and 2026-02-18 Wednesday.
void AZBrokerDriverService(AZServiceSnapshot &service,const AZBinding &b)
{
   service.binding=b; service.clock=AZFixtureClock(); service.clock.envelope.binding=b;
   service.config_id="native-fixture-config"; service.config_version="v1";
   service.clock_status="ready"; service.clock_source_id="cloudflare_trace+google_generate_204"; service.clock_source_version="az03-clock-v1";
}
void AZBrokerDriverAt(AZServiceSnapshot &service,AZAccountSnapshot &account,const long epoch)
{
   account.server_epoch=epoch; service.produced_server=epoch; service.expires_server=epoch+600;
   account.quote_ready=true; account.quote.envelope.binding=account.envelope.binding;
   account.quote.id="synthetic-quote-"+IntegerToString(epoch); account.quote.server_epoch=epoch;
   account.quote.bid=100; account.quote.ask=101; account.quote.spread=1;
   service.clock_observed_server=epoch; service.clock_expires_server=epoch+600;
   service.clock_proof_id="synthetic-clock-"+IntegerToString(epoch);
}
void AZBrokerDriverFixture(CAZExecutionBroker &broker,CAZMutableState &shared,AZSetup &setup,AZReadiness &ready,const string magic)
{
   AZControllerFixture(broker,shared,setup,ready,magic);
   AZBinding b=shared.value.envelope.binding; b.symbol=_Symbol;
   shared.value.envelope.binding=b; broker.account.envelope.binding=b; broker.account.quote.envelope.binding=b;
   broker.account.economics[0].spec.envelope.binding=b; broker.history.envelope.binding=b;
   AZError error; AZSealSnapshot(broker.account,error);
   shared.value.controls.configuration=AZControllerConfiguration(broker,b);
   shared.value.controls.configuration.confirmed=true;
   shared.value.controls.requested_mode="Observe";
   shared.value.migration.phase="committed_native"; shared.value.migration.commit_sequence=1; shared.value.migration.commit_generation=1;
   shared.value.migration.artifact_hash=az_controller_build; shared.value.migration.reference_sha256=az_controller_reference;
   shared.value.migration.projection_sha256=az_controller_build; shared.value.migration.source_archive_sha256=az_controller_reference;
   shared.value.migration.source_home="synthetic-fixture-only";
}
string AZBrokerSessionsDriverCases()
{
   int before=az_failures; AZError error;
   long monday=(long)D'2026.02.16 00:00',tuesday=monday+86400,wednesday=monday+172800,thursday=monday+259200;
   long midnight=0; int weekday=-1; string date="";
   AZAssert(AZBrokerServerDay(monday+43200,midnight,weekday,date,error) && midnight==monday && weekday==1 && date=="2026-02-16","broker_driver_server_day_monday");
   // Fixture A: gate refusals, Monday begin/ticks, Tuesday finalize, Wednesday bound refusal.
   {
      CAZExecutionBroker broker; CAZMutableState shared; AZSetup setup; AZReadiness ready;
      AZBrokerDriverFixture(broker,shared,setup,ready,"9780"); CAZOwnership owner; CAZJournal journal;
      AZAssert(AZControllerOpen(owner,journal,shared,error),"broker_driver_owned_committed_fixture");
      AZAssert(AZWriteMigrationReceipt(owner.Directory(),shared.value,az_controller_build,journal.Digest(),error),"broker_driver_current_native_receipt");
      AZServiceSnapshot service; AZBrokerDriverService(service,shared.value.envelope.binding);
      AZBrokerDriverAt(service,broker.account,monday); CAZObserveWriter observe;
      AZAssert(observe.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error) && observe.Pump(service,broker.account,error),"broker_driver_observe_archive_created");
      CAZBrokerSessionsDriver driver;
      AZAssert(driver.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error),"broker_driver_configured");
      shared.value.controls.configuration.confirmed=false;
      AZBrokerDriverAt(service,broker.account,monday+3600);
      AZAssert(!driver.Pump(service,broker.account,error) && !FileIsExist(driver.Directory()+"manifest.json",FILE_COMMON),"broker_driver_unconfirmed_refused");
      shared.value.controls.configuration.confirmed=true;
      AZAccountSnapshot wrong=broker.account; wrong.envelope.binding.login="999";
      AZAssert(!driver.Pump(service,wrong,error) && !FileIsExist(driver.Directory()+"manifest.json",FILE_COMMON),"broker_driver_wrong_account_refused");
      AZBrokerDriverAt(service,broker.account,monday+3600); service.clock_expires_server=monday+3600; service.clock_observed_server=monday+3600;
      AZAssert(!driver.Pump(service,broker.account,error),"broker_driver_stale_clock_refused");
      shared.value.migration.phase="imported_observe"; AZBrokerDriverAt(service,broker.account,monday+3600);
      AZAssert(!driver.Pump(service,broker.account,error),"broker_driver_uncommitted_migration_refused");
      shared.value.migration.phase="committed_native";
      AZAssert(driver.Pump(service,broker.account,error) && driver.ActiveDay()==monday && driver.Sequence()==0,"broker_driver_monday_begin");
      AZAssert(!driver.NoteTick(service,broker.account,monday+1800,error) && driver.Suspended(),"broker_driver_backward_tick_refused");
      AZAssert(!driver.NoteTick(service,broker.account,monday-1,error),"broker_driver_tick_before_day_refused");
      AZAssert(!driver.NoteTick(service,broker.account,monday+86400,error),"broker_driver_tick_after_day_refused");
      // ROUND6 Stage 3 F2: account server epoch is still monday+3600
      // here, so a monday+7200 tick is a future tick, not a forward tick.
      AZAssert(!driver.NoteTick(service,broker.account,monday+7200,error) && error.code=="broker_driver_tick_future" && driver.Suspended(),"broker_driver_future_tick_refused");
      AZBrokerDriverAt(service,broker.account,monday+7200);
      AZAssert(driver.Pump(service,broker.account,error),"broker_driver_suspension_recovers_without_repair");
      AZBrokerDriverAt(service,broker.account,tuesday+3600);
      AZAssert(driver.Pump(service,broker.account,error) && driver.Sequence()==1 && driver.ActiveDay()==tuesday,"broker_driver_monday_finalized_on_tuesday");
      CAZObserveFile collection_file; string original_manifest,original_records,after_manifest,after_records;
      collection_file.Read(driver.Directory()+"manifest.json",original_manifest); collection_file.Read(driver.Directory()+"records.jsonl",original_records);
      AZLocalConfiguration extended=shared.value.controls.configuration; extended.clock=AZClockExtensionFixture(extended.clock);
      bool appended=AZConfigurationClockAppend(shared.value.controls.configuration,extended,error); shared.value.controls.configuration=extended; service.clock=extended.clock;
      AZAssert(appended && AZObserveCommit(journal,shared,error) && observe.Pump(service,broker.account,error) &&
         driver.Pump(service,broker.account,error) && driver.Sequence()==1,"broker_driver_existing_collection_survives_clock_append");
      collection_file.Read(driver.Directory()+"manifest.json",after_manifest); collection_file.Read(driver.Directory()+"records.jsonl",after_records);
      AZAssert(original_manifest==after_manifest && original_records==after_records,"broker_driver_append_preserves_committed_manifest_and_day");
      string retained="AZ03-Test/"+AZ03_RUN_NONCE+"/broker-sessions-driver-fixture/"; FolderCreate(retained,FILE_COMMON);
      AZAssert(FileCopy(driver.Directory()+"manifest.json",FILE_COMMON,retained+"manifest.json",FILE_COMMON) &&
         FileCopy(driver.Directory()+"manifest.commit.json",FILE_COMMON,retained+"manifest.commit.json",FILE_COMMON) &&
         FileCopy(driver.Directory()+"records.jsonl",FILE_COMMON,retained+"records.jsonl",FILE_COMMON),"broker_driver_fixture_retained");
      AZBrokerDriverAt(service,broker.account,wednesday+3600);
      AZAssert(driver.Pump(service,broker.account,error) && driver.Sequence()==2 && driver.ActiveDay()==wednesday,"broker_driver_tuesday_finalized_on_wednesday");
      AZBrokerDriverAt(service,broker.account,thursday+3600);
      AZAssert(!driver.Pump(service,broker.account,error) && driver.Sequence()==2 && driver.ActiveDay()==wednesday,"broker_driver_ninth_session_finalize_refused");
      AZAssert(StringFind(driver.Diagnostics(),"trade index=8 present")>=0,"broker_driver_ninth_session_diagnostic_names_index");
      // ROUND6 Stage 3 F7a: a true cross-day backward Pump (Monday
      // after Wednesday is active) refuses and retains Wednesday;
      // this is a day move, not the same-day backward tick above.
      AZBrokerDriverAt(service,broker.account,monday+3600);
      AZAssert(!driver.Pump(service,broker.account,error) && error.code=="broker_driver_day" && driver.Sequence()==2 && driver.ActiveDay()==wednesday,"broker_driver_cross_day_backward_pump_refused");
      journal.Close(); owner.Release(error);
   }
   // Fixture B: missing Observe archive refuses before any write.
   {
      CAZExecutionBroker broker; CAZMutableState shared; AZSetup setup; AZReadiness ready;
      AZBrokerDriverFixture(broker,shared,setup,ready,"9781"); CAZOwnership owner; CAZJournal journal;
      AZAssert(AZControllerOpen(owner,journal,shared,error),"broker_driver_archive_fixture_owned");
      AZAssert(AZWriteMigrationReceipt(owner.Directory(),shared.value,az_controller_build,journal.Digest(),error),"broker_driver_archive_fixture_receipt");
      CAZBrokerSessionsDriver driver;
      AZAssert(driver.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error),"broker_driver_archive_fixture_configured");
      AZServiceSnapshot service; AZBrokerDriverService(service,shared.value.envelope.binding);
      AZBrokerDriverAt(service,broker.account,monday+3600);
      AZAssert(!driver.Pump(service,broker.account,error) && error.code=="broker_driver_observe_archive_missing" && !FileIsExist(driver.Directory()+"manifest.json",FILE_COMMON),"broker_driver_missing_observe_archive_refused");
      journal.Close(); owner.Release(error);
   }
   // Fixture C: clean restart recovers the committed chain without duplication.
   {
      CAZExecutionBroker broker; CAZMutableState shared; AZSetup setup; AZReadiness ready;
      AZBrokerDriverFixture(broker,shared,setup,ready,"9782"); CAZOwnership owner; CAZJournal journal;
      AZAssert(AZControllerOpen(owner,journal,shared,error),"broker_driver_restart_fixture_owned");
      AZAssert(AZWriteMigrationReceipt(owner.Directory(),shared.value,az_controller_build,journal.Digest(),error),"broker_driver_restart_fixture_receipt");
      AZServiceSnapshot service; AZBrokerDriverService(service,shared.value.envelope.binding);
      AZBrokerDriverAt(service,broker.account,monday); CAZObserveWriter observe;
      AZAssert(observe.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error) && observe.Pump(service,broker.account,error),"broker_driver_restart_observe_started");
      CAZBrokerSessionsDriver first;
      AZAssert(first.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error),"broker_driver_restart_first_configured");
      AZBrokerDriverAt(service,broker.account,monday+3600);
      AZAssert(first.Pump(service,broker.account,error),"broker_driver_restart_monday_begin");
      AZBrokerDriverAt(service,broker.account,tuesday+3600);
      AZAssert(first.Pump(service,broker.account,error) && first.Sequence()==1,"broker_driver_restart_monday_finalized");
      CAZBrokerSessionsDriver restarted;
      AZAssert(restarted.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error),"broker_driver_restart_second_configured");
      AZBrokerDriverAt(service,broker.account,tuesday+7200);
      AZAssert(restarted.Pump(service,broker.account,error) && restarted.Sequence()==1 && restarted.ActiveDay()==tuesday,"broker_driver_clean_restart_no_duplicate");
      journal.Close(); owner.Release(error);
   }
   // Fixture D: unclosed restart never backfills the unclosed day.
   {
      CAZExecutionBroker broker; CAZMutableState shared; AZSetup setup; AZReadiness ready;
      AZBrokerDriverFixture(broker,shared,setup,ready,"9783"); CAZOwnership owner; CAZJournal journal;
      AZAssert(AZControllerOpen(owner,journal,shared,error),"broker_driver_unclosed_fixture_owned");
      AZAssert(AZWriteMigrationReceipt(owner.Directory(),shared.value,az_controller_build,journal.Digest(),error),"broker_driver_unclosed_fixture_receipt");
      AZServiceSnapshot service; AZBrokerDriverService(service,shared.value.envelope.binding);
      AZBrokerDriverAt(service,broker.account,monday); CAZObserveWriter observe;
      AZAssert(observe.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error) && observe.Pump(service,broker.account,error),"broker_driver_unclosed_observe_started");
      CAZBrokerSessionsDriver first;
      AZAssert(first.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error),"broker_driver_unclosed_first_configured");
      AZBrokerDriverAt(service,broker.account,monday+3600);
      AZAssert(first.Pump(service,broker.account,error),"broker_driver_unclosed_monday_begin");
      CAZBrokerSessionsDriver restarted;
      AZAssert(restarted.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error),"broker_driver_unclosed_restart_configured");
      AZBrokerDriverAt(service,broker.account,tuesday+3600);
      AZAssert(restarted.Pump(service,broker.account,error),"broker_driver_unclosed_restart_begins_tuesday");
      AZBrokerDriverAt(service,broker.account,wednesday+3600);
      AZAssert(restarted.Pump(service,broker.account,error) && restarted.Sequence()==1,"broker_driver_unclosed_only_tuesday_finalized");
      string raw; CAZObserveFile file;
      AZAssert(file.Read(restarted.Directory()+"records.jsonl",raw) && StringFind(raw,"\"day_start_server\":"+IntegerToString(monday))<0,"broker_driver_unclosed_monday_never_recorded");
      AZAssert(StringFind(raw,"\"day_start_server\":"+IntegerToString(tuesday))>=0,"broker_driver_unclosed_tuesday_recorded");
      journal.Close(); owner.Release(error);
   }
   // Fixture E: a stale uncommitted day is discarded, never backfilled.
   {
      CAZExecutionBroker broker; CAZMutableState shared; AZSetup setup; AZReadiness ready;
      AZBrokerDriverFixture(broker,shared,setup,ready,"9784"); CAZOwnership owner; CAZJournal journal;
      AZAssert(AZControllerOpen(owner,journal,shared,error),"broker_driver_stale_fixture_owned");
      AZAssert(AZWriteMigrationReceipt(owner.Directory(),shared.value,az_controller_build,journal.Digest(),error),"broker_driver_stale_fixture_receipt");
      AZServiceSnapshot service; AZBrokerDriverService(service,shared.value.envelope.binding);
      AZBrokerDriverAt(service,broker.account,monday); CAZObserveWriter observe;
      AZAssert(observe.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error) && observe.Pump(service,broker.account,error),"broker_driver_stale_observe_started");
      CAZBrokerSessionsDriver driver;
      AZAssert(driver.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error),"broker_driver_stale_configured");
      AZBrokerDriverAt(service,broker.account,monday+3600);
      AZAssert(driver.Pump(service,broker.account,error),"broker_driver_stale_monday_begin");
      AZBrokerDriverAt(service,broker.account,thursday+3600);
      AZAssert(driver.Pump(service,broker.account,error) && driver.Sequence()==0 && driver.ActiveDay()==thursday && driver.DiscardedDay()==monday,"broker_driver_stale_day_discarded_not_backfilled");
      journal.Close(); owner.Release(error);
   }
   // Fixture F: an Observe chain ending in a gap refuses broker finalization.
   {
      CAZExecutionBroker broker; CAZMutableState shared; AZSetup setup; AZReadiness ready;
      AZBrokerDriverFixture(broker,shared,setup,ready,"9785"); CAZOwnership owner; CAZJournal journal;
      AZAssert(AZControllerOpen(owner,journal,shared,error),"broker_driver_gap_fixture_owned");
      AZAssert(AZWriteMigrationReceipt(owner.Directory(),shared.value,az_controller_build,journal.Digest(),error),"broker_driver_gap_fixture_receipt");
      AZServiceSnapshot service; AZBrokerDriverService(service,shared.value.envelope.binding);
      AZBrokerDriverAt(service,broker.account,monday); CAZObserveWriter observe;
      AZAssert(observe.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error) && observe.Pump(service,broker.account,error),"broker_driver_gap_observe_started");
      CAZBrokerSessionsDriver driver;
      AZAssert(driver.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error),"broker_driver_gap_configured");
      AZBrokerDriverAt(service,broker.account,monday+3600);
      AZAssert(driver.Pump(service,broker.account,error),"broker_driver_gap_monday_begin");
      CAZObserveFailFile pending_file; pending_file.fail_on=2; CAZObserveWriter pending;
      AZBrokerDriverAt(service,broker.account,monday+7200);
      AZAssert(pending.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error,GetPointer(pending_file)) && !pending.Pump(service,broker.account,error),"broker_driver_gap_observe_trailing_gap");
      string raw; CAZObserveFile file;
      AZAssert(file.Read(owner.Directory()+"observe/records.jsonl",raw) && StringFind(raw,"\"kind\":\"gap\"")>=0,"broker_driver_gap_record_present");
      AZBrokerDriverAt(service,broker.account,tuesday+3600);
      AZAssert(!driver.Pump(service,broker.account,error) && driver.Sequence()==0 && driver.ActiveDay()==monday,"broker_driver_gap_finalize_refused_no_backfill");
      journal.Close(); owner.Release(error);
   }
   // Fixture G: Timer activity alone must never become symbol activity.
   {
      CAZExecutionBroker broker; CAZMutableState shared; AZSetup setup; AZReadiness ready;
      AZBrokerDriverFixture(broker,shared,setup,ready,"9786"); CAZOwnership owner; CAZJournal journal;
      AZAssert(AZControllerOpen(owner,journal,shared,error),"broker_driver_quote_fixture_owned");
      AZAssert(AZWriteMigrationReceipt(owner.Directory(),shared.value,az_controller_build,journal.Digest(),error),"broker_driver_quote_fixture_receipt");
      AZServiceSnapshot service; AZBrokerDriverService(service,shared.value.envelope.binding);
      AZBrokerDriverAt(service,broker.account,monday); CAZObserveWriter observe;
      AZAssert(observe.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error) && observe.Pump(service,broker.account,error),"broker_driver_quote_observe_started");
      CAZBrokerSessionsDriver driver;
      AZAssert(driver.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error),"broker_driver_quote_configured");
      broker.account.quote_ready=false;
      AZAssert(driver.Pump(service,broker.account,error),"broker_driver_no_quote_begin");
      AZBrokerDriverAt(service,broker.account,monday+3600); broker.account.quote_ready=false;
      AZAssert(driver.Pump(service,broker.account,error),"broker_driver_no_quote_timer");
      AZBrokerDriverAt(service,broker.account,tuesday);
      broker.account.quote.server_epoch=tuesday-1; broker.account.quote.id="previous-day-quote";
      AZAssert(driver.Pump(service,broker.account,error) && driver.Sequence()==1,"broker_driver_no_quote_rollover");
      string raw; CAZObserveFile file;
      AZAssert(file.Read(driver.Directory()+"records.jsonl",raw) && StringFind(raw,"\"tick_count\":0")>=0 && StringFind(raw,"\"tick_first_server\":null")>=0,"broker_driver_timer_no_synthetic_ticks");
      AZBrokerDriverAt(service,broker.account,tuesday+3600); broker.account.quote.envelope.binding.login="999";
      AZAssert(driver.Pump(service,broker.account,error),"broker_driver_unbound_quote_ignored");
      AZBrokerDriverAt(service,broker.account,tuesday+3601); broker.account.quote.server_epoch=tuesday+3585;
      AZAssert(driver.Pump(service,broker.account,error),"broker_driver_stale_quote_ignored");
      AZBrokerDriverAt(service,broker.account,tuesday+3602); broker.account.quote.server_epoch=tuesday+3603;
      AZAssert(driver.Pump(service,broker.account,error),"broker_driver_future_quote_ignored");
      AZBrokerDriverAt(service,broker.account,tuesday+3603); broker.account.quote.spread=7;
      AZAssert(driver.Pump(service,broker.account,error),"broker_driver_invalid_quote_ignored");
      AZBrokerDriverAt(service,broker.account,tuesday+3605); broker.account.quote.server_epoch=tuesday+3600;
      broker.account.quote.id="actual-quote-one";
      AZAssert(driver.Pump(service,broker.account,error),"broker_driver_actual_quote_sampled");
      AZBrokerDriverAt(service,broker.account,tuesday+3606); broker.account.quote.server_epoch=tuesday+3600;
      broker.account.quote.id="actual-quote-one";
      AZAssert(driver.Pump(service,broker.account,error),"broker_driver_duplicate_quote_ignored");
      AZBrokerDriverAt(service,broker.account,tuesday+3607); broker.account.quote.server_epoch=tuesday+3600;
      broker.account.quote.id="actual-quote-two";
      AZAssert(driver.Pump(service,broker.account,error),"broker_driver_same_second_distinct_quote_sampled");
      AZBrokerDriverAt(service,broker.account,wednesday); broker.account.quote.server_epoch=wednesday-1;
      broker.account.quote.id="previous-day-at-rollover";
      AZAssert(driver.Pump(service,broker.account,error) && driver.Sequence()==2,"broker_driver_quotes_finalized");
      AZAssert(file.Read(driver.Directory()+"records.jsonl",raw) && StringFind(raw,"\"tick_count\":2")>=0,"broker_driver_only_unique_valid_quotes_counted");
      AZAssert(StringFind(raw,"\"tick_first_server\":"+IntegerToString(tuesday+3600))>=0 && StringFind(raw,"\"tick_last_server\":"+IntegerToString(tuesday+3600))>=0,"broker_driver_actual_quote_time_preserved");
      journal.Close(); owner.Release(error);
   }
   // Fixture H (ROUND13 Task 3, G3 native boundaries, Python-mirror-only
   // in ROUND8; ROUND20 Item 5 date shift): exact-15s vs 16s quote age,
   // exact active-day-start quote, a fresh pre-day quote excluded from
   // the active day, and a next-day quote counted for its own day, not
   // the day it rolls over from. Pump samples only; NoteTick day
   // refusals already exist in Fixture A. All quote epochs increase,
   // so no writer backward-tick refusal can mask a counting verdict.
   // ROUND20: the counted/next-day pair is Monday/Tuesday, NOT
   // Tuesday/Wednesday. Wednesday is deliberately never the recorded
   // day here: the bootstrap provisions nine Wednesday sessions of
   // each kind, and the 8-session bound (BrokerSessions.mqh, never
   // truncate) refuses Wednesday finalization with
   // broker_session_bound — Fixture A proves that refusal, and the
   // closing assert below retains it in this fixture. Demanding a
   // Wednesday record in this lane therefore contradicted Fixture A
   // and was the sole cause of the two ROUND19 Wednesday failures;
   // no weekday, DST, or calendar rule is involved. Monday and
   // Tuesday each carry one session, so both finalizations succeed.
   {
      CAZExecutionBroker broker; CAZMutableState shared; AZSetup setup; AZReadiness ready;
      AZBrokerDriverFixture(broker,shared,setup,ready,"9787"); CAZOwnership owner; CAZJournal journal;
      AZAssert(AZControllerOpen(owner,journal,shared,error),"g3_boundary_fixture_owned");
      AZAssert(AZWriteMigrationReceipt(owner.Directory(),shared.value,az_controller_build,journal.Digest(),error),"g3_boundary_fixture_receipt");
      AZServiceSnapshot service; AZBrokerDriverService(service,shared.value.envelope.binding);
      AZBrokerDriverAt(service,broker.account,monday); CAZObserveWriter observe;
      AZAssert(observe.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error) && observe.Pump(service,broker.account,error),"g3_boundary_observe_started");
      CAZBrokerSessionsDriver driver;
      AZAssert(driver.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error),"g3_boundary_configured");
      // Pre-day fresh quote: server monday+5, quote monday-1
      // (Sunday 23:59:59, 6 s old, AZQuoteValid-passing) lies before
      // the active day, so Monday begins with zero ticks.
      AZBrokerDriverAt(service,broker.account,monday+5);
      broker.account.quote.server_epoch=monday-1; broker.account.quote.id="g3-pre-day-fresh";
      AZAssert(driver.Pump(service,broker.account,error) && driver.ActiveDay()==monday,"g3_pre_day_fresh_quote_uncounted");
      // Exact active-day start: server monday+10, quote exactly monday.
      AZBrokerDriverAt(service,broker.account,monday+10);
      broker.account.quote.server_epoch=monday; broker.account.quote.id="g3-day-start";
      AZAssert(driver.Pump(service,broker.account,error),"g3_exact_day_start_quote_counted");
      // Exact 15 s: server monday+3615, quote monday+3600 (age 15).
      AZBrokerDriverAt(service,broker.account,monday+3615);
      broker.account.quote.server_epoch=monday+3600; broker.account.quote.id="g3-fifteen-second-quote";
      AZAssert(driver.Pump(service,broker.account,error),"g3_exact_fifteen_second_quote_counted");
      // 16 s: server monday+3631, quote monday+3615 (age 16) ignored.
      AZBrokerDriverAt(service,broker.account,monday+3631);
      broker.account.quote.server_epoch=monday+3615; broker.account.quote.id="g3-sixteen-second-quote";
      AZAssert(driver.Pump(service,broker.account,error),"g3_sixteen_second_quote_ignored");
      // Rollover with a next-day quote: server tuesday+5, quote
      // exactly tuesday (5 s old) finalizes Monday WITHOUT it and
      // counts it for Tuesday instead.
      AZBrokerDriverAt(service,broker.account,tuesday+5);
      broker.account.quote.server_epoch=tuesday; broker.account.quote.id="g3-next-day-start";
      AZAssert(driver.Pump(service,broker.account,error) && driver.Sequence()==1 && driver.ActiveDay()==tuesday,"g3_rollover_excludes_next_day_quote_from_prior_day");
      AZBrokerDriverAt(service,broker.account,wednesday+3600);
      AZAssert(driver.Pump(service,broker.account,error) && driver.Sequence()==2,"g3_tuesday_finalized");
      string raw; CAZObserveFile file;
      AZAssert(file.Read(driver.Directory()+"records.jsonl",raw) && StringFind(raw,"\"tick_count\":2")>=0 && StringFind(raw,"\"tick_first_server\":"+IntegerToString(monday))>=0 && StringFind(raw,"\"tick_last_server\":"+IntegerToString(monday+3600))>=0,"g3_monday_ticks_exact_boundaries_only");
      AZAssert(StringFind(raw,"\"tick_count\":1")>=0 && StringFind(raw,"\"tick_first_server\":"+IntegerToString(tuesday))>=0 && StringFind(raw,"\"tick_last_server\":"+IntegerToString(tuesday))>=0,"g3_tuesday_quote_counted_for_tuesday_only");
      // ROUND20 retained Wednesday bound: the Wednesday Pump above
      // began Wednesday and sampled a Wednesday quote, but finalizing
      // Wednesday must still refuse (nine sessions, 8-session bound)
      // and retain Wednesday with Sequence 2 — the same refusal
      // Fixture A asserts. No Wednesday record is written.
      AZBrokerDriverAt(service,broker.account,thursday+3600);
      AZAssert(!driver.Pump(service,broker.account,error) && driver.Sequence()==2 && driver.ActiveDay()==wednesday,"g3_wednesday_finalize_still_bound_refused");
      journal.Close(); owner.Release(error);
   }
   // Fixture I (ROUND13 Task 3, G3 rollover): a day that rolls over
   // with quote_ready=false finalizes with 0 ticks, and the prior
   // day's ticks do not carry into it. (Fixture G already shows a
   // zero-tick rollover from an unquoted begin; this fixture proves
   // the no-carry-over direction from a day that DID count a tick.)
   {
      CAZExecutionBroker broker; CAZMutableState shared; AZSetup setup; AZReadiness ready;
      AZBrokerDriverFixture(broker,shared,setup,ready,"9788"); CAZOwnership owner; CAZJournal journal;
      AZAssert(AZControllerOpen(owner,journal,shared,error),"g3_unready_fixture_owned");
      AZAssert(AZWriteMigrationReceipt(owner.Directory(),shared.value,az_controller_build,journal.Digest(),error),"g3_unready_fixture_receipt");
      AZServiceSnapshot service; AZBrokerDriverService(service,shared.value.envelope.binding);
      AZBrokerDriverAt(service,broker.account,monday); CAZObserveWriter observe;
      AZAssert(observe.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error) && observe.Pump(service,broker.account,error),"g3_unready_observe_started");
      CAZBrokerSessionsDriver driver;
      AZAssert(driver.Configure(GetPointer(shared),GetPointer(owner),az_controller_build,az_controller_reference,error),"g3_unready_configured");
      AZBrokerDriverAt(service,broker.account,monday+3600);
      AZAssert(driver.Pump(service,broker.account,error) && driver.ActiveDay()==monday,"g3_unready_monday_begins_with_quote");
      AZBrokerDriverAt(service,broker.account,tuesday+3600); broker.account.quote_ready=false;
      AZAssert(driver.Pump(service,broker.account,error) && driver.Sequence()==1 && driver.ActiveDay()==tuesday,"g3_unready_rollover_finalizes_monday");
      AZBrokerDriverAt(service,broker.account,wednesday+3600); broker.account.quote_ready=false;
      AZAssert(driver.Pump(service,broker.account,error) && driver.Sequence()==2 && driver.ActiveDay()==wednesday,"g3_unready_day_finalizes_zero_ticks");
      string raw; CAZObserveFile file; string part="";
      AZAssert(file.Read(driver.Directory()+"records.jsonl",raw) && StringFind(raw,"\"tick_count\":1")>=0,"g3_monday_tick_preserved");
      int pos=StringFind(raw,"\"day_start_server\":"+IntegerToString(tuesday)); if(pos>=0) part=StringSubstr(raw,pos);
      AZAssert(pos>=0 && StringFind(part,"\"tick_count\":0")>=0 && StringFind(part,"\"tick_first_server\":null")>=0 && StringFind(part,"\"tick_last_server\":null")>=0,"g3_unready_day_zero_ticks_no_carryover");
      journal.Close(); owner.Release(error);
   }
   return "\"broker_sessions_driver\":{\"synthetic_fixture\":true,\"retained\":\"broker-sessions-driver-fixture\",\"passed\":"+(az_failures==before ? "true" : "false")+"}";
}
#endif
