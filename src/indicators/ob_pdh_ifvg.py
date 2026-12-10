"""Causal previous trading day levels and order-block/IFVG source composition."""

from bisect import bisect_left
from collections import defaultdict
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from indicators.domain import stable_id
from indicators.h1_session_continuity import _validate
from indicators.ict_sweep_fvg import beyond
from indicators.order_block import BlockRule
from indicators.order_block import scan as block_scan

NY = ZoneInfo("America/New_York")


def previous_day_levels(bars):
    if not bars:
        return dict(levels=[], decisions=[])
    _validate(bars, "M5", bars[0].symbol)
    groups = defaultdict(list)
    for bar in bars:
        local = bar.open_time.astimezone(NY)
        day = local.date() + timedelta(days=local.hour >= 17)
        groups[day].append(bar)
    levels, decisions = [], []
    for day, selected in sorted(groups.items()):
        end = datetime.combine(day, datetime.min.time(), NY).replace(hour=17).astimezone(UTC)
        start = (
            datetime.combine(day - timedelta(days=1), datetime.min.time(), NY)
            .replace(hour=17)
            .astimezone(UTC)
        )
        if end > bars[-1].close_time or day.weekday() >= 5:
            continue
        partial = bars[0].open_time > start
        gap_count = sum(
            a.close_time != b.open_time for a, b in zip(selected, selected[1:], strict=False)
        )
        decisions.append(
            dict(
                known_at=end,
                start=start,
                end=end,
                allowed=not partial,
                reason="partial_first_day" if partial else "observed_completed_day",
                observed_bars=len(selected),
                internal_gaps=gap_count,
                observed_extrema_only=True,
            )
        )
        if partial:
            continue
        for side, price in (
            ("low", min(b.low for b in selected)),
            ("high", max(b.high for b in selected)),
        ):
            levels.append(
                dict(
                    id=stable_id("previous-trading-day-v1", end, side),
                    side=side,
                    price=price,
                    known_at=end,
                    range_first_open=start,
                    source=f"previous_trading_day_{side}",
                    kind="observed_previous_day_extreme",
                    valid_until=end + timedelta(hours=96),
                    observed_bars=len(selected),
                    internal_gaps=gap_count,
                )
            )
    return dict(levels=levels, decisions=decisions)


def sweep_events(bars, levels, spec):
    """Closed sweeps for confirmed pivots OR external daily levels, gap reset."""
    from indicators.h1_session_continuity import _pivots

    pointer, active, segment, events, recent = 0, [], 0, [], {}
    timeline = sorted(levels, key=lambda x: (x["known_at"], x["id"]))
    for i, bar in enumerate(bars):
        gap = i and bars[i - 1].close_time != bar.open_time
        if gap:
            active = [x for x in active if "valid_until" in x]
            recent, segment = {}, i
        while pointer < len(timeline) and timeline[pointer]["known_at"] <= bar.open_time:
            level = timeline[pointer]
            active = [
                x for x in active if "valid_until" not in x or x["known_at"] == level["known_at"]
            ]
            active.append(level)
            pointer += 1
        active = [
            x
            for x in active
            if (bar.open_time < x["valid_until"] if "valid_until" in x else i - x["index"] <= 72)
        ]
        hits, consumed = {}, set()
        for level in active:
            if level["known_at"] > bar.open_time:
                continue
            sign = 1 if level["side"] == "low" else -1
            price = bar.low if sign == 1 else bar.high
            if (
                beyond(price, level["price"], spec.tick_size, -sign)
                and sign * (bar.close - level["price"]) > 0
            ):
                direction = "long" if sign == 1 else "short"
                if direction not in hits or "valid_until" in level:
                    hits[direction] = dict(
                        level=level, known_at=bar.close_time, index=i, low=bar.low, high=bar.high
                    )
                consumed.add(level["id"])
        if len(hits) != 2:
            recent.update(hits)
        active = [x for x in active if x["id"] not in consumed]
        active.extend(_pivots(bars, i, segment))
        recent = {k: v for k, v in recent.items() if i - v["index"] <= 12}
        events.append(dict(known_at=bar.close_time, sweeps=recent.copy(), ambiguous=len(hits) == 2))
    return events


def order_block_source(bars, contexts, spec, levels):
    raw = block_scan(bars, contexts, spec, BlockRule("near"))
    sweeps = sweep_events(bars, levels, spec)
    clocks = [x["known_at"] for x in sweeps]
    setups, decisions = [], []
    for setup in raw["setups"]:
        j = bisect_left(clocks, setup.inversion_time)
        evidence = sweeps[j]
        sweep = evidence["sweeps"].get(setup.direction)
        allowed = sweep is not None and not evidence["ambiguous"]
        decisions.append(
            dict(
                setup_id=setup.setup_id,
                decision_time=setup.inversion_time,
                allowed=allowed,
                reason="order_block_sweep" if allowed else "missing_unambiguous_recent_sweep",
            )
        )
        if not allowed:
            continue
        regions = setup.details["stop_regions"] | dict(
            sweep=dict(
                id=stable_id("ob-sweep-region", sweep["known_at"], setup.direction),
                low=sweep["low"],
                high=sweep["high"],
                known_at=sweep["known_at"],
            )
        )
        setups.append(
            replace(
                setup,
                sweep_time=sweep["known_at"],
                details=setup.details
                | dict(
                    sweep=sweep,
                    stop_regions=regions,
                    source_kind="order_block",
                    order_block=setup.details["order_block"] | dict(sweep=sweep),
                ),
            )
        )
    return dict(setups=setups, decisions=decisions, block_decisions=raw["decisions"])


def merge_sources(ifvg, blocks):
    selected = {
        (s.direction, s.inversion_time): s for s in sorted(blocks, key=lambda x: x.setup_id)
    }
    for setup in sorted(ifvg, key=lambda x: x.setup_id, reverse=True):
        selected[setup.direction, setup.inversion_time] = setup
    return sorted(selected.values(), key=lambda x: (x.inversion_time, x.direction, x.setup_id))


def regionalize(setup, bars, spec):
    from indicators.regional_stop import RegionalRule, transform

    if setup.details.get("source_kind") != "order_block":
        child = transform(setup, bars, spec, RegionalRule("union", 6, 0.05))
    else:
        components = [dict(name=k, **v) for k, v in sorted(setup.details["stop_regions"].items())]
        if any(c["known_at"] > setup.inversion_time for c in components):
            raise ValueError("future stop region")
        region = dict(
            id=stable_id("ob-regional", setup.setup_id),
            low=min(c["low"] for c in components),
            high=max(c["high"] for c in components),
            known_at=setup.inversion_time,
        )
        child = replace(
            setup,
            setup_id=stable_id("ob-regional-setup", setup.setup_id),
            details=setup.details
            | dict(
                parent_setup_id=setup.setup_id,
                regional_evidence=dict(
                    mode="union",
                    lookback=6,
                    buffer_atr=0.05,
                    original_atr=setup.details["atr_inversion"],
                    components=components,
                    tick_size=spec.tick_size,
                ),
                region_buffer_atr=0.05,
                stop_regions=setup.details["stop_regions"] | dict(regional=region),
            ),
        )
    if setup.details.get("source_kind") == "order_block":
        priority = stable_id(
            "ob-pdh-physical-v1",
            setup.direction,
            setup.details["order_block"]["formation_known_at"],
            setup.inversion_time,
        )
    else:
        # Identical to frozen IFVG control, independent of added sweep membership.
        priority = stable_id(
            "h1-fvg-ifvg-physical-v1",
            setup.direction,
            setup.fvg_time,
            setup.details.get("original_inversion_time", setup.inversion_time),
            setup.inversion_time,
        )
    return replace(child, details=child.details | dict(execution_priority=priority))
