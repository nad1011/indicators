# H1 value-location monthly implementation plan

> Implement inline via executing-plans; requesting-code-review Sol reviewer,
> never Astra. Autonomous research permission already supplied by the user.

**Goal:** Test pullback location within a known H1 range while preserving H1/M5
IFVG, full risk and original profit/frequency/floor goals.

**Architecture:** A separate causal H1-range filter selects unchanged frozen
continuity parents. Existing regional SL, exact earned manager, monthly account
and journal reused. Archived code/results untouched.

**Spec:** This bounded research design. User's autonomous method/management
authorization supersedes repeated approval gates. No unrelated commits/orders.

Previous goal turn is progress:36fresh-impulsepaths/2196cycles/119277entries;
449tests and independentaudits completed. Goal active/unmet. No priorlivejob.
Descriptive admittedtrade diagnostic:beststress F06 2023–2026 mean R before
financing negative; financing about0.007–0.013R/trade. Prior2022positive cohorts
do not justify changingyearselection. Evidence failure_diagnostic.json;
not a counterfactual account test or fitted TierA score.

## Rules and scope

- NYmonth reset$10,000;floor$9,000includingfloating;1%entryequity SL+fillfees.
- Net>6Rmonthly/stableprofits/nearlydaily≥3actualentries remain objective.
- RegionalSL behind6completedM5extrema+.05originalATR, maximum3positions.
- FullTP2.25Rgross; optional4R earned supportingclose>1R; no partial/timeexit.
- BE separateearlierclose>1R then sweep/rejection OR strongFVGpullback.
- Optionaltrailing supportedcontinuationzone strictlylocks>2Rgross.
-59complete means/medians;61cycles;2026/zero/deficientdays/terminalmarks retained.
- ImmutableMT5 SQLite/source and costfloor1.52points;stress+2spread/+1fill;
  commission0/swap/marginproxies remain unverified. Reusedhistory notholdout.

Hypothesis: H1direction alone permits M5IFVG entries after the directional move
has already traveled too far; a pullback into favorable H1 value may improve
return-to-risk without forcing earlyBE or shrinkingrisk.

Define range from latest6or12 OBSERVED completed H1candles known at inversion
close. Everybar close≤decision; oldestopen must be≤24hours old. Recurring
closures may occur within observations; this is an observedrange, never inferred
missing-hour extrema. Do not reset calendar or use currentformingH1 OHLC.
Rangehigh=maxknownhigh/rangelow=minknownlow. ExactDecimal directionallocation
= (M5close−rangelow)/(rangehigh−rangelow) forlong, reflected forshort.
Only0≤location≤declaredmaximum qualifies; zero-width/unobservedrange reject.
Range is not retroactively recentered around futureprices or tradeoutcomes.
Fresh latestcompletedH1 context atcurrenthour must match frozenalignedsnapshot;
structureage0..24hours. RegionalSL stillM5; H1range is entrycontext only.

Six policies:
1. directcontrol, no qualityfilter.
2. bodycontrol: inversiondirectionalbody≥.5originalATR, no newlocationgate.
3. value6_half: 6H1 observations,location≤.5,strictpositiveM5directionalbody.
4. value12_half:12H1 observations,location≤.5,strictpositivebody.
5. value12_three_quarters:12H1,location≤.75,strictpositivebody (frequencycompare).
6. value12_strong:12H1,location≤.75,body≥.5originalATR.
Allnewpolicies require observedcontiguousnextopen, alignedcompletedH1 and
knownrange. Selectionunchangedparents/originalparentID beforeoutcomes.

Eachpolicy x fixedTP/earnedbreakoutTP/earnedeithersupport+trailing x2costs:
18methods36paths2196cycles. V01–V03/V04–V06 exactlyreproduce F01–F06
economic/publicpaths (config IDs differ but rawsetups unchanged).

Alternative considered but deferred: reverseH1direction (conflictsuserbase);
regionalSLretuning (failedpreviouslocaltest); sessiononly (frequencyweak).
No scoringweights/tiers fitted usingsamehistory.

## Tasks and verification

- [x] Testfirst missing behavior: exacthalf/threequarter boundaries,longshort
      reflection,futureH1 excluded,currenthourH1,oldest24hourinclusive,
      formingH1perturbation/lastknownrange,zero-width/insufficientbars,
      positive/strongbody,controls,deduporiginalIDs andregionalriskintegration.
- [x] src/indicators/h1_value_location.py implements ValueRule,evaluate,
      filter_source; evidence includes rangeclock/count/edges/position/ATR.
- [x] scripts/run_h1_value_location_monthly.py predeclares hashes36paths,
      exports everyparentdecision,trade,month,CSV/report/2026/dailycounts.
- [x] Fullqualitydecision reconstruction independentofnewmodule; alltrade
      P&L/reset/risk/SL/TP/management/export audit and12exactcontrolpaths.
- [x] Solreview/fullsuite/Ruff/browserdesktopmobile; archiveaudits.
- [x] Resultsdoc/ledger classifyprogress and keeporiginalgoalunmetunlessproved.

Reviewfocus: formedvsformingH1,observedrangeagedclosuregaps,reflection/exact
boundary,canonicalparentclockselection,actualfrequencyvsacceptedcohorts.
