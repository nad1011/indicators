# ROUND20 Task D — Whole-return review

- Role: ROUND20 Task D whole-return reviewer (single worker; no subagents spawned).
- Tree: `~/workspace/az03/d4f497c/` only (base `d4f497c`); older trees untouched.
- Base documents read in full: `CONTINUE-HERE-ROUND20.md`, `continuation/round20-baseline-note.md`,
  all Item 1–8 reports, reviews, and fix reports/notes, and `continuation/round19-windows-results.json`
  (schema `az03-round19-windows-review-v1`, source commit `9e73bf2825cf6ad4a5f741e7c646a65d8291d9e3`).
  Failure counts below are taken from that JSON, not from summaries.
- **All native cases are NOT RUN here** (no MT5 / MetaEditor / PowerShell / Wine / runner / private state
  on this Linux machine) and **compilation is unproven here**. Nothing in this review is Windows/MT5 proof,
  release certification, native acceptance, or real Observe evidence. No native case is marked passed.
- Hard rules kept: no push, no Live enablement, no production EA attach or AlgoTrading change, no migration
  commit (Observe-only), no real Telegram send, no real trade/SLTP, no trust-key action, no guard or bound
  loosened (258, 600/300/3000, 2000 ms agreement, `release_producer_unavailable` refusal, Tester-only
  EffectiveLive, 1 GiB / record / batch limits, USD1000/order risk budget, TP 2.25R, structural SL, liquidity
  BE, regional locks, daily 3%, floor 90000, buffer 200), no private bindings/journal/ledger/account/
  credential/key/binary/`.tmp` content in any file written, no earlier implementer/review report edited,
  latch semantics NOT ratified, no `gpt-6-astra` model selected or claimed.
- **Status decision: `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING` (RETAINED).** Reasoning in §7.
  Neither this status nor any earlier status means release-ready.

## 0. What ROUND20 changed, in one paragraph

ROUND20 implemented the ROUND19 Windows failure batch: producer candidate mode end-to-end (Item 1),
operating replay/restart (Item 2), controller startup/service/recovery (Item 3), strategy-guard
decomposition + instrumentation (Item 4), broker-days fixture repair (Item 5), contracts fixture
arithmetic repair (Item 6), timeout instrumentation (Item 7), and carried source/design closure
(Item 8). Items 1–3 each went through a FAIL review and a fix + FIX-ACCEPTED re-review; Items 4–8
are PASS WITH LIMITATIONS with no fix worker required (Item 4's required gaps closed by a narrow fix;
Item 5's minors non-blocking; Item 6's M1 closes at push-time diff; Item 7's I-1 carried as a user
decision; Item 8's 3 minors carried, including M-2). Candidate mode and its production wiring are
verified present in code (§7.1) — but presence is not acceptance: the corrected asserts and the new
flows have never run on Windows, and 11 lifecycle items, the strategy guard component, and the three
timeout causes remain undiagnosed.

## 1. Native selectors / counts — recomputed from code

### 1.1 Method (so the numbers can be re-derived)

- Literal count = occurrences of `AZAssert(` in a file after stripping block comments (`/* … */`) and
  `//` comments. This is the method prior reviews used. A plain `grep -c AZAssert` is the WRONG method
  here: it counts lines, not occurrences, and it counts comment mentions (e.g. `ClockIntegrationCases.mqh`
  header lines 9–10 mention AZAssert in prose; `ServiceRuntimeCases.mqh:381` and `StrategyCases.mqh:190`
  likewise). Line-based grep gives 98 / 176 / 14 for those files; the occurrence method gives the
  correct 96 / 175 / 27, matching every item report that stated them.
- Harness addition = 1 per suite run: `mt5/Experts/AZ03Harness.mq5:171` asserts `actual_native_version`
  first, and the summary `case_count` is `az_assertions`, which includes that version assert (Item 7
  counting reconciliation, confirmed by re-reading the harness).
- Loop-derived = registry − literal − harness. This is a derived residual, NOT an independently counted
  execution total: only a Windows run can prove executed counts for suites with loop-multiplied asserts.
  Suites whose file asserts are straight-line have loop-derived 0, and their registry values follow
  from literals + harness alone.
- `Assert.mqh`'s single `AZAssert(` occurrence is the function definition itself, not a case, and is
  excluded. `ControllerP4Diagnostics.mqh`'s AZAssert mention is comment-only (its header says the
  helpers "add zero native assertions") and is excluded by the stripping step.

### 1.2 Per-suite table (literal / harness / loop-derived / registry)

| Suite | Files (entry-reachable) | Literal | Harness | Loop-derived | Registry | Check |
|---|---|---|---|---|---|---|
| smoke | harness only | 0 | 1 | 0 | 1 | ✓ |
| smoke-red | harness only | 0 | 1 | 0 | 1 | ✓ (deliberate RED, not a failure) |
| contracts | ContractCases 42 + RawProofCodecCases 39 | 81 | 1 | 53 | 135 | ✓ unchanged by ROUND20 |
| feed | FeedCases | 71 | 1 | 0 | 72 | ✓ unchanged |
| h1 | H1Cases | 21 | 1 | 96 | 118 | ✓ unchanged |
| ifvg | IfvgCases | 33 | 1 | 219 | 253 | ✓ unchanged |
| strategy | StrategyCases | 27 | 1 | 560 | 588 | ✓ Item 4 +10 (executed-in-file 577 → 587, Item 4 note, +10 straight-line) |
| order_block | OrderBlockCases | 16 | 1 | 414 | 431 | ✓ unchanged |
| state | StateCases | 82 | 1 | 20 | 103 | ✓ unchanged |
| risk | RiskCases | 83 | 1 | 28 | 112 | ✓ unchanged |
| replay | ReplayCases | 12 | 1 | 0 | 13 | ✓ unchanged |
| execution | ExecutionCases (shared with execution_tester) | — | — | — | 234 | ✓ unchanged; see combined row |
| execution_tester | ExecutionCases (tester build path) | — | — | — | 64 | ✓ unchanged; see combined row |
| execution + execution_tester combined | ExecutionCases 132 | 132 | 2 | 164 | 298 | ✓ (132 + 2 + 164 = 298; the 234/64 split is runner-defined and not separable from literals) |
| controller | ControllerCases 188 + ClockMaintenanceCases 92 | 280 | 1 | 57 | 338 | ✓ Item 3 +4 straight-line (185→188, 91→92) |
| management | ManagementCases 65 + ManagementExpectedVectors 17 | 82 | 1 | 320 | 403 | ✓ unchanged |
| services | ServiceCases 29 + ServiceDeliveryCases 69 + ServiceOptionalDeliveryCases 52 + ServiceRuntimeCases 175 | 325 | 1 | 46 | 372 | ✓ Item 1 +11, Item 2 fix +4 (runtime 160→171→175) |
| migration | MigrationCases | 32 | 1 | 0 | 33 | ✓ unchanged |
| observe | ObserveCases | 45 | 1 | 6 | 52 | ✓ unchanged |
| broker_sessions | BrokerSessionsCases 34 + BrokerSessionsDriverCases 99 | 133 | 1 | 0 | 134 | ✓ Item 5 +1 (driver 98→99) |
| clock_provisioning | ClockProvisioningCases | 80 | 1 | 0 | 81 | ✓ unchanged |
| clock_producer | ClockProducerCases | 84 | 1 | 0 | 85 | ✓ unchanged |
| clock_integration | ClockIntegrationCases | 96 | 1 | 0 | 97 | ✓ Item 1 +3, Item 2 +9, Item 8 +1 (literals 83→86→95→96); Item 2 fix corrected the registry off-by-one (95→96) |
| **TOTAL** | | **1715** | **22** | **1983** | **3720** | ✓ 1715 + 22 + 1983 = 3720 |

### 1.3 Total-chain reconciliation (no mismatch found)

ROUND19 registry 3677 → Item 1: services +11, integration +3 = 3691 → Item 2: integration +9 literals
but registry +8 (the off-by-one the Item 2 review caught) and services +0 = 3699 → Item 2 fix: integration
registry +1 (95→96) and services +4 = 3704 → Item 3: controller +4 = 3708 → Item 4: strategy +10 = 3718
→ Item 5: broker_sessions +1 = 3719 → Item 6: +0 = 3719 → Item 7: +0 = 3719 → Item 8: integration +1 =
**3720**. Every per-suite figure in the task brief (contracts 135, broker_sessions 134, strategy 588,
controller 338, clock_integration 97, services 372, clock_producer 85, clock_provisioning 81) matches
`mt5/Tests/AZ03/suites.json` exactly, and the registry sum recomputes to 3720. **No per-suite correction
is needed. 3720 remains a PREDICTION, not a completed/accepted total** — no suite on this changed closure
has an observed count, and the ROUND19 observed counts (19 suites, 2930 cases) belong to the old closure
and are not inherited.

### 1.4 What the counts do NOT prove

- For loop suites (contracts, h1, ifvg, strategy, order_block, state, risk, execution, controller,
  management, services, observe), the loop-derived residual is arithmetic, not observation. If a loop
  bound or fixture changed, the residual moves without any literal changing; only the Windows observed
  count settles it. This is why the Windows proof-revalidation step must compare observed vs registry
  per suite on the FINAL build, not trust this table.
- The ROUND19 journal reading for the three timeout suites (Item 7 reconciliation, version-inclusive):
  clock_producer 33 = version + 32 file asserts (52 file asserts remain); clock_integration 72 = version +
  71 file asserts (24 file asserts remain after the last logged one); strategy 486 = version + 464 fixture
  asserts + 21 guard-loop asserts. These readings are carried, not re-derived, from the Item 7 report/review.

## 2. Python — targeted + full, with exact commands and classification

### 2.1 Environment notes (read before the numbers)

- `/tmp` is a 512 MB tmpfs and was **100% full at task start** (stale `pytest-of-root` scratch from
  prior rounds' runs). A first full-suite attempt against `/tmp` would have repeated the known spurious
  `No space left on device` failure. All Task D runs therefore used `TMPDIR=~/workspace/az03/taskd-tmp`
  (outside the tree) and `PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider`, so no `__pycache__`,
  `.pytest_cache`, or `.ruff_cache` was left in the tree by these runs (one `.ruff_cache/` created by the
  Ruff run was removed afterwards; the tree hash in §8 was computed after that removal).
- System Python is 3.12.3 with pytest 9.2.0. The full suite cannot collect under system Python (see §2.3),
  so a venv was created at `~/workspace/az03/taskd-tmp/venv` (outside the tree) with pytest + backtesting
  + python-dotenv + cryptography + plotly installed. The venv is scratch, not a deliverable, and is removed
  with the scratch directory at the end of this task; its only purpose was to let collection proceed.
- Windows ROUND19 full Python (2988 passed / 22 skipped / 0 failed) is a different interpreter, dependency
  set, closure, and machine. **Do not compare Linux numbers to it as pass/fail parity.** The Windows
  full-Python re-run on the FINAL build remains owed regardless of anything below.

### 2.2 Targeted run — every Python file changed in ROUND20 + adjacent mirrors

Exact command (from the tree root):

```
cd ~/workspace/az03/d4f497c && TMPDIR=~/workspace/az03/taskd-tmp PYTHONDONTWRITEBYTECODE=1 \
PYTHONPATH=src:tests python3 -m pytest -q -p no:cacheprovider \
tests/test_az03_native_round20_item1.py tests/test_az03_native_clock_adoption.py \
tests/test_az03_native_clock_producer.py tests/test_az03_native_clock_producer_extra.py \
tests/test_az03_native_service_contracts.py tests/test_az03_native_controller_recovery_p2p4.py \
tests/test_az03_native_broker_driver.py tests/test_az03_native_broker_sessions.py \
tests/test_az03_native_round20_item8.py tests/test_az03_native_sectionC.py \
tests/test_az03_native_round18_item3.py tests/test_az03_native_certificate.py \
tests/test_az03_native_strategy.py tests/test_az03_raw_v2_codec.py
```

Result: **354 passed, 4 failed, 1 skipped, 2 errors** (11.82 s). Per-file counts, each re-run
individually and summing exactly to the combined run:

| File | Result |
|---|---|
| test_az03_native_round20_item1.py | 16 passed (13 original + 3 fix-proof tests — matches the Item 1 fix claim) |
| test_az03_native_clock_adoption.py | 41 passed (matches Item 2) |
| test_az03_native_clock_producer.py + _extra.py | 32 + 4 = 36 passed (matches Item 2) |
| test_az03_native_service_contracts.py | 45 passed, 3 failed (environmental, see below) |
| test_az03_native_controller_recovery_p2p4.py | 3 passed |
| test_az03_native_broker_driver.py | 61 passed (matches Item 5) |
| test_az03_native_broker_sessions.py | 22 passed, 1 failed (environmental) |
| test_az03_native_round20_item8.py | 4 passed (matches Item 8) |
| test_az03_native_sectionC.py | 28 passed |
| test_az03_native_round18_item3.py | 10 passed |
| test_az03_native_certificate.py | 61 passed (matches Items 4/7) |
| test_az03_native_strategy.py | 1 skipped, 2 errors (environmental) |
| test_az03_raw_v2_codec.py | 27 passed (matches Item 6) |

Every focused claim made by Items 1–8 reproduces exactly in this review's run, including Item 8's
8-file focused run (180 passed + the same 3 service_contracts failures).

Classification of the targeted 4 failures + 2 errors — **all environmental, 0 genuine**:

- `test_provisioner_writes_native_plaintext_with_owner_only_acl` and both
  `test_provisioner_rejects_invalid_input_without_changing_existing_state` parameters
  (service_contracts, 3): `FileNotFoundError: 'powershell'` — the provisioner test shells out to the
  Windows-only `powershell` binary, absent on Linux. Re-verified by direct re-run. No ROUND20 file is on
  that path (the Item 3/8 mirror edits do not touch the provisioner).
- `test_certify_observe_passed_broker_absent_is_pending_with_valid_manifest` (broker_sessions, 1):
  asserts `.tmp/az03-native-reference-final/manifest.json` exists; that `.tmp` path was excluded by
  design when this tree was constructed (baseline note §2/§4). No ROUND20 file creates, deletes, or
  reads that path.
- Strategy 2 errors: fixture-setup `FileNotFoundError` for the same missing `.tmp` manifest, before any
  changed code runs (same cause as recorded by the Item 4 and Item 7 reports).
- The 1 skip is the expected opt-in private DEMO native gate (`AZ03_NATIVE_INTEGRATION != 1`).

**No genuine failure in the targeted run touches ROUND20-changed code.** That statement covers the
targeted scope only; the full run below does contain genuine failures (§2.4).

### 2.3 Full run, system Python — environmentally blocked at collection

Exact command: same environment as §2.2 but `python3 -m pytest -q -p no:cacheprovider --tb=line -ra`
over the whole `tests/` tree.

Result: **collection INTERRUPTED: 161 errors, 3 skipped, 0 tests run (22.47 s).**
Cause breakdown from the collection output: **158 × `ModuleNotFoundError: No module named 'backtesting'`**
(the legacy `test_h1_m5_*` chain imports `indicators.strategies`, which imports `backtesting`) and
**3 × `ModuleNotFoundError: No module named 'dotenv'`**. This is the same environmental pattern prior
rounds recorded. It is not a code result and must not be quoted as a pass or a fail.

### 2.4 Full run, venv — 108 failed / 2863 passed / 36 skipped / 22 errors

Exact command:

```
cd ~/workspace/az03/d4f497c && TMPDIR=~/workspace/az03/taskd-tmp PYTHONDONTWRITEBYTECODE=1 \
PYTHONPATH=src:tests ~/workspace/az03/taskd-tmp/venv/bin/python -m pytest -q -p no:cacheprovider \
--tb=line -ra
```

Result: **108 failed, 2863 passed, 36 skipped, 22 errors in 94.05 s.** Classification of EVERY
failure/error (each failure's cause was checked individually or by per-file re-run, not assumed):

**GENUINE — 4 failures (Critical finding F-TD1, §6).** All four are stale Python count pins that
ROUND20 never updated after changing the registry/literals. The registry values are confirmed correct
by §1, so these are test staleness, not native-count errors — but they are genuine failures of this
closure's Python suite, they were caused by ROUND20 changes, and no ROUND20 item's focused run
included these files, which is why they survived to Task D:

| Test | Pinned value | Current truth | Cause |
|---|---|---|---|
| service_s2 `test_services_suite_count_reflects_new_native_assertions` | `(145 + 160) == 305`, services == 357 | runtime literals 175 → base+runtime 320, services 372 | +11 Item 1, +4 Item 2 fix |
| service_s3 `test_native_s3_runtime_sources_and_suite_arithmetic` | `runtime.count("AZAssert(") == 160` | 175 | same |
| activation `test_native_activation_case_count_matches_suites_json` | controller `== 334` (comment formula: 185 literals → 334) | 338 | +4 Item 3 (ControllerCases 185→188, Maintenance 91→92) |
| controller_p4_diag `test_p4_diagnostic_only_leaves_suites_json_unchanged` | controller `== 334`, total `== 3677` | 338, 3720 | Item 3 + Items 1/2/4/5/8 |

ROUND21 fix (test-only, no registry or guard change): s2 — 305→320 and 357→372 with comment update;
s3 — 160→175 with comment update; activation — 334→338 with the formula comment recomputed
(333 executed-in-file + 4 new straight-line asserts = 337, +1 harness = 338); p4_diag — 334→338 and
3677→3720. Until those land, no full-Python pass claim may be made for this closure.

**ENVIRONMENTAL — 104 failures + 22 errors.** Root causes, each named:

- Missing `.tmp/az03-native-reference-final/manifest.json` (excluded by construction; the tests'
  REFERENCE path points at it): 76 failures — observe 17, migration_strict 37, migration_native 8,
  migration 1, stage3_identity 2, stage4_signed_review 4, order_block 2, h1 2, ifvg 1, contracts 1
  (via the `az03_native_contract_vectors.py` subprocess, itself failing on the same missing manifest),
  broker_sessions 1 — plus all 22 errors: installer 12, migration_receipt 8, strategy 2, all at fixture
  setup on the same missing path. Total 98. No ROUND20 file is on these paths; migration/observe/
  installer production code was not changed in ROUND20.
- Missing `powershell` binary (Windows-only): 11 failures — service_contracts 3 (same as targeted),
  runner 7, execution 1 (`test_execution_tester_requires_explicit_capability_before_launch`).
- Windows-only `ctypes.windll`: 1 failure — telegram `test_windows_protect_roundtrip_keeps_plaintext_out_of_disk`.
- Missing `MetaTrader5` module: 1 failure — recent_minute_acquisition.
- Missing `cross_asset_sources` module: 15 failures — all of test_cross_asset_strategy_transfer.py
  (single shared import cause; no ROUND20 item touches cross-asset transfer).

Arithmetic check: 4 genuine + 104 environmental = 108 failed ✓; 22 errors all manifest-related ✓.

**Skipped — 36**, all opt-in or Windows-only gates (per the `-ra` listing: 7 actual-Windows-installer,
6 missing `playwright`, replay-integration and DEMO native gates, guarded private-fixture gates, and
similar). None is a ROUND20 regression. Note the skip total differs from Windows ROUND19's 22 because
the interpreter, dependency set, and closure differ; that difference alone proves nothing about code.

**What the full run does and does not establish.** It establishes: (a) the targeted ROUND20 Python
surface passes except for known environmental causes; (b) the closure's full Python suite currently
fails on exactly 4 stale pins, fixable test-only in ROUND21; (c) everything else that fails on Linux
fails for missing Windows tooling, the excluded `.tmp` reference, or missing optional modules. It does
NOT establish a Windows full-Python pass, and it does NOT substitute for the Windows re-run.

## 3. Ruff — scoped to every Python file changed in ROUND20

Exact command (from the tree root; ruff 0.17.3 via `python3 -m ruff`):

```
python3 -m ruff check src/az03_native/clock_producer.py src/az03_native/clock_adoption.py \
src/az03_native/service_contracts.py tests/test_az03_native_round20_item1.py \
tests/test_az03_native_clock_adoption.py tests/test_az03_native_service_contracts.py \
tests/test_az03_native_controller_recovery_p2p4.py tests/test_az03_native_broker_driver.py \
tests/test_az03_native_round20_item8.py
```

Result: **All checks passed!** (No Python file was changed by Items 4, 6, or 7, so those items have no
touched-file Ruff scope; their sanity-check runs are recorded in their own reports.)

## 4. Disposition for EVERY ROUND19 Windows failure — complete table

Source: `round19-windows-results.json` registry matrix (verified entry by entry against the baseline
note's inventory). Vocabulary is exactly one of: **FIXED in code** (item + evidence), **FIXED in
fixture** (item + evidence), **DIAGNOSTIC-CARRY** (item + exact diagnostics Windows must return),
**OPEN** (owner + exact question/evidence owed). No failure is left without a row; no row claims a fix
without pointing at the change. "FIXED" here always means fixed in code/fixture with a traced mechanism
and (where meaningful) a regression assert — it never means proven on Windows, because no native case
on this closure has run. Smoke-red's deliberate `actual_native_version` failure is excluded from this
table (expected RED, independently verified in ROUND19); it is not an unexpected failure.

### 4.1 Controller — 36 (25 FIXED in code, 11 OPEN)

FIXED in code by Item 3 F1 (Timer non-operating floor commit, `Controller.mqh` non-operating branch;
new commit when `staged.sequence > accepted.service_sequence`, mirroring the operating path; discriminated
by the new asserts `round20_item3_newer_service_digest_tracks_newest_frame` and
`round20_item3_extension_service_digest_persists_across_restart`):

| # | Assert | Disposition |
|---|---|---|
| C1–C9 | `fresh_calendar_independent_clock_capability_0` … `_8` | FIXED in code (Item 3 F1) — committed sequence must now advance 1…9; capability still refused except the good frame. Windows must confirm each committed sequence/digest and `ready.clock.id` (0 for refused, > 0 for good). |
| C10–C18 | `valid_service_acceptance_is_durable_before_capability`, `corrupt_service_cannot_reset_or_advance_accepted_floor`, `different_body_same_sequence_rejected_without_floor_reset`, `future_service_does_not_poison_sequence_floor`, `lower_service_sequence_rejected_after_invalid_payload`, `valid_newer_service_recovers_without_reset`, `persisted_service_floor_rejects_replay_after_restart`, `restart_newer_service_preserves_clock_acquisition_expiry`, `confirmed_configuration_transition_opens_explicit_new_sequence_scope` | FIXED in code (Item 3 F1) — floor 10/11/12 commit and persistence now exist to be preserved/refused/recovered. Windows must confirm floor + digest per assert. |
| C30–C32 | `clock_extension_preserves_collection_and_service_floor`, `clock_extension_requires_matching_newer_service`, `clock_extension_literal_restart_without_send` | FIXED in code (Item 3 F1) — extension sequences 7/8 commit and persist with 0 sends after restart. |

FIXED in code by Item 3 F2/F3 + Item 3 C1 fix (recovery path: F2a retained-lineage Timer adoption,
F2b installed-lineage deduplication, F3 observation-at-quote margin inside the 2000 ms agreement gate,
C1 confirmed-flip on the local proposal copy at `Controller.mqh:661` before
`AZClockRecoveryStageWithCheckpoint`; Python mirror aligned, Item 3 fix review FIX-ACCEPTED):

| # | Assert | Disposition |
|---|---|---|
| C33 | `clock_recovery_timer_accepts_operating_frame` | FIXED in code (Items 3 F2a+F3) — Timer adoption against the retained authorized lineage, quote-only head at sequence 1. Windows must confirm Timer acceptance (sequence 1); attribution to F2a is unproven (Item 3 review I1) — if it still fails, diagnose from the Item 2 replay prints, not from F2a. |
| C34 | `clock_recovery_confirm_success` | FIXED in code (Items 3 F2a+F2b+F3+C1) — pinned by `round20_item3_recovery_checkpoint_lineages_committed` (tip exactly `[policy-1, policy-2]`, `tip2.policy.confirmed`). Windows must confirm success + tip + export content (§4.6). A pre-C1 build cannot pass this at all. |
| C35 | `clock_recovery_confirm_stale_refused_without_mutation` | FIXED in code (Items 3 F2+F3+C1) — stale branch unchanged, refuses `operating_quote_stale` before trailer/commit; pre-fix it failed only via C1 poisoning. Windows must confirm code + BOTH state-digest equality AND journal sequence/record-digest unchanged before/after (Item 3 review I4 / fix §4). |
| C36 | `clock_recovery_pending_order_refused_without_mutation` | FIXED in code (Items 3 F2+F3+C1) — pending branch unchanged, refuses `clock_recovery_guard` before staging. Windows must confirm code + BOTH digest checks as for C35. |

OPEN — lifecycle 11 (Item 3 §5, strengthened by the Item 3 fix M1 evidence; no product defect provable
from code + names alone; owner: Windows lane first for per-assert evidence, then controller owner for
any defect the log identifies). Windows must return, per assert, the failing conjunct and the error code,
with priority on the narrowed ask: the first-loop-Tick Step error code (the `pass=0` / "Task13 first
startup failure" print; `p4_summaries` localization `tick_calls = 2, timer_calls = 0, max_feed_work = 0`
places the break in the first iteration's Tick) plus the idle failing conjunct if it still fails.
Do not re-litigate the P4 management phases (they pass in both orders):

| # | Assert | Owner + question/evidence owed |
|---|---|---|
| C19 | `startup_history_recovers_without_entry` | Windows lane → controller owner: failing conjunct + error code + first-Tick Step error code. |
| C20 | `interleaved_startup_respects_feed_and_publication_work_caps` | Same. The 8-step Drive cap × 26 iterations = 208 ≥ 200 pending bars traces as internally consistent in code; the "26 × 8 = 208" arithmetic alone localizes nothing (Item 3 fix M1). |
| C21 | `empty_rates_recover_without_state_deletion` | Same; depends on an unpoisoned controller and Apply passing its poison/owner/snapshot checks. |
| C22 | `freshly_closed_setup_processed_once_in_observe` | Same (cascade hypothesis; no independent defect provable from here). |
| C23 | `daily_baseline_missing_blocks_entry_only` | Same; the F1 daily-check Timer commit is lifecycle-neutral. The daily `eligible_be_allowed = false` identifies the `az_controller_be` conjunct (Item 3 fix M1). |
| C24 | `native_pause_confirmation` | Same. |
| C25 | `pause_preserves_effective_live_management` | Same. |
| C26 | `native_observe_confirmation` | Same. |
| C27 | `idle_volatile_health_advances_without_overwriting_committed_feed` | Same; most likely failing conjunct is `current_component` (poisoned Drives return before `Status("account", …)`), with the feed-epoch conjunct ruled out by the passed journal-sequence assert (Item 3 fix M1). |
| C28 | `controller_literal_disk_restart` | Same; restart mechanics (journal/control/feed-cursor restore) trace as consistent in code. Poison → poisoned Shutdown skipping owner release (`Controller.mqh:1217`, release only `if (!m_poisoned)`) → restart-init contention is the stated cascade mechanism to test, not a proven defect. |
| C29 | `controller_controls_and_feed_cursor_recovered` | Same. |

Note on numbering: C28–C29 are the OPEN restart rows and C30–C32 are the FIXED extension rows; the
table covers all 36 names exactly once (9 calendar + 9 service + 3 startup + 6 Observe/Pause + 2 restart
OPEN + 3 extension + 4 recovery = 36).

### 4.2 Services — 2 (FIXED in fixture)

| Assert | Disposition |
|---|---|
| `round18_restart_producer_restored_without_lease` | FIXED in fixture (Item 2 D3) — per-request helper stream restores via `ConfigureProducer`: `ProducerConfigured()` true, no lease, gap true, journal-unverified false. No cursor gate loosened. Windows must confirm both asserts on the changed closure; the D3 asserts pin the per-request path only (see §4.6 on the legacy path). |
| `round18_restart_producer_coverage_preserved` | FIXED in fixture (Item 2 D3) — same helper: restored coverage rows == retained rows (1). |

### 4.3 Contracts — 2 (FIXED in fixture)

| Assert | Disposition |
|---|---|
| `raw_v2_final_path_limit` | FIXED in fixture (Item 6) — fill 169 → 168: home `C:/` + 168 + `/` = 172 units, + 86 artifact suffix = 258, exactly at the unchanged production bound. Windows must confirm it now accepts. |
| `raw_v2_utf16_path_limit` | FIXED in fixture (Item 6) — supplementary-character fill 167 → 166: home likewise 172 units (surrogate pair counts 2), + 86 = 258. Windows must confirm it now accepts. The `_plus_one` negatives (173-unit homes, 259) must still refuse; the production 258 limit was not changed. |

### 4.4 Broker sessions — 2 (FIXED in fixture, old names superseded)

Root cause (Item 5, review-confirmed): the lane provisions nine Wednesday sessions of each kind, and the
product bound refuses any day with a 9th session (never truncates) — so Wednesday finalization cannot
succeed in this lane, and the old asserts demanded the impossible without any DST/calendar defect.
The fix shifts Fixture H to Monday/Tuesday and retains Wednesday as a bound-refusal case:

| Old ROUND19 assert | Disposition |
|---|---|
| `g3_wednesday_finalized` | FIXED in fixture (Item 5) — superseded by `g3_tuesday_finalized` (Tuesday finalization + Tuesday record) plus the new `g3_wednesday_finalize_still_bound_refused` (Thursday Pump refuses Wednesday finalization, `Sequence()==2`, `ActiveDay()==wednesday`). Windows must confirm the new names pass; the old names no longer exist and must not be expected in the new journal. |
| `g3_wednesday_quote_counted_for_wednesday_only` | FIXED in fixture (Item 5) — superseded by `g3_tuesday_quote_counted_for_tuesday_only` (same shape, shifted dates). Windows must confirm it passes. |

Item 5 review M1 (optional, non-blocking, carried): the new refusal assert at
`BrokerSessionsDriverCases.mqh:311` does not check the `"trade index=8 present"` diagnostic conjunct
that Fixture A `:99` checks. It may be added only when Fixture H is next touched, after confirming H's
Diagnostics text contains the string — not blind, lest a passing native assert break on Windows.

### 4.5 Clock integration — 9 (4 FIXED in code, 5 FIXED in fixture)

Item 2 diagnosis, review-confirmed: replay-chain termination, NOT manifest verification — a product
defect in `CAZClockReplayCursor::Advance` (the `if(!m_has_verified) BeginScratch(head);` scratch-reset
on every unverified call, which cleared the walk and read only the last batch, so multi-batch walks
never reached the first batch), plus two independent fixture defects (stale-challenge frames; unreplayable
legacy stream).

| Assert | Disposition |
|---|---|
| `sectionB_timer_first_call_pending_not_adopted` | FIXED in code (Item 2 D1) — later calls now progress to READY. Residual: the exact failing conjunct on Windows (`timer_ok` vs status/reason) was undetermined from the journal; the re-run must confirm all conjuncts, since a `timer_ok` failure would be a separate Drive issue, not adoption. |
| `timer_replays_producer_frame` | FIXED in code (Item 2 D1) — 3-batch frame adopts in exactly 5 Timer calls (walk 3 + fold 3, last walk call also folds), inside the 50-call loop; pinned by `round20_item2_advance_scratch_multibatch_reaches_ready_in_five_calls`. |
| `repeat_frame_idempotent` | FIXED in code (Item 2 D1) — repeat adoption idempotent via RefreshService → phase-1 READY → no commit, sequence/digest unchanged. |
| `sectionB_cursor_sliced_to_ready_exact` | FIXED in code (Item 2 D1) — fresh-cursor `Advance` loop over the 300-step coalesced stream now terminates (walk + fold, ~606 calls) instead of spinning the 100000-iteration guard; this also removes the suite-timeout mechanism for this assert. |
| `restart_requires_new_pair_and_preserves_mapping` | FIXED in fixture (Item 2 D2 redesign) — name/meaning kept; now true via the renewal pair (stale frame refused, sequence/digest preserved through the refusal). |
| `sectionB_restart_bounded_calls_service_ready` | FIXED in fixture (Item 2 D2) — ready via the new-pair frame in ~10 bounded calls (phase 1: 5, phase 2: 5); assert strengthened with sequence == 2 and digest equality. |
| `sectionB_timer_marker_change_at_commit_refused` | FIXED in fixture (Item 2 D2) — marker frame rebuilt from a second renewal pair (pair-only, sequence 3); mid-replay marker swap now reaches the commit-time recheck and refuses with `operating_runtime_marker`, sequence stays 2. |
| `sectionB_timer_marker_restored_adopts` | FIXED in fixture (Item 2 D2 + Item 2 fix I3 pacing) — restored adoption via a paced loop (50 ms/iteration only while status is NOT `waiting`, so settling spans the 1000 ms service throttle exactly as before, then stepping calls run CPU-only); same 50-call bound, same sequence-3/frame-3 target; 3000 ms freshness budget untouched. Windows must confirm the commit offset (the de-fragilized loop's commit near produced+1150–1200 is plausible from code, not proven). |
| `checkpoint_commit_before_feed_watermark` | FIXED in fixture (Item 2 D2) — comparison target updated frame1 → frame3 (the last adopted frame); comparing against frame1 would now fail because the trailer holds the frame3 checkpoint. Assert name kept; meaning change stated in the Item 2 report. |

### 4.6 Strategy — 4 (DIAGNOSTIC-CARRY, not fixed)

Item 4 diagnosis, review-sharpened: variants 5/6 are the only guard variants seeded to bar 17 (fixture 8,
`opening_whole_pivot_leg`, full state consumed) with an empty retry `supplied` array; their corruption
mechanisms are identical to passing variants 3 (1e20) and 2 (+3600 s), so what distinguishes 5/6 is the
seeded state, not the corruption. Rollback passed for 5/6 (per-variant order rejected → rollback →
valid_retry, and rollback is absent from the failed list), so the original rejected failure is a
`loaded` failure — and elimination narrows the conditional first suspect to clean Restore, WITH the
determinism paradox: deterministic identical Restores cannot differ, so at least one premise about the
original loop (formulas / object lifetimes / reuse across variants — the original code is not present
in this tree to diff) or one runtime mechanism is not as modeled. Item 4 therefore correctly claims no
component as proven.

| Assert | Disposition |
|---|---|
| `strategy_bad_step_rejected_5`, `strategy_bad_step_valid_retry_5`, `strategy_bad_step_rejected_6`, `strategy_bad_step_valid_retry_6` | DIAGNOSTIC-CARRY (Item 4 + Item 4 fix). The 10 new isolated asserts (`round20_item4_isolated_*_5/6`: bad_rejected, bad_rollback, retry_step, retry_step_equal, retry_state_equal per variant) decompose the component without changing any requirement, and the Item 4 fix closed the I-2 gap: `good_target_error` / `good_clean_error` now flow to the `strategy_guard_diag` Print AND the `steps[]` JSON (previously captured but dropped). Windows must return, per variant: the full `strategy_guard_diag` (ready, target_restored, clean_restored, bad_ok, bad sizes, bad_error, good_target, good_clean, step_equal, state_equal, seed_index, AND the new good error codes) + the isolated-retry Print/JSON + the `item4_isolated` diagnostics. Reading order (Item 4 fix §2, review I-1): confirm `clean_restore` for 5/6 FIRST, with the determinism caveat — if Windows returns `clean_restore=true`, the elimination's premises fail and the component must be re-derived from the full new diagnostic set, not quoted as "clean Restore". Do not send the Windows lane looking at bad-Step/Step code first while the sharpest hypothesis is unstated. Owner: Windows lane for the diagnostics, then strategy owner for the component. |

### 4.7 Timeout causes — 3 (DIAGNOSTIC-CARRY, not fixed)

No timeout or production bound was loosened on Windows in ROUND19, and none is loosened here. Item 7
proved all three suites FINITE in step count (producer: 52 file asserts remain after the last logged
one, `Begin` ≤ 2B+1 ≤ 29 `BeginStep` calls for 14 retained records; integration: 24 file asserts remain
after file assert 71, Section B block finished — it is NOT the timeout site; strategy: corrected Step
bound ≤ 844) but wall time is unpredictable from code (notably the ~22 s Tick2 callbacks in P4 and the
separate 906.571 ms controller summary metric, which does NOT bound those paths). Item 7 added
print-only instrumentation (`AZ03 item7 stage=…` prints with elapsed_ms, counts, sequences) to all three
suites and the Item 2 replay stage-tag diagnostics (`advance_manifest` / `advance_chain_end` /
`timer_advance_error phase=`) to the Timer path.

| Suite (ROUND19 partial journal) | Disposition |
|---|---|
| clock_producer — TIMEOUT_NO_SUMMARY, 33 assertions / 0 failures, timeout immediately after `clockprod_proves_coverage_advance`, next block a second writer's Configure/Begin | DIAGNOSTIC-CARRY (Item 7). Do NOT infer deadlock from the last print. Windows must return every `AZ03 item7` print (especially `producer_restart_begin`, `producer_restart_begin_done`, `producer_restart_commit_done`, `producer_beginstep_calls`, `producer_cases_complete`), the last logged assert, runner wall time, and tester-process state (including the script's post-run metatester check outcome), plus confirmation of which runner/timeout actually applied in ROUND19. |
| clock_integration — TIMEOUT_NO_SUMMARY, 72 assertions / 9 failures (all 9 dispositioned in §4.5) | DIAGNOSTIC-CARRY (Item 7 + Item 2). The 9 failures are fixed as in §4.5, but the timeout itself is a separate cause: execution reached file assert 71, so the timeout site is in the remaining 24 file asserts (bar/latebar/coalesce sections), not Section B. Windows must return every `AZ03 item7` print + every `AZ03 replay diagnostic` stage tag (manifest vs chain-end vs phase-0/1/2) + last logged assert + runner wall time + tester-process state. If `operating_head_digest` reappears after the Item 2 fix, treat it as a new defect and read the stage tag first (manifest mismatch vs chain-end mismatch vs outside-`Advance` origin). |
| strategy — TIMEOUT_NO_SUMMARY, 486 assertions / 4 failures (all 4 dispositioned in §4.6) | DIAGNOSTIC-CARRY (Item 7 + Item 4). Windows must return every `AZ03 item7` print + the Item 4/§4.6 guard diagnostics + runner wall time + tester-process state, and must answer the Item 4 fix §3.3 owed list as extended: runner timeout value's configuration source and owner, cross-suite correlation (all three suites timed out — global-runner-limit vs strategy-specific slowness), whether a longer-timeout rerun is part of the decision, and a fallback if the journal carries no per-assert timestamps (runner log timestamps). |

**Rerun authorization (Item 7 review I-1, carried as a user decision — the Windows lane cannot
authorize this on its own):** the tracked script `test_az03_mql5.ps1` offers NO general timeout
parameter for these three suites (only `ReplayTimeoutSeconds`, applied to replay alone; the dispatch
hardcodes the 55 s default for the others). The 600 s diagnostic rerun therefore requires either (a)
user go-ahead for a temporary tracked-script timeout change (reverted after the diagnostic, or converted
to a permanent change only on Item 7 §5.2 evidence), or (b) explicit user approval of an untracked
invocation — noting the ROUND20 handoff's warning that ignored local scripts do not replace the tracked
guarded runner. No permanent timeout change is made or recommended by this review.

### 4.8 Disposition totals

- Rows: 55 failed assert names + 3 timeout causes = **58 rows** (controller 36 + services 2 + contracts 2
  + broker_sessions 2 + strategy 4 + clock_integration 9 + 3 timeouts).
- FIXED in code: **29** (controller 25 + integration D1 4).
- FIXED in fixture: **11** (services 2 + contracts 2 + broker_sessions 2 + integration D2 5).
- DIAGNOSTIC-CARRY: **7** (strategy guards 4 + 3 timeouts).
- OPEN: **11** (controller lifecycle).
- 29 + 11 + 7 + 11 = 58 ✓. No row claims Windows proof; every FIXED row names its Windows confirmation.

## 5. Changed-file inventory (ROUND20) + scope spot-checks

### 5.1 Inventory by item (source, test, registry, docs)

| Item | Files changed (this item's own work; shared files accumulate across items) |
|---|---|
| Item 1 (candidate mode) | Production: `mt5/Include/AZ03/Services/Loop.mqh` (candidate producer/writer/store members, `VerifyCandidateLinkage`, `ConfigureCandidateProducer`, `BuildCandidateResult`, `CandidateProducerStep`, `CandidateWorkDue`, Step candidate branch), `mt5/Include/AZ03/Services/ClockProducer.mqh` (`AbortPair`, operating path untouched). Tests: `mt5/Tests/AZ03/ServiceRuntimeCases.mqh` (11 new asserts + live fakes), `mt5/Tests/AZ03/ClockIntegrationCases.mqh` (3 new asserts, Loop→Confirm block). Registry: services 357→368, integration 84→87. Python mirrors: `src/az03_native/clock_producer.py` (candidate flag, poll/renewal refusals), `src/az03_native/clock_adoption.py` (`produce_candidate_result` + docstring). New test: `tests/test_az03_native_round20_item1.py` (13 tests). |
| Item 1 fix (C1 + I1–I3 + minors) | `mt5/Tests/AZ03/ServiceRuntimeCases.mqh` ONLY in native (three `!s2` conjunct deletions, lines 450/466/482). Python: `clock_producer.py` (I3 candidate re-pair exemption), `clock_adoption.py` (I1 service_instance check, I2 clockmap check, M4 ordering), `tests/test_az03_native_round20_item1.py` (helper parameters + 3 new proof tests → 16). NO production file touched (verified: Loop.mqh/ClockProducer.mqh mtimes predate the fix window; Step's three return sites still all `return true`). |
| Item 2 (replay/restart) | Production: `mt5/Include/AZ03/OperatingClock.mqh` (D1 `Advance` guard: `BeginScratch` only on fresh/new target). Tests: `ClockIntegrationCases.mqh` (9 new asserts, restart/marker rework, 5 changed-same-count), `ServiceRuntimeCases.mqh` (D3 helper only, no assert change). Registry: integration 87→95 (off-by-one, see fix), services unchanged. Python test: `tests/test_az03_native_clock_adoption.py` (new scratch-resume regression test). |
| Item 2 fix (FAIL closure) | Registry: integration 95→96, services 368→372, total 3699→3704. Production diagnostics (print-only, no gate/error/return/state change): `OperatingClock.mqh` (2 `AZ03 replay diagnostic` prints: `advance_manifest`, `advance_chain_end`) + `Controller.mqh` (1 print: `timer_advance_error phase=` with `replay_phase_before` capture). Tests: `ClockIntegrationCases.mqh` (restored-loop pacing only; literal still 95), `ServiceRuntimeCases.mqh` (I2 legacy helper + 4 new asserts, 171→175). Python test: `clock_adoption` (M3 exact-4 assertion + docstring only; no mirror code change). D1/D2/D3 logic NOT reworked. |
| Item 3 (controller) | Production: `Controller.mqh` (F1 Timer floor commit; F2a retained-lineage adoption; F3 margin), `OperatingClock.mqh` (`AZClockRecoveryStageWithCheckpoint` F2b lineage handling; Item 2's `Advance` fix untouched). Tests: `ControllerCases.mqh` (+3 asserts), `ClockMaintenanceCases.mqh` (+1 assert). Registry: controller 334→338, total 3704→3708. Python: `src/az03_native/service_contracts.py` (F2b alignment), `tests/test_az03_native_service_contracts.py`, `tests/test_az03_native_controller_recovery_p2p4.py`. Item 1 files NOT touched. |
| Item 3 fix (C1 + I2 + findings) | `Controller.mqh` ONLY in native (C1 flip + comment, `:648–661`; authorization flip `:592` unchanged). Python: `service_contracts.py` (I2 scalar triple `:3127–3134`; C1 `recovery_confirm` flips `:3248–3251` on a deep copy). `ControllerCases.mqh` deliberately untouched (1075 CRLF lines, literal count still 188, assert `:912` text unchanged). F1/F2a/F2b/F3 logic NOT reworked. Known mirror limitation carried (and later closed by Item 8): the mirror's staged transition proof did not recompute from flipped bytes. |
| Item 4 (strategy guards) | `StrategyCases.mqh` ONLY in native (fixture only; decomposed original guard loop, 10 new isolated asserts, no assert renamed/removed/weakened). Registry: strategy 578→588, total 3708→3718. No Python file changed. |
| Item 4 fix (narrow) | `StrategyCases.mqh` ONLY (diagnostic output + comments only: I-2 good-error fields added to Print + `steps[]` JSON; M-1 comment correction; M-2 call-site comment). No production file, no Items 1–3 file, no assert, no formula, no suites.json change. I-1 correction recorded as a dated addendum (clean Restore = conditional first suspect + determinism paradox), not by editing the implementer report. |
| Item 5 (broker days) | `BrokerSessionsDriverCases.mqh` ONLY in native (Fixture H: dates shifted, 3 renames, 1 new refusal assert; driver literals 98→99). Registry: broker_sessions 133→134, total 3718→3719. Python: `tests/test_az03_native_broker_driver.py` (count pin 133→134 only; no mirrored decision logic changed). Production `BrokerSessions.mqh` / `BrokerSessionsDriver.mqh` untouched. |
| Item 6 (contracts) | `RawProofCodecCases.mqh` ONLY (fill 169→168 line 54, 167→166 line 57; assert lines 55/56/58/59 byte-identical per the report — see M1 caveat below). No suites.json change, no Python change, production 258 bound untouched. |
| Item 7 (timeouts) | `ClockProducerCases.mqh` (5 prints + suite-start clock), `ClockIntegrationCases.mqh` (5 prints + suite-start clock), `StrategyCases.mqh` (5 prints + clocks + final-statement split with identical appended JSON order; Item 4 asserts/formulas/diagnostics/`passed` conjunction unchanged). No production file touched; no suites.json change (total stays 3719). No Python file touched. |
| Item 8 (carried items) | Python: `service_contracts.py` (`recovery_confirm` now recomputes digest/lineage-id/root/transition proof from flipped bytes), `clock_producer.py` (new `segment_coverage` accessor), `clock_adoption.py` (`validate_candidate_proof` now requires the lineage descriptor BEFORE replay and compares the candidate SEGMENT). New test: `tests/test_az03_native_round20_item8.py` (4 tests). Native: `ClockIntegrationCases.mqh` ONLY (+1 latch assert `round18_item3_panel_success_clears_latch` `:1434` + Item 7 M-3 comment correction `:1047–1056`). Registry: integration 96→97, total 3719→3720. NO production file modified at all. |

### 5.2 Scope verification (this review's own checks, not the items' word)

- mtime spot-check: exactly **22 non-document files** carry mtimes after the 2026-10-31 18:20 baseline,
  and all 22 are inside the §5.1 inventory (4 production + 9 native-test/registry files counting
  suites.json + 3 Python sources + 6 Python test files). No file outside the inventory was changed by
  Items 1–8 work under this check.
- Spot-checked production files the items claim untouched all predate the baseline: `BrokerSessions.mqh`,
  `BrokerSessionsDriver.mqh`, `ClockProvisioning.mqh`, `Panel.mqh` (and the Services files other than
  Loop/ClockProducer). The two Services files at 18:32/18:33 are exactly Loop.mqh and ClockProducer.mqh
  (Item 1's production pair).
- Caveats, stated honestly: (a) the tree has no `.git` metadata, so "unchanged" is verified by present-code
  structure, names, counts, and mtimes — not by a diff against a pre-item snapshot (the same caveat every
  ROUND20 review recorded); (b) Item 6's claim that assert lines 55/56/58/59 are byte-identical to
  before the edit is unverifiable in-tree for the same reason (Item 6 review M1) and closes only at
  push-time remote diff; (c) Item 2's pre-fix `Advance` line and Item 1's pre-fix bytes are likewise
  unverifiable from this tree — the D1 mechanism was verified from current code structure plus the
  reports' quoted lines, not from a diff. The push-time diff (first among user confirmations) must
  confirm: only the §5.1 files differ from the pre-ROUND20 head, and Item 6 changed only two fill
  literals.
- No file outside `~/workspace/az03/d4f497c/` was modified by this review except Task D scratch under
  `~/workspace/az03/taskd-tmp/` (venv + logs, outside the tree, removed at task end) and this review's
  four deliverables inside the tree's continuation directory.
- Task D self-disclosure (test side-effect, found by this review's own final check, reverted before
  delivery): Task D's full-suite run rewrote the `runs[].created_at` timestamps in the tracked research
  fixture `data/processed/nas100.sqlite` (to 2026-10-31T21:37:56 / 21:37:59 UTC; all other content
  identical). That file was restored from the baseline source copy (`~/workspace/az03/5e67416/` copy,
  SHA-256 `89660043f2082f7c917bf3acbd245cc1bc69f049d28b603533922510c5a096b2` on both copies after
  `cp -p`), and SQLite `-wal`/`-shm` sidecars left by inspection were removed. The final tree hash in
  `round20-final-tree-hash.md` was computed AFTER that restore and removal. Lesson for ROUND21: re-verify
  `data/processed/nas100.sqlite` bytes after any full run. This side-effect is test hygiene, not a ROUND20
  code change, and it does not affect any count, disposition, or Python result in this review.

## 6. Resolution of prior reviews — every Important/Critical finding

### 6.1 Resolved (by fix + re-review, or by narrow fix)

- Item 1 review C1 (three services negatives asserting an impossible Step `false`) — RESOLVED by the
  Item 1 fix (test-only `!s2` deletions) + FIX-ACCEPTED re-review (satisfiability traced per assert).
- Item 1 review I1 (marker vs service instance), I2 (loaded-clockmap check), I3 (candidate re-pair) —
  RESOLVED by the Item 1 fix (mirror-only) + re-review. M4 (stale-check ordering) fixed mirror-only.
  M3 (AbortPair bytes) verified safe, left as is. M5 (optional `producer.candidate` assert) not changed,
  as the review allowed.
- Item 1 review M2 (report overstatement on "OPEN" wording) — CORRECTION RECORDED in the fix note
  (the remaining `RETAINED-OPEN` mentions at `Loop.mqh:273/:867` concern the unrelated journal-absent
  topic, not candidate mode; candidate "one day" wording is gone — re-verified by grep in this review:
  no "one day" remains in `Loop.mqh`). The implementer report itself was correctly NOT edited.
- Item 2 review C1 (registry off-by-one) — RESOLVED by the Item 2 fix (96/372/3704) + FIX-ACCEPTED
  re-review; this review's recount confirms the corrected chain (§1.3).
- Item 2 review I1 (residual `operating_head_digest` provenance) — RESOLVED as instrumentation (three
  print-only stage-tag diagnostics + reading guide), NOT as a proven diagnosis; the Windows stage-tag
  report is still owed (§4.7). I2 (D3 minting-path coverage) — RESOLVED by 4 new legacy asserts (pinned
  fail-closed outcome, explicitly NOT a production-restart claim). I3 (restored-loop timing) — RESOLVED
  by the pacing change (budget untouched) + re-review; Windows must still confirm the commit offset.
  M1/M2 (wording/mechanism descriptions) — corrected in the fix note; M3 (exact-4 vs within-20) — test
  pinned to exact-4, with the mirror-contract caveat recorded.
- Item 3 review C1 (recovery Confirm terminally broken by the missing confirmed-flip) — RESOLVED by
  the Item 3 fix (native flip at `:661` on a local copy + mirror flips) + FIX-ACCEPTED re-review
  (ordering, local-copy semantics, and assert `:912` untouched all re-verified there).
- Item 3 review I2 (Python triple vs native scalars) — RESOLVED by the fix (scalar triple + digest leg)
  + discriminating re-review reproduction. I1 (Timer-accept attribution) — CORRECTED to "attribution
  unproven" with the Windows Timer-acceptance ask (not a code fix). I4 (incomplete §6 ask) — RESOLVED by
  the fix §4 extended ask (export-content verification + both digest checks). M1 (lifecycle evidence) —
  CORRECTED with the strengthened statement (first-Tick localization, poison mechanism, idle/daily
  conjunct identification). M2 (baseline unverifiability) — retained as a coordinator action (keep the
  pre-Item-3 suites.json / base-tree hash with future items so deltas stay diffable; this review's §1
  recount and §5.2 mtime check partially mitigate it for ROUND20, but the push-time diff remains the
  real closure). M3 ("full 2000 ms budget") — CORRECTED to ~1999 ms post-throttle allowance; gates
  unchanged (agreement 2000 ms, freshness 3000 ms, policy 600/300/3000 all re-verified by the re-review).
- Item 4 review I-2 (good-error codes dropped) — RESOLVED by the Item 4 fix (fields added to Print +
  `steps[]` JSON). I-1 (overstated "not determinable") — CORRECTION RECORDED (clean Restore as
  conditional first suspect + determinism paradox + Windows `clean_restore` confirmation ask). M-1
  (prose misattribution) — corrected in the fix note. M-2 (`passed` conjoins isolated results) —
  disclosed in the fix note (consistent with registry counting; masks nothing). M-3 (timeout owed-list
  gaps) — completed in the fix note §3.3; ownership stays with Item 7 (see §4.7).
- Item 5 review M1 (diagnostic conjunct) — explicitly OPTIONAL and non-blocking; carried in §4.4, not
  a condition for acceptance. M2 (Fixture G wording) — wording-only, no code effect, no action required.
- Item 6 review M1 (byte-identity unverifiable) — NOT closable in-tree; closes at push-time diff +
  Windows contracts re-run (carried in §5.2/§8). No further Item 6 edit was made, as instructed.
- Item 7 review I-1 (rerun mechanics) — CORRECTION RECORDED (decision routing, not code): the 600 s
  rerun needs user go-ahead or untracked-invocation approval (§4.7). M-1 (Step arithmetic) — corrected
  total ≤ 844 carried (FINITE stands). M-2 ("~520" approximation) — carried as "~520s", Windows to use
  printed counts. M-3 (wrong next-assert comment) — FIXED in place by Item 8. M-4 (line drift) — corrected
  via Item 8 addendum. M-5/M-6 (wording imprecisions) — corrected via Item 8 addendum. Conclusions
  (FINITE, no permanent timeout change) stand.
- Item 8 review M-1 (line drift, including inside the drift correction) — DOCUMENTED; this review
  re-grepped rather than quoting drifted lines (e.g. latch L1–L4 lines, M-3 comment lines, mirror
  default lines are NOT re-quoted here with Item 8's numbers). A one-paragraph erratum note appended to
  the Item 8 report family (never editing the report itself) remains available if the coordinator wants
  the record clean; it is not required before Task D. M-3 (shared-header test strength) — documented
  test-strength note; a future test with distinct A/B digests/generations would pin the header source.
  Neither changes a disposition, a behavior, or a count.

### 6.2 Still OPEN that earlier reviews marked resolved — none found, with two qualifications

This review found **no finding that an earlier review marked resolved but that is in fact unresolved**
in code. Two qualifications must not be mistaken for such a case:

1. Item 8's (a1)/(a2) "CLOSED" dispositions are mirror-only closures. The Item 8 review itself records
   M-2 as the undisclosed residual: mirror `validate_candidate_proof` requires only a descriptor with
   a non-empty historical digest and an integer generation — it never compares a policy digest, and the
   candidate's `candidate_lineage_id` is caller-supplied rather than derived via the lineage-id formula
   from staged policy bytes (re-verified in this review at `clock_adoption.py:213–312`: the policy-digest
   comparisons elsewhere in the file are in other functions, not in `validate_candidate_proof`). The
   segment CLOSED disposition stands, but **`validate_candidate_proof` must NOT be described as fully
   native-equivalent on descriptor handling** until M-2 is closed or accepted by the mirror owner (a
   full fix needs the staged policy plumbed in — a signature change, not a one-line patch).
2. Item 3's "25 addressed in code" and Item 2's "11 dispositions" are code-plausible, not Windows-proven.
   The re-reviews say this explicitly, and this review repeats it: every FIXED row in §4 still owes its
   Windows confirmation. That is not a reopened finding; it is the standing NOT RUN caveat.

### 6.3 New finding from this review (Critical, §2.4) — stale Python pins F-TD1

Four full-suite failures (s2, s3, activation, p4_diag) are genuine and ROUND20-caused, though test-only
in remedy. They were invisible to the items because no focused run included those files. ROUND21 must
update the pins (test-only) before any full-Python pass claim; the registry must NOT be moved to meet
the pins. This is the only new finding of this review, and it does not change any item's verdict — it
adds a ROUND21 work item and blocks a full-Python pass claim, not the code-review standing of Items 1–8.

## 7. Status decision

### 7.1 Candidate mode + required production wiring — verified present (prerequisite check)

Before deciding anything else, this review verified the ROUND20 handoff's completeness bar:

- `Services/Loop.mqh`: Step overrides the action to `"candidate"` when `CandidateWorkDue()` is true
  (`:1398`); the candidate branch calls `CandidateProducerStep` (`:1421`); `CandidateProducerStep`
  (`:1175`) configures → re-verifies linkage → `PairStep(false, stage)` (renewal always false) →
  `BuildCandidateResult` (`:1110`) → gated `PublishClockCandidateResult` (`:985`); the candidate
  producer/writer/store are separate members, the operating producer is never touched by this path, and
  `BuildSnapshot` was not changed, so no candidate frame can leak into `service.bin`.
- Controller side (unchanged, already wired): `Confirm` → `Apply` → `ClockCandidateCheck`
  (`Controller.mqh:503`, `:577` for `clock_lease_policy`, `:647` for `clock_recovery`) →
  `AZValidateClockCandidate` (`ClockProvisioning.mqh:408`, which reads the published result file).
- The integration test drives this for real (Panel stages `clock_lease_policy` without Confirm, publishes
  the staged candidate request, three Loop Steps publish the result, controller Confirm commits — the
  result is NOT hand-published in that block, unlike the older Section C tests).
- The candidate "one day" wording is gone from `Loop.mqh` (grep-verified); the remaining `RETAINED-OPEN`
  mentions (`:273`, `:867`) concern the journal-absent gate, not candidate mode.

So the handoff's "do not label source complete while candidate mode or required production wiring
remains absent" bar is met on presence. **That alone does not make the source complete**, for the
reasons in §7.2 — and the operating-home limitation stands: recovery on an operating home is refused
fail-closed (`operating_candidate_transition_required`) because no production transition-record
publisher exists, and operating-home authorization strands the checkpoint (Item 3 I3: authorization
succeeds while leaving no new lineage, so a subsequent policy-2 frame's records bind lineage-2, which
no retained lineage matches, and cursor fold refuses with `operating_replay_lineage`). The interim rule
stands: **the Windows lane must not treat operating-home authorization as working.**

### 7.2 Decision: RETAIN `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`

**Decision: `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING` (retained).** ROUND20 source work is complete
and reviewed in code — Items 1–3 fix-accepted, Items 4–8 pass with limitations, counts reconciled,
targeted Python and Ruff pass (modulo known environmental causes) — but the following are
**source-unknowns, not just external gates**, and they block any "source complete" label:

1. **11 controller lifecycle items** (§4.1 OPEN): no product defect is provable from code + names alone,
   and the cascade hypothesis (single early Drive/Timer failure poisoning the controller) is unproven.
   Until Windows returns the first-Tick Step error code and per-assert conjuncts, the controller's
   startup/Observe/Pause/restart behavior on this closure is unknown — a source question, not a
   scheduling question.
2. **The strategy guard component** (§4.6): the failing component for variants 5/6 is undetermined, and
   the elimination itself exposes a determinism paradox about the original loop. The decomposed
   diagnostics exist, but no component has been identified, let alone fixed.
3. **The three timeout causes** (§4.7): finiteness is proven, but the actual timeout sites and wall-time
   behavior are undiagnosed; the instrumented rerun (which itself needs a user authorization decision)
   has not happened.
4. **Native execution and compilation on this closure are entirely unproven** (NOT RUN here; ROUND19's
   0/0 compile and 2930 observed cases belong to the old closure and are not inherited). Every FIXED
   row in §4 is code-plausible until Windows runs it.
5. **The full Python suite fails on this closure** on the 4 stale pins (§2.4/§6.3) — test-only in remedy,
   but a closure whose own suite does not pass cannot be called source-complete.

Therefore the lean in the task brief is adopted with argued evidence: **RETAIN**
`CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`. The alternative status
(`IMPLEMENTATION_REVIEWED_WINDOWS_ACCEPTANCE_PENDING`) is NOT awarded: it would imply ROUND20 source
work is complete and reviewed, and the five points above show it is not — the lifecycle, guard-component,
and timeout questions are open source questions awaiting evidence, and the stale pins are an open
closure defect. **Neither status means release-ready.** Live stays disabled, migration stays Observe-only,
the trust pin stays EMPTY, and no release certification, native acceptance, or real Observe evidence is
claimed by this review.

## 8. Frozen-commit inventory + tree hash (NOT-FINAL) + complete pending/blocked list

### 8.1 Tree hash (pre-deliverable, NOT-FINAL)

Method (script in Task D scratch, outside the tree): walk the tree sorted by relative POSIX path;
exclude directories `__pycache__`, `.pytest_cache`, `.ruff_cache`, `.tmp`, `.git`; skip symlinks,
`*.pyc`, and `*.muse-github-snapshot-sync.json*` files; for each file, feed relpath + `0x00` +
SHA-256(file bytes) + newline into a running SHA-256. Computed AFTER removing the `.ruff_cache/`
created by this review's Ruff run, and BEFORE writing this review, the return-status JSON, the
ROUND21 handoff, and the final-tree-hash note.

- **Files: 1499** (= 1474 at baseline + 23 ROUND20 item documents + 2 new Python test files).
- **SHA-256 (NOT-FINAL): `186f91c7c4fd399b0243b327999cae03a1b894e74c1051a9a706c75ec91ab387`**
- The return-status JSON quotes this hash as NOT-FINAL with its caveat. The recomputed post-write hash
  in `round20-final-tree-hash.md` **supersedes** it (ROUND14 precedent: the JSON-quoted hash was
  computed before the JSON write and was superseded on recompute). Do not quote the pre-write hash as
  the final tree hash.

### 8.2 Pending / blocked list with owners (complete)

Windows lane (in order; each step gates the next):

1. Compile 0/0 on the FINAL changed closure (EA, service, common harness, MetaEditor build 6230) —
   owner: Windows lane. BLOCKED (no run exists for this closure).
2. Guarded serial native matrix on the changed gates — owner: Windows lane. BLOCKED. Gates: candidate
   mode (Item 1 services negatives + integration Loop→Confirm block); replay/restart (Item 2 D1/D2/D3 +
   I2 legacy asserts); controller startup/service/recovery (Item 3 F1/F2/C1 + 4 new asserts); strategy
   guards (Item 4 isolated asserts); broker days (Item 5 new names + retained refusal); contracts bounds
   (Item 6 corrected positives + `_plus_one` negatives); plus the instrumented timeout suites (Item 7
   prints + Item 2 stage tags).
3. Observed counts / proof revalidation on the FINAL build (registry 3720 prediction vs observed; every
   suite summary-complete; partial journals never counted as passing suites) — owner: Windows lane.
   BLOCKED pending (2).
4. Per-item diagnostics (§4 + ROUND21 handoff) — owner: Windows lane. BLOCKED pending (2). Includes:
   Item 2 stage tags; Item 4 `item4_isolated` + `good_target`/`good_clean` errors + `clean_restore` for
   5/6; Item 3 lifecycle first-Step error code + export-content verification + both digest no-mutation
   checks; Item 7 instrumented-suite prints + runner wall time + tester-process state; Item 8 M-2
   descriptor-gate residual. P4 diagnostics if still needed (management phases already pass; do not
   re-litigate them).
5. Full Python on Windows on the FINAL build — owner: Windows lane. BLOCKED pending (2); the Linux venv
   run is not a substitute.
6. Authorized installer/monitor work ONLY after gates pass — owner: Windows lane, only if separately
   authorized. BLOCKED (gates have not passed).
7. Operator Import/Commit producing a real `committed_native` receipt — owner: user only (MT5 step).
   BLOCKED, not performed.
8. Real Observe ≥ 2 complete broker trading days + 1 rollover + 1 accepted setup on the FINAL build —
   owner: Windows lane + user. BLOCKED pending (2)–(7).
9. C1–C8 trust ceremony with a real reviewer/key owner — owner: user + reviewer/key owner. BLOCKED;
   trust pin stays EMPTY; no fixture key created or pinned; an unsigned capability must never be wired
   as-is. The native activation reader verifies NO Ed25519 signature (that stays in the Python verifier).
10. Final freeze / independent final review / certificate — owner: reviewer + user. BLOCKED pending all above.
11. User Live decision — owner: user. OPEN, not granted by this review.
12. Telegram — owner: user, only with a separate permission. OPEN, not granted; no real send performed.

ROUND21 / design-owner / coordinator items (before or alongside the Windows lane):

13. Stale Python pins F-TD1 (s2, s3, activation, p4_diag) — owner: ROUND21 implementer, test-only.
    OPEN; must land before any full-Python pass claim. Registry values stay as in §1.
14. Push — owner: user confirmation, FIRST among confirmations. OPEN; no push is authorized by this
    review. At push time, the remote diff against the pre-ROUND20 head must confirm only the §5.1 files
    differ, and Item 6 changed only two fill literals (Item 6 M1 closure).
15. Item 7 I-1 decision — owner: user. OPEN: go-ahead for a temporary tracked-script timeout change
    (reverted after the diagnostic, or converted to a permanent change only on Item 7 §5.2 evidence) OR
    explicit approval of an untracked invocation, for the 600 s diagnostic rerun.
16. Design-owner questions — owner: design owner. OPEN: latch Q1–Q3 + latch semantics ratification
    (never self-ratified; L6/L7 end-to-end still owed); 768 / stored-head budget (1024/126/1,018,953,728
    proposals NOT adopted; 768 definitionally not a wrapped-head bound — measured wrapped head 817 > 768;
    adoption needs a new production enforcement point, e.g. a binding-length refusal, which is a design
    decision, not arithmetic); operating-home policy-lineage append vs refuse (interim rule: do not treat
    operating-home authorization as working); transition-commit method (Loop transition-commit vs
    EA-side transition publication — must be decided together with the append question, since recovery
    on an operating home needs both); `TryOperatingAcquire` retirement vs upgrade (production Loop Step
    still mints via it; D3/I2 asserts pin only fail-closed non-restore outcomes and must not be reported
    as proving production service restart).
17. Carried limitations (documented, not gates for code review) — owners as named: mirror journal-absent
    default fail-closed OPEN (Windows lane: confirm the service home IS the EA owner directory, then make
    the `Loop.mqh` else-branch refuse); Item 8 M-2 descriptor gap (mirror owner; `validate_candidate_proof`
    NOT fully native-equivalent — §6.2); Item 8 M-3 test-strength note (future test with distinct A/B
    digests/generations); Item 1 M1 terminal-code omissions (future production-touching pass: add the four
    codes or record the omission as accepted with the bounded-effect reasoning); services fixture migration
    route (services owner: short-root migration vs Common ≤ 57 machine; until decided, services Loop cases
    refuse on Common ≥ 58 machines fail-closed, and no services-green claim may be made on a long-Common
    machine); staged service startup (future enhancement — NOT implemented, must NOT be described as
    implemented; single-shot work must NOT be described as bounded; the corrected safety-case sentence is
    "startup happens once per SUCCESSFUL start; failed startups retry `ConfigureProducer` on the next
    clock Step" at 60 s cadence); Item 5 M1 optional conjunct (next Fixture H touch only); real-host
    service/EA home equality (not operationally proven).
18. Standing rules carried forward: Live disabled; migration Observe-only (no cutover, no deletion of
    halt/ledger records, no closing of orders); no guard loosening to make anything pass; no DST guessed
    and no receipts manufactured; all previous reports and old evidence preserved; no earlier report edited.

## 9. Deliverables of this review (all under the local tree)

- `docs/handoffs/2026-10-28-az03-native/continuation/round20-taskd-review.md` — this file.
- `docs/handoffs/2026-10-28-az03-native/continuation/round20-return-status.json` — status, suites
  totals, per-item status, pending/blocked list with owners, NOT-FINAL tree hash with its caveat.
- `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND21.md` — the next-round handoff (base = this
  ROUND20 tree state, NOT a pushed commit).
- `docs/handoffs/2026-10-28-az03-native/continuation/round20-final-tree-hash.md` — recomputed post-write
  tree hash, method, and file count; supersedes the hash quoted inside the JSON.
