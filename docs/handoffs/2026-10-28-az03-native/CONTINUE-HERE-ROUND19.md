# ROUND19 — Windows-lane-first handoff (from ROUND18 Task D review)

Start here. Read `continuation/round18-taskD-return-review.md` and
`continuation/round18-return-status.json` in full before running anything.
They are the audit record for this return; this handoff does not repeat
their evidence, it sequences the work that remains.

**Status: `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.** No release
certificate, native runtime acceptance, new production installation,
migration commit, Observe acceptance, Live enablement, or Telegram send
occurred in ROUND18. Nothing in this handoff authorizes any of those.

## Base — read this first, it is NOT a pushed commit

- **Base = this local-only tree state** (`~/workspace/az03/5e67416/` on
  the Linux implementation machine, derived from remote base
  `5e67416250fd8e42281a8410da4912f6b2930775`). There is **no new pushed
  commit for ROUND18 yet** and no push is authorized by this handoff.
  Do not treat the tree hash below as a commit hash.
- The tree carries no `.git` metadata, so no git diff against `5e67416`
  was possible on the Linux side. Before any push, the coordinator must
  run the push-time diff against remote head `5e67416` and confirm the
  changed-file inventory in the Task D review (§6). Push needs a
  **separate explicit user go-ahead** (first confirmation in the list
  below) — never infer it from this handoff.
- Tree hash (NOT-FINAL, from `continuation/round18-final-tree-hash.txt`;
  any later change invalidates it): see that file. It covers the
  ROUND18 deliverables (Task D review, return-status JSON, this
  handoff) as well as the source changes. If any file changes after
  the hash, recompute it and re-label it; do not reuse a stale hash.
- ROUND18 changed, in brief: Item 1 compile fixes (2 lines); Item 2
  production wiring (candidate ceremony, producer restore,
  verify-or-repair authority, candidate store boundary; 17 new native
  asserts); Item 3 carried items (M1 segment equality, recovery gate
  tests, services short-root fixture, latch; 10 new native asserts);
  Item 4 P4 diagnostics fixture (prints only, zero new asserts);
  Item 5 path-arithmetic audit (no correction). Registry prediction:
  **3677 total** (provisioning 81, integration 84, services 357,
  controller 334, producer 85). All native cases are **NOT RUN**;
  3677 is a prediction until Windows observes it.

## Next-Windows checklist — in this order, do not skip ahead

1. **Compile.** Compile the EA and the service on the exact frozen
   source (MetaEditor; prior bar 0 errors / 0 warnings, compile only,
   not deployed/run). In particular confirm the Item 1 repairs removed
   the ROUND17 diagnostics: `ClockProducerCases.mqh:586` (error 199)
   and `ClockIntegrationCases.mqh:909` (errors 256 + 200). If
   compilation fails, stop and report the compile log — that is "no
   result", not a diagnosis, and no include may be stripped, no
   assertion disabled, and no compile acceptance loosened to work
   around it.
2. **Guarded serial native matrix.** Run the guarded native suites
   serially on the exact frozen source and report **observed counts
   per suite and total against the 3677 prediction**, plus proof
   revalidation. Suites that reconcile statically from literals
   (provisioning 80+1, integration 83+1, producer 84+1) still need
   observed confirmation; suites that do NOT reconcile statically
   (controller, services, contracts, h1, ifvg, strategy, order_block,
   state, risk, execution, management, observe — loop/vector-driven
   execution) can only be confirmed by observed counts. Record the
   machine's Common data path length with every integration/services
   result (short-root positives fit only while Common data ≤ 60,
   long root ≤ 57; a refusal on a longer-Common machine is
   fail-closed, not a regression — but it must not be misread as a
   defect).
3. **P4 diagnostics — standalone first, then full order, each into its
   own RunRoot.** Prerequisite: step 1 must have passed (the common
   harness includes all case files for every suite).
   - Run A (standalone local-input only):
     `run-native.ps1 -Suite controller -P4Standalone -RunRoot .tmp\round18-p4-standalone -Tag round18-p4-standalone`
     (forward `-P4Standalone` through `run-native.ps1` if it does not
     yet forward it; never edit the fixture to work around the
     wrapper). Expected validator outcome: summary `case_count` **14**
     (13 local-input literals + 1 harness assert), fragment
     `"p4_standalone":{"local_input_only":true}`. A REJECTED Run A is
     a wiring defect in Item 4, not a diagnostic result — report it
     as such.
   - Run B (full preceding-case order, default, no switch):
     `run-native.ps1 -Suite controller -RunRoot .tmp\round18-p4-fullorder -Tag round18-p4-fullorder`.
     Expected summary `case_count` **334** (registry, unchanged).
   - Return, for **both** runs: every line starting `p4 ` (both
     orders, both final Ticks), the absent-load begin/end/elapsed
     lines, both `native_summary.json` files, the Run A validator
     ACCEPTED/REJECTED outcome, and journal wall timestamps around
     any gap — or an explicit "no gap on this closure" with the
     absent-load `mono_ms` values from both runs.
   - **Corrected reading (use this over the Item 4 report where they
     differ):** Tick 1 / first-drive History values are structurally
     0→0 and prove nothing — only Tick 2's delta discriminates. After
     any first-drive poisoning, Tick 1/Tick 2 return generic
     `controller_storage_or_startup` with stale health; H2/H7 evidence
     is the first-drive line's original code alone, and Tick 1's
     `inputs` component is valid feed state only if the first drive
     was unpoisoned. Do NOT authorize a `Load` rewrite, a bound
     loosening, or a phase-gate change on the basis of this fixture
     alone. The six phase failures and ~299 s delay stay OPEN until
     these runs return the fields; any diagnosis-driven repair is
     later work.
4. **Full Python on the frozen source.** Run the complete suite on
   Windows and report exact pass/fail/skip/error counts. Two warnings
   for this gate: (a) the Linux full run on this closure was
   2850 passed / 99 failed / 36 skipped / 22 errors — mostly
   environmental on Linux (missing Windows-local reference manifest,
   missing PowerShell, Windows-only APIs), and Windows must produce
   its own counts, not inherit Linux's; (b) **three Python tests
   will fail on Windows too unless fixed first**: the stale
   service-count expectations in `test_az03_native_service_s2.py`
   and `test_az03_native_service_s3.py` (they expect pre-ROUND18
   counts: 151 ServiceRuntime literals vs the ROUND18 160, and a
   296 total vs 145+160=305). Update those expectations to the
   ROUND18 counts (re-checking s3's second figure, 12 vs 11) before
   treating a Windows full-Python failure there as a regression —
   but do not silently edit them on the Windows side without
   recording the change; the Linux-side owner for that fix is the
   service-suite owner.
5. **Then, and only after steps 1–4 pass,** any authorized
   installer/monitor work — and only the work actually authorized.
   No installer/monitor step is authorized by this handoff itself.

## Carried decisions — still OPEN, do not close by assertion

- **768 / wrapped-head decision (design owner):** no stored-head bound
  is adopted. Decide in writing: (1) approve a 126-total-binding-
  character cap enforced at binding validation or proof-head encoding,
  with the 1024 allowance and the 1,018,953,728 re-derived 48-hour
  total; or (2) approve a deployment-measured production binding bound
  with its re-measurement trigger and corresponding allowance/total;
  or (3) choose a head-format change. Until one is approved, 1024 /
  126 / 1,018,953,728 must not be quoted as adopted, and 768 must not
  be presented as a stored-head bound anywhere.
- **Latch ratification (ceremony-design owner):** the Item 3
  attempted-publish latch is implemented in code (Panel latch +
  Controller gate refusing with `operating_candidate_publish_failed`
  in the file-absent branch), but its semantics are NOT yet ratified
  by the ceremony-design owner. The latch deliberately tightens
  operator workflow: a failed publication blocks a bare Confirm of
  that stage until republication succeeds or the operator Cancels
  and re-stages. Also correct the shorthand: recovery after a refused
  Confirm needs a **fresh Stage (via ReviewFile) + republish**, not a
  republication of the consumed stage (Confirm consumes the stage
  before Apply runs). Do not describe the ceremony as design-approved
  until ratified.
- **Full recovery Confirm (Windows lane):** Item 3 proved the
  candidate-gate shape with operating lineages present (positive +
  no-transition negative), NOT a full Controller `clock_recovery`
  Confirm (commit, `StageWithCheckpoint`, preserved-operating-
  coverage install). That Confirm remains OPEN; do not quote Item 3
  (b) as proving it.
- **Mirror segment parity (mirror owner):** the Python mirror still
  compares WHOLE replayed coverage, while native compares the
  candidate segment. On a combined recovery store native passes and
  the mirror refuses (fail-closed for the mirror). Either give the
  mirror a segment comparison or carry an explicit
  "candidate-stream-only, not combined-store" limitation. Relatedly,
  the mirror's journal-absent default still diverges from native
  (mirror refuses by default, native takes the descriptor-only
  branch) — Item 2 F4, mirror owner.
- **Staged startup (service owner, future enhancement):** NOT
  implemented. Single-shot `Begin` + single-shot restore replay
  remain at service startup under the documented safety case, with
  one correction: "once per service start" holds only on success —
  failed startups retry `ConfigureProducer` on the next clock Step
  (60 s cadence), so the availability cost recurs under persistent
  failure. Do not re-label the single-shot calls as bounded, and do
  not describe staged startup as done.

## User-only gates — separate permission each, none granted here

- **Push:** separate explicit go-ahead, after the push-time diff
  against remote head `5e67416` confirms the Task D §6 inventory.
- **Operator Import/Commit → real `committed_native` receipt:**
  operator action on the Windows host; agents must not mint it.
- **Trust ceremony C1–C8:** user/operator action; trust pin stays
  EMPTY; no fixture key is to be created or pinned; the activation
  reader verifies NO signature (that stays in the Python verifier).
- **Live decision:** user only. Live stays disabled; migration stays
  Observe-only (no cutover, no deletion of halt/ledger, no closing of
  orders).
- **Real Telegram send:** only with a separate permission for that
  send. Telegram delivery remains optional and default-disabled.
- **Final freeze + independent final review + signed certificate:**
  still required before any release claim, after Windows acceptance.
  Real Observe (≥ 2 full server trading days + 1 rollover + 1 accepted
  setup on the FINAL build), a real monitor run, and a real installer
  run are likewise still required and are not satisfied by anything
  in ROUND18.

## Standing constraints (unchanged)

Live/Telegram disabled; no production attach, AlgoTrading change, real
trade/SLTP, migration Import/Commit, or trust-key action by an agent.
Risk USD1000 entry-to-SL price loss, costs separate; TP 2.25R,
structural SL, liquidity BE, regions, multiple positions, daily 3%,
floor 90000, buffer 200, and aggregate guards unchanged. No Astra
models, guessed DST, evidence pruning, or manufactured receipts.
Operator Observe/migration/trust/release gates remain separate from
source and fixture completion. Prior reports are preserved: the only
previous-report edits in ROUND18 are the logged Item 2 F1/F3 wording
corrections by Item 3 and the Item 4 report's own F1/F2 correction
note; the stale Item 2 line citations, the Item 3 safety-leg (i)
wording, and the Item 3 (b) table label remain OPEN corrections for
the report author (Task D review §1.3) and must not be quoted
uncorrected.
