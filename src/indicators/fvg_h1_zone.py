"""Frozen ordinary FVG context selection, independent of account outcomes."""

from bisect import bisect_right
from dataclasses import dataclass, replace
from datetime import timedelta
from decimal import Decimal

from indicators.domain import stable_id
from indicators.h1_session_continuity import _validate


@dataclass(frozen=True)
class ZoneRule:
    zone: str = "discount"

    def __post_init__(self):
        if self.zone not in ("discount", "continuation"):
            raise ValueError("declared H1 half-zone required")


def select(parents, h1, contexts, spec, rule):
    _validate(h1, "H1", spec.symbol)
    clocks = [c["observed_at"] for c in contexts]
    if clocks != sorted(set(clocks)) or len({p.setup_id for p in parents}) != len(parents):
        raise ValueError("ordered unique contexts and unique parents required")
    selected, decisions = [], []
    for parent in sorted(parents, key=lambda p: (p.inversion_time, p.setup_id)):
        clock = parent.inversion_time
        pointer = bisect_right(clocks, clock) - 1
        context = contexts[pointer] if pointer >= 0 else None
        evidence = dict(rule=rule, signal_bid=parent.entry)
        decision = dict(
            parent_setup_id=parent.setup_id,
            known_at=clock,
            allowed=False,
            reason=None,
            evidence=evidence,
        )
        decisions.append(decision)
        if (
            not context
            or context != parent.details.get("h1_structure")
            or context["direction"] != parent.direction
            or context["structure_known_at"] is None
            or context["observed_at"] < clock.replace(minute=0, second=0, microsecond=0)
            or not timedelta() <= clock - context["structure_known_at"] <= timedelta(hours=24)
        ):
            decision["reason"] = "missing_aligned_current_h1"
            continue
        right = bisect_right(h1, clock, key=lambda b: b.close_time)
        if right < 6:
            decision["reason"] = "insufficient_completed_h1"
            continue
        known = h1[right - 6 : right]
        if clock - known[0].open_time > timedelta(hours=24):
            decision["reason"] = "stale_h1_range"
            continue
        if known[-1].close_time != context["observed_at"]:
            decision["reason"] = "missing_current_h1_range"
            continue
        low = min(Decimal(str(b.low)) for b in known)
        high = max(Decimal(str(b.high)) for b in known)
        evidence.update(
            range_low=float(low),
            range_high=float(high),
            first_open=known[0].open_time,
            last_close=known[-1].close_time,
            context_known_at=context["observed_at"],
            observed_closures=sum(
                a.close_time != b.open_time for a, b in zip(known, known[1:], strict=False)
            ),
        )
        if high <= low:
            decision["reason"] = "zero_width_h1_range"
            continue
        bid = Decimal(str(parent.entry))
        loc = (bid - low if parent.direction == "long" else high - bid) / (high - low)
        evidence["directional_location_exact"] = str(loc)
        allowed = (
            Decimal(0) <= loc <= Decimal(".5")
            if rule.zone == "discount"
            else Decimal(".5") <= loc <= Decimal(1)
        )
        if not allowed:
            decision["reason"] = "outside_declared_h1_half"
            continue
        child = replace(
            parent,
            setup_id=stable_id("fvg-h1-zone-v1", parent.setup_id, rule),
            details=parent.details | dict(h1_zone=evidence, zone_parent_setup_id=parent.setup_id),
        )
        selected.append(child)
        decision.update(allowed=True, reason="h1_half_qualified", child_setup_id=child.setup_id)
    return dict(setups=selected, decisions=decisions, context_events=contexts)
