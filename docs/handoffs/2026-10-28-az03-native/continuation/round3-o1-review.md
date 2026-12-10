# ROUND3 scoped independent review: O1

Reviewed checkout `feature/az03-native-mql5`, HEAD `cb4d27f64ed9beb533c9458a7178e41a25fdfe9c`, 2026-10-28. Read-only source review; no MT5, native harness, broker/account, credentials, network, or trading actions. Only this report was written. Other workers' existing modifications were not changed.

## Verdict

**O1 is informational on current code, not a demonstrated material defect.** Its literal observation is correct: `Execution.mqh:536` publishes a volatile reconciliation receipt before unresolved/readiness/TP-correction work returns at lines 537–543. However, this receipt means complete native history/snapshot reconciliation with required durable state changes committed, not permission to trade and not completion of a TP correction. The current consumers maintain that distinction. Moving publication to the final successful return would contradict the deliberate recovery contract already asserted in `ControllerCases.mqh:597–600`.

This is a code-review disposition, not a native acceptance result. Current-source native controller/execution/management suites remain the coordinating agent's responsibility.

## Exact producer boundary and journal semantics

- `Execution.mqh:397–398`: obtains a snapshot, validates it and its binding, obtains history, and validates owned history before processing state.
- `Execution.mqh:519–523`: rejects unexplained same-magic positions and unproven tracked exits before receipt publication.
- `Execution.mqh:524–531`: queues broker transition events into the candidate state; commits any actual state difference before publishing the receipt.
- `Execution.mqh:79–80`: executor commit calls the journal, then stamps/publishes the shared state only after success.
- `Journal.mqh:181–206`: checks ownership/session tip and state sequence, writes header/payload, flushes, writes commit marker, flushes again. A write/flush failure poisons/closes the journal and returns false at line 203. Cursor publication is after both flushes at lines 204–206.
- `Execution.mqh:535–536`: checks sequence exhaustion, then stores exactly the validated sample and advances the volatile sequence. If the earlier reconciliation commit fails, control never reaches this publication. No-change reconciliation legitimately produces a receipt without an unnecessary journal append.
- `Execution.mqh:363–364`: volatile sequence resets at executor construction. It is not the durable journal sequence.

Therefore, the failure trigger is not a failed first durable commit being acknowledged. It is one of the *later* returns below occurring after an independently valid reconciliation stage.

## Actual later failures and effects

| Trigger after publication | Exact path | Current effect |
|---|---|---|
| Unknown entry/amendment or protection quarantine remains | `Execution.mqh:537`, `Unresolved()` at 88–89 | Returns `execution_unknown` while retaining actual inventory receipt. Refreshed readiness rejects unresolved intent/manual state (`Readiness.mqh:65–81`); it does not authorize another request. |
| Independently supplied input/calendar/clock/ownership readiness is missing/stale | `Execution.mqh:538`, `Rebind()` at 127–135, `AZPrepareReadiness()` at `Readiness.mqh:117–123` | Receipt remains available, but current independent readiness fails. Existing test explicitly constructs stale input evidence and requires this result. Controller can refresh evidence from its own feed/services; old failure is not treated as a successful TP correction. |
| A tracked position needs actual-fill TP correction and its preflight/native check/snapshot boundary fails | `Execution.mqh:540–542`, `SubmitAmend()` at 298–358 | Receipt reflects reconciled native observation. Guards reject the target; state-changing cancellation, if any, is durable. Bot management separately requires exact current target (`Management.mqh:168–169`); manual phases can proceed only with their own refreshed readiness and send guards. |
| TP-correction request commit or later cancellation commit fails | `Execution.mqh:336`, 338–358 | Journal rejects/poisons the failed append. Executor does not send before request commit succeeds (`336` precedes send at `359`). Subsequent requests still require journal commits, so retaining the receipt does not bypass durability. Controller's own failed commit additionally poisons the controller (`Controller.mqh:22–25`). |
| TP correction is sent successfully or acceptance remains unknown | `Execution.mqh:359–360`, reached via 542 | Receipt still names the earlier reconciled observation; the new correction intent is durably `unknown`. Refreshed readiness sees that shared-root intent and blocks further phases until exact native reconciliation resolves it. No `Reconcile()==true` assumption can erase the unknown intent. |

Post-commit broker state can also change naturally; the retained receipt is not a fresh send-boundary sample. This is handled by the actual amendment paths, which resample/reconcile and compare material state before sending (`Execution.mqh:338–358`, `553–562`, `587–609`). No counterexample in this scope permits a send using only the receipt sequence.

## Current consumers

- `Controller.mqh:191–204`: captures `prior`, calls executor reconciliation, accepts a fresh receipt only when sequence advanced **and** `LastReconciled` succeeds, then refreshes readiness separately. It returns the original reconciliation result; failed readiness/target work is not converted into `settled=true`.
- `Controller.mqh:304–313`: records settled/failed reconciliation status, then gates bot management on fresh receipt **and** refreshed readiness **and** effective Live **and** coherent current feed/startup cutoff. `settled` intentionally is not the sole phase gate.
- `Controller.mqh:318–322`: reconciles again between bot and manual phases and requires a new receipt plus refreshed readiness for the manual phase.
- `Management.mqh:102–113`: phase helper requires exact executor/sample digest, account binding, current journal sequence and owner generation. It cannot replace the receipt with an invented account value.
- `Controller.mqh:448–461`: adoption requires a fresh receipt plus refreshed readiness. On unsettled target work it preserves the waiting status, flushes it and refreshes readiness again before calling `AdoptReconciled`.
- `ManualBE.mqh:17–22`, `36–44`: adoption/management validates independent reconciliation identity, runs readiness again, rejects Observe, and preserves explicit consent requirements.
- Production Live remains disabled by `Controller.mqh:131–135` (Tester and protected test-root requirement); this review does not recommend changing that guard.

## Existing coverage and minimal follow-up

`ControllerCases.mqh:589–614` covers early history failure producing no receipt (596), late readiness failure retaining a new complete receipt (597–600), a later history failure not requalifying the old receipt (601–605), incomplete history not advancing it (606–607), recovery (608–610), and rejection of a materially altered sample (611–613). These are actual assertions in the current source; they were not executed in this review.

No behavioral source fix is justified merely to move line 536. Minimal additional meaningful coverage, if closing the observation requires a regression test, is one focused fault-injection case using the existing journal-file seam (`ExecutionCases.mqh:55–72` or `StateCases.mqh:29–41`): seed a slippage fill requiring TP correction, let the reconciliation-state append succeed, fail the *next* correction-intent append, then assert (1) `Reconcile` is false with journal failure, (2) receipt advanced once to the exact reconciled observation, (3) shared state contains only successful durable transitions, (4) no SLTP send occurred, and (5) a following manual/bot amendment cannot send through the poisoned journal. This exercises the currently unasserted post-receipt journal-failure boundary without changing the required late-readiness behavior.

A second small test could retain an `unknown` correction intent and assert fresh receipt plus failed readiness/zero later sends, but this is not required to establish the code-level disposition.

## Direct integration checks

No immediate journal-schema contradiction blocks the O1 fixture: `AZControllerOpen` (`ControllerCases.mqh:84–85`) creates through `CAZJournal::Create`; `Journal.mqh:177–179` stamps schema 2 before its first commit. A fixture default schema therefore is not evidence of failure in this path.

The Python migration staging mutex and native `owner.bin` ownership session are distinct (`migration.py:632–638`, `679`; `Ownership.mqh:88–90`), as the current Python docstring explicitly states. Native import additionally requires Observe and a fresh state (`Migration.mqh:243–249`). Neither changes the volatile receipt boundary under review. No separate cross-home concurrency finding is claimed from this limited O1 review.
