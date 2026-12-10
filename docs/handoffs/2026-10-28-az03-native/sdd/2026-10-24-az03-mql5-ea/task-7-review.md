### Spec Compliance

- Issues found: Task7's Restore validity is incomplete. A consumed opening window can be restored as ready and produce a second signal in the same window; see Important I1. The ordinary exact-composition implementation otherwise follows the brief: `mt5/Include/AZ03/Strategy.mqh:21`, `mt5/Include/AZ03/Opening.mqh:32`, `mt5/Include/AZ03/M5Protection.mqh:83`.
- Review scope: base `e9916811f6891b467a89878212ad26df5c44cefc`, head `fbe49a07e0c408e396c1f8da4d4d5830a0b8ab4b`; all 13 changed files accounted for in `review-task7-source-projection.diff:9`. The first whole-projection tool response truncated its middle; the hidden hunks were recovered from the same diff in bounded ranges. No changed source file was separately reread. The generated literal header was reviewed through its generator, representative structure, in-memory deterministic regeneration, frozen provenance and actual native observations under the controller's stated ruling.
- Cannot verify from this task: historical broker-clock certification, full-window replay, durable composite serialization and broker admission/execution/release behavior. They are later task/release requirements; this review makes no Live-readiness claim. Task7 has pure `Init/Step/Save/Restore` interfaces at `mt5/Include/AZ03/Strategy.mqh:181`, `:194`, `:203`, `:209`.

### Strengths

- Correctly separates the S04 source-stage merge from physical priority and preserves original unmerged parents through the two allowed-ID filters. Required protected child IDs never become optional parents (`mt5/Include/AZ03/Strategy.mqh:35`, `:39`, `:41`, `:44`; `mt5/Include/AZ03/M5Protection.mqh:63`). The retained actual 0930 collision observation selects opening after rejecting the intermediate S04 winner, matching the frozen oracle (`tests/test_az03_native_strategy.py:55`).
- Preserves first qualifying displacement consumption during ordinary processing, the initial H1 slope check, separate opening dual consensus and disabled S04 trend gate (`mt5/Include/AZ03/Opening.mqh:96`, `:98`; `mt5/Include/AZ03/Strategy.mqh:30`). Fixed session clocks, first-extrema ties, prior binary ATR and missing-window journals are explicit (`mt5/Include/AZ03/Opening.mqh:37`, `:49`, `:53`, `:77`, `:132`).
- Protection retains strict width-two pivots, strict greater-than-60-minute expiry, gap reset, favorable tick comparison, deterministic pivot ordering and the entire contiguous center-to-source leg; original ATR and source/campaign tokens survive the transform (`mt5/Include/AZ03/M5Protection.mqh:13`, `:23`, `:31`, `:96`, `:108`, `:122`). Stops retain `max(tick, .25 * original ATR)` with outward rounding and fixed 2.25R (`mt5/Include/AZ03/M5Protection.mqh:128`; `mt5/Include/AZ03/Strategy.mqh:13`). No replacement position cap is introduced; the selected-output bound follows current-close physical merge (`mt5/Include/AZ03/M5Protection.mqh:76`; `mt5/Include/AZ03/Strategy.mqh:229`).
- Step commits a complete local state only after all newly consumed H1/M5 modules and final evidence checks succeed. Failed steps clear returned outputs while retaining committed state; Restore assigns only at its end (`mt5/Include/AZ03/Strategy.mqh:143`, `:199`, `:201`, `:286`). Actual retained observations cover seven failed-step rollbacks and 17 rejected-checkpoint continuations (`mt5/Tests/AZ03/StrategyCases.mqh:172`, `:199`).
- Tests compare real production stages and decision journals to untouched frozen functions, including fresh-instance midpoint restarts; they do not fill actual fields from expected literals (`mt5/Tests/AZ03/StrategyCases.mqh:92`, `:114`, `:238`, `:242`; `src/az03_native/strategy_vectors.py:188`, `:211`, `:248`).

### Issues

#### Critical (Must Fix)

- None found.

#### Important (Should Fix)

- **I1 — Restore accepts reopening a consumed opening window.** `mt5/Include/AZ03/Strategy.mqh:254` checks only phase/count bounds and, for ready phase 2, completed-range geometry. It never verifies that retained observations already consumed the first qualifying break. A saved state from `AZStrategySeed(8,17,...)` (`opening_whole_pivot_leg`) has window 0 at phase 3, count 3, a valid completed range and a committed opening selection. Changing only `state.strategy.opening.windows[0].phase` to 2 passes every Restore check: the range/count are already valid, final selection validation is independent of phase, and the unchanged pivots/modules still validate. Restore then commits the altered phase at `mt5/Include/AZ03/Strategy.mqh:286`.

  The next contiguous bar `(open=103, high=106, low=102, close=105)` at the prior bar's server close remains inside the 03:00 NY window, has a 2-point positive body versus prior ATR `2.7142857142857144`, and meets the unchanged bullish H1/tick conditions. `mt5/Include/AZ03/Opening.mqh:71` processes that forged ready phase and `:98` consumes/emits another opening signal. The valid consumed state skips it. The same missing validation can resurrect a first-break-rejected window when later H1 consensus aligns. This breaks the explicit first-break-consumption and exact restart requirements; valid-range geometry alone is insufficient evidence of source lifecycle.

  Validate the active window lifecycle against retained causal observations, or retain and verify sufficient original consumption evidence, including accepted and rejected first breaks. Add focused native regressions changing consumed to ready and ready to consumed, asserting rejection, unchanged prior state and clean continuation. Existing corrupt-Restore variants at `mt5/Tests/AZ03/StrategyCases.mqh:199` never alter phase/count. This finding is established by source control flow and a read-only arithmetic/input check; no native run was repeated under the controller's prohibition.

#### Minor (Nice to Have)

- None recorded.

### Checks Performed

- Read all new native, generator, schema and test logic in the supplied source projection. Named focused unchanged-code checks: original opening/protection/trend semantics against frozen `opening_range.py:122`, `shared_source_m5_protection.py:37`, `shared_source_trend.py:35`; source-versus-physical identity reconstruction in `mt5/Include/AZ03/S04Regions.mqh:36`, `:98`, `:150`; actual M5 clock/tail validation in `mt5/Include/AZ03/Liquidity.mqh:217`; H1 warmup/gap persistence in `mt5/Include/AZ03/Trend.mqh:5`; module restore safety in `mt5/Include/AZ03/H1Context.mqh:352`. No broader source crawl.
- Read-only Python `-B` verification intercepted exporter directory/write methods in memory. Regenerated all 29 vectors through isolated frozen imports and compared the entire generated header byte-for-byte: 484588 bytes, SHA256 `3211cd76cb47f2100973f5bd7b250f5149e82e4ff6de9a9c9744ff5ca4088e18`. Verified all 121 frozen byte hashes and all 27 loaded project import paths; manifest SHA256 `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a` (`src/az03_native/strategy_vectors.py:248`, `:258`, `:261`, `:270`). Inputs cover 694 M5 and 2133 H1 observations. Only the explicitly authorized current runner differs from the frozen manifest; all original snapshot hashes remain exact.
- Independently revalidated all eight retained proofs with `validate_native_evidence`, including current-source hashes, immutable compiled inputs, runtime/compiler snapshots, journals and suite/nonce bindings (`src/az03_native/fixtures.py:121`). All accepted, compiler errors/warnings 0/0; strategy nonce `7ec03a8d643b4e57940bcd941a12f6ef`, 537 assertions/0 failures. Deliberate RED remains accepted only with its expected one failure. Evidence: `.tmp/task7-evidence/final-current-proof.json`, `.tmp/task7-evidence/controller-current-proof.json`.
- Independently compared all 406 actual native case/field projections to freshly evaluated frozen expectations and checked all 24 retained guard observations. Built a wire record from the actual native `opening_whole_pivot_leg` output and validated its full opening/shared/protection evidence against the current schema. This independently extends the checked-in wire test, which constructs its record from frozen vector output (`tests/test_az03_native_strategy.py:101`).
- Retained full run reads `2033 passed, 3 skipped in 212.67s`; raw log SHA256 `efbd39fd66bf60f5b2dd5df40ccd0e3c525d8617ab29841a3b8ce8d738b4eb06` (`.tmp/task7-evidence/full-final.txt`). No suite, native, account, financial or research run was repeated. No source/index/branch/reference/database/Pine mutation was made; this ignored review artifact is the only written file.

### Assessment

**Task quality:** Needs fixes.

**Reasoning:** Ordinary native composition and retained parity/provenance evidence are strong. Restore still accepts an inconsistent opening lifecycle that changes future strategy output, so the task's exact continuation contract is not yet satisfied.
