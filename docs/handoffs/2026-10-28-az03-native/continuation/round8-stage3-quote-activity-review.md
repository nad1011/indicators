# ROUND8 Stage 3 — quote-activity (P1) independent review

- **Base:** repo `nad1011/indicators`, branch `feature/az03-native-mql5`,
  base commit `448dcb2c3352ffcc5b78669ec408926ad37cf142` (ROUND7).
  Working tree `~/workspace/az03/448dcb2/`.
- **Implementer's report reviewed:**
  `docs/handoffs/2026-10-28-az03-native/continuation/round8-stage3-quote-activity-report.md`
  — read first, then every claim below was re-verified from the code
  itself. The report was not trusted.
- **Review rules honoured:** review only. No push/PR/merge, no Live, no
  production change, no guard weakening, no source file edited, no
  subagent spawned, no `gpt-6-astra`. The only file written by this
  review is this report. `__pycache__` dirs created by this review's
  own test runs were removed afterwards.
- **Native verdict: NOT RUN on Linux.** No native suite was run here
  and no skipped native test is marked PASS. Every native verdict
  below is "PASS in code" only and requires the Windows lane.

## 1. Verdict per check

| # | Check | Verdict |
| --- | --- | --- |
| 1 | Native driver `SampleQuote` is the single sampling point on all four Pump paths and jointly requires quote_ready, exact binding, `AZQuoteValid` (≤15 s fresh, not future, etc.), active-day membership, distinct quote ID; records quote epoch not Timer time; missing quote closes day at 0 ticks; previous-day quote cannot fill a new day | PASS in code, NOT RUN natively |
| 2 | ROUND6 bug genuinely gone: discriminator test logic + CR-stripped ROUND6→ROUND7 native diff claim | PASS (discriminator independently reproduced on the ROUND6 mirror) |
| 3 | No OnTick wiring, no trading-logic change (OnTick calls Tick only; driver runs only from Controller Timer; Controller diff comment-only; NoteTick grep scope) | PASS in code, NOT RUN natively |
| 4 | Gap G1 fix in `broker_driver.py`: quote_ready checked inside `sample_quote` itself (plus dict-level False refusal), passed through `pump`, `gated_pump` no longer pre-filters — and no other mirror divergence introduced | PASS |
| 5 | Both-bundle verification: runner retains all 3 files of both bundles; validator checks fixed path + hash + chain + canonical bytes for both + both summary markers; new tests refuse deleted/tampered driver file with writer valid | PASS in code (validator/runner) + PASS (owned tests run) |
| 6 | Registry unchanged: broker_sessions 110 = 34+75+1 by direct assert recount; suites.json untouched by this stage; decision NOT to add the proposed native boundary asserts | PASS with documented limitation (see §6): acceptable for this stage, must be closed on Windows before any release claim |
| 7 | No guard weakened, no strategy parameter changed, invalidation statement correct (Python evidence invalidated for changed `broker_driver.py` + tests; native evidence NOT invalidated since no .mqh/.mq5/suites.json/runner changed) | PASS, with one evidence caveat (see §7) |

No blockers. No FAIL. The items in §8 are corrections/observations
and follow-ups, not blockers for this stage.

## 2. Check 1 — native sampling point (PASS in code, NOT RUN)

All citations re-verified against `mt5/Include/AZ03/BrokerSessionsDriver.mqh`:

- `SampleQuote` at `:260-271` is the only sampler. All four Pump
  paths call it and nothing else samples: begin `:314`, same-day
  `:318`, stale-discard `:329`, rollover-finalize `:335`. No Pump
  path calls `m_writer.NoteTick` directly any more.
- Joint gate at `:266-268`, all required to count:
  `account.quote_ready`; `AZBindingSame(q.envelope.binding,
  account.envelope.binding)`; `AZQuoteValid(q,
  account.envelope.binding.symbol, account.server_epoch)`;
  `q.server_epoch` in `[m_active_day, m_active_day + 86400)`;
  `q.id != m_last_quote_id`. Any failure returns `true` without
  counting and without suspending.
- `AZQuoteValid` (`mt5/Include/AZ03/Broker.mqh:61`, single line —
  see citation nit §8): non-empty ID, quote symbol equals account
  symbol, positive bid, `ask >= bid`, non-negative spread,
  `|ask - bid - spread| < 1e-7`, `server_epoch > 0`,
  `server_epoch <= server` (not future),
  `server - server_epoch <= 15` (boundary inclusive).
- `AZBindingSame` (`mt5/Include/AZ03/Ownership.mqh:5-6`) compares
  all four fields: server, login, symbol, magic.
- Recording at `:269-270`: `m_writer.NoteTick(q.server_epoch,
  error)` then `m_last_quote_id = q.id`, only on success. The
  recorded epoch is the quote's epoch, never `account.server_epoch`.
  If `NoteTick` refuses (e.g. backward tick), `m_last_quote_id` is
  NOT updated, so the refused quote is not treated as counted.
- Missing quote closes the day: in the rollover path (`:330-335`
  in Pump order: `FinalizeActive`, `BeginActive`, then
  `SampleQuote`), finalization happens *before* sampling, so an
  ignored quote cannot block finalization. The writer's empty-day
  path appends null tick epochs with `tick_count` 0, and the
  adapter's tick-span gate (`src/az03_native/broker_sessions.py`,
  1800 s edges at `:142-143`, `:465-467`) refuses a 0-tick day as
  trading-day evidence. Zero-activity is a valid record, never
  trading-day evidence.
- Previous-day quote cannot fill a new day, two independent ways:
  (a) epoch bounds at `:268` — a previous-day quote has
  `server_epoch < m_active_day` for the new day and is ignored;
  (b) `m_last_quote_id` (`:259`, set only at `:270`, never reset
  on BeginDay/Finalize/Discard) is global, so reusing the previous
  day's last counted ID on the new day is also ignored.
  Fail-closed in both cases (can only drop a tick, never invent
  one). The Python mirror matches the global-ID semantics exactly,
  locked in by the new test in §4.
- Writer backstop (`mt5/Include/AZ03/BrokerSessions.mqh`):
  `NoteTick` at `:293-301` re-checks day membership, backward-tick
  refusal, and count overflow, and sets `tick_first`/`tick_last`
  from the passed epoch; `AppendDay` at `:303`, tick-span re-check
  at `:322-323`. Writer file is byte-identical to the ROUND6 tree
  (CR-stripped diff empty) — no writer behaviour changed.

Native Fixture G (`mt5/Tests/AZ03/BrokerSessionsDriverCases.mqh`,
helper `AZBrokerDriverAt` at `:20-28` resets `quote_ready=true`
and a fresh valid quote each step) re-read step by step; the
implementer's reading is correct:

- `:207-210` quote_ready false at begin and at a Timer pump;
  `:211-215` rollover with a ready previous-day quote
  (`tuesday-1`): sequence 1, `tick_count: 0`,
  `tick_first_server: null`.
- `:216-217` unbound quote (login `999`) ignored; `:218-219`
  16 s stale ignored (`tuesday+3601` vs quote `tuesday+3585`);
  `:220-221` future ignored (`+3602` vs `+3603`); `:222-223`
  invalid ignored (spread 7 vs ask−bid 1).
- `:224-226` actual quote sampled (server `+3605`, quote `+3600`);
  `:227-229` same ID + same epoch ignored; `:230-232` same epoch,
  distinct ID sampled.
- `:233-237` rollover with a previous-day quote
  (`wednesday-1`, i.e. the last second of Tuesday, presented after
  Tuesday finalized and Wednesday began): sequence 2,
  `tick_count: 2`, `tick_first_server` = `tick_last_server` =
  `tuesday + 3600` — the quote epoch, not the Timer/server epochs
  (`+3605`/`+3607`) at sampling.
- Only Fixture G asserts tick counts in the driver cases file
  (grep for `tick_count`/`tick_first`/`tick_last` hits only
  `:215`, `:236-237`); earlier fixtures assert Sequence/days only
  and their Pumps follow `AZBrokerDriverAt` ready quotes at the
  server epoch with distinct IDs (`synthetic-quote-<epoch>`), so
  ROUND7 counting one per Pump preserves their asserted values.

## 3. Check 2 — ROUND6 bug genuinely gone (PASS)

- **Discriminator logic verified, not just read.** The new test
  `test_timer_progress_with_stale_or_unready_quotes_is_not_round6_tick`
  (`tests/test_az03_native_broker_driver.py:902-929`) asserts
  `tick_count == 0` after *every* pump (Monday +0, +3600, +7200,
  +79200, +86399 with `quote_ready=False`), then a rollover Pump
  carrying only a previous-day quote (Monday finalizes with
  0 ticks), then a fresh Tuesday quote counting exactly once.
  The per-pump assertion is what discriminates; a final-record-only
  assertion would be weaker.
- **Independently reproduced on the ROUND6 mirror.** Running the
  same Timer sequence through
  `~/workspace/az03/d226a27/src/az03_native/broker_driver.py`
  (via that tree's own test helpers, `gated_pump` with no quote
  concept) yields `tick_count` 1, 2, 3, 4, 5 — failing at the first
  pump, exactly as the implementer claimed — and the rollover pump
  additionally counts a new-day tick (Monday record 5, new-day
  count 1). The ROUND6 mirror's `pump` (`d226a27/.../broker_driver.py:482-538`)
  calls `note_tick(epoch, server_epoch=epoch)` on all four paths
  with no quote parameter at all, confirming the bug's mechanism.
- **CR-stripped ROUND6→current diff of
  `BrokerSessionsDriver.mqh` confirms the implementer's claim.**
  The only *logic* change is `m_writer.NoteTick(account.server_epoch,
  error)` → `SampleQuote(account, error)` at the four Pump sites
  (now `:314`, `:318`, `:329`, `:335`), plus the new `SampleQuote`
  (`:260-271`) and `m_last_quote_id` (`:259`). The remaining diff
  hunks are comments only: the header lifecycle comment
  (`:58-67`) rewritten from Timer-cadence to quote-sampling wording,
  and the `NoteTick` seam comment trimmed. "Only logic change" is
  accurate; it is not "only diff" — but comment changes are not
  logic changes.

## 4. Check 3 — no OnTick wiring, no trading-logic change (PASS in code)

- `mt5/Experts/AZ03.mq5:23`: `OnTick()` calls `az03.Tick(error)`
  only. `Controller.Tick` (`mt5/Include/AZ03/Controller.mqh:492`)
  calls `Drive`, never the broker driver and never `NoteTick`.
- The broker driver runs only from `Controller.Timer`
  (`:546`, `m_broker_driver.Pump(m_service, m_account,
  broker_driver_error)` after the Observe pump).
- CR-stripped ROUND6→current diff of `Controller.mqh` is a single
  comment-only hunk at `:532-534` (Timer-cadence wording replaced
  by the quote-sampling rule). No code line changed.
- Repo-wide grep for `NoteTick` finds only: the writer
  (`BrokerSessions.mqh:293`), the driver's internal call (`:269`)
  and its public test seam (`:344-362`, still unwired — see below),
  and writer/driver test cases. No production `OnTick`/`Tick`
  caller exists.
- The driver's public `NoteTick` seam (`:344-362`) is retained
  unwired with its future-epoch bound intact. That is a deliberate
  test seam, not a wiring; it cannot create ticks from Timer
  progress because nothing in production calls it. Nothing in the
  driver, writer, or controller places an order or changes strategy
  parameters (see §7).

## 5. Check 4 — Gap G1 fix, no other mirror divergence (PASS)

`src/az03_native/broker_driver.py`, re-read in full for the
sampling paths:

- `sample_quote` at `:484-522` checks, in order: flag
  `quote_ready is not True` → refuse (`:495`); non-dict quote →
  refuse; dict-level `quote_ready is False` → refuse (`:499`);
  then the joint gate (`:504-515`): binding equal to tracker
  identity, non-empty string ID, integer stamp with
  `0 < stamp <= epoch` and `epoch - stamp <= 15`, finite
  bid/ask/spread with `bid > 0`, `ask >= bid`, `spread >= 0`,
  `|ask - bid - spread| < 1e-7`, stamp in
  `[active_day, active_day + 86400)`, ID different from
  `last_quote_id`; then `note_tick(stamp, server_epoch=epoch)`
  (`:519`) with `last_quote_id` set only on success (`:520-521`).
  This is the native gate plus strictly fail-closed extras
  (type/finiteness checks, dict-level refusal) — no term dropped,
  no bound loosened.
- `pump` (`:524-582`) samples only via `sample_quote` and passes
  `quote_ready` through on all four paths: begin `:551`,
  same-day `:553`, stale-discard `:566`, rollover-finalize `:582`.
- `gated_pump` (`:584-625`) no longer pre-filters: it passes
  `actual_quote=account.get("quote")` and
  `quote_ready=account.get("quote_ready") is True` (`:623-624`)
  into `pump`/`sample_quote`, mirroring the native sampler
  receiving the snapshot. The clock-equality check (`:605`) and
  `gate_driver` call (`:608-614`) are unchanged.
- **No weakening — verified by case analysis, not just by the
  new test.** Old scheme (pre-filter to `None` when unready) and
  new scheme (pass quote + flag, refuse inside the sampler)
  agree on every input except one, where the new scheme is
  *stricter*: an account flag True but a quote dict carrying
  `quote_ready: False` was previously counted if otherwise valid
  and is now refused. Missing flag, flag False, and missing quote
  all still yield 0 ticks. Default `quote_ready=True` preserves
  all existing direct-`pump`/`sample_quote` callers.
- **No other mirror divergence introduced.** Pump path structure
  (begin / same-day / discard-if-≥2-days / finalize-then-begin /
  backward-refusal) matches native Pump path-for-path, and the
  finalize-before-sample order is preserved, so an ignored quote
  cannot block finalization in either implementation. Two
  pre-existing mirror properties, *not* introduced by this stage,
  were noted and are unchanged: (a) `pump` does not run
  `gate_driver` itself (documented Stage 2 F3d note in the
  docstring; production native Pump always gates; gated callers
  must use `gated_pump`); (b) the mirror checks quote binding
  against tracker identity while native checks quote binding
  against account binding plus gate-checked account-vs-state
  binding — equivalent in the gated path when tracker identity is
  the state binding (true in all tests), and fail-closed otherwise
  (a mismatched identity refuses all quotes rather than counting
  any). The new G1 regression test
  (`test_quote_ready_is_checked_by_direct_pump_not_only_gated_pump`,
  `:940-965`) covers direct pump with flag False, direct
  `sample_quote` with flag False, dict-level flag False, and a
  later ready quote counting exactly once.

## 6. Check 5 — both-bundle verification (PASS)

- **Runner** (`scripts/test_az03_mql5.ps1:517-527`): for suite
  `broker_sessions`, the runner retains exactly the same three
  files for both bundles from the fixed retained paths — writer
  `broker-sessions-fixture/` → `broker_sessions_artifacts` and
  driver `broker-sessions-driver-fixture/` →
  `broker_sessions_driver_artifacts`, each with `manifest.json`,
  `manifest.commit.json`, `records.jsonl`. CR-stripped
  ROUND6→current runner diff shows exactly the driver-artifacts
  block as added lines (`:523-527`); the writer block is
  unchanged. This closes the ROUND6 gap (driver fixture copied
  but only the writer verified separately).
- **Validator** (`src/az03_native/fixtures.py`, read only, not
  touched by this stage): `validate_broker_sessions_artifacts`
  (`:232-260`) loops over both `(key, folder)` pairs and, per
  bundle, requires the artifact set to be exactly the three
  names, each path to resolve to exactly
  `parent/<folder>/<name>` (no symlink, no outside path), each
  file's SHA-256 to equal its evidence hash, and then
  `_verify_sessions_chain` plus canonical-bytes equality for
  both `manifest.json` and `records.jsonl`. A tampered file whose
  evidence hash was updated to match still fails on the
  chain/canonical checks.
- **Summary markers** (`validate_native_evidence`, broker_sessions
  branch at `:398`, markers at `:400-405`): additionally requires
  both `broker_sessions_writer` and `broker_sessions_driver`
  markers, each `synthetic_fixture: true`, correct `retained`
  name, `passed: true`. A valid writer bundle plus a broken
  driver bundle is refused at two independent layers.
- **New owned regression test**
  (`test_both_bundles_driver_tamper_or_missing_refused_with_writer_valid`,
  `:1011-1073`, run PASS in §9) builds valid writer and driver
  bundles, validates, then in turn: deletes the driver key;
  deletes driver `records.jsonl` from disk; deletes driver
  `manifest.commit.json` from disk; tampers driver
  `records.jsonl` (`tick_count` 500 → 501) *with the evidence
  hash updated*; tampers driver `manifest.json`
  (`config_id` `cfg-1` → `cfg-2`) *with the evidence hash
  updated*. Every case is refused, and after each refusal the
  restored driver bundle validates again, proving the writer
  bundle was valid throughout and the driver bundle alone caused
  the refusal. The pre-existing runner test
  (`tests/test_az03_native_runner.py:285-317`, not owned) already
  covers missing-driver-key and wrong-driver-hash; this test adds
  the missing-file-on-disk and content-tamper-with-matching-hash
  cases. Residual observation (not a blocker, see §8): a
  `manifest.commit.json` *content* tamper with updated hash, and
  a `manifest.json` deletion from disk, are not directly tested
  in the owned file; the validator treats all three files
  uniformly in one loop, so coverage follows by symmetry plus
  the chain check, but a future test could close those two
  cells explicitly.

## 7. Check 6 — registry + the G3 decision (PASS with documented limitation)

- **Recount verified by occurrence, not just by line count.**
  `BrokerSessionsCases.mqh`: 34 `AZAssert` occurrences on 34
  lines. `BrokerSessionsDriverCases.mqh`: 75 occurrences on 75
  lines. `mt5/Experts/AZ03Harness.mq5:168`: 1 harness assert
  (`actual_native_version > 0 && !AZ03_DELIBERATE_FAILURE`).
  34 + 75 + 1 = 110, matching `suites.json`
  (`broker_sessions` `case_count: 110`). (The other `110` in
  `suites.json` is the unrelated `risk` suite.)
- **Suites.json untouched by this stage:** no native assert was
  added or removed by Stage 3, and the registry still reads 110
  consistent with the recount. Supporting evidence: no `ROUND8`
  marker appears in any `mt5/` file, `suites.json`, the runner,
  `fixtures.py`, `broker_sessions.py`, or `certificate.py`
  (markers appear only in `broker_driver.py` and its test file,
  confined to the G1 fix and the appended tests, the last of
  which begin after the `# --- ROUND8 ---` marker at test-file
  `:899`). Caveat: no pristine `448dcb2` checkout exists on this
  machine (no git repository here), so this is marker + recount
  + content evidence, not a byte-diff against the base commit;
  the pushing agent should still confirm the stage footprint
  with `git diff` before any push (see §8).
- **G3 decision — judged ACCEPTABLE for this stage, with a
  mandatory Windows follow-up.** The three native branches not
  asserted natively are real but narrow: the exact-15 s freshness
  boundary (inclusive), a quote at exactly `active_day`, and a
  rollover Pump with `quote_ready=false` itself. The Python
  mirror now tests all three (new tests at `:967-999` plus
  `:930-938`). The judgement rests on three points:
  1. Adding native asserts on Linux would create *un-run* native
     edits, violating the standing rule against marking
     Linux-skipped native runs as PASS and adding Windows-lane
     risk without Linux evidence. Refusing to add them here is
     the disciplined choice, not an evasion.
  2. The unready-rollover branch shares the identical code path
     already exercised natively: `SampleQuote` returns `true`
     on `!quote_ready` on every path, and Fixture G already
     exercises an ignored quote on the rollover path (ready
     previous-day quote, ignored by epoch bounds). Only the
     *reason* for ignoring differs, not the path taken.
  3. The boundary risk is nonetheless genuine and not covered by
     Python: the native operators (`<= 15` in `AZQuoteValid`,
     `< m_active_day` in `SampleQuote`) are separate code from
     the mirror, so a native off-by-one (e.g. `< 15`, or `<=`
     at the day lower bound) would pass Fixture G as-is (16 s
     stale is refused under either operator; interior quotes
     are unaffected) and would NOT be caught by any Python test.
  Therefore: acceptable as a *documented limitation of this
  stage*, NOT acceptable as a permanent closure. The Windows
  lane must adopt the implementer's §8 proposals (15 s-old
  counting quote step, unready-rollover finalizing a 0-tick day,
  recount of driver asserts, `suites.json` updated by exactly
  the added count, broker_sessions suite re-run on Windows)
  before any release claim repeats the ROUND7 native numbers.
  Until then those branches are covered by the Python mirror
  only and are labelled NOT RUN natively.

## 8. Check 7 — guards, strategy parameters, invalidation (PASS with caveat)

- **No guard weakened.** The G1 change is fail-closed in every
  case (§5 case analysis); the only behavioural delta versus
  the pre-filter scheme is strictly stricter. No gate order,
  bound, or tick-counting rule changed; no native file, runner,
  validator, adapter, or certificate code was touched by this
  stage (marker evidence, §7).
- **No strategy parameter changed.** The changed production file
  (`broker_driver.py`) contains no strategy parameter: grep for
  `2.25`, `live_enabled`, `EffectiveLive`, `TakeProfit`,
  `StopLoss` returns nothing. TP 2.25R, structural SL,
  sweep/rejection BE, one-fill regions, and the USD 100 risk
  bound are untouched. The test-file additions assert driver
  behaviour only.
- **Invalidation statement — correct, with one evidence caveat.**
  Python evidence is invalidated for the changed closure: the
  ROUND7 Windows full-Python result (2611 passed / 22 skipped /
  0 failed) was run on the `448dcb2` closure, and this stage
  changed `src/az03_native/broker_driver.py` and its test file,
  so that result no longer proves the new closure. Required
  before any release claim is repeated: re-run the touched
  Python tests, then the full Python suite, on Windows against
  the frozen source. Native evidence is NOT invalidated by this
  stage's changes *on the evidence available here* (marker
  confinement + recount + runner/validator content matching
  ROUND7 claims); the caveat is that no pristine `448dcb2`
  checkout exists on this machine for a byte-diff, so the final
  confirmation of "no native/runner/suites change in Stage 3"
  must be the pushing agent's `git diff` before push. That is a
  verification-procedure note, not a doubt about the conclusion:
  nothing in the native content contradicts ROUND7.
- **Still pending, unchanged:** real same-broker Observe (2
  complete trading days + rollover + accepted setup), operator
  MT5 `committed_native`, real monitor/installer/Telegram
  evidence, trust ceremony, signed final review, release
  certification. Nothing in this stage changes those, and this
  review claims none of them.

## 9. Tests run by this review (Linux)

Environment: system Python has no `pytest`/`cryptography`; runs
used the shared venv `~/workspace/az03/.venv/bin/python` (pytest
9.1.1) with `PYTHONPATH=src` from the tree root.

- Owned scope, `tests/test_az03_native_broker_driver.py` +
  `tests/test_az03_native_broker_sessions.py`:
  **78 passed, 1 failed** — exactly the implementer's counts
  (71 pre-existing + 7 new).
- Driver file alone: **58 passed, 0 failed**.
- New tests only (7 tests, `-k` filter): **7 passed**.
- Corroboration (not owned), runner both-bundle test
  `tests/test_az03_native_runner.py::test_broker_session_native_artifacts_require_fixed_hash_bound_bytes`:
  **1 passed**; combined owned + runner run: **79 passed,
  1 failed**.
- Lint: `ruff check src/az03_native/broker_driver.py
  tests/test_az03_native_broker_driver.py` — **all checks passed**.
- ROUND6 discriminator reproduction (independent script against
  `~/workspace/az03/d226a27/` mirror): Monday pumps yield
  **1, 2, 3, 4, 5**; rollover pump yields Monday record 5 and
  new-day count 1 — the new test fails on ROUND6 behaviour and
  passes now.
- **Pre-existing failure, NOT caused by this stage, reproduced
  unchanged:** 
  `test_certify_observe_passed_broker_absent_is_pending_with_valid_manifest`
  fails because `.tmp/az03-native-reference-final/manifest.json`
  is absent on Linux (`.tmp/` does not exist in this tree at
  all). It is the documented environmental provisioning gap
  (Stage 1 §7), unrelated to quote activity, and it was not
  "fixed" by provisioning or faking a reference. It must still
  be resolved by the documented Windows provisioning procedure
  before a full-suite claim.
- **Native: NOT RUN.** No MT5/MetaEditor exists on Linux; no
  native PASS is claimed for any suite, including
  broker_sessions.

## 10. Findings for the implementer / next stage (non-blocking)

1. **Citation corrections (report only, no code impact):**
   `AZQuoteValid` is a single line (`Broker.mqh:61`), not
   `:61-63`; Python `sample_quote` spans `:484-522`, not
   `:484-513` (`:513` is the day-bound line; the ID check at
   `:514` and the `note_tick`/`last_quote_id` update at
   `:519-522` follow); the `validate_native_evidence`
   broker_sessions branch `if` is at `fixtures.py:398` with
   markers at `:400-405` (the cited `:396-405` range covers it
   but starts two lines early). All other checked citations
   (driver `:260-271`/`:314`/`:318`/`:329`/`:335`, Fixture G,
   runner `:517-527`, validator `:232-260`, Python
   `pump`/`gated_pump` pass-through lines) verified exact.
2. **Observation — `sample_quote` clears suspension on entry**
   (`broker_driver.py:494`, `self.suspended = False` before the
   flag check). Outcome-equivalent to native (ignored quote →
   Pump ends unsuspended; refused `note_tick` re-sets
   suspension via `note_tick` itself), but a direct
   `sample_quote` call after an unrelated suspension would
   clear it. Harmless in the pump path; noted so a future
   refactor does not mistake it for a gate.
3. **Observation — global `last_quote_id` (G4) agreed.**
   Fail-closed, mirrored exactly, locked in by test. A future
   per-day-reset change must consciously update
   `test_quote_id_reused_on_a_new_day_is_not_counted_again`
   and the native `:259-270` code together.
4. **Test-coverage symmetry note (§6):**
   `manifest.commit.json` content-tamper-with-updated-hash and
   `manifest.json` deletion-from-disk are not directly tested
   in the owned file; the validator's uniform per-file loop
   plus chain check covers them by symmetry. Consider adding
   those two cells in a later test pass; not required for this
   stage's verdict.
5. **Follow-ups that must not be dropped:**
   (a) Windows lane adopts the G3 native boundary asserts and
   recounts before any release claim (§7); (b) full Python
   re-run on Windows on the frozen source (§8); (c) pushing
   agent confirms the Stage 3 footprint with `git diff`
   (native/runner/suites/validator untouched) before any push;
   (d) the pre-existing `.tmp/` frozen-reference failure is
   resolved by provisioning, never by faking a reference.
