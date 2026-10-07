"""Full-position bid/ask execution and causal defensive management."""

import math
from datetime import timedelta
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal

from indicators.domain import stable_id
from indicators.research_search import financing_points


def rounded(value, tick, up):
    tick = Decimal(str(tick))
    return float(
        (Decimal(str(value)) / tick).to_integral_value(
            rounding=ROUND_CEILING if up else ROUND_FLOOR
        )
        * tick
    )


def target(entry, stop, ratio, tick, sign):
    entry, stop = Decimal(str(entry)), Decimal(str(stop))
    raw = entry + Decimal(str(ratio)) * (entry - stop)
    return rounded(raw, tick, sign == 1)


def spread_at(bar, spec, costs):
    if costs.use_historical_spread and (bar.spread is None or spec.point is None):
        raise ValueError("historical spread unavailable")
    return costs.spread_points + (bar.spread * spec.point if costs.use_historical_spread else 0)


def initialize(setup, first, spec, costs, swap, *, target_r=2.25, stop_mode="ifvg"):
    if not math.isfinite(target_r) or target_r <= 2:
        raise ValueError("gross target strictly above two required")
    if spec.money_per_point is None:
        raise ValueError("verified symbol economics required")
    sign = 1 if setup.direction == "long" else -1
    region = setup.details["stop_regions"].get(stop_mode)
    if region is None:
        raise ValueError("stop region unavailable")
    if region["known_at"] > setup.inversion_time:
        raise ValueError("future stop region")
    buffer = max(spec.tick_size, 0.05 * setup.details["atr_inversion"])
    stop = rounded(
        (region["low"] if sign == 1 else region["high"]) - sign * buffer, spec.tick_size, sign == -1
    )
    spread = spread_at(first, spec, costs)
    liquidation_quote = first.open + (spread if sign == -1 else 0)
    if sign * (liquidation_quote - stop) <= 0:
        raise ValueError("stop already breached at executable quote")
    entry = first.open + (spread if sign == 1 else 0) + sign * costs.slippage_points
    risk = sign * (entry - stop)
    if risk <= 0:
        raise ValueError("nonpositive executable risk")
    tp = target(entry, stop, target_r, spec.tick_size, sign)
    reserve = financing_points(
        first.open_time, first.open_time + timedelta(days=7), setup.direction, swap
    )
    commission = costs.commission_per_lot / spec.money_per_point
    return dict(
        setup=setup,
        sign=sign,
        entry_time=first.open_time,
        entry_price=entry,
        initial_stop=stop,
        active_stop=stop,
        stop_kind="stop_loss",
        initial_target=tp,
        active_target=tp,
        initial_gross_rr=sign * (tp - entry) / risk,
        gross_risk_points=risk,
        budget_points=risk + costs.slippage_points + commission + reserve,
        financing_reserve_points=reserve,
        commission_points=commission,
        stop_region=region,
        buffer=buffer,
        costs=costs,
        swap=swap,
        continuation_zones=[],
        prior_closed_above_one_r=False,
        management_updates=[],
        partial_fills=[],
        uncertain=False,
        exit_time=None,
        exit_reason=None,
        financing_points=0,
        entry_index=0,
    )


def process_bar(state, bar, spec, *, gap=False):
    """Orders armed earlier act first. OHLC ambiguity chooses stop before TP."""
    sign, costs = state["sign"], state["costs"]
    spread = spread_at(bar, spec, costs)
    adjustment = spread if sign == -1 else 0
    opened, high, low, closed = (p + adjustment for p in (bar.open, bar.high, bar.low, bar.close))
    stop, tp, entry = state["active_stop"], state["active_target"], state["entry_price"]
    reason, raw, at_open = None, None, False
    if sign * (opened - stop) <= 0:
        raw, reason, at_open = opened, "gap_" + state["stop_kind"], True
    elif sign * (opened - tp) >= 0:
        raw, reason, at_open = tp, "take_profit", True
    else:
        stopped = low <= stop if sign == 1 else high >= stop
        reached = high >= tp if sign == 1 else low <= tp
        if stopped:
            raw, reason = stop, state["stop_kind"]
        elif reached:
            raw, reason = tp, "take_profit"
    mark_time = bar.open_time if at_open else bar.close_time
    financing = financing_points(
        state["entry_time"], mark_time, state["setup"].direction, state["swap"]
    )
    state["financing_points"] = financing
    state["uncertain"] |= gap
    fee = costs.slippage_points + state["commission_points"] + financing
    if reason:
        exit_price = raw - sign * costs.slippage_points
        pnl = sign * (raw - entry) - fee
        state.update(
            exit_time=mark_time,
            exit_price=exit_price,
            exit_reason=reason,
            pnl_points=pnl,
            gross_exit_r=sign * (raw - entry) / state["gross_risk_points"],
            exit_r_after_slippage=sign * (exit_price - entry) / state["gross_risk_points"],
        )
    mark = sign * (closed - entry) - fee
    lower = sign * ((low if sign == 1 else high) - entry) - fee
    upper = sign * ((high if sign == 1 else low) - entry) - fee
    lower = max(lower, sign * (stop - entry) - fee)
    upper = min(upper, sign * (tp - entry) - fee)
    if at_open:
        lower = upper = state["pnl_points"]
    return dict(
        mark_time=mark_time,
        lower_points=lower,
        upper_points=upper,
        mark_points=state.get("pnl_points", mark) if reason else mark,
        exit=bool(reason),
        gap=gap,
    )


def observe(state, series, index, spec, support_mode, trailing):
    if support_mode not in ("none", "breakout", "continuation_fvg", "either"):
        raise ValueError("known support mode required")
    bars, sign = series.bars, state["sign"]
    current, atr = bars[index], state["setup"].details["atr_inversion"]
    recent = bars[max(0, index - 6) : index + 1]
    continuous = len(recent) == 7 and all(
        a.close_time == b.open_time for a, b in zip(recent, recent[1:], strict=False)
    )
    prior = recent[:-1]
    body = sign * (current.close - current.open)
    level = (
        (max(b.high for b in prior) if sign == 1 else min(b.low for b in prior)) if prior else None
    )
    liquidity = bool(
        continuous
        and sign * ((current.high if sign == 1 else current.low) - level) >= spec.tick_size - 1e-10
        and sign * (current.close - level) < 0
        and body <= -0.25 * atr
    )
    breakout = bool(continuous and sign * (current.close - level) > 0 and body >= 0.5 * atr)
    zones = state["continuation_zones"]
    pull = any(
        z["known_at"] <= current.open_time
        and index - z["index"] <= 30
        and current.low <= z["high"]
        and current.high >= z["low"]
        and body <= -0.5 * atr
        for z in zones
    )
    continuation = False
    zone = None
    if (
        index >= state["entry_index"] + 2
        and bars[index - 2].close_time == bars[index - 1].open_time
        and bars[index - 1].close_time == current.open_time
    ):
        older, middle = bars[index - 2], bars[index - 1]
        far, near = (older.high, current.low) if sign == 1 else (current.high, older.low)
        if far < near and sign * (middle.close - middle.open) >= 0.5 * atr:
            zone = dict(
                id=stable_id("continuation", current.close_time, sign),
                low=far,
                high=near,
                known_at=current.close_time,
                index=index,
            )
            continuation = True
    supported = (
        support_mode == "breakout"
        and breakout
        or support_mode == "continuation_fvg"
        and continuation
        or support_mode == "either"
        and (breakout or continuation)
    )
    return dict(
        liquidity_rejection=liquidity,
        liquidity_level=level,
        fvg_pullback=pull,
        continuation_fvg=continuation,
        breakout=breakout,
        supported=bool(supported),
        new_zone=zone,
        be_allowed=state["prior_closed_above_one_r"] and (liquidity or pull),
    )


def manage(state, series, index, spec, support_mode, trailing):
    event = observe(state, series, index, spec, support_mode, trailing)
    bar, sign = series.bars[index], state["sign"]
    closing_quote = bar.close + (spread_at(bar, spec, state["costs"]) if sign == -1 else 0)
    risk, entry = state["gross_risk_points"], state["entry_price"]
    if event["supported"]:
        extended = target(entry, state["initial_stop"], 4, spec.tick_size, sign)
        if sign * (extended - state["active_target"]) > 0:
            state["active_target"] = extended
            state["management_updates"].append(
                dict(
                    armed_at=bar.close_time,
                    kind="supported_target_extension",
                    target=extended,
                    evidence=event.copy(),
                )
            )
    proposals = []
    if event["be_allowed"]:
        fee = (
            state["costs"].slippage_points
            + state["commission_points"]
            + max(state["financing_points"], state["financing_reserve_points"])
        )
        proposals.append((rounded(entry + sign * fee, spec.tick_size, sign == 1), "breakeven_stop"))
    if trailing and event["supported"] and event["new_zone"]:
        zone = event["new_zone"]
        stop = rounded(
            (zone["low"] if sign == 1 else zone["high"]) - sign * state["buffer"],
            spec.tick_size,
            sign == -1,
        )
        if sign * (stop - entry) / risk > 2:
            proposals.append((stop, "trailing_stop"))
    for stop, kind in proposals:
        if (
            sign * (stop - state["active_stop"]) > 0
            and sign * (closing_quote - stop) > spec.tick_size
        ):
            state["active_stop"], state["stop_kind"] = stop, kind
            state["management_updates"].append(
                dict(armed_at=bar.close_time, kind=kind, stop=stop, evidence=event.copy())
            )
    if event["new_zone"]:
        state["continuation_zones"].append(event["new_zone"])
    state["continuation_zones"] = [
        z for z in state["continuation_zones"] if index - z["index"] <= 30
    ]
    state["prior_closed_above_one_r"] |= sign * (closing_quote - entry) / risk > 1


def episode(
    setup,
    series,
    spec,
    costs,
    swap,
    *,
    target_r=2.25,
    support_mode="none",
    trailing=False,
    stop_mode="ifvg",
):
    if target_r <= 2:
        raise ValueError("gross target strictly above two required")
    i = series.by_close.get(setup.inversion_time)
    if (
        i is None
        or i + 1 >= len(series.bars)
        or series.bars[i + 1].open_time != setup.inversion_time
    ):
        return None
    state = initialize(
        setup, series.bars[i + 1], spec, costs, swap, target_r=target_r, stop_mode=stop_mode
    )
    state["entry_index"] = i + 1
    path = []
    for j in range(i + 1, len(series.bars)):
        gap = j > i + 1 and bool(series.unresolved[j])
        path.append(process_bar(state, series.bars[j], spec, gap=gap))
        if state["exit_time"] is not None:
            break
        manage(state, series, j, spec, support_mode, trailing)
    state["unresolved_open"] = state["exit_time"] is None
    state["path"] = path
    return state
