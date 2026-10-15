# AZ03 clock latch repair

User reported `stale or ambiguous broker clock` preventing live activation.
Observed at2026-10-14T15:51UTC: user stopped bot, exact old halt persisted,
intent/amendment/positionNone, current NAS100/EURUSD/XAUUSD tick ages<1s and
offset3, account bound/connected,0positions/orders; repeated Verify/Preflight
passed but did not clear the latch. Original error at15:45:44UTC lacked age
and offset diagnostics, so stale versus falsely future cannot be proven for
that individual sample. Do not claim independent historical clock certification.

Implementation: distinct StaleBrokerQuote for age>15 only; true invalid/future
mapping remains hard error. Live read-only stale waits with diagnostics unless
execution intent/amendment or offset disagreement requires reconciliation.
Sampling executable quotes uses clock after API read; entry and amendment
deadlines/news/readiness are rechecked after the last tick before sending.
Repeated quote wait logs only when state changes; heartbeat retains current age.

Explicit Verify repairs only exact legacy halt after fresh Verify/Preflight,
under bot.lock, with matching binding and offset, flat account twice, no pending
orders, intent/amendment/tracked position, and no newer bot deals. Original state
is durably backed up before changing halt alone. No blanket clear function or
reset of regional locks/history. Previous web spec's no-clear requirement now
has this user-requested narrowly guarded migration exception.

RED/GREEN19regressions; review found a slow final quote could cross an amendment
readiness/news boundary after the new observation-clock correction. Fixed with
two RED/GREEN tests; read-only re-review reports no remaining Critical/Important.
Final full suite and native repair evidence follow in dedicated report directory.
No strategy research, sizing, fixedTP2.25R, structuralSL, liquidityBE or frozen
data changes. Existing live authorization allows resuming after all checks pass;
no synthetic financial order used to test the repair.
