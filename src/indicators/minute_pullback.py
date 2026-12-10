"""Observed native minutes and ordinary completed FVG pullback sources."""

import gzip
import hashlib
import json
import math
from collections import deque
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from indicators.domain import Setup, stable_id
from indicators.h1_m5_management import rounded
from indicators.h1_session_continuity import _validate
from indicators.minute_history_validation import prices
from indicators.recent_input_quality import physical_priority


@dataclass(frozen=True, slots=True)
class Minute:
    symbol: str
    open_time: datetime
    open: float
    high: float
    low: float
    close: float
    spread: float

    def __post_init__(self):
        if self.open_time.tzinfo is None or self.open_time.timestamp() % 60:
            raise ValueError("aware minute-aligned clock required")
        prices(dict(open=self.open, high=self.high, low=self.low, close=self.close))
        if not math.isfinite(self.spread) or self.spread < 0:
            raise ValueError("finite nonnegative spread required")

    @property
    def close_time(self):
        return self.open_time + timedelta(minutes=1)


def load_minutes(spec, start, end):
    root = Path("reports/nas100/recent-minute-validation/raw-manifest.json")
    manifest = json.loads(root.read_text())
    minutes, bindings = [], []
    for record in manifest["records"]:
        path = Path(record["file"])
        if hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
            raise ValueError("native input hash mismatch")
        bindings.append(dict(path=str(path), sha256=record["sha256"]))
        if record["timeframe"] != "M1":
            continue
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            raw = json.load(stream)
        if raw["symbol"] != spec.symbol or raw["timeframe"] != "M1":
            raise ValueError("native minute identity mismatch")
        if len(raw["rows"]) != record["count"]:
            raise ValueError("native minute count mismatch")
        for row in raw["rows"]:
            stamp = datetime.fromtimestamp(row["time"], UTC)
            if start <= stamp and stamp + timedelta(minutes=1) <= end:
                minutes.append(
                    Minute(
                        spec.symbol,
                        stamp,
                        row["open"],
                        row["high"],
                        row["low"],
                        row["close"],
                        row["spread"],
                    )
                )
    if any(a.close_time > b.open_time for a, b in zip(minutes, minutes[1:], strict=False)):
        raise ValueError("ordered nonoverlapping native minutes required")
    return minutes, bindings


@dataclass(frozen=True)
class GapRule:
    context: str = "slope"
    long_only: bool = False

    def __post_init__(self):
        if self.context not in ("slope", "none") or type(self.long_only) is not bool:
            raise ValueError("declared context/side required")


def gap_sources(bars, contexts, spec, rule):
    _validate(bars, "M5", spec.symbol)
    clocks = [c["observed_at"] for c in contexts]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique completed contexts required")
    ranges, prior_atrs = deque(maxlen=14), []
    setups, decisions = [], []
    pointer, context, segment = 0, None, 0
    for i, bar in enumerate(bars):
        if i and bars[i - 1].close_time != bar.open_time:
            ranges.clear()
            segment = i
        prior_atrs.append(sum(ranges) / 14 if len(ranges) == 14 else None)
        previous = bars[i - 1].close if i > segment else bar.open
        ranges.append(max(bar.high - bar.low, abs(bar.high - previous), abs(bar.low - previous)))
        while pointer < len(contexts) and contexts[pointer]["observed_at"] <= bar.close_time:
            context = contexts[pointer]
            pointer += 1
        if i - segment < 2:
            continue
        first, middle = bars[i - 2], bars[i - 1]
        long_gap = Decimal(str(bar.low)) - Decimal(str(first.high)) >= Decimal(str(spec.tick_size))
        short_gap = Decimal(str(first.low)) - Decimal(str(bar.high)) >= Decimal(str(spec.tick_size))
        if not long_gap and not short_gap:
            continue
        sign = 1 if long_gap else -1
        direction = "long" if sign == 1 else "short"
        atr = prior_atrs[i - 1]
        physical = stable_id("ordinary-gap-v1", direction, first.close_time, bar.close_time)
        reason = (
            "atr_not_warmed"
            if atr is None
            else "weak_middle_displacement"
            if sign * (middle.close - middle.open) < 0.5 * atr
            else "long_only"
            if rule.long_only and sign == -1
            else "missing_completed_h1_trend"
            if rule.context != "none"
            and not (
                context
                and context["slope_direction"] == direction
                and context["observed_at"]
                >= bar.close_time.replace(minute=0, second=0, microsecond=0)
            )
            else None
        )
        if reason:
            decisions.append(
                dict(known_at=bar.close_time, source_id=physical, allowed=False, reason=reason)
            )
            continue
        gap_low, gap_high = (first.high, bar.low) if sign == 1 else (bar.high, first.low)
        leg = [first, middle, bar]
        low_bar, high_bar = min(leg, key=lambda b: b.low), max(leg, key=lambda b: b.high)
        region = dict(
            id=stable_id("ordinary-gap-region-v1", physical),
            low=low_bar.low,
            high=high_bar.high,
            known_at=bar.close_time,
            first_open=first.open_time,
        )
        event = dict(
            id=physical,
            kind="completed_ordinary_fvg",
            known_at=bar.close_time,
            protected=dict(
                price=region["low"] if sign == 1 else region["high"],
                formed_at=low_bar.close_time if sign == 1 else high_bar.close_time,
            ),
            broken=dict(
                price=region["high"] if sign == 1 else region["low"],
                formed_at=high_bar.close_time if sign == 1 else low_bar.close_time,
            ),
        )
        pullback = rounded((gap_low + gap_high) / 2, spec.tick_size, sign == -1)
        stop = rounded(
            (region["low"] if sign == 1 else region["high"])
            - sign * max(spec.tick_size, 0.25 * atr),
            spec.tick_size,
            sign == -1,
        )
        identity = stable_id("ordinary-gap-pullback-v1", physical, rule)
        s = Setup(
            identity,
            spec.symbol,
            direction,
            bar.close_time,
            pullback,
            stop,
            pullback + 2.25 * (pullback - stop),
            2.25,
            fvg_time=bar.close_time,
            zone_low=gap_low,
            zone_high=gap_high,
            h1_status="aligned" if rule.context != "none" else "not_required",
            version="minute-pullback-v1",
            details=dict(
                source_kind="ordinary_fvg_pullback",
                atr_inversion=atr,
                region_buffer_atr=0.25,
                sweep=None,
                h1_structure=context.copy() if context else {},
                gap_rule=rule,
                pullback_price=pullback,
                m5_structure=event,
                campaign_region=region.copy(),
                campaign_evidence=dict(id=physical, known_at=bar.close_time),
                stop_regions=dict(regional=region),
                regional_evidence=dict(
                    components=[dict(name="complete_fvg_formation_leg", **region)],
                    original_atr=atr,
                    buffer_atr=0.25,
                ),
            ),
        )
        s.details["execution_priority"] = physical_priority(s, "ordinary_fvg_pullback")
        setups.append(s)
        decisions.append(
            dict(
                known_at=bar.close_time,
                source_id=physical,
                setup_id=identity,
                allowed=True,
                reason="completed_ordinary_fvg",
            )
        )
    return dict(setups=setups, decisions=decisions)
