"""M15 respected context and original M5 S04 sources with strict region locks."""

from bisect import bisect_right
from dataclasses import dataclass, replace

from indicators.domain import stable_id
from indicators.h1_session_continuity import SignalRule, _validate
from indicators.m15_fvg_context import aggregate, timeline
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
class ContextRule:
    full_sweep: bool = False
    cash_only: bool = False
    h1_slope: bool = False

    def __post_init__(self):
        if any(type(v) is not bool for v in (self.full_sweep, self.cash_only, self.h1_slope)):
            raise ValueError("boolean source filters required")

    @property
    def target_r(self):
        return 2.25


def bridge(bars, contexts):
    clocks = [c["observed_at"] for c in contexts]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique actual M15 observations required")
    pointer, context, gap_open = 0, None, None
    result = []
    for i, bar in enumerate(bars):
        if i and bars[i - 1].close_time != bar.open_time:
            gap_open = bar.open_time
        while pointer < len(contexts) and clocks[pointer] <= bar.close_time:
            context = contexts[pointer]
            pointer += 1
        if context is None:
            continue
        clock = bar.close_time
        quarter = clock.replace(minute=clock.minute - clock.minute % 15, second=0, microsecond=0)
        state = context.copy() | dict(
            observed_at=clock,
            last_m15_observed_at=context["observed_at"],
            observation_kind="m5_decision_with_prior_complete_m15",
        )
        if context["observed_at"] < quarter or (
            gap_open is not None and context["observed_at"] < gap_open
        ):
            state.update(direction=None, structure_known_at=None, protected_level=None)
        result.append(state)
    return result


def scan(bars, contexts, spec, rule, *, m15=None):
    _validate(bars, "M5", spec.symbol)
    higher = timeline(aggregate(bars, spec), spec) if m15 is None else m15
    supplied = bridge(bars, higher["context_events"])
    daily = previous_day_levels(bars)
    signal_rule = SignalRule(h1_hours=24, zone_bars=30, sweep_required=True, entry_mode="inversion")
    ifvg = ifvg_scan(bars, supplied, spec, signal_rule, daily["levels"])
    blocks = order_block_source(bars, supplied, spec, daily["levels"])
    hclocks = [c["observed_at"] for c in contexts]
    if hclocks != sorted(set(hclocks)):
        raise ValueError("ordered unique completed H1 contexts required")
    setups, decisions = [], []
    bar_clocks = [b.close_time for b in bars]
    for parent in merge_sources(ifvg["setups"], blocks["setups"]):
        clock = parent.inversion_time
        index = bisect_right(hclocks, clock) - 1
        h = contexts[index] if index >= 0 else None
        bar = bars[bisect_right(bar_clocks, clock) - 1]
        reason = (
            "outside_cash_source_window"
            if rule.cash_only and not cash_clock(bar.open_time)
            else "missing_completed_h1_slope"
            if rule.h1_slope
            and not (
                h
                and h["slope_direction"] == parent.direction
                and h["observed_at"] >= clock.replace(minute=0, second=0, microsecond=0)
            )
            else None
        )
        if reason:
            decisions.append(dict(known_at=clock, reason=reason, parent_setup_id=parent.setup_id))
            continue
        if parent.details.get("source_kind") != "order_block":
            parent = replace(parent, details=parent.details | dict(ifvg_signal_rule=signal_rule))
        child = annotate(widen(regionalize(parent, bars, spec)), bars, spec)
        if rule.full_sweep:
            child = protect_setup(child, bars, spec, include_pivot=False)
        identity = stable_id("m15-context-entry-v1", rule, child.setup_id)
        child = replace(
            child,
            setup_id=identity,
            h1_status="m15_aligned",
            version="m15-context-entry-v1",
            details=child.details
            | dict(
                execution_rule=rule,
                target_r=2.25,
                m15_structure=child.details["h1_structure"],
                h1_trend_context=h if rule.h1_slope else {},
                context_timeframe="M15",
                campaign_region=child.details["stop_regions"]["regional"].copy(),
            ),
        )
        setups.append(child)
        decisions.append(
            dict(known_at=clock, reason="completed_m15_context_entry", setup_id=identity)
        )
    return dict(
        setups=setups,
        decisions=decisions,
        m15_context=higher,
        ifvg_decisions=ifvg["decisions"],
        block_decisions=blocks["decisions"],
    )
