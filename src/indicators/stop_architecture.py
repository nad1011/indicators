"""Research-only initial invalidation geometry from completed signal context."""

import math
from dataclasses import dataclass, replace
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal


@dataclass(frozen=True)
class StopRule:
    mode: str
    multiple: float = 1
    buffer_atr: float = 0
    lookback: int = 3

    def __post_init__(self):
        if self.mode not in ("structural", "atr", "zone", "sweep", "bars"):
            raise ValueError("unknown stop geometry")
        if not math.isfinite(self.multiple) or self.multiple <= 0:
            raise ValueError("finite positive stop multiple required")
        if not math.isfinite(self.buffer_atr) or self.buffer_atr < 0:
            raise ValueError("finite nonnegative ATR buffer required")
        if type(self.lookback) is not int or self.lookback < 1:
            raise ValueError("positive integer lookback required")


def transform(setup, series, spec, rule):
    """Keep signal/entry identity; reshape stop before existing target/fill replay."""
    sign = 1 if setup.direction == "long" else -1
    atr = setup.details.get("atr_inversion")
    if rule.mode == "atr" or rule.buffer_atr:
        if atr is None or not math.isfinite(atr) or atr <= 0:
            raise ValueError("positive finite signal ATR required")
    buffer = rule.buffer_atr * atr if rule.buffer_atr else 0
    if rule.mode == "structural":
        distance = sign * (setup.entry - setup.stop_loss)
        if distance <= 0:
            raise ValueError("positive signed structural risk required")
        raw = setup.entry - sign * distance * rule.multiple
    elif rule.mode == "atr":
        raw = setup.entry - sign * atr * rule.multiple
    elif rule.mode == "zone":
        if (
            setup.zone_low is None
            or setup.zone_high is None
            or setup.zone_low >= setup.zone_high
            or setup.fvg_time is None
            or setup.fvg_time > setup.inversion_time
        ):
            raise ValueError("known valid IFVG zone required")
        raw = (setup.zone_low if sign == 1 else setup.zone_high) - sign * buffer
    else:
        i = series.by_close.get(setup.inversion_time)
        if i is None:
            raise ValueError("closed signal context required")
        if rule.mode == "sweep":
            left = series.by_close.get(setup.sweep_time)
            if left is None or left > i:
                raise ValueError("known closed sweep candle required")
            window = series.bars[left : left + 1]
        else:
            left = i - rule.lookback + 1
            if left < 0:
                raise ValueError("stop window warmup required")
            window = series.bars[left : i + 1]
        if any(series.unresolved[left + 1 : i + 1]):
            raise ValueError("unverified gap in required stop context")
        extreme = min(b.low for b in window) if sign == 1 else max(b.high for b in window)
        raw = extreme - sign * buffer
    if not math.isfinite(raw) or sign * (setup.entry - raw) <= 0:
        raise ValueError("positive finite signed stop risk required")
    ticks = Decimal(str(raw)) / Decimal(str(spec.tick_size))
    rounding = ROUND_FLOOR if sign == 1 else ROUND_CEILING
    stop = float(ticks.to_integral_value(rounding=rounding) * Decimal(str(spec.tick_size)))
    return replace(
        setup,
        stop_loss=stop,
        actual_rr=sign * (setup.take_profit - setup.entry) / (sign * (setup.entry - stop)),
    )
