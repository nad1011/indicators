"""Constrained research: causal filters, cost-budgeted lots and floating equity bounds.

This is historical simulation only. It does not implement an account protection
guarantee or terminal order placement.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from decimal import ROUND_FLOOR, Decimal
from zoneinfo import ZoneInfo

import numpy as np

from indicators.calendar import ObservedCalendar
from indicators.domain import stable_id
from indicators.market_data import quality_report


@dataclass(frozen=True)
class ExitRule:
    hours: int = 24
    flat_hour: int | None = None
    flat_minute: int = 0
    breakeven_r: float | None = None


@dataclass(frozen=True)
class Candidate:
    family: str = "sweep_mss_ifvg"
    threshold: int = 0
    session: str = "all"
    direction: str = "both"
    h1: str = "any"
    smt: str = "any"
    target_r: float | None = None
    hours: int = 24
    flat_hour: int | None = None

    breakeven_r: float | None = None

    @property
    def candidate_id(self):
        return stable_id("constrained-v1", self)


def matches(setup, candidate):
    total = setup.total or 0
    if candidate.smt == "no_bonus" and setup.smt_status == "divergent":
        total -= 20
    session = candidate.session
    if session == "NY_cash":
        t = setup.inversion_time.astimezone(ZoneInfo("America/New_York"))
        session_ok = (9, 30) <= (t.hour, t.minute) < (16, 0)
    elif session == "London_or_NY":
        session_ok = bool({"London", "New York"}.intersection(setup.sessions))
    else:
        session_ok = session == "all" or session in setup.sessions
    return (
        setup.quality == "valid"
        and total >= candidate.threshold
        and session_ok
        and (candidate.direction == "both" or setup.direction == candidate.direction)
        and (
            candidate.h1 == "any"
            or setup.h1_status == candidate.h1
            or (candidate.h1 == "not_opposed" and setup.h1_status in ("aligned", "neutral"))
        )
        and (candidate.smt in ("any", "no_bonus") or setup.smt_status == candidate.smt)
    )


def retarget(setup, target_r, spec):
    sign = 1 if setup.direction == "long" else -1
    stop_ticks = Decimal(str(setup.stop_loss)) / Decimal(str(spec.tick_size))
    stop_rounding = ROUND_FLOOR if sign == 1 else "ROUND_CEILING"
    stop = float(
        stop_ticks.to_integral_value(rounding=stop_rounding) * Decimal(str(spec.tick_size))
    )
    setup = replace(
        setup,
        stop_loss=stop,
        actual_rr=abs(setup.take_profit - setup.entry) / abs(setup.entry - stop),
    )
    if target_r is None:
        return setup
    risk = abs(setup.entry - stop)
    raw = setup.entry + sign * risk * target_r
    ticks = Decimal(str(raw)) / Decimal(str(spec.tick_size))
    # Reward reduced by rounding: floor for long, ceiling for short.
    rounded = ticks.to_integral_value(rounding=ROUND_FLOOR if sign == 1 else "ROUND_CEILING")
    target = float(rounded * Decimal(str(spec.tick_size)))
    return replace(setup, take_profit=target, actual_rr=abs(target - setup.entry) / risk)


def financing_points(start, end, direction, swap):
    if not swap:
        return 0.0
    day = datetime.combine(start.date() + timedelta(days=1), datetime.min.time(), UTC)
    charge = 0.0
    while day <= end:
        # Rollover weekday denotes the trading day ending at this midnight.
        weekday = (day - timedelta(seconds=1)).weekday()
        if weekday < 5:
            factor = 3 if weekday == swap.get("triple_weekday", 4) else 1
            charge += max(0, swap.get(direction, 0)) * factor
        day += timedelta(days=1)
    return charge


class CandleSeries:
    def __init__(self, bars):
        self.bars = bars
        self.by_close = {b.close_time: i for i, b in enumerate(bars)}
        self.opens = np.array([b.open for b in bars])
        self.highs = np.array([b.high for b in bars])
        self.lows = np.array([b.low for b in bars])
        self.closes = np.array([b.close for b in bars])
        self.unresolved = np.zeros(len(bars), dtype=bool)
        self.schedules = [()] * len(bars)
        known = {}
        calendar = ObservedCalendar()
        for i in range(1, len(bars)):
            if bars[i].open_time > bars[i - 1].close_time:
                left, right = bars[i - 1].close_time, bars[i].open_time
                self.unresolved[i] = not calendar.observe(left, right)
                if not self.unresolved[i]:
                    key = left.weekday() if right - left >= timedelta(days=1) else None
                    known[key] = (key, left.hour, left.minute)
            self.schedules[i] = tuple(known.values())

    def executable_deadline(self, i, entry, deadline):
        # Only repeated closures observed BEFORE this signal enter this schedule.
        for weekday, hour, minute in self.schedules[i]:
            day = entry.replace(hour=hour, minute=minute)
            while day <= deadline + timedelta(days=1):
                if entry <= day <= deadline and (
                    day.weekday() == weekday if weekday is not None else day.weekday() < 5
                ):
                    deadline = min(deadline, day - timedelta(minutes=5))
                day += timedelta(days=1)
        return deadline


def build_episode(setup, candles, spec, costs, exit_rule, swap=None):
    series = candles if isinstance(candles, CandleSeries) else CandleSeries(candles)
    i = series.by_close.get(setup.inversion_time)
    if i is None or i + 1 >= len(series.bars):
        return None
    first = series.bars[i + 1]
    if first.open_time != setup.inversion_time:
        return None
    sign = 1 if setup.direction == "long" else -1
    spread = costs.spread_points
    if costs.use_historical_spread:
        if first.spread is None or spec.point is None:
            return None
        spread += first.spread * spec.point
    entry = first.open + sign * (spread + costs.slippage_points)
    risk = sign * (entry - setup.stop_loss)
    reward = sign * (setup.take_profit - entry)
    if risk <= 0 or reward / risk < 1.2 - 1e-10:
        return None
    deadline = first.open_time + timedelta(hours=exit_rule.hours)
    if exit_rule.flat_hour is not None:
        ny_time = first.open_time.astimezone(ZoneInfo("America/New_York"))
        flat = ny_time.replace(hour=exit_rule.flat_hour, minute=exit_rule.flat_minute).astimezone(
            UTC
        )
        if first.open_time >= flat:
            return None
        deadline = min(deadline, flat)
    deadline = series.executable_deadline(i, first.open_time, deadline)
    if deadline <= first.open_time:
        return None
    if spec.money_per_point is None:
        raise ValueError("verified account-currency economics required for account drawdown")
    mpp = spec.money_per_point
    commission_points = costs.commission_per_lot / mpp
    reserve = financing_points(first.open_time, deadline, setup.direction, swap)
    budget_points = risk + costs.slippage_points + commission_points + reserve
    high_path, low_path = [], []
    active_stop = setup.stop_loss
    uncertain, exit_time, raw, reason = False, None, None, None
    for j in range(i + 1, min(len(series.bars), i + 2 + exit_rule.hours * 12)):
        bar = series.bars[j]
        at_open = False
        if j > i + 1 and series.unresolved[j]:
            raw, reason, uncertain, at_open = bar.open, "unresolved_gap_exit", True, True
        elif sign * (bar.open - active_stop) <= 0:
            raw, reason, at_open = bar.open, "gap_stop", True
        elif sign * (bar.open - setup.take_profit) >= 0:
            raw, reason, at_open = setup.take_profit, "gap_target", True
        elif bar.open_time >= deadline:
            raw, reason, at_open = bar.open, "time_exit_after_reopening", True
        else:
            stop_hit = bar.low <= active_stop if sign == 1 else bar.high >= active_stop
            target_hit = (
                bar.high >= setup.take_profit if sign == 1 else bar.low <= setup.take_profit
            )
            if stop_hit or target_hit:
                stop_reason = "breakeven_stop" if active_stop != setup.stop_loss else "stop_loss"
                raw, reason = (
                    (active_stop, stop_reason) if stop_hit else (setup.take_profit, "take_profit")
                )
            elif bar.close_time >= deadline:
                raw, reason = bar.close, "time_exit"
            elif j == len(series.bars) - 1:
                raw, reason = bar.close, "forced_end"
        mark_time = bar.open_time if at_open else bar.close_time
        swap_points = financing_points(first.open_time, mark_time, setup.direction, swap)
        friction = costs.slippage_points + commission_points + swap_points
        if at_open:
            high = low = sign * (raw - entry) - friction
        else:
            # Exit-bar extremes are bounds, not asserted intrabar paths.
            before_charge = financing_points(first.open_time, bar.open_time, setup.direction, swap)
            high_friction = costs.slippage_points + commission_points + before_charge
            high = (
                min(sign * ((bar.high if sign == 1 else bar.low) - entry), reward) - high_friction
            )
            low = (
                max(
                    sign * ((bar.low if sign == 1 else bar.high) - entry),
                    sign * (active_stop - entry),
                )
                - friction
            )
        high_path.append(high)
        low_path.append(low)
        if reason:
            exit_time = mark_time
            break
        if exit_rule.breakeven_r is not None:
            breakeven = entry + sign * (costs.slippage_points + commission_points + reserve)
            be_ticks = Decimal(str(breakeven)) / Decimal(str(spec.tick_size))
            be_rounding = "ROUND_CEILING" if sign == 1 else ROUND_FLOOR
            breakeven = float(
                be_ticks.to_integral_value(rounding=be_rounding) * Decimal(str(spec.tick_size))
            )
            if (
                sign * (bar.close - entry) >= exit_rule.breakeven_r * risk
                and sign * (bar.close - breakeven) > spec.tick_size
                and sign * (setup.take_profit - breakeven) > spec.tick_size
            ):
                # Arm after this candle closes; this stop only affects later bars.
                active_stop = breakeven
    if exit_time is None:
        return None
    actual_financing = financing_points(first.open_time, exit_time, setup.direction, swap)
    pnl_points = sign * (raw - entry) - costs.slippage_points - commission_points - actual_financing
    high_path.append(pnl_points)
    low_path.append(pnl_points)
    peaks = np.maximum.accumulate(np.maximum(high_path, 0))
    # Preserve only nondominated peak/trough pairs: exact conservative DD bound,
    # with little memory even for hundreds of bars per opportunity.
    pairs, lowest = [], float("inf")
    for peak, low in zip(reversed(peaks), reversed(low_path), strict=True):
        if low < lowest:
            pairs.append((float(peak), float(low)))
            lowest = low
    return dict(
        setup=setup,
        entry_time=first.open_time,
        exit_time=exit_time,
        entry_price=entry,
        exit_price=raw - sign * costs.slippage_points,
        exit_reason=reason,
        pnl_points=pnl_points,
        budget_points=budget_points,
        financing_points=actual_financing,
        financing_reserve_points=reserve,
        uncertain=uncertain or exit_time > deadline,
        deadline=deadline,
        peak_points=max(peaks),
        trough_points=min(low_path),
        dd_pairs=pairs,
        cost_scenario=costs.name,
    )


def simulate_episodes(
    episodes,
    spec,
    initial_equity=10000,
    risk_fraction=0.01,
    keep_trades=True,
    start=None,
    end=None,
    margin_rate=None,
):
    if risk_fraction != 0.01:
        raise ValueError("this research contract fixes risk at 1%")
    balance = peak = initial_equity
    max_dd = balance_dd = max_initial_loss = 0.0
    balance_peak, busy_until, skipped = initial_equity, None, 0
    trades, uncertain, count, wins, profits, losses = [], 0, 0, 0, 0.0, 0.0
    mpp = spec.money_per_point
    if mpp is None:
        raise ValueError("verified economics required")
    step = spec.volume_step
    total_r = 0.0
    execution_hash = hashlib.blake2b(digest_size=16)
    boundary_unresolved = reserve_breaches = skipped_margin = 0
    for ep in episodes:
        if ep is None or (start and ep["entry_time"] < start):
            continue
        if end and (ep["entry_time"] >= end or ep["deadline"] >= end):
            # Embargo uses the predeclared deadline, never future realized exit.
            continue
        if busy_until and ep["entry_time"] < busy_until:
            skipped += 1
            continue
        if end and ep["exit_time"] >= end:
            # A declared exit failed before the boundary. Quarantine the period
            # WITHOUT importing the later fill/P&L into its statistics.
            boundary_unresolved += 1
            busy_until = end
            continue
        # Conservative floating representation uses liquidation costs.
        raw_lots = min(balance * risk_fraction / (ep["budget_points"] * mpp), spec.volume_max)
        lots = int((raw_lots + 1e-12) / step) * step
        if lots < spec.volume_min or balance <= 0:
            continue
        if margin_rate is not None and lots * ep["entry_price"] * margin_rate > balance:
            skipped_margin += 1
            continue
        scale = lots * mpp
        for local_peak, local_low in ep["dd_pairs"]:
            pair_peak = max(peak, balance + local_peak * scale)
            pair_low = balance + local_low * scale
            max_dd = max(max_dd, 100 * (pair_peak - pair_low) / pair_peak)
        max_initial_loss = max(
            max_initial_loss,
            100 * (initial_equity - balance - ep["trough_points"] * scale) / initial_equity,
        )
        peak = max(peak, balance + ep["peak_points"] * scale)
        pnl = ep["pnl_points"] * scale
        risk_money = ep["budget_points"] * scale
        balance += pnl
        balance_peak = max(balance_peak, balance)
        balance_dd = max(balance_dd, 100 * (balance_peak - balance) / balance_peak)
        busy_until = ep["exit_time"]
        count += 1
        uncertain += ep["uncertain"]
        reserve_breaches += ep["financing_points"] > ep["financing_reserve_points"] + 1e-9
        wins += pnl > 0
        profits += max(0, pnl)
        losses += max(0, -pnl)
        total_r += pnl / risk_money
        execution_hash.update(
            f"{ep['setup'].setup_id}:{lots:.12g}:{ep['pnl_points']:.12g}:"
            f"{ep['budget_points']:.12g}".encode()
        )
        if keep_trades:
            s = ep["setup"]
            trades.append(
                dict(
                    setup_id=s.setup_id,
                    direction=s.direction,
                    entry_time=ep["entry_time"],
                    exit_time=ep["exit_time"],
                    entry_price=ep["entry_price"],
                    exit_price=ep["exit_price"],
                    stop_loss=s.stop_loss,
                    take_profit=s.take_profit,
                    exit_reason=ep["exit_reason"],
                    tier=s.tier,
                    total=s.total,
                    sessions=s.sessions,
                    h1_status=s.h1_status,
                    smt_status=s.smt_status,
                    lots=lots,
                    risk_money=risk_money,
                    pnl_money=pnl,
                    net_r=pnl / risk_money,
                    equity_after=balance,
                    outcome_uncertain=ep["uncertain"],
                    cost_scenario=ep["cost_scenario"],
                    financing_money=ep["financing_points"] * scale,
                    equity_peak_bound=peak,
                    equity_trough_bound=balance - pnl + ep["trough_points"] * scale,
                )
            )
    return dict(
        trades=trades,
        trade_count=count,
        uncertain_trades=uncertain + boundary_unresolved,
        boundary_unresolved=boundary_unresolved,
        risk_reserve_breaches=reserve_breaches,
        skipped_margin=skipped_margin,
        skipped_overlap=skipped,
        return_pct=100 * (balance / initial_equity - 1),
        total_r=total_r,
        max_equity_drawdown_pct_upper=max_dd,
        max_balance_drawdown_pct=balance_dd,
        max_loss_from_initial_pct=max(0, max_initial_loss),
        win_rate=wins / count if count else None,
        profit_factor=profits / losses if losses else None,
        sample_warning="fewer_than_30_trades" if count < 30 else None,
        execution_signature=execution_hash.hexdigest(),
    )


def acceptance(result, min_trades=30):
    reasons = []
    if result["max_equity_drawdown_pct_upper"] > 10:
        reasons.append("equity_drawdown_above_10pct")
    if result["max_loss_from_initial_pct"] > 10:
        reasons.append("initial_account_loss_above_10pct")
    if result["return_pct"] <= 0:
        reasons.append("nonpositive_return")
    if result["trade_count"] < min_trades:
        reasons.append("insufficient_trades")
    if result["uncertain_trades"]:
        reasons.append("unresolved_data_exposure")
    if result.get("risk_reserve_breaches"):
        reasons.append("financing_reserve_exceeded")
    return dict(passed=not reasons, reasons=reasons)


def coverage_gate(streams, start, end):
    required = {"NAS100_M5", "NAS100_H1", "SP500_M5", "SP500_H1"}
    reasons = []
    if not required <= set(streams):
        reasons.append("required_streams_missing")
    quality = {key: quality_report(bars, start, end) for key, bars in streams.items()}
    for key, report in quality.items():
        if report["status"] != "valid" or not report.get("coverage_complete"):
            reasons.append(key + "_incomplete_or_invalid")
        if key.endswith("H1") and sum(b.close_time <= start for b in streams[key]) < 100:
            reasons.append(key + "_insufficient_warmup")
    return dict(
        passed=not reasons,
        reasons=reasons,
        coverage=quality,
        limitations="interval holes still disclosed; exposed uncertain outcomes rejected",
    )


def frozen_winner(rows):
    return rows[0] if rows else None


def unique_shortlist(rows, limit=None):
    output, seen = [], set()
    for row in rows:
        signature = row["stress"]["execution_signature"]
        if signature in seen:
            continue
        seen.add(signature)
        output.append(row)
        if limit and len(output) >= limit:
            break
    return output
