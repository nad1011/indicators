# ROUND21 Windows verification — common harness compile blocked

Source: `dbce25631eb7573bacf3c630322d353c166ff351`.
Return entry point: [ROUND22](../CONTINUE-HERE-ROUND22.md).

## Findings

**Blocking — missing required parameter.** `ServiceRuntimeCases.mqh:536:73` calls `Challenge` without `AZError&`. MetaEditor 6230 reports error 199. The two-argument declaration is at `OperatingClock.mqh:472`.

**Blocking — duplicate local declaration.** `ClockIntegrationCases.mqh:1464:21` declares `inputs2` again after line 365 in the same function. MetaEditor reports error 125. Rename the new block's object and its two uses at line 1480; keep the earlier fixture separate.

The EA and service compile independently at 0 errors / 0 warnings. These successes do not validate the test harness or trading behavior. All native gates are blocked at common compilation; no runtime assertion or timeout diagnosis is available on this source.

## Verification

| Check | Result |
| --- | --- |
| Incoming F-TD1 diff | Exactly four test files plus one report; registry unchanged |
| EA compile | 0 errors / 0 warnings, 21427 ms |
| Service compile | 0 errors / 0 warnings, 6241 ms |
| Common harness compile | 2 errors / 0 warnings, identical across 12 setup attempts |
| Full Python | 3010 passed / 22 skipped, exit 0, 163.73 s |
| Focused F-TD1 rerun | 50 passed, 0.35 s |
| Scoped Ruff | Passed on 13 changed Python files since `d4f497c` |
| Whitespace diff check | Passed |
| Registry | 22 suites, 3720 predicted cases; no observed native count |
| Native proofs | 0 accepted proofs; no suite summaries |

Python skips include opt-in native gates, a platform-specific migration branch and three browser tests requiring verified replay artifacts. Python PASS is not native execution evidence.

Final verification rehashed the complete recorded native source closure, both product compiler logs and all 12 harness compiler logs. Native source, product/fixtures/runner and registry were unchanged. Private demo executables were restored and baseline hashes matched; final process inspection found no isolated demo terminal, tester or compiler. A terminal subsequently observed outside the isolated demo was left untouched; no additional native test was attempted. The research DB returned to original SHA256 `bd9cd1a67dcf43df1c18aa75ab7cc52123ea9d7afc60aea6e7dd4690a21baac4` after the known full-suite timestamp side effect.

The ignored local batch incorrectly continued after common compile failure until interrupted. This caused duplicate compilation/setup, not native execution. Its local stop condition was corrected without changing the tracked runner. Interrupted demo tool replacement was restored and independently rechecked before handoff.

## Evidence and limits

Committed: [sanitized result JSON](round21-windows-results.json), containing source identity, compiler identity, closure/log hashes and gate results.

Local private evidence remains under `.tmp/round21-validation/` and `.tmp/round14-validation/round21-matrix-*/`. The first harness log is `round21-matrix-services01/cf1add99960947f2961d6194c43bca47/compile.log` under the latter directory. Do not publish generated bindings, private authorization, raw journals or compiler paths containing private setup data.

Lifecycle/strategy/timeout diagnostics, operating-home recovery, installer/monitor acceptance and release gates remain pending. No production deployment, trading action, migration commit, trust change or real Telegram send occurred. Live remains disabled; status remains **CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING**.
