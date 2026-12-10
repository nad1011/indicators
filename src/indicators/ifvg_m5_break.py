"""Causal M5 structural-break confirmation of frozen H1-aligned IFVG parents."""

from bisect import bisect_right
from dataclasses import dataclass, replace
from datetime import timedelta
from decimal import Decimal

from indicators.domain import stable_id
from indicators.h1_m5_reclaim_confirmation import beyond
from indicators.h1_session_continuity import _pivots


@dataclass(frozen=True)
class BreakRule:
    pivot_width: int = 1
    body_atr: float = 0.25
    expiry_bars: int = 6
    sweep_required: bool = False

    def __post_init__(self):
        if (
            type(self.pivot_width) is not int
            or self.pivot_width not in (1, 2)
            or type(self.expiry_bars) is not int
            or self.expiry_bars != 6
            or self.body_atr not in (0.25, 0.5)
            or type(self.sweep_required) is not bool
        ):
            raise ValueError("declared completed structural-break rule required")


class PivotBook:
    def __init__(self, series, width, spec):
        if type(width) is not int or width not in (1, 2):
            raise ValueError("declared pivot width required")
        self.width = width
        self.at_open = []
        levels, segment = [], 0
        for index, bar in enumerate(series.bars):
            if index and series.bars[index - 1].close_time != bar.open_time:
                levels, segment = [], index
            levels = [p for p in levels if index - p["index"] <= 72]
            high = [p for p in levels if p["side"] == "high"]
            low = [p for p in levels if p["side"] == "low"]
            self.at_open.append(
                dict(
                    long=min(high, key=lambda p: (p["price"], p["known_at"], p["id"]))
                    if high
                    else None,
                    short=min(low, key=lambda p: (-p["price"], p["known_at"], p["id"]))
                    if low
                    else None,
                )
            )
            levels = [
                p
                for p in levels
                if not beyond(
                    bar.close, p["price"], spec.tick_size, 1 if p["side"] == "high" else -1
                )
            ]
            levels.extend(_pivots(series.bars, index, segment, width))

    def level(self, index, direction):
        level = self.at_open[index][direction]
        return level.copy() if level else None


def confirm(parent, series, timeline, book, spec, rule):
    if book.width != rule.pivot_width:
        raise ValueError("matching declared pivot book required")
    result = dict(
        parent_setup_id=parent.setup_id,
        original_inversion_time=parent.inversion_time,
        status="pending_at_data_end",
        setup=None,
        evidence=None,
        pivot=None,
    )
    index = series.by_close.get(parent.inversion_time)
    if index is None:
        return result | dict(status="missing_signal_bar")
    pivot = book.level(index, parent.direction)
    if pivot is None:
        return result | dict(status="missing_open_known_pivot")
    result["pivot"] = pivot
    sign = 1 if parent.direction == "long" else -1
    sweep = parent.details.get("sweep")
    if rule.sweep_required and sweep is None:
        return result | dict(status="missing_recent_sweep")
    far = parent.zone_low if sign == 1 else parent.zone_high
    for current_index in range(index, min(len(series.bars), index + rule.expiry_bars + 1)):
        current = series.bars[current_index]
        if current_index > index and series.bars[current_index - 1].close_time != current.open_time:
            return result | dict(status="missing_bar_cancelled", cancelled_at=current.open_time)
        pointer = bisect_right(timeline.times, current.close_time) - 1
        context = timeline.events[pointer] if pointer >= 0 else None
        if (
            not context
            or context["direction"] != parent.direction
            or context["observed_at"]
            < current.close_time.replace(minute=0, second=0, microsecond=0)
            or context["structure_known_at"] is None
            or not timedelta(0)
            <= current.close_time - context["structure_known_at"]
            <= timedelta(hours=24)
        ):
            return result | dict(status="h1_context_cancelled", cancelled_at=current.close_time)
        if beyond(current.close, far, spec.tick_size, -sign):
            return result | dict(status="zone_close_invalidated", cancelled_at=current.close_time)
        body = sign * (Decimal(str(current.close)) - Decimal(str(current.open)))
        broken = beyond(current.close, pivot["price"], spec.tick_size, sign)
        strong = body >= Decimal(str(rule.body_atr)) * Decimal(str(parent.details["atr_inversion"]))
        prior_sweep = bool(
            sweep and timedelta(0) < current.close_time - sweep["known_at"] <= timedelta(minutes=60)
        )
        if broken and strong and (not rule.sweep_required or prior_sweep):
            evidence = dict(
                pivot=pivot.copy(),
                known_at=current.close_time,
                directional_body=float(body),
                minimum_body_atr=rule.body_atr,
                bars_after_inversion=current_index - index,
                earlier_recent_sweep=prior_sweep,
                sweep_known_at=sweep["known_at"] if sweep else None,
                h1_structure=context.copy(),
                rule=rule,
            )
            child = replace(
                parent,
                setup_id=stable_id("ifvg-m5-break-v1", parent.setup_id, rule, current.close_time),
                inversion_time=current.close_time,
                entry=current.close,
                take_profit=current.close + sign * 2.25 * abs(current.close - parent.stop_loss),
                mss_time=current.close_time,
                version="ifvg-m5-break-v1",
                details=parent.details
                | dict(
                    original_parent_setup_id=parent.setup_id,
                    parent_inversion_time=parent.inversion_time,
                    break_evidence=evidence,
                    h1_structure=context.copy(),
                ),
            )
            if current_index + 1 >= len(series.bars):
                status = "confirmed_no_next_open"
            elif series.bars[current_index + 1].open_time != current.close_time:
                status = "confirmed_next_open_gap"
            else:
                status = "confirmed"
            return result | dict(status=status, setup=child, evidence=evidence)
        if current_index - index == rule.expiry_bars:
            return result | dict(status="expired", cancelled_at=current.close_time)
    return result


def confirmed_source(parents, series, timeline, spec, rule, book=None):
    book = book or PivotBook(series, rule.pivot_width, spec)
    selected, decisions, used = [], [], set()
    for parent in sorted(parents, key=lambda p: (p.inversion_time, p.setup_id)):
        decision = confirm(parent, series, timeline, book, spec, rule)
        decisions.append(decision | dict(selected=False))
    candidates = sorted(
        (d for d in decisions if d["status"] == "confirmed"),
        key=lambda d: (d["setup"].inversion_time, d["parent_setup_id"]),
    )
    for decision in candidates:
        child = decision["setup"]
        if child.inversion_time not in used:
            decision["selected"] = True
            selected.append(child)
            used.add(child.inversion_time)
    selected.sort(key=lambda p: p.inversion_time)
    return dict(setups=selected, decisions=decisions)
