"""Causal ordinary FVG continuation with nearby liquidity rejection."""

from collections import deque
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_session_continuity import _pivots, _validate
from indicators.ict_sweep_fvg import beyond


@dataclass(frozen=True)
class ContinuationRule:
    sweep_timing: str = "before_formation"
    entry_depth: str = "near"

    def __post_init__(self):
        if self.sweep_timing not in ("before_formation", "pullback") or self.entry_depth not in (
            "near",
            "midpoint",
        ):
            raise ValueError("declared FVG continuation rule required")


def scan(bars, context_events, spec, rule):
    _validate(bars, "M5", spec.symbol)
    times = [e["observed_at"] for e in context_events]
    if times != sorted(set(times)):
        raise ValueError("ordered unique H1 contexts required")
    pointer, context, segment = 0, None, 0
    ranges, prior_atrs = deque(maxlen=14), []
    levels, sweeps, zones, setups, decisions = [], [], [], [], []

    def aligned(direction, clock):
        return bool(
            context
            and context["direction"] == direction
            and context["structure_known_at"] is not None
            and context["observed_at"] >= clock.replace(minute=0, second=0, microsecond=0)
            and timedelta(0) <= clock - context["structure_known_at"] <= timedelta(hours=24)
        )

    def record(stage, bar, allowed, reason, **evidence):
        decisions.append(
            dict(stage=stage, known_at=bar.close_time, allowed=allowed, reason=reason, **evidence)
        )

    for index, bar in enumerate(bars):
        if index and bars[index - 1].close_time != bar.open_time:
            for zone in zones:
                record("retest_cancelled", bar, False, "m5_gap", zone_id=zone["id"])
            segment = index
            levels, sweeps, zones = [], [], []
            ranges.clear()
        while (
            pointer < len(context_events)
            and context_events[pointer]["observed_at"] <= bar.close_time
        ):
            context = context_events[pointer]
            pointer += 1
        atr = sum(ranges) / Decimal(14) if len(ranges) == 14 else None
        prior_atrs.append(atr)
        previous = bars[index - 1].close if index > segment else bar.open
        high, low, previous = (Decimal(str(v)) for v in (bar.high, bar.low, previous))
        ranges.append(max(high - low, abs(high - previous), abs(low - previous)))
        levels = [p for p in levels if index - p["index"] <= 72]
        sweeps = [s for s in sweeps if index - s["index"] <= 6]
        known = [p | dict(kind="pivot") for p in levels if p["known_at"] <= bar.open_time]
        candidates = known.copy()
        if index - segment >= 6:
            prior = bars[index - 6 : index]
            candidates.extend(
                dict(
                    id=stable_id("continuation-range", bar.open_time, side),
                    side=side,
                    price=price,
                    known_at=bar.open_time,
                    index=index - 1,
                    kind="range",
                    range_first_open=prior[0].open_time,
                )
                for side, price in (
                    ("low", min(b.low for b in prior)),
                    ("high", max(b.high for b in prior)),
                )
            )
        hits, consumed = {}, set()
        for level in candidates:
            sign = 1 if level["side"] == "low" else -1
            adverse = bar.low if sign == 1 else bar.high
            if (
                beyond(adverse, level["price"], spec.tick_size, -sign)
                and sign * (Decimal(str(bar.close)) - Decimal(str(level["price"]))) > 0
            ):
                consumed.add(level["id"])
                direction = "long" if sign == 1 else "short"
                previous_hit = hits.get(direction)
                if previous_hit is None or (level["kind"] == "pivot", level["index"]) > (
                    previous_hit["kind"] == "pivot",
                    previous_hit["index"],
                ):
                    hits[direction] = level
        ambiguous = len(hits) == 2
        if ambiguous:
            for zone in zones:
                record(
                    "retest_cancelled", bar, False, "ambiguous_two_sided_sweep", zone_id=zone["id"]
                )
            zones.clear()
            sweeps.clear()
            record("sweep", bar, False, "ambiguous_two_sided_sweep")
        else:
            for direction, level in hits.items():
                sweep = dict(
                    level=level,
                    known_at=bar.close_time,
                    index=index,
                    low=bar.low,
                    high=bar.high,
                    direction=direction,
                )
                if aligned(direction, bar.close_time):
                    sweeps.append(sweep)
                    record("sweep", bar, True, "completed_rejection", evidence=sweep)
                else:
                    record("sweep", bar, False, "missing_aligned_h1", evidence=sweep)

        for zone in list(zones):
            sign = 1 if zone["direction"] == "long" else -1
            reason = None
            if not aligned(zone["direction"], bar.close_time):
                reason = "h1_context_cancelled"
            elif index - zone["index"] > 12:
                reason = "retest_expired"
            elif sign * (Decimal(str(bar.close)) - Decimal(str(zone["far"]))) < 0:
                reason = "fvg_close_invalidated"
            if reason:
                zones.remove(zone)
                record("retest_cancelled", bar, False, reason, zone_id=zone["id"])
                continue
            adverse = bar.low if sign == 1 else bar.high
            if (
                zone["touched_index"] is None
                and sign * (Decimal(str(adverse)) - zone["entry_level"]) <= 0
            ):
                zone["touched_index"] = index
            touched = zone["touched_index"]
            if touched is None:
                continue
            zone["pullback_low"] = min(zone.get("pullback_low", bar.low), bar.low)
            zone["pullback_high"] = max(zone.get("pullback_high", bar.high), bar.high)
            if (
                not beyond(bar.close, zone["entry_level"], spec.tick_size, sign)
                or sign * (Decimal(str(bar.close)) - Decimal(str(bar.open))) <= 0
                or atr is None
            ):
                continue
            eligible = [
                s
                for s in sweeps
                if s["direction"] == zone["direction"]
                and (
                    s["index"] <= zone["index"] and zone["index"] - s["index"] <= 6
                    if rule.sweep_timing == "before_formation"
                    else s["index"] > zone["index"] and s["index"] >= touched
                )
            ]
            if not eligible:
                record(
                    "entry_filter", bar, False, "missing_timing_qualified_sweep", zone_id=zone["id"]
                )
                continue
            sweep = max(eligible, key=lambda s: s["index"])
            zones.remove(zone)
            ident = stable_id("fvg-continuation-v1", zone["id"], bar.close_time, rule)
            stop_regions = dict(
                sweep=dict(
                    id=stable_id("continuation-sweep-region", ident),
                    low=sweep["low"],
                    high=sweep["high"],
                    known_at=sweep["known_at"],
                ),
                pullback=dict(
                    id=stable_id("continuation-pullback-region", ident),
                    low=zone["pullback_low"],
                    high=zone["pullback_high"],
                    known_at=bar.close_time,
                ),
                ifvg=dict(
                    id=zone["id"], low=zone["low"], high=zone["high"], known_at=zone["known_at"]
                ),
            )
            stop = (sweep["low"] if sign == 1 else sweep["high"]) - sign * max(
                spec.tick_size, 0.05 * float(atr)
            )
            pattern = dict(
                family="fvg_continuation",
                entry_type="completed_retest_then_next_open",
                rule=rule,
                sweep=sweep,
                formation=zone["formation"],
                retest_known_at=bars[touched].close_time,
                reclaim_level=float(zone["entry_level"]),
                reclaim_level_exact=str(zone["entry_level"]),
                confirmation_known_at=bar.close_time,
                confirmation_prior_atr_exact=str(atr),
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
                    fvg_time=zone["known_at"],
                    zone_low=zone["low"],
                    zone_high=zone["high"],
                    h1_status="aligned",
                    version="fvg-continuation-v1",
                    details=dict(
                        atr_inversion=float(atr),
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
                "continuation_fvg_reclaimed",
                setup_id=ident,
                zone_id=zone["id"],
                evidence=pattern,
            )

        if index - segment >= 2 and prior_atrs[index - 1] is not None and not ambiguous:
            older, middle = bars[index - 2 : index]
            for direction, sign, gap in (
                ("long", 1, (older.high, bar.low)),
                ("short", -1, (bar.high, older.low)),
            ):
                if (
                    not beyond(gap[1], gap[0], spec.tick_size, 1)
                    or sign * (Decimal(str(middle.close)) - Decimal(str(middle.open)))
                    < Decimal(".5") * prior_atrs[index - 1]
                ):
                    continue
                formation = dict(
                    known_at=bar.close_time,
                    low=gap[0],
                    high=gap[1],
                    middle_prior_atr_exact=str(prior_atrs[index - 1]),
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
                if not aligned(direction, bar.close_time):
                    record(
                        "fvg",
                        bar,
                        False,
                        "missing_aligned_h1",
                        evidence=formation,
                        direction=direction,
                    )
                    continue
                near = gap[1] if sign == 1 else gap[0]
                entry_level = (
                    Decimal(str(near))
                    if rule.entry_depth == "near"
                    else (Decimal(str(gap[0])) + Decimal(str(gap[1]))) / 2
                )
                zone = dict(
                    id=stable_id("continuation-fvg", bar.close_time, direction, rule),
                    direction=direction,
                    low=gap[0],
                    high=gap[1],
                    near=near,
                    far=gap[0] if sign == 1 else gap[1],
                    entry_level=entry_level,
                    index=index,
                    known_at=bar.close_time,
                    formation=formation,
                    touched_index=None,
                )
                zones.append(zone)
                record(
                    "fvg", bar, True, "ordinary_fvg_formed", zone_id=zone["id"], evidence=formation
                )
        levels = [
            p
            for p in levels
            if p["id"] not in consumed
            and not beyond(bar.close, p["price"], spec.tick_size, 1 if p["side"] == "high" else -1)
        ]
        levels.extend(_pivots(bars, index, segment, 2))
    return dict(setups=setups, decisions=decisions, context_events=context_events)


def entry_reason(setup, actual_entry):
    pattern = setup.details["ict_pattern"]
    return (
        f"H1 cùng hướng {setup.direction}, cấu trúc đóng lúc "
        f"{setup.details['h1_structure']['structure_known_at'].isoformat()}. "
        f"FVG tiếp diễn {setup.zone_low:g}–{setup.zone_high:g} tạo bởi displacement "
        f"lúc {setup.fvg_time.isoformat()}. Sweep {pattern['sweep']['level']['price']:g} "
        f"đã đóng phục hồi lúc {setup.sweep_time.isoformat()}; "
        f"nến hồi chạm mức {pattern['reclaim_level']:g} rồi đóng reclaim lúc "
        f"{setup.inversion_time.isoformat()}. Entry ở open M5 kế tiếp; "
        f"giá khớp thực tế {actual_entry:g}."
    )
