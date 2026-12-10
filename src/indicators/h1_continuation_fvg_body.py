"""Ordinary continuation FVG after a known sweep and strong completed M5 body."""

from collections import deque
from copy import deepcopy
from dataclasses import dataclass, replace
from datetime import timedelta
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_session_continuity import _validate
from indicators.ict_sweep_fvg import beyond
from indicators.ob_pdh_ifvg import sweep_events
from indicators.regional_stop import RegionalRule, transform


@dataclass(frozen=True)
class FvgRule:
    edge: str = "near"

    def __post_init__(self):
        if self.edge not in ("near", "midpoint"):
            raise ValueError("declared continuation FVG edge required")


def scan(bars, contexts, spec, rule, external_levels=()):
    _validate(bars, "M5", spec.symbol)
    clocks = [c["observed_at"] for c in contexts]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique completed H1 observations required")
    sweep_timeline = sweep_events(bars, external_levels, spec)
    ranges, atrs = deque(maxlen=14), []
    pointer, context, segment = 0, None, 0
    pending, setups, decisions, observed_contexts = [], [], [], []

    def record(stage, bar, allowed, reason, **evidence):
        decisions.append(
            dict(
                stage=stage,
                known_at=bar.close_time,
                allowed=allowed,
                reason=reason,
                **deepcopy(evidence),
            )
        )

    def aligned(direction, clock):
        return bool(
            context
            and context["direction"] == direction
            and context["structure_known_at"] is not None
            and timedelta(0) <= clock - context["structure_known_at"] <= timedelta(hours=24)
        )

    for i, bar in enumerate(bars):
        if i and bars[i - 1].close_time != bar.open_time:
            for zone in pending:
                record("cancelled", bar, False, "m5_gap", zone_id=zone["id"])
            pending, context, segment = [], None, i
            ranges.clear()
            while pointer < len(contexts) and contexts[pointer]["observed_at"] < bar.open_time:
                pointer += 1
        while pointer < len(contexts) and contexts[pointer]["observed_at"] <= bar.close_time:
            context = contexts[pointer]
            pointer += 1
        observed_contexts.append(context)
        atr = sum(ranges) / Decimal(14) if len(ranges) == 14 else None
        atrs.append(atr)
        previous = bars[i - 1].close if i > segment else bar.open
        high, low, prev = (Decimal(str(v)) for v in (bar.high, bar.low, previous))
        ranges.append(max(high - low, abs(high - prev), abs(low - prev)))
        confirmed = {}
        for zone in list(pending):
            sign = 1 if zone["direction"] == "long" else -1
            adverse = bar.low if sign == 1 else bar.high
            reason = None
            if i - zone["index"] > 12 or i - zone["sweep"]["index"] > 12:
                reason = "zone_or_original_sweep_expired"
            elif not aligned(zone["direction"], bar.close_time):
                reason = "h1_direction_lost"
            elif beyond(adverse, zone["far_edge"], spec.tick_size, -sign):
                reason = "far_edge_wick_broken"
            if reason:
                pending.remove(zone)
                record("cancelled", bar, False, reason, zone_id=zone["id"])
                continue
            overlap = bar.high >= zone["low"] and bar.low <= zone["high"]
            touched = sign * (Decimal(str(adverse)) - Decimal(str(zone["entry_level"]))) <= 0
            reclaim = beyond(bar.close, zone["entry_level"], spec.tick_size, sign)
            directional = sign * (bar.close - bar.open) > 0
            if not (overlap and touched and reclaim and directional):
                continue
            pending.remove(zone)
            if zone["direction"] in confirmed:
                record("collision", bar, False, "earlier_zone_priority", zone_id=zone["id"])
                continue
            confirmed[zone["direction"]] = zone
            ident = stable_id("h1-continuation-body-signal-v1", zone["id"], rule, bar.close_time)
            buffer = max(spec.tick_size, 0.05 * float(atr))
            stop = zone["far_edge"] - sign * buffer
            sweep = zone["sweep"]
            evidence = {k: v for k, v in zone.items() if k != "index"}
            evidence |= dict(rule=rule, confirmation_known_at=bar.close_time)
            regions = dict(
                ifvg=dict(
                    id=zone["id"],
                    low=zone["low"],
                    high=zone["high"],
                    known_at=zone["formation_known_at"],
                ),
                sweep=dict(
                    id=stable_id("continuation-sweep-region", sweep["known_at"], zone["direction"]),
                    low=sweep["low"],
                    high=sweep["high"],
                    known_at=sweep["known_at"],
                ),
                origin=zone["origin"],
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
                    mss_time=None,
                    fvg_time=zone["formation_known_at"],
                    zone_low=zone["low"],
                    zone_high=zone["high"],
                    h1_status="aligned",
                    version="h1-continuation-body-v1",
                    details=dict(
                        source_kind="ordinary_fvg",
                        atr_inversion=float(atr),
                        h1_structure=deepcopy(context),
                        sweep=deepcopy(sweep),
                        stop_regions=deepcopy(regions),
                        ordinary_fvg=deepcopy(evidence),
                    ),
                )
            )
            record("entry", bar, True, "ordinary_fvg_reclaimed", zone_id=zone["id"], setup_id=ident)
        if i - segment < 16:
            continue
        older, middle = bars[i - 2 : i]
        middle_atr = atrs[i - 1]
        for direction, sign, gap in (
            ("long", 1, (older.high, bar.low)),
            ("short", -1, (bar.high, older.low)),
        ):
            if not beyond(gap[1], gap[0], spec.tick_size, 1):
                continue
            reason = None
            prior = bars[i - 7 : i - 1]
            break_level = max(b.high for b in prior) if sign == 1 else min(b.low for b in prior)
            sweep_state = sweep_timeline[i - 2]
            sweep = sweep_state["sweeps"].get(direction)
            body = sign * (Decimal(str(middle.close)) - Decimal(str(middle.open)))
            if middle_atr is None or body < Decimal(".5") * middle_atr:
                reason = "weak_displacement_body"
            elif not aligned(direction, bar.close_time) or not (
                observed_contexts[i - 1]
                and observed_contexts[i - 1]["direction"] == direction
                and observed_contexts[i - 1]["structure_known_at"] is not None
                and timedelta(0)
                <= middle.close_time - observed_contexts[i - 1]["structure_known_at"]
                <= timedelta(hours=24)
            ):
                reason = "missing_aligned_h1"
            elif not sweep or sweep_state["ambiguous"] or i - sweep["index"] > 12:
                reason = "missing_unambiguous_prior_sweep"
            elif sweep["known_at"] > middle.open_time:
                reason = "sweep_not_known_before_displacement"
            if reason:
                record("formation", bar, False, reason, direction=direction)
                continue
            near = gap[1] if sign == 1 else gap[0]
            level = (
                near
                if rule.edge == "near"
                else float((Decimal(str(gap[0])) + Decimal(str(gap[1]))) / 2)
            )
            zone = dict(
                id=stable_id("h1-continuation-body-zone-v1", direction, bar.close_time),
                direction=direction,
                index=i,
                low=gap[0],
                high=gap[1],
                near_edge=near,
                far_edge=gap[0] if sign == 1 else gap[1],
                entry_level=level,
                formation_known_at=bar.close_time,
                displacement_known_at=middle.close_time,
                displacement_atr_exact=str(middle_atr),
                range_break_required=False,
                break_level=dict(
                    price=break_level, known_at=middle.open_time, first_open=prior[0].open_time
                ),
                sweep=deepcopy(sweep),
                origin=dict(
                    id=stable_id("continuation-origin", bar.close_time, direction),
                    low=min(b.low for b in (older, middle, bar)),
                    high=max(b.high for b in (older, middle, bar)),
                    known_at=bar.close_time,
                    first_open=older.open_time,
                ),
            )
            pending.append(zone)
            record("formation", bar, True, "ordinary_fvg_qualified", zone=zone)
    return dict(setups=setups, decisions=decisions)


def regionalize(setup, bars, spec):
    child = transform(setup, bars, spec, RegionalRule())
    priority = stable_id(
        "h1-continuation-body-physical-v1", setup.direction, setup.fvg_time, setup.inversion_time
    )
    return replace(child, details=child.details | dict(execution_priority=priority))


def merge(*streams):
    """Earlier stream wins each direction/clock; never rank on profits or geometry IDs."""
    selected = {}
    for stream in streams:
        for setup in sorted(stream, key=lambda s: (s.fvg_time or s.inversion_time, s.setup_id)):
            selected.setdefault((setup.direction, setup.inversion_time), setup)
    return sorted(selected.values(), key=lambda s: (s.inversion_time, s.direction, s.setup_id))
