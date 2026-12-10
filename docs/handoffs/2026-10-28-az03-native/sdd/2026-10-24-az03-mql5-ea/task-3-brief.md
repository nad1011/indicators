### Task 3: Closed-bar input and explicit clock mapping

**Files:** Create `mt5/Include/AZ03/{Clock,Feed}.mqh`;
`mt5/Tests/AZ03/FeedCases.mqh`; `tests/test_az03_native_timepack.py`.

**Interfaces:** `AZMapTime(long server_epoch,const AZClockMap &map,datetime &utc,AZError &error)`;
`CAZFeed::Poll(AZBar &m5[],AZBar &h1[],AZHealth &health,AZError &error)`;
`CAZFeed::Restore(const AZState &state,AZError &error)`. Clock-map rows contain
effective server/UTC intervals, offset seconds, provenance and version. NY rules
are explicit dated transitions, not local-machine timezone inference.

- [ ] Native cases assert completed-only M5/H1, coherent H1 boundary, duplicate-bar no-op, backward clock rejection, gaps, native successor delay and stable samples. Pin NY/EU divergence, autumn2026, spring2026, year change and `TimeGMT==server` tester behavior; unavailable mapping must fail explicitly.

```python
assert cases["h1_boundary"]["h1_observed_close"] == cases["h1_boundary"]["m5_close"]
assert cases["unknown_dst_map"]["accepted"] is False
assert cases["empty_rates_recovered"]["durable_halt"] is None
```
- [ ] Run native `feed` and Python timepack tests RED.
- [ ] Implement `SeriesInfoInteger`/`CopyRates` synchronization with bounded incremental reads and at least200M5/100H1 warmup observations. Retain original archive timestamps and quality flags. Exclude developing bars; use successor plus two matching OHLC/spread observations at least2seconds apart, without relying on volume stability. Journal volume-only revision; affecting OHLC/spread revision blocks. Native freshness is measured against a verified mapping/server progression, not a stale tick reinterpreted as DST.
- [ ] Run gates; repeated `CopyRates` failures must return waiting/recover, not durable halt. No-new-quote weekend input cannot invent new closed bars. Mapping evidence absent from current broker remains an explicit release prerequisite.
- [ ] Commit: `feat: add synchronized native feed and versioned time mapping`.

