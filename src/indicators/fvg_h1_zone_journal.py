"""H1 selection evidence appended to the unchanged ordinary FVG journal."""

from indicators.fvg_sweep_optional_journal import cycle_journal as original


def cycle_journal(result, config, window):
    month, public = original(result, config, window)
    for raw, trade in zip(result["trades"], public, strict=True):
        zone = raw["setup"].details["h1_zone"]
        trade["entry_reason"] += (
            f" Vùng H1 đã đóng {zone['range_low']:g}–{zone['range_high']:g}; "
            f"bid lúc xác nhận {zone['signal_bid']:g}, vị trí thuận hướng "
            f"{float(zone['directional_location_exact']):.1%}, thuộc nửa tiếp diễn. "
            "Bộ lọc dùng giá xác nhận; giá khớp thực tế ở open M5 sau đó."
        )
    return month, public
