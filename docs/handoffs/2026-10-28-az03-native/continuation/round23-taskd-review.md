# ROUND23 Task D — Whole-return review

- Role: ROUND23 Task D whole-return reviewer (single worker; no subagents spawned).
- Tree: `~/workspace/az03/1e3f488/` only (base remote head
  `1e3f488cc2b3c7a165dab8d3dce80baffd56d52e`, branch `feature/az03-native-mql5`,
  repo `nad1011/indicators`). No older tree touched. **No push made by Task D**
  (push is reserved for the parent's separate push worker; see §7).
- Base documents read in full: `CONTINUE-HERE-ROUND23.md`,
  `continuation/round22-windows-results.json`,
  `continuation/round22-windows-diagnostics.json`, and all six ROUND23 item
  reports (`round23-item1-report.md` … `round23-item6-report.md`).
  Windows failure names below are taken from the results JSON, not from
  summaries; the 14 skipped controller cases are derived from the JSON's
  `management_assertions_skipped_per_order = 7` plus the downstream asserts
  read in `ControllerCases.mqh` (§4.3).
- **All native cases are NOT RUN here** (no Windows / MT5 / MetaEditor /
  PowerShell / Wine / runner / private state on this Linux machine) and
  **compilation is unproven here**. Nothing in this review is Windows/MT5
  proof, release certification, native acceptance, or real Observe evidence.
  No native case is marked passed, and no skipped native run is reported
  as PASS.
- Hard rules kept: no push, no Live enablement, no production EA attach,
  no migration commit (Observe-only), no real Telegram send, no trust-key
  action, no guard or bound loosened (258, 600/300/3000, 2000 ms agreement,
  `release_producer_unavailable` refusal, Tester-only EffectiveLive,
  USD1000/order risk budget, TP 2.25R, structural SL, liquidity BE, regional
  locks), no registry/count-pin move to fit observations, no production
  logic change by Task D (Task D is review, not implementation; no new
  defect was found by Task D's checks, so no fix was needed or made), no
  `gpt-6-astra` model selected or claimed.
- **Status decision: `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING` (RETAINED).**
  Reasoning in §6. Neither this status nor any earlier status means
  release-ready.
- Scope honesty: Task D recomputed every native count from code (§1), ran
  targeted + full Python (§2), verified the inventory diff (§5), and
  spot-checked every item's code anchors (§3). It does not re-litigate each
  item's full trace — those traces live in the item reports and their
  independent reviews, which Task D takes as its input, not as its own
  re-derivation.

## 0. What ROUND23 changed, in one paragraph

ROUND23 answers the six Windows ROUND22 failure groups: services candidate
fixtures on an occupied home (Item 1), the legacy-restart combined assert
(Item 2), the strategy seed failure + fatal array access (Item 3), the
controller management seed failing in both orders (Item 4), the controller
recovery Timer lineage refusal (Item 5), and the integration Loop →
candidate → Confirm path (Item 6). Five source files changed (one
production file, four test files), no Python file changed, `suites.json`
byte-identical, registry still 3720. Items 1, 2, 5, 6 are fixture-only
repairs or diagnostics; Item 3 is the round's only production change (a
two-line invariant restoration, §3.3); Item 4 is a diagnostic-carry whose
seed root cause stays OPEN pending Windows stage prints. Every ROUND23
change still awaits Windows proof: the affected native gates have never
run on this closure.

## 1. Native suite counts — recomputed from code

### 1.1 Method (ROUND20 method, reused exactly)

- Literal count = occurrences of `AZAssert(` in a file after stripping
  block comments (`/* … */`) and `//` comments. A plain `grep -c AZAssert`
  is the WRONG method here: it counts lines, not occurrences, and it
  counts comment mentions (e.g. `ClockIntegrationCases.mqh` header prose,
  `ServiceRuntimeCases.mqh` comment-only mentions, `StrategyCases.mqh`
  comment text). Occurrence-after-stripping is what every item report
  used, and Task D's recomputation reproduces every item report's figure.
- Harness addition = 1 per suite run: `mt5/Experts/AZ03Harness.mq5`
  asserts `actual_native_version` first (Task D recount: 1 stripped
  `AZAssert(` occurrence in the harness file), and the summary
  `case_count` includes that version assert.
- Loop-derived = registry − literal − harness. This is a derived
  residual, NOT an independently counted execution total: only a Windows
  run can prove executed counts for suites with loop-multiplied asserts.
  Suites whose file asserts are straight-line have loop-derived 0, and
  their registry values follow from literals + harness alone.
- `Assert.mqh`'s single stripped `AZAssert(` occurrence is the function
  definition itself, not a case, and is excluded. `ControllerP4Diagnostics.mqh`
  strips to 0 (its AZAssert mention is comment-only) and is excluded.

### 1.2 Per-suite table (literal / harness / loop-derived / registry)

| Suite | Files (entry-reachable) | Literal | Harness | Loop-derived | Registry | Check |
|---|---|---|---|---|---|---|
| smoke | harness only | 0 | 1 | 0 | 1 | ✓ |
| smoke-red | harness only | 0 | 1 | 0 | 1 | ✓ (deliberate RED, not a failure) |
| contracts | ContractCases 42 + RawProofCodecCases 39 | 81 | 1 | 53 | 135 | ✓ unchanged |
| feed | FeedCases | 71 | 1 | 0 | 72 | ✓ unchanged |
| h1 | H1Cases | 21 | 1 | 96 | 118 | ✓ unchanged |
| ifvg | IfvgCases | 33 | 1 | 219 | 253 | ✓ unchanged |
| strategy | StrategyCases | 27 | 1 | 560 | 588 | ✓ Item 3: 27 literal unchanged; executed 588 = 464 fixtures + 21 guards + 51 corrupt + 10 isolated + 20 lifecycle-forged + 21 lifecycle-valid + 1 harness |
| order_block | OrderBlockCases | 16 | 1 | 414 | 431 | ✓ unchanged |
| state | StateCases | 82 | 1 | 20 | 103 | ✓ unchanged |
| risk | RiskCases | 83 | 1 | 28 | 112 | ✓ unchanged |
| replay | ReplayCases | 12 | 1 | 0 | 13 | ✓ unchanged |
| execution | ExecutionCases (shared with execution_tester) | — | — | — | 234 | ✓ unchanged; see combined row |
| execution_tester | ExecutionCases (tester build path) | — | — | — | 64 | ✓ unchanged; see combined row |
| execution + execution_tester combined | ExecutionCases 132 | 132 | 2 | 164 | 298 | ✓ (132 + 2 + 164 = 298; the 234/64 split is runner-defined and not separable from literals) |
| controller | ControllerCases 188 + ClockMaintenanceCases 92 | 280 | 1 | 57 | 338 | ✓ Items 4+5: 188 literal unchanged |
| management | ManagementCases 65 + ManagementExpectedVectors 17 | 82 | 1 | 320 | 403 | ✓ unchanged |
| services | ServiceCases 29 + ServiceDeliveryCases 69 + ServiceOptionalDeliveryCases 52 + ServiceRuntimeCases 175 | 325 | 1 | 46 | 372 | ✓ Items 1+2: 175 literal unchanged |
| migration | MigrationCases | 32 | 1 | 0 | 33 | ✓ unchanged |
| observe | ObserveCases | 45 | 1 | 6 | 52 | ✓ unchanged |
| broker_sessions | BrokerSessionsCases 34 + BrokerSessionsDriverCases 99 | 133 | 1 | 0 | 134 | ✓ unchanged |
| clock_provisioning | ClockProvisioningCases | 80 | 1 | 0 | 81 | ✓ unchanged |
| clock_producer | ClockProducerCases | 84 | 1 | 0 | 85 | ✓ unchanged |
| clock_integration | ClockIntegrationCases | 96 | 1 | 0 | 97 | ✓ Item 6: 96 literal unchanged; registry 97 = 96 + 1 harness, NOT a gap |
| **TOTAL** | | **1715** | **22** | **1983** | **3720** | ✓ 1715 + 22 + 1983 = 3720 |

Arithmetic: 1715 + 22 + 1983 = 3720. The registry sum recomputes to 3720
from `suites.json` itself. **No suite total differs from the registry.**
No registry adjustment was made or is needed, and none was made to fit
any observation.

### 1.3 suites.json disposition — byte-identical, untouched

- Git blob SHA-1 (recomputed from file bytes): `4db82da2c87bcf54e2e8472278fb2513f17a1281`
  — exactly the blob named in the task brief and in every item report.
- SHA-256: `ed4ab26c5a4f445162c59492c90da14e89f5084d7a68066b1529314ff6b25d9c`.
- The file does not appear in the §5 diff. **3720 remains a PREDICTION,
  not a completed/accepted total** — no suite on this changed closure has
  an observed count, and the ROUND22 observed counts belong to the old
  closure and are not inherited.

### 1.4 What the counts do NOT prove

- For loop suites, the loop-derived residual is arithmetic, not
  observation. If a loop bound or fixture changed, the residual moves
  without any literal changing; only the Windows observed count settles
  it. This is why the ROUND24 handoff requires observed-vs-registry
  comparison per suite on the FINAL build, not trust in this table.
- Item 3's executed strategy total (588) and Item 6's 96→97 convention
  are re-derived above from the same literals; neither depends on a
  Windows run for its arithmetic, but both still depend on a Windows run
  for their execution (the strategy suite never completed on ROUND22;
  the integration suite's 97 summary cases predate Item 6's change).

## 2. Python — targeted + full, with exact commands and classification

### 2.1 Environment notes (read before the numbers)

- All Task D runs used `TMPDIR=~/workspace/az03/taskd-tmp` (outside the
  tree) and `PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider`, so no
  new `__pycache__`, `.pytest_cache`, or `.ruff_cache` was left in the
  tree by these runs (pre-existing caches from item workers were already
  in the tree and are excluded from the §5 hash by method).
- System Python is 3.12.3 with pytest 9.2.0. The system interpreter is
  environmentally blocked for a full run by missing `backtesting` and
  `python-dotenv` (verified by direct import failure); **no system
  full run is claimed**. The full run below uses an isolated venv at
  `~/workspace/az03/taskd-tmp/venv` (outside the tree, scratch, not a
  deliverable) with pytest 9.2.0 + backtesting + python-dotenv +
  cryptography + plotly installed. The venv was created because the
  first venv attempt (pytest + backtesting + python-dotenv only) hit
  12 collection errors for missing `cryptography` (10 files) and
  `plotly` (2 files); installing those two packages removed the
  collection block. That dependency gap is environmental, not a code
  result.
- Windows ROUND22 full Python (3010 passed / 22 skipped / 0 failed) is a
  different interpreter, dependency set, closure, and machine. **Do not
  compare Linux numbers to it as pass/fail parity.** The Windows
  full-Python re-run on the FINAL build remains owed regardless of
  anything below.

### 2.2 Targeted run — every changed area (system Python; these files do not need the missing modules)

Exact command (from the tree root):

```
cd ~/workspace/az03/1e3f488 && TMPDIR=~/workspace/az03/taskd-tmp PYTHONDONTWRITEBYTECODE=1 \
PYTHONPATH=src:tests python3 -m pytest -q -p no:cacheprovider --tb=line -ra \
tests/test_az03_native_service_s2.py tests/test_az03_native_service_s3.py \
tests/test_az03_native_round20_item1.py tests/test_az03_native_round18_item2.py \
tests/test_az03_native_round18_item3.py tests/test_az03_native_controller_p4_diag.py \
tests/test_az03_native_strategy.py tests/test_az03_native_controller.py \
tests/test_az03_native_controller_recovery_p2p4.py tests/test_az03_native_management.py \
tests/test_az03_native_activation.py tests/test_az03_native_clock_adoption.py \
tests/test_az03_native_clock_producer.py tests/test_az03_native_clock_producer_extra.py \
tests/test_az03_native_operating_certification.py tests/test_az03_native_sectionC.py \
tests/test_az03_native_runner.py tests/test_az03_native_state.py \
tests/test_az03_native_service_contracts.py
```

Result: **294 passed, 10 failed, 7 skipped, 2 errors in 7.53 s.**

Classification of the targeted 10 failures + 2 errors — **all
environmental, 0 genuine**:

- 10 failed, every one `FileNotFoundError: 'powershell'` — the
  Windows-only `powershell` binary, absent on Linux: 7 in
  `test_az03_native_runner.py` (production-path / guarded-worktree /
  guard-component checks that shell out to the runner) and 3 in
  `test_az03_native_service_contracts.py` (the provisioner ACL tests).
  No ROUND23 file is on those paths (no runner or provisioner file
  changed; the only production change is `Strategy.mqh`).
- 2 errors, both in `test_az03_native_strategy.py` at fixture setup:
  `FileNotFoundError: .tmp/az03-native-reference-final/manifest.json`
  — the `.tmp` reference manifest is excluded by construction from
  this tree (no `.tmp/` directory exists here). The errors fire before
  any changed code runs.
- 7 skips are opt-in / guarded native gates (private DEMO gates, the
  isolated-MT5 gate, the deliberate-assertion gate), not regressions.

**No genuine failure in the targeted run touches ROUND23-changed code.**

### 2.3 Full run, venv — 2867 passed / 104 failed / 36 skipped / 22 errors

Exact command:

```
cd ~/workspace/az03/1e3f488 && TMPDIR=~/workspace/az03/taskd-tmp PYTHONDONTWRITEBYTECODE=1 \
PYTHONPATH=src:tests ~/workspace/az03/taskd-tmp/venv/bin/python -m pytest -q \
-p no:cacheprovider --tb=line -ra tests/
```

Result: **2867 passed, 104 failed, 36 skipped, 22 errors in 100.29 s**
(926 warnings, none treated as failures).

Classification of EVERY failure/error — **0 genuine; all environmental**.
Each group was verified by re-running its files (or by the failure
signature in the full log), not assumed from the file name:

| Cause | Failed | Errors | Files / evidence |
|---|---|---|---|
| Missing `.tmp/az03-native-reference-final/manifest.json` (excluded by construction; tests' REFERENCE path points at it) | 76 | 22 | observe 17, migration_strict 37, migration_native 8, migration 1, stage3_identity 2, stage4_signed_review 4 (its 4 failures assert "checkout files missing: contracts schema and frozen reference are required for the valid-manifest branch"), order_block 2, h1 2, ifvg 1, contracts 1 (via the frozen-reference subprocess), broker_sessions 1; errors: installer 12, migration_receipt 8, strategy 2, all at fixture setup on the same missing path. No ROUND23 file creates, deletes, or reads that path. |
| Missing `powershell` binary (Windows-only) | 11 | 0 | service_contracts 3, runner 7, execution 1 (`test_execution_tester_requires_explicit_capability_before_launch`). Same cause as the targeted run. |
| Missing `cross_asset_sources` module (single shared import cause; collection error in the full run counts as 15 failures in that file's test list) | 15 | 0 | All of `test_cross_asset_strategy_transfer.py`. No ROUND23 item touches cross-asset transfer. |
| Missing `MetaTrader5` module | 1 | 0 | `test_recent_minute_acquisition.py::test_failed_native_call_records_terminal_failure_without_fabricating_completion`. |
| Windows-only `ctypes.windll` (absent on Linux) | 1 | 0 | `test_az03_mt5_telegram.py::test_windows_protect_roundtrip_keeps_plaintext_out_of_disk` (`AttributeError: module 'ctypes' has no attribute 'windll'`). |

Arithmetic check: 76 + 11 + 15 + 1 + 1 = 104 failed ✓; 22 errors all
manifest-related ✓.

**NEW genuine failure vs the ROUND22 Windows baseline (3010 passed /
22 skipped / 0 failed): NONE.** No failure in either Task D run is
attributable to a ROUND23 change, and no failure names a ROUND23 file,
assertion, or behavior. Note also that ROUND20 Task D's 4 genuine stale
count pins (service_s2, service_s3, activation, controller_p4_diag) are
absent from the FAILED list here — the ROUND21 test-only fixes hold on
this closure.

**Do NOT claim a full-Python pass.** Environmental failures remain
(104 + 22), so the Linux full run is not a pass; it is a "no genuine
failure found on Linux" result. The Windows full-Python run on the FINAL
build is still owed, and only it can close the Python gate. The skip
total differs from Windows' 22 (36 here) because the interpreter,
dependency set, and closure differ; that difference alone proves nothing
about code.

### 2.4 Test side effect — disclosed and restored (see also §5.3)

Task D's full run mutated the research fixture
`data/processed/nas100.sqlite`: its SHA-256 moved from
`89660043f2082f7c917bf3acbd245cc1bc69f049d28b603533922510c5a096b2`
to `e41714dc9ddd0cdbe658927943c6cb0a55282d4320dc5835abd5ad8f25a6443e`
(the known research-DB timestamp side effect from prior rounds; row
counts unchanged: runs 2, setup_snapshots 16, candles/setups/metadata 0).
It was restored byte-identical from the base tree copy
(`~/workspace/az03/7d9d882/data/processed/nas100.sqlite`) with `cp -p`,
verified afterwards at the original hash, and the `-wal`/`-shm`
sidecars left behind were removed. The §5 final hash was computed AFTER
that restore and removal, so it covers the restored fixture, not the
test-mutated one. This is a test-hygiene issue, not a ROUND23 code
change, and it does not affect any count, disposition, or Python result
(the mutated file is a research fixture, not an AZ03 native source,
test, or registry file). The targeted run before the full run left the
hash unchanged, so the mutation came from the full run.

## 3. Ruff — scoped to changed Python files: scope is empty

**No Python file changed in ROUND23.** Inventory evidence (§5): the
diff against the ROUND22 base tree lists zero `.py` differences — the
only source differences are five `.mqh` files, plus documentation.
Therefore there is no scoped Ruff run to perform, and Task D ran none:
a full-project Ruff run would be a meaningless substitute for the
scoped check and was deliberately not used as one. Ruff 0.17.3 is
available on this machine, but with an empty scope there is nothing to
check. Prior rounds' pre-existing full-project Ruff findings were not
re-checked here; they are not ROUND23 findings and are not claimed as
either passing or failing by this review.

## 4. Resolution matrix — EVERY Windows ROUND22 failure, with disposition

Source: `round22-windows-results.json` (registry 3720, matrix: 22 suites
attempted, 18 accepted including deliberate RED, 3 complete-but-rejected,
1 native fatal without summary; accepted proofs 2325 cases, complete
summaries 3118 cases, 3604 logged assertions, 15 unexpected failures +
1 expected RED). Disposition vocabulary: **FIXED** = repaired in code or
fixture with a traced mechanism (never means proven on Windows — no
native case on this closure has run); **DIAGNOSTIC-CARRY** = the
diagnostic defect is repaired but the underlying failure's root cause
stays open pending named Windows evidence; **OPEN** = no traced repair
and no diagnostic carrier (no matrix row is pure OPEN; the OPEN elements
live inside the Item 4 diagnostic-carry and the Item 5 evidence gaps,
stated explicitly below). The deliberate smoke-red `actual_native_version`
failure is expected RED and is excluded from this matrix.

### 4.1 Services — 5 failed, all FIXED (fixture; Windows proof pending)

| # | Windows assertion (ROUND22) | ROUND23 change | Review verdict | Disposition | Windows evidence still owed |
|---|---|---|---|---|---|
| S1 | `round20_candidate_stale_challenge_refused` | Item 1: helper `AZR20CandidateHome` takes a magic; this case uses 9841 (fresh home). Root cause corrected on review: first barrier is `ownership_reconciliation_required` at `Acquire` (`Ownership.mqh:156-159`), journal_create second barrier only. | FIXED + re-reviewed ACCEPTED | FIXED | Services suite rerun: this negative passes, with the unchanged positive candidate assertions still passing. If it still fails, report which conjunct (home/publish/configure/Step 1/tamper/final error-state) failed — the combined assert still logs no individual conjuncts. |
| S2 | `round20_candidate_wrong_marker_refused` | Item 1: magic 9842, same mechanism. | FIXED + re-reviewed ACCEPTED | FIXED | Same as S1. |
| S3 | `round20_candidate_substituted_digest_refused` | Item 1: magic 9843, same mechanism. | FIXED + re-reviewed ACCEPTED | FIXED | Same as S1. |
| S4 | `round20_candidate_expired_refused` | Item 1: magic 9844, same mechanism. | FIXED + re-reviewed ACCEPTED | FIXED | Same as S1. |
| S5 | `round20_legacy_restart_producer_not_restored` | Item 2: restart Step moved from `t0` to `t0+301` with a bound quote at `t0+301` (fixture only); expectation untouched. Traced failing conjunct is (c) `LastError()`: the old Step at `t0` ran the calendar action (predicted `service_calendar_malformed`), never the producer path. New print `stage=legacy_restart_conjuncts` logs every conjunct + selected action. | PASS WITH LIMITATIONS (code trace, not observation) | FIXED | Services suite rerun: assertion passes AND the print reads exactly `step=1 configured=0 action=clock last_error=operating_http_proof coverage_ok=0 coverage_error=operating_producer_config`. Any deviation (in particular `action=calendar` or a different `last_error`) reopens this item with the print as evidence. Neighbors (`round20_legacy_restart_home_provisioned`, `round20_legacy_restart_journal_absent_home`, `round20_legacy_restart_loop_configured`, both ROUND18 restart asserts) must still pass; registry stays 372. |

Services literal count unchanged (175); registry services 372 unchanged.

### 4.2 Controller — 3 failed (verified against the JSON, not guessed)

The JSON's controller failed list is exactly:
`phase_fixture_has_real_feed_strategy_bot_and_manual_evidence_0`,
`phase_fixture_has_real_feed_strategy_bot_and_manual_evidence_1`,
`clock_recovery_timer_accepts_operating_frame`. Controller summary was
324 vs registry 338 (14 missing = 7 skipped per order × 2 orders).

| # | Windows assertion (ROUND22) | ROUND23 change | Review verdict | Disposition | Windows evidence still owed |
|---|---|---|---|---|---|
| C1 | `phase_fixture_has_real_feed_strategy_bot_and_manual_evidence_0` | Item 4: per-stage prints (`p4 phase seed stage=open/enter/reconcile/adopt/feed_configure/feed_ready/strategy_init/strategy_step/strategy_save/commit`) + first-failure capture BEFORE `journal.Close(); owner.Release(error)`. Proven diagnostic defect repaired: successful `Release` (`Ownership.mqh:193`) wiped the stage error code, which is why ROUND22 printed empty `code=`. No seed repair invented (every stage traces as passing on paper). | PASS WITH LIMITATIONS | DIAGNOSTIC-CARRY (seed root cause OPEN) | Controller suite in BOTH orders: seed passes, or the `p4 phase seed stage=*` line naming the first failing stage (with `fail_i` for `strategy_step`). Shortlist: `strategy_step` first, `feed_ready` second (its `Wait` path returns true with ready=false and cleared code). Triage correction carried: a persistent step-0/`strategy_h1` on this tree REFUTES the stale-flag explanation (fresh stack object; Item 3 reset already in-tree) and points to the other `strategy_h1` conditions at `Strategy.mqh:187-193`. |
| C2 | `phase_fixture_has_real_feed_strategy_bot_and_manual_evidence_1` | Item 4: same change (order-1 position swap at `ControllerCases.mqh:723` explicitly noted in the corrected report; swap cannot be the shared cause since both orders failed). | PASS WITH LIMITATIONS | DIAGNOSTIC-CARRY (seed root cause OPEN) | Same as C1, for order 1. Both orders must seed; one order passing does not close this row. |
| C3 | `clock_recovery_timer_accepts_operating_frame` | Item 5: producer fixture publishes under the committed lineage read back wholesale from the journal tip (`tip1.lineages[0]`, `ControllerCases.mqh:924-926`) instead of recomputing from the unconfirmed local policy copy. Root cause: `confirmed` is part of the policy digest, so the fixture's id (confirmed=false) differed from the retained id (confirmed=true) and Timer's cursor refused with `operating_replay_lineage` (diagnostic `stage=timer_advance_error phase=2 code=operating_replay_lineage staged_seq=1 committed_seq=0`). No validation loosened; fail-closed if the tip holds anything other than exactly one lineage. | PASS WITH LIMITATIONS | FIXED | Controller suite rerun: Timer assertion passes; neighbors still pass (`clock_recovery_fixture_head_verified`, `clock_recovery_short_root_home_fits_bound`, `clock_recovery_confirm_success`, `round20_item3_recovery_checkpoint_lineages_committed`, stale + pending-order refusals). If Timer still fails, capture the new diagnostic line (phase/code/staged_seq/committed_seq) — do not re-attribute to this lineage mismatch without it. |

Controller literal count unchanged (188); registry controller 338 unchanged.

### 4.3 Controller — 14 skipped, grouped row (7 per order)

The JSON does not list the skipped assertion names; it records only
`management_assertions_skipped_per_order = 7` and
`management_orders_with_failed_seed = 2`. The seven downstream asserts
per order were read in `ControllerCases.mqh` (seed assert at line 762
`continue`s past them when unseeded):

| # | Windows cases (ROUND22, skipped, not failed) | ROUND23 change | Review verdict | Disposition | Windows evidence still owed |
|---|---|---|---|---|---|
| C4 (grouped, 14 cases) | Per order `{0,1}`: `controller_adopts_exact_consent_across_fresh_uptime_{order}`, `controller_rejects_stale_consent_without_adoption_{order}`, `controller_rejects_changed_manual_selection_{order}`, `controller_releases_only_new_consent_before_rejection_{order}`, `completed_rejection_reaches_controller_management_phases_{order}`, `controller_manages_both_phases_across_advancing_native_observations_{order}`, `phase_progress_retains_independent_original_risk_and_manual_consent_{order}` | Item 4: no change to these asserts (names, conjuncts, order untouched); they execute iff the seed (C1/C2) passes. | PASS WITH LIMITATIONS (as a consequence of C1/C2) | DIAGNOSTIC-CARRY (grouped with C1/C2) | Controller summary count returns to 338 with all 14 executing. If the seed passes but any downstream assert then fails, that assert becomes a new failure row in its own right — it must not be folded back into "seed" evidence. The separate management suite passing 403 cases does not validate these phase tests. |

### 4.4 Integration — 3 failed, all FIXED (fixture; Windows proof pending)

| # | Windows assertion (ROUND22) | ROUND23 change | Review verdict | Disposition | Windows evidence still owed |
|---|---|---|---|---|---|
| I1 | `round20_candidate_loop_published` | Item 6, Defect 1 FIXED: services config now built from the Loop binding `b2` (`ClockIntegrationCases.mqh:1487`) instead of the copied delivery-fixture text. The pre-fix text mismatched `b2` on server only (login/symbol/magic already matched); Step 1's `ReloadConfig` refused with `service_config_binding`, `m_config` never loaded, linkage refused with `operating_candidate_config` (terminal), pair never ran. 11 item6 stage prints added (`AZ03 item6 stage=init/cfg_stage/cfg_confirm/pol_stage/pub_req/loop_configure/step1/step2/step3/confirm/after_read`). | FAIL → report-fix → re-review FIX ACCEPTED | FIXED | clock_integration rerun: assertion passes AND the expected stage pattern (§7): init/cfg_stage/cfg_confirm/pol_stage/pub_req ok=true with empty codes and request_file=true; loop_configure ok=true; step1 ok=true with acquired=true; step2 ok=true with published=true; step3 ok=true with published=true, failed=false; confirm ok=true with empty code and both files true; after_read ok=true. A skipped step's printed `loop_last_error` is stale from the prior Step and must not be attributed to that step. |
| I2 | `round20_candidate_confirm_commits_policy` | Item 6, same Defect 1 fix (Confirm short-circuited on unpublished result) + stage prints. Defect 2 WITHDRAWN: `b2.symbol` is NAS100 via the `RiskCases.mqh:8` override, not AZ03-FIXTURE, so the hardcoded-NAS100 live-source check would have passed; `fake_symbol` is kept only as a harmless generalization, not a repair. | FAIL → report-fix → re-review FIX ACCEPTED | FIXED | Same rerun; confirm line must show ok=true with policy + authority files true. Confirm-time validation of a Loop-produced result (cursor replay, segment coverage, freshness/quote windows) has never executed and is closed only by this rerun — see §6 residual risks (3000 ms freshness, ~2000 ms quote agreement, pair fit, cursor replay). |
| I3 | `round20_candidate_result_unchanged_after_confirm` | Item 6, same Defect 1 fix (no result file existed to survive Confirm). | FAIL → report-fix → re-review FIX ACCEPTED | FIXED | Same rerun; after_read ok=true and the result file unchanged after Confirm. |

Integration literal count unchanged (96); registry 97 = 96 + 1 harness, NOT
a gap. Pre-Task-D coordinator action recorded here (not an Item 6
change): the two stale in-code comments (`ClockIntegrationCases.mqh:93-97`
and `:1462-1477`, which still carried the old server+symbol wording and
a Defect 2 `operating_source_binding` barrier) were aligned to the
corrected account (comment-only; Task D verified the count is still 96
and `suites.json` is still the same blob). They are part of the §5
inventory as a coordinator Task D-prep change.

### 4.5 Strategy — 4 failed + 1 fatal event

The JSON's strategy failed list is exactly:
`strategy_bad_step_rejected_5`, `strategy_bad_step_valid_retry_5`,
`strategy_bad_step_rejected_6`, `strategy_bad_step_valid_retry_6`, on both
the standard 55 s matrix run and the separately approved 600 s diagnostic
(identical fatal: `array out of range in 'StrategyCases.mqh' (332,48)`,
critical error, tester stopped, no summary; the 600 s wrapper exit −1
records a cancelled summary wait, not a second verdict).

| # | Windows assertion / event (ROUND22) | ROUND23 change | Review verdict | Disposition | Windows evidence still owed |
|---|---|---|---|---|---|
| T1 | `strategy_bad_step_rejected_5` | Item 3: production invariant repair — `m_use_effective=false` in `Strategy.mqh` Init (line 245) and Restore (line 358) — plus seed-stage prints (`strategy_seed_stage` init/step/done), guard `seed_error` capture, and the corrupt-loop `corrupt_built` guard. Traced mechanism: Init/Restore never assigned the flag Step reads, so a stale true made `Advance` map H1 bars against the default unverified row-less `m_effective` and fail with `strategy_h1`. | PASS WITH LIMITATIONS + minors fixed | FIXED (hypothesis-gated, see below) | Strategy suite rerun (standard guarded runner, NOT the 600 s diagnostic wrapper): suite completes with a summary (no fatal); all 4 guard assertions pass with guard diags showing `ready=true`; seed prints show `stage=init ok=1` and all `stage=step ok=1`, OR — if any step still fails — the first `ok=0` line's step index and error code, which becomes the proven first failing stage and must be fixed before closure. The i=0/`strategy_h1` attribution is a HYPOTHESIS gated on these prints: if the prints show a different step/code, the hypothesis is replaced, not defended. |
| T2 | `strategy_bad_step_valid_retry_5` | Item 3: same repair + prints. | PASS WITH LIMITATIONS + minors fixed | FIXED (hypothesis-gated) | Same as T1. |
| T3 | `strategy_bad_step_rejected_6` | Item 3: same repair + prints. | PASS WITH LIMITATIONS + minors fixed | FIXED (hypothesis-gated) | Same as T1. |
| T4 | `strategy_bad_step_valid_retry_6` | Item 3: same repair + prints. | PASS WITH LIMITATIONS + minors fixed | FIXED (hypothesis-gated) | Same as T1. |
| T5 | Fatal event: `array out of range` at old `StrategyCases.mqh:332` (corrupt variant 0 indexing `corrupt.strategy.map.rows[0]` on an unseeded, empty map), tester stopped, no summary; the 10 isolated assertions, 17 corrupt variants, and lifecycle section never reached | Item 3: `corrupt_built` precondition gates the whole mutation block (seed success + per-variant size checks; 17 mutation lines otherwise unchanged; assert formulas untouched). When unseeded, `corrupt==saved`, so the rejected assert fails loudly instead of fataling and the suite continues. | PASS WITH LIMITATIONS + minors fixed | FIXED (guard; unconditional for this path) | Strategy suite rerun: no fatal; all 17 corrupt variants execute with `built=1` and pass (`rejected/unchanged/continued`); all 10 ROUND20 Item 4 isolated assertions execute and pass; lifecycle section executes and passes; executed strategy count is 588 against the unchanged registry blob. No runner timeout change is part of this fix, and no longer timeout may be cited as evidence. |

Strategy literal count unchanged (27); executed strategy 588 unchanged;
registry strategy 588 unchanged. Carried nit (do not reopen): the M-2
phrase remains in a `StrategyCases.mqh:357` code comment ("windows[3] is
a fixed-size member"); the report text was corrected, the comment was
deliberately left alone as harmless, and Task D confirms it is still
there and still comment-only (it contributes nothing to the stripped
literal count).

### 4.6 Matrix summary

| Disposition | Rows | Cases/events |
|---|---|---|
| FIXED | 14 rows (S1–S5, C3, I1–I3, T1–T5) | 5 services + 1 Timer + 3 integration + 4 strategy + 1 fatal = 14 |
| DIAGNOSTIC-CARRY | 3 rows (C1, C2, C4-grouped) | 2 seeds + 14 skipped = 16 |
| OPEN (pure, unattributed) | 0 rows | 0 |
| **Total** | **17 rows** | **30 entries: 15 failed asserts + 14 skipped + 1 fatal event** |

Recount check: failed asserts are services 5 + controller 3 + integration
3 + strategy 4 = 15, exactly the JSON's 15 unexpected failures. The 14
skipped controller cases are not failures, and the fatal event is the
mechanism behind the strategy suite's incompleteness, not a 16th assert
failure. Every Windows ROUND22 failure is dispositioned; none is left
without a row, and no row claims a Windows pass.

OPEN elements carried inside the dispositions (not hidden by them):
- Item 4 seed root cause: OPEN pending stage prints (inside C1/C2/C4).
- Item 5 evidence gaps: OPEN (see §6) — before/after journal-sequence
  invariance, before/after record-digest invariance, exported policy
  content checks, exported authority content checks. The passing
  neighbors (`clock_recovery_confirm_success`, the `[policy-1,
  policy-2]` checkpoint assertion, stale/pending refusals) do NOT prove
  those four checks.
- Item 3 causal attribution: HYPOTHESIS gated on seed prints (inside
  T1–T4). The production invariant repair itself is proven by code path
  (Init/Restore did not establish state Step reads); the claim that it
  caused the ROUND22 seed failure is not yet observed fact.

## 5. Inventory freeze

### 5.1 Changed files vs the ROUND22 base tree (`~/workspace/az03/7d9d882/`)

Method: recursive diff excluding `__pycache__`, `.pytest_cache`,
`.ruff_cache` (caches from item-worker runs, not source). The base tree
for this round is the ROUND22 tree `7d9d882`; the Windows docs overlaid
at Step 0 are already on remote at `1e3f488` and are NOT changes of this
round — listed separately in §5.2.

Round source changes (5 files):

| File | ROUND23 change (per item reports; Task D spot-checked the anchors) |
|---|---|
| `mt5/Include/AZ03/Strategy.mqh` | Item 3 ONLY production change: `m_use_effective=false` in Init (:245) and Restore (:358), with explanatory comments. No guard, validation, or strategy decision logic touched. |
| `mt5/Tests/AZ03/ServiceRuntimeCases.mqh` | Items 1+2: candidate helper magic parameter + 9841–9844 call sites (lines 616/632/648/664); legacy restart Step at `t0+301` + `stage=legacy_restart_conjuncts` print (:497). No assert added/removed/renamed. |
| `mt5/Tests/AZ03/StrategyCases.mqh` | Item 3: seed-stage prints (:169–186), guard `seed_error` capture/print, corrupt-loop `corrupt_built` guard + extended print (:345–400). No assert added/removed/renamed; no variant deleted/skipped/weakened. |
| `mt5/Tests/AZ03/ControllerCases.mqh` | Items 4+5: per-stage seed prints + first-failure capture (:698–762); recovery lineage from `tip1.lineages[0]` wholesale (:902–926) + stale learn-mode comment corrected (:895–898). No assert added/removed/renamed. |
| `mt5/Tests/AZ03/ClockIntegrationCases.mqh` | Item 6: services config built from `b2` (:1487); `fake_symbol` generalization (:101–107, :1525); 11 stage prints (:1551–1561); three assertions unchanged in meaning (captured `r20_published`/file booleans only). PLUS the coordinator Task D-prep comment alignment (:93–97, :1462–1477) recorded in §4.4 — comment-only, count still 96. |

Round documentation changes (6 item reports, plus Task D's 4 deliverables
in §7 — the deliverables are written by Task D, so they appear in the
final hash but are not item changes):

- `docs/handoffs/2026-10-28-az03-native/continuation/round23-item1-report.md`
- `docs/handoffs/2026-10-28-az03-native/continuation/round23-item2-report.md`
- `docs/handoffs/2026-10-28-az03-native/continuation/round23-item3-report.md`
- `docs/handoffs/2026-10-28-az03-native/continuation/round23-item4-report.md`
- `docs/handoffs/2026-10-28-az03-native/continuation/round23-item5-report.md`
- `docs/handoffs/2026-10-28-az03-native/continuation/round23-item6-report.md`

Deliberately unchanged (verified by the diff): production code other
than `Strategy.mqh`'s two flag resets; all guards, gates, and error
expectations; `suites.json` (byte-identical, §1.3); the runner; all
Python files; all other native files and their literal counts (§1.2).

### 5.2 Overlaid at Step 0 — NOT round changes (already on remote at 1e3f488)

- `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND23.md`
- `docs/handoffs/2026-10-28-az03-native/continuation/round22-windows-results.json`
- `docs/handoffs/2026-10-28-az03-native/continuation/round22-windows-diagnostics.json`

These appear in the diff against `7d9d882` only because the ROUND22 tree
predates them. They must NOT be listed as ROUND23 changes at push time,
and the push worker must not present them as new work (they are already
on remote at the base head).

### 5.3 Tree file count + hash (NOT-FINAL label discipline)

- Pre-write hash (computed before Task D's deliverables were written):
  `de9edd95aaa3f4ce3333106a1e35e2d67336391a34d97ca8991bad8a122ad36f`,
  1517 files — labeled **NOT-FINAL** here and in
  `round23-return-status.json`, per the ROUND14 precedent: a hash
  computed before the last write cannot cover the last write.
- The FINAL recomputed hash and file count are in
  `continuation/round23-final-tree-hash.md` (authoritative). That file's
  method excludes itself from its own hash (as in ROUND20), so the hash
  stays valid when the note's prose is corrected. **Do not quote the
  NOT-FINAL hash as the final hash; do not embed the final hash inside
  any other hashed document.**
- Method (exact, reproducible): walk the tree sorted by relative POSIX
  path; exclude directories `__pycache__`, `.pytest_cache`, `.ruff_cache`,
  `.tmp`, `.git`; skip symlinks, `*.pyc`, `*.sqlite-wal`, `*.sqlite-shm`,
  and `*.muse-github-snapshot-sync.json*` files; exclude the final-tree-hash
  note itself; for each remaining file, feed relpath + `0x00` +
  SHA-256(file bytes) + newline into a running SHA-256. The tree has no
  `.git` metadata, so scope cannot be diff-proven from this hash alone —
  the push-time remote diff against base `1e3f488` remains owed.
- Side-effect state at hash time: `data/processed/nas100.sqlite` restored
  byte-identical (SHA-256
  `89660043f2082f7c917bf3acbd245cc1bc69f049d28b603533922510c5a096b2`),
  no `-wal`/`-shm` sidecars present (§2.4).

## 6. Carried items + open design decisions

Each item names its owner and the Windows evidence that closes it. Owners
are lanes/roles, not named individuals (none was provided): "design
owner" = whoever holds the AZ03 design authority for that question;
"Windows lane" = the Windows/MT5 operator who must produce the evidence;
"ceremony-design owner" = the design authority for the candidate ceremony.

| # | Carried item / open decision | Owner | Windows evidence that closes it |
|---|---|---|---|
| D1 | Operating-home lineage/transition: whether a second lineage may be appended to retained lineages on an operating home, and the transition-commit method for the policy-2 recovery (ROUND21 §3; `Controller.mqh:605-608` comment). Untouched by Item 5, which concerns policy-1 Timer matching only. | Design owner | A design decision (append vs refuse + commit method), recorded in a handoff, PLUS a Windows run of the recovery Confirm path exercising it. Code change alone by the Windows lane must not settle it. |
| D2 | Latch ratification Q1–Q3 + L6/L7 end-to-end behavior. The integration latch success assertion passes on a 58-unit Common path; L6/L7 behavior is not inferred from L5 success. | Ceremony-design owner | Design ratification of Q1–Q3 + a Windows L6/L7 end-to-end run. |
| D3 | 768 / stored-head budget + the 48 h decision with real binding margin, and the ROUND17 residual list (including the P4 fixture diagnostic: 6 phase failures and ~299 s delay are unretested, not fixed). | Design owner | Design ratification of the budget + a Windows run with real binding margin; P4 diagnostic retest. |
| D4 | Item 3 hypothesis gating: the i=0/`strategy_h1` attribution for the ROUND22 seed failure. | Windows lane → strategy owner | Seed prints from the strategy rerun (§4.5, T1–T4): `stage=step i=0 ok=0 error=strategy_h1` on the pre-fix build disappearing on this build confirms it; any other first-failing step/code replaces it and becomes the new fix target. |
| D5 | Item 4 diagnostic-carry: seed root cause OPEN; shortlist strategy_step first, feed_ready second. | Windows lane → controller owner | `p4 phase seed stage=*` lines for both orders (§4.2, C1/C2); then the named stage's fix. |
| D6 | Item 5 open evidence gaps (NOT closed by the Timer fix): before/after journal-sequence invariance, before/after record-digest invariance, exported policy content checks, exported authority content checks across recovery Timer + Confirm. | Controller owner (new assertions in a separate item) | New assertions + reads of the post-recovery `clock-policy.bin` / `clock-policy-authority.bin` files on a Windows run. The currently passing recovery asserts do not prove these. |
| D7 | Item 2 print expectation: the `stage=legacy_restart_conjuncts` line must read exactly as specified. | Windows lane | The print itself from the services rerun (§4.1, S5). Any deviation reopens Item 2. |
| D8 | Item 1 negatives: four candidate negatives must pass on fresh homes, with the unchanged positive assertions still passing. | Windows lane | Services rerun green on all four negatives + positives (§4.1, S1–S4). |
| D9 | Item 6 stage pattern: the 11-line `item6 stage=` pattern (§4.4, I1–I3), including Confirm-time validation of a Loop-produced result (freshness 3000 ms, quote agreement ~2000 ms, pair fit, cursor replay + coverage). | Windows lane | The full stage pattern from the clock_integration rerun, not just green assertions. A freshness/quote failure is a fixture-sequencing question, NOT a license to weaken the guards. |
| D10 | StrategyCases.mqh:357 code-comment nit (M-2 phrase "windows[3] is a fixed-size member" left in a comment). Harmless; do not reopen. | None (carried as a nit only) | Nothing owed. If the file is next touched for another reason, the comment may be aligned then. |
| D11 | Everything in the standing pending-gates list (§7 of the return-status JSON): operating-home recovery (D1), latch ratification (D2), 768 budget (D3), real Observe ≥ 2 full server trading days + 1 rollover + 1 accepted setup on the FINAL build, trust ceremony C1–C8, final freeze + independent final review + signed certificate, user Live decision, real Telegram send permission. | User / Windows lane / design owner as applicable | Each gate needs its own separately authorized evidence or decision. None has been authorized by ROUND23, and none is claimed by this review. |

## 7. Deliverables + push note

Deliverables (all in this tree):

1. `docs/handoffs/2026-10-28-az03-native/continuation/round23-taskd-review.md`
   (this review).
2. `docs/handoffs/2026-10-28-az03-native/continuation/round23-return-status.json`
   (status `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`, live disabled,
   per-item dispositions, counts, NOT-FINAL tree hash, pending gates).
3. `docs/handoffs/2026-10-28-az03-native/continuation/round23-final-tree-hash.md`
   (authoritative final recomputed hash + file count + method).
4. `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND24.md`
   (Windows-lane-first handoff).

Push note (for the parent, not an action by Task D): the user has
pre-authorized the ROUND23 push ("push when done, no need to ask
again"), pending the parent's independent verification. **Task D does
NOT push.** The parent runs a separate push worker (base still
`1e3f488`, blob-SHA selection, manifests + sync record). That
pre-authorization covers the ROUND23 push ONLY — NOT Live, Telegram,
migration, EA attach, or trust-key actions, each of which still needs
its own separate go-ahead. Nothing in this review blocks the push step
except the verification itself: the inventory (§5) is clean, the
registry is untouched, and no Task D finding requires a code change
before push. What the push does NOT establish must stay attached to it:
native cases on this closure are still NOT RUN, and the Windows gates
in `CONTINUE-HERE-ROUND24.md` are still owed after push.

## 8. Status rationale (why PENDING is retained)

- The ROUND22 failures all have traced repairs or diagnostic carriers,
  and the counts, registry, and Python surface check out on Linux — but
  the repairs have never executed on Windows/MT5, and the two
  diagnostic-carry items (controller seed, strategy hypothesis) are
  open by construction until Windows prints arrive.
- The native ceremony/export integration (native Task 4 Stage/Confirm/
  export) and the design decisions (D1–D3) remain open from earlier
  rounds and are untouched by ROUND23.
- Release certification, native acceptance, real Observe, C1–C8, final
  freeze/review/certificate, and the Live decision all remain pending
  and separately authorized. Nothing in ROUND23 advances any of them.
- Therefore the status stays `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`,
  Live stays disabled, production stays Observe, and the trust pin stays
  empty.
