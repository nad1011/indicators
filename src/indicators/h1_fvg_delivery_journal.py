"""H1 ordinary FVG context explanations with unchanged monthly accounting."""

from run_monthly_reset_journal import cycle_journal as original

from indicators.fvg_sweep_optional import entry_reason


def cycle_journal(result, config, window):
    month, public = original(result, config, window)
    for raw, trade in zip(result["trades"], public, strict=True):
        setup = raw["setup"]
        zone = setup.details["h1_structure"]["h1_fvg"]
        trade["entry_reason"] = entry_reason(setup, raw["entry_price"])
        trade["entry_reason"] += (
            f" FVG H1 đã đóng vùng {zone['low']:g}–{zone['high']:g} lúc "
            f"{zone['formation_known_at'].isoformat()}; mép bảo vệ {zone['far_edge']:g}."
        )
        if zone["rule"].activation == "respected":
            trade["entry_reason"] += (
                " Hướng H1 chỉ kích hoạt sau lần hồi đầu tiên đóng giữ được vùng lúc "
                f"{zone['respect_known_at'].isoformat()}."
            )
        else:
            trade["entry_reason"] += " Hướng H1 kích hoạt ngay khi FVG hình thành đã đóng."
    return month, public
