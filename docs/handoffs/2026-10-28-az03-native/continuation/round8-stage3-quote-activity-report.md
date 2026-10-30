# ROUND8 Stage 3 — quote-activity (P1) deep verification report

- **Base:** repo `nad1011/indicators`, branch `feature/az03-native-mql5`,
  base commit `448dcb2c3352ffcc5b78669ec408926ad37cf142` (ROUND7).
  Working tree `~/workspace/az03/448dcb2/`, Stage 1 report
  `docs/handoffs/2026-10-28-az03-native/continuation/round8-stage1-pull-verify-report.md`
  read first.
- **Scope of this stage:** verify the ROUND7 P1 quote-activity fix in code,
  deeply, and add regression tests where a gap exists. Only files owned
  by this stage were touched (see §6). No push/PR/merge, no Live, no
  AlgoTrading, no production EA install/attach, no MT5 commit, no real
  Telegram, no evaluation orders, no guard weakening, no fake Observe
  evidence, no private binding/credential/journal content, no strategy
  optimisation, no strategy-parameter change (TP 2.25R, structural SL,
  sweep/rejection BE, one-fill regions, price risk near-not-over
  USD 100, fees/swap/slippage separate — all untouched).
- **Native verdict: NOT RUN on Linux.** No native suite was run here and
  no skipped native test is marked PASS. Native cases below are
  labelled NOT RUN until a Windows lane runs them.

## 1. Verdict per check

| # | Check | Verdict |
| --- | --- | --- |
| 1a | Native: counted tick requires `quote_ready` | PASS in code |
| 1b | Native: counted tick requires correct binding | PASS in code |
| 1c | Native: counted tick requires validity (`AZQuoteValid`) | PASS in code |
| 1d | Native: freshness at most 15 s, not in the future | PASS in code |
| 1e | Native: quote epoch inside the active day | PASS in code |
| 1f | Native: quote ID different from the last counted quote | PASS in code |
| 1g | Native: quote time (not Timer time) is recorded | PASS in code |
| 1h | Native: missing quote still closes the day with 0 ticks | PASS in code |
| 1i | Native: a previous day's quote does not fill a new day | PASS in code |
| 1j | No OnTick wiring added | PASS in code |
| 1k | No trading-logic change | PASS in code |
| 1l | ROUND6 bug genuinely gone (Timer runs must NOT count) | PASS, proven by discriminator test (§4) |
| 1m | Python mirror: same rules for every counted tick | PASS after Gap G1 fix (§3) |
| 2 | Both-bundle verification (all 3 files × both bundles) | PASS in code; ROUND6 gap closed; owned-file regression test added (§5) |
| 3 | broker_sessions registry 110 = 34 + 75 + 1 | UNCHANGED and re-verified (§7) |

## 2. Check 1 — deep verification evidence (file:line)

### Native driver — `mt5/Include/AZ03/BrokerSessionsDriver.mqh`

- `SampleQuote` at `:260-271` is the single sampling point, called from
  all four Pump paths (`:314`, `:318`, `:329`, `:335` — begin, same-day,
  stale-discard, and rollover-finalize). No Pump path calls
  `m_writer.NoteTick` directly any more; the ROUND6 direct calls
  (`NoteTick(account.server_epoch)`) are gone, confirmed by a
  CR-stripped diff of this file against the ROUND6 tree
  (`~/workspace/az03/d226a27/`): the only logic change is
  `NoteTick(server_epoch)` → `SampleQuote(account)` at those four
  sites, plus the new `SampleQuote`/`m_last_quote_id`.
- Gate inside `SampleQuote` (`:266-268`), all required to count:
  `account.quote_ready`; `AZBindingSame(q.envelope.binding,
  account.envelope.binding)` (all four binding fields — server, login,
  symbol, magic — per `mt5/Include/AZ03/Ownership.mqh:5-6`);
  `AZQuoteValid(q, account.envelope.binding.symbol, account.server_epoch)`;
  `q.server_epoch` in `[m_active_day, m_active_day + 86400)`;
  `q.id != m_last_quote_id`. Any failure returns `true` without
  counting and without suspending, so an ignored quote never blocks
  rollover — this is the "missing quote still closes the day" path,
  not an error path.
- `AZQuoteValid` (`mt5/Include/AZ03/Broker.mqh:61-63`): non-empty ID,
  quote binding symbol equals the account symbol, positive bid,
  `ask >= bid`, non-negative spread, `|ask - bid - spread| < 1e-7`,
  `server_epoch > 0`, `server_epoch <= server` (not future),
  `server - server_epoch <= 15` (at most 15 s old, boundary inclusive).
- Recording (`BrokerSessionsDriver.mqh:269-270`): on success only,
  `m_writer.NoteTick(q.server_epoch, error)` then
  `m_last_quote_id = q.id`. The recorded epoch is the quote's epoch,
  never `account.server_epoch`. If `NoteTick` refuses (e.g. a backward
  tick), `m_last_quote_id` is NOT updated, so the refused quote is not
  treated as counted.
- Previous-day quote (`:268` epoch bounds): a quote from the previous
  day has `server_epoch < m_active_day` for the new day and is ignored;
  it cannot fill the new day, and it cannot resurrect the old day
  because the old day was already finalized or discarded.
- `m_last_quote_id` (`:259`, set only at `:270`, never reset on
  BeginDay/Finalize/Discard) is global, not per-day: reusing the
  previous day's last counted ID on the new day is ignored. This is
  fail-closed (it can only drop a tick, never invent one), and the
  Python mirror matches it exactly. It is locked in by a new test (§4)
  and noted as a semantic choice, not treated as a bug.
- Writer (`mt5/Include/AZ03/BrokerSessions.mqh:293-301`): `NoteTick`
  independently re-checks day membership (`epoch` in
  `[day_start, day_start + 86400)`), backward-tick refusal, and count
  overflow, and sets `tick_first`/`tick_last` from the passed epoch.
  `AppendDay` (`:322-323`) re-checks the tick span against the day.
  The writer file is byte-identical to the ROUND6 tree, so no writer
  behaviour changed in ROUND7 — the fix is entirely in the driver's
  sampling point.
- Missing-quote day (`BrokerSessionsDriver.mqh:62-63` header comment,
  and the writer's empty-day path): a day with no counted tick is
  appended with null tick epochs and `tick_count` 0, which the
  adapter (`src/az03_native/broker_sessions.py`, tick-span gate)
  refuses as a trading day. Zero-activity is therefore a valid record
  but never trading-day evidence.

### Native cases — `mt5/Tests/AZ03/BrokerSessionsDriverCases.mqh`, Fixture G (`:196-239`), NOT RUN on Linux

Existing coverage, each step verified by reading the fixture (helper
`AZBrokerDriverAt` at `:20-28` resets `quote_ready=true` and a fresh
valid quote each step, so each override below isolates one rule):

- `:208-215` quote_ready false at begin and at a Timer pump, then a
  rollover Pump whose quote epoch is the previous day: sequence 1,
  record `tick_count: 0`, `tick_first_server: null`
  (`broker_driver_timer_no_synthetic_ticks`).
- `:217` unbound quote (login overridden to `999`) ignored;
  `:219` stale quote (16 s old) ignored; `:221` future quote
  (epoch = server + 1) ignored; `:223` invalid quote (spread 7
  against ask − bid = 1) ignored.
- `:226` actual quote sampled; `:229` same ID + same epoch ignored;
  `:232` same epoch, distinct ID sampled (same-second distinct
  quotes are distinct activity).
- `:234-237` rollover with a previous-day quote: sequence 2,
  `tick_count: 2`, `tick_first_server` = `tick_last_server` =
  `tuesday + 3600` — the quote epoch, not the Timer/server epoch
  (server epochs at sampling were `tuesday + 3605` / `+3607`).
- Earlier fixtures A–F use `AZBrokerDriverAt` quotes at the server
  epoch, so their tick counts are unchanged in value by ROUND7; only
  the provenance of the tick changed (actual quote instead of Timer
  cadence). That is why the suite count did not change.

### No OnTick wiring, no trading-logic change

- `mt5/Experts/AZ03.mq5:23` `OnTick()` calls `Tick()` only;
  `Controller.Tick` (`mt5/Include/AZ03/Controller.mqh:492-498`) calls
  `Drive`, never the broker driver and never `NoteTick`. The broker
  driver runs only from `Controller.Timer` (`:546`,
  `m_broker_driver.Pump(...)` after the Observe pump), and the comment
  at `:532-534` states the rule. A repo-wide grep for `NoteTick`
  finds only the driver itself, the writer, and writer/driver test
  cases — no production `OnTick`/`Tick` caller.
- CR-stripped diff of `Controller.mqh` ROUND6 → ROUND7: comment-only
  change at `:532-534` (Timer-cadence wording replaced by the
  quote-sampling rule). `BrokerSessions.mqh` is byte-identical.
  Nothing in the driver, writer, or controller places an order or
  changes strategy parameters.

### Python mirror — `src/az03_native/broker_driver.py`

- `sample_quote` (`:484-513` after this stage's fix): binding equality
  against the tracker identity, non-empty string ID, integer stamp
  with `0 < stamp <= epoch` and `epoch - stamp <= 15`, finite
  bid/ask/spread with `bid > 0`, `ask >= bid`, `spread >= 0`,
  `|ask - bid - spread| < 1e-7`, stamp in the active day, ID different
  from `last_quote_id`; then `note_tick(stamp, server_epoch=epoch)`
  and `last_quote_id` set only on success. Equivalent to the native
  gate in the gated path (account binding is gate-checked equal to
  the state binding, which is the tracker identity).
- `gated_pump` (`:584-624`) passes the account quote together with
  `quote_ready = (account["quote_ready"] is True)` into `pump` /
  `sample_quote` (see Gap G1). `pump` (`:524-581`) samples only via
  `sample_quote` on all four paths, mirroring the native four sites.
- The Python adapter (`broker_sessions.py`) itself cannot re-verify
  `quote_ready`: a bundle record carries only `tick_first_server` /
  `tick_last_server` / `tick_count`, not the quote. Its contribution
  is the fail-closed tick-span gate (ticks must span the trade
  sessions within 1800 s), which is unchanged and not claimed as a
  quote_ready check.

## 3. Gaps found and fixed

### G1 — FIXED: Python `pump`/`sample_quote` had no `quote_ready` check

- **Gap:** the native `SampleQuote` checks `account.quote_ready`
  itself, but the mirror previously relied on `gated_pump`
  pre-filtering the quote to `None` when `quote_ready` was not true.
  A direct `pump(actual_quote=valid_quote)` caller — the documented
  lifecycle mirror — therefore counted a not-ready quote. This was
  the one place where "for every counted tick, verify quote_ready"
  did not hold in the mirror.
- **Fix (owned file `src/az03_native/broker_driver.py` only):**
  `sample_quote(..., quote_ready=True)` now returns without counting
  when the flag is not true, and likewise refuses a quote dict that
  itself carries `quote_ready: False`; `pump(..., quote_ready=True)`
  passes the flag through on all four paths; `gated_pump` now passes
  the account quote plus the flag instead of pre-filtering to `None`,
  mirroring the native sampler receiving the snapshot. Default
  `quote_ready=True` preserves all existing direct-`pump` test calls.
- **Test:** `test_quote_ready_is_checked_by_direct_pump_not_only_gated_pump`
  (direct pump with `quote_ready=False` → 0 ticks; direct
  `sample_quote` with flag false and with dict flag false → 0 ticks;
  a later ready quote still counts exactly once).

### G2 — ADDED TESTS, no source gap: both-bundle content tamper / missing file in owned tests

See §5. The validator itself needed no change (it is not owned by
this stage and was already correct); what was missing was an
owned-file regression test for driver-file deletion and driver
content tamper with an updated evidence hash.

### G3 — NOT ADDED as native asserts (deliberate): freshness/day-start boundaries in native cases

- The native Fixture G tests 16 s stale and +1 s future, but not the
  exact 15 s freshness boundary, nor a quote at exactly `active_day`,
  nor a rollover Pump with `quote_ready=false` itself. The Python
  mirror now tests all three boundaries (§4). Adding native asserts
  for them would change `suites.json` and could not be compiled or
  run on Linux, so an un-run native edit would add Windows-lane risk
  without Linux evidence. The exact proposed native asserts are
  listed in §8 for the Windows stage instead of being applied blind.
- No other native branch gap was found: every native gate term in
  `SampleQuote` has at least one Fixture G step, and every writer
  `NoteTick` refusal has a writer-case assert.

### G4 — DOCUMENTED, not changed: global (not per-day) `last_quote_id`

Native `:259-270` and mirror `last_quote_id` are never reset at day
boundaries. Reusing an ID across days is ignored (fail-closed).
Locked in by `test_quote_id_reused_on_a_new_day_is_not_counted_again`
so a future per-day-reset change must consciously update the test.

## 4. Tests added — `tests/test_az03_native_broker_driver.py` (owned file, appended only)

1. `test_timer_progress_with_stale_or_unready_quotes_is_not_round6_tick`
   — **the ROUND6 discriminator.** Timer pumps at 0, 3600, 7200,
   79200, 86399 s with `quote_ready=False`, asserting `tick_count == 0`
   after *every* pump, then a rollover Pump carrying only a
   previous-day quote (Monday finalizes with 0 ticks), then a fresh
   Tuesday quote counting exactly once. Proven to fail on ROUND6:
   the same sequence run against the ROUND6 mirror
   (`~/workspace/az03/d226a27/src/az03_native/broker_driver.py`,
   which called `note_tick(epoch)` per Timer pump) yields
   `tick_count` 1, 2, 3, 4, 5 — it fails at the first pump. The
   pre-existing `test_timer_without_quotes_cannot_create_trading_activity`
   already asserted final records `[0, 0]`; this test sharpens it to
   per-pump assertions plus a stale-quote-present variant.
2. `test_missing_quote_rollover_still_closes_day_with_zero_ticks` —
   rollover Pump itself with `quote_ready=False` finalizes a 0-tick
   day and begins the new day (the native Fixture G rollover uses a
   ready previous-day quote, not an unready rollover).
3. `test_quote_ready_is_checked_by_direct_pump_not_only_gated_pump` —
   Gap G1 regression (see §3).
4. `test_quote_exactly_15_seconds_old_counts_and_16_seconds_old_does_not`
   — freshness boundary, inclusive at 15 s.
5. `test_quote_at_exact_day_start_counts` — day-membership lower
   boundary, inclusive at `active_day` (upper boundary exclusivity is
   already covered by the existing previous-day rollover tests).
6. `test_quote_id_reused_on_a_new_day_is_not_counted_again` — Gap G4
   semantics, fail-closed.
7. `test_both_bundles_driver_tamper_or_missing_refused_with_writer_valid`
   — see §5.

No existing test was modified. No native case was added or removed.

## 5. Check 2 — both-bundle verification

### Runner retention — `scripts/test_az03_mql5.ps1:517-527` (both-bundle parts only; file otherwise untouched)

For suite `broker_sessions`, the runner retains exactly the same three
files for both bundles from the fixed retained paths:
writer `broker-sessions-fixture/` → `broker_sessions_artifacts`, and
driver `broker-sessions-driver-fixture/` → `broker_sessions_driver_artifacts`,
each with `manifest.json`, `manifest.commit.json`, `records.jsonl`.
CR-stripped diff ROUND6 → ROUND7 shows the driver-artifacts block is
the added lines; the writer block is unchanged. This closes the
ROUND6 gap (driver fixture copied but only the writer verified
separately): the driver bundle is now retained in the same evidence
object as the writer bundle.

### Validator — `src/az03_native/fixtures.py` (read only; NOT owned, NOT touched)

- `validate_broker_sessions_artifacts` (`:232-260`) loops over both
  `(key, folder)` pairs and, per bundle, requires the artifact set to
  be exactly the three names, each artifact path to resolve to exactly
  `parent/<folder>/<name>` (no symlink, no outside path), each file's
  SHA-256 to equal its evidence hash, and then `_verify_sessions_chain`
  plus canonical-bytes equality for both `manifest.json` and
  `records.jsonl` (manifest marker digest, chain digests/links,
  identity, canonical form). A tampered file whose evidence hash was
  updated to match still fails on the chain/canonical checks.
- `validate_native_evidence` (`:396-405`, broker_sessions branch)
  additionally requires both summary markers
  (`broker_sessions_writer` and `broker_sessions_driver`, each
  `synthetic_fixture: true`, correct `retained` name, `passed: true`).
  So a valid writer bundle plus a broken driver bundle is refused at
  two independent layers (artifact validation and summary markers).

### New regression test (owned file, §4 item 7)

Builds a valid writer bundle and a valid driver bundle with the
`write_sessions` fixture helper, validates, then in turn: deletes the
driver key; deletes driver `records.jsonl` from disk; deletes driver
`manifest.commit.json` from disk; tampers driver `records.jsonl`
(`tick_count` 500 → 501) *with the evidence hash updated to the
tampered bytes*; tampers driver `manifest.json`
(`config_id` `cfg-1` → `cfg-2`) *with the evidence hash updated*.
Every case is refused, and after each refusal the restored driver
bundle validates again, proving the writer bundle was valid
throughout and the driver bundle alone caused the refusal.
The pre-existing runner test
(`tests/test_az03_native_runner.py:285-317`, not owned) already
covers the missing-driver-key and wrong-driver-hash cases; this
test adds the missing-file-on-disk and content-tamper-with-matching-hash
cases in the broker-driver-owned file.

## 6. Files changed (owned files only)

- `src/az03_native/broker_driver.py` — Gap G1 fix only: `sample_quote`
  gains `quote_ready` (checked inside the sampler, plus a dict-level
  `quote_ready: False` refusal), `pump` gains a `quote_ready`
  pass-through, `gated_pump` passes quote + flag instead of
  pre-filtering to `None`, docstrings updated. No gate order, bound,
  or tick-counting rule changed; no native file changed.
- `tests/test_az03_native_broker_driver.py` — 7 tests appended (§4),
  no existing test modified.
- This report.
- NOT touched (per file ownership): `mt5/Include/AZ03/BrokerSessionsDriver.mqh`,
  `mt5/Include/AZ03/BrokerSessions.mqh`,
  `mt5/Tests/AZ03/BrokerSessionsDriverCases.mqh`,
  `mt5/Tests/AZ03/BrokerSessionsCases.mqh`, `mt5/Tests/AZ03/suites.json`,
  `scripts/test_az03_mql5.ps1`, `src/az03_native/broker_sessions.py`,
  `src/az03_native/certificate.py`, `trust_record.py`, `observe.py`,
  `migration.py`, `scripts/verify_az03_native_release.py`,
  `docs/az03-mql5-ea.md`. No doc wording was edited; proposals are in
  §8 of this report for a later stage to apply.

## 7. Registry counts — UNCHANGED

No native assert was added or removed, so `mt5/Tests/AZ03/suites.json`
is untouched and the registry still reads:

- `broker_sessions`: **110 = 34 writer + 75 driver + 1 harness**,
  re-verified by direct count in this stage:
  `BrokerSessionsCases.mqh` 34 `AZAssert`, `BrokerSessionsDriverCases.mqh`
  75 `AZAssert`, `mt5/Experts/AZ03Harness.mq5:168` 1 harness assert
  (`actual_native_version > 0 && !AZ03_DELIBERATE_FAILURE`).
  34 + 75 + 1 = 110, matching `suites.json` (`broker_sessions`
  `case_count: 110`). (The other `110` in `suites.json` is the `risk`
  suite, unrelated.)

## 8. Evidence invalidation and Windows re-run needed

- **Python evidence invalidated for the changed closure:** the ROUND7
  Windows full-Python result (2611 passed / 22 skipped / 0 failed)
  was run on the `448dcb2` closure. This stage changed
  `src/az03_native/broker_driver.py` and its test file, so that
  result no longer proves the new closure. Required: re-run the
  touched Python tests, and then the full Python suite, on Windows
  against the frozen source before any release claim is repeated.
- **Native evidence NOT invalidated by this stage:** no `.mqh`,
  `.mq5`, `suites.json`, or runner file was changed, so the ROUND7
  native evidence (19 suites, 3056 assertions, broker_sessions 110,
  compile 0/0, build 6283) still describes the current native closure.
  No native re-run is required *because of this stage's changes*.
- **Windows-stage proposals (not applied here):** if the Windows lane
  adopts native boundary asserts for Gap G3, add to Fixture G a
  15 s-old quote step that counts (e.g. server `tuesday + 3620`,
  quote epoch `tuesday + 3605`, fresh distinct ID, expecting the
  Tuesday tick count to rise by exactly 1) and a rollover Pump with
  `quote_ready=false` that still finalizes a 0-tick day; then recount
  `BrokerSessionsDriverCases.mqh`, update `suites.json`
  `broker_sessions` `case_count` exactly (110 + added asserts), and
  re-run the broker_sessions suite on Windows. Until then, those
  branches are covered by the Python mirror tests in §4 only and are
  labelled NOT RUN natively.
- **Still pending (unchanged from ROUND7):** real same-broker Observe
  (2 complete trading days + rollover + accepted setup), operator
  MT5 `committed_native`, real monitor/installer/Telegram evidence,
  trust ceremony, signed final review, release certification
  (`release_certified: false`, `live_enabled: false` in ROUND7).
  Nothing in this stage changes those.

## 9. Tests actually run (Linux)

Environment: system Python has no `pytest`/`cryptography`; runs used
the shared venv `~/workspace/az03/.venv/bin/python` (pytest 9.1.1)
with `PYTHONPATH=src` from the tree root. `__pycache__` dirs created
by the runs were removed afterwards.

- Baseline (before any change):
  `tests/test_az03_native_broker_driver.py` +
  `tests/test_az03_native_broker_sessions.py`:
  **71 passed, 1 failed** (see pre-existing failure below).
- After the G1 fix + 7 new tests, same two files:
  **78 passed, 1 failed** (71 + 7 new; no regression).
- Driver file alone: **58 passed, 0 failed**.
- Corroboration (not owned): runner both-bundle test
  `tests/test_az03_native_runner.py::test_broker_session_native_artifacts_require_fixed_hash_bound_bytes`:
  **1 passed**; combined run **79 passed, 1 failed**.
- Lint: `ruff check src/az03_native/broker_driver.py
  tests/test_az03_native_broker_driver.py` — **all checks passed**
  (two over-length lines introduced by the first edit were fixed
  before the final run).
- ROUND6 discriminator check (§4 item 1): the Timer sequence run
  against the ROUND6 mirror yields `tick_count` 1, 2, 3, 4, 5 —
  the new test fails on ROUND6 behaviour and passes now.
- **Pre-existing failure, NOT caused by this stage** (present at
  baseline, unchanged after): 
  `test_certify_observe_passed_broker_absent_is_pending_with_valid_manifest`
  fails because `.tmp/az03-native-reference-final/manifest.json` is
  absent on Linux (the provisioned frozen reference; Stage 1 §7).
  It is an environmental provisioning gap, not a quote-activity
  failure, and it was not "fixed" by provisioning or faking a
  reference. It must still be resolved by the documented Windows
  provisioning procedure before a full-suite claim.
- **Native: NOT RUN.** No MT5/MetaEditor exists on Linux; no native
  PASS is claimed for any suite, including broker_sessions.
