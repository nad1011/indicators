# AZ03 price-to-stop risk

The user explicitly selected approximately 100 USD price loss from entry to
structural SL, with fees, swap and slippage additional. `price_to_stop` sizes
with native `order_calc_profit`, rounding lot down to the broker step. Costs
no longer reduce entry lot. Structural SL, fixed 2.25R TP, liquidity BE and
regional locks remain unchanged.

`total_including_costs` remains the default for legacy configurations and saved
intents. Reconciliation uses the intent's saved mode. Price mode validates the
original quote's stop risk against 100 USD and records actual fill slippage
separately; lot, side, SL and TP protection checks remain enforced.

Daily/total headroom guards reserve 100 USD plus the configured cost reserve and
permitted entry deviation for the selected lot. All entry guards receive this
budget. The final guard refreshes account, positions, orders and native margin
after saving the intent. A review caught stale snapshots at this boundary;
three regressions (new account snapshot, changed margin and new pending order)
failed before the fix and passed afterwards. No Important review findings remain.

Verification: 1956 tests passed in 41.72s, including browser confirmation and
both risk modes. Scoped Ruff and `git diff --check` passed. No financial test
orders, stop amendments, position closures or historical signal replay occurred.

Deployment at 2026-10-21 04:53 UTC acquired verification and bot singleton locks,
verified the bound flat USD hedge account and saved a local config backup. Only
`risk_basis=price_to_stop` changed. The execution-state SHA256 remained identical;
attempts, consumed regions, binding, last close and archives were retained.

Native read-only comparison for the saved short quote 29513.86 / SL 29622.45:
legacy 0.66 lot, price risk 71.67 USD; new 0.92 lot, price risk 99.90 USD,
additional reserve 38.732 USD. These are quote calculations, not new fills.
The 50-point preflight example gives 2.00 lots and 100 USD price risk, plus
84 USD configured reserve; send-time deviation reserve is also added at entry.

CLI Verify passed, then the dashboard was restarted with the guarded restart
script. Authenticated dashboard Verify at 04:53:58 UTC returned success and no
blockers; halt is null, the served page matches the new UI and the bot remains
stopped. Local operational evidence is in
`%LOCALAPPDATA%\AZ03-MT5\price-risk-deployment.json`. Readiness still expires
according to the existing daily/12-hour rules; deployment does not bypass gates.
