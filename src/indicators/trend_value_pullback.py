"""First recovery from a frozen prior M5 trend-value touch; fixed2.25R."""

from collections import deque
from dataclasses import dataclass
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_m5_management import rounded, target
from indicators.h1_session_continuity import _validate
from indicators.recent_input_quality import physical_priority
from indicators.value_reversion import cash_clock


@dataclass(frozen=True)
class ValuePullbackRule:
    cash_only: bool = False
    long_only: bool = False
    h1_slope: bool = False

    def __post_init__(self):
        if any(type(v) is not bool for v in (self.cash_only, self.long_only, self.h1_slope)):
            raise ValueError("boolean source filters required")

    @property
    def target_r(self):
        return 2.25


def scan(bars, contexts, spec, rule):
    _validate(bars, "M5", spec.symbol)
    clocks = [c["observed_at"] for c in contexts]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique completed H1 contexts required")
    ranges = deque(maxlen=14)
    fast, slow, slope, pending, after, context = None, None, None, None, None, None
    segment, pointer = 0, 0
    setups, decisions = [], []
    tick = Decimal(str(spec.tick_size))

    def record(bar, reason, **fields):
        decisions.append(dict(known_at=bar.close_time, reason=reason, **fields))

    for i, bar in enumerate(bars):
        if i and bars[i - 1].close_time != bar.open_time:
            if pending:
                record(bar, "gap_cleared_pullback", episode_id=pending["id"])
            ranges.clear()
            fast, slow, slope, pending, after, segment = None, None, None, None, None, i
        while pointer < len(contexts) and contexts[pointer]["observed_at"] <= bar.close_time:
            context = contexts[pointer]
            pointer += 1
        opened, high, low, close = (
            Decimal(str(p)) for p in (bar.open, bar.high, bar.low, bar.close)
        )
        atr = sum(ranges) / 14 if len(ranges) == 14 else None
        prior_fast, prior_slow, prior_slope = fast, slow, slope
        fast = close if fast is None else fast + Decimal(2) / 21 * (close - fast)
        slow = close if slow is None else slow + Decimal(2) / 51 * (close - slow)
        slope = None if prior_fast is None else fast - prior_fast
        previous = Decimal(str(bars[i - 1].close if i > segment else bar.open))
        ranges.append(max(high - low, abs(high - previous), abs(low - previous)))
        in_cash = not rule.cash_only or cash_clock(bar.open_time)
        if pending:
            e, sign = pending, pending["sign"]
            reason = (
                "frozen_slow_ema_invalidated"
                if sign * (close - Decimal(str(e["ema50"]))) <= 0
                else "pullback_confirmation_expired"
                if i - e["index"] > 3
                else None
            )
            if reason:
                record(bar, reason, episode_id=e["id"])
                pending, after = None, bar.close_time
                continue
            previous_extreme = Decimal(str(bars[i - 1].high if sign == 1 else bars[i - 1].low))
            if sign * (close - previous_extreme) < tick:
                continue
            pending, after = None, bar.close_time
            direction = "long" if sign == 1 else "short"
            aligned = bool(
                context
                and context["slope_direction"] == direction
                and context["observed_at"]
                >= bar.close_time.replace(minute=0, second=0, microsecond=0)
            )
            body = sign * (close - opened)
            candle_range = high - low
            location = close - low if sign == 1 else high - close
            reason = (
                "outside_cash_source_window"
                if not in_cash
                else "long_only"
                if rule.long_only and sign == -1
                else "missing_completed_h1_slope"
                if rule.h1_slope and not aligned
                else "frozen_fast_ema_not_reclaimed"
                if sign * (close - Decimal(str(e["ema20"]))) < tick
                else "weak_recovery_body"
                if body < max(tick, Decimal(".5") * Decimal(str(e["atr"])))
                else "poor_recovery_close_location"
                if candle_range <= 0 or location < Decimal(".75") * candle_range
                else None
            )
            if reason:
                record(bar, reason, episode_id=e["id"])
                continue
            leg = bars[e["index"] - 6 : i + 1]
            lo, hi = min(leg, key=lambda b: b.low), max(leg, key=lambda b: b.high)
            identity = stable_id("trend-value-pullback-v1", rule, e["id"], bar.close_time)
            region = dict(
                id=stable_id("trend-value-region-v1", identity),
                low=lo.low,
                high=hi.high,
                first_open=leg[0].open_time,
                known_at=bar.close_time,
            )
            stop = rounded(
                (lo.low if sign == 1 else hi.high) - sign * max(spec.tick_size, 0.25 * e["atr"]),
                spec.tick_size,
                sign == -1,
            )
            event = dict(
                id=stable_id("trend-value-structure-v1", e["id"], bar.close_time),
                kind="completed_trend_value_pullback_recovery",
                known_at=bar.close_time,
                broken=dict(price=e["prior_extreme"], formed_at=e["extreme_formed"]),
                protected=dict(
                    price=lo.low if sign == 1 else hi.high,
                    formed_at=lo.close_time if sign == 1 else hi.close_time,
                ),
            )
            setup = Setup(
                identity,
                spec.symbol,
                direction,
                bar.close_time,
                bar.close,
                stop,
                target(bar.close, stop, 2.25, spec.tick_size, sign),
                2.25,
                mss_time=bar.close_time,
                zone_low=lo.low,
                zone_high=hi.high,
                h1_status="trend_aligned" if rule.h1_slope else "not_required",
                version="trend-value-pullback-v1",
                details=dict(
                    source_kind="trend_value_pullback",
                    trend_pullback={k: v for k, v in e.items() if k not in ("index", "sign")},
                    execution_rule=rule,
                    atr_inversion=e["atr"],
                    region_buffer_atr=0.25,
                    target_r=2.25,
                    sweep=None,
                    h1_structure=context.copy() if rule.h1_slope else {},
                    campaign_evidence=dict(id=e["id"], known_at=e["known_at"]),
                    campaign_region=region.copy(),
                    m5_structure=event,
                    stop_regions=dict(regional=region),
                    regional_evidence=dict(
                        components=[dict(name="complete_trend_pullback_leg", **region)],
                        original_atr=e["atr"],
                        buffer_atr=0.25,
                    ),
                ),
            )
            setup.details["execution_priority"] = physical_priority(setup, "trend_value_pullback")
            setups.append(setup)
            record(bar, "completed_trend_value_pullback", episode_id=e["id"], setup_id=identity)
            continue
        if (
            i - segment < 100
            or atr is None
            or atr <= 0
            or not in_cash
            or prior_fast is None
            or prior_slow is None
            or prior_slope is None
            or (after and bars[i - 6].open_time <= after)
        ):
            continue
        sign = (
            1
            if previous > prior_fast > prior_slow and prior_slope > 0
            else -1
            if previous < prior_fast < prior_slow and prior_slope < 0
            else 0
        )
        if not sign or sign * ((low if sign == 1 else high) - prior_fast) > 0:
            continue
        refs = bars[i - 6 : i]
        extreme = max(refs, key=lambda b: b.high) if sign == 1 else min(refs, key=lambda b: b.low)
        pending = dict(
            id=stable_id("trend-value-touch-v1", bar.close_time, sign),
            sign=sign,
            index=i,
            known_at=bar.close_time,
            ema20=float(prior_fast),
            ema50=float(prior_slow),
            atr=float(atr),
            reference_first_open=refs[0].open_time,
            reference_last_close=refs[-1].close_time,
            prior_extreme=extreme.high if sign == 1 else extreme.low,
            extreme_formed=extreme.close_time,
        )
        record(bar, "trend_value_touch", episode_id=pending["id"])
        if sign * (close - prior_slow) <= 0:
            record(bar, "frozen_slow_ema_invalidated", episode_id=pending["id"])
            pending, after = None, bar.close_time
    return dict(setups=setups, decisions=decisions)
