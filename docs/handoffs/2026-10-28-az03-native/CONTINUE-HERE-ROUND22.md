# ROUND22 — fix two common-harness compilation defects

Start here. Receiving implementation machine has no Windows/MT5; the Windows machine reviews and tests only.

Verified source: `dbce25631eb7573bacf3c630322d353c166ff351` on `feature/az03-native-mql5`.
Status: **CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING**. Live remains disabled. No release certification.

## Windows result

| Gate | Result on this source |
| --- | --- |
| EA, MetaEditor 6230 | 0 errors / 0 warnings; compile only |
| Network service, MetaEditor 6230 | 0 errors / 0 warnings; compile only |
| Common native harness | **2 errors / 0 warnings** |
| Native execution / observed counts / accepted proofs | **NOT RUN / unavailable / 0** |
| Full Windows Python | **3010 passed / 22 skipped / 0 failed**, 163.73 s, exit 0 |
| Four F-TD1 files, focused rerun | **50 passed**, 0.35 s |
| Registry | Unchanged: 22 suites / **3720 predicted cases** |

Details: [Windows report](continuation/round21-windows-review.md), [sanitized results](continuation/round21-windows-results.json).

## Implementation machine: next work

Fix these two test compilation defects. Do not change production logic, registry, guards or runner to obtain a pass.

1. `mt5/Tests/AZ03/ServiceRuntimeCases.mqh:536` calls `r20_rt.Challenge(r20_rt_ch)` with one argument. Compiler error 199: `wrong parameters count, 1 passed, but 2 requires`. Actual declaration at `mt5/Include/AZ03/OperatingClock.mqh:472` is `bool Challenge(AZClockChallenge &challenge,AZError &error)`. Supply the error argument and preserve the fixture's challenge/error semantics.
2. `mt5/Tests/AZ03/ClockIntegrationCases.mqh:1464` redeclares `CAZServiceInputs inputs2` in the same function as line 365. Compiler error 125: `variable already defined`. Give the new block its own unique object name and update both uses at line 1480 (`Configure` and `GetPointer`). Do not reuse the old object: it belongs to the earlier fixture/binding.

Both files are included by the common harness, so selecting another suite cannot bypass these errors. Further compiler/runtime defects may emerge after these two are fixed; no claim is made that the native suite otherwise passes.

Review the narrow diff, rerun available Python checks, and return a frozen commit plus concise report. Keep any Linux environment failures explicit; do not substitute Python/source inspection for native execution. Do not expand scope into the design-owner decisions below without authorization.

## Windows machine: after return

1. Fetch the frozen head; verify source and registry. Compile EA, service and common harness using build 6230. **Stop immediately if common compilation fails.**
2. Only after 0/0 compilation, resume the guarded serial matrix and diagnostics in [ROUND21 §2](CONTINUE-HERE-ROUND21.md). Collect actual counts/proofs; 3720 is only a prediction.
3. Return lifecycle, strategy and timeout diagnostics and proof revalidation. Do not carry this source's Python/native evidence onto changed files. Full Windows Python must describe the returned closure.
4. Installer/monitor remain gated on preceding acceptance. No production attach, migration Import/Commit, real Observe, trust ceremony, Live enablement or real Telegram send is authorized by this handoff.

Operating-home recovery remains incomplete. Policy-lineage/transition publisher, legacy `TryOperatingAcquire` retirement or upgrade, latch ratification and stored-head budget remain open as described in ROUND21 §3. This compile failure neither resolves nor reclassifies them. Real Observe (two complete trading days, rollover and accepted setup), C1–C8, final freeze/review/certificate and user Live decision remain pending.

## Preservation and runner note

No tracked product, fixture, registry or runner was edited on Windows. The local batch initially continued after common compilation failed: 12 setup/compile attempts produced the same two errors, with **no native runtime, suite summary or accepted proof**. The batch was interrupted and its ignored local orchestration now stops on this compile gate. These are not 12 runtime failures or timeouts.

The interrupted setup left isolated demo executables swapped. Both were restored from the original first-attempt backups and their SHA256 values checked against the pre-run baseline. No isolated demo terminal, tester or compiler remained at final inspection. A subsequently observed terminal outside the isolated demo was left untouched; no additional native test was attempted. Production tools were not changed. A full-Python side effect on the local research DB was restored byte-for-byte to its original SHA256. Raw private logs, demo authorization and generated identities remain local; only sanitized evidence is committed.
