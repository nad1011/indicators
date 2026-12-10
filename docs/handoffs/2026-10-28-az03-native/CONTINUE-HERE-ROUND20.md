# ROUND20 — implementation return after actual ROUND19 Windows tests

Start here. Reviewed source commit: `9e73bf2825cf6ad4a5f741e7c646a65d8291d9e3`.
Its parent is `5e67416250fd8e42281a8410da4912f6b2930775`. The 43-file
received diff and all seven reported Git blob prefixes matched. The Windows
lane made **no product, fixture, registry, or tracked runner changes**.

Status remains **CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING**. This return
contains real Windows results, not release acceptance. Live/Telegram stay
disabled; no production install/attach, operator Commit, trust action, or
real trade/SLTP was performed. Risk remains USD1000 price loss, costs separate.

Read [the Windows report](continuation/round19-windows-review.md) and
[sanitized results](continuation/round19-windows-results.json). Raw journals,
private bindings, tool binaries and receipts remain local and ignored.

## What is now verified

- MetaEditor/MT5 build6230: actual EA, actual service, and common harness
  compile with **0 errors / 0 warnings**. Previous compile defects are gone.
- Full Windows Python: **2988 passed, 22 skipped, 0 failed**, exit0.
  Scoped Ruff and received diff whitespace checks pass. s2/s3 count fixes pass.
- Every one of the 22 registered native suites was invoked serially.
  **19 completed with 2930 cases**; their observed counts match the registry.
  **14 ordinary suites PASS**, deliberate smoke-red is independently verified
  as the expected RED, **4 completed suites FAIL**, **3 time out**.
- The 3677 registry total is still a prediction, not a completed/accepted total.
- P4 standalone: **14/14**, accepted. Full Controller: **334 cases / 36 failed**.
  The six earlier management-phase failures now pass in both orders. Missing
  local-input load takes 0 monotonic ms in both runs, not the old ~299s stall.
- Replay: **13/13**, accepted, using the existing frozen task8 pack. This is
  software parity validation, not a new financial study or live latency proof.

## Next implementation batch — OTHER MACHINE, no Windows required to write it

Do not start the main plan again. Fix these concrete failures and finish the
remaining production path. Do not merely update report status/counts.

1. **Finish producer candidate mode.** `Services/Loop.mqh` acquires a candidate
   request, but its own comments still say the producer will emit the candidate
   frame "one day". `Step` does not produce/publish a candidate result. The
   authorization plumbing alone is not an end-to-end ceremony. Implement the
   approved candidate flow and caller wiring with real policy/config/history/
   challenge/marker linkage and freshness; ordinary ready frames must remain
   refused as a shortcut. Add actual candidate-production-to-Confirm tests.
2. **Operating replay and restart:** clock_integration times out with nine
   logged failures. Existing diagnostic: service blocked with
   `operating_head_digest`, sequence0, 51 Timer calls. Distinguish manifest
   verification from replay-chain termination before choosing a fix.
   Services completes357 with two new restart failures:
   `round18_restart_producer_restored_without_lease` and
   `round18_restart_producer_coverage_preserved`. Add bounded, nonsecret
   diagnostics around writer Begin / replay / RestoreView if needed; keep
   verified coverage and no-lease-on-restart semantics.
3. **Controller startup/service/recovery:** resolve all 36 failures listed in
   the JSON. They include durable service acceptance, startup/backfill,
   processing a new Observe close, Pause/Observe, literal restart, extension
   and recovery Confirm. Decide whether each failure exposes a product defect
   or an outdated fixture; do not weaken production gates to satisfy fixtures.
   Full recovery Confirm is now actually attempted and FAILS; it is not just
   a pending Windows run. P4 management phases are not the failing group now.
4. **Strategy guards:** the partial Strategy run logs four failures:
   `strategy_bad_step_rejected_5`, `strategy_bad_step_valid_retry_5`,
   `strategy_bad_step_rejected_6`, `strategy_bad_step_valid_retry_6`.
   It then times out with486 logged assertions. Preserve reject/rollback/retry
   requirements; add diagnostics for seed/restore/Step rather than changing
   expected behavior without evidence.
5. **Broker trading days:** fix or explain `g3_wednesday_finalized` and
   `g3_wednesday_quote_counted_for_wednesday_only` in
   `BrokerSessionsDriverCases.mqh:290`. The suite completes133 with two failures.
   Do not guess a historical DST/calendar conversion to make it pass.
6. **Confirmed fixture arithmetic defect:** `RawProofCodecCases.mqh:54` uses
   `C:/` +169 characters + `/`: home173 UTF16 units plus artifact suffix86
   equals259. Production's approved maximum is258, so that positive assertion
   must fail. The supplementary-character positive is also173 units. Correct
   the fixture boundary, retaining the production258 limit and the negative
   next-unit tests. This explains the two Contracts failures; Common path
   length is not the cause of these fixed absolute-path assertions.
7. **Runtime completion and performance:** Producer times out after33 passing
   assertions, immediately after `clockprod_proves_coverage_advance`; the next
   source block enters a second writer's Configure/Begin. Integration and
   Strategy also have no accepted final summary. Do not infer deadlock from
   the last print. Instrument duration/stage/prefix size and establish actual
   completion bounds before any justified runner timeout change. No timeout
   or production bound was loosened on Windows. P4 Tick2 callback times are
   ~22.025s / ~21.870s; Controller's separate906.571ms summary metric does NOT
   bound those paths. Retain these availability measurements in the review.

## Carried source/design items

Close or explicitly scope mirror candidate-segment/journal-absent parity,
full latch workflow coverage and latch semantics ratification, the stored-head
768/budget decision, and stale report wording. 1024/126/1,018,953,728 are still
proposals, not adopted limits. Staged service startup remains a future
enhancement; it must not be described as implemented or single-shot work as
bounded. Real-host service/EA home equality has not been operationally proven.

## Return contract

Return one frozen source commit, changed-file inventory, targeted Python
results plus full available Python results, updated native count predictions,
and a disposition for every failure above. Native results for changed source
stay NOT RUN on the other machine. Do not label source complete while candidate
mode or required production wiring remains absent. Do not erase these Windows
failures, count partial journals as a passing suite, or inherit old proofs for
changed closure. All raw logs stay private; use sanitized fixture diagnostics.

Then this Windows machine reruns changed gates and revalidates proofs. Only
after acceptance comes installer/monitor and the separately required operator
Import/Commit, C1–C8, final-build real Observe (two complete server trading days,
rollover, accepted setup), final review/certificate and the user's Live decision.
Synthetic Observe PASS here does not satisfy real Observe.

## Storage / local runner note

Repeated executable snapshots caused local disk exhaustion during the first
Migration setup; Observe stopped before invocation. Fresh Migration/Observe
runs subsequently passed after storage recovery. Replay's first setup used
the manifest filename where the runner requires its directory; corrected fresh
invocation passed. Neither setup failure is a native product result.

Duplicate immutable test tools were consolidated using verified SHA256 NTFS
hardlinks; raw evidence paths/bytes remain intact. Caches may be regenerated.
The private demo terminal tools were restored and hash checked after each run.
No installed MT5 files or production/private state were removed. New Windows
orchestration must preflight disk space and wait for late tester exit before
restoration; ignored local scripts do not replace the tracked guarded runner.
