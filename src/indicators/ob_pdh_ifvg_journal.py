"""Trade explanations for real IFVG and order-block confirmations."""

from run_monthly_reset_journal import cycle_journal as original


def cycle_journal(result, config, window):
    month, public = original(result, config, window)
    for raw, trade in zip(result["trades"], public, strict=True):
        setup = raw["setup"]
        d = setup.details
        zone = d["h1_structure"]["h1_fvg"]
        if d.get("source_kind") == "order_block":
            ev = d["order_block"]
            reason = (
                f"Order block M5 {ev['block']['low']:g}–{ev['block']['high']:g}, "
                f"nến ngược lúc {ev['block']['candle_time'].isoformat()}; displacement phá "
                f"{ev['break_level']['price']:g} lúc {ev['formation_known_at'].isoformat()}. "
                f"Hồi và đóng giữ mép near lúc {setup.inversion_time.isoformat()}."
            )
        else:
            reason = (
                f"IFVG M5 {setup.zone_low:g}–{setup.zone_high:g}; "
                f"FVG đã biết {setup.fvg_time.isoformat()}, đóng đảo vùng cùng H1 lúc "
                f"{setup.inversion_time.isoformat()}."
            )
        sweep = d["sweep"]
        level = sweep["level"]
        label = level.get("source", "confirmed_M5_pivot")
        reason += (
            f" Sweep {label} {level['price']:g}, mức biết trước "
            f"{level['known_at'].isoformat()}, quét rồi đóng phục hồi "
            f"{sweep['known_at'].isoformat()}. H1 FVG {zone['low']:g}–{zone['high']:g}, "
            f"formation {zone['formation_known_at'].isoformat()}, activation "
            f"{zone['rule'].activation}. Entry open M5 kế tiếp khớp {raw['entry_price']:g}. "
            "SL ngoài union vùng giá đã biết và nến sweep; buffer .05ATR/tick."
        )
        if "valid_until" in level:
            reason += (
                f" PDH/PDL là extrema quan sát của ngày kết thúc 17h New York; "
                f"{level['observed_bars']} M5 bars, {level['internal_gaps']} gaps; "
                "không chứng nhận high/low thị trường khi dữ liệu thiếu."
            )
        trade["entry_reason"] = reason
        trade["signal_source"] = d.get("source_kind", "ifvg")
        trade["swept_liquidity_source"] = label
        trade["swept_liquidity_price"] = level["price"]
    return month, public
