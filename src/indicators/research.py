"""Conservative OHLC simulations and comparative research orchestration."""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass, field, replace
from decimal import ROUND_FLOOR, Decimal

import pandas as pd

from indicators.calendar import ObservedCalendar
from indicators.domain import Setup, StrategyConfig, SymbolSpec, stable_id, utc
from indicators.fvg import (
    average_true_range,
    detect_fvg_from_bars,
    higher_timeframe_bias,
    maybe_resolve_fvg,
)
from indicators.sessions import session_labels
from indicators.strategies import is_friday_flat_time, is_ny_session
from indicators.strategy_core import replay


@dataclass(frozen=True)
class Costs:
    name: str = "zero"
    spread_points: float = 0
    slippage_points: float = 0
    commission_per_lot: float = 0
    use_historical_spread: bool = False
    broker_verified: bool = False

    def __post_init__(self):
        if not self.name or any(
            not math.isfinite(v) or v < 0
            for v in (self.spread_points, self.slippage_points, self.commission_per_lot)
        ):
            raise ValueError("costs must be finite and nonnegative")


@dataclass
class SimulationResult:
    trades: list = field(default_factory=list)
    skipped: list = field(default_factory=list)
    setups: list = field(default_factory=list)


@dataclass
class ResearchResult:
    setups: dict
    trades: list
    skipped: list
    statistics: list
    sensitivity: list
    start: object
    end: object
    holdout_start: object
    config: StrategyConfig
    spec: SymbolSpec
    costs: list
    warnings: list = field(default_factory=list)
    lifecycle_events: dict = field(default_factory=dict)


def simulate(
    setups,
    candles,
    execution="reference_close",
    costs=None,
    spec=None,
    start=None,
    end=None,
    variant="new_as",
    config=None,
):
    if execution not in ("reference_close", "next_open"):
        raise ValueError("unsupported execution")
    costs, spec, config = costs or Costs(), spec or SymbolSpec(), config or StrategyConfig()
    result = SimulationResult()
    if not candles:
        return result
    start = utc(start) if start else candles[0].open_time
    end = utc(end) if end else candles[-1].close_time
    by_time = defaultdict(list)
    for setup in setups:
        if start <= setup.inversion_time <= end:
            by_time[setup.inversion_time].append(setup)
    position = None
    pending = []
    equity = config.initial_equity
    daily = defaultdict(int)
    mpp = spec.money_per_point
    legacy_scanner = LegacyScanner(candles, True) if variant == "legacy_original" else None
    sim_calendar = ObservedCalendar()
    previous = None
    legacy_held_until = None
    uncertain_equity = False
    for warm in candles:
        if warm.close_time >= start:
            break
        if previous is not None and warm.open_time > previous.close_time:
            sim_calendar.observe(previous.close_time, warm.open_time)
        previous = warm

    def skip(setup, reason):
        result.skipped.append(
            dict(
                setup_id=setup.setup_id,
                variant=variant,
                execution=execution,
                cost_scenario=costs.name,
                time=setup.inversion_time.isoformat(),
                reason=reason,
            )
        )

    def enter(setup, bar, base, time):
        nonlocal equity
        sign = 1 if setup.direction == "long" else -1
        if variant in ("new_as", "smt_ablation") and not setup.eligible:
            skip(setup, "below_threshold")
            return None
        if setup.quality != "valid":
            skip(setup, "invalid_data_quality")
            return None
        spread = costs.spread_points
        if costs.use_historical_spread:
            if bar.spread is None or spec.point is None:
                skip(setup, "historical_spread_unavailable")
                return None
            spread += bar.spread * spec.point
        fill = base + sign * (spread + costs.slippage_points)
        risk = sign * (fill - setup.stop_loss)
        reward = sign * (setup.take_profit - fill)
        if risk <= 0 or reward <= 0:
            skip(setup, "entry_beyond_stop_or_target")
            return None
        if reward / risk < 1.2 - 1e-10:
            skip(
                setup,
                "delayed_rr_below_minimum"
                if execution == "next_open"
                else "cost_adjusted_rr_below_minimum",
            )
            return None
        if costs.commission_per_lot and mpp is None:
            skip(setup, "commission_currency_economics_unavailable")
            return None
        lots = None
        initial_money = None
        if mpp is not None:
            raw = equity * config.risk_fraction / (risk * mpp)
            step = Decimal(str(spec.volume_step))
            lots = float(
                (Decimal(str(min(raw, spec.volume_max))) / step).to_integral_value(
                    rounding=ROUND_FLOOR
                )
                * step
            )
            if lots < spec.volume_min:
                skip(setup, "lot_below_minimum")
                return None
            initial_money = lots * mpp * risk
        if variant == "legacy_original":
            if legacy_held_until and setup.fvg_time and setup.fvg_time <= legacy_held_until:
                skip(setup, "legacy_zone_created_while_position_open")
                return None
            if not is_ny_session(setup.inversion_time) or is_friday_flat_time(setup.inversion_time):
                skip(setup, "legacy_session_filter")
                return None
            if daily[setup.inversion_time.date()] >= 2:
                skip(setup, "legacy_daily_limit")
                return None
            daily[setup.inversion_time.date()] += 1
        return dict(
            setup=setup,
            sign=sign,
            entry=fill,
            base_entry=base,
            risk=risk,
            lots=lots,
            initial_money=initial_money,
            entry_time=time,
            spread=spread,
            mfe=0.0,
            mae=0.0,
            mfe_upper=0.0,
            mae_upper=0.0,
        )

    def exit_position(
        pos, bar, raw, reason, ambiguous=False, full_range=False, at_open=False, uncertain=False
    ):
        nonlocal equity, uncertain_equity
        setup, sign, risk = pos["setup"], pos["sign"], pos["risk"]
        fill = raw - sign * costs.slippage_points
        commission = costs.commission_per_lot * (pos["lots"] or 0)
        gross_r = sign * (raw - pos["base_entry"]) / risk
        net_r = sign * (fill - pos["entry"]) / risk - (
            commission / pos["initial_money"] if pos["initial_money"] else 0
        )
        pnl = net_r * pos["initial_money"] if pos["initial_money"] is not None else None
        if pnl is not None and not uncertain:
            equity += pnl
        if uncertain:
            uncertain_equity = True
        known = [bar.open, raw] if not full_range else [bar.high, bar.low]
        known_fav = max(0.0, max(sign * (p - pos["entry"]) / risk for p in known))
        known_adv = max(0.0, max(-sign * (p - pos["entry"]) / risk for p in known))
        full_fav = max(0.0, max(sign * (p - pos["entry"]) / risk for p in [bar.high, bar.low]))
        full_adv = max(0.0, max(-sign * (p - pos["entry"]) / risk for p in [bar.high, bar.low]))
        lower_mfe = max(pos["mfe"], known_fav)
        lower_mae = max(pos["mae"], known_adv)
        upper_mfe = max(lower_mfe, pos["mfe_upper"], full_fav if not at_open else known_fav)
        upper_mae = max(lower_mae, pos["mae_upper"], full_adv if not at_open else known_adv)
        exit_time = bar.open_time if at_open else bar.close_time
        result.trades.append(
            dict(
                trade_id=stable_id(variant, execution, costs.name, setup.setup_id),
                setup_id=setup.setup_id,
                variant=variant,
                execution=execution,
                cost_scenario=costs.name,
                direction=setup.direction,
                sweep_time=setup.sweep_time,
                mss_time=setup.mss_time,
                fvg_time=setup.fvg_time,
                inversion_time=setup.inversion_time,
                entry_time=pos["entry_time"],
                exit_time=exit_time,
                exit_time_precision="bar_open" if at_open else "bar_close_bound",
                tier=setup.tier,
                total=setup.total,
                score=setup.score,
                level_sources=setup.level_sources,
                smt_status=setup.smt_status,
                h1_status=setup.h1_status,
                sessions=setup.sessions,
                reference_entry=setup.entry,
                reference_sl=setup.stop_loss,
                reference_tp=setup.take_profit,
                entry_price=pos["entry"],
                exit_price=fill,
                initial_risk_points=risk,
                initial_risk_money=pos["initial_money"],
                lots=pos["lots"],
                actual_rr=(abs(setup.take_profit - pos["entry"]) / risk),
                spread_points=pos["spread"],
                slippage_points_per_fill=costs.slippage_points,
                commission_money=commission if mpp else None,
                gross_r=gross_r,
                net_r=net_r,
                cost_r=gross_r - net_r,
                pnl_money=pnl,
                account_currency=spec.account_currency if mpp else None,
                mode="money" if mpp else "R-only",
                equity_after=equity if mpp else None,
                initial_equity=config.initial_equity if mpp else None,
                exit_reason=reason,
                holding_minutes=(exit_time - pos["entry_time"]).total_seconds() / 60,
                mfe_lower_r=lower_mfe,
                mfe_upper_r=upper_mfe,
                mae_lower_r=lower_mae,
                mae_upper_r=upper_mae,
                excursion_precision="exact" if full_range or at_open else "exit_bar_bounds",
                ambiguous_intrabar=ambiguous,
                outcome_uncertain=uncertain,
                equity_conditional_on_missing_data=uncertain_equity,
                warnings=setup.warnings + (("unresolved_gap_outcome",) if uncertain else ()),
                cost_label="verified_cost_model"
                if costs.broker_verified
                else "research_cost_assumption",
            )
        )

    selected = [b for b in candles if start <= b.close_time <= end]
    for index, bar in enumerate(selected):
        gap_valid = True
        if previous is not None and bar.open_time > previous.close_time:
            gap_valid = sim_calendar.observe(previous.close_time, bar.open_time)
            if position and not gap_valid:
                exit_position(
                    position, bar, bar.open, "unresolved_gap_exit", at_open=True, uncertain=True
                )
                position = None
        if pending:
            for setup in pending:
                if position:
                    skip(setup, "position_open")
                elif bar.open_time != setup.inversion_time:
                    skip(setup, "next_bar_gap_unresolved")
                else:
                    position = enter(setup, bar, bar.open, bar.open_time)
            pending = []
        if position:
            setup, sign = position["setup"], position["sign"]
            stop, target = setup.stop_loss, setup.take_profit
            if sign * (bar.open - stop) <= 0:
                exit_position(position, bar, bar.open, "gap_stop", at_open=True)
                position = None
            elif sign * (bar.open - target) >= 0:
                # Favorable gaps are conservatively filled at the target, not the better open.
                exit_position(position, bar, target, "gap_target", at_open=True)
                position = None
            else:
                stop_hit = bar.low <= stop if sign == 1 else bar.high >= stop
                target_hit = bar.high >= target if sign == 1 else bar.low <= target
                if stop_hit or target_hit:
                    exit_position(
                        position,
                        bar,
                        stop if stop_hit else target,
                        "stop_loss" if stop_hit else "take_profit",
                        stop_hit and target_hit,
                    )
                    position = None
                elif variant == "legacy_original" and is_friday_flat_time(bar.close_time):
                    exit_position(position, bar, bar.close, "legacy_friday_flat", full_range=True)
                    position = None
                else:
                    fav = max(
                        0.0,
                        max(
                            sign * (p - position["entry"]) / position["risk"]
                            for p in (bar.high, bar.low)
                        ),
                    )
                    adv = max(
                        0.0,
                        max(
                            -sign * (p - position["entry"]) / position["risk"]
                            for p in (bar.high, bar.low)
                        ),
                    )
                    position["mfe"] = position["mfe_upper"] = max(position["mfe"], fav)
                    position["mae"] = position["mae_upper"] = max(position["mae"], adv)
        if variant == "legacy_original" and position:
            legacy_held_until = bar.close_time
        if legacy_scanner:
            candidate = legacy_scanner.on_bar(bar, position is not None)
            current = [candidate] if candidate else []
            result.setups.extend(current)
        else:
            current = by_time.get(bar.close_time, [])
        for setup in sorted(current, key=lambda s: s.setup_id):
            if position:
                skip(setup, "position_open")
            elif execution == "next_open":
                pending.append(setup)
            else:
                position = enter(setup, bar, setup.entry, bar.close_time)
        if index == len(selected) - 1 and position:
            # A close-entry on the last candle has no intrabar exposure.
            at_entry_close = position["entry_time"] == bar.close_time
            exit_bar = (
                replace(bar, open=bar.close, high=bar.close, low=bar.close)
                if at_entry_close
                else bar
            )
            exit_position(position, exit_bar, bar.close, "forced_end", full_range=True)
            position = None
        previous = bar
    for setup in pending:
        skip(setup, "no_next_bar")
    return result


def metrics(trades):
    original_count = len(trades)
    uncertain = sum(bool(t.get("outcome_uncertain")) for t in trades)
    trades = [t for t in trades if not t.get("outcome_uncertain")]
    n = len(trades)
    values = [t["net_r"] for t in trades]
    gain = sum(v for v in values if v > 0)
    loss = -sum(v for v in values if v < 0)
    equity, peak, drawdown = 0.0, 0.0, 0.0
    for value in values:
        equity += value
        peak = max(peak, equity)
        drawdown = max(drawdown, peak - equity)
    money = [t.get("pnl_money") for t in trades]
    monetary = bool(n and all(v is not None for v in money))
    initial = trades[0].get("initial_equity") if n else None
    money_equity = money_peak = initial or 0
    money_dd, pct_dd = 0.0, 0.0
    for amount in money if monetary else []:
        money_equity += amount
        money_peak = max(money_peak, money_equity)
        money_dd = max(money_dd, money_peak - money_equity)
        if money_peak > 0:
            pct_dd = max(pct_dd, 100 * (money_peak - money_equity) / money_peak)
    return dict(
        trades=original_count,
        evaluated_trades=n,
        uncertain_trades=uncertain,
        total_r=sum(values),
        win_rate=sum(v > 0 for v in values) / n if n else None,
        expectancy_r=sum(values) / n if n else None,
        profit_factor=gain / loss if loss else None,
        profit_factor_reason=None if loss else "no_losing_trades" if n else "no_trades",
        max_drawdown_r=drawdown,
        mean_holding_minutes=sum(t["holding_minutes"] for t in trades) / n if n else None,
        pnl_money=sum(money) if n and all(v is not None for v in money) else None,
        account_currency=trades[0].get("account_currency") if monetary else None,
        return_pct=100 * sum(money) / initial if monetary and initial else None,
        max_drawdown_money=money_dd if monetary else None,
        max_drawdown_pct=pct_dd if monetary and initial else None,
        sample_warning="fewer_than_30_trades" if n < 30 else None,
        ambiguous_intrabar=sum(bool(t.get("ambiguous_intrabar")) for t in trades),
        forced_exits=sum(t.get("exit_reason") == "forced_end" for t in trades),
    )


def _frame(candles):
    return pd.DataFrame(
        [
            dict(Open=b.open, High=b.high, Low=b.low, Close=b.close, Volume=b.volume)
            for b in candles
        ],
        index=pd.DatetimeIndex([b.close_time for b in candles]),
    )


def ifvg_control(candles, use_bias=False):
    if not candles:
        return []
    scanner = LegacyScanner(candles, use_bias)
    output = []
    for bar in candles:
        candidate = scanner.on_bar(bar, False)
        if candidate:
            output.append(candidate)
    return output


class LegacyScanner:
    """Existing single-zone IFVG primitive, with execution-aware legacy lifecycle.

    Precompute only causal ATR and original resampled H1. Pivot windows are tiny;
    no repeated pandas slicing over 72 bars on every historical event.
    """

    def __init__(self, candles, use_bias=True):
        self.candles = candles
        self.index_by_time = {bar.close_time: i for i, bar in enumerate(candles)}
        frame = _frame(candles)
        self.atr = average_true_range(frame.High, frame.Low, frame.Close).tolist()
        self.bias = higher_timeframe_bias(frame.Open, frame.High, frame.Low, frame.Close).tolist()
        self.use_bias = use_bias
        self.active_zone = None
        self.levels = []
        self.calendar = ObservedCalendar()
        self.previous = None

    def on_bar(self, bar, position_open):
        index = self.index_by_time[bar.close_time]
        if (
            self.previous
            and bar.open_time > self.previous.close_time
            and not self.calendar.observe(self.previous.close_time, bar.open_time)
        ):
            self.active_zone = None
            self.levels = []
        self.previous = bar
        if index >= 4:
            window = self.candles[index - 4 : index + 1]
            if all(
                self.calendar.known(a.close_time, b.open_time)
                for a, b in zip(window, window[1:], strict=False)
            ):
                center = window[2]
                if center.low <= min(b.low for b in window):
                    self.levels.append((index - 2, "low", center.low))
                if center.high >= max(b.high for b in window):
                    self.levels.append((index - 2, "high", center.high))
        self.levels = [level for level in self.levels if level[0] >= index - 70]
        if position_open or (self.use_bias and is_friday_flat_time(bar.close_time)):
            self.active_zone = None
            return None
        candidate = None
        if self.active_zone and index > self.active_zone.created_bar:
            zone = self.active_zone
            if index - zone.created_bar > 30:
                self.active_zone = None
            else:
                side = "short" if zone.direction == "bullish" else "long"
                support = next((p for _, s, p in reversed(self.levels) if s == "low"), None)
                resistance = next((p for _, s, p in reversed(self.levels) if s == "high"), None)
                targets = [
                    p
                    for _, s, p in self.levels
                    if s == ("high" if side == "long" else "low")
                    and (p > bar.close if side == "long" else p < bar.close)
                ]
                target = (min(targets) if side == "long" else max(targets)) if targets else None
                plan, self.active_zone = maybe_resolve_fvg(
                    zone,
                    bar_index=index,
                    high=bar.high,
                    low=bar.low,
                    close=bar.close,
                    atr=self.atr[index],
                    risk_reward=2,
                    stop_buffer_atr=0.1,
                    bias=self.bias[index] if self.use_bias else 0,
                    support_level=support,
                    resistance_level=resistance,
                    liquidity_target=target,
                )
                if plan:
                    candidate = Setup(
                        stable_id("legacy_ifvg", bar.symbol, side, bar.close_time),
                        bar.symbol,
                        side,
                        bar.close_time,
                        plan.entry,
                        plan.stop_loss,
                        plan.take_profit,
                        abs(plan.take_profit - plan.entry) / abs(plan.entry - plan.stop_loss),
                        fvg_time=self.candles[zone.created_bar].close_time,
                        zone_low=zone.zone_low,
                        zone_high=zone.zone_high,
                        h1_status="legacy_bias" if self.use_bias else "not_applicable",
                        sessions=session_labels(bar.close_time),
                        version="legacy_ifvg",
                    )
        if self.active_zone is None and index >= 2:
            window = self.candles[index - 2 : index + 1]
            if all(
                self.calendar.known(a.close_time, b.open_time)
                for a, b in zip(window, window[1:], strict=False)
            ):
                self.active_zone = detect_fvg_from_bars(
                    high_two_bars_ago=window[0].high,
                    low_two_bars_ago=window[0].low,
                    current_high=bar.high,
                    current_low=bar.low,
                    created_bar=index,
                )
        return candidate


def run_research(
    nas_m5,
    nas_h1,
    sp_m5,
    sp_h1,
    config=None,
    spec=None,
    costs=None,
    start=None,
    end=None,
    allowed_gaps=(),
):
    if not nas_m5:
        raise ValueError("NAS100 M5 data is required")
    config, spec = config or StrategyConfig(), spec or SymbolSpec()
    costs = costs or [Costs()]
    if len({c.name for c in costs}) != len(costs):
        raise ValueError("cost scenario names must be unique")
    end = utc(end) if end else nas_m5[-1].close_time
    start = utc(start) if start else (pd.Timestamp(end) - pd.DateOffset(months=6)).to_pydatetime()
    holdout = (pd.Timestamp(start) + pd.DateOffset(months=4)).to_pydatetime()
    new, new_events = replay(nas_m5, nas_h1, sp_m5, sp_h1, config, spec, allowed_gaps, True)
    ablation, ablation_events = replay(
        nas_m5, nas_h1, sp_m5, sp_h1, replace(config, smt_enabled=False), spec, allowed_gaps, True
    )
    variants = {
        "legacy_original": [],
        "ifvg_control_all_session": ifvg_control(nas_m5),
        "new_ungated": new,
        "new_as": new,
        "smt_ablation": ablation,
    }
    variants = {k: [s for s in v if start <= s.inversion_time <= end] for k, v in variants.items()}
    trades, skipped, statistics, sensitivity = [], [], [], []
    for variant, setups in variants.items():
        for execution in ("reference_close", "next_open"):
            for cost in costs:
                result = simulate(
                    setups, nas_m5, execution, cost, spec, start, end, variant, config
                )
                if variant == "legacy_original":
                    known = {s.setup_id: s for s in variants[variant]}
                    known.update({s.setup_id: s for s in result.setups})
                    variants[variant] = list(known.values())
                for trade in result.trades:
                    trade["split"] = "holdout" if trade["entry_time"] >= holdout else "development"
                    trade["month"] = trade["entry_time"].strftime("%Y-%m")
                trades.extend(result.trades)
                skipped.extend(result.skipped)
                groups = {"all": result.trades}
                for group_field in (
                    "tier",
                    "direction",
                    "sessions",
                    "month",
                    "smt_status",
                    "split",
                ):
                    for trade in result.trades:
                        values = (
                            trade[group_field]
                            if group_field == "sessions"
                            else [trade[group_field]]
                        )
                        for value in values:
                            groups.setdefault(f"{group_field}:{value}", []).append(trade)
                for group, rows in groups.items():
                    statistics.append(
                        dict(
                            variant=variant,
                            execution=execution,
                            cost_scenario=cost.name,
                            group=group,
                            scenario_setups=len(setups),
                            scenario_eligible_setups=sum(s.eligible for s in setups),
                            scenario_skipped=len(result.skipped),
                            **metrics(rows),
                        )
                    )
    for threshold in (65, 70, 75):
        variant = f"sensitivity_{threshold}"
        candidates = [
            s for s in new if s.total >= threshold and start <= s.inversion_time < min(end, holdout)
        ]
        variants[variant] = candidates
        result = simulate(
            candidates,
            nas_m5,
            spec=spec,
            start=start,
            end=min(end, holdout),
            config=config,
            variant=variant,
        )
        for trade in result.trades:
            trade["split"] = "development"
            trade["month"] = trade["entry_time"].strftime("%Y-%m")
        trades.extend(result.trades)
        skipped.extend(result.skipped)
        sensitivity.append(
            dict(
                threshold=threshold,
                split="development_only",
                **metrics([t for t in result.trades if t["entry_time"] < holdout]),
            )
        )
    warnings = []
    if not any(c.name != "zero" for c in costs):
        warnings.append("stress_costs_not_supplied")
    if spec.money_per_point is None:
        warnings.append("R-only: broker economics/currency unavailable")
    return ResearchResult(
        variants,
        trades,
        skipped,
        statistics,
        sensitivity,
        start,
        end,
        holdout,
        config,
        spec,
        costs,
        warnings,
        {"new_ungated": new_events, "smt_ablation": ablation_events},
    )
