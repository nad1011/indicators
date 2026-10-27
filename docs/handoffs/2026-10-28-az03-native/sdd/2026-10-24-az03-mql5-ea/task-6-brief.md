### Task 6: Order blocks and original S04 region construction

**Files:** Create `mt5/Include/AZ03/{OrderBlock,S04Regions}.mqh`;
`mt5/Tests/AZ03/OrderBlockCases.mqh`.

**Interfaces:** `CAZOrderBlock::Step(const AZBar&,const AZH1Context&,const CAZLiquidity&,AZSetup &parents[],AZDecision &decisions[],AZError &error)`;
`AZPrepareS04(const AZSetup &parent,const AZBar &history[],AZSetup &child,AZError &error)`.

- [ ] Freeze `order_block_source`, `regionalize`, `s04.widen`, `new_zone_structure.annotate` cases: opposing candle, six-bar displacement, retest/reclaim, twelve-bar cancellation, used-block identity, IFVG/OB collisions and origin/sweep region union. Assert unchanged original extrema and0.25ATR outward stop.

```python
assert cases["ob_union"]["region_components"] == reference_region_components
assert cases["ob_union"]["stop_loss"] == reference_stop_loss
assert cases["ob_cancelled"]["setups"] == []
```
- [ ] Run native `order_block` RED.
- [ ] Port block scanner and S04 transformations using fixed reference IDs/evidence; include original candle-to-displacement bounds and source-specific fresh-structure tokens. Do not replace full union with nearby swing-only SL.
- [ ] Run suite; compare original and prepared source IDs, region component list, stop ticks and collision decisions exactly.
- [ ] Commit: `feat: port S04 order blocks and structural stop regions`.

