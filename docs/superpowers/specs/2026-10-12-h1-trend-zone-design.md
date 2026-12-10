# Completed H1 trend with original M5 sweep and IFVG/OB

Hypothesis: S04's M5 sweep and IFVG/OB confirmation can retain an edge with
completed H1 EMA trend direction instead of sparse respected H1 FVG context.
This changes the context architecture, not TP, risk or source confirmation.
The user has authorized continued research under the existing constraints.

Reuse observed H1 EMA20/50 timeline, minimum100 observed completed H1 bars.
Slope: close above EMA20 and EMA20 above prior EMA20 for BUY, mirrored SELL.
Dual additionally requires EMA20 above/below EMA50. Indicators recurse through
observed H1 closures exactly as the reviewed trend timeline; no inferred prices.
Only a completed hour known at or before current M5 close may contribute.
Its observed clock must be at least current UTC hour start and at least the
latest M5 gap open. A decision bridge may update observed_at to the M5 close,
but last_h1_observed_at explicitly retains the actual completed H1 clock.
structure_known_at means trend classification became known, not FVG respect.
Use context_kind=observed_h1_ema_trend, timeframe=H1; no false FVG claim.

Original M5 IFVG inversion and displaced OB retest sources still require a
known recent unambiguous liquidity sweep. Same original30zone/12sweep rules,
previous NY17 day extrema and IFVG priority. Regionalize/widen source union,
annotate real IFVG/OB forming extrema, optional full sweep-to-confirmation SL.
Campaign interval always equals final regional SL interval; consumed region
requires both forming extrema after previous actual fill, live overlap blocked.

Four predeclared profiles: D01slope+union, D02slope+fullsweep,
D03dual+fullsweep, D04slope+fullsweep+cash source and actual entry09:30–16NY.
TP always2.25R. Existing fixed account and liquidity manager remain unchanged:
prior executable completed close strictly>1R, known prior6liquidity tick sweep,
close back inside and opposite body>=.25originalATR; BE effective nextbar.
SL outside observed source union/fullleg plusmax(tick,.25originalATR).
Monthly10000reset,9000admissionfloor,risk1% sizeslots,max6,margin4%,basecosts.

Fresh read-only recentDB diagnostic, native69hash recheck, preserve40M5/958H1
flags. Jan2025–Sep2026full21months; partialOctober separate. Prefix exact,
originalS04 exact and independent actual source/account/lock/quality review.
No new stress runs; no oldPine/account/database changes. Repeated history
is exploratory with no untouched holdout or independent venue truth. Success
retains requested profit/netwins/consistency/near50entry/emptyday objectives.
