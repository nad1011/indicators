from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Literal

import pandas as pd

FvgDirection = Literal["bullish", "bearish"]
FvgCase = Literal["ifvg"]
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


def higher_timeframe_bias(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    *,
    timeframe: str = "1h",
    ema_window: int = 50,
) -> pd.Series:
    """Return higher-timeframe trend bias aligned to the source bars.

    The output is `1` for bullish bias, `-1` for bearish bias, and `0` for neutral.
    """
    frame = pd.DataFrame({"Open": open_, "High": high, "Low": low, "Close": close})
    frame.index = pd.to_datetime(frame.index)

    higher_timeframe = frame.resample(timeframe, label="right", closed="right").agg(
        {
            "Open": "first",
            "High": "max",
            "Low": "min",
            "Close": "last",
        }
    )

    if higher_timeframe.empty:
        return pd.Series(dtype="int8", index=frame.index)

    ema = higher_timeframe["Close"].ewm(span=ema_window, adjust=False, min_periods=1).mean()
    bias = pd.Series(0, index=higher_timeframe.index, dtype="int8")
    bias[
        (higher_timeframe["Close"] >= ema) & (higher_timeframe["Close"] > higher_timeframe["Open"])
    ] = 1
    bias[
        (higher_timeframe["Close"] <= ema) & (higher_timeframe["Close"] < higher_timeframe["Open"])
    ] = -1

    aligned = bias.reindex(frame.index, method="ffill").fillna(0).astype("int8")
    aligned.name = "h1_bias"
    return aligned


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
    bias: int = 0,
    support_level: float | None = None,
    resistance_level: float | None = None,
    liquidity_target: float | None = None,
    min_structure_rr: float = 1.2,
) -> tuple[TradePlan | None, FvgZone | None]:
    """Resolve an active FVG into an IFVG setup on the inversion candle close."""
    if zone.state == "open":
        if not _is_invalidated(zone, close):
            return None, zone

        inverted_zone = replace(zone, state="inverted", inverted_bar=bar_index)
        side = _ifvg_side(inverted_zone)
        plan = _build_trade_plan(
            case="ifvg",
            side=side,
            entry=close,
            zone=inverted_zone,
            bar_index=bar_index,
            atr=atr,
            risk_reward=risk_reward,
            stop_buffer_atr=stop_buffer_atr,
            support_level=support_level,
            resistance_level=resistance_level,
            liquidity_target=liquidity_target,
            min_structure_rr=min_structure_rr,
        )
        if plan is None or not _bias_allows_side(side, bias):
            return None, None
        return plan, None

    return None, None


def build_fvg_trade_setups(
    data: pd.DataFrame,
    *,
    risk_reward: float = 2.0,
    atr_window: int = 14,
    stop_buffer_atr: float = 0.1,
    max_wait_bars: int = 30,
    structure_lookback_bars: int = 72,
    swing_window: int = 2,
    min_structure_rr: float = 1.2,
    use_bias: bool = True,
) -> pd.DataFrame:
    """Scan OHLCV data and return IFVG trade plans."""
    atr = average_true_range(data["High"], data["Low"], data["Close"], atr_window)
    bias = higher_timeframe_bias(data["Open"], data["High"], data["Low"], data["Close"])
    active_zone: FvgZone | None = None
    rows: list[dict[str, object]] = []

    for index in range(len(data)):
        if active_zone is not None and index > active_zone.created_bar:
            if index - active_zone.created_bar > max_wait_bars:
                active_zone = None
            else:
                source_zone = active_zone
                side = _ifvg_side(source_zone)
                support, resistance = recent_support_resistance(
                    data["High"],
                    data["Low"],
                    end_index=index,
                    lookback_bars=structure_lookback_bars,
                    swing_window=swing_window,
                )
                liquidity_target = recent_liquidity_target(
                    data["High"],
                    data["Low"],
                    end_index=index,
                    side=side,
                    entry=float(data["Close"].iloc[index]),
                    lookback_bars=structure_lookback_bars,
                    swing_window=swing_window,
                )
                plan, active_zone = maybe_resolve_fvg(
                    source_zone,
                    bar_index=index,
                    high=float(data["High"].iloc[index]),
                    low=float(data["Low"].iloc[index]),
                    close=float(data["Close"].iloc[index]),
                    atr=float(atr.iloc[index]),
                    risk_reward=risk_reward,
                    stop_buffer_atr=stop_buffer_atr,
                    bias=int(bias.iloc[index]) if use_bias else 0,
                    support_level=support,
                    resistance_level=resistance,
                    liquidity_target=liquidity_target,
                    min_structure_rr=min_structure_rr,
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
                            "inverted_at": data.index[
                                source_zone.inverted_bar
                                if source_zone.inverted_bar is not None
                                else index
                            ],
                            "risk_reward": plan.risk_reward,
                            "h1_bias": int(bias.iloc[index]),
                            "support_level": support,
                            "resistance_level": resistance,
                            "liquidity_target": liquidity_target,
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
    support_level: float | None = None,
    resistance_level: float | None = None,
    liquidity_target: float | None = None,
    min_structure_rr: float = 1.2,
) -> TradePlan | None:
    zone_height = zone.zone_high - zone.zone_low
    buffer = max(atr * stop_buffer_atr, zone_height * 0.05)

    if side == "long":
        stop_base = min(_valid_levels(zone.zone_low, support_level))
        stop_loss = stop_base - buffer
        risk = entry - stop_loss
        if risk <= 0:
            return None
        fixed_target = entry + (risk * risk_reward)
        take_profit = _structure_or_fixed_target(
            side=side,
            entry=entry,
            risk=risk,
            fixed_target=fixed_target,
            liquidity_target=liquidity_target,
            min_structure_rr=min_structure_rr,
        )
    else:
        stop_base = max(_valid_levels(zone.zone_high, resistance_level))
        stop_loss = stop_base + buffer
        risk = stop_loss - entry
        if risk <= 0:
            return None
        fixed_target = entry - (risk * risk_reward)
        take_profit = _structure_or_fixed_target(
            side=side,
            entry=entry,
            risk=risk,
            fixed_target=fixed_target,
            liquidity_target=liquidity_target,
            min_structure_rr=min_structure_rr,
        )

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


def recent_support_resistance(
    high: pd.Series,
    low: pd.Series,
    *,
    end_index: int,
    lookback_bars: int = 72,
    swing_window: int = 2,
) -> tuple[float | None, float | None]:
    """Return latest confirmed swing support/resistance before `end_index`.

    This uses only bars available at `end_index`, so it is safe for backtesting.
    """
    start = max(0, end_index - lookback_bars)
    last_support: float | None = None
    last_resistance: float | None = None

    for pivot in range(start + swing_window, end_index - swing_window + 1):
        left = pivot - swing_window
        right = pivot + swing_window + 1
        pivot_low = float(low.iloc[pivot])
        pivot_high = float(high.iloc[pivot])

        if pivot_low <= float(low.iloc[left:right].min()):
            last_support = pivot_low
        if pivot_high >= float(high.iloc[left:right].max()):
            last_resistance = pivot_high

    return last_support, last_resistance


def recent_liquidity_target(
    high: pd.Series,
    low: pd.Series,
    *,
    end_index: int,
    side: TradeSide,
    entry: float,
    lookback_bars: int = 72,
    swing_window: int = 2,
) -> float | None:
    """Return nearest opposing swing liquidity beyond entry."""
    start = max(0, end_index - lookback_bars)
    targets: list[float] = []

    for pivot in range(start + swing_window, end_index - swing_window + 1):
        left = pivot - swing_window
        right = pivot + swing_window + 1
        if side == "long":
            pivot_high = float(high.iloc[pivot])
            if pivot_high > entry and pivot_high >= float(high.iloc[left:right].max()):
                targets.append(pivot_high)
        else:
            pivot_low = float(low.iloc[pivot])
            if pivot_low < entry and pivot_low <= float(low.iloc[left:right].min()):
                targets.append(pivot_low)

    if not targets:
        return None
    return min(targets) if side == "long" else max(targets)


def _ifvg_side(zone: FvgZone) -> TradeSide:
    return "short" if zone.direction == "bullish" else "long"


def _valid_levels(*levels: float | None) -> list[float]:
    return [level for level in levels if level is not None and pd.notna(level)]


def _structure_or_fixed_target(
    *,
    side: TradeSide,
    entry: float,
    risk: float,
    fixed_target: float,
    liquidity_target: float | None,
    min_structure_rr: float,
) -> float:
    if liquidity_target is None or pd.isna(liquidity_target):
        return fixed_target

    if side == "long":
        reward = liquidity_target - entry
    else:
        reward = entry - liquidity_target

    if reward / risk >= min_structure_rr:
        return liquidity_target
    return fixed_target


def _bias_allows_side(side: TradeSide, bias: int) -> bool:
    """Check if trade side is allowed by the current bias.

    - If bias > 0 (bullish), only long trades allowed
    - If bias < 0 (bearish), only short trades allowed
    - If bias == 0 (neutral), all trades allowed
    """
    if bias > 0:
        return side == "long"
    if bias < 0:
        return side == "short"
    return True
