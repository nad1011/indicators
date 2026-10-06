"""Conservative OHLC simulations and comparative research orchestration."""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass, field, replace
from decimal import ROUND_FLOOR, Decimal

import pandas as pd

from indicators.domain import Setup, StrategyConfig, SymbolSpec, stable_id, utc
from indicators.fvg import build_fvg_trade_setups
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

    def exit_position(pos, bar, raw, reason, ambiguous=False, full_range=False, at_open=False):
        nonlocal equity
        setup, sign, risk = pos["setup"], pos["sign"], pos["risk"]
        fill = raw - sign * costs.slippage_points
        commission = costs.commission_per_lot * (pos["lots"] or 0)
        gross_r = sign * (raw - pos["base_entry"]) / risk
        net_r = sign * (fill - pos["entry"]) / risk - (
            commission / pos["initial_money"] if pos["initial_money"] else 0
        )
        pnl = net_r * pos["initial_money"] if pos["initial_money"] is not None else None
        if pnl is not None:
            equity += pnl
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
                exit_reason=reason,
                holding_minutes=(exit_time - pos["entry_time"]).total_seconds() / 60,
                mfe_lower_r=lower_mfe,
                mfe_upper_r=upper_mfe,
                mae_lower_r=lower_mae,
                mae_upper_r=upper_mae,
                excursion_precision="exact" if full_range or at_open else "exit_bar_bounds",
                ambiguous_intrabar=ambiguous,
                warnings=setup.warnings,
                cost_label="verified_cost_model"
                if costs.broker_verified
                else "research_cost_assumption",
            )
        )

    selected = [b for b in candles if start <= b.close_time <= end]
    for index, bar in enumerate(selected):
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
        for setup in sorted(by_time.get(bar.close_time, []), key=lambda s: s.setup_id):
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
    for setup in pending:
        skip(setup, "no_next_bar")
    return result


def metrics(trades):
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
    return dict(
        trades=n,
        total_r=sum(values),
        win_rate=sum(v > 0 for v in values) / n if n else None,
        expectancy_r=sum(values) / n if n else None,
        profit_factor=gain / loss if loss else None,
        profit_factor_reason=None if loss else "no_losing_trades" if n else "no_trades",
        max_drawdown_r=drawdown,
        mean_holding_minutes=sum(t["holding_minutes"] for t in trades) / n if n else None,
        pnl_money=sum(money) if n and all(v is not None for v in money) else None,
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
    frame = _frame(candles)
    plans = build_fvg_trade_setups(frame, use_bias=use_bias)
    output = []
    for _, row in plans.iterrows():
        time = utc(row["signal_at"])
        output.append(
            Setup(
                stable_id("legacy_ifvg", candles[0].symbol, row["side"], time),
                candles[0].symbol,
                row["side"],
                time,
                float(row["entry"]),
                float(row["stop_loss"]),
                float(row["take_profit"]),
                abs(row["take_profit"] - row["entry"]) / abs(row["entry"] - row["stop_loss"]),
                fvg_time=utc(row["created_at"]),
                zone_low=float(row["zone_low"]),
                zone_high=float(row["zone_high"]),
                sessions=session_labels(time),
                version="legacy_ifvg",
            )
        )
    return output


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
    new = replay(nas_m5, nas_h1, sp_m5, sp_h1, config, spec, allowed_gaps)
    ablation = replay(
        nas_m5, nas_h1, sp_m5, sp_h1, replace(config, smt_enabled=False), spec, allowed_gaps
    )
    variants = {
        "legacy_original": ifvg_control(nas_m5, True),
        "ifvg_control_all_session": ifvg_control(nas_m5),
        "new_ungated": new,
        "new_as": [s for s in new if s.eligible],
        "smt_ablation": [s for s in ablation if s.eligible],
    }
    variants = {k: [s for s in v if start <= s.inversion_time <= end] for k, v in variants.items()}
    trades, skipped, statistics, sensitivity = [], [], [], []
    for variant, setups in variants.items():
        for execution in ("reference_close", "next_open"):
            for cost in costs:
                result = simulate(
                    setups, nas_m5, execution, cost, spec, start, end, variant, config
                )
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
                            setups=len(setups),
                            eligible_setups=sum(s.eligible for s in setups),
                            skipped=len(result.skipped),
                            **metrics(rows),
                        )
                    )
    for threshold in (65, 70, 75):
        result = simulate(
            [s for s in new if s.total >= threshold],
            nas_m5,
            spec=spec,
            start=start,
            end=min(end, holdout),
            config=config,
            variant=f"sensitivity_{threshold}",
        )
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
    )
