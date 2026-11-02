# CONTINUE-HERE-ROUND27 — ROUND26 Windows compile blocker

Date: 2026-11-02 (Asia/Bangkok). Tested source: `cb11d424efadd76fbf435a2331baaaf72d6ca293`, parent `f7b049088ec18177991b9a5fc22212180ac48579`, branch `feature/az03-native-mql5`.

**Status: CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING. Live/real Telegram remain disabled.** Windows reviewed the actual Git diff, compiled and ran full Python. No source, fixture, registry or tracked runner was changed. This return contains documentation only. Start here; fixes belong to the implementation machine, which does not have MT5.

## Actual Windows results

| Check | Result |
| --- | --- |
| EA, MetaEditor 6230 | 0 errors / 0 warnings |
| Network service, MetaEditor 6230 | 0 errors / 0 warnings |
| Common harness, MetaEditor 6230 | **1 error / 0 warnings** |
| Independent full Windows Python | **3014 passed / 22 skipped / 0 failed**, exit 0, 154.87 s |
| Native suites / current-source proof revalidation | **NOT RUN: common-harness compilation blocked** |
| Controller 344 / matrix 3726 | Registry predictions only; no observed native count on this closure |

Python passed independently after the failed compile. This does not satisfy the compile or native gates. All 22 suites, candidate Confirm/timing, the six new recovery assertions and their tamper diagnostics remain unverified on this head. No old binary, ROUND24 native result or previous closure's proof was reused.

## Blocking compile defect: missing generation output argument

Compiler diagnostic, with only the compile-copy directory prefix omitted:

```text
ControllerCases.mqh(1052,23) : error 199: wrong parameters count, 5 passed, but 6 requires
ClockProvisioning.mqh : information: info    bool AZReadCommittedOperatingCheckpoint(const string,AZOperatingClockCheckpoint&,long&,long&,string&,AZError&)
Result: 1 errors, 0 warnings
```

The repository source at `mt5/Tests/AZ03/ControllerCases.mqh:1052` is:

```cpp
bool r25_tip_read2=AZReadCommittedOperatingCheckpoint(controller.Directory(),r25_tip_after,r25_seq_after,r25_dig_after,error);
```

The signature in `mt5/Include/AZ03/ClockProvisioning.mqh:510` is:

```cpp
bool AZReadCommittedOperatingCheckpoint(const string home,AZOperatingClockCheckpoint &checkpoint,long &sequence,long &generation,string &digest,AZError &error)
```

The missing output is **`r25_gen_after`**, already declared immediately above and compared by the following assertion. It belongs between `r25_seq_after` and `r25_dig_after`. The corresponding before-read and pending after-read already pass all six arguments. The Windows machine has **not** applied the correction.

**Implementation-machine next task:** fix this call, inspect the other newly added checkpoint calls against the signature, retain the exact six recovery assertions and the registry prediction **controller 344 / total 3726**. Do not remove the generation comparison, add an overload/default to hide the error, lower counts or change a production guard. Return the minimal reviewed source fix; Linux/Python success must not be described as native compile proof.

## Resume Windows in this order after the source fix

1. Compile EA, service and common harness again; require **0/0 on all three**, stop at another compilation defect.
2. Run `clock_integration` with the unchanged guarded runner: 97 observed cases; require real Confirm `ok=true`, both policy/authority exports and the two `AZ03 item6 timing` lines. Read the actual lease observation and delta bounds rather than assuming the anchor is 1767661199. ROUND26 contains the detailed interpretation. No hand-published replacement, sleep or widened freshness/quote bound.
3. Run controller: require 344 observed cases, no regression in both management orders/recovery neighbors, and all six new assertions by name:

   - `round25_item2_exported_policy_decodes_to_committed_policy`
   - `round25_item2_exported_authority_links_match_committed_tip`
   - `round25_item2_stale_refusal_leaves_journal_bytes_and_sequence_identical`
   - `round25_item2_stale_refusal_leaves_authorization_record_digest_identical`
   - `round25_item2_pending_refusal_leaves_journal_bytes_and_sequence_identical`
   - `round25_item2_pending_refusal_leaves_authorization_record_digest_identical`

4. On the resulting source closure, run the full serial native matrix, compare summaries with registry 3726, revalidate current-source proofs and run full Windows Python. The Python result above applies to `cb11d424` only; it is not a substitute for the final closure's checks.
5. Preserve failures and return their diagnostics. Optional native export/descriptor tamper probes need a separately identified scratch diagnostic closure; do not corrupt positive operating evidence or claim its result as the registered suite.

## Callback disposition: measurement required before acceptance

The Windows review recommendation is **option B** of ROUND26 / `continuation/round25-item3-report.md`: measure per-phase costs before accepting the 25–26 s P4 tick-2 latency. The proposed **30000 ms fixture-only bound has not been ratified**, and no production callback bound is approved. Code-derived operation counts do not identify the source of observed wall latency. No native latency was measured in this round because compilation blocked execution.

The source/design owner should prepare and review the §7 temporary diagnostic item for the next Windows run: per-phase Drive timings, journal bytes/sequence, Step setups count, entry outcome and in-Step Refresh result. Windows remains review/test only and does not implement that instrumentation. Keep it explicitly separate from the release closure; no permanent production prints, performance refactor or timeout/guard change is authorized by this return. If the design owner chooses a different disposition, record its evidence and scope explicitly; do not silently declare the 30 s proposal accepted.

## Remaining gates and evidence

- [ROUND26 Windows results](continuation/round26-windows-results.json) binds the tested commit, compiler identity, all three log hashes, exact error/signature, predicted registry identity, full Python result and preservation checks.
- Ignored compile logs and helpers: `.tmp/round26-validation/`; no runtime directory or proof for `round26-*` was generated. Compilation was performed in a separate local build directory; product binaries were not deployed or executed.
- Production native sources are byte-identical to the parent `f7b0490` (changes on the reviewed head are test/registry/Python-test/documentation only). Their previous results are historical context, not new closure proof.
- Demo executables stayed unchanged. The research DB was restored after the known Python-test timestamp side effect and its original hash verified. No terminal64/metatester64/metaeditor64 remains after verification. MT5 may be opened again.
- Operating-home policy-2 transition/lineage, legacy acquisition policy, latch Q1–Q3/L6–L7 and the 768/stored-head/48 h budget with actual binding margin remain carried design/evidence items.
- Real installer/monitor, operator Import/Commit, final-build Observe for at least two full server trading days plus rollover and an accepted setup, C1–C8, final freeze/review/certificate and the user's Live decision remain pending. This return performs or newly authorizes none of them. Real Telegram still requires its own permission.

No trust change, migration commit, evaluation-account trading/SLTP request, real Telegram send or new financial research occurred. Do not publish private demo bindings, RunBinding headers, credentials or raw private journals. Risk remains **1000 USD price loss per trade (1% original 100000 USD)**, costs separate, TP 2.25R, structural SL, liquidity/rejection BE, regional locks, multiple positions and account guards unchanged.
