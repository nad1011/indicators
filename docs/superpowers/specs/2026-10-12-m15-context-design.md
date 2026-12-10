# M15 respected FVG context with M5 execution, fixed2.25R

Hypothesis: completed M15 respected FVG provides more intraday contexts than
H1, while retaining S04 M5 liquidity sweep and IFVG/OB confirmation quality.
This is a distinct timeframe study; repeated recent history is exploratory.

Aggregate exactly three contiguous M5 candles on UTC quarter-hour boundaries.
Open first, high max, low min, close third; incomplete/missing slots never emit.
Retain all three M5 open/close clocks as provenance. A real M15 type represents
15minutes; do not relabel M15 as H1 or modify domain.Candle/old engine.

Isolated context timeline: simple14priorTR ATR; every missing emitted M15 slot
clears ATR, active and pending (no inferred recurring calendar). Completed
three-bar ordinaryFVG gap>=tick and middle directionalbody>=.5ATR beforemiddle
qualifies. Pending expires after3hours, active after6hours from formation. First
later touch of near edge consumes pending; same-direction body and completed
close>=one tick beyond near edge activates. Close strictly beyond far edge
invalidates active and pending. New same-direction qualifiedFVG preservesactive
while pending; new opposite qualifiedFVG cancels active. Decisions/contexts use
M15 labels and exact known/formed clocks. No hindsight restoration or retries.

Use existing reviewed M5 IFVGscan, OBsource, previousNYdayliquidity, mergeIFVGpriority
and regionalize/widen. Adapter uses legacy `h1_structure` storage key required by
shared consumer, but context_kind/timeframe=M15 and `m15_fvg` make actual timeframe
explicit; no asserted H1respect. Direction/observed_at/structure_known_at fields
are generic causal clock values. M15sourcecontexts must be fresh on quarterhour
boundaries; underlying hourly freshness is weaker, so scanner adapter explicitly
nulls direction in bridge observations at every M5close when last M15observed
is older than current quarterhour start. Bridge observed_at is the current M5
decision observation, not a new M15 price close; last_m15_observed_at retains
the exact real M15 close. Both clocks and observation_kind are explicit.
M5 gap clears sources/ATR; no phantom M15 candles repair it.
Bridge also requires a real completed M15 observation at or after the latest
M5 gap opening before it can supply direction again, even inside a quarter.

Annotate each resulting source using reviewed new_zone_structure.annotate: both
IFVGgap extrema or original OBcandle extrema are true forming clocks; onefill
per region, liveoverlap eitherdirection blocked; consumedoverlap requiresboth
extrema afterpriorentry. R01M15onlyoriginalunionSL; R02fullsweeplegSL; R03R02cash
source/entry; R04R02completedH1EMA20slopeagrees. Optional H1filter recorded separately.
Every SL union is structural, outwardmax(tick,.25originalM5ATR). Fullsweep adds
every observed bar from sweepthroughconfirmation, with no claimed futurepivot.
Risk1% sizeslots, monthlyreset10000/floor9000/max6/margin4% remain. Fixedaccount
and liquidityBE unchanged: TP2.25 only, earnedpriorclose>1R plusknownprior6sweep/
rejectionreversebody>=.25originalATR, nextbareffect; no trailing/extensions/partials.

Fresh recentDBdiagnostic/native69hashchecks, preserve40M5/958H1qualityflags and
M15lineage triple provenance. Jan2025–Sep2026full21months, partialOctoberseparate,
basehistoricalspreadfloor1.52/financing, no stressprofitruns. ExactS04control,
source/account/quality audits and prefixchecks; no oldPine/database/accountchanges.
Rank unchangedprofit/netwins/consistency/near50entries/emptydaysgoals; failures
remain ineligible and gaplosses remain disclosed. No untouchedholdout or venueproof.
