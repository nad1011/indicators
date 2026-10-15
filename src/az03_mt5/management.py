"""Closed-bar liquidity BE, preserving prior-close >1R admission."""

from decimal import Decimal

from indicators.h1_m5_management import rounded


def be_stop(
    bars, entry, initial_sl, active_sl, atr, earned, side, tick, fee_points, closing_spread=0
):
    sign = 1 if side == "long" else -1
    if not bars:
        return None, earned
    current = bars[-1]
    prior = bars[-7:-1]
    quote = Decimal(str(current.close)) + (Decimal(str(closing_spread)) if sign == -1 else 0)
    updated = (
        earned
        or sign
        * (quote - Decimal(str(entry)))
        / abs(Decimal(str(entry)) - Decimal(str(initial_sl)))
        > 1
    )
    if (
        not earned
        or len(prior) != 6
        or any(a.close_time != b.open_time for a, b in zip(bars[-7:], bars[-6:], strict=False))
    ):
        return None, updated
    level = max(b.high for b in prior) if sign == 1 else min(b.low for b in prior)
    extreme = current.high if sign == 1 else current.low
    swept = sign * (Decimal(str(extreme)) - Decimal(str(level))) >= Decimal(str(tick))
    rejected = (
        sign * (current.close - level) < 0 and sign * (current.close - current.open) <= -0.25 * atr
    )
    proposed = rounded(entry + sign * fee_points, tick, sign == 1)
    if (
        swept
        and rejected
        and sign * (proposed - active_sl) > 0
        and sign * (current.close - proposed) > tick
    ):
        return proposed, updated
    return None, updated
