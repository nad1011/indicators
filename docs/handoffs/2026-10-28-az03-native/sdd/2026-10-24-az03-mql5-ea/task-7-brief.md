### Task 7: Opening, required/optional protection and exact shared composition

**Files:** Create `mt5/Include/AZ03/{Opening,M5Protection,Strategy}.mqh`;
`mt5/Tests/AZ03/StrategyCases.mqh`.

**Interfaces:** `CAZStrategy::Init(const AZSymbolSpec&,const AZClockMap&,AZError&)`;
`CAZStrategy::Step(const AZBar &m5,const AZBar &new_h1[],AZDecision &decisions[],AZSetup &setups[],AZError &error)`;
`CAZStrategy::Save/Restore(AZState&,AZError&)`. `new_h1` contains only completed
observations not previously consumed with close<=m5.close; source submodules
share this ordering. The returned setups are final selected parents/children.

- [ ] Freeze opening03:00/09:30/14:00 NY range/break cases including rejected first break consuming its window. Cover100-H1 trend consensus, protective pivot60min expiry, required S04 rejection, optional opening without pivot, whole pivot-to-entry leg and same-close same-direction collisions.

```python
assert cases["opening_rejected_first_break"]["later_setups"] == []
assert cases["required_s04_without_pivot"]["setups"] == []
assert cases["collision"]["selected_ids"] == reference_selected_ids
```
- [ ] Run native `strategy` RED.
- [ ] Implement `opening_range`, `shared_source_trend`, `prepare_source`, and two-stage `enhance` from the reference. Apply required S04 filtering to unmerged parents, then optional protection and original physical merge. Do not substitute IFVG-first array order. Preserve all original times/IDs through transforms.
- [ ] Run suite and the existing Python `tests/test_az03_mt5_strategy.py`; assert exact setup lists and component decision journals for batch and incremental inputs.
- [ ] Commit: `feat: compose exact native AZ03 opening and protection rules`.

