# Entry economics: small historical gain, account DD contract unresolved

User contract remains accepted-trade risk1% and floating account drawdown≤10%, with substantial steady net R. Goal remains active. Frozen forward candidate `10c8536cdd483d02ff72b961`, Pine, and terminal execution remain unchanged.

Report: `reports/nas100/entry-economics/report.html`, dashboard run `entry-economics`.

## Causal decision and declared comparison

Previously viewed original five-year cache, 2021-10-06T17:20Z through 2026-10-06T17:20Z. SHA256 `f828075dbb66584aa793c00d805988ddef4fbb0c44e43c58182745f202ade484`. No fresh holdout claim.

Entry snapshots use next contiguous opening bid, rounded structural stop, signal ATR, preceding closed-bar spread and72closed M5 bars. Signed bid-to-stop distance must be positive. TR12/TR72 uses completed-bar true ranges including prior-close gaps; it can span market closures. Estimated friction=(lagged spread×point+2added price points+2×1point adverse slippage)/signed bid-to-stop distance. Estimated selection costs stay fixed under execution-cost and delay stress. Actual replay uses entry-bar historical spread as an OHLC cost proxy; opening high/low/close/spread do not select the trade.

108gates×4scores×2windows×3management policies=2,592 configurations, plus six ungated controls. Gate axes: minstop/ATR None/0.5/1, maxstop/ATR None/2.5/5, maxfrictionR None/0.05/0.10/0.15, minvolratio None/0.75/1.25. Scores0/55/60/65 exclude SMT bonus; H1aligned, both directions; NYcash09:30–16 or extended06–16. Policies TP3BE, TP4bar5, TP5bar7; flat16NY. One position; full1%cost-budgeted risk before lot rounding down. Many combinations produce identical trades, so config count does not measure independent ideas.

36 historical passers; all receive both-cost chronological stability checks. Ten provisional stable configurations represent six distinct paired-cost paths. Fifteen shortlisted methods,6,888cost-specific trades. Complete artifacts:3,206feature snapshots,22feature rejections,348,624gate permissions/reasons,3,228signal rows,19,368execution/deadline rows. Independent review reproduced the search and all eligibility/stability results without findings.

## Leading retrospective result

Candidate `391683c5222574cb0babc995` adds only TR12/TR72≥0.75 to score65/H1aligned/cash TP5bar7. No selected cost/stopATR constraint. BE after closed+0.5R, trailing7bars after best closed+1R, buffer0.05R; flat16NY.

Stress:161trades,+34.771867R,+39.4510%,floatingDD6.028979%. Mean0.215974R;79.5775%positive rolling20 windows,75%positive active quarters, worst20−4.875252R, longest negative streak4. MeanR bootstrap95CI[0.04703744,0.39061276] is retrospective and unadjusted for multiple searches. Five active quarters are negative. Calendar years2021/2026 are partial.

Original same-history comparator:165stress trades,+33.349572R,DD6.280416%. Exactly four omitted original trades, totaling−1.4222949385R, explain the improvement; there are no added trades:

| Entry UTC | TR12/TR72 | Omitted original net R |
| --- | ---: | ---: |
| 2023-09-13T14:10Z |0.7377118051|−1.000000|
| 2023-12-12T20:40Z |0.6853899517|+0.394506|
| 2025-08-27T15:10Z |0.7459893048|−1.000000|
| 2026-05-28T19:45Z |0.6464705538|+0.183199|

This small selected effect does not establish a repeatable future improvement. Adding minstopATR0.5 produces the identical leading path; the economics gate with all bounds disabled exactly reproduces the incumbent.

## Frozen stress validation

Four frozen designs×three costs×two delays=24 scenarios,3,882trade rows. Designs: leading TP5vol0.75, TP4vol0.75, TP5minriskATR1vol0.75, original ungated TP5score65 control. Gate and NYwindow remain evaluated at original entry decision; one-bar delayed execution recomputes costs, risk, deadlines and financing.

| Leading design scenario | Trades | Net R | Floating DD |
| --- | ---: | ---: | ---: |
| Historical spread |161|+46.683523|5.959157%|
| Historical spread, delay1 |159|+42.184265|6.995941%|
| Stress |161|+34.771867|6.028979%|
| Stress, delay1 |161|+24.039477|7.852545%|
| Double stress |162|+14.959437|8.147450%|
| Double stress, delay1 |161|+13.605989|9.197760%|

Historical-spread delay1 fails the160trade research gate. Stress adds2points spread and1point slippage/fill; double adds4and2 to historical spread, not twice all spread. Commission0; present economics/margin4%/swap proxy past conditions.

Predeclared neighboring volatility thresholds None/0.65/0.70/0.75/0.80/0.85/1/1.25 yield stress counts165/164/163/161/158/157/138/99. Returns near0.65–0.85 are positive and similar;0.80 onward lacks160trades, and1.25 is negative. Do not select0.80 because its historical R is highest.

## Opportunity-block drawdown stress

2,000paths per frozen design, seed71026,10opportunity circular blocks, keeping within-block NYday gaps/clocks. Block edges may add days to preserve ordering. Prices/exits stay fixed; there is no fitting or outcome selection. Account replay handles overlapping opportunities and cost-budgeted1%risk. Source universes differ, so paths are not paired between designs; synthetic signal days/weekday effects are a limitation. Fractions are retrospective stress diagnostics, not future breach probabilities.

| Design | Source opportunities | DD95 | Paths above10% |
| --- | ---: | ---: | ---: |
| TP5vol0.75 |162|12.047103%|14.65%|
| TP4vol0.75 |162|12.065375%|14.90%|
| TP5minriskATR1vol0.75 |161|12.764120%|19.45%|
| Original comparator |166|12.759831%|19.45%|

No bootstrap source contains uncertainty or financing. Independent audit exactly reproduced24scenarios,24neighbor results and all8,000paths/quantiles, checked hashes/frozen gates, per-trade risk/equity/ordering and20detailed synthetic accounts. No findings.

Verification:185tests passed, Ruff clean, diff check clean. Headless Edge desktop1440/mobile390: six tables, four Plotly traces, responsive chart widths1120/362 matching containers, no page overflow or JavaScript errors,20links returned200 and dashboard discovers the run. Independent final report/doc review found no numeric or interpretation issue.

The filter modestly improves historical returns and the drawdown distribution, but **does not resolve the requested10% account limit**. Keep the frozen comparator, continue structural research and independent forward observation. The next justified probe changes stop architecture while preserving1%risk and the base signal; it must retain every rejected permission and test a range of stop definitions, rather than select a favorable four-trade exception.
