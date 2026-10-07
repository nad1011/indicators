# Signal architecture research: opportunity frequency

Minimum3R net average/month,desired5R;1%cost-budgetedrisk,floatingDD≤10%.
User steering after declaration: intended for daytrade with1–2trades per market
day. Preserve this declared search and assess frequency in a separately declared
overlay: allobservedopen sessionsincludingzero-trade days;mean/day,zero-dayrate,
strictminimum/daydescriptiveonly. Userconfirmedaverage1–2/day;zero-dayacceptable.
Sparse profitablemethods cannot satisfy thegoal. NoGPT-6Astra forreviewagents.
Component selection improved to0.80R/month but only166trades/60months. Hypothesis:
smaller confirmed pivots and shorter sweep/MSS/IFVG lifetimes expose more timely
reversal opportunities, retaining the same base's causal sequence.

This bounded research driver changes StrategyConfig inputs, not production core.
Declare seven signal definitions: pivot_window1/2/3 crossed with default
(lookback72,MSS12,sequence30,zone30) and compact(lookback72,MSS6,sequence15,zone15),
plus pivot2/wide(lookback144,MSS24,sequence60,zone60). Other params unchanged,
threshold0;smtenabled original;version unchanged for exactdefaultIDcomparison.
Setup IDs are unique within each definition; label definition separately.

Five fixed component gates: empty,MSSfullbody,MSSfullbody+normalpenetration,
MSSfullbody+bodyrange,local+MSSfullbody. Fouruniverses:cashaligned,cashnotopposed,
extendedaligned,extendednotopposed. Stopsoriginal/sweep0.20ATR;policiesTP3BE/
TP5bar7;flat16NY. Seven×5×4×2×2=560configs. Bothcosts historicalspread and
stress+2spread/+1slippage/fill;same1position/fullrisklot/margin4%account engine.

Originalfiveyearcache verified. Regenerate allseven source definitions from the
same four M5/H1 streams and fullwarmup before research range. Originaldefault
FULLsetup snapshots must exactly equal original trustedcached family after
research bounds. Closed-bar prefix replay at2022-10-06T17:20Z must exactly match
the corresponding fullrun prefixes for everydefinition; record allsource IDs/
configs/snapshots andmissingevents. No calendarallowlist imported from future.

Declare andhash before replay. Preserve each configrow plus allhistoricalpasser
stability. Useraveragegoal uses60months/180R, separatefromold gates. Original
component study defaultgates must match itsaccounts. Frozenpromisingpaths only
receiveadditionalstress;no endless tuning toward a historicalwinner. Viewed
history,nounseenvalidation;no trades or Pinechanges;goalactiveuntil achieved.
