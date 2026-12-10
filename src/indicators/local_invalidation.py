"""Specific known IFVG invalidation regions; archived controls unchanged."""

import math
from bisect import bisect_right
from dataclasses import dataclass, replace

from indicators.domain import stable_id
from indicators.h1_m5_management import rounded
from indicators.regional_stop import RegionalRule
from indicators.regional_stop import transform as original_transform


@dataclass(frozen=True)
class InvalidationRule:
    region: str = "control"

    def __post_init__(self):
        if self.region not in ("control", "ifvg", "sweep", "origin"):
            raise ValueError("declared invalidation region required")


def transform(setup, bars, spec, rule):
    if rule.region == "control":
        return original_transform(setup, bars, spec, RegionalRule("swing", 6, 0.05))
    i = bisect_right(bars, setup.inversion_time, key=lambda b: b.close_time) - 1
    if i < 0 or bars[i].close_time != setup.inversion_time:
        raise ValueError("observed signal close required")
    known = setup.details["stop_regions"].get(rule.region)
    if known is None:
        raise ValueError("missing invalidation region")
    if known["known_at"] > setup.inversion_time:
        raise ValueError("future invalidation region")
    if (
        not all(math.isfinite(known[k]) and known[k] > 0 for k in ("low", "high"))
        or known["low"] > known["high"]
    ):
        raise ValueError("invalid invalidation geometry")
    sign = 1 if setup.direction == "long" else -1
    buffer = max(spec.tick_size, 0.05 * setup.details["atr_inversion"])
    edge = known["low"] if sign == 1 else known["high"]
    stop = rounded(edge - sign * buffer, spec.tick_size, sign == -1)
    if sign * (bars[i].close - stop) <= 0:
        raise ValueError("invalidation already breached at signal close")
    ident = stable_id("local-invalidation-v1", setup.setup_id, rule)
    region = dict(
        id=stable_id("local-region-v1", setup.setup_id, rule),
        low=known["low"],
        high=known["high"],
        known_at=setup.inversion_time,
    )
    evidence = dict(
        mode=rule.region,
        lookback=None,
        buffer_atr=0.05,
        original_atr=setup.details["atr_inversion"],
        components=[dict(name=rule.region, **known)],
        tick_size=spec.tick_size,
    )
    return replace(
        setup,
        setup_id=ident,
        details=setup.details
        | dict(
            parent_setup_id=setup.setup_id,
            regional_evidence=evidence,
            region_buffer_atr=0.05,
            stop_regions=setup.details["stop_regions"] | dict(regional=region),
        ),
    )
