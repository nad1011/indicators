# Conditional exits: selected R gain, account DD target remains unresolved

## User's quantified return requirement

After the declared search completed, the user clarified **minimum 3R net
average/month after costs, desired 5R/month**. Keep 1% cost-budgeted risk per
accepted trade and floating account DD ≤10%. Five years means minimum 180R,
desired 300R. Leading TP2 achieved **0.640981R/month**, trailing3 **0.627832R/month**;
both fail the return requirement. Prior historical/stability pass labels refer
only to the earlier declared gates and do not imply meeting this new criterion.

The independently audited paired diagnostic uses the same165stress entries and
compares with fixedTP5/sweep. TP2 changes16outcomes for +2.611019R; its block20
95% interval for incremental mean R/trade is [-0.007686,+0.045087], including0.
Incremental R in2022/2023/2026 is negative;2024/2025 positive (2021zero).
Trailing3 changes17outcomes for +1.822043R; its block20 interval also includes0,
[-0.000581,+0.023422]. These are post-selection, unadjusted diagnostics on viewed
history, not independent validation or future probabilities. The8,000 resampled
paired means preserve signed R chunks only and are **not account DD paths**.
Artifact: `paired_diagnostic.json`; script: `run_regime_paired_diagnostic.py`.

Goal active: steady substantial netR, accepted-trade1%cost-budgeted risk and
floatingaccountDD≤10%. Previousincrement was progress: entryconfirmation was
fullyaudited andcommitted `0e1c91a`;nonewentrypasser. This increment testsmanagement
choicefromknownentrycontext,notfutureprice/outcome-basedpolicyselection.

Report `reports/nas100/regime-management/report.html`;dashboard `regime-management`.
Frozen incumbent `10c8536cdd483d02ff72b961`,Pineandterminalexecutionunchanged.

## Declared routing architecture

15binaryconditions×30distinctorderedexitpolicypairs×2initialstops×2scores=1,800
conditionalconfigurations,plus24unconditionalcontrols. Features: signed12bar
displacement/signalATR (threshold−0.5/0/0.5/1/2), signed12bardisplacement/totalclose
travel(threshold0/0.2/0.4/0.6),TR12/TR72(threshold0.75/1/1.25),directionalinversion
body/signalATR(threshold0.25/0.5/1). Thresholds inclusive. Routeoncebeforeentry;
futurelabels/actualopeningOHLC/spread neverselectpolicy.

Sixpolicies TP2BE,TP3BE,TP4bar5,TP5bar7,TP5bar3,TP5bar7+stagnation12(min0.5R).
BEafterclosed+0.5R;trailingafterbestclosed+1R;bar3/5buffer0.1R,bar7buffer0.05R.
Managementarmsafterbarcloseforexecutionnextbar,stagnationatnextopening.
Originalstructuralorsweep0.20ATRstopfixedat originalsignal,score60/65excluding
SMTbonus,H1aligned,bothdirections,NYcash09:30–16,flat16NY,nextopenentry.
Full1%account risk beforelotrounddown,oneposition,margin4%. Historicalspreadand
stress2spreadpoints+1slippage/fill,currentswapproxy,commission0.

Snapshots need72closedtruerangeswithpreviousclose and13contiguousrecentcloses;
rejectunverifiedgapin72context. Verifiedclosuresmayremainoutside13recentcloses.
3,007features,221rejections(195recentgap,26unverifiedcontextgap). All221areoutside
eligiblecashscore60/65entrysets;conditionalfeatureavailabilitydoesnotchange
controluniverseinthisparticularprobe. Controlsomitfeatureavailabilitygate.

Originalalready-viewed2021-10-06T17:20Z–2026-10-06T17:20Zfiveyearcache unchanged:
SHA256 `f828075dbb66584aa793c00d805988ddef4fbb0c44e43c58182745f202ade484`.
Originalcoregeometry/RRrestrictionspersist;actualopeningRR≥1.2. Newsearch/validation
declarationscontainper-fileSHA256mapsplusaggregatehash,makinglatersourceadditions
unambiguouswithoutredoingcompletedexperiments.

## Complete search and fixed controls

714conditionalhistoricalpassers+9unconditionalpassers=723;allreceiveboth-cost
chronologicalstability.235conditionalstable+4unconditionalstable=239configurations
but198distinctpaired-costpaths.200unique shortlistedmethods,66,134unique
cost-specificactualtrades. Factorizedledgers:3,228signalrows,48,420routingdecisions,
6,624execution/deadlinedecisions. Lots/cost-budgets/selectedexitpolicyretained.
Do notsumreturnsorcountsacrossreplacementaccounts.

Independentsearchaudit reproduced3,007featurevectors/221rejections,3,007prefixonly
causalityprobes,48,420routingrows/6,624executionrows,all1,824accounts,all723stability,
200shortlist/66,134tradesincludingchosenpolicy andentrycontextexactly. Risk1%,equity,
nonoverlapcheckedtradebytrade. BothfixedTP5score65controls reproduce ALLprior
accountmetrics,notsignaturesalone. File/source/aggregatehashesmatch;no findings.

## Frozen seven-design comparison

Allsevenusecashscore65/H1. Fiveconditionaldesignsfrozenbeforefurtherstress:
highestR TP2BE orbar3versusbar7 routing whenvolatility≥1.25,eachwithoriginalor
sweepstop,pluslowerhistoricalDD/highR directional-efficiency0.4route.
Originaland sweepfixedTP5controlsretained. Nooutcome-policyreselections.

| Design | Stress trades | Net R | Floating DD | Doubleaddedfriction+delay R | Same DD |
| --- | ---: | ---: | ---: | ---: | ---: |
| Vol≥1.25 →TP2BE, elseTP5bar7; sweep |165|+38.458888|7.681486%|+24.042509|6.592253%|
| Vol≥1.25 →TP5bar3, elseTP5bar7; sweep |165|+37.669912|7.685333%|+15.861330|7.802674%|
| Vol≥1.25 →TP2BE, elseTP5bar7; original |165|+36.002395|6.663466%|+17.225442|8.149216%|
| Vol≥1.25 →TP5bar3, elseTP5bar7; original |165|+35.380859|6.297985%|+12.625643|8.918788%|
| Efficiency≥0.4 →TP5bar3, elseTP5bar7; original |165|+30.783775|6.063946%|+9.240668|9.166895%|
| FixedTP5bar7 original |165|+33.349572|6.280416%|+11.940840|9.312730%|
| FixedTP5bar7 sweep |165|+35.847869|7.693813%|+15.086263|8.137216%|

Leadingcandidate `1a441eec66fa6a0571c4359c`:stress+44.470687%cashreturn,
mean0.233084R,86.3014%positive20tradewindows,80%positiveactivequarters,
worst20−3.127094R,longestnegativestreak3;4negativeactivequartersremain.
Meanbootstrap95CI[0.07731592,0.39465484]unadjustedformultiplesearch;
2021/2026calendar-yearbinsarepartial.

Leadingconditionalandsweepfixedcontroltradeexactlythesame165setupIDs,noadditions/
omissions.98chooseTP2BE,67TP5bar7;16realizedRoutcomeschange,total+2.611019Rgain.
Winratedrops48.4848%→45.4545%,sonoevidencetierAimprovedwinprobability.
The gain is a selectedhistoricalmanagementeffect,notproofnewlargeedge.

## Friction, latency, neighboring thresholds

7designs×3costs×delay0/1=42scenarios,6,880uniqueactualtrades.
Context/score/session/initialstop/policy/targetfixedatthe originalsignalunder5min
extraexecutiondelay. Actualfills/RR/costbudget/deadlinesrecomputed. Doubleadded
frictionadds4spreadpoints+2slippage/filltohistoricalspread,notmultiplyingallspread.

TP2routingsfail160samplegateunderlatency:leading sweephistorical/stressdelay159,
doubledelay155;originalstop157/157/154respectively. GoodRthereisnotfullacceptance.
Tightertrailrouting retains≥160inallcost/delayscenarios. Priorcontrolsremainexact.
ChangingfillsandeligibilitycanimproveR/DDinsomedelayed/costscenarios;donotselect
onlythefavorablecostscenarioorconcludelatency/costarebeneficial.

Predeclaredvolatilitythresholdneighbors1.05/1.10/1.15/1.20/1.25/1.30/1.40/1.50,
leadingTP2/sweepdesign,24cost-specificneighborresults. All165stress trades;
R25.81101/28.77771/33.90064/37.81884/38.45889/38.45889/38.61731/38.39217,
DD7.68–7.70%. Nearby1.20–1.50isaretrospectiveplateau,notfreshvalidation.
No promotionof1.40merelyforhighestselectedR.

## Opportunity sequence stress

Fiveconditionaldesignsreceive10,000NEWindividualpathrecords,2,000/design,
block10,seed71026. Source166executableopportunities/design,0uncertain/financing.
RetainwithinblockNYdaygaps/clocks;fixedprices/exits,syntheticcalendar/edges.
Originaltwofixedcontrolsreuse4,000priorreviewedpathsONLYaftercanonicalFULL166
episodelistSHA256agreementagainstactualpriorconfigs;pathhashes/summaryretained.
Noadditionalcontrolbootstrapcountclaim. Universes/pathsnotusedforpairedinference.

| Design | DD95 | Paths above10% | Source |
| --- | ---: | ---: | --- |
| TP2 highvol/sweep |12.160846%|15.55%|New2,000|
| Bar3 highvol/sweep |11.793528%|13.50%|New2,000|
| TP2 highvol/original |12.704524%|20.75%|New2,000|
| Bar3 highvol/original |12.378715%|16.95%|New2,000|
| Bar3 efficiency0.4/original |12.572682%|18.30%|New2,000|
| Fixedoriginal |12.759831%|19.45%|Reused2,000|
| Fixedsweep |12.039933%|15.40%|Reused2,000|

Fractionsarehistoricalstressdiagnostics,notfutureaccountbreachprobabilities.
Independentvalidationaudit reproducedall42scenarios/6,880trades,24neighbors,
eachof10,000individualpathsandallquantilesexactly;25syntheticaccountchecks.
Twofullsourcefingerprints/4,000priorpathhashesandsummaryexact;per-file/aggregate/
features/sourcehashesverified.No findings.

Thehighvolbar3/sweepcandidate `2a0483fd5e4e719b4c242f53`isabetterfollowupresearch
challengerthanleadingTP2becauseitretainssamplesunderlatencyandhaslowertailDD,
butstillfailsDD95≤10%. Keepfrozenoriginaldemocomparator,noautomaticpromotion,
tier/Pine/orderchanges. Goalremainunfulfilled: selectedincrementalRgainalone
doesnotverifythefullriskcontractorindependentfutureedge.
