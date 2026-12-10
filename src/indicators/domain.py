"""Versioned, serializable research domain objects."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass, field, is_dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

MINUTES = {"M5": 5, "H1": 60}


def utc(value: Any) -> datetime:
    import pandas as pd

    stamp = pd.Timestamp(value)
    if stamp.tzinfo is None:
        raise ValueError("timestamp must include a timezone")
    return stamp.to_pydatetime().astimezone(UTC)


@dataclass(frozen=True, slots=True)
class Candle:
    symbol: str
    timeframe: str
    open_time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float = 0
    spread: float | None = None

    def __post_init__(self):
        object.__setattr__(self, "open_time", utc(self.open_time))
        if self.timeframe not in MINUTES:
            raise ValueError("only M5/H1 are supported")
        prices = (self.open, self.high, self.low, self.close)
        if not all(math.isfinite(p) and p > 0 for p in prices):
            raise ValueError("invalid OHLC: prices must be finite and positive")
        if self.high < max(self.open, self.close, self.low) or self.low > min(prices):
            raise ValueError("invalid OHLC geometry")
        if not math.isfinite(self.volume) or self.volume < 0:
            raise ValueError("invalid volume")
        if self.spread is not None and (not math.isfinite(self.spread) or self.spread < 0):
            raise ValueError("invalid spread")

    @property
    def close_time(self):
        return self.open_time + timedelta(minutes=MINUTES[self.timeframe])


@dataclass(frozen=True, slots=True)
class SymbolSpec:
    symbol: str = "NAS100"
    tick_size: float = 0.1
    tick_value: float | None = None
    point: float | None = None
    digits: int | None = None
    volume_min: float | None = None
    volume_max: float | None = None
    volume_step: float | None = None
    profit_currency: str | None = None
    account_currency: str | None = None
    server: str | None = None
    economics_verified: bool = False
    tick_value_loss: float | None = None
    tick_value_profit: float | None = None

    def __post_init__(self):
        if not math.isfinite(self.tick_size) or self.tick_size <= 0:
            raise ValueError("tick_size must be positive")

    @property
    def money_per_point(self):
        if not self.economics_verified or not self.account_currency:
            return None
        loss = self.tick_value_loss or self.tick_value
        profit = self.tick_value_profit or self.tick_value
        # Asymmetric tick economics need explicit per-side conversion; use R-only.
        if not loss or not profit or not math.isclose(loss, profit, rel_tol=1e-6):
            return None
        if loss <= 0 or not math.isfinite(loss):
            return None
        if not all(
            v is not None and v > 0 for v in (self.volume_min, self.volume_max, self.volume_step)
        ):
            return None
        return loss / self.tick_size


@dataclass(frozen=True, slots=True)
class StrategyConfig:
    version: str = "nas100-sweep-mss-ifvg-v1"
    threshold: int = 70
    pivot_window: int = 2
    lookback: int = 72
    mss_expiry: int = 12
    sequence_expiry: int = 30
    zone_expiry: int = 30
    atr_window: int = 14
    h1_warmup: int = 100
    ema_window: int = 50
    day_timezone: str = "UTC"
    day_rollover_hour: int = 0
    smt_enabled: bool = True
    risk_fraction: float = 0.01
    initial_equity: float = 10000

    def __post_init__(self):
        if not 0 <= self.threshold <= 100 or not 0 < self.risk_fraction < 1:
            raise ValueError("invalid threshold/risk fraction")
        if not 0 <= self.day_rollover_hour < 24:
            raise ValueError("invalid rollover")
        if (
            min(
                self.pivot_window,
                self.lookback,
                self.mss_expiry,
                self.sequence_expiry,
                self.zone_expiry,
                self.atr_window,
                self.h1_warmup,
                self.ema_window,
            )
            < 1
        ):
            raise ValueError("windows must be positive")


@dataclass(frozen=True, slots=True)
class Level:
    level_id: str
    side: str
    price: float
    source: str
    pivot_time: datetime
    confirmed_at: datetime
    bar_index: int
    anchor: str | None = None


@dataclass(frozen=True, slots=True)
class Setup:
    setup_id: str
    symbol: str
    direction: str
    inversion_time: datetime
    entry: float
    stop_loss: float
    take_profit: float
    actual_rr: float
    sweep_time: datetime | None = None
    mss_time: datetime | None = None
    fvg_time: datetime | None = None
    zone_low: float | None = None
    zone_high: float | None = None
    score: dict = field(default_factory=dict)
    total: int | None = None
    tier: str | None = None
    eligible: bool = True
    level_sources: tuple[str, ...] = ()
    smt_status: str = "not_applicable"
    h1_status: str = "not_applicable"
    sessions: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
    quality: str = "valid"
    version: str = "nas100-sweep-mss-ifvg-v1"
    config: dict = field(default_factory=dict)
    details: dict = field(default_factory=dict)


def stable_id(*parts):
    return hashlib.sha256("|".join(str(p) for p in parts).encode()).hexdigest()[:24]


def json_safe(value):
    if is_dataclass(value):
        value = asdict(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, dict):
        result, reasons = {}, {}
        for key, item in value.items():
            if isinstance(item, float) and not math.isfinite(item):
                result[str(key)] = None
                reasons[str(key)] = "undefined or nonfinite metric"
            else:
                result[str(key)] = json_safe(item)
        if reasons:
            result["nonfinite_reasons"] = reasons
        return result
    if isinstance(value, (tuple, list)):
        return [json_safe(item) for item in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def canonical_json(value):
    return json.dumps(json_safe(value), ensure_ascii=False, sort_keys=True, allow_nan=False)
