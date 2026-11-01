# ROUND23 — Windows native results and source fixes to return

Date: 2026-11-01. Tested head: `53cc7d7b16dea3e9dcfcf209c58fb20656994326`.
Branch: `feature/az03-native-mql5`. Status: **CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING**.
Live remains disabled. This is a Windows test return, not release acceptance.

The implementation machine has no Windows/MT5. It owns source fixes; this Windows machine owns review and native verification. Start here; earlier reports are context, not evidence for this closure.

## Verified result

- EA, service and common harness compile with **0 errors / 0 warnings**, MetaEditor **6230**. Both ROUND22 compiler defects are closed by actual compilation.
- Full Windows Python on this unchanged tracked source: **3010 passed / 22 skipped / 0 failed**, exit 0, 189.66 s. It ran before the native matrix; no tracked source changed afterward. Skips include opt-in native gates, the platform-specific migration branch and three browser cases needing verified replay exports.
- All **22 registered suites were attempted serially** with the guarded runner and private demo. **18 accepted**, including the deliberate RED propagation test; **3 complete but rejected**; **1 native fatal error without summary**.
- P4 standalone local-input diagnostic: **14/14**, separately validated. It does not cover management phases and is not added to the registry's 3720 cases.
- Revalidation after tool restoration: **19 accepted proofs** (18 matrix + P4), **3 rejected proofs**. Neither fatal strategy run produced a proof.
- Registry is unchanged: **22 suites / 3720 predicted cases**, Git blob `4db82da2c87bcf54e2e8472278fb2513f17a1281`.

| Suite | Registry | Summary cases | Failed | Result |
| --- | ---: | ---: | ---: | --- |
| smoke | 1 | 1 | 0 | PASS |
| smoke-red | 1 | 1 | 1 expected | EXPECTED_RED |
| contracts | 135 | 135 | 0 | PASS |
| feed | 72 | 72 | 0 | PASS |
| h1 | 118 | 118 | 0 | PASS |
| ifvg | 253 | 253 | 0 | PASS |
| strategy | 588 | absent; 486 logged | 4 logged | NATIVE_FATAL |
| order_block | 431 | 431 | 0 | PASS |
| state | 103 | 103 | 0 | PASS |
| risk | 112 | 112 | 0 | PASS |
| replay | 13 | 13 | 0 | PASS |
| execution | 234 | 234 | 0 | PASS |
| execution_tester | 64 | 64 | 0 | PASS |
| controller | 338 | 324 | 3 | COUNT_MISMATCH + FAIL |
| management | 403 | 403 | 0 | PASS |
| services | 372 | 372 | 5 | FAIL |
| migration | 33 | 33 | 0 | PASS |
| observe | 52 | 52 | 0 | PASS, synthetic only |
| broker_sessions | 134 | 134 | 0 | PASS |
| clock_provisioning | 81 | 81 | 0 | PASS |
| clock_producer | 85 | 85 | 0 | PASS |
| clock_integration | 97 | 97 | 3 | FAIL |

Complete summaries account for **3118 cases**; accepted matrix proofs cover **2325 cases**, including RED. The original matrix logged 3604 assertions, with 15 unexpected failures plus the one expected RED failure. Partial logs, skipped cases and extra diagnostic invocations must not be counted as passing coverage. Never reduce the registry to fit these observations.

## Implementation machine: fix or diagnose these specific failures

### 1. Services candidate fixtures reuse an occupied home — confirmed fixture defect

`AZR20CandidateHome` at `mt5/Tests/AZ03/ServiceRuntimeCases.mqh:105` always calls `producer.Configure("9821", error)`. The positive case and all four negatives therefore reuse the same home. `CAZServiceProducer::Configure` calls `CAZJournal::Create`; `Journal.mqh:207` explicitly requires an absent journal. The retained native fixture contains both `journal.bin` and the positive `clock-candidate-result.bin` in that home. There is no cleanup of those files between these candidate cases.

These four combined assertions fail: `round20_candidate_stale_challenge_refused`, `round20_candidate_wrong_marker_refused`, `round20_candidate_substituted_digest_refused`, `round20_candidate_expired_refused`. Give the cases independent fixture state and keep binding/configuration fields consistent. Preserve the negative requirements; do not remove the no-result check or change error expectations to hide failed setup. The combined assertions do not log individual conjuncts, so the final refused error/state of each negative remains unproven until its setup actually succeeds.

### 2. Legacy restart combined assertion — unresolved failing conjunct

`ServiceRuntimeCases.mqh:463`: `round20_legacy_restart_producer_not_restored` fails. It combines Step success, producer-not-configured, `LastError()=="operating_http_proof"`, and failed coverage lookup. Log these booleans and both error codes separately, then establish which requirement fails. Do not replace the expected code from the assertion name alone.

### 3. Strategy seed failure followed by fatal array access — reproduced twice

Both the default 55 s run and the separately approved 600 s diagnostic produced **`array out of range in 'StrategyCases.mqh' (332,48)`**, followed by `critical error` and `tester stopped because OnInit failed`.

At line 332 the corrupt-state variant 0 indexes `corrupt.strategy.map.rows[0]` without a valid seed. Before that, guard diagnostics for variants 5 and 6 show `ready=false`, `target_restore=false`, `clean_restore=false`, `seed_index=-1`, and both good retry errors `strategy_input`. Four assertions fail: `strategy_bad_step_rejected_5`, `strategy_bad_step_valid_retry_5`, `strategy_bad_step_rejected_6`, `strategy_bad_step_valid_retry_6`.

Instrument `AZStrategySeed` Init and each seed Step to identify the first failure/error. Repair its cause and ensure the corruption fixtures have the required state/array bounds before deliberately corrupting it. Do not label this a clean-Restore defect solely from the combined assertion; the seed itself already failed. Preserve all intended variants and the 10 isolated assertions. The isolated assertions and later corrupt variants were **not reached** in either run.

This is **not evidence that a longer timeout fixes strategy**. The default runner waited 55 s for a summary after the native fatal error. The approved diagnostic used an ignored strategy-only runner with a 600 s limit; once the same fatal error and stopped Tester were confirmed, the remaining PowerShell summary wait was canceled. No MT5 process was still running. Its wrapper exit -1 records that cancellation, not a second native assertion verdict. The diagnostic is not release evidence. Both runner hashes and the permitted differences are in the results JSON; the tracked runner is unchanged.

### 4. Controller management seed fails in both orders — 14 cases skipped

`phase_fixture_has_real_feed_strategy_bot_and_manual_evidence_0` and `_1` both fail; diagnostics say `seeded=false code=`. The source then continues past seven assertions per order. This accounts exactly for **338 - 324 = 14** missing cases. Instrument the seed stages independently (feed readiness, strategy Init/Step/Save, and the remaining seed requirements) to find the first false condition. Keep the 338 registry count. The separate management suite passes 403 cases; it does not validate these skipped controller phase tests or the former ~22 s Tick2 paths.

### 5. Controller recovery Timer rejects its initial policy-1 frame

`clock_recovery_timer_accepts_operating_frame` fails. Exact diagnostic: `AZ03 replay diagnostic stage=timer_advance_error phase=2 code=operating_replay_lineage staged_seq=1 committed_seq=0`. The fixture's independent head verification and short-root capacity assertions pass. This failing Timer call precedes the policy-2 recovery proposal; distinguish it from the already-carried post-authorization policy-2/operating-home design issue. Compare the staged consumer's lineage/checkpoint against the producer fixture's lineage; preserve replay lineage validation.

Later `clock_recovery_confirm_success`, the confirmed `[policy-1, policy-2]` checkpoint assertion, stale refusal and pending-order refusal all pass. Their current assertions do not prove the additional before/after journal-sequence and record-digest invariance or exported policy/authority content checks requested by ROUND21. Those evidence gaps remain open.

### 6. Integration Loop → candidate → Confirm still fails

`round20_candidate_loop_published`, `round20_candidate_confirm_commits_policy`, and `round20_candidate_result_unchanged_after_confirm` fail. No diagnostic exposes which prerequisite or Loop Step failed. Add nonsecret stage booleans and error codes for Configure, request acquisition, each of the three Steps, candidate publication and Confirm. Keep the actual Loop publication requirement and all guards; do not hand-publish a result to make the fixture pass. Positive candidate services assertions passing does not prove this integration path works.

## Progress and remaining limitations

- **All 11 previously open lifecycle assertions C19–C29 pass**, including startup recovery/work caps, daily BE gating, pause/observe, idle health and literal restart. All nine independent calendar/clock capability cases pass. Per-assert records are in the evidence JSON.
- Producer and integration complete under the original 55 s runtime timeout. Integration's `advance_manifest code=operating_head_digest head_seq=609 walked_batches=0 pending_batch=0` print is retained for correlation; the three failed integration assertions are the candidate assertions above. Do not infer that print itself is a failing positive replay assertion. The service restore/replay assertions pass except for the legacy combined assertion listed above.
- Broker Tuesday/Monday boundary cases and Wednesday-bound refusal pass; contract corrected bounds and plus-one refusals pass. The integration latch success assertion passes on a **58-unit Common path**; L6/L7 end-to-end behavior and latch design ratification remain open.
- Controller summary reports max callback **11499.611 ms**, max Timer **8970.282 ms**, startup Tick/Timer counts **14/13**, feed/publication work caps **8/16**, and one fresh close processed. These are measured fields, not a global callback bound or a performance approval. No full-order management Tick2 measurement exists because its fixtures did not seed. Live journal polling was buffered and misleading about progress; the controller ultimately produced its summary within the existing 600 s timeout.
- The native Observe suite is a synthetic fixture. Actual final-build Observe for two complete trading days, rollover and an accepted setup remains pending. Operating-home transition/policy-lineage handling, legacy acquisition policy, stored-head budget, latch ratification, real installer/monitor acceptance, operator Import/Commit, C1–C8, final freeze/review/certificate, user Live decision and separately authorized real Telegram remain pending.

## Return contract

The implementation machine should resolve the source defects above, add the missing diagnostic visibility where the failing conjunct is unknown, run available Python/source checks, and return a frozen commit with exact changes and remaining unknowns. No native PASS claim is available on Linux. Do not weaken guards, skip failed setup, change fixture outcomes, or move count pins/registry to manufacture a pass. The Windows machine will compile and rerun the affected native gates on that returned head; tests on this head do not carry to changed source.

No product, fixture, registry or tracked runner was changed here. Only documentation/evidence is returned. Risk remains 1000 USD price loss per trade (1% original capital), with costs separate; other strategy/account controls are unchanged.

## Evidence and preservation

- [Sanitized results, counts, proof revalidation and lifecycle coverage](continuation/round22-windows-results.json)
- [Sanitized per-variant diagnostics and selected assertion results](continuation/round22-windows-diagnostics.json)

Raw compiler/Tester logs, private demo binding and generated RunBinding headers stay ignored under `.tmp/round22-validation/` and `.tmp/round14-validation/round22-*`. They are not in this handoff. Protected installation metadata is unchanged by accepted test invocations. All isolated demo tools were restored and baseline hashes independently checked after the final diagnostic; no MT5 terminal, Tester or compiler remained at final inspection. The only production process stopped was user-approved PID 20760 before test snapshots. No real-account trade, SL/TP request, production attach/install, migration commit, trust change or Telegram send occurred. The research DB's known Python timestamp side effect was restored byte-for-byte to its original hash.
