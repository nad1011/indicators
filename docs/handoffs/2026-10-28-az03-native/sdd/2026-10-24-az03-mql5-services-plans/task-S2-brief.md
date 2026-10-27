### Task S2: Durable outbox and broker-confirmed notifications

**Files:** Outbox.mqh, Telegram.mqh; extend ServiceCases.mqh and contract tests.

**Interfaces:** `CAZOutbox::Next(datetime now,AZEvent &event,AZError&)`;
`CAZOutbox::Ack(string event_id,string status,datetime now,AZError&)`;
`CAZTelegram::Deliver(const AZEvent&,AZDelivery &result,AZError&)`.
Add `AZDelivery` with attempted/sent/rejected/uncertain status, attempt count,
Telegram message ID if proven and next retry time to shared schema.

- [ ] Native assertions cover confirmed entry/BE/SLTP/SL/TP/external exits, restart cursor dedupe, incomplete record quarantine, crash after success before ack and timeout-after-acceptance. A rejected intent cannot render an entry-filled notification. Existing event versions/position identifiers must round-trip.

```python
assert cases["rejected_order"]["entry_notifications"] == []
assert cases["restart_after_ack"]["send_count"] == 1
assert cases["timeout_after_acceptance"]["delivery_status"] == "uncertain"
```
- [ ] Run `services` RED with deterministic transport responses200/400/429/500/timeouts and JSON bodies.
- [ ] Implement escaped Vietnamese notifications with event/setup/position linkage; verify Telegram `ok`/result, not HTTP200 alone. Persist ack after proven delivery; retry transport-known failures with capped exponential backoff1s..60s and429 retry_after. Record uncertain attempts before any later retry. Quarantine malformed records without deleting evidence. Operational state changes are deduplicated; initial enable sets a baseline so old trade history is not replayed. Recovered pending messages older than15minutes are marked expired with an audit record; current state summary remains available. Cap each payload to Telegram's supported length and retain full local event.
- [ ] Run suites including Unicode/quotes, token rotation, chat change, stopped dashboard, duplicate callbacks and poison-record progression. Service status must expose backlog/sent/failed/uncertain counts without secrets.
- [ ] Commit: `feat: deliver durable native AZ03 trade notifications`.

