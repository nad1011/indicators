"""Completed H1 EMA trend context with unchanged S04 M5 source confirmations."""

from dataclasses import dataclass, replace

from indicators.domain import stable_id
from indicators.h1_session_continuity import SignalRule, _validate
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
class TrendZoneRule:
    trend: str = "slope"
    full_sweep: bool = False
    cash_only: bool = False

    def __post_init__(self):
        if self.trend not in ("slope", "dual") or any(
            type(v) is not bool for v in (self.full_sweep, self.cash_only)
        ):
            raise ValueError("declared trend and boolean filters required")

    @property
    def target_r(self):
        return 2.25


def bridge(bars, contexts, rule):
    clocks = [c["observed_at"] for c in contexts]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique completed H1 contexts required")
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
        direction = context[rule.trend + "_direction"] if context["observed_hours"] >= 100 else None
        clock = bar.close_time
        if context["observed_at"] < clock.replace(minute=0, second=0, microsecond=0) or (
            gap_open is not None and context["observed_at"] < gap_open
        ):
            direction = None
        state = context.copy() | dict(
            direction=direction,
            structure_known_at=context["observed_at"] if direction else None,
            observed_at=clock,
            last_h1_observed_at=context["observed_at"],
            timeframe="H1",
            context_kind="observed_h1_ema_trend",
            observation_kind="m5_decision_with_prior_complete_h1_trend",
            trend_rule=rule.trend,
        )
        result.append(state)
    return result


def scan(bars, contexts, spec, rule):
    _validate(bars, "M5", spec.symbol)
    supplied = bridge(bars, contexts, rule)
    daily = previous_day_levels(bars)
    signal_rule = SignalRule(h1_hours=24, zone_bars=30, sweep_required=True, entry_mode="inversion")
    ifvg = ifvg_scan(bars, supplied, spec, signal_rule, daily["levels"])
    blocks = order_block_source(bars, supplied, spec, daily["levels"])
    bar_by_close = {bar.close_time: bar for bar in bars}
    setups, decisions = [], []
    for parent in merge_sources(ifvg["setups"], blocks["setups"]):
        clock = parent.inversion_time
        if rule.cash_only and not cash_clock(bar_by_close[clock].open_time):
            decisions.append(
                dict(
                    known_at=clock,
                    reason="outside_cash_source_window",
                    parent_setup_id=parent.setup_id,
                )
            )
            continue
        if parent.details.get("source_kind") != "order_block":
            parent = replace(parent, details=parent.details | dict(ifvg_signal_rule=signal_rule))
        child = annotate(widen(regionalize(parent, bars, spec)), bars, spec)
        if rule.full_sweep:
            child = protect_setup(child, bars, spec, include_pivot=False)
        identity = stable_id("h1-trend-zone-entry-v1", rule, child.setup_id)
        child = replace(
            child,
            setup_id=identity,
            h1_status="h1_trend_aligned",
            version="h1-trend-zone-entry-v1",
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
            dict(known_at=clock, reason="completed_h1_trend_zone_entry", setup_id=identity)
        )
    return dict(
        setups=setups,
        decisions=decisions,
        supplied_contexts=supplied,
        ifvg_decisions=ifvg["decisions"],
        block_decisions=blocks["decisions"],
    )
