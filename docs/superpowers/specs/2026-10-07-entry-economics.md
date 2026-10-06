# Entry-known friction and volatility gate

Intent unchanged: improve base-derived strategy to steady substantial netR at
1%accepted risk and account floatingDD≤10%. Prior clock/lifespan winner failed
full5yearDD. Hypothesis: costs relative to signed opening-bid→stop distance and
stop relative to ATR distinguish setups whose move can pay execution friction.

Use contiguous next-opening bid, prior completed M5spread, setupATR and72closed
bar true-range12/72ratio. Estimated roundtrip friction equals laggedspread×point
+2pricepoints addedspread+2×1pointslippage+0commission, divided by signed initial
bid-stop distance. Gate does not receive actual opening-bar spread/high/low/close,
future outcomes or account episode fields. Negative signed distance is invalid.
Featureavailability at opening cannot depend on later labels. Realized simulation
cost uses actual opening-bar spreadproxy and conservativefillcost separately.

Filters minriskATR None/.5/1,maxriskATR None/2.5/5,maxestimatedfrictionR None/.05/.1/.15,
minimumTRratio None/.75/1.25 =108gates.4scorefilters0/55/60/65(noSMTbonus),H1aligned,
cash09:30–16/extended06–16NY,3exitpolicies TP3BE/TP4bar5/TP5bar7flat16NY,hold24h
ceiling (intraday max10h);108×4×2×3=2,592configs. Include6unfiltered sourcecontrols
score0/55/65cashH1 forTP3BE/TP5bar7 plus frozen incumbent. Full5year2021-10-06→
2026-10-06,already-vieweddata; no untouchedvalidation claim or Pine modification.

Keep positiveR/cash,≥160trades,floatingDD≤10%,initialloss≤10%,zero uncertain
exposure/reservebreaches. Stability from existing5yeargate mean≥.15R,positive
median20,≥60%positive rolling20/activequarters,≥4positivecalendar-yearbins,
bootstrapmeanCI lower>0. Export every feature/missingfeature,gatepermissions,
score/sessionIDs,configscoreboard with reasons,allpassersstability,shortlisttrades.

Freeze promising designs then punish doubled addedfriction,oneM5delay and full
opportunity-block DD paths; neighborhood checks retained. No reducedrisk,DDreset,
outcomecensoring or protection guarantee. Goal remains active until achieved.
