# Pre-entry sweep monthly implementation plan

> Execute inline via executing-plans. Fresh review via requesting-code-review;
> GPT-6.1 Sol, never Astra. Existing autonomous research authorization applies.

**Goal:** Test timely completed liquidity sweep/rejection before H1-aligned M5
IFVG entries, preserving the user's original frequency/profit/floor requirements.

**Architecture:** Separate causal filter on unchanged frozen continuity parents;
existing six-M5 regional SL, earned manager, monthly account and journal reused.
No changes to archived code/results or parent IDs. Python/pytest/immutable SQLite.

**Spec:** This bounded design and the user's permission to try methods/management
autonomously. No new orders, Pine edits, unrelated commits, push or merge.

Previous turn is verified progress: H1value36paths/2196cycles/116147entries;
465tests, author and Sol audits/browser completed. No live job inherited. Goal
active and unmet. H1 range filters hurt stress returns and frequency. Best
stress control mean+.856R/month but median−9.438R,12/59positive,40.58%days≥3.

Hypothesis: broad IFVG selection includes drift after an old or absent liquidity
event. Requiring recent completed rejection may distinguish stop-clearing
reversals from directionally weak inversions without changing account risk.
Compare confirmed-pivot sweeps with broader observed-range boundary sweeps;
do not fit tier labels from realized winners. Signals remain H1 aligned.

Alternative approaches considered: H1 value (now falsified on reused history),
fresh H1/strong close (prior stress/frequency insufficient), reversing H1 bias
(conflicts base). Current bounded sweep test is new, not proof of an edge.

## Rules

- Every NY month independently starts$10,000,floatingfloor$9,000,risk1%actual
  entryequity for regionalSL/fillfees;no futurefinancingreserve.
- Full2.25RgrossTP;option earned4R on supportivecompletedclose>1R; optional
  continuation-zone trailing strictlylocks>2Rgross. No partial/timeexit.
- BE separate earlier completedclose>1R then sweep/rejection OR strongFVGpullback.
- Net>6Rmonthly,stableprofits,nearlyeveryday≥3actualentries remain objectives.
  No additional statistical gates. 61cycles/59complete/1301weekdays inclzero.
- Costfloor1.52points;stress+2spread/+1adversepoint/fill; commission0,
  swap long3.575/short3.438points/tripleFriday/margin4% remainunverifiedproxies.
- Newpolicies require observedcontiguousnextopen, currentcompletedH1snapshot
  matches frozenparent/direction and structureage0..24h. DirectionalM5body>0
  or≥.5ATRgenuine originalATR as declared.

Six entry policies x three management modes x two costs =18methods36paths:
1. directcontrol, no newgates.
2. body.5control, original directionalbody≥.5ATR, no newgates.
3. pivot3: validstoredconfirmedM5pivot sweep≤3completedbars beforeinversion.
4. pivot6: same≤6bars.
5. range6: rangeboundarysweep within≤6bars, level fromsixcompletedpriorbars.
6. either6_strong: pivot6 OR range6, body≥.5originalATR.
Controls P01–P06 exactlymatch V01–V06 / F01–F06 public/economicpaths atbothcosts.

Pivot validation: frozen sweep timestamp/index/side/price/pivotknownclock align
with actualM5records. Strict pivot extrema overtwoobservedneighbors eachside;
confirmationclose equals pivot+2close and ≤sweepopen. Allbars frompivot−2
throughinversion contiguous, so no confirmedlevel is reused acrossanM5gap.
Long sweeps belowknownlow by≥onetick and
closes strictlyabove; short mirrored. Pivot/sweep cannot be forming/future.

Range validation: examine i−6..i (sameinversionbarallowed) from newest tooldest;
bar j compares low/high againstsix observed completedpriorbars j−6..j−1.
Everybar in lookback-through-inversioncontiguous; floor/ceiling known atjopen.
Long low crosses floor≥onetick,closes strictlyabove; shortmirror. Rejectevent
if both low/high sweepandclosebackinside samebar (ambiguous). Pick latest valid
directionalevent; tie usespivotfirst for either. No futureATR or outcomes.
UnchangedregionalSL after6completedM5bars remains entryprice-regiongeometry;
sweep is context, not a substitute money stop or outcome-driven admission.

## Tasks and checks

- [x] REDtests for exacttick/reclaim,age3/6boundary,longshortreflection,
      pivotconfirmation/latefuturelevel, samebarvalid,rangeexcludingcurrent,
      two-sidedambiguity, gaps, futurepriceperturbation, controls/originalIDs,
      regionalSLriskintegration, undeclaredrules.
- [x] src/indicators/pre_entry_sweep.py with SweepRule/evaluate/filter_source.
- [x] scripts/run_pre_entry_sweep_monthly.py declarehashes36paths and export
      everydecision,entryreason/SL/TP/profit/month/dailyzero/2026/openmarks.
- [x] Fullsuite/scopedRuff; singledeclaredrun; protectlivehashes/no rerun.
- [x] Independently reconstructeveryqualitydecision from immutableOHLC;
      alltrade/month/risk/SL/TP/P&L/BE/extension/trailing/CSV/hash authoraudit;
     12exactcontrols; signal-onlycapacitybound separatefromactualfrequency.
- [x] Solreview explicitreplayscope; browserdesktopmobile/details/selectors.
- [x] Resultsdoc/simplemonthlysummary/ledger, classifyprogress unless full
      userprofit/frequency/floorrequirements actuallyproved.

Reviewfocus: strictconfirmedpivotclock, fullrangeexcludingcurrentbar,
ambiguousbarhandling, gapcontiguity, inclusiveage/tick, no futureoutcomes,
account pathfrequency rather than sparseacceptedcohorts. Exhaustiveintrabar and
everyrejectedaccountadmission replay not claimed without independent evidence.
