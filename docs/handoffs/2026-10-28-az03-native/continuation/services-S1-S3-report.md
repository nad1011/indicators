# Services S1–S3 — implementation and review (continuation, 2026-10-28)

Status: **Implemented as code + offline tests; native suite NOT run.**
Task 13 scoped re-review precedes this work, with its approval withheld
on native execution/management regressions (see
`task-13-fix1-rereview.md`). No service work enables Live, attaches an
EA, or sends a real Telegram message.

## Files created

- `mt5/Include/AZ03/Services/Transport.mqh` (S1, WebRequest 3 s, 1 MiB cap,
  allowlist, harness block, endpoint redaction)
- `mt5/Include/AZ03/Services/Credentials.mqh` (S1, local file, private
  token material, malformed file keeps previous set, binding match)
- `mt5/Tests/AZ03/FakeTransport.mqh` (S1 test double, UTF-8 body bytes)
- `mt5/Include/AZ03/Services/Outbox.mqh` (S2, dedupe, Ack, backoff
  1..60 s, 429 retry_after, uncertain, quarantine, 15-minute expiry)
- `mt5/Include/AZ03/Services/Telegram.mqh` (S2, Telegram ok/result
  required, 4096-char cap, rejected intent refused)
- `mt5/Include/AZ03/Services/Calendar.mqh` (S3, explicit timezone,
  current-week coverage, USD High impact)
- `mt5/Include/AZ03/Services/ClockEvidence.mqh` (S3, Cloudflare/Google
  diagnostics, <= 3 s duration, <= 2 s midpoint diff, 10-minute expiry)
- `mt5/Include/AZ03/Services/Loop.mqh` (S3, one bounded request per
  iteration, stop between calls, calendar outage does not block queue)
- `mt5/Services/AZ03Network.mq5` (S3 service program skeleton, no
  trading, no OrderSend)
- `mt5/Tests/AZ03/ServiceCases.mqh` (S1–S3 native cases)
- `scripts/configure_az03_native_services.ps1` (S1 provisioning:
  SecureString token, DPAPI storage, owner-only ACL, no token argument
  or console echo; MT5 URL allowlist documented in the script header)
- `src/az03_native/service_contracts.py` (offline reference mirroring
  the MQL rules)
- `tests/test_az03_native_service_contracts.py` (offline tests)

## Evidence actually run here

- `pytest tests/test_az03_native_service_contracts.py -q`
  => **11 passed**.
- Scoped Ruff on the two new Python files => **All checks passed**.
- Grep review: `WebRequest` appears only in the service transport,
  never in the trading EA (untouched); no `OrderSend` in any new
  service file; no token or credential value is in Git (test data
  uses the dummy value `dpapi:x` only as a format placeholder).

## Review pass and fix applied

Review found one genuine bug during this pass: `Telegram.mqh`
initially built its body with a literal `${CHAT}` placeholder instead
of the configured chat reference. Fixed before this report:
`Configure` now requires `chat_ref`, stored privately, and the body
uses that value. No other review finding required a code change;
remaining limitations below are environment gates, not hidden fixes.

## NOT run / blocked — do not claim as verified

- Native `services` suite (`ServiceCases.mqh`, MetaEditor compile,
  `scripts/test_az03_mql5.ps1 -Suite services`): **not run** on this
  Linux VM (no MetaEditor/MT5). MQL syntax therefore remains
  uncompiled here; the Windows guarded lane must compile and run it
  before any service claim is certified.
- Real Telegram delivery test: **not performed** (requires explicit
  user authorisation, per the S3 brief; lack of it is recorded).
- Build support for WebRequest in a service context: if the installed
  MT5 build does not support it, that requirement is blocked and
  HTTP must not be moved into the trading EA or replaced silently
  with a Python dependency.
- Service program wiring to a provisioned credential file and
  Telegram endpoint is left to the Windows lane, where the local
  provisioning file exists; no token is stored in this repo.

## Fixed parameters preserved

No strategy, TP/SL/BE, risk, lock or numeric-cap change. Delivery
failure does not undo trades or prevent BE; exactly-once remote
delivery is not promised. Stale calendar/clock evidence blocks the
affected trading capabilities only through the existing Task 13
readiness path; it does not block Telegram delivery or shutdown.
