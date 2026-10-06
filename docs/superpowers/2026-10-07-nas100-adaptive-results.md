# NAS100: adaptive management research acceptance

Preferred **retrospective paper-observation candidate**:
`10c8536cdd483d02ff72b961`, frozen in
`config/nas100-adaptive-forward-candidate.json`.

Sweep→MSS→IFVG, M5 next open, NY cash signal session, both directions, H1 aligned,
score >=65 after removing SMT bonus, original structure stop, TP5R, cost-covered
breakeven after +0.5R closing profit, seven-completed-bar trailing after +1R best
closing profit, 0.05 initial-price-R buffer, flat16NY. Stop changes start next bar.
One position; initial cost-reserved risk1% current balance, broker lots rounded down.

| Stress method | Trades | Total R | Account return, 5 years | Floating DD bound |
|---|---:|---:|---:|---:|
| Previous TP3R/BE0.5 candidate |166|+18.64|+19.28%|7.41%|
| Reviewed TP4R/bar5 candidate |166|+26.75|+29.14%|6.31%|
| Preferred TP5R/bar7 |165|+33.35|+37.50%|6.28%|
| Best partial:25% at2R, then TP5R/bar7, score64 |166|+28.87|+31.76%|6.43%|

The score64 full-position near-tie has +33.350013R versus score65 +33.349572R.
Preserve the previously studied score65 filter and prefer its lower floating DD
instead of changing entry for approximately0.0004R in a fully fitted history.

## Completed research and verification

- 80,784 adaptive configurations:646 pass both historical cost gates with >=160
  trades;3 pass additional provisional descriptive stability benchmarks.
- 1,296 finer bar-trail configurations:1,011 historical passers,100 distinct
  execution paths audited for stability. This neighborhood was designed after
  seeing the broad search, and is explicitly retrospective.
- 720 scale-out configurations:509 historical passers; top100 distinct paths
  audited. Chosen partial has16 historical/15stress fills and lower totalR than
  the preferred full-position method. Exact lot-step and both-leg minimums used.
- 567 expected-R ridge-tier configurations:0 development passers. Model fit and
  development metrics are in-sample; no production tier/Pine replacement.
- Six explicitly identified cost/delay scenarios:989 unique trade records in
  `adaptive-extended/robustness_trades.json`, with original signal timestamps,
  actual entry delay and stable per-scenario trade IDs. Preferred baseline330
  scenario trade rows; chosen partial332. Account balances, risk<=1% and actual
  realized partial/remaining volume accounting verified from exported rows.
- Source cache SHA256:
  `f828075dbb66584aa793c00d805988ddef4fbb0c44e43c58182745f202ade484`.
  Signals tied to source/strategy hashes. Coverage evidence tied to this same
  cache. Current margin/swap and OHLC spread remain historical proxies.
- Reviewed broad run loaded commit684ac73; source hash reconstructed using its
  research_search/tier modules, excluding later scale_out module. End-of-run
  manifest commit is not its starting source; see run_provenance.json.
- Independent reviewer found no Critical/numerical Important issues. Fixed its
  completeness finding by exporting every robustness scenario and stable IDs.
  Fixed minor missing partial-skip reason, tied coverage evidence to sourcehash,
  and made comparison counts/config labels/acceptance derive from artifacts.
- Fresh pytest156passed; Ruff clean. Browser:desktop1440 and mobile390,
  four tables, offline interactive charts, all artifact links, dashboard embed,
  no JavaScript errors. Screenshots under `adaptive-summary`.

## Evidence against declaring the trading goal achieved

Preferred stress average0.202R/trade; median rolling20+3.10R;78.1% of rolling20
windows positive. Worst rolling20−5.08R;25% active quarters negative; longest
losing streak4. Total33.35R is over five years, approximately6.7R/year and
2.75trades/month; it is not high recurring monthly income.

Higher friction still passes the historical ceiling:

| Scenario | Trades | Total R | Floating DD |
|---|---:|---:|---:|
| Stress, normal entry |165|+33.35|6.28%|
| Stress, one M5 bar delay |165|+22.57|7.83%|
| Double added spread/slippage |166|+13.33|8.98%|
| Double stress plus delay |165|+11.94|9.31%|

Circular ten-trade-block resampling of the preferred method,2,000paths,seed71026:
19.55% exceed10% peak-to-trough floating DD;95th percentile13.00%,99th16.09%.
Only1.9% lose more than10% initial capital, which is a separate metric and must
not replace peak-to-trough drawdown. Paths retain each selected episode's costs
and OHLC bounds and run through the shared one-position 1% account simulator;
they do not model changed signal arrival/overlap. These are retrospective stress
frequencies, not forecast probabilities or independent validation.

All five years were already inspected. The bootstrap interval for averageR is
uncorrected for strategy selection/multiple searches. A historical DD pass
cannot guarantee a10% live account ceiling, especially with stop gaps. The user
goal remains active: stable/highR and new-data validation are not proven.

Next required evidence: observe the frozen candidate on data after the cutoff,
retain every eligible/missed signal and actual quotes/fill-cost measurements,
evaluate netR and floating account DD without hindsight retuning, and develop
account protection compatible with full1% entry risk. No terminal orders,
external messages or notifications were sent. No merge or push performed.
