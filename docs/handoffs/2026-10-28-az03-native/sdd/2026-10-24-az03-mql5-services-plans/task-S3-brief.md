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

