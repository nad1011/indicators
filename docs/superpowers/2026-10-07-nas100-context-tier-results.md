# Context tiers: informative TP3BE improvement, goal still open

User contract remains unchanged: steady substantial net R, accepted trade risk1%,
floating account DD≤10%. This study does not achieve that contract and does not
replace the frozen paper-observation comparator or production Pine tiers.

Output: `reports/nas100/context-tiers/report.html` and dashboard `context-tiers`.

## Method

Source: unchanged five-year cache SHA256
`f828075dbb66584aa793c00d805988ddef4fbb0c44e43c58182745f202ade484`.
Source history already viewed; these are retrospective experiments, not new
independent validation. No tuning on the previously unused2021history.

Evaluate2023-04-06T17:20Z→2026-10-06T17:20Z. Four schemas:base14features,
geometry23,regime21,combined37.3,208available signal feature snapshots per schema;
20signals lack contiguous next-opening/lagged-spread information and are recorded
in the rejection ledger. Only completed bars and next opening bid are read;
opening high/low/close/spread and later bars never enter features.

864configurations+9controls; three fixed exit policies,24month/expanding windows,
penalties30/100/300,≥0/0.1/0.2predictedR/A+ selection, all/H1/NY+H1universes.
Models refit quarterly with100minimum reliable labels and24h embargo on both
actual exit and predeclared maximum deadline. Standardization and50/80/95%tier
quantiles learned exclusively from training observations. Models predict netR,
not win probability. Forecast API takes no later outcome/episode ledger.

1,008fits,183,024forecasts,72forecast cohorts. Full model parameters, training IDs,
feature snapshots, forecasts, opportunity outcomes, rejection reasons, scoreboard
and shortlisted account trades exported.8historical passers:regime2,combined5,
base1,geometry0.17shortlisted methods,7,880cost-specific trades.

## Leading historical passer

`5ba3e4dfada6ee5a87db6772`:regime,TP3BE,24months,penalty300,predictedR≥0,
NYcash/H1aligned, no original-score threshold; both directions. TP3R, BE after
closed+0.5R covering modeled costs; flat16NY; no trailing; maximum one position.

Stress163trades,+19.347943R,+20.474980%account return,floatingDD6.098612%,
win44.17%,PF1.4912,mean0.118699R.76.39%positive rolling20windows,73.33%positive
active quarters,worst20−4.289114R,longest negative streak4. MeanRbootstrap95%CI
[0.004903,0.228836], unadjusted for repeated search. MeanR fails the previous
provisional0.15R threshold; none of8historical passers clears that mean threshold.
Four negative quarters and partial2023negative; insufficient evidence of high R.

Same-period comparison:

| Method | Stress trades | Net R | Floating DD | Positive rolling20 | Positive active quarters |
| --- | ---: | ---: | ---: | ---: | ---: |
| Context regimeTP3BE,λ300 |163|+19.3479|6.0986%|76.39%|73.33%|
| Original score65TP3BE |147|+14.9619|7.418%|73.44%|57.14%|
| Original score65TP5bar7 |146|+28.0173|6.2863%|78.74%|78.57%|

Context improves the TP3BE comparator; **it does not outperform the frozen TP5
comparator's same-period return or R stability**. The controls have fewer than
160trades and do not clear that research sample gate, but remain useful controls.
Do not compare these3.5year totals directly with the incumbent's5year totals.

Penalty100 neighbor:164trades,+14.611828R,DD7.020363%,mean0.08910R,bootstrap mean
CI includes0. Penalty30 neighbor:175trades,+9.067826R, one uncertain exposure;
it fails the data gate. This is not a broad robust parameter plateau.

Some higher-R candidates, e.g.baseTP5bar7 expandingλ300 A+all sessions,
215trades,+31.53434R,DD7.64074%, fail because of unresolved data exposure and
financing reserve breach. These failures stay in the scoreboard; do not remove
the offending trade after inspecting its outcome.

## Frozen stress comparisons

Three designs frozen before validation: aboveλ300andλ100 candidates plus same-
period score65TP5bar7. Original forecasts and selected signal membership remain
fixed under changed costs/delay. All18scenario results and2,816trade rows saved.

| λ300TP3BE scenario | Trades | Net R | Floating DD |
| --- | ---: | ---: | ---: |
| Historical spread |163|+29.226816|5.861498%|
| Historical spread,delay1M5 |161|+29.554019|6.414302%|
| Stress |163|+19.347943|6.098612%|
| Stress,delay1M5 |159|+20.773138|6.391639%|
| Double added stress |163|+1.614675|9.042210%|
| Double added stress,delay1M5 |159|+14.682693|7.614788%|

Stress adds2price points spread+1pointslippage/fill to historical spread;
double stress adds4+2, not double total spread. NAS100 commission0 assumed;
current economics/swap/margin4% are historical proxies. Delay retains original
planned SL/TP and signal forecasts, moves actual entry5minutes. Occasional delay
improvement reflects sampled paths, not evidence to deliberately wait.
159-trade scenarios fail the160sample gate. λ100double stress without delay
turns negative−2.621593R: cost robustness remains weak.

## Opportunity-block drawdown stress

2,000paths/design,10opportunity blocks,seed71026. Rebase elapsed exit/deadline;
preserve NYentry clocks and source adjacent day gaps inside blocks. At boundaries
add a day when needed to preserve chronology. Include all selected executable
opportunities, let account engine handle overlap; full1%lot budget throughout.
Source universes164/166/147; no uncertain/financing source episodes.

| Design | DD95 | Paths above10% | Median accepted trades |
| --- | ---: | ---: | ---: |
| RegimeTP3BEλ300 |11.082018%|9.05%|163|
| RegimeTP3BEλ100 |12.688909%|20.10%|164|
| Heuristic score65TP5bar7 |12.677950%|18.80%|146|

Different universes are **not paired**. Keep forecasts/prices/historical episodes,
do not refit models on synthetic paths. Calendar weekdays and signal arrivals
are hypothetical. Ratios are retrospective diagnostics, not forecast breach
probabilities. Theλ300path distribution improves this descriptive metric but
still hasDD95>10%; no guarantee or independent verification of the live ceiling.

## Tier audit

RegimeTP3BE24months/λ300 independent opportunity audit across all sessions, before
NY/H1account filters. Original A85certain outcomes/110forecasts,win32.94%,mean
−0.126601R; calibrated A250/323,win34%,mean+0.005340R. Calibrated S74/105,
win33.78%,mean−0.012345R. S does not beat A. Retain unlabeled forecasts but exclude
uncertain/unavailable outcomes from diagnostic win statistics. These independent
opportunities are not an executable shared portfolio.

## Verification and remaining work

Independent reviewer reproduced all1,008fits,183,024forecasts,864configs+9controls,
feature snapshots, opportunity and tier ledgers,7,880shortlist account rows,
18friction/delay scenarios,2,816stress trades and all6,000bootstrap paths.
Model/scenario/hash evidence agrees; all bootstrap quantile errors exactly0.
Risk/equity/IDs/chronology/nonoverlap checked, including15detailed synthetic paths.
No Critical/Important finding. Full suite178passed; Ruff and diff checks pass.
Browser desktop1440/mobile390,5tables,offline charts,all artifact links,dashboard
selection and zero JS errors pass.

Keep goal active. Next meaningful research can restrict new entries using a
predeclared intraday window before known closures, rather than censoring outcomes,
and test causal context-conditioned management. Genuine new forward observations
remain necessary. No MT5 orders, external notifications, push or merge performed.
