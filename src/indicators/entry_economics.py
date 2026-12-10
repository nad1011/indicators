"""Research entry-only economics gates using lagged spread, bid and closed context."""

import math
from dataclasses import dataclass

import numpy as np


def snapshot(setup, series, spec):
    i = series.by_close.get(setup.inversion_time)
    if i is None or i < 72:
        raise ValueError("72 closed-bar economics warmup required")
    if i + 1 >= len(series.bars) or series.bars[i + 1].open_time != setup.inversion_time:
        raise ValueError("contiguous opening bid required")
    prior, opening = series.bars[i], series.bars[i + 1]
    atr = setup.details.get("atr_inversion")
    if not atr or not math.isfinite(atr) or atr <= 0:
        raise ValueError("positive finite entry ATR required")
    if prior.spread is None or spec.point is None or spec.point <= 0:
        raise ValueError("lagged spread/point metadata required")
    risk = (1 if setup.direction == "long" else -1) * (opening.open - setup.stop_loss)
    if not math.isfinite(risk) or risk <= 0:
        raise ValueError("positive signed opening bid-stop risk required")
    past = series.bars[i - 72 : i + 1]
    ranges = np.array(
        [
            max(b.high - b.low, abs(b.high - a.close), abs(b.low - a.close))
            for a, b in zip(past, past[1:], strict=False)
        ]
    )
    mean_range = float(ranges.mean())
    spread = prior.spread * spec.point
    return dict(
        bid_stop_points=risk,
        risk_atr=risk / atr,
        lagged_spread_points=spread,
        estimated_friction_points=spread + 2 + 2 * 1,
        estimated_friction_r=(spread + 2 + 2 * 1) / risk,
        volatility_ratio=float(ranges[-12:].mean()) / mean_range if mean_range > 0 else 1,
    )


@dataclass(frozen=True)
class EconomicsGate:
    minimum_risk_atr: float | None = None
    maximum_risk_atr: float | None = None
    maximum_friction_r: float | None = None
    minimum_volatility_ratio: float | None = None

    def __post_init__(self):
        for value in (
            self.minimum_risk_atr,
            self.maximum_risk_atr,
            self.maximum_friction_r,
            self.minimum_volatility_ratio,
        ):
            if value is not None and (not math.isfinite(value) or value <= 0):
                raise ValueError("finite positive economics threshold required")
        if (
            self.minimum_risk_atr is not None
            and self.maximum_risk_atr is not None
            and (self.minimum_risk_atr > self.maximum_risk_atr)
        ):
            raise ValueError("invalid risk ATR range")

    def allow(self, features):
        if not all(
            math.isfinite(features[k])
            for k in ["risk_atr", "estimated_friction_r", "volatility_ratio"]
        ):
            raise ValueError("finite economics features required")
        reasons = []
        if self.minimum_risk_atr is not None and features["risk_atr"] < self.minimum_risk_atr:
            reasons.append("risk_atr_below_minimum")
        if self.maximum_risk_atr is not None and features["risk_atr"] > self.maximum_risk_atr:
            reasons.append("risk_atr_above_maximum")
        if (
            self.maximum_friction_r is not None
            and features["estimated_friction_r"] > self.maximum_friction_r
        ):
            reasons.append("friction_above_maximum")
        if (
            self.minimum_volatility_ratio is not None
            and features["volatility_ratio"] < self.minimum_volatility_ratio
        ):
            reasons.append("volatility_below_minimum")
        return dict(allowed=not reasons, reasons=reasons)
