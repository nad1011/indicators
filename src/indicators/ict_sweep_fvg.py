"""Closed-bar ICT-inspired sweep, swing break and ordinary FVG reclaim."""

from collections import deque
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_m5_capacity import NY
from indicators.h1_session_continuity import _pivots, _validate


@dataclass(frozen=True)
class PatternRule:
    sweep: str = "pivot"
    window: str = "all"

    def __post_init__(self):
        if self.sweep not in ("pivot", "range") or self.window not in ("all", "silver_bullet"):
            raise ValueError("declared ICT sweep and time window required")


def window_key(clock):
    local = clock.astimezone(NY)
    if local.weekday() >= 5 or local.hour not in (3, 10, 14):
        return None
    return f"{local.date().isoformat()}/{local.hour:02d}"


def beyond(price, level, tick, sign):
    return sign * (Decimal(str(price)) - Decimal(str(level))) >= Decimal(str(tick))


def scan(bars, context_events, spec, rule):
    _validate(bars, "M5", spec.symbol)
    times = [e["observed_at"] for e in context_events]
    if times != sorted(set(times)):
        raise ValueError("ordered unique H1 contexts required")
    pointer, context, segment = 0, None, 0
    ranges, prior_atr = deque(maxlen=14), []
    levels, sequences, zones, setups, decisions = [], {}, [], [], []

    def record(stage, bar, allowed, reason, **evidence):
        decisions.append(
            dict(stage=stage, known_at=bar.close_time, allowed=allowed, reason=reason, **evidence)
        )

    def aligned(direction, clock):
        return bool(
            context
            and context["direction"] == direction
            and context["structure_known_at"] is not None
            and context["observed_at"] >= clock.replace(minute=0, second=0, microsecond=0)
            and timedelta(0) <= clock - context["structure_known_at"] <= timedelta(hours=24)
        )

    for index, bar in enumerate(bars):
        if index and bars[index - 1].close_time != bar.open_time:
            for zone in zones:
                record("retest_cancelled", bar, False, "m5_gap", zone_id=zone["id"])
            for sequence in sequences.values():
                record("sequence_cancelled", bar, False, "m5_gap", sequence_id=sequence["id"])
            segment = index
            levels, sequences, zones = [], {}, []
            ranges.clear()
        while (
            pointer < len(context_events)
            and context_events[pointer]["observed_at"] <= bar.close_time
        ):
            context = context_events[pointer]
            pointer += 1
        atr_exact = sum(ranges) / Decimal(14) if len(ranges) == 14 else None
        atr = float(atr_exact) if atr_exact is not None else None
        prior_atr.append(atr_exact)
        previous = bars[index - 1].close if index > segment else bar.open
        high, low, previous = (Decimal(str(v)) for v in (bar.high, bar.low, previous))
        ranges.append(max(high - low, abs(high - previous), abs(low - previous)))
        levels = [level for level in levels if index - level["index"] <= 72]
        known_levels = [level for level in levels if level["known_at"] <= bar.open_time]

        hits, consumed = {}, set()
        candidates = known_levels if rule.sweep == "pivot" else []
        if rule.sweep == "range" and index - segment >= 6:
            prior = bars[index - 6 : index]
            candidates = [
                dict(
                    id=stable_id("ict-range", bar.open_time, side),
                    side=side,
                    price=price,
                    known_at=bar.open_time,
                    pivot_time=prior[0].close_time,
                    index=index - 1,
                )
                for side, price in (
                    ("low", min(b.low for b in prior)),
                    ("high", max(b.high for b in prior)),
                )
            ]
        hits = {}
        consumed = set()
        for level in candidates:
            sign = 1 if level["side"] == "low" else -1
            adverse = bar.low if sign == 1 else bar.high
            if (
                beyond(adverse, level["price"], spec.tick_size, -sign)
                and sign * (Decimal(str(bar.close)) - Decimal(str(level["price"]))) > 0
            ):
                consumed.add(level["id"])
                direction = "long" if sign == 1 else "short"
                if direction not in hits or level["index"] > hits[direction]["index"]:
                    hits[direction] = level
        if len(hits) == 2:
            for zone in zones:
                record(
                    "retest_cancelled", bar, False, "ambiguous_two_sided_sweep", zone_id=zone["id"]
                )
            zones.clear()
            sequences.clear()

        for zone in list(zones):
            sign = 1 if zone["direction"] == "long" else -1
            reason = None
            if not aligned(zone["direction"], bar.close_time):
                reason = "h1_context_cancelled"
            elif index - zone["index"] > 6:
                reason = "retest_expired"
            elif sign * (Decimal(str(bar.close)) - Decimal(str(zone["far"]))) < 0:
                reason = "fvg_close_invalidated"
            elif rule.window == "silver_bullet" and window_key(bar.close_time) != zone["window"]:
                reason = "window_expired"
            if reason:
                zones.remove(zone)
                record("retest_cancelled", bar, False, reason, zone_id=zone["id"])
                continue
            adverse = bar.low if sign == 1 else bar.high
            if zone["touched"] is None and sign * (adverse - zone["near"]) <= 0:
                zone["touched"] = bar.close_time
            if zone["touched"] is not None:
                zone["pullback_low"] = min(zone.get("pullback_low", bar.low), bar.low)
                zone["pullback_high"] = max(zone.get("pullback_high", bar.high), bar.high)
            if (
                zone["touched"] is None
                or not beyond(bar.close, zone["near"], spec.tick_size, sign)
                or sign * (Decimal(str(bar.close)) - Decimal(str(bar.open))) <= 0
                or atr is None
            ):
                continue
            zones.remove(zone)
            ident = stable_id("ict-sweep-fvg-v1", zone["id"], bar.close_time, rule)
            sequence = zone["sequence"]
            sweep = sequence["sweep"]
            stop_regions = dict(
                sweep=dict(
                    id=stable_id("ict-sweep-region", sequence["id"]),
                    low=sweep["low"],
                    high=sweep["high"],
                    known_at=sweep["known_at"],
                ),
                pullback=dict(
                    id=stable_id("ict-pullback-region", ident),
                    low=zone["pullback_low"],
                    high=zone["pullback_high"],
                    known_at=bar.close_time,
                ),
                ifvg=dict(
                    id=zone["id"], low=zone["low"], high=zone["high"], known_at=zone["known_at"]
                ),
            )
            region = stop_regions["sweep"]
            stop = (region["low"] if sign == 1 else region["high"]) - sign * max(
                spec.tick_size, 0.05 * atr
            )
            pattern = dict(
                family="ordinary_fvg",
                entry_type="completed_retest_then_next_open",
                rule=rule,
                sweep=sweep,
                opposite_level=sequence["opposite_level"],
                mss=sequence["mss"],
                formation=zone["formation"],
                retest_known_at=zone["touched"],
                reclaim_level=zone["near"],
                confirmation_known_at=bar.close_time,
                window=zone["window"],
            )
            setups.append(
                Setup(
                    ident,
                    spec.symbol,
                    zone["direction"],
                    bar.close_time,
                    bar.close,
                    stop,
                    bar.close + sign * abs(bar.close - stop) * 2.25,
                    2.25,
                    sweep_time=sweep["known_at"],
                    mss_time=sequence["mss"]["known_at"],
                    fvg_time=zone["known_at"],
                    zone_low=zone["low"],
                    zone_high=zone["high"],
                    h1_status="aligned",
                    version="ict-sweep-fvg-v1",
                    details=dict(
                        atr_inversion=atr,
                        h1_structure=context.copy(),
                        sweep=sweep,
                        stop_regions=stop_regions,
                        ict_pattern=pattern,
                    ),
                )
            )
            record(
                "reclaim_entry",
                bar,
                True,
                "ordinary_fvg_reclaimed",
                setup_id=ident,
                zone_id=zone["id"],
                evidence=pattern,
            )

        for direction, sequence in list(sequences.items()):
            expired = (
                index - sequence["index"] > 12
                if sequence["mss"] is None
                else index - sequence["mss"]["index"] > 6
            )
            if expired or not aligned(direction, bar.close_time):
                del sequences[direction]
                record(
                    "sequence_cancelled", bar, False, "expired_or_h1", sequence_id=sequence["id"]
                )
                continue
            sign = 1 if direction == "long" else -1
            if sequence["mss"] is None and index > sequence["index"] and atr is not None:
                body = sign * (Decimal(str(bar.close)) - Decimal(str(bar.open)))
                broken = beyond(
                    bar.close, sequence["opposite_level"]["price"], spec.tick_size, sign
                )
                if broken and body < Decimal(".5") * atr_exact:
                    del sequences[direction]
                    record(
                        "sequence_cancelled",
                        bar,
                        False,
                        "first_break_without_displacement",
                        sequence_id=sequence["id"],
                    )
                    continue
                if broken:
                    sequence["mss"] = dict(
                        known_at=bar.close_time,
                        index=index,
                        directional_body=float(body),
                        prior_atr=atr,
                        prior_atr_exact=str(atr_exact),
                        broken_level=sequence["opposite_level"].copy(),
                    )
                    record(
                        "mss",
                        bar,
                        True,
                        "completed_displacement_break",
                        sequence_id=sequence["id"],
                        evidence=sequence["mss"],
                    )
            if sequence["mss"] is None or index - segment < 2:
                continue
            older, middle = bars[index - 2 : index]
            sign = 1 if direction == "long" else -1
            gap = (older.high, bar.low) if sign == 1 else (bar.high, older.low)
            middle_atr = prior_atr[index - 1]
            if (
                index - 1 < sequence["mss"]["index"]
                or middle_atr is None
                or not beyond(gap[1], gap[0], spec.tick_size, 1)
                or sign * (Decimal(str(middle.close)) - Decimal(str(middle.open)))
                < Decimal(".5") * middle_atr
            ):
                continue
            window = window_key(bar.close_time)
            del sequences[direction]
            if rule.window == "silver_bullet" and window is None:
                record("fvg", bar, False, "outside_silver_bullet", sequence_id=sequence["id"])
                continue
            formation = dict(
                known_at=bar.close_time,
                low=gap[0],
                high=gap[1],
                middle_prior_atr=float(middle_atr),
                middle_prior_atr_exact=str(middle_atr),
                bars=[
                    dict(
                        open_time=b.open_time,
                        close_time=b.close_time,
                        open=b.open,
                        high=b.high,
                        low=b.low,
                        close=b.close,
                    )
                    for b in (older, middle, bar)
                ],
            )
            zone = dict(
                id=stable_id("ict-ordinary-fvg", sequence["id"], bar.close_time, rule),
                direction=direction,
                low=gap[0],
                high=gap[1],
                known_at=bar.close_time,
                index=index,
                near=gap[1] if sign == 1 else gap[0],
                far=gap[0] if sign == 1 else gap[1],
                sequence=sequence,
                formation=formation,
                window=window,
                touched=None,
            )
            zones.append(zone)
            record("fvg", bar, True, "ordinary_fvg_formed", zone_id=zone["id"], evidence=formation)

        if atr is not None:
            if len(hits) == 2:
                sequences.clear()
                record("sweep", bar, False, "ambiguous_two_sided_sweep")
            else:
                for direction, level in hits.items():
                    opposite = [
                        p
                        for p in known_levels
                        if p["side"] == ("high" if direction == "long" else "low")
                    ]
                    if not opposite or not aligned(direction, bar.close_time):
                        record(
                            "sweep", bar, False, "missing_opposite_pivot_or_h1", direction=direction
                        )
                        continue
                    other = max(opposite, key=lambda p: p["index"])
                    sign = 1 if direction == "long" else -1
                    if any(
                        sign * (Decimal(str(close)) - Decimal(str(other["price"]))) >= 0
                        for close in (bar.close, bars[index - 1].close)
                    ):
                        record(
                            "sweep",
                            bar,
                            False,
                            "opposite_swing_already_broken",
                            direction=direction,
                        )
                        continue
                    ident = stable_id("ict-sweep-sequence", level["id"], bar.close_time, rule)
                    sweep = dict(
                        level=level.copy(),
                        known_at=bar.close_time,
                        index=index,
                        low=bar.low,
                        high=bar.high,
                    )
                    sequences[direction] = dict(
                        id=ident,
                        direction=direction,
                        sweep=sweep,
                        opposite_level=other.copy(),
                        index=index,
                        mss=None,
                    )
                    record(
                        "sweep",
                        bar,
                        True,
                        "completed_rejection",
                        sequence_id=ident,
                        evidence=sweep,
                        opposite_level=other.copy(),
                    )
        levels = [
            level
            for level in levels
            if level["id"] not in consumed
            and not beyond(
                bar.close, level["price"], spec.tick_size, 1 if level["side"] == "high" else -1
            )
        ]
        levels.extend(_pivots(bars, index, segment, 2))
    return dict(setups=setups, decisions=decisions, context_events=context_events)
