"""Known volatility-boundary sweeps with early closed-candle wick rejection."""

from collections import deque
from dataclasses import dataclass
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_m5_management import rounded, target
from indicators.h1_session_continuity import _validate
from indicators.recent_input_quality import physical_priority
from indicators.value_reversion import cash_clock


@dataclass(frozen=True)
class RejectionRule:
    target_r: float = 1.5
    cash_only: bool = False
    long_only: bool = False

    def __post_init__(self):
        if (
            self.target_r not in (1.5, 2.25)
            or type(self.cash_only) is not bool
            or type(self.long_only) is not bool
        ):
            raise ValueError("declared target/session/side required")


def scan(bars, spec, rule):
    _validate(bars, "M5", spec.symbol)
    ranges, closes = deque(maxlen=14), deque(maxlen=20)
    setups, decisions, episode = [], [], None
    segment = 0
    tick = Decimal(str(spec.tick_size))

    def record(bar, reason, **details):
        decisions.append(dict(known_at=bar.close_time, reason=reason, **details))

    def consume(e, i, bar, reason, **details):
        e["used"], e["last_attempt"] = True, bar.close_time
        record(bar, reason, episode_id=e["id"], **details)

    for i, bar in enumerate(bars):
        if i and bars[i - 1].close_time != bar.open_time:
            if episode:
                record(bar, "gap_cleared_episode", episode_id=episode["id"])
            ranges.clear()
            closes.clear()
            segment, episode = i, None
        mean = sum(closes) / 20 if len(closes) == 20 else None
        atr = sum(ranges) / 14 if len(ranges) == 14 else None
        opened, high, low, close = (
            Decimal(str(p)) for p in (bar.open, bar.high, bar.low, bar.close)
        )
        prior = Decimal(str(bars[i - 1].close if i > segment else bar.open))
        ranges.append(max(high - low, abs(high - prior), abs(low - prior)))
        closes.append(close)
        in_cash = not rule.cash_only or cash_clock(bar.open_time)
        if episode and i > episode["index"]:
            e, sign = episode, episode["sign"]
            if sign * (close - Decimal(str(e["mean"]))) >= 0:
                record(bar, "episode_value_reset", episode_id=e["id"])
                episode = None
                continue
            if (
                i - e["index"] >= 20
                and mean is not None
                and bars[i - 20].open_time > e["last_attempt"]
                and sign * (close - mean) >= 0
            ):
                record(
                    bar,
                    "new_value_reference_reset",
                    episode_id=e["id"],
                    reference_first_open=bars[i - 20].open_time,
                    last_attempt=e["last_attempt"],
                    new_mean=float(mean),
                )
                episode = None
                continue
            if e["used"]:
                continue
            if i - e["index"] > 2:
                consume(e, i, bar, "confirmation_expired")
                continue
        if episode is None:
            if not in_cash or mean is None or atr is None:
                continue
            lower = Decimal(str(rounded(mean - 2 * atr, spec.tick_size, False)))
            upper = Decimal(str(rounded(mean + 2 * atr, spec.tick_size, True)))
            hit_long, hit_short = lower - low >= tick, high - upper >= tick
            if not hit_long and not hit_short:
                continue
            ambiguous = hit_long and hit_short
            sign = (1 if close <= mean else -1) if ambiguous else 1 if hit_long else -1
            boundary = lower if sign == 1 else upper
            episode = dict(
                id=stable_id("value-boundary-episode-v1", bar.close_time, sign),
                sign=sign,
                index=i,
                known_at=bar.close_time,
                mean=float(mean),
                atr=float(atr),
                boundary=float(boundary),
                reference_first_open=bars[i - 20].open_time,
                reference_last_close=bars[i - 1].close_time,
                last_attempt=bar.close_time,
                used=False,
            )
            record(bar, "boundary_sweep_observed", episode_id=episode["id"])
            if ambiguous:
                consume(episode, i, bar, "two_sided_boundary_sweep")
                continue
            if rule.long_only and sign == -1:
                consume(episode, i, bar, "long_only")
                continue
        e, sign = episode, episode["sign"]
        if sign * ((high if sign == 1 else low) - Decimal(str(e["mean"]))) >= 0:
            consume(e, i, bar, "value_touched_before_confirmation")
            continue
        if not in_cash:
            continue
        body = sign * (close - opened)
        wick = (min(opened, close) - low) if sign == 1 else (high - max(opened, close))
        candle_range = high - low
        location = close - low if sign == 1 else high - close
        reclaim = sign * (close - Decimal(str(e["boundary"])))
        if (
            body < max(tick, Decimal("0.1") * Decimal(str(e["atr"])))
            or wick < 2 * body
            or candle_range <= 0
            or location < Decimal("0.75") * candle_range
            or reclaim < tick
        ):
            continue
        leg = bars[e["index"] : i + 1]
        lo, hi = min(leg, key=lambda b: b.low), max(leg, key=lambda b: b.high)
        stop = rounded(
            (lo.low if sign == 1 else hi.high) - sign * max(spec.tick_size, 0.25 * e["atr"]),
            spec.tick_size,
            sign == -1,
        )
        tp = target(bar.close, stop, rule.target_r, spec.tick_size, sign)
        if sign * (e["mean"] - tp) < -1e-10:
            consume(e, i, bar, "insufficient_reference_value_room")
            continue
        identity = stable_id("value-rejection-v1", rule, e["id"], bar.close_time)
        region = dict(
            id=stable_id("value-rejection-region-v1", identity),
            low=lo.low,
            high=hi.high,
            known_at=bar.close_time,
            first_open=leg[0].open_time,
        )
        event = dict(
            id=stable_id("value-rejection-structure-v1", e["id"], bar.close_time),
            kind="completed_value_boundary_wick_rejection",
            known_at=bar.close_time,
            broken=dict(
                price=hi.high if sign == 1 else lo.low,
                formed_at=hi.close_time if sign == 1 else lo.close_time,
            ),
            protected=dict(
                price=lo.low if sign == 1 else hi.high,
                formed_at=lo.close_time if sign == 1 else hi.close_time,
            ),
        )
        evidence = {k: v for k, v in e.items() if k not in ("index", "sign", "used")}
        evidence["last_attempt"] = bar.close_time
        s = Setup(
            identity,
            spec.symbol,
            "long" if sign == 1 else "short",
            bar.close_time,
            bar.close,
            stop,
            tp,
            rule.target_r,
            mss_time=bar.close_time,
            zone_low=region["low"],
            zone_high=region["high"],
            h1_status="not_required",
            version="value-rejection-v1",
            details=dict(
                source_kind="value_boundary_rejection",
                value_stretch=evidence,
                value_rule=rule,
                atr_inversion=e["atr"],
                region_buffer_atr=0.25,
                target_r=rule.target_r,
                sweep=None,
                h1_structure={},
                campaign_evidence=dict(id=e["id"], known_at=e["known_at"]),
                campaign_region=region.copy(),
                m5_structure=event,
                stop_regions=dict(regional=region),
                regional_evidence=dict(
                    components=[dict(name="complete_boundary_sweep_rejection_leg", **region)],
                    original_atr=e["atr"],
                    buffer_atr=0.25,
                ),
            ),
        )
        s.details["execution_priority"] = physical_priority(s, "value_boundary_rejection")
        setups.append(s)
        consume(e, i, bar, "completed_value_rejection", setup_id=identity)
    return dict(setups=setups, decisions=decisions)
