# Intraday lifespan research: shorter-period candidate fails five-year DD

Goal remains open: substantial steady net R, accepted1% risk, floating account
DD≤10%. Frozen forward-observation comparator and production Pine remain unchanged.
No terminal orders or external messages.

Output: `reports/nas100/intraday-context/report.html`, dashboard `intraday-context`.

## Frozen entry decisions and declared search

2,560model configurations+240heuristic controls=2,800, plus original same-period
TP5score65 cash comparator.32reviewed source-context forecast cohorts remain
fixed:4schemas×TP3BE/TP5bar7×24month/expanding×penalty100/300. Source forecast
hash and source implementation hash retained. Rankers predict original-policy R,
not a freshly calibrated shorter-horizon outcome. No future fitting, label-based
forecast rejection, or removal of trades because of later gaps.

Entry permission: r0/A+,H1any/aligned,NYclock windows london02:00–09:30,
premarket06:00–09:30,extended06:00–16:00,cash09:30–16:00,morning09:30–12:00;
start inclusive,end exclusive,DST-aware. Maximum exposure1/2/4/6elapsed hours,
flat16NY. Heuristic controls threshold55/60/65 with noSMTbonus. TP/BE/trailing
stay fixed under policy source. Keep1%lot budget, lots rounded down, one position.

Previously viewed unchanged five-year cache; initial search evaluates
2023-04-06T17:20Z–2026-10-06T17:20Z. SourceSHA256
`f828075dbb66584aa793c00d805988ddef4fbb0c44e43c58182745f202ade484`.
No tuning on unused2021history and no claims of independent validation.

46historical passers; every one has both-cost chronological stability measured,
not just a top-return cutoff. Only1provisional stable configuration.17methods
shortlisted,6,251cost-specific actual trade rows. Factorized decision ledgers:
2,561signal rows(window/H1/score/quality),81,952cohort/model permission rows,
40,976execution/deadline rows. Join these by configuration/cohort/setup to recover
rejected permissions without repeating each rejection4times for lifespans.
Full scoreboard includes failure reasons; uncertainty/reserve breaches stay failures.

## Leading initial configuration

`8a26646dcfe6949a5202d29e`: original score65 withoutSMTbonus,H1aligned,
NY06:00–16:00,max6h,TP5R,BEafterclosed+0.5R,bar7trailingafter+1R,buffer0.05R,
flat16NY,both directions. It is **heuristic**, not a fitted-tier winner.

Stress192trades,+31.758039R,+35.343853%,floatingDD7.948153%,win46.875%,
PF1.45956,mean0.165406R.78.03%positive rolling20windows,80%positive active
quarters;worst20−5.926169R,longestnegative streak4; all4observed year bins positive
(2023/2026partial).MeanbootstrapCI[0.023701,0.317570]unadjusted for search.
Historicalspread192,+40.625977R,DD6.516468%. Both clear the provisional
stability gate; this does not prove the complete user contract.

Max4h neighbor `5f7ed324f6399a1f05bbca8c`:192stress,+27.089076R,
DD7.790130%,mean0.141089R,positive rolling67.05%; below0.15mean gate.

Best model `ca9564f07fa7d2505774a3fb`:regime24month/penalty300/r0,
cash09:30–16:00/H1aligned,max4h,TP3BE.163trades,+20.272339R,DD6.126691%,
mean0.124370R. No fitted-tier configuration passes allprovisional stability gates.

## Full history falsification

Freeze4designs before execution stress: leadingheuristic6h,neighbor4h,bestmodel4h,
originalscore65cashTP5bar7.24primary cost/delay scenarios;18five-year heuristic
scenarios. Do not replay fitted models into2021using later training; only the
3heuristic configurations receive full5year replay.

Original selection and entry-window decision are held fixed under5minute delay;
actual entry moves, costs/deadlines/financing recomputed. No outcome reselection.
Current economics,margins4%,swap snapshot and OHLCspread remain historical proxies.
Stress adds2price points spread+1slippage/fill;doubleadds4+2 to historical spread,
not double the whole historical spread. Commission0assumed forNAS100.

| Method | Five-year stress trades | Net R | Floating DD |
| --- | ---: | ---: | ---: |
| Extended6h |235|+26.6086|12.6652%|
| Extended4h |235|+22.9500|12.7341%|
| Frozen cash comparator |165|+33.3496|6.2804%|

Adding the pre2023period makes the extended-hour strategies breachDD10%; do not
attribute causality to a specific subset without a matched decomposition.
This5year replay reuses already-viewed data, not an independent out-of-sample
test. It is sufficient to falsify robustness of the newly selected candidate.

| Leading extended6h, primary3.5year scenario | Trades | Net R | Floating DD |
| --- | ---: | ---: | ---: |
| Historicalspread |192|+40.625977|6.516468%|
| Historicalspread,delay1 |190|+47.233305|8.155135%|
| Stress |192|+31.758039|7.948153%|
| Stress,delay1 |192|+25.679754|8.171052%|
| Double stress |193|+10.808001|10.232360%|
| Double stress,delay1 |192|+8.893277|12.026698%|

Full5year extended6h:stressdelay1DD13.1463%;double0DD15.4802%;double1
−2.6043R,DD14.7527%. It fails the risk requirement despite initial positiveR.

Best model4h double stresswithoutdelay:163,+2.395984R,DD8.478200%, thinedge.
Stressdelay1has159trades,+20.920804R,DD6.386718%;159fails160sample gate.

## Opportunity-block DD stress

2,000paths/design,seed71026,10opportunity circular blocks; allselected executable
opportunities, account engine handles overlap/risk/rounding. Preserve within-block
sourceNYdaygaps+entryclocks, elapsed exit/deadline; block edges can add aday.
Fixed prices/forecasts/outcomes; no synthetic-path model retraining. Source195/
195/164/147opportunities respectively, allzero uncertainty/financing. Different
universes not paired. Hypothetical weekdays/arrivals, retrospective not forecast
breach probabilities.

| Design | DD95 | Paths above10% |
| --- | ---: | ---: |
| Extended6h heuristic |14.622799%|33.35%|
| Extended4h heuristic |14.626189%|31.75%|
| RegimeTP3BEcash4h |10.587365%|7.05%|
| OriginalcashTP5bar7 |12.677950%|18.80%|

Model4h improves this descriptive tail metric but still hasDD95>10%, failshighR
gate, and is sensitive to addedcosts. No promotion and no guarantee of liveDD.

## Verified evidence and remaining work

Independent reviewer rebuilt all2,800configs,all46stability evaluations,all
40,976execution/deadline rows,allfactorized selection ledgers and6,251shortlist
trades. Full accounting/forecastlineage/IDs/risk≤1%/nonoverlap checked.
Independently reproduced all24primary+18fiveyear scenarios,4,145+3,807trade
rows and8,000bootstrap paths. Allquantiles agree exactly,maxerror0;20detailed
synthetic accounts verify risk/equity/chronology. No findings.

Full suite181passed,Ruff/diffchecks pass. Browserdesktop1440/mobile390,
5tables,offlinecharts,artifactlinks,dashboardselection,zeroJSerrors pass.
Provisional mean0.15,rolling/quarter60%,positiveyearbins75% are explicitresearch
thresholds, not proof of future edge or complete user acceptance.

Continue goal. Useful next hypothesis: entry-known cost-to-stop and absolute
stop-volatility conditions, or context-conditioned management that reserves more
real profit without lowering accepted1%risk. Declare before outcomes, compare
bothcosts/completehistory; do not fixbreaches through reducedrisk,globalDDreset,
outcomecensoring or halting forever. Forward observations remain necessary.
