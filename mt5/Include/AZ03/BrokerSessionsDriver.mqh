#ifndef AZ03_BROKER_SESSIONS_DRIVER_MQH
#define AZ03_BROKER_SESSIONS_DRIVER_MQH
// Task 15 (broker_trading_days), ROUND6 production driver for BrokerSessions.
//
// The driver owns the production driving sequence for the native writer in
// BrokerSessions.mqh. It invents no parallel ownership, configuration, or
// migration system: it runs only under the EA's established CAZOwnership
// and CAZMutableState, exactly like CAZObserveWriter, and it reuses the
// writer's own chain, bounds, and canonical bytes. Nothing here places an
// order, touches Live, installs an EA, or commits a migration; Live stays
// disabled by the Controller Tester-only guard, and migration stays
// Observe-only.
//
// Gate order (Gate() -> Identity() -> Open/Recover, mirroring Observe):
//   1. Ownership: state/owner pointers valid, owner Held(), journal
//      sequence > 0, journal owner generation == owner generation.
//      Any other instance, a lost owner, or an unclear owner refuses.
//   2. Account: fresh bound snapshot, binding valid and identical to the
//      state binding, connected, complete, server epoch > 0. A lost or
//      changed binding refuses; it is never treated as the same account.
//   3. Configuration: requested mode Observe, confirmed, binding
//      identical to the state binding, build/reference identical to the
//      driver's build/reference, config id/version non-empty. An
//      unconfirmed or default configuration refuses. Once a collection
//      is ready, binding/config/build/reference identity is immutable.
//   4. Migration state: phase committed_native, commit sequence and
//      generation positive, artifact hash valid, reference hash equal
//      to the driver's reference, projection/source-archive hashes
//      valid, source home non-empty. Uncommitted or merely staged
//      migration refuses.
//   5. Fresh service clock: AZServiceClock against the confirmed
//      configuration at the account server epoch, plus produced <= now
//      < service expiry. Machine UTC is never used and a stale cached
//      clock refuses. Every public action re-runs this whole gate, so
//      calling the raw writer from Timer would not be sufficient proof
//      of evidence: a write happens only after ownership + config +
//      migration + clock all pass in the same call.
//   6. Committed migration identity: the current receipt pair in the
//      owner directory is verified (canonical receipt bytes, commit
//      identity, build/reference/provenance, marker), and the Observe
//      original-receipt archive (owner directory + "observe/
//      migration.receipt.json" and its commit marker) is verified the
//      same way. The driver's migration identity is that archive's
//      digest, i.e. the same committed identity the Observe bundle
//      carries, so the broker_sessions adapter's identity check against
//      Observe passes only when both bundles name the same commit.
//      A missing Observe archive refuses: the driver is subordinate to
//      Observe, and the Controller pumps Observe before the driver, so
//      the archive exists whenever Observe itself is collecting.
//   7. Writer recovery: on first Gate the writer is configured with
//      that identity and, when broker_sessions files already exist,
//      Recovered. A failed recovery freezes this driver instance
//      (m_failed); a restart with the same preserved files re-verifies
//      them. Recovery restores committed days only, never the
//      in-progress day's tick accumulation.
//
// Day lifecycle (Pump, called by the Controller Timer after Observe):
//   * Current day, no active day: BeginDay, then sample the snapshot's
//     actual symbol quote. ROUND7: Timer/server-clock progress is never
//     tick evidence. Require quote_ready, exact binding, AZQuoteValid,
//     quote epoch in the active day, and a distinct quote ID. Record
//     the quote's epoch, not account.server_epoch. Missing/stale quotes
//     still allow rollover and a zero-activity record.
//   * Current day == active day: sample a new valid bound quote only.
//     A backward actual tick is refused by the writer and suspends the
//     driver for that call. NoteTick remains an explicit test seam;
//     it is NOT wired in Controller.Tick.
//   * Next server day: FinalizeActive with the current clock (the
//     finalization epoch is the current account server epoch, never a
//     reconstructed one), collecting that day's sessions with
//     AZBrokerSessionCollectDiag, then BeginDay for the new day.
//     Overnight sessions spanning server midnight are handled by the
//     writer's canonicalization (end + 86400 s when the end would not
//     exceed the start) and by the writer's rule that finalization
//     waits until every session has ended; a Pump that arrives before
//     an overnight session ends simply does not finalize yet, and the
//     active day is retained, not repaired.
//   * A day at least two days stale (current day >= active + 2 days):
//     the uncommitted day is discarded with DiscardUncommittedDay and
//     the current day begins. The stale day leaves no record at all:
//     no backfill, no invented ticks, no rewritten chain. The adapter
//     therefore cannot count it as a trading day.
//   * A server day moving backwards refuses and retains the active day.
//   * An Observe chain ending in a gap refuses finalization
//     (broker_driver_observe_gap_pending) until Observe resumes. The
//     gap interval itself is never filled by the driver, and a day
//     finalized after Observe resumes still carries that gap in the
//     Observe chain, so the adapter fails that day's coverage instead
//     of the driver hiding it.
//   * A session-less day is not an error: CollectDiag returns empty
//     trade and quote arrays, and AppendDay records it with null tick
//     epochs and tick count 0, exactly as the writer's empty-day path.
//     The adapter then refuses to count it as a trading day (no trade
//     session), which is the correct verdict, not a driver failure.
//   * A 9th session refuses finalization with broker_session_bound and
//     the per-index diagnostics (see CollectDiag); the active day is
//     retained and no record is written, so a later retry with the
//     same broker sessions still refuses rather than truncating.
//   * An off-midnight day (server-day midnight not a multiple of
//     86400 s) refuses before BeginDay, and a tick outside the active
//     day refuses in NoteTick; both are writer-level refusals that the
//     driver surfaces without repair.
//   * On any gate failure the driver suspends: it writes nothing, it
//     finalizes nothing, and it does not backfill anything missed
//     during the suspension. A later gated Pump resumes forward from
//     the current day only. A writer append/write failure freezes the
//     instance (m_failed) until a restart re-verifies the preserved
//     files, mirroring the Observe writer.
//
// Restart semantics, matching Observe: a clean restart (previous
// driver instance stopped after finalizing, or a new driver instance
// after Recover) restores the committed chain and begins the current
// day only; an unclosed day (previous instance began a day and never
// finalized it) is not recorded by the restarted driver, because
// Recover discards its tick accumulation and the restarted Pump
// begins the current day. The unclosed day is a gap in the day
// sequence, not a repaired record. There is no gap record kind in the
// broker_sessions chain, so "restart_unclosed" itself lives in the
// Observe chain; the driver mirrors it by never backfilling the
// unclosed broker day.
//
// This file is NOT run on Linux: there is no MT5/MetaEditor here.
// Its cases live in BrokerSessionsDriverCases.mqh under the
// broker_sessions suite and are labelled NOT RUN on Linux until a
// Windows lane runs them.
#include "BrokerSessions.mqh"
class CAZBrokerSessionsDriver
{
private:
   CAZMutableState *m_state; CAZOwnership *m_owner; CAZBrokerSessionsWriter m_writer;
   CAZObserveFile m_native; CAZObserveFile *m_file;
   string m_build,m_reference,m_binding,m_config_id,m_config_version,m_migration,m_directory,m_diagnostics;
   // Operating clock (Controller only): runtime pointer (no ownership
   // change), retained lineages and checkpoint copy. Gate refuses
   // operating frames outright when any is absent.
   CAZClockRuntime *m_clock_runtime; AZClockLineage m_lineages[]; bool m_lineages_set;
   AZOperatingClockCheckpoint m_checkpoint; bool m_checkpoint_set;
   long m_active_day,m_active_weekday,m_discarded_day; string m_active_date;
   bool m_configured,m_ready,m_failed,m_suspended,m_writer_configured,m_writer_recovered;
   string BindingJson(const AZBinding &b)
   { return "{\"login\":"+AZObserveString(b.login)+",\"magic\":"+AZObserveString(b.magic)+",\"server\":"+AZObserveString(b.server)+",\"symbol\":"+AZObserveString(b.symbol)+"}"; }
   bool ReceiptCheck(const string raw,const string marker,const bool archive,string &digest,AZError &error)
   {
      digest="";
      if(!AZTextDigest(raw,digest)) return AZFail(error,"broker_driver_migration_receipt","migration receipt digest failed");
      long sequence=0,generation=0,commit_sequence=0,commit_generation=0;
      string payload,artifact,reference,source_archive,projection,source_home,build,schema,state,mode,server,login,symbol,magic;
      if(!AZMigrationJsonLong(raw,"journal_sequence",sequence,error) || !AZMigrationJsonLong(raw,"owner_generation",generation,error) ||
         !AZMigrationJsonLong(raw,"commit_sequence",commit_sequence,error) || !AZMigrationJsonLong(raw,"commit_generation",commit_generation,error) ||
         !AZMigrationJsonText(raw,"journal_payload_sha256",payload,error) || !AZObserveHash(payload) ||
         !AZMigrationJsonText(raw,"artifact_hash",artifact,error) || !AZMigrationJsonText(raw,"reference_sha256",reference,error) ||
         !AZMigrationJsonText(raw,"source_archive_sha256",source_archive,error) || !AZMigrationJsonText(raw,"projection_sha256",projection,error) ||
         !AZMigrationJsonText(raw,"source_home",source_home,error) || !AZMigrationJsonText(raw,"build_hash",build,error) ||
         !AZMigrationJsonText(raw,"schema",schema,error) || !AZMigrationJsonText(raw,"state",state,error) ||
         !AZMigrationJsonText(raw,"mode",mode,error) ||
         !AZMigrationJsonText(raw,"server",server,error) || !AZMigrationJsonText(raw,"login",login,error) ||
         !AZMigrationJsonText(raw,"symbol",symbol,error) || !AZMigrationJsonText(raw,"magic",magic,error))
         return false;
      AZState s=m_state.value;
      if(schema!="az03.migration.commit.v1" || state!="committed_native" || mode!="Observe" ||
         server!=s.envelope.binding.server || login!=s.envelope.binding.login || symbol!=s.envelope.binding.symbol || magic!=s.envelope.binding.magic ||
         artifact!=s.migration.artifact_hash || reference!=m_reference || source_archive!=s.migration.source_archive_sha256 ||
         projection!=s.migration.projection_sha256 || source_home!=s.migration.source_home || build!=m_build ||
         commit_sequence!=s.migration.commit_sequence || commit_generation!=s.migration.commit_generation)
         return AZFail(error,"broker_driver_migration_receipt","migration receipt binding/build/reference/provenance/commit identity differs");
      uchar checkpoint_bytes[]; string checkpoint_digest;
      if(!AZMigrationCheckpointBytes(s.migration,checkpoint_bytes,error) || !AZBinaryDigest(checkpoint_bytes,checkpoint_digest)) return false;
      AZState expected=s; expected.journal.sequence=sequence; expected.journal.owner_generation=generation;
      if(raw!=AZMigrationReceiptJson(expected,m_build,payload,checkpoint_digest))
         return AZFail(error,"broker_driver_migration_receipt","migration receipt canonical bytes differ; never rewritten");
      if(archive)
      {
         if(marker!="{\"schema\":1,\"sha256\":"+AZObserveString(digest)+"}")
            return AZFail(error,"broker_driver_migration_archive","original migration receipt commit marker differs");
         if(sequence<s.migration.commit_sequence || generation<s.migration.commit_generation ||
            sequence>s.journal.sequence || generation>s.journal.owner_generation)
            return AZFail(error,"broker_driver_migration_archive","original migration receipt sequence/generation outside the committed range");
      }
      else
      {
         if(marker!="{\"schema\":1,\"sha256\":"+AZJsonString(digest)+",\"sequence\":"+IntegerToString(sequence)+",\"owner_generation\":"+IntegerToString(generation)+"}")
            return AZFail(error,"broker_driver_migration_receipt","current migration receipt commit marker differs");
         if(generation!=m_owner.Generation() || sequence>s.journal.sequence)
            return AZFail(error,"broker_driver_migration_receipt","current migration receipt is not the current owner generation or journal sequence");
      }
      return true;
   }
   bool MigrationIdentity(AZError &error)
   {
      string raw,marker,digest,archive,archive_marker,archive_digest;
      if(!m_file.Read(m_owner.Directory()+"migration.commit.json",raw) || !m_file.Read(m_owner.Directory()+"migration.commit.json.commit",marker))
         return AZFail(error,"broker_driver_migration_uncommitted","current committed native migration receipt pair required");
      if(!ReceiptCheck(raw,marker,false,digest,error)) return false;
      if(!m_file.Read(m_owner.Directory()+"observe/migration.receipt.json",archive) ||
         !m_file.Read(m_owner.Directory()+"observe/migration.receipt.commit.json",archive_marker))
         return AZFail(error,"broker_driver_observe_archive_missing","Observe original migration receipt archive required; run Observe first");
      if(!ReceiptCheck(archive,archive_marker,true,archive_digest,error)) return false;
      string identity="{\"commit_generation\":"+IntegerToString(m_state.value.migration.commit_generation)+
         ",\"commit_sequence\":"+IntegerToString(m_state.value.migration.commit_sequence)+
         ",\"receipt_sha256\":"+AZObserveString(archive_digest)+"}";
      if(m_ready && identity!=m_migration)
         return AZFail(error,"broker_driver_migration_changed","committed migration identity changed during collection");
      m_migration=identity; return true;
   }
   bool Gate(const AZServiceSnapshot &service,const AZAccountSnapshot &account,AZError &error)
   {
      if(CheckPointer(m_state)==POINTER_INVALID || CheckPointer(m_owner)==POINTER_INVALID || !m_owner.Held() ||
         m_state.value.journal.sequence<=0 || m_state.value.journal.owner_generation!=m_owner.Generation())
         return AZFail(error,"broker_driver_owner","owned committed current-generation state required");
      AZState state=m_state.value; AZLocalConfiguration c=state.controls.configuration;
      if(!AZBindingValid(state.envelope.binding) || !AZBindingSame(account.envelope.binding,state.envelope.binding) ||
         !account.connected || !account.complete || account.server_epoch<=0)
         return AZFail(error,"broker_driver_account","fresh connected complete bound broker snapshot required");
      if(state.controls.requested_mode!="Observe" || !c.confirmed || !AZBindingSame(c.binding,state.envelope.binding) ||
         c.build_hash!=m_build || c.reference_hash!=m_reference || StringLen(c.id)==0 || StringLen(c.version)==0)
         return AZFail(error,"broker_driver_configuration","confirmed bound Observe configuration/build/reference required");
      if(m_ready && (BindingJson(c.binding)!=m_binding || c.id!=m_config_id || c.version!=m_config_version))
         return AZFail(error,"broker_driver_configuration_changed","existing collection identity is immutable");
      if(state.migration.phase!="committed_native" || state.migration.commit_sequence<=0 || state.migration.commit_generation<=0 ||
         state.migration.commit_sequence>=9007199254740992 || state.migration.commit_generation>=9007199254740992)
         return AZFail(error,"broker_driver_migration","actual committed_native migration required");
      if(!AZObserveHash(state.migration.artifact_hash) || state.migration.reference_sha256!=m_reference ||
         !AZObserveHash(state.migration.projection_sha256) || !AZObserveHash(state.migration.source_archive_sha256) ||
         StringLen(state.migration.source_home)==0)
         return AZFail(error,"broker_driver_migration_provenance","complete migration source/artifact/reference provenance required");
      datetime utc=0;
      // Operating frames require the bound runtime, lineages and
      // checkpoint and validate through the runtime-taking overload
      // plus the effective view; absent runtime/lineages, refuse
      // fail-closed (never fall back to historical). Historical
      // frames keep the old path byte-for-byte.
      if(AZServiceHasOperating(service))
      {
         if(CheckPointer(m_clock_runtime)==POINTER_INVALID || !m_lineages_set || !m_checkpoint_set)
            return AZFail(error,"broker_driver_operating_unbound","operating service requires bound runtime, lineages and checkpoint");
         AZClockMap effective;
         if(!AZOperatingView(c.clock,m_lineages,effective,error)) return false;
         if(!account.quote_ready || !AZServiceClock(service,c,m_checkpoint,m_clock_runtime,account.quote,error) || !AZMapTime(account.server_epoch,effective,utc,error) ||
            service.produced_server<=0 || service.produced_server>account.server_epoch || account.server_epoch>=service.expires_server)
            return AZFail(error,"broker_driver_clock","current bound native operating service clock required; never infer local time");
      }
      else if(!AZServiceClock(service,c,account.server_epoch,error) || !AZMapTime(account.server_epoch,c.clock,utc,error) ||
         service.produced_server<=0 || service.produced_server>account.server_epoch || account.server_epoch>=service.expires_server)
         return AZFail(error,"broker_driver_clock","current bound native service clock required; never infer local time");
      if(!MigrationIdentity(error)) return false;
      if(!m_ready) { m_binding=BindingJson(c.binding); m_config_id=c.id; m_config_version=c.version; }
      if(!m_writer_configured)
      {
         if(!m_writer.Configure(m_directory,m_binding,m_build,m_reference,m_config_id,m_config_version,m_migration,error,m_file)) return false;
         m_writer_configured=true;
      }
      if(!m_writer_recovered)
      {
         bool exists=FileIsExist(m_directory+"manifest.json",FILE_COMMON) || FileIsExist(m_directory+"manifest.commit.json",FILE_COMMON) || FileIsExist(m_directory+"records.jsonl",FILE_COMMON);
         if(exists && !m_writer.Recover(error)) { m_failed=true; return false; }
         m_writer_recovered=true;
      }
      m_ready=true; return true;
   }
   bool ObserveTrailingKind(string &kind,AZError &error)
   {
      kind=""; string raw;
      if(!m_file.Read(m_owner.Directory()+"observe/records.jsonl",raw) || StringLen(raw)==0)
         return AZFail(error,"broker_driver_observe_chain","Observe chain required before broker day finalization");
      int end=StringLen(raw);
      if(StringSubstr(raw,end-1)=="\n") end--;
      int start=end;
      while(start>0 && StringGetCharacter(raw,start-1)!='\n') start--;
      string last=StringSubstr(raw,start,end-start);
      if(!AZObserveText(last,"kind",kind) || StringLen(kind)==0)
         return AZFail(error,"broker_driver_observe_chain","Observe trailing record kind unreadable; finalization refused");
      return true;
   }
   bool BeginActive(const long day_start,const int weekday,const string date,AZError &error)
   {
      if(!m_writer.BeginDay(day_start,error)) return false;
      m_active_day=day_start; m_active_weekday=weekday; m_active_date=date; return true;
   }
   string m_last_quote_id;
   bool SampleQuote(const AZAccountSnapshot &account,AZError &error)
   {
      // Timer/server-clock progress is not proof of symbol activity. Missing
      // quotes do not stop rollover: a zero-activity day is valid to record,
      // but cannot satisfy the adapter's trading-day evidence gate.
      AZQuote q=account.quote;
      if(!account.quote_ready || !AZBindingSame(q.envelope.binding,account.envelope.binding) ||
         !AZQuoteValid(q,account.envelope.binding.symbol,account.server_epoch) ||
         q.server_epoch<m_active_day || q.server_epoch>=m_active_day+86400 || q.id==m_last_quote_id) return true;
      if(!m_writer.NoteTick(q.server_epoch,error)) return false;
      m_last_quote_id=q.id; return true;
   }
   bool FinalizeActive(const AZServiceSnapshot &service,const AZAccountSnapshot &account,AZError &error)
   {
      if(m_active_day==0) return true;
      string kind;
      if(!ObserveTrailingKind(kind,error)) return false;
      if(kind=="gap")
         return AZFail(error,"broker_driver_observe_gap_pending","Observe chain ends in a gap; broker day finalization refused until Observe resumes; no backfill");
      AZBrokerSession trade[],quote[]; string diag;
      if(!AZBrokerSessionCollectDiag(m_state.value.envelope.binding.symbol,(int)m_active_weekday,m_active_day,trade,quote,diag,error))
      { m_diagnostics=diag; return false; }
      m_diagnostics=diag;
      if(StringLen(service.clock_proof_id)==0 || StringLen(service.clock.id)==0 ||
         service.clock_expires_server<=account.server_epoch || service.clock_expires_server>account.server_epoch+600)
         return AZFail(error,"broker_driver_clock","finalization clock proof must be fresh within the 600s window");
      if(!m_writer.AppendDay(m_active_day,(int)m_active_weekday,m_active_date,trade,quote,account.server_epoch,service.clock_proof_id,service.clock.id,service.clock_expires_server,error))
      {
         if(error.code=="broker_session_append" || error.code=="broker_session_write") m_failed=true;
         return false;
      }
      m_active_day=0; m_active_weekday=0; m_active_date=""; return true;
   }
public:
   CAZBrokerSessionsDriver() { m_state=NULL; m_owner=NULL; m_file=NULL; m_active_day=0; m_active_weekday=0; m_discarded_day=0; m_configured=false; m_ready=false; m_failed=false; m_suspended=false; m_writer_configured=false; m_writer_recovered=false; m_clock_runtime=NULL; m_lineages_set=false; m_checkpoint_set=false; }
   // Operating wiring (Controller only; pointer ownership unchanged).
   void SetClockRuntime(CAZClockRuntime *runtime) { m_clock_runtime=runtime; }
   void SetOperatingCheckpoint(const AZOperatingClockCheckpoint &checkpoint) { m_checkpoint=checkpoint; m_checkpoint_set=true; }
   bool SetOperatingLineages(const AZClockLineage &lineages[],AZError &error)
   {
      if(CheckPointer(m_state)==POINTER_INVALID) return AZFail(error,"broker_driver_unbound","operating lineages require bound state");
      AZClockMap effective; if(!AZOperatingView(m_state.value.controls.configuration.clock,lineages,effective,error)) return false;
      int n=ArraySize(lineages); ArrayResize(m_lineages,n); for(int i=0;i<n;i++) m_lineages[i]=lineages[i];
      m_lineages_set=true; return true;
   }
   bool Configure(CAZMutableState *state,CAZOwnership *owner,const string build,const string reference,AZError &error,CAZObserveFile *file=NULL)
   {
      if(m_configured || CheckPointer(state)==POINTER_INVALID || CheckPointer(owner)==POINTER_INVALID || !owner.Held() || !AZObserveHash(build) || !AZObserveHash(reference))
         return AZFail(error,"broker_driver_configuration","owned driver and lowercase SHA256 build/reference required");
      m_state=state; m_owner=owner; m_build=build; m_reference=reference; m_directory=owner.Directory()+"broker_sessions/";
      m_file=file==NULL ? GetPointer(m_native) : file; m_active_day=0; m_active_weekday=0; m_active_date=""; m_discarded_day=0;
      m_diagnostics=""; m_configured=true; m_ready=false; m_failed=false; m_suspended=false; m_writer_configured=false; m_writer_recovered=false; return true;
   }
   void Suspend() { m_suspended=true; }
   bool Pump(const AZServiceSnapshot &service,const AZAccountSnapshot &account,AZError &error)
   {
      if(m_failed) return AZFail(error,"broker_driver_uncertain","preserved driver requires restart verification");
      if(!Gate(service,account,error)) { m_suspended=true; return false; }
      long day_start=0; int weekday=-1; string date="";
      if(!AZBrokerServerDay(account.server_epoch,day_start,weekday,date,error)) { m_suspended=true; return false; }
      if(day_start<=0 || day_start%86400!=0) { m_suspended=true; return AZFail(error,"broker_driver_off_midnight","server-day midnight must be a multiple of 86400s; off-midnight day refused"); }
      if(m_active_day==0)
      {
         if(!BeginActive(day_start,weekday,date,error)) { m_suspended=true; return false; }
         if(!SampleQuote(account,error)) { m_suspended=true; return false; }
      }
      else if(day_start==m_active_day)
      {
         if(!SampleQuote(account,error)) { m_suspended=true; return false; }
      }
      else if(day_start>m_active_day)
      {
         if(day_start>=m_active_day+172800)
         {
            long discarded=m_active_day;
            if(!m_writer.DiscardUncommittedDay(error)) { m_suspended=true; return false; }
            m_active_day=0; m_active_weekday=0; m_active_date=""; m_discarded_day=discarded;
            m_diagnostics="discarded_day="+IntegerToString(discarded)+"; stale uncommitted day left unrecorded; no backfill; ";
            if(!BeginActive(day_start,weekday,date,error)) { m_suspended=true; return false; }
            if(!SampleQuote(account,error)) { m_suspended=true; return false; }
         }
         else
         {
            if(!FinalizeActive(service,account,error)) { m_suspended=true; return false; }
            if(!BeginActive(day_start,weekday,date,error)) { m_suspended=true; return false; }
            if(!SampleQuote(account,error)) { m_suspended=true; return false; }
         }
      }
      else
      {
         m_suspended=true; return AZFail(error,"broker_driver_day","server day moved backwards; active day retained, no repair");
      }
      m_suspended=false; return true;
   }
   bool NoteTick(const AZServiceSnapshot &service,const AZAccountSnapshot &account,const long tick_epoch,AZError &error)
   {
      if(m_failed) return AZFail(error,"broker_driver_uncertain","preserved driver requires restart verification");
      if(!Gate(service,account,error)) { m_suspended=true; return false; }
      if(m_active_day==0) { m_suspended=true; return AZFail(error,"broker_driver_day","Pump must begin the server day before tick accumulation"); }
      // ROUND6 Stage 3 F2 (before any OnTick wiring; NoteTick is still
      // not wired in Controller.Tick): a tick epoch after the account
      // server epoch refuses, so a future tick cannot set tick_last
      // ahead of real time and wedge later Timer ticks (which would
      // then refuse as backward) until the server epoch passes it.
      // Pump samples actual validated quotes; this explicit seam remains
      // unwired in Controller.Tick and retains the future-epoch bound.
      if(tick_epoch>account.server_epoch) { m_suspended=true; return AZFail(error,"broker_driver_tick_future","tick epoch is after the account server epoch; future tick refused"); }
      long tick_day=0; int weekday=-1; string date="";
      if(!AZBrokerServerDay(tick_epoch,tick_day,weekday,date,error)) { m_suspended=true; return false; }
      if(tick_day!=m_active_day) { m_suspended=true; return AZFail(error,"broker_driver_tick_day","tick belongs to a different server day; Pump must roll over first"); }
      if(!m_writer.NoteTick(tick_epoch,error)) { m_suspended=true; return false; }
      m_suspended=false; return true;
   }
   bool Finalize(const AZServiceSnapshot &service,const AZAccountSnapshot &account,AZError &error)
   {
      if(m_failed) return AZFail(error,"broker_driver_uncertain","preserved driver requires restart verification");
      if(!Gate(service,account,error)) { m_suspended=true; return false; }
      if(m_active_day==0) { m_suspended=false; return true; }
      if(!FinalizeActive(service,account,error)) { m_suspended=true; return false; }
      m_suspended=false; return true;
   }
   long Sequence() { return m_writer.Sequence(); }
   long DayCount() { return m_writer.DayCount(); }
   long ActiveDay() { return m_active_day; }
   long DiscardedDay() { return m_discarded_day; }
   bool Suspended() { return m_suspended; }
   bool Failed() { return m_failed; }
   string Diagnostics() { return m_diagnostics; }
   string Directory() { return m_directory; }
};
#endif
