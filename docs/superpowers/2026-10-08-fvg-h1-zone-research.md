# Ordinary FVG at H1 discount versus continuation zone

Active trader objective unchanged: better netwinrate and reasonablyconsistent
positive monthlyprofits,>6accountR/month,near-daily>=3actualentries,risk1%,
monthlyreset$10000/floatingfloor$9000,fullTP>2Rgross,nopartial/timeexit.
Author continues approved research inline; neverAstra/no live/Pine/push/merge.

Motivation: read-only executed FVG H1location diagnostic has39830rows/698cohorts.
F01 six-hour location.75–1 base closedtrade mean+.062R2025/+.082R2026,
but stress−.020R/+.010R. Classical discount cohorts do not remainpositive
acrossyears/costs. These are exploratory executedcohorts,notcounterfactual
accountprofits, independentholdout, causalclaims, orparameteroptimization.

Test two broad geometricallydefined halves, not the inspected bestnarrowbin:
discount0–.5 and continuation.5–1 of directional sixcompletedH1 range.
Halfboundary.5 qualifiesboth so differencesnearboundary are not roundingartifacts.
Only sixH1lookback; no tuned.75threshold, year/session filters ordynamicselector.
This is a contextfilter over reviewed8ordinaryFVGstreams,not newcanonicalICT.
Conceptual reference is existingFXOpenFVG archive, not a profitabilityclaim.

At completedreclaim signalclose, inspect last6completedH1bars; context mustmatch
the signal's actualH1context andcurrenthour, structureage0–24h; latestH1close
equalscontext observed_at. Oldest H1openage<=24h, nonzero range, preserve observed
closures. No inference from formingH1bar or missinghours. Use reclaimclose bid,
not unknown nextopen price; actualentry may differ and remains reported.
Directional location (bid−low)/span long,(high−bid)/span short. Require inside
[0,.5] discount or[.5,1] continuation inclusively, Decimalexact. Outsideboth
or missing/stale/flat references produce recorded rejections. No chosenwinloss.

Keep each parent frozenformation/sweep/reclaim/wholeobservedSL region/ATR,
FVGdefinition/body/expiry/H1models/sweepadvisoryrequired/depth unchanged.
New childID includes parent/rule; physicalpriority stays frozen parentpriority
and excludesfilter/TP/cost/outcome. Do notsumprofilesor fabricate frequency.
Record originalparent and priorphysicalparent IDs. Qualityexposure adds reference
H1range clocks without dropping any998flags/flaggedtrades.

Sourcefirst:16streams=8reviewedparents×2halves,allfieldprefixesat2025-07-01/
2026-05-01, everyselection/rejection/unchangedgeometry/quality anduniqueclock
weekdayfrequency. Independentdiagnostic/source review beforemoney.
If capacity warrants,16profiles32costpaths704monthlycycles,fullTP2.25fixed,
noextension; exactsame recentengine max3/control, BE separateearlierquotedclose
>1R thenliquidityrejection. No partial/trailing/timeexit/fakemonthclose/carry.
Same modeledfees/rounddownlots/gaps/swap/margin andfloor chronology. Controls
reuse immutable prioraccountoutcomes; no controlprimary rerun needed.

Warmup2024-12/account2025-01-01T05:00Z–2026-10-06T17:20Z; keep21fullmonths+
partialOctober/all2026/zeros/opens/overshoots/floorfailures. RecentM1consistency
sameprovider/998qualityflags,notmarkettruth. Fresh historydiagnosticno repeated
signature,notclean certificate. Historicalcost/slippage stillproxies. Reused
researchhistory, noout-of-sampleclaims despitechronological split reporting.
Full pertradeandmonthlyUSDreport, mean/median/year/positive/frequency/floor;
softwarePASS isnotgoalcompletion, no sparse orleastlosingrecommendation.
