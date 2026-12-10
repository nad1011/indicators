"""Closed-bar order block research source."""

import math
from bisect import bisect_right
from collections import deque
from dataclasses import dataclass, replace
from datetime import timedelta
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_m5_management import rounded
from indicators.h1_session_continuity import _validate
from indicators.ict_sweep_fvg import beyond


@dataclass(frozen=True)
class BlockRule:
    entry: str = "near"

    def __post_init__(self):
        if self.entry not in ("near", "midpoint"):
            raise ValueError("declared order block entry required")


def scan(bars, contexts, spec, rule):
    _validate(bars, "M5", spec.symbol)
    clocks = [c["observed_at"] for c in contexts]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique H1 contexts required")
    pointer, context, segment = 0, None, 0
    ranges = deque(maxlen=14)
    zones, sweeps, used, setups, decisions = [], [], set(), [], []

    def record(stage, clock, allowed, reason, **evidence):
        decisions.append(
            dict(stage=stage, known_at=clock, allowed=allowed, reason=reason, **evidence)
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
                record("cancelled", bar.open_time, False, "m5_gap", zone_id=zone["id"])
            segment = i
            zones, sweeps, used = [], [], set()
            ranges.clear()
        while pointer < len(contexts) and clocks[pointer] <= clock:
            context = contexts[pointer]
            pointer += 1
        atr = sum(ranges) / Decimal(14) if len(ranges) == 14 else None
        previous = bars[i - 1].close if i > segment else bar.open
        high, low, prior = (Decimal(str(v)) for v in (bar.high, bar.low, previous))
        ranges.append(max(high - low, abs(high - prior), abs(low - prior)))
        sweeps = [s for s in sweeps if i - s["index"] <= 12]
        known = bars[i - 6 : i] if i - segment >= 6 else []
        hits = []
        if known:
            for direction, sign, side, level in (
                ("long", 1, "low", min(b.low for b in known)),
                ("short", -1, "high", max(b.high for b in known)),
            ):
                if (
                    beyond(bar.low if sign == 1 else bar.high, level, spec.tick_size, -sign)
                    and sign * (Decimal(str(bar.close)) - Decimal(str(level))) > 0
                ):
                    hits.append(
                        dict(
                            direction=direction,
                            index=i,
                            low=bar.low,
                            high=bar.high,
                            source="range6_sweep",
                            known_at=clock,
                            level=dict(
                                price=level,
                                side=side,
                                known_at=bar.open_time,
                                range_first_open=known[0].open_time,
                            ),
                        )
                    )
            if len(hits) == 2:
                record("sweep", clock, False, "ambiguous_two_sided_sweep")
            elif hits:
                sweeps.extend(hits)
                record("sweep", clock, True, "completed_range_sweep", evidence=hits[0])

        for zone in list(zones):
            sign = 1 if zone["direction"] == "long" else -1
            distal = zone["block"]["low"] if sign == 1 else zone["block"]["high"]
            reason = None
            if not aligned(zone["direction"], clock):
                reason = "h1_context_cancelled"
            elif i - zone["index"] > 12:
                reason = "retest_expired"
            elif sign * (Decimal(str(bar.close)) - Decimal(str(distal))) < 0:
                reason = "block_close_invalidated"
            if reason:
                zones.remove(zone)
                record("cancelled", clock, False, reason, zone_id=zone["id"])
                continue
            level = zone["entry_level_exact"]
            adverse = bar.low if sign == 1 else bar.high
            if zone["touch_known_at"] is None and sign * (Decimal(str(adverse)) - level) <= 0:
                zone["touch_known_at"] = clock
            qualifies = (
                zone["touch_known_at"] is not None
                and beyond(bar.close, level, spec.tick_size, sign)
                and sign * (Decimal(str(bar.close)) - Decimal(str(bar.open))) > 0
                and sign * (Decimal(str(bar.close)) - Decimal(str(zone["displacement_close"]))) < 0
            )
            if not qualifies:
                record("confirmation", clock, False, "waiting_block_reclaim", zone_id=zone["id"])
                if i - zone["index"] == 12:
                    zones.remove(zone)
                    record("cancelled", clock, False, "retest_expired", zone_id=zone["id"])
                continue
            zones.remove(zone)
            same = [s for s in sweeps if s["direction"] == zone["direction"]]
            sweep = max(same, key=lambda s: s["known_at"]) if same else None
            evidence = {k: v for k, v in zone.items() if k not in ("index", "entry_level_exact")}
            evidence.update(
                entry_level_exact=str(level), confirmation_known_at=clock, sweep=sweep, rule=rule
            )
            ident = stable_id("order-block-signal-v1", zone["id"], rule, clock)
            stop = distal - sign * max(spec.tick_size, 0.05 * zone["displacement_atr"])
            setups.append(
                Setup(
                    ident,
                    spec.symbol,
                    zone["direction"],
                    clock,
                    bar.close,
                    stop,
                    bar.close + sign * abs(bar.close - stop) * 2.25,
                    2.25,
                    sweep_time=sweep["known_at"] if sweep else None,
                    mss_time=zone["formation_known_at"],
                    fvg_time=None,
                    zone_low=zone["block"]["low"],
                    zone_high=zone["block"]["high"],
                    h1_status="aligned",
                    version="order-block-v1",
                    details=dict(
                        atr_inversion=zone["displacement_atr"],
                        h1_structure=context.copy(),
                        sweep=sweep,
                        stop_regions=dict(block=zone["block"], origin=zone["origin"]),
                        order_block=evidence,
                    ),
                )
            )
            record(
                "entry",
                clock,
                True,
                "order_block_reclaimed",
                zone_id=zone["id"],
                setup_id=ident,
                evidence=evidence,
            )

        direction = context["direction"] if context else None
        sign = 1 if direction == "long" else -1
        reason = None
        if direction not in ("long", "short") or not aligned(direction, clock):
            reason = "missing_aligned_h1"
        elif atr is None or not known:
            reason = "insufficient_contiguous_atr"
        elif sign * (Decimal(str(bar.close)) - Decimal(str(bar.open))) < Decimal(".5") * atr:
            reason = "weak_displacement_body"
        else:
            level = max(b.high for b in known) if sign == 1 else min(b.low for b in known)
            if (
                not beyond(bar.close, level, spec.tick_size, sign)
                or sign * (Decimal(str(previous)) - Decimal(str(level))) > 0
            ):
                reason = "missing_new_range_break"
        k = (
            next(
                (
                    k
                    for k in range(i - 1, i - 7, -1)
                    if sign * (Decimal(str(bars[k].close)) - Decimal(str(bars[k].open))) < 0
                ),
                None,
            )
            if reason is None
            else None
        )
        if reason is None and k is None:
            reason = "missing_opposing_block"
        if reason is None and (bars[k].close_time, direction) in used:
            reason = "block_already_used"
        if reason:
            record("formation", clock, False, reason)
            continue
        block = dict(
            id=stable_id("order-block-region-v1", bars[k].close_time, direction),
            low=bars[k].low,
            high=bars[k].high,
            known_at=clock,
            candle_time=bars[k].close_time,
        )
        origin = dict(
            id=stable_id("order-block-origin-v1", clock, direction),
            low=min(b.low for b in bars[k : i + 1]),
            high=max(b.high for b in bars[k : i + 1]),
            known_at=clock,
            first_open=bars[k].open_time,
        )
        entry_level = (
            Decimal(str(block["high"] if sign == 1 else block["low"]))
            if rule.entry == "near"
            else (Decimal(str(block["high"])) + Decimal(str(block["low"]))) / 2
        )
        zone = dict(
            id=stable_id("order-block-zone-v1", block["id"], clock),
            direction=direction,
            index=i,
            block=block,
            origin=origin,
            formation_known_at=clock,
            displacement_close=bar.close,
            displacement_atr=float(atr),
            displacement_atr_exact=str(atr),
            displacement_body=float(sign * (Decimal(str(bar.close)) - Decimal(str(bar.open)))),
            break_level=dict(
                price=level, known_at=bar.open_time, range_first_open=known[0].open_time
            ),
            entry_level=float(entry_level),
            entry_level_exact=entry_level,
            touch_known_at=None,
        )
        zones.append(zone)
        used.add((bars[k].close_time, direction))
        record(
            "formation",
            clock,
            True,
            "order_block_frozen",
            zone_id=zone["id"],
            evidence={
                key: value
                for key, value in zone.items()
                if key not in ("index", "entry_level_exact")
            }
            | dict(entry_level_exact=str(entry_level), rule=rule),
        )
    setups.sort(key=lambda s: (s.inversion_time, s.details["order_block"]["id"]))
    return dict(setups=setups, decisions=decisions, context_events=contexts)


def regionalize(setup, bars, spec, mode):
    if mode not in ("block", "origin"):
        raise ValueError("declared order block stop region required")
    i = bisect_right(bars, setup.inversion_time, key=lambda b: b.close_time) - 1
    if i < 0 or bars[i].close_time != setup.inversion_time:
        raise ValueError("observed signal close required")
    region = setup.details["stop_regions"][mode]
    if region["known_at"] > setup.inversion_time:
        raise ValueError("future stop region")
    if (
        not all(math.isfinite(region[k]) and region[k] > 0 for k in ("low", "high"))
        or region["low"] > region["high"]
    ):
        raise ValueError("invalid stop region")
    sign = 1 if setup.direction == "long" else -1
    buffer = max(spec.tick_size, 0.05 * setup.details["atr_inversion"])
    stop = rounded(
        (region["low"] if sign == 1 else region["high"]) - sign * buffer, spec.tick_size, sign == -1
    )
    if sign * (bars[i].close - stop) <= 0:
        raise ValueError("invalidation already breached at signal close")
    return replace(
        setup,
        setup_id=stable_id("order-block-stop-v1", setup.setup_id, mode),
        stop_loss=stop,
        details=setup.details
        | dict(
            parent_setup_id=setup.setup_id,
            regional_evidence=dict(
                mode=mode,
                lookback=None,
                buffer_atr=0.05,
                original_atr=setup.details["atr_inversion"],
                components=[dict(name=mode, **region)],
                tick_size=spec.tick_size,
            ),
            region_buffer_atr=0.05,
            stop_regions=setup.details["stop_regions"] | dict(regional=region),
        ),
    )


def entry_reason(setup, actual_entry):
    ev = setup.details["order_block"]
    sweep = ev["sweep"]
    liquidity = (
        f" Sweep {sweep['source']} vùng {sweep['level']['side']} {sweep['level']['price']:g}, "
        f"đã biết lúc {sweep['level']['known_at'].isoformat()}, "
        f"xác nhận lúc {sweep['known_at'].isoformat()}."
        if sweep
        else " Không có sweep đủ gần trong 12 nến tại xác nhận."
    )
    return (
        f"H1 cùng hướng {setup.direction}. M5 phá mức {ev['break_level']['price']:g} "
        f"lúc {ev['formation_known_at'].isoformat()}; order block là nến ngược cuối "
        f"lúc {ev['block']['candle_time'].isoformat()}, "
        f"vùng {ev['block']['low']:g}–{ev['block']['high']:g}. "
        f"Giá hồi {ev['rule'].entry} tới {ev['entry_level']:g}, nến đóng phục hồi lúc "
        f"{setup.inversion_time.isoformat()}. Entry ở open M5 kế tiếp, "
        f"giá khớp thực tế {actual_entry:g}. "
        "Sweep là tham khảo." + liquidity
    )
