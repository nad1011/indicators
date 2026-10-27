### Task 4: H1 continuity and observed trend state

**Files:** Create `mt5/Include/AZ03/{ObservedCalendar,H1Context,Trend}.mqh`;
`mt5/Tests/AZ03/H1Cases.mqh`. Extend frozen fixture exporter, not strategy code.

**Interfaces:** `CAZH1::Step(const AZBar &bar,AZDecision &decisions[],AZError &error)`;
`CAZH1::Context(AZH1Context &out)`; `CAZH1::Save/Restore(AZState &state,AZError &error)`;
add `AZH1Context` to Types with active/pending zones, observed close, EMA20/50 and
observed-hour count. State persists closure observations and original ATR lineage.

- [ ] Export/assert `h1_fvg_continuity.timeline` and `trend_timeline` vectors: first touch fails/holds, pending12h/active24h expiry, opposite formation, exact far-edge close, unknown closure reset and third observed recurring closure recognition. EMA warmup99/100 and gap-persistent EMA must match.

```python
assert cases["recurring_closure"]["recognized"] == [False, False, True]
assert cases["h1_warmup"]["eligible_at_observed_hours"] == 100
assert cases["h1_restart"]["events"] == cases["h1_continuous"]["events"]
```
- [ ] Run native `h1` RED against frozen expected decisions.
- [ ] Implement the reference operation ordering, ATR14 prior-bar semantics, first-touch consumption, causal recurring-closure signatures and EMA seeding. A newly closed H1 is available at that M5 close, never earlier. Testable replay uses injected observations only.
- [ ] Run `h1`; uninterrupted and midpoint restore must match all discrete fields and final snapshots.
- [ ] Commit: `feat: port closed H1 continuity and opening trend context`.

