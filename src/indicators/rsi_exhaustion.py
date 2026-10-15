"""First RSI2 recovery from observed exhaustion; structuralSL, fixed2.25R."""

from collections import deque
from dataclasses import dataclass
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_m5_management import rounded, target
from indicators.h1_session_continuity import _validate
from indicators.recent_input_quality import physical_priority
from indicators.value_reversion import cash_clock


@dataclass(frozen=True)
class ExhaustionRule:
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
    gains, losses = [], []
    avg_gain, avg_loss, pending, after, reset_sign, context = None, None, None, None, 0, None
    segment, pointer = 0, 0
    setups, decisions = [], []
    tick = Decimal(str(spec.tick_size))

    def record(bar, reason, **fields):
        decisions.append(dict(known_at=bar.close_time, reason=reason, **fields))

    for i, bar in enumerate(bars):
        if i and bars[i - 1].close_time != bar.open_time:
            if pending:
                record(bar, "gap_cleared_exhaustion", episode_id=pending["id"])
            ranges.clear()
            gains, losses = [], []
            avg_gain, avg_loss, pending, after, reset_sign = None, None, None, None, 0
            segment = i
        while pointer < len(contexts) and contexts[pointer]["observed_at"] <= bar.close_time:
            context = contexts[pointer]
            pointer += 1
        opened, high, low, close = (
            Decimal(str(p)) for p in (bar.open, bar.high, bar.low, bar.close)
        )
        atr = sum(ranges) / 14 if len(ranges) == 14 else None
        previous = Decimal(str(bars[i - 1].close if i > segment else bar.open))
        ranges.append(max(high - low, abs(high - previous), abs(low - previous)))
        if i == segment:
            continue
        change = close - previous
        gain, loss = max(Decimal(0), change), max(Decimal(0), -change)
        if avg_gain is None:
            gains.append(gain)
            losses.append(loss)
            if len(gains) < 2:
                continue
            avg_gain, avg_loss = sum(gains) / 2, sum(losses) / 2
        else:
            avg_gain, avg_loss = (avg_gain + gain) / 2, (avg_loss + loss) / 2
        rsi = Decimal(50) if avg_gain + avg_loss == 0 else 100 * avg_gain / (avg_gain + avg_loss)
        in_cash = not rule.cash_only or cash_clock(bar.open_time)
        if pending:
            e, sign = pending, pending["sign"]
            if i - e["index"] > 3:
                record(bar, "exhaustion_expired", episode_id=e["id"])
                pending, after, reset_sign = None, bar.close_time, sign
                continue
            if rsi < 30 if sign == 1 else rsi > 70:
                continue
            pending, after, reset_sign = None, bar.close_time, sign
            direction = "long" if sign == 1 else "short"
            aligned = bool(
                context
                and context["slope_direction"] == direction
                and context["observed_at"]
                >= bar.close_time.replace(minute=0, second=0, microsecond=0)
            )
            candle_range = high - low
            location = close - low if sign == 1 else high - close
            reason = (
                "two_sided_recovery_sweep"
                if high - Decimal(str(e["high"])) >= tick and Decimal(str(e["low"])) - low >= tick
                else "outside_cash_source_window"
                if not in_cash
                else "long_only"
                if rule.long_only and sign == -1
                else "missing_completed_h1_slope"
                if rule.h1_slope and not aligned
                else "weak_recovery_body"
                if sign * (close - opened) < max(tick, Decimal(".25") * Decimal(str(e["atr"])))
                else "poor_recovery_location"
                if candle_range <= 0 or location < Decimal(".5") * candle_range
                else None
            )
            if reason:
                record(bar, reason, episode_id=e["id"])
                continue
            leg = bars[e["index"] - 3 : i + 1]
            lo, hi = min(leg, key=lambda b: b.low), max(leg, key=lambda b: b.high)
            identity = stable_id("rsi-exhaustion-v1", rule, e["id"], bar.close_time)
            region = dict(
                id=stable_id("rsi-exhaustion-region-v1", identity),
                low=lo.low,
                high=hi.high,
                first_open=leg[0].open_time,
                known_at=bar.close_time,
            )
            event = dict(
                id=stable_id("rsi-exhaustion-structure-v1", e["id"], bar.close_time),
                kind="completed_rsi_exhaustion_recovery",
                known_at=bar.close_time,
                broken=dict(
                    price=e["high"] if sign == 1 else e["low"], formed_at=e["extreme_formed"]
                ),
                protected=dict(
                    price=lo.low if sign == 1 else hi.high,
                    formed_at=lo.close_time if sign == 1 else hi.close_time,
                ),
            )
            stop = rounded(
                (lo.low if sign == 1 else hi.high) - sign * max(spec.tick_size, 0.25 * e["atr"]),
                spec.tick_size,
                sign == -1,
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
                version="rsi-exhaustion-v1",
                details=dict(
                    source_kind="rsi_exhaustion",
                    rsi_exhaustion={k: v for k, v in e.items() if not k.endswith("index")},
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
                        components=[dict(name="whole_rsi_exhaustion_leg", **region)],
                        original_atr=e["atr"],
                        buffer_atr=0.25,
                    ),
                ),
            )
            setup.details["execution_priority"] = physical_priority(setup, "rsi_exhaustion")
            setups.append(setup)
            record(bar, "completed_exhaustion_recovery", episode_id=e["id"], setup_id=identity)
            continue
        if reset_sign:
            if (reset_sign == 1 and rsi >= 50) or (reset_sign == -1 and rsi <= 50):
                record(bar, "neutral_reset_observed", prior_sign=reset_sign)
                reset_sign = 0
            else:
                continue
        if atr is None or atr <= 0 or not in_cash or (after and bars[i - 3].open_time <= after):
            continue
        sign = 1 if rsi <= 10 else -1 if rsi >= 90 else 0
        if not sign:
            continue
        refs = bars[i - 3 : i]
        extreme = max(refs, key=lambda b: b.high) if sign == 1 else min(refs, key=lambda b: b.low)
        pending = dict(
            id=stable_id("rsi-exhaustion-observation-v1", bar.close_time, sign),
            index=i,
            sign=sign,
            known_at=bar.close_time,
            rsi=float(rsi),
            low=min(b.low for b in refs),
            high=max(b.high for b in refs),
            extreme_formed=extreme.close_time,
            atr=float(atr),
        )
        record(bar, "rsi_exhaustion_observed", episode_id=pending["id"])
    return dict(setups=setups, decisions=decisions)
