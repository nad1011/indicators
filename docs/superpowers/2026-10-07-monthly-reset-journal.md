# Independent monthly account journals

The user requested a fresh initial account every month, after questioning tiny
SL losses, losses exceeding 1%, and missing 2026 trades in continuous accounts.

## Findings in the continuous study

78 independent strategy/cost paths contain 166,505 closed trades. 534 realized
losses exceed 1% of equity at entry: 526 gap_stop_loss and 8 gap_breakeven_stop.
They repeat 88 setup IDs across different configurations, not 534 unique setups.
No entry sizing exceeded its declared risk budget. This does not prove actual
losses stay within that budget.

Example S08 historical-spread path: entry equity $11,187.71, budget $111.88,
planned $111.87, long entry 29362.50, SL 29351.32, exit 29022.53 at the next
observed opening quote beyond the stop. Actual loss $1,083.65, or 9.686% of
entry equity. This explains simulated execution; it is not independent proof
of the broker's live fill or market trading conditions during the gap.

Ordinary tiny SL losses arise largely from the seven-day financing reserve
included in sizing. Example S01: equity $10,055.62, budget $100.56, stop distance
1.52 points, reserve 25.025 points, 3.78 lots. Immediate stop loss is $5.7456,
not $100.56. No early discretionary stop occurred: the original price stop
was reached. Round-down lots and broker maximum size can also reduce exposure.
The reserve model materially differs from using 1% for price risk at SL.

S01 historical-spread path stopped accepting entries in July 2022 with equity
$9,069.25. A new 1% budget of $90.69 would put modeled stopped equity below
the $9,000 floor. In 2026, 1,218 opportunities were rejected for this reason,
with three more rejected because their stop was already breached. Other paths
did trade in 2026: 11,523 trade records across the continuous accounts.

## Monthly study

39 existing configurations × 2 cost models × 61 NY calendar-month windows.
Every month begins independently at $10,000 with a $9,000 initial-equity floor.
The 59 complete months determine the primary averages; October 2021 and
October 2026 are partial endpoints retained in the tables and trade exports.

Frozen causal H1/M5 setups and execution/management rules are unchanged. The
monthly wrapper preserves pre-month completed candle context and observed gap
classification, and excludes bars beyond each month's end. It does not reset
the indicator history or derive signals from future prices.

Positions still open at month end retain unknown realized P&L and their recorded
floating marks. They do not enter the next independent account. No month-end
exit price is invented. Monthly marked profit = ending equity minus $10,000;
monthly account R = marked profit / $100. Realized profit, floating P&L and
per-trade budget-normalized R remain separately available in CSV/JSON.

The seven-day reserve sizing remains unchanged to isolate the reset effect.
This is explicitly displayed; it does not resolve the user's intended sizing
of 1% price risk at SL. Gap losses may exceed budgets or the account floor.

## Review and verification

New tests cover NY/DST month boundaries, independent risk/floor after a losing
month, terminal open marks without future bars, and exact-boundary exit fills
kept in the originating account cycle. Reporting tests cover reserve versus
SL exposure, actual loss percentages and no-entry reasons. Full suite: 351
passed. Changed Python files pass Ruff.

Independent GPT-6.1 Sol review checked 38 completed accounts / 164,379 trade
records and sampled original cycle marks. No important simulator issue found.
Its important UI finding (floating profit under a realized-profit heading)
was fixed. No Astra model was requested or used for this review.

Final arithmetic, source hash and browser evidence is stored with each report.
Original signal studies and continuous-account backtest results remain frozen.
No production orders or Pine changes. No strategy has been promoted as viable.

## Final results

All 4,758 cycles and 344,740 trade records completed. Author arithmetic audit
reconciled all exports and checked original fills/marks for 34,531 sampled raw
trades across eight account paths. Source and code hashes stayed intact.
Browser verification covered 39 selectors, 61 months, three account samples,
12 trade columns, reserve detail, cycle/open filters and desktop/mobile layouts;
no JavaScript errors. Evidence: reports/nas100/monthly-reset/final_audit.json
and browser_check.json. Updated continuous journals also pass their final
arithmetic and browser checks; raw old simulations were not rewritten.

S30 has the best historical-spread mean: +$108.446 / +1.08446 account R per full
month, 77.424 trades/month, mean ending equity $10,108.446. Same method under
stress: approximately -3.61 account R/month. No stress path has positive mean profit and
none reaches the user's >6R/month requirement.

Across all independent configurations, 31 cycles have equity-bound floor
breaches and 807 losses exceed the entry budget. These are repeated scenario
records, not trades in one live account. Resetting capital does not repair
unprofitable signals or eliminate adverse-gap execution.
