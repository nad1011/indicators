### Task 12: Per-position BE and explicit manual adoption

**Files:** Create `mt5/Include/AZ03/{Management,ManualBE}.mqh`;
`mt5/Tests/AZ03/ManagementCases.mqh`.

**Interfaces:** `AZBEProposal(const AZBar &last_seven[],const AZPositionState&,double costs_points,double closing_spread,double &sl,bool &earned)`;
`CAZManagement::Process(const AZBar[],datetime,AZEvent &events[],AZError&)`;
`CAZManualBE::Adopt(const AZManualConsent&,AZError&)`, `Release(string,AZError&)`.
Add `AZManualConsent` with complete position identity, original SL, confirmed
timestamp, frozen ATR and expiry to Types; registry is part of durable state.

- [ ] Assert no BE on1R threshold alone, no same-bar earned/rejection, no gap, no old rejection after downtime, correct SELL ask accounting, and exact tick rounding. Run two bot tickets with different earned/ATR states; changing one must not arm the other.

```python
assert cases["one_r_without_sweep"]["amendments"] == []
assert cases["two_position_be"]["amended_position_ids"] == [eligible_position_id]
assert cases["manual_be"]["request_actions"] == ["TRADE_ACTION_SLTP"]
```
- [ ] Run native `management` RED.
- [ ] Port existing `be_stop` and manual consent rules using per-position state and SLTP-only executor. Freeze original risk/ATR; keep manual risk/TP/volume. Consent requests expire after60seconds before acceptance; require15 contiguous M5 bars for frozen adoption ATR14. Release leaves server protection. Separate daily-entry expiry from BE capability; applicable news, ownership, fresh data, freeze/stops and unknown-amendment guards remain.
- [ ] Run cases for manual Position Sizer magic, edited SL/TP/lot and original SL confirmation, pending amendment restart, BE in pause-entries, no BE in Observe or AlgoTrading-off. Assert never any close/partial/entry action from manual manager.
- [ ] Commit: `feat: manage independent bot and manual liquidity BE natively`.

