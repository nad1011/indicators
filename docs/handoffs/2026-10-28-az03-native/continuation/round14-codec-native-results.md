# ROUND14 raw-v2 codec: actual Windows results

Date: 2026-10-30. Branch `feature/az03-native-mql5`, base `0a67487`.
Status: codec gates passed; full operating-clock integration and release pending.
Live and Telegram remain disabled. No production installation or account action.

## Reproduced causes and narrow corrections

The original absolute 260-character proof batch pathname failed native FileOpen
with MQL error 5003. Two writes of the same 5154 bytes to 191-character filenames
in the same owned folder succeeded, including flush. The reviewed internal locator
amendment uses `v2-<SHA256(complete wrapped batch)>.bin`, exactly 71 ASCII characters.
Replay checks the name against its linked SHA and the actual wrapped bytes.
Direct publication paths are checked against 259 UTF16 units, including the actual
Common data directory and Files prefix. Later atomic staging paths remain Task 3.

An independent services fixture collision reused an ACTIVE binding. The optional
delivery fixture now has its own binding and retains all 52 assertions. Required
setup failures return before dependent writes or Step calls. Ownership guards and
existing journals were not bypassed or deleted.

## Fresh native evidence

All commands run from the feature worktree using the retained private wrapper
`.tmp/round14-validation/run-native.ps1`, which invokes the original guarded runner
`scripts/test_az03_mql5.ps1` with the existing isolated demo binding. The operator
closed production MT5. Production tools are read-only; isolated tools are restored
and independently hash checked after each invocation. No unowned process is stopped.

| Suite | Tag | Nonce | Result |
| --- | --- | --- | --- |
| services | native-services-rawv2-fix1 | `989b5c6a85374ccd9122d3da87e5e3c4` | 348 assertions, 0 failed; exit 0 |
| contracts | native-contracts-rawv2-fix1 | `1f619e2e25084c15a99508ef949e7d44` | 132 assertions, 0 failed; exit 0 |
| state | native-state-rawv2-fix1 | `a0fdc2c47f914eafa2a67e4e26cc3d0d` | 103 assertions, 0 failed; exit 0 |

Runtime is MT5 6230. Every applicable harness/service/EA/bootstrap compile log
reports 0 errors and 0 warnings. Each original runner accepted its provenance;
the coordinator separately ran `scripts/export_az03_native_reference.py verify`
against each retained provenance and the actual checkout: all `accepted: true`.
Private provenance remains under `.tmp/round14-validation/<tag>/<nonce>/`.
The services summary records delivery-disabled restart/binding tests and fake
HTTP transport; this is not a real Telegram send.

Focused Python reported 94 passed, 1 native opt-in skipped; scoped Ruff and
`git diff --check` passed. The earlier full Python 2757 passed / 22 skipped applies
to pre-FIX1 bytes and is not silently carried onto this amendment.

## Limits and next work

These are codec/persistence/services-fixture gates, not acceptance of the complete
producer-to-controller operating clock. Independent codec review PASS is recorded
in `.tmp/round14-review/task-1a-fix1-review.md`, with no Critical or Important finding.
The separately diagnosed valid-empty-input SHA256/recovery issue needs a
narrow native RED/GREEN fix. The two runtime check-gap fixtures must be addressed
with the approved gap-preserving integration rather than changing expected output
to hide a gap. Sidecar contracts, actual per-request acquisition, immutable writer,
bounded replay, atomic controller adoption and store-backed Python certification
remain in the current repair plan. Current controller suite is not passed.

Historical bootstrap evidence, current bound configuration, real Observe,
operator Confirm/Import/Commit, monitor, trust and release gates remain pending.
USD 1000 price risk (1% of original USD 100000), separate costs, TP 2.25R,
structural SL, liquidity BE, regional locks and account guards are unchanged.
