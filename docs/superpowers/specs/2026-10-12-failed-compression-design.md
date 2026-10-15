# Failed compression break research, fixed TP

User explicitly continued research on2026-10-12. TP is permanently2.25R;
no alternative targets, extensions or partial profits. BE requires a sweep of
known liquidity and opposite rejection indicating return risk toward entry.
SL is outside observed protective structure;1%equity sizes lots only. Preserve
onefillperregion/newstructureafterexit, monthly10000reset,9000admissionfloor,
max6positions,4%margin,basecosts and all existing data-quality restrictions.
Earlier cap superseded by explicit continuation; old studies remain archived.

Previous C family provides actual evidence: expansion entries frequent but
negative expectancy. Hypothesis: first outside close that subsequently fails
and reclaims the known compression boundary identifies trapped expansion rather
than continuation. New causal source, not a reverse-trade of known C losers.

Before a candle opens freeze first qualifying prior6contiguousbarbox, width<=
2prior14simpleTR ATR, each reference nonzerowidth, positiveATR,14priorbars.
Decimalprices drive comparisons. Boundaries remain fixed for6attemptcandles:
formation throughformation+5inclusive. Formation+6 expires; no newbox onexpiry.
First completed close>=tick outside either boundary opens a failedbreak attempt;
no breakoutbody requirement and no hindsight outcome filtering. Two-sidedwick
penetration>=tick consumes ambiguousbox. The outsideclose must initially open
insidebox (inclusive), otherwise consumesbox; no gap-chasing. No samebarreclaim.

Within next1–3contiguouscompletedbars, first close>=tick back inside crossed
boundary consumesattempt. Require reversebody>=max(tick,0.5frozenATR), close in
outerquarter of completecandlerange, close no farther than oppositeboxboundary.
First weakreclaim/overshoot rejectedwithoutretry. Waitingcandles may extend
outsideextreme; entireleg remainsprotected. Timeout atbreakindex+4 consumes,
no replacement ontimeoutbar. First reclaim outsidecash/longonly/H1filter also
consumes. Cashclose does not erasebox/attempt. NativeM5gap clears source state
andATR, but never accountfilledregionledger. Afteranyterminalattempt/expiry,
nextbox'sall6referenceopensmustbestrictlyafterterminalclose. Eachboxoneattempt.

Fixedprofiles: K01bothdirections/allobservedweekdays/noH1;
K02K01cash09:30–16:00NY sourceandactualentry;
K03K01longonly; K04K01completedH1EMA20slopedirectionmatchesreversal.
K04consumesnonalignedreclaims. H1context lastobservedclose<=M5reclaimclose,
freshthroughcurrentclosedhour,100observedhourswarmup; use reviewedtrendtimeline.
EveryprofileTP2.25. No stop/body/timeout/range tuning on this dataset.

SL region includes all6referencecandles plus everybarthroughreclaim. Stop
outside directional fulllegextreme, buffermax(tick,0.25frozenATR),roundedoutward.
Structurebroken token is crossedboxboundary with earliestactualformingcandle
close; protected token entireleg oppositeextreme with earliestactualcandleclose.
Bothtokenclocks strictlyafterprioractualentry unlock consumedoverlap; live
overlap blockedbothdirections. Accountledger persistsafterexit/gaps/session,
resetsmonthlyas priorresearch. No claims of confirmedpivot or percent-basedSL.

Isolated fixed_structure_account derives reviewedcompressionaccount economics;
rulecontract becomes execution_rule. campaignFalse S04delegates exactoriginal.
CampaignTrue accepts onlytarget2.25,regionalstop,liquidityBE,supportnone,trailing
False,earnedthreshold1. New fixed_liquidity_management wraps reviewedmanager
with these immutable invariants. No targetchangeever. BE uses priorclose>1R
ANDcurrentknownprior6range swept>=tick, closebackinside,reversebody>=.25originATR.
Sweep alone/1Ralone/FVGtouchalone cannotarm. Atclosearm, effectiveonlynextbar;
BE pricefee-adjusted inclaccruedfinancing. Threshold does not predict future
return: rejection is a declared OHLCproxy for risk, not a certainty.
Keep openexitbookrows/intrabar-exitedmargin/allfees/financing/orderchronology.
TProundedoutwardfromactualexecutableentry>=2.25grossR;feesreducenetR.

RecentJan2025–Sep2026full21months,partialOctseparate,Dec2024warmup. Freshread-only
integritydiagnostic and69nativehashchecks beforeactualrun; freezeallmodules.
Preserve40M5/958H1flags andactualqualitylineage. Sameprovidersourcesnotindependent
markettruth, no2021–2022optimization/noholdout/noDBpatch/noorders/stressprofit.
ExactactualS04control. Independentprereview andactualsource/accountaudit before
qualification. Fulltests/browser/hashverification;allgoalsunchangedifnonequalify.
