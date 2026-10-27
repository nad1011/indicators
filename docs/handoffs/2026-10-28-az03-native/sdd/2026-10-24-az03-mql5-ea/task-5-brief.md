### Task 5: Liquidity and IFVG source

**Files:** Create `mt5/Include/AZ03/{Liquidity,Ifvg}.mqh`;
`mt5/Tests/AZ03/IfvgCases.mqh`.

**Interfaces:** `CAZLiquidity::Step(const AZBar &bar,const AZClockMap &clock,AZDecision &decisions[],AZError &error)`;
`CAZIfvg::Step(const AZBar &bar,const AZH1Context &context,const CAZLiquidity &liquidity,AZSetup &parents[],AZDecision &decisions[],AZError &error)`.
Both expose `Save/Restore(AZState&,AZError&)` and retain original source evidence.

- [ ] Freeze long/short source vectors from `previous_day_levels` and `ob_pdh_ifvg_scan.scan`:17NY extrema, first partial day, strict two-wing pivot, level expiry, daily/pivot precedence, simultaneous opposite sweeps, sweep age, gap reset, IFVG inversion and expired zones. Include no-sweep and no-valid-H1 rejections.

```python
assert cases["ifvg_long_short"]["setups"] == reference_ifvg_setups
assert cases["ifvg_without_sweep"]["setups"] == []
assert cases["first_partial_ny_day"]["published_levels"] == []
```
- [ ] Run native `ifvg` RED.
- [ ] Port observed previous-day/pivot liquidity and IFVG source without changing thresholds, original ATR or formation/extrema times. Consume/reject ambiguous source events in the same order as Python. Keep stage-specific decisions even when no final setup exists.
- [ ] Run native suite; assert exact candidate count, source IDs, all original known/formed clocks, zone and sweep bounds on every case, both directions.
- [ ] Commit: `feat: port AZ03 liquidity and IFVG source decisions`.

