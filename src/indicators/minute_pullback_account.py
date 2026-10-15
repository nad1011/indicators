"""Causal observed-minute-open entries with completed M5 defensive management."""

import math
from bisect import bisect_right
from collections import defaultdict
from dataclasses import replace
from datetime import timedelta
from decimal import ROUND_FLOOR, Decimal

from indicators.early_sweep_account import _quote as original_quote
from indicators.early_sweep_account import floor_admission, initialize
from indicators.h1_m5_capacity import NY
from indicators.h1_m5_management import observe, process_bar, rounded, spread_at
from indicators.research_search import financing_points
from indicators.structure_campaign import StructureCampaignLedger, _overlap, _region


def effective_costs(bar, spec, costs):
    if costs.name != "the5ers_historical_spread":
        return costs
    historical = bar.spread * spec.point if costs.use_historical_spread else 0
    return replace(costs, spread_points=max(costs.spread_points, 1.52 - historical))


def quote(state, bar, spec):
    original = state["costs"]
    state["costs"] = effective_costs(bar, spec, original)
    try:
        return original_quote(state, bar, spec)
    finally:
        state["costs"] = original


def execute(state, bar, spec, gap):
    original = state["costs"]
    state["costs"] = effective_costs(bar, spec, original)
    try:
        return process_bar(state, bar, spec, gap=gap)
    finally:
        state["costs"] = original


def manage_close(state, series, index, spec, observation=None):
    """Separate earlier close earns BE; delayed observations never backdate it."""
    bar, sign = series.bars[index], state["sign"]
    if bar.close_time <= state["entry_time"]:
        return
    event = observe(state, series, index, spec, "none", False)
    closing = bar.close + (
        spread_at(bar, spec, effective_costs(bar, spec, state["costs"])) if sign == -1 else 0
    )
    guard = (
        observation.open
        + (
            spread_at(observation, spec, effective_costs(observation, spec, state["costs"]))
            if sign == -1
            else 0
        )
        if observation is not None
        else closing
    )
    if state["prior_closed_above_one_r"] and event["liquidity_rejection"]:
        financing = (
            financing_points(
                state["entry_time"], observation.open_time, state["setup"].direction, state["swap"]
            )
            if observation is not None
            else state["financing_points"]
        )
        fee = state["costs"].slippage_points + state["commission_points"] + financing
        stop = rounded(state["entry_price"] + sign * fee, spec.tick_size, sign == 1)
        if sign * (stop - state["active_stop"]) > 0 and sign * (guard - stop) > spec.tick_size:
            state["active_stop"], state["stop_kind"] = stop, "breakeven_stop"
            state["management_updates"].append(
                dict(
                    armed_at=observation.open_time if observation is not None else bar.close_time,
                    source_close=bar.close_time,
                    kind="breakeven_stop",
                    stop=stop,
                    evidence=event,
                )
            )
    entry = Decimal(str(state["entry_price"]))
    risk = abs(entry - Decimal(str(state["initial_stop"])))
    state["prior_closed_above_one_r"] |= sign * (Decimal(str(closing)) - entry) > risk


def simulate(
    setups,
    minutes,
    m5series,
    spec,
    costs,
    swap,
    *,
    start=None,
    end=None,
    mode="pullback",
    campaign=True,
    initial_equity=10000,
    maximum_positions=6,
    margin_rate=0.04,
    target_r=2.25,
):
    if mode not in ("pullback", "market") or not isinstance(campaign, bool):
        raise ValueError("declared entry mode and campaign required")
    if spec.money_per_point is None or not math.isfinite(initial_equity) or initial_equity <= 0:
        raise ValueError("verified economics and positive equity required")
    if not 0 <= margin_rate <= 1 or maximum_positions < 1:
        raise ValueError("valid margin/capacity required")
    if any(a.close_time > b.open_time for a, b in zip(minutes, minutes[1:], strict=False)):
        raise ValueError("ordered nonoverlapping minutes required")
    bars = [
        b
        for b in minutes
        if (start is None or b.open_time >= start) and (end is None or b.close_time <= end)
    ]
    clocks = {b.open_time for b in bars}
    grouped = defaultdict(list)
    entries, trades, live, pending, book = [], [], [], [], []
    balance = equity = peak = minimum = initial_equity
    max_dd = total_r = max_margin = max_risk = margin_breaches = 0
    money = spec.money_per_point
    daily, monthly = {}, defaultdict(float)
    ledger = StructureCampaignLedger()
    m5closes = [b.close_time for b in m5series.bars]
    m5opens = [b.open_time for b in m5series.bars]
    managed = bisect_right(m5closes, bars[0].open_time) if bars else len(m5closes)

    def disposition(setup, clock, reason, **extra):
        d = dict(
            setup_id=setup.setup_id,
            source_close=setup.inversion_time,
            decision_time=clock,
            entry_equity=equity,
            allowed=False,
            reason=reason,
            **extra,
        )
        entries.append(d)
        return d

    for s in sorted(
        setups, key=lambda s: (s.inversion_time, s.details.get("execution_priority", s.setup_id))
    ):
        if (start is not None and s.inversion_time < start) or (
            end is not None and s.inversion_time >= end
        ):
            continue
        if s.inversion_time not in clocks:
            disposition(s, s.inversion_time, "source_open_unobserved")
        else:
            grouped[s.inversion_time].append(s)

    def realize(s):
        nonlocal balance, total_r
        s["pnl_money"] = s["pnl_points"] * s["lots"] * money
        s["net_r"] = s["pnl_money"] / s["entry_risk_budget_money"]
        balance += s["pnl_money"]
        total_r += s["net_r"]
        monthly[s["exit_time"].astimezone(NY).strftime("%Y-%m")] += s["net_r"]

    def manage_until(clock, observation=None):
        nonlocal managed
        while managed < len(m5closes) and m5closes[managed] <= clock:
            for s in live:
                manage_close(s, m5series, managed, spec, observation=observation)
            managed += 1

    for index, bar in enumerate(bars):
        date = bar.open_time.astimezone(NY).date().isoformat()
        if bar.open_time.astimezone(NY).weekday() < 5:
            daily.setdefault(date, 0)
        gap = index > 0 and bars[index - 1].close_time != bar.open_time
        # Old armed stops handle gaps before overdue completed-M5 information.
        for s in list(live):
            price = quote(s, bar, spec)[0]
            if (
                s["sign"] * (price - s["active_stop"]) <= 0
                or s["sign"] * (price - s["active_target"]) >= 0
            ):
                flat = replace(bar, high=bar.open, low=bar.open, close=bar.open)
                path = execute(s, flat, spec, gap)
                s["path"].append(path)
                realize(s)
                live.remove(s)
                open_equity = balance + sum(
                    quote(p, bar, spec)[1] * p["lots"] * money for p in live
                )
                book.append(
                    dict(
                        time=bar.open_time,
                        balance=balance,
                        equity=open_equity,
                        lower_equity_bound=open_equity,
                        upper_equity_bound=open_equity,
                        open_positions=len(live),
                        kind="open_gap_exit",
                    )
                )
        manage_until(bar.open_time, observation=bar)
        equity = balance + sum(quote(s, bar, spec)[1] * s["lots"] * money for s in live)
        minimum = min(minimum, equity)
        for s in list(pending):
            reason = (
                "native_minute_gap"
                if gap
                else "order_expired"
                if bar.open_time >= s.inversion_time + timedelta(minutes=30)
                else None
            )
            if reason:
                disposition(s, bar.open_time, reason)
                pending.remove(s)
        for s in grouped.get(bar.open_time, []):
            reason = None
            if date not in daily:
                reason = "outside_trading_weekday"
            elif campaign:
                reason = ledger.check_live(s, live) or ledger.check(s)
                if not reason and any(_overlap(_region(s), _region(p)) for p in pending):
                    reason = "pending_region_overlap"
            if reason:
                disposition(s, bar.open_time, reason)
            else:
                pending.append(s)
        accepted = False
        for setup in list(pending):
            actual_costs = effective_costs(bar, spec, costs)
            try:
                state = initialize(
                    setup, bar, spec, actual_costs, swap, target_r=target_r, stop_mode="regional"
                )
            except ValueError as exc:
                disposition(setup, bar.open_time, str(exc))
                pending.remove(setup)
                continue
            if (
                mode == "pullback"
                and state["sign"] * (state["entry_price"] - setup.details["pullback_price"]) > 1e-10
            ):
                continue
            pending.remove(setup)  # Exactly one admission attempt per trigger.
            decision = disposition(setup, bar.open_time, None)
            reason = "same_time_opportunity" if accepted else None
            if not reason and campaign:
                reason = ledger.check_live(setup, live) or ledger.check(setup)
            if not reason and len(live) >= maximum_positions:
                reason = "position_capacity"
            budget = equity * 0.01
            remaining = sum(quote(s, bar, spec)[2] * s["lots"] * money for s in live)
            if not reason and not floor_admission(equity, remaining, budget, initial_equity):
                reason = "initial_floor_admission"
            raw = min(spec.volume_max, budget / (state["budget_points"] * money))
            step = Decimal(str(spec.volume_step))
            lots = float((Decimal(str(raw)) / step).to_integral_value(rounding=ROUND_FLOOR) * step)
            if not reason and lots < spec.volume_min:
                reason = "minimum_lot_exceeds_risk"
            margin = (sum(s["lots"] for s in live) + lots) * bar.open * money * margin_rate
            if not reason and margin > equity:
                reason = "insufficient_margin"
            if reason:
                decision["reason"] = reason
                continue
            state.update(
                costs=costs,
                lots=lots,
                entry_equity=equity,
                entry_risk_budget_money=budget,
                planned_risk_money=state["budget_points"] * lots * money,
                entry_index=max(0, bisect_right(m5opens, bar.open_time) - 1),
                path=[],
            )
            if campaign:
                ledger.consume(setup, entered_at=bar.open_time)
            trades.append(state)
            live.append(state)
            daily[date] += 1
            accepted = True
            decision.update(
                allowed=True,
                reason="accepted",
                lots=lots,
                risk_budget_money=budget,
                planned_risk_money=state["planned_risk_money"],
                remaining_stop_loss_money=remaining,
                margin_money=margin,
            )
            max_margin = max(max_margin, margin)
            equity = balance + sum(quote(s, bar, spec)[1] * s["lots"] * money for s in live)
            max_risk = max(max_risk, sum(s["planned_risk_money"] for s in live) / equity)
        before, bounds = balance, []
        for s in list(live):
            path = execute(s, bar, spec, gap)
            s["path"].append(path)
            bounds.append((s, path))
            if path["exit"]:
                realize(s)
                live.remove(s)
        lower = before + sum(p["lower_points"] * s["lots"] * money for s, p in bounds)
        upper = before + sum(p["upper_points"] * s["lots"] * money for s, p in bounds)
        equity = balance + sum(
            p["mark_points"] * s["lots"] * money for s, p in bounds if not p["exit"]
        )
        peak, minimum = max(peak, upper, equity), min(minimum, lower, equity)
        max_dd = max(max_dd, (peak - min(lower, equity)) / peak * 100)
        # Positions that exit inside this minute still require intraminute margin.
        margin = sum(s["lots"] * bar.high * money * margin_rate for s, p in bounds)
        max_margin = max(max_margin, margin)
        margin_breaches += margin > min(lower, equity)
        manage_until(bar.close_time)
        if bounds or grouped.get(bar.open_time):
            book.append(
                dict(
                    time=bar.close_time,
                    balance=balance,
                    equity=equity,
                    lower_equity_bound=lower,
                    upper_equity_bound=upper,
                    open_positions=len(live),
                    margin_money=margin,
                )
            )
    for s in pending:
        disposition(s, end or bars[-1].close_time, "window_end_pending")
    for s in trades:
        s["unresolved_open"] = s["exit_time"] is None
    return dict(
        trade_count=len(trades),
        total_r=total_r,
        balance=balance,
        equity=equity,
        initial_equity=initial_equity,
        return_pct=(equity / initial_equity - 1) * 100,
        minimum_equity_bound=minimum,
        max_dd_pct=max_dd,
        max_loss_from_initial_pct=max(0, (initial_equity - minimum) / initial_equity * 100),
        trades=trades,
        entry_decisions=sorted(entries, key=lambda d: d["decision_time"]),
        equity_book=book,
        daily_counts=daily,
        monthly_r=dict(monthly),
        risk_budget_violations=sum(
            s["planned_risk_money"] > s["entry_risk_budget_money"] + 1e-8 for s in trades
        ),
        realized_loss_budget_violations=sum(
            s.get("pnl_money", 0) < -s["entry_risk_budget_money"] - 1e-6 for s in trades
        ),
        gross_profit_exit_violations=sum(
            s.get("exit_reason") == "take_profit" and s["gross_exit_r"] < target_r - 1e-8
            for s in trades
        ),
        partial_profit_exits=0,
        management_violations=0,
        risk_reserve_breaches=0,
        unresolved_open_positions=len(live),
        uncertain_trades=sum(s["uncertain"] for s in trades),
        trades_with_accrued_financing=sum(s["financing_points"] > 0 for s in trades),
        maximum_margin_money=max_margin,
        margin_breach_bars=margin_breaches,
        maximum_initial_open_risk_fraction=max_risk,
        sizing_version="observed-minute-open-v1",
        advisory=dict(
            peak_drawdown_is_ohlc_bound=True, mixed_direction_minima_not_simultaneously_proven=True
        ),
    )
