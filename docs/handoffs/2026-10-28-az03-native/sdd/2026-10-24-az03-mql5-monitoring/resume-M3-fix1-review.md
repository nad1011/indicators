# M3 fix1 scoped rereview — 2026-10-28

Scope: original P1/P2 and regressions introduced by their fixes. Read the exact
`resume-M3-fix1.diff`, appended implementer report, actual current code/tests,
and `.tmp/m3-review-green.txt`. No unrelated migration implementation review,
source/index/HEAD edits, broad tests or production actions.

## Original findings

- **P1 closed.** `Read-Object` now calls `Assert-LocalPath` for every JSON leaf,
  including both ownership config reads and the handoff. `ownership.lock` is
  validated before `File.Open`. Path checks use `Get-Item -Force` directly,
  so an existing dangling reparse is checked even when `Test-Path` is false.
  The `FileShare.None` handle remains open through the owner reread,
  evidence checks and installer writes, and is disposed in `finally`.
  Actual Windows tests reject all three previously accepted linked leaves
  and verify their external targets remain unchanged.
- **P2 closed.** Generation now requires JSON deserialization to `[int]` or
  `[long]`, then enforces a positive bounded range. Strings, fractions and
  booleans fail before file installation. Existing valid generation `1`
  still succeeds. The bound is explicitly conservative
  (`0 < generation < 9007199254740991`); it does not coerce invalid types.

No new findings within this scoped rereview.

## Verification

Independent rerun of only the two named installer suites:

`tests/test_az03_native_monitor_install.py`
`tests/test_az03_native_monitor_install_windows.py`

**15 passed in 5.03s**, no skips. These include actual PowerShell refusal
cases for the six original reproductions and existing preview, valid apply,
binding, occupied listener, shortcut and backup cases. All fixtures remained
temporary; no account/native terminal or real installation was touched.

## Verdicts

**Spec compliance: PASS for scoped M3 implementation and the agreed
Task14 interface ruling.** The two original gate defects are resolved.

**Code quality: PASS for scoped M3 implementation.** The fixes address their
causes and have actual Windows regression coverage. No additional review
round is requested.

Task14's committed-native producer/shared lock orchestration, parent
documentation append, actual old-web handoff and release certification remain
explicit integration work. This verdict does not claim a real cutover or
production readiness.
