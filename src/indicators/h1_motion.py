"""Completed H1 impulse and retracement evidence."""

from bisect import bisect_right
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from indicators.pre_entry_sweep import SweepRule
from indicators.pre_entry_sweep import evaluate as baseline


@dataclass(frozen=True)
class MotionRule:
    metric: str = "body"
    alignment: str = "aligned"
    control: bool = False

    def __post_init__(self):
        if (
            self.metric not in ("body", "displacement3")
            or self.alignment not in ("aligned", "opposed")
            or type(self.control) is not bool
        ):
            raise ValueError("declared completed H1 motion rule required")


def evaluate(parent, series, h1, timeline, spec, rule):
    out = baseline(parent, series, timeline, spec, SweepRule(control=True, minimum_body_atr=0.5))
    if rule.control:
        return out
    out["evidence"]["motion_rule"] = rule
    if not out["allowed"]:
        return out
    out.update(allowed=False)

    def reject(reason):
        return out | dict(reason=reason)

    clock = parent.inversion_time
    i = series.by_close[clock]
    if i + 1 >= len(series.bars) or series.bars[i + 1].open_time != clock:
        return reject("no_contiguous_next_open")
    pointer = bisect_right(timeline.times, clock) - 1
    context = timeline.events[pointer] if pointer >= 0 else None
    if (
        not context
        or context != parent.details.get("h1_structure")
        or context["direction"] != parent.direction
        or context["structure_known_at"] is None
        or context["observed_at"] < clock.replace(minute=0, second=0, microsecond=0)
        or not timedelta(0) <= clock - context["structure_known_at"] <= timedelta(hours=24)
    ):
        return reject("missing_aligned_current_h1")
    right = bisect_right(h1, clock, key=lambda b: b.close_time)
    count = 1 if rule.metric == "body" else 4
    if right < count:
        return reject("insufficient_completed_h1")
    known = h1[right - count : right]
    if known[-1].close_time != context["observed_at"]:
        return reject("missing_current_h1_motion_observation")
    if any(a.close_time != b.open_time for a, b in zip(known, known[1:], strict=False)):
        return reject("noncontiguous_h1_motion")
    sign = 1 if parent.direction == "long" else -1
    anchor = known[-1].open if rule.metric == "body" else known[0].close
    motion = sign * (Decimal(str(known[-1].close)) - Decimal(str(anchor)))
    out["evidence"]["h1_motion"] = dict(
        metric=rule.metric,
        alignment=rule.alignment,
        signed_motion=float(motion),
        anchor_price=anchor,
        last_price=known[-1].close,
        last_close=known[-1].close_time,
        first_open=known[0].open_time,
        bar_count=count,
        h1_structure=context.copy(),
        bars=[
            dict(
                open_time=b.open_time,
                close_time=b.close_time,
                open=b.open,
                high=b.high,
                low=b.low,
                close=b.close,
            )
            for b in known
        ],
    )
    if motion <= 0 if rule.alignment == "aligned" else motion >= 0:
        return reject("h1_motion_sign_mismatch")
    return out | dict(allowed=True, reason="h1_motion_qualified")


def filter_source(parents, series, h1, timeline, spec, rule):
    selected, decisions = [], []
    for parent in sorted(parents, key=lambda p: (p.inversion_time, p.setup_id)):
        d = evaluate(parent, series, h1, timeline, spec, rule)
        decisions.append(d)
        if d["allowed"]:
            selected.append(parent)
    return dict(setups=selected, decisions=decisions)
