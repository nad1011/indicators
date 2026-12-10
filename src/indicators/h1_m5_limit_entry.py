"""Fixed pullback triggers; market-on-touch fills retain declared slippage."""

from bisect import bisect_right
from dataclasses import dataclass, replace
from datetime import timedelta

from indicators.h1_m5_management import initialize, manage, process_bar, rounded, spread_at


@dataclass(frozen=True)
class LimitRule:
    anchor: str = "near"
    expiry_bars: int = 6

    def __post_init__(self):
        if self.anchor not in ("near", "midpoint") or self.expiry_bars not in (6, 12):
            raise ValueError("declared pullback policy required")


class ContextTimeline:
    def __init__(self, events):
        self.events = events
        self.times = [e["observed_at"] for e in events]
        if self.times != sorted(set(self.times)):
            raise ValueError("ordered unique closed H1 observations required")


def episode(setup, series, h1_events, spec, costs, swap, rule, *, stop_mode="ifvg"):
    sign = 1 if setup.direction == "long" else -1
    raw = (
        (setup.zone_high if sign == 1 else setup.zone_low)
        if rule.anchor == "near"
        else (setup.zone_high + setup.zone_low) / 2
    )
    level = rounded(raw, spec.tick_size, sign == -1)
    order = dict(
        setup_id=setup.setup_id,
        placed_at=setup.inversion_time,
        limit_price=level,
        entry_order_type="market_on_touch",
        price_is_trigger_not_strict_broker_limit=True,
        status="pending_at_data_end",
    )
    i = series.by_close.get(setup.inversion_time)
    if i is None:
        return order | dict(status="missing_signal_bar")
    timeline = h1_events if isinstance(h1_events, ContextTimeline) else ContextTimeline(h1_events)
    known_times = timeline.times
    h1_events = timeline.events
    region = setup.details["stop_regions"].get(stop_mode)
    if not region:
        return order | dict(status="stop_region_unavailable")
    if region["known_at"] > setup.inversion_time:
        return order | dict(status="future_region_rejected")
    stop = rounded(
        (region["low"] if sign == 1 else region["high"])
        - sign * max(spec.tick_size, 0.05 * setup.details["atr_inversion"]),
        spec.tick_size,
        sign == -1,
    )
    state = None
    fill_index = None
    for j in range(i + 1, min(len(series.bars), i + rule.expiry_bars + 2)):
        bar = series.bars[j]
        if j - i > rule.expiry_bars:
            return order | dict(status="limit_expired")
        if series.bars[j - 1].close_time != bar.open_time:
            return order | dict(status="missing_bar_cancelled")
        pointer = bisect_right(known_times, bar.open_time) - 1
        context = h1_events[pointer] if pointer >= 0 else None
        if (
            not context
            or context["direction"] != setup.direction
            or context["structure_known_at"] is None
            or bar.open_time - context["structure_known_at"] > timedelta(hours=24)
        ):
            return order | dict(status="h1_context_cancelled")
        spread = spread_at(bar, spec, costs)
        exit_quote = bar.open + (spread if sign == -1 else 0)
        if sign * (exit_quote - stop) <= 0:
            return order | dict(status="stop_region_breached_before_fill")
        entry_open = bar.open + (spread if sign == 1 else 0)
        extreme = bar.low + spread if sign == 1 else bar.high
        if sign * (extreme - level) > 0:
            if j - i == rule.expiry_bars:
                return order | dict(status="limit_expired", cancelled_at=bar.close_time)
            continue
        at_open = sign * (entry_open - level) <= 0
        quote = entry_open if at_open else level
        bid = quote - (spread if sign == 1 else 0)
        synthetic = replace(bar, open=bid, high=max(bar.high, bid), low=min(bar.low, bid))
        try:
            state = initialize(setup, synthetic, spec, costs, swap, stop_mode=stop_mode)
        except ValueError as exc:
            return order | dict(status="invalid_fill_quote", reason=str(exc))
        state.update(
            entry_index=j,
            entry_at_open=at_open,
            entry_interval_end=bar.open_time if at_open else bar.close_time,
            path=[],
            entry_target_order_ambiguous=False,
        )
        order["status"] = "filled"
        fill_index = j
        break
    if state is None:
        return order
    for j in range(fill_index, len(series.bars)):
        bar = series.bars[j]
        gap = j > fill_index and bool(series.unresolved[j])
        first_intrabar = j == fill_index and not state["entry_at_open"]
        working = bar
        if first_intrabar:
            spread = spread_at(bar, spec, costs)
            # The bar open occurred before the trigger; replay starts at the fill quote.
            trigger_bid = level - (spread if sign == 1 else 0)
            working = replace(
                bar,
                open=trigger_bid,
                high=max(bar.high, trigger_bid),
                low=min(bar.low, trigger_bid),
            )
            exit_adjustment = spread if sign == -1 else 0
            stopped = (
                bar.low + exit_adjustment <= state["active_stop"]
                if sign == 1
                else bar.high + exit_adjustment >= state["active_stop"]
            )
            reached = (
                bar.high + exit_adjustment >= state["active_target"]
                if sign == 1
                else bar.low + exit_adjustment <= state["active_target"]
            )
            # The close is after entry. A close beyond TP proves a post-fill crossing.
            close_proves_target = sign * (bar.close + exit_adjustment - state["active_target"]) >= 0
            if reached and not stopped and not close_proves_target:
                state["uncertain"] = True
                state["entry_target_order_ambiguous"] = True
                # No certain target fill can be inferred before/after intrabar entry.
                cap = state["active_target"] - exit_adjustment - sign * spec.tick_size
                if sign == 1:
                    working = replace(
                        working,
                        open=min(working.open, cap),
                        high=min(bar.high, cap),
                        close=min(bar.close, cap),
                    )
                else:
                    working = replace(
                        working,
                        open=max(working.open, cap),
                        low=max(bar.low, cap),
                        close=max(bar.close, cap),
                    )
        event = process_bar(state, working, spec, gap=gap)
        state["path"].append(event)
        if event["exit"]:
            break
        manage(state, series, j, spec, "none", False)
    state["unresolved_open"] = state["exit_time"] is None
    return state | order
