# AZ03 receiving-machine progress — cross-device completion

Date: 2026-10-30. Base: branch `feature/az03-native-mql5`, commit
`eac8318d39cae8e48db615b713a469f94d6caa31` (verified remotely).
This is a PUBLIC progress file: it contains no private data, no binding
content, no credential, no account number, no key, and no ledger content.

**Overall status: NOT RETURN-READY. Windows gates are PENDING, not passed.**

## Task 1 — baseline, Windows runner, private continuity: RECORDED

Full detail: `continuation/round13-task1-baseline-runner-report.md`.

- Remote head verified: `eac8318d39cae8e48db615b713a469f94d6caa31`.
- Key documents spot-checked by blob SHA at that commit (ROUND12 handoff,
  cross-device completion plan, rollout plan, clock design spec, clock
  implementation subplan, EA guide). Exact SHAs are in the Task 1 report.
- This receiving machine, checked directly: Linux (Ubuntu 24.04.5 LTS),
  Python 3.12.3, no MT5/MetaEditor, no PowerShell, no Wine, no Windows
  runner, no operator channel, no private state provided.
- Missing Windows is a HARD GATE for Windows tasks, not a passed skip.
- Final runtime target: prefer the existing Windows target, so the final
  build/config/owner/Observe are proven where they will operate. That
  target is not accessible from this machine today; portable code work
  continues while access is pending, and nothing is returned as completed
  on this machine alone.
- Private continuity: no private migration/ledger/artifact has been
  provided via any allowed channel on this machine. Missing private state
  REFUSES real cutover and is never permission to start empty. The
  private items still needed, and their owners, are listed in the Task 1
  report's gate ledger (names/hashes only, no contents).

## Approvals recorded 2026-10-30 (user, in chat)

- Do everything possible on this receiving machine.
- Clock option2 / clock implementation subplan approved for execution,
  including same-offset refresh WITH exposure and strict gap recovery.
  This supersedes the subplan header "not approved for execution". The
  earlier Task2 approval did NOT cover clock; this new approval does.
- Dormant activation design/security approved (design/security only — no
  Live, key, Telegram, or account mutation authority).
- Risk budget confirmed: USD 100000 × 1% = USD 1000 per order, NOT 1% of
  equity; fees/swap/slippage separate; lot floor/broker limits may still
  reduce what is achieved. This supersedes the earlier USD 100 figure for
  this plan. Other fixed parameters unchanged (TP 2.25R, structural SL,
  sweep/rejection BE, regional locks, multiple positions, daily 3%,
  floor 90000, buffer 200, aggregate risk/margin).

A chat permission does NOT create a Windows runner, MT5 terminal, private
state, reviewer identity, or key, and none of those is recorded as
satisfied.

## Inherited state preserved (read-only; not rerun)

- ROUND11 baseline: 8 suites / 1452 assertions / 0 failures, 84 source
  hashes, 50/50 install files, runtime 6230, full Python 2673 passed /
  22 skipped.
- Task2 COMPLETE at `1fc2e3f`: Telegram delivery optional, default
  disabled; native 324/0, Python 67 passed / 3 skipped (native opt-in),
  86/86 source hashes, independent review approved. Not reimplemented
  here, and not installed into production.
- Rollout state unchanged: Live off, EA/service not attached, migration
  not `committed_native`, monitor not installed/run real, no release.

## Pending (owners in the Task 1 report)

1. Windows runner endpoint or operator command channel on the current
   Windows target (user/operator).
2. Private-state delivery via a permitted secure channel with checksums
   (operator) — cutover refused until then.
3. Clock implementation under the 2026-10-30 approval, with independent
   review (later task).
4. O1/G3 native follow-ups (later task).
5. Dormant activation implementation + real trust ceremony C1–C8 with a
   real reviewer/key (operator/reviewer/key owner).
6. Full Windows lane on the final closure, real Observe (≥ 2 full server
   trading days + rollover + accepted setup), operator Import/Commit,
   real monitor run (Windows lane/operator).
7. Separate permission before any real Telegram send (user); otherwise
   Telegram stays disabled.

## Tasks 2–6

Not started by Task 1. Task 1 does not start clock code, O1/G3 code, or
activation code.
