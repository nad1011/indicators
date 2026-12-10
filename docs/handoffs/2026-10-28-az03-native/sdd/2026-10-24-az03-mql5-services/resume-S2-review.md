# Independent S2 spec and quality review — 2026-10-28

Reviewed scope: `c17b9fd..e785c82`, exactly 11 committed files, against the S2
services plan and approved native EA design. Concurrent certificate, migration,
monitor and legacy Python changes are excluded. No source/index/HEAD edits,
native reruns, HTTP, account actions or terminal/process changes were performed.
The only review output is this file.

**Spec review: CHANGES REQUIRED.**

**Quality review: CHANGES REQUIRED.**

## Required changes

### 1. Important / P2 — Actual execution uncertainty notifications are permanently rejected

**Location:** `mt5/Include/AZ03/Services/Outbox.mqh:154-157`.

The native consumer derives receipt creation time only from `candidate.server_msc`
and immediately saves `status="rejected"` when that field is zero. Actual producer
request events have exactly this shape: `CAZExecutor::Commit()` creates
`entry_intent`, `entry_result` (including `reason="unknown"`) and `BE_pending`
events in `mt5/Include/AZ03/Execution.mqh:41-49`; manual amendment uncertainty is
created at lines 57-59. Those paths supply mapped UTC but never set `server_msc`.
Consequently these real events receive a durable rejected receipt with zero
attempts and never reach Telegram, even with valid credentials and transport.
S3 cannot repair the existing receipt by supplying a fresh broker `now`: `Next()`
only returns pending records and `Begin()` only accepts pending receipts.

**Effect:** execution uncertainty alerts required by the approved design
(`docs/superpowers/specs/2026-10-24-az03-mql5-ea-design.md:83-84`) are silently
excluded from the delivery path. The report discloses this exclusion, but it is
a missing required behavior rather than completed S2 functionality. Retaining
the event locally and exposing an independent current-state snapshot does not
deliver the required notification.

**Evidence:** the native fixture explicitly codifies the permanent exclusion in
`mt5/Tests/AZ03/ServiceDeliveryCases.mqh:169-172`
(`delivery_no_invented_request_clock`). Inspection of the real execution producer
confirms that the synthetic fixture matches the missing timestamp, but the
suite does not exercise an actual executor uncertainty through delivery.

**Required correction:** carry the already observed source broker timestamp
from `intent.created_server` / `manual.amendment_close` into these producer
events, with the existing explicit time-basis rules; do not infer a UTC offset.
This requires a small S2 producer-integration extension in `Execution.mqh`.
Keep truly undated diagnostics fail-closed and explicitly audited. Add a native
case that obtains an uncertainty event from the real executor/producer path and
consumes it through Telemetry, durable outbox and mock Telegram without claiming
a fill. Cover restart and the unchanged 15-minute expiry rule.

### 2. Important / P2 — Vietnamese notification text and its new Unicode fixture are ASCII corruption

**Location:** `mt5/Include/AZ03/Services/Telegram.mqh:11-20`;
`mt5/Tests/AZ03/ServiceDeliveryCases.mqh:34-35,89`.

The committed labels are literal question marks, for example
`"?? x?c nh?n m? v? th?"`, `"Tr?ng th?i AZ03"` and `"S? ki?n: "`.
This is not terminal rendering: reading the committed Git blobs as UTF-8 shows
zero non-ASCII text characters; their only non-ASCII bytes are the UTF-8 BOM.
The new setup/detail fixture is corrupted in the same way, and the assertion
named `delivery_unicode_quotes_linkage` compares the rendered result with the
same corrupted ASCII label.

**Effect:** notifications do not provide the escaped Vietnamese text required
by S2, and the new native Unicode assertion passes without testing Vietnamese
text through the real producer/consumer/rendering path. The separate existing
S1 `utf8_transport` assertion does contain genuine Vietnamese and proves raw
transport encoding, but it cannot validate these S2 labels or new fixtures.

**Required correction:** restore genuine Vietnamese labels/setup/details and
verify representative output with independent expected UTF-8 bytes or code
points. Preserve quotes, newlines, linkage and surrogate-safe length handling.
Do not use another copied corrupted label as the only expected value.

## Reviewed behavior that meets S2

- The consumer reads the real `Telemetry.Record()` / `Committed()` wrapper
  format, validates both hashes, exact binding and strict event schema, and
  returns the full event. No trading implementation is imported by its
  production include closure.
- Disk baseline and per-event receipts replace the old in-memory behavior.
  Exclusive native file-handle locking serializes the pending-to-uncertain
  claim; a competing consumer cannot claim the same pending receipt.
- `Begin()` persists uncertainty before HTTP. A crash before the remote result
  checkpoint, including possible remote acceptance, leaves a held uncertainty;
  a proven result is persisted before Ack. Ordinary sent-receipt restart and
  duplicate callbacks cannot initiate another request. Exactly-once remote
  delivery is appropriately not promised.
- Strict JSON rejects duplicate keys, trailing content and invalid surrogates;
  positive signed-64 Telegram message IDs avoid double conversion. HTTP 200
  alone is insufficient; known 400, known 500 retry/backoff and positive 429
  retry-after are distinguished. Token-bearing transport errors remain private.
- Poison/incomplete records retain their original source plus quarantine
  evidence, while scanning can progress to later urgent records. Partial
  publications can later complete. Expired pending/uncertain receipts preserve
  earlier immutable attempt audits. Corrupt receipts and baselines fail closed.
- Python helpers are explicitly reference/wire checks, not native durability
  proof. Inactive Loop/OnStart, scheduling, fresh broker clock acquisition,
  service snapshot publication and runtime activation are intentionally S3.

The selected processing window is 128 records, but `Next()` still enumerates
all outbox filenames to select it. S3 must honor the documented need to keep
advancing scan windows and must not advertise a single empty scan as a complete
backlog count. This is a handoff limitation, not an additional S2 blocker.

## Evidence and verification

Read-only verification of the final retained run
`.tmp/resume-S2-final/c3045a4440cc4399bfdf341c4325f6eb/provenance.json` found:

- All 75 recorded source hashes match current files; the nine scoped native /
  schema files also match the reviewed commit bytes exactly.
- Retained harness binary, standalone-service binary, both compile logs,
  summary and native journal match their recorded SHA256 values.
- The native summary records 117 assertions, zero failures, terminal build
  6283. Provenance records harness compile zero errors / zero warnings; retained
  standalone service compile evidence is also zero / zero. Protected before /
  after digests match and remaining private-agent count is zero.
- The genuine earlier RED 40/4, claim-lock RED 106/1, rejected 105/0 metadata
  run and rejected 117/2 run remain historical evidence; none is substituted
  for the final accepted result. No additional native run was made for review.
- Existing scoped evidence is 72 passed / 3 explicit native opt-in skips.
  Fresh review command `.venv/Scripts/python.exe -m pytest
  tests/test_az03_native_service_contracts.py -q` passed **16 tests in 1.49s**.
  An initial attempt with the system Python had no pytest installed; the
  repository environment command above is the successful verification.

The accepted native evidence remains genuine for its exact assertions and
source revision. It does not resolve the two source/spec defects above and
does not establish production HTTP, active service operation or Task13
execution acceptance. Re-review the fixes and their focused evidence before
marking S2 complete.
