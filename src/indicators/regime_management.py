"""Entry-known directional context for research-only exit routing."""

import math
from dataclasses import dataclass

import numpy as np

FEATURES = ("momentum12_atr", "directional_efficiency12", "volatility_ratio", "inversion_body_atr")


def snapshot(setup, series):
    i = series.by_close.get(setup.inversion_time)
    if i is None or i < 72:
        raise ValueError("72 closed-bar regime warmup required")
    atr = setup.details.get("atr_inversion")
    if atr is None or not math.isfinite(atr) or atr <= 0:
        raise ValueError("positive finite signal ATR required")
    if any(series.unresolved[i - 71 : i + 1]):
        raise ValueError("unverified gap in regime context")
    closes = np.array([b.close for b in series.bars[i - 12 : i + 1]])
    for a, b in zip(series.bars[i - 12 : i], series.bars[i - 11 : i + 1], strict=True):
        if a.close_time != b.open_time:
            raise ValueError("noncontiguous gap in recent directional context")
    sign = 1 if setup.direction == "long" else -1
    travel = float(np.abs(np.diff(closes)).sum())
    move = sign * float(closes[-1] - closes[0])
    past = series.bars[i - 72 : i + 1]
    ranges = np.array(
        [
            max(b.high - b.low, abs(b.high - a.close), abs(b.low - a.close))
            for a, b in zip(past, past[1:], strict=False)
        ]
    )
    mean = float(ranges.mean())
    bar = series.bars[i]
    return dict(
        momentum12_atr=move / atr,
        directional_efficiency12=move / travel if travel > 0 else 0,
        volatility_ratio=float(ranges[-12:].mean()) / mean if mean > 0 else 1,
        inversion_body_atr=sign * (bar.close - bar.open) / atr,
    )


@dataclass(frozen=True)
class RegimeRule:
    feature: str
    threshold: float

    def __post_init__(self):
        if self.feature not in FEATURES:
            raise ValueError("unknown regime feature")
        if not math.isfinite(self.threshold):
            raise ValueError("finite regime threshold required")

    def select(self, features):
        value = features.get(self.feature)
        if value is None or not math.isfinite(value):
            raise ValueError("finite regime feature required")
        return "true" if value >= self.threshold else "false"
