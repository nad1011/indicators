# ROUND6 Stage 2 — Production BrokerSessions driver (IMPLEMENTER report)

- **Tree:** `~/workspace/az03/d226a27/` (ROUND5 head `d226a27e1a5978f381e1af2803358462c8fe24cc`,
  branch `feature/az03-native-mql5`, repo `nad1011/indicators`). Local work only.
- **No push, no PR, no merge. No Live, no AlgoTrading, no production EA
  install/attach, no MT5 migration commit, no cutover, no real Telegram
  send, no evaluation orders, no demo/evaluation ownership mixing, no
  halt/ledger deletion, no strategy parameter change.** TP 2.25R,
  structural SL `max(tick, 0.25 original ATR)`, price risk near/not over
  planned 100 USD at entry quote (fees/swap/slippage separate), regional
  locks, liquidity BE rules, and manual SLTP-only rules are untouched;
  this stage touches no strategy code at all.
- **This is NOT a release certificate and NOT Task 15 complete.**
  `release_certified` stays false, Live stays disabled, EffectiveLive
  stays Tester-only, and the production trust pin stays empty. The
  driver produces evidence through the *existing* broker_trading_days
  adapter; it does not create a new acceptance lane (see §6).
- **Status of this stage:** code + Python tests complete and run on
  Linux; native code is written but **NOT compiled and NOT run** here
  (no PowerShell, no MT5/MetaEditor on this VM). No skipped native
  test is marked PASS anywhere in this report.

## 1. Design — gates in order

The driver is `CAZBrokerSessionsDriver` in
`mt5/Include/AZ03/BrokerSessionsDriver.mqh`. It invents no parallel
ownership system: it holds the EA's own `CAZMutableState*` and
`CAZOwnership*` (the same pointers `CAZObserveWriter` holds) and it
drives the existing `CAZBrokerSessionsWriter`. Its gate order mirrors
the native Observe writer's `Gate() -> Identity() -> Open()` discipline,
and **every public action re-runs the whole gate**, so calling the raw
writer from Timer would not be sufficient proof of evidence — a write
happens only after all of the following pass in the same call:

1. **Ownership.** State/owner pointers valid, owner `Held()`, journal
   sequence > 0, journal owner generation == owner generation.
   Another instance, a lost owner, or an unclear owner refuses with
   `broker_driver_owner`. No demo/evaluation ownership mixing: the
   driver never acquires ownership itself; `Configure()` refuses
   unless the EA's owner is already held.
2. **Account.** Fresh bound snapshot: binding valid and identical to
   the state binding, connected, complete, server epoch > 0. A lost or
   changed binding refuses with `broker_driver_account` and is never
   treated as the same account.
3. **Configuration.** Requested mode `Observe`, confirmed, binding
   identical to the state binding, build/reference identical to the
   driver's build/reference, config id/version non-empty. An
   unconfirmed or default configuration refuses with
   `broker_driver_configuration`. Once a collection is ready,
   binding/config/build/reference identity is immutable
   (`broker_driver_configuration_changed`).
4. **Migration state.** Phase `committed_native`, commit sequence and
   generation positive, artifact hash valid, reference hash equal to
   the driver's reference, projection/source-archive hashes valid,
   source home non-empty. Merely staged or imported migration refuses
   (`broker_driver_migration` / `broker_driver_migration_provenance`).
5. **Fresh service clock.** `AZServiceClock` against the confirmed
   configuration at the account server epoch, plus
   produced <= now < service expiry, and `AZMapTime` against the
   confirmed clock map. Machine UTC is never used; a stale cached
   clock refuses (`broker_driver_clock` and the clock error codes
   from `AZServiceClock` itself).
6. **Committed migration identity.** The current receipt pair in the
   owner directory (`migration.commit.json` + `.commit`) is verified:
   canonical receipt bytes reconstructed with
   `AZMigrationReceiptJson` (commit identity, build, reference,
   source/projection provenance, binding, mode, state), marker with
   current sequence/generation, generation == owner generation.
   Then the Observe original-receipt archive
   (`observe/migration.receipt.json` + `migration.receipt.commit.json`)
   is verified the same way (canonical bytes, digest marker,
   sequence/generation inside the committed range). The driver's
   migration identity is that archive's digest:
   `{"commit_generation":…, "commit_sequence":…, "receipt_sha256":
   <archive digest>}` — the same committed identity the Observe
   bundle carries, so the `broker_sessions` adapter's identity check
   against Observe passes only when both bundles name the same
   commit. A missing Observe archive refuses with
   `broker_driver_observe_archive_missing`: the driver is subordinate
   to Observe, and the Controller pumps Observe before the driver in
   the same Timer tick, so the archive exists whenever Observe itself
   is collecting. No uncommitted/unstaged migration state can pass
   this step.
7. **Writer recovery.** On first Gate the writer is configured with
   that identity (directory `owner.Directory() + "broker_sessions/"`,
   binding JSON in Observe format, build, reference, config
   id/version, migration identity) and, when broker_sessions files
   already exist, `Recover()`ed. A failed recovery freezes this
   driver instance (`m_failed`); only a restart re-verifies the
   preserved files. Recovery restores committed days only, never the
   in-progress day's tick accumulation.

On any gate failure the driver **suspends**: it writes nothing,
finalizes nothing, and backfills nothing missed during the
suspension. A later gated Pump resumes forward from the current day
only. A writer append/write failure freezes the instance until a
restart re-verifies the preserved files, mirroring the Observe writer.

### Day lifecycle (`Pump`, called by Controller Timer after Observe)

- No active day: `BeginDay` for the current server day (derived with
  `AZBrokerServerDay` from the account server epoch) plus a
  Timer-cadence tick at that epoch. `NoteTick(service, account,
  tick_epoch)` additionally accepts an explicit tick epoch for a
  future OnTick wiring, under the same gates; it is not wired into
  `Controller.Tick()` in this stage (see §7).
- Current day == active day: `NoteTick` at the account server epoch.
- Next server day: `FinalizeActive` with the **current** clock
  (finalization epoch is the current account server epoch, never a
  reconstructed one), collecting that day's sessions with
  `AZBrokerSessionCollectDiag`, then `BeginDay` for the new day.
- A day at least two days stale (current day >= active + 2 days):
  `DiscardUncommittedDay` drops the uncommitted day with no record,
  and the current day begins. The stale day is a gap, not a backfill.
- A server day moving backwards refuses and retains the active day.
- `Finalize(service, account)` is the explicit finalize path used by
  `Controller.Shutdown()` on a best-effort basis (see §2); with no
  active day it is a no-op success.

## 2. Files changed

| File | Change |
| --- | --- |
| `mt5/Include/AZ03/BrokerSessionsDriver.mqh` | **New.** Production driver (above). |
| `mt5/Include/AZ03/BrokerSessions.mqh` | Added `AZBrokerSessionCollectDiag` + `AZBrokerSessionQueryDiag` (per-index diagnostics, same bounds as `AZBrokerSessionCollect`, which is unchanged) and `CAZBrokerSessionsWriter::DiscardUncommittedDay` (drops an uncommitted day without writing or touching the chain). Header comment updated to name the driver. No existing function was changed. |
| `mt5/Include/AZ03/Controller.mqh` | Wires the driver: `#include`, member `m_broker_driver`, `Configure` in `Init` (after Observe, same build/reference/owner/state), `Pump` + `broker_sessions` health status in `Timer` after the Observe Pump (failure is a waiting component, never poisons the Controller), best-effort `Finalize` in `Shutdown` after Observe `Stop` (a stale clock or Observe gap at shutdown leaves the day unclosed, as documented). [Stage 3 correction 2026-10-30, original wording kept for audit: that shutdown-gap wording is inaccurate -- Observe `Stop()` first converts a trailing gap to gap + heartbeat + stop, so the driver CAN finalize at shutdown; a stale clock still leaves the day unclosed, but a gap does not reliably do so, and the gap stays in the Observe chain for the adapter to fail any day it overlaps. Shutdown order is NOT reordered in Stage 3; see `Controller.mqh` Shutdown comment and the Stage 3 report.] No strategy, execution, or management logic touched. |
| `mt5/Tests/AZ03/BrokerSessionsDriverCases.mqh` | **New.** Native driver cases, 55 asserts (see §4). |
| `mt5/Experts/AZ03Harness.mq5` | Includes the driver cases and appends them to `extra_cases` under the existing `AZ03_BROKER_SESSIONS_SUITE` macro, so they run as part of the broker_sessions suite, not as a new suite. |
| `mt5/Tests/AZ03/suites.json` | `broker_sessions` case_count 35 → **90** (35 writer + 55 driver). Total across 19 suites: 2964 → **3019**. No other suite changed. |
| `src/az03_native/broker_driver.py` | **New.** Python logic mirror of the driver's gates and day lifecycle (see §5). It is not a producer and never writes a bundle; the native MQL driver is authoritative for canonical receipt bytes and `AZMapTime`. |
| `tests/test_az03_native_broker_driver.py` | **New.** 34 Python tests (see §5). |
| `docs/handoffs/2026-10-28-az03-native/continuation/round6-stage2-broker-driver-report.md` | This report. |

Files **not** changed, deliberately: `src/az03_native/certificate.py`
(no new lane, no Telegram/installer gate, no schema field — see §6),
`contracts/az03-native-v1.schema.json`, `scripts/test_az03_mql5.ps1`
(same suite, same retained writer artifacts; the driver fixture is
retained via the suite's state copy plus the explicit
`broker-sessions-driver-fixture/` copy in Fixture A), and every
ROUND5 broker_sessions fix (midnight label, 9th-session probe,
BeginDay/Configure/off-midnight/backward-tick refusals, empty-array
recovery, suite-macro validator check) — none regressed, none
re-opened.

## 3. ROUND5 fixes preserved

The driver builds on, and does not re-implement, the writer: server
midnight must be a multiple of 86400 s (driver refuses
`broker_driver_off_midnight` before `BeginDay`, and the writer refuses
non-midnight days itself); the 9th session is probed at index 8 and
refused, never truncated; BeginDay-before-Configure, off-midnight
day, and backward ticks are refused by the writer and surfaced by
the driver; session-less days go through the writer's empty-array
path; the `AZ03_BROKER_SESSIONS_SUITE` macro still gates the suite
in the runner. The only writer additions are additive (diagnostics,
discard); no bound, check, or canonical rule was loosened.

## 4. Behaviour coverage — code path and test

Each behaviour below has a native code path in the driver/writer and
a test. "Native" = `BrokerSessionsDriverCases.mqh` (NOT RUN on Linux);
"Python" = `test_az03_native_broker_driver.py` (run, §5).

| Behaviour | Native code path | Native test | Python mirror test |
| --- | --- | --- | --- |
| Ownership: only EA-held ownership; unclear/other instance refuses | `Gate` step 1; `Configure` refuses unless owner held | Gate refusals are exercised via the owned fixture (all fixtures open ownership first); a competing owner is already refused by `CAZOwnership` itself and is covered by existing controller cases | `gate_driver` ownership cases (not held, journal seq 0, generation mismatch) |
| Confirmed configuration only; build/reference/config identity match before any write | `Gate` steps 3 + 7; writer `Configure` identity | `broker_driver_unconfirmed_refused` (and no manifest is created), config identity immutability is enforced by `Gate` on every Pump | Gate config cases (unconfirmed, build/reference/id mismatch, `Live` mode) |
| Committed migration identity recorded and checked; mismatch or uncommitted/staged refuses | `Gate` steps 4 + 6 (`ReceiptCheck`, `MigrationIdentity`); writer manifest/record migration field | `broker_driver_uncommitted_migration_refused`, `broker_driver_missing_observe_archive_refused` (exact code `broker_driver_observe_archive_missing`, no manifest) | Migration identity cases (pass + archive digest, missing archive, archive commit/marker mismatch, current generation mismatch) |
| Fresh service clock gate on every action; raw writer from Timer is not sufficient proof | `Gate` step 5 on every `Pump`/`NoteTick`/`Finalize`; finalization clock window re-checked in `FinalizeActive` | `broker_driver_stale_clock_refused` | Gate clock cases (expired, 600 s window, wrong source, changed map, produced > now, absent) |
| Freeze on gate failure: no repair, no backfill | `Pump`/`NoteTick`/`Finalize` set `m_suspended` and return false without writing; `FinalizeActive` failures retain the active day | `broker_driver_suspension_recovers_without_repair` (next gated Pump resumes; refused tick stays uncounted), stale and gap fixtures below | Suspension is asserted in backward-tick, gap, and bound tests (active day retained, sequence unchanged) |
| Tick handling: in-day ticks accumulate; backward tick refused | Writer `NoteTick`; driver `NoteTick`/`Pump` | `broker_driver_backward_tick_refused`, `broker_driver_tick_before_day_refused`, `broker_driver_tick_after_day_refused` | Backward-tick (not counted, later forward tick succeeds), outside-day, and pump backward-tick tests |
| Restart: unclosed day → gap (not recorded); clean restart → restarted start only, no duplicate | Writer `Recover` (discards in-progress ticks) + driver `Pump` beginning the current day; no gap record kind exists in the broker_sessions chain, so `restart_unclosed` itself lives in the Observe chain and the driver mirrors it by never backfilling the unclosed broker day | Fixture D `broker_driver_unclosed_monday_never_recorded` + `broker_driver_unclosed_tuesday_recorded` (sequence 1, Tuesday only); Fixture C `broker_driver_clean_restart_no_duplicate` (sequence stays 1) | `test_unclosed_restart_never_backfills_unclosed_day`, `test_clean_restart_restores_chain_without_duplicate` |
| Finalizing a previous day with the current clock, including overnight sessions spanning server midnight | `Pump` rollover → `FinalizeActive` (captured = current account epoch; writer canonicalization adds 86400 s to an overnight end; writer waits until every session has ended, so an early Pump simply does not finalize yet) | `broker_driver_monday_finalized_on_tuesday` (Monday 0–86400 session finalized at Tuesday+3600) and `broker_driver_tuesday_finalized_on_wednesday` | `test_pump_rollover_finalizes_previous_day_with_current_clock`, `test_overnight_session_finalizes_at_its_end` (82800→3600 session, end day+90000; finalize at day+88200 refused, at day+90000 succeeds) |
| Lost binding or an Observe gap fails closed, NO backfill, NO silent repair | Binding: `Gate` step 2. Observe gap: `FinalizeActive` reads the Observe trailing record kind and refuses `broker_driver_observe_gap_pending`; the gap stays in the Observe chain for the adapter to fail that day's coverage. A gap that persists past the rollover window becomes a stale-day discard (§1), still with no record. | `broker_driver_wrong_account_refused` (no manifest); Fixture F: trailing Observe gap created via the Observe writer's fail-on-2 path, then `broker_driver_gap_finalize_refused_no_backfill` (sequence 0, active day retained) | `test_observe_trailing_gap_refuses_finalize_and_resume_keeps_gap_visible` (finalize after Observe resumes succeeds in the tracker, but the gap remains in the Observe chain — see the adapter integration note below) |
| Session-less days (empty-array recovery path) | `CollectDiag` returns empty arrays; writer `AppendDay` records null ticks / count 0; driver does not treat empty sessions as an error | Writer-level empty-day publish/recovery is already covered by the existing 35 writer cases (`broker_session_empty_day_publish`, `broker_session_empty_day_recovery`); the driver cannot reach a session-less day through the fixture symbol (the bootstrap provisions a trade session for every weekday), so no new native driver case fabricates one — see the explicit split in §7 | `test_session_less_day_records_but_is_not_a_session_day` (tracker) + adapter integration test below (session-less bundle counts 0 trading days) |
| 9th-session refusal | `AZBrokerSessionCollectDiag` (index 8 present → `broker_session_bound`, diagnostics kept); `FinalizeActive` retains the active day | `broker_driver_ninth_session_finalize_refused` (sequence stays 2, active day stays Wednesday) + `broker_driver_ninth_session_diagnostic_names_index` (`trade index=8 present`) | `test_ninth_session_refused_with_per_index_diagnostic` + `diagnose_sessions` bound test |
| Off-midnight and backward-tick refusal | Driver `broker_driver_off_midnight` check + writer day/tick refusals | Off-midnight at writer level is covered by existing writer cases (`broker_session_shifted_day_refused`); driver-level backward/outside ticks are the three tick tests above; the driver server-day test asserts the Monday midnight/weekday/date roundtrip | `test_tick_outside_day_and_off_midnight_refused`, `test_duplicate_day_begin_refused` |
| Per-session setter return/error diagnostic (ROUND5 minor deferred) | `AZBrokerSessionCollectDiag`: every probed trade/quote index is appended to the diagnostics string (`trade index=N ok/absent/present`, same for quote) before any failure returns; the driver stores it in `Diagnostics()` and the native test asserts on it. This is additive only: `AZBrokerSessionCollect` and all bounds are unchanged, so no check is weakened. The bootstrap custom-symbol setters themselves are unchanged (the harness already prints each volume setter's return/error separately). | `broker_driver_ninth_session_diagnostic_names_index` | `diagnose_sessions` per-index output test |
| Stale-day discard (driver-specific gap rule) | `Pump` stale branch → `DiscardUncommittedDay` → begin current day | Fixture E `broker_driver_stale_day_discarded_not_backfilled` (sequence 0, active Thursday, `DiscardedDay()` == Monday) | `test_stale_day_discarded_not_backfilled_on_pump` |
| 31-day record bound | Writer `AppendDay` bound | Not re-tested natively (writer bound is existing behaviour) | `test_day_record_bound_refused_at_31` |
| Session canonical / overlap / tamper refusal | Writer `SessionsValid` + `CollectDiag` canonicalization | Existing writer cases | `test_tampered_session_canonical_epochs_refused` |

Native case count audit: `grep -c AZAssert
mt5/Tests/AZ03/BrokerSessionsDriverCases.mqh` = **55**; writer cases
still 34 asserts + 1 `actual_native_version` assert = 35; 35 + 55 =
**90**, which is exactly the new `suites.json` value. The driver
summary key is `broker_sessions_driver` with
`synthetic_fixture: true` and a real retained copy at
`AZ03-Test/<nonce>/broker-sessions-driver-fixture/` (Fixture A copies
manifest, commit marker, and records after the Monday finalize).

## 5. Python tests actually run (Linux)

Command (from the tree root, `/tmp/pytest-of-root` cleaned before
each run because `/tmp` is a 512 MiB tmpfs):

```
PYTHONPATH=src:tests:scripts <venv>/bin/pytest tests/test_az03_native_broker_driver.py -q
```

- **New driver file: 34 passed, 0 failed, 0 skipped.**
  (Gate ownership/account/config/migration/clock, migration
  identity, begin/tick/finalize, backward/outside/off-midnight ticks,
  duplicate day, early finalize, expired clock, 9th session +
  diagnostics, session-less day, overnight session, canonical
  tamper, Observe trailing gap, pump rollover, pump backward tick,
  stale discard, clean restart, unclosed restart, 31-day bound, and
  3 chained-bundle integration tests through the existing adapter.)
- **Regression scopes touched, same command plus:**
  `tests/test_az03_native_broker_sessions.py
  tests/test_az03_native_observe_writer.py` →
  **56 passed, 1 skipped, 1 failed** across those two files plus the
  driver file. The single failure is pre-existing and environmental,
  not caused by this stage:
  `test_certify_observe_passed_broker_absent_is_pending_with_valid_manifest`
  asserts the provisioned frozen reference exists at
  `.tmp/az03-native-reference-final/manifest.json`, which is absent
  locally (Stage 1 §3/§7: `.tmp/` is provisioned per machine, never
  committed). No test was faked to pass around it.
- **Wider regression run** (`broker_sessions`, `observe`,
  `observe_writer`, `certificate`, `runner`, `stage3_identity`,
  `stage4_signed_review`): **37 failed, 85 passed, 4 skipped,
  43 errors.** Every sampled failure/error traces to one of the two
  pre-existing environmental gaps already recorded in Stage 1, not to
  this stage's code: (a) `FileNotFoundError:
  scripts/StateLockHelper.ps1` — the file is missing locally only
  (Stage 1 Finding F1; it exists remotely at `d226a27`, and this
  stage deliberately did not invent its contents); the runner and
  certificate fixtures read it in setup, before any driver code is
  reached. (b) The missing `.tmp/` frozen reference (above). The
  broker_sessions suite-macro test, for example, fails in fixture
  setup on `StateLockHelper.ps1` before it ever reaches the
  `suites.json` case-count check, so the 35 → 90 bump cannot be its
  cause in this environment. On a Windows machine with the reference
  provisioned and the full checkout present, those scopes must be
  re-run and must pass before any release claim; see §7.
- **Lint:** `ruff check` on the two new Python files passes
  (baseline files also pass). `ruff format` was applied to the two
  new Python files only.
- **MQL syntax sanity (no compiler available):** brace/paren
  balance checked for the driver, writer, Controller, driver cases,
  and harness files (all balanced). This is not a compile check.

## 6. Certificate evidence matrix — deliberately NOT changed

No new acceptance lane is needed, so `certificate.py` is unchanged
and no field was added to the strict schema:

- Driver-produced evidence is verified by the **existing**
  `broker_trading_days` adapter
  (`src/az03_native/broker_sessions.py::evaluate_broker_sessions`)
  with its **unchanged** acceptance conditions: at least 2 verified
  broker trading days (trade session covered by quote sessions,
  covered by Observe points with no overlapping Observe gap, tick
  span covering the sessions) plus at least 1 accepted setup inside a
  verified trading day's trade session, under one binding/build/
  config/reference/migration identity.
- The driver changes *how* the native bundle is produced (gated,
  fail-closed, no backfill); it does not change what counts as
  verified evidence. A driver bundle that passes the adapter proves
  exactly what a writer bundle passing the adapter proves, and no
  more.
- Task 15 is therefore **not** marked complete from fixture PASS:
  fixture bundles (Python or native Tester) are labelled TEST
  FIXTURE, and genuine Task 15 evidence still requires the real
  Observe/monitor/Telegram/installer evidence listed in §7, plus a
  full pytest run on the final frozen source.
- No Telegram or installer gate was added to `certificate.py`:
  those remain out-of-band release-record checks, as before.
- The `broker_sessions` suite-count change (35 → 90) is a test
  registry change, not a certificate change; the Windows validator
  reads `suites.json` for the expected count, so the runner must be
  run with this tree's `suites.json`.

## 7. Explicitly NOT proven on Linux

1. **Native compile** (driver, writer changes, Controller wiring,
   harness) — 0 errors / 0 warnings not established; no MetaEditor
   here.
2. **All 90 broker_sessions native cases** (35 writer + 55 driver),
   including the custom-symbol Monday/Wednesday session geometry the
   driver cases rely on (Monday 1 trade + 1 quote session,
   Wednesday 9 of each), the owned-journal/Observe-archive fixture
   flow, and the retained `broker-sessions-driver-fixture/` copy.
3. **Controller Timer/Shutdown wiring** with a real Controller
   (driver Pump after Observe Pump, driver Finalize after Observe
   Stop, health status `broker_sessions`).
4. **Windows driver run against the real bound broker** (real
   `SymbolInfoSessionTrade/Quote` windows, real ticks, real service
   clock) and any real Observe evidence.
5. **Full Python suite** (2493 passed / 22 skipped on Windows in
   ROUND5) — not re-run here; the wider scopes above fail on the
   two environmental gaps, and this stage's Python scope is the
   counts in §5 only.
6. **Session-less day through the native driver API** (see §4):
   covered by the writer's native empty-day cases and by the Python
   tracker/adapter tests, but not by a native driver case, because
   the fixture symbol provisions a trade session for every weekday
   and the driver deliberately has no session-injection backdoor
   (caller-supplied sessions would bypass the broker API).
7. **Per-session diagnostics for the bootstrap setters** beyond the
   driver's query diagnostics: the harness already prints each
   volume setter's return/error; the driver improvement here is the
   per-index *query* diagnostics, which is the production analogue.

## 8. Exact Windows steps still owed for this driver

Run on the Windows lane with the provisioned frozen reference
(`.tmp/az03-native-reference-final/`) and the full checkout
(including `scripts/StateLockHelper.ps1`):

1. `scripts/test_az03_mql5.ps1 -Suite broker_sessions` — must
   compile 0 errors / 0 warnings and report **90 cases, 0 failed**
   (35 writer + 55 driver), with summary keys
   `broker_sessions_writer.passed == true` and
   `broker_sessions_driver.passed == true`, and the retained
   `broker-sessions-fixture/` and
   `broker-sessions-driver-fixture/` artifacts byte-valid under
   `validate_broker_sessions_artifacts` (driver fixture: manifest,
   commit marker, records for the Monday finalize).
2. `scripts/test_az03_mql5.ps1 -Suite controller` — must still pass
   (driver Configure in `Init` and driver Pump/Status in `Timer`
   must not change any existing controller assertion, and the
   `broker_sessions` health component must appear as waiting, not
   as a poison, when the service/migration gates are absent).
3. Re-run the full Python suite on the final frozen source
   (including `test_az03_native_broker_driver.py`,
   `test_az03_native_broker_sessions.py`,
   `test_az03_native_observe_writer.py`,
   `test_az03_native_certificate.py`, `test_az03_native_runner.py`)
   and record exact pass/fail/skip/error counts; the Linux
   environmental failures in §5 must be resolved by provisioning,
   not by editing tests to skip them.
4. **Real Observe-first driver run** (operator + Windows lane):
   start the EA in Observe mode with a committed migration, let
   Observe create its archive, then confirm the driver begins days,
   finalizes the previous day on rollover, and produces a
   `broker_sessions/` bundle whose manifest migration identity
   equals the Observe manifest's. Run at least 2 full server trading
   days plus 1 rollover plus 1 accepted setup, with real broker
   sessions and ticks (not the Tester custom symbol).
5. **Overnight-session check on the real broker:** confirm a day
   with a session spanning server midnight finalizes only after
   that session ends, and confirm the next day's first-tick timing
   against the adapter's 1800 s edge (the driver does not backfill
   early next-day ticks missed while the previous day was still
   unfinalized — see §1; if the real broker's next-day first
   session starts at midnight, that next day may legitimately fail
   the adapter, and that failure must be reported, not worked
   around).
6. **Gap/restart check on the real lane:** stop the EA mid-day
   without a clean stop, restart it, and confirm the unclosed day
   has no broker_sessions record, the Observe chain carries the
   `restart_unclosed` gap, and the restarted driver resumes from
   the current day only.
7. **Timer-cadence tick note:** the driver currently accumulates
   ticks at Timer cadence (1 s) via `Pump`, with `NoteTick` available
   for an explicit OnTick wiring. The Windows lane should confirm
   that Timer-cadence first/last ticks still satisfy the adapter's
   tick-span edges for real sessions; if they do not, wire
   `NoteTick` from OnTick (same gates, market tick epoch) as a
   separate reviewed change — do not loosen any edge to make
   Timer cadence pass.
8. After 1–7, the separate reviewer (Stage 3) re-reviews this
   report, the driver, and the Windows evidence before any
   handoff claims Task 15 progress beyond "driver code + fixture
   tests complete, Windows evidence pending".
