# Daytrade capacity and confirmed TP2 plan

Use executing-plans inline under existing autonomous research authorization.
Spec: `../specs/2026-10-07-daytrade-capacity-and-confirmed-tp2.md`.

- [x] Add `indicators.daytrade_capacity.account_goals(result, observed_days, months)`;
  TDD1–6/day edges, no relaxation of floor/monthly/costcertainty. Existing hashed
  gates unchanged. `tests/test_daytrade_capacity.py`:2tests REDmissingmodule→GREEN.
- [x] Prepare `scripts/reclassify_daytrade_capacity.py`: five immutableboards,
  saved inputhashes, separate capacityboards/review, no fill changes. Execute only
  when running supportedgrid finishes; audit originalgrid underoriginaldeclaredgates.
- [x] Complete currentgrid/audit/report, apply separatelyreclassified1–6/day results,
  inspect reportcharts/tables/links desktopmobile, update evidence and localcommit.
- [x] TDD `indicators.confirmed_tp2.funded_population(decisions, selected_ids,
  series,spec,cost,management,swap,*,hours,flat_hour)` integration: supportedTP2
  targetsfromexecutedentry, originalpermissions, chronologicaldelayedentries,
  declaredholdinglimit and noonflat. Reuse prepare/selection unchanged.
- [x] Add `scripts/run_confirmed_tp2_daytrade_search.py`: tenentries,3stops,
  3body,3windows,3hold,4routes=3,240; declaration beforeoutcomes; knownweekday/
  observeddaypermissions; allweekday00–16 denominator, exact costgate/stability.
  Keep full selectedcandidate trades, never deduplicate riskpaths by oldsignatures.
- [x] IndependentSol producerreview; tests/lint, then run declaredgrid and persist
  original/confirmation/execution/management decisions plus accountshortlists.
- [x] Audit actualresults, report latestconstraints and sessiondiagnostics without
  doublecounting overlapping sessions, robustchecks only on genuinepromisingpaths.

Review focus: no confirmationbody substitutedfororiginalbody; both clocks inside
entrywindow; cutoffhours affect actual funded episodes; only predeclared eligible
observeddates not outcome-based date exclusions; no peakDD acceptance regression.

3confirmedTP2integrationtests REDmissingmodule→GREEN; fullsuite242passed/Ruffclean.
ExistingSol pre-runreview noImportant/Critical; sourcehashchains/12,253annotations
andnew1293denominator checked. Gridstartedaftercommit97e4318; livesession64514,
latest1404/3240. Do not restart thisprocess. No fullgridoutcomeclaimyet.
Prepared `scripts/build_confirmed_tp2_report.py`, independentSol pre-outcome review
and `reports/nas100/confirmed-tp2-daytrade/independent_audit.py`; runonlyafterfinal
goal_review.json. Holding1/2/24h(flat12/16caps), nottheearlierinformal4hproposal.
Separatecap6independentauditPASS3,516configs/7,032accounts; originalsupportedreport
7tables/2charts numericanddesktop/mobilePASS. Originalsupportedgridindependent
auditsession49782 reached2184/2664, stillrunning, nofinalPASSclaimed.

Originalsupportedaudit nowfinalPASS all2664accounts/2,549,004executiondecisions/
2,545,748managementledgers/23,745trades; no collisions. Reportlinkupdated andbrowser
rechecked. Newgrid64514 continues2160/3240, finalartifacts pending; preparedbuilder
includesreadablefailurelabels, sessionoverlapandzerodays/maxdaily diagnostics.
The runstep above marksstart only; finalfullgridaccount/ledger verification remains
inlastuncheckedstep. No goalcompletionclaim.

Newgrid64514 completedexit0:3240configs/324immediatecontrols,2218frequencypassers,
14basicpassers,0full/stable,19shortlistaccounts/29030trades;higheststress2.96419Rmonth.
Reportgenerated andEdge1440/390PASS6tables2charts3240points,links/dashboard/noerrors;
SolreportnumericauditPASSpersisted. Singlewholegridauditsession47548 remainsrunning
(432/6480latestreviewermessage), nofinalPASSclaimed. Do notrestartthat audit.

Userasks listallrules andlet themadjustmethod/evaluation beforemoreexperiments.
`../2026-10-07-rules-for-user-review.md` distinguishes usergoals, actualtradingrules,
addedbasic/stability gates, simulatorassumptions andeditablefields. Twelveprevious
supportedTP2configs meetnumericalgoals butdata/financinguncertainty rejects them;
latestgrid0monthlypassersevenwithoutaddedstability. Optionaluserquestions pending
about advisory-onlystability andwhichmethodcomponent toadjust. No nextgridstarted;
existingreadonlyaudit continues. Goal remainsactive, notpaused/completed.

## Revised objectives and report clarification

The user now requires >6R/month, at least3trades/day, full-positionTP>=2R,
no partialTP, recentH1structure/M5entry and zone-basedM5stop. Fixed90%initial
equity floor and1%currentrisk retained. MeanR/quarter/year/bootstrap thresholds
become diagnostic. Frequency average-vs-each-day, net-vs-grossTP and BE predicates
await clarification. Draftspec: `../specs/2026-10-07-h1-structure-m5-zone-risk-design.md`.
No new grid or revised signal engine started pending those definitions.

Read-only screen of4,572previousconfigs:0above6R/month atbothcosts; sourcecapacity
and inputhashes independentlychecked bySol. These results do not validate the
new H1strategy. Producers/declarations/fills unchanged; wholegridaudit47548
continues underoriginaldeclaredgoals (latestreviewer3888/6480accounts).

Bothreportbuilders now explicitly markoldgoals and linktheread-onlyscreen.
Supportedreport includesmissing-tiercohort instead of silentlyshowingzeroA/S
rows alone: the directIFVGsource hasempty scores andnulltier/total for all12,253
signals. This is not evidence of zeroA/S opportunities undertheoriginalreducer.
Reportrebuilds/Ruff/Edge1440+390 passed; confirmedreportarithmeticaudit refreshed.
Supportedreportaudit refreshedPASS byexistingSol:17links/missing-tier1328certain
trades/43.0%wins/+0.142meanR verified. Confirmed13links withold-goalnotice PASS.
Holdingdiagnostic independentlychecked1331stressfills:469positivebelow2netR
withoutBEexit,0partialfills; newexitconstraints neednewengine,notlabelchanges.
Liveaudit47548 latest5400/6480accounts(25/30geometry), nofinding; stillpendingfinal.
No newtestgrid.

## Final confirmed TP2 audit

The single audit session47548 completedexit0 at2026-10-07T05:36:09.990557UTC.
Artifact `reports/nas100/confirmed-tp2-daytrade/independent_audit.json` PASS:
all3,240configs/6,480costaccounts;367,590confirmationdecisions,
5,671,704executiondecisions,5,670,036opportunitymanagementledgers and29,030
shortlisttrades. Twelve bounded confirmation-prefixcases supplement the earlier
causalengine checks; do not describe this as exhaustive prefixreconstruction.
3,213pairedfillsignatures remainnotfullfloatingpathidentity; no candidateaccount
was deduplicated. Original49sourcehashes unchanged; noImportant/Critical findings.

Oldgoalreviewexact:324immediatecontrols,2,218frequency passers,14basicpassers,
0combined/combinedstable,maximumstress2.964189495308126R/month. Causal/numerical
audit is complete; the usergoal remains unmet. The newH1/M5method hasnotrun.
No originalproducer/audit restarted and no additionalparametergrid started.
