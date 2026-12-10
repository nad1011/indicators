# Stop geometry: sweep0.20 diagnostic raises R but leaves DD contract open

User contract: accepted-trade1%cost-budgeted risk, floating accountDD≤10%, steady substantial netR. Goal remains active. Frozen incumbent `10c8536cdd483d02ff72b961`, Pine and execution stay unchanged.

Report `reports/nas100/stop-architecture/report.html`; dashboard run `stop-architecture`.

## Declared original grid

28initial-stop definitions×4scores×2NYwindows×3management policies=672configurations. Structuraldistance×0.75/1/1.25/1.5/2; ATRdistance×0.5/0.75/1/1.5/2/3; IFVGfaredge and swept-candle extreme each plus directionalATRbuffer0/0.1/0.25/0.5; rolling3/6/12completed-bar extreme withbuffer0/0.1/0.25.

All stops and targets use signal close and completed context, independent of every opening/future OHLC field. Outward tick rounding; signed risk must be positive. Swept candle must be known at signal, zone must exist, rolling/sweep required contexts reject unresolved gaps. Rejection reasons remain in ledgers. Actual opening fills and their spread must still meetRR≥1.2. The original core signal universe already rejected some setups for originalgeometry/RR; this probe does not resurrect them.

Scores0/55/60/65 with noSMTbonus,H1aligned,bothdirections;NYcash09:30–16/extended06–16;TP3BE/TP4bar5/TP5bar7,flat16NY. Keeponeposition and1%risk budget before lotrounddown; wider stop reduces volume, not account risk. Previously viewed five-year cache,2021-10-06T17:20Z through2026-10-06T17:20Z; unchangedSHA256 `f828075dbb66584aa793c00d805988ddef4fbb0c44e43c58182745f202ade484`.

17historical passers, all checked for both-cost chronological stability;5provisionalstable configurations. These include2management policies with originalstop and3sweep definitions, not5new validated strategies. ATR contributes2historical passers but no stable passer; zone/rolling families yield no historical passer. Eight unique shortlisted candidates,2,646unique cost-specific trade rows;3,228signal decisions,90,384stop decisions and110,376execution decisions. All90,384stop permissions are allowed in this particular dataset; invalid/missing/gap behavior is covered by tests. Requiredwindow and actualfill checks remain causal.

Originalstop×1,cash65/H1/TP5 control exactly reproduces incumbent signatures and everyaccountmetric in both costs. Independent review found duplicate control initially included three times in shortlist artifacts; unconditional candidate-ID dedup fixed it and fullsearch rerun. Final8candidates/2,646tradeIDs unique;control appears once with330both-cost rows. No unresolved findings.

## Original frozen four-design stress

| Stop, TP5/cash65/H1 | Stress trades | Net R | Floating DD | Double added friction +delay1 R | Same DD |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original structural |165|+33.349572|6.280416%|+11.940840|9.312730%|
| Sweep +0.10ATR |165|+32.263707|7.747612%|+11.604368|8.864818%|
| Sweep +0.25ATR |165|+31.517682|9.038021%|+14.044688|9.687517%|
| Sweep +0ATR |165|+28.311099|7.551187%|+5.451858|8.615470%|

Fourdesigns×threecosts×delay0/1=24scenarios,3,956unique trade rows. Gate/window/score/stop/TP stay fixed at originaldecision underdelay; actualexecution moves5minutes withcost/risk/deadline recomputed. Stressadds2points spread+1slippage/fill;doubleadds4+2 tohistoricalspread, notmultiplyingallspread. Commission0/currenteconomics/margin4%/swap are past-condition proxies.

Allhistoricalspreads/stress/doublecostscenarios remain positive with enoughtrades and historicalDD≤10%; this does not establish sequencing robustness. Source166opportunities/design,zero uncertain/financing.2,000circular-block paths/design,block10,seed71026;preservewithinblockNYdaygaps+clocks,sourceprices/exits fixed,edgesmayadddays. Calendar/opportunityarrival hypothetical; notfuturebreachprobability.

| Original designs | DD95 | Stress paths above10% |
| --- | ---: | ---: |
| Original structural |12.759831%|19.45%|
| Sweep +0.10ATR |13.328312%|23.75%|
| Sweep +0.25ATR |13.521377%|25.20%|
| Sweep +0ATR |13.399923%|24.90%|

Baseline bootstrap dict exactly reproduces prior economics baseline. Independent audit recreated all672configs,90,384stoppermissions,110,376executiondecisions,17passerstability,24scenarios/3,956trades,27buffer-neighborresults and all8,000individualpathrecords andquantiles withmaxerror0. Risk/equity/nonoverlap,NYclocks/gaps and20detailedsyntheticaccounts checked. No remaining findings.

## Post-neighborhood followup: buffer0.20ATR

Nine predeclared buffers0/0.05/0.075/0.1/0.15/0.2/0.25/0.3/0.5 each replayed inthreecosts, originalentry/management. Stress countsall165.0.20gives highest neighboringR(+35.847869R) whilehistoricalDD7.693813% exceeds original6.280416%. Selecting it after viewing these outcomes adds selectionbias; explicitly mark followup as post-selection diagnostic, not independent validation. Freeze onlythisdesign before furthercost/delay/sequence replay.

| Sweep0.20 scenario | Trades | Net R | Floating DD |
| --- | ---: | ---: | ---: |
| Historicalspread |165|+48.500041|6.297085%|
| Historicalspread,delay1 |164|+42.491347|6.904564%|
| Stress |165|+35.847869|7.693813%|
| Stress,delay1 |165|+24.430641|7.295595%|
| Double stress |166|+14.341806|8.656660%|
| Double stress,delay1 |165|+15.086263|8.137216%|

Sixadditional scenarios,990unique trades and2,000individualbootstrap paths.166sourceopportunities,zero uncertain/financing;DD95=12.039933%,15.40%pathsabove10%,median165trades. Betterthanbaselinebootstrap,butstillfailsDD10%tailtarget. Do not claim that anyofthese percentages predict a futurebreach. Neighbor improvement is selected on vieweddata.

Followup self-contained stop_rule/stop_id now both encode buffer0.20; review caught a stale inherited stop_id0.10, corrected before final rerun. Computed outcomes were unaffected; final candidate/trade IDs and implementation hash regenerated.

Final followup candidate `5d73a94851b4f740e521b985`. Independent numerical review reproduced all6scenarios/990trades and2,000individualpaths/quantiles exactly; finalmetadatafix and regeneratedartifact hashes/IDs verified. No remaining findings.

Sweep0.20 stress accountreturn+40.802354%,mean0.217260R,84.2466%positive rolling20windows,80%positiveactivequarters,worst20−3.204291R,longestnegative streak3. MeanRbootstrap95CI[0.06273365,0.38279526] is unadjusted for search;fournegative activequarters remain.2021and2026arepartialyears. These historicalstability improvements do not solve tailDD or independentvalidation.

The originalstop remains the frozen demo comparator. Sweep0.20 and volatility0.75 are research challengers with modestselected historical improvements; neither establishes the complete usercontract. Next meaningful architecture probe is entry timing/confirmation or pullback fill conditions that change opportunities while preserving the base sequence and fullrisk. Avoid endless reward-only parameter optimization, retrospective tier promotion or DD protection through halting forever.

Verification:189tests passed in9.76s; Ruff/diffchecks clean. HeadlessEdge desktop1440/mobile390 has6tables,10traces,20links200,zeroJSerrors/pageoverflow;chart1120/362px matchescontainer at both widths. Final independent QA cross-checked all6tables including30cost/delayrows,5bootstraprows,all5stress-onlychart populations,README and acceptance numeric/selection claims without remaining findings.
