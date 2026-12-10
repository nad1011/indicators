# Task 10 fix round 1 review

## Verdict

**Spec compliance: Needs fixes. Code quality: Needs fixes.** I1, I2, I3 and M4 are addressed in the native implementation and targeted tests. One new Important wire-contract defect remains in the fix.

Reviewed BASE `53a22ddbe66cb7b9da42c2cf700c8e5075ef8dd9` to HEAD `3c0837c6ebe16902c416469efa508a6a0a89ad59`, using the complete 74175-byte, nine-file `review-task10-fix1.diff` once in sequential chunks. Untouched implementation and prior Task 8 minors were not reopened.

## Original findings

- **I1 — ADDRESSED in producer/guards.** `mt5/Include/AZ03/Broker.mqh:269` retains raw account data and component errors; `Broker.mqh:283` retains each ticket independently of its quote/spec/valuation readiness. Entry-only validation is explicit at `Broker.mqh:110`, used by `mt5/Include/AZ03/Risk.mqh:22` and `Risk.mqh:74`. Target BE separately requires its current bound executable quote and tick/point/digits at `mt5/Include/AZ03/Readiness.mqh:103`. `CAZNativeBroker::Snapshot` calls the same `SnapshotFromReads` producer exercised by the protected injected-read fixture (`Broker.mqh:322`, `Broker.mqh:347`); the tests do not merely prebuild FakeBroker permission booleans. `mt5/Tests/AZ03/RiskCases.mqh:107` covers expired policy, failed margin, unsupported/unprotected manual exposure, unrelated quote failure and entry-only tick-value failure while preserving eligible BE. Target quote/spec failure, raw inventory failure, ownership loss, Observe, input loss and unresolved amendments still deny the affected capability. The new wire mismatch below is distinct from the original unconditional native-capture gate.
- **I2 — ADDRESSED.** `contracts/az03-native-v1.schema.json:1406`, `:1684`, `:1869` and `:2080` use `anyOf` required-presence branches for every declared new bundle member. Full-bundle required sets include the new raw/entry component fields. `tests/test_az03_native_risk.py:110` covers all 35 individual triggers, validates wholly legacy and full native records, uses nonempty nested inventory examples, and checks partial native costs inside a legacy plan at `:123`. The observed sentinel-only hole is closed without disallowing wholly legacy forms.
- **I3 — ADDRESSED.** `mt5/Include/AZ03/Broker.mqh:182` wraps the raw integer property read and sets `broker_symbol_integer` with symbol/property/native-code detail on failure. The shared producer fixture injects code 4802 and observes it in the actual produced target's `spec_error` (`mt5/Tests/AZ03/RiskCases.mqh:146`).
- **M4 — ADDRESSED.** `mt5/Tests/AZ03/RiskCases.mqh:235` and `:237` now reseal the deliberately changed balance, preserve the unchanged ledger and assert exactly `daily_cash_mismatch`. The balance is restored and resealed before the fee case.

## Strengths

- The narrow protected read seam reuses production capture/coherence/validation code, while native configuration and execution remain unavailable to ordinary fixtures. The 37 added native assertions check both retained raw inventory and capability-specific denial/permission.
- Readiness/error/spec fields are included in the immutable snapshot digest. Entry-unready snapshots cannot silently contribute zero account risk through `AZSize` or `AZAdmission`.
- The fix preserves source strategy, account limits, monetary sizing rules and existing state-root/codec boundaries. Its schema change is scoped to the new evidence and conditional bundle rules.

## New breakage

### Critical

None found.

### Important — N1: complete raw failure snapshots cannot satisfy their wire schema

`mt5/Include/AZ03/Broker.mqh:269` starts an unavailable account quote with `AZQuote`'s empty payload; `Broker.mqh:283` likewise starts per-ticket quote and management spec with empty payloads. On failure, these are intentionally retained with `quote_ready=false` / `spec_ready=false` and explicit component errors, and the raw snapshot is now valid. The fix's schema still unconditionally requires the ordinary fully populated quote payloads, and the new per-ticket `spec` at `contracts/az03-native-v1.schema.json:5078` unconditionally references the full `symbol_spec`. The new readiness/error members at `:1344`, `:5081` and `:5093` provide no alternative representation for unavailable data.

A focused read-only probe against the real `validate_record` first accepted a fully populated account snapshot, then confirmed these failures despite the appropriate readiness=false and explicit error fields:

- unavailable account quote with the producer's empty quote ID: `account_snapshot.quote.id: empty identifier`;
- unavailable per-ticket quote with an empty quote ID: `account_snapshot.positions[0].quote.id: empty identifier`;
- unavailable management spec with the producer's empty default binding: `account_snapshot.positions[0].spec.binding.server: empty identifier`.

These correspond to the shared producer's quote/spec failure outcomes, including unrelated manual-quote failure where owned BE remains eligible. Thus the newly supported complete raw observations cannot be represented by the declared wire contract. Existing schema tests generate only populated quote/spec payloads and do not cover these producer outcomes.

Define an explicit unavailable quote/spec wire representation, conditioned on readiness and a nonempty component error, while retaining full existing quote/spec validation for ready components. Preserve all-or-none outer bundles. Add focused cases for the actual failed account quote, failed unrelated ticket quote and failed target management spec; ready-target quote/spec validation must remain strict.

### Minor

No additional findings in the fix scope.

## Evidence and named checks

- **Current source/evidence binding:** retained nonce `a25fd97939b246d8abf4e539f15f06c9` has all 49 recorded source hashes equal to current files. Actual summary, invocation journal, compiler log, compiled harness, runtime binary and compiler binary hashes match provenance. The current invocation's actual journal contains **110 assertions / 0 failures**, including **37** shared-producer assertions; actual compiler tail is `Result: 0 errors, 0 warnings`. Money observations remain 2.00 lots / 100.00 USD price risk / 84.00 USD additional reserves, and 0.91 lots for 109 points.
- **Genuine RED:** retained nonce `943a7156b5a240f3b700de12491ac32a` has actual **110 assertions / 27 failures** and compiler **0/0**. Its source differs from the final source as expected. Artifact hashes match its retained provenance. Invocation counts were scoped to the requested nonce, excluding historical runs in the retained journal.
- **Reported validation:** read `.tmp/task10-fix1-scoped-final.txt` ending `92 passed, 5 skipped in 2.68s`, `.tmp/task10-fix1-final-proof.json`, and `.tmp/task10-fix1-controller-proof.json`; the latter records accepted current-source proof, 110/0 and compiler0/0. The implementer reports Ruff/diff checks clean. The earlier 2048/16 full run predates this fix and is not claimed as a post-fix full regression.
- **Concrete unanswered wire risk:** only the focused Python `-B` probes above were run. They used the existing schema sampler/validator and changed unavailable component payload fields. No pytest suite, MT5 invocation or native account API was run.
- **Review boundaries:** no subagents, source/index/HEAD mutation, Git rerun or broad crawl. Only this requested report was written.

## Out-of-scope observations and limits

Production broker API/runtime/trade evidence remains Task 11; the injected producer is not runtime certification of `OrderCalcProfit`, `OrderCalcMargin` or broker history. Trusted history-prefix persistence, independently sourced official/day/clock/calendar evidence and prior Task 9 release gates remain integration requirements. No new defect is asserted in those unchanged areas. Integration must use target-specific `AZStopImprovementReady` for amendments; shared `AZManagementReady` alone is not an amendment authorization.

