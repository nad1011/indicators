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

### Task S3: Verified calendar/time inputs and fair service scheduling

**Files:** Calendar.mqh, ClockEvidence.mqh, Loop.mqh, AZ03Network.mq5;
extend ServiceCases.mqh and `docs/az03-mql5-ea.md` service setup sections.

**Interfaces:** `AZParseCalendar(const AZHttpReply&,datetime verified_utc,AZCalendar&,AZError&)`;
`AZValidateClock(const AZHttpReply &samples[],AZClockEvidence&,AZError&)`;
`CAZServiceLoop::Step(datetime now,AZServiceSnapshot &snapshot,AZError&)`.
Add `AZCalendar`/`AZClockEvidence` to shared schema. Inputs link acquisition
time/provenance, coverage, checked interval and bound configuration version.

- [ ] Assert timezone-less event times, wrong week, malformed impact/currency, slow/cached/future clock evidence and stale coverage refuse freshness renewal. Empty valid event lists are distinguishable from failed export. Calendar outage cannot block Telegram delivery or service shutdown indefinitely.

```python
assert cases["timezone_less_calendar"]["verified"] is False
assert cases["cached_clock"]["verified"] is False
assert cases["calendar_outage"]["telegram_queue_progressed"] is True
```
- [ ] Run native `services` RED and Python schema tests.
- [ ] Implement existing explicit-timezone JSON semantics from `https://nfs.faireconomy.media/ff_calendar_thisweek.json`: refresh hourly, maximum age12hours, current-week coverage, USD High-impact exclusion±2minutes. An empty response without verifiable coverage metadata cannot establish current-week coverage and stays unverified. Clock diagnostics use Cloudflare trace and Google generate_204 as in current readiness.py, with measured latency; reject cached/aged results, require duration<=3seconds and local/reference midpoint difference<=2seconds. Refresh every5minutes and expire after10minutes without new valid evidence; retain last-good proof only until its deadline. They supply evidence for verified mappings; they never infer historical DST rules or auto-overwrite the broker clock map. Fair loop handles at most one bounded HTTP request per iteration, retries/backoff independently, checkpoints state and responds to stop between calls.
- [ ] Compile and run all service suites, full schema tests and a controller stress test with delayed/failed network replies; EA tick/BE continues independently with explicit component blockers. Publish service snapshot/commit marker via shared schema. A real Telegram test is optional and requires explicit authorization; lack of that test is recorded. Review service dependency graph: no broker execution adapter.
- [ ] Commit: `feat: publish native calendar and clock readiness without blocking trading`.


