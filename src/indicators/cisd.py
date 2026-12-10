"""Closed-bar change in state of delivery research."""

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
class CisdRule:
    entry: str = "direct"
    sweep_required: bool = False

    def __post_init__(self):
        if self.entry not in ("direct", "retest") or type(self.sweep_required) is not bool:
            raise ValueError("declared CISD rule required")


def scan(bars, contexts, spec, rule):
    _validate(bars, "M5", spec.symbol)
    clocks = [c["observed_at"] for c in contexts]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique H1 contexts required")
    pointer, context, segment = 0, None, 0
    ranges = deque(maxlen=14)
    pending, sweeps, used, setups, decisions = [], [], set(), [], []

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

    def emit(zone, bar, sweep):
        evidence = {k: v for k, v in zone.items() if k != "index"}
        evidence.update(signal_known_at=bar.close_time, sweep=sweep, rule=rule)
        sign = 1 if zone["direction"] == "long" else -1
        ident = stable_id("cisd-signal-v1", zone["id"], rule, bar.close_time)
        region = zone["region"]
        edge = region["low"] if sign == 1 else region["high"]
        stop = edge - sign * max(spec.tick_size, 0.05 * zone["confirmation_atr"])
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
                sweep_time=sweep["known_at"] if sweep else None,
                mss_time=None,
                fvg_time=None,
                h1_status="aligned",
                version="cisd-v1",
                details=dict(
                    atr_inversion=zone["confirmation_atr"],
                    h1_structure=context.copy(),
                    sweep=sweep,
                    stop_regions=dict(delivery=region),
                    cisd=evidence,
                ),
            )
        )
        record(
            "entry",
            bar.close_time,
            True,
            "cisd_confirmed",
            zone_id=zone["id"],
            setup_id=ident,
            evidence=evidence,
        )

    def recent(direction):
        same = [s for s in sweeps if s["direction"] == direction]
        return max(same, key=lambda s: s["known_at"]) if same else None

    for i, bar in enumerate(bars):
        clock = bar.close_time
        if i and bars[i - 1].close_time != bar.open_time:
            for zone in pending:
                record("cancelled", bar.open_time, False, "m5_gap", zone_id=zone["id"])
            segment = i
            pending, sweeps, used = [], [], set()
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

        for zone in list(pending):
            sign = 1 if zone["direction"] == "long" else -1
            edge = zone["region"]["low"] if sign == 1 else zone["region"]["high"]
            reason = (
                "h1_context_cancelled"
                if not aligned(zone["direction"], clock)
                else "retest_expired"
                if i - zone["index"] > 12
                else "delivery_close_invalidated"
                if sign * (Decimal(str(bar.close)) - Decimal(str(edge))) < 0
                else None
            )
            if reason:
                pending.remove(zone)
                record("cancelled", clock, False, reason, zone_id=zone["id"])
                continue
            level = Decimal(str(zone["delivery_run"]["level"]))
            adverse = bar.low if sign == 1 else bar.high
            if zone["touch_known_at"] is None and sign * (Decimal(str(adverse)) - level) <= 0:
                zone["touch_known_at"] = clock
            qualifies = (
                zone["touch_known_at"] is not None
                and beyond(bar.close, level, spec.tick_size, sign)
                and sign * (Decimal(str(bar.close)) - Decimal(str(bar.open))) > 0
                and sign * (Decimal(str(bar.close)) - Decimal(str(zone["confirmation_close"]))) < 0
            )
            sweep = recent(zone["direction"])
            if qualifies and (not rule.sweep_required or sweep):
                pending.remove(zone)
                emit(zone, bar, sweep)
                continue
            record(
                "confirmation",
                clock,
                False,
                "missing_recent_sweep"
                if qualifies and rule.sweep_required
                else "waiting_cisd_retest",
                zone_id=zone["id"],
            )
            if i - zone["index"] == 12:
                pending.remove(zone)
                record("cancelled", clock, False, "retest_expired", zone_id=zone["id"])

        direction = context["direction"] if context else None
        sign = 1 if direction == "long" else -1
        reason = None
        if direction not in ("long", "short") or not aligned(direction, clock):
            reason = "missing_aligned_h1"
        elif atr is None or not known:
            reason = "insufficient_contiguous_atr"
        elif sign * (Decimal(str(bar.close)) - Decimal(str(bar.open))) < Decimal(".5") * atr:
            reason = "weak_cisd_body"
        last = (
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
        if reason is None and last is None:
            reason = "missing_delivery_run"
        first = last
        if reason is None:
            while (
                first > segment
                and sign
                * (Decimal(str(bars[first - 1].close)) - Decimal(str(bars[first - 1].open)))
                < 0
            ):
                first -= 1
            if last - first + 1 > 12:
                reason = "delivery_run_too_long"
            else:
                level = bars[first].open
                if (
                    not beyond(bar.close, level, spec.tick_size, sign)
                    or sign * (Decimal(str(previous)) - Decimal(str(level))) > 0
                ):
                    reason = "missing_new_delivery_open_cross"
                elif (bars[first].close_time, bars[last].close_time, direction) in used:
                    reason = "delivery_run_already_used"
        if reason:
            record("formation", clock, False, reason)
            continue
        run = dict(
            id=stable_id("cisd-run-v1", bars[first].close_time, bars[last].close_time, direction),
            first_close=bars[first].close_time,
            last_close=bars[last].close_time,
            known_at=bars[last].close_time,
            level=level,
            length=last - first + 1,
        )
        region = dict(
            id=stable_id("cisd-region-v1", run["id"], clock),
            low=min(b.low for b in bars[first : i + 1]),
            high=max(b.high for b in bars[first : i + 1]),
            first_open=bars[first].open_time,
            known_at=clock,
        )
        zone = dict(
            id=stable_id("cisd-zone-v1", run["id"], clock),
            direction=direction,
            index=i,
            delivery_run=run,
            region=region,
            confirmation_known_at=clock,
            confirmation_close=bar.close,
            confirmation_atr=float(atr),
            confirmation_atr_exact=str(atr),
            confirmation_body=float(sign * (Decimal(str(bar.close)) - Decimal(str(bar.open)))),
            touch_known_at=None,
        )
        used.add((bars[first].close_time, bars[last].close_time, direction))
        record(
            "formation",
            clock,
            True,
            "cisd_frozen",
            zone_id=zone["id"],
            evidence={k: v for k, v in zone.items() if k != "index"} | dict(rule=rule),
        )
        if rule.entry == "retest":
            pending.append(zone)
        else:
            sweep = recent(direction)
            if rule.sweep_required and not sweep:
                record("entry", clock, False, "missing_recent_sweep", zone_id=zone["id"])
            else:
                emit(zone, bar, sweep)
    setups.sort(key=lambda s: (s.inversion_time, s.details["cisd"]["id"]))
    return dict(setups=setups, decisions=decisions, context_events=contexts)


def regionalize(setup, bars, spec):
    i = bisect_right(bars, setup.inversion_time, key=lambda b: b.close_time) - 1
    if i < 0 or bars[i].close_time != setup.inversion_time:
        raise ValueError("observed signal close required")
    region = setup.details["stop_regions"]["delivery"]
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
        setup_id=stable_id("cisd-stop-v1", setup.setup_id),
        stop_loss=stop,
        details=setup.details
        | dict(
            parent_setup_id=setup.setup_id,
            regional_evidence=dict(
                mode="delivery",
                lookback=None,
                buffer_atr=0.05,
                original_atr=setup.details["atr_inversion"],
                components=[dict(name="delivery", **region)],
                tick_size=spec.tick_size,
            ),
            region_buffer_atr=0.05,
            stop_regions=setup.details["stop_regions"] | dict(regional=region),
        ),
    )


def entry_reason(setup, actual_entry):
    ev = setup.details["cisd"]
    run, sweep = ev["delivery_run"], ev["sweep"]
    policy = "bắt buộc" if ev["rule"].sweep_required else "tham khảo"
    liquidity = (
        f" Sweep {sweep['source']} vùng {sweep['level']['side']} {sweep['level']['price']:g}, "
        f"đã biết lúc {sweep['level']['known_at'].isoformat()}, "
        f"xác nhận lúc {sweep['known_at'].isoformat()}."
        if sweep
        else " Không có sweep đủ gần trong 12 nến tại xác nhận."
    )
    return (
        f"H1 cùng hướng {setup.direction}. CISD đóng qua mức open {run['level']:g} "
        f"của chuỗi {run['length']} nến ngược từ {run['first_close'].isoformat()} "
        f"đến {run['last_close'].isoformat()}, mức đã biết lúc {run['known_at'].isoformat()}. "
        f"CISD xác nhận lúc {ev['confirmation_known_at'].isoformat()}; "
        f"entry {ev['rule'].entry}, tín hiệu lúc {setup.inversion_time.isoformat()}. "
        f"Entry ở open M5 kế tiếp, giá khớp thực tế {actual_entry:g}. "
        f"Sweep là {policy}." + liquidity
    )
