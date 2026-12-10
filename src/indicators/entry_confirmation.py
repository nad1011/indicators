"""Causal closed-bar confirmation before any research entry is funded."""

import math
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class EntryRule:
    mode: str
    threshold_atr: float = 0
    maximum_bars: int = 6

    def __post_init__(self):
        if self.mode not in ("immediate", "progress", "breakout", "pullback", "zone"):
            raise ValueError("unknown entry confirmation mode")
        if not math.isfinite(self.threshold_atr) or self.threshold_atr < 0:
            raise ValueError("finite nonnegative confirmation threshold required")
        if type(self.maximum_bars) is not int or self.maximum_bars < 1:
            raise ValueError("positive integer confirmation lifetime required")


def confirm(setup, series, rule):
    """First known closed trigger; stop invalidation has priority before entry."""
    original = setup.inversion_time
    result = dict(
        original_signal_time=original, decision_time=original, wait_bars=0, retraced=False
    )

    def reject(reason):
        return result | dict(allowed=False, reason=reason, setup=None)

    if rule.mode == "immediate":
        return result | dict(allowed=True, reason="immediate", setup=setup)
    atr = setup.details.get("atr_inversion")
    if atr is None or not math.isfinite(atr) or atr <= 0:
        return reject("invalid_signal_ATR")
    i = series.by_close.get(original)
    if i is None:
        return reject("missing_signal_candle")
    sign = 1 if setup.direction == "long" else -1
    if sign * (setup.entry - setup.stop_loss) <= 0:
        return reject("invalid_signed_signal_risk")
    if rule.mode == "zone":
        if setup.zone_low is None or setup.zone_high is None or setup.zone_low >= setup.zone_high:
            return reject("invalid_IFVG_zone")
        level = setup.zone_high if sign == 1 else setup.zone_low
    elif rule.mode == "breakout":
        level = series.bars[i].high if sign == 1 else series.bars[i].low
    else:
        level = setup.entry
    offset = rule.threshold_atr * atr
    previous = original
    for count in range(1, rule.maximum_bars + 1):
        if i + count >= len(series.bars):
            return reject("confirmation_context_incomplete")
        bar = series.bars[i + count]
        if bar.open_time != previous:
            result["decision_time"] = bar.open_time
            return reject("waiting_market_gap")
        previous = bar.close_time
        result.update(decision_time=bar.close_time, wait_bars=count)
        adverse = bar.low if sign == 1 else bar.high
        if sign * (adverse - setup.stop_loss) <= 0:
            return reject("stop_invalidated_while_waiting")
        if rule.mode in ("pullback", "zone"):
            result["retraced"] |= sign * (adverse - level) <= -offset
            ready = (
                result["retraced"]
                and sign * (bar.close - level) > 0
                and sign * (bar.close - bar.open) > 0
            )
        else:
            ready = sign * (bar.close - level) > offset
        if ready:
            risk = sign * (bar.close - setup.stop_loss)
            confirmed = replace(
                setup,
                inversion_time=bar.close_time,
                entry=bar.close,
                actual_rr=sign * (setup.take_profit - bar.close) / risk,
            )
            return result | dict(allowed=True, reason="closed_confirmation", setup=confirmed)
    return reject("confirmation_expired")
