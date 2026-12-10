# Independent trend-value pullback pre-run review

Reviewed new trend_value_pullback.py and tests/test_trend_value_pullback.py
against the frozen design and implementation plan on 2026-10-12. Fixed account
and liquidity manager remain the previously audited components. No batch or
orders were run by this reviewer; no source or original evidence was changed.

## Critical / Important

No behavior finding identified. Source and runner are ready for the declared
batch, followed by the required independent actual-evidence audit.

## Minor verification findings — resolved

Nine focused tests pass. Ruff found one I001 import-order failure at
tests/test_trend_value_pullback.py:92; production source passed lint.
The plan explicitly names expiry/fresh-reference testing, but the initial nine
tests omit these boundaries. Add a meaningful persistent regression for
third-later-bar acceptance, fourth-later-bar expiry, no replacement on the
terminal candle, and strictly fresh six-reference opens after termination.

Coordinator added the persistent boundary regression. Independent reinspection
and rerun confirmed **10 tests passed** and scoped source/test/runner Ruff
**All checks passed**. Initial lint failure and coverage omission are resolved.

Independent temporary fixture checks already verified third-bar acceptance,
fourth-bar expiry, no terminal-bar replacement, and fresh-reference clocks.
The added persistent regression now covers these planned boundaries.

## Findings

EMA20/50 and previous EMA20 slope are taken from completed prior candles;
current close updates internal EMA state only for later candles. Warmup requires
100 contiguous prior M5 observations and gap reset clears EMA, ATR and pending
state. ATR uses the fourteen prior completed true ranges. Touch evidence freezes
prior EMAs, prior six reference candles, earliest trend-extreme clock and ATR.
The initial touch itself invalidates if its close crosses frozen EMA50.

Recovery is unavailable on the touch candle. The first directional close past
the immediately previous candle extreme consumes the attempt, even when its
body/location/EMA reclaim or profile filters fail. Frozen slow-EMA invalidation
precedes confirmation. Cash close alone leaves pending state intact; filters
apply to the first recovery and actual cash entry is independently checked by
the fixed account. U04 rejects future or stale completed H1 context supplied
by the reviewed 100-observed-hour timeline.

Full-leg region includes six prior references plus touch through recovery.
Outward stop buffer uses max(tick, .25 frozen ATR). Stable chronological min/max
select earliest actual extrema ties. The field named broken is the prior-six
trend-extreme structure token, not a assertion that recovery broke this price;
the recovery trigger is the previous candle extreme. Both forming clocks must
follow the earlier actual fill to unlock an overlapping consumed region.

Source exposes only fixed 2.25R profiles and execution_rule matches the audited
fixed account contract. The reused account guards reject target extensions,
trailing, FVG-only BE, and alternative targets. No new target tuning or old
module mutation is involved. Implementation tests do not establish profitability.
Runner declares precisely U01–U04 at immutable 2.25R, preserves explicit S04
configuration, records fresh integrity/native hashes, freezes source modules,
and performs source/decision prefix checks before actual accounts.
Actual source/account reconstruction, S04 exactness, quality exposure and final
frozen hashes remain required before any candidate qualification.

Continued research is already authorized. All original performance criteria,
fixed TP and data restrictions remain binding.
