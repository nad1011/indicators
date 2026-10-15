"""Opposing FVG formation evidence, before IFVG entry."""

from bisect import bisect_right
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from indicators.pre_entry_sweep import SweepRule
from indicators.pre_entry_sweep import evaluate as baseline


@dataclass(frozen=True)
class FormationRule:
    minimum_body_atr: float = 0
    minimum_gap_atr: float = 0
    control: bool = False

    def __post_init__(self):
        if (
            type(self.minimum_body_atr) not in (int, float)
            or self.minimum_body_atr not in (0, 0.5, 1)
            or type(self.minimum_gap_atr) not in (int, float)
            or self.minimum_gap_atr not in (0, 0.1, 0.2)
            or type(self.control) is not bool
            or self.control
            and (self.minimum_body_atr or self.minimum_gap_atr)
        ):
            raise ValueError("declared formation rule required")


def evaluate(parent, series, timeline, spec, rule):
    out = baseline(parent, series, timeline, spec, SweepRule(control=True, minimum_body_atr=0.5))
    if rule.control:
        return out
    out["evidence"]["formation_rule"] = rule
    if not out["allowed"]:
        return out
    out.update(allowed=False)

    def reject(reason):
        return out | dict(reason=reason)

    i = series.by_close[parent.inversion_time]
    j = series.by_close.get(parent.fvg_time)
    if j is None or j < 2 or j >= i:
        return reject("missing_original_formation")
    middle = j - 1
    first = middle - 14
    if first < 1:
        return reject("insufficient_formation_history")
    bars = series.bars
    if any(bars[k].close_time != bars[k + 1].open_time for k in range(first - 1, i)):
        return reject("noncontiguous_formation_context")
    if i + 1 >= len(bars) or bars[i + 1].open_time != parent.inversion_time:
        return reject("no_contiguous_next_open")
    pointer = bisect_right(timeline.times, parent.inversion_time) - 1
    context = timeline.events[pointer] if pointer >= 0 else None
    if (
        not context
        or context != parent.details.get("h1_structure")
        or context["direction"] != parent.direction
        or context["structure_known_at"] is None
        or context["observed_at"] < parent.inversion_time.replace(minute=0, second=0, microsecond=0)
        or not timedelta(0)
        <= parent.inversion_time - context["structure_known_at"]
        <= timedelta(hours=24)
    ):
        return reject("missing_aligned_current_h1")
    sign = 1 if parent.direction == "long" else -1
    older, third, source = bars[j - 2], bars[j], bars[middle]
    low, high = (third.high, older.low) if sign == 1 else (older.high, third.low)
    if low >= high or parent.zone_low != low or parent.zone_high != high:
        return reject("inconsistent_formation_geometry")

    def exact(value):
        return Decimal(str(value))

    tr = []
    for k in range(first, middle):
        bar, previous = bars[k], exact(bars[k - 1].close)
        tr.append(
            max(
                exact(bar.high) - exact(bar.low),
                abs(exact(bar.high) - previous),
                abs(exact(bar.low) - previous),
            )
        )
    atr = sum(tr) / Decimal(14)
    if atr <= 0:
        return reject("nonpositive_formation_atr")
    body = -sign * (exact(source.close) - exact(source.open))
    gap = exact(high) - exact(low)
    out["evidence"]["formation"] = dict(
        known_at=third.close_time,
        middle_close=source.close_time,
        original_direction="short" if sign == 1 else "long",
        low=low,
        high=high,
        body=float(body),
        gap=float(gap),
        atr=float(atr),
        body_atr=float(body / atr),
        gap_atr=float(gap / atr),
        atr_first_open=bars[first].open_time,
        atr_last_close=bars[middle - 1].close_time,
        atr_previous_close=bars[first - 1].close,
        atr_count=14,
        h1_structure=context.copy(),
    )
    if rule.minimum_body_atr and body < exact(rule.minimum_body_atr) * atr:
        return reject("weak_formation_body")
    if gap < exact(rule.minimum_gap_atr) * atr:
        return reject("narrow_formation_gap")
    return out | dict(allowed=True, reason="formation_qualified")


def filter_source(parents, series, timeline, spec, rule):
    decisions, selected = [], []
    for parent in sorted(parents, key=lambda p: (p.inversion_time, p.setup_id)):
        d = evaluate(parent, series, timeline, spec, rule)
        decisions.append(d)
        if d["allowed"]:
            selected.append(parent)
    return dict(setups=selected, decisions=decisions)
