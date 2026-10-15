"""Confirmed trend swing pullback research."""

from collections import deque
from dataclasses import dataclass
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_session_continuity import _pivots, _validate
from indicators.recent_input_quality import physical_priority


@dataclass(frozen=True)
class PullbackRule:
    trend: str = "dual"
    ema_touch: bool = True
    extra_hold: bool = False

    def __post_init__(self):
        if self.trend not in ("dual", "slope") or any(
            type(v) is not bool for v in (self.ema_touch, self.extra_hold)
        ):
            raise ValueError("declared pullback rule required")


def scan(bars, contexts, spec, rule):
    _validate(bars, "M5", spec.symbol)
    clocks = [c["observed_at"] for c in contexts]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique H1 contexts required")
    ranges = deque(maxlen=14)
    pivots = {side: deque(maxlen=2) for side in ("high", "low")}
    ema, ema_values = None, []
    pointer, context, segment, pending = 0, None, 0, None
    setups, decisions = [], []

    def record(clock, stage, reason, allowed=False, **evidence):
        decisions.append(
            dict(known_at=clock, stage=stage, reason=reason, allowed=allowed, **evidence)
        )

    def beyond(value, level, sign):
        return sign * (Decimal(str(value)) - Decimal(str(level))) >= Decimal(str(spec.tick_size))

    def aligned(direction, clock):
        return bool(
            context
            and context[rule.trend + "_direction"] == direction
            and context["observed_at"] >= clock.replace(minute=0, second=0, microsecond=0)
        )

    def signal(event, index):
        bar = bars[index]
        sign = 1 if event["direction"] == "long" else -1
        first = event["protected"]["index"] - 2
        leg = bars[first : index + 1]
        low, high = min(b.low for b in leg), max(b.high for b in leg)
        identity = stable_id("confirmed-pullback-signal-v1", rule, event["id"], bar.close_time)
        region = dict(
            id=stable_id("confirmed-pullback-region-v1", identity),
            low=low,
            high=high,
            first_open=leg[0].open_time,
            known_at=bar.close_time,
        )
        stop = (low if sign == 1 else high) - sign * max(spec.tick_size, 0.25 * event["atr"])
        setup = Setup(
            identity,
            spec.symbol,
            event["direction"],
            bar.close_time,
            bar.close,
            stop,
            bar.close + sign * 2.25 * abs(bar.close - stop),
            2.25,
            mss_time=event["broken"]["pivot_time"],
            h1_status="trend_aligned",
            version="confirmed-pullback-v1",
            details=dict(
                source_kind="confirmed_pullback",
                atr_inversion=event["atr"],
                region_buffer_atr=0.25,
                sweep=None,
                h1_structure=context.copy(),
                m5_structure=event,
                campaign_evidence=dict(id=event["id"], known_at=event["known_at"]),
                campaign_region=region.copy(),
                stop_regions=dict(regional=region),
                regional_evidence=dict(
                    components=[dict(name="complete_pivot_confirmation_leg", **region)],
                    original_atr=event["atr"],
                    buffer_atr=0.25,
                ),
                pullback_rule=rule,
            ),
        )
        setup.details["execution_priority"] = physical_priority(setup, "confirmed_pullback")
        setups.append(setup)
        record(
            bar.close_time,
            "entry",
            "completed_swing_pullback_reclaim",
            True,
            setup_id=identity,
            event_id=event["id"],
        )

    for i, bar in enumerate(bars):
        clock = bar.close_time
        if i and bars[i - 1].close_time != bar.open_time:
            if pending:
                record(clock, "cancelled", "m5_gap", event_id=pending["event"]["id"])
            pending = None
            segment = i
            ranges.clear()
            for side in pivots:
                pivots[side].clear()
        while pointer < len(contexts) and contexts[pointer]["observed_at"] <= clock:
            context = contexts[pointer]
            pointer += 1
        atr = sum(ranges) / 14 if len(ranges) == 14 else None
        previous = bars[i - 1].close if i > segment else bar.open
        ranges.append(max(bar.high - bar.low, abs(bar.high - previous), abs(bar.low - previous)))
        ema = bar.close if ema is None else ema + 2 / 21 * (bar.close - ema)
        ema_values.append(ema if i >= 99 else None)
        if pending:
            event = pending["event"]
            sign = 1 if event["direction"] == "long" else -1
            qualifies = (
                aligned(event["direction"], clock)
                and sign * (bar.close - event["protected"]["price"]) > 0
                and sign * (bar.close - bar.open) >= 0.25 * event["atr"]
                and beyond(bar.close, pending["confirmation_extreme"], sign)
            )
            if qualifies:
                signal(event, i)
            else:
                record(clock, "cancelled", "exact_next_hold_failed", event_id=event["id"])
            pending = None
        confirmed = _pivots(bars, i, segment)
        # An outside center cannot create a directional sequence by iteration order.
        for pivot in confirmed:
            pivots[pivot["side"]].append(pivot)
        for current in confirmed:
            direction = "long" if current["side"] == "low" else "short"
            sign = 1 if direction == "long" else -1
            support = pivots[current["side"]]
            opposite = pivots["high" if sign == 1 else "low"]
            reason = None
            if len(support) < 2 or len(opposite) < 2 or atr is None:
                reason = "insufficient_confirmed_sequence"
            else:
                old_support = support[0]
                old_impulse, impulse = opposite
                impulse_bar = bars[impulse["index"]]
                support_bar = bars[current["index"]]
                if not (
                    old_support["index"] < impulse["index"] < current["index"]
                    and old_support["known_at"] <= impulse_bar.open_time
                    and old_impulse["known_at"] <= impulse_bar.open_time
                    and impulse["known_at"] <= support_bar.open_time
                    and beyond(current["price"], old_support["price"], sign)
                    and beyond(impulse_bar.close, old_impulse["price"], sign)
                ):
                    reason = "no_known_new_trend_swing_sequence"
                elif not aligned(direction, clock):
                    reason = "missing_completed_h1_trend"
                elif rule.ema_touch and (
                    ema_values[current["index"]] is None
                    or sign * (current["price"] - ema_values[current["index"]]) > 0
                ):
                    reason = "pullback_did_not_touch_m5_ema20"
                elif sign * (bar.close - bar.open) < 0.25 * atr or not beyond(
                    bar.close, bars[i - 1].high if sign == 1 else bars[i - 1].low, sign
                ):
                    reason = "weak_support_confirmation_reclaim"
            if reason:
                record(clock, "formation", reason, pivot_id=current["id"])
                continue
            event = dict(
                id=stable_id("confirmed-pullback-structure-v1", impulse["id"], current["id"]),
                kind="known_impulse_break_then_confirmed_trend_pullback",
                direction=direction,
                known_at=clock,
                broken=impulse.copy(),
                protected=current.copy(),
                previous_impulse=old_impulse.copy(),
                previous_support=old_support.copy(),
                atr=atr,
                m5_ema20_at_pivot=ema_values[current["index"]],
            )
            if rule.extra_hold:
                pending = dict(event=event, confirmation_extreme=bar.high if sign == 1 else bar.low)
                record(clock, "formation", "waiting_exact_next_hold", True, event_id=event["id"])
            else:
                signal(event, i)
    return dict(setups=setups, decisions=decisions)
