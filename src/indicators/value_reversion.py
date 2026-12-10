"""Causal frozen-value stretch episodes and completed M5 reversal structures."""

import math
from collections import deque
from dataclasses import dataclass
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_m5_capacity import NY
from indicators.h1_m5_management import rounded, target
from indicators.h1_session_continuity import _validate
from indicators.recent_input_quality import physical_priority


@dataclass(frozen=True)
class ValueRule:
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


def cash_clock(clock):
    local = clock.astimezone(NY)
    return local.weekday() < 5 and 570 <= local.hour * 60 + local.minute < 960


def scan(bars, spec, rule):
    _validate(bars, "M5", spec.symbol)
    ranges, closes = deque(maxlen=14), deque(maxlen=20)
    setups, decisions, episode = [], [], None
    segment = 0

    def record(bar, reason, **details):
        decisions.append(dict(known_at=bar.close_time, reason=reason, **details))

    for i, bar in enumerate(bars):
        if i and bars[i - 1].close_time != bar.open_time:
            if episode:
                record(bar, "gap_cleared_episode", episode_id=episode["id"])
            ranges.clear()
            closes.clear()
            segment, episode = i, None
        atr = sum(ranges) / 14 if len(ranges) == 14 else None
        mean = sum(closes) / 20 if len(closes) == 20 else None
        std = math.sqrt(sum((p - mean) ** 2 for p in closes) / 20) if mean is not None else None
        previous = bars[i - 1].close if i > segment else bar.open
        ranges.append(max(bar.high - bar.low, abs(bar.high - previous), abs(bar.low - previous)))
        closes.append(bar.close)
        in_cash = not rule.cash_only or cash_clock(bar.open_time)
        if episode:
            e, sign = episode, episode["sign"]
            if sign * (bar.close - e["mean"]) >= 0:
                record(bar, "episode_value_reset", episode_id=e["id"])
                episode = None
                continue
            if e["used"]:
                continue
            age = i - e["index"]
            if age > 3:
                e["used"] = True
                record(bar, "confirmation_expired", episode_id=e["id"])
                continue
            if sign * ((bar.high if sign == 1 else bar.low) - e["mean"]) >= 0:
                e["used"] = True
                record(bar, "value_touched_before_confirmation", episode_id=e["id"])
                continue
            if not in_cash:
                continue
            prior = bars[i - 1]
            crossed = sign * (
                Decimal(str(bar.close)) - Decimal(str(prior.high if sign == 1 else prior.low))
            ) >= Decimal(str(spec.tick_size))
            if sign * (bar.close - bar.open) < 0.25 * e["atr"] or not crossed:
                continue
            # First completed confirmation consumes the source opportunity even if room fails.
            e["used"] = True
            leg = bars[e["index"] : i + 1]
            lo, hi = min(leg, key=lambda b: b.low), max(leg, key=lambda b: b.high)
            stop = rounded(
                (lo.low if sign == 1 else hi.high) - sign * max(spec.tick_size, 0.25 * e["atr"]),
                spec.tick_size,
                sign == -1,
            )
            tp = target(bar.close, stop, rule.target_r, spec.tick_size, sign)
            if sign * (e["mean"] - tp) < -1e-10:
                record(bar, "insufficient_reference_value_room", episode_id=e["id"])
                continue
            identity = stable_id("value-reversion-v1", rule, e["id"], bar.close_time)
            region = dict(
                id=stable_id("value-reversion-region-v1", identity),
                low=lo.low,
                high=hi.high,
                known_at=bar.close_time,
                first_open=leg[0].open_time,
            )
            event = dict(
                id=stable_id("value-reversion-structure-v1", e["id"], bar.close_time),
                kind="stretch_prior_candle_reversal",
                known_at=bar.close_time,
                broken=dict(
                    price=prior.high if sign == 1 else prior.low, formed_at=prior.close_time
                ),
                protected=dict(
                    price=lo.low if sign == 1 else hi.high,
                    formed_at=lo.close_time if sign == 1 else hi.close_time,
                ),
            )
            evidence = {k: v for k, v in e.items() if k not in ("used", "sign", "index")}
            setup = Setup(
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
                version="value-reversion-v1",
                details=dict(
                    source_kind="value_stretch_reversion",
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
                        components=[dict(name="complete_stretch_reversal_leg", **region)],
                        original_atr=e["atr"],
                        buffer_atr=0.25,
                    ),
                ),
            )
            setup.details["execution_priority"] = physical_priority(
                setup, "value_stretch_reversion"
            )
            setups.append(setup)
            record(bar, "completed_value_reversal", setup_id=identity, episode_id=e["id"])
            continue
        if not in_cash or mean is None or atr is None or std < spec.tick_size:
            continue
        sign = 1 if bar.close <= mean - 2 * std else -1 if bar.close >= mean + 2 * std else 0
        if not sign:
            continue
        if rule.long_only and sign == -1:
            record(bar, "long_only")
            # Still lock this stretch so a repeated high does not create repeated attempts.
        episode = dict(
            id=stable_id("value-stretch-v1", sign, bar.close_time),
            sign=sign,
            index=i,
            known_at=bar.close_time,
            mean=mean,
            std=std,
            atr=atr,
            reference_first_open=bars[i - 20].open_time,
            reference_last_close=bars[i - 1].close_time,
            used=rule.long_only and sign == -1,
        )
        record(bar, "stretch_observed", episode_id=episode["id"])
    return dict(setups=setups, decisions=decisions)
