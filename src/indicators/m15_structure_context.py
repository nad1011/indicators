"""Completed M15 pivot displacement context with original M5 formation locks."""

from bisect import bisect_left, bisect_right
from collections import deque
from copy import deepcopy
from dataclasses import dataclass, replace
from datetime import timedelta
from decimal import Decimal

from indicators.domain import stable_id
from indicators.h1_session_continuity import SignalRule, _pivots, _validate
from indicators.m15_context_source import bridge
from indicators.m15_fvg_context import aggregate
from indicators.m15_protective_swing import ProtectionRule, protect_source
from indicators.m15_protective_swing import timeline as protection_timeline
from indicators.new_zone_structure import annotate
from indicators.ob_pdh_ifvg import (
    merge_sources,
    order_block_source,
    previous_day_levels,
    regionalize,
)
from indicators.ob_pdh_ifvg_scan import scan as ifvg_scan
from indicators.s04 import widen
from indicators.s04_refinement import protect_setup
from indicators.value_reversion import cash_clock


@dataclass(frozen=True)
class StructureRule:
    sequence: bool = False
    h1_slope: bool = False
    cash_only: bool = False

    def __post_init__(self):
        if any(type(v) is not bool for v in (self.sequence, self.h1_slope, self.cash_only)):
            raise ValueError("declared boolean M15 structure policy required")
        if (
            (self.h1_slope or self.cash_only)
            and not self.sequence
            or self.h1_slope
            and self.cash_only
        ):
            raise ValueError("undeclared M15 structure combination")

    @property
    def target_r(self):
        return 2.25


def timeline(quarters, spec, rule):
    _validate(quarters, "M15", spec.symbol)
    protection = protection_timeline(quarters, spec)["context_events"]
    levels, events, decisions, confirmed = [], [], [], []
    ranges = deque(maxlen=14)
    active, segment = None, 0
    tick = Decimal(str(spec.tick_size))

    def record(bar, reason, **fields):
        decisions.append(dict(known_at=bar.close_time, reason=reason, **deepcopy(fields)))

    for i, bar in enumerate(quarters):
        gap = bool(i and quarters[i - 1].close_time != bar.open_time)
        if gap:
            record(
                bar,
                "missing_m15_slot_reset",
                consumed=levels,
                active=active,
                missing_from=quarters[i - 1].close_time,
            )
            levels, active, segment, confirmed = [], None, i, []
            ranges.clear()
        atr = sum(ranges) / 14 if len(ranges) == 14 else None
        close, op, high, low = (Decimal(str(v)) for v in (bar.close, bar.open, bar.high, bar.low))
        if active:
            sign = 1 if active["direction"] == "long" else -1
            reason = (
                "context_age_expired"
                if bar.close_time - active["known_at"] > timedelta(hours=3)
                else (
                    "context_protective_close_broken"
                    if sign * (close - Decimal(str(active["protected"]["price"]))) < 0
                    else None
                )
            )
            if reason:
                record(bar, reason, context=active)
                active = None
        retained, hits = [], []
        for p in levels:
            if bar.close_time - p["pivot_time"] > timedelta(hours=3):
                record(bar, "break_reference_center_age_expired", pivot=p)
                continue
            sign = 1 if p["side"] == "high" else -1
            if p["known_at"] <= bar.open_time and sign * (close - Decimal(str(p["price"]))) >= tick:
                hits.append(p)
                record(bar, "first_pivot_close_consumed", pivot=p)
            else:
                retained.append(p)
        levels = retained
        sides = {p["side"] for p in hits}
        if len(sides) > 1:
            record(bar, "ambiguous_pivot_close_break", pivots=hits)
            active = None
        elif hits:
            broken = min(hits, key=lambda p: (-p["pivot_time"].timestamp(), p["id"]))
            sign = 1 if broken["side"] == "high" else -1
            candidates = []
            if i > segment:
                candidates = [
                    p
                    for p in protection[i - 1]["pivots"]
                    if p["side"] == ("low" if sign == 1 else "high")
                    and p["known_at"] <= bar.open_time
                    and bar.close_time - p["formed_at"] <= timedelta(hours=3)
                    and sign * (close - Decimal(str(p["price"]))) >= tick
                ]
            candidates.sort(key=lambda p: (-p["formed_at"].timestamp(), p["id"]))
            protected = candidates[0] if candidates else None
            preceding = [
                p
                for p in confirmed
                if protected is not None
                and p["side"] == protected["side"]
                and p["formed_at"] < protected["formed_at"]
                and p["known_at"] <= bar.open_time
            ]
            previous = (
                min(preceding, key=lambda p: (-p["formed_at"].timestamp(), p["id"]))
                if preceding
                else None
            )
            body = sign * (close - op)
            outer = (
                high - close <= (high - low) / 4 if sign == 1 else close - low <= (high - low) / 4
            )
            reason = (
                "missing_prior_m15_atr"
                if atr is None
                else (
                    "weak_first_displacement"
                    if body <= 0 or body < Decimal(".5") * atr or not outer
                    else (
                        "no_known_intact_opposite_pivot"
                        if protected is None
                        else (
                            "no_protective_swing_sequence"
                            if rule.sequence
                            and (
                                previous is None
                                or sign
                                * (
                                    Decimal(str(protected["price"]))
                                    - Decimal(str(previous["price"]))
                                )
                                < tick
                            )
                            else None
                        )
                    )
                )
            )
            if reason:
                record(
                    bar,
                    reason,
                    broken=broken,
                    protected=protected,
                    previous=previous,
                    atr=float(atr) if atr is not None else None,
                )
            else:
                active = dict(
                    id=stable_id(
                        "m15-pivot-displacement-v1",
                        rule.sequence,
                        broken["id"],
                        protected["id"],
                        bar.close_time,
                    ),
                    direction="long" if sign == 1 else "short",
                    known_at=bar.close_time,
                    broken=deepcopy(broken),
                    protected=deepcopy(protected),
                    previous=deepcopy(previous),
                    atr=float(atr),
                    sequence_required=rule.sequence,
                )
                record(bar, "completed_m15_pivot_displacement", context=active)
        for p in _pivots(quarters, i, segment):
            levels.append(p)
            confirmed.append(p | dict(formed_at=p["pivot_time"]))
            record(bar, "completed_break_reference_pivot", pivot=p)
        previous_close = Decimal(str(quarters[i - 1].close if i > segment else bar.open))
        ranges.append(max(high - low, abs(high - previous_close), abs(low - previous_close)))
        events.append(
            dict(
                observed_at=bar.close_time,
                direction=active["direction"] if active else None,
                structure_known_at=active["known_at"] if active else None,
                protected_level=active["protected"]["price"] if active else None,
                m15_bos=deepcopy(active),
                timeframe="M15",
                context_kind="observed_m15_pivot_displacement",
            )
        )
    return dict(context_events=events, decisions=decisions)


def bounded_bridge(bars, contexts):
    supplied = bridge(bars, contexts)
    for state in supplied:
        known = state["structure_known_at"]
        if known is not None and not timedelta(0) <= state["observed_at"] - known <= timedelta(
            hours=3
        ):
            state.update(direction=None, structure_known_at=None, protected_level=None)
    return supplied


def scan(bars, h1_contexts, spec, rule, *, m15=None):
    _validate(bars, "M5", spec.symbol)
    quarters = aggregate(bars, spec)
    higher = timeline(quarters, spec, rule) if m15 is None else m15
    supplied = bounded_bridge(bars, higher["context_events"])
    daily = previous_day_levels(bars)
    signal_rule = SignalRule(h1_hours=4, zone_bars=30, sweep_required=True, entry_mode="inversion")
    ifvg = ifvg_scan(bars, supplied, spec, signal_rule, daily["levels"])
    blocks = order_block_source(bars, supplied, spec, daily["levels"])
    hclocks = [h["observed_at"] for h in h1_contexts]
    if hclocks != sorted(set(hclocks)):
        raise ValueError("ordered unique completed H1 contexts required")
    bclocks = [b.close_time for b in bars]
    gaps = [b.open_time for i, b in enumerate(bars) if i and bars[i - 1].close_time != b.open_time]
    parents, decisions, parent_decisions = [], [], []
    for parent in merge_sources(ifvg["setups"], blocks["setups"]):
        if parent.details.get("source_kind") != "order_block":
            parent = replace(parent, details=parent.details | dict(ifvg_signal_rule=signal_rule))
        child = protect_setup(
            annotate(widen(regionalize(parent, bars, spec)), bars, spec),
            bars,
            spec,
            include_pivot=False,
        )
        identity = stable_id("m15-structure-parent-v1", child.setup_id, rule.sequence)
        child = replace(
            child,
            setup_id=identity,
            details=child.details
            | dict(
                m15_structure=child.details["h1_structure"],
                context_timeframe="M15",
                campaign_region=child.details["stop_regions"]["regional"].copy(),
            ),
        )
        parents.append(child)
        parent_decisions.append(
            dict(
                known_at=child.inversion_time,
                reason="original_m5_full_sweep_parent",
                setup_id=identity,
            )
        )
    protected = protect_source(
        parents,
        bars,
        spec,
        ProtectionRule(required=True),
        protection_timeline(quarters, spec)["context_events"],
    )
    setups = []
    for child in protected["setups"]:
        clock = child.inversion_time
        index = bisect_left(bclocks, clock)
        hi = bisect_right(hclocks, clock) - 1
        h = h1_contexts[hi] if hi >= 0 else None
        gi = bisect_right(gaps, clock) - 1
        gap = gaps[gi] if gi >= 0 else None
        reason = (
            "outside_cash_source_window"
            if rule.cash_only and not cash_clock(bars[index].open_time)
            else (
                "missing_completed_h1_slope"
                if rule.h1_slope
                and not (
                    h
                    and h["slope_direction"] == child.direction
                    and h["observed_at"] >= clock.replace(minute=0, second=0, microsecond=0)
                    and (gap is None or h["observed_at"] >= gap)
                )
                else None
            )
        )
        if reason:
            decisions.append(dict(known_at=clock, reason=reason, parent_setup_id=child.setup_id))
            continue
        identity = stable_id("m15-structure-source-v1", child.setup_id, rule)
        setups.append(
            replace(
                child,
                setup_id=identity,
                h1_status="m15_structure_aligned",
                version="m15-structure-source-v1",
                details=child.details
                | dict(
                    execution_rule=rule, target_r=2.25, h1_trend_context=h if rule.h1_slope else {}
                ),
            )
        )
        decisions.append(
            dict(known_at=clock, reason="completed_m15_structure_source", setup_id=identity)
        )
    return dict(
        setups=setups,
        decisions=decisions,
        parents=parents,
        parent_decisions=parent_decisions,
        protection_decisions=protected["decisions"],
        m15_context=higher,
        supplied_contexts=supplied,
        ifvg_decisions=ifvg["decisions"],
        block_decisions=blocks["decisions"],
    )
