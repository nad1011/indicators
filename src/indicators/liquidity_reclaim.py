"""Causal failed-breakout liquidity reclaim; no mandatory FVG."""

from collections import deque
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_session_continuity import _pivots, _validate
from indicators.ict_sweep_fvg import beyond


@dataclass(frozen=True)
class ReclaimRule:
    level_source: str = "pivot"
    confirmation: str = "reclaim"

    def __post_init__(self):
        if self.level_source not in ("pivot", "range") or self.confirmation not in (
            "reclaim",
            "breakout",
        ):
            raise ValueError("declared liquidity reclaim rule required")


def scan(bars, context_events, spec, rule):
    _validate(bars, "M5", spec.symbol)
    clocks = [e["observed_at"] for e in context_events]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique H1 contexts required")
    pointer, context, segment = 0, None, 0
    ranges = deque(maxlen=14)
    levels, pending, setups, decisions = [], {}, [], []

    def aligned(direction, clock):
        return bool(
            context
            and context["direction"] == direction
            and context["structure_known_at"] is not None
            and context["observed_at"] >= clock.replace(minute=0, second=0, microsecond=0)
            and timedelta(0) <= clock - context["structure_known_at"] <= timedelta(hours=24)
        )

    def record(bar, stage, allowed, reason, **evidence):
        decisions.append(
            dict(stage=stage, known_at=bar.close_time, allowed=allowed, reason=reason, **evidence)
        )

    def emit(bar, sweep, atr):
        sign = 1 if sweep["direction"] == "long" else -1
        ident = stable_id("liquidity-reclaim-v1", rule, sweep["known_at"], bar.close_time)
        pattern = dict(
            family="liquidity_reclaim",
            rule=rule,
            sweep=sweep,
            confirmation_known_at=bar.close_time,
            confirmation_prior_atr_exact=str(atr),
            confirmation_bar=dict(
                open=bar.open, high=bar.high, low=bar.low, close=bar.close, open_time=bar.open_time
            ),
            entry_type="completed_confirmation_then_next_open",
        )
        region = dict(
            id=stable_id("liquidity-sweep-region", ident),
            low=sweep["low"],
            high=sweep["high"],
            known_at=sweep["known_at"],
        )
        stop = (sweep["low"] if sign == 1 else sweep["high"]) - sign * max(
            spec.tick_size, 0.05 * float(atr)
        )
        setups.append(
            Setup(
                ident,
                spec.symbol,
                sweep["direction"],
                bar.close_time,
                bar.close,
                stop,
                bar.close + sign * abs(bar.close - stop) * 2.25,
                2.25,
                sweep_time=sweep["known_at"],
                h1_status="aligned",
                version="liquidity-reclaim-v1",
                details=dict(
                    atr_inversion=float(atr),
                    h1_structure=context.copy(),
                    sweep=sweep,
                    stop_regions=dict(sweep=region),
                    ict_pattern=pattern,
                ),
            )
        )
        record(bar, "entry", True, "liquidity_reclaim_confirmed", setup_id=ident, evidence=pattern)

    for index, bar in enumerate(bars):
        if index and bars[index - 1].close_time != bar.open_time:
            for sweep in pending.values():
                record(bar, "pending_cancelled", False, "m5_gap", evidence=sweep)
            segment = index
            levels, pending = [], {}
            ranges.clear()
        while (
            pointer < len(context_events)
            and context_events[pointer]["observed_at"] <= bar.close_time
        ):
            context = context_events[pointer]
            pointer += 1
        atr = sum(ranges) / Decimal(14) if len(ranges) == 14 else None
        previous = bars[index - 1].close if index > segment else bar.open
        high, low, previous = (Decimal(str(v)) for v in (bar.high, bar.low, previous))
        ranges.append(max(high - low, abs(high - previous), abs(low - previous)))
        levels = [p for p in levels if index - p["index"] <= 72]
        candidates = [p | dict(kind="pivot") for p in levels if p["known_at"] <= bar.open_time]
        if rule.level_source == "range":
            candidates = []
            if index - segment >= 12:
                prior = bars[index - 12 : index]
                candidates = [
                    dict(
                        id=stable_id("reclaim-range12", bar.open_time, side),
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
                ]
        hits, consumed = {}, set()
        for level in candidates:
            sign = 1 if level["side"] == "low" else -1
            adverse = bar.low if sign == 1 else bar.high
            if beyond(adverse, level["price"], spec.tick_size, -sign) and beyond(
                bar.close, level["price"], spec.tick_size, sign
            ):
                consumed.add(level["id"])
                direction = "long" if sign == 1 else "short"
                if direction not in hits or level["index"] > hits[direction]["index"]:
                    hits[direction] = level
        ambiguous = len(hits) == 2
        if ambiguous:
            for sweep in pending.values():
                record(bar, "pending_cancelled", False, "ambiguous_two_sided_sweep", evidence=sweep)
            pending.clear()
            record(bar, "sweep", False, "ambiguous_two_sided_sweep")

        # A newly observed sweep supersedes a pending same-direction sweep.
        # Process it before confirmation so one clock cannot use stale evidence.
        if not ambiguous:
            for direction, level in hits.items():
                if direction in pending:
                    record(
                        bar,
                        "pending_cancelled",
                        False,
                        "new_sweep_supersedes",
                        evidence=pending.pop(direction),
                    )
                sign = 1 if direction == "long" else -1
                sweep = dict(
                    level=level,
                    direction=direction,
                    known_at=bar.close_time,
                    index=index,
                    low=bar.low,
                    high=bar.high,
                    open=bar.open,
                    close=bar.close,
                )
                location = sign * (Decimal(str(bar.close)) - (high + low) / 2) >= 0
                directional = sign * (Decimal(str(bar.close)) - Decimal(str(bar.open))) > 0
                reason = (
                    "missing_aligned_h1"
                    if not aligned(direction, bar.close_time)
                    else "atr_warmup"
                    if atr is None
                    else "weak_sweep_rejection"
                    if not location or not directional
                    else None
                )
                record(
                    bar,
                    "sweep",
                    reason is None,
                    reason or "completed_liquidity_rejection",
                    evidence=sweep,
                )
                if reason is None:
                    if rule.confirmation == "reclaim":
                        emit(bar, sweep, atr)
                    else:
                        pending[direction] = sweep
            for direction, sweep in list(pending.items()):
                if sweep["index"] == index:
                    continue
                sign = 1 if direction == "long" else -1
                adverse = bar.low if sign == 1 else bar.high
                extreme = sweep["low"] if sign == 1 else sweep["high"]
                reason = (
                    "h1_context_cancelled"
                    if not aligned(direction, bar.close_time)
                    else "confirmation_expired"
                    if index - sweep["index"] > 6
                    else "swept_level_close_broken"
                    if sign * (Decimal(str(bar.close)) - Decimal(str(sweep["level"]["price"]))) < 0
                    else "sweep_extreme_breached"
                    if sign * (Decimal(str(adverse)) - Decimal(str(extreme))) < 0
                    else None
                )
                if reason:
                    pending.pop(direction)
                    record(bar, "pending_cancelled", False, reason, evidence=sweep)
                    continue
                edge = sweep["high"] if sign == 1 else sweep["low"]
                if (
                    atr is not None
                    and beyond(bar.close, edge, spec.tick_size, sign)
                    and sign * (Decimal(str(bar.close)) - Decimal(str(bar.open)))
                    >= Decimal(".5") * atr
                ):
                    pending.pop(direction)
                    emit(bar, sweep, atr)
                else:
                    record(bar, "confirmation", False, "waiting_sweep_breakout", evidence=sweep)
        # Consume all observed broken/swept pivots even if they could not enter.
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
    confirmation = (
        "nến quét đóng phục hồi"
        if pattern["rule"].confirmation == "reclaim"
        else "nến sau phá đỉnh/đáy của nến quét bằng displacement"
    )
    return (
        f"Liquidity reclaim theo H1 {setup.direction}, cấu trúc đóng lúc "
        f"{setup.details['h1_structure']['structure_known_at'].isoformat()}. "
        f"M5 quét level {pattern['sweep']['level']['price']:g} đã biết trước nến "
        f"lúc {setup.sweep_time.isoformat()}; {confirmation} lúc "
        f"{setup.inversion_time.isoformat()}. Entry ở open M5 kế tiếp; "
        f"giá khớp thực tế {actual_entry:g}."
    )
