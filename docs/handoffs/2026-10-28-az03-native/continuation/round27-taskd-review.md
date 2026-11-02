# ROUND27 Task D — whole-return review

Date: 2026-11-02 (Asia/Bangkok). Working tree:
`~/workspace/az03/3f5c321b/` (base remote head `3f5c321b`, parent
`cb11d424`, repo `nad1011/indicators`, branch
`feature/az03-native-mql5`). Scope: **Task D only — close ROUND27.**
Item 1 and Item 2 files and reports were NOT rewritten (one
Task D addendum appended to the Item 1 report, §0 below, is the
sole exception, and it is marked as such). No other tree was
touched. No subagent was spawned. **No push was made** (none is
pre-authorized for ROUND27).

**Status stays `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.**
This machine has NO MT5/MetaEditor/PowerShell/Wine/runner/private
state, so **no native suite ran here and no native count is
observed here**: every registry total below is a code recount
reconciled against `suites.json`, i.e. a PREDICTION until Windows
re-runs it. Nothing here is native proof, Windows/MT5 proof,
release certification, or a Live readiness claim. Live stays
disabled, production stays Observe, the trust pin stays EMPTY, no
guard was loosened, no registry value was changed, no fixture key
was created or pinned, and no real Telegram send occurred.

## 0. Task D addendum to the Item 1 report — APPLIED (report only, no code)

Task D appended one clearly-marked section, "Task D addendum
(2026-11-02, Task D only — not an edit to §§1–6 above)", to
`round27-item1-report.md`. It corrects §5's sentence "No other
file was changed": the full-tree check also shows 4 regenerated
`__pycache__/*.pyc` files (bytecode from the implementer's own
Python run; no `.py` file changed) plus the 2 overlaid Step-0
Windows docs, and a `.pytest_cache` nodeids file from the same
Python run. These are cache noise / Step-0 overlays, not round
changes, and they do not affect the fix, the counts, or any
disposition. No line of the implementer's §§1–6 text was edited.
This addendum is why this review does NOT hold the round for the
reviewer's minor note: the record is now accurate, and the
limitation is closed as a documentation matter.

## 1. Native recount — all 22 suites, recomputed from code

Method (established in prior rounds, reproduced independently
here):

- Literal count = occurrences of `AZAssert(` in a file after
  stripping block comments (`/* … */`) and `//` comments. A plain
  `grep -c` is the wrong method: it counts lines, not
  occurrences, and counts comment mentions.
- Harness addition = 1 per suite run: `mt5/Experts/AZ03Harness.mq5`
  asserts `actual_native_version` first (Task D recount: 1 stripped
  `AZAssert(` occurrence in the harness file), and the summary
  `case_count` includes that version assert.
- Loop-derived = registry − literal − harness. This is a derived
  residual, NOT an independently counted execution total: only a
  Windows run can prove executed counts for suites with
  loop-multiplied asserts. Suites whose file asserts are
  straight-line have loop-derived 0, and their registry values
  follow from literals + harness alone.
- `Assert.mqh`'s single stripped `AZAssert(` occurrence is the
  function definition itself, not a case, and is excluded.
  `ControllerP4Diagnostics.mqh` strips to 0 (its AZAssert mention
  is comment-only) and is excluded.
- Controller convention: `ControllerCases` + `ClockMaintenanceCases`
  are the entry-reachable controller files; the Item 1 fix adds no
  assert, so controller literals are unchanged at 286 and the
  loop-derived residual is unchanged at 57.
- Execution convention (unchanged from ROUND23): `execution` and
  `execution_tester` share `ExecutionCases.mqh` (132 literals) and
  are not separable from literals; only their combined row
  (132 + 2 harness + 164 loop-derived = 298) is recomputable, and
  the 234/64 split is runner-defined.

### 1.1 Per-suite table (literal / harness / loop-derived / registry)

| Suite | Files (entry-reachable) | Literal | Harness | Loop-derived | Registry | Check |
|---|---|---|---|---|---|---|
| smoke | harness only | 0 | 1 | 0 | 1 | ✓ |
| smoke-red | harness only | 0 | 1 | 0 | 1 | ✓ (deliberate RED, not a failure) |
| contracts | ContractCases 42 + RawProofCodecCases 39 | 81 | 1 | 53 | 135 | ✓ unchanged |
| feed | FeedCases | 71 | 1 | 0 | 72 | ✓ unchanged |
| h1 | H1Cases | 21 | 1 | 96 | 118 | ✓ unchanged |
| ifvg | IfvgCases | 33 | 1 | 219 | 253 | ✓ unchanged |
| strategy | StrategyCases | 27 | 1 | 560 | 588 | ✓ unchanged |
| order_block | OrderBlockCases | 16 | 1 | 414 | 431 | ✓ unchanged |
| state | StateCases | 82 | 1 | 20 | 103 | ✓ unchanged |
| risk | RiskCases | 83 | 1 | 28 | 112 | ✓ unchanged |
| replay | ReplayCases | 12 | 1 | 0 | 13 | ✓ unchanged |
| execution | ExecutionCases (shared) | — | — | — | 234 | ✓ unchanged; see combined row |
| execution_tester | ExecutionCases (tester build path) | — | — | — | 64 | ✓ unchanged; see combined row |
| execution + execution_tester combined | ExecutionCases 132 | 132 | 2 | 164 | 298 | ✓ (132 + 2 + 164 = 298) |
| controller | ControllerCases 194 + ClockMaintenanceCases 92 | 286 | 1 | 57 | 344 | ✓ unchanged by Item 1 (no assert added/removed) |
| management | ManagementCases 65 + ManagementExpectedVectors 17 | 82 | 1 | 320 | 403 | ✓ unchanged |
| services | ServiceCases 29 + ServiceDeliveryCases 69 + ServiceOptionalDeliveryCases 52 + ServiceRuntimeCases 175 | 325 | 1 | 46 | 372 | ✓ unchanged |
| migration | MigrationCases | 32 | 1 | 0 | 33 | ✓ unchanged |
| observe | ObserveCases | 45 | 1 | 6 | 52 | ✓ unchanged |
| broker_sessions | BrokerSessionsCases 34 + BrokerSessionsDriverCases 99 | 133 | 1 | 0 | 134 | ✓ unchanged |
| clock_provisioning | ClockProvisioningCases | 80 | 1 | 0 | 81 | ✓ unchanged |
| clock_producer | ClockProducerCases | 84 | 1 | 0 | 85 | ✓ unchanged |
| clock_integration | ClockIntegrationCases | 96 | 1 | 0 | 97 | ✓ unchanged; 96 + 1 = 97, NOT a gap |
| **TOTAL** | | **1721** | **22** | **1983** | **3726** | ✓ 1721 + 22 + 1983 = 3726 |

**No suite total differs from the registry, and no registry
correction is needed.** `suites.json` was NOT forced to match any
pin: the recount was done from code first, and it matches.
`suites.json` SHA-256 in this tree:
`88f8f0b976d42ae4bb99d52f3e9dfc212ed6aa09996e642e658cbf552a1da172`
— identical to the ROUND25 tree's `suites.json`, i.e. byte-identical
and untouched by ROUND27, as expected (Item 1 adds no case).

### 1.2 The 3727 trap (naive-sum warning for quoters)

Summing `case_count + expected_failures` over `suites.json` gives
3727, not 3726. The extra 1 is `smoke-red`'s single expected
failure — a deliberate RED case, not a registered case and not a
regression. The registry total is the sum of `case_count` alone:
**3726**. Any report quoting 3727 as the registry total is wrong.

### 1.3 What the counts do NOT prove

- For loop suites, the loop-derived residual is arithmetic, not
  observation. If a loop bound or fixture changed, the residual
  moves without any literal changing; only the Windows observed
  count settles it.
- For straight-line suites (including controller's 286 + 1 + 57
  and clock_integration's 96 + 1), literals + harness determine
  the registry value arithmetically, but execution is still
  unproven: a compile error, a harness invocation failure, or a
  fixture failure on Windows would change the observed count.
  The ROUND24 observation (3720 observed = 3720 registered on
  the old closure) belongs to the old closure and is NOT
  inherited by this closure.
- **3726 remains a PREDICTION, not a completed/accepted total.**
  No native suite ran on this closure anywhere yet: ROUND26
  compilation blocked before any suite ran, and ROUND27's fix
  has not been recompiled on Windows.

## 2. Item 1 verification — blocking compile defect (review: ACCEPT WITH LIMITATIONS)

Task D independently re-verified the reviewer's Item 1 claims
rather than re-running the item:

- Faulty call confirmed from the pre-fix copy still held at
  `/tmp/ControllerCases.pre-item1.mqh` (SHA-256
  `3e12c45cbe375440c6bf1906f6a756a75b0c11364288bb464fb05cb4b6c10719`,
  matching the Item 1 report): line 1052 passed 5 arguments,
  missing `r25_gen_after`.
- Post-fix file SHA-256
  `17f89630154c666af9e32ee00e5e39ed6383127238ca2df8c88589678cadfc67`,
  matching the Item 1 report. `diff` pre vs post: exactly **1
  differing line** (1052, insertion of `r25_gen_after` between
  `r25_seq_after` and `r25_dig_after`). No other line differs.
- Full `mt5/` sweep re-run by Task D: 1 declaration
  (`ClockProvisioning.mqh:510`, 6 parameters) + 8 calls, all at
  6 arguments after the fix, 0 short; plus 1 prose comment
  mention (`ControllerCases.mqh:1037`) that is not a call site.
  The 8 calls are at `ClockProvisioning.mqh:564, :623` and
  `ControllerCases.mqh:886, 982, 1045, 1052 (fixed), 1068, 1075`.
- Six ROUND25 Item 2 assertions: each name occurs exactly once
  in `ControllerCases.mqh` (lines 996, 1008, 1050, 1053, 1073,
  1076 — the same lines the Item 1 report lists), and the
  assertion directly downstream of the fixed call
  (`round25_item2_stale_refusal_leaves_authorization_record_digest_identical`,
  line 1053) now receives a populated `r25_gen_after` instead of
  the initialized 0.
- **Verdict: ACCEPT WITH LIMITATIONS.** The fix is minimal,
  insertion-only, in a test file only; no production file, guard,
  overload, default argument, assertion, or registry value was
  touched. The single limitation is the reviewer's minor note
  about §5 wording, closed by the §0 addendum above. No fix
  worker is needed for Item 1. What Item 1 does NOT prove:
  MetaEditor compilation (only Windows 0/0 can prove it), and
  the assertion passing against a real committed tip (only a
  Windows native controller run can observe it).

## 3. Item 2 verification — §7 temporary diagnostic package (review: ACCEPT WITH LIMITATIONS)

Task D verified the package's structural claims and carries the
independent reviewer's limitations verbatim (§3.2). Task D did
not re-derive the patch anchors line by line; anchor accuracy
is exactly what limitation L1 qualifies, and Windows must apply
by verbatim text (§3.2, L1).

Structural checks confirmed by Task D:

- Exactly 2 new files under
  `docs/handoffs/2026-10-28-az03-native/continuation/`:
  `round27-item2-diagnostic-package.md` (29,370 bytes, 484
  lines) and `round27-item2-diagnostic-patch.md` (39,123 bytes,
  771 lines). Sizes match the brief exactly.
- Patch hunk count: 13 patch hunks (C-0, C-1, C-2, C-3, C-4, C-5,
  J-1, R-1, E-1, E-2, M-1, F-1, F-2) plus a hunk checklist and a
  rollback section, which are not hunks. Patch target files:
  `mt5/Include/AZ03/Controller.mqh`, `Execution.mqh`,
  `Journal.mqh`, `Management.mqh`, `Readiness.mqh`, and
  `mt5/Tests/AZ03/ExecutionCases.mqh`, `ManagementCases.mqh` —
  all in the SCRATCH copy only, never in this tree.
- Marker discipline: 82 occurrences of `SCRATCH-R27DIAG` in the
  patch file; `grep -r SCRATCH mt5/` in this tree returns no
  matches — zero diagnostic insertions landed in release source,
  tests, or registry. Zero release files were modified by Item 2:
  no `.py` file in the tree is newer than the Step-0 handoff
  (§6), and `suites.json` is byte-identical to ROUND25 (§1.1).
- §7 coverage at phase level: the package's §7 leaves 4 open
  questions to the design owner (dominating-phase disposition,
  spread-even disposition vs the §6 criterion, baseline-Drive
  disposition, snapshot-window fragility), and its §4/§5 specify
  per-phase Drive timings, per-commit splits, Prepare splits,
  Step/entry/Refresh lines, fixture scans, journal bytes at
  tick-2 entry/exit sequences, and the suite wrapper time, with
  apply-in-scratch-only and discard-the-scratch rollback
  instructions. Windows may run the scratch package as-is; no
  fix-worker gate is required before that run.

### 3.1 Non-acceptance (carried from the package §0)

- The package must NOT be merged into the release closure. It is
  a temporary diagnostic instrument for a SEPARATE scratch
  diagnostic closure only.
- **The 30,000 ms fixture-only bound is NOT ratified, no
  production bound is set, and the package's results do NOT
  constitute a latency acceptance.**
- No permanent production print, performance refactor, or
  timeout/guard change is authorized by the package.
- Any later design-owner disposition must record its evidence
  and scope explicitly; a fixture-only result must not be
  presented as a production bound.

### 3.2 Reviewer limitations L1–L4 — carried VERBATIM (do NOT fix silently, do NOT present the package as perfect)

- **L1 — stale line citations.** Journal encode 240–242 →
  actually 236–238, flush 253 → 252, success 255–257 → 255 only;
  ExecutionCases DurableIntent 22–31 → 17–30;
  ManagementCases:48 "invalid typed manual request" → "invalid
  typed manual send"; R-1 signature anchor truncated.
  **Applier instruction: match anchors by VERBATIM TEXT, not by
  cited line number alone.**
- **L2 — discrimination residuals G1–G7.** Commit residual,
  ReconcileOne entry-check residual, CaptureFeed residual, Step
  residual, EnterBatch digest count partial, other residuals,
  manual_phase not-ready code reads "none". **Windows return
  must include phase/commit residuals and an explicit "data
  does not discriminate, gap named" statement if named splits
  do not account for a phase total.**
- **L3 — wording.** save_commit_ms description, fixture_scan
  persisted= field, manual_phase not-ready code.
- **L4 — C-3 template expansion.** Applier must expand suffixes
  exactly and verify 0/0 before running.

**Verdict: ACCEPT WITH LIMITATIONS.** Windows may run the
scratch package as-is under §3.1 and §3.2. The limitations do
not block the scratch run, but they must travel with the
package into the ROUND28 handoff and the Windows return; a
return that omits L1–L4, or that reports a bound as ratified,
is an incomplete return.

## 4. Targeted Python — every file the items touched

Item 2 touched no Python (confirmed: §6, no `.py` file newer
than the Step-0 handoff, and the package's own §5.1/§6 state the
same). Item 1 touched no Python either (test-file fix only).
The targeted set is therefore the controller / sectionC-related
Python mirrors and guards for the touched native area, run with
system Python 3.12.3 + pytest 9.2.0 from the tree root:

| File | Result |
|---|---|
| `tests/test_az03_native_controller.py` | 7 passed, 1 skipped |
| `tests/test_az03_native_sectionC.py` | 32 passed |
| `tests/test_az03_native_controller_recovery_p2p4.py` | 3 passed |
| `tests/test_az03_native_clock_adoption.py` | 41 passed |
| **Combined** | **83 passed, 1 skipped, 0 failed** (0.66 s) |

This reproduces the Item 1 report's targeted numbers exactly
(83 / 1 / 0). The single skip is the pre-existing guarded native
fixture lane (`test_az03_native_controller.py:386`) — an opt-in
gate, not a pass and not a failure. These are Python mirrors and
guards only; they do not execute MQL5 and do not prove
compilation.

## 5. Full Python suite — venv, with accurate environmental classification

Environment: isolated venv at `~/workspace/az03/taskd-tmp/venv`
(reused from ROUND23/25 Task D, outside the tree, scratch, not a
deliverable; pytest 9.2.0). Command (from the tree root, run
twice — once with `--tb=line` for tracebacks, once with
`--tb=no` for the auditable FAILED list at `/tmp/r27-full.log`;
both runs agreed on totals):

```
TMPDIR=~/workspace/az03/taskd-tmp PYTHONDONTWRITEBYTECODE=1 \
PYTHONPATH=src:tests ~/workspace/az03/taskd-tmp/venv/bin/python \
-m pytest -q -p no:cacheprovider --tb=line -ra tests/
```

**Result: 2871 passed, 104 failed, 36 skipped, 22 errors, 926
warnings, ~95 s, exit 1.** Warnings are not treated as failures.
Totals are identical to ROUND25 Task D's full run
(2871 / 104 / 36 / 22) — ROUND27 changed no Python file and no
native file that Python mirrors pin, so no movement is expected
and none occurred. The 36 skips are opt-in native/demo/browser
gates (incl. 6 Playwright-missing skips) and guarded lanes, not
passes.

### 5.1 Classification of EVERY failure/error — 0 genuine

| Cause (environmental) | Failed | Errors | Evidence (spot re-runs by Task D) |
|---|---|---|---|
| Missing Windows-local frozen reference manifest (`.tmp/az03-native-reference-final/manifest.json`, excluded by construction — no `.tmp/` directory exists in this tree) | 76 | 22 | observe 17, migration_strict 37, migration_native 8, migration 1, stage3_identity 2, stage4_signed_review 4, order_block 2, h1 2, ifvg 1, contracts 1, broker_sessions 1 = 76 ✓; errors: installer 12, migration_receipt 8, strategy 2 = 22 ✓. Spot re-runs confirm the direct `FileNotFoundError` (observe, h1, order_block, ifvg, contracts-vectors subprocess), the "checkout files missing: contracts schema and frozen reference are required for the valid-manifest branch" assertion (stage3, stage4, broker_sessions), and the "missing or oversized migration input" ValueError that the same absence produces (migration_strict, migration_native). No ROUND27 file creates, deletes, or reads that path. |
| Missing `powershell` binary (Windows-only) | 11 | 0 | runner 7 (incl. all 4 `test_runner_accepts_guarded_worktree_name_before_checking_tools` parametrizations), service_contracts 3, execution 1 (`test_execution_tester_requires_explicit_capability_before_launch`). Spot re-runs confirm `FileNotFoundError: 'powershell'` in tool discovery, not in any clock assertion. |
| Missing research modules on Linux | 15 | 0 | All of `test_cross_asset_strategy_transfer.py`: in the full run the failures trace to `scripts/cross_asset_profile_stream.py` importing missing `ijson`; run standalone, the test module itself fails on missing `cross_asset_sources`. Both are missing-module environment failures; no ROUND27 item touches cross-asset transfer. |
| Missing `MetaTrader5` module | 1 | 0 | `test_recent_minute_acquisition.py::test_failed_native_call_records_terminal_failure_without_fabricating_completion` (spot re-run confirms `ModuleNotFoundError: No module named 'MetaTrader5'`). |
| Windows-only `ctypes.windll` (absent on Linux) | 1 | 0 | `test_az03_mt5_telegram.py::test_windows_protect_roundtrip_keeps_plaintext_out_of_disk` (spot re-run confirms `AttributeError: module 'ctypes' has no attribute 'windll'`). |

Arithmetic check: 76 + 11 + 15 + 1 + 1 = 104 failed ✓; 22
errors all manifest-related ✓. **Genuine failures: NONE.** No
failure or error names a ROUND27 file, assertion, or behavior:
the Item 1 mirror files (sectionC, controller, controller_
recovery_p2p4, clock_adoption) all pass (§4), no ROUND27 count
pin appears in the FAILED list, and no Python file changed in
this round at all. No failure was hidden: every failed/errored
test is named in `/tmp/r27-full.log` (FAILED list) and the first
run's traceback tail, and the per-file FAILED counts are:
migration_strict 37, observe 17, cross_asset 15,
migration_native 8, runner 7, stage4 4, service_contracts 3,
stage3 2, order_block 2, h1 2, and 1 each for
recent_minute, migration, ifvg, execution, contracts,
broker_sessions, telegram.

## 6. Ruff

**No Python file was changed by Item 1, Item 2, or Task D
(except this review's own deliverables, which are Markdown/JSON,
not Python), so there is no changed-Python scope for Ruff.**
This is stated explicitly, not omitted. As a hygiene check,
Ruff 0.17.3 (`~/.local/bin/ruff`) was run over the four targeted
Python files in §4: **all checks passed**. That run covers
unchanged files and manufactures no claim about a change.

## 7. Resolution matrix

| Row | Item | Disposition | Owner | Evidence / closure condition |
|---|---|---|---|---|
| R1 | ROUND26 compile blocker: `ControllerCases.mqh:1052` missing `r25_gen_after` (MetaEditor 6230 error 199, 5 passed / 6 required) | **FIXED** (code-plausible; Windows proof owed) | Windows lane (recompile + rerun) | Item 1: 1-line insertion-only fix; full `mt5/` sweep 1 declaration + 8 calls, 0 short after; six Item 2 assertions byte-identical, exactly once each; `suites.json` byte-identical; production/guards untouched. Closes ONLY on: EA/service/harness recompile 0/0, then controller 344 with the six Item 2 assertions passing by name, incl. `round25_item2_stale_refusal_leaves_authorization_record_digest_identical` (the assertion downstream of the fixed call). Review: ACCEPT WITH LIMITATIONS (§0 addendum closes the minor). |
| R2 | ROUND25 Item 3 §6 callback-latency disposition (~25–26 s P4 tick 2) + §7 measurement package | **DIAGNOSTIC-CARRY** | Design owner (decision, after §7 measurements); Windows lane (scratch run) | Item 2: §7 package (2 files, 13 hunks, all insertions `SCRATCH-R27DIAG`-marked, zero release files modified, §7 phase-level coverage). Review: ACCEPT WITH LIMITATIONS, L1–L4 carried (§3.2). The 30,000 ms fixture-only bound is NOT ratified, no production bound is set, results do NOT constitute a latency acceptance. Closes ONLY on the design owner's explicit decision (A ratify / B instrument further / alternative) with its evidence and scope recorded — pending the §7 scratch measurements. |
| C1 | Operating-home policy-2 transition/lineage | **OPEN** (carried, not settled) | Design owner | Unchanged by ROUND27. Must not be settled by code change alone. |
| C2 | Legacy acquisition policy | **OPEN** (carried, not settled) | Design owner | Unchanged by ROUND27. |
| C3 | Latch Q1–Q3 / L6–L7 | **OPEN** (carried, not settled) | Design owner | Unchanged by ROUND27. |
| C4 | 768 / stored-head / 48 h budget (with actual binding margin) | **OPEN** (carried, not settled) | Design owner | Unchanged by ROUND27. |
| C5 | Item 3 §6 design-owner callback decision (ratify / instrument further / alternative) | **OPEN** (carried, pending §7 measurements) | Design owner | See R2. The §7 scratch run is the evidence step; the decision itself is still owed. |
| C6 | Native execution of everything on this closure | **OPEN** | Windows lane | No native suite has run on this closure. Recompile FIRST, then clock_integration 97, controller 344, full matrix (§9). |
| C7 | Full matrix / proof / Python on the final closure | **OPEN** | Windows lane | Full serial native matrix vs registry 3726, current-source proof revalidation, full Windows Python — all on the resulting closure, never reused from `cb11d424` or any earlier closure. |
| C8 | ROUND25 pair-anchor caveat (carried) | **OPEN** (carried, Windows must judge from prints) | Windows lane | The pair anchor at lease UTC 1767661199 holds only when D ≲ 1995 ms. Windows verification of the clock_integration rerun must judge from the printed lease/diff, never assume 1199. |
| C9 | Standing gates: installer / monitor / operator Import-Commit / real Observe ≥ 2 full server trading days + rollover + accepted setup / C1–C8 / final freeze / final review / certificate / Live / Telegram | **OPEN** (each needs its own separate go-ahead) | User (go-ahead) + Windows lane (execution) | None performed or newly authorized by ROUND27. Live stays disabled; real Telegram send still requires its own separate permission. |

## 8. Inventory freeze — three classes

Method: file-list + content comparison (SHA-256) against the
base state, excluding cache noise (directories `__pycache__`,
`.pytest_cache`, `.ruff_cache`). The tree has no `.git`
metadata, so this is file-list/content/blob evidence, NOT a git
diff — the push-time remote diff against base `3f5c321b`
remains owed. Evidence used: mtimes relative to the Step-0
handoff (2026-11-02 05:47), the surviving pre-fix copy, per-file
SHA-256, and the byte-identical `suites.json` hash. No `.py`
file in the tree is newer than the Step-0 handoff, and the only
`.mqh` newer than it is `ControllerCases.mqh`.

### 8.1 Class (a) — release source change vs the 3f5c321b base tree

| File | ROUND27 change |
|---|---|
| `mt5/Tests/AZ03/ControllerCases.mqh` | Item 1 ONLY: line 1052, insertion of `r25_gen_after` (pre-fix SHA-256 `3e12c45c…`, post-fix `17f89630…`, diff = exactly that 1 line). No other release source file changed. |

Release-adjacent report docs (class (a) documentation, not
source):

- `docs/handoffs/2026-10-28-az03-native/continuation/round27-item1-report.md`
  (Item 1 report + the §0 Task D addendum appended by Task D;
  §§1–6 otherwise untouched)
- `docs/handoffs/2026-10-28-az03-native/continuation/round27-taskd-review.md`
  (this review)
- `docs/handoffs/2026-10-28-az03-native/continuation/round27-return-status.json`
  (Task D return status)
- `docs/handoffs/2026-10-28-az03-native/continuation/round27-final-tree-hash.md`
  (Task D final hash note)
- `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND28.md`
  (Task D handoff)

Deliberately unchanged (verified): all production
`mt5/Include/` files; all guards, gates, and error expectations;
the runner; `mt5/Tests/AZ03/suites.json` (byte-identical to
ROUND25); all other native files and their literal counts (§1.1);
all Python files; the trust pin (EMPTY).

### 8.2 Class (b) — scratch §7 diagnostic package (EXCLUDED from any release push selection)

| File | Note |
|---|---|
| `docs/handoffs/2026-10-28-az03-native/continuation/round27-item2-diagnostic-package.md` (29,370 bytes) | SCRATCH package document. Must NOT be merged into the release closure. |
| `docs/handoffs/2026-10-28-az03-native/continuation/round27-item2-diagnostic-patch.md` (39,123 bytes, 13 hunks) | SCRATCH patch document. Applies ONLY to a separate scratch copy, which is discarded after the run (§3). |

**Push selection warning: if ROUND27 is ever pushed, the push
manifest must include class (a) only and must EXCLUDE both
class (b) files.** The package documents describe scratch
instrumentation; they are not release content, and no file they
describe was applied to this tree (zero `SCRATCH` strings under
`mt5/`).

### 8.3 Class (c) — overlaid Step-0 Windows docs (NOT round changes, already on remote at 3f5c321b)

- `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND27.md`
- `docs/handoffs/2026-10-28-az03-native/continuation/round26-windows-results.json`

Both landed in the 05:47 Step-0 overlay window, before any
ROUND27 work (05:48+). They must NOT be listed as ROUND27
changes at push time and must not be presented as new work.

### 8.4 Cache noise — listed separately, excluded from the inventory and the hash

- 4 regenerated `__pycache__/*.pyc` files:
  `src/az03_native/__pycache__/clock_adoption.cpython-312.pyc`,
  `clock_producer.cpython-312.pyc`, `contracts.cpython-312.pyc`,
  `service_contracts.cpython-312.pyc` (bytecode from the
  implementer's Python run; no `.py` changed).
- `.pytest_cache/v/cache/nodeids` (from the same Python run).
- Task D's own runs used `PYTHONDONTWRITEBYTECODE=1` and
  `-p no:cacheprovider`, so Task D added no further cache noise.

### 8.5 Tree file count + hash (NOT-FINAL label discipline)

- The FINAL recomputed hash and file count are in
  `continuation/round27-final-tree-hash.md` (authoritative).
  That file's method excludes itself from its own hash (as in
  ROUND20/23/25), so the hash stays valid when the note's prose
  is corrected. **This review deliberately does NOT embed the
  final hash value**: a hash quoted here before the last write
  would be NOT-FINAL per the ROUND14 precedent, and quoting it
  would risk it being copied as final. Do not quote any
  pre-final hash as the final hash; do not embed the final hash
  inside any other hashed document.
- The final hash was computed AFTER the last content write
  (this review, the return-status JSON, and the ROUND28
  handoff) and AFTER the §9 sqlite restore, so it covers the
  restored fixture, not any test-mutated one.

## 9. SQLite side effect — disclosed and restored

Task D's full Python runs mutated the research fixture
`data/processed/nas100.sqlite`: its SHA-256 moved from the
baseline `89660043f2082f7c917bf3acbd245cc1bc69f049d28b603533922510c5a096b2`
to `75b7d6e03c2b2964b75a12b38521220d94ecc2cdbbfa2bd74fec091cab42bc54`
after the first full run, and to
`6f7956128f8bf715f7ca4e453982ad06018b1b87ed9f2c159ce42b3e5b788131`
after the second full run (the known research-DB timestamp side
effect from prior rounds; the hash moves on each run because
timestamps are rewritten). It was restored byte-identical from
the baseline source copy
(`~/workspace/az03/f7b0490/data/processed/nas100.sqlite`, the
ROUND25 tree copy) with `cp -p`, verified afterwards at the
original hash
`89660043f2082f7c917bf3acbd245cc1bc69f049d28b603533922510c5a096b2`,
and no `-wal`/`-shm` sidecars are present (none were created by
these runs; none remain). The targeted runs before the full runs
left the hash unchanged, so the mutation came from the full
runs. This is a test-hygiene issue, not a ROUND27 code change,
and it does not affect any count, disposition, or Python result
(the mutated file is a research fixture, not an AZ03 native
source, test, or registry file). No Python was run after the
restore except Ruff (§6), which does not touch the fixture.

## 10. Windows-owed / user-confirmation list (in handoff order)

The full ordered list is in `CONTINUE-HERE-ROUND28.md`. In
short, in order:

1. **Recompile EA, network service, and common harness FIRST —
   require 0 errors / 0 warnings on all three; stop at any
   further compilation defect.** (Windows machine.)
2. **clock_integration 97** with real Confirm `ok=true`, both
   policy/authority exports, both item6 timing lines, and
   lease/delta read from actual prints — never assuming anchor
   1767661199. (Windows machine.)
3. **controller 344** with the six Item 2 assertions by name and
   no regression. (Windows machine.)
4. **Full serial native matrix vs registry 3726, current-source
   proof revalidation, full Windows Python** on the resulting
   closure. (Windows machine.)
5. **§7 scratch diagnostic run on its OWN separate closure**
   (anchor-text application per L1, residuals reported per L2,
   missing measurements listed as MISSING, design-owner decision
   still open). (Windows machine + design owner.)
6. **Never reuse this closure's native proof for changed
   source.** Any source change after a Windows run invalidates
   that run's proof for the new closure. (Standing rule.)
7. **Standing gates, each needing its own separate go-ahead:**
   installer, monitor, operator Import/Commit, real Observe ≥ 2
   full server trading days + rollover + accepted setup, C1–C8,
   final freeze, final review, certificate, Live, Telegram.
   (User go-ahead + Windows machine.)
8. **Push of ROUND27** (class (a) only; class (b) EXCLUDED) —
   **NOT pre-authorized; needs the user's confirmation list.**
   Task D made no push and this review authorizes none.

## 11. What Task D did NOT do / left out

- Nothing else in Task D was left out: counts (§1), Item 1
  verification (§2), Item 2 structural verification + L1–L4
  carry (§3), targeted Python (§4), full Python with
  classification (§5), Ruff (§6), resolution matrix (§7),
  inventory freeze (§8), sqlite restore (§9), and the handoff
  (§10) are all complete.
- Not done, by design: no native execution (impossible on this
  machine), no push, no guard/registry/policy change, no
  rewrite of any earlier report (the §0 addendum is an
  append, not a rewrite), no design decision on any OPEN item
  (§7, C1–C9), and no re-derivation of the Item 2 patch anchors
  (qualified by L1 instead).
- One file Task D could not change or had to leave out: none.
  All four deliverables exist in the tree (this review, the
  return-status JSON, the final-tree-hash note, and
  `CONTINUE-HERE-ROUND28.md`).
