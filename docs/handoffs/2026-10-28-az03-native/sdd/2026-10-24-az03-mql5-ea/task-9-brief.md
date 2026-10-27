### Task 9: Durable state, ownership and multi-position region ledger

**Files:** Create `mt5/Include/AZ03/{Journal,Ownership,Regions}.mqh`;
`mt5/Tests/AZ03/StateCases.mqh`.

**Interfaces:** `CAZJournal::Load(AZState&,AZError&)`, `Commit(const AZState&,AZError&)`;
`CAZOwnership::Acquire(const AZBinding&,AZError&)`, `Heartbeat`, `Release`;
`AZRegionCheck(const AZSetup&,const AZState&,string &reason)` and
`AZRegionConsume(const AZSetup&,datetime fill_utc,AZState&,AZError&)`.
Add `AZBinding` and journal schema to Task2 contracts before using them.

- [ ] Native assertions cover restart preserving two consumed regions, overlapping live positions denied, fresh original structure unlocking after exit, two nonoverlapping tickets accepted, corrupted/partial write rejected and competing owner refused. Abrupt owner loss must require broker reconciliation, not just TTL-based takeover.

```python
assert cases["ledger_restart"]["consumed"] == original_two_regions
assert cases["fresh_original_structure"]["allowed"] is True
assert cases["competing_owner"]["acquired"] is False
```
- [ ] Run native `state` RED.
- [ ] Implement append/flush/checksum journal plus committed snapshot sequence, safe restart and original `StructureCampaignLedger` predicates. Use account/server/symbol/magic namespaced ownership with atomic terminal-global acquisition plus durable owner-generation; takeover never erases state. Do not reuse a stale snapshot sequence after restart.
- [ ] Run native fault cases for crash before/after flush/commit marker; only complete committed state can load. No corruption fallback to a fresh empty ledger.
- [ ] Commit: `feat: persist native multi-position state and structural locks`.

