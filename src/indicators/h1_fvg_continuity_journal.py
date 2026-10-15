"""Explain which respected H1 zone protects each IFVG/order-block trade."""

from indicators.ob_pdh_ifvg_journal import cycle_journal as original


def cycle_journal(result, config, window):
    month, public = original(result, config, window)
    for raw, trade in zip(result["trades"], public, strict=True):
        context = raw["setup"].details["h1_structure"]
        zone = context["h1_fvg"]
        if config["context_model"] == "continuity":
            trade["entry_reason"] += (
                f" H1 giữ hướng từ vùng đã respect {zone['respect_known_at'].isoformat()}, "
                f"mép bảo vệ {zone['far_edge']:g}, không bỏ hướng chỉ vì FVG mới cùng chiều."
            )
            pending = context.get("h1_pending_fvg")
            if pending:
                trade["entry_reason"] += (
                    f" FVG mới {pending['low']:g}–{pending['high']:g} hình thành "
                    f"{pending['formation_known_at'].isoformat()} đang chờ lần hồi giữ vùng; "
                    "chưa dùng để thay mép bảo vệ."
                )
        else:
            trade["entry_reason"] += " Đối chứng H1 hủy hướng cũ khi FVG mới hình thành."
    return month, public
