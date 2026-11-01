# ROUND20 Item 4 — Fix report (narrow fix after PASS WITH LIMITATIONS review)

- Date: 2026-11-01. Worker: single worker; no subagents spawned.
- Tree: `~/workspace/az03/d4f497c/` only. Older trees untouched.
- Reviewed: `docs/handoffs/2026-10-28-az03-native/continuation/round20-item4-review.md`
  (verdict PASS WITH LIMITATIONS: 0 Critical, 2 Important, 3 Minor) and
  `docs/handoffs/2026-10-28-az03-native/continuation/round20-item4-report.md`
  (implementer report).
- This note does NOT rewrite the implementer report. Corrections to that
  report are recorded here as a dated correction addendum, consistent with
  prior items. The implementer report itself is preserved unchanged.
- Scope of this fix: close the review's required pre-re-run gaps only.
  No production code change, no assert change, no suites.json change.
  The only code file touched is the Item 4 fixture itself,
  `mt5/Tests/AZ03/StrategyCases.mqh` (diagnostic output + clarifying
  comments only; logic, formulas, assert names and counts unchanged).
- **All native cases remain NOT RUN on this machine** (no MT5 / MetaEditor /
  PowerShell / Wine / runner / private state) and **compilation is unproven
  here**. This is code-level work only, not Windows/MT5 proof, not release
  certification, not native acceptance, not real Observe evidence.
- Hard rules kept: no push, no Live, no EA attach, no migration commit
  (Observe-only), no real Telegram send, no guard loosening, no private
  content in any file written. No model selection is made or claimed here.

## 1. IMPORTANT I-2 — FIXED: good-side error codes now flow to both outputs

Problem (review §I-2): `good_target_error` and `good_clean_error` were
captured at `StrategyCases.mqh:298-299` (now :302-303 after the comment
edits below) but occurred nowhere else in the file — dropped from the
`strategy_guard_diag` Print and from the `steps[]` JSON, while only
`bad_error` was carried there. The isolated retry already carried both
retry error codes, so a side-effect branch (original valid_retry fails,
isolated retry passes) would have named the guard on the fresh pair but
not on the original pair.

Fix: additive diagnostic fields only, error codes only (same field-naming
discipline as the existing fields: `bad_error` in the Print,
`retry_target_error` / `retry_clean_error` in the isolated outputs).
No secret or private data — guard error codes only, no messages, prices,
setup ids, bindings, paths or payloads.

### 1.1 Guard Print — before / after

Before (`StrategyCases.mqh`, original guard loop, lines ~303-306):

```
      Print("strategy_guard_diag variant=",variant," ready=",ready," target_restore=",target_restored," clean_restore=",clean_restored,
         " bad_ok=",bad_ok," bad_ds=",ArraySize(ds)," bad_ps=",ArraySize(ps)," bad_error=",bad_error,
         " good_target=",good_target," good_clean=",good_clean," step_equal=",step_equal," state_equal=",state_equal,
         " seed_index=",saved.strategy.index);
```

After (now line 309; the only change on this line is the two added fields):

```
      Print("strategy_guard_diag variant=",variant," ready=",ready," target_restore=",target_restored," clean_restore=",clean_restored,
         " bad_ok=",bad_ok," bad_ds=",ArraySize(ds)," bad_ps=",ArraySize(ps)," bad_error=",bad_error,
         " good_target=",good_target," good_clean=",good_clean," good_target_error=",good_target_error," good_clean_error=",good_clean_error," step_equal=",step_equal," state_equal=",state_equal,
         " seed_index=",saved.strategy.index);
```

### 1.2 steps[] JSON — before / after

Before (lines ~308-312):

```
         ",\"good_target\":"+AZH1Bool(good_target)+",\"good_clean\":"+AZH1Bool(good_clean)+",\"step_equal\":"+AZH1Bool(step_equal)+",\"state_equal\":"+AZH1Bool(state_equal)+
```

After (now line 315):

```
         ",\"good_target\":"+AZH1Bool(good_target)+",\"good_clean\":"+AZH1Bool(good_clean)+",\"good_target_error\":"+AZJsonString(good_target_error)+",\"good_clean_error\":"+AZJsonString(good_clean_error)+",\"step_equal\":"+AZH1Bool(step_equal)+",\"state_equal\":"+AZH1Bool(state_equal)+
```

The new JSON keys are additive: `variant` / `rejected` / `unchanged` /
`continued` and all pre-existing diagnostic keys are unchanged, so the
opt-in Python check that reads only `rejected` / `unchanged` /
`continued` (and the 7/17 lengths) is unaffected.

### 1.3 Grep verification (mandatory, done)

```
grep -n "good_target_error\|good_clean_error" mt5/Tests/AZ03/StrategyCases.mqh
```

returns, in order: the two captures (:302-303), the Print occurrence
(:309), and the `steps[]` JSON occurrence (:315). Both codes now appear
in the Print statement AND in the `steps[]` JSON construction. The
isolated retry already carried both codes and is untouched.

## 2. IMPORTANT I-1 — CORRECTION RECORDED (wording + Windows ask, no code change)

### 2.1 Correction to the implementer report (§1.5, and §2 by implication)

The report's statement that "the exact failing component … is NOT
determinable from the sanitized journal" (§1.5) is overstated as written.
Elimination from the journal + code narrows the prime suspect further
than "not determinable", as the review's chain shows:

1. Fixture 8's full run passed on Windows (29 fixtures × 16 = 464 fixture
   asserts precede the guard loop; the journal holds 486 asserts with
   only the 4 guard failures), so no fixture assert failed — including
   fixture 8's `checked_steps`. `AZStrategySeed(8, 17, …)` runs a prefix
   of that same passing run, so `ready` is true for variants 5/6.
2. `Step` clears outputs at entry and works on a copy, assigning only on
   success; a succeeding bad Step would change the state text, so
   rollback-pass implies the bad Step failed (and output sizes are 0).
3. `Save` returns early without assigning when unconfigured, and
   `Restore` assigns only at the very end without mutating its input;
   if target Restore had failed, `Save(after)` would fail and `after`
   (default) could not text-match the seeded state — so rollback-pass
   implies target Restore succeeded.
4. Hence `rejected = loaded && !bad_ok && ds==0 && ps==0` failing forces
   `loaded = ready && target_restored && clean_restored` false, leaving
   **clean Restore as the only remaining component** — for both variants,
   which share the identical `saved` state (corruption type is
   irrelevant to Restore).

Corrected position: **clean Restore is the conditional first suspect,
NOT a proven failing component.**

### 2.2 The premise paradox — flagged explicitly

Deterministic identical Restores cannot differ: target and clean Restores
in the decomposed code run on identical fresh receivers with identical
input through deterministic validation, with module Restores taking
`const AZState&` and only reading. Therefore at least one premise about
the ORIGINAL loop — its exact formulas, object lifetimes, or reuse
across variants (the original code is not present in this tree to diff)
— or one runtime mechanism is not as modeled. The narrowing in §2.1,
taken literally, contradicts determinism, and this paradox must travel
with the hypothesis: if Windows returns `clean_restore=true` for 5/6,
the elimination's premises fail and the component must be re-derived
from the new diagnostics rather than continuing to assert clean Restore.

### 2.3 Explicit Windows ask (added to the Windows owed list)

Windows must explicitly confirm, from the new `strategy_guard_diag`
Print / `steps[]` fields (now including `good_target_error` /
`good_clean_error` per §1 above) for variants 5/6:

- (a) the `clean_restore` value for 5/6;
- (b) whether target and clean Restores differ at all for 5/6
      (`target_restore` vs `clean_restore`, and the corresponding
      `ready` value).

If (a) is true, the clean-Restore hypothesis is falsified and the
component must be re-derived from the full new diagnostic set; the
Windows lane must NOT continue to be sent looking at bad-Step / Step
code first while this confirmation is outstanding. The new diagnostics
resolve the question either way, which is why this correction does not
change the verdict or the disposition below.

### 2.4 What this correction does NOT do — stated explicitly

- It does NOT prove a product defect. No production rejection, mapping,
  decimal, or ordering code is implicated by elimination alone, and no
  production file was changed.
- It does NOT change the carried-OPEN disposition: the four strategy
  failures remain carried-OPEN (see §5). This is a diagnostic-carry
  outcome, not a fix claim.

## 3. Minors — disposition each

### 3.1 M-1 — Isolated-retry prose misattributes Restore failures as Step failures: CORRECTED

Correction (fix note, for implementer report §3.1.3): "If isolated retry
also fails, the good retry itself fails" is wrong as written.
`retry_step` conjoins restores and Steps
(`retry_target_restored && retry_clean_restored && retry_target &&
retry_clean`), so a target or clean Restore failure fails `retry_step`
with no Step failure at all. The corrected decision rule is: check the
`retry_*_restore` booleans and the retry error fields FIRST before
attributing an isolated-retry failure to Step. The same caveat applies
to the bad branch: `bad_rejected` includes `bad_restored`, so a
`bad_rejected` failure alone does not prove a bad-Step failure either.
The diagnostics themselves were always sound (restore booleans and
error codes are present in the isolated Print/JSON); only the prose
decision rule was wrong.

Code comment corrected in place as well (the isolated-function header
in `StrategyCases.mqh`, now lines ~180-186): the old sentence "the
retry_step assert alone covers a Step failure" is replaced by an
explicit CAUTION stating that `retry_step` conjoins restores AND Steps
and `bad_rejected` likewise includes `bad_restored`, so either failure
alone does NOT prove a Step failure — check the restore booleans and
error fields first. Comment only; no logic, formula, or assert changed.

### 3.2 M-2 — strategy_guards.passed conjoins isolated results: DISCLOSED + COMMENT ADDED

Disclosure: `AZStrategyItem4Isolated(all)` takes `all` by reference and
ANDs the isolated outcomes into it, so `strategy_guards.passed` now
conjoins the isolated results. An isolated-only failure therefore fails
`passed` — and fails the opt-in Python check that asserts
`guards["passed"] is True` — even if all original guards pass. This is
consistent with the registry counting the 10 isolated asserts as cases,
and it masks nothing (original failures still fail `passed`
independently), but it was undisclosed in the implementer report and is
disclosed here.

Code comment added in place (at the `AZStrategyItem4Isolated(all)` call
site in `AZStrategyGuards`, comment lines 348–352, call line 353): it states that
`passed` conjoins the isolated results, that an isolated-only failure
fails `passed` even if all original guards pass, and that original
failures still fail `passed` independently. Comment only; the
conjunction logic is UNCHANGED, as required.

### 3.3 M-3 — Timeout owed list completed (no Item 4 code change; Item 7 ownership stands)

The deferral of the timeout cause to Item 7 remains correct: no timeout
cause is determined here, no hang/deadlock is inferred, and no timeout
or production bound was changed. The implementer report §5 owed list
(items 1–5) is extended here with the four gaps from review M-3, for the
Windows lane with Item 7:

- (a) Timeout-config source / permission: what configuration source sets
      the runner timeout value applied to the strategy suite (runner
      config, suite config, or tester default), who owns that value, and
      whether Item 7 is permitted to raise it. Item 4 does not change
      any bound; the permission question belongs to Item 7's decision.
- (b) Cross-suite timeout correlation: round19 also timed out
      `clock_integration` and `clock_producer`. Those timeouts must be
      read together with the strategy timeout — they bear directly on
      global-runner-limit vs strategy-specific slowness, and a
      strategy-only explanation must not be accepted without that
      comparison.
- (c) Longer-timeout rerun decision question: is a longer-timeout rerun
      part of Item 7's decision, and if so, what would it prove? A
      longer timeout distinguishes "slow suite" from "stuck run" only
      if the rerun also returns per-section wall times and the last
      logged assertion; it must not be used merely to make the suite
      pass.
- (d) No-timestamp fallback: if the journal carries no per-assert
      timestamps, Windows should record instead: runner-log timestamps
      around the timeout, the last logged assertion name plus the
      suite wall time at timeout, and the tester-process state at
      timeout (still running vs already exited), together with the new
      `strategy_guard_diag` / `strategy_item4_isolated` Print lines
      for variants 5/6 and the `item4_isolated` JSON plus `steps[]`
      fields for 5/6 (report §5 items 3 and 5, unchanged).

Until report §5 items 3 and 5 are returned, the four original failures
stay carried-OPEN as in §5 below.

## 4. Verification

### 4.1 Tests (PYTHONPATH=src, this tree, 2026-11-01)

- `tests/test_az03_native_certificate.py`: **61 passed, 0 failed,
  0 skipped, 0 errors** (5.47 s). Matches the review's focused re-run.
- `tests/test_az03_native_strategy.py`: **1 skipped, 2 errors,
  0 passed, 0 failed** (0.22 s). The skip is the expected opt-in private
  DEMO native gate (`AZ03_NATIVE_INTEGRATION != 1`). Both errors are
  fixture-setup `FileNotFoundError` for
  `.tmp/az03-native-reference-final/manifest.json`, which does not exist
  in this tree (`.tmp/` excluded by design); they occur before any
  changed code runs. They are unchanged in kind from the review's
  re-run (same file, same fixture-setup stage, same pre-existing
  environmental cause) — confirmed, not newly introduced. This item
  touches neither the reference manifest nor
  `StrategyExpectedVectors.mqh`.

### 4.2 Ruff

No Python file was touched by this fix, so there is no touched-Python
Ruff scope. As a sanity check only:
`python3 -m ruff check tests/test_az03_native_strategy.py
tests/test_az03_native_certificate.py` → **All checks passed**.

### 4.3 Suites confirmation

`mt5/Tests/AZ03/suites.json` is UNCHANGED by this fix (no edit made to
it): **strategy 588, total 3718 across 22 suites** (recomputed from the
file: sum of all `case_count` values = 3718). No assert was added,
renamed, removed, or weakened, so no registry change was needed or made.
The review's executed-total note stands: registry 588 vs executed 587
(the pre-existing +1 base gap is carried, not created by Item 4 or by
this fix).

### 4.4 Files touched — complete list

1. `mt5/Tests/AZ03/StrategyCases.mqh` — fixture only, diagnostic output
   + comments only:
   - I-2: two fields added to the `strategy_guard_diag` Print and to the
     `steps[]` JSON (§1.1–1.2).
   - M-1: isolated-function header comment corrected (§3.1).
   - M-2: clarifying comment added at the `AZStrategyItem4Isolated(all)`
     call site (§3.2).
   - No production file, no Items 1–3 file, no existing assert, and no
     formula was modified. No `.git` metadata exists in this tree, so
     scope rests on the same marker/mtime/file-list basis as the review;
     the only file edited in this fix session is the one listed here
     plus this fix note.
2. This fix note:
   `docs/handoffs/2026-10-28-az03-native/continuation/round20-item4-fix-report.md`
   (new file, documentation only).
3. NOT touched: `mt5/Tests/AZ03/suites.json`, any production file under
   `mt5/Include/AZ03/`, any Items 1–3 file, any Python file, the
   implementer report (`round20-item4-report.md`), or the review
   (`round20-item4-review.md`).

## 5. Explicit limitations and disposition

- **The four strategy failures remain carried-OPEN:**
  `strategy_bad_step_rejected_5`, `strategy_bad_step_valid_retry_5`,
  `strategy_bad_step_rejected_6`, `strategy_bad_step_valid_retry_6`.
  This fix is a diagnostic-carry outcome, NOT a fix claim: it makes the
  next Windows re-run able to name the failing component (good-side
  error codes, clean-Restore confirmation, corrected decision rules),
  but it does not claim any of the four failures fixed or passing.
- **All native cases remain NOT RUN** on this machine; compilation is
  unproven here. Nothing in this note is Windows/MT5 proof, release
  certification, native acceptance, or real Observe evidence.
- Status remains `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING` until
  Windows/MT5 proof returns. Nothing here authorizes a push, Live
  enablement, EA attach, migration commit, or real Telegram send.
- Follow-up ownership (unchanged): Windows lane re-runs the strategy
  suite and returns the §5 diagnostics as extended by §3.3 above
  (including the §2.3 clean_restore confirmation); Item 7 owns the
  timeout-adequacy decision; any further Item 4 work is determined by
  the isolated-case and new-diagnostic outcomes, not by further guessing
  here.
