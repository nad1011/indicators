"""Plain trade journals and reconciled monthly account statements."""

import math
from collections import defaultdict
from datetime import timedelta

from indicators.domain import utc
from indicators.h1_m5_capacity import NY


def local_time(value):
    return utc(value).astimezone(NY).isoformat() if value is not None else None


def trade_note(trade, config):
    setup, detail = trade["setup"], trade["setup"]["details"]
    direction = "BUY" if setup["direction"] == "long" else "SELL"
    structure = detail.get("h1_structure", {})
    known = structure.get("structure_known_at")
    h1_age = (utc(trade["entry_time"]) - utc(known)).total_seconds() / 3600 if known else None
    sweep = detail.get("sweep")
    entry_reason = (
        f"H1 theo hướng {direction}; M5 đóng xác nhận đảo chiều IFVG "
        f"{setup['zone_low']:g}–{setup['zone_high']:g} lúc "
        f"{local_time(setup['inversion_time'])}. Entry ở open M5 kế tiếp."
    )
    if known:
        entry_reason += f" H1 xác nhận cấu trúc lúc {local_time(known)}."
    if setup.get("entry") is not None:
        entry_reason += (
            f" Giá tín hiệu M5 đóng {setup['entry']:g}; giá khớp thực tế {trade['entry_price']:g}."
        )
    if structure.get("protected_level") is not None:
        entry_reason += f" Swing bảo vệ H1 ở {structure['protected_level']:g}."
    if sweep:
        entry_reason += (
            f" Trước entry đã quét mức liquidity {sweep['level']['price']:g} "
            f"lúc {local_time(sweep['known_at'])}."
        )
    else:
        entry_reason += " Không có sweep được ghi nhận trước entry; cấu hình này cho phép điều đó."
    region = trade["stop_region"]
    anchors = {"ifvg": "IFVG", "sweep": "wick sweep", "origin": "vùng giá đẩy"}
    sl_reason = (
        f"SL sau {anchors.get(config['stop_mode'], config['stop_mode'])} "
        f"{region['low']:g}–{region['high']:g}; buffer {trade['buffer']:g} điểm."
    )
    tp_reason = f"TP toàn bộ {trade['initial_gross_rr']:.2f}R trước phí, tính từ giá entry thực tế."
    management = []
    for update in trade["management_updates"]:
        evidence = update["evidence"]
        kind = update["kind"]
        if kind == "breakeven_stop":
            triggers = []
            if evidence["liquidity_rejection"]:
                triggers.append("quét liquidity rồi đóng ngược lại")
            if evidence["fvg_pullback"]:
                triggers.append("pullback FVG mạnh")
            note = (
                f"Dời SL về BE {update['stop']:g}: đã từng có nến đóng trên 1R trước đó; "
                + "; ".join(triggers)
            )
        elif kind == "supported_target_extension":
            cause = "phá cấu trúc cùng hướng" if evidence["breakout"] else "tạo FVG tiếp diễn"
            note = f"Nâng TP lên {update['target']:g}: {cause}."
        else:
            note = f"Trailing SL lên/xuống {update['stop']:g}: FVG tiếp diễn ủng hộ lệnh."
        management.append(dict(time=local_time(update["armed_at"]), note=note))
    exited = trade["exit_time"] is not None
    pnl = trade.get("pnl_money") if exited else None
    outcome = "open" if pnl is None else "win" if pnl > 1e-8 else "loss" if pnl < -1e-8 else "flat"
    reason = trade["exit_reason"]
    if not exited:
        analysis = "Lệnh còn mở ở cuối dữ liệu; chưa kết luận thắng/thua hoặc ghi profit đã chốt."
    elif reason == "take_profit":
        analysis = (
            f"Giá đi theo hướng {direction} và chạm TP đang hiệu lực {trade['active_target']:g}; "
            f"khớp thoát tại {trade['exit_price']:g}."
        )
    elif "breakeven" in reason:
        analysis = (
            f"Sau dấu hiệu bảo vệ lệnh, giá quay lại SL BE {trade['active_stop']:g}; "
            f"khớp thoát tại {trade['exit_price']:g}. BE không bảo đảm profit bằng 0 sau phí/gap."
        )
    elif "trailing" in reason:
        analysis = (
            f"Giá quay lại trailing SL {trade['active_stop']:g}; "
            f"khớp thoát tại {trade['exit_price']:g}."
        )
    else:
        analysis = (
            f"Giá đi ngược hướng {direction} và chạm SL đang hiệu lực {trade['active_stop']:g}; "
            f"khớp thoát tại {trade['exit_price']:g}. Vùng bảo vệ không giữ được lệnh."
        )
    if reason and reason.startswith("gap_"):
        analysis += " Giá open đã vượt stop, nên khớp theo open thay vì đúng mức SL."
    prior_marks = [event["mark_points"] for event in trade["path"] if not event["exit"]]
    money_per_point = trade["planned_risk_money"] / trade.get(
        "budget_points", trade["gross_risk_points"]
    )
    best_close = max(prior_marks) * money_per_point if prior_marks else None
    worst_close = min(prior_marks) * money_per_point if prior_marks else None
    if outcome == "loss" and best_close is not None and best_close > 1e-8:
        analysis += (
            f" Ở giá đóng M5 đã quan sát, lệnh đã từng có lãi {best_close:+.2f} USD "
            f"({best_close / trade['entry_risk_budget_money']:+.2f}R ròng), rồi quay lại stop."
        )
    elif outcome == "win" and worst_close is not None and worst_close < -1e-8:
        analysis += (
            f" Ở giá đóng M5 đã quan sát, lệnh từng âm {worst_close:.2f} USD "
            "trước khi giá đi lại theo hướng entry."
        )
    elif exited and len(trade["path"]) == 1:
        analysis += " Lệnh thoát ngay trong nến M5 đầu sau entry."
    if exited:
        analysis += f" Profit ròng {pnl:+.2f} USD sau chi phí mô phỏng."
        if reason == "take_profit" and pnl <= 0:
            analysis += " Chạm TP trước phí nhưng tổng chi phí khiến kết quả ròng không dương."
    if trade["uncertain"]:
        analysis += " Dữ liệu có khoảng thiếu; kết quả này cần thận trọng khi đối chiếu."
    return dict(
        id=setup["setup_id"],
        direction=direction,
        entry_time=local_time(trade["entry_time"]),
        exit_time=local_time(trade["exit_time"]),
        entry=trade["entry_price"],
        sl=trade["initial_stop"],
        tp=trade["initial_target"],
        final_sl=trade["active_stop"],
        final_tp=trade["active_target"],
        exit_price=trade.get("exit_price"),
        lots=trade["lots"],
        profit_money=pnl,
        net_r=trade.get("net_r") if exited else None,
        entry_month=utc(trade["entry_time"]).astimezone(NY).strftime("%Y-%m"),
        exit_month=utc(trade["exit_time"]).astimezone(NY).strftime("%Y-%m") if exited else None,
        outcome=outcome,
        exit_reason=reason,
        entry_reason=entry_reason,
        sl_reason=sl_reason,
        tp_reason=tp_reason,
        outcome_reason=analysis,
        best_prior_close_profit=best_close,
        worst_prior_close_profit=worst_close,
        management=management,
        h1_age_hours=h1_age,
        h1_structure_known_at=local_time(known),
        h1_protected_level=structure.get("protected_level"),
        original_signal_price=setup.get("entry"),
        region=dict(region, known_at=local_time(region["known_at"])),
        entry_equity=trade["entry_equity"],
        risk_budget_money=trade["entry_risk_budget_money"],
        planned_risk_money=trade["planned_risk_money"],
        uncertain=trade["uncertain"],
        costs=dict(
            slippage_per_fill_points=trade["costs"]["slippage_points"],
            historical_spread=trade["costs"]["use_historical_spread"],
            commission_points=trade["commission_points"],
            financing_points=trade["financing_points"],
        ),
    )


def journal(result, config, start, end):
    trades = [trade_note(t, config) for t in result["trades"]]
    first, last = utc(start).astimezone(NY), (utc(end) - timedelta(microseconds=1)).astimezone(NY)
    month = first.year * 12 + first.month - 1
    months = []
    entered, closed, snapshots = defaultdict(list), defaultdict(list), {}
    for trade in trades:
        entered[trade["entry_month"]].append(trade)
        if trade["exit_month"]:
            closed[trade["exit_month"]].append(trade)
    for point in sorted(result["equity_book"], key=lambda p: utc(p["time"])):
        if utc(start) <= utc(point["time"]) <= utc(end):
            snapshots[utc(point["time"]).astimezone(NY).strftime("%Y-%m")] = point
    balance, equity, last_mark = result["initial_equity"], result["initial_equity"], None
    while month <= last.year * 12 + last.month - 1:
        year, m = divmod(month, 12)
        label = f"{year:04d}-{m + 1:02d}"
        exits = closed[label]
        profit = sum(t["profit_money"] for t in exits)
        opening = balance
        balance += profit
        if label in snapshots:
            point = snapshots[label]
            if not math.isclose(point["balance"], balance, abs_tol=1e-6):
                raise ValueError(f"monthly balance mismatch {label}")
            equity, last_mark = point["equity"], local_time(point["time"])
        months.append(
            dict(
                month=label,
                entered_trades=len(entered[label]),
                closed_trades=len(exits),
                wins=sum(t["outcome"] == "win" for t in exits),
                losses=sum(t["outcome"] == "loss" for t in exits),
                flat=sum(t["outcome"] == "flat" for t in exits),
                profit_money=profit,
                profit_r=sum(t["net_r"] for t in exits),
                balance_start=opening,
                balance_end=balance,
                equity_end=equity,
                floating_money=equity - balance,
                equity_observed_at=last_mark,
                open_trades_end=sum(
                    t["entry_month"] <= label
                    and (t["exit_month"] is None or t["exit_month"] > label)
                    for t in trades
                ),
                partial_month=label in (first.strftime("%Y-%m"), last.strftime("%Y-%m")),
            )
        )
        month += 1
    if not math.isclose(balance, result["balance"], abs_tol=1e-6):
        raise ValueError("final balance mismatch")
    if not math.isclose(equity, result["equity"], abs_tol=1e-6):
        raise ValueError("final equity mismatch")
    return dict(
        config=config,
        timezone="America/New_York",
        currency="USD",
        months=months,
        trades=trades,
        summary=dict(
            initial_equity=result["initial_equity"],
            balance=result["balance"],
            equity=result["equity"],
            realized_profit=balance - result["initial_equity"],
            entered_trades=len(trades),
            closed_trades=sum(t["exit_time"] is not None for t in trades),
            open_trades=sum(t["exit_time"] is None for t in trades),
            total_r=sum(m["profit_r"] for m in months),
        ),
    )
