"""Fixed account with an extra executable confirmed-retest price admission."""

import math
from collections import defaultdict
from dataclasses import replace
from decimal import ROUND_FLOOR, Decimal

from indicators.earned_management import exact_spread
from indicators.fixed_liquidity_management import manage
from indicators.h1_m5_capacity import NY
from indicators.h1_m5_management import initialize as original_initialize
from indicators.h1_m5_management import process_bar, spread_at
from indicators.protected_additions import POLICIES, addition_admission
from indicators.recent_ict_capacity import simulate as baseline_simulate
from indicators.research_search import financing_points
from indicators.structure_campaign import StructureCampaignLedger as CampaignLedger
from indicators.value_reversion import cash_clock


def initialize(setup, first, spec, costs, swap, **kwargs):
    # The old initializer uses ATR only for the buffer. Use a local proxy there;
    # management receives the original Setup/ATR so its evidence is unchanged.
    fraction = setup.details.get("region_buffer_atr", 0.05)
    proxy = replace(
        setup,
        details=setup.details
        | dict(atr_inversion=setup.details["atr_inversion"] * fraction / 0.05),
    )
    if kwargs.get("target_r", 2.25) != 2.25 or kwargs.get("stop_mode") != "regional":
        raise ValueError("fixed2.25R and structural regional stop required")
    state = original_initialize(proxy, first, spec, costs, swap, **kwargs)
    state["setup"] = setup
    evidence = setup.details.get("retest_evidence")
    if evidence is not None:
        entry = (
            Decimal(str(first.open))
            + (exact_spread(first, spec, costs) if state["sign"] == 1 else Decimal(0))
            + state["sign"] * Decimal(str(costs.slippage_points))
        )
        improvement = state["sign"] * (Decimal(str(evidence["parent_reference"])) - entry)
        if improvement < Decimal(str(spec.tick_size)):
            raise ValueError("open_loses_retest_price_improvement")
    state["financing_reserve_days"] = 0
    state["financing_reserve_points"] = 0.0
    state["budget_points"] = (
        state["gross_risk_points"] + costs.slippage_points + state["commission_points"]
    )
    rule = setup.details["execution_rule"]
    cash_only = rule["cash_only"] if isinstance(rule, dict) else rule.cash_only
    if cash_only and not cash_clock(first.open_time):
        raise ValueError("outside_cash_entry_window")
    return state


def floor_admission(equity, remaining_stop_loss, new_risk, initial_equity):
    return equity - remaining_stop_loss - new_risk >= 0.9 * initial_equity - 1e-8


def _quote(state, bar, spec):
    sign = state["sign"]
    price = bar.open + (spread_at(bar, spec, state["costs"]) if sign == -1 else 0)
    financing = financing_points(
        state["entry_time"], bar.open_time, state["setup"].direction, state["swap"]
    )
    fee = state["costs"].slippage_points + state["commission_points"] + financing
    mark = sign * (price - state["entry_price"]) - fee
    stop_fee = (
        state["costs"].slippage_points
        + state["commission_points"]
        + max(financing, state["financing_reserve_points"])
    )
    stopped = sign * (state["active_stop"] - state["entry_price"]) - stop_fee
    return price, mark, max(0, mark - stopped)


def simulate(
    setups,
    series,
    spec,
    costs,
    swap,
    *,
    target_r=2.25,
    stop_mode="regional",
    maximum_positions=1,
    support_mode="none",
    trailing=False,
    initial_equity=10000,
    minimum_extension_r=1,
    be_mode="liquidity",
    addition_policy="control",
    margin_rate=0.04,
    start=None,
    end=None,
    campaign=False,
):
    if (
        target_r != 2.25
        or stop_mode != "regional"
        or support_mode != "none"
        or trailing is not False
        or be_mode != "liquidity"
        or type(minimum_extension_r) is not int
        or minimum_extension_r != 1
    ):
        raise ValueError("fixed2.25R, structural SL and liquidity-rejection BE required")
    if not campaign:
        return baseline_simulate(
            setups,
            series,
            spec,
            costs,
            swap,
            target_r=target_r,
            stop_mode=stop_mode,
            maximum_positions=maximum_positions,
            support_mode=support_mode,
            trailing=trailing,
            initial_equity=initial_equity,
            minimum_extension_r=minimum_extension_r,
            be_mode=be_mode,
            addition_policy=addition_policy,
            margin_rate=margin_rate,
            start=start,
            end=end,
        )
    ledger = CampaignLedger()
    if addition_policy not in POLICIES:
        raise ValueError("declared addition policy required")
    if be_mode not in ("either", "liquidity", "fvg_pullback"):
        raise ValueError("declared selective BE mode required")
    if be_mode != "either" and minimum_extension_r is None:
        raise ValueError("selective BE requires exact earned manager")
    if minimum_extension_r is not None and (
        type(minimum_extension_r) is not int or minimum_extension_r not in (1, 2)
    ):
        raise ValueError("declared earned extension threshold required")
    if type(maximum_positions) is not int or maximum_positions not in (1, 2, 3, 6):
        raise ValueError("declared maximum positions required")
    if spec.money_per_point is None or not math.isfinite(initial_equity) or initial_equity <= 0:
        raise ValueError("verified economics and positive equity required")
    if not 0 <= margin_rate <= 1 or not math.isfinite(target_r) or target_r <= 0:
        raise ValueError("valid margin and gross target required")
    grouped = defaultdict(list)
    for setup in sorted(
        setups,
        key=lambda s: (
            s.inversion_time,
            s.details.get("execution_priority", s.details.get("parent_setup_id", s.setup_id)),
        ),
    ):
        previous = series.by_close.get(setup.inversion_time)
        if (
            previous is not None
            and previous + 1 < len(series.bars)
            and series.bars[previous + 1].open_time == setup.inversion_time
        ):
            grouped[setup.inversion_time].append(setup)
    balance, equity, peak, minimum, max_dd = (initial_equity,) * 4 + (0,)
    trades, live, entries, book = [], [], [], []
    daily, monthly = {}, defaultdict(float)
    total_r = max_planned_risk = max_margin = 0
    risk_violations = gross_violations = margin_breaches = 0
    money = spec.money_per_point

    def realize(state):
        nonlocal balance, total_r, gross_violations
        pnl = state["pnl_points"] * state["lots"] * money
        state["pnl_money"] = pnl
        state["net_r"] = pnl / state["entry_risk_budget_money"]
        balance += pnl
        total_r += state["net_r"]
        monthly[state["exit_time"].astimezone(NY).strftime("%Y-%m")] += state["net_r"]
        if state["exit_reason"] == "take_profit" and state["gross_exit_r"] < target_r - 1e-8:
            gross_violations += 1

    for index, bar in enumerate(series.bars):
        if (start and bar.open_time < start) or (end and bar.open_time >= end):
            continue
        date = bar.open_time.astimezone(NY).date().isoformat()
        if bar.open_time.astimezone(NY).weekday() < 5:
            daily.setdefault(date, 0)
        gap = index > 0 and bool(series.unresolved[index])
        # Gap fills known at this open may fund another entry; later intrabar fills cannot.
        for state in list(live):
            price, _, _ = _quote(state, bar, spec)
            if (
                state["sign"] * (price - state["active_stop"]) <= 0
                or state["sign"] * (price - state["active_target"]) >= 0
            ):
                from dataclasses import replace

                flat = replace(bar, high=bar.open, low=bar.open, close=bar.open)
                path = process_bar(state, flat, spec, gap=gap)
                state["path"].append(path)
                realize(state)
                live.remove(state)
                open_equity = balance + sum(
                    _quote(s, bar, spec)[1] * s["lots"] * money for s in live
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
        quotes = [_quote(state, bar, spec) for state in live]
        equity = balance + sum(q[1] * s["lots"] * money for s, q in zip(live, quotes, strict=True))
        minimum = min(minimum, equity)
        accepted_here = False
        for setup in grouped.get(bar.open_time, []):
            if date not in daily:
                continue
            decision = dict(
                setup_id=setup.setup_id,
                decision_time=bar.open_time,
                entry_equity=equity,
                allowed=False,
                reason=None,
            )
            entries.append(decision)
            if accepted_here:
                decision["reason"] = "same_time_opportunity"
                continue
            campaign_reason = ledger.check_live(setup, live) or ledger.check(setup)
            if campaign_reason:
                decision["reason"] = campaign_reason
                continue
            if len(live) >= maximum_positions:
                decision["reason"] = "position_capacity"
                continue
            admission = addition_admission(live, setup, bar, spec, addition_policy)
            decision["addition_admission"] = admission
            if not admission["allowed"]:
                decision["reason"] = admission["reason"]
                continue
            try:
                state = initialize(
                    setup, bar, spec, costs, swap, target_r=target_r, stop_mode=stop_mode
                )
            except ValueError as exc:
                decision["reason"] = str(exc)
                continue
            budget = equity * 0.01
            remaining = sum(_quote(s, bar, spec)[2] * s["lots"] * money for s in live)
            if not floor_admission(equity, remaining, budget, initial_equity):
                decision["reason"] = "initial_floor_admission"
                continue
            raw_lots = min(spec.volume_max, budget / (state["budget_points"] * money))
            step = Decimal(str(spec.volume_step))
            lots = float(
                (Decimal(str(raw_lots)) / step).to_integral_value(rounding=ROUND_FLOOR) * step
            )
            if lots < spec.volume_min:
                decision["reason"] = "minimum_lot_exceeds_risk"
                continue
            margin = (sum(s["lots"] for s in live) + lots) * bar.open * money * margin_rate
            if margin > equity:
                decision["reason"] = "insufficient_margin"
                continue
            max_margin = max(max_margin, margin)
            planned = state["budget_points"] * lots * money
            risk_violations += planned > budget + 1e-8
            state.update(
                lots=lots,
                entry_equity=equity,
                entry_risk_budget_money=budget,
                planned_risk_money=planned,
                entry_index=index,
                path=[],
                addition_admission=admission,
            )
            ledger.consume(setup)
            live.append(state)
            trades.append(state)
            accepted_here = True
            daily[date] += 1
            decision.update(
                allowed=True,
                lots=lots,
                planned_risk_money=planned,
                risk_budget_money=budget,
                remaining_stop_loss_money=remaining,
                margin_money=margin,
            )
            # Include this new position's initial spread and estimated exit fees in next mark.
            equity = balance + sum(_quote(s, bar, spec)[1] * s["lots"] * money for s in live)
            max_planned_risk = max(
                max_planned_risk, sum(s["planned_risk_money"] for s in live) / equity
            )
        before = balance
        bounds = []
        for state in list(live):
            path = process_bar(state, bar, spec, gap=gap)
            state["path"].append(path)
            bounds.append((state, path))
            if path["exit"]:
                realize(state)
                live.remove(state)
            else:
                manage(
                    state, series, index, spec, support_mode, trailing, minimum_extension_r, be_mode
                )
        lower = before + sum(p["lower_points"] * s["lots"] * money for s, p in bounds)
        upper = before + sum(p["upper_points"] * s["lots"] * money for s, p in bounds)
        equity = balance + sum(
            p["mark_points"] * s["lots"] * money for s, p in bounds if not p["exit"]
        )
        peak = max(peak, upper, equity)
        minimum = min(minimum, lower, equity)
        max_dd = max(max_dd, (peak - min(lower, equity)) / peak * 100)
        margin = sum(s["lots"] * bar.high * money * margin_rate for s, p in bounds)
        max_margin = max(max_margin, margin)
        margin_breaches += margin > min(lower, equity)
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
    for state in trades:
        state["unresolved_open"] = state["exit_time"] is None
    return dict(
        trade_count=len(trades),
        total_r=total_r,
        return_pct=(equity / initial_equity - 1) * 100,
        balance=balance,
        equity=equity,
        initial_equity=initial_equity,
        max_loss_from_initial_pct=max(0, (initial_equity - minimum) / initial_equity * 100),
        max_dd_pct=max_dd,
        minimum_equity_bound=minimum,
        trades=trades,
        entry_decisions=entries,
        equity_book=book,
        daily_counts=daily,
        monthly_r=dict(monthly),
        risk_budget_violations=int(risk_violations),
        partial_profit_exits=0,
        gross_profit_exit_violations=gross_violations,
        management_violations=0,
        unresolved_open_positions=len(live),
        uncertain_trades=sum(s["uncertain"] for s in trades),
        risk_reserve_breaches=0,
        trades_with_accrued_financing=sum(s["financing_points"] > 0 for s in trades),
        realized_loss_budget_violations=sum(
            s.get("pnl_money", 0) < -s["entry_risk_budget_money"] - 1e-6 for s in trades
        ),
        sizing_version="regional-stop-fill-cost-budget-v3",
        maximum_margin_money=max_margin,
        margin_breach_bars=margin_breaches,
        maximum_initial_open_risk_fraction=max_planned_risk,
        advisory=dict(
            peak_drawdown_is_ohlc_bound=True,
            mixed_direction_minima_not_simultaneously_proven=True,
            mean_net_r_per_trade=total_r / len(trades) if trades else None,
        ),
    )
