"""Isolated breaker H1 timing research."""

from collections import deque
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_session_continuity import _validate
from indicators.ict_sweep_fvg import beyond
from indicators.order_block import regionalize as block_regionalize


@dataclass(frozen=True)
class ConfirmationRule:
    h1_timing: str = "failure_and_entry"
    minimum_failure_body_atr: float = 0.5
    entry: str = "near"

    def __post_init__(self):
        if (
            self.h1_timing not in ("failure_and_entry", "entry_only")
            or type(self.minimum_failure_body_atr) not in (int, float)
            or self.minimum_failure_body_atr not in (0, 0.5)
            or self.entry != "near"
        ):
            raise ValueError("declared breaker confirmation rule required")


def scan(bars, contexts, spec, rule):
    _validate(bars, "M5", spec.symbol)
    clocks = [c["observed_at"] for c in contexts]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique H1 contexts required")
    pointer, context, segment = 0, None, 0
    ranges = deque(maxlen=14)
    seeds, pending, sweeps, used, setups, decisions = [], [], [], set(), [], []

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
            for zone in seeds + pending:
                record("cancelled", bar.open_time, False, "m5_gap", zone_id=zone["id"])
            segment = i
            seeds, pending, sweeps, used = [], [], [], set()
            ranges.clear()
        while pointer < len(contexts) and clocks[pointer] <= clock:
            context = contexts[pointer]
            pointer += 1
        atr = sum(ranges) / Decimal(14) if len(ranges) == 14 else None
        previous = bars[i - 1].close if i > segment else bar.open
        high, low, prior = (Decimal(str(v)) for v in (bar.high, bar.low, previous))
        ranges.append(max(high - low, abs(high - prior), abs(low - prior)))
        known = bars[i - 6 : i] if i - segment >= 6 else []
        sweeps = [s for s in sweeps if i - s["index"] <= 12]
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

        # Retests are processed before newly failed blocks: no same-bar entry.
        for zone in list(pending):
            sign = 1 if zone["direction"] == "long" else -1
            edge = zone["block"]["low"] if sign == 1 else zone["block"]["high"]
            reason = (
                "h1_context_cancelled"
                if rule.h1_timing == "failure_and_entry" and not aligned(zone["direction"], clock)
                else "retest_expired"
                if i - zone["index"] > 12
                else "breaker_close_invalidated"
                if sign * (Decimal(str(bar.close)) - Decimal(str(edge))) < 0
                else None
            )
            if reason:
                pending.remove(zone)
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
                and sign * (Decimal(str(bar.close)) - Decimal(str(zone["failure_close"]))) < 0
            )
            if qualifies and aligned(zone["direction"], clock):
                pending.remove(zone)
                same = [s for s in sweeps if s["direction"] == zone["direction"]]
                sweep = max(same, key=lambda s: s["known_at"]) if same else None
                ev = {k: v for k, v in zone.items() if k not in ("index", "entry_level_exact")}
                ev.update(
                    entry_level_exact=str(level),
                    confirmation_known_at=clock,
                    sweep=sweep,
                    rule=rule,
                )
                ident = stable_id("breaker-confirmation-signal-v1", zone["id"], rule, clock)
                stop = edge - sign * max(spec.tick_size, 0.05 * zone["failure_atr"])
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
                        mss_time=None,
                        fvg_time=None,
                        zone_low=zone["block"]["low"],
                        zone_high=zone["block"]["high"],
                        h1_status="aligned",
                        version="breaker-confirmation-v1",
                        details=dict(
                            atr_inversion=zone["failure_atr"],
                            h1_structure=context.copy(),
                            sweep=sweep,
                            stop_regions=dict(block=zone["block"], origin=zone["origin"]),
                            breaker=ev,
                        ),
                    )
                )
                record(
                    "entry",
                    clock,
                    True,
                    "breaker_reclaimed",
                    zone_id=zone["id"],
                    setup_id=ident,
                    evidence=ev,
                )
            else:
                record(
                    "confirmation",
                    clock,
                    False,
                    "waiting_aligned_h1" if qualifies else "waiting_breaker_retest",
                    zone_id=zone["id"],
                )
                if i - zone["index"] == 12:
                    pending.remove(zone)
                    record("cancelled", clock, False, "retest_expired", zone_id=zone["id"])

        for seed in list(seeds):
            original_sign = 1 if seed["direction"] == "long" else -1
            sign = -original_sign
            direction = "long" if sign == 1 else "short"
            edge = seed["block"]["low"] if original_sign == 1 else seed["block"]["high"]
            if i - seed["index"] > 24:
                seeds.remove(seed)
                record("cancelled", clock, False, "candidate_expired", zone_id=seed["id"])
                continue
            crosses = sign * (Decimal(str(bar.close)) - Decimal(str(edge))) > 0
            if crosses:
                seeds.remove(seed)
                reason = (
                    "missing_failure_tick"
                    if not beyond(bar.close, edge, spec.tick_size, sign)
                    else "weak_failure_body"
                    if atr is None
                    or sign * (Decimal(str(bar.close)) - Decimal(str(bar.open)))
                    < Decimal(str(rule.minimum_failure_body_atr)) * atr
                    else "missing_aligned_h1"
                    if rule.h1_timing == "failure_and_entry" and not aligned(direction, clock)
                    else None
                )
                if reason:
                    record("failure", clock, False, reason, zone_id=seed["id"])
                    continue
                source = {k: v for k, v in seed.items() if k not in ("index", "block_index")}
                block = seed["block"]
                origin = dict(
                    id=stable_id("breaker-confirmation-origin-v1", seed["id"], clock),
                    low=min(b.low for b in bars[seed["block_index"] : i + 1]),
                    high=max(b.high for b in bars[seed["block_index"] : i + 1]),
                    first_open=bars[seed["block_index"]].open_time,
                    known_at=clock,
                )
                level = (
                    Decimal(str(block["high"] if sign == 1 else block["low"]))
                    if rule.entry == "near"
                    else (Decimal(str(block["high"])) + Decimal(str(block["low"]))) / 2
                )
                zone = dict(
                    id=stable_id("breaker-confirmation-zone-v1", seed["id"], clock),
                    index=i,
                    direction=direction,
                    seed=source,
                    block=block,
                    origin=origin,
                    failure_known_at=clock,
                    failure_close=bar.close,
                    failure_atr=float(atr),
                    failure_atr_exact=str(atr),
                    failure_body=float(sign * (Decimal(str(bar.close)) - Decimal(str(bar.open)))),
                    failure_level=dict(price=edge, known_at=seed["formation_known_at"]),
                    entry_level=float(level),
                    entry_level_exact=level,
                    touch_known_at=None,
                )
                pending.append(zone)
                record(
                    "failure",
                    clock,
                    True,
                    "breaker_frozen",
                    zone_id=zone["id"],
                    evidence={
                        k: v for k, v in zone.items() if k not in ("index", "entry_level_exact")
                    }
                    | dict(entry_level_exact=str(level), rule=rule),
                )
            else:
                record("candidate", clock, False, "waiting_block_failure", zone_id=seed["id"])
                if i - seed["index"] == 24:
                    seeds.remove(seed)
                    record("cancelled", clock, False, "candidate_expired", zone_id=seed["id"])

        # Both original directions are observed, even when H1 supports their failure.
        for direction, sign in (("long", 1), ("short", -1)):
            reason = None
            if atr is None or not known:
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
                record("formation", clock, False, reason, direction=direction)
                continue
            block = dict(
                id=stable_id("breaker-confirmation-block-v1", bars[k].close_time, direction),
                low=bars[k].low,
                high=bars[k].high,
                known_at=clock,
                candle_time=bars[k].close_time,
            )
            seed = dict(
                id=stable_id("breaker-confirmation-seed-v1", block["id"], clock),
                index=i,
                block_index=k,
                direction=direction,
                block=block,
                formation_known_at=clock,
                displacement_close=bar.close,
                displacement_atr=float(atr),
                displacement_atr_exact=str(atr),
                break_level=dict(
                    price=level, known_at=bar.open_time, range_first_open=known[0].open_time
                ),
            )
            seeds.append(seed)
            used.add((bars[k].close_time, direction))
            record(
                "formation",
                clock,
                True,
                "order_block_seed_frozen",
                zone_id=seed["id"],
                evidence={k: v for k, v in seed.items() if k not in ("index", "block_index")},
            )
    setups.sort(key=lambda s: (s.inversion_time, s.details["breaker"]["id"]))
    return dict(setups=setups, decisions=decisions, context_events=contexts)


def regionalize(setup, bars, spec, mode):
    from dataclasses import replace

    child = block_regionalize(setup, bars, spec, mode)
    return replace(child, setup_id=stable_id("breaker-confirmation-stop-v1", setup.setup_id, mode))


def entry_reason(setup, actual_entry):
    ev = setup.details["breaker"]
    seed = ev["seed"]
    block = ev["block"]
    sweep = ev["sweep"]
    liquidity = (
        f" Sweep {sweep['source']} mức {sweep['level']['price']:g}, "
        f"vùng đã biết lúc {sweep['level']['known_at'].isoformat()}, "
        f"xác nhận lúc {sweep['known_at'].isoformat()}."
        if sweep
        else " Không có sweep đủ gần trong 12 nến tại xác nhận."
    )
    return (
        f"H1 cùng hướng {setup.direction}. Breaker H1 timing {ev['rule'].h1_timing}, "
        f"failure body≥{ev['rule'].minimum_failure_body_atr:g}ATR. "
        f"Breaker M5 từ order block {seed['direction']} "
        f"của nến {block['candle_time'].isoformat()}, vùng {block['low']:g}–{block['high']:g}, "
        f"formation lúc {seed['formation_known_at'].isoformat()}. "
        f"Nến đóng phá mép {ev['failure_level']['price']:g} "
        f"lúc {ev['failure_known_at'].isoformat()}, "
        f"đảo vai trò vùng; retest {ev['rule'].entry} mức {ev['entry_level']:g}, "
        f"xác nhận lúc {setup.inversion_time.isoformat()}. Entry ở open M5 kế tiếp, "
        f"giá khớp thực tế {actual_entry:g}. Sweep là tham khảo." + liquidity
    )
