"""H1 continuity across previously observed recurring closures; frozen v2 unchanged."""

from collections import deque
from dataclasses import dataclass, replace
from datetime import timedelta
from decimal import Decimal

from indicators.calendar import ObservedCalendar
from indicators.domain import Setup, stable_id


@dataclass(frozen=True)
class SignalRule:
    h1_pivot_width: int = 1
    h1_hours: int = 8
    zone_bars: int = 30
    sweep_bars: int = 12
    sweep_required: bool = False
    entry_mode: str = "inversion"

    def __post_init__(self):
        if type(self.h1_pivot_width) is not int or self.h1_pivot_width not in (1, 2):
            raise ValueError("declared H1 pivot width required")
        if type(self.sweep_required) is not bool or any(
            type(value) is not int for value in (self.h1_hours, self.zone_bars, self.sweep_bars)
        ):
            raise ValueError("typed declared rule fields required")
        if self.h1_hours not in (4, 8, 24) or self.zone_bars not in (6, 12, 30):
            raise ValueError("declared structure and zone ages required")
        if self.sweep_bars != 12 or self.entry_mode not in ("inversion", "retest"):
            raise ValueError("declared sweep age and entry mode required")


def _pivots(bars, index, segment, width=2):
    if index - segment < 2 * width:
        return []
    window = bars[index - 2 * width : index + 1]
    center = window[width]
    neighbors = window[:width] + window[width + 1 :]
    result = []
    for side, price, confirmed in (
        ("high", center.high, all(center.high > b.high for b in neighbors)),
        ("low", center.low, all(center.low < b.low for b in neighbors)),
    ):
        if confirmed:
            result.append(
                dict(
                    id=stable_id(center.timeframe, side, center.close_time),
                    side=side,
                    price=price,
                    pivot_time=center.close_time,
                    known_at=bars[index].close_time,
                    index=index - width,
                )
            )
    return result


def _validate(bars, timeframe, symbol):
    if any(b.timeframe != timeframe or b.symbol != symbol for b in bars):
        raise ValueError("consistent symbol and timeframe required")
    if any(a.close_time > b.open_time for a, b in zip(bars, bars[1:], strict=False)):
        raise ValueError("strictly ordered nonoverlapping bars required")


def _ticks_beyond(price, level, tick, sign):
    return sign * (Decimal(str(price)) - Decimal(str(level))) >= Decimal(str(tick))


def structure_timeline(h1, spec, pivot_width=2):
    _validate(h1, "H1", spec.symbol)
    levels = {}
    calendar = ObservedCalendar()
    segment = 0
    state = dict(direction=None, structure_known_at=None, protected_level=None)
    result = []
    for index, bar in enumerate(h1):
        closure = None
        if index and h1[index - 1].close_time != bar.open_time:
            gap_start = h1[index - 1].close_time
            recognized = calendar.observe(gap_start, bar.open_time)
            closure = dict(
                start=gap_start, end=bar.open_time, recognized=recognized, known_at=bar.close_time
            )
            # Never construct pivots across a closure. Only keep previously
            # confirmed levels/state when this closure has repeated causally.
            segment = index
            if not recognized:
                levels.clear()
                state = dict(direction=None, structure_known_at=None, protected_level=None)
        for pivot in _pivots(h1, index, segment, pivot_width):
            levels[pivot["side"]] = pivot
        high, low = levels.get("high"), levels.get("low")
        direction = None
        if high and low:
            if _ticks_beyond(bar.close, high["price"], spec.tick_size, 1):
                direction = "long"
            elif _ticks_beyond(bar.close, low["price"], spec.tick_size, -1):
                direction = "short"
        if direction and (
            state["direction"] != direction
            or state.get("broken_level_id")
            != levels["high" if direction == "long" else "low"]["id"]
        ):
            broken = levels["high" if direction == "long" else "low"]
            protected = levels["low" if direction == "long" else "high"]
            state = dict(
                direction=direction,
                structure_known_at=bar.close_time,
                protected_level=protected["price"],
                broken_level_id=broken["id"],
                protected_level_id=protected["id"],
            )
        elif state["direction"] and (
            bar.close < state["protected_level"]
            if state["direction"] == "long"
            else bar.close > state["protected_level"]
        ):
            state = dict(direction=None, structure_known_at=None, protected_level=None)
        result.append(state | dict(observed_at=bar.close_time, h1_closure=closure))
    return result


def scan(m5, h1, spec, rule):
    _validate(m5, "M5", spec.symbol)
    timeline = structure_timeline(h1, spec, rule.h1_pivot_width)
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
            zones, levels, sweeps = [], [], {}
            ranges.clear()
            pending.clear()
        while pointer < len(timeline) and timeline[pointer]["observed_at"] <= bar.close_time:
            context = timeline[pointer]
            pointer += 1
        atr = sum(ranges) / 14 if len(ranges) == 14 else None
        previous = m5[index - 1].close if index > segment else bar.open
        ranges.append(max(bar.high - bar.low, abs(bar.high - previous), abs(bar.low - previous)))
        levels = [level for level in levels if index - level["index"] <= 72]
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
