"""First completed midpoint rejection after an actual sweep/IFVG/OB source."""

from bisect import bisect_left, bisect_right
from dataclasses import dataclass, replace
from datetime import timedelta
from decimal import Decimal

from indicators.domain import stable_id
from indicators.h1_m5_management import rounded
from indicators.h1_session_continuity import _validate
from indicators.h1_trend_zone import TrendZoneRule
from indicators.h1_trend_zone import scan as trend_sources
from indicators.new_zone_structure import annotate
from indicators.ob_pdh_ifvg import merge_sources
from indicators.s04 import sources as fvg_sources
from indicators.s04_refinement import protect_setup
from indicators.value_reversion import cash_clock


@dataclass(frozen=True)
class RetestRule:
    context: str = "fvg"
    cash_only: bool = False
    ifvg_only: bool = False

    def __post_init__(self):
        if self.context not in ("fvg", "slope") or any(
            type(v) is not bool for v in (self.cash_only, self.ifvg_only)
        ):
            raise ValueError("declared context and boolean filters required")

    @property
    def target_r(self):
        return 2.25


def defer(parents, bars, contexts, spec, rule):
    _validate(bars, "M5", spec.symbol)
    clocks = [c["observed_at"] for c in contexts]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique completed H1 observations required")
    bar_clocks = [b.close_time for b in bars]
    gaps, last_gap = [], None
    for i, bar in enumerate(bars):
        if i and bars[i - 1].close_time != bar.open_time:
            last_gap = bar.open_time
        gaps.append(last_gap)
    setups, decisions = [], []
    tick = Decimal(str(spec.tick_size))

    def exact(price):
        return Decimal(str(price))

    def record(clock, reason, parent, **fields):
        decisions.append(
            dict(known_at=clock, reason=reason, parent_setup_id=parent.setup_id, **fields)
        )

    for parent in parents:
        index = bisect_left(bar_clocks, parent.inversion_time)
        if index == len(bars) or bar_clocks[index] != parent.inversion_time:
            raise ValueError("observed completed parent signal required")
        if rule.ifvg_only and parent.details.get("source_kind") == "order_block":
            record(parent.inversion_time, "ifvg_only_parent_filter", parent)
            continue
        if rule.cash_only and not cash_clock(bars[index].open_time):
            record(parent.inversion_time, "outside_cash_parent_window", parent)
            continue
        sign = 1 if parent.direction == "long" else -1
        region = parent.details["stop_regions"]["regional"]
        atr = parent.details["atr_inversion"]
        buffer = max(spec.tick_size, 0.25 * atr)
        stop = rounded(
            (region["low"] if sign == 1 else region["high"]) - sign * buffer,
            spec.tick_size,
            sign == -1,
        )
        midpoint = (exact(parent.zone_low) + exact(parent.zone_high)) / 2
        record(
            parent.inversion_time, "await_first_midpoint_retest", parent, midpoint=float(midpoint)
        )
        for j in range(index + 1, min(len(bars), index + 8)):
            bar = bars[j]
            clock = bar.close_time
            reason = None
            if bars[j - 1].close_time != bar.open_time:
                reason = "m5_gap_cancels_pending"
            elif j - index > 6:
                reason = "six_bar_retest_expired"
            pointer = bisect_right(clocks, clock) - 1
            context = contexts[pointer] if pointer >= 0 else None
            direction = (
                context.get("direction")
                if context and rule.context == "fvg"
                else context.get("slope_direction")
                if context
                else None
            )
            aligned = bool(
                context
                and direction == parent.direction
                and context["observed_at"] >= clock.replace(minute=0, second=0, microsecond=0)
                and context["observed_at"] <= clock
                and (gaps[j] is None or context["observed_at"] >= gaps[j])
                and (rule.context != "slope" or context["observed_hours"] >= 100)
                and (
                    rule.context != "fvg"
                    or context["structure_known_at"] is not None
                    and timedelta(0) <= clock - context["structure_known_at"] <= timedelta(hours=24)
                )
            )
            if reason is None and not aligned:
                reason = "completed_h1_context_lost"
            adverse = bar.low if sign == 1 else bar.high
            if reason is None and sign * (exact(adverse) - exact(stop)) <= 0:
                reason = "parent_structural_stop_reached"
            if reason:
                record(clock, reason, parent)
                break
            if sign * (exact(adverse) - midpoint) > 0:
                continue
            reason = (
                "outside_cash_first_touch"
                if rule.cash_only and not cash_clock(bar.open_time)
                else "weak_first_midpoint_touch"
                if sign * (exact(bar.close) - exact(bar.open)) <= 0
                or sign * (exact(bar.close) - midpoint) < tick
                else "no_improved_retest_close"
                if sign * (exact(parent.entry) - exact(bar.close)) < tick
                else None
            )
            if reason:
                record(clock, reason, parent)
                break
            leg = bars[index : j + 1]
            component = dict(
                name="parent_to_retest_leg",
                low=min(b.low for b in leg),
                high=max(b.high for b in leg),
                first_open=leg[0].open_time,
                known_at=clock,
            )
            low, high = min(region["low"], component["low"]), max(region["high"], component["high"])
            identity = stable_id("confirmed-zone-retest-v1", rule, parent.setup_id, clock)
            final_region = dict(
                id=stable_id("confirmed-zone-retest-region-v1", identity),
                low=low,
                high=high,
                known_at=clock,
            )
            final_stop = rounded(
                (low if sign == 1 else high) - sign * buffer, spec.tick_size, sign == -1
            )
            detail = parent.details
            evidence = detail["regional_evidence"]
            child = replace(
                parent,
                setup_id=identity,
                inversion_time=clock,
                entry=bar.close,
                stop_loss=final_stop,
                take_profit=bar.close + 2.25 * (bar.close - final_stop),
                actual_rr=2.25,
                h1_status="h1_retest_aligned",
                version="confirmed-zone-retest-v1",
                details=detail
                | dict(
                    execution_rule=rule,
                    target_r=2.25,
                    h1_retest_context=context.copy(),
                    campaign_region=final_region.copy(),
                    stop_regions=detail["stop_regions"] | dict(regional=final_region),
                    regional_evidence=evidence
                    | dict(components=evidence["components"] + [component]),
                    retest_evidence=dict(
                        parent_setup_id=parent.setup_id,
                        parent_known_at=parent.inversion_time,
                        parent_reference=parent.entry,
                        midpoint=float(midpoint),
                        first_touch_known_at=clock,
                        original_atr=atr,
                        first_open=bars[index + 1].open_time,
                        retest_bars=j - index,
                    ),
                ),
            )
            setups.append(child)
            record(clock, "completed_first_midpoint_rejection", parent, setup_id=identity)
            break
    decisions.sort(key=lambda d: (d["known_at"], d["parent_setup_id"]))
    selected = merge_sources(
        [s for s in setups if s.details.get("source_kind") != "order_block"],
        [s for s in setups if s.details.get("source_kind") == "order_block"],
    )
    selected_ids = {s.setup_id for s in selected}
    for setup in setups:
        if setup.setup_id not in selected_ids:
            decisions.append(
                dict(
                    known_at=setup.inversion_time,
                    reason="same_close_source_priority",
                    setup_id=setup.setup_id,
                    parent_setup_id=setup.details["retest_evidence"]["parent_setup_id"],
                )
            )
    decisions.sort(key=lambda d: (d["known_at"], d["parent_setup_id"]))
    return dict(setups=selected, decisions=decisions)


def scan(bars, h1, spec, rule):
    if rule.context == "fvg":
        parent_result = fvg_sources(bars, h1, spec)
        contexts = parent_result["contexts"]
        parents = []
        for parent in parent_result["setups"]:
            child = protect_setup(annotate(parent, bars, spec), bars, spec, include_pivot=False)
            parents.append(
                replace(
                    child,
                    details=child.details
                    | dict(campaign_region=child.details["stop_regions"]["regional"].copy()),
                )
            )
    else:
        from indicators.trend_structure import trend_timeline

        contexts = trend_timeline(h1, spec)
        parent_result = trend_sources(bars, contexts, spec, TrendZoneRule(full_sweep=True))
        parents = parent_result["setups"]
    return defer(parents, bars, contexts, spec, rule) | dict(
        parents=parents,
        contexts=contexts,
        parent_ifvg_decisions=parent_result["ifvg_decisions"],
        parent_block_decisions=parent_result["block_decisions"],
    )
