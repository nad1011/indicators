# AZ03 ROUND14 Non-Windows Completion Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans task-by-task. Checkboxes below track delivery; the linked repair plan supplies exact APIs, algorithms and tests.

**Goal:** Finish all remaining portable implementation in one reviewed return,
leaving actual Windows/MT5 execution and operator evidence to the Windows host.

**Architecture:** Native EA owns strategy/execution; companion acquires evidence;
controller independently replays and durably accepts it. Non-Windows work produces
real MQL implementation and fixtures plus executable Python mirrors, never native
runtime certificates. Existing historical and private migration state stay exact.

**Tech Stack:** MQL5 source, Python3.12–3.13, pytest, Ruff, Git; no MT5 required here.

**Spec:** `docs/superpowers/specs/2026-10-30-az03-operating-clock-design.md`;
exact implementation contract `docs/superpowers/plans/2026-10-30-az03-round14-clock-integration-repair.md`;
current checkpoint `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND14.md`.

## Global Constraints

- USD1000 price risk on original100k, costs separate; TP2.25R, structural SL,
  liquidity BE, regional locks, multiple positions and account guards unchanged.
- Live/Telegram off. No production attach, MT5 Confirm, Import/Commit, key ceremony
  or real trade performed by this code plan. Never select Astra.
- Preserve historical mapping, raw flags, consumed regions/attempts/watermark,
  frozen legacy codecs/reference and private migration bytes. No clock guesses.
- Leases600s half-open,renew300s,retry60s,request<=3000ms,agreement<=2000ms,
  observation/check gap<=3000ms; full-flat recovery after gaps. No old-pair revival.
- Retain all proof preimages; records<=1048576, all retained bytes<=1GiB,
  records<=64KiB,batch1..256,wrapper<=1MiB,coverage<=512rows; no prune/reset.
- Do not reinterpret actual Windows tests as portable source checks. Pending
  native execution is an explicit remaining gate, not a reason to omit test source.

## Review Focus

1. Candidate shape must never create authorization or operating readiness.
2. Restart/gap/repeated quote must not manufacture covered time or a late signal.
3. Skipped publications must replay every intermediate mutation before adoption.
4. Failed write/commit must preserve old authority/regions/attempts/watermark.
5. Source changed after proof collection requires fresh affected native evidence.

## Task A: Baseline and C1b sidecar codecs

**Files:** new `mt5/Include/AZ03/ClockProvisioning.mqh`, new
`mt5/Tests/AZ03/ClockProvisioningCases.mqh`, Python mirrors in
`src/az03_native/service_contracts.py`/`control_pack.py`, focused tests, truthful
`ContractCases.mqh`/`suites.json`/`certificate.py` registration.

**Interfaces:** exact candidate request/result, policy-authority descriptor and
raw transition descriptor in repair Task1. `clock-policy-v1` bytes stay unchanged.
Read portable `continuation/round14-implementation/task-1b-{brief,preflight}.md`.

- [ ] Confirm clean checkout/base and current contracts135,controller329,state103,
  services348. Run Python baseline and record any platform-specific failures.
- [ ] Write independent manually packed bytes/digest tests first; run meaningful
  Python RED, implement exact codecs, run GREEN and malformed/partial/extra/version
  negatives. MQL assertions use independent matching vectors, not self-encoding oracles.
- [ ] Keep shape separate from context: Stage expiry is actual Stage uptime+60000,
  not challenge issuance+60000; freshness and journal authority belong Task4.
- [ ] Register honest counts, preserve all previous assertions, review and commit.
  Native compile/run stays NOT RUN until Windows; do not create empty pass stubs.

## Task B: Actual acquisition and continuous writer/replay

**Files/Interfaces:** repair Tasks2/3 exactly; `Services/ClockProducer.mqh`,
`ClockEvidence.mqh`,transport/Loop/service entrypoint,`OperatingClock.mqh`,native
acquisition/store cases and corresponding Python mirrors.

- [ ] Follow Task2 RED/GREEN normalization/provider tests; implement exact bound
  symbol/account quote reads around EACH HTTP request, raw body retention,
  monotonic scheduling, startup-overlap versus same-offset renewal distinction.
- [ ] Follow Task3 immutable writer tests; restore prefix on restart, exact retained
  heads, present-empty204 artifacts, bounded paths including future staging,
  artifact/batch/head/frame durability ordering, exclusive transaction ownership.
- [ ] Implement bounded cursor replay and complete A/B/C transitions, explicit
  PENDING/ERROR/READY, accepted-prefix identity, orphan transition handling,
 1024-raw-step coalescing, actual-size capacity accounting and48hour feasibility
  arithmetic from real encoder sizes. No O(N²) normal replay or pruning.
- [ ] Add native real-file fixtures and fault injection even though they cannot
  execute here. Run Python equivalents/independent fixtures, scoped Ruff and
  source review. Commit cohesive acquisition and writer/replay separately.

## Task C: Native authority and adoption, then Python certification

**Files/Interfaces:** repair Tasks4/5 exactly; Controller/Panel/Journal/Readiness/
ServiceInputs and clock consumers,`ClockIntegrationCases.mqh`,service_contracts
and Observe/driver/session adapters and focused negative tests.

- [ ] Implement evidence-only Stage and real fresh/full-flat/resolved Confirm,
  sole committed-journal policy authority/export, deterministic crash repair.
- [ ] Wire real publication reader/marker bracket/file proof store/Timer without
  fake LoadOperating or invented heads. Replay before one durable checkpoint
  transaction; expose effective view/feed only afterward. Preserve exact C bytes
  when intermediate B was skipped. Failed/pending proof leaves old state intact.
- [ ] Fix the two recorded runtime assertions with correct advancing-quote cases
  AND gap-preserving behavior: fresh frame from old pair cannot clear a3001ms
  observed gap. Include 3000equality/3001refusal and frozen quote negatives.
- [ ] Cover completed M5/H1 past historical endpoint, full-span/internal gaps,
  restart/challenge races, independent current readiness and no late signals.
- [ ] Separate shape validation from store-backed certification; malformed rows,
  short/absent digests, forged summaries, missing interior artifact/head and
  unknown lineage must fail. Forward actual store/lineage dependencies in adapters.
- [ ] Execute all portable tests, preserve platform failures/skips by exact node;
  review/fix/commit. Do not waive actual native suite failures from source logic.

## Task D: Whole return review and Windows execution package

**Files:** new receiving ledger/review/results, return handoff, machine-readable
`round14-return-status.json` or later-round equivalent. Do not rewrite old evidence.

- [ ] Review the entire change against the approved spec, every repair-plan
  checkbox and all runtime findings. Fix Critical/Important issues with meaningful
  regressions and repeat affected tests; make code-level open issues explicit.
- [ ] Run `python -m pytest -q -ra`, scoped/full applicable Ruff and `git diff --check`.
  Report failures/skips individually; actual native selectors remain separate.
- [ ] Supply ONE final stable branch commit and manifest: changed native sources,
  protocol bytes, current suite counts versus baseline, affected suites, build
  assumptions, all unexecuted native cases, frozen-byte checks and exact commands.
- [ ] Ensure this return includes implementation for Tasks1–5, not another
  codec-only checkpoint. Incomplete code stays CODE_INCOMPLETE; no false code-complete.
- [ ] Use `IMPLEMENTATION_REVIEWED_WINDOWS_ACCEPTANCE_PENDING` only after final
  implementation/review passes. User then returns stable code to Windows.

## Windows return lane — execution owed, not assigned to this machine

1. Fetch exact returned commit into existing worktree, inspect diff and preserve
   private continuity. Reconcile current runtime/tools and source hashes.
2. With existing operator authorization and guarded isolated demo, run affected
   native suites serially through `scripts/test_az03_mql5.ps1`, actual current
   source validator, meaningful native negatives and final required closure.
   Start with contracts/state/services/controller; include feed/replay/risk/
   management/execution/Observe/broker sessions as dependency changes require.
   Do not invent a suite name or silently reuse pre-change proofs. A fresh runtime
   defect requires fixing/review/retest, not weakening the test to avoid a handoff.
3. Only after code/native passes, prepare fresh bound config with valid historical
   warmup/successors, economics and reconciled account ledger; never renew an
   expired proposal by editing a timestamp. Missing real input is a specific blocker.
4. Run actual installer/monitor, operator native Confirm and migration Import/Commit
   per guide P0–P9; read original receipt, never fabricate `committed_native`.
5. Collect real Observe on final identity for>=2complete broker trading days,
   rollover and real accepted setup; complete signal/parity diagnosis. Changes to
   final source/config require explicit affected-evidence assessment/recollection.
6. Trust ceremony C1–C8 requires real independent reviewer/key owner/channel;
   certify only genuine final evidence. Live is a separate user decision in MT5.
   Telegram remains disabled absent separate permission.

Native/provisioning/Observe duration and independent human trust gates cannot be
compressed into a few code checks. This division minimizes avoidable Windows
implementation while keeping actual runtime failures visible and actionable.
