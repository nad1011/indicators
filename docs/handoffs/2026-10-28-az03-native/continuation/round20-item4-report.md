# ROUND20 Item 4 — Strategy guards (implementer report)

- Base: `d4f497c` (`feature/az03-native-mql5`), local tree only.
- Status: fixture decomposed and instrumented in code; **all native cases
  NOT RUN on this machine** (no MT5 / MetaEditor / PowerShell / Wine /
  runner / private state) and **compilation is unproven here**. Nothing
  below is Windows/MT5 proof or release certification.
- Hard rules kept: no push, no Live enablement, no production EA attach
  or AlgoTrading change, no migration commit (Observe-only), no real
  Telegram send, no real trade/SLTP, no trust-key action. No guard
  loosened (258 bound, 600/300/3000 clock limits, 2000 ms agreement,
  `release_producer_unavailable` refusal, Tester-only EffectiveLive,
  1 GiB/record/batch limits, USD1000/order risk budget, TP 2.25R,
  structural SL, liquidity BE, regional locks, daily 3%, floor 90000,
  buffer 200). No private bindings/journal/ledger/account/credential/
  key/binary/`.tmp` content in any file written. All previous reports
  and old evidence preserved; no Items 1–3 files touched.
- Items 1–3 starting point (per task, not re-verified here): suites
  total 3708, controller 338, clock_integration 96, services 372,
  clock_producer 85, strategy 578.

## 1. Diagnosis (before fixing)

### 1.1 What the Windows record actually says

Source: `continuation/round19-windows-results.json`, strategy entry
(`TIMEOUT_NO_SUMMARY`, 486 logged assertions, 4 failures). The four
failed names are exactly:

- `strategy_bad_step_rejected_5`, `strategy_bad_step_valid_retry_5`
- `strategy_bad_step_rejected_6`, `strategy_bad_step_valid_retry_6`

Notably ABSENT from the failed list: `strategy_bad_step_rollback_5`
and `strategy_bad_step_rollback_6`. Per-variant assert order in
`mt5/Tests/AZ03/StrategyCases.mqh` (original guard loop) is rejected,
then rollback, then valid_retry, so a logged valid_retry failure for a
variant implies that variant's rollback assert was already logged — and
it passed. The sanitized JSON records names only: no error code, no
seed/restore result, no component value, no per-assert timing. That
absence is itself a finding: the failing component cannot be identified
from the sanitized record alone, which is why §3 instruments it.

### 1.2 What distinguishes steps 5/6 from the passing steps

All evidence is in `AZStrategyGuards` (`StrategyCases.mqh:257` ff.,
original loop at `:262`) and `AZStrategySeed` (`:159`).

- Seed: variants 0–4 call `AZStrategySeed(8, -1, ...)` — the loop
  `for(i=0; i<=stop && ok; i++)` never runs, so `saved` is the bare
  Init state (empty history). Variants 5–6 call
  `AZStrategySeed(8, 17, ...)` — 18 steps over fixture 8
  (`opening_whole_pivot_leg`, `StrategyExpectedVectors.mqh`
  fixture 8: 18 M5 bars, 108 H1 bars), so `saved` is the full fixture
  state: history bars 0–17, the opening setup created at bar 17
  (see §1.4), and all 108 H1 bars consumed by the seed pointer.
- Good bar: variants 0–4 retry `bars[0]` with `supplied` = H1 bars
  whose close is ≤ `bars[0]` close (106 bars). Variants 5–6 retry a
  synthetic next bar built by
  `AZIfvgInput(good, bars[17].server_close, 103,104,102,103)` — i.e.
  server 08:20–08:25 UTC, contiguous with bar 17 (08:15–08:20) — with
  `supplied` EMPTY (the H1-collection loop is guarded by
  `variant<5`), and `bad_h1` therefore also empty.
- Bad bar: variant 5 is the EXACT corruption of passing variant 3
  (`bad.high=1e20; bad.close=1e20`); variant 6 is the EXACT corruption
  of passing variant 2 (`bad.server_open+=3600;
  bad.server_close+=3600`, UTC fields unshifted). The corruption
  mechanisms are therefore proven working by variants 2/3; they are
  not what distinguishes 5/6.

Conclusion: the distinguishing feature is the SEED STATE (seeded to
bar 17 vs empty), not the corruption type and not the retry bar's
shape. Variants 5/6 are the only guard variants that exercise
reject/rollback/retry from a non-empty, setup-carrying checkpoint
with an empty H1 supply.

### 1.3 One cause or two? One shared cause, not two

`rejected_*` and `valid_retry_*` for the same variant are not two
independent defects: they are two asserts over the SAME target/clean
pair, the SAME `saved` checkpoint, the SAME bad bar and the SAME good
bar, evaluated in one loop iteration. A single failing component in
that shared setup (seed, either Restore, the bad Step, or either
good Step) can fail both asserts together, and the per-variant
pairing (5 fails both, 6 fails both, 0–4 fail neither) is exactly
what a shared seeded-state cause predicts. The two variants (5 vs 6)
also share that cause: they differ only in corruption type, and both
corruption types pass on the empty seed. So: ONE shared cause for all
four failures, located in the seeded-state guard path, with the
precise component still undetermined (see §1.5).

### 1.4 Code trace: why no product defect is provable from this evidence

Traced for variant 5 (bad = 1e20 high/close) and variant 6 (bad =
server times +3600), from the seeded state:

- Variant 6 bad: `CAZStrategy::Step` (`Strategy.mqh:234`) clears
  outputs first (`:236`), then `Advance` → Liquidity `Advance`
  rejects on server/UTC mapping (`Liquidity.mqh:89`,
  `liquidity_mapping`) because the shifted server times no longer map
  to the unshifted UTC times under the zero-offset fixture map.
  Rejection is by the existing mapping guard, not by any new code.
- Variant 5 bad: Liquidity and Ifvg accept the bar's times, then
  OrderBlock `Advance` calls `AZH1Decimal` on the bar prices
  (`OrderBlock.mqh:83`); `AZH1Decimal` (`H1Context.mqh:14`) rejects
  1e20 (21-digit text > 19-digit checked lineage). Rejection is by
  the existing decimal guard. The same paths reject variants 3/2.
- Good retry (both variants): Liquidity ordering holds (good open
  08:20 = last close 08:20), Ifvg creates no parent (no zone
  inversion), OrderBlock decimals are ordinary, OpeningStep finds
  window 0 already phase 3 (completed at bar 16, setup created at
  bar 17) and emits nothing, ProtectTimeline retains the bar-14 low
  pivot (96; age 1200 s ≤ 3600, close 103 not below it) and creates
  no new pivot, Enhance has no prepared setups, so the Step should
  succeed identically on target and clean. No failure point was found
  in this trace for the good retry, and no failure point was found
  in Restore: `CAZStrategy::Restore` (`Strategy.mqh:258`) does not
  mutate its input state (it copies to a local `s` and assigns `m`
  only at the end), and target/clean Restores are deterministic over
  the same `saved`.

Therefore, on the evidence available here, there is NO provable
product defect: changing production rejection, mapping, decimal, or
ordering code without a failing component would risk loosening a
guard to make an assert pass, which is forbidden. No production file
was changed. The defect, if any, is in the FIXTURE's ability to say
which component failed — and that is what §3 fixes.

### 1.5 What is NOT determined (carried-OPEN, not guessed)

- The exact failing component (seed `ready`, target Restore, clean
  Restore, bad-Step result, bad output sizes, target good-Step,
  clean good-Step, step-text equality, state-text equality) is NOT
  determinable from the sanitized journal, because the original
  guard computed all of these through short-circuited `&&`
  expressions (`loaded`, `rejected`, `continued`) and logged only
  the three final booleans. No seed/restore cause is guessed here.
- No hang or deadlock is inferred from the timeout (see §5).

## 2. Per-failure disposition

| Failure | Disposition | Proof / reason |
|---|---|---|
| `strategy_bad_step_rejected_5` | FIXTURE decomposed + diagnostics (§3); underlying component carried-OPEN, owner: Windows lane (ROUND20 return contract) | Corruption identical to passing variant 3; rejection path traced to existing OrderBlock decimal guard; original assert name, formula and requirement unchanged; new isolated bad case (§3) differs from the original ONLY by the clean-Restore conjunct, so its Windows outcome isolates that conjunct. |
| `strategy_bad_step_valid_retry_5` | FIXTURE decomposed + diagnostics (§3); underlying component carried-OPEN, owner: Windows lane | Good retry traced to success on code (§1.4); original assert unchanged; new isolated retry case (§3) removes the preceding bad step, so its Windows outcome isolates bad-step side effects from a genuine retry failure. |
| `strategy_bad_step_rejected_6` | FIXTURE decomposed + diagnostics (§3); underlying component carried-OPEN, owner: Windows lane | Corruption identical to passing variant 2; rejection path traced to existing Liquidity mapping guard; otherwise as for rejected_5. |
| `strategy_bad_step_valid_retry_6` | FIXTURE decomposed + diagnostics (§3); underlying component carried-OPEN, owner: Windows lane | Same good bar and same trace as valid_retry_5; otherwise as for valid_retry_5. |

No failure is dispositioned "product defect fixed": no product defect
was proven, and none was invented. No failure is dispositioned
"fixed and passing": all native cases are NOT RUN here, so no
passing claim is made. The four original asserts remain in place with
their requirements intact (bad step rejected, state rolled back,
valid retry succeeds); weakening any of the three would be wrong and
was not done.

## 3. Files changed — before / after behaviour

### 3.1 `mt5/Tests/AZ03/StrategyCases.mqh` (fixture only; no production code)

Before: `AZStrategyGuards` computed `loaded`, `rejected` and
`continued` as single short-circuited expressions. If target Restore
failed, clean Restore was never attempted; if target Step failed,
clean Step was never attempted; and only the three final booleans
were recorded in the guards JSON. A single component failure was
therefore indistinguishable from any other, and the sanitized
journal could only report the assert name.

After (same file, same assert names, same requirements):

1. Decomposed original guard loop (current lines ~284–313): each
   component is captured separately and always evaluated —
   `ready`, `target_restored`, `clean_restored`, `bad_ok`,
   `bad_ds`/`bad_ps` sizes, `bad_error`, `good_target`,
   `good_clean`, `step_equal`, `state_equal`, `seed_index` — and
   the three asserts are computed as the same conjunctions as
   before: `rejected = loaded && !bad_ok && ds==0 && ps==0`,
   `unchanged` = state-text equality after the bad step,
   `continued = good_target && good_clean && step_equal &&
   state_equal`. Proof of unchanged semantics: AND is associative
   and commutative, and evaluating an extra conjunct (clean
   Restore/Step) when an earlier conjunct is false cannot turn a
   false result true; `unchanged` depends only on target.Save and
   is untouched. No requirement is weakened.
2. Bounded, nonsecret diagnostics: one `strategy_guard_diag` Print
   per variant and the same fields added to the `steps[]` JSON
   entries (variant, booleans, guard error codes, output sizes,
   seed index). No prices, setup ids, bindings, paths, payloads or
   private values are printed or stored. Error codes are the short
   guard codes already produced by the product (e.g.
   `liquidity_mapping`, `h1_decimal_range`).
3. New isolated guards, `AZStrategyItem4Isolated` (current lines
   188–256), called from `AZStrategyGuards` and reported under a
   new `item4_isolated` array in the `strategy_guards` JSON (the
   existing `steps`/`restores` arrays and their keys are unchanged,
   so the opt-in Python native check that reads `rejected`/
   `unchanged`/`continued` from `steps`+`restores` is unaffected).
   Each isolated case duplicates the original 5/6 seed/good/bad
   construction exactly, on fresh objects:
   - Isolated bad: fresh target only; `bad_rejected` differs from
     the original `rejected` ONLY by omitting the clean-Restore
     conjunct. If isolated bad passes on Windows while the original
     rejected fails, the failing component is the clean Restore
     (or the seed, which both share and which the `ready` field
     shows). If isolated bad also fails, the bad step itself (or
     its Restore) is the component, and `bad_error` names the
     guard that fired.
   - Isolated retry: fresh target+clean, no preceding bad step;
     `retry_step` covers a Step failure, while `retry_step_equal`
     and `retry_state_equal` are vacuous-true when either Step
     fails, so a failure of either alone means both Steps
     succeeded but outputs/states diverged. If isolated retry
     passes while the original valid_retry fails, the preceding
     bad step pollutes the retry (a product side-effect defect to
     fix then, with the component identified). If isolated retry
     also fails, the good retry itself fails from the seeded
     state, and the target/clean error fields identify where.
   All isolated asserts are straight-line (no loop), so literal
   count equals executed count (§4).

No other file in the tree was touched by this item. In particular,
no Items 1–3 files were modified, and no production file
(`mt5/Include/AZ03/*`) was modified.

### 3.2 `mt5/Tests/AZ03/suites.json` (registry only)

Before: strategy `case_count` 578. After: 588 (+10, the new
isolated asserts). No other suite changed. See §4 for totals and
the counting note.

### 3.3 This report (new file, documentation only)

`docs/handoffs/2026-10-28-az03-native/continuation/round20-item4-report.md`
(this file). No Python file was changed: no Python code mirrors the
native guard logic (searched: no `bad_step` in Python), and the
certificate minimum for strategy (`src/az03_native/certificate.py`
`MINIMUM_CASES["strategy"]=578`) is a floor, so 588 satisfies it
without change.

## 4. New / changed native asserts and suites.json totals

Changed asserts: NONE renamed, removed or weakened. The three
original guard asserts per variant keep their names and formulas
(§3.1.1).

New asserts (all suite `strategy`, all straight-line, all NOT RUN):

| Assert | Discriminates |
|---|---|
| `round20_item4_isolated_bad_rejected_5` | Bad step (1e20) rejected from seeded state, without clean-Restore conjunct |
| `round20_item4_isolated_bad_rollback_5` | State unchanged after isolated bad step 5 |
| `round20_item4_isolated_retry_step_5` | Both fresh target+clean accept the good retry after seed 17 |
| `round20_item4_isolated_retry_step_equal_5` | Both retry Steps succeeded but outputs diverged (only this failure mode fails it) |
| `round20_item4_isolated_retry_state_equal_5` | Both retry Steps succeeded but saved states diverged (only this failure mode fails it) |
| `round20_item4_isolated_bad_rejected_6` | Bad step (server +3600) rejected from seeded state, without clean-Restore conjunct |
| `round20_item4_isolated_bad_rollback_6` | State unchanged after isolated bad step 6 |
| `round20_item4_isolated_retry_step_6` | Both fresh target+clean accept the good retry after seed 17 |
| `round20_item4_isolated_retry_step_equal_6` | Both retry Steps succeeded but outputs diverged |
| `round20_item4_isolated_retry_state_equal_6` | Both retry Steps succeeded but saved states diverged |

suites.json before / after:

| | Before | After |
|---|---|---|
| strategy | 578 | **588** (+10) |
| controller | 338 | 338 (unchanged) |
| clock_integration | 96 | 96 (unchanged) |
| services | 372 | 372 (unchanged) |
| clock_producer | 85 | 85 (unchanged) |
| **Total (22 suites)** | **3708** | **3718** |

Counting note (transparent, does not change the delta): source
inspection counts 577 executed `AZAssert` calls inside
`StrategyCases.mqh` itself (fixtures 464 + bad-step guards 21 +
corrupt-restore guards 51 + lifecycle 41). The registry base of 578
is taken as authoritative per the task and predates Item 4; the
1-count difference is unchanged by this item, and the +10 delta is
exact because all 10 new asserts are straight-line (10 literals =
10 executed).

## 5. Timeout: cause NOT determined; Windows diagnostic owed

The strategy suite timed out with 486 logged assertions and no
accepted final summary. No timeout cause is determined here, and no
hang/deadlock is inferred from the timeout alone.

Count observation (consistent with, not proof of, position): 486 =
464 fixture asserts + 21 bad-step guard asserts + 1 further assert,
which places the timeout just after the bad-step guard loop, at or
into the corrupt-restore guard loop. That loop re-seeds to bar 17
and runs full Restore validation (final-identity checks, opening
lifecycle rebuild, pivot rebuild) per variant, so it is a plausible
slow section — but the sanitized JSON contains no per-section
duration, no runner timeout value, and no tester-process state, so
"slow section" vs "runner timeout too small" vs "stuck" cannot be
distinguished from code. This question belongs with Item 7
(runtime completion) and the Windows lane; no timeout or production
bound was changed here.

Exact Windows diagnostic owed on the next strategy run (owner:
Windows lane, with Item 7):

1. The runner timeout value applied to the strategy suite, and the
   suite's wall time at timeout.
2. Per-section wall time: fixture loop, bad-step guard loop,
   corrupt-restore guard loop, lifecycle cases (or, equivalently,
   the journal timestamp of the last assertion before timeout).
3. The last logged assertion name before timeout, and the new
   `strategy_guard_diag` / `strategy_item4_isolated` Print lines
   for variants 5/6 (these are the component values §1.5 needs).
4. Whether the tester process was still running at timeout or had
   already exited (distinguishes a slow suite from a stuck run).
5. The new `item4_isolated` JSON from the summary, and the
   component fields of the `steps[]` entries for variants 5/6.

Until (3) and (5) are returned, the four original failures stay
carried-OPEN as in §2; they must not be marked fixed on the basis
of this code change alone.

## 6. Focused Python + Ruff results

No Python files were touched, so there is no touched-Python test
scope; the runs below are the focused checks for the files this
item touches (native fixture + registry) and their nearest Python
consumers.

- `tests/test_az03_native_certificate.py`: **61 passed** in 5.09 s.
  (Covers registry handling, including the updated suites.json;
  strategy 588 satisfies the 578 minimum floor.)
- `tests/test_az03_native_strategy.py`: **1 skipped, 2 errors**.
  The skip is the expected opt-in private DEMO native gate
  (`AZ03_NATIVE_INTEGRATION != 1`). The 2 errors are environmental
  and pre-existing, unrelated to this change: both error at fixture
  setup with `FileNotFoundError` for
  `.tmp/az03-native-reference-final/manifest.json`, which does not
  exist in this tree because the baseline construction excludes
  `.tmp/` by design. The error occurs before any changed code is
  exercised, and this item does not touch
  `StrategyExpectedVectors.mqh` or the reference manifest.
- `suites.json` validity: parsed as JSON; totals recomputed as
  3718 (strategy 588), all other suites unchanged.
- Ruff: no Python files touched, so no touched-file Ruff scope
  exists. As a sanity check only,
  `python3 -m ruff check tests/test_az03_native_strategy.py
  tests/test_az03_native_certificate.py` → **All checks passed**.
  (System `ruff` binary is not installed on this machine;
  `python3 -m ruff` was used.)
- Secret scan of changed files (`StrategyCases.mqh`,
  `suites.json`): no credentials, keys, bindings, journal/ledger,
  account, path or payload content. The only pattern hits are the
  words "nonsecret" in this item's own comments. Diagnostics print
  booleans, sizes, guard error codes and a seed index only.

## 7. Explicit limitations

- All native cases are NOT RUN on this machine; compilation is
  unproven here (no MT5/MetaEditor). The decomposed guard, the
  diagnostics and the 10 new asserts are code-reviewed only.
- The four original Windows failures are NOT claimed fixed. They
  are carried-OPEN pending the Windows re-run diagnostics in §5.
- No product behaviour was changed, so no guard, risk, TP/SL/BE,
  clock, or strategy semantics claim follows from this item.
- Status remains `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.
  Nothing here is release certification, native acceptance, or
  real Observe evidence.
- Follow-up ownership: Windows lane re-runs the strategy suite and
  returns §5 diagnostics; Item 7 owns the timeout-adequacy
  decision; the next Item 4 fix (if any) is determined by the
  isolated-case outcomes in §3.1.3, not by further guessing here.
