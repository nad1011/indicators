"""Known-structure breakout and observed retest research."""

from collections import deque
from copy import deepcopy
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_session_continuity import _validate
from indicators.ict_sweep_fvg import beyond


@dataclass(frozen=True)
class RetestRule:
    lookback: int = 6
    confirmation: str = "retest"

    def __post_init__(self):
        if type(self.lookback) is not int or self.lookback not in (6, 12):
            raise ValueError("declared breakout lookback required")
        if self.confirmation not in ("retest", "held_retest"):
            raise ValueError("declared breakout confirmation required")


def scan(bars, contexts, spec, rule):
    _validate(bars, "M5", spec.symbol)
    clocks = [c["observed_at"] for c in contexts]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique H1 contexts required")
    pointer, context, segment = 0, None, 0
    ranges = deque(maxlen=14)
    pending, used, setups, decisions = {}, set(), [], []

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
            for zone in pending.values():
                record("cancelled", clock, False, "m5_gap", zone_id=zone["id"])
            segment = i
            pending, used = {}, set()
            ranges.clear()
        while pointer < len(contexts) and clocks[pointer] <= clock:
            context = contexts[pointer]
            pointer += 1
        atr = sum(ranges) / Decimal(14) if len(ranges) == 14 else None
        previous = bars[i - 1].close if i > segment else bar.open
        high, low, prior = (Decimal(str(v)) for v in (bar.high, bar.low, previous))
        ranges.append(max(high - low, abs(high - prior), abs(low - prior)))

        for direction, zone in list(pending.items()):
            sign = 1 if direction == "long" else -1
            level = zone["level"]["price"]
            reason = (
                "h1_context_cancelled"
                if not aligned(direction, clock)
                else "retest_expired"
                if i - zone["index"] > 12
                else "break_level_close_invalidated"
                if sign * (Decimal(str(bar.close)) - Decimal(str(level))) < 0
                else None
            )
            if reason:
                pending.pop(direction)
                record("cancelled", clock, False, reason, zone_id=zone["id"])
                continue
            zone["region"]["low"] = min(zone["region"]["low"], bar.low)
            zone["region"]["high"] = max(zone["region"]["high"], bar.high)
            zone["region"]["known_at"] = clock
            adverse = bar.low if sign == 1 else bar.high
            qualifies = (
                sign * (Decimal(str(adverse)) - Decimal(str(level))) <= 0
                and beyond(bar.close, level, spec.tick_size, sign)
                and sign * (Decimal(str(bar.close)) - Decimal(str(bar.open))) > 0
                and sign * (Decimal(str(bar.close)) - Decimal(str(zone["formation_close"]))) < 0
                and (
                    rule.confirmation == "retest"
                    or zone["hold_known_at"] is not None
                    and zone["hold_known_at"] <= bar.open_time
                )
            )
            if qualifies:
                pending.pop(direction)
                region = zone["region"].copy()
                evidence = {k: v for k, v in zone.items() if k != "index"}
                evidence.update(confirmation_known_at=clock, rule=rule)
                ident = stable_id("breakout-retest-signal-v1", zone["id"], rule, clock)
                stop = (region["low"] if sign == 1 else region["high"]) - sign * max(
                    spec.tick_size, 0.05 * zone["formation_atr"]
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
                        sweep_time=zone["sweep"]["known_at"] if zone["sweep"] else None,
                        mss_time=zone["formation_known_at"],
                        h1_status="aligned",
                        version="breakout-retest-v1",
                        details=dict(
                            atr_inversion=zone["formation_atr"],
                            h1_structure=context.copy(),
                            sweep=zone["sweep"],
                            stop_regions=dict(origin=region),
                            breakout_retest=evidence,
                        ),
                    )
                )
                record(
                    "entry",
                    clock,
                    True,
                    "breakout_retest_confirmed",
                    setup_id=ident,
                    evidence=evidence,
                )
                continue
            # Hold must be known before a later retest; this close cannot confirm itself.
            if zone["hold_known_at"] is None and beyond(bar.close, level, spec.tick_size, sign):
                zone["hold_known_at"] = clock
            record("confirmation", clock, False, "waiting_level_retest", zone_id=zone["id"])
            if i - zone["index"] == 12:
                pending.pop(direction)
                record("cancelled", clock, False, "retest_expired", zone_id=zone["id"])

        if i - segment < rule.lookback:
            record("formation", clock, False, "insufficient_contiguous_range")
            continue
        known = bars[i - rule.lookback : i]
        found = False
        for direction, sign, side in (("long", 1, "high"), ("short", -1, "low")):
            price = max(b.high for b in known) if sign == 1 else min(b.low for b in known)
            if (
                not beyond(bar.close, price, spec.tick_size, sign)
                or sign * (prior - Decimal(str(price))) > 0
            ):
                continue
            found = True
            source = next(b for b in reversed(known) if (b.high if sign == 1 else b.low) == price)
            key = (side, price, source.close_time)
            level = dict(
                price=price,
                side=side,
                known_at=bar.open_time,
                source_close=source.close_time,
                range_first_open=known[0].open_time,
            )
            if key in used:
                record("formation", clock, False, "level_already_consumed", evidence=level)
                continue
            used.add(key)
            record("cross_consumed", clock, True, "first_range_close_cross", evidence=level)
            reason = (
                "missing_aligned_h1"
                if not aligned(direction, clock)
                else "atr_warmup"
                if atr is None
                else "weak_breakout_body"
                if sign * (Decimal(str(bar.close)) - Decimal(str(bar.open))) <= 0
                or sign * (Decimal(str(bar.close)) - Decimal(str(bar.open))) < Decimal(".5") * atr
                else None
            )
            if reason:
                record("formation", clock, False, reason, evidence=level)
                continue
            if direction in pending:
                record(
                    "cancelled",
                    clock,
                    False,
                    "new_breakout_supersedes",
                    zone_id=pending.pop(direction)["id"],
                )
            adverse_level = min(b.low for b in known) if sign == 1 else max(b.high for b in known)
            adverse = bar.low if sign == 1 else bar.high
            sweep = None
            if beyond(adverse, adverse_level, spec.tick_size, -sign):
                sweep = dict(
                    direction=direction,
                    known_at=clock,
                    low=bar.low,
                    high=bar.high,
                    level=dict(
                        price=adverse_level,
                        side="low" if sign == 1 else "high",
                        known_at=bar.open_time,
                    ),
                )
            region = dict(low=bar.low, high=bar.high, first_open=bar.open_time, known_at=clock)
            zone = dict(
                id=stable_id("breakout-retest-zone-v1", level, clock, direction),
                index=i,
                direction=direction,
                level=level,
                formation_known_at=clock,
                formation_close=bar.close,
                formation_atr=float(atr),
                hold_known_at=None,
                region=region,
                sweep=sweep,
            )
            region["id"] = stable_id("breakout-retest-region-v1", zone["id"])
            pending[direction] = zone
            record(
                "formation",
                clock,
                True,
                "completed_breakout",
                evidence={k: v for k, v in zone.items() if k != "index"},
            )
        if not found:
            record("formation", clock, False, "no_new_range_close_break")
    return dict(setups=setups, decisions=decisions, context_events=contexts)


def entry_reason(setup, actual_entry):
    ev = setup.details["breakout_retest"]
    hold = (
        f" Có nến giữ mức đã đóng lúc {ev['hold_known_at'].isoformat()} trước nến retest."
        if ev["rule"].confirmation == "held_retest"
        else " Không yêu cầu nến giữ mức riêng trước retest."
    )
    return (
        f"Breakout retest theo H1 {setup.direction}: M5 đóng phá mức {ev['level']['price']:g} "
        f"biết lúc {ev['level']['known_at'].isoformat()}, nguồn cực trị đóng lúc "
        f"{ev['level']['source_close'].isoformat()}. Breakout đóng lúc "
        f"{ev['formation_known_at'].isoformat()}, thân >=0,5 ATR trước nến. "
        f"Sau đó wick chạm mức phá và nến cùng hướng đóng giữ mức, giá tốt hơn "
        f"close breakout, lúc {setup.inversion_time.isoformat()}."
        + hold
        + f" Entry ở open M5 kế tiếp, giá khớp thực tế {actual_entry:g}."
    )
