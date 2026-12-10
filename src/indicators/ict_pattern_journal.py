"""Regional geometry and plain entry reasons for ordinary ICT FVG studies."""

import math
from bisect import bisect_right
from dataclasses import replace

from indicators.domain import stable_id
from indicators.h1_m5_management import rounded


def regionalize(setup, bars, spec, mode):
    if mode not in ("sweep", "pullback"):
        raise ValueError("declared ordinary FVG stop region required")
    i = bisect_right(bars, setup.inversion_time, key=lambda b: b.close_time) - 1
    if i < 0 or bars[i].close_time != setup.inversion_time:
        raise ValueError("observed signal close required")
    known = setup.details["stop_regions"].get(mode)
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
    region = dict(
        id=stable_id("ict-stop-region-v1", setup.setup_id, mode),
        low=known["low"],
        high=known["high"],
        known_at=setup.inversion_time,
    )
    return replace(
        setup,
        setup_id=stable_id("ict-stop-setup-v1", setup.setup_id, mode),
        details=setup.details
        | dict(
            parent_setup_id=setup.setup_id,
            regional_evidence=dict(
                mode=mode,
                lookback=None,
                buffer_atr=0.05,
                original_atr=setup.details["atr_inversion"],
                components=[dict(name=mode, **known)],
                tick_size=spec.tick_size,
            ),
            region_buffer_atr=0.05,
            stop_regions=setup.details["stop_regions"] | dict(regional=region),
        ),
    )


def entry_reason(setup, actual_entry):
    pattern = setup.details["ict_pattern"]
    structure = setup.details["h1_structure"]
    return (
        f"H1 cùng hướng {setup.direction}, cấu trúc đóng lúc "
        f"{structure['structure_known_at'].isoformat()}. "
        f"M5 quét liquidity {pattern['sweep']['level']['price']:g} rồi đóng phục hồi lúc "
        f"{setup.sweep_time.isoformat()}; MSS phá swing đã biết "
        f"{pattern['opposite_level']['price']:g} bằng displacement lúc "
        f"{setup.mss_time.isoformat()}. ordinary FVG "
        f"{setup.zone_low:g}–{setup.zone_high:g} hoàn tất lúc {setup.fvg_time.isoformat()}; "
        f"hồi về FVG rồi nến đóng reclaim {pattern['reclaim_level']:g} lúc "
        f"{setup.inversion_time.isoformat()}. Entry ở open M5 kế tiếp, "
        f"giá khớp thực tế {actual_entry:g}. Không giả định limit fill trước xác nhận."
    )
