### Task 11: Serialized sends and broker-authoritative reconciliation

**Files:** Create `mt5/Include/AZ03/Execution.mqh`;
`mt5/Tests/AZ03/ExecutionCases.mqh`.

**Interfaces:** `CAZExecutor::Enter(const AZSetup&,datetime now_utc,AZDecision&,AZError&)`;
`CAZExecutor::Reconcile(datetime now_utc,AZEvent &events[],AZError&)`;
`CAZExecutor::Amend(string position_id,double sl,double tp,AZError&)`.
Constructor binds `IAZBroker`, journal and mutable state; production requests
are allowed only in explicit Live or eligible paused-entry BE mode.

- [ ] FakeBroker tests assert durable intent exists before send; unknown result sends exactly once across restart; order/deal proof retires only fully closed owned positions. Exercise partial fills/exits, duplicate/out-of-order callbacks, wrong binding, manual/foreign orders and ticket vs identifier distinction.

```python
assert cases["unknown_acceptance_restart"]["send_count"] == 1
assert cases["equity_changed_during_save"]["send_count"] == 0
assert cases["two_disjoint_fills"]["position_count"] == 2
```
- [ ] Run native `execution` RED.
- [ ] Implement serial queue, original source priority and15second send boundary, FOK/protection request, actual-fill2.25R TP correction and saved risk-basis reconciliation. Refresh account/positions/orders/quote/margin after intent commit; reserve unresolved exposure and never admit the next setup against stale pre-fill headroom. Consume regions on proven fills, retain attempted setup IDs on unsent abort. Unknown fills/amendments require reconciliation; no resend/close fallback.
- [ ] Run cases for equity/margin/orders changing during durable save (all deny), two same-close disjoint setups with enough/insufficient budget, actual fill slippage and lost acceptance. Require no request in Observe and no naked request in any mode. Run a separate `execution_tester` suite using CAZNativeBroker against the isolated custom symbol only after `MQLInfoInteger(MQL_TESTER)` and runner isolation checks pass. Exercise actual OrderCalcProfit/Margin, OrderCheck, test-engine fills and SL/TP exits; retain tick-model provenance. Fixture suites never enable that adapter, and no suite may execute it on the connected evaluation terminal.
- [ ] Commit: `feat: execute and reconcile native multi-position AZ03 orders`.

