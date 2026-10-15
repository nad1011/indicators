# Direct completed M15 FVG first respect — research only

Hypothesis: entry after the first completed rejection of a displacement-created
M15 fair-value gap can capture continuation without the additional M5 sweep and
IFVG/OB bottleneck. R used M15 respect as context for separate M5 signals; AJ
trades that respect directly. AH/AI pivot-break studies use different geometry.
Alternatives are further filtering the failed M15 break or loosening M5 source
rules; choose this missing direct control instead of tuning observed losses.
Continuous research authorization covers isolated implementation and evaluation.

Reuse immutable reviewed m15_fvg_context aggregate/timeline: actual three
contiguous M5 candles per UTC quarter, prior14 M15 TR displacement middle body
>=.5ATR, three-bar gap>=tick; only the first later M15 near-edge touch can respect
with directional body>0 and close>=tick beyond near edge. Far-edge closing break,
three-hour pending expiry, missing M15 slots or newer pending FVG cancel under
the original FSM. A wick can penetrate the gap but is included in full SL leg.
Do not infer unavailable prices or refresh formation after rejection.

Source exists only at actual first_touch_respected decision close, not on every
subsequent active-context observation. Respect is a completed M15 observation;
this is explicitly not first M5 touch or an intrabar fill. Freeze prior14 simple
M5 TR excluding the final M5 candle of original FVG formation. Warmup refusal
consumes formation. Each physical formation offered once including filters or
account refusal. Decisions may evaluate original respect before a different
new FVG at the same M15 close because that is the frozen context ordering.

AJ01 direct respect; AJ02 exactly one later contiguous M5 hold: directional
body>0, close>=tick beyond original near edge, no intrabar penetration>=tick
beyond the original respect adverse extreme (exact touch allowed). Failed hold
consumes, no retry. New respect may arm after an older hold is processed at
the same close. AJ03 direct respect with completed H1 EMA20 slope in source
direction,100 observed hours/currentUTC hour/latestM5gap. AJ04 direct respect
with respect M15 opening inside09:30<=NY<16 and next actual entry open independently
inside cash. H1/cash evaluated only at final source close; for AJ02 there are no
extra H1/cash requirements. Entry at next continuous executable M5 open.

Full SL union includes all three original forming M15 candles and EVERY actual
M5 candle from older formation M15 open through final respect/hold close, plus
both original gap prices. Use original M5 ATR buffer max(tick,.25ATR), outward
tick rounding. This includes the displacement origin and all intervening wicks,
not a percentage stop or a near-edge-only stop. Original two physical gap extrema
are tokens: earliest actual M5 bar attaining older high/newest low for long;
older low/newest high for short. formed_at is those M5 close clocks, known_at is
their M15 bar close; no claim they are confirmed pivots. Legacy m5_structure key
is ledger storage; event timeframe=M15 and kind=first_respected_m15_fvg explicit.
One fill/full risk union, overlapping reentry needs BOTH original forming extrema
after prior actual fill; live overlap blocked both directions. Never use hold
or respect time to freshen tokens. Original FVG ID is campaign evidence.

TP permanently2.25R; no partial/extension/trailing/time exit. Fixed BE requires
separate earlier executable completed close>1R and known six-bar liquidity
sweep/rejection opposite body>=.25originalATR, next open effect, stop behind quote.
Monthly10000 reset/9000 admissionfloor/risk1% lot sizing/max6/margin4%; base
historicalspreadfloor1.52/fill costs/financing. Old Pine/S04/account/BE/DB unchanged.
No stress runs, criterion relaxation or per-outcome threshold selection.

Recent checked database only; fresh exact-window integrity diagnostic/native69
hashes before accounts. Keep40M5/958H1 flags/recursive lineage,Dec2024warmup,
Jan2025–Sep2026full21months/partialOctoberseparate. Same-provider resolution
consistency is not independent truth; reused history has no untouched holdout.
TDD mirrored gap/firsttouch/weakconsumption/priorATR/fullleg/token/hold/gap/H1cash/
prefix. Freeze raw quarters/FVG FSM/sourcejournals/spec/implementation. Independent
source/runner pre-run review and actual88cycles once/exactS04. Independently
reconstruct raw FVG FSM/source objects/ATR/tokens/fullleg and all paths/BE/risk/
regional/floor/margin/quality/export/hash; primaryaudit rerun before publication.
Goal: preserve S04 profit/wins, improve consistency/near50entries/fewer emptydays.
