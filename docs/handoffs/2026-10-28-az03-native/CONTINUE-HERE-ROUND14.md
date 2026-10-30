# ROUND14 return to the non-Windows implementation machine

Date: 2026-10-30, Asia/Bangkok. Branch: `feature/az03-native-mql5`.
Start here. No need to reconstruct ROUND1–13 or copy private `.tmp` files.

**Status: CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING. Not release-ready.**
Live and Telegram remain disabled. No production EA/service attach, new Confirm,
migration Import/Commit, installation, real Observe collection or trade occurred
in this Windows round. A passing isolated fixture is not production Observe.

## What actually finished on Windows

ROUND13 `9792c7b` was reviewed and run on actual MT5 build6230. This exposed real
compile/runtime/integration defects that code review alone did not establish.
The following narrow work is complete and committed:

| Commit | Change | Actual verification and scope |
| --- | --- | --- |
| `4c72c9f` | MQL compile compatibility | Removed reproduced type/order/array/reference compiler defects; not a runtime pass |
| `6783d3d` | Python services expectations | Honest assertion arithmetic and explicit legacy/disabled callers |
| `f0c185b` | Journal trailer lifecycle/extraction | Native state103/0; exact committed trailer preservation, failed staging cleanup; independent review |
| `cad5538` | Reviewed integration repair plan | Contract gate only; implementation still owed |
| `ba42573` | Windows progress/evidence | Records failures without promoting them |
| `0a67487` | Locator contract amendment | Actual260-character MQL5003 cause; reviewed fixed71-character wrapped-SHA locator |
| `c09aa89` | Raw-v2 codec and fixture/path fixes | Native contracts132/0, state103/0, services348/0; independent source verification and review |
| `f1ddeac` | Valid-empty-input SHA256/recovery | Native contracts RED135/2 then GREEN135/0; recovery checks fixed; independent review |

Current full Python at `f1ddeac`: **2770passed,22skipped**,138.56s,exit0.
Skipped native/replay/browser prerequisites are not passes. Scoped Ruff/diff pass.
Controller after M4: **329assertions,2failed**, rejected, NOT PASS. Failing cases:

- `operating_runtime_now_3000_allowed`: fixture leaves quote frozen while uptime
  advances; the2000ms quote-agreement rule correctly refuses it.
- `operating_runtime_fresh_frame_refreshes`: frozen quote plus old-pair refresh;
  a fresh frame must not hide an already observed3001ms check gap. Implement the
  approved Task4 freshness behavior and correct fixture; never relax guards.

Reports: [codec Windows results](continuation/round14-codec-native-results.md),
[M4 actual results](continuation/round14-empty-sha-results.md),
[full Windows progress](continuation/round14-windows-progress.md),
[initial validation history](continuation/round14-windows-validation-report.md).
Earlier PASS applies only to the exact recorded source closure. Later BinaryIO
or integration changes require affected native revalidation; no reuse by label.

## Exact next task and execution order

The active Windows repair task M4 is finished. **C1b was NOT started.** Only a
read-only preflight exists, copied into `continuation/round14-implementation/`.
No uncommitted product implementation is being handed over as completed work.

1. Read the approved [integration repair plan](../../superpowers/plans/2026-10-30-az03-round14-clock-integration-repair.md)
   and [operating-clock design](../../superpowers/specs/2026-10-30-az03-operating-clock-design.md).
   These contain exact wire/API/test/capacity requirements; this handoff does not
   replace them. Global rollout remains [Observe-to-Live](../../superpowers/plans/2026-10-30-az03-observe-to-live-rollout.md).
2. Follow [non-Windows completion plan](../../superpowers/plans/2026-10-30-az03-round14-cross-device-completion.md).
   Complete C1b, then repair-plan Tasks2,3,4,5 in dependency order, including real
   MQL test source and Python mirrors, with independent review of each deliverable.
3. Return ONE stable reviewed implementation with exact native suite selectors,
   counts, changed-source manifests, reproducible commands and remaining limits.
   Do not stop after C1b to ask the Windows machine to implement remaining code.
   Explicitly record unexecuted native tests instead of claiming they passed.
4. Windows owns repair Task6: compile/run current final bytes, inspect real local
   inputs, installer/monitor and operator actions. It may still need fixes from
   actual runtime findings. No promise that only trivial steps remain is honest
   until those runs pass.

## Platform split — do not send impossible work back to Linux

| Non-Windows machine owns | Windows/MT5 machine or operator owns |
| --- | --- |
| All remaining implementation, Python tests, MQL fixture source, independent code review | Actual MetaEditor compile and native runtime proofs on target build |
| Candidate/export codecs; bound acquisition interfaces and normalization | Real SymbolInfoTick/WebRequest behavior and source-bound native provenance |
| Immutable writer, restart replay/cursor/coalescing/limits | Real Common Files publication/restart/locks/atomic ordering evidence |
| Controller Stage/Confirm/adoption/readiness logic, no late signal | Fresh bound account/economics/ledger/historical input inspection |
| Store-backed Python certification and negative/mutation tests | Production installation and real read-only monitor checks |
| Exact native test plan and honest pending-test manifest | Operator MT5 Review/Confirm, Import/Commit and authentic `committed_native` receipt |
| Final branch review and return handoff | >=2complete broker trading days + rollover + real accepted setup on final closure |
| Implement activation wiring only under the existing reviewed contract; preserve default off | Independent key-owner trust ceremony C1–C8, release evaluation, separate user Live decision |

No MT5/Wine/PowerShell installation on the other machine is required to pretend
Windows acceptance. No private account files/credentials need to travel in Git.
If a particular Python test genuinely requires Windows, record its exact node,
reason and intended Windows command. Do not weaken/delete it or silently replace
its execution with source-text assertions. Use a local cross-platform test only
when it actually tests the same pure behavior, and keep the native gate separate.

## Constraints and non-negotiable boundaries

- Price risk USD1000 =1%of original USD100000, not current equity. Costs separate;
  lot flooring and broker/admission limits remain applicable. TP2.25R, structural
  SL, observed liquidity sweep/rejection BE, regional locks, multiple positions,
  daily3%, floor90000,buffer200,aggregate risk/margin unchanged.
- Never select `gpt-6-astra`/Astra. No financial optimization/research reruns/Pine edit.
- Keep historical map, raw bars/flags, generated legacy StateCodec/reference,
  consumed regions, attempts, watermark, migration and private ledger exact.
  No guessed DST, inferred coverage, outage backfill or late entry replay.
- Full-flat native Confirm remains required for new policy/history or gap
  recovery. Same-offset renewal with exposure only under confirmed policy.
- New raw-v2 names are exact `v2-<SHA256(complete wrapped batch)>.bin`; linked SHA,
  name and actual bytes must all agree. Prototype hex-v1 never becomes authority.
- Generic SHA256(empty) is fixed; existing empty204 artifact reading/writing is
  NOT fixed yet. Task3 must prove present-empty valid versus absent refused.
- Do not self-confirm policy from a file, trust summary-only heads, fake receipts,
  restore process authority from a cursor, delete halts/locks or reset proof streams.
- No real Telegram send without separate permission. No test trades on evaluation.
  Live stays off throughout this handoff.

## Return acceptance and evidence portability

Use status `IMPLEMENTATION_REVIEWED_WINDOWS_ACCEPTANCE_PENDING` only after all
remaining implementation and source reviews are genuinely complete. Until then
use `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`. Neither is a release certificate.
ROUND13's old `CODE_COMPLETE_EXTERNAL_GATES_PENDING` is superseded by the reproduced
integration findings and current repair plan; do not inherit that claim.

Return document must list every repair-plan checkbox with code/test/review status,
all native tests NOT RUN, exact selectors and expected counts, findings still open,
changed protocol bytes and frozen-byte checks, current source SHA and hashes,
Python failures/skips with reasons, and a minimal ordered Windows acceptance run.
Include no fake final source hash or production attestation. See the cross-device
plan's return contract. Preserve original failure reports as evidence.

Raw native provenance, compiled files and private snapshots remain on this
Windows machine under ignored `.tmp/round14-validation/`. Public redacted reports
are in Git. The receiving machine can inspect committed source/reviews and run
Python; it cannot claim to reverify private raw evidence it has not received.
Do not regenerate frozen references to bypass missing input. Windows reruns will
use actual final bytes and retained local private binding.

## Copyable instruction for the other machine

> Continue `feature/az03-native-mql5` from `CONTINUE-HERE-ROUND14.md`. This machine
> is non-Windows and has no MT5. Finish ALL remaining code under the reviewed
> ROUND14 repair plan, starting C1b, through acquisition, immutable writer/replay,
> controller adoption and Python evidence certification. Use the cross-device
> completion plan; write MQL tests but do not claim native execution. Independently
> review/fix the whole return. Supply one stable commit, exact Windows run manifest
> and honest remaining operator gates. Do not change trading rules, turn on Live,
> send Telegram, invent evidence or require this machine to run MT5. Windows will
> compile/run/review that final closure and handle real local/operator steps.
