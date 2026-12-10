# ROUND18 Task D — WHOLE-RETURN REVIEW

**Role:** ROUND18 Item 6 / Task D reviewer (single worker, no subagents).
**Tree:** `~/workspace/az03/5e67416/` only (base
`5e67416250fd8e42281a8410da4912f6b2930775`, branch
`feature/az03-native-mql5`, repo `nad1011/indicators`). No older tree was
touched. No push, no Live, no production EA attach or AlgoTrading change,
no migration commit (Observe-only), no real Telegram send, no real
trade/SLTP, no trust-key action, no guard loosened, no native case marked
passed, no Astra model selected.
**Status decision: `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`** (reasoning
in §8). This is a code-review return, not release certification, not native
acceptance, not Observe acceptance, and not Live readiness.

## 0. What was read and re-checked

Read in full: `CONTINUE-HERE-ROUND18.md` (including its Return contract),
`round18-baseline-note.md`, and every ROUND18 report/review in
`continuation/round18-*.md` (Item 1 report + review, Item 2 report + review,
Item 3 report + review, Item 4 report + review, Item 5 report + review).
Claims below were re-checked from source where the task required it
(greps, literal counts, `suites.json` arithmetic, Python runs, Ruff,
secret scan), not inherited from the item reports. Where a claim could not
be verified in this tree (no `.git` metadata, no pristine baseline copy),
that is stated as a caveat, not papered over.

Two process notes for the coordinator:

- An early full-Python attempt in a first isolated venv produced
  248 failed / 2618 passed / 105 errors, but that run was corrupted by
  `/tmp` filling up (512 MB tmpfs: a 358 MB venv plus pytest tmp files).
  That figure is **discarded and must not be quoted**. The quotable full
  run is the clean lean-venv run in §2 (reproduced twice for its headline
  counts before the `ijson` addition, and once after it).
- This review's own Python runs regenerated `__pycache__` artefacts in the
  tree (as prior items' runs did). They are test-run artefacts, not source
  changes, and must be excluded from any push diff (see Item 2 F5, carried
  below). The tree hash in §7 excludes `__pycache__/`, `.pytest_cache/`,
  `.ruff_cache/`, `.tmp/`, and `*.pyc`.

## 1. RESOLUTION AUDIT

Notation: **RESOLVED** = fixed in code and verified here, or corrected in
the report and verified here. **OPEN** = still owed, with owner. No
blanket PASS is given: every unimplemented or unproven authorization path
is named OPEN below.

### 1.1 Item 1 limitations L1–L3

| # | Finding | Verdict | Evidence / owner |
|---|---|---|---|
| L1 | Native compilation unproven | **OPEN** (Windows operator) | The two compile fixes remain code-level only. No MT5/MetaEditor exists here. Windows must re-run the guarded integration invocation (`.tmp\round14-validation\run-native.ps1 -Suite clock_integration -Tag round17-integration01`) and report the compiler result. Until then errors 199/256/200 are addressed by signature/declaration evidence only. |
| L2 | No baseline diff in this tree | **OPEN** (parent/coordinator at push time) | Tree carries no `.git` metadata and no pristine baseline copy. Every "changed-file" and "whitespace-only" claim in Items 1–5 was verified by current-state inspection (line contents, greps, counts, mtimes) plus the implementers' file lists, not by byte-diff. The push-time diff against remote head `5e67416` must confirm the file set before any push. |
| L3 | 3650/3677 remains a prediction | **OPEN** (Windows operator) | Registry arithmetic checks out (§4), but no observed native count exists on this closure. |

The Item 1 fixes themselves were re-verified in current source:
`ClockProducerCases.mqh:586` is 4-argument against the 4-parameter
`Configure` signature, and `scleases` occurs zero times in `mt5/`.

### 1.2 Item 2 findings F1–F5

| # | Finding | Verdict | Evidence / owner |
|---|---|---|---|
| F1 | `StageClockCandidate` mislabelled as "the production Panel route"; `Panel.PublishStagedCandidateRequest` test-only; two construction sites can drift | **RESOLVED as wording; structural risk OPEN** | Wording correction verified actually present in `round18-item2-report.md`: §(a) step 4 now states `StageClockCandidate` "is NOT a production route: it has zero callers and is an available-but-unwired API", the repair heading is "Callable repair method (CORRECTED: not an operator-invokable step)", and both call-site bullets name ChartEvent → `PublishStagedClockCandidateRequest` → `PublishClockCandidateRequest` → `Panel.PublishCandidateRequest` as the real route. Code comments agree (`Controller.mqh:482,766-770`). Grep here confirms: `StageClockCandidate` has zero callers (definition + comments only); `Panel.PublishStagedCandidateRequest` callers are native integration tests only (`ClockIntegrationCases.mqh:1008,1205,1212`); the real production caller chain is `Controller.mqh:1112` (ChartEvent Review branch) → `:783` → `:793`. The **structural drift risk itself stays OPEN** (service/EA owner): two candidate-construction sites (`Controller.mqh` vs `Panel.mqh:148`) still exist and can drift; neither site was deleted or rewired, by design. |
| F2 | Failed-publication seam: stage kept, flag clear, later bare Confirm passes via legacy absent path | **RESOLVED in code by Item 3 (g)** — with one ratification gap (see §1.3, Item 3 Finding 5) | Latch verified in current source: `Panel.mqh:43,52,76,97,113-114,116` (`m_candidate_publish_failed`, set only on `PublishCandidateRequest` failure, cleared on success/Stage/Cancel, kept by Confirm) and `Controller.mqh:514-515` (latch gate refusing with `operating_candidate_publish_failed`, only in the file-absent branch, after the published gate). The gate itself is code-reviewed only, not natively asserted (see §1.3). |
| F3 | `Loop.RepairPolicyExport` mislabelled as service-program-called at startup | **RESOLVED as wording; unwired callable OPEN as a route** | Wording correction verified in `round18-item2-report.md` (heading, paragraph, call-site bullets all name `ConfigureProducer`'s automatic verify-or-repair as the executable path). Grep here confirms: `RepairPolicyExport` (`Loop.mqh:985`) has zero callers; its callee `AZRepairPolicyExportFromJournal` (`ClockProvisioning.mqh:561`) keeps its production caller via verify-or-repair (`:592` ← `Loop.mqh:864`). There is still **no operator trigger** for the standalone repair step (service owner, future wiring) — the executable path is the automatic startup sequence, and it must be described that way. |
| F4 | Python mirror diverges on journal-absent default (mirror refuses by default; native takes descriptor-only branch) | **OPEN** (mirror owner) | Still present in current source: `clock_adoption.py:515` (`allow_descriptor_only=False` default) with mode `"descriptor_only_retained_open"` only on explicit opt-in (`:540-558`). Native's riskier default is therefore tested only via the opt-in flag, not as the default path. Direction is fail-closed for the mirror, so this does not overturn code acceptance, but the divergence is real and must travel with the mirror. |
| F5 | `__pycache__` artefacts carry Item 2 strings; baselines unverifiable in-tree | **OPEN** (parent/coordinator at push time) | Artefacts exist and were regenerated by this review's own runs. Exclude `__pycache__`/`*.pyc` from any push diff. Baseline/delta claims remain unverifiable in-tree (see L2). |

### 1.3 Item 3 minors (Findings 1–5)

| # | Finding | Verdict | Evidence / owner |
|---|---|---|---|
| 1 | Python mirror compares WHOLE replayed coverage, not the candidate segment; on a combined recovery store native passes while the mirror refuses; mirror (b) test uses a separate candidate store | **OPEN** (mirror owner) | Still present: `clock_adoption.py` `validate_candidate_proof` compares `cursor.ready_coverage()` (whole) to the claim and requires empty replayed coverage when no claim is given; no segment comparison exists in the mirror. Native segment semantics are verified (`OperatingClock.mqh:1818` `VerifiedCoverageForLineage`, called by `ClockProvisioning.mqh:472`). Mirror direction is fail-closed (false refusal, not false authority), and the mirror has no production caller, so this does not block code acceptance — but the mirror must gain a segment comparison or carry an explicit "candidate-stream-only, not combined-store" limitation. It currently does neither in code. |
| 2 | Item 3 (b) "RESOLVED" downgraded: native tests prove the candidate-gate shape only; full Controller `clock_recovery` Confirm remains OPEN | **OPEN as a full path; labelling correction still owed** (Windows lane for the test; report author for the label) | The Item 3 report's summary table still says (b) "RESOLVED in code" without the gate-shape qualifier (its limitation 7 qualifies it, but the table does not). What exists and is verified: the gate-shape tests (`round18_item3_recovery_candidate_validate_pass` / `without_transition_refused`). What does **not** exist: a full Controller `clock_recovery` Confirm test (commit, `StageWithCheckpoint`, preserved-operating-coverage install). No downstream handoff may quote (b) as proving the recovery Confirm path. This review's ROUND19 handoff states the gate-shape limit explicitly. |
| 3 | Safety-case leg (i) overstatement: "startup happens once per service start" holds only on success; failed startups retry `ConfigureProducer` on the next clock Step (60 s cadence) | **OPEN — wording uncorrected** (service owner / report author) | The Item 3 report still says at §(e) "startup happens once per service start, not once per Step". Each attempt is still bounded and fail-closed, so this is not a safety defect — but the availability cost under persistent failure is recurring, not one-time, and a long replay on a failing home delays that Step's delivery/calendar actions each time. Correct the sentence to "once per successful start; failed startups retry on the next clock Step" before reuse. |
| 4 | Corrected Item 2 bullets' line citations are stale (Item 2-era numbers) | **OPEN — citations still stale** (report author) | Verified still stale in `round18-item2-report.md:342-347`: it cites `PublishClockCandidateRequest` at `Controller.mqh:766`, `PublishStagedClockCandidateRequest` at `:759`, `StageClockCandidate` at `:747`, `Panel.PublishCandidateRequest` at `Panel.mqh:97`, `AZRepairPolicyExportFromJournal` at `ClockProvisioning.mqh:537`. Current actuals (Item 3 review §(f), re-confirmed here for the key sites): `:793`, `:783`, `:771`, `Panel.mqh:111`, `ClockProvisioning.mqh:561` respectively. Substance is correct; the pointers will mislead the next verifier if reused uncorrected. Refresh before the return handoff quotes them. (This review quotes current actuals, not the stale ones.) |
| 5 | Latch semantics lack recorded ceremony-design-owner approval; recovery sentence should state the refused stage is already consumed, so recovery needs a fresh Stage | **OPEN** (ceremony-design owner) | No ceremony-design-owner ratification appears in any ROUND18 report, review, or code comment found here; the Item 3 report records only that the ceremony-design owner "owns any future change to the latch semantics". The latch is fail-closed in direction, narrow in scope (only `clock_lease_policy`/`clock_recovery` Confirm paths read it), and has explicit escapes (Cancel + fresh Stage, or fresh Stage + successful republication) — but it is a deliberate semantic tightening of operator workflow (a persistently failing publication blocks Confirm of that stage until republication or abandonment), so it must be ratified by the ceremony-design owner before any handoff describes the ceremony as design-approved. The "re-Review to republish" shorthand must also be corrected to "fresh Stage (via ReviewFile) + republish", because `Panel.Confirm` consumes the stage before `Apply` runs. |

### 1.4 Item 4 findings F1/F2 and M1–M3

| # | Finding | Verdict | Evidence / owner |
|---|---|---|---|
| F1 | Tick 1 / first-drive History fields vacuous (0→0 by construction); only Tick 2's delta discriminates | **RESOLVED in the report** (correction verified) | The Item 4 report carries an explicit CORRECTION NOTE (2026-10-31, report-only, no fixture code changed) and corrected §2.2 text: Tick 1/first-drive History deltas "are vacuous (0→0 by construction) and must not be interpreted; only Tick 2's delta discriminates". The optional Tick 1 counter reset was deliberately NOT implemented (resetting would enable the `Advance()` side effect on any successful Tick 1 `History()` call, which cannot be proven nil from code alone); it remains an open option for the Windows lane with exact lines in §2.2. Windows must use the corrected reading. |
| F2 | §5 H2 "later Ticks also false with the same code" wrong after poisoning (later Ticks return generic `controller_storage_or_startup` with stale health) | **RESOLVED in the report** (correction verified) | Same CORRECTION NOTE + corrected §5: after poisoning, later Ticks return `controller_storage_or_startup` with stale health, not the original code; H2/H7 evidence is the first-drive line's original code alone. No fixture change was needed (the first-drive line already captures it). |
| M1 | Retained `phase seed` print emits `error.message` (outside the `p4`-line secrecy audit) | **OPEN, disclosed** (Windows lane) | Pre-existing print retained by design and disclosed in both the report and the review. No leak demonstrated (sampled seed-path messages are fixed vocabulary), but the Windows lane must keep run roots local and never paste journals regardless. |
| M2 | No monotonic elapsed on phase Timer/Tick lines (only Init and local-input loads carry elapsed) | **OPEN, limitation noted** (coordinator) | The report does not claim per-Tick elapsed, so this is a limitation, not a false claim. Only if Windows needs inter-Tick stall timing, add elapsed brackets to the phase Ticks in a follow-up item. |
| M3 | Standalone comparability depends on separate RunRoots and wrapper forwarding of `-P4Standalone` through `run-native.ps1` (absent from this tree, unverifiable here) | **OPEN** (Windows lane) | Report §4 correctly requires distinct `-RunRoot`s. Forwarding through the Windows-local wrapper could not be verified here and must be done on Windows; never edit the fixture to work around the wrapper. |

Item 4's own limitations 1–10 (native NOT RUN, inner-`Load` probes not
implemented, `phase_receipt` proxies only, Poll reason via `inputs`
component only, setup-loop Step attribution last-call only, validator
positive test Windows-only, fragment differences, H4 mechanism / code
mapping / bisection future work) are all carried OPEN with their stated
owners; none was closed by this review.

### 1.5 Item 5 limitations

Item 5's verdict (PASS, no-correction finding) is confirmed as far as
this review re-checked it: the hand re-derivations in the Item 5 review
(58/65/105/108/86 → 256/259; ceilings Common ≤ 60 short / ≤ 57 long;
boundary 172 accepts / 173 refuses) were not re-derived a third time
here, but the code-agreement points it relies on (single `\Files\`
addition, capacity predicates, store-boundary preflight, candidate-publish
order) are consistent with the Item 2/Item 3 code verified above, and
its focused Python set re-ran clean in this review's focused runs (§2).
Its limitations are carried OPEN:

| # | Limitation | Owner |
|---|---|---|
| 1 | Native proof still missing (all path-bound native asserts NOT RUN; compilation unproven) | Windows lane |
| 2 | Machine-dependent ceilings (short positives fit only while Common data ≤ 60, long ≤ 57; refusals on longer-Common machines are fail-closed, not regressions — but the Windows report must state the machine's Common length) | Windows lane |
| 3 | Loop separator over-count (Loop's direct check is stricter than the store boundary by the number of trailing separators, fail-closed only) — no action unless a trailing-separator Common path is ever observed; do not "fix" blind to a native run | Windows lane, only if observed |
| 4 | Pre-existing Python drive-letter divergence (Python accepts non-letter drive prefixes native refuses; ROUND16 P1P3 review M1) — not a path-arithmetic error, not fixed here | Next Python mirror worker |
| 5 | Historical 259-bound text (ROUND14/15 documents) is superseded history, intentionally left unedited | No owner, no action |

### 1.6 Authorization paths — explicit OPEN list (no hiding)

These paths are unimplemented, unwired, or unproven in code, and each
stays OPEN by name:

1. **Full Controller `clock_recovery` Confirm** — gate shape only (Item 3
   Finding 2). Owner: Windows lane (test) / whoever next touches recovery.
2. **Producer candidate mode (Section C L5)** — `PublishClockCandidateResult`
   is wired and gated, but no producer candidate mode exists to mint a
   valid candidate frame; a ready frame is refused by design, and Step
   deliberately does not call it. The ceremony is end-to-end for the
   authorization leg only, not for candidate production. Owner: service
   owner.
3. **Controller latch gate end-to-end** — Panel latch mechanics are
   natively asserted (NOT RUN); the three-line `ClockCandidateCheck`
   latch gate is code-reviewed only, and no native test drives a full
   Controller Confirm with the latch set (controller suite uses
   executed-count semantics). Owner: Windows lane (real-run confirmation).
4. **Latch semantics ratification** — see §1.3 Finding 5. Owner:
   ceremony-design owner.
5. **Authority loading on journal-absent homes** — RETAINED-OPEN:
   descriptor-only loads are the gate, and must never be presented as
   journal-tip proof. Closure needs real-host confirmation that the
   service home IS the EA owner directory, after which the
   `Loop.mqh` else-branch must refuse. Owner: Windows lane.
6. **Standalone operator repair trigger** — `RepairPolicyExport` is an
   unwired callable; the executable path is `ConfigureProducer`'s
   automatic verify-or-repair at startup. Owner: service owner (future
   wiring).
7. **Staged service startup** — NOT implemented (single-shot `Begin` +
   single-shot restore replay remain at startup under the documented
   safety case, corrected per §1.3 Finding 3). Owner: service owner
   (future enhancement with pending-state plumbing).
8. **Wrapped-head 768 / 48-hour bound** — no bound adopted; decision
   OPEN (see §8). Owner: design owner.
9. **P4 diagnosis-driven repair** — the six controller phase failures
   and ~299 s delay are UNRETESTED on this closure; the Item 4 fixture
   is diagnostic only. Any repair is later work, only after Run A +
   Run B return the §5 fields. Owner: coordinator, then a future
   implementer.
10. **Python mirror segment parity** — see §1.3 Finding 1. Owner: mirror
    owner.

## 2. FULL PYTHON ATTEMPT (complete checkout)

### 2.1 System Python — BLOCKED at collection (exact)

Command (tree root `~/workspace/az03/5e67416/`):

```text
python3 -m pytest -q
```

Result: **interrupted at collection — 161 errors, 3 skipped, 0 tests run**
(13.28 s, Python 3.12.3, system pytest 9.2.0). Root cause, sampled from
the first errors: `ModuleNotFoundError: No module named 'backtesting'`
(`src/indicators/strategies.py:7`, reached via `test_research.py` and
via the legacy `test_h1_m5_*` chain). System Python has numpy/pandas/
pytest but lacks the project's declared dependencies. This is an
environmental block, not a code failure — but it is recorded exactly,
not softened. (Note: the earlier ROUND14 description "missing legacy
`test_h1_m5` modules" does not match this tree: those modules exist
here; the blocker is the missing `backtesting` package they import
through.)

### 2.2 Isolated venv — full run (quotable, with classification)

Venv (never inside the tree): `/tmp/az03-r18-venv` (lean rebuild with
`--system-site-packages` after the first venv filled `/tmp`; see §0).
Installed into it, and only these: `pytest`, `ruff`, `backtesting`,
`python-dotenv`, `cryptography`, `plotly`, and (after the first clean
run showed it) `ijson>=3.3,<4` (declared research optional dependency).
All are declared project dependencies in `pyproject.toml`; no other
package was added.

Final full command (test tmp redirected outside the tree to avoid
refilling the 512 MB `/tmp` tmpfs):

```text
cd ~/workspace/az03/5e67416
TMPDIR=/home/hatch/.tmp-r18-pytest /tmp/az03-r18-venv/bin/python -m pytest -q --tb=no -rf -p no:cacheprovider
```

Final result (after `ijson` installed):

```text
2850 passed, 99 failed, 36 skipped, 22 errors in 77.32 s (total 3007)
```

The pre-`ijson` clean run gave 2838 passed / 111 failed / 36 skipped /
22 errors (same total); `ijson` moved 12 cross-asset tests from failed
to passed. The headline counts were stable across the two clean runs
for the non-cross-asset groups. **This is NOT a full pass, and must
never be presented as one.** Windows' 2958/22/0 validates the ROUND16
closure, NOT this closure, and is never used here as evidence for this
closure.

### 2.3 Classification of EVERY failure and error in the final run

Total non-passing: 99 failed + 22 errors = 121. Grouped by root cause
(sampled with `--tb=line`/`--tb=short` per file; counts sum exactly):

| Cause | Count | Detail |
|---|---|---|
| Missing Windows-local frozen reference manifest `.tmp/az03-native-reference-final/manifest.json` (absent from this partial tree by design — `.tmp` was skipped by the original fetchers; baseline note) | 76 failed + 22 errors = 98 | Failed: migration_strict 37 (34 × `ValueError: missing or oversized migration input` at `migration.py:99` reading the REFERENCE file + 3 regex-pattern mismatches downstream of the same missing file), observe 17, migration_native 8, stage4_signed_review 4, order_block 2, h1 2, stage3_identity 2, broker_sessions 1, migration 1, contracts 1 (vectors subprocess → same FileNotFoundError), ifvg 1. Errors (fixture/setup): installer 12, migration_receipt 8, strategy 2. All are the same missing artifact, not ROUND18 code. Windows, which holds the manifest, must re-run these; they cannot pass on this machine as constituted. |
| Missing `powershell` (Windows-only tool) | 11 failed | runner 7, service_contracts 3, execution 1 — all `FileNotFoundError: 'powershell'`. Environmental, Windows-only. |
| Windows-only runtime APIs | 2 failed | mt5_telegram 1 (`ctypes` has no `windll` on Linux), recent_minute_acquisition 1 (`No module named 'MetaTrader5'`). Environmental, Windows-only. |
| Subprocess environment (PYTHONPATH not propagated) | 4 failed | cli 4: tests spawn `scripts/run_research.py` via a subprocess Python that lacks `src` on its path (`ModuleNotFoundError: No module named 'indicators'`). Verified: the same file passes (4 passed) with `PYTHONPATH=<tree>/src`. Test-harness environment artifact, not ROUND18 code. |
| Missing research data files (not in this tree) | 3 failed | cross_asset_strategy_transfer 3: `reports/nas100/earned-target-monthly/declaration.json` and `reports/cross-asset/all-strategies-20261013-review/reviewed-source-bindings.json` absent. Environmental (missing data, not code). |
| **Genuine assertion failures on ROUND18 closure — stale suite-arithmetic expectations** | **3 failed** | **service_s3 2 + service_s2 1. These ARE failures on ROUND18 code counts and are named as such, not buried in "environmental".** `test_az03_native_service_s3.py`: `assert 160 == 151` and `assert 12 == 11` — the tests expect the pre-ROUND18 ServiceRuntime literal count (151), but Items 2+3 added 9 asserts (6 + 3) making it 160. `test_az03_native_service_s2.py`: `assert (145 + 160) == 296` — expects 296, but 145 + 160 = 305. The native side is correct (160 literals verified in §4); the Python expectations were never updated for ROUND18. Owner: whoever next touches the service suites — update the expectations to the ROUND18 counts (and re-check the second s3 figure, 12 vs 11, at the same time). Until fixed, the Python suite cannot be green on this closure even after all environmental exclusions. |
| **Total** | **99 failed + 22 errors** | 76 + 11 + 2 + 4 + 3 + 3 = 99 failed; 22 errors all manifest-rooted. |

Skips: **36 skipped** in the final run (pre-existing opt-in/native/
browser lanes per prior rounds; no ROUND18 test file contributes a
skip — the Item 2/3/4 focused files pass with 0 skipped, see below).
Skip reasons were not individually enumerated in the `--tb=no` run and
are not claimed individually here.

### 2.4 ROUND18 focused Python — all pass (not a substitute for §2.2)

```text
/tmp/az03-r18-venv/bin/python -m pytest tests/test_az03_native_round18_item2.py \
  tests/test_az03_native_round18_item3.py tests/test_az03_native_controller_p4_diag.py \
  tests/test_az03_native_path_bound_p1p3.py tests/test_az03_native_sectionC.py \
  tests/test_az03_native_clock_adoption.py -q
→ 117 passed in 0.74 s (isolated venv; Item 2: 14, Item 3: 10, P4 diag: 6,
   path_bound: 19, sectionC: 28, clock_adoption: 40 — all 0 failed, 0 skipped)
```

These confirm the ROUND18 Python mirrors and fixture contracts; they do
not validate native execution and do not offset the §2.3 failures.

## 3. RUFF

Scoped ROUND18 command (venv Ruff; bare `ruff` is not on PATH here, so
the module invocation is used, as in prior items):

```text
/tmp/az03-r18-venv/bin/python -m ruff check src/az03_native/clock_adoption.py \
  src/az03_native/clock_producer.py src/az03_native/service_contracts.py \
  src/az03_native/fixtures.py src/az03_native/migration.py \
  tests/test_az03_native_round18_item2.py tests/test_az03_native_round18_item3.py \
  tests/test_az03_native_controller_p4_diag.py tests/test_az03_native_sectionC.py \
  tests/test_az03_native_path_bound_p1p3.py
→ All checks passed!
```

A narrower scoped run (adoption, producer, Item 2/3 tests, P4 test,
fixtures) also passes.

Full-project command:

```text
/tmp/az03-r18-venv/bin/python -m ruff check src tests scripts
→ Found 165 errors.
```

All 165 are pre-existing and outside ROUND18 scope: 44 in
`scripts/cross_asset_accounts.py`, 39 in
`scripts/cross_asset_older_sources.py`, 31 in
`scripts/render_cross_asset_all_strategies.py`, 19 in
`scripts/run_cross_asset_all_strategies.py`, 11 in
`scripts/cross_asset_sources.py`, plus smaller counts in other
cross-asset/H1 research scripts and 2 in
`tests/test_cross_asset_strategy_transfer.py`. **Zero** Ruff errors
are in any ROUND18-touched Python file (grep of the full output for
`round18`, `clock_adoption`, `clock_producer`, `fixtures.py` returns
nothing). The full-project figure is reported for honesty; it is not a
ROUND18 regression and must not be quoted as one.

## 4. NATIVE SELECTORS / COUNTS

**All native cases are NOT RUN here** (no MT5/MetaEditor/PowerShell/
Wine/runner/private state). No native case is marked passed anywhere in
this review. What follows is static reconciliation only.

### 4.1 Registry arithmetic (re-derived, not inherited)

`mt5/Tests/AZ03/suites.json` re-summed from the file (22 suites):

| Suite | case_count | expected_failures |
|---|---|---|
| clock_provisioning | **81** | 0 |
| clock_integration | **84** | 0 |
| services | **357** | 0 |
| controller | **334** | 0 |
| clock_producer | **85** | 0 |
| all other 17 suites | 2736 | (smoke-red 1 expected failure) |
| **Total** | **3677** | — |

The tasked figures are confirmed: provisioning 81, integration 84,
services 357, controller 334, total 3677. The total is the sum of the
registry entries, nothing more.

### 4.2 Literal counts vs registry (kept DISTINCT)

Literal counts below use the reports' method (comment/string-stripped
`AZAssert(` count). The harness adds exactly 1 assert per run
(`actual_native_version`, `AZ03Harness.mq5`), so literal+1 is the
straight-line expectation — and it reconciles only for suites whose
asserts all execute exactly once.

| Suite | Literal | Literal+1 | Registry | Diff (registry − (literal+1)) | Reconciles statically? |
|---|---|---|---|---|---|
| clock_provisioning | 80 | 81 | 81 | 0 | **Yes** |
| clock_integration | 83 | 84 | 84 | 0 | **Yes** |
| clock_producer | 84 | 85 | 85 | 0 | **Yes** |
| controller | 185 | 186 | 334 | +148 | **No — OPEN for Windows observed count** |
| services (4 files: ServiceCases 20 + ServiceDelivery 65 + ServiceOptionalDelivery 52 + ServiceRuntime 160, stripped) | 297 | 298 | 357 | +59 | **No — OPEN for Windows observed count** |
| feed | 71 | 72 | 72 | 0 | Yes |
| replay | 12 | 13 | 13 | 0 | Yes |
| migration | 32 | 33 | 33 | 0 | Yes |
| broker_sessions (2 files) | 132 | 133 | 133 | 0 | Yes |
| smoke | 0 | 1 | 1 | 0 | Yes |
| contracts / h1 / ifvg / strategy / order_block / state / risk / execution / management / observe | — | — | 135 / 118 / 253 / 578 / 431 / 103 / 112 / 234 / 403 / 52 | large positive | **No — loop/vector-driven execution; OPEN for Windows observed counts** |

The non-reconciling suites are not errors: their case functions are
called multiple times or drive asserts from vectors/loops (e.g.
controller subcases run per variant/order; services delivery loops over
endpoints), so the observed count legitimately exceeds the literal
count. But that means **the registry total 3677 cannot be statically
proven from literals for those suites** — it can only be confirmed by
Windows observed counts. This review therefore lists controller,
services, contracts, h1, ifvg, strategy, order_block, state, risk,
execution, management, and observe as **OPEN for the Windows lane with
observed counts**, alongside the clock suites (which reconcile
statically but are still NOT RUN).

### 4.3 ROUND18 delta check (literals, not registry history)

New ROUND18 native asserts found by name grep in current source:

- Provisioning: 5 (`round18_candidate_*` ×2, `round18_published_candidate_*` ×3) — Item 2's +5. Literal 80 = 75 (Item 1 baseline) + 5. ✓
- Integration: 13 (`round18_ordinary_commit_*`, `round18_startup_repairs_*`, `round18_repaired_export_*`, `round18_panel_*` ×2, `round18_production_startup_*` = Item 2's 6; `round18_item3_*` ×7 = Item 3's 7). Literal 83 = 70 + 6 + 7. ✓
- Services (ServiceRuntimeCases only): 9 (Item 2 restart block 6 +
  Item 3 short-root/segment/bound block 3). Literal 160 = 151 + 6 + 3. ✓
  (This is exactly the count the stale Python tests in §2.3 still
  expect to be 151 — the tests, not the native side, are out of date.)
- Controller: 0 new asserts (Item 4 is diagnostic-only: prints, zero
  `AZAssert`; helper `ControllerP4Diagnostics.mqh` contains zero
  executable asserts). Registry controller 334 unchanged. ✓
- Producer: 0 new. ✓

The Item 2/Item 3 registry deltas (+17 then +10, 3650 → 3667 → 3677)
are arithmetically consistent with the verified current registry and
the verified new literals, but the pre-ROUND18 baselines themselves
cannot be re-verified in this tree (no `.git` metadata — see L2). The
services +9 (and hence the services registry 357) additionally rests on
the other services files being unchanged except the Item 3 fixture-root
migration (which adds/removes no asserts) — Windows observed counts
are the authority.

## 5. SECRET SCAN (ROUND18-changed files)

Scanned all files in §6 (production, test, runner, validator, Python
mirrors) for private bindings, journal/ledger content, account numbers,
credentials, keys, tokens with real values, binaries, and `.tmp`
content. Result: **clean**.

- No private binding, journal, ledger, account, credential, key, or
  binary content appears in any ROUND18-changed file or in this
  review's deliverables.
- Hits for words like `credential`/`token`/`secret` are vocabulary only:
  field/class names (`CAZCredentials`, `m_token`), comments describing
  secret handling ("never logs a secret"), and fixture credentials
  whose token value is literally `<redacted>` (e.g.
  `ServiceCases.mqh`, `ServiceDeliveryCases.mqh`,
  `ServiceRuntimeCases.mqh` — all fixture values, no real token).
- P4 diagnostic prints were audited in the Item 4 review and re-noted
  here: `p4` lines print presence/size/lengths, error codes, fixture
  epochs/tickets, and gate codes only — never paths, nonces, binding
  values, or file contents. The one exception outside `p4` lines is
  the retained pre-existing `phase seed` print emitting `error.message`
  (Item 4 M1, disclosed; Windows must keep run roots local).
- Test-only magics in the P4 fixture (9732 local-input, 9744+order
  phase) are synthetic fixture identifiers, not account identifiers.
- No `.tmp` content, no binary, and no Windows-local reference manifest
  is included in any deliverable. `__pycache__` artefacts are excluded
  from the push diff and from the tree hash (§7).

## 6. CHANGED-FILE INVENTORY (ROUND18 vs base 5e67416)

No `.git` metadata exists in this tree, so **no git diff is possible**.
This inventory is the union of the item reports' file lists,
cross-checked by this review's own inspection (current-state contents,
round18 markers, literal counts, mtimes in the ROUND18 window). It is
not diff-proven; the push-time diff against remote head `5e67416` must
confirm it (L2/F5).

### 6.1 Production code (8 files)

| File | ROUND18 change |
|---|---|
| `mt5/Include/AZ03/OperatingClock.mqh` | Item 3 (a): view-row lineage tracking + `VerifiedCoverageForLineage` |
| `mt5/Include/AZ03/ClockProvisioning.mqh` | Item 2 (d) raw-artifact read-back, candidate boundary order, published gate, verify-or-repair; Item 3 (a) candidate-segment equality |
| `mt5/Include/AZ03/Panel.mqh` | Item 2 (a) published flag/digest + staged publication; Item 3 (f) F1 comment correction, (g) attempted-publish latch |
| `mt5/Include/AZ03/Controller.mqh` | Item 2 (a) published gate, staged publication, Review→publish wiring; Item 3 (f) F1 comments, (g) latch gate in `ClockCandidateCheck` |
| `mt5/Include/AZ03/Services/Loop.mqh` | Item 2 (b) restore block + (c) verify-or-repair in `ConfigureProducer`, Step acquisition hook, candidate acquisition/result, repair callable, accessors; Item 3 (d) segment-parsed root in `Configure`, (f) F3 comment corrections |
| `mt5/Include/AZ03/Services/Credentials.mqh` | Item 3 (d) segment-parsed root in `Load` |
| `mt5/Include/AZ03/Ownership.mqh` | Item 3 (d) `AZStorageRootFromHome` + OPEN LIMIT comment resolution |
| `src/az03_native/clock_producer.py` | Item 2 (b) `startup_restore_producer` |

### 6.2 Python mirrors / validator / runner (4 files)

| File | ROUND18 change |
|---|---|
| `src/az03_native/clock_adoption.py` | Item 2 (a/c/d) repair/startup/publish/acquire/gate/result mirrors; Item 3 (a) coverage equality, (g) latch `publish_attempted` |
| `src/az03_native/fixtures.py` | Item 4 validator wiring: standalone define↔flag binding, expected 14 |
| `scripts/test_az03_mql5.ps1` | Item 4 runner switch `-P4Standalone` (controller-only guard, header define, evidence flag); timeout/compile/evidence otherwise unchanged |

### 6.3 Native tests (7 files)

| File | ROUND18 change |
|---|---|
| `mt5/Tests/AZ03/ClockProducerCases.mqh` | Item 1 fix (a) line 586 only (arity) |
| `mt5/Tests/AZ03/ClockIntegrationCases.mqh` | Item 1 fix (b) line 909 only (typo); Item 2 +6 asserts; Item 3 +7 asserts |
| `mt5/Tests/AZ03/ClockProvisioningCases.mqh` | Item 2 +5 asserts (+ `AZProvPadRelative` helper, no asserts inside) |
| `mt5/Tests/AZ03/ServiceRuntimeCases.mqh` | Item 2 +6 asserts (+ fake observation source, restart-home helper); Item 3 +3 asserts |
| `mt5/Tests/AZ03/ServiceDeliveryCases.mqh` | Item 3 (d) fixture root migration only (43-char → 40-char short root); no asserts added or removed |
| `mt5/Tests/AZ03/ControllerCases.mqh` | Item 4 P4 prints + standalone `#ifdef` branch; assert conditions unchanged in meaning; no assert added/removed/reworded |
| `mt5/Tests/AZ03/ControllerP4Diagnostics.mqh` | Item 4 NEW, print-only helpers, zero asserts |

### 6.4 Registry + Python tests (5 files)

| File | ROUND18 change |
|---|---|
| `mt5/Tests/AZ03/suites.json` | 3650 → 3667 (Item 2) → 3677 (Item 3); unchanged by Items 1, 4, 5 |
| `tests/test_az03_native_round18_item2.py` | NEW, 14 tests |
| `tests/test_az03_native_round18_item3.py` | NEW, 10 tests |
| `tests/test_az03_native_controller_p4_diag.py` | NEW (Item 4), 6 tests |
| `tests/test_az03_native_sectionC.py` | Item 1 EOF whitespace only (trailing blank lines removed); no test logic changed |

### 6.5 Documentation (whitespace + reports/reviews)

- Item 1 whitespace-only: `continuation/round16-sectionC-review.md`
  (lines 281, 588 trailing spaces), `continuation/round16-taskP1P3-path-review.md`
  (line 453 trailing space). No other line touched (current-state
  verified; not diff-proven — L2).
- Item 2 report: `continuation/round18-item2-report.md` — created by
  Item 2, then corrected by Item 3 in exactly 5 places (F1/F3 wording
  + latch note; log in the Item 3 report). Its historical limitation
  "Section C M1 not fixed here" was deliberately left as written
  (true when Item 2 was written; Item 3 is the record that M1 closed
  in code). No other previous report was modified by any item.
- Item 4 report: created by Item 4, then corrected by its own review
  cycle via the CORRECTION NOTE + corrected §2.2/§5 (F1/F2, report-only,
  no fixture code changed).
- Created by ROUND18 (reports/reviews, not code): baseline note,
  `round18-item1-report.md`, `round18-item1-review.md`,
  `round18-item2-report.md`, `round18-item2-review.md`,
  `round18-item3-report.md`, `round18-item3-review.md`,
  `round18-item4-report.md`, `round18-item4-review.md`,
  `round18-item5-report.md`, `round18-item5-review.md`, plus this
  review, `round18-return-status.json`, and `CONTINUE-HERE-ROUND19.md`.
- Item 5 changed no code, test, registry, or existing document (only
  its own report).
- Explicitly NOT changed by ROUND18: `ServiceInputs.mqh` (zero P4
  references), `Controller.mqh` production logic beyond the Item 2/3
  wiring listed above, `Types.mqh`, the production EA/service
  programs, any guard/limit constant, the runner's EA-compile block
  and 600 s controller timeout, and any previous ROUND16/ROUND17
  report except the logged Item 2 corrections above.

## 7. STATUS REASONING — see §8 (decision)

The tree hash for this return is in
`continuation/round18-final-tree-hash.txt` (written after the status
JSON; per-file SHA-256 lines, sorted, excluding `__pycache__/`,
`.pytest_cache/`, `.ruff_cache/`, `.tmp/`, `*.pyc`, and the hash file
itself; labelled NOT-FINAL). Any later change invalidates it.

## 8. STATUS DECISION: CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING

**Decision: retain `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.**
`IMPLEMENTATION_REVIEWED_WINDOWS_ACCEPTANCE_PENDING` is NOT reported,
because source work is not complete: the ROUND18 brief's own return
contract requires that any incomplete implementation remain
CODE_INCOMPLETE, and the following incomplete items were weighed
explicitly (each alone would block the stronger status; together they
are decisive):

1. **Native cases NOT RUN; compilation unproven.** The Item 1 compile
   fixes address the exact ROUND17 diagnostics, but no MetaEditor run
   on this closure exists. Until Windows compiles the EA and service
   (0 errors / 0 warnings is the prior bar, not a result claimed here)
   and runs the guarded serial native matrix, every native count in
   §4 is a prediction and every new native assert is unproven.
2. **Full Controller `clock_recovery` Confirm unproven** — gate shape
   only (Item 3 Finding 2). The recovery authorization path is not
   end-to-end proven in code.
3. **Producer candidate mode (Section C L5) unimplemented** — result
   publication is wired and gated but dangling; no valid candidate
   frame can be fed from ordinary production. The candidate-production
   authorization path is incomplete.
4. **Controller latch gate unproven end-to-end** — Panel mechanics
   asserted (NOT RUN), gate code-reviewed only; and **latch semantics
   unratified** by the ceremony-design owner (Item 3 Finding 5). The
   failed-publication authorization path is code-complete but neither
   natively proven nor design-approved.
5. **Authority loading on journal-absent homes RETAINED-OPEN** —
   descriptor-only loads are not journal-tip proof, and the real-host
   closure condition is unconfirmed. The production authority path is
   explicitly incomplete by design decision, not by oversight — but
   incomplete nonetheless.
6. **768 / 48-hour design decision unmade** (design owner). No stored-head
   bound is adopted; 1024 / 126 characters / 1,018,953,728 must not be
   quoted as adopted. The bounded-storage decision is open.
7. **Python mirror segment parity open** (mirror owner) and **staged
   startup not implemented** (service owner, future enhancement). Both
   are carried as future work, not done work.
8. **P4 six phase failures + ~299 s delay unretested** — diagnostic
   fixture delivered, no diagnosis, no repair. The controller
   management path that failed on the ROUND16 closure has no new
   evidence on this closure.
9. **NEW in this review: stale Python suite-arithmetic tests fail on
   this closure** (§2.3: service_s2/s3, 3 tests). Even after all
   environmental exclusions, the Python suite is not green on ROUND18
   counts. This is a test-maintenance incompleteness in the return
   itself, and Windows' full-Python gate on the frozen source will hit
   it too unless the expectations are updated first.
10. **All ROUND14/ROUND16 external gates remain pending** (unchanged by
    ROUND18): real Observe ≥ 2 full server trading days + 1 rollover +
    1 accepted setup on the FINAL build, real monitor run, real
    installer run, trust ceremony C1–C8, final freeze + independent
    final review + signed certificate, user Live decision, Telegram
    only with separate permission, push only with separate go-ahead.

Neither status means release-ready. The retained status means: the
ROUND18 source items were implemented and independently reviewed at code
level (Items 1–5 verdicts: PASS WITH LIMITATIONS except Item 5's clean
PASS), the known limitations are enumerated with owners above, and the
return now awaits Windows acceptance — compile, observed counts, P4
runs, full Python on the frozen source — plus the design-owner,
ceremony-design-owner, and user decisions listed in §9. Nothing in this
review authorizes push, Live, production attach, migration commit, or a
real Telegram send.

## 9. PENDING / BLOCKED LIST WITH OWNERS (complete)

| # | Item | Owner | Blocks |
|---|---|---|---|
| P1 | Windows compile EA + service (0/0 bar) + guarded serial native matrix + observed counts per suite/total vs 3677 prediction + proof revalidation | Windows operator | Any native acceptance claim |
| P2 | P4 Run A (standalone, own RunRoot, `-P4Standalone` forwarded) then Run B (full order, own RunRoot); return `p4 ` lines (both orders, both final Ticks), absent-load begin/end/elapsed, both `native_summary.json`, Run A validator ACCEPTED/REJECTED, journal wall timestamps around any gap — or explicit "no gap" with both absent-load `mono_ms` | Windows lane | Any P4 diagnosis or repair |
| P3 | Full Python on the frozen source (Windows) | Windows lane | Python acceptance on this closure |
| P4 | Update stale service-count Python expectations (s2/s3) to ROUND18 counts (160 literals; re-check s3's second figure 12 vs 11) | Service-suite owner (whoever next touches service suites) | Python green on this closure (P3 will fail on these otherwise) |
| P5 | 768 / wrapped-head decision: approve 126-char binding cap with enforcement point + 1024 allowance + 1,018,953,728 total, OR a measured binding bound with re-measurement trigger, OR a head-format change — in writing | Design owner | Any stored-head bound claim |
| P6 | Latch semantics ratification + correct "re-Review" to "fresh Stage + republish" | Ceremony-design owner | Describing the ceremony as design-approved |
| P7 | Full Controller `clock_recovery` Confirm (beyond gate shape) | Windows lane (test) / recovery owner | Recovery authorization completeness |
| P8 | Producer candidate mode (Section C L5) | Service owner | Candidate-production completeness |
| P9 | Controller latch-gate end-to-end confirmation (ChartEvent-fail → Confirm-refused on a real run) | Windows lane | Latch authorization completeness |
| P10 | Journal-absent closure: confirm on the real service host that the service home IS the EA owner directory, then make the else-branch refuse | Windows lane | Authority-gate completeness |
| P11 | Python mirror segment parity (or explicit candidate-stream-only limitation) | Mirror owner | Mirror fidelity for combined recovery stores |
| P12 | Python mirror journal-absent default parity (Item 2 F4) | Mirror owner | Mirror fidelity for the native default path |
| P13 | Staged service startup (pending-state plumbing) — future enhancement, not a gate for code review | Service owner | Nothing (documented as future) |
| P14 | Refresh stale Item 2 report line citations (Item 3 Finding 4) + correct Item 3 safety-leg (i) wording (Finding 3) + qualify Item 3 (b) table label (Finding 2) | Report author | Reuse of those reports in a handoff without misleading pointers |
| P15 | Item 2 F1 structural drift (two candidate-construction sites) + unwired `StageClockCandidate` / `Panel.PublishStagedCandidateRequest` / `RepairPolicyExport` disposition (wire or keep as available-but-unwired APIs, explicitly) | Service/EA owner | Ceremony/authority code hygiene |
| P16 | Item 4 M1 (phase seed `error.message`), M2 (phase Tick elapsed, only if needed), M3 (wrapper forwarding) | Windows lane (M1/M3), coordinator (M2) | P4 interpretation hygiene |
| P17 | Item 5 machine ceilings (report Common length with every integration/services result), Loop separator (only if trailing-separator Common observed), drive-letter divergence | Windows lane / next Python mirror worker | Path-bound result interpretation |
| P18 | Push-time diff against remote head `5e67416` confirming §6 (no `.git` in this tree) | Parent/coordinator at push time | Any push |
| P19 | Installer / monitor work — ONLY after P1–P3 gates pass, and only as authorized | Windows lane + user authorization | Installer/monitor acceptance |
| P20 | Operator Import/Commit → real `committed_native` receipt; trust ceremony C1–C8; final freeze + independent final review + signed certificate | User / operator (Windows host) | Any migration or release claim |
| P21 | Live decision; real Telegram send only with separate permission | User only | Live / Telegram |

## 10. CONFIRMATIONS STILL NEEDED FROM THE USER (in order)

1. **Push** — a separate, explicit go-ahead for pushing this return
   (after the P18 push-time diff). No push has been made or is
   authorized by this review.
2. Design-owner decision P5 (768/binding cap) — or explicit carry-OPEN.
3. Ceremony-design-owner ratification P6 (latch semantics).
4. Windows-lane execution P1–P3 (compile, native matrix, P4 runs, full
   Python) on the exact frozen source — or confirmation of the route
   by which real Windows execution will be provided.
5. Operator Import/Commit, C1–C8, Live decision, and any real Telegram
   send — each only with its own separate permission, none granted here.

## 11. Reproducibility notes

- Focused ROUND18 Python: §2.4 command, 117 passed.
- Full Python (final): §2.2 command, 2850/99/36/22. Venv:
  `/tmp/az03-r18-venv` (lean, `--system-site-packages`; installed:
  backtesting, python-dotenv, cryptography, plotly, ijson). Test tmp
  was redirected to `/home/hatch/.tmp-r18-pytest` to avoid refilling
  `/tmp`; that directory is scratch, not a deliverable, and contains
  no private data.
- Ruff scoped: §3 command, pass. Full-project: §3 command, 165 errors,
  all pre-existing cross-asset/H1 research scope.
- Native literals: comment/string-stripped `AZAssert(` counts (§4.2);
  registry: direct sum of `mt5/Tests/AZ03/suites.json` (§4.1).
- This review edited no previous report. The stale citations and
  wordings in §1.3 (Findings 2–4) are recorded as OPEN for the report
  author rather than silently corrected here, so the audit trail
  stays intact.
