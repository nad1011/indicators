# ROUND29 Task D — Whole-return review (CODE REVIEW ONLY, NO PUSH)

**Status: REVIEW ONLY. No push. Live stays DISABLED. Native suites
NOT RUN on Linux (this machine has no MT5/MetaEditor/PowerShell/
Wine/runner/private state), and nothing here claims native compile
or runtime proof, release certification, real Observe, C1–C8,
freeze/review/certificate, real installer/monitor runs, or a real
Telegram send. Overall project status stays
`CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`. Activation
implementation is NOT Live enablement. Trust pin stays EMPTY. No
key, reviewer identity, signature, certificate, trust file, or
activation evidence was created, pinned, or written into the tree
by Task D. No guard was loosened, no registry value was lowered,
no earlier report was silently edited.**

- Base tree: `~/workspace/az03/f6c64e1/` (remote head `f6c64e1`,
  branch `feature/az03-native-mql5`, repo `nad1011/indicators`).
  Older trees were not touched (read-only comparison only, §6).
- Task D changed NO source, test, or native file. Task D's only
  writes are the four deliverables listed in §8. Every earlier
  report stands as written; the one inconsistency Task D found
  (M-4, §2.4) is recorded here, not edited into the original.
- §7 scratch diagnostic repair/rerun was NOT worked in this round
  (deferred per user steering, carried in the matrix as R9).
- This review is the whole-return review for ROUND29. It is not
  a re-review of Item 1's design or Item 2's implementation in
  place of their own reviews, and it does not overturn them: it
  verifies their deliverables exist, are internally consistent,
  and reconcile with code, and it carries their limitations
  forward honestly.

## Verdict

**ACCEPT WITH LIMITATIONS.** Items 1, 2, and 3 are accepted as a
coherent, internally consistent ROUND29 closure at code-review
level: the design verdict chain (FAIL → redesign → re-review
ACCEPT WITH LIMITATIONS), the implementation review (ACCEPT WITH
LIMITATIONS), and the Item 3 monitor/policy report all reconcile
with the code Task D independently rechecked, the registry
prediction 401/3783 recomputes exactly from code (§1), targeted
Python reproduces Item 3's 134 passed, the full Python run
reproduces Item 3's numbers exactly (delta 0, §3), and scoped
Ruff is clean (§4). The limitations are the carried items in §5:
native compile/runtime unproven on this closure, the true
production path unprovable under the Tester harness (I-2, L1),
the §7 diagnostic deferred, M-1/M-2/M-3/M-4 carried, and every
old gate still outstanding (§7). Nothing in this verdict closes
any of those. The Windows lane in
`CONTINUE-HERE-ROUND30.md` is the only path that can close the
Windows-owed rows.

## 0. What Task D did and did not do

- Did: verified all Item 1/2/3 deliverables exist (§2); recomputed
  every native count from code (§1); re-ran targeted Python
  (134) and the full available Python suite (§3); ran scoped
  Ruff (§4); built the resolution matrix (§5); froze the
  changed-file inventory against the pre-ROUND29 baseline (§6);
  checked the sqlite side effect (§6.3); wrote the return status,
  the ROUND30 handoff, and the final-tree hash note (§8).
- Did not: change any Item 1/2/3 source, test, native, or report
  file; recompile or run any native suite (impossible here);
  run a §7 scratch repair; touch Live, migration, Telegram, or
  any trust/ceremony material; push anything.

## 1. Native recount — all 22 suites, recomputed from code

Method (established in prior rounds, reproduced independently
here):

- Literal count = occurrences of `AZAssert(` in a file after
  stripping block comments (`/* … */`) and `//` comments. A plain
  `grep -c` counts lines, not occurrences, and counts comment
  mentions, and was not used.
- Harness addition = 1 per suite run: `mt5/Experts/AZ03Harness.mq5`
  asserts `actual_native_version` first (Task D recount: 1 stripped
  `AZAssert(` occurrence in the harness file).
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
- Controller decomposition, corrected from the shorthand
  "344 + 57": ROUND28 controller was 286 literals + 1 harness +
  57 loop-derived = 344. Item 2 adds 57 straight-line literals
  in `AZProductionActivationCases()` (verified: exactly 57
  `AZAssert(` occurrences in that function slice, all
  straight-line — the function's two `for` loops build id strings
  only and contain no asserts; the function is called exactly
  once from `AZControllerCases()`, after
  `AZActivationDormantCases()`), and dormant cases are unchanged
  at 40 (verified by slice count). So ROUND29 controller is
  343 literals (251 `ControllerCases` + 92 `ClockMaintenanceCases`)
  + 1 harness + 57 loop-derived = **401**. The loop residual is
  UNCHANGED at 57; the shorthand "344 + 57 = 401" and this
  decomposition agree arithmetically.
- Execution convention (unchanged from ROUND23): `execution` and
  `execution_tester` share `ExecutionCases.mqh` (132 literals)
  and are not separable from literals; only their combined row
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
| controller | ControllerCases 251 + ClockMaintenanceCases 92 | 343 | 1 | 57 | 401 | ✓ Item 2: +57 literals, loop residual unchanged |
| management | ManagementCases 65 + ManagementExpectedVectors 17 | 82 | 1 | 320 | 403 | ✓ unchanged |
| services | ServiceCases 29 + ServiceDeliveryCases 69 + ServiceOptionalDeliveryCases 52 + ServiceRuntimeCases 175 | 325 | 1 | 46 | 372 | ✓ unchanged |
| migration | MigrationCases | 32 | 1 | 0 | 33 | ✓ unchanged |
| observe | ObserveCases | 45 | 1 | 6 | 52 | ✓ unchanged |
| broker_sessions | BrokerSessionsCases 34 + BrokerSessionsDriverCases 99 | 133 | 1 | 0 | 134 | ✓ unchanged |
| clock_provisioning | ClockProvisioningCases | 80 | 1 | 0 | 81 | ✓ unchanged |
| clock_producer | ClockProducerCases | 84 | 1 | 0 | 85 | ✓ unchanged |
| clock_integration | ClockIntegrationCases | 96 | 1 | 0 | 97 | ✓ unchanged; 96 + 1 = 97, NOT a gap |
| **TOTAL** | | **1778** | **22** | **1983** | **3783** | ✓ 1778 + 22 + 1983 = 3783 |

**No suite total differs from the registry, and no registry
correction is needed.** `suites.json` was NOT forced to match any
pin: the recount was done from code first, and it matches.
`suites.json` SHA-256 in this tree:
`7156a874cb10533bd4e927e9523ac4f16f7f4ab83a8e644effffa2a90ebbd7d7`
(changed from ROUND27's `88f8f0b9…`, exactly as expected: the
only registry change in ROUND29 is controller 344 → 401).

### 1.2 The 3784 trap (naive-sum warning for quoters)

Summing `case_count + expected_failures` over `suites.json` gives
3784, not 3783. The extra 1 is `smoke-red`'s single expected
failure — a deliberate RED case, not a registered case and not a
regression. The registry total is the sum of `case_count` alone:
**3783**. Any report quoting 3784 as the registry total is wrong.

### 1.3 What the counts do NOT prove

- For loop suites, the loop-derived residual is arithmetic, not
  observation. If a loop bound or fixture changed, the residual
  moves without any literal changing; only the Windows observed
  count settles it.
- For straight-line suites (including controller's 343 + 1 + 57
  and clock_integration's 96 + 1), literals + harness determine
  the registry value arithmetically, but execution is still
  unproven: a compile error, a harness invocation failure, or a
  fixture failure on Windows would change the observed count.
  The ROUND28 observation (3726 on the old closure) belongs to
  the old closure and is NOT inherited by this closure.
- **3783 remains a PREDICTION, not a completed/accepted total.**
  No native suite has run on this closure anywhere yet.

## 2. Item 1/2/3 deliverable verification

All six prior deliverables exist in
`docs/handoffs/2026-10-28-az03-native/continuation/` alongside
this review:

- `round29-item1-activation-design.md` (1719 lines)
- `round29-item1-design-review.md` (747 lines, verdict FAIL)
- `round29-item1-design-rereview.md` (935 lines, verdict ACCEPT
  WITH LIMITATIONS)
- `round29-item2-activation-report.md` (840 lines)
- `round29-item2-implementation-review.md` (935 lines, verdict
  ACCEPT WITH LIMITATIONS)
- `round29-item3-monitor-policy-report.md` (918 lines)

### 2.1 Item 1 design — verified consistent

- Verdict chain is coherent: FAIL review → redesign → re-review
  ACCEPT WITH LIMITATIONS, and Item 2 implements exactly the
  re-reviewed design (its report says so, and the re-review
  rulings RUL-L1, N-1–N-5 are the ones Item 2's report and review
  cite).
- Spot-checked interface claims against code: capability format
  `az03-activation-v1` with 17 fields (native
  `AZActivationValidateCapability` reads exactly the 17 design
  fields; trust format `az03-activation-trust-v1` with exactly
  one verifier line, enforced in `AZActivationParseTrust`);
  7-day window constant 604800 (native id-window assert at
  exactly 7 days passes, Item 2 native case
  `production_window_exactly_7_days_passes`); 60 s staged
  lifetime (design J8, Item 2 Panel/Controller staging); FULL
  64-hex verifier hash in the preview (design §3.3, Item 2
  preview builder).
- No correction to the design document was needed, and none was
  made.

### 2.2 Item 2 implementation — verified consistent

- Changed-file list in the Item 2 report matches Task D's
  inventory diff (§6) for the Item 2 subset: `Activation.mqh`
  (new production layer), `Controller.mqh` (includes
  `Activation.mqh` at line 6, production slot/staged/latch,
  `ReviewProductionActivation`, mode-disjoint `EffectiveLive`),
  `Panel.mqh` (`activation_id`/`activation_preview` fields,
  `activation`/`activation_revoke` Stage allowlist, Review/Revoke
  buttons staging nothing themselves), `ControllerCases.mqh`
  (57 new asserts, §1), `suites.json` (344 → 401),
  `src/az03_native/activation.py` (trust parser, id/window,
  `ProductionActivation` state machine),
  `tests/test_az03_native_activation_production.py` (33 tests),
  `tests/test_az03_native_activation.py` (pins 401/3783,
  dormant-assertion supersession), and
  `tests/test_az03_native_controller_p4_diag.py` (pins 401/3783).
- Registry derivation in the Item 2 report (§3) matches Task
  D's recount (§1), including the 57-count mechanical check and
  the "Windows must confirm 401 as observed" caveat.
- Targeted Python claimed by Item 2 (125 = 25 + 33 + 6 + 61) is
  the exact subset of Task D's 134 targeted run (§3) minus the
  9 Item 3 monitor tests. Consistent.
- The Item 2 implementation review's verdict (ACCEPT WITH
  LIMITATIONS) and its findings I-1, I-2, I-3, M-1–M-6, L1–L3
  are carried in §5 exactly as written; Task D does not soften
  or re-decide them.

### 2.3 Item 3 monitor/policy — verified consistent, I-1 fixed

- I-1 fix verified in code: `src/az03_native/activation.py`
  `ProductionActivation.confirm()` (lines ~626–695) now returns
  sequential per-field specific codes in native Apply order
  (revoked-capability, revoked-key, verifier, binding, config,
  build, reference, generation, id form, expiry, 7-day window,
  bound source), each dropping both halves. The invented string
  `activation_capability_mismatch` occurs in `src/` + `tests/`
  exactly once — the negative assertion at
  `tests/test_az03_native_activation_production.py:830`
  (`assert "activation_capability_mismatch" not in seen`) — and
  nowhere in MQL5. (A binary `__pycache__` match for the same
  string is generated cache, excluded from the tree hash, not a
  source occurrence.)
- Monitor module verified: `src/az03_native/monitor_activation.py`
  (374 lines) exports `sanitize_diagnostic`,
  `activation_state`, `clock_health`, `pre_expiry_alert`,
  `monitor_view`, `validate_startup`; guard constants
  `QUOTE_AGREEMENT_MS = 2000`, `QUOTE_STALENESS_MS = 3000`
  match design §1.4; new test file has exactly 9 tests.
- Item 3's Windows checklist (28 ordered items, incl. I-3
  additions as items 17–19) is adopted verbatim in substance by
  the ROUND30 handoff (§8), reordered only so that recompile
  comes first, as Task D's brief requires. Item 3's registry
  claim (unchanged 401/3783, no native assert added) matches
  Task D's diff: Item 3 touched no native file.
- Item 3's targeted (134) and full (1291/147/183/35) Python
  numbers are reproduced EXACTLY by Task D (§3) — delta 0.
  Item 3's Ruff claim (clean on its four touched files) is
  reproduced and extended in §4.
- No correction to the Item 3 report was needed, and none was
  made.

### 2.4 The one inconsistency found — M-4, comment-only, carried open

- **M-4 (Item 2 review minor) is still present, exactly as Item
  3 carried it.** `tests/test_az03_native_activation.py`
  (derivation comment, ~line 349) still reads: "The Windows lane
  must still confirm 400 as the OBSERVED runtime count" — while
  the asserted values on the surrounding lines are 401/3783 and
  the Item 2 report §3 correctly says 401. The comment's "400"
  contradicts the registry it annotates.
- Impact: NONE on behavior, counts, or any asserted value — the
  comment is prose, the asserts are 401/3783, and Task D's
  recount (§1) is independent of the comment. Task D did NOT
  fix it: fixing it would be a source touch to a file Item 3
  deliberately did not touch, and Task D's brief authorizes
  deliverable writes only. It is carried OPEN in §5 (row R8)
  with the exact fix (change "400" to "401" in that comment,
  with any future touch to that file, per the Item 2 reviewer's
  rule) and must not be mistaken for a registry discrepancy.
- No other inconsistency between Items 1/2/3 reports and code
  was found. In particular: no trust file, capability file, pin,
  key, or ceremony material exists anywhere in the tree (search
  for `activation-trust.txt` / `activation-capability.txt`
  filenames returns nothing); the `AZReadCommittedOperatingCheckpoint`
  arity sweep is clean (1 declaration at
  `ClockProvisioning.mqh:510` with 6 parameters + 8 calls, all
  at 6 arguments, plus 1 prose comment mention at
  `ControllerCases.mqh:1037`); the ROUND27 compile blocker
  (ControllerCases:1052) stays fixed.

## 3. Python — targeted and full

Runs used `TMPDIR=~/workspace/tmp-pytest` because `/tmp` on this
machine is a 512M tmpfs at 100% (same condition Items 2/3
reported). Full log: `~/workspace/tmp-pytest/taskd_full_run.log`
(scratch, NOT a pushable deliverable).

### 3.1 Targeted — 134 passed, 0 failed (reproduces Item 3 exactly)

| File | Result |
|---|---|
| `tests/test_az03_native_activation.py` (dormant + pins) | 25 passed |
| `tests/test_az03_native_activation_production.py` (production mirrors, incl. I-1 fix) | 33 passed |
| `tests/test_az03_native_controller_p4_diag.py` | 6 passed |
| `tests/test_az03_native_certificate.py` | 61 passed |
| `tests/test_az03_native_monitor_activation.py` (Item 3, NEW) | 9 passed |
| **Targeted total** | **134 passed in 8.37 s** |

### 3.2 Full available — 1291 passed / 147 failed / 183 errors / 35 skipped (NOT a pass; delta vs Item 3 = 0)

- Run with `--continue-on-collection-errors` (without it,
  pytest interrupts at collection on this machine's 161
  collection-error files). Duration 67.75 s, exit 1.
- **Delta vs Item 3's full run (1291/147/183/35): ZERO on every
  figure.** There is no regression, no improvement, and no
  order-dependence delta to explain in this round: Task D's
  run collected the same `test_cross_asset_strategy_transfer.py`
  set (30 failed) in the full-run context as Item 3's did, so
  Item 3's +26/+30 explanation stands unchanged and needs no
  new explanation. Had the delta been non-zero, it would have
  been explained by test name here; it is zero, stated plainly.
- Composition of the 183 errors, verified from the log:
  161 collection errors (`ERROR collecting` lines, 161 distinct
  files) + 22 runtime errors (installer 12, migration_receipt
  8, strategy 2) — the same composition Item 3 reported.
- Classification of the non-passing set: every FAILED/ERROR
  line was swept for activation/monitor/suites/controller/
  registry names. **No FAILED/ERROR line names
  `monitor_activation`, `activation_production`,
  `controller_p4`, or `suites.json`.** The only
  activation-named failures are the same two Observe tests Item
  2's reviewer already classified, and Task D re-confirmed
  their cause from the traceback tail: they fail inside the
  `matching_bundle` / reference-fixture helper on the missing
  reference fixture (missing Windows-local frozen reference
  manifest bucket), not in activation logic:
  `test_certificate_pending_bundle_still_refuses_activation`,
  `test_clock_gate_and_activation_require_now_server` (both in
  `tests/test_az03_native_observe.py`).
- Per-file FAILED counts (147 total): migration_strict 37,
  cross_asset_strategy_transfer 30, observe 17,
  migration_native 8, runner 7, mt5_readiness 6,
  btcusd_transfer 5, cli 4, stage4_signed_review 4,
  h1_fvg_delivery_report 3, service_contracts 3,
  mt5_telegram 3, ob_pdh_ifvg 2, ict_monthly_grid 2,
  fvg_h1_zone_report 2, stage3_identity 2, order_block 2,
  h1 2, and 1 each for temporal_tiers, recent_minute,
  migration, ifvg, execution, contracts, broker_sessions,
  mt5_daily_evidence. These sit in the known environmental
  buckets: missing Windows-local frozen reference manifest,
  missing `powershell` (Windows-only), missing research
  modules (`cross_asset_sources`, `ijson`, `backtesting`,
  `dotenv` and similar), missing `MetaTrader5` module,
  Windows-only `ctypes.windll`, and pre-existing
  migration-input / fixture gaps. **Genuine failures: NONE
  attributable to ROUND29 code.** This full run is NOT
  quotable as a pass, and no failure was reclassified as
  "expected" to fit — each was classified by its error text
  or file.
- The 35 skips are opt-in native/demo/browser gates and guarded
  lanes, not passes.

### 3.3 What Python does NOT prove

- Python mirrors prove logic only. They do not prove native
  compile, native runtime, the true production path
  (`MQL_TESTER == 0`), the native Apply branch, RUL-L1, the
  preview builder, the C6 rename, or the Drive latch (I-2, L1).
  The targeted 134 passed must never be quoted as native proof.

## 4. Ruff — clean (scoped, extended)

- `ruff check` 0.17.3 (`python3 -m ruff`) on all Python files
  changed in ROUND29 plus the other targeted files:
  `src/az03_native/activation.py`,
  `src/az03_native/monitor_activation.py`,
  `tests/test_az03_native_activation_production.py`,
  `tests/test_az03_native_monitor_activation.py`,
  `tests/test_az03_native_activation.py`,
  `tests/test_az03_native_controller_p4_diag.py`,
  `tests/test_az03_native_certificate.py`: **All checks passed.**
- Task D changed no Python file, so this is a re-verification
  of Items 2/3 scope, not a claim about a Task D change.

## 5. Resolution matrix

Dispositions: FIXED = fixed at code-review level, Windows proof
still owed where stated; DIAGNOSTIC-CARRY = diagnosed, decision
owed; OPEN = not done, not claimed. No row is marked closed by
Linux code review alone where Windows or user action is the
closure condition.

| Row | Item | Disposition | Owner | Evidence / closure condition |
|---|---|---|---|---|
| R1 | Item 1 activation design (FAIL → redesign → re-review) | **FIXED** (design verdict; code proof owed) | Windows lane (implementation proof) | Re-review ACCEPT WITH LIMITATIONS; Item 2 implements it; Task D §2.1 spot-checks hold. Closes as a design only; its implementation proof is R2/R3. |
| R2 | Item 2 production activation implementation (loader + Panel flow, latch + RUL-L1, mode-disjoint EffectiveLive, corrected clock selector, trust parser, id/window/consume rules, 57 native asserts) | **FIXED** (code-plausible; Windows proof owed) | Windows lane (recompile + rerun + terminal steps) | Report + review ACCEPT WITH LIMITATIONS; Task D §1/§2.2 recounts hold. Closes ONLY on: EA/service/harness recompile 0/0, controller 401 + clock_integration 97 observed, full matrix, and terminal items 7–19 of the Item 3 checklist. |
| R3 | Item 3 monitor/startup flow + Windows checklist + policy reconciliation; I-1 mirror fix | **FIXED** (code-plausible; Windows proof owed) | Windows lane (checklist execution) | I-1 verified fixed in §2.3; monitor module + 9 tests pass (§3.1); 28-item checklist adopted in ROUND30 handoff. Closes ONLY on checklist items 1–6 (then 7–28) executed and returned. |
| R4 | Item 2 review I-1 (invented mirror Confirm code) | **FIXED** | — (done) | Item 3 fix, verified by Task D §2.3. No further action. |
| R5 | Item 2 review I-2 (native Apply incl. RUL-L1 untested in native — Python proves logic only) | **OPEN** (carried) | Windows lane (terminal steps) | Closes ONLY by Item 3 checklist items 7–19 + item 20 acknowledgment on a real terminal. No native test can close it under the Tester harness. |
| R6 | Item 2 review I-3 (checklist gaps) | **FIXED** (as a plan) | Windows lane (execution) | Closed as a plan by Item 3 checklist items 17–19 (Apply revalidation, C6 consume-failure, unbound-install refusal). The plan is not the proof; execution is still owed. |
| R7 | Item 2 review L1 (true production path unprovable under Tester harness) | **OPEN** (carried) | Windows lane | Governs every Live/production-path claim until items 7–19 are performed and recorded (checklist item 20). |
| R8 | Item 2 review M-4 (derivation-comment typo "confirm 400" should be 401) | **OPEN** (carried, comment-only) | Next toucher of that file / Windows lane | Still present at `tests/test_az03_native_activation.py` ~line 349 (§2.4). Fix: change "400" to "401" in that comment with any future touch to the file. Asserted values already correct; blocks nothing. |
| R9 | ROUND25 Item 3 §6 callback latency (~25–26 s) + §7 scratch package (E-1 compile defect, measurements missing) | **DIAGNOSTIC-CARRY** (deferred, not worked) | Design owner (decision) | Deferred per user steering (usable Live + monitor first). §7 scratch repair/rerun is explicitly NOT in the ROUND30 Windows lane for this closure unless the design owner re-prioritizes it. The unratified 30,000 ms fixture-only bound remains unratified; no production bound is set. |
| R10 | Item 2 review M-1 (Apply mutates slot before journal commit, poison-gated residual) | **OPEN** (carried) | Design owner + separately reviewed change | Needs a separately reviewed change (defer mutation until after Commit, or clear slot on post-install failure). Not folded into Item 3 or Task D. |
| R11 | Item 2 review M-2 (ReviewFile supersede leaves stale Controller staged slot; misleading `activation_not_confirmed` reason) | **OPEN** (carried) | Design owner + separately reviewed change | Small separately reviewed fix (drop Controller staged half on supersede, or scope the release reason to Panel-pending stages). Until fixed, the monitor can show a staged state the Panel no longer shows — Windows lane must confirm release reason matches Panel state during checklist item 27. |
| R12 | Item 2 review M-3 (stale Activation.mqh header comments) | **OPEN** (carried, docs drift only) | Next native toucher | Documentation drift only; production layer below the header carries its own accurate ROUND29 comment. Fix with any native touch that gets its own review. |
| R13 | Item 2 review M-5 (Python trust parser stricter than dormant reader on multi-CR lines, fail-closed) | **OPEN** (no action, per review) | — | Do NOT "fix" by loosening the trust parser. Recorded, not an action item. |
| R14 | Item 2 review M-6 (Panel preview fallback, production-unreachable) | **OPEN** (no action) | — | Noted, production-unreachable. No action. |
| R15 | Item 2 review L2 (extra operating-clock evaluations per Drive) | **OPEN** (Windows watch) | Windows lane | Checklist item 6: watch operating clock cases for freshness side effects during items 2–3. |
| R16 | Item 2 review L3 (procedural serialization / id uniqueness, N-3) | **OPEN** (operator discipline) | Operator (Windows lane) | Checklist item 25: one writer at a time, `stg.tmp` + rename always, P5 receipt checked for id reuse. Concurrent publication remains a live AVAILABILITY hole, not an authorization hole (a swapped file fails format/field checks and refuses). |
| C1 | Operating-home lineage / policy-2 | **OPEN** (carried, triaged in Item 3 §4.5) | Design owner | AFFECTS activation evaluation (not the interface): unadopted lineage or unconfirmed policy-2 authority → `ClockAuthorized` fails → Observe. Mitigation: Timer adoption + policy confirmation BEFORE activation (checklist items 7, 21). Must not be settled by code change alone. |
| C2 | Legacy acquisition | **OPEN** (carried, triaged in Item 3 §4.5) | Design owner | AFFECTS activation evaluation only: legacy-branch Live requires legacy authorization; failure → Observe. Mitigation: mode-selected (never fallback, never OR) selector. Loader/staging/Confirm/latch/predicate shape unchanged. |
| C3 | Latch Q1–Q3 / L6–L7 (general latch questions) | **OPEN** (carried, triaged in Item 3 §4.5) | Design owner | UNRELATED to activation authorization as implemented: activation revocation latch is its own flag (`m_production_latched`), not older latch state. Re-check condition: any future change to general latch semantics must re-check interaction with `m_production_latched` before it can be claimed activation-safe. |
| C4 | 768 / stored-head / 48 h budget | **OPEN** (carried, triaged in Item 3 §4.5) | Design owner | UNRELATED to activation as implemented: loader/staging/Confirm/latch/predicate do not read them. Fail-closed interaction only: cap/budget hit → clock authorization fails → Observe. A Windows symptom of "installed but Live false with a clock code" should check capacity/budget before suspecting activation. |
| C5 | Operating-home recovery (refused fail-closed) | **OPEN** (preserved, never loosened) | Design owner | Recovery refusal leaves clock unready → Observe. No change by ROUND29; recovery is never loosened to rescue an activation. |
| C6 | Native execution on this closure (all suites) | **OPEN** | Windows lane | No native suite has run on this closure. Recompile FIRST, then affected suites, then full matrix (§7, ROUND30 handoff). |
| C7 | Full matrix / proof / Python on the resulting closure | **OPEN** | Windows lane | Full serial native matrix vs registry 3783, current-source proof revalidation, full Windows Python — all on the resulting closure, never reused from `f6c64e1` or any earlier closure. |
| C8 | Standing gates: real Observe ≥ 2 full server trading days + rollover + accepted setup; C1–C8; final freeze/review/certificate; real installer/monitor runs; real Telegram test | **OPEN** (each needs its own separate go-ahead) | User (go-ahead) + Windows lane (execution) | None performed or newly authorized by ROUND29. Live stays disabled; real Telegram send still requires its own separate permission. |

## 6. Inventory freeze

Method: file-list + content comparison (SHA-256) against the
pre-ROUND29 baseline (the `3f5c321b` tree + the 3 Windows overlay
docs at `f6c64e1`, listed below as baseline additions, not
ROUND29 changes). The local trees have no `.git` metadata, so
this is file-list/content/blob evidence, NOT a git diff — the
push-time remote diff against base `f6c64e1` remains owed, and
no push is pre-authorized for ROUND29. Cache noise excluded
(`__pycache__`, `.pytest_cache`, `.ruff_cache`, `*.pyc`); those
caches changed during test/Ruff runs and are not deliverables.

### 6.1 Baseline additions at f6c64e1 (Windows overlays, NOT ROUND29 work)

| File | Role |
|---|---|
| `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND29.md` | Windows ROUND29 launch handoff (overlay). |
| `docs/handoffs/2026-10-28-az03-native/continuation/round28-windows-results.json` | Windows ROUND28 results (overlay). |
| `docs/handoffs/2026-10-28-az03-native/continuation/round28-windows-diagnostics.json` | Windows ROUND28 diagnostics (overlay). |

### 6.2 Changed files vs baseline (8 files)

| File | ROUND29 change |
|---|---|
| `mt5/Include/AZ03/Activation.mqh` | Item 2 ONLY: new production layer (trust parser, id/window, production slot/staged/live-evaluate, preview, owner-text read, consume). Dormant reader behaviour unchanged. |
| `mt5/Include/AZ03/Controller.mqh` | Item 2 ONLY: Activation + ClockProducer includes; production slot/staged/trust/latch members; `ClockAuthorized`, `BindClockObservationSource`, `RefreshProductionTrust`; mode-disjoint `EffectiveLive`; branch-mapped telemetry; Drive binding re-attempt + trust re-read; `Apply` activation/activation_revoke branches + C6 consume; `ReviewProductionActivation` / `StageProductionRevoke`; Panel routing. |
| `mt5/Include/AZ03/Panel.mqh` | Item 2 ONLY: `activation_id`/`activation_preview`/`activation_review`/`activation_revoke_review` fields; `activation`/`activation_revoke` Stage allowlist; verbatim preview display; `Preview()` getter; ReviewActivation/RevokeActivation buttons staging nothing themselves. |
| `mt5/Tests/AZ03/ControllerCases.mqh` | Item 2 ONLY: new `AZProductionActivationCases()` (+57 asserts, §1); dormant cases unchanged (40). ROUND27 fix line 1052 intact (6-arg call verified, §2.4). |
| `mt5/Tests/AZ03/suites.json` | Item 2 ONLY: controller 344 → 401; every other suite untouched; total 3726 → 3783. SHA-256 `7156a874…` (§1.1). |
| `src/az03_native/activation.py` | Item 2: production mirror (trust parser, id/window, selector, `ProductionActivation` state machine; dormant dict additively gains `review_key_id`/`verifier_source_sha256`). Item 3: I-1 fix ONLY in `confirm()` (~lines 626–695, §2.3). No other behaviour change. |
| `tests/test_az03_native_activation.py` | Item 2 ONLY: pins 401/3783 + derivation comment (incl. the M-4 "400" comment typo, §2.4); dormant-assertion supersession (reader now wired via production loader, Tester gate preserved). Dormant 40-count assertion unchanged. |
| `tests/test_az03_native_controller_p4_diag.py` | Item 2 ONLY: pins 401/3783 + derivation comment. P4 diagnostic itself adds no assert. |

### 6.3 New files vs baseline (9 docs + 3 code/test)

| File | Role |
|---|---|
| `docs/handoffs/2026-10-28-az03-native/continuation/round29-item1-activation-design.md` | Item 1 design (revised, re-review ACCEPT WITH LIMITATIONS). |
| `docs/handoffs/2026-10-28-az03-native/continuation/round29-item1-design-review.md` | Item 1 design review (FAIL). |
| `docs/handoffs/2026-10-28-az03-native/continuation/round29-item1-design-rereview.md` | Item 1 design re-review (ACCEPT WITH LIMITATIONS). |
| `docs/handoffs/2026-10-28-az03-native/continuation/round29-item2-activation-report.md` | Item 2 implementation report. |
| `docs/handoffs/2026-10-28-az03-native/continuation/round29-item2-implementation-review.md` | Item 2 implementation review (ACCEPT WITH LIMITATIONS). |
| `docs/handoffs/2026-10-28-az03-native/continuation/round29-item3-monitor-policy-report.md` | Item 3 monitor/startup + checklist + policy reconciliation report. |
| `src/az03_native/monitor_activation.py` | Item 3 NEW (374 lines): monitor view, clock health, pre-expiry alert, startup validation, diagnostic sanitizer. |
| `tests/test_az03_native_monitor_activation.py` | Item 3 NEW (276 lines, 9 tests). |
| `tests/test_az03_native_activation_production.py` | Item 2 NEW (33 tests); Item 3 extended it (I-1 revalidation cases + closure test probing Confirm + missed Review paths). |

Removed files vs baseline: **none**. Deliberately unchanged
(verified by hash): all other production `mt5/Include/` files;
all guards, gates, and error expectations; the runner;
`tests/test_az03_native_certificate.py` (61 tests pass, untouched
by ROUND29 except as a targeted-run member); the trust pin
(EMPTY); all other native files and their literal counts (§1.1).

### 6.4 Sqlite side effect — checked, no restoration needed

Task D's full Python run was checked against the baseline copy:
`data/processed/nas100.sqlite` in this tree is byte-identical
to the `3f5c321b` baseline copy (SHA-256
`89660043f2082f7c917bf3acbd245cc1bc69f049d28b603533922510c5a096b2`,
same mtime, 102400 bytes), and no `-wal`/`-shm` sidecars are
present in `data/processed/`. The runs in this round did not
mutate the fixture, so **no restoration was performed and none
was needed** — this is a verified observation, not a claimed
restoration. If any later run mutates it, it must be restored
byte-identical from the baseline copy and the sidecars removed
before delivery, and that action disclosed.

## 7. Acceptance-policy reconciliation (carried honestly)

### 7.1 What this round verifies (exact)

- Design: ACCEPTED after redesign + re-review (Item 1
  re-review, ACCEPT WITH LIMITATIONS) — a design verdict, not
  a code verdict.
- Implementation (Item 2): ACCEPTED WITH LIMITATIONS (Item 2
  implementation review) — the limitations are §5 of this
  review, not waived by Task D.
- Monitor/policy (Item 3): I-1 FIXED (§2.3) + Python
  monitor/startup logic + 28-item Windows checklist + policy
  reconciliation. Registry 401/3783 UNCHANGED by Item 3.
- This review (Task D): the recount (§1), the targeted 134 and
  full 1291/147/183/35 Python reproduction (§3), scoped Ruff
  clean (§4), the matrix (§5), and the inventory (§6).
- Targeted Python as run on Linux: 134 passed. Full available
  Python as run on Linux: 1291 passed / 147 failed / 183 errors
  / 35 skipped — NOT quotable as a pass, all non-passing
  classified environmental/pre-existing (§3.2).

### 7.2 What this round does NOT verify (exact — nothing softened)

- Native compile/runtime on ANY closure — NOT RUN on Linux,
  never claimed otherwise. The ROUND29 closure (401/3783)
  awaits Windows recompile + matrix (ROUND30 handoff items 1–6).
- True production-path behavior — the harness cannot execute
  `MQL_TESTER == 0`, so native Apply / RUL-L1 guard /
  preview-builder output / C6 rename / Drive latch proof is
  Python-only plus Windows manual steps still owed (Item 3
  checklist items 7–19, item 20 acknowledgment). No claim that
  native proves the Apply branch, the RUL-L1 guard, the preview
  builder, or the Drive latch may be made (I-2).
- Real Observe ≥ 2 server trading days + rollover + accepted
  setup — NOT done, NOT claimed.
- C1–C8 — NOT done, NOT claimed; trust pin EMPTY; no valid
  capability can be produced today, so the production loader
  would refuse every real attempt at the trust step today.
- Freeze / independent final review / release certificate —
  NOT done, NOT claimed. This review is the ROUND29 whole-return
  review; it is not a release certificate and not a final review
  of the whole closure for release.
- Real installer/monitor runs (beyond the existing
  monitor-only scaffolding, never run for real) — NOT done,
  NOT claimed, except as specified for Windows in the ROUND30
  handoff.
- Real Telegram send — NOT done, NOT claimed, NOT authorized
  (separate permission required).
- The §7 scratch diagnostic repair/rerun and any callback-bound
  ratification — DEFERRED per steering, NOT done, NOT claimed;
  the ~25–26 s synthetic-fixture callback latency remains an
  open diagnostic item, and the unratified 30000 ms
  fixture-only bound remains unratified.

### 7.3 What remains USER-ONLY (exact)

- O9 explicit activation decision: producer-side
  `request_activation` (`activate_live` +
  `operator_confirmed is True`) AND in-terminal Panel
  Review→Confirm for activation. No code makes this decision.
- Trust ceremony material O1–O8, including the pin (still
  EMPTY): reviewer identity (C1), key fingerprint via a second
  channel (C2), out-of-bundle trust decision record (C3), pin
  into reviewed verifier source (C4), second-channel pin
  verification + fresh trust record over the FINAL FROZEN tree
  (C5), dependency pin audit (C6), fresh certification only
  with the current approved record and a review signed by the
  pinned key within 90 days (C7), revocation procedure
  including demonstrated stale-copy refusal (C8).
- O15 at activation time: trust-file provisioning from the C5
  record via the second channel AND the Confirm-time
  character-for-character FULL-hash comparison + attestation.
  Without the comparison, Confirm is anti-automation only,
  not anti-forgery.
- Operator Import/Commit for migration (O10, MT5 only,
  separate authorization) — activation does not grant it.
- Live decision itself (going Live after all of the above) —
  implementing the path is NOT enabling Live.
- Acceptance-policy decision O12: whether ≥ 2 server trading
  days + rollover + accepted setup remain preconditions, are
  waived by explicit user decision, or are replaced — recorded
  honestly with the decision-maker named. Until that decision
  is recorded, the honest description is: "Live mode has not
  been accepted as validated; Observe acceptance evidence
  outstanding." Task D does not pre-decide O12.
- Windows/MT5 verification O14 (ROUND30 handoff items 1–6 at
  minimum, items 7–28 in full before any production-path or
  Live claim).

## 8. Deliverables and files Task D could not change / left out

Task D deliverables (this round, in
`docs/handoffs/2026-10-28-az03-native/continuation/` unless
noted):

- `round29-taskd-review.md` (this review)
- `round29-return-status.json` (return status; status stays
  `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`)
- `round29-final-tree-hash.md` (final tree hash note; the
  authoritative hash lives there, computed AFTER the last
  content write — see that note for the method and the count)
- `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND30.md`
  (Windows-lane-first handoff)

No file was left out for a task reason, and no file Task D was
authorized to change could not be changed: Task D's authorized
scope was deliverable writes only, and all four were written.
Files deliberately NOT changed by Task D: every Item 1/2/3
source, test, native, and report file (including the M-4
comment typo, §2.4, carried open rather than silently fixed);
every older tree; the sqlite fixture (§6.4, unmutated).

## 9. Honesty statement

- Live is DISABLED. Implementing the activation path (Item 2),
  the monitor/startup flow (Item 3), and this review (Task D)
  is NOT enabling Live: without O1–O8 there is no pinned key,
  no approved trust record, and no passed certificate, so no
  valid capability can be produced at all.
- No Observe, signing, or certificate evidence was created,
  claimed, or implied by this review. No native result was
  observed on this closure anywhere, and none is inherited
  from ROUND28 or any earlier closure.
- No push was made or attempted (not pre-authorized for
  ROUND29). The push decision belongs to the coordinator after
  this review, and any future push manifest must be built from
  §6 (release source + docs in §6.2/§6.3, excluding cache
  noise), with the push-time remote diff against base `f6c64e1`
  still owed.
