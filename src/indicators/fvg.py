from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Literal

import pandas as pd

FvgDirection = Literal["bullish", "bearish"]
FvgCase = Literal["fvg_pullback", "ifvg"]
TradeSide = Literal["long", "short"]


@dataclass(frozen=True, slots=True)
class FvgZone:
    direction: FvgDirection
    zone_low: float
    zone_high: float
    created_bar: int
    state: Literal["open", "inverted"] = "open"
    inverted_bar: int | None = None

    @property
    def midpoint(self) -> float:
        return (self.zone_low + self.zone_high) / 2


@dataclass(frozen=True, slots=True)
class TradePlan:
    case: FvgCase
    side: TradeSide
    entry: float
    stop_loss: float
    take_profit: float
    zone_low: float
    zone_high: float
    source_direction: FvgDirection
    bars_after_fvg: int
    risk_reward: float


def average_true_range(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    window: int = 14,
) -> pd.Series:
    """Average true range used only for stop-loss padding."""
    previous_close = close.shift(1)
    true_range = pd.concat(
        [
            high - low,
            (high - previous_close).abs(),
            (low - previous_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    return true_range.rolling(window=window, min_periods=1).mean()


def detect_fvg_from_bars(
    *,
    high_two_bars_ago: float,
    low_two_bars_ago: float,
    current_high: float,
    current_low: float,
    created_bar: int,
) -> FvgZone | None:
    """Detect a three-candle fair value gap from the current candle."""
    if current_low > high_two_bars_ago:
        return FvgZone(
            direction="bullish",
            zone_low=high_two_bars_ago,
            zone_high=current_low,
            created_bar=created_bar,
        )

    if current_high < low_two_bars_ago:
        return FvgZone(
            direction="bearish",
            zone_low=current_high,
            zone_high=low_two_bars_ago,
            created_bar=created_bar,
        )

    return None


def detect_fvg_zones(data: pd.DataFrame) -> pd.DataFrame:
    """Return every raw FVG zone in OHLCV data."""
    rows: list[dict[str, object]] = []
    for index in range(2, len(data)):
        zone = detect_fvg_from_bars(
            high_two_bars_ago=float(data["High"].iloc[index - 2]),
            low_two_bars_ago=float(data["Low"].iloc[index - 2]),
            current_high=float(data["High"].iloc[index]),
            current_low=float(data["Low"].iloc[index]),
            created_bar=index,
        )
        if zone is None:
            continue

        rows.append(
            {
                "created_at": data.index[index],
                "direction": zone.direction,
                "zone_low": zone.zone_low,
                "zone_high": zone.zone_high,
                "midpoint": zone.midpoint,
            }
        )

    return pd.DataFrame(rows)


def maybe_resolve_fvg(
    zone: FvgZone,
    *,
    bar_index: int,
    high: float,
    low: float,
    close: float,
    atr: float,
    risk_reward: float,
    stop_buffer_atr: float,
) -> tuple[TradePlan | None, FvgZone | None]:
    """Resolve an active FVG as a pullback setup, IFVG setup, or keep waiting."""
    if zone.state == "open":
        if _is_invalidated(zone, close):
            return None, replace(zone, state="inverted", inverted_bar=bar_index)

        if _is_fvg_pullback(zone, high=high, low=low, close=close):
            side: TradeSide = "long" if zone.direction == "bullish" else "short"
            return _build_trade_plan(
                case="fvg_pullback",
                side=side,
                entry=close,
                zone=zone,
                bar_index=bar_index,
                atr=atr,
                risk_reward=risk_reward,
                stop_buffer_atr=stop_buffer_atr,
            ), None

        return None, zone

    if _is_ifvg_pullback(zone, high=high, low=low, close=close):
        side = "short" if zone.direction == "bullish" else "long"
        return _build_trade_plan(
            case="ifvg",
            side=side,
            entry=close,
            zone=zone,
            bar_index=bar_index,
            atr=atr,
            risk_reward=risk_reward,
            stop_buffer_atr=stop_buffer_atr,
        ), None

    return None, zone


def build_fvg_trade_setups(
    data: pd.DataFrame,
    *,
    risk_reward: float = 2.0,
    atr_window: int = 14,
    stop_buffer_atr: float = 0.1,
    max_wait_bars: int = 30,
) -> pd.DataFrame:
    """Scan OHLCV data and return FVG pullback/IFVG trade plans."""
    atr = average_true_range(data["High"], data["Low"], data["Close"], atr_window)
    active_zone: FvgZone | None = None
    rows: list[dict[str, object]] = []

    for index in range(len(data)):
        if active_zone is not None and index > active_zone.created_bar:
            if index - active_zone.created_bar > max_wait_bars:
                active_zone = None
            else:
                source_zone = active_zone
                plan, active_zone = maybe_resolve_fvg(
                    source_zone,
                    bar_index=index,
                    high=float(data["High"].iloc[index]),
                    low=float(data["Low"].iloc[index]),
                    close=float(data["Close"].iloc[index]),
                    atr=float(atr.iloc[index]),
                    risk_reward=risk_reward,
                    stop_buffer_atr=stop_buffer_atr,
                )
                if plan is not None:
                    rows.append(
                        {
                            "created_at": data.index[source_zone.created_bar],
                            "signal_at": data.index[index],
                            "case": plan.case,
                            "side": plan.side,
                            "entry": plan.entry,
                            "stop_loss": plan.stop_loss,
                            "take_profit": plan.take_profit,
                            "zone_low": plan.zone_low,
                            "zone_high": plan.zone_high,
                            "source_direction": plan.source_direction,
                            "bars_after_fvg": plan.bars_after_fvg,
                            "inverted_at": (
                                data.index[source_zone.inverted_bar]
                                if source_zone.inverted_bar is not None
                                else pd.NaT
                            ),
                            "risk_reward": plan.risk_reward,
                        }
                    )

        if active_zone is None and index >= 2:
            active_zone = detect_fvg_from_bars(
                high_two_bars_ago=float(data["High"].iloc[index - 2]),
                low_two_bars_ago=float(data["Low"].iloc[index - 2]),
                current_high=float(data["High"].iloc[index]),
                current_low=float(data["Low"].iloc[index]),
                created_bar=index,
            )

    return pd.DataFrame(rows)


def _build_trade_plan(
    *,
    case: FvgCase,
    side: TradeSide,
    entry: float,
    zone: FvgZone,
    bar_index: int,
    atr: float,
    risk_reward: float,
    stop_buffer_atr: float,
) -> TradePlan | None:
    zone_height = zone.zone_high - zone.zone_low
    buffer = max(atr * stop_buffer_atr, zone_height * 0.05)

    if side == "long":
        stop_loss = zone.zone_low - buffer
        risk = entry - stop_loss
        if risk <= 0:
            return None
        take_profit = entry + (risk * risk_reward)
    else:
        stop_loss = zone.zone_high + buffer
        risk = stop_loss - entry
        if risk <= 0:
            return None
        take_profit = entry - (risk * risk_reward)

    return TradePlan(
        case=case,
        side=side,
        entry=entry,
        stop_loss=stop_loss,
        take_profit=take_profit,
        zone_low=zone.zone_low,
        zone_high=zone.zone_high,
        source_direction=zone.direction,
        bars_after_fvg=bar_index - zone.created_bar,
        risk_reward=risk_reward,
    )


def _is_invalidated(zone: FvgZone, close: float) -> bool:
    if zone.direction == "bullish":
        return close < zone.zone_low
    return close > zone.zone_high


def _is_fvg_pullback(zone: FvgZone, *, high: float, low: float, close: float) -> bool:
    if zone.direction == "bullish":
        return low <= zone.zone_high and close > zone.zone_low
    return high >= zone.zone_low and close < zone.zone_high


def _is_ifvg_pullback(zone: FvgZone, *, high: float, low: float, close: float) -> bool:
    if zone.direction == "bullish":
        return high >= zone.zone_low and close < zone.zone_high
    return low <= zone.zone_high and close > zone.zone_low
