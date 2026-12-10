# Task12 Fixround1/5 scoped independent review

Base: `443d9780779664d8bfd0a823a5b942c687be1294`.
Reviewed HEAD: `dec6ccc873e8411de56e5b1ebfb54ea0ba920039`.
Worktree: `C:/Dev/indicators/.worktrees/az03-native`.
Date: 2026-10-27.

## Verdict

- **I1: ADDRESSED.** The later ticket's unsent close is retained until execution is explicitly reconciled, without recreating a capability for an actual unknown send.
- **Scoped spec compliance: PASS.**
- **Scoped task quality: PASS.** The new native controls reproduce the original defect and cover homogeneous pairs, both mixed orders, expiry and unproved protection.
- **New fix findings: Critical0 / Important0 / Minor0.** Approved for the I1 fix scope.
- Original **M1 remains open/deferred**, as instructed. This is not a new whole-task review or a claim that M1 was fixed.

## Scope and source checks

Read original `task-12-review.md` I1 and the appended Fix round1 section of `task-12-report.md`. Read the complete prepared333-line,5-file diff in bounded chunks. Exact diff size:25,311bytes; SHA256 `e41c04a7d1c9402ab3f99395f27c97f9641fe8420c760348f1ac8961f4952eed`.

Changed files are only `Management.mqh`, `ManualBE.mqh`, `ManagementCases.mqh`, `suites.json` and `test_az03_native_management.py`. Compared original base bytes independently: `Execution.mqh`, `Readiness.mqh`, `Types.mqh`, `StateCodec.mqh`, `Journal.mqh` and `Broker.mqh` remain byte-identical. All five changed files preserve their base newline conventions. HEAD and clean tracked worktree matched the stated handoff before writing this scratch review.

No source/index/branch changes, suite/native reruns, subagents, account APIs, terminal control, network/Telegram actions or activation were used. Only this review file was written. Artifact verification used read-only Python with bytecode writes disabled.

## Why I1 is addressed

`AZManagementExecutionResolved` (`Management.mqh:64`–`:75`) tests the same terminal bot-intent statuses as the existing executor and separately rejects any manual amendment phase `unknown`. It returns a structured `management_waits_reconciliation` error. It does not mutate state, reconcile, create proposals, send requests or construct tokens.

The bot manager calls it at `Management.mqh:138`, before copying/walking the position at `:139`–`:146` or publishing a changed close at `:147`–`:150`. The manual manager calls it at `ManualBE.mqh:112`, before the walk at `:128` and publication at `:130`–`:132`. Released/blocked manual records remain skipped. The guard therefore stops the exact premature advancement identified in I1.

After A actually sends, its durable unknown remains authoritative. B now exits before any earned-state or managed-close mutation. Once explicit reconciliation resolves A, B can walk its still-unobserved confirming close with the unchanged original policy, current native cost conversion and15-second deadline. `AZBEWalk` itself is unchanged: at C+16 it may observe/reconstruct earned state but cannot propose an amendment. A's consumed close remains skipped, and its actual unknown request never receives a reconstructed send capability.

The fix adds no persisted members or binary layout changes. Existing journal-before-send, exact ownership/manual tuple, readiness, current conversion after OrderCheck and native adapter guards are unchanged. Existing first-local-policy-error controls still pass, so a missing first policy that created no request continues to permit an independent later ticket.

## Native regression evidence

### Valid RED

Independently inspected retained RED nonce `7e37ccfb8e884a1fb71731966e663b80`: actual380assertions,338passed/42failed, compiler0errors/0warnings. All42 failures are new `serialized_*` close-retention/resume/no-resend consequences. The RED provenance's `Management.mqh` and `ManualBE.mqh` hashes independently equal the original base bytes, confirming the defect was exercised before the production guard was added.

RED source closure: `7f649445bd118f8846dd394bf04d8632d82b98b13367ba7b73ffc36d56cf0640`.

The bot/manual mixed order already passed on the old implementation because manual whole-pass readiness blocked the outstanding bot unknown. The two homogeneous pairs and manual-first/bot-second order reproduced I1. This distinction agrees with the changed code and does not reduce coverage.

Earlier registry385/over-TP precursors are not used as the valid primary RED. The380/1 interim GREEN is not current acceptance evidence; its remaining failure was the old aggregate-success expectation addressed below.

### Current GREEN and actual observations

Independently validated original retained management nonce `bf0e55309df745bb8342d4c3a81ce1f9` against the actual current source with the complete evidence validator: **acceptedtrue**. Independently scoped the copied daily tester log to this nonce's start/completion, lines10820–11201: **380actual passed,0failed**, matching summary/registry380. Historical assertions outside that segment were excluded.

All55 current source hashes and56 retained compiled inputs validate. Current closure:

`9890f374e33be9a08aa50620ada7cd4cc3cd77aba17677450ab896a9cc1f24cf`.

Compiler5.0.0.6230, terminal5.0.0.6283,0compile errors/0warnings. Retained protected-before/after metadata is equal; one origin-mapped evaluation root is recorded unchanged; remaining private agents0. These are retained-run checks, not fresh terminal/account observations.

Independently recomputed artifact SHA256 values:

| Artifact | SHA256 |
|---|---|
| summary | `2cffff6c57d645cb145d059dfe80e83ed98309b246a3171618ebbc85ec30a886` |
| binary | `1117c94642e6b743e495d294cab3d710ad8335969fcd38db46934019fafdcafa` |
| compile log | `adeb9b7f4b2a59df346c61e2ce6cf3f5d775dd19acb8bc2177ae02bee871fe1e` |
| journal | `000158e69b1cc4fa7ac6bc431f48ccd5f3ab4732750c9ef865c09f4707b3ddf1` |

New `CAZManagementBroker::Send` records actual fixture SLTP calls by native ticket (`ManagementCases.mqh:11`–`:17`). The matrix (`:335` onward) uses real manager/executor calls and explicit consent for every manual target. Both bot targets are eligible with distinct original risk, and constructed bar highs stop at1112 below A's original TP1112.5.

The native summary and scoped passing assertions agree on all12 cases:

| Pair/order | A sends | B sends while unresolved | B after timely reconciliation | B after C+16 | B after initially unproved send, then exact proof |
|---|---:|---:|---:|---:|---:|
| bot / bot |1|0|1|0|1|
| manual / manual |1|0|1|0|1|
| bot / manual |1|0|1|0|1|
| manual / bot |1|0|1|0|1|

For every case, the actual second-target close remains unchanged in memory and in a real `journal.Load` (`ManagementCases.mqh:386`–`:392`). Each unknown outcome explicitly attempts reconciliation without requested server protection and asserts continued blocking/retention (`:395`–`:400`), then supplies exact protection proof and resumes at C+2. The summary's `unknown_reconcile_waits` is initialized true for the resume/expiry rows; the four unknown rows are the ones that actually exercise and assert unproved reconciliation.

Actual passing controls include `serialized_unsent_close_retained_on_disk_*`, `serialized_unknown_still_blocks_without_consuming_*`, all four `serialized_unproved_actual_send_never_unlocks_second_*`, `serialized_second_resumes_or_expires_original_close_*` and `serialized_no_request_resends_*`. Repeated management after final reconciliation leaves A at one send and B at its expected zero/one (`:411`–`:414`). The opt-in Python test now checks each of the12 observed rows, rather than relying only on the aggregate count.

## Changed original aggregate-success assertion

The change at `ManagementCases.mqh:92` is justified. `Process` can return false after A has actually sent because the later target now waits for reconciliation. The revised assertion requires that exact false result and `management_waits_reconciliation`, while retaining every original action check: exactly one added send, SLTP action, position1001 and durable intent at the send seam.

The adjacent assertions still require only A to earn/arm independently, literal cost-awareSL1010, unchangedTP1112.5 and requestvolume0 (`:93`–`:94`). Subsequent explicit server reconciliation and no resend on the same closed bar remain required (`:98`–`:100`). These controls actually passed in the current nonce, alongside the prior original-policy/restart, missing-first-policy and unknown-no-resend controls. The assertion update changes the aggregate result contract to match a successful send followed by a legitimate wait; it does not replace action evidence with a weaker success claim.

## Out-of-scope notes and limits

- M1's clock-mismatch and target-tick structured-error omissions are unchanged and deferred. They are neither fixed nor promoted into a new blocker here.
- Task13 must still consume events even when aggregate `Process` returns false, explicitly reconcile unknown sends, then retry retained unsent tickets within the original deadline. A false aggregate is not evidence that no send occurred.
- Sent-unknown restart behavior, durable codec closure and actual send tokens were not changed. Existing native restart/no-resend controls remain green in current management380; broader execution/state suites were not rerun or newly claimed current.
- The original five native proofs/source closure `ded043bbf27ef5f7e995a331b0e6e55efe76076f98263bff1292eb303831ccd6` are pre-fix historical evidence. Current acceptance here relies only on the fresh management380 artifacts and current closure above.
- Reported focused Python results are opt-in1passed/25.35s, offline4passed/1deselected and scoped Ruff clean. This review did not rerun those commands or claim a fresh/full suite result.
- Positive SLTP sends in this fix evidence use the guarded native fixture broker seam. Ordinary native SLTP Send/manual live execution, nonzero live stops/freeze, feed parity and production activation remain uncertified. No research/reference/Pine/database/account-order/production change is approved by this scoped verdict.

**Disposition: I1 ADDRESSED; no new scoped fix findings. Fixround1 passes scoped spec and quality review.**
