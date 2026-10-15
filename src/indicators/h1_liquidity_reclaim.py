"""Completed H1 liquidity sweep/reclaim context; unchanged M5 structural entries."""

from collections import deque
from copy import deepcopy
from dataclasses import dataclass, replace
from datetime import timedelta
from decimal import Decimal

from indicators.calendar import ObservedCalendar
from indicators.domain import stable_id
from indicators.h1_session_continuity import SignalRule, _pivots, _validate
from indicators.new_zone_structure import annotate
from indicators.ob_pdh_ifvg import (
    merge_sources,
    order_block_source,
    previous_day_levels,
    regionalize,
)
from indicators.ob_pdh_ifvg_scan import scan as ifvg_scan
from indicators.retained_h1_respect import bridge
from indicators.s04 import widen
from indicators.s04_refinement import protect_setup
from indicators.trend_structure import trend_timeline
from indicators.value_reversion import cash_clock


@dataclass(frozen=True)
class LiquidityRule:
    reference: str = "range"
    h1_slope: bool = False
    cash_only: bool = False

    def __post_init__(self):
        if self.reference not in ("range", "pivot") or any(
            type(v) is not bool for v in (self.h1_slope, self.cash_only)
        ):
            raise ValueError("declared reference and boolean filters required")

    @property
    def target_r(self):
        return 2.25


def timeline(bars, spec, rule):
    _validate(bars, "H1", spec.symbol)
    calendar, ranges = ObservedCalendar(), deque(maxlen=14)
    levels, consumed, active = [], set(), None
    rolling_extrema = {}
    events, decisions, segment = [], [], 0
    trends = {t["observed_at"]: t for t in trend_timeline(bars, spec)} if rule.h1_slope else {}
    tick = Decimal(str(spec.tick_size))

    def exact(v):
        return Decimal(str(v))

    def record(bar, reason, **fields):
        decisions.append(dict(known_at=bar.close_time, reason=reason, **deepcopy(fields)))

    for i, bar in enumerate(bars):
        closure = None
        previous = bars[i - 1].close if i else bar.open
        if i and bars[i - 1].close_time != bar.open_time:
            recognized = calendar.observe(bars[i - 1].close_time, bar.open_time)
            closure = dict(
                start=bars[i - 1].close_time,
                end=bar.open_time,
                recognized=recognized,
                known_at=bar.close_time,
            )
            segment, levels, consumed = i, [], set()
            rolling_extrema.clear()
            if not recognized:
                active = None
                ranges.clear()
                previous = bar.open
            record(
                bar,
                "recognized_closure" if recognized else "unknown_closure_reset",
                closure=closure,
            )
        atr = sum(ranges) / Decimal(14) if len(ranges) == 14 else None
        ranges.append(
            max(
                exact(bar.high) - exact(bar.low),
                abs(exact(bar.high) - exact(previous)),
                abs(exact(bar.low) - exact(previous)),
            )
        )
        if active:
            sign = 1 if active["direction"] == "long" else -1
            reason = (
                "context_age_expired"
                if bar.close_time - active["known_at"] > timedelta(hours=24)
                else "protected_sweep_close_broken"
                if sign * (exact(bar.close) - exact(active["protected_level"])) < 0
                else None
            )
            if reason:
                record(bar, reason, active=active)
                active = None
        levels = [z for z in levels if i - z["index"] <= 72 and z["id"] not in consumed]
        references = levels
        if rule.reference == "range":
            references = []
            if i - segment >= 6:
                prior = bars[i - 6 : i]
                for side in ("low", "high"):
                    price = (min if side == "low" else max)(getattr(b, side) for b in prior)
                    physical = rolling_extrema.get(side)
                    if physical is None or physical["price"] != price:
                        forming = next(b for b in prior if getattr(b, side) == price)
                        physical = dict(price=price, formed_at=forming.close_time)
                        rolling_extrema[side] = physical
                    identity = stable_id(
                        "h1-six-bar-extreme-v1", side, physical["formed_at"], price
                    )
                    references.append(
                        dict(
                            id=identity,
                            side=side,
                            price=price,
                            formed_at=physical["formed_at"],
                            known_at=prior[-1].close_time,
                            reference_first_open=prior[0].open_time,
                        )
                    )
        hit, qualified = [], {}
        for level in references:
            if level["id"] in consumed or level["known_at"] > bar.open_time:
                continue
            sign = 1 if level["side"] == "low" else -1
            adverse = bar.low if sign == 1 else bar.high
            if sign * (exact(level["price"]) - exact(adverse)) < tick:
                continue
            consumed.add(level["id"])
            hit.append(level)
            qualifies = bool(
                atr is not None
                and sign * (exact(bar.close) - exact(level["price"])) >= tick
                and sign * (exact(bar.close) - exact(bar.open)) >= Decimal(".25") * atr
                and sign * (exact(bar.close) - (exact(bar.high) + exact(bar.low)) / 2) >= 0
            )
            record(
                bar,
                "qualified_h1_liquidity_reclaim"
                if qualifies
                else "weak_first_liquidity_penetration",
                level=level,
                prior_atr_exact=str(atr) if atr is not None else None,
                candle=dict(open=bar.open, high=bar.high, low=bar.low, close=bar.close),
            )
            if qualifies:
                qualified[sign] = level
        if len({z["side"] for z in hit}) > 1:
            active = None
            record(bar, "two_sided_h1_penetration", levels=hit)
        elif qualified:
            sign, level = next(iter(qualified.items()))
            active = dict(
                id=stable_id("h1-liquidity-context-v1", level["id"], bar.close_time),
                direction="long" if sign == 1 else "short",
                known_at=bar.close_time,
                protected_level=bar.low if sign == 1 else bar.high,
                level=deepcopy(level),
                sweep_bar=dict(
                    open_time=bar.open_time,
                    close_time=bar.close_time,
                    open=bar.open,
                    high=bar.high,
                    low=bar.low,
                    close=bar.close,
                ),
                prior_atr_exact=str(atr),
            )
        direction = active["direction"] if active else None
        trend = trends.get(bar.close_time)
        if (
            rule.h1_slope
            and direction
            and not (
                trend and trend["observed_hours"] >= 100 and trend["slope_direction"] == direction
            )
        ):
            record(bar, "completed_h1_slope_rejected", active=active)
            direction = None
        events.append(
            dict(
                direction=direction,
                structure_known_at=active["known_at"] if direction else None,
                protected_level=active["protected_level"] if direction else None,
                observed_at=bar.close_time,
                h1_closure=deepcopy(closure),
                context_kind="observed_h1_liquidity_reclaim",
                h1_liquidity=deepcopy(active),
                h1_trend_context=deepcopy(trend) if trend else {},
            )
        )
        if rule.reference == "pivot":
            for z in _pivots(bars, i, segment):
                levels.append(z | dict(formed_at=z["pivot_time"]))
    return dict(context_events=events, decisions=decisions)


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
        identity = stable_id("h1-liquidity-reclaim-source-v1", rule, child.setup_id)
        child = replace(
            child,
            setup_id=identity,
            version="h1-liquidity-reclaim-source-v1",
            h1_status="h1_liquidity_reclaim_aligned",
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
            dict(
                known_at=child.inversion_time,
                reason="h1_liquidity_reclaim_entry",
                setup_id=identity,
            )
        )
    return dict(
        setups=setups,
        decisions=decisions,
        supplied_contexts=supplied,
        ifvg_decisions=ifvg["decisions"],
        block_decisions=blocks["decisions"],
    )
