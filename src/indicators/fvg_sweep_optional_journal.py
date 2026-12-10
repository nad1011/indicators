"""Ordinary FVG explanations with unchanged monetary journal calculations."""

from run_monthly_reset_journal import cycle_journal as original

from indicators.fvg_sweep_optional import entry_reason


def cycle_journal(result, config, window):
    month, public = original(result, config, window)
    for raw, trade in zip(result["trades"], public, strict=True):
        trade["entry_reason"] = entry_reason(raw["setup"], raw["entry_price"])
        context = raw["setup"].details["h1_structure"]
        delivery = context.get("h1_delivery")
        if delivery:
            trade["entry_reason"] += (
                f" CISD H1 đã đóng qua open {delivery['level']:g}, "
                f"xác nhận lúc {delivery['confirmation_known_at'].isoformat()}."
            )
        else:
            trade["entry_reason"] += " H1 dùng cấu trúc swing đã xác nhận."
    return month, public
