# ICT alternatives for current NAS100 regimes

User explicitly authorizes researching/testing other ICT methods when IFVG
cannot deliver2025/26 behavior like2022. Current objective: improve actual net
win rate and consistently positive monthlyprofit with smaller month differences.
Do not fit a pattern to make2025/26 resemble2022 on paper or label TierA.

## Sources actually retrieved

The following secondary educational articles were fetched HTTP200 and read.
Exact downloadedHTML/hash/extractedtext archived under
`reports/nas100/ict-pattern-research/verified-sources.json`.
Initial guessedURLs returned404; discarded discovery attempts are documented,
not supporting evidence. No claim that these sources establish profitability.

- [FXOpen: Market Structure Shift](https://fxopen.com/blog/en/market-structure-shift-meaning-and-use-in-ict-trading/)
  distinguishes decisive completed swing break with displacement from wick-only
  probes; discusses liquiditysweep plus MSS/FVG context.
- [FXOpen: Silver Bullet](https://fxopen.com/blog/en/what-is-the-ict-silver-bullet-strategy-and-how-does-it-work/)
  describes onehourwindows, higher-timeframe direction, FVG near-edge pullback
  entries and liquidity targets. Its EST/GMT/summer conversions are inconsistent
  across paragraphs. Research below explicitly defines America/New_York local
  wallclock windows; do not copy mixed fixedEST offsets or claim exact replication.
- [FXOpen: FVG vs liquidity void](https://fxopen.com/blog/en/fair-value-gaps-vs-liquidity-voids-in-trading/)
  defines a three-candle gap with nonoverlapping first/third wicks; bullishzone
  firsthigh→thirdlow, bearishzone thirdhigh→firstlow; middle displacement.

## What current tests prove

H1-motion filters and specific invalidation-region variants didnot solve
current-year IFVG economics. Local-invalidation8methods/16paths976cycles53039
scenarioentries; all newregionstressmeans<0, allmedians<0. Body/sources/account
rules audited. Low monthlydispersion can merely reflect regular floorlosses,
so consistency must mean positiveprofit, not smallstandarddeviation alone.

Compactstop acceptedcohorts looked better but concentrated2021/22, notproof of
counterfactualaccounts or stable2025/26. New structuralresearch must form
ordinary continuationFVG opportunities independently of frozenIFVG inversions.

## Proposed bounded research definition

Model is an explicitly codified ICT-inspired variant, not discretionary ICT
or exact broker-limit replication. Entry uses completed retest-and-reclaim
then nextM5open, compatible with verified accountchronology. Strictlimit entry
is a separate possiblefuture model and cannot be simulated from futureOHLC
as if it hadfilled earlier.

1. H1 uses closedbars only, same verified causal closure-aware BOSstructure,
   pivotwidth1 anddirectionage<=24h. Missingcurrenthourcontext rejects entry.
2. Liquidity sweep requires at least1tick beyond a previouslyknown level and
   completedclose strictly backinside. Compare confirmedM5pivotwidth2 levels
   with sixpriorcontiguousM5extrema as an explicitly named internal-liquidity
   proxy. Two-sidedsweep rejects both. Freeze opposingswing at sweep; pivots
   confirming on sweepbar cannot retrospectively become presweep levels.
3. Within12contiguousM5bars, a subsequent completed directional displacement
   closes at least1tick through frozen opposite swing. Body>=.5priorATR14.
   Samebar sweep+MSS doesnot qualify; unresolved gaps/H1opposite cancel pending.
4. First ordinaryFVG within6bars afterMSS, with middlecandle at/afterMSS, forms
   when thirdcandle closes. Threecontiguousbars; exactDecimal1tick gap,
   middlebody>=.5priorATR14 beforemiddle. This is ordinaryFVG, no inversion.
5. Within6subsequentM5bars, price retests nearzoneedge then directionalclose
   at least1tick backbeyond edge. Any completed close strictly through far
   edge (even less than1tick), expired context or gap
   cancels. Entry at next contiguousM5open afterconfirmation. Stop uses known
   sweepregion or cumulativeconfirmedpullbackregion plus .05ATR buffer;
   never insidechosenregion. FreezeATR atconfirmation for management; record
   all precedingsequencesclocks/components/rejects.
6. Broadall-session vs specified SilverBulletwindows03–04,10–11,14–15
   America/New_York localtime; formation and actualentry must fit selected
   window. Do notforce3entries/day. Keepdeficientdays/frequencyvisible.
7. Sameaccount: NYmonthlyreset$10000/floatingfloor$9000,1%actualequity budget,
   fullTP2.25R orsupportedearned4R; priorseparateclose>1R +liquidityrejectionBE,
   no partial/timeexit. Protected same-direction/max3positions. Maintain actual
   gap/financinglosses and floorviolations, no loss clipping.

Fixed smallvariantgrid:2sweepproxies ×2timewindows ×2stopregions ×2management
=16methods32costpaths/1952cycles, plus exact archivedfixed/earnedcontrols
for economic regression. Declare before outcomes, no fittedthresholdsearch.
Statistics/year/quarter/winrate thresholds remain advisory; do not invent a
pass from lowfrequency or regularnegativefloormonths.

Comparison must report2022/2025/2026 separately including2026incompleteOctober,
59completecyclesprimary; actualnetwin/fullTP rates,mean/median/monthlyIQR/std,
positivefraction/zeroanddeficientdays/floor plus everytradeentrySLTP/reasons/
P&L/outcomeanalysis.2025/26alreadyexamined are reusedexploratorydata, not an
unusedholdout. Validate sourcecausality by truncation/futureperturbation and
reviewed accountreplay; no liveperformanceclaim from retrospective optimization.

Scanner implemented and reviewed:33tests and247independent assertions; exact
Decimal true ranges/priorATR thresholds prevent float boundary errors. Swept
and closed-broken pivots are consumed during warmup too; opposite swing must
not already be closed-broken before or on sweep. Lifecycle tests include weak
first breaks, two-sided sweep cancellation, MSS/FVG/retest expiries and strict
far-edge invalidation. Regional/journal9 and grid1tests observedRED→GREEN;
605 fullsuite tests PASS. Immutable historical study completed:18 methods,
36 cost paths,2196 monthly cycles and28438 scenario entries. Independent
complete source replay and account/geometry/admission/money/CSV audits PASS.
Results in `2026-10-07-ict-sweep-fvg-monthly-results.md`; no method meets the
user's positive-consistency, >6R/month and nearly3entries/day requirements.
