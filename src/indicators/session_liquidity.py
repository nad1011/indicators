"""Completed-session liquidity scanner; causal bracket and entry evidence."""

from collections import deque
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from indicators.domain import Setup, stable_id
from indicators.h1_session_continuity import _validate
from indicators.ict_sweep_fvg import beyond

NY = ZoneInfo("America/New_York")
BRACKETS = (("asia", 20, 24), ("london", 0, 6), ("ny_am", 6, 12), ("ny_pm", 12, 16))


@dataclass(frozen=True)
class ConfirmationRule:
    confirmation: str

    def __post_init__(self):
        if self.confirmation not in ("reclaim", "breakout"):
            raise ValueError("declared session confirmation required")


def session_levels(bars):
    if not bars:
        return dict(levels=[], decisions=[])
    _validate(bars, "M5", bars[0].symbol)
    first = bars[0].open_time.astimezone(NY).date() - timedelta(days=1)
    final = bars[-1].close_time.astimezone(NY).date()
    observed = bars[-1].close_time
    by_open = {b.open_time: b for b in bars}
    levels, decisions = [], []
    day = first
    while day <= final:
        for label, left, right in BRACKETS:
            midnight = datetime.combine(day, datetime.min.time(), NY)
            start = (midnight + timedelta(hours=left)).astimezone(UTC)
            end = (midnight + timedelta(hours=right)).astimezone(UTC)
            if end > observed or end <= bars[0].open_time:
                continue
            expected = int((end - start).total_seconds() / 300)
            clocks = [start + timedelta(minutes=5 * i) for i in range(expected)]
            selected = [by_open[t] for t in clocks if t in by_open]
            missing = expected - len(selected)
            record = dict(
                session=label,
                start=start,
                end=end,
                known_at=end,
                expected_bars=expected,
                observed_bars=len(selected),
                missing_bars=missing,
                allowed=missing == 0,
                reason="completed_session" if missing == 0 else "missing_m5_clocks",
            )
            decisions.append(record)
            if missing:
                continue
            low, high = min(b.low for b in selected), max(b.high for b in selected)
            session_id = stable_id("session-liquidity-range-v1", label, start, end)
            for side, price, opposite in (("low", low, high), ("high", high, low)):
                levels.append(
                    dict(
                        id=stable_id(session_id, side),
                        session_id=session_id,
                        session=label,
                        side=side,
                        price=price,
                        opposite_price=opposite,
                        known_at=end,
                        range_first_open=start,
                        kind="completed_session_extreme",
                        observed_bars=expected,
                    )
                )
        day += timedelta(days=1)
    return dict(
        levels=sorted(levels, key=lambda level: (level["known_at"], level["id"])),
        decisions=sorted(decisions, key=lambda d: (d["known_at"], d["session"])),
    )


def scan(bars, contexts, spec, *, confirmation):
    if confirmation not in ("reclaim", "breakout"):
        raise ValueError("declared session confirmation required")
    _validate(bars, "M5", spec.symbol)
    times = [c["observed_at"] for c in contexts]
    if times != sorted(set(times)):
        raise ValueError("ordered unique H1 contexts required")
    sessions = session_levels(bars)
    all_levels = sessions["levels"]
    pointer, level_pointer, context, segment = 0, 0, None, 0
    ranges = deque(maxlen=14)
    live_levels, pending, setups, decisions = [], {}, [], []

    def aligned(direction, clock):
        return bool(
            context
            and context["direction"] == direction
            and context["structure_known_at"] is not None
            and context["observed_at"] >= clock.replace(minute=0, second=0, microsecond=0)
            and timedelta() <= clock - context["structure_known_at"] <= timedelta(hours=24)
        )

    def record(bar, stage, allowed, reason, **evidence):
        decisions.append(
            dict(stage=stage, known_at=bar.close_time, allowed=allowed, reason=reason, **evidence)
        )

    def emit(bar, sweep, atr):
        direction = sweep["direction"]
        sign = 1 if direction == "long" else -1
        ident = stable_id(
            "session-liquidity-signal-v1",
            sweep["level"]["id"],
            sweep["known_at"],
            bar.close_time,
            confirmation,
        )
        pattern = dict(
            family="session_liquidity_reclaim",
            rule=ConfirmationRule(confirmation),
            confirmation=confirmation,
            sweep=sweep.copy(),
            confirmation_known_at=bar.close_time,
            confirmation_prior_atr_exact=str(atr),
            confirmation_bar=dict(
                open_time=bar.open_time, open=bar.open, high=bar.high, low=bar.low, close=bar.close
            ),
            entry_type="completed_confirmation_then_next_open",
        )
        region = dict(
            id=stable_id("session-sequence-region-v1", ident),
            low=sweep["sequence_low"],
            high=sweep["sequence_high"],
            first_open=bars[sweep["index"]].open_time,
            known_at=bar.close_time,
        )
        stop = float(
            Decimal(str(region["low"] if sign == 1 else region["high"]))
            - sign * max(Decimal(str(spec.tick_size)), Decimal(".05") * atr)
        )
        setups.append(
            Setup(
                ident,
                spec.symbol,
                direction,
                bar.close_time,
                bar.close,
                stop,
                bar.close + sign * abs(bar.close - stop) * 2.25,
                2.25,
                sweep_time=sweep["known_at"],
                h1_status="aligned",
                version="session-liquidity-v1",
                details=dict(
                    atr_inversion=float(atr),
                    h1_structure=context.copy(),
                    sweep=sweep.copy(),
                    stop_regions=dict(sequence=region),
                    opposite_session_boundary=sweep["level"]["opposite_price"],
                    ict_pattern=pattern,
                    execution_priority=stable_id(
                        "session-physical-v1",
                        sweep["level"]["id"],
                        direction,
                        sweep["known_at"],
                        bar.close_time,
                    ),
                ),
            )
        )
        record(bar, "entry", True, "completed_session_reclaim", setup_id=ident, evidence=pattern)

    for i, bar in enumerate(bars):
        if i and bars[i - 1].close_time != bar.open_time:
            for sweep in pending.values():
                record(bar, "pending_cancelled", False, "m5_gap", evidence=sweep.copy())
            pending.clear()
            ranges.clear()
            segment = i
        while pointer < len(contexts) and contexts[pointer]["observed_at"] <= bar.close_time:
            context = contexts[pointer]
            pointer += 1
        while (
            level_pointer < len(all_levels)
            and all_levels[level_pointer]["known_at"] <= bar.open_time
        ):
            live_levels.append(all_levels[level_pointer])
            level_pointer += 1
        live_levels = [
            level
            for level in live_levels
            if bar.open_time - level["known_at"] <= timedelta(hours=24)
        ]
        atr = sum(ranges) / Decimal(14) if len(ranges) == 14 else None
        previous = bars[i - 1].close if i > segment else bar.open
        high, low, previous = map(lambda v: Decimal(str(v)), (bar.high, bar.low, previous))
        ranges.append(max(high - low, abs(high - previous), abs(low - previous)))
        hits, consumed = {}, set()
        for level in live_levels:
            sign = 1 if level["side"] == "low" else -1
            adverse = bar.low if sign == 1 else bar.high
            if beyond(adverse, level["price"], spec.tick_size, -sign):
                consumed.add(level["id"])
                record(bar, "level_consumed", False, "first_penetration", evidence=level)
                if beyond(bar.close, level["price"], spec.tick_size, sign):
                    direction = "long" if sign == 1 else "short"
                    prior = hits.get(direction)
                    if prior is None or (level["known_at"], level["id"]) > (
                        prior["known_at"],
                        prior["id"],
                    ):
                        hits[direction] = level
        live_levels = [level for level in live_levels if level["id"] not in consumed]
        if len(hits) == 2:
            for sweep in pending.values():
                record(
                    bar,
                    "pending_cancelled",
                    False,
                    "ambiguous_two_sided_sweep",
                    evidence=sweep.copy(),
                )
            pending.clear()
            record(bar, "sweep", False, "ambiguous_two_sided_sweep")
            continue
        for direction, level in hits.items():
            for older in list(pending):
                reason = "new_sweep_supersedes" if older == direction else "opposing_sweep"
                record(bar, "pending_cancelled", False, reason, evidence=pending.pop(older).copy())
            sign = 1 if direction == "long" else -1
            sweep = dict(
                level=level,
                direction=direction,
                index=i,
                known_at=bar.close_time,
                low=bar.low,
                high=bar.high,
                open=bar.open,
                close=bar.close,
                sequence_low=bar.low,
                sequence_high=bar.high,
            )
            reason = (
                "missing_aligned_h1"
                if not aligned(direction, bar.close_time)
                else "atr_warmup"
                if atr is None
                else "weak_sweep_rejection"
                if sign * (Decimal(str(bar.close)) - Decimal(str(bar.open))) <= 0
                or sign * (Decimal(str(bar.close)) - (high + low) / 2) < 0
                else None
            )
            record(
                bar,
                "sweep",
                reason is None,
                reason or "completed_session_rejection",
                evidence=sweep.copy(),
            )
            if reason is None:
                if confirmation == "reclaim":
                    emit(bar, sweep, atr)
                else:
                    pending[direction] = sweep
        for direction, sweep in list(pending.items()):
            if sweep["index"] == i:
                continue
            sign = 1 if direction == "long" else -1
            adverse = bar.low if sign == 1 else bar.high
            extreme = sweep["low"] if sign == 1 else sweep["high"]
            reason = (
                "h1_context_cancelled"
                if not aligned(direction, bar.close_time)
                else "confirmation_expired"
                if i - sweep["index"] > 6
                else "swept_level_close_broken"
                if sign * (Decimal(str(bar.close)) - Decimal(str(sweep["level"]["price"]))) < 0
                else "sweep_extreme_breached"
                if sign * (Decimal(str(adverse)) - Decimal(str(extreme))) < 0
                else None
            )
            if reason:
                pending.pop(direction)
                record(bar, "pending_cancelled", False, reason, evidence=sweep.copy())
                continue
            sweep["sequence_low"] = min(sweep["sequence_low"], bar.low)
            sweep["sequence_high"] = max(sweep["sequence_high"], bar.high)
            edge = sweep["high"] if sign == 1 else sweep["low"]
            if (
                atr is not None
                and beyond(bar.close, edge, spec.tick_size, sign)
                and sign * (Decimal(str(bar.close)) - Decimal(str(bar.open))) >= Decimal(".5") * atr
            ):
                pending.pop(direction)
                emit(bar, sweep, atr)
            else:
                record(bar, "confirmation", False, "waiting_sweep_breakout", evidence=sweep.copy())
    return dict(
        setups=setups,
        decisions=decisions,
        context_events=contexts,
        session_levels=sessions["levels"],
        session_decisions=sessions["decisions"],
    )


def entry_reason(setup, actual_entry):
    ev = setup.details["ict_pattern"]
    level = ev["sweep"]["level"]
    confirmation = (
        "nến quét đóng phục hồi"
        if ev["confirmation"] == "reclaim"
        else "nến sau phá đỉnh/đáy nến quét"
    )
    return (
        f"Theo cấu trúc H1 {setup.direction}; quét {level['side']} phiên {level['session']} "
        f"đã hoàn tất lúc {level['known_at'].isoformat()}, mức {level['price']:g}. "
        f"{confirmation} lúc {setup.inversion_time.isoformat()}; entry open M5 kế tiếp "
        f"khớp {actual_entry:g}. Vùng đối diện của cùng phiên ở {level['opposite_price']:g}."
    )
