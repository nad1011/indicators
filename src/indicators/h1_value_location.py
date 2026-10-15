"""Causal observed H1 range entry context."""

from bisect import bisect_right
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal


@dataclass(frozen=True)
class ValueRule:
    lookback: int = 12
    maximum_location: float = 0.5
    minimum_body_atr: float | None = 0
    control: bool = False

    def __post_init__(self):
        if (
            type(self.lookback) is not int
            or self.lookback not in (6, 12)
            or type(self.maximum_location) not in (int, float)
            or self.maximum_location not in (0.5, 0.75)
            or type(self.minimum_body_atr) not in (int, float, type(None))
            or self.minimum_body_atr not in (None, 0, 0.5)
            or type(self.control) is not bool
            or self.minimum_body_atr is None
            and not self.control
        ):
            raise ValueError("declared H1 value-location policy required")


def evaluate(parent, series, h1, timeline, spec, rule):
    clock = parent.inversion_time
    out = dict(
        parent_setup_id=parent.setup_id,
        decision_time=clock,
        allowed=False,
        reason=None,
        evidence=dict(rule=rule),
    )

    def reject(reason):
        return out | dict(reason=reason)

    index = series.by_close.get(clock)
    if index is None:
        return reject("missing_signal_bar")
    bar = series.bars[index]
    sign = 1 if parent.direction == "long" else -1
    body = sign * (Decimal(str(bar.close)) - Decimal(str(bar.open)))
    atr = parent.details["atr_inversion"]
    out["evidence"].update(directional_body=float(body), original_atr=atr)
    minimum = rule.minimum_body_atr
    if minimum is not None and (
        body < Decimal(str(minimum)) * Decimal(str(atr)) or minimum == 0 and body <= 0
    ):
        return reject("weak_directional_body")
    if rule.control:
        return out | dict(allowed=True, reason="control_qualified")
    if index + 1 >= len(series.bars) or series.bars[index + 1].open_time != clock:
        return reject("no_contiguous_next_open")
    pointer = bisect_right(timeline.times, clock) - 1
    context = timeline.events[pointer] if pointer >= 0 else None
    if (
        context is None
        or context != parent.details.get("h1_structure")
        or context["direction"] != parent.direction
        or context["structure_known_at"] is None
        or context["observed_at"] < clock.replace(minute=0, second=0, microsecond=0)
        or not timedelta(0) <= clock - context["structure_known_at"] <= timedelta(hours=24)
    ):
        return reject("missing_aligned_current_h1")
    right = bisect_right(h1, clock, key=lambda b: b.close_time)
    if right < rule.lookback:
        return reject("insufficient_completed_h1")
    known = h1[right - rule.lookback : right]
    if clock - known[0].open_time > timedelta(hours=24):
        return reject("stale_h1_range")
    if known[-1].close_time != context["observed_at"]:
        return reject("missing_current_h1_range_observation")
    low = min(Decimal(str(b.low)) for b in known)
    high = max(Decimal(str(b.high)) for b in known)
    out["evidence"].update(
        h1_structure=context.copy(),
        range_low=float(low),
        range_high=float(high),
        range_first_open=known[0].open_time,
        range_last_close=known[-1].close_time,
        range_count=len(known),
        range_observed_closures=sum(
            a.close_time != b.open_time for a, b in zip(known, known[1:], strict=False)
        ),
    )
    if high <= low:
        return reject("zero_width_h1_range")
    price = Decimal(str(bar.close))
    distance = price - low if sign == 1 else high - price
    span = high - low
    out["evidence"]["directional_location"] = float(distance / span)
    if distance < 0 or distance > Decimal(str(rule.maximum_location)) * span:
        return reject("outside_h1_value")
    return out | dict(allowed=True, reason="h1_value_qualified")


def filter_source(parents, series, h1, timeline, spec, rule):
    decisions, selected = [], []
    for parent in sorted(parents, key=lambda p: (p.inversion_time, p.setup_id)):
        d = evaluate(parent, series, h1, timeline, spec, rule)
        decisions.append(d)
        if d["allowed"]:
            selected.append(parent)
    return dict(setups=selected, decisions=decisions)
