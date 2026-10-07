"""Direct IFVG geometry and regime at executable entry, independent of labels."""

import math
from zoneinfo import ZoneInfo

from indicators.direct_ifvg_economics import snapshot_known


def entry_features(setup, series, spec):
    values, cause = snapshot_known(setup, series, spec)
    if values is None:
        raise ValueError(cause or "economics unavailable")
    low, high = setup.zone_low, setup.zone_high
    if (
        type(low) not in (int, float)
        or type(high) not in (int, float)
        or not math.isfinite(low)
        or not math.isfinite(high)
        or not 0 < low < high
        or setup.fvg_time is None
        or setup.fvg_time > setup.inversion_time
    ):
        raise ValueError("known valid IFVG zone required")
    if setup.direction not in ("long", "short"):
        raise ValueError("known trade direction required")
    if setup.h1_status not in ("aligned", "opposed", "neutral", "unavailable"):
        raise ValueError("annotated H1 context required")
    i = series.by_close[setup.inversion_time]
    prior, opening = series.bars[i], series.bars[i + 1]
    sign = 1 if setup.direction == "long" else -1
    atr = setup.details["atr_inversion"]
    window = series.bars[i - 72 : i + 1]
    recent = window[-13:]
    travel = sum(abs(b.close - a.close) for a, b in zip(recent, recent[1:], strict=False))
    width = prior.high - prior.low
    ny = setup.inversion_time.astimezone(ZoneInfo("America/New_York"))
    minute = ny.hour * 60 + ny.minute
    angle = 2 * math.pi * minute / 1440
    features = dict(
        inversion_body_atr=sign * (prior.close - prior.open) / atr,
        zone_width_atr=(high - low) / atr,
        inversion_close_location=(
            prior.close - prior.low if sign == 1 else prior.high - prior.close
        )
        / width
        if width > 0
        else 0.5,
        opening_zone_distance_atr=sign * (opening.open - (low + high) / 2) / atr,
        zone_age_log=math.log1p((setup.inversion_time - setup.fvg_time).total_seconds() / 300),
        risk_atr=values["risk_atr"],
        estimated_friction_r=values["estimated_friction_r"],
        volatility_ratio=values["volatility_ratio"],
        momentum12_atr=sign * (recent[-1].close - recent[0].close) / atr,
        momentum72_atr=sign * (window[-1].close - window[0].close) / atr,
        efficiency12=abs(recent[-1].close - recent[0].close) / travel if travel > 0 else 0,
        ny_clock_sin=math.sin(angle),
        ny_clock_cos=math.cos(angle),
        ny_cash=int(570 <= minute < 960),
        h1_aligned=int(setup.h1_status == "aligned"),
        h1_opposed=int(setup.h1_status == "opposed"),
        h1_unavailable=int(setup.h1_status == "unavailable"),
        direction_long=int(sign == 1),
    )
    if not all(math.isfinite(v) for v in features.values()):
        raise ValueError("finite direct IFVG features required")
    return features
