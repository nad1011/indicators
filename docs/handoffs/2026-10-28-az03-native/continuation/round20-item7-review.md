# ROUND20 Item 7 — INDEPENDENT REVIEW (runtime completion and performance)

- Reviewer: independent of the Item 7 implementer. Nothing below takes the
  implementer report on trust: every bound, print, timeout value, latency
  figure, registry total, and test count was recomputed or re-read from
  source by this reviewer.
- Base: `d4f497c`, local tree `~/workspace/az03/d4f497c/` only. Older
  trees untouched.
- Reviewed: `continuation/round20-item7-report.md` (implementer report),
  `CONTINUE-HERE-ROUND20.md` (item 7), `continuation/round19-windows-results.json`,
  the Item 4 report (`round20-item4-report.md`) and fix note
  (`round20-item4-fix-report.md`) for the timeout carry.
- **All native cases are NOT RUN on this machine** (no MT5 / MetaEditor /
  PowerShell / Wine / runner / private state) and **compilation is
  unproven here**. This review is code review only: not Windows/MT5
  proof, not release certification, not native acceptance, not real
  Observe evidence.
- Hard rules kept: no push, no Live enablement, no production EA attach
  or AlgoTrading change, no migration commit (Observe-only), no real
  Telegram send, no real trade/SLTP, no trust-key action, no guard or
  production bound loosened, no source file edited, no implementer
  report edited. This review file is the only file written. No private
  bindings/journal/ledger/account/credential/key/binary/`.tmp` content
  is included below (fixture paths named by the task itself excepted).

## Verdict: PASS WITH LIMITATIONS

The instrumentation is correct, print-only, and nonsecret; the
per-suite finiteness conclusions hold under recomputation; the
WalkBack exception is real and correctly framed; the 600 s value is
the tracked controller value and no permanent timeout change is
justified yet; the availability reconciliation is honest; scope and
test counts reproduce exactly. One Important finding (I-1) changes
how the recommended diagnostic rerun must be authorized: the tracked
script offers **no** timeout parameter for these three suites, so the
rerun cannot be done parameter-only — it needs user go-ahead for a
temporary tracked-script edit or explicit user approval of an
untracked invocation. That is a decision-routing correction carried
in this review, not a code defect, and it does **not** require a fix
worker before Item 8. All other findings are Minor wording or
arithmetic approximations whose corrections are recorded here; none
changes a conclusion. Item 7 may proceed to Item 8 with the
limitations below carried as documented, provided the Windows-lane
handoff carries the corrected I-1 rerun mechanics.

- Critical: 0. Important: 1. Minor: 6.
- Claims: 1 confirmed, 2 confirmed, 3 confirmed in conclusion
  (component arithmetic corrected), 4 confirmed (deferral agreed),
  5 confirmed, 6 confirmed except the rerun-mechanics gap (I-1),
  7 confirmed in substance (two wording imprecisions, M-5/M-6),
  8 confirmed.

## 1. Independent recomputation — per-suite remaining work

### clock_producer — FINITE, confirmed

- Journal 33 = version assert + 32 file asserts. I counted code
  `AZAssert` occurrences (excluding comment lines) in
  `mt5/Tests/AZ03/ClockProducerCases.mqh`: 84 total; 32 up to and
  including `clockprod_proves_coverage_advance` (`:264`). Remaining:
  84 − 32 = **52 file asserts**, as claimed.
- Restart `Begin` bound: `Begin` (`OperatingClock.mqh:2255-2270`)
  loops `BeginStep` (`:2229-2254`, exactly one cursor `Advance` per
  call at `:2241`) under a 1,000,000 guard (`:2263`); empty home
  returns READY immediately (`LatestHeadPresent` false, `:2235`).
  `Advance` (`:1858-1990`) reads exactly one batch per walk call and
  folds exactly one pending batch (≤ 256 records) per fold call, and
  post-Item-2 `BeginScratch` runs only on a fresh/new target
  (`:1894-1900`), not on every unverified call. Main stream has 14
  retained records (asserted `:255`), so batches B ≤ 14 and
  `Begin` terminates in ≤ 2B + 1 ≤ **29** `BeginStep` calls, four
  orders of magnitude inside the guard. Confirmed.
- Coalesce256: sliced cursor/writer loops at
  `ClockProducerCases.mqh:698/:706`, each guard 100,000, one batch
  per call. See M-2 on the "~520" approximation; the hard bound is
  the guard and the diagnostic print reports actual counts.

### clock_integration — FINITE, confirmed

- Code `AZAssert` occurrences: 95 total; `clockint_bar_developing_h1_exemption`
  is file assert 71 (`:1044`), `clockint_bar_no_late_signal` is file
  assert 72 (`:1046`). Remaining after the last logged assert:
  95 − 71 = **24 file asserts (72–95)**, as claimed.
- The 9 ROUND19 failures are file asserts 17–48 (verified by
  ordinal: first at `:350`, last `sectionB_cursor_sliced_to_ready_exact`
  at `:756`), all before the bar section (`:1042-1046`). Execution
  reached file assert 71, so the Section B Timer block (drive loop
  capped at 50, `:352`, `timer_calls<=50` asserted `:361`) had
  finished; it is not the timeout site. Confirmed.
- After the bar section: `AZCIFrame` (`:190-208`, fresh-home writer
  `Begin` → READY immediately, PairStep × 2, Poll × 2),
  `AZCIReplay` (`:210-217`, single-shot `ResetAndVerify` plus a
  100,000-guarded `Advance` loop that cannot iterate on a
  READY/ERROR result), candidate/panel/Item-3 sections, and the
  ROUND20 Loop section whose restore loop is guard-capped at
  1,000,000 (`mt5/Include/AZ03/Services/Loop.mqh:926`, one `Advance`
  per call). The only post-bar `while` loop I found besides
  guard-capped replay loops is the panel path loop at `:1403`
  (guard 10,000, segment grows each iteration). No unbounded loop
  found after the last print other than the §2 WalkBack caveat
  (every `ResetAndVerify` goes through it). Confirmed.

### strategy — FINITE in step count, wall time underivable, confirmed in conclusion

- Executed file asserts recomputed: fixtures 29 × 16 = 464
  (`AZ_STRATEGY_FIXTURE_COUNT=29`, `StrategyExpectedVectors.mqh:4`),
  bad-step guards 7 × 3 = 21, corrupt 17 × 3 = 51, isolated 10,
  lifecycle forged 4 × 5 = 20 + valid 7 × 3 = 21 = 41. Total 587;
  + version assert = 588 = registry. Journal 486 = 1 + 464 + 21
  exactly, so the implementer's correction of Item 4's arithmetic
  (Item 4 read 486 as 464 + 21 + 1 into the corrupt loop) is
  **confirmed**: the timeout window is corrupt variant 0's work
  before its first assert, and the `strategy_corrupt_start` print
  (`StrategyCases.mqh:327`) precedes that work. Last logged file
  assert is `strategy_bad_step_valid_retry_6` (guard #21, file
  assert 485). Remaining: 51 + 10 + 41 = **102 file asserts**.
- Step-call bound recomputed (tighter than the report, same
  conclusion): corrupt ≤ 339 (17 variants × (Seed ≤ 18 + 2 Steps);
  variant 14 seeds 17), isolated ≤ 42 (2 blocks × (Seed 18 + bad
  Step 1 + retry Steps 2)), lifecycle forged ≤ 104 (seeds 68 +
  Continue ≤ 36: variant 1 ≤ 13 iterations × 2 Steps worst case),
  lifecycle valid ≤ 361 (seeds 18+18+17+15+32+17+230 = 347 +
  continuation 7 × 2 = 14). Total ≤ **844 < ~900**. See M-1: the
  report's own components (374 + 140 + 354 + 44 = 912) sum above
  its "<~900" claim, and its "valid 354" undercounts Seed by one
  per control (`Seed` loops `i<=stop`, `StrategyCases.mqh:166`).
  The conclusion survives the corrected arithmetic.
- Step-path loop audit: `AZStrategySeed` H1 pointer (`:166`,
  pointer increases over a finite H1 array), insertion sorts
  (`:120`, `AZRunStrategy` sort), `OrderBlock.mqh:9/14/22` digit
  scans (bounded by string length), `H1Context.mqh` decimal loops
  (bounded by string length / 28 significant digits),
  `Opening.mqh:33` insertion (index decreases to 0), all
  `Strategy.mqh` loops `for` over finite arrays. No Sleep, no
  file wait, no retry loop on the corrupt/isolated/lifecycle path
  (Restore/Save/StateText are in-memory; `StateText` at `:125`
  builds over finite arrays). Per-`Step` string-building cost
  (full stage JSON per bar in `AZRunStrategy` `:92`, full
  checkpoint text per comparison) has no existing cap, so no wall
  time is derivable from code. Confirmed.

## 2. WalkBack exception — CONFIRMED, deferral AGREED

- `WalkBack` (`OperatingClock.mqh:1739-1771`): `while(true)` with
  **no in-walk batch/record cap**. Termination only via genesis
  (`prev_name` empty) or a name/SHA/decode/read failure. The
  `batch_count` variable is incremented (`:1755`) but never
  capped. The in-code comment (`:1757-1762`) states the design
  intent explicitly.
- The 4096 / 1,000,000 figures check out and apply where claimed:
  legacy full replay `AZClockProofReplay` returns ERROR at
  `batch_count > 4096` (`:1073`, i.e. ≤ 4097 iterations);
  writer `Begin` guard is 1,000,000 (`:2263`); pre-walk head
  bounds are 1,048,576 records / 1 GiB bytes in
  `VerifyHeadBasics` (`:1726-1727`), which check the head's
  *claimed* totals, not walked totals — so they do not bound a
  cyclic walk. A cyclic chain would require a SHA256 preimage
  cycle (batch names are content addresses checked at `:1747`
  and `:1750`), so fixture termination is expected but, as the
  report says, not proven; formally the loop is unbounded and
  `m_walk_records` would grow without limit.
- Judgment: leaving the cap unadded is the right call for this
  item. A cap is a production behavior change (it would newly
  refuse streams the current code accepts — the cursor path
  deliberately allows denser streams than the legacy 4096 cap,
  per the `:1757-1762` comment), and its limit (batches? walked
  records?) needs its own design and review. Exposure is narrow:
  only single-shot `ResetAndVerify` is unguarded (writer `Begin`
  and Loop restore paths are guard-capped at 1,000,000). Carry
  as a documented limitation with a follow-up item; do **not**
  gate Item 8 on it. If the instrumented rerun stalls inside a
  `ResetAndVerify` (orphan-replay print present, next section
  print absent), WalkBack is the first suspect, as the report
  states. No cap is required before Item 8.

## 3. Instrumentation — all 15 print sites VERIFIED print-only and nonsecret

Sites located by grep for `item7` (clocks at
`ClockProducerCases.mqh:161`, `ClockIntegrationCases.mqh:239`,
`StrategyCases.mqh:267` guards clock and `:432` suite clock):

| Suite | Sites (lines) |
|---|---|
| ClockProducerCases | 275 restart_begin, 279 restart_begin_done, 286 restart_commit_done, 711 beginstep_calls, 767 cases_complete |
| ClockIntegrationCases | 1053 bar_done, 1055 orphan_start, 1085 orphan_replay, 1114 candidate_start, 1486 cases_complete |
| StrategyCases | 327 corrupt_start, 356 corrupt_variant (one site, executes ≤ 17 times), 452 fixtures_done, 454 guards_done, 457 cases_complete |

- Print-only: every site is a standalone `Print` statement. No
  assignment to program state, no gate/return/control-flow change
  (ternaries such as `(begin2 ? 1 : 0)` and `(rejected ? 1 : 0)`
  are read-only). The only other `Print(` lines in
  `StrategyCases.mqh` are pre-existing Item 4 / fixture prints
  (`:106`, `:205`, `:217`, `:237`, `:249`, `:311`, `:439`).
- Fields are nonsecret: stage names, `GetTickCount64` elapsed ms,
  sequence/record/byte/call counts, variant numbers, booleans as
  0/1, and the orphan status code. No payload, digest, binding,
  path, price, setup id, nonce, ticket, or file content appears
  in any item7 print line (grep for digest/binding/path/price/
  ticket/nonce/key/password/account over those lines: no hits).
  No `Sleep` added; elapsed figures use real monotonic time.
- `cases_complete` placement is correct in all three suites:
  producer `:767` and integration `:1486` sit after the last
  assert and before the return string; strategy `:457` sits
  after `AZStrategyLifecycleCases()` has executed (`:456`) and
  before the final append/return (`:458`), so it separates a
  cases stall (print absent) from a harness summary-write stall
  (print present, no summary). The harness summary path itself
  (`AZ03Harness.mq5`, FileOpen/WriteString/Flush/Close, then
  `INIT_SUCCEEDED`) contains no loop, as claimed.
- StrategyCases split: the final statement now appends restart
  (pre-existing line), then `item7_guards_json`, then
  `item7_lifecycle_json` (`:451-458`), in the same order the
  report states the original one-liner used. `AZAppendJSON`
  (`IfvgCases.mqh:71`) comma-separates only when the target is
  non-empty, which holds throughout, so the appended JSON order
  and content are unchanged. The Item 4 guard Print (`:311`)
  and `steps[]` JSON (`:319`) still carry `good_target_error` /
  `good_clean_error` exactly as the Item 4 fix note specifies
  (captures `:306-307`, Print `:313`, JSON `:319`); no Item 4
  assert, formula, diagnostic key, or count was altered by the
  Item 7 prints. Confirmed.

## 4. Timeout recommendation — values CONFIRMED, rerun mechanics CORRECTED (I-1)

- `scripts/test_az03_mql5.ps1` verified: `Run-Terminal` default
  `TimeoutSeconds = 55` (`:75`); controller invoked with 600
  (`:431`); replay via `ReplayTimeoutSeconds` parameter, default
  1800, range 60–3600 (`:11`); other suites fall through to the
  55 s default (`:432`). The timeout lives in the tracked runner,
  not `suites.json` (case counts only) and not a Tester default
  (Tester ini sets `ShutdownTerminal=1` at `:417`). **600 s is
  genuinely the tracked controller value, not an invented number.**
- ROUND19's applied timeout is unrecorded: the results JSON
  contains no timeout field (grep for `TimeoutSeconds`: no hit;
  `22024` Tick2 figures also absent — only `906.571` appears,
  inside `p4_summaries` full-order `processing_latency`).
  "ROUND19 used 55 s" is therefore not established, as the
  report states, and Windows must confirm the actual runner and
  timeout before any "55 s was too small" claim.
- No tracked runner timeout was changed: the script's mtime
  predates the Item 7 edits, and lines 75/430-432 are intact.
- No permanent timeout change is justified yet: agreed. The
  producer mechanism (Item 2 PENDING-forever) is fixed in code,
  integration/strategy wall times are unmeasured, and a blind
  increase could mask a stuck run (§2 WalkBack).

## 5. Availability reconciliation — CONFIRMED in substance

- 906.571 ms: `p4_summaries` full-order
  `processing_latency.max_callback_ms = 906.571` in the JSON, and
  in code `ControllerCases.mqh:1073` formats that field from
  `az_controller_latency`, assigned exactly once at `:574`
  (`az_controller_latency=controller.MaxCallbackMs()`) from the
  main-flow controller instance, after its `Shutdown()` call in
  the idle-fix function. `MaxCallbackMs` (`Controller.mqh:1194`)
  returns `m_max_callback`, updated only inside `Tick`
  (`:846-852`) as the `GetMicrosecondCount` duration of
  `Drive()` divided by 1000.0 (milliseconds). The assignment at
  `:574` precedes the management-fix cases in `AZControllerCases`
  call order (`:1071`), so no management-phase callback can feed
  it. 906 ms cannot bound Tick2 paths. Confirmed.
- ~22.025 s / ~21.870 s: `round19-windows-review.md:60` records
  phase Tick2 callbacks as 22024.830 ms / 21870.429 ms — the
  report's rounded seconds match. The phase prints live in
  `AZControllerManagementFixCases` (`ControllerCases.mqh:688`,
  tick prints `:770-773`, health line carrying `callback_ms`),
  on that function's own local controller instances, never
  copied into `az_controller_latency`. Whether 22 s is compute
  inside `Drive()` or Tester/agent stall is undetermined from
  the sanitized record, and the report says so; the P4
  diagnostics file itself frames the discrimination the same
  way (`ControllerP4Diagnostics.mqh:24`: mono start/end values
  let a gap be placed against log timestamps "even if the log
  itself is flushed late (process stall vs log-flush
  discrimination)"), and the sanitized record carries no such
  mono pair for Tick2. Confirmed.
- "Plausible contributor, not one common cause": honest. The
  report asserts plausibility (a 22 s callback is ~40% of a
  55 s budget in one call) without asserting causation, and
  distinguishes the fixed Item 2 defect (clock suites) from
  strategy-specific cumulative string/CPU cost. See M-5/M-6 for
  the two wording imprecisions, which do not affect this
  judgment.

## 6. Scope and tests — CONFIRMED (with the mtime caveat and a rerun note)

- Scope: `item7` markers occur only in the three Cases files
  (no hits under `mt5/Include/`, `mt5/Services/`, `scripts/`, or
  `src/`); the three Cases files are the newest source files in
  the tree by mtime (20:55–20:56, clustered within ~20 s of each
  other, after `suites.json` at 20:40 and the runner script at
  15:54; `OperatingClock.mqh` at 19:52 predates Item 7). This is
  consistent with "only the three Cases files + report" but, as
  the task requires stating, the tree has no git metadata, so
  scope cannot be diff-proven — mtime + marker evidence only.
  Newer `.pytest_cache`/`.ruff_cache`/`__pycache__` files are
  test-run artifacts, not source changes.
- `AZAssert` literal counts (code occurrences, comment lines
  excluded): ClockProducerCases 84, ClockIntegrationCases 95,
  StrategyCases 27 — exactly as claimed. Hence **0 new/changed
  asserts**.
- `suites.json` recomputed from the file: 22 suites, total
  **3719** (strategy 588, clock_producer 85, clock_integration
  96, controller 338, services 372, broker_sessions 134, all
  others unchanged). Unchanged, as required for diagnostics-only
  work.
- Focused tests re-run by this reviewer: with a clean TMPDIR,
  `tests/test_az03_native_certificate.py` +
  `tests/test_az03_native_clock_producer.py` +
  `tests/test_az03_native_clock_producer_extra.py` =
  **97 passed**; `tests/test_az03_native_strategy.py` =
  **1 skipped, 2 errors**; combined **97 passed / 1 skipped /
  2 errors**. Ruff on the same four files: **All checks passed**.
  The 2 strategy errors are genuinely pre-existing and
  environmental: fixture-setup `FileNotFoundError` for
  `.tmp/az03-native-reference-final/manifest.json`, which does
  not exist in this tree (`.tmp/` excluded by design); the
  failure occurs while reading the frozen reference manifest,
  before any changed code is exercised, and this item touches
  neither that manifest nor `StrategyExpectedVectors.mqh`.
- Rerun note (reviewer environment, not an implementer defect):
  my first rerun failed with `OSError: No space left on device`
  because `/tmp` (512M tmpfs) was 100% full with
  `/tmp/pytest-of-root` (512M of accumulated pytest scratch).
  Re-running with `TMPDIR` pointed at a scratch directory
  reproduced the implementer's counts exactly. The scratch
  directory was removed after the run. Future Linux runs that
  hit the same wall should set TMPDIR or clear stale pytest
  scratch rather than treating the errors as test failures.

## Findings

### Important

- **I-1 — The 600 s diagnostic rerun is not parameter-available
  for these three suites; the report's §5.3 conditional does not
  hold in fact.** The tracked script's parameter block
  (`test_az03_mql5.ps1:2-12`) contains no general timeout
  parameter — only `ReplayTimeoutSeconds`, which the dispatch
  (`:430-432`) applies to the replay suite alone. For
  clock_producer, clock_integration, and strategy the dispatch
  hardcodes the 55 s default (`:432`). The report's sentence
  ("a one-off diagnostic invocation at a non-default timeout,
  if the Windows lane's runner accepts it as a parameter
  without editing the tracked script, is a Windows-lane
  operational choice") is conditional, so it is not false, but
  I verified the condition is false for the tracked script:
  there is no such parameter. **Required correction (decision
  routing, not code):** the Windows-lane handoff must state
  that the 600 s diagnostic rerun requires either (a) user
  go-ahead for a temporary tracked-script timeout change
  (reverted after the diagnostic, or converted to a permanent
  change only on the §5.2 evidence), or (b) explicit user
  approval to run an untracked invocation — noting the
  ROUND20 handoff's own warning that ignored local scripts do
  not replace the tracked guarded runner. The Windows lane
  cannot authorize this rerun on its own. This does not change
  the instrumentation, the FINITE verdicts, or the
  no-permanent-change recommendation, and it needs no Item 7
  code change — which is why the verdict is PASS WITH
  LIMITATIONS rather than FAIL — but the handoff must not
  present the rerun as parameter-only.

### Minor

- **M-1 — Strategy Step-call component arithmetic is internally
  inconsistent, though the conclusion survives.** Report §1.3/§4
  components (17 × ≤ 22 + forged ≤ ~140 + valid 354 + isolated
  ≤ ~44) sum to 912, above its own "<~900" claim; "valid 354"
  undercounts Seed by one Step per control (Seed loops
  `i<=stop`, `StrategyCases.mqh:166`: valid seeds total 347,
  not 340, so valid total is 361, not 354); corrupt per-variant
  Steps are ≤ 20 (Seed ≤ 18 + 2 Steps), not ≤ 22; corrupt
  per-variant Saves are 3 (after + a + b, `:347-355`), not 2.
  Corrected total ≤ 844 (see §1 above), so "<~900" and FINITE
  stand. Also the Step-loop summary ("only while-style
  constructs are the H1 pointer and an insertion sort") omits
  the transitive decimal/digit loops (`H1Context.mqh`,
  `OrderBlock.mqh:9/14/22`); I verified each is length-bounded,
  so FINITE stands. Carry the corrected arithmetic in §1; no
  code change needed.
- **M-2 — Coalesce "~520 sliced calls per loop" is approximate
  and may be exceeded by a few calls.** The sliced loops are
  hard-guarded at 100,000 (`ClockProducerCases.mqh:698/:706`),
  so there is no safety issue, and the new print reports the
  actual counts — but walk + fold over ~261 batches is ~522
  calls, and the post-tail stream (`c2_head2`) adds at least
  one more batch, so "≤~520" should be read as "~520s", not a
  strict bound. The report's "~" already signals approximation;
  Windows should use the printed counts, not the "~520" figure.
- **M-3 — In-file integration comment misstates the next assert.**
  `ClockIntegrationCases.mqh` (~:1047-1051) says "the next file
  assert is the orphan assert." The next file assert after
  `clockint_bar_developing_h1_exemption` (`:1044`) is
  `clockint_bar_no_late_signal` (`:1046`, file assert 72); the
  orphan asserts follow at `:1078` and later. The implementer
  report §0 states this correctly; only the in-file comment is
  wrong. Cosmetic: correct it the next time this file is
  touched; the `clockint_bar_done` print (`:1053`, after the
  latebar assert) already brackets the latebar computation
  correctly, so no diagnostic is misplaced.
- **M-4 — Several report line references drift by a few lines.**
  Examples: path-bound loop cited as `AZPathPadRelative
  (:145-153)` — the function is at `ClockProducerCases.mqh:123`
  with its guarded loop at `:129`; integration observation wait
  cited as `:334` — the `while` is at `:331` (deadline `:330`);
  Loop restore cited as `Services/Loop.mqh:926` — the file is
  `mt5/Include/AZ03/Services/Loop.mqh:926`. All cited bounds
  verified at the actual lines; only the references drift
  (plausibly from Item 7's own insertions shifting lines). No
  conclusion depends on an exact line number.
- **M-5 — Tick2 "P4 standalone run" attribution is imprecise.**
  The report (§6) attributes the 22 s Tick2 callbacks to "the
  separate P4 standalone run (`AZControllerManagementFixCases`,
  `ControllerCases.mqh:770-773`)". In-tree, `AZControllerManagementFixCases`
  is called only from the full-order `AZControllerCases` path
  (`:1071`); the standalone path (`:1067-1069`,
  `AZ03_P4_DIAG_STANDALONE`) calls only
  `AZControllerLocalInputCases` and returns `p4_standalone`
  JSON. The 22 s figures appear nowhere in the results JSON
  (only in review prose, unattributed to a run nonce), and the
  Windows-local `round19-p4-*.txt` files are not in this tree,
  so the exact run that produced them cannot be confirmed here.
  The reconciliation conclusion is unaffected either way
  (different controller instances; `az_controller_latency` has
  a single assignment at `:574`), but the handoff should say
  "phase Tick2 callbacks from the management-fix cases" rather
  than "P4 standalone run" unless Windows confirms the run.
- **M-6 — The "~40% of a 55 s budget" figure inherits the
  unconfirmed 55 s premise without restating it.** Report §6
  computes 22 s as ~40% of 55 s, but §5.1 establishes that
  ROUND19's applied timeout is unrecorded. The arithmetic is
  correct (22.025 / 55 = 40.0%), but §6 should carry the
  qualifier explicitly ("if the tracked 55 s default applied in
  ROUND19") so the figure is not quoted later as a measured
  budget share. The report's "unproven, but plausible"
  framing is otherwise honest and is endorsed.

## Claim-by-claim disposition

1. **clock_producer FINITE — CONFIRMED.** ≤ 29 `BeginStep`
   calls for the 14-record restart stream (guard 1,000,000
   absolute); 52 remaining asserts; coalesce256 sliced loops
   guard-capped at 100,000 with actual counts printed (M-2
   approximation noted). No unbounded wait found on this path.
2. **clock_integration FINITE — CONFIRMED.** 24 remaining
   asserts after file assert 71; Timer block finished before the
   bar section (failures at file asserts 17–48); all post-bar
   loops guard/batch/record-capped except the §2 WalkBack
   caveat.
3. **strategy FINITE in step count, wall time unpredictable —
   CONFIRMED in conclusion.** 102 remaining asserts (51 + 10 +
   41); corrected Step bound ≤ 844 (M-1); no replay/file-wait/
   Sleep on this path; per-Step string cost uncapped, so no wall
   time derivable. Item 4 arithmetic correction (486 = 1 + 464
   + 21) confirmed.
4. **WalkBack formal exception — CONFIRMED; deferral AGREED.**
   No in-walk cap (`OperatingClock.mqh:1743`); legacy 4096
   (`:1073`) and writer 1,000,000 (`:2263`) figures confirmed in
   their scopes; fixture chains linear by construction (content
   addresses) so termination expected but not proven; no cap
   added, correctly, because it is a production behavior change
   belonging to a follow-up item. Not a gate for Item 8.
5. **Instrumentation — CONFIRMED.** Exactly 15 print sites
   (5 + 5 + 5, corrupt-variant site counted once, executing
   ≤ 17 times); all print-only, all nonsecret; one
   `cases_complete` print per suite; zero production files
   changed; StrategyCases change is additive prints plus one
   statement split preserving JSON order (restart, guards,
   lifecycle) with Item 4 diagnostics intact.
6. **Timeout recommendation — CONFIRMED except I-1.** 600 s is
   the tracked controller value (`test_az03_mql5.ps1:431`);
   default is 55 s (`:75`); ROUND19's applied timeout is
   unrecorded in the JSON/review; no permanent change justified
   yet; decider is the user; no tracked timeout changed. **But**
   the rerun cannot be executed parameter-only (no general
   timeout parameter exists) — see I-1 for the corrected
   authorization route.
7. **Availability reconciliation — CONFIRMED in substance.**
   906.571 ms is main-flow `MaxCallbackMs` captured at
   `ControllerCases.mqh:574` and formatted at `:1073`; Tick2
   ~22 s figures are management-fix-case callbacks on separate
   instances, never fed into `az_controller_latency`; 22 s
   compute-vs-stall undetermined; "plausible contributor, not
   one common cause" is honest (unproven, not asserted).
   Wording: see M-5 (run label) and M-6 (55 s qualifier).
8. **Scope/tests — CONFIRMED.** Only the three Cases files +
   report changed (mtime + marker evidence; no-git caveat
   stated); 0 new/changed asserts (84/95/27 code literals);
   `suites.json` total 3719 unchanged (strategy 588,
   clock_producer 85, clock_integration 96, controller 338,
   services 372, broker_sessions 134); focused tests 97 passed /
   1 skipped / 2 errors reproduced exactly (clean TMPDIR);
   Ruff clean; secret scan of item7 print lines clean. The 2
   errors are pre-existing environmental (missing `.tmp`
   reference manifest at fixture setup).

## What Item 8 / the Windows lane must carry

- Windows lane: compile the instrumented build first (a syntax
  slip in a `Print` line surfaces only at Windows compile
  time); then the §5.2-style diagnostic rerun of the three
  suites at 600 s, returning every `AZ03 item7` print, the last
  logged assert, runner wall time, and tester-process state
  (including the script's post-run metatester check outcome).
  **Authorization correction (I-1):** obtain user go-ahead for
  a temporary tracked-script timeout change, or explicit user
  approval of an untracked invocation — do not assume a
  parameter-only rerun exists. Also confirm which runner and
  timeout actually applied in ROUND19, and confirm the run
  attribution of the Tick2 22 s figures (M-5).
- Follow-up item (not Item 8 gate): WalkBack in-walk cap design
  (limit metric + refusal semantics) with its own review.
- Cosmetic carries (next touch of the files, not gates): fix
  the integration in-file "next assert" comment (M-3) and the
  drifted line references (M-4); use the corrected strategy
  arithmetic in §1 (M-1) and "~520s" (M-2) in future handoffs.
- Unchanged: status remains
  `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`; the four
  strategy guard failures, nine integration failures, and all
  other ROUND20 items are not dispositioned here; Live stays
  disabled, migration stays Observe-only, no real Telegram send
  without separate permission.
