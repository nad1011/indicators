"""Causal pre-entry liquidity sweep research policies."""

from bisect import bisect_right
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal


@dataclass(frozen=True)
class SweepRule:
    mode: str = "pivot"
    maximum_bars: int = 3
    minimum_body_atr: float | None = 0
    control: bool = False

    def __post_init__(self):
        if (
            self.mode not in ("pivot", "range", "either")
            or type(self.maximum_bars) is not int
            or self.maximum_bars not in (3, 6)
            or type(self.minimum_body_atr) not in (int, float, type(None))
            or self.minimum_body_atr not in (None, 0, 0.5)
            or type(self.control) is not bool
            or self.minimum_body_atr is None
            and not self.control
        ):
            raise ValueError("declared pre-entry sweep policy required")


def _contiguous(bars, start, end):
    return start >= 0 and all(
        bars[j].close_time == bars[j + 1].open_time for j in range(start, end)
    )


def _rejection(bar, price, sign, tick):
    level = Decimal(str(price))
    extreme = Decimal(str(bar.low if sign == 1 else bar.high))
    return (
        sign * (level - extreme) >= Decimal(str(tick))
        and sign * (Decimal(str(bar.close)) - level) > 0
    )


def _pivot(parent, series, index, spec, rule, sign):
    sweep = parent.details.get("sweep")
    if not sweep:
        return None
    j = series.by_close.get(sweep["known_at"])
    level = sweep["level"]
    p = series.by_close.get(level["pivot_time"])
    if (
        j is None
        or p is None
        or p < 2
        or p + 2 >= j + 1
        or not 0 <= index - j <= rule.maximum_bars
        or not _contiguous(series.bars, p - 2, index)
    ):
        return None
    bar, pivot = series.bars[j], series.bars[p]
    side = "low" if sign == 1 else "high"
    price = pivot.low if sign == 1 else pivot.high
    neighbors = series.bars[p - 2 : p] + series.bars[p + 1 : p + 3]
    if (
        level["side"] != side
        or level["price"] != price
        or level["known_at"] != series.bars[p + 2].close_time
        or level["known_at"] > bar.open_time
        or level["index"] != p
        or sweep["index"] != j
        or sweep["low"] != bar.low
        or sweep["high"] != bar.high
        or not all(price < b.low if sign == 1 else price > b.high for b in neighbors)
        or not _rejection(bar, price, sign, spec.tick_size)
    ):
        return None
    return dict(
        kind="pivot",
        known_at=bar.close_time,
        age_bars=index - j,
        level_id=level["id"],
        level_price=price,
        level_known_at=level["known_at"],
        pivot_time=level["pivot_time"],
        sweep_low=bar.low,
        sweep_high=bar.high,
    )


def _range(series, index, spec, rule, sign):
    for j in range(index, max(-1, index - rule.maximum_bars - 1), -1):
        if j < 6 or not _contiguous(series.bars, j - 6, index):
            continue
        prior, bar = series.bars[j - 6 : j], series.bars[j]
        low, high = min(b.low for b in prior), max(b.high for b in prior)
        long = _rejection(bar, low, 1, spec.tick_size)
        short = _rejection(bar, high, -1, spec.tick_size)
        if long and short or not (long if sign == 1 else short):
            continue
        return dict(
            kind="range",
            known_at=bar.close_time,
            age_bars=index - j,
            level_price=low if sign == 1 else high,
            range_low=low,
            range_high=high,
            range_first_open=prior[0].open_time,
            range_known_at=prior[-1].close_time,
            range_count=6,
            sweep_low=bar.low,
            sweep_high=bar.high,
        )
    return None


def evaluate(parent, series, timeline, spec, rule):
    clock = parent.inversion_time
    out = dict(
        parent_setup_id=parent.setup_id,
        decision_time=clock,
        allowed=False,
        reason=None,
        evidence=dict(rule=rule),
    )
    index = series.by_close.get(clock)
    if index is None:
        return out | dict(reason="missing_signal_bar")
    bar = series.bars[index]
    sign = 1 if parent.direction == "long" else -1
    body = sign * (Decimal(str(bar.close)) - Decimal(str(bar.open)))
    atr = parent.details["atr_inversion"]
    out["evidence"].update(directional_body=float(body), original_atr=atr)
    minimum = rule.minimum_body_atr
    if minimum is not None and (
        body < Decimal(str(minimum)) * Decimal(str(atr)) or minimum == 0 and body <= 0
    ):
        return out | dict(reason="weak_directional_body")
    if rule.control:
        return out | dict(allowed=True, reason="control_qualified")
    if index + 1 >= len(series.bars) or series.bars[index + 1].open_time != clock:
        return out | dict(reason="no_contiguous_next_open")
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
        return out | dict(reason="missing_aligned_current_h1")
    candidates = []
    for mode, candidate in (("pivot", _pivot), ("range", _range)):
        if rule.mode not in (mode, "either"):
            continue
        event = (
            candidate(parent, series, index, spec, rule, sign)
            if mode == "pivot"
            else candidate(series, index, spec, rule, sign)
        )
        if event:
            candidates.append(event)
    out["evidence"].update(h1_structure=context.copy(), sweep_candidates=candidates)
    if not candidates:
        return out | dict(reason="missing_qualified_pre_entry_sweep")
    out["evidence"]["selected_sweep"] = max(
        candidates, key=lambda e: (e["known_at"], e["kind"] == "pivot")
    )
    return out | dict(allowed=True, reason="pre_entry_sweep_qualified")


def filter_source(parents, series, timeline, spec, rule):
    selected, decisions = [], []
    for parent in sorted(parents, key=lambda p: (p.inversion_time, p.setup_id)):
        decision = evaluate(parent, series, timeline, spec, rule)
        decisions.append(decision)
        if decision["allowed"]:
            selected.append(parent)
    return dict(setups=selected, decisions=decisions)
