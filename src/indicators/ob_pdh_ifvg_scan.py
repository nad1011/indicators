"""Baseline M5 IFVG rules with an explicitly supplied completed H1 context."""

from collections import deque
from dataclasses import replace
from datetime import timedelta

from indicators.domain import Setup, stable_id
from indicators.h1_session_continuity import _pivots, _ticks_beyond, _validate


def scan(m5, contexts, spec, rule, external_levels=()):
    _validate(m5, "M5", spec.symbol)
    timeline = list(contexts)
    clocks = [c["observed_at"] for c in timeline]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique completed H1 observations required")
    external = sorted(external_levels, key=lambda x: (x["known_at"], x["id"]))
    external_pointer = 0
    pointer, context, segment = 0, None, 0
    zones, levels, sweeps = [], [], {}
    ranges = deque(maxlen=14)
    setups, decisions, gap_events = [], [], []
    pending = []
    for index, bar in enumerate(m5):
        if index and m5[index - 1].close_time != bar.open_time:
            context = None
            gap_events.append(
                dict(observed_at=bar.open_time, missing_from=m5[index - 1].close_time)
            )
            for waiting in pending:
                decisions.append(
                    dict(
                        zone_id=waiting["zone_id"],
                        decision_time=bar.open_time,
                        allowed=False,
                        stage="retest_cancelled",
                        direction=waiting["setup"].direction,
                        reasons=["m5_gap_retest_cancelled"],
                    )
                )
            # Historical H1 closes inside missing M5 coverage cannot restore direction.
            while pointer < len(timeline) and timeline[pointer]["observed_at"] < bar.open_time:
                pointer += 1
            segment = index
            zones, sweeps = [], {}
            levels = [level for level in levels if "valid_until" in level]
            ranges.clear()
            pending.clear()
        while pointer < len(timeline) and timeline[pointer]["observed_at"] <= bar.close_time:
            context = timeline[pointer]
            pointer += 1
        atr = sum(ranges) / 14 if len(ranges) == 14 else None
        previous = m5[index - 1].close if index > segment else bar.open
        ranges.append(max(bar.high - bar.low, abs(bar.high - previous), abs(bar.low - previous)))
        while (
            external_pointer < len(external)
            and external[external_pointer]["known_at"] <= bar.open_time
        ):
            level = external[external_pointer]
            external_pointer += 1
            levels = [
                x for x in levels if "valid_until" not in x or x["known_at"] == level["known_at"]
            ]
            levels.append(level)
        levels = [
            level
            for level in levels
            if (
                bar.open_time < level["valid_until"]
                if "valid_until" in level
                else index - level["index"] <= 72
            )
        ]
        prior_levels = [level for level in levels if level["known_at"] <= bar.open_time]
        hits = {}
        consumed = set()
        for level in prior_levels:
            direction = "long" if level["side"] == "low" else "short"
            hit = (
                _ticks_beyond(bar.low, level["price"], spec.tick_size, -1)
                and bar.close > level["price"]
                if direction == "long"
                else _ticks_beyond(bar.high, level["price"], spec.tick_size, 1)
                and bar.close < level["price"]
            )
            if hit:
                consumed.add(level["id"])
                if (
                    direction in hits
                    and "valid_until" not in level
                    and "valid_until" in hits[direction]["level"]
                ):
                    continue
                hits[direction] = dict(
                    level=level, known_at=bar.close_time, index=index, low=bar.low, high=bar.high
                )
        ambiguous = len(hits) == 2
        if not ambiguous:
            sweeps.update(hits)
        levels = [level for level in levels if level["id"] not in consumed]
        levels.extend(_pivots(m5, index, segment))
        for waiting in list(pending):
            original = waiting["setup"]
            sign = 1 if original.direction == "long" else -1
            broken = bar.low <= original.stop_loss if sign == 1 else bar.high >= original.stop_loss
            expired = index - waiting["index"] > 3
            aligned = (
                context is not None
                and context["direction"] == original.direction
                and context["structure_known_at"] is not None
                and bar.close_time - context["structure_known_at"] <= timedelta(hours=rule.h1_hours)
            )
            sweep = original.details["sweep"]
            sweep_expired = rule.sweep_required and (
                sweep is None or index - sweep["index"] > rule.sweep_bars
            )
            if broken or expired or not aligned or sweep_expired or ambiguous:
                pending.remove(waiting)
                decisions.append(
                    dict(
                        zone_id=waiting["zone_id"],
                        decision_time=bar.close_time,
                        allowed=False,
                        stage="retest_cancelled",
                        direction=original.direction,
                        reasons=["pending_retest_invalidated"],
                    )
                )
                continue
            edge = original.zone_high if sign == 1 else original.zone_low
            touched = bar.low <= edge if sign == 1 else bar.high >= edge
            if touched and sign * (bar.close - edge) > 0 and sign * (bar.close - bar.open) > 0:
                pending.remove(waiting)
                distance = sign * (bar.close - original.stop_loss)
                setups.append(
                    replace(
                        original,
                        inversion_time=bar.close_time,
                        entry=bar.close,
                        take_profit=bar.close + sign * 2.25 * distance,
                        details=original.details
                        | dict(
                            original_inversion_time=original.inversion_time,
                            h1_structure=context.copy(),
                        ),
                    )
                )
                decisions.append(
                    dict(
                        zone_id=waiting["zone_id"],
                        decision_time=bar.close_time,
                        allowed=True,
                        stage="entry",
                        direction=original.direction,
                        reasons=[],
                    )
                )
        zones = [zone for zone in zones if index - zone["index"] <= rule.zone_bars]
        for zone in list(zones):
            long = zone["direction"] == "long"
            inverted = bar.close > zone["high"] if long else bar.close < zone["low"]
            if not inverted:
                continue
            zones.remove(zone)
            direction = zone["direction"]
            sweep = sweeps.get(direction)
            recent_sweep = sweep if sweep and index - sweep["index"] <= rule.sweep_bars else None
            allowed_context = (
                context is not None
                and context["direction"] == direction
                and context["structure_known_at"] is not None
                and bar.close_time - context["structure_known_at"] <= timedelta(hours=rule.h1_hours)
            )
            reasons = []
            if not allowed_context:
                reasons.append("missing_aligned_recent_h1_structure")
            if atr is None:
                reasons.append("atr_warmup")
            if ambiguous:
                reasons.append("ambiguous_two_sided_sweep")
            if rule.sweep_required and recent_sweep is None:
                reasons.append("missing_recent_sweep")
            decisions.append(
                dict(
                    zone_id=zone["id"],
                    decision_time=bar.close_time,
                    direction=direction,
                    allowed=not reasons and rule.entry_mode == "inversion",
                    stage="rejected"
                    if reasons
                    else ("entry" if rule.entry_mode == "inversion" else "waiting_retest"),
                    reasons=reasons,
                )
            )
            if reasons:
                continue
            regions = dict(
                ifvg=dict(
                    id=zone["id"], low=zone["low"], high=zone["high"], known_at=zone["known_at"]
                )
            )
            if recent_sweep:
                regions["sweep"] = dict(
                    id=stable_id("sweep", recent_sweep["known_at"], direction),
                    low=recent_sweep["low"],
                    high=recent_sweep["high"],
                    known_at=recent_sweep["known_at"],
                )
            sign = 1 if long else -1
            if sign * (bar.close - bar.open) >= 0.5 * atr:
                for origin in reversed(m5[max(segment, index - 3) : index]):
                    if sign * (origin.close - origin.open) < 0:
                        regions["origin"] = dict(
                            id=stable_id("origin", origin.close_time),
                            low=origin.low,
                            high=origin.high,
                            known_at=bar.close_time,
                        )
                        break
            buffer = max(spec.tick_size, 0.05 * atr)
            stop = (zone["low"] if long else zone["high"]) - sign * buffer
            setups.append(
                Setup(
                    stable_id("h1-m5-session-continuity-v1", zone["id"], bar.close_time, rule),
                    bar.symbol,
                    direction,
                    bar.close_time,
                    bar.close,
                    stop,
                    bar.close + sign * abs(bar.close - stop) * 2.25,
                    2.25,
                    sweep_time=recent_sweep["known_at"] if recent_sweep else None,
                    fvg_time=zone["known_at"],
                    zone_low=zone["low"],
                    zone_high=zone["high"],
                    h1_status="aligned",
                    version="h1-m5-session-continuity-v1",
                    details=dict(
                        atr_inversion=atr,
                        h1_structure=context.copy(),
                        sweep=recent_sweep,
                        stop_regions=regions,
                    ),
                )
            )
            if rule.entry_mode == "retest":
                pending.append(dict(setup=setups.pop(), zone_id=zone["id"], index=index))
        if index - segment >= 2:
            older = m5[index - 2]
            if bar.high < older.low:
                zones.append(
                    dict(
                        id=stable_id("bearish-fvg", bar.close_time),
                        direction="long",
                        low=bar.high,
                        high=older.low,
                        known_at=bar.close_time,
                        index=index,
                    )
                )
            elif bar.low > older.high:
                zones.append(
                    dict(
                        id=stable_id("bullish-fvg", bar.close_time),
                        direction="short",
                        low=older.high,
                        high=bar.low,
                        known_at=bar.close_time,
                        index=index,
                    )
                )
    return dict(
        setups=setups, decisions=decisions, context_events=timeline[:pointer], gap_events=gap_events
    )
