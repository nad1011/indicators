# ROUND20 Item 4 — Strategy guards (independent review)

- Reviewer: independent reviewer (did NOT implement this item). Single worker; no subagents spawned.
- Tree reviewed: `~/workspace/az03/d4f497c/` only. Older trees untouched.
- Implementer report reviewed: `docs/handoffs/2026-10-28-az03-native/continuation/round20-item4-report.md`.
- Files the implementer claims changed: `mt5/Tests/AZ03/StrategyCases.mqh` (fixture only)
  and `mt5/Tests/AZ03/suites.json` (registry only). Both were re-read in full; no
  claim below rests on the report's word alone.
- **Verdict: PASS WITH LIMITATIONS**
- **All native cases are NOT RUN here and compilation is unproven — code-level
  review only, not Windows/MT5 proof.** No MT5 / MetaEditor / PowerShell / Wine /
  runner / private state exists on this machine. The four original Windows failures
  remain carried-OPEN; nothing here claims them fixed or passing.

## 1. What was verified, item by item

### 1.1 Diagnosis — "ONE shared cause, not two": supported, with one sharpening (see I-1)

Verified from code, not from the report:

- Seed split: `AZStrategyGuards` seeds variants 0–4 with stop `-1` and variants 5–6
  with stop `17` (`StrategyCases.mqh:260-262`, `AZStrategySeed(8, variant>=5 ? 17 : -1, …)`).
  Variants 5/6 are the only guard variants seeded to bar 17.
- Fixture 8 is `opening_whole_pivot_leg`: 18 M5 bars, 108 H1 bars
  (`StrategyExpectedVectors.mqh:1166-1187`, `AZ_STRATEGY_FIXTURE_COUNT=29` at `:4`).
  The seed loop for 5/6 therefore consumes the full fixture state, and the retry
  `supplied` array is empty for 5/6 because the H1-collection loop is guarded by
  `variant<5` (`StrategyCases.mqh:264-266`); `bad_h1` is a copy of `supplied`, so it
  is empty for 5/6 as well.
- Corruption identity: variant 5 (`bad.high=1e20; bad.close=1e20`) is identical to
  passing variant 3, and variant 6 (`server_open/close += 3600`) is identical to
  passing variant 2 (`StrategyCases.mqh:272-280`). The corruption mechanisms are
  therefore proven by variants 2/3; what distinguishes 5/6 is the seeded state.
- Bad-rejection paths check out: variant 6 fails the Liquidity server/UTC mapping
  guard (`Liquidity.mqh:89-90`, `liquidity_mapping`); variant 5 reaches the
  OrderBlock decimal loop (`OrderBlock.mqh:83-84`) where `AZH1Decimal`
  (`H1Context.mqh:14` ff.) rejects 1e20 (>19-digit checked lineage).
- The report's claim that "no product defect is provable from the name-only
  sanitized journal" is honest: the round19 JSON strategy entry
  (`round19-windows-results.json`, attempt `round19-matrix-strategy01`) records
  `TIMEOUT_NO_SUMMARY`, 486 logged assertions, exactly 4 failures
  (`strategy_bad_step_rejected_5`, `strategy_bad_step_valid_retry_5`,
  `strategy_bad_step_rejected_6`, `strategy_bad_step_valid_retry_6`), and no error
  code, seed/restore result, component value, or per-assert timing. The absence of
  `strategy_bad_step_rollback_5/6` from the failed list, combined with per-variant
  assert order (rejected, rollback, valid_retry), does support the report's
  inference that rollback passed for 5/6.
- The good-retry trace could not be falsified from code: lifecycle valid controls
  confirm fixture 8 at stop 17 has opening window phase 3
  (`StrategyCases.mqh:377-379`, fixtures/stops/phases arrays); bar 14 low is 96
  (`StrategyExpectedVectors.mqh:1183`); pivot age arithmetic is 1200 s
  (good close 1767687900 − bar-14 close 1767686700), within the 3600 s bound.
  That is plausibility, not proof — correctly presented as such in the report.

### 1.2 Decomposition genuineness: genuine, no short-circuit masking remains in the bad-step loop

- Restores are evaluated as separate statements before any conjunction
  (`StrategyCases.mqh:292`: `target_restored=target.Restore(…); clean_restored=clean.Restore(…)`),
  so both Restores always run. The bad Step (`:295`), good target Step (`:298`)
  and good clean Step (`:299`) are likewise separate statements. `step_equal`
  (`:300`) and `state_equal` (`:301`) are computed unconditionally.
  `loaded`/`rejected`/`continued` are pure boolean conjunctions of already-captured
  values — no side effect is hidden behind `&&` any more.
- Final-value equivalence holds: evaluating an extra conjunct (clean Restore/Step)
  when an earlier conjunct is false cannot turn a false result true, and
  `unchanged` depends only on `target.Save` after the bad step, before the good
  steps. No requirement is weakened (see §1.3).
- One nuance, not a masking defect: when a good Step fails, `step_equal` /
  `state_equal` are computed over cleared/partial outputs, but `continued` is
  already false via `good_target`/`good_clean`, and the diagnostic Print reports
  every component separately, so an analyst cannot mistake an equality value for
  the cause.
- Isolated cases genuinely discriminate the four hypotheses (with the prose
  caveat in M-1):
  - Clean-Restore failure: original `rejected` fails (via `loaded`), isolated bad
    passes (it omits the clean-Restore conjunct), and the `clean_restore` diag
    field names it. Note the isolated bad formula also omits `ready`, but a
    failed seed leaves `saved` in its default state, which fails Restore
    (`Strategy.mqh:258` requires `configured`), so isolated-bad-pass still
    implies a restorable seed; the `ready` diag field covers the remainder.
  - Bad-step failure: isolated bad fails with the same bad bar, same seed, same
    empty H1 supply (isolated `empty[]` equals original `bad_h1` for 5/6), and
    `bad_ok`/`bad_ds`/`bad_ps`/`bad_error` name the guard.
  - Retry divergence: isolated `retry_step_equal` / `retry_state_equal` are
    vacuous-true when either retry Step fails (`StrategyCases.mqh:209-212`,
    `:241-244`), so they fail ONLY when both Steps succeed but outputs/states
    diverge — exactly as the report claims.
  - Bad-step side effects: isolated retry runs on fresh target+clean with no
    preceding bad step; isolated-retry-pass plus original-valid_retry-fail
    isolates pollution of the original target by the bad step. Original ds/ps
    reuse across bad→good cannot confound this because `Step` clears outputs at
    entry (`Strategy.mqh:234-235`).
- The isolated construction duplicates the original 5/6 construction exactly:
  same seed (8, 17), same good bar (`bars[0]` + `AZIfvgInput(good,
  bars[17].server_close, 103,104,102,103)`), same bad bars, same empty H1 supply.

### 1.3 Requirements preserved: yes

- Original asserts keep names and positions (`StrategyCases.mqh:307`):
  `strategy_bad_step_rejected_<variant>`, `strategy_bad_step_rollback_<variant>`,
  `strategy_bad_step_valid_retry_<variant>` for variants 0–6, including 5/6.
- Formulas match the report's stated originals: `rejected = loaded && !bad_ok &&
  ds==0 && ps==0`; `unchanged` = state-text equality after the bad step;
  `continued = good_target && good_clean && step_equal && state_equal`.
  No assert was renamed, removed, or weakened; no requirement (bad rejected,
  state rolled back, valid retry succeeds) was dropped.
- The report does NOT claim the four failures fixed or passing: §2 dispositions
  are all "FIXTURE decomposed + diagnostics; underlying component carried-OPEN",
  and §7 states the failures are NOT claimed fixed. Correct.

### 1.4 Diagnostics nonsecret + bounded: yes, with one gap (see I-2)

- `strategy_guard_diag` Print (`StrategyCases.mqh:303-306`, 7 executions, one per
  variant) and `strategy_item4_isolated` Prints (`:201-202`, `:213-214`,
  `:233-234`, `:245-246`; 4 executions) carry only variant index, booleans,
  output sizes, guard error codes, and seed index. Error fields use `error.code`
  only, never `error.message`. No prices, setup ids, bindings, paths, payloads,
  or private values are printed or stored.
- `steps[]` JSON (`:308-312`) is a superset of the original keys
  (variant/rejected/unchanged/continued preserved, diagnostic fields added);
  `restores[]` is untouched; `item4_isolated` is a new additive key in
  `strategy_guards` (`:345`). The opt-in Python check
  (`tests/test_az03_native_strategy.py:94-98`) reads only
  rejected/unchanged/continued and the lengths 7/17, so it is unaffected.
- Volume is bounded: 11 diagnostic Prints per suite run, no per-tick/per-bar
  logging (the seed loop prints nothing; pre-existing failure Prints in
  `AZRunStrategy` are unchanged).
- Gap: good-side error codes are captured but dropped in the original loop (I-2).

### 1.5 Suites arithmetic — recomputed precisely: registry update CORRECT as a delta-update

- Literal `AZAssert` call sites in `StrategyCases.mqh` now: 27.
  Executed counts: fixture loop 29 × 16 = 464; bad-step guards 7 × 3 = 21;
  corrupt-restore guards 17 × 3 = 51; lifecycle 4 × 5 + 7 × 3 = 41;
  isolated 10. **Executed total now 587.**
- The 10 new asserts each occur exactly once by literal name
  (`round20_item4_isolated_bad_rejected_5/6`, `…_bad_rollback_5/6`,
  `…_retry_step_5/6`, `…_retry_step_equal_5/6`, `…_retry_state_equal_5/6`),
  in bare blocks with no loop or conditional, called from the single call site
  `AZStrategyItem4Isolated(all)` (`StrategyCases.mqh:344`), itself called once
  from `AZStrategyGuards`. Literal count therefore equals executed count (10 = 10)
  for the new asserts.
- `suites.json` recomputed: 22 suites, **total 3718**; strategy **588**;
  controller 338, clock_integration 96, services 372, clock_producer 85 — all
  matching the Items 1–3 starting point. No other suite value changed.
- Adjudication: **strategy 588 and total 3718 are correct.** The +10 delta is
  exact, and the ROUND16 Task D caveat (strategy not reconcilable by literal+1)
  does not block it, because the new asserts are straight-line single-execution
  and the delta is applied to the established base rather than to a fresh
  literal recount. The pre-existing +1 discrepancy is carried, not created:
  base registry 578 vs base executed 577, now registry 588 vs executed 587.
  The report discloses the base gap (§4); it should also state the new executed
  total (587) explicitly in a future revision, but this is a documentation
  nicety, not an arithmetic error.

### 1.6 Scope: clean, within the limits of a tree without a git diff

- No production code file was modified by this item: `mt5/Include/AZ03/Strategy.mqh`
  predates the item (mtime 2026-10-31 07:41 vs item files 20:24–20:27), and a
  full-tree grep for `round20_item4`, `strategy_guard_diag`,
  `strategy_item4_isolated`, and `item4_isolated` finds only `StrategyCases.mqh`
  and the item-4 report itself.
- No Python file was modified: no `bad_step` string exists in `src/` or `tests/`;
  the certificate floor claim is accurate — `MINIMUM_CASES["strategy"]=578`
  (`src/az03_native/certificate.py:58`) is checked as a floor
  (`case_count < MINIMUM`, `:251`), so 588 satisfies it without change, and no
  test asserts an exact 578 value (grep over `tests/`/`src/` finds none).
- No Items 1–3 file was touched: `StrategyCases.mqh` and `suites.json` appear in
  none of the Items 1–3 file lists (Item 1: Loop/ClockProducer/ServiceRuntime/
  ClockIntegration/clock mirrors; Item 2: OperatingClock/Controller/
  ControllerCases/ClockMaintenance; Item 3: Controller/ControllerCases), and all
  non-strategy suite values match the Items 1–3 starting point.
- Caveat (honest limit): this tree carries no `.git` metadata, so scope rests on
  marker grep, mtimes, file lists, and registry comparison — not on a
  cryptographic diff. That is sufficient for a code-level review but is not a
  substitute for the push-time remote verification the parent agent performs.

### 1.7 Focused re-runs: match the report exactly

- `tests/test_az03_native_certificate.py` (PYTHONPATH=src): **61 passed** (5.12 s).
- `tests/test_az03_native_strategy.py` (PYTHONPATH=src): **1 skipped, 2 errors**
  (0.20 s). The skip is the opt-in private DEMO native gate
  (`tests/test_az03_native_strategy.py:77-78`, `AZ03_NATIVE_INTEGRATION != 1`).
  Both errors are fixture-setup `FileNotFoundError` for
  `.tmp/az03-native-reference-final/manifest.json`, which does not exist in this
  tree; they occur before any changed code runs. They are genuinely pre-existing
  and environmental: this item touches neither the reference manifest nor
  `StrategyExpectedVectors.mqh`, and `.tmp/` is excluded from the tree by design.
- Ruff sanity on the two test files: **All checks passed**
  (`python3 -m ruff check tests/test_az03_native_strategy.py tests/test_az03_native_certificate.py`).

### 1.8 Timeout carry to Item 7: deferral correct, owed list substantially complete

- Correct: the timeout cause is NOT determined, no hang/deadlock is inferred, and
  no timeout or production bound was changed here. That restraint is right —
  changing a bound to make a suite pass would be out of scope for a guard
  diagnostic item.
- The 486-count position inference is arithmetically correct (464 fixture + 21
  bad-step guard + 1 further assert = 486, i.e. at/into the corrupt-restore loop,
  whose first assert per variant is `rejected`) and is honestly presented as
  consistent-with, not proof-of, position.
- The owed list (report §5, items 1–5: runner timeout value + wall time;
  per-section wall times or last-assert journal timestamp; last logged assertion
  plus new diag/isolated Prints for 5/6; tester-process state at timeout;
  `item4_isolated` JSON plus `steps[]` fields for 5/6) covers the slow-vs-stuck
  vs too-small-timeout distinction. Gaps are Minor (M-3), not blocking.

## 2. Findings

### Critical: none.

### Important

**I-1. The report overstates "component NOT determinable": elimination from the
journal + code narrows the prime suspect to the clean Restore — but the same
elimination exposes a premise paradox the report never addresses.**

Chain (each link verified in code):

1. Fixture 8's full run passed on Windows: 29 fixtures × 16 = 464 fixture
   asserts precede the guard loop, the journal holds 486 asserts with only the 4
   guard failures, so no fixture assert failed — including fixture 8's
   `checked_steps`. `AZStrategySeed(8, 17, …)` runs a prefix of that same passing
   run (identical supplied-H1 logic), so `ready` is true for 5/6.
2. `Step` clears outputs at entry and works on a copy (`next = m`), assigning
   `m = next` only on success (`Strategy.mqh:234-244`); `Advance` appends history
   and increments the index (`Strategy.mqh:199-200`). A succeeding bad Step
   would therefore change the state text, so rollback-pass implies the bad Step
   failed (and output sizes are 0).
3. `Save` returns early without assigning when unconfigured
   (`Strategy.mqh:253-256`), and `Restore` assigns `m = s` only at the very end
   (`Strategy.mqh:337`), without mutating its input and without TimeCurrent /
   MathRand. If target Restore had failed, `Save(after)` would fail and
   `after` (default) could not text-match the seeded state — so rollback-pass
   implies target Restore succeeded.
4. Hence `rejected = loaded && !bad_ok && ds==0 && ps==0` failing forces
   `loaded = ready && target_restored && clean_restored` false, leaving
   **clean Restore as the only remaining component** — for both variants, which
   share the identical `saved` state (corruption type is irrelevant to Restore).

Paradox the report must confront: target and clean Restores in the decomposed
code run on identical fresh receivers with identical input through deterministic
validation (`Strategy.mqh:258-337`; module Restores take `const AZState&` and
only read). Deterministic identical Restores cannot differ. Therefore at least
one premise about the ORIGINAL loop (its exact formulas / object lifetimes /
reuse across variants — the original code is not present in this tree to diff)
or one runtime mechanism is not as modeled. The report's §1.5 ("exact failing
component … is NOT determinable") is simultaneously too weak (it misses this
narrowing) and too confident (it does not flag that the narrowing, if taken
literally, contradicts determinism).

Required action (report correction + Windows confirmation, no new code
required for this finding): amend report §1.5/§2 to carry clean Restore as the
first suspect WITH the determinism caveat stated; add to the Windows owed list
an explicit confirmation item — `clean_restore` for variants 5/6 from the new
diag, and whether target/clean Restores differ at all. If Windows returns
`clean_restore=true` for 5/6, the elimination's premises fail and the component
must be re-derived from the new diag rather than continuing to assert clean
Restore. The new diagnostics resolve this either way, which is why this finding
does not change the verdict to FAIL — but the Windows lane must not be sent
looking at bad-Step/Step code first while the sharpest hypothesis is unstated.

**I-2. Good-side error codes are captured but dropped from the original-loop
diagnostics.**

`StrategyCases.mqh:298-299` capture `good_target_error` and `good_clean_error`,
but each identifier occurs exactly once in the file (declaration only): neither
appears in the `strategy_guard_diag` Print (`:303-306`) nor in the `steps[]`
JSON (`:308-312`). Only `bad_error` is carried there. The isolated retry, by
contrast, carries both retry error codes in Print and JSON (`:213-214`, `:221`,
`:245-246`, `:253`). Consequence: if the original valid_retry fails while the
isolated retry passes (the side-effect branch), the analyst knows the original
target was polluted but not which guard fired on the original pair; isolated
fresh-pair codes are only a partial substitute.

Required action: add `good_target_error` and `good_clean_error` to the
`strategy_guard_diag` Print and to the `steps[]` JSON entries before (or as part
of) the Windows re-run. Small, additive, nonsecret (guard codes only). This is
Important rather than Critical because the isolated retry still supplies
retry error codes for fresh pairs and the booleans still localize the side.

### Minor

**M-1. Isolated-retry decision prose misattributes Restore failures as Step failures.**

Report §3.1.3: "If isolated retry also fails, the good retry itself fails."
But `retry_step` conjoins restores and Steps
(`StrategyCases.mqh:209-211`: `retry_step = retry_target_restored &&
retry_clean_restored && retry_target && retry_clean`). A target or clean
Restore failure fails `retry_step` with no Step failure at all. The Print/JSON
fields disambiguate (restore booleans and error codes are present), so the
diagnostics are sound — only the prose decision rule is wrong.

Required action: correct §3.1.3 to check `retry_*_restore` and error fields
before attributing an isolated-retry failure to Step; apply the same caveat to
the bad branch (`bad_rejected` includes `bad_restored`).

**M-2. `strategy_guards.passed` now conjoins the isolated results, undisclosed.**

`AZStrategyItem4Isolated(all)` (`StrategyCases.mqh:344`) takes `all` by
reference and ANDs the isolated outcomes into it (`:226`, `:258`). That is
consistent with the registry counting the 10 isolated asserts as cases, and it
masks nothing (original failures still fail `passed` independently). But the
report never states it, and the opt-in Python check asserts
`guards["passed"] is True` (`tests/test_az03_native_strategy.py:95`), so an
isolated-only failure will fail that check even if all original guards pass.

Required action: add one disclosure line to the report (§3.1.3 or §4). No code
change required.

**M-3. Timeout owed list has small gaps (deferral itself is correct).**

Report §5 items 1–5 omit: (a) the runner timeout value's configuration source
and owner, and whether Item 7 is permitted to raise it; (b) cross-suite
correlation — round19 also timed out `clock_integration` and `clock_producer`,
which bears on global-runner-limit vs strategy-specific slowness; (c) whether a
longer-timeout rerun is part of Item 7's decision; (d) a fallback if the
journal carries no per-assert timestamps (runner log timestamps).

Required action: extend the §5 owed list with (a)–(d). No Item 4 code change;
Item 7 ownership stands.

## 3. Observations (not findings)

- The corrupt-restore guard loop (`StrategyCases.mqh:320-342`) is still
  short-circuited (original form). That is out of Item 4's scope and not a
  defect of this item, but if the timeout resolves and corrupt-restore failures
  appear, the same decomposition treatment will be needed there.
- No compile defect was spotted on reading (array handling, JSON helpers,
  Print arity, and bare-block scoping in the isolated function all follow
  existing file patterns; `AZIfvgInput` is already used by the original loop),
  but this is explicitly NOT a compilation claim — MetaEditor proof is owed
  from the Windows lane.
- Report line citations are approximate in a few places (e.g. guard loop cited
  at `:262` vs new-file loop at `:260`; Step clear cited at `:234/:236` vs
  actual `:234-235`). Immaterial; not counted as findings.

## 4. Bottom line for the parent agent

- **Verdict: PASS WITH LIMITATIONS.** The decomposition is genuine, requirements
  are preserved, diagnostics are nonsecret and bounded, suites arithmetic is
  correct (strategy 588, total 3718), scope is clean, focused Python/Ruff checks
  match the report, the four failures are honestly carried-OPEN, and the timeout
  deferral to Item 7 is correct.
- The two Important follow-ups are: (1) correct the diagnosis section to carry
  clean Restore as the conditional first suspect with the determinism caveat,
  and confirm `clean_restore` for 5/6 on Windows; (2) add the dropped
  good-side error codes to the original-loop Print + `steps[]` JSON.
- Nothing in this review authorizes a push, Live enablement, EA attach,
  migration commit, or real Telegram send. Status remains
  `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING` until Windows/MT5 proof returns.
