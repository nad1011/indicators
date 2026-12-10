# Confirmed midpoint zone retest, fixed2.25R

Hypothesis: after a liquidity sweep and M5 IFVG/OB signal, waiting for the
first midpoint retest and a completed rejection can improve entry location
and outcome quality compared with immediate market entry. Prior open-M1
midpoint studies lacked this completed rejection; they are not reused as results.

Parents: original S04 under completed respected H1 FVG, or reviewed H1 EMA20
slope M5 source adapter. Every parent retains actual known liquidity sweep,
IFVG/OB geometry and both forming clocks. Regionalize/widen/annotate and add
entire sweep-to-parent-confirmation region. Parent confirmation close is a
reference price, never a fill. Freeze zone midpoint and original14M5ATR.

For each parent, inspect only next1–6 continuous M5 bars, never samebar.
Cancel pending on a real M5 gap, loss of completed fresh same-direction H1
context, expiry aftersix bars, or adverse price reaching its original outward
buffered regional stop. Postgap H1 observations must be at or after gapopen;
actual H1 known/observed clock must be at least currentUTC hour start. FVG
context age<=24h; H1trend100hourwarmup. This state is directional context,
not an entry fill or an extra structure token.

The first later candle whose adverse extreme reaches zone midpoint consumes
the attempt. Weak first touch cannot retry. Qualification: matching body>0,
close at least one tick back beyond midpoint, close at least one tick better
than parent reference close. Cash profile requires touch candle open inside
NY09:30–16 and actual nextopen in that window independently. New entry source
is known only at this completed rejection close; actual fill nextcontinuousopen.
Executable next-open price, including entryspread/slippage, must also remain
at least one tick better than parentreference; reject a gap that erases it.

SL regional union adds every observed bar from parent signal through rejection,
including adverse wick, then outwardmax(tick,.25originalATR). Stop never tightens
from parent full sweep region. Risk1% sizeslots, not distance. Original IFVG/OB
forming tokens and evidenceID remain; retest candles are not falsely new source
extrema. Campaign interval equals final risk interval. IFVG priority at same
direction/close, onefill per full region; consumed overlap needs both original
source extrema after previous actualfill. Live overlap blocked bothdirections.

Four predeclared profiles: G01S04FVGcontext/fullSL/retest; G02H1EMA20slope/fullSL/
retest; G03G02cashsource/entry; G04G02IFVGonly. No alternateTP. Fixedaccount,
liquidityBE unchanged: prior completed executableclose>1R plus known6liquidity
sweep/rejection oppositebody>=.25ATR, nextbareffect, no trailing/extensions/
partials/timeexit. Monthly10000reset,9000admissionfloor,risk1%,max6,margin4%.
Base costs/historicalspreadfloor1.52/financing only, no stressprofitruns.
Isolated confirmed_retest_account copies the fixedaccount and adds only the
executable price-improvement admission at initialize. S04 control has no retest
evidence and uses the unchanged control path; oldengine files remain byteexact.

FreshrecentDBdiagnostic/native69hashcheck; preserve40M5/958H1flags and recursive
H1lineage. Jan2025–Sep2026full21months; partialOctoberseparate. ExactS04control,
prefixchecks, immutableimplementation/source/accountstreams and independent
actualaudit. No originalPine/account/database mutation. Reusedhistory exploratory,
notuntouchedholdout/independentmarkettruth. Keep allrequestedperformance goals.
