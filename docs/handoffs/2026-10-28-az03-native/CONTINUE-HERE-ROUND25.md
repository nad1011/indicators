# CONTINUE-HERE-ROUND25 — ROUND24 Windows verification return

Date: 2026-11-02 (Asia/Bangkok). Tested source: `fe3f844795b8c9fbf7a2a2ca61987bd2c1622edf`, parent `1e3f488cc2b3c7a165dab8d3dce80baffd56d52e`, branch `feature/az03-native-mql5`.

**Status: CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING. Live and real Telegram remain disabled.** This return changes documentation only. The Windows machine owns review/test; the other machine owns source, fixture and tracked runner fixes. Start here; ROUND24 need not be repeated as a reading exercise.

## Verified on this source

- MetaEditor **6230**: EA, network service and common harness all compile **0 errors / 0 warnings**.
- Full serial native matrix: **21/22 accepted**, including expected RED; **1 complete-but-rejected suite**, no incomplete/fatal suite. **3720 observed cases = 3720 registered**, with **1 unexpected assertion failure**. Accepted-suite case scope is **3623**, not 3720; the rejected 97-case integration suite is excluded.
- Four earlier affected-suite runs: services **372/372**, controller **338/338**, strategy **588/588**; clock integration **97 cases / 1 failure**. The full matrix repeats these results.
- Full Windows Python **3010 passed / 22 skipped / 0 failed**, exit 0, **148.99 s**, after the native matrix on unchanged source. Skips are opt-in native/platform/browser branches, not implied passing coverage.
- Current-source proof revalidation: **26 checked / 24 accepted / 2 rejected**. Both rejected invocations are clock integration with the same failing assertion.
- Controller C19-C29 lifecycle **11/11** and clock capabilities **9/9** pass in each controller invocation; all **14** formerly skipped management assertions now execute and pass.

| Suite | Registry | Summary | Unexpected failures | Verdict |
| --- | ---: | ---: | ---: | --- |
| smoke | 1 | 1 | 0 | PASS |
| smoke-red | 1 | 1 | 0 | EXPECTED_RED |
| contracts | 135 | 135 | 0 | PASS |
| feed | 72 | 72 | 0 | PASS |
| h1 | 118 | 118 | 0 | PASS |
| ifvg | 253 | 253 | 0 | PASS |
| strategy | 588 | 588 | 0 | PASS |
| order_block | 431 | 431 | 0 | PASS |
| state | 103 | 103 | 0 | PASS |
| risk | 112 | 112 | 0 | PASS |
| replay | 13 | 13 | 0 | PASS |
| execution | 234 | 234 | 0 | PASS |
| execution_tester | 64 | 64 | 0 | PASS |
| controller | 338 | 338 | 0 | PASS |
| management | 403 | 403 | 0 | PASS |
| services | 372 | 372 | 0 | PASS |
| migration | 33 | 33 | 0 | PASS |
| observe | 52 | 52 | 0 | PASS |
| broker_sessions | 134 | 134 | 0 | PASS |
| clock_provisioning | 81 | 81 | 0 | PASS |
| clock_producer | 85 | 85 | 0 | PASS |
| clock_integration | 97 | 97 | 1 | ASSERT_FAILURE |

The 4 affected-suite invocations precede the 22-suite full matrix and are excluded from its totals. Every run used the unmodified tracked guarded runner and its original time limits: controller 600 s, replay 1800 s, other suites 55 s. No strategy 600 s wrapper was used. Deliberate RED is accepted only because its exact registered failure/count and current-source proof validate; it is not an unexpected failure.

## ROUND23 fixes now verified

1. Services: all four negative candidate fixtures and the legacy restart assertion pass, together with the unchanged positive/restart neighbors. The diagnostic is identical in both runs:

   ```text
   AZ03 round23_item2 stage=legacy_restart_conjuncts step=1 configured=0 action=clock last_error=operating_http_proof coverage_ok=0 coverage_error=operating_producer_config
   ```

2. Strategy: both invocations complete at 588/588. Every seed Init/Step/Save succeeds; no `ok=0` or `ready=0` seed diagnostic occurs. All 17 corrupt variants have `built=1` and pass rejected/rollback/continuation, all 10 isolated assertions run and pass, and lifecycle executes. Variants 5/6 now print:

   ```text
   strategy_guard_diag variant=5 ready=true seed_error= target_restore=true clean_restore=true bad_ok=false bad_ds=1 bad_ps=0 bad_error=h1_decimal_range good_target=true good_clean=true good_target_error= good_clean_error= step_equal=true state_equal=true seed_index=17
   strategy_guard_diag variant=6 ready=true seed_error= target_restore=true clean_restore=true bad_ok=false bad_ds=1 bad_ps=0 bad_error=liquidity_mapping good_target=true good_clean=true good_target_error= good_clean_error= step_equal=true state_equal=true seed_index=17
   ```

   This verifies the repaired behavior. The old closure had no seed first-failure print, so do not invent an observed pre-fix `i=0/strategy_h1` trace. No old fatal recurs.

3. Controller: both management order seeds succeed, and all 14 formerly skipped assertions execute. Representative prints for **each** invocation:

   ```text
   p4 phase seed stage=strategy_step order=0 ran=1 ok=1 fail_i=-1 code=
   p4 phase seed stage=commit order=0 ran=1 ok=1 code=
   p4 phase seed stage=strategy_step order=1 ran=1 ok=1 fail_i=-1 code=
   p4 phase seed stage=commit order=1 ran=1 ok=1 code=
   ```

   `clock_recovery_timer_accepts_operating_frame` and all recovery neighbors pass, including initial head verification, short-root bound, Confirm, committed checkpoint lineages, stale refusal and pending-order refusal. This closes the initial policy-1 Timer mismatch. It does **not** close the carried policy-2 operating-home design decision or the four missing evidence checks below.

4. Integration: request/config binding and Loop publication are repaired. `round20_candidate_loop_published` and `round20_candidate_result_unchanged_after_confirm` pass in both invocations. **Confirm still fails** as described next.

## Blocking native failure — candidate quote timing, reproduced twice

Both affected and full-matrix `clock_integration` runs produce exactly **97 cases / 1 failure**:

`round20_candidate_confirm_commits_policy`

The same stage pattern appears in both runs:

```text
AZ03 item6 stage=init ok=true code=
AZ03 item6 stage=cfg_stage ok=true code=
AZ03 item6 stage=cfg_confirm ok=true code=
AZ03 item6 stage=pol_stage ok=true code=
AZ03 item6 stage=pub_req ok=true code= request_file=true
AZ03 item6 stage=loop_configure ok=true code=
AZ03 item6 stage=step1 ok=true code= loop_last_error= acquired=true published=false
AZ03 item6 stage=step2 ok=true code= loop_last_error= acquired=true published=true
AZ03 item6 stage=step3 ok=true code= loop_last_error=service_calendar_http acquired=true published=true failed=false
AZ03 item6 stage=confirm ok=false code=operating_quote_stale policy_file=false authority_file=false
AZ03 item6 stage=after_read ok=true code=
```

`service_calendar_http` is the deliberately failing fake calendar response on Step 3; Step 3 itself succeeds, and candidate remains published/not failed. The first failed stage is **Confirm**, not source acquisition or publication. The refusal leaves both policy/authority exports absent. Do not count this as a successful ceremony or substitute hand-published output.

Read-only decoding of the nonce-scoped retained native result, using the existing Python contract decoder, shows these **synthetic fixture** values:

| Invocation | Lease UTC | Lease server | Quote UTC | Pair / produced uptime (ms) | Initial quote lead |
| --- | ---: | ---: | ---: | ---: | ---: |
| round24-affected-clock_integration01 | 1767661197 | 1767671998 | 1767661200 | 2092484 / 2092484 | 3000 ms |
| round24-matrix-clock_integration01 | 1767661197 | 1767671998 | 1767661200 | 3163343 / 3163343 | 3000 ms |

`ClockIntegrationCases.mqh` comments predict `observed_utc=1767661198`; the actual native artifact has **1767661197**. `AZRiskFixture` supplies quote server epoch **1767672000**, whose UTC image at the fixed fixture offset is **1767661200**. Thus the bound quote is **3000 ms ahead of the lease observation** before elapsed monotonic time is added.

`OperatingClock.mqh:617` checks `abs(quote_utc_msc - (lease.observed_utc*1000 + delta)) <= 2000`. The candidate's produced and pair uptimes are equal. Earlier freshness validation has already passed; for this fixture the quote refusal is consistent with `delta < 1000 ms` (too early to bridge the 3 s lead), not an assumption that the runner was too slow. Do not claim an exact delta: current stage prints are emitted after all calls, so Step-to-Confirm elapsed time is **not instrumented**. The observed code and native bytes are evidence; the exact call-time delta remains missing.

**Implementation-machine next task:** correct the positive fixture's quote/HTTP/pair timeline using a causal, coherent observation; add nonsecret per-stage monotonic timings and quote/derived deltas if needed to demonstrate it. Review `AZRiskFixture`, `CAZR20CILiveSource`, `CAZR20CILiveTransport`, the lease actually built by the producer, and `ValidateCandidate`. Preserve real Loop publication, real Confirm, original freshness/quote/expiry/coverage/replay guards, negative cases and count integrity. Do not widen guard bounds, remove the failing assertion, lower the registry or add an unexplained sleep to fit this machine.

## Additional evidence/design work still open

- **Four carried Item 5 evidence gaps:** verify before/after journal sequence invariance and authorization record digest invariance for refused stale/pending operations; decode and validate the exported policy and authority contents, not just file existence. Passing current recovery/state-digest assertions does not prove these. New assertions need derived registry/count-pin updates, not a forced unchanged total.
- **Measured management callback latency:** round24-affected-controller01 (order 0: **25889.899 ms**, order 1: **26248.593 ms**); round24-matrix-controller01 (order 0: **25522.420 ms**, order 1: **25432.206 ms**). These are actual full-controller management paths that were previously skipped. Startup summary `max_callback_ms` is a separate measurement and is **not** a global maximum. No blanket latency/performance acceptance follows from a green assertion or completion inside the 600 s test window. Source/design owner must provide a justified disposition; Windows review has not patched it.
- Operating-home policy-2 transition/lineage and legacy acquisition policy remain design-owned. The initial policy-1 Timer fix does not settle them.
- Latch Q1–Q3 ratification/L6–L7 behavior and 768/stored-head/48 h budget with actual binding margin remain open. Do not silently select a policy during fixture repair.

Return a frozen source closure with source review, updated tests/count reasoning when changed, and a concise disposition for each item. No native execution may be claimed on the other machine. Windows then recompiles all three products first, reruns affected gates and required matrix/proof/Python checks on the resulting closure. Do not reuse this closure's native proof for changed source.

## Evidence and preservation

- [Windows results](continuation/round24-windows-results.json): compiler identity and log hashes, exact counts/verdicts, proof revalidation, Python result, controller metrics and preserved hashes.
- [Sanitized diagnostics](continuation/round24-windows-diagnostics.json): original fixture stage prints and selected relevant assertion results. Raw private journals and bindings are not published.
- Ignored local raw runs: `.tmp/round14-validation/round24-*`; local helpers/retained analysis: `.tmp/round24-validation/`. Do not publish private demo authorization, generated RunBinding headers, raw journals, credentials or private bindings.
- All tracked source, fixture, registry and runner files remain unchanged; no production deployment, MT5 attach, Import/Commit, trust modification, real account trade/SLTP request or real Telegram send occurred. Isolated demo tool hashes and the research DB are restored and verified. No terminal64/metatester64/metaeditor64 remains after verification; MT5 may be reopened.

After source/native gaps close, real installer/monitor, operator Import/Commit, real final-build Observe for at least two full server trading days plus rollover and accepted setup, C1–C8, final freeze/review/certificate and the user's Live decision still remain. Those actions are not performed or newly authorized by this verification return. Real Telegram remains a separate permission. Native Observe 52/52 is synthetic only.

Risk stays **1000 USD price loss per trade (1% original 100000 USD)**; fees/swap/deviation are separate. TP 2.25R, structural SL, liquidity/rejection BE, regional locks, multiple-position support and account guards are unchanged. No strategy optimization or financial research rerun occurred.
