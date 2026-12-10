# Task 1 design fix round 1 — scoped independent re-review

Date: 2026-10-30. Scope: original I1/I2/I3/M1 only, plus Critical/Important
breakage introduced by their fixes. No whole-branch, product implementation,
Task 2, operator-confirmation or release review.

Reviewed `task-1-fix-1-review.diff`, SHA256
`bad1454ffe70ec10185ae72801c4e2cbf1e4a92caf63c9a0c0f53587c572dfea`,
the task brief, the Task 1 report's fix appendix, and the amended design/subplan
contracts. Fix commit supplied by the package:
`283c82acc9ac39a4dff6a63b7ca1638f987366bf`.

## Verdicts

- **Scoped spec compliance: PASS.** I1, I2, I3 and M1 are addressed in the amended
  design. The proposed clock exception still requires explicit user approval;
  the historical-only helpers, maintenance guards and independent cost gates
  remain bounded as before.
- **Scoped design quality: PASS.** No new Critical or Important breakage was
  identified in these fixes. The amended API/wire contracts and subplan give
  coherent implementation and behavioral-test owners for the original concerns.
- **New findings: 0 Critical, 0 Important.** This is design acceptance within the
  stated scope, not approval to implement, install, Confirm, release or enable Live.

Line references below are to
`docs/superpowers/specs/2026-10-30-az03-operating-clock-design.md` in the reviewed
fix package. Planned tests are requirements, not executed or passing evidence.

## Original finding dispositions

| Finding | Disposition | Contract and verification basis |
| --- | --- | --- |
| I1 — consumer monotonic freshness | **ADDRESSED** | Lines 145-198 define an EA-owned, non-restorable runtime, production `GetTickCount64`, fresh consumer challenge, service-process marker, marker race refusal, immutable frame/pair uptimes and explicit age boundaries. Lines 415-442 replace caller-supplied `now_utc` with runtime-taking validators and `Init/Accept/Now`. Confirm/readiness/send each perform a current check; duplicate ingestion cannot refresh either age. Lines 553-555 and subplan Task B assign frozen frame/quote, 3000/3001ms, half-open lease expiry, duplicate, process-restart, marker-race and machine-clock-jump tests. |
| I2 — retained replay preimages | **ADDRESSED** | Lines 245-318 define canonical quote/HTTP/lease/step/coalesce/transition preimages, raw body artifacts, global record sequences, immutable linked batches and retained heads. They distinguish structural append from observed-continuity replay, bind a frame to its exact head, order durable evidence before publication/controller consumption and specify crash/missing-artifact behavior. Lines 420-422 and 444-452 provide explicit proof-store/replay APIs; lines 470-486 connect coverage, proof records, heads and lineages. Lines 556-558 and subplan Tasks A/B assign actual codec/preimage roundtrips, three-renewal coalescing replay, missing/corrupt links, sequence, capacity and persistence-boundary tests. |
| I3 — recovery across historical-map digests | **ADDRESSED** | Lines 320-385 define a separate full-flat `clock_recovery`, retain old maps/policies/proofs under original bindings, compare all overlap boundary partitions, stage restored views into locals, and bind only new observations to the next generation/digest. The transition commits preserved state and consumed mappings. One controller transaction installs map/policy/lineages/view while retaining sequence floor and collection state; orphan artifacts grant no authority. Fresh postcommit matching service evidence is required. Lines 425-427, 447-448 and 478-492 expose candidate construction and persistence types. Lines 559-563 and subplan Task C assign successful consumed-bar recovery, earlier-overlap conflict, stale Confirm, exact rejection-state and commit-boundary crash tests. |
| M1 — retained capture directory | **ADDRESSED** | Line 25 now names the actual immutable `task1-readonly-083545/` directory, while lines 16 and 23 retain the completed capture instant and original SHA256. This corrects the reference without replacing or renaming evidence. The existing report's account of the earlier typo remains historical context. |

## Focused consistency checks

The freshness mechanism distinguishes authority from elapsed-time anchoring:
`Accept` may examine a staged candidate for Confirm, but does not confirm policy
or advance the accepted service cursor; ordinary readiness rejects that candidate
until the native transaction succeeds (lines 341-354). After recovery, the old
frame and precommit candidate cannot satisfy the fresh postcommit gate
(lines 377-385). This closes the original operational concern without granting
precommit capability.

Proof retention supplies the previously missing records rather than another
digest-only assertion. Size limits apply to records and committed wrappers;
batch splitting and compact linked heads keep filenames out of every frame.
Replay remains blocked until complete and uses the exact accepted head after a
restart (lines 282-318). Current coverage/head aliases must match the active
lineage byte-for-byte (lines 481-486), preventing a second, divergent active view.

The recovery action retains the historical-only `AZClockAppend` contract and
requires its success. It adds the operating-history checks and atomic lineage
transition around that helper instead of rewriting old evidence bindings.
Pending exposure, unresolved execution, changed non-clock configuration and
conflicting consumed mappings still refuse. Same-offset refresh with exposure
remains a separately proposed clock capability, not authority inherited from
Task 2.

The subplan consistently assigns runtime/proof work to Task B and effective
mapping/recovery to Task C, with codec work in Task A and explicit user approval
before execution. No claim is made here that the planned tests have run or that
clock APIs already exist in product code.

## Remaining status and review limits

Task 1 remains incomplete pending explicit clock approval, actual implementation
and behavioral verification, and genuinely applicable operating coverage. The
already disclosed bootstrap and pending-order gates are unchanged; they were
neither treated as newly introduced defects nor declared solved by this review.
Task 2's separate approval/implementation does not approve the clock model.

No tests were rerun for this documentation-only fix. No code, index, HEAD,
production files or private evidence was changed; no network, MT5, trade or
Telegram action occurred. No subagent was spawned. Only this review report was
written.
