"""Causal closed-candle reclaim evidence; all entries schedule the next M5 open."""

from bisect import bisect_right
from dataclasses import dataclass, replace
from datetime import timedelta
from decimal import Decimal

from indicators.domain import stable_id


@dataclass(frozen=True)
class ReclaimRule:
    mode: str = "reclaim"
    expiry_bars: int = 6

    def __post_init__(self):
        if self.mode not in ("reclaim", "strong_reclaim", "sweep_reclaim"):
            raise ValueError("declared reclaim evidence required")
        if type(self.expiry_bars) is not int or self.expiry_bars not in (6, 12):
            raise ValueError("declared expiry required")


def beyond(price, level, tick, sign):
    return sign * (Decimal(str(price)) - Decimal(str(level))) >= Decimal(str(tick))


def confirmation(parent, series, timeline, spec, rule):
    result = dict(
        parent_setup_id=parent.setup_id,
        original_inversion_time=parent.inversion_time,
        status="pending_at_data_end",
        setup=None,
        evidence=None,
    )
    i = series.by_close.get(parent.inversion_time)
    if i is None:
        return result | dict(status="missing_signal_bar")
    sign = 1 if parent.direction == "long" else -1
    near, far = (
        (parent.zone_high, parent.zone_low) if sign == 1 else (parent.zone_low, parent.zone_high)
    )
    touched, low, high = None, None, None
    for j in range(i + 1, min(len(series.bars), i + rule.expiry_bars + 1)):
        current = series.bars[j]
        if series.bars[j - 1].close_time != current.open_time:
            return result | dict(status="missing_bar_cancelled", cancelled_at=current.open_time)
        pointer = bisect_right(timeline.times, current.close_time) - 1
        context = timeline.events[pointer] if pointer >= 0 else None
        if (
            not context
            or context["direction"] != parent.direction
            or context["observed_at"]
            < current.close_time.replace(minute=0, second=0, microsecond=0)
            or context["structure_known_at"] is None
            or not timedelta(0)
            <= current.close_time - context["structure_known_at"]
            <= timedelta(hours=24)
        ):
            return result | dict(status="h1_context_cancelled", cancelled_at=current.close_time)
        if beyond(current.close, far, spec.tick_size, -sign):
            return result | dict(status="zone_close_invalidated", cancelled_at=current.close_time)
        adverse = current.low if sign == 1 else current.high
        if touched is None and sign * (adverse - near) <= 0:
            touched = current.close_time
        if touched is not None:
            low = current.low if low is None else min(low, current.low)
            high = current.high if high is None else max(high, current.high)
        exact_body = sign * (Decimal(str(current.close)) - Decimal(str(current.open)))
        body = float(exact_body)
        reclaimed = touched is not None and beyond(current.close, near, spec.tick_size, sign)
        prior = series.bars[max(0, j - 6) : j]
        contiguous = len(prior) == 6 and all(
            a.close_time == b.open_time for a, b in zip(prior, prior[1:] + [current], strict=True)
        )
        liquidity = (
            (min(b.low for b in prior) if sign == 1 else max(b.high for b in prior))
            if contiguous
            else None
        )
        sweep = bool(
            contiguous
            and beyond(adverse, liquidity, spec.tick_size, -sign)
            and sign * (current.close - liquidity) > 0
        )
        strong = exact_body >= Decimal("0.5") * Decimal(str(parent.details["atr_inversion"]))
        allowed = (
            reclaimed
            and body > 0
            and (
                rule.mode == "reclaim"
                or rule.mode == "strong_reclaim"
                and strong
                or rule.mode == "sweep_reclaim"
                and sweep
            )
        )
        if allowed:
            evidence = dict(
                mode=rule.mode,
                retest_known_at=touched,
                known_at=current.close_time,
                directional_body=body,
                reclaim_level=near,
                liquidity_sweep=sweep,
                liquidity_level=liquidity,
                h1_structure=context.copy(),
            )
            ident = stable_id("h1-m5-reclaim-v1", parent.setup_id, rule, current.close_time)
            region = dict(
                id=stable_id("pullback", ident),
                low=low,
                high=high,
                known_at=current.close_time,
                source="observed_pullback",
            )
            regions = parent.details["stop_regions"] | dict(pullback=region)
            risk = abs(current.close - parent.stop_loss)
            setup = replace(
                parent,
                setup_id=ident,
                inversion_time=current.close_time,
                entry=current.close,
                take_profit=current.close + sign * 2.25 * risk,
                actual_rr=2.25,
                sweep_time=current.close_time if sweep else parent.sweep_time,
                version="h1-m5-reclaim-v1",
                details=parent.details
                | dict(
                    parent_setup_id=parent.setup_id,
                    parent_inversion_time=parent.inversion_time,
                    reclaim_evidence=evidence,
                    stop_regions=regions,
                    h1_structure=context.copy(),
                ),
            )
            if j + 1 >= len(series.bars):
                status = "confirmed_no_next_open"
            elif series.bars[j + 1].open_time != current.close_time:
                status = "confirmed_next_open_gap"
            else:
                status = "confirmed"
            return result | dict(status=status, setup=setup, evidence=evidence)
        if j - i == rule.expiry_bars:
            return result | dict(status="expired", cancelled_at=current.close_time)
    return result
