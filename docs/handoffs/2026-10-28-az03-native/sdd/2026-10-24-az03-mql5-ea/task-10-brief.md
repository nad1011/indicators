### Task 10: Native broker adapter, sizing and independent readiness components

**Files:** Create `mt5/Include/AZ03/{Broker,Risk,Readiness,DailyLimits}.mqh`;
`mt5/Tests/AZ03/{FakeBroker,RiskCases}.mqh`.

**Interfaces:** `IAZBroker` defines `Snapshot(AZAccountSnapshot&,AZError&)`, `Quote(string,AZQuote&,AZError&)`, `CalcProfit(int,string,double,double,double,double&,AZError&)`, `CalcMargin(int,string,double,double,double&,AZError&)`, `Check(const MqlTradeRequest&,MqlTradeCheckResult&,AZError&)`, `Send(const MqlTradeRequest&,MqlTradeResult&,AZError&)`, `History(datetime,datetime,AZBrokerHistory&,AZError&)`; every method returns bool. Define `AZBrokerHistory` in Types. `CAZNativeBroker` is the sole production API implementation.
`AZSize(const AZSetup&,const AZQuote&,const AZCosts&,IAZBroker&,AZPlan&,AZError&)`;
`AZAdmission(const AZPlan&,const AZAccountSnapshot&,const AZState&,const AZReadiness&,string &reasons[])`;
`AZDailyBaseline(const AZBrokerHistory&,const AZAccountSnapshot&,const AZDailyEvidence&,AZDailyLimit&,AZError&)`. Add the three readiness/daily structs to the central schema.

- [ ] Native cases:50point SL→2.00lots/100USD price risk;42USD/lot reserve→84USD extra,109point SL→0.91lot; min-lot refusal; both directions, nondecimal volume steps and native conversion rejection. Two existing100USD risks plus new100/reserves must be aggregated, regardless of position count. Unknown manual exposure/pending orders deny entry.

```python
assert cases["fifty_point_stop"]["volume"] == 2.00
assert cases["fifty_point_stop"]["price_stop_risk"] == 100.00
assert cases["fifty_point_stop"]["cost_reserve"] == 84.00
assert cases["109_point_stop"]["volume"] == 0.91
```
- [ ] Run native `risk` RED. Assert rules use0.03 daily fraction,90000 total floor and200 buffer, and no numeric position-cap gate exists.
- [ ] Implement adapter and guards with accrued swap excluded from double reservation against equity. Retain per-position future-cost policy, including explicitly configured conservative reserves for external instruments; unsupported economics block new entries. Flat-at-midnight requires complete cash-ledger proof; exposure-at-midnight requires same-day official evidence. Split entry-only prerequisites from stop-improvement ownership/input guards; no global12hour latch.
- [ ] Run suite including fresh immutable snapshots, cash deposit/withdrawal/fee mismatches, expired official day, changed economics, invalid clock/calendar and multiple ticket margin sums. Account readiness cannot be renewed by setting a timestamp alone.
- [ ] Commit: `feat: add native price-risk sizing and aggregate account guards`.

