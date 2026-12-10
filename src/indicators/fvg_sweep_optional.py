"""Research-only ordinary FVG continuation with explicit sweep policy."""

from collections import deque
from copy import deepcopy
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_session_continuity import _validate
from indicators.ict_sweep_fvg import beyond


@dataclass(frozen=True)
class FvgRule:
    entry_depth: str = "near"
    sweep_policy: str = "advisory"

    def __post_init__(self):
        if self.entry_depth not in ("near", "midpoint") or self.sweep_policy not in (
            "advisory",
            "required",
        ):
            raise ValueError("declared ordinary FVG depth and sweep policy required")


def scan(bars, contexts, spec, rule):
    _validate(bars, "M5", spec.symbol)
    clocks = [c["observed_at"] for c in contexts]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique H1 contexts required")
    pointer, context, segment = 0, None, 0
    ranges, atrs = deque(maxlen=14), []
    zones, sweeps, consumed, decisions, setups = [], [], set(), [], []

    def record(stage, clock, allowed, reason, **evidence):
        decisions.append(
            dict(stage=stage, known_at=clock, allowed=allowed, reason=reason, **deepcopy(evidence))
        )

    def aligned(direction, clock):
        return bool(
            context
            and context["direction"] == direction
            and context["structure_known_at"] is not None
            and context["observed_at"] >= clock.replace(minute=0, second=0, microsecond=0)
            and timedelta() <= clock - context["structure_known_at"] <= timedelta(hours=24)
        )

    for i, bar in enumerate(bars):
        clock = bar.close_time
        if i and bars[i - 1].close_time != bar.open_time:
            for zone in zones:
                record("cancelled", clock, False, "m5_gap", zone_id=zone["id"])
            segment = i
            zones, sweeps, consumed = [], [], set()
            ranges.clear()
        while pointer < len(contexts) and clocks[pointer] <= clock:
            context = contexts[pointer]
            pointer += 1
        atr = sum(ranges) / Decimal(14) if len(ranges) == 14 else None
        atrs.append(atr)
        prior = bars[i - 1].close if i > segment else bar.open
        high, low, prior = (Decimal(str(v)) for v in (bar.high, bar.low, prior))
        ranges.append(max(high - low, abs(high - prior), abs(low - prior)))
        sweeps = [s for s in sweeps if i - s["index"] <= 6]
        penetrated = []
        if i - segment >= 6:
            known = bars[i - 6 : i]
            for direction, sign, side in (("long", 1, "low"), ("short", -1, "high")):
                price = min(b.low for b in known) if sign == 1 else max(b.high for b in known)
                source = next(
                    b for b in reversed(known) if (b.low if sign == 1 else b.high) == price
                )
                key = (side, price, source.close_time)
                adverse = bar.low if sign == 1 else bar.high
                if key in consumed or not beyond(adverse, price, spec.tick_size, -sign):
                    continue
                consumed.add(key)
                level = dict(
                    side=side,
                    price=price,
                    known_at=bar.open_time,
                    source_close=source.close_time,
                    range_first_open=known[0].open_time,
                )
                event = dict(
                    direction=direction,
                    level=level,
                    known_at=clock,
                    index=i,
                    low=bar.low,
                    high=bar.high,
                )
                penetrated.append(event)
                record(
                    "penetration", clock, True, "first_physical_extreme_penetration", evidence=event
                )
        ambiguous = len(penetrated) == 2
        if ambiguous:
            for zone in zones:
                record(
                    "cancelled", clock, False, "ambiguous_two_sided_penetration", zone_id=zone["id"]
                )
            zones, sweeps = [], []
            record("sweep", clock, False, "ambiguous_two_sided_penetration")
        else:
            for event in penetrated:
                sign = 1 if event["direction"] == "long" else -1
                allowed = aligned(event["direction"], clock) and beyond(
                    bar.close, event["level"]["price"], spec.tick_size, sign
                )
                record(
                    "sweep",
                    clock,
                    allowed,
                    "completed_rejection" if allowed else "no_aligned_close_rejection",
                    evidence=event,
                )
                if allowed:
                    sweeps.append(event)
        for zone in list(zones):
            direction = zone["direction"]
            sign = 1 if direction == "long" else -1
            reason = (
                "h1_context_cancelled"
                if not aligned(direction, clock)
                else "retest_expired"
                if i - zone["index"] > 12
                else "fvg_close_invalidated"
                if sign * (Decimal(str(bar.close)) - Decimal(str(zone["far"]))) < 0
                else None
            )
            if reason:
                zones.remove(zone)
                record("cancelled", clock, False, reason, zone_id=zone["id"])
                continue
            zone["region"].update(
                low=min(zone["region"]["low"], bar.low),
                high=max(zone["region"]["high"], bar.high),
                known_at=clock,
            )
            adverse = bar.low if sign == 1 else bar.high
            if (
                zone["touched_at"] is None
                and sign * (Decimal(str(adverse)) - zone["entry_level"]) <= 0
            ):
                zone["touched_at"] = clock
            eligible = [s for s in sweeps if s["direction"] == direction]
            sweep = max(eligible, key=lambda s: s["index"]) if eligible else None
            ready = (
                zone["touched_at"] is not None
                and beyond(bar.close, zone["entry_level"], spec.tick_size, sign)
                and sign * (Decimal(str(bar.close)) - Decimal(str(bar.open))) > 0
            )
            if ready and (sweep is not None or rule.sweep_policy == "advisory"):
                zones.remove(zone)
                ident = stable_id("fvg-sweep-optional-signal-v1", zone["id"], rule, clock)
                region = zone["region"].copy()
                evidence = dict(
                    rule=rule,
                    formation=zone["formation"],
                    sweep=sweep,
                    touched_at=zone["touched_at"],
                    reclaim_level=float(zone["entry_level"]),
                    reclaim_level_exact=str(zone["entry_level"]),
                    confirmation_known_at=clock,
                )
                stop = (region["low"] if sign == 1 else region["high"]) - sign * max(
                    spec.tick_size, 0.05 * zone["atr"]
                )
                setups.append(
                    Setup(
                        ident,
                        spec.symbol,
                        direction,
                        clock,
                        bar.close,
                        stop,
                        bar.close + sign * abs(bar.close - stop) * 2.25,
                        2.25,
                        sweep_time=sweep["known_at"] if sweep else None,
                        fvg_time=zone["formation"]["known_at"],
                        zone_low=zone["low"],
                        zone_high=zone["high"],
                        h1_status="aligned",
                        version="fvg-sweep-optional-v1",
                        details=dict(
                            atr_inversion=zone["atr"],
                            h1_structure=context.copy(),
                            sweep=sweep,
                            stop_regions=dict(origin=region),
                            fvg_continuation=evidence,
                        ),
                    )
                )
                record(
                    "entry",
                    clock,
                    True,
                    "ordinary_fvg_reclaimed",
                    setup_id=ident,
                    evidence=evidence,
                )
            else:
                record(
                    "confirmation",
                    clock,
                    False,
                    "missing_recent_sweep" if ready else "waiting_fvg_reclaim",
                    zone_id=zone["id"],
                )
                if i - zone["index"] == 12:
                    zones.remove(zone)
                    record("cancelled", clock, False, "retest_expired", zone_id=zone["id"])
        if i - segment < 2 or ambiguous or atrs[i - 1] is None:
            continue
        older, middle = bars[i - 2 : i]
        for direction, sign, gap in (
            ("long", 1, (older.high, bar.low)),
            ("short", -1, (bar.high, older.low)),
        ):
            body = sign * (Decimal(str(middle.close)) - Decimal(str(middle.open)))
            if (
                not beyond(gap[1], gap[0], spec.tick_size, 1)
                or body <= 0
                or body < Decimal(".5") * atrs[i - 1]
            ):
                continue
            formation = dict(
                known_at=clock,
                low=gap[0],
                high=gap[1],
                middle_prior_atr_exact=str(atrs[i - 1]),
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
            if not aligned(direction, clock):
                record("formation", clock, False, "missing_aligned_h1", evidence=formation)
                continue
            ident = stable_id("fvg-sweep-optional-zone-v1", direction, clock, rule.entry_depth)
            near = gap[1] if sign == 1 else gap[0]
            entry_level = (
                Decimal(str(near))
                if rule.entry_depth == "near"
                else (Decimal(str(gap[0])) + Decimal(str(gap[1]))) / 2
            )
            region = dict(
                id=stable_id("fvg-sweep-optional-region-v1", direction, clock),
                low=min(b.low for b in (older, middle, bar)),
                high=max(b.high for b in (older, middle, bar)),
                first_open=older.open_time,
                known_at=clock,
            )
            zones.append(
                dict(
                    id=ident,
                    index=i,
                    direction=direction,
                    low=gap[0],
                    high=gap[1],
                    far=gap[0] if sign == 1 else gap[1],
                    entry_level=entry_level,
                    atr=float(atrs[i - 1]),
                    formation=formation,
                    region=region,
                    touched_at=None,
                )
            )
            record(
                "formation", clock, True, "ordinary_fvg_formed", zone_id=ident, evidence=formation
            )
    return dict(setups=setups, decisions=decisions, context_events=contexts)


def entry_reason(setup, actual_entry):
    ev = setup.details["fvg_continuation"]
    sweep = ev["sweep"]
    note = (
        f" Sweep mức {sweep['level']['price']:g} đã đóng phục hồi lúc "
        f"{sweep['known_at'].isoformat()}."
        if sweep
        else " Không ghi nhận sweep đủ điều kiện; sweep là thông tin tham khảo ở bộ này."
    )
    return (
        f"FVG tiếp diễn theo H1 {setup.direction}, vùng {setup.zone_low:g}–{setup.zone_high:g} "
        f"hoàn tất lúc {setup.fvg_time.isoformat()}; thân nến giữa >=0,5 ATR trước nến. "
        f"M5 hồi chạm {ev['reclaim_level']:g} rồi nến cùng hướng đóng reclaim lúc "
        f"{setup.inversion_time.isoformat()}."
        + note
        + f" Entry ở open M5 kế tiếp, giá khớp thực tế {actual_entry:g}."
    )
