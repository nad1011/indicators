# Local trend pullback, fixed TP research

User continuation permits a distinct local trend architecture after failed
compression reversal (allKnegative). Hypothesis: first recovery from the known
M5EMA20 in established EMA20/50trend enters continuation without delayed H1
pivot confirmation. No promise of edge; all fixed requirements remain binding.

Prior M5EMA20/50, at least100contiguousobservations, prior14simpleTR ATR and
last6completedcandles frozen before first touch. Long: priorclose>EMA20>EMA50,
EMA20 rising; shortmirror. First low<=EMA20 (long) or high>=EMA20 (short) starts
onepullback; earliest formationreference begins strictlyafterlastterminalclock.
Current prices never enter own reference. On next1–3completedcontiguousbars,
firstclose pastpreviouscandleextreme>=tick in trenddirection consumes attempt.
Require close>=frozenEMA20+tick(long;mirror), directionalbody>=.5frozenATR and
outerquarterclose. Samebarentry forbidden. Weakfirstconfirmation consumed;
no retry. Close throughfrozenEMA50 invalidatesbeforeconfirmation; timeout on
fourthlaterbar. No replacementonterminalbar. Nativegap resetsEMAs/ATR/warmup/
pending; actual accountregionlocks persist. Cashclose alone never clearsattempt.

Fullstopregion includeslast6referencecandles and allpullback-throughrecovery
candles. Beyondcompleteadverseextreme withmax(tick,.25frozenATR),outwardrounded.
Structurebroken tokenactualearliestprior6trendextremeformingclose, protected
actualearliestfulllegadverseextremeformingclose. Both mustfollowprioractualfill
for overlappingconsumedregion; liveoverlapblockedbothdirections. Known prices
are observedextrema, not confirmedpivots. Evidenceuniquepertouch; monthlyledger.

U01bothdirections/noH1;U02cash09:30–16:00NYsourceandentry;U03longonly;
U04samecompletedH1EMA20slopefilterasK04. Firstconfirmation outsidecash,wrongside,
unalignedH1 consumes. FreezeM5references regardlessoflaterEMAchanges. All2.25R;
no targetparameter. Reusefixed_structure_account unchanged (execution_rule).
BE liquiditysweep/confirmedreversebodyonlywithprior>1R; no extension/trailing/
partialexits.1%equityrisk,10000monthlyreset,9000flooradmission,max6positions,
4%margin,basehistoricalspreadfloor1.52,financing,quotes/stop-firstOHLCchronology.

Freshreadonlyinput/native69hashchecks, allsources/module snapshots andprefix
source/decisionchecks; reproduceoriginalS04exactly. Recent21fullmonths/partialOct
separate,40M5/958H1quality flags/exposure preserved. Reusedhistorynotuntouched
holdout; sameproviderresolutionnotindependenttruth. No2021–2022data/DBpatch/
stress/orders. Independentpre-runandactualaudit beforepromotion;allcriteria
unchanged. Tests validateimplementationonly, never guaranteeedge.
