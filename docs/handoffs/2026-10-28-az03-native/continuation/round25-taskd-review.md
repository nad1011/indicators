# ROUND25 Task D — whole-return review

Date: 2026-11-02 (Asia/Bangkok). Working tree:
`~/workspace/az03/f7b0490/`, built from remote head `f7b0490` on
branch `feature/az03-native-mql5` (repo `nad1011/indicators`).
Scope: **Task D only — close ROUND25.** Items 1–2 files and reports
were NOT touched (closed). No other tree was touched. No subagent
was spawned. **No push was made** (none is pre-authorized for
ROUND25 — see §8).

**Status stays `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.**
This machine has NO MT5/MetaEditor/PowerShell/Wine/runner/private
state, so **no native suite ran here and no native count is observed
here**: every registry total below is a code recount reconciled
against `suites.json`, i.e. a PREDICTION until Windows re-runs it.
Nothing here is native proof, Windows/MT5 proof, release
certification, or a Live readiness claim. Live stays disabled,
production stays Observe, the trust pin stays EMPTY, no guard was
loosened, no registry value was lowered, no fixture key was created
or pinned, and no real Telegram send occurred.

## 0. Item 3 re-review corrections M1–M3 — APPLIED (report only, no code)

The re-reviewer authorized exactly three one-line corrections to
`round25-item3-report.md`, and Task D applied only those three (plus
a grammar repair inside the M3 sentence itself, noted below). No
other line of any earlier report was edited, and no code changed.

- **M1 — applied.** In the §6 quotable question, "14 readiness
  preparations" now reads "14 readiness preparations (17 with the
  inferred Step branch)". Grep proof: line 570 now contains
  `14 readiness preparations (17 with the inferred Step branch)`.
- **M2 — applied.** The Journal Load citation changed from
  `Journal.mqh:156-213` to `Journal.mqh:156-204` (Create is 205–213,
  Commit starts at 214). Grep proof: `grep -n "156-213"` on the file
  now returns nothing (exit 1); the single `156-204` citation is in
  the §3.2 Load-scan row. The Load description itself and the
  fixture call site (`ManagementCases.mqh:50`) were already correct
  and are untouched.
- **M3 — applied.** In §3.2, both `EnterBatch` adds are now qualified
  with "on completion": the `EnterOne` 5 requires its `ReconcileOne`
  to run to completion (plus `Admission`'s Components digest), and
  the post-`Enter` `Reconcile` 4 requires the post-`Enter`
  `ReconcileOne` to run to completion. The partial-count branch is
  now noted in §3.2: a `ReconcileOne`-failure branch falls outside
  {4, 9} and must be bracketed as such — an early Snapshot/History
  failure yields fewer than 4, and an `Unresolved()` failure after
  the sequence advance yields exactly 2 (equal-check only, no
  `Rebind`). In the consistent P4 scenario both `ReconcileOne`s
  complete, so 4-or-9 stands as the bracket for the two denial
  branches. Grammar repair inside M3 (not a content change): the
  inserted sentence ends "...for the two denial branches; with
  exactly 1 setup, the totals would become..." — the original
  sentence fragment "and with exactly 1 setup the totals..." is
  preserved, only re-punctuated so the paragraph reads as one
  sentence. Grep proof: two "on completion" qualifications at
  §3.2 (EnterOne 5, post-Enter Reconcile 4) plus the
  `ReconcileOne`-failure note.
- The re-reviewer explicitly permits Task D to proceed after M1–M3
  with no recount, no code change, and no further count re-review of
  Item 3's counts. Task D's own independent recount in §1 is Task D's
  job (native registry recount), not a re-review of Item 3's
  operation counts — Item 3's counts (14/17 Prepares, 45/53 digests,
  54/62 operations, 95/103 including scans, 4-or-9 `EnterBatch`
  open item) are carried as reported, not re-derived here.

## 1. Native recount — all 22 suites, recomputed from code

Method (established in prior rounds, reproduced independently here):

- Literal count = occurrences of `AZAssert(` in a file after stripping
  block comments (`/* … */`) and `//` comments. A plain `grep -c`
  is the wrong method: it counts lines, not occurrences, and counts
  comment mentions.
- Harness addition = 1 per suite run: `mt5/Experts/AZ03Harness.mq5`
  asserts `actual_native_version` first (Task D recount: 1 stripped
  `AZAssert(` occurrence in the harness file), and the summary
  `case_count` includes that version assert.
- Loop-derived = registry − literal − harness. This is a derived
  residual, NOT an independently counted execution total: only a
  Windows run can prove executed counts for suites with
  loop-multiplied asserts. Suites whose file asserts are
  straight-line have loop-derived 0, and their registry values follow
  from literals + harness alone.
- `Assert.mqh`'s single stripped `AZAssert(` occurrence is the
  function definition itself, not a case, and is excluded.
  `ControllerP4Diagnostics.mqh` strips to 0 (its AZAssert mention is
  comment-only) and is excluded.
- Controller convention: `ControllerCases` + `ClockMaintenanceCases`
  are the entry-reachable controller files; the Item 2 recovery
  function contains no loops, so its 6 new asserts are straight-line
  and the controller loop-derived residual is unchanged at 57.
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
| controller | ControllerCases 194 + ClockMaintenanceCases 92 | 286 | 1 | 57 | 344 | ✓ Item 2: 188 → 194 (+6 straight-line recovery asserts); 286 + 1 + 57 = 344 |
| management | ManagementCases 65 + ManagementExpectedVectors 17 | 82 | 1 | 320 | 403 | ✓ unchanged |
| services | ServiceCases 29 + ServiceDeliveryCases 69 + ServiceOptionalDeliveryCases 52 + ServiceRuntimeCases 175 | 325 | 1 | 46 | 372 | ✓ unchanged |
| migration | MigrationCases | 32 | 1 | 0 | 33 | ✓ unchanged |
| observe | ObserveCases | 45 | 1 | 6 | 52 | ✓ unchanged |
| broker_sessions | BrokerSessionsCases 34 + BrokerSessionsDriverCases 99 | 133 | 1 | 0 | 134 | ✓ unchanged |
| clock_provisioning | ClockProvisioningCases | 80 | 1 | 0 | 81 | ✓ unchanged |
| clock_producer | ClockProducerCases | 84 | 1 | 0 | 85 | ✓ unchanged |
| clock_integration | ClockIntegrationCases | 96 | 1 | 0 | 97 | ✓ Item 1: 96 literal unchanged; registry 97 = 96 + 1 harness, NOT a gap |
| **TOTAL** | | **1721** | **22** | **1983** | **3726** | ✓ 1721 + 22 + 1983 = 3726 |

Verification against the expected starting point: clock_integration
96 + 1 = 97 ✓; controller 344 ✓ (286 literal + 1 harness + 57
loop-derived); total 3726 ✓. **No suite total differs from the
registry, and no registry correction is needed.** In particular,
`suites.json` was NOT forced to match any pin: the recount was done
from code first, and it matches. The only registry change in ROUND25
is controller 338 → 344 (Item 2); verified by diffing `suites.json`
against the ROUND23 tree (`~/workspace/az03/1e3f488/`), whose only
difference is that one `case_count` value. `suites.json` SHA-256 in
this tree: `88f8f0b976d42ae4bb99d52f3e9dfc212ed6aa09996e642e658cbf552a1da172`.

Spot-checks beyond the counts: the 6 Item 2 assert names are present
in `ControllerCases.mqh` at exactly the reported lines (996, 1008,
1050, 1053, 1073, 1076); the Item 1 fixture ticks/Dates are present
at `ClockIntegrationCases.mqh:1564-1566` (ticks 1767671997900 /
1767671998100 / 1767671998900 / 1767671999450; Dates 00:59:58 /
00:59:59 GMT) and the file contains no `Sleep(` call.

### 1.2 What the counts do NOT prove

- For loop suites, the loop-derived residual is arithmetic, not
  observation. If a loop bound or fixture changed, the residual moves
  without any literal changing; only the Windows observed count
  settles it.
- For straight-line suites (including controller's +6 and
  clock_integration's 96+1), literals + harness determine the
  registry value arithmetically, but execution is still unproven:
  a compile error, a harness invocation failure, or a fixture
  failure on Windows would change the observed count. The ROUND24
  observation (3720 observed = 3720 registered on the old closure)
  belongs to the old closure and is NOT inherited by this closure.
- **3726 remains a PREDICTION, not a completed/accepted total.**

## 2. Targeted Python — every test file touched by Items 1–3

System `python3` 3.12.3 + pytest 9.2.0, from the tree root, per file
(the union of the three items' file lists; a file listed by two items
is counted once). No Python file was changed by Task D, so these runs
test the items' closures, not Task D edits.

| File | Result |
|---|---|
| `tests/test_az03_native_clock_producer.py` | 32 passed |
| `tests/test_az03_native_clock_producer_extra.py` | 4 passed |
| `tests/test_az03_native_clock_adoption.py` | 41 passed |
| `tests/test_az03_native_round20_item1.py` | 16 passed |
| `tests/test_az03_native_controller_p4_diag.py` | 6 passed |
| `tests/test_az03_native_sectionC.py` | 32 passed (incl. the 4 new Item 2 mirrors) |
| `tests/test_az03_native_controller.py` | 7 passed, 1 skipped |
| `tests/test_az03_native_controller_recovery_p2p4.py` | 3 passed |
| `tests/test_az03_native_round18_item2.py` | 14 passed |
| `tests/test_az03_native_round18_item3.py` | 10 passed |
| `tests/test_az03_native_activation.py` | 25 passed |
| `tests/test_az03_native_runner.py -k clock` | 9 passed, 3 failed (environmental, below) |

**Targeted total: 199 passed, 1 skipped, 3 failed, 0 genuine
failures.** The 1 skip is the pre-existing guarded native fixture
lane (`test_az03_native_controller.py:386`), an opt-in gate, not a
pass and not a failure. The 3 failures are the same runner test in
three parametrizations
(`test_runner_accepts_guarded_worktree_name_before_checking_tools[clock_provisioning|clock_producer|clock_integration]`),
each failing with `FileNotFoundError: 'powershell'` — this Linux
machine has no PowerShell, so the runner's tool check cannot proceed.
That is a missing-tool environment failure, not a regression: no
runner code, guard, or assertion was touched in ROUND25, and the
failure is in tool discovery, not in any clock assertion. Note for
quoters: Item 1's own targeted subtotal was 108 passed + 3
environmental failures (its file subset); the union above (199 + 1
skip + 3 environmental) is the Task D targeted total and must not be
added to Item 1's subtotal.

## 3. Full Python suite — venv, with accurate environmental classification

Environment: isolated venv at `~/workspace/az03/taskd-tmp/venv`
(outside the tree, scratch, not a deliverable — reused from ROUND23
Task D, deps re-verified: pytest 9.2.0, backtesting, python-dotenv,
cryptography, plotly all importable). System Python is
environmentally blocked for a full run by missing `backtesting`
(verified: `ModuleNotFoundError: No module named 'backtesting'`
breaks collection with 161 errors on system Python); **no system
full run is claimed**. Command (from the tree root):

```
TMPDIR=~/workspace/az03/taskd-tmp PYTHONDONTWRITEBYTECODE=1 \
PYTHONPATH=src:tests ~/workspace/az03/taskd-tmp/venv/bin/python \
-m pytest -q -p no:cacheprovider --tb=line -ra tests/
```

**Result: 2871 passed, 104 failed, 36 skipped, 22 errors, 926
warnings, 94.39 s, exit 1.** Warnings are not treated as failures.

### 3.1 Classification of EVERY failure/error — 0 genuine

| Cause (environmental) | Failed | Errors | Evidence |
|---|---|---|---|
| Missing Windows-local frozen reference manifest (`.tmp/az03-native-reference-final/manifest.json`, excluded by construction — no `.tmp/` directory exists in this tree) | 76 | 22 | observe 17, migration_strict 37, migration_native 8, migration 1, stage3_identity 2, stage4_signed_review 4 (its 4 failures assert "checkout files missing: contracts schema and frozen reference are required for the valid-manifest branch"), order_block 2, h1 2, ifvg 1, contracts 1, broker_sessions 1; errors: installer 12, migration_receipt 8, strategy 2, all at fixture setup on the same missing path. Spot re-runs confirm the manifest `FileNotFoundError` (observe) and the stage4 frozen-reference assertion. No ROUND25 file creates, deletes, or reads that path. |
| Missing `powershell` binary (Windows-only) | 11 | 0 | runner 7, service_contracts 3, execution 1 (`test_execution_tester_requires_explicit_capability_before_launch`). Same cause as §2. |
| Missing research modules on Linux (single shared cause per file) | 15 | 0 | All of `test_cross_asset_strategy_transfer.py`: in the full run the failures trace to `scripts/cross_asset_profile_stream.py` importing missing `ijson`; run standalone, the test module itself fails on missing `cross_asset_sources`. Both are missing-module environment failures; no ROUND25 item touches cross-asset transfer. |
| Missing `MetaTrader5` module | 1 | 0 | `test_recent_minute_acquisition.py::test_failed_native_call_records_terminal_failure_without_fabricating_completion` (spot re-run confirms `ModuleNotFoundError: No module named 'MetaTrader5'`). |
| Windows-only `ctypes.windll` (absent on Linux) | 1 | 0 | `test_az03_mt5_telegram.py::test_windows_protect_roundtrip_keeps_plaintext_out_of_disk` (spot re-run confirms `AttributeError: module 'ctypes' has no attribute 'windll'`). |

Arithmetic check: 76 + 11 + 15 + 1 + 1 = 104 failed ✓; 22 errors
all manifest-related ✓. **Genuine failures: NONE.** No failure or
error names a ROUND25 file, assertion, or behavior: the Item 2
mirror files (sectionC, controller_p4_diag, activation), the clock
mirrors, round20_item1, controller, controller_recovery_p2p4, and
round18_item2/3 all pass (§2), and no ROUND25 count pin appears in
the FAILED list. The passed total (2871) is ROUND23 Task D's 2867
plus exactly the 4 new Item 2 mirror tests — consistent, not a
coincidence to be quoted as proof by itself.

**Do NOT claim a full-Python pass.** Environmental failures remain
(104 + 22), so the Linux full run is not a pass; it is a "no genuine
failure found on Linux" result. **Do NOT compare these numbers to
Windows numbers** (ROUND24 Windows: 3010 passed / 22 skipped /
0 failed): different interpreter, dependency set, closure, and
machine. The Windows full-Python re-run on the FINAL build remains
owed regardless of anything above, and only it can close the Python
gate. The skip total differs from Windows' 22 (36 here) for the same
reason; that difference alone proves nothing about code. Skips were
not individually re-verified in this run; the total matches ROUND23
Task D's 36 and no skip is a pass.

## 4. Ruff — scoped to ROUND25-changed Python files

Scope (from the §6 inventory diff): exactly three Python files
changed in ROUND25, all by Item 2 — `tests/test_az03_native_sectionC.py`,
`tests/test_az03_native_controller_p4_diag.py`,
`tests/test_az03_native_activation.py`. Items 1 and 3 changed NO
Python file — verified by the inventory diff (their only files are
the native fixture file and the reports), and Task D states that
rather than assuming it.

```
python3 -m ruff check tests/test_az03_native_sectionC.py \
  tests/test_az03_native_controller_p4_diag.py \
  tests/test_az03_native_activation.py
```

**Result: All checks passed! (ruff 0.17.3).** No full-project Ruff
run was performed or is claimed: it would be a meaningless
substitute for the scoped check, and pre-existing full-project
findings (if any) are not ROUND25 findings and are neither passing
nor failing by this review.

## 5. Resolution matrix — every ROUND24 failure/evidence item, plus carried items

Dispositions: FIXED / DIAGNOSTIC-CARRY / OPEN. **Qualification that
applies to every FIXED row: code-plausible, NOT Windows-proven.**
A FIXED row means the Linux code trace and (where stated) Python
mirrors support the fix; the native assertion has never run on this
machine, and only the Windows rerun in §8 / the ROUND26 handoff can
convert it to proven. No ROUND24 failure or evidence item is left
without a row.

| # | Item | Disposition | Owner | Evidence / what closes it |
|---|---|---|---|---|
| R1 | ROUND24 blocking failure: `round20_candidate_confirm_commits_policy` fails at Confirm with `operating_quote_stale` (fixture quote leads lease by 3000 ms vs the 2000 ms guard) | FIXED (code-plausible; Windows proof owed) | Windows lane (rerun) | Item 1: fixture pair timeline shifted causally (new lease 1767661199, quote lead 1000 ms), guards/freshness/expiry/coverage untouched, no sleep, no assertion removed, no registry lowered; plus per-stage timing prints bounding the true Step-to-Confirm delta. Closes only on the §8 Item 1 rerun: harness recompile 0/0, clock_integration 97 with per-case outcomes, `stage=confirm ok=true policy_file=true authority_file=true`, and both timing lines verbatim. Judge by PRINTED `lease_obs_utc`/`diff_lo`/`diff_hi`, not by assuming 1199 (see carried caveat C2). |
| R2a | Item 5 evidence gap (a): journal sequence invariance for REFUSED stale operations | FIXED (code-plausible; Windows proof owed) | Windows lane (rerun) | Item 2: new native assert `round25_item2_stale_refusal_leaves_journal_bytes_and_sequence_identical` (whole-journal byte equality + sequence equality, refusal `operating_quote_stale`) + Python mirror (passes, §2). Closes only on the controller rerun with this assert passing by name and no controller regression. |
| R2b | Item 5 evidence gap (b): authorization record digest invariance for REFUSED operations (stale path AND pending path) | FIXED (code-plausible; Windows proof owed) | Windows lane (rerun) | Item 2: two native asserts (stale: tip triple invariance, still equal to recovery tip; pending: same triple invariance, refusal `clock_recovery_guard`) + companion pending journal-bytes assert (see R2a note) + Python mirrors (pass). Closes only on the controller rerun with both digest asserts passing by name. Note: the pending journal-bytes assert belongs to gap (a)'s shape on the pending path and is counted here for completeness; all 6 Item 2 asserts are listed in §8. |
| R2c | Item 5 evidence gap (c): exported POLICY contents decoded and validated (not just file existence) | FIXED (code-plausible; Windows proof owed) | Windows lane (rerun) | Item 2: new native assert `round25_item2_exported_policy_decodes_to_committed_policy` (wrapper checksum + decode to end-of-payload + byte-identity against re-encoded tip policy + field/binding/hash/limit equalities) + Python mirror (passes; mutation-checked: flipping the expected policy id fails the mirror, file restored byte-identically). Closes only on the controller rerun with this assert passing by name; native tamper run (flip one exported-policy byte, confirm failure) is recommended, not required for the count claim. |
| R2d | Item 5 evidence gap (d): exported AUTHORITY contents decoded and validated (not just file existence) | FIXED (code-plausible; Windows proof owed) | Windows lane (rerun) | Item 2: new native assert `round25_item2_exported_authority_links_match_committed_tip` (sequence/generation/digest/policy-digest/binding equalities + full `AZVerifyCommittedPolicyAuthority` pass) + Python mirror (passes). Closes only on the controller rerun with this assert passing by name; native tamper run (flip one descriptor sequence value, confirm failure) is recommended. |
| R3 | Management callback latency (~25–26 s P4 tick 2, ROUND24): disposition | DIAGNOSTIC-CARRY | Design owner (decision) | Item 3: disposition UNDETERMINED — no genuine defect proven, latency not proven to be expected work either (per-operation wall cost ~0.3–0.6 s is inferred from aggregates, not measured per operation; the ~5 s baseline Drive shows the same unmeasured cost without management). No code changed, no guard/timeout/registry/policy changed. Closes ONLY on the design owner's decision on the §6 question in `round25-item3-report.md` (option A: accept the traced counts with the ratified 30,000 ms P4 tick-2 bound and 600 s suite window; option B: diagnostic instrumentation first; or a stated alternative bound + required evidence) — as corrected by M1–M3 above. A live-production callback bound is NOT set by that decision. |
| C1 | Operating-home policy-2 transition/lineage + legacy acquisition policy (carried; ROUND24 policy-1 Timer fix does not settle it) | OPEN | Design owner | A design decision (append vs refuse + commit method), recorded in a handoff, PLUS a Windows run of the recovery Confirm path exercising it. Code change alone by the Windows lane must not settle it. Item 2 explicitly does not conflate with it; operating-home recovery stays refused fail-closed. |
| C2 | Latch Q1–Q3 ratification / L6–L7 behavior (carried) | OPEN | Ceremony-design owner | Design ratification of Q1–Q3 + a Windows L6/L7 end-to-end run. L6/L7 behavior is not inferred from L5 success. |
| C3 | 768 / stored-head / 48 h budget with real binding margin (carried) | OPEN | Design owner | Design ratification of the budget + a Windows run with real binding margin. No policy was silently selected in ROUND25. |
| C4 | Item 2 review minors M1–M3 (carried caveats — see §9) | OPEN (carried, not re-reviewed) | Windows lane / design owner as applicable | M1 generation anchoring asymmetry, M2 unpreserved tamper probe, M3 mirror/native generation wording — carried verbatim in §9 so Windows does not lose them. They do not block the count claim, but they must not be dropped. |
| C5 | Item 3 Windows-owed instrumentation (§7 of the Item 3 report) | OPEN | Windows lane (only if owner chooses B, or chooses A but wants the production question answered later) | Temporary diagnostic build (per-phase Drive elapsed prints, journal byte size per sequence), P4 fixture prints (Step setups count + Step entry outcome + in-Step Refresh result), affected controller rerun under the 600 s window, return of the per-phase table + byte sizes + setups/outcome + wrapper time. Specified, NOT implemented, in Item 3; a diagnostic build is a separate item with its own review, and any permanent production print needs separate approval. |
| C6 | Item 1 Windows-owed rerun (see R1) | OPEN | Windows lane | The §8 checklist, in full. Item 1 is Linux-only evidence until it returns. |
| C7 | Item 2 Windows-owed native runs (see R2a–R2d) | OPEN | Windows lane | Controller rerun (all 6 new asserts by name, no regression), registry reconciliation (controller observed = 344, full-matrix total = 3726; any mismatch is a discrepancy to report, not a value to force), full Windows Python on this closure, plus the recommended native tamper run. |
| C8 | Standing pending gates (installer/monitor, operator Import/Commit, real Observe ≥ 2 full server trading days + 1 rollover + 1 accepted setup on the FINAL build, trust ceremony C1–C8, final freeze + independent final review + signed certificate, user Live decision, real Telegram send permission) | OPEN | User / Windows lane / design owner as applicable | Each needs its own separately authorized evidence or decision. None was authorized by ROUND25 and none is claimed here. The push decision itself is OUTSTANDING (see §8) — it is not a gate Windows can close by rerunning. |

## 6. Inventory freeze — changed files vs the f7b0490 base state

Method: file-list + content comparison (SHA-256) against the base
state, excluding cache noise (directories `__pycache__`,
`.pytest_cache`, `.ruff_cache`). The tree has no `.git` metadata, so
this is file-list/content/blob evidence, NOT a git diff — the
push-time remote diff against base `f7b0490` remains owed. Baseline
file list: `/tmp/round25-baseline-files.txt` (1524 files, excluding
caches). The tree was built by copying `~/workspace/az03/1e3f488/`
and overlaying exactly 3 Windows docs; those 3 are Step-0 docs, NOT
round changes, and are listed separately below. Content comparison
was run against the `1e3f488` tree (the pre-overlay content), so the
3 overlaid docs correctly appear as "no counterpart" there, and every
other baseline file was byte-compared.

### 6.1 Overlaid at Step 0 — NOT round changes (already on remote at f7b0490)

- `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND25.md`
- `docs/handoffs/2026-10-28-az03-native/continuation/round24-windows-results.json`
- `docs/handoffs/2026-10-28-az03-native/continuation/round24-windows-diagnostics.json`

These must NOT be listed as ROUND25 changes at push time and must not
be presented as new work (they are already on remote at the base
head).

### 6.2 ROUND25 round changes (source: 6 files)

| File | ROUND25 change |
|---|---|
| `mt5/Tests/AZ03/ClockIntegrationCases.mqh` | Item 1 ONLY: ROUND20 block comment corrected (1198/5000 ms prediction), pair ticks/Dates shifted (ticks 1997.9/1998.1/1998.9/1999.45, Dates 00:59:58/59), per-stage timing stamps + 2 timing prints. No assertion added/removed/reworded; no guard changed; no `Sleep(`. |
| `mt5/Tests/AZ03/ControllerCases.mqh` | Item 2 ONLY: helper `AZControllerReadJournalBytes` (:860, asserts nothing, writes nothing) + 6 new straight-line asserts in `AZControllerClockRecoveryCases()` (:996, 1008, 1050, 1053, 1073, 1076). No production file changed; no guard line changed. |
| `mt5/Tests/AZ03/suites.json` | Item 2 ONLY: controller `case_count` 338 → 344; every other suite untouched; total 3720 → 3726. Verified as the sole diff vs the ROUND23 tree's `suites.json`. |
| `tests/test_az03_native_sectionC.py` | Item 2 ONLY: 4 new Python mirror tests + `hashlib`/`json` imports. No production mirror file changed. |
| `tests/test_az03_native_controller_p4_diag.py` | Item 2 ONLY: count pins 338 → 344 and 3720 → 3726. |
| `tests/test_az03_native_activation.py` | Item 2 ONLY: count pin 338 → 344 + reconciliation comment updated to the new formula. |

Item 3 changed NO source or test file (analysis only; its only file
is its report, plus Task D's M1–M3 report corrections in §0).
Deliberately unchanged (verified by the diff): all production
`mt5/Include/` files; all guards, gates, and error expectations; the
runner; all other native files and their literal counts (§1.1); all
other Python files; the trust pin (EMPTY).

### 6.3 ROUND25 documentation (3 item reports + 4 Task D deliverables)

- `docs/handoffs/2026-10-28-az03-native/continuation/round25-item1-report.md`
- `docs/handoffs/2026-10-28-az03-native/continuation/round25-item2-report.md`
- `docs/handoffs/2026-10-28-az03-native/continuation/round25-item3-report.md` (as corrected by M1–M3 in §0)
- `docs/handoffs/2026-10-28-az03-native/continuation/round25-taskd-review.md` (this review)
- `docs/handoffs/2026-10-28-az03-native/continuation/round25-return-status.json`
- `docs/handoffs/2026-10-28-az03-native/continuation/round25-final-tree-hash.md`
- `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND26.md`

No earlier report was rewritten; the only edits to an earlier report
are the three re-reviewer-authorized Item 3 one-liners in §0. If a
correction to any other earlier report is needed, it must be added as
a dated addendum, not an edit.

### 6.4 Tree file count + hash (NOT-FINAL label discipline)

- Pre-write hash (computed after the §7 sqlite restore, before Task
  D's deliverables were written): `88804063b6b7a3299c56c862b3f5cd385710bb33eb0a30e032e05660b430e8e0`,
  1527 files — labeled **NOT-FINAL** here and in
  `round25-return-status.json`, per the ROUND14 precedent: a hash
  computed before the last write cannot cover the last write.
- The FINAL recomputed hash and file count are in
  `continuation/round25-final-tree-hash.md` (authoritative). That
  file's method excludes itself from its own hash (as in ROUND20/23),
  so the hash stays valid when the note's prose is corrected. **Do
  not quote the NOT-FINAL hash as the final hash; do not embed the
  final hash inside any other hashed document.**
- Method (exact, reproducible): walk the tree sorted by relative
  POSIX path; exclude directories `__pycache__`, `.pytest_cache`,
  `.ruff_cache`, `.tmp`, `.git`; skip symlinks, `*.pyc`,
  `*.sqlite-wal`, `*.sqlite-shm`, and
  `*.muse-github-snapshot-sync.json*` files; exclude the
  final-tree-hash note itself; for each remaining file, feed relpath
  + `0x00` + SHA-256(file bytes) + newline into a running SHA-256.

## 7. SQLite side effect — disclosed and restored

Task D's full Python run mutated the research fixture
`data/processed/nas100.sqlite`: its SHA-256 moved from the baseline
`89660043f2082f7c917bf3acbd245cc1bc69f049d28b603533922510c5a096b2`
to `c84c620c01c117538adc6b269714aefe15ed1a7913dd50b905cae3d3002cc5c5`
(the known research-DB timestamp side effect from prior rounds).
It was restored byte-identical from the baseline source copy
(`~/workspace/az03/1e3f488/data/processed/nas100.sqlite`) with `cp
-p`, verified afterwards at the original hash
`89660043f2082f7c917bf3acbd245cc1bc69f049d28b603533922510c5a096b2`,
and no `-wal`/`-shm` sidecars were present (none were created by
these runs; none remain). The §6 final hash was computed AFTER that
restore, so it covers the restored fixture, not the test-mutated
one. The targeted runs before the full run left the hash unchanged
(verified after the targeted runs), so the mutation came from the
full run. This is a test-hygiene issue, not a ROUND25 code change,
and it does not affect any count, disposition, or Python result (the
mutated file is a research fixture, not an AZ03 native source, test,
or registry file).

## 8. Windows-owed / user-confirmation list (in handoff order)

Windows lane, in this order (full detail in
`CONTINUE-HERE-ROUND26.md`):

1. **Recompile EA, network service, and common harness FIRST**
   (MetaEditor, current build) — 0 errors / 0 warnings required
   before any count claim. Nothing below may be claimed on a
   closure that has not recompiled clean.
2. **Item 1 rerun (clock_integration):** 97 cases with per-case
   outcomes; `round20_candidate_confirm_commits_policy` passing
   with `stage=confirm ok=true policy_file=true
   authority_file=true`; both `AZ03 item6 timing` lines verbatim
   (see R1 / caveat C2 for how to judge them).
3. **Item 2 rerun (controller):** all 6 new asserts passing by
   name, no controller regression, registry reconciliation
   (controller observed = 344, full-matrix total = 3726; any
   mismatch is a discrepancy to report, not a value to force),
   plus the recommended native tamper run.
4. **Item 3 decision + instrumentation:** the design owner decides
   the §6 question (options A / B / stated alternative); if B (or
   A-with-diagnostics), the §7 diagnostic build + P4 fixture prints
   + affected controller rerun return the per-phase table, journal
   byte sizes, Step setups count, Step entry outcome, and wrapper
   time.
5. **Required full checks on the resulting closure:** full native
   matrix, current-source proof revalidation, and full Windows
   Python — on the closure Windows actually ran, not on this
   closure's numbers. **Never reuse this closure's native proof
   for changed source.**
6. **Standing gates (separate authorizations, §5 C8):** installer,
   monitor, operator Import/Commit, real Observe, C1–C8, final
   freeze/review/certificate, Live decision, real Telegram send.

User-confirmation list (nothing below is authorized by ROUND25):

- **Push decision: OUTSTANDING — no ROUND25 push pre-authorization
  exists.** Unlike ROUND23, no push was pre-authorized for this
  round, so Task D pushed nothing and the parent must obtain a
  separate push go-ahead (with prompt GitHub approval-card action)
  before any push of this closure. The push-time file set is §6.2 +
  §6.3 only; the §6.1 overlaid docs are already on remote and must
  not be presented as new work.
- Live enablement, EA attach, migration commit, operator
  Import/Commit, C1–C8 participation, and real Telegram send: each
  needs its own separate go-ahead; none is granted by this review.
- Design decisions C1–C3 (operating-home policy-2, latch Q1–Q3/L6–L7,
  768/stored-head/48 h budget) and the Item 3 decision R3: each needs
  its design owner's decision, recorded in a handoff.

## 9. Carried caveats — do not lose these

No `round25-*-review.md` file exists in this tree, so the Item 2
review minors and Item 1 review limitations below are carried
verbatim from the Task D brief's wording (not quoted from a review
file in the tree) so the Windows lane does not lose them. They are
caveats on the items, not new findings by Task D, and Task D did not
re-review them beyond carrying them forward.

- **Item 2 review minor M1 — generation anchoring asymmetry.**
  Carried as documented: the Item 2 evidence has a generation
  anchoring asymmetry (review minor M1). Windows must not treat the
  Item 2 asserts as closing any generation-anchoring question beyond
  the tip-triple invariance they actually assert.
- **Item 2 review minor M2 — unpreserved tamper probe.** Carried as
  documented: the Item 2 tamper probe was unpreserved (review minor
  M2) — the mirror tamper check was run and then the file restored,
  so the probe itself is not preserved evidence. The recommended
  native tamper run in §8 (R2c/R2d) is the preserved proof that is
  still owed.
- **Item 2 review minor M3 — mirror/native generation wording.**
  Carried as documented: the Item 2 report's mirror/native
  generation wording needs care (review minor M3) — Python mirror
  generation and native generation must not be conflated when the
  Item 2 results are quoted.
- **Item 1 review limitation I2 — anchor/delta Windows-interpretation
  note.** The 1199 anchor is NOT the acceptance criterion. Judge the
  Item 1 rerun by the PRINTED `lease_obs_utc` and `diff_lo`/`diff_hi`
  (Item 1 report §7.1): the 1199 anchor holds only for a Step 1 to
  Step 2 gap D ≲ 1995 ms; at D ≈ 1995–2000 ms the anchor flips to
  1767661200 and a prompt delta still passes; at the freshness edge
  (delta = 3000 ms) `diff` is exactly 2000 ms — a boundary pass, not
  a comfortable margin and not a refusal. Only a printed `diff >
  2000` (either bound), or a non-prompt `pair_to_confirm` pair,
  indicates a real problem — not the lease value 1199 vs 1200 by
  itself.
- **Item 1 review limitation I3 — native proof owed.** The Item 1
  fix is Linux-only evidence (fixture + instrumentation + Python
  mirrors) until the §8 Item 1 rerun returns. A Linux code read must
  never be reported as a native pass.

## 10. Status reasoning

Status stays `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING` because
the source is NOT genuinely complete while the following are
pending: Windows recompiles (0/0) and reruns of the affected gates
on THIS closure (clock_integration 97, controller 344, full matrix
3726), the Item 3 design-owner decision, the carried design
decisions C1–C3, and the standing gates C8. Items 1 and 2 are
code-plausible fixes with passing Python mirrors, and Item 3 is an
explicitly undetermined disposition — none of those is Windows or
MT5 proof, and none closes the round. `live_enabled` is false in
`round25-return-status.json`. No release certification is claimed:
certification still requires, at minimum, full pytest on the final
frozen source, native suites, real Observe of at least 2 full server
trading days plus 1 rollover plus 1 accepted setup, a real monitor
run, a real installer run, and (only with separate permission) a real
Telegram send — none of which ROUND25 provides.

## 11. Left out / could not do on Linux

- Native execution of any suite, including the 6 new Item 2 asserts
  and the Item 1 fixture fix (needs Windows/MT5): owed per §8, not
  claimed.
- Native tamper proof for Item 2 (c)/(d) (same reason): structural
  argument + Python mirror mutation check only.
- Per-operation latency measurement for Item 3 (needs the §7
  diagnostic build on Windows): the UNDETERMINED disposition stands.
- Nothing else in Task D was left out: counts (§1), targeted + full
  Python (§2–§3), scoped Ruff (§4), resolution matrix (§5),
  inventory freeze (§6), sqlite disclosure (§7), and the ROUND26
  handoff were all completed on this machine.
