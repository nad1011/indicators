# Stop-risk sizing and confirmed IFVG comparison

The previous monthly-reset report kept a seven-day financing reserve inside the
1% entry budget. This materially reduced initial stop exposure and therefore
did not test the user's intended near-full 1% stop risk. A versioned account
engine now budgets initial entry-to-SL distance plus exit slippage/commission,
rounds lots down and charges actual financing without a speculative reserve.
The frozen original engine and prior backtest trade paths remain unchanged.

Actual realized losses are not clamped to 1%: rollover charges and adverse gaps
can exceed entry budgets. The new report displays both planned risk and actual
loss percentages. In this experiment, 4,187 repeated scenario trades exceed
their budgets: 3,498 ordinary stop exits with accrued financing, 677 gap stop
exits and 12 gap BE exits. This is a material limit of sizing only on known fill
costs while allowing unlimited holding time, not a claim of guaranteed loss caps.

## Experiment

18 direct controls: three frozen H1/M5 source architectures, IFVG/sweep/origin
SL regions and two cost levels. 36 reclaim variants: three confirmation rules,
6/12-bar expiry, IFVG/origin/cumulative-pullback SL and two cost levels. All use
max3 positions, full TP2.25R gross, no partial TP or time exits. BE requires an
earlier completed >1R candle plus liquidity rejection OR strong FVG pullback.

Reclaim requires a known IFVG retest followed by a completed directional close
at least one tick back beyond its near edge. Strong reclaim also requires a
body >=0.5 original ATR; sweep reclaim requires a fresh six-bar liquidity sweep
and recovery. Missing/stale/opposite H1 or M5 gaps cancel pending confirmation.
Stops are fixed from already known regions; cumulative pullback stops stop
updating at confirmation. Entries schedule the next contiguous M5 open.
Same-time confirmations select earliest parent inversion then parent ID before
account outcomes. Every confirmation/cancellation remains in raw artifacts.

Each of 54 paths runs 61 independent NY-month windows with $10,000 start and
$9,000 floor. Mean uses 59 full months; partial endpoints remain visible.
End-open trades keep unrealized P&L separate and never carry into another cycle.
Daily counts retain all observed NY weekdays, including zeros and deficits.

## Results

3,294 monthly cycles and 103,013 trade records completed. No stress path has a
positive monthly mean; none reaches >6R/month. 53 repeated scenario cycles
breach the modeled floor. Trade counts, margin bounds and risk overshoots remain
visible; statistical/R-per-trade/year/quarter metrics were not hard gates.

P08 direct fast24h/sweep has the best historical-spread mean: +0.778R/month,
61.51 trades/full month; only 44.66% of observed weekdays reach three entries.
Its stress counterpart is -4.537R/month and 32.21% days>=3. It is not viable.

The least-negative stress mean is P23 sweep-reclaim6/origin: -0.4775R/month,
only 1.068 trades/month and no days>=3. Ranking it as a daytrade solution would
substitute low activity for the user's actual frequency requirement.

The next research question must change the entry hypothesis or widen valid
opportunities structurally. Reclaim alone and corrected sizing did not produce
the required edge. No TierA label or usable strategy has been promoted.

## Verification

357 full-suite tests passed. New tests reproduce stop-plus-cost budgeting,
legacy-equivalent no-swap results, actual rollover loss overshoots, adverse gap
execution and independent monthly sizing. Reporting tests prove correct reclaim
entry reasons and zero-reserve explanations; 12 generator tests check causality.

Fresh GPT-6.1 Sol read-only review found no important correctness issues across
13 completed account journals, all six confirmation artifacts and 17 relevant
tests. Author final audit reconciled all 54 paths / 3,294 months and compared
13,680 original raw trade fills/marks. Browser checks sampled three accounts,
27 strategy selectors, 61 monthly rows, cycle/open filters and desktop/mobile
layouts with no JS errors. Changed Python files pass Ruff.

Evidence: reports/nas100/stop-risk-reclaim/final_audit.json,
risk_overshoot_audit.json, browser_check.json and declaration.json.
The declared runner had one long prose line. Its exact bytes are archived in
run_stop_risk_reclaim.frozen.py; subsequent line wrapping is AST-identical and
documented in the final audit. Other code and source hashes matched at audit.

No terminal orders, production Pine changes, push or merge. Goal remains active.
