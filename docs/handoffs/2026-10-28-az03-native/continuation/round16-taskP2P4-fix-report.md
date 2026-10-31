# ROUND16 P2+P4 — FIX report (fix-only, after FAIL independent review)

Fix worker. Base `2c8e2909afedfbe9aaba58f49827a68fdd8e427a` on
`feature/az03-native-mql5`, local tree `~/workspace/az03/2c8e290/`.
This fix applies EXACTLY what the independent review
(`round16-taskP2P4-coalesce-controller-review.md`, verdict FAIL on
one narrow registry finding I1, plus minors M1 and M3) prescribes,
and nothing else. The user explicitly agreed to this fix before
the tree is handed back to the main machine. No push, no Live, no
production EA attach, no migration commit, no real Telegram send,
no guard/limit change, no change to the 258 bound, no
`gpt-6-astra`.

## Files changed (3 only)

| File | Before | After |
|---|---|---|
| `mt5/Tests/AZ03/suites.json` | `clock_producer.case_count` 77; suite total 3609 | `clock_producer.case_count` 78; suite total 3610. No other suite value changed (controller 334, clock_integration 53, clock_provisioning 61, all others untouched). |
| `docs/handoffs/2026-10-28-az03-native/continuation/round16-taskP2P4-coalesce-controller-report.md` §6 (recount) | `clock_producer`: 74 → 77, with a "pre-existing off-by-one" correction (73 calls vs suites.json 74); new total 3609 (3604 − 1 correction + 4 + 2) | `clock_producer`: 74 → 78. The file contains 77 literal `AZAssert` calls; +1 runtime harness assert under the established counting convention (literal asserts + 1 harness assert) gives a registry value of 78. The "pre-existing off-by-one" assertion is removed: 73 literal + 1 harness = 74 was already correct; 73 + 4 new = 77 literal, + 1 harness = 78. New total 3610 (3604 + 4 producer + 2 controller; equivalently 3609 + 1 registry correction). The phrase "pre-existing off-by-one" now occurs in the report only in the sentence stating that claim was wrong and is removed — it is not retained as an assertion. |
| `docs/handoffs/2026-10-28-az03-native/continuation/round16-taskP2P4-coalesce-controller-report.md` §1 (Fix wording, M1) | "In `Poll`, immediately after `CommitBatch` succeeds and before any further mutation, when `emit_coalesce` is true" | "In `Poll`, immediately after `CommitBatch` succeeds and the writer-independent group append, when `emit_coalesce` is true" — per review §1: the group append (lines 433–434) happens BEFORE the head capture (line 448), so the capture is immediately after commit *and the writer-independent group append*, not before any mutation at all. |
| `mt5/Include/AZ03/Ownership.mqh` line 19 (comment only, M3) | `// in the Tester only, and ONLY the positive Timer block uses it.` | `// in the Tester only, and the Timer block and recovery case use it.` No code changed in this file; the comment now matches the approved `AZControllerShortRoot` extension to the recovery case. |

No other file was touched: NO source (`.mqh`/`.py` production code),
NO test files, NO other `suites.json` values, NO guard, limit, or
bound changes. In particular `Services/ClockProducer.mqh` (P2 fix),
`ClockProducerCases.mqh`, `ControllerCases.mqh`, and
`clock_producer.py` are byte-untouched by this fix worker.

## Verification (mandatory, exact results)

(a) Mechanical recount of producer literal asserts: **77**.
Method: count of `AZAssert(` occurrences on non-comment lines of
`mt5/Tests/AZ03/ClockProducerCases.mqh` (raw occurrence count is
also 77). Note: total `AZAssert` mentions in the file are 79,
including 2 non-call mentions — this explains the review's
79-line remark; the literal-assert occurrence count is 77.

(b) `suites.json` sum: **3610**, with `clock_producer` = **78**
(77 literal + 1 harness), `clock_integration` = 53,
`clock_provisioning` = 61, `controller` = 334. Both checks match
the review's prescribed values exactly.

(c) Focused Python tests (the implementer's exact 8-file list,
`PYTHONPATH=src`, `python3 -m pytest ... -q`):
`test_az03_native_clock_adoption.py`,
`test_az03_native_clock_producer.py`,
`test_az03_native_clock_producer_extra.py`,
`test_az03_native_coalesce_digest_p2.py`,
`test_az03_native_controller_recovery_p2p4.py`,
`test_az03_native_operating_certification.py`,
`test_az03_native_path_bound_p1p3.py`,
`test_az03_native_controller.py` →
**125 passed, 1 skipped (pre-existing), 0 failed in 6.31 s** —
exact match to the implementer's and the reviewer's runs.

(d) Scoped Ruff (`python3 -m ruff check
src/az03_native/clock_producer.py
tests/test_az03_native_coalesce_digest_p2.py
tests/test_az03_native_controller_recovery_p2p4.py`) →
**All checks passed!** This fix changed no Python file, so this
is confirmation only; there was nothing Python-side to fix and
no failure to classify.

## Scope statement (explicit)

Scope was limited to I1 + M1 + M3 only. Per the review, no full
re-review is needed after this fix. All native cases remain
**NOT RUN** on this Linux machine (no MT5/MetaEditor) and must
never be reported as passed; native compilation remains unproven
here. The 6 phase failures and the ~299 s latency gap remain
OPEN with Windows diagnostics owed; the services-fixture decision
remains OPEN with its owner. Overall status remains
`CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`. Live stays
disabled, production stays Observe-only.
