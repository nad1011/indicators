# Regional SL on independent monthly accounts

Each NY calendar month starts at $10,000, with a $9,000 initial-equity floor.
Risk budget at entry is 1% current equity for stop distance and fill costs;
lots round down. Future financing is not reserved. Actual financing and gap
fills remain charged and can exceed that entry budget.

27 fixed-entry configurations × 2 costs × 61 windows = 3,294 monthly cycles.
Primary averages use 59 complete months; partial October endpoints remain
visible. There are 194,643 trade records across scenarios, not unique setups.
End-open positions remain open with floating marks; no fabricated close or
position carry to the next independent account.

Comparison: frozen three H1/M5 sources, outer union of known regions versus
completed M5 extremes over 6/12 bars, buffers .05/.25/.5 original ATR. Entry
signals stay fixed. TP is full-position 2.25R gross; existing defensive BE
requires an earlier completed close above 1R and liquidity rejection OR strong
continuation FVG pullback. Original ATR is restored before management.

Best historical-spread account G22 (fast24, swing6, .05ATR):

| Metric | Historical spread | Additional stress costs |
| --- | ---: | ---: |
| Mean entries/full month | 75.71 | 55.19 |
| Mean marked monthly profit | $598.63 | −$321.97 |
| Mean monthly account R | +5.9863 | −3.2197 |
| Mean ending equity | $10,598.63 | $9,678.03 |
| Positive complete months | 20/59 | 10/59 |
| Modeled floor breaches | 0 | 0 |
| Losses above entry budget | 289 | 225 |

G22 historical achieves >=3 entries on 50.35% observed weekdays, despite mean
3.50 entries/day. Its 2026 nine full months average −6.2035R, with only 2 positive.
Historical mean is strongly affected by 2022. No account exceeds 6R/month.
All 27 stress means are negative; least-negative G05 is −1.3845R/month.
These are exploratory reused-history results, not an independent holdout.

Across scenarios, 88 monthly cycles breach the modeled floor and 15,461 realized
losses exceed entry risk budgets: 13,772 ordinary stops with accrued financing,
1,670 gap stops and 19 gap BE stops. These failures remain visible. Floor and
margin assessments use conservative OHLC bounds, not proof of actual broker
liquidation. Spread/swap/margin proxies have not been live-broker validated.

Verification: 364 tests passed; Ruff passed on changed study files. Repository
wide Ruff still reports 8 pre-existing E501 issues in frozen historical scripts
audit_h1_m5_margin.py, build_h1_m5_quality_report.py,
run_h1_m5_management_search.py and run_h1_m5_quality_diagnostic.py. No edits
were made to those historical scripts or frozen engines.

Author audit reconciled all 54 summaries and 28,974 raw trades. Sol review found
no remaining issues; independently audited all 54 summaries and 18 raw accounts,
66,528 trades and 355 terminal open positions, including completed-bar extrema
against SQLite. Browser checks passed 27 strategy selectors,61 month windows,
2026/open filters and desktop/mobile layouts with no JavaScript errors.
Source/code hashes and immutable SQLite digest matched.

Artifacts: reports/nas100/regional-stop/{index.json,scoreboard.json,report.html,
final_audit.json,browser_check.json,risk_overshoot_audit.json}, plus per-account
monthly/trade CSV and raw cycle gzip files. Older reports are preserved.
The strategy-search goal remains active and unmet.
