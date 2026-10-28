# M2 review

Specification verdict: **CHANGES REQUESTED**.

Code-quality verdict: **CHANGES REQUESTED** (producer/UI field mismatch and incomplete bounded-history presentation).

Reviewed `resume-M2-brief.md`, `resume-M2-report.md`, the exact M2 diff, current `monitor_web.py`, `ui/monitor.html`, and the named HTTP/browser tests against base `3edad72`. Read the existing telemetry producer and monitor-service interfaces only to establish what the UI actually receives. No native-source, M1/S1 implementation, index, HEAD, account, or network actions were taken. No suites were rerun; parent supplied actual Edge desktop/mobile RED and GREEN evidence (29 passed).

## Findings

1. **P2 / Important — Render bot BE evidence from fields the native producer actually publishes.** `src/az03_native/ui/monitor.html:75` reads `be_status` and `be_reason` for every bot position, but `CAZTelemetry.Positions()` publishes neither. Its available bot evidence is `earned`, `be_signal_close_server`, `managed_close_server`, `be_policy_id`, `original_sl`, and `sl` (`mt5/Include/AZ03/Telemetry.mqh:113`). Only the manual-record overlay at UI line 74 creates the two displayed BE fields. Consequently, both actual bot positions show `—` in their BE columns regardless of their independent observed BE state, and the known signal/managed-close/policy evidence is hidden. The browser fixture does not exercise these actual producer fields. Expose the existing evidence with accurate labels (including broker-time provenance), or map an explicit producer-supported state without treating `earned` alone as BE confirmation. Add a browser assertion for two producer-shaped bot positions with different BE evidence plus the manual position.

2. **P2 / Important — Disclose the event/log cap next to the event filter.** `src/az03_native/ui/monitor.html:59` searches only `s.events`, while the monitor-service interface deliberately returns the most recent 150 events and sets `events_truncated` when earlier rows are omitted. The UI never reads that flag; its only coverage warning at line 79 concerns deals. After more than 150 events, searching for an earlier missed-entry reason produces `Chưa có sự kiện phù hợp` without explaining that the search covers only a bounded tail. This violates the full design's explicit history scope/caps requirement and can mislead diagnosis of missed entries. Show a persistent visible event coverage/truncation label beside the filter, distinguish no match in the displayed tail from no historical event, and test a payload with `events_truncated: true`.

## Positive checks and limits

- Random response nonces match both inline script/style attributes; CSP removes the original browser execution block without enabling unsafe-inline/eval. No dynamic telemetry enters HTML or script; table cells, errors, logs, and service payloads use text rendering.
- Ticket keys remain strings and preserve values above `2**53`; optional missing/null prices render as `—`.
- GET routes remain loopback/Host constrained, response caching is disabled, and mutation methods return 405 without reading an attacker-sized request body or invoking the service.
- Polling, navigation, and filtering only issue GET requests; the page has no trading forms or mutation controls.
- Existing browser coverage demonstrates the real served page on desktop/mobile, CSP compatibility, string-ticket rows, a manual status, stale text, and GET-only traffic. It does not yet assert invalid snapshots, null cells, input filtering, actual bot BE evidence, timestamp provenance, automatic polling, or continued independent publishing/BE across web stop/restart. Do not treat these unasserted acceptance items as verified by the 29-pass result alone.
- The parent-reported Ruff E501 correction is excluded from substantive findings.

## Fix1 scoped re-review

Specification verdict: **CHANGES REQUESTED**, limited to the remaining unknown-price case in original finding 1. Code-quality verdict: **CHANGES REQUESTED** on the same case. Original finding 2 is **RESOLVED**.

Reviewed `resume-M2-fix1.diff`, the appended implementation report, and current `monitor.html`; no tests were rerun. Parent supplied actual Edge RED (2 failed), then GREEN (33 passed, 7.20 s) and clean Ruff evidence. This is a scoped M2 review, not Task15 native forward-integration approval.

- Bot rows now expose real producer fields: earned state, signal-close broker timestamp, managed-close broker timestamp and BE policy. Earned alone is correctly labeled as waiting for sweep/rejection, with no claimed BE confirmation.
- **Remaining P2 / Important within finding 1:** the new `p.sl !== p.original_sl` comparison treats unknown prices as evidence. For example, `{be_signal_close_server: 1793145600, sl: null, original_sl: 90}` displays `SL đã thay đổi sau tín hiệu BE`; an omitted price has the same issue. A missing/null stop is not an observed stop change. Require both stops to be finite numbers before classifying their difference; otherwise preserve the known signal and label the SL comparison as unknown. Cover this with a producer-shaped browser fixture containing a signal plus a null/missing stop. This is the original requirement to preserve unknown/null fields, applied to the newly introduced BE classification.
- Event coverage now visibly states the 150-event tail beside the filter, shows the truncation warning, and limits the no-match wording to the displayed log. This resolves original finding 2.

## Fix2 final scoped re-review

Specification verdict: **PASS for the reviewed M2 scope**. Code-quality verdict: **APPROVED for the reviewed M2 scope**. Both original P2 findings and the fix1 unknown-price residual are **RESOLVED**; no remaining findings in this scoped review.

Reviewed `resume-M2-fix2.diff`, the implementation-report update, the current finite-price guard and the browser null-stop refresh assertion. `Number.isFinite` now guards both current and original stop prices, so null, omitted, nonnumeric or nonfinite values retain the explicit signal-known/SL-unknown wording instead of being classified as an observed stop change. The browser fixture changes a previously numeric current SL to null and asserts that wording after refresh on both desktop and mobile.

No suites were rerun by the reviewer. Parent supplied actual-browser RED and 33-test GREEN evidence; `.tmp/m2-fix2-green.txt` remains the authoritative execution record. Approval is limited to these M2 implementation fixes and does not certify native forward integration, independent publishing/BE across web stop/restart, or Task15 acceptance. Earlier evidence limits remain applicable.
