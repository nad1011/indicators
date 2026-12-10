# Task 10 review

## Spec Compliance

- **Issues found.** The required task files and interfaces are present, but three binding requirements need fixes: entry-only economics can block production BE, partial native wire bundles remain accepted, and one native property failure does not populate `AZError`.
- **Cannot verify from this diff:** real production `OrderCalcProfit`/`OrderCalcMargin`/history sampling and trade execution. Ordinary fixtures cannot configure the production adapter (`mt5/Include/AZ03/Broker.mqh:217`); Task 11 must supply that runtime evidence. The native fixture proof is not production broker certification.
- **Scope preserved:** all 13 changed files belong to Task 10 implementation, typed/schema wiring or its tests. The diff does not change the original strategy/reference/Pine/databases, `AZState`, full-state codec, inventory or default replay codec. Unchanged structural-stop/liquidity-BE algorithms remain prior-task evidence; this review does not reopen Task 8 M1/M2 or certify historical clocks.

## Strengths

- `mt5/Include/AZ03/Risk.mqh:51` floors native volume against the full 100 USD price-loss budget, with min/max/step/directional symbol limits. `Risk.mqh:62` adds future costs separately; `Risk.mqh:63` keeps the 2.25R target and outward tick rounding without moving the original stop.
- `mt5/Include/AZ03/Risk.mqh:117` aggregates every ticket's remaining liquidation-to-stop loss and future reserve with new risk; `Risk.mqh:120` uses the maximum of account margin and summed ticket margins. Accrued swap is not added again. No numeric position cap or global 12-hour readiness latch was introduced.
- `mt5/Include/AZ03/Broker.mqh:103` validates two ordered captures against the trusted complete prefix, including unchanged retained-prefix digest at `Broker.mqh:128`. The production path actually performs both native reads and a post-read immutable snapshot check (`Broker.mqh:319`); it does not rely only on fixture proof booleans.
- `mt5/Include/AZ03/DailyLimits.mqh:14` binds exact account/day/ledger evidence. `DailyLimits.mqh:82` requires official evidence for boundary exposure, and `DailyLimits.mqh:93` implements 0.97 * max(exact starting balance, exact starting equity). Flat-now does not stand in for flat-midnight proof.
- `mt5/Include/AZ03/Readiness.mqh:12` checks immutable snapshots; `Readiness.mqh:56` checks real input lineage and bounded freshness. Ownership, clock, calendar, reconciliation, intents and Observe are separate guards. Timestamp replacement alone does not replace missing component payload.

## Issues

### Critical

None found.

### Important

1. **Production snapshot acquisition makes entry economics a prerequisite for BE.** `mt5/Include/AZ03/Broker.mqh:184` calls `Economics` for every policy during unconditional `Capture`; `Broker.mqh:164` rejects expired/invalid cost evidence. `Broker.mqh:199` also refuses unsupported/unprotected account exposure and the following valuation block requires native profit/margin calculations for every ticket before producing any snapshot. `AZManagementReady` and `AZStopImprovementReady` ultimately require that snapshot through `mt5/Include/AZ03/Readiness.mqh:12` and `Readiness.mqh:84`. Thus an expired future-swap/fee policy, a failed entry-margin conversion, or unrelated unsupported manual exposure prevents an otherwise eligible owned liquidity BE from being guarded and amended. This contradicts the binding split: ownership/input/clock/calendar/reconciliation guard BE; daily/economics additionally guard entry. Separate complete raw inventory/quote acquisition from entry valuation/economics readiness, retaining explicit failures and entry denial. Add coverage for the actual native-producer path; the FakeBroker case at `mt5/Tests/AZ03/RiskCases.mqh:276` removes only daily evidence and bypasses this production coupling.

2. **Conditional native bundles trigger only on one sentinel member.** `contracts/az03-native-v1.schema.json:1393` requires the full snapshot bundle only when `id` exists; analogous branches at `:1551`, `:1718` and `:1883` trigger only on `economics_id`, `setup` and `method`. Other newly declared members are accepted individually as hybrid legacy/native records. A focused read-only call to the real `validate_record` accepted a valid legacy `account_snapshot` separately augmented with `content_digest`, `observed_msc` or `complete`; adding only `id` was rejected. This violates the explicit all-or-none new-bundle rule. Trigger the full required set when **any** member of that new bundle appears, preserving wholly legacy forms, and test each new member as the trigger. No runtime order-permission bypass was demonstrated; the defect is in the required wire contract.

3. **A native symbol-property failure returns no explicit error.** `mt5/Include/AZ03/Broker.mqh:158` places `!SymbolInfoInteger(symbol,SYMBOL_DIGITS,digits)` first in a short-circuit chain whose body is `return false`. If this read fails, none of the `Number(...,error)` helpers execute, so the method returns false with an empty or stale `AZError`. Snapshot output still fails closed, but the binding requirement that every native property failure be explicit is unmet. Give the integer property read its own checked error path, including the native failure code, and exercise it through an injected producer read seam or the later guarded adapter runtime fixture.

### Minor

4. **Deposit/withdrawal mismatch tests stop before reaching reconciliation.** `mt5/Tests/AZ03/RiskCases.mqh:162` and `RiskCases.mqh:163` change `account.balance` without resealing the immutable snapshot, so `AZDailyBaseline` fails at `mt5/Include/AZ03/DailyLimits.mqh:8` with `snapshot_invalid`. These assertions do not establish the named deposit/withdrawal reconciliation behavior. Reseal after the intended account change, preserve the unchanged ledger, and assert `daily_cash_mismatch`. Later fee/swap tests do reach the actual cash check, so this is a coverage-quality gap rather than evidence that the cash algorithm is wrong.

## Named checks and retained evidence

- **Review scope:** read the supplied 139534-byte `review-6adc879-53a22dd.diff` once in sequential chunks; no separate changed-file source reads, Git reruns, source/index/HEAD changes, subagents, native invocations or suite reruns. Only this requested report was written.
- **Partial-bundle risk:** one focused Python `-B` validator probe against the existing record helper/real unchanged validator produced `ACCEPTED ['content_digest']`, `ACCEPTED ['observed_msc']`, `ACCEPTED ['complete']`, and `REJECTED ['id'] account_snapshot: missing required fields`.
- **Official daily-rule risk:** checked only `docs/az03-mt5-bot.md:179` through the immediately relevant Summer rule text; it agrees with the controller's max(balance,equity), 3% ruling.
- **Stale/unsupported proof risk:** inspected actual retained provenance, summary, compiler output and invocation journal under `.tmp/az03-native-tests/037f1f021c9a428f99359348f1b7ac3d/`. All 49 recorded current-source hashes match current bytes; summary/journal/compiler log/compiled binary/runtime/compiler binary hashes match their provenance. The actual current invocation has 73 assertions, zero failed; compiler output is `Result: 0 errors, 0 warnings`. Its money observations are 2.00 lots / 100.00 USD price risk / 84.00 USD additional reserve and 0.91 lots for 109 points. The retained journal includes earlier runs; counts were scoped to the current nonce's invocation, not those historical failures.
- **Genuine RED risk:** retained summaries and actual invocation journal blocks show initial 37 assertions/14 failures, prefix 62/3, lineage 73/1, then final 73/0. Prefix failures name fresh-quote failure, mutated price-risk proof and automatic prefix extension; lineage failure names same-direction close.
- **Reported-regression risk:** inspected `.tmp/task10-full-regression.txt` ending `2048 passed, 16 skipped in 41.35s`, `.tmp/task10-risk-final.txt`, `.tmp/task10-final-proof.json`, and `.tmp/task10-controller-proof.json`. The full-run log is clean. These results do not establish production broker execution or fix the earlier unrelated Win10053 issue. No repeated suite was needed.
- **Trust limits:** integration still owns acquisition/persistence/trust of the initial or previous complete history anchor, official evidence, clock/calendar and ownership evidence. Two matching native history captures provide same-provider synchronization/retention proof, not independent broker truth. Task 9 startup O(history) and two-connected-terminal gates remain future release limits.

## Assessment

**Task quality: Needs fixes.** The sizing, aggregate-money and complete-prefix/daily algorithms are coherent and the retained fixture evidence is authentic. Correct the producer capability split and all-or-none wire conditions, make the native property error explicit, and strengthen the misdirected cash tests before Task 11 integration.
