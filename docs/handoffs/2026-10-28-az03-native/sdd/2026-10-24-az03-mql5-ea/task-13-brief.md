### Task 13: EA event loop, MT5 controls and telemetry publication

**Files:** Create `mt5/Experts/AZ03.mq5`; `mt5/Include/AZ03/{Controller,Panel,Telemetry,ServiceInputs}.mqh`;
`mt5/Tests/AZ03/ControllerCases.mqh`; `docs/az03-mql5-ea.md`.

**Interfaces:** `CAZController::Init/Tick/Timer/TradeChanged/Shutdown` owns strategy,
feed, executor and management; callbacks perform bounded work and journal state.
`CAZTelemetry::Publish(const AZState&,const AZHealth&,AZError&)` and
`Append(const AZEvent&,AZError&)`; `CAZServiceInputs::Load(AZServiceSnapshot&,AZError&)`.
Native panel supports Observe/Live/pause entries and manual consent/release,
confirmed same-day official baseline input and versioned verified configuration.
Native contracts define `AZServiceSnapshot` for calendar/time evidence/status.

- [ ] Native controller cases assert startup skips history, newly closed setups processed once, empty rates recover, competing owner fails, missing baseline blocks only entry and network/service delay cannot block Tick. Snapshot IDs stay strings; partial writes/checksum failures are detectable.

```python
assert cases["startup_backfill"]["send_count"] == 0
assert cases["daily_baseline_missing"]["entry_allowed"] is False
assert cases["daily_baseline_missing"]["eligible_be_allowed"] is True
assert cases["service_absent"]["ea_http_calls"] == 0
```
- [ ] Run native `controller` RED.
- [ ] Wire bounded callbacks and capability readiness; persist position updates. Publish `snapshot.json`, `events.jsonl` and durable numbered `outbox/` records in `FILE_COMMON/AZ03-Native/<binding-hash>/`. Include schema1, sequence, EA/build/ref hashes, complete binding, per-component state and last-good times. Use a journal commit marker; readers never trust half a snapshot. Add EA control confirmations and default Observe; no network calls in EA.
- [ ] Run native controller and processing-latency gates with absent/stale service responses and a stopped dashboard. Verify approved compile set has zero errors/unexplained warnings and that only Broker.mqh references production OrderSend. Document market-closed vs disconnect vs durable uncertainty states and local recovery actions.
- [ ] Commit: `feat: integrate native AZ03 observe runtime controls and telemetry`.

