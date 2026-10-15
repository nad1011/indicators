"""Controlled candle-shape filters on completed H1 extreme reclaims."""

from bisect import bisect_right
from collections import deque
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_session_continuity import _validate
from indicators.ict_sweep_fvg import beyond


@dataclass(frozen=True)
class ShapeRule:
    h1_bars: int = 1
    confirmation: str = "reclaim"
    shape: str = "body_half"

    def __post_init__(self):
        if type(self.h1_bars) is not int or self.h1_bars != 1:
            raise ValueError("declared completed H1 lookback required")
        if self.confirmation != "reclaim":
            raise ValueError("declared extreme confirmation required")
        if self.shape not in ("body_half", "half", "body", "none"):
            raise ValueError("declared candle shape required")


def scan(bars, h1, contexts, spec, rule):
    _validate(bars, "M5", spec.symbol)
    _validate(h1, "H1", spec.symbol)
    clocks = [c["observed_at"] for c in contexts]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique H1 contexts required")
    hclocks = [b.close_time for b in h1]
    ranges = deque(maxlen=14)
    used, pending, setups, decisions = set(), {}, [], []
    pointer, context, segment = 0, None, 0

    def record(bar, stage, allowed, reason, **ev):
        decisions.append(
            dict(stage=stage, known_at=bar.close_time, allowed=allowed, reason=reason, **ev)
        )

    def aligned(direction, clock):
        return bool(
            context
            and context["direction"] == direction
            and context["structure_known_at"] is not None
            and context["observed_at"] >= clock.replace(minute=0, second=0, microsecond=0)
            and timedelta() <= clock - context["structure_known_at"] <= timedelta(hours=24)
        )

    def cancel(bar, reason):
        for sweep in pending.values():
            record(bar, "pending_cancelled", False, reason, evidence=sweep)
        pending.clear()

    def emit(bar, sweep):
        direction = sweep["direction"]
        if not aligned(direction, bar.close_time):
            record(bar, "entry", False, "missing_aligned_h1", evidence=sweep)
            return
        sign = 1 if direction == "long" else -1
        ident = stable_id(
            "h1-extreme-signal-v1", sweep["level"]["id"], sweep["known_at"], bar.close_time
        )
        pattern = dict(
            family="h1_extreme_reclaim",
            rule=rule,
            sweep=sweep,
            confirmation_known_at=bar.close_time,
            confirmation_bar=dict(
                open=bar.open, high=bar.high, low=bar.low, close=bar.close, open_time=bar.open_time
            ),
            entry_type="completed_confirmation_then_next_open",
        )
        region = dict(
            id=stable_id("h1-extreme-region-v1", sweep["level"]["id"], sweep["known_at"]),
            low=sweep["low"],
            high=sweep["high"],
            known_at=sweep["known_at"],
        )
        atr = Decimal(sweep["prior_atr_exact"])
        stop = float(
            Decimal(str(sweep["low"] if sign == 1 else sweep["high"]))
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
                version="h1-extreme-reclaim-v1",
                details=dict(
                    atr_inversion=float(atr),
                    h1_structure=context.copy(),
                    sweep=sweep,
                    stop_regions=dict(sweep=region),
                    ict_pattern=pattern,
                    execution_priority=ident,
                ),
            )
        )
        record(bar, "entry", True, "h1_extreme_reclaim_confirmed", setup_id=ident, evidence=pattern)

    for i, bar in enumerate(bars):
        if i and bars[i - 1].close_time != bar.open_time:
            cancel(bar, "m5_gap")
            ranges.clear()
            segment = i
        while pointer < len(contexts) and contexts[pointer]["observed_at"] <= bar.close_time:
            context = contexts[pointer]
            pointer += 1
        atr = sum(ranges) / Decimal(14) if len(ranges) == 14 else None
        previous = bars[i - 1].close if i > segment else bar.open
        high, low, prev = (Decimal(str(v)) for v in (bar.high, bar.low, previous))
        ranges.append(max(high - low, abs(high - prev), abs(low - prev)))
        j = bisect_right(hclocks, bar.open_time)
        prior = h1[max(0, j - rule.h1_bars) : j]
        valid = (
            len(prior) == rule.h1_bars
            and bar.open_time - hclocks[j - 1] <= timedelta(hours=1)
            and all(a.close_time == b.open_time for a, b in zip(prior, prior[1:], strict=False))
        )
        hits = {}
        if not valid:
            record(bar, "reference", False, "missing_contiguous_completed_h1")
        else:
            for side, direction, sign in (("low", "long", 1), ("high", "short", -1)):
                source = (
                    min(prior, key=lambda b: b.low)
                    if side == "low"
                    else max(prior, key=lambda b: b.high)
                )
                level = dict(
                    id=stable_id("h1-extreme-level-v1", source.open_time, side),
                    side=side,
                    price=getattr(source, side),
                    known_at=source.close_time,
                    candle_time=source.open_time,
                    reference_known_at=prior[-1].close_time,
                    range_first_open=prior[0].open_time,
                    completed_h1_bars=rule.h1_bars,
                    kind="completed_h1_extreme",
                )
                if level["id"] in used:
                    continue
                adverse = bar.low if sign == 1 else bar.high
                swept = beyond(adverse, level["price"], spec.tick_size, -sign)
                broken = beyond(bar.close, level["price"], spec.tick_size, -sign)
                if swept or broken:
                    used.add(level["id"])
                    record(bar, "level_consumed", False, "first_penetration", evidence=level)
                if swept and beyond(bar.close, level["price"], spec.tick_size, sign):
                    hits[direction] = level
        if len(hits) == 2:
            cancel(bar, "ambiguous_two_sided_sweep")
            record(bar, "sweep", False, "ambiguous_two_sided_sweep")
        else:
            for direction, level in hits.items():
                for existing in list(pending):
                    reason = "new_sweep_supersedes" if existing == direction else "opposing_sweep"
                    record(bar, "pending_cancelled", False, reason, evidence=pending.pop(existing))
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
                    prior_atr_exact=str(atr) if atr is not None else None,
                )
                reason = (
                    "atr_warmup"
                    if atr is None
                    else "weak_sweep_rejection"
                    if (
                        rule.shape in ("body_half", "body")
                        and sign * (Decimal(str(bar.close)) - Decimal(str(bar.open))) <= 0
                    )
                    or (
                        rule.shape in ("body_half", "half")
                        and sign * (Decimal(str(bar.close)) - (high + low) / 2) < 0
                    )
                    else None
                )
                record(
                    bar,
                    "sweep",
                    reason is None,
                    reason or "completed_h1_extreme_rejection",
                    evidence=sweep,
                )
                if reason is None:
                    if rule.confirmation == "reclaim":
                        emit(bar, sweep)
                    else:
                        pending[direction] = sweep
            for direction, sweep in list(pending.items()):
                if sweep["index"] == i:
                    continue
                sign = 1 if direction == "long" else -1
                extreme = sweep["low"] if sign == 1 else sweep["high"]
                adverse = bar.low if sign == 1 else bar.high
                reason = (
                    "confirmation_expired"
                    if i - sweep["index"] > 6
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
                strong = beyond(bar.close, edge, spec.tick_size, sign) and sign * (
                    Decimal(str(bar.close)) - Decimal(str(bar.open))
                ) >= Decimal(".5") * Decimal(sweep["prior_atr_exact"])
                if strong:
                    pending.pop(direction)
                    emit(bar, sweep)
                else:
                    record(bar, "confirmation", False, "waiting_sweep_breakout", evidence=sweep)
    setups.sort(key=lambda s: (s.inversion_time, s.details["execution_priority"]))
    return dict(setups=setups, decisions=decisions, context_events=contexts)


def entry_reason(setup, actual_entry):
    ev = setup.details["ict_pattern"]
    sweep = ev["sweep"]
    level = sweep["level"]
    confirmation = (
        "nến quét đóng phục hồi"
        if ev["rule"].confirmation == "reclaim"
        else "nến sau phá đỉnh/đáy nến quét bằng displacement"
    )
    return (
        f"H1 extreme reclaim theo cấu trúc H1 {setup.direction}. "
        f"Bộ lọc nến: {ev['rule'].shape}. "
        f"Vùng liquidity từ {ev['rule'].h1_bars} nến H1 hoàn tất trước open M5; "
        f"mức {level['price']:g} thuộc nến H1 {level['candle_time'].isoformat()}, "
        f"đã biết lúc {level['known_at'].isoformat()}. M5 quét lúc {setup.sweep_time.isoformat()}; "
        f"{confirmation} lúc {setup.inversion_time.isoformat()}. Entry ở open M5 kế tiếp, "
        f"giá khớp thực tế {actual_entry:g}. SL ngoài toàn vùng nến sweep."
    )
