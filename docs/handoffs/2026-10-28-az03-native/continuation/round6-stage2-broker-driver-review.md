# ROUND6 Stage 2 REVIEW — Production BrokerSessions driver (REVIEWER report)

- **Reviewer:** Stage 2 reviewer, a different agent from the Stage 2 implementer.
  No subagents were spawned for this review.
- **Tree reviewed:** `~/workspace/az03/d226a27/` (ROUND5 head `d226a27`,
  branch `feature/az03-native-mql5`, repo `nad1011/indicators`). Local work only.
- **Implementer report reviewed, in full:**
  `docs/handoffs/2026-10-28-az03-native/continuation/round6-stage2-broker-driver-report.md`.
- **No push, no PR, no merge. No Live, no production EA install/attach,
  no MT5 migration commit, no cutover, no real Telegram send, no strategy
  parameter change.** No private binding, credential, account journal,
  terminal, or `.superpowers` content is copied into this review.
- **Verdict: PASS** — for Stage 2 code review only. No blocker was found
  (see §8 for the blocker definition applied). This is **NOT** a release
  certificate, **NOT** Task 15 complete, and **NOT** native acceptance:
  native compile and native runs were not possible on this Linux VM
  (no PowerShell, no MT5/MetaEditor) and remain owed on the Windows lane
  (§9). Stage 2 may proceed to Stage 3, carrying the non-blocker findings
  in §7 and the Windows steps in §9.
- **Files changed by this review:** this review file only. No implementer
  source, test, or prior-round report file was edited. Non-blocker fixes
  are specified in §7 for the maintainer / Stage 3, not applied silently
  here, so the reviewed code stays exactly as the implementer left it.

## Method and limits (read before trusting any count below)

- Every gate, lifecycle branch, and guard below was checked in the code
  itself, not taken from the implementer report. Where the report and the
  code disagree, the code wins and the disagreement is listed in §7.
- **No git repository exists in this snapshot** (`git status` in the tree
  fails: not a git repository), so "unchanged" claims could not be verified
  by a diff against the ROUND5 head. They were verified instead by
  inspection plus targeted grep: the only driver references in
  `Controller.mqh` are the ones listed in §3, and `BrokerSessions.mqh`
  still contains the original `AZBrokerSessionQuery` /
  `AZBrokerSessionCollect` / `BeginDay` / `NoteTick` / `AppendDay` /
  `Recover` bodies with the ROUND5 bounds intact, plus only the new
  `AZBrokerSessionQueryDiag` / `AZBrokerSessionCollectDiag` /
  `DiscardUncommittedDay` and a header comment naming the driver.
  Stage 3, in a real git checkout, should still run a proper diff
  against `d226a27` before relying on the "no existing function changed"
  claim.
- **Native code was NOT compiled and NOT run here.** The brace/paren
  check in §5 is a syntax-sanity check only, never a compile claim.
  All 90 broker_sessions native cases are labelled **NOT RUN on Linux**.
- **Python scope actually run by this reviewer:** the new driver test file
  plus the two regression files named in §4. The implementer's wider
  regression run (37 failed / 85 passed / 4 skipped / 43 errors) was
  **not** re-run and is neither confirmed nor disputed here.
- The Python test venv used for §4 was created fresh in `/tmp`
  (`pytest` + `ruff` + `cryptography`, the last being a pre-existing
  dependency of `observe.py`); `/tmp/pytest-of-root` was cleaned before
  each run because `/tmp` is a 512 MiB tmpfs.

## 1. Gate order and completeness — VERIFIED, with two documented nuances

Driver: `mt5/Include/AZ03/BrokerSessionsDriver.mqh`.

- `Gate()` (line 198) runs, in order, on **every** public action:
  `Pump()` (line 289), `NoteTick()` (line 329), and `Finalize()`
  (line 340) all call `Gate()` first, and a failed gate sets
  `m_suspended` and returns false with no write, no finalize, no backfill.
  The order inside `Gate()` is: ownership (pointers valid, owner held,
  journal sequence > 0, journal owner generation == owner generation);
  account (fresh bound snapshot, binding identical to state binding,
  connected, complete, server epoch > 0); configuration (requested mode
  `Observe`, confirmed, binding identical, build/reference identical to
  the driver's, id/version non-empty; identity immutable once `m_ready`);
  migration state (`committed_native`, positive commit sequence/generation
  below 2^53, artifact/projection/source-archive hashes valid, reference
  equal to the driver's, source home non-empty); fresh service clock
  (`AZServiceClock` against the confirmed configuration at the account
  server epoch — binding/config/map/source/TTL 600 s — plus `AZMapTime`
  and produced <= now < service expiry); committed migration identity
  (`MigrationIdentity()`, line 181, via `ReceiptCheck()`, line 135);
  then writer Configure / Recover.
- `ReceiptCheck()` reconstructs the canonical receipt bytes with
  `AZMigrationReceiptJson` (commit identity, build, reference,
  source/projection provenance, binding, mode, state) and checks the
  marker exactly. The current-pair marker uses `AZJsonString` and the
  archive marker uses `AZObserveString`, matching
  `AZWriteMigrationReceipt` (`Migration.mqh`) and the Observe writer's
  `Marker()` (`Observe.mqh` line 75) respectively; for hex digests the
  two encodings coincide anyway. The archive sequence/generation range
  check and the current-pair current-generation check are present.
  A missing Observe archive refuses with the exact code
  `broker_driver_observe_archive_missing`.
- `MigrationIdentity()` is checked on every gate, and a changed identity
  after `m_ready` refuses with `broker_driver_migration_changed`.
- `FinalizeActive()` (line 257) additionally refuses when the Observe
  chain is missing/unreadable, when its trailing kind is `gap`
  (`broker_driver_observe_gap_pending`), when session collection fails,
  and when the finalization clock proof is absent or outside the 600 s
  window; an append/write failure sets `m_failed` (freeze until restart
  re-verification). The finalization epoch is the current account server
  epoch, never reconstructed.
- No use of machine UTC anywhere in the driver or writer: grep for
  `TimeCurrent` / `TimeGMT` / `TimeLocal` / `GetTickCount` in both files
  returns nothing. All epochs come from the account snapshot / service
  clock.
- Rollover, stale, and backward branches in `Pump()`:
  - next day: `FinalizeActive` then `BeginDay` for the new day; a failed
    finalize retains the active day and suspends, with no new-day tick.
  - current day >= active + 172800: `DiscardUncommittedDay()` drops the
    uncommitted day with no record and the current day begins. The
    discarded day is a gap, not a backfill.
  - server day backwards: refuses with `broker_driver_day`, active day
    retained, no repair.
  - off-midnight day (`day_start % 86400 != 0`): refuses with
    `broker_driver_off_midnight` before `BeginDay`.
- Restart: `Gate()` recovers the writer only when broker_sessions files
  exist; `Recover()` restores committed days only, never in-progress tick
  accumulation, and a failed recovery freezes the instance (`m_failed`).
  A writer append/write failure likewise freezes. No repair path exists:
  `Recover()` refuses on any canonical-byte, hash-chain, manifest,
  bound, or tick-span mismatch ("never repair").
- Nuances that are **not** blockers (full reasoning in §7, F1 and F4):
  (a) the Shutdown path can finalize after Observe `Stop()` converts a
  trailing gap into gap + heartbeat + stop, so the trailing-gap check
  does not by itself leave a shutdown day unclosed — but the gap record
  stays in the Observe chain and the adapter fails any day whose trade
  session it overlaps, so no false verified trading day results;
  (b) `Controller.Timer()` still runs the driver Pump when the Observe
  Pump in the same tick returned false (only waiting/poisoned suppress
  it), so driver records can be written while Observe is failing — again
  adapter-gated, not evidence by themselves.

## 2. ROUND5 fixes preserved — VERIFIED; session-less split SOUND

Writer: `mt5/Include/AZ03/BrokerSessions.mqh`.

- Server-midnight label: `AZBrokerSessionCanonical`,
  `BeginDay`, `AppendDay`, and `Recover` all still require
  `day_start % 86400 == 0` (plus strictly increasing days).
- 9th-session refusal, never truncation: original
  `AZBrokerSessionQuery` still refuses at index 8
  (`broker_session_bound`, array cleared); the new
  `AZBrokerSessionQueryDiag` (line 129) / `AZBrokerSessionCollectDiag`
  (line 149) apply the same bound, recording `trade/quote index=8
  present` in diagnostics before returning false. `AppendDay` still
  refuses more than 8 sessions per kind, and `AZBrokerSessionsParse`
  still refuses a 9th stored session. No bound was loosened.
- BeginDay-before-Configure, off-midnight day, and backward-tick
  refusals are unchanged in the writer and are surfaced by the driver
  (`broker_driver_off_midnight`, writer `broker_session_day` /
  `broker_session_tick` codes).
- Session-less empty-array recovery: writer cases
  `broker_session_empty_day_publish` / `broker_session_empty_day_recovery`
  / `broker_session_empty_day_null_ticks` still exist in
  `BrokerSessionsCases.mqh`, and `AppendDay` still records an empty day
  with null ticks and count 0.
- **Session-less day via the native driver API — justification SOUND,
  not a gap to close with an injection backdoor.** The harness bootstrap
  (`AZ03Harness.mq5` line 52) provisions a trade session for every day
  of the week (`CustomSymbolSetSessionTrade` for days 0–6), then
  overrides Monday (1 trade + 1 quote) and Wednesday (9 of each) under
  the broker_sessions suite macro. No weekday can therefore yield an
  empty trade array through the broker API in this Tester fixture, so a
  native driver case for a session-less day would have to fabricate
  sessions, which would bypass the very broker API the driver exists to
  observe. The driver path for that case is a pass-through
  (`CollectDiag` returns empty arrays, `AppendDay` takes its existing
  empty-day path), and it is covered at writer level natively and at
  tracker + adapter level in Python (§4). Accepted residual: a real
  no-session day can only be observed on the Windows real-broker lane
  if one occurs naturally; do not add a session-injection backdoor.
- Only additive writer changes found: `AZBrokerSessionQueryDiag`,
  `AZBrokerSessionCollectDiag`, `DiscardUncommittedDay` (line 286),
  and the header comment. `DiscardUncommittedDay` touches only
  in-progress state (`m_day_started`, `m_day_start`, tick fields); it
  does not touch `m_sequence`, `m_last_day`, `m_previous`, `m_count`,
  or `m_ready`, so it cannot rewrite the committed chain.
  `AZBrokerSessionCollect` still delegates to the original
  `AZBrokerSessionQuery` with the same bounds (verified by inspection;
  a byte-diff was not possible in this snapshot — see Method); the
  diagnostic variant adds per-index strings without weakening any check.

## 3. Controller wiring — VERIFIED

`mt5/Include/AZ03/Controller.mqh`. The only driver references in the
file (by grep) are:

- Line 9: `#include "BrokerSessionsDriver.mqh"`.
- Line 18: member `m_broker_driver` alongside `m_observe`.
- Line 363 (`Init`, after Observe Configure, same build/reference/
  owner/state): `m_broker_driver.Configure(...)`; a Configure failure
  still fails `Init`, as before for Observe.
- Lines 536–538 (`Timer`, after the Observe Pump in the same tick):
  waiting/poisoned calls `m_broker_driver.Suspend()` with code
  `broker_driver_account_unavailable`; otherwise
  `m_broker_driver.Pump(m_service, m_account, ...)`; the result is
  reported only as a `broker_sessions` health component
  (`ready` / `waiting`), never as a poison. `Timer()` still returns the
  `Tick()`/`Drive()` result at the end, not the driver result, so a
  driver failure cannot poison the Controller and cannot change any
  existing controller assertion's outcome.
- Lines 573–574 (`Shutdown`, after Observe `Stop`): best-effort
  `m_broker_driver.Finalize(m_service, current, ...)` with the error
  ignored. Because `Finalize()` re-runs the full gate, a stale service
  snapshot at shutdown fails closed and leaves the day unclosed, as
  documented. (One wording correction for the implementer report is in
  §7 F1: an Observe *gap* at shutdown does not always leave the day
  unclosed, for the `Stop()` reason given there.)
- `Controller.Tick()` does **not** call driver `NoteTick()`; the driver
  accumulates ticks at Timer cadence only in this stage, and the Timer
  comment (lines 529–533) says an explicit OnTick wiring would be a
  separate change. No strategy, execution, or management logic is
  touched by any of the above lines.
- `InstallActivationEvidence` (lines 390–391) still refuses unless
  Tester and root starts with `AZ03-Test/`; `EffectiveLive()`
  (lines 127–133) still requires Tester + `AZ03-Test/` + verified
  activation + bound binding/config/build/reference + Live mode +
  runtime-ready + connected + not poisoned. The driver does not touch
  either function, and its own gate additionally requires requested
  mode `Observe`, so the driver cannot run under a Live request.

## 4. Python mirror fidelity and tests actually run — VERIFIED

Files: `src/az03_native/broker_driver.py` (475 lines),
`tests/test_az03_native_broker_driver.py` (665 lines, 29 test functions,
34 collected cases after parametrization: 3 ownership + 4 account
parametrizations).

- The mirror is not a producer: it never writes a bundle. Its
  `BrokerDriverTracker` keeps records in memory only (no chain, no hash,
  no disk write); chained-bundle consequences are tested only through
  the existing `broker_sessions` adapter. Its module docstring says so,
  and the code confirms it.
- `gate_driver()` mirrors the native gate order (ownership, account,
  configuration, migration state, migration provenance, fresh service
  clock with 600 s window, source, map, produced/expires) and
  `check_migration_identity()` mirrors the committed-identity checks
  (static identity, current marker sequence/generation bounds, archive
  presence, archive marker digest, archive sequence/generation range,
  archive digest as identity). Claimed behaviours were each found as a
  real test, not just a name:
  - overnight finalize: `test_overnight_session_finalizes_at_its_end`
    (82800→3600 session, end day+90000; finalize at day+88200 refused,
    at day+90000 succeeds);
  - Observe-gap refusal: `test_observe_trailing_gap_refuses_finalize_and_resume_keeps_gap_visible`
    (finalize refused while trailing kind is `gap`, active day retained,
    sequence 0; finalize after resume succeeds in the tracker while the
    gap remains in the Observe chain for the adapter);
  - lost-binding fail-closed: native `broker_driver_wrong_account_refused`
    plus Python gate account refusals (binding mismatch, disconnected,
    incomplete, epoch 0);
  - 9th-session diagnostic: `test_ninth_session_refused_with_per_index_diagnostic`
    (asserts `trade index=8 present`, active day retained, sequence 0);
  - stale-day discard: `test_stale_day_discarded_not_backfilled_on_pump`;
  - 31-day bound: `test_day_record_bound_refused_at_31`;
  - canonical tamper: `test_tampered_session_canonical_epochs_refused`;
  - plus session-less day, duplicate day, early/expired-clock finalize,
    backward/outside/off-midnight ticks, pump rollover with the current
    clock, clean restart, unclosed restart, and 3 adapter integration
    tests (existing lane, unclosed-day bundle counts 1, session-less
    bundle counts 0).
- **Tests run by this reviewer** (from the tree root, `/tmp/pytest-of-root`
  cleaned first, `PYTHONPATH=src:tests:scripts`, fresh `/tmp` venv with
  pytest 9.2.0 / ruff 0.17.3 / cryptography):
  - `pytest tests/test_az03_native_broker_driver.py -q` →
    **34 passed, 0 failed, 0 skipped** (matches the implementer claim).
  - `pytest tests/test_az03_native_broker_driver.py
    tests/test_az03_native_broker_sessions.py
    tests/test_az03_native_observe_writer.py -q` →
    **56 passed, 1 skipped, 1 failed**. The single failure is the same
    pre-existing environmental failure the implementer reported:
    `test_certify_observe_passed_broker_absent_is_pending_with_valid_manifest`
    asserts `.tmp/az03-native-reference-final/manifest.json` exists
    locally, and it does not on this machine. It is not caused by this
    stage (it fails in fixture setup on the missing frozen reference).
  - `ruff check src/az03_native/broker_driver.py
    tests/test_az03_native_broker_driver.py` → **all checks passed**.
    `ruff format --check` on the same two files → **2 files already
    formatted**.
- Mirror divergences found (all non-blockers, §7 F3): the diagnostic
  string for a bound case, the current-receipt marker digest, the 2^53
  upper bound, and the fact that `tracker.pump()` does not itself run
  `gate_driver()` (gates are tested separately, as the tracker docstring
  discloses). None of these can produce evidence, because the mirror
  writes nothing and the native driver remains authoritative.

## 5. Native cases, suites arithmetic, harness — VERIFIED (NOT RUN)

- `grep -c AZAssert mt5/Tests/AZ03/BrokerSessionsDriverCases.mqh` =
  **55**, matching the claim. Breakdown counted by fixture in the file:
  server-day roundtrip 1 + Fixture A 18 + Fixture B 4 + Fixture C 8 +
  Fixture D 10 + Fixture E 6 + Fixture F 8 = 55. Fixture A retains the
  driver fixture copy (`broker-sessions-driver-fixture/`: manifest,
  commit marker, records) after the Monday finalize, as claimed.
- Writer cases: `grep -c AZAssert
  mt5/Tests/AZ03/BrokerSessionsCases.mqh` = **34**; plus the harness
  `actual_native_version` assert = 35, matching the ROUND5 convention.
  35 + 55 = **90**.
- `mt5/Tests/AZ03/suites.json`: `broker_sessions` case_count is **90**,
  no other suite changed, and the sum across all 19 suites recomputes
  to **3019** (ROUND5 total 2964 + 55 = 3019). Per-suite values spot-
  checked against the ROUND5 corrections (services 272, migration 33,
  state 75, controller 165, execution 197, management 403, observe 50).
- Harness: `AZ03Harness.mq5` line 150 includes the driver cases, and
  line 214 appends them under the existing
  `AZ03_BROKER_SESSIONS_SUITE` macro
  (`AZBrokerSessionsCases() + "," + AZBrokerSessionsDriverCases()`),
  so they run as part of the broker_sessions suite, not a new suite.
  The runner (`scripts/test_az03_mql5.ps1` line 246) defines that macro
  only for `-Suite broker_sessions`. The driver summary key is
  `broker_sessions_driver` with `synthetic_fixture: true`, and the
  writer key is `broker_sessions_writer`, as claimed.
- MQL syntax sanity only: after stripping `//` comments and
  double-quoted strings, braces and parentheses balance exactly in
  `BrokerSessionsDriver.mqh` (54/54, 230/230),
  `BrokerSessions.mqh` (42/42, 352/352),
  `Controller.mqh` (105/105, 646/646),
  `BrokerSessionsDriverCases.mqh` (10/10, 253/253), and
  `AZ03Harness.mq5` (11/11, 155/155). The raw bracket difference in
  `BrokerSessions.mqh` is fully explained by the two `']'` character
  literals at lines 163 and 182, not by an imbalance. **This is not a
  compile check: 0 errors / 0 warnings is NOT established.**
- All 90 broker_sessions native cases (35 writer + 55 driver) are
  **NOT RUN on Linux** and must not be described as passed anywhere.

## 6. Guards and parameters untouched — VERIFIED by grep

- `EffectiveLive` Tester-only: `Controller.mqh` lines 127–133 (see §3).
- `InstallActivationEvidence` production refusal: `Controller.mqh`
  lines 390–391 (Tester + `AZ03-Test/` required).
- `certificate.py` line 998: `"live_activation_allowed": status ==
  "passed"` — exactly that expression, no wider condition.
- Trust pin empty: `src/az03_native/observe.py` line 151,
  `TRUSTED_REVIEW_KEYS = MappingProxyType({})`.
- No Telegram/installer gate in `certificate.py`: grep for
  `Telegram` / `installer` / `telegram` in that file returns nothing.
- No schema field added: grep for `broker_sessions` /
  `broker_trading_days` in `contracts/az03-native-v1.schema.json`
  returns nothing; the `broker_trading_days` gate in `certificate.py`
  is the pre-existing adapter lane (lines 89, 101, 549–551, 775–919),
  not a new lane, and this stage adds no certificate change.
- No strategy parameter changed: the changed-files list contains no
  strategy, execution, or management file, and grep for `input` /
  `sinput` in `Controller.mqh` and `AZ03Harness.mq5` returns nothing.
  (Caveat: without a git diff in this snapshot, this is a changed-list
  + grep verification, not a whole-tree diff — see Method.)

## 7. Findings — no blockers; non-blockers carried to Stage 3

Blocker definition applied (per the review task): a gate bypass, a
backfill/repair path, a loosened check, a truncated session, a wrong
clock, or ownership mixing. **None was found.** The items below are
non-blockers: they do not create false evidence, do not loosen a check,
and do not change the PASS verdict, but Stage 3 must not lose them.

- **F1 — Implementer-report wording is wrong for Shutdown + Observe gap
  (code is fail-closed at the adapter, report overstates).**
  Report §2 says "a stale clock or Observe gap at shutdown leaves the
  day unclosed". Code: `Controller.Shutdown()` (lines 573–574) calls
  Observe `Stop()` first; `Stop()` (`Observe.mqh`) calls `Pump()` then
  appends `stop`, and that `Pump()` converts a trailing gap into
  gap + heartbeat + stop. The driver's `FinalizeActive()` trailing-kind
  check then sees `stop`, not `gap`, and **can** finalize. A stale clock
  does leave the day unclosed (the driver's gate fails), but a gap does
  not reliably do so. Mitigation, verified in the adapter
  (`broker_sessions.py`, `_session_covered`): any gap overlapping a
  trade session fails that day's coverage, so the written record cannot
  count as a verified trading day; a gap outside the session correctly
  does not invalidate session evidence. Required action for Stage 3:
  correct the wording in the handoff (do not claim shutdown gaps leave
  the day unclosed) or, as a separate reviewed change, reorder Shutdown
  to finalize before Observe `Stop()`. Do not change Shutdown order in
  this review without Windows evidence.
- **F2 — `NoteTick()` tick epoch is not bounded by the server epoch
  (hardening required before any OnTick wiring; no production exposure
  in Stage 2).** `BrokerSessionsDriver.mqh` `NoteTick()` (line 329)
  runs the full gate, then checks only that the tick's day equals the
  active day; the writer checks range and backwardness. A tick epoch in
  the future within the day would be accepted, would set `tick_last`
  ahead of real time, and would wedge subsequent Timer ticks (backward
  refusals) until the server epoch passed it. It cannot create early
  false evidence (finalize still requires captured >= session ends and
  >= day+82800, and the adapter still bounds the tick span by the
  sessions), and `NoteTick()` is currently **not wired** anywhere in
  the Controller (only Timer-cadence `Pump()` ticks run), so this is
  not a Stage 2 blocker. Before any OnTick wiring, add
  `tick_epoch <= account.server_epoch` (and the matching bound in the
  Python tracker, which currently takes no server epoch) as a reviewed
  change with tests.
- **F3 — Python mirror divergences (test-only, native authoritative).**
  (a) `diagnose_sessions()` in `broker_driver.py` emits both
  `trade index=8 ok; ` (from `range(min(len, 9))`) and
  `trade index=8 present; ` for a bound case, while native
  `CollectDiag` emits only `present` at index 8. Tests pass because
  they assert the `present` substring, but the mirror output is not
  byte-faithful. Fix: iterate ok-indices 0–7, then emit `present` /
  `absent` for index 8. (b) `check_migration_identity()` does not verify
  the current receipt marker digest (its marker argument is a dict
  without a digest field), unlike native `ReceiptCheck()`; only the
  archive marker digest is verified. Its docstring therefore overstates
  "marker digests" for the current pair. (c) `gate_driver()` omits the
  native 2^53 upper bound on commit sequence/generation.
  (d) `tracker.pump()` does not run `gate_driver()` at all; gates are
  tested separately (disclosed in the tracker docstring, but a reader
  using the tracker alone would miss the gates).
- **F4 — Timer coupling is one-directional.** `Controller.Timer()`
  runs the driver Pump even when the Observe Pump in the same tick
  returned false; the driver gate checks only the Observe archive pair
  and (at finalize) the trailing kind, not Observe writer health.
  Mitigation is adapter-level (chain verification + coverage), as in
  F1. Stage 3 should document this coupling explicitly rather than
  implying the driver only runs when Observe is collecting.
- **F5 — Pre-existing manifest-only Recover freeze (not introduced by
  this stage, noted for completeness).** If a first `AppendDay()` creates
  the manifest and then the record append fails, the writer is frozen;
  on restart `Recover()` requires a non-empty newline-terminated
  records file, so a manifest-only collection can never recover by
  itself. This fails closed (no record, no repair) and the driver
  correctly propagates the freeze; it is a writer behaviour from before
  Stage 2, not a Stage 2 regression, and needs an operator procedure
  only if it ever occurs — never a silent deletion or rewrite.
- **F6 — Overnight next-day tick loss (already disclosed, confirmed in
  code).** When a rollover `FinalizeActive()` fails because an
  overnight session has not ended yet, `Pump()` returns without
  beginning the new day or noting its ticks, so new-day ticks before
  the finalize are lost and that new day's `tick_first` may fall after
  the adapter's 1800 s session-start edge, causing the adapter to reject
  that day. This fails closed via the adapter and must be reported, not
  worked around — exactly as implementer report §8 step 5 states. The
  Windows real-broker overnight check (§9 step 5) must confirm this
  behaviour on real sessions.
- **F7 — Coverage gaps that are not blockers.** (a) No cross-day
  backward Pump test exists in either lane: the Python test named
  `test_pump_backward_day_refused_and_active_day_retained` actually
  pumps a same-day earlier epoch (a backward tick, as its own comment
  says), and no native case pumps a previous day after a later active
  day. The refusal branch itself (`Pump()` else-branch,
  `broker_driver_day`) is 3 lines and fail-closed; add a true cross-day
  backward test (Python + Windows native) as follow-up. (b) Native
  `NoteTick()` does not set `m_suspended` on the no-active-day and
  tick-day-mismatch refusal branches (writer-failure branches do);
  `Suspended()` is advisory and the next gated Pump re-derives it, and
  no test asserts it on those branches. (c) The implementer's wider
  Python regression counts were not re-run by this reviewer (§4).

## 8. Blockers fixed or open

- **Blockers fixed by this reviewer: none** — none were found, so no
  implementer file was changed.
- **Open blockers: none.** Findings F1–F7 are non-blockers for the
  reasons given in §7 (each is either adapter-mitigated, not wired in
  production, test-only, pre-existing and fail-closed, or already
  disclosed as fail-closed). If Stage 3 disagrees with any of those
  classifications — in particular F1 (Shutdown gap wording vs code) or
  F2 (NoteTick bound before OnTick wiring) — that disagreement must be
  recorded as a Stage 3 finding and must block the specific downstream
  claim or wiring it concerns, even though it does not block this
  Stage 2 PASS.

## 9. Windows steps still owed (before any Task 15 progress claim)

Carried from implementer report §8, plus the review follow-ups in §7:

1. `scripts/test_az03_mql5.ps1 -Suite broker_sessions` on the Windows
   lane with the provisioned frozen reference
   (`.tmp/az03-native-reference-final/`) and the full checkout
   (including `scripts/StateLockHelper.ps1`): must compile 0 errors /
   0 warnings and report **90 cases, 0 failed** (35 writer + 55 driver),
   with summary keys `broker_sessions_writer.passed == true` and
   `broker_sessions_driver.passed == true`, and the retained
   `broker-sessions-fixture/` and `broker-sessions-driver-fixture/`
   artifacts byte-valid under `validate_broker_sessions_artifacts`.
2. `scripts/test_az03_mql5.ps1 -Suite controller` must still pass
   (driver Configure in `Init` and driver Pump/Status in `Timer` must
   not change any existing controller assertion; the `broker_sessions`
   health component must appear as waiting, not poison, when
   service/migration gates are absent).
3. Re-run the full Python suite on the final frozen source (including
   the driver, broker_sessions, observe_writer, certificate, runner,
   stage3_identity, stage4_signed_review files) and record exact
   pass/fail/skip/error counts; the Linux environmental failures
   (missing `.tmp/` frozen reference, missing `StateLockHelper.ps1`
   locally) must be resolved by provisioning, not by editing tests.
4. Real Observe-first driver run (operator + Windows lane): EA in
   Observe mode with a committed migration; Observe creates its archive;
   driver begins days, finalizes the previous day on rollover, and
   produces a `broker_sessions/` bundle whose manifest migration identity
   equals the Observe manifest's. At least 2 full server trading days
   plus 1 rollover plus 1 accepted setup, with real broker sessions and
   ticks (not the Tester custom symbol).
5. Overnight-session check on the real broker (see F6): confirm a day
   with a session spanning server midnight finalizes only after that
   session ends, and confirm the next day's first-tick timing against
   the adapter's 1800 s edge; report a failure, do not loosen an edge.
6. Gap/restart check on the real lane: stop the EA mid-day without a
   clean stop, restart, and confirm the unclosed day has no
   broker_sessions record, the Observe chain carries the
   `restart_unclosed` gap, and the restarted driver resumes from the
   current day only.
7. Timer-cadence tick check: confirm Timer-cadence (1 s) first/last ticks
   satisfy the adapter's tick-span edges for real sessions; if they do
   not, wire `NoteTick` from OnTick as a separate reviewed change
   **including the F2 server-epoch bound** — do not loosen any edge to
   make Timer cadence pass.
8. Review follow-ups (no Windows run needed first, but owed before
   Stage 3 closes): correct the Shutdown-gap wording (F1) or reorder
   Shutdown as a reviewed change; fix the Python mirror diagnostic
   string and current-marker-docstring overstatement (F3); add a true
   cross-day backward Pump test in Python and, if the Windows lane
   agrees, natively (F7a); document the one-directional Timer coupling
   (F4).
9. After 1–8, the separate reviewer (Stage 3) re-reviews this review,
   the driver, and the Windows evidence before any handoff claims Task
   15 progress beyond "driver code + fixture tests complete, Windows
   evidence pending". `release_certified` stays false and Live stays
   disabled throughout.
