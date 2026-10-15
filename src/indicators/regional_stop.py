"""Known regional stop geometry; signal times and ATR evidence stay fixed."""

from bisect import bisect_right
from dataclasses import dataclass, replace

from indicators.domain import stable_id


@dataclass(frozen=True)
class RegionalRule:
    mode: str = "union"
    lookback: int = 6
    buffer_atr: float = 0.05

    def __post_init__(self):
        if self.mode not in ("union", "swing") or self.lookback not in (6, 12):
            raise ValueError("declared regional rule required")
        if self.buffer_atr not in (0.05, 0.25, 0.5):
            raise ValueError("declared regional buffer required")


def transform(setup, bars, spec, rule):
    i = bisect_right(bars, setup.inversion_time, key=lambda b: b.close_time) - 1
    if i < 0 or bars[i].close_time != setup.inversion_time:
        raise ValueError("observed signal close required")
    if rule.mode == "union":
        components = [
            dict(name=name, **region)
            for name, region in sorted(setup.details["stop_regions"].items())
            if name in ("ifvg", "sweep", "origin")
        ]
        if not components:
            raise ValueError("known stop region required")
        if any(c["known_at"] > setup.inversion_time for c in components):
            raise ValueError("future stop region rejected")
    else:
        prior = bars[max(0, i - rule.lookback + 1) : i + 1]
        if len(prior) != rule.lookback or any(
            a.close_time != b.open_time for a, b in zip(prior, prior[1:], strict=False)
        ):
            raise ValueError("contiguous completed lookback required")
        components = [
            dict(
                name=f"m5_extremes_{rule.lookback}",
                low=min(b.low for b in prior),
                high=max(b.high for b in prior),
                known_at=setup.inversion_time,
                first_open=prior[0].open_time,
            )
        ]
    region = dict(
        id=stable_id("regional-stop", setup.setup_id, rule),
        low=min(c["low"] for c in components),
        high=max(c["high"] for c in components),
        known_at=setup.inversion_time,
    )
    evidence = dict(
        mode=rule.mode,
        lookback=rule.lookback,
        buffer_atr=rule.buffer_atr,
        original_atr=setup.details["atr_inversion"],
        components=components,
        tick_size=spec.tick_size,
    )
    return replace(
        setup,
        setup_id=stable_id("regional-setup", setup.setup_id, rule),
        details=setup.details
        | dict(
            parent_setup_id=setup.setup_id,
            regional_evidence=evidence,
            region_buffer_atr=rule.buffer_atr,
            stop_regions=setup.details["stop_regions"] | dict(regional=region),
        ),
    )
