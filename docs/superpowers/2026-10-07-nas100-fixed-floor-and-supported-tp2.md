# User clarification: fixed funded floor and supported TP2 management

The user's account example is a fixed initial-equity floor:100k must stay≥90k,
including prior wins/losses and current floating liquidation P&L. It is not a
trailing10% peak floor. Default payoff2:1; extend/trail only when market supports
the trade; early unconditional BE is rejected. BE needs liquidity sweep/reversal
risk. User selected both breakout-strength and continuation-FVG support for comparison.

The engine's existing `max_loss_from_initial_pct` already accumulates realized
P&L and within-trade floating troughs correctly. Previous acceptance simultaneously
required peak drawdown≤10%; this was stricter than the clarified requirement.
New fixed-floor gates leave peak DD diagnostic. Historical hashed engine/gates/
artifacts remain unchanged, with separate reclassification/evidence.

## Reclassification evidence

| Dense study | Configs | Both-cost floor passers | Both-cost basic passers | Full daytrade passers |
| --- | ---: | ---: | ---: | ---: |
| Direct IFVG | 360 | 36 | 5 | 0 |
| Stop/exit | 420 | 77 | 0 | 0 |
| Economics | 864 | 590 | 8 | 0 |
| Temporal ranking | 540 | 175 | 3 | 0 |

2,184 configurations/4,368 cost accounts were reclassified, not simulated under
new management.70 stored shortlist cost-account paths/111,254 trades independently
reconstruct realized balance recursion, conservative floating minimum and≤1%
current-capital risk budgets. All original account metrics stay exact. None meets
average1–2 accepted trades/day,≥3R/month, fixedfloor90%, enough sample and reliable
cost/data outcomes simultaneously at both costs.

100k hand-verified test: first trade wins2k, capital102k; following risk budget1,020,
adverse gap loses10,200, minimum equity91,800. Loss relative to initial8.2%, not10.2%.
Winning P&L offsets losing P&L. Opening-price gaps can exceed a1% stop-risk budget.
Lot cap explicitly expanded only in this arithmetic fixture; historical research
capital10k is not automatically equivalent to a real100k account with capped lots.

Dashboard `funded-floor-audit`; report `reports/nas100/funded-floor-audit/report.html`.
Reproduce `scripts/audit_funded_floor.py`, `scripts/build_funded_floor_report.py`.
Declared hashes include original boards/declarations/trades and temporal rawcontrols.
IndependentSol evidence: `independent_fixed_floor_audit.json`.
Edge1440desktop/390mobile two tables/links/dashboard pass; no overflow/JSerrors.

## Supported TP2 engine, pre-outcome checks

TP2 is set from actual executed entry and frozen stop, not unconditionalTP3/TP5.
Breakout support uses strict priorN high/low close breakout, directionalbody≥0.5
originalATR and close-location≥0.75. FVG support uses a closed three-bar directional
gap, middlebody≥0.5ATR and latest close-location≥0.75. Modeeither compares their union.
These are observable proxies, not proof of resting orders or future continuation.

DefensiveBE requires a sweep beyond known priorN high(long)/low(short), opposite
body≥0.25ATR and close back across the level. No profit-only early BE. Cost-covered
BE/stop proposals must fit behind current close and never loosen risk. Closed evidence
arms changes for next bar only. Target/stop fill has priority over samebar evidence.

Support licenses extension3/4/5R before initialTP2 hit, renewed for6/12bars by new
evidence; expiration schedules next-opening exit. Trailing only while support remains
valid AND closed profit≥2R;3/7closedbars and0.05Rbuffer. Samebar rescue/reordered
future intrabar paths are not assumed. Unknown support context falls back to TP2;
it does not erase entry permissions after seeing execution outcomes.

Pre-outcome1,332 grid:74routes×3bodyfilters×3structuralstops×2entrywindows,
including36fixedTP2controls with/withoutdefensiveBE. Immediate denseIFVG entries;
unrun1,440TP3/TP5confirmation grid is superseded. Tested confirmation helpers retained
for later entry timing experiments under new preferred TP2 management.

Fullsuite237tests/Ruff passed before simulation.14support engine/detector tests,
2fixedfloor tests,5new directconfirmation integration tests. Random independentSol
audit:180trials,30,240detectorprefix/future cases,540engine reflections,540postexitfuture
checks,2,700closedprefixledgers,180exact static-engine normalized-target controls,
renew/expiry/nextopen/gap/dualtouch/financing/floatingenvelope/budget checks.
No Important/Critical findings; producer/source-chain reviewPASS.

Fixed test-fixture chronology before production; consecutive five-minute timestamps
must use timedelta, not hour replacement that wraps minutes backwards. A RED test
also detected one-tick float rounding loss at costedTP2; Decimal price-target arithmetic
now yields104.90 rather than104.89 forentry100.30/stop98.00.

Simulation started after localcommit99a366a. Current session23182 remains active;
no full grid outcome or qualifying candidate is claimed yet. Do not restart while
its handle is live. New source/checks under the declared spec/plan; old sources immutable.

Account evaluation60months/1,293observedcashdates includingzero days andpartial endpoints,
minimum180R/desired300R,1,293–2,586 acceptedtrades. Historicalspread andstress+2spread/
+1slippageperfill,commission0; currentmargin4%/swapproxies. Fixedfloor, sample/return,
frequency/monthly/data gates atbothcosts; every basicpasser gets stability. Only full
combined promising paths justify freeze and additionalcost/delay/block/neighbor work.
No Astra reviewers, orders or production tier/Pine changes. Goal remains active.

## Completed supported grid and expanded capacity

Simulation session23182 finished exit0:1,332configs including36fixedTP2controls;
allpairedfill signatures distinct;775pass original1–2/day frequency,0passbasic/full.
HigheststressR path `0114b6442ba8d8d43bca809b`: body>=1ATR, cash09:30–16,
structuralstop×1.5, either support, N6, targetextension5R, lease12bars, trailing3bars
after2R, defensiveBE. Grossinitialtarget2R; no unconditionalTP5 or earlyBE.
Stress1,331trades/1.02939day/3.12859Rmonth, floorloss0.19845%, peakDD22.62514%.
Historicalspread1,346trades/4.71297Rmonth, floorloss0.09185%. Threeuncertaintrades
andthreereservebreaches atbothcosts prohibitselection;2024/2025slightlynegative.
9shortlistpaths/23,745trades saved. Independentallaccount/ledgerSol audit currently
running session49782; no finalauditPASS claimed yet.

Usernowpermits5–6trades/day, roughly1–2persession. Interpret maximumaverage6,
retain minimumaverage1 andzeroentrydays; sessioncountsdiagnostic, noforcedquota.
Separatecapacityreclassificationof3,516configs acrossfive studies keeps alloriginal
metrics/fills/declarations. Supportedgrid1,286frequency passers; allstudiesstill0full.
Sol independenthash/arithmeticreviewPASSfor all3,516reclassifiedconfigs.
Artifacts `reports/nas100/daytrade-capacity-six/`; supportedreportlinks separate
`scoreboard_cap6.json`/`goal_review_cap6.json` and labels olddeclaration explicitly.

Supportedreport `reports/nas100/supported-tp2-fixed-floor/report.html` generated;
Edge1440desktop/390mobile7tables/2interactivecharts/1,332scatterpoints,cap6band,
90%equityfloor,alllinks/dashboard/nooverflow/noJSerrorspassed. Sameentryfilter/stop/
clock breakout/FVG/either comparisons explicitlyallowdifferentmanagementparams.
242tests/Ruffclean withnew2capacity+3confirmedTP2integrationtests.

Nextdeclareddesign adds10confirmationrules×3stop×3body×3entrywindow×3holding×
4management=3,240configs. WindowsNYcash09:30–16/broad00–16/morning00–12;
holding1/2/24h withpredeclaredflat16or12. Existingcausalconfirmation andsupportedTP2
engines retained; supportbreakout/FVG/either alltested, targetextension4Rconditional.
Originalmetadata/body/ATRfrozen, bothclockpermissions, delayedactualentrysort,
allobservedweekday00–16datesdenominator1,293,capacity1–6. Nooutcome-basedclosure
exclusions. NewproducerindependentSol pre-runreview noImportant/Critical;
endpointexclusion diagnostic added followingminorreview. Gridnotrunyet.

FinalindependentSol oldgridauditPASS: all2,664accounts,2,549,004executiondecisionrows,
2,545,748opportunitymanagementledgers,18shortlistcostpaths/23,745trades. Eachsupport/
defense/trail action reconstructs usingclosedbar evidence; executed-entryTP2,
funded1%budget, floatingtrough, floor and gates match. Zero signaturescollide in
either individualcostscenario orpairedgroups. This verifies causal/arithmetic
consistency ofreusedhistory, notanindependentfreshvalidation orlivetradingguarantee.
Reportrebuild links finalindependentaudit; Edge1440/390 recheckedPASS.

Nextgridstarted aftercommit97e4318 withdeclaration/source49hashes savedbeforeoutcomes;
livesession64514 mostrecent2160/3240, nofinaloutcomes yet. Do not restart. Prepared
nextreportbuilder andSol auditonlyexecute aftergoal_review.json. Latestreportwording
translates stabilityfailure labels, reportszeroentrydays/maxdaily, anddistinguishes
averagecapacity6fromharddailycap. Goalactive; no candidate selected.

## Confirmed TP2: final audit and changed requirements

The confirmed producer completed all3,240configs; original audit47548 ran once
and completedexit0. Sol checked all6,480costaccounts,367,590confirmationdecisions,
5,671,704executiondecisions,5,670,036opportunitymanagementledgers and29,030saved
shortlisttrades. Twelve bounded closed-prefixchecks supplement existingcausal
engine evidence. Source49hashes unchanged; no Important/Critical findings.
Artifact: `reports/nas100/confirmed-tp2-daytrade/independent_audit.json` PASS,
2026-10-07T05:36:09.990557UTC. This checks reused-history arithmetic/causality,
not fresh independent validation or funded-account protection in live markets.

Under the original1–6average/≥3R declaration:2,218frequency passers,14basic,
0full/stable,maximumstress2.964189495308126R/month. This does not establish a
feasible method.3,213pairedfillsignatures represent3,240configs; no candidate
account was dropped as a duplicate because fillidentity is not floatingriskidentity.

The user now requires >6R/month, at least3trades/day, whole-positionTP>=2R,
recentH1structure/M5IFVG and zone-basedSL; no partialTP. The added R/trade,
quarter/year and statistical gates become advisory. Fixed90%initialequityfloor
and1%currentequity risk remain. These supersede the old numericalgoals but do
not rewrite prior declarations/fills. Across the1,332+3,240prior configurations,
none exceeds6R/month atbothcosts even without additionalstabilitygates.

The source directIFVG annotations are unscored: all12,253 haveempty score and
nulltotal/tier. Supportedreport explicitly includes the missing-tiercohort;
zeroA/S rows are not evidence of zeroA/S candidates undertheoriginalscoremodel.
Both reports explicitly labeloldgoals and linkthenew read-only arithmetic review.
Design: `specs/2026-10-07-h1-structure-m5-zone-risk-design.md`. Newmethod notrun;
frequencyaverage-vs-eachday, net-vs-gross2R and BEpredicate needclarification.
