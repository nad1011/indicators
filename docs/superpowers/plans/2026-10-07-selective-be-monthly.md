# Selective BE monthly implementation plan

> Inline executing-plans; final independent requesting-code-review via
> GPT-6.1 Sol, never Astra. Existing autonomous research authorization applies.

**Goal:** Compare separate liquidity and strong-FVG BE triggers on actual
monthly accounts, retaining full original risk, profit, frequency and floor.

**Architecture:** Explicit account/manager forks in new files; archived earned
account/manager untouched. Two unchanged entry sources, regional M5 SL and
monthly report flow reused. No outcome-fitted tiers or removed losing months.

**Spec:** This bounded design under user permission to try risk-management
methods autonomously. No new orders, Pine edits, unrelated commits/push/merge.

Previous turn=verifiedprogress: pre-entrysweep36paths2196cycles143505entries,
487tests/all-quality/account/management/Sol/browser auditsPASS. Goal unmet,
no live job inherited. Bestnew P17 stressmean+.124042R,median−9.328804R,
19/59positive,38.59%days≥3,1floorcycle. P06 controlmean+.855995R,
median−9.438223R,12/59positive,40.58%days≥3,2floorcycles.

Descriptive acceptedtrade cohorts: P17 has750ordinaryBEexits mean−.00225R,
1972SL/643TP and6162flooradmissionrejects. These do not prove a counterfactual
account without/changeBE. Hypothesis: individualdefensiveevents may differ in
predictivevalue; ORBE may release validcontinuationtrades prematurely.
Compare two singletriggerpolicies without changingentry/equityrisk.
Alternative addingBEthresholds deferred to isolateeventtype; tighterentry
filters already hurtfrequency; relaxingfloor/risk conflictsuserconstraints.

## Rules and methods

- NYmonthlyreset$10000,floatingfloor$9000,risk1%actualentryequity forSL+fillfees,
  nofuturefinance reserve; regionalSL after6completedM5bars+.05originalATR.
- Net>6Rmonthly,stableprofits,nearlyeveryday≥3actualentries remain objectives.
 59complete/61cycles/1301observedweekdays retainzero/partial/2026/terminalopens.
- FullTP2.25Rgross, no partial/timeexit. OptionalTP4R aftercurrentcompleted
  supportclose>1R; optionalcontinuationzone trailing strictlylocks>2Rgross.
- BE modes either(control), liquidity, fvg_pullback. EveryBE requires separate
  earliercompletedexecutableclose strictly>1R. Selectedtrigger alone suffices.
  Exactpreviousgrossquotedboundary; currentobservedliquidity/FVGdefinitions
  unchanged, no BE based on threshold alone. Floor admission doesnotforceexit.
- Costfloor1.52pointsensitivity/stress+2spread+1adversefill; commission0/swap
  long3.575short3.438points/tripleFriday/margin4% remain unverifiedproxies.
  No lossclipping,actualgap/financing/spreadovershoots retained.

Configurations ordered entry source x BE mode x management:
1. body.5 (originaldirectionalbody≥.5ATRcontrol)
2. either6_strong (causalpivot ORsix-prior-range sweep≤6bars plusbody≥.5ATR)
For each: either/liquidity/fvg_pullback BE, and fixedTP2.25 /earnedbreakout4R /
earnedeithersupport4R+trailing. Total18methods36costpaths2196cycles.
C01–C03→P04–P06 and C10–C12→P16–P18 exact public/rawcontrols atbothcosts;
account/configIDs differ, unchangedparents/rawstate/publiceconomics identical.
Controls delegate originalearnedmanager directly without annotatedevidence.
Newmodes record selectedBEprofile ineventevidence andpublicnotes/rules.

## Implementation tasks and checks

- [x] REDtests on real completedOHLC: liquidity-only vsFVG-only eligibility,
      ORcontrols exact,earlierclose required(exact1Rdoesnotarm),longshort,
      fills/fees,ext/trailing independent,newzoneinventory/futureperturbation,
      actualaccount risk/entryallocation,newBEinvalidmode.
- [x] src/indicators/selective_be_management.py preservesoldmanagerexcept
      selectedBEpredicate; src/indicators/selective_be_account.py explicitfork
      preservingentrysizing/floor/chronology/targets/risk/financing/margin.
- [x] scripts/run_selective_be_monthly.py declare code/sourcehashes,single
      immutable run; evidenceperparent/source; mode-specificBEpublicnotes;
      alltrade/month/CSV/dailyzero/open2026/rawexports, no archivedmutation.
- [x] Fullsuite/scopedRuff thenlive runonce, protecthashes/norestartontimeout.
- [x] Author alltrade/month/risk/SL/TP/P&L/BE/extension/trailing/CSV/hashaudit
      including12controls; selectedBEmodechecks; everyqualitydecisionreused
      verifiedsamefrozenentrypredicates.
- [x] FreshSolcode/account/BEreview, explicit replayexclusions; browser
      desktopmobile/selectors/month/details/2026/openCSV/newrules.
- [x] Resultsdoc/simplemonthlytable andledger; goalactive unless original
      userprofit/frequency/floor/stability requirements genuinelyproved.

Reviewfocus: no globalmonkeypatching; exactbaselinecontrols,selectiveBE only,
samebarcannotarmearlier1Rflag, statezones retainedforBEwithoutTPextension,
shortquote/fees, publicnotes reflectsingletrigger, no statisticalgate.
