# Direct component gates: progress, still below the monthly R requirement

Goal active: minimum3R net average/month,desired5R/month,1%cost-budgetedrisk per
acceptedtrade,floatingDD≤10%. Five years requires180R minimum/300R desired.
User clarified afterthisgrid: daytrade averaging1–2acceptedtrades permarketday,
zero-trade days allowed but includedindenominator. New frequencyoverlay finds
1,293observedNYcashdates;leading166trades/1,293=0.128384/day;1,134zero-trade
dates(87.703016%). All2,478componentconfigurations failthefrequencytarget.
Exclude two partialboundarydates diagnostic:0.128582/day,still fails.
This overridesanyrecommendation ofsparsemethods asmeetingthedaytradegoal.
Artifact `reports/nas100/daytrade-frequency/`;noGPT-6Astra used fornewreviews.
Previous reviewed study committed `5fe597e`; incumbent config and Pine unchanged.

## Declared design and exact execution

55empty/single/pair conjunctions of10originalsweep/MSS/plancomponentpredicates
(anchor+local contradiction excluded),7NYclock/H1universes,2stops,3policies=
2,310componentconfigs;168no-SMTtotal-scorecontrols. Component predicates read
originalclosed-signal score only; noopening/future/outcomefields. Original
Sweep→MSS→IFVG andgeometry/RR opportunityuniverse remains unchanged.

Originalfiveyearcache SHA256
`f828075dbb66584aa793c00d805988ddef4fbb0c44e43c58182745f202ade484`;
2021-10-06T17:20Z→2026-10-06T17:20Z,60months,allpreviouslyviewed.
3,228signals/featurevectors;22,656cost-specificexecutiondecisions.
Every2,478accountrow retained.42historicalpassers all receive both-coststability;
16stableconfigs/16distinctpaired-costpaths.20shortlistpaths contain8,154unique
cost-specifictrade records. Score65/cash/H1aligned/TP5controls exactly match
previousaccountfingerprints. Per-fileandaggregatesourcehashes recorded.

## Leading eligible method

MSSbody≥1ATR and sweeppenetration0.05–0.50ATR from originalcomponents;
H1alignedorneutral,NY09:30–16,nextM5open,bothdirections. Stopoutsideoriginal
sweepextreme+0.20signalATR;TP5R. Cost-coveredBEafterclosed+0.5R,
trail7barsafterbestclosed+1R,buffer0.05R;flat16NY. Oneposition,1%riskbudget,
lotrounddown,current4%marginproxy,currentfinancing/economics/barspreadproxies.

| Method | Stress trades | Stress R | Average R/month | Floating DD |
|---|---:|---:|---:|---:|
| MSSbody + normal penetration; sweep stop |166|47.914481|0.798575|5.786025%|
| Same gates; original stop |166|45.247816|0.754130|6.819727%|
| MSSbody + body/range70%; sweep stop |235|41.093504|0.684892|7.614686%|
| Frozen score65/cash/H1 original stop |165|33.349572|0.555826|6.280416%|
| Frozen score65/cash/H1 sweep stop |165|35.847869|0.597464|7.693813%|

No2,478config reaches3R/month in both costs with oldaccount gates.
MaximumreportedstressR84.457524=1.407625R/month has unresolveddataexposure and
financingreservebreaches;itsRincludesuncertainoutcomesandisnoteligibleevidence.
Even this diagnostic upperreportedreturn is below180R. The leading eligible
method therefore remains far below the user'sreturn requirement (~27%).

Comparedwith score65cashalignedsweep:95commonentries,71added(+24.796974R),
70omitted(+12.730362R);commonentryRunchanged withinfloatprecision. Netgain
+12.066612R isfromdifferententryselection,notfullpairedinference.
109aligned/57neutralH1entries,loweroriginalscoresnowallowed. Winrate42.168675%
vs48.484848%control;notproof ofbetter tierAwinprobability.
MeanR0.288641;89.115646%positive20tradewindows,75%positiveactivequarters,
five negativequarters. MeanR95%CI[0.113388,0.495359] isdescriptive/postselection,
unadjusted forpriorsearches;2021/2026partialyearbins.

## Friction, delay and sequence stress

Fivefrozendesigns×3costs×2delays=30scenarios,5,350uniquetrades.
Coststresshistoricalspread+2points,+1pointslippage/fill;
doubleaddedfrictionhistorical+4,+2;commission0. Originalgate/window/context/
stop/TPfixedbeforeextra5mindelay;nextopenfillRR≥1.2. No delayedbarfeatures select.

Topdesignretains≥160samples andfloatingDD<10% inall6cost/delaycases.
Double0:167trades,+30.044626R/DD6.465124%;double1:162trades,+27.503227R/
DD5.877076%,only0.458387R/month. Second double1:162,+23.251107R/DD8.527730%.
Third stressdelay1DD10.046573%;double0/1DD12.190367%/12.140389%,fails.

Three new designs×2,000=6,000newopportunity-blockpaths,seed71026,block10,
169/169/239sourceopportunities;zerouncertain/financing. Twofixedcontrolsreuse
4,000previouslyauditedpaths onlyafterfullcanonicalepisodeSHA256 andsourcepathfile
hashesmatch;provenance preserved. Fixedprice/exit paths andsourceNYclock/daygaps
arehypothetical;blockboundariesmayaddaday. Notfuturebreachprobabilities.

| Design | DD95 | Paths above10% |
|---|---:|---:|
| MSSbody+penetration/sweep |10.245525%|6.20%|
| Same/originalstop |10.596151%|8.60%|
| MSSbody+range/sweep |15.836301%|43.80%|
| Originalfixedcontrol (reused) |12.759831%|19.45%|
| Sweepfixedcontrol (reused) |12.039933%|15.40%|

No newmethod reachesbothreturnrequirement andDDceiling. Do notpromote,
relabeltierA,reduce1%risk or silentlyexcludeuncertainlosers toclaimsuccess.
Usefularchitecturalfinding: targetedMSS/sweepcomponents outperform summedscore
selectionintheviewedhistory;getting3R/monthneedsmoreopportunities or a
materiallydifferententry/payoffarchitecture,notanotherfew-Rexitincrement.

Report `reports/nas100/component-selection/report.html`,dashboard
`http://127.0.0.1:8765/runs/component-selection/report.html`.
Scripts: run_component_selection_search → run_component_selection_validation →
build_component_selection_report. Allartifacts ignoredlocallybut reproducible.
