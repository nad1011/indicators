"""Declared causal IFVG entry-quality comparisons."""

from bisect import bisect_right
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from indicators.h1_m5_capacity import NY


@dataclass(frozen=True)
class FreshRule:
    maximum_h1_hours: int = 4
    maximum_fvg_bars: int = 6
    minimum_body_atr: float | None = 0.5
    minimum_close_location: float = 0.75
    ny_cash_only: bool = False
    control: bool = False

    def __post_init__(self):
        if (
            type(self.maximum_h1_hours) is not int
            or self.maximum_h1_hours not in (4, 8)
            or type(self.maximum_fvg_bars) is not int
            or self.maximum_fvg_bars not in (6, 12)
            or self.minimum_body_atr not in (None, 0, 0.5)
            or self.minimum_close_location != 0.75
            or type(self.ny_cash_only) is not bool
            or type(self.control) is not bool
            or (self.minimum_body_atr is None and not self.control)
        ):
            raise ValueError("declared fresh-impulse policy required")


def evaluate(parent, series, timeline, spec, rule):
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
    out["evidence"].update(
        directional_body=float(body), original_atr=parent.details["atr_inversion"]
    )
    minimum = rule.minimum_body_atr
    if minimum is not None and (
        body < Decimal(str(minimum)) * Decimal(str(parent.details["atr_inversion"]))
        or (minimum == 0 and body <= 0)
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
    ):
        return reject("missing_aligned_current_h1")
    age = clock - context["structure_known_at"]
    if age < timedelta(0):
        return reject("future_h1_structure")
    if age > timedelta(hours=rule.maximum_h1_hours):
        return reject("stale_h1_structure")
    out["evidence"].update(h1_structure=context.copy(), h1_age_minutes=age.total_seconds() / 60)
    if parent.fvg_time is None:
        return reject("missing_fvg_time")
    if parent.fvg_time > clock:
        return reject("future_fvg")
    zone_index = series.by_close.get(parent.fvg_time)
    if zone_index is None:
        return reject("missing_fvg_bar")
    if index - zone_index > rule.maximum_fvg_bars:
        return reject("stale_fvg")
    if any(
        series.bars[j].close_time != series.bars[j + 1].open_time for j in range(zone_index, index)
    ):
        return reject("noncontiguous_fvg_history")
    high, low, close = (Decimal(str(p)) for p in (bar.high, bar.low, bar.close))
    distance = close - low if sign == 1 else high - close
    span = high - low
    if span <= 0 or distance < Decimal(str(rule.minimum_close_location)) * span:
        return reject("weak_close_location")
    out["evidence"].update(
        fvg_time=parent.fvg_time,
        fvg_age_bars=index - zone_index,
        close_location=float(distance / span),
        actual_entry_clock=clock,
    )
    local = clock.astimezone(NY)
    minute = local.hour * 60 + local.minute
    if rule.ny_cash_only and (local.weekday() >= 5 or not 570 <= minute < 960):
        return reject("outside_ny_cash_session")
    return out | dict(allowed=True, reason="fresh_impulse_qualified")


def filter_source(parents, series, timeline, spec, rule):
    selected, decisions = [], []
    for parent in sorted(parents, key=lambda p: (p.inversion_time, p.setup_id)):
        decision = evaluate(parent, series, timeline, spec, rule)
        decisions.append(decision)
        if decision["allowed"]:
            selected.append(parent)
    return dict(setups=selected, decisions=decisions)
