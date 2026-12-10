"""Actual H1 context explanations over unchanged liquidity monetary journal."""

from indicators.liquidity_trade_journal import cycle_journal as original


def cycle_journal(result, config, window):
    month, public = original(result, config, window)
    for raw, trade in zip(result["trades"], public, strict=True):
        context = raw["setup"].details["h1_structure"]
        delivery = context.get("h1_delivery")
        if delivery:
            trade["entry_reason"] = trade["entry_reason"].replace(
                "Swing bảo vệ H1 ở", "Vùng bảo vệ CISD H1 ở"
            )
            trade["entry_reason"] += (
                f" CISD H1 đã đóng qua open {delivery['level']:g} của chuỗi "
                f"{delivery['run_length']} nến ngược; level biết lúc "
                f"{delivery['level_known_at'].isoformat()}, xác nhận H1 lúc "
                f"{delivery['confirmation_known_at'].isoformat()}."
            )
        else:
            trade["entry_reason"] += " Hướng H1 dùng cấu trúc swing đã xác nhận như đối chứng."
    return month, public
