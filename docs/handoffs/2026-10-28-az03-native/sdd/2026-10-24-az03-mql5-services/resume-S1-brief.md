# AZ03 Native Services Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver Telegram and verified calendar/time inputs natively without blocking the trading EA or depending on the dashboard.

**Architecture:** One native MQL5 service runs an independent bounded network loop. It reads immutable EA outbox events, publishes acknowledgements and versioned service-input snapshots, and never calls a trading API. A mock transport permits deterministic tests without Telegram delivery.

**Tech Stack:** MQL5 service, WebRequest, MT5 Common Files, PowerShell, existing pytest for offline contract checks.

**Spec:** `docs/superpowers/specs/2026-10-24-az03-mql5-ea-design.md`; core contracts and harness from [main plan](2026-10-24-az03-mql5-ea.md) Tasks1-2,13.

## Global Constraints

- Observe/Live management cannot wait for network; no WebRequest in the trading EA.
- Delivery failure does not undo trades or prevent BE; exactly-once remote delivery is not promised.
- Native acquisition of calendar/time evidence remains independent of Python/dashboard; stale evidence blocks affected trading capabilities.
- Existing Telegram bot/chat retained through local provisioning; tokens excluded from Git, snapshots, logs and terminal Inputs/.set exports.
- No trade functions, live trade tests or automatic bot activation; no `gpt-6-astra` model.
- Preserve core wire version/schema, binding and string IDs. Begin only after written-plan review/execution selection.

## Review Focus

- Timeout after Telegram accepts must not be mislabeled delivered or immediately resent without recording uncertainty (S2).
- Poison outbox records and day-old recovered events must not block later urgent operational notifications (S2).
- Quoted Unicode Vietnamese messages and URL/query parsing must survive without exposing tokens in errors (S1-S2).
- Cached/future/slow clock references or timezone-less calendar records must not renew trusted inputs (S3).
- Calendar fetch failure must not starve Telegram retries, service stop, credential reload or publish false freshness (S3).

## File map and interfaces

Create `mt5/Services/AZ03Network.mq5` and
`mt5/Include/AZ03/Services/{Transport,Credentials,Outbox,Telegram,Calendar,ClockEvidence,Loop}.mqh`.
Native fixtures: `mt5/Tests/AZ03/{ServiceCases,FakeTransport}.mqh`.
Local helper: `scripts/configure_az03_native_services.ps1`;
`tests/test_az03_native_service_contracts.py` validates redacted wire outputs.
Service data lives only in the bound Common Files namespace from the core plan.

Transport interface: `IAZHttp::Request(string method,string endpoint,const uchar
&body[],int timeout_ms,AZHttpReply &reply,AZError &error) -> bool`.
`AZHttpReply` contains status, headers, body and measured start/end timestamps;
secret URLs remain inside transport/credentials and are never encoded in AZError.
Add service types to the central Task2 schema rather than inventing another format.

Native gate: `& .\scripts\test_az03_mql5.ps1 -Suite services -RunRoot .tmp\az03-native-tests`.
Every task uses RED/GREEN and a review, then stages only its named files, runs
`git diff --cached --check` and commits the stated message.

### Task S1: Native service transport, local provisioning and test isolation

**Files:** Transport.mqh, Credentials.mqh, FakeTransport.mqh, ServiceCases.mqh,
configure script and Python contract test listed above.

**Interfaces:** `CAZCredentials::Load(string home,AZError&)`, `Reload(AZError&)`;
`CAZWebRequest : IAZHttp`; `AZServiceBindingMatches(const AZBinding&,const AZBinding&)`.
Credential getters remain private to native service components; outputs expose
only bot username/chat reference and configured status.

- [ ] Tests assert mock transport records UTF8 body bytes correctly, wrong binding refuses credentials, failed requests redact token-containing endpoint and malformed credential files do not clear old delivery cursors.

```python
assert cases["utf8_transport"]["body_hex"] == expected_utf8_hex
assert cases["wrong_binding_credentials"]["loaded"] is False
assert secret_token not in cases["http_failure"]["error"]
```
- [ ] Run Python service-contract and native `services` suites RED. Assert test fixtures cannot construct the production network transport unless explicitly selected outside harness mode.
- [ ] Implement service-only WebRequest with3second request timeout and bounded response size1MiB. Provision credentials locally with owner-only Windows ACL, no console token echo and no credential CLI argument. Existing DPAPI token requires local secure provisioning; never copy ciphertext as plaintext. Document required MT5 URL allowlist. If the installed build does not support WebRequest in service context, report that requirement blocked; do not move HTTP into the trading EA or silently add a Python dependency.
- [ ] Run mock suites and compile service with discovered build; verify token redaction and no production OrderSend dependency transitively. Do not send a real Telegram message during this step.
- [ ] Commit: `feat: add isolated native AZ03 network service transport`.


