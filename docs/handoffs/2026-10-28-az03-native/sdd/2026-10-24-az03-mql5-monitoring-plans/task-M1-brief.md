### Task M1: Strict read-only telemetry adapter

**Files:** telemetry.py, monitor_service.py;
`tests/test_az03_native_telemetry.py`, `tests/test_az03_native_monitor_service.py`.

**Interfaces:** `read_snapshot` above; `read_events(root: Path,limit: int=150) -> dict`;
`NativeMonitorService.snapshot(days: int=7) -> dict`, accepting7/30/90days.
Input wire schema is the core Task2/13 contract, including independent service
status and account positions/orders/deals supplied by EA.

- [ ] Assert incomplete checksum/marker, old sequence, wrong binding, malformed JSON/nonfinite data, nonexistent root and restart generation changes never appear healthy. Valid IDs above2^53 remain strings and no credential filename is read.

```python
assert partial_snapshot["valid"] is False
assert old_snapshot["stale"] is True
assert valid_snapshot["data"]["positions"][0]["ticket"] == "9007199254740993"
```
- [ ] Run the two test modules RED.
- [ ] Implement bounded file reads, commit sequence/checksum validation, schema version and generation tracking. Use last-good data only with stale/error labels; heartbeat older than10seconds is stale. Read<=1MiB per event file and show last150events, history capped500deals with disclosed truncation. No terminal query or state write. Missing optional values remain null. Cache only accepted snapshots and keep failures visible.
- [ ] Run tests with fixture telemetry while a process rewrites partial/complete files. Validate imports do not reach MetaTrader5, legacy DashboardService or trading subprocess helpers.
- [ ] Commit: `feat: read native AZ03 telemetry without trading dependencies`.

