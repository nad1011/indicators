"""Explicit IFVG trigger and H1 FVG evidence; all journal money unchanged."""

from run_monthly_reset_journal import cycle_journal as original


def cycle_journal(result, config, window):
    month, public = original(result, config, window)
    for raw, trade in zip(result["trades"], public, strict=True):
        setup = raw["setup"]
        detail = setup.details
        zone = detail["h1_structure"]["h1_fvg"]
        first = detail.get("original_inversion_time", setup.inversion_time)
        reason = (
            f"IFVG M5 vùng {setup.zone_low:g}–{setup.zone_high:g}, FVG hoàn tất lúc "
            f"{setup.fvg_time.isoformat()}; nến đóng xuyên cạnh đảo vùng lúc {first.isoformat()}."
        )
        if config["entry_policy"] == "retest":
            reason += (
                " Chờ hồi sau đảo vùng, chạm cạnh gần rồi đóng cùng hướng xác nhận lúc "
                f"{setup.inversion_time.isoformat()}."
            )
        else:
            reason += " Dùng nến đảo vùng đầu tiên xác nhận."
        reason += (
            f" FVG H1 đã đóng {zone['low']:g}–{zone['high']:g} lúc "
            f"{zone['formation_known_at'].isoformat()}, mép bảo vệ {zone['far_edge']:g}."
        )
        if zone["rule"].activation == "respected":
            reason += f" H1 đã giữ vùng lần đầu lúc {zone['respect_known_at'].isoformat()}."
        else:
            reason += " H1 dùng hướng FVG mới hình thành."
        sweep = detail.get("sweep")
        reason += (
            f" Sweep mức {sweep['level']['price']:g} rồi phục hồi lúc "
            f"{sweep['known_at'].isoformat()}."
            if sweep
            else " Không có sweep đủ điều kiện; bộ này cho phép sweep tham khảo."
        )
        reason += (
            f" Entry open M5 kế tiếp; bid tín hiệu {setup.entry:g}, "
            f"giá khớp thực tế {raw['entry_price']:g}. SL ngoài union vùng IFVG/liquidity/"
            "nguồn displacement đã biết; buffer 0,05 ATR/tick."
        )
        trade["entry_reason"] = reason
    return month, public
