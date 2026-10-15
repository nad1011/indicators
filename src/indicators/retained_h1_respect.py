"""Retain observed H1 protection until its own distal close/formation age fails."""

from copy import deepcopy
from dataclasses import dataclass, replace
from datetime import timedelta
from decimal import Decimal

from indicators.domain import stable_id
from indicators.h1_fvg_continuity import timeline as formation_timeline
from indicators.h1_session_continuity import SignalRule, _validate
from indicators.ict_sweep_fvg import beyond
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
from indicators.trend_structure import trend_timeline
from indicators.value_reversion import cash_clock


@dataclass(frozen=True)
class ContextRule:
    multiple_pending: bool = False
    h1_slope: bool = False
    cash_only: bool = False

    def __post_init__(self):
        if any(type(v) is not bool for v in (self.multiple_pending, self.h1_slope, self.cash_only)):
            raise ValueError("declared boolean retained context filters required")

    @property
    def target_r(self):
        return 2.25


def timeline(bars, spec, rule):
    _validate(bars, "H1", spec.symbol)
    original = formation_timeline(bars, spec)
    formation, closures = {}, {}
    for d in original["decisions"]:
        if d["stage"] == "formation" and d["allowed"]:
            formation.setdefault(d["known_at"], []).append(d["evidence"]["formation"])
        elif d["stage"] == "closure":
            closures[d["known_at"]] = d["evidence"]["closure"]
    trends = {t["observed_at"]: t for t in trend_timeline(bars, spec)} if rule.h1_slope else {}
    active, pending, events, decisions = [], [], [], []

    def record(bar, reason, **fields):
        decisions.append(dict(known_at=bar.close_time, reason=reason, **deepcopy(fields)))

    def invalid(z, bar, waiting):
        sign = 1 if z["direction"] == "long" else -1
        age = bar.close_time - z["formation_known_at"]
        if age > timedelta(hours=24):
            return "formation_age_expired"
        if sign * (Decimal(str(bar.close)) - Decimal(str(z["far_edge"]))) < 0:
            return "protected_far_close_broken"
        if waiting and age > timedelta(hours=12):
            return "first_respect_deadline_expired"
        return None

    for bar in bars:
        closure = closures.get(bar.close_time)
        if closure:
            pending = []
            if not closure["recognized"]:
                active = []
            record(
                bar,
                "recognized_closure" if closure["recognized"] else "unknown_closure_reset",
                closure=closure,
            )
        retained = []
        for z in active:
            reason = invalid(z, bar, False)
            if reason:
                record(bar, reason, zone=z, phase="active")
            else:
                retained.append(z)
        active = retained
        retained = []
        for z in pending:
            reason = invalid(z, bar, True)
            if reason:
                record(bar, reason, zone=z, phase="pending")
                continue
            sign = 1 if z["direction"] == "long" else -1
            adverse = bar.low if sign == 1 else bar.high
            if sign * (Decimal(str(adverse)) - Decimal(str(z["near_edge"]))) <= 0:
                respected = sign * (
                    Decimal(str(bar.close)) - Decimal(str(bar.open))
                ) > 0 and beyond(bar.close, z["near_edge"], spec.tick_size, sign)
                record(
                    bar,
                    "first_touch_respected" if respected else "first_touch_failed",
                    zone=z,
                    touch=dict(open=bar.open, high=bar.high, low=bar.low, close=bar.close),
                )
                if respected:
                    active.append(
                        z
                        | dict(
                            respect_known_at=bar.close_time,
                            respect_bar=dict(
                                open_time=bar.open_time,
                                close_time=bar.close_time,
                                open=bar.open,
                                high=bar.high,
                                low=bar.low,
                                close=bar.close,
                            ),
                        )
                    )
            else:
                retained.append(z)
        pending = retained
        for z in formation.get(bar.close_time, []):
            if not rule.multiple_pending:
                for previous in pending:
                    record(bar, "pending_superseded", zone=previous)
                pending = []
            pending.append(deepcopy(z))
            record(bar, "qualified_original_formation", zone=z)
        directions = {z["direction"] for z in active}
        selected = (
            sorted(
                active,
                key=lambda z: (
                    -z["respect_known_at"].timestamp(),
                    -z["formation_known_at"].timestamp(),
                    z["id"],
                ),
            )[0]
            if len(directions) == 1
            else None
        )
        if len(directions) > 1:
            record(bar, "opposing_respected_zones_neutral", zones=active)
        direction = selected["direction"] if selected else None
        trend = trends.get(bar.close_time)
        if (
            rule.h1_slope
            and direction
            and not (
                trend and trend["observed_hours"] >= 100 and trend["slope_direction"] == direction
            )
        ):
            record(bar, "retained_context_slope_rejected", selected=selected)
            direction = None
        state = dict(
            direction=direction,
            structure_known_at=selected["respect_known_at"] if direction else None,
            protected_level=selected["far_edge"] if direction else None,
            observed_at=bar.close_time,
            h1_closure=deepcopy(closure),
            context_kind="retained_observed_h1_fvg_respect",
            respected_zones=deepcopy(active),
            pending_zones=deepcopy(pending),
            h1_trend_context=deepcopy(trend) if trend else {},
        )
        if selected:
            state["h1_fvg"] = deepcopy(selected)
        events.append(state)
    return dict(
        context_events=events, decisions=decisions, formation_decisions=original["decisions"]
    )


def bridge(bars, contexts):
    clocks = [c["observed_at"] for c in contexts]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique completed H1 contexts required")
    pointer, context, gap_open = 0, None, None
    supplied = []
    for i, b in enumerate(bars):
        if i and bars[i - 1].close_time != b.open_time:
            gap_open = b.open_time
        while pointer < len(contexts) and clocks[pointer] <= b.close_time:
            context = contexts[pointer]
            pointer += 1
        if context is None:
            continue
        state = context.copy() | dict(
            observed_at=b.close_time,
            last_h1_observed_at=context["observed_at"],
            observation_kind="m5_with_prior_completed_retained_h1",
        )
        if context["observed_at"] < b.close_time.replace(minute=0, second=0, microsecond=0) or (
            gap_open is not None and context["observed_at"] < gap_open
        ):
            state.update(direction=None, structure_known_at=None, protected_level=None)
        supplied.append(state)
    return supplied


def scan(bars, contexts, spec, rule):
    _validate(bars, "M5", spec.symbol)
    supplied = bridge(bars, contexts)
    daily = previous_day_levels(bars)
    signal_rule = SignalRule(h1_hours=24, zone_bars=30, sweep_required=True, entry_mode="inversion")
    ifvg = ifvg_scan(bars, supplied, spec, signal_rule, daily["levels"])
    blocks = order_block_source(bars, supplied, spec, daily["levels"])
    byclose = {b.close_time: b for b in bars}
    setups, decisions = [], []
    for parent in merge_sources(ifvg["setups"], blocks["setups"]):
        if rule.cash_only and not cash_clock(byclose[parent.inversion_time].open_time):
            decisions.append(
                dict(
                    known_at=parent.inversion_time,
                    reason="outside_cash_source_window",
                    parent_setup_id=parent.setup_id,
                )
            )
            continue
        if parent.details.get("source_kind") != "order_block":
            parent = replace(parent, details=parent.details | dict(ifvg_signal_rule=signal_rule))
        child = protect_setup(
            annotate(widen(regionalize(parent, bars, spec)), bars, spec),
            bars,
            spec,
            include_pivot=False,
        )
        identity = stable_id("retained-h1-respect-source-v1", rule, child.setup_id)
        child = replace(
            child,
            setup_id=identity,
            version="retained-h1-respect-source-v1",
            h1_status="retained_respect_aligned",
            details=child.details
            | dict(
                execution_rule=rule,
                target_r=2.25,
                context_timeframe="H1",
                campaign_region=child.details["stop_regions"]["regional"].copy(),
            ),
        )
        setups.append(child)
        decisions.append(
            dict(known_at=child.inversion_time, reason="retained_h1_zone_entry", setup_id=identity)
        )
    return dict(
        setups=setups,
        decisions=decisions,
        supplied_contexts=supplied,
        ifvg_decisions=ifvg["decisions"],
        block_decisions=blocks["decisions"],
    )
