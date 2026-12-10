"""Closed-bar continuation and liquidity-rejection evidence for TP2 management."""

import math
from dataclasses import dataclass, replace
from datetime import UTC, timedelta
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal
from zoneinfo import ZoneInfo

import numpy as np

from indicators.research_search import CandleSeries, financing_points


@dataclass(frozen=True)
class ManagementRule:
    mode: str = "none"
    lookback: int = 6
    extended_target_r: int = 4
    lease_bars: int = 6
    trail_lookback: int = 7
    defensive_be: bool = False

    def __post_init__(self):
        if self.mode not in ("none", "breakout", "continuation_fvg", "either"):
            raise ValueError("known support mode required")
        if self.lookback not in (6, 12) or self.lease_bars not in (6, 12):
            raise ValueError("declared evidence/lease windows required")
        if self.extended_target_r not in (3, 4, 5) or self.trail_lookback not in (3, 7):
            raise ValueError("declared extended target/trailing required")


def rounded(price, tick, up):
    ticks = Decimal(str(price)) / Decimal(str(tick))
    return float(
        ticks.to_integral_value(rounding=ROUND_CEILING if up else ROUND_FLOOR) * Decimal(str(tick))
    )


def target_for(entry, stop, ratio, tick, direction):
    # Decimal price arithmetic prevents binary float noise from losing a whole tick.
    start = Decimal(str(entry))
    raw = start + Decimal(str(ratio)) * (start - Decimal(str(stop)))
    return rounded(raw, tick, direction == "short")


def build_episode(signal, candles, spec, costs, rule, swap=None, *, hours=24, flat_hour=16):
    """TP2 at executable entry; completed evidence changes only next-bar orders."""
    series = candles if isinstance(candles, CandleSeries) else CandleSeries(candles)
    i = series.by_close.get(signal.inversion_time)
    if i is None or i + 1 >= len(series.bars):
        return None
    first = series.bars[i + 1]
    if first.open_time != signal.inversion_time:
        return None
    sign = 1 if signal.direction == "long" else -1
    spread = costs.spread_points
    if costs.use_historical_spread:
        if first.spread is None or spec.point is None:
            return None
        spread += first.spread * spec.point
    entry = first.open + sign * (spread + costs.slippage_points)
    risk = sign * (entry - signal.stop_loss)
    if not math.isfinite(risk) or risk <= 0:
        return None
    target = target_for(entry, signal.stop_loss, 2, spec.tick_size, signal.direction)
    if sign * (target - entry) / risk < 1.2 - 1e-10:
        return None
    deadline = first.open_time + timedelta(hours=hours)
    if flat_hour is not None:
        ny = first.open_time.astimezone(ZoneInfo("America/New_York"))
        flat = ny.replace(hour=flat_hour, minute=0).astimezone(UTC)
        if first.open_time >= flat:
            return None
        deadline = min(deadline, flat)
    deadline = series.executable_deadline(i, first.open_time, deadline)
    if deadline <= first.open_time:
        return None
    if spec.money_per_point is None:
        raise ValueError("verified account economics required")
    commission = costs.commission_per_lot / spec.money_per_point
    reserve = financing_points(first.open_time, deadline, signal.direction, swap)
    budget = risk + costs.slippage_points + commission + reserve
    breakeven = rounded(
        entry + sign * (costs.slippage_points + commission + reserve), spec.tick_size, sign == 1
    )
    initial_target = target
    setup = replace(signal, take_profit=initial_target, actual_rr=2)
    active_stop, stop_kind = signal.stop_loss, "stop_loss"
    high_path, low_path, stop_updates, management = [], [], [], []
    last_support = None
    extended = pending_expiry = False
    uncertain, exit_time, raw, reason = False, None, None, None
    for j in range(i + 1, min(len(series.bars), i + 2 + hours * 12)):
        bar = series.bars[j]
        at_open = False
        if j > i + 1 and series.unresolved[j]:
            raw, reason, uncertain, at_open = bar.open, "unresolved_gap_exit", True, True
        elif sign * (bar.open - active_stop) <= 0:
            raw, reason, at_open = bar.open, "gap_stop", True
        elif sign * (bar.open - target) >= 0:
            raw, reason, at_open = target, "gap_target", True
        elif pending_expiry:
            raw, reason, at_open = bar.open, "support_expired_exit", True
        elif bar.open_time >= deadline:
            raw, reason, at_open = bar.open, "time_exit_after_reopening", True
        else:
            stop_hit = bar.low <= active_stop if sign == 1 else bar.high >= active_stop
            target_hit = bar.high >= target if sign == 1 else bar.low <= target
            if stop_hit or target_hit:
                raw, reason = (active_stop, stop_kind) if stop_hit else (target, "take_profit")
            elif bar.close_time >= deadline:
                raw, reason = bar.close, "time_exit"
            elif j == len(series.bars) - 1:
                raw, reason = bar.close, "forced_end"
        mark_time = bar.open_time if at_open else bar.close_time
        swap_points = financing_points(first.open_time, mark_time, signal.direction, swap)
        friction = costs.slippage_points + commission + swap_points
        if at_open:
            high = low = sign * (raw - entry) - friction
        else:
            before_charge = financing_points(first.open_time, bar.open_time, signal.direction, swap)
            high_friction = costs.slippage_points + commission + before_charge
            high = (
                min(sign * ((bar.high if sign == 1 else bar.low) - entry), sign * (target - entry))
                - high_friction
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
        closed_profit = sign * (bar.close - entry)
        if rule.mode == "none" and not rule.defensive_be:
            continue
        observed = evidence(
            series,
            j,
            signal.direction,
            signal.details.get("atr_inversion"),
            rule.mode,
            rule.lookback,
        )
        if observed["supported"]:
            last_support = j
            if not extended:
                target = target_for(
                    entry,
                    signal.stop_loss,
                    rule.extended_target_r,
                    spec.tick_size,
                    signal.direction,
                )
                extended = True
                kind = "supported_target_extension"
            else:
                kind = "support_renewed"
            management.append(
                dict(
                    armed_at=bar.close_time,
                    kind=kind,
                    target=target,
                    evidence=observed,
                    expires_after_bars=rule.lease_bars,
                )
            )
        supported = extended and last_support is not None and j - last_support < rule.lease_bars
        if extended and not supported:
            pending_expiry = True
            management.append(dict(armed_at=bar.close_time, kind="support_expiry_pending_exit"))
        proposals = []
        if rule.defensive_be and observed["defensive_sweep"]:
            proposals.append((breakeven, "breakeven_stop", "liquidity_rejection_be", observed))
        if supported and closed_profit >= 2 * risk:
            left = j - rule.trail_lookback + 1
            recent = series.bars[left : j + 1]
            if (
                left >= 0
                and not any(series.unresolved[left + 1 : j + 1])
                and all(
                    a.close_time == b.open_time for a, b in zip(recent, recent[1:], strict=False)
                )
            ):
                extreme = min(b.low for b in recent) if sign == 1 else max(b.high for b in recent)
                proposed = extreme - sign * 0.05 * risk
                proposed = max(proposed, breakeven) if sign == 1 else min(proposed, breakeven)
                proposed = rounded(proposed, spec.tick_size, sign == -1)
                proposals.append((proposed, "trailing_stop", "supported_trailing", None))
        for proposed, kind, action, source in proposals:
            if (
                sign * (proposed - active_stop) > spec.tick_size / 2
                and sign * (bar.close - proposed) > spec.tick_size
                and sign * (target - proposed) > spec.tick_size
            ):
                active_stop, stop_kind = proposed, kind
                stop_updates.append(dict(armed_at=bar.close_time, stop=proposed, kind=kind))
                management.append(
                    dict(
                        armed_at=bar.close_time,
                        kind=action,
                        stop=proposed,
                        evidence=source,
                        closed_profit_r=closed_profit / risk,
                    )
                )
    if exit_time is None:
        return None
    financing = financing_points(first.open_time, exit_time, signal.direction, swap)
    pnl = sign * (raw - entry) - costs.slippage_points - commission - financing
    high_path.append(pnl)
    low_path.append(pnl)
    peaks = np.maximum.accumulate(np.maximum(high_path, 0))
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
        pnl_points=pnl,
        budget_points=budget,
        financing_points=financing,
        financing_reserve_points=reserve,
        uncertain=uncertain or exit_time > deadline,
        deadline=deadline,
        peak_points=max(peaks),
        trough_points=min(low_path),
        dd_pairs=pairs,
        cost_scenario=costs.name,
        stop_updates=stop_updates,
        management_updates=management,
        initial_target=initial_target,
        final_target=target,
    )


def evidence(series, index, direction, atr, mode, lookback):
    if mode not in ("none", "breakout", "continuation_fvg", "either"):
        raise ValueError("known support mode required")
    if direction not in ("long", "short") or type(lookback) is not int or lookback < 3:
        raise ValueError("known direction and lookback >=3 required")
    result = dict(
        available=False,
        supported=False,
        defensive_sweep=False,
        breakout=False,
        continuation_fvg=False,
        liquidity_level=None,
        fvg_boundary=None,
        reason=None,
    )
    if type(atr) not in (int, float) or not math.isfinite(atr) or atr <= 0:
        return result | dict(reason="original_ATR_unavailable")
    if index < lookback or index >= len(series.bars):
        return result | dict(reason="closed_context_warmup")
    bars = series.bars[index - lookback : index + 1]
    if any(series.unresolved[index - lookback + 1 : index + 1]) or any(
        a.close_time != b.open_time for a, b in zip(bars, bars[1:], strict=False)
    ):
        return result | dict(reason="gap_in_closed_context")
    sign = 1 if direction == "long" else -1
    current, middle, older = bars[-1], bars[-2], bars[-3]
    previous = bars[:-1]
    level = max(b.high for b in previous) if sign == 1 else min(b.low for b in previous)
    body = sign * (current.close - current.open)
    width = current.high - current.low
    location = (
        (current.close - current.low if sign == 1 else current.high - current.close) / width
        if width > 0
        else 0.5
    )
    broke = sign * (current.close - level) > 0 and body >= 0.5 * atr and location >= 0.75
    boundary = older.high if sign == 1 else older.low
    gap = sign * ((current.low if sign == 1 else current.high) - boundary) > 0
    continuation = gap and sign * (middle.close - middle.open) >= 0.5 * atr and location >= 0.75
    swept = sign * ((current.high if sign == 1 else current.low) - level) > 0
    defensive = swept and sign * (current.close - level) < 0 and body <= -0.25 * atr
    supported = (
        mode == "breakout"
        and broke
        or mode == "continuation_fvg"
        and continuation
        or mode == "either"
        and (broke or continuation)
    )
    return result | dict(
        available=True,
        supported=bool(supported),
        defensive_sweep=defensive,
        breakout=broke,
        continuation_fvg=continuation,
        liquidity_level=level,
        fvg_boundary=boundary if gap else None,
    )
