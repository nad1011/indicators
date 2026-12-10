# Entry confirmation: no new historical passer

Objective remains steady substantial netR,1%accepted-trade cost-budgeted account risk,
floating accountDD≤10%. Previous goal turn was progress: new causal entry state
machine, declared1,920grid and30frozen execution scenarios completed. Goal active.
Incumbent `10c8536cdd483d02ff72b961`, productionPine andterminal execution unchanged.

Report `reports/nas100/entry-confirmation/report.html`, dashboard `entry-confirmation`.

## Causal waiting rules

40entries×2stops×4scorethresholds×2NYwindows×3policies=1,920configurations.
Immediatebaseline;progress(closebeyondoriginalsignalclose by0/0.25/0.5/1ATR)
maxwait2/6/12;breakout(closebeyondoriginalinversionbarhigh/low by0/0.1/0.25ATR)
maxwait2/6/12;pullback(touchoriginalsignalclose minusdirectional0/0.1/0.25ATR,
then directionalclosebackbeyondoriginalprice)maxwait2/6/12;IFVGnear-edgereclaim
withsamebuffers,maxwait3/6/12. Stoporiginalstructure or sweep+0.20ATR frozen at
originalsignal;firstqualifyingclosearmsnextopenentry,targetrebasedfromnewclose.

Strictclosethresholds,inclusivetouch. Stop touched during waiting cancels before
samebarconfirmation. Any noncontiguousinterval cancels,includingknownmarketbreaks.
Signals are unfunded untilconfirmation;onefundedposition. This is pre-entry
permission,notlosing-open-tradecensorship. Score/H1/ATR remain originalsignal;
both originalsignalclock andconfirmeddecisionclock must liein selectedNYwindow.
Confirmedentriesstablesort byentrytime retainsoriginalsourceorder forties.

Scores0/55/60/65excludingSMTbonus,H1aligned,bothdirections,cash09:30–16or
extended06–16,TP3BE/TP4bar5/TP5bar7,flat16NY. Same1%lotbudgetbefore rounddown,
actualfillRR≥1.2;originalcoregeometry/RR restrictionspersistinsignaluniverse.
Originalfiveyearcache2021-10-06T17:20Z–2026-10-06T17:20Z,alreadyviewed;
SHA256 `f828075dbb66584aa793c00d805988ddef4fbb0c44e43c58182745f202ade484`.

## Complete search evidence

5historicalpassers,4provisionalstableconfigurations,ALLimmediateentrycontrols.
Noneofthe1,872waitingentryconfigs passes both-costhistoricalgates.9unique
shortlistmethods,2,604unique cost-specifictrades;3,228signalpermissions,
258,240confirmationdecisions,175,824execution/deadlinedecisions.

Confirmationreasons:6,456immediate,135,252closedconfirmation,92,630expiry,
19,814waitingstoptouchcancellation,4,088waitinggapcancellation. These repeat
eachsignalacross80stop/entrycombinations,not258,240independenttrades.
Immediateoriginalstructure andsweep0.20 exactlyreproduce allaccountmetrics and
signaturesofpriorcontrols. All5historicalpassers receivefullchronologicalstability.

| Family | Configs | Historical passers | Configs with≥160stress trades | HigheststressR |
| --- | ---: | ---: | ---: | ---: |
| Immediate |48|5|48|+35.847869|
| Progress |576|0|360|+22.042326|
| Breakout |432|0|315|+20.710365|
| Pullback |432|0|312|+23.667262|
| IFVG reclaim |432|0|216|+23.159415|

≥160countcolumnonlychecks samples,notreturns/DD. Manywaitingconfigshaveenough
tradesbutfailprofitability/DD. Fourhighestnewstressmethodsretainedwithfailure
reasons;threefrozenforfurtherdiagnosticstress,notpromotedbysamplegatebypass.

| Frozen design, score65/cash/H1/TP5 | Trades | Stress net R | FloatingDD | Win rate |
| --- | ---: | ---: | ---: | ---: |
| Immediate original stop |165|+33.349572|6.280416%|47.8788%|
| Immediate sweep0.20 |165|+35.847869|7.693813%|48.4848%|
| Pullback0.25wait12 original stop |112|+23.667262|6.632079%|45.5357%|
| Pullback0.10wait12 sweep0.20 |124|+23.666383|8.702728%|45.1613%|
| IFVG0wait12 sweep0.20 |103|+23.159415|6.798918%|43.6893%|

Pullback0.25mean0.211315R,73.1183%positiverolling20,52.6316%positiveactivequarters,
meanCI[−0.00234784,0.44122895];sample/quarter/meanCI fail.
Pullback0.10mean0.190858R,80%positivewindows,63.1579%positiveactivequarters,
meanCI[0.00379838,0.38238191];samplefails.
IFVG0mean0.224849R,72.6190%positivewindows,55.5556%positiveactivequarters,
meanCI[−0.01180194,0.47650633];sample/quarter/meanCI fail.
MeanCIsretrospectiveunadjustedformultiplesearch. Waitingwinsratesalsofallbelow
immediatecontrols;nobasisforproductiontierreplacementorclaimtierAimproved.

## Frozen execution/sequence diagnostics

5designs×3costs×delay0/1=30scenarios,3,998uniqueactualtrades. Underadditional5min
delay,confirmationselection/window/score/stop/TPremainfixed;actualfill,cost,
budget,deadlinerecomputed. Stressadds2spreadpoints+1slippage/fill;doubleadds4+2
tohistoricalspread,notmultiplyingallspread. Currenteconomics/margin4%/swap,
commission0 andOHLCspreadpastproxiesremainlimitations.

| New waitingdesign | Doubleaddedfriction R | DD | Doubleaddedfriction+delay1 R | DD |
| --- | ---: | ---: | ---: | ---: |
| Pullback0.25/original |+18.072058|8.650390%|+19.199079|7.102578%|
| Pullback0.10/sweep |+18.627188|7.170303%|+20.487505|6.708040%|
| IFVG0/sweep |+16.855981|8.952176%|+17.613449|5.864834%|

Betterresultsundersomefriction/delayscenariosreflectdifferentfillprices,
BE/trailingactivationandactualexecutionuniverse;notproofcosts/latencyarebeneficial.
Everynewmethodstillfails160samplesinallscenarios.

Threewaitingmethodsreceive6,000NEWindividualbootstraprecords,2,000/design,
block10,seed71026. RetainwithinblockNYdaygaps/clocks,originalprices/exits;
syntheticcalendarandblockedgeslimitation. Twoimmediatecontrolsreuse4,000prior
reviewedpathsONLYafterSHA256ofcanonicalFULLsourceepisodelists match prior
populations,includingSetup/prices/budgets/ddpairs/stopsupdates/financing.
PathfileSHA256andfullsourcefingerprintretained;noadditionalcontrolbootstrapclaimed.

| Method | Sourceopportunities | DD95 | Paths above10% | Evidence |
| --- | ---: | ---: | ---: | --- |
| Immediate original |166|12.759831%|19.45%|Prior2,000paths reused|
| Immediate sweep0.20 |166|12.039933%|15.40%|Prior2,000paths reused|
| Pullback0.25/original |113|11.873851%|14.15%|New2,000paths|
| Pullback0.10/sweep |125|13.339343%|24.80%|New2,000paths|
| IFVG0/sweep |103|11.161503%|9.90%|New2,000paths|

Allsourceepisodeszero uncertain/financing. Fractionsarehistoricalstressdiagnostics,
notfutureaccountviolationprobabilities. NewmethodsreducefrequencybutDD95still
exceeds10%;nofullgoalachievementorindependentvalidationclaim.

Independentsearchauditseparatelyrecreated258,240statemachinedecisions,
17,259prefix-onlycausalityprobes,175,824executiondecisions,ALL1,920accountconfigs,
allpasser/shortliststabilityand2,604tradesrisk/equity/nonoverlap exactly. No findings.

Independentvalidationaudit reproduced30scenarios/3,998unique trades,all6,000new
individualpaths andquantiles exactly;15syntheticaccountscheckedrisk1%/nonoverlap/
equityconservation. Both166-episodefullsourceSHA256 match,4,000reusedpathhashes/
summaries verified. Sourcehash provenance compared the source set present at
confirmationcompletion,excludinglaterunrelatedregime_management.py researchmodule.
No findings. Newresearchscriptsnowrecordper-file hashes to avoid ambiguity when
additional modules appear after a completedexperiment.

Verification:195tests passed11.20s,Ruff/diffclean. Desktop1440/mobile390 Edge smoke:
6tables,10traces,18links200,noJSerrors/pageoverflow,chart1120/362px matchescontainers.
Finalreportreviewmatchedall6tables/30scenario rows andallx/ydata of10traces;
README/docsselectionandfailureclaimsverified. Reclaimwordingclarified: closemust
exceedoriginalsignalprice,notmerelythelowerpullbacktouchthreshold. No remaining findings.

Keeporiginalimmediatecandidateasfrozendemocomparator. Entryconfirmationdidnot
justifyreplacingit. Nextprobe:causalcontext-conditionedmanagement,using entry-known
momentum/volatility to choose exitarchitecture ratherthanrepeatedlydiscarding
opportunities. Fullaccepted1%riskandthe10%DDrequirementremainunchanged.
