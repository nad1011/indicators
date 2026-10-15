"""Isolated public journal for Balanced Price Range; archived journals unchanged.

Monetary/outcome fields mirror trade_journal_report.trade_note; entry text
comes from actual sweep evidence and never needs an invented FVG zone.
"""

from dataclasses import asdict, is_dataclass

from indicators.balanced_price_range import entry_reason
from indicators.domain import utc
from indicators.h1_m5_capacity import NY
from indicators.trade_journal_report import local_time


def trade_note(trade, config):
    explanation = entry_reason(trade["setup"], trade["entry_price"])
    trade = trade.copy()
    for key in ("setup", "costs"):
        if is_dataclass(trade[key]):
            trade[key] = asdict(trade[key])
    setup, detail = trade["setup"], trade["setup"]["details"]
    direction = "BUY" if setup["direction"] == "long" else "SELL"
    structure = detail.get("h1_structure", {})
    known = structure.get("structure_known_at")
    h1_age = (utc(trade["entry_time"]) - utc(known)).total_seconds() / 3600 if known else None
    sweep = detail.get("sweep")
    entry_reason_text = explanation
    reclaim = detail.get("reclaim_evidence")
    if known:
        entry_reason_text += f" H1 xác nhận cấu trúc lúc {local_time(known)}."
    if setup.get("entry") is not None:
        entry_reason_text += (
            f" Giá tín hiệu M5 đóng {setup['entry']:g}; giá khớp thực tế {trade['entry_price']:g}."
        )
    if structure.get("protected_level") is not None:
        entry_reason_text += f" Swing bảo vệ H1 ở {structure['protected_level']:g}."
    if reclaim and reclaim["liquidity_sweep"]:
        entry_reason_text += (
            f" Nến xác nhận quét liquidity {reclaim['liquidity_level']:g} rồi phục hồi."
        )
    elif reclaim:
        entry_reason_text += " Nến reclaim không quét liquidity mới; cấu hình này cho phép điều đó."
    elif sweep:
        entry_reason_text += (
            f" Trước entry đã quét mức liquidity {sweep['level']['price']:g} "
            f"lúc {local_time(sweep['known_at'])}."
        )
    else:
        entry_reason_text += (
            " Không có sweep được ghi nhận trước entry; cấu hình này cho phép điều đó."
        )
    region = trade["stop_region"]
    anchors = {
        "ifvg": "IFVG",
        "sweep": "wick sweep",
        "origin": "vùng giá đẩy",
        "pullback": "vùng pullback đến nến xác nhận",
        "regional": "vùng M5 đã biết",
    }
    sl_reason = (
        f"SL sau {anchors.get(config['stop_mode'], config['stop_mode'])} "
        f"{region['low']:g}–{region['high']:g}; buffer {trade['buffer']:g} điểm."
    )
    regional = detail.get("regional_evidence")
    if config["stop_mode"] == "regional" and regional:
        components = "; ".join(
            f"{c['name']} {c['low']:g}–{c['high']:g}" for c in regional["components"]
        )
        sl_reason += (
            f" Vùng gồm {components}. Buffer cấu hình {regional['buffer_atr']:g} ATR"
            f" với ATR gốc {regional['original_atr']:g} điểm tại tín hiệu."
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
    stop_risk = trade["gross_risk_points"] * money_per_point
    reserve = trade["financing_reserve_points"] * money_per_point
    profit_pct = pnl / trade["entry_equity"] * 100 if pnl is not None else None
    exceeds = pnl is not None and -pnl > trade["entry_risk_budget_money"] + 1e-6
    reserve_days = trade.get("financing_reserve_days", 7)
    reserve_note = (
        f"dự phòng {reserve_days} ngày phí giữ lệnh: {reserve:.2f} USD. "
        if reserve_days
        else "khối lượng không dự phòng phí giữ lệnh tương lai. "
    )
    risk_reason = (
        f"Ngân sách 1% equity entry: {trade['entry_risk_budget_money']:.2f} USD. "
        f"Rủi ro giá tại SL ban đầu: {stop_risk:.2f} USD; "
        + reserve_note
        + "Khối lượng tính trên SL cộng dự phòng và phí, làm tròn lots xuống. "
        "SL kích hoạt theo giá, không đợi lỗ đủ 1% tài khoản."
    )
    if pnl is not None:
        risk_reason += f" Profit thực tế: {profit_pct:+.2f}% equity lúc entry."
    if exceeds:
        risk_reason += " Lỗ thực tế vượt ngân sách 1%; sizing ban đầu không bảo đảm mức lỗ tối đa."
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
        entry_reason=entry_reason_text,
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
        planned_risk_pct=trade["planned_risk_money"] / trade["entry_equity"] * 100,
        initial_stop_risk_money=stop_risk,
        financing_reserve_money=reserve,
        financing_reserve_days=reserve_days,
        profit_pct_entry_equity=profit_pct,
        loss_exceeds_budget=exceeds,
        risk_reason=risk_reason,
        uncertain=trade["uncertain"],
        costs=dict(
            slippage_per_fill_points=trade["costs"]["slippage_points"],
            historical_spread=trade["costs"]["use_historical_spread"],
            commission_points=trade["commission_points"],
            financing_points=trade["financing_points"],
        ),
    )


def cycle_journal(result, config, window):
    trades = [trade_note(t, config) | {"cycle_month": window["month"]} for t in result["trades"]]
    closed = [t for t in trades if t["profit_money"] is not None]
    profit = sum(t["profit_money"] for t in closed)
    assert abs(result["balance"] - result["initial_equity"] - profit) < 1e-6
    rejections = {}
    for d in result["entry_decisions"]:
        if not d["allowed"]:
            rejections[d["reason"]] = rejections.get(d["reason"], 0) + 1
    no_entry = None
    if not trades:
        no_entry = (
            "Tín hiệu bị chặn để giữ sàn vốn."
            if "initial_floor_admission" in rejections
            else "Không có tín hiệu được khớp trong chu kỳ này."
        )
    month = dict(
        month=window["month"],
        partial_month=window["partial_month"],
        entered_trades=len(trades),
        closed_trades=len(closed),
        wins=sum(t["outcome"] == "win" for t in closed),
        losses=sum(t["outcome"] == "loss" for t in closed),
        flat=sum(t["outcome"] == "flat" for t in closed),
        profit_money=profit,
        profit_r=result["total_r"],
        balance_start=result["initial_equity"],
        balance_end=result["balance"],
        equity_end=result["equity"],
        floating_money=result["equity"] - result["balance"],
        equity_profit_money=result["equity"] - result["initial_equity"],
        equity_profit_r=(result["equity"] - result["initial_equity"])
        / (0.01 * result["initial_equity"]),
        equity_observed_at=(result["equity_book"][-1]["time"] if result["equity_book"] else None),
        open_trades_end=result["unresolved_open_positions"],
        entry_rejections=rejections,
        no_entry_reason=no_entry,
        losses_exceeding_budget=sum(t["loss_exceeds_budget"] for t in trades),
        minimum_equity_bound=result["minimum_equity_bound"],
        floor_breached=result["minimum_equity_bound"] < 0.9 * result["initial_equity"] - 1e-6,
        uncertain_trades=result["uncertain_trades"],
        margin_breach_bars=result["margin_breach_bars"],
    )
    return month, trades
