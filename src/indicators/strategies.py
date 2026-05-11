from __future__ import annotations

import math
from datetime import date, time

import pandas as pd
from backtesting import Strategy

from indicators.fvg import (
    FvgZone,
    TradePlan,
    average_true_range,
    detect_fvg_from_bars,
    higher_timeframe_bias,
    maybe_resolve_fvg,
    recent_liquidity_target,
    recent_support_resistance,
)


def calculate_position_size(
    *,
    equity: float,
    entry: float,
    stop_loss: float,
    risk_per_trade: float,
    max_position_value_pct: float = 1.0,
) -> int:
    """Return whole units sized so stop-loss risk is no more than the target risk."""
    risk_per_unit = abs(entry - stop_loss)
    if equity <= 0 or entry <= 0 or risk_per_unit <= 0 or risk_per_trade <= 0:
        return 0

    risk_budget = equity * risk_per_trade
    risk_sized_units = math.floor(risk_budget / risk_per_unit)
    value_cap_units = math.floor((equity * max_position_value_pct) / entry)
    return max(0, min(risk_sized_units, value_cap_units))


def is_ny_session(timestamp, *, start: str = "09:30", end: str = "11:00") -> bool:
    """Check if timestamp is within the configured New York session."""
    ts = pd.Timestamp(timestamp)
    if ts.tzinfo is None:
        ts = ts.tz_localize("UTC")
    ny_time = ts.tz_convert("America/New_York").time()
    start_time = _parse_session_time(start)
    end_time = _parse_session_time(end)
    if start_time <= end_time:
        return start_time <= ny_time < end_time
    return ny_time >= start_time or ny_time < end_time


def is_friday_flat_time(timestamp, *, flat_time: str = "15:55") -> bool:
    """Return True once New York time reaches the Friday flat cutoff."""
    ts = pd.Timestamp(timestamp)
    if ts.tzinfo is None:
        ts = ts.tz_localize("UTC")
    ny_ts = ts.tz_convert("America/New_York")
    return ny_ts.dayofweek == 4 and ny_ts.time() >= _parse_session_time(flat_time)


def _parse_session_time(value: str) -> time:
    hour_text, minute_text = value.split(":", maxsplit=1)
    return time(int(hour_text), int(minute_text))


class FvgPullbackIfvgStrategy(Strategy):
    """Day-trading IFVG strategy with H1 bias, NY session, and fixed risk."""

    risk_reward = 2.0
    risk_per_trade = 0.01
    max_trades_per_day = 2
    max_position_value_pct = 1.0
    atr_window = 14
    stop_buffer_atr = 0.1
    max_wait_bars = 30
    bias_timeframe = "1h"
    bias_ema_window = 50
    structure_lookback_bars = 72
    swing_window = 2
    min_structure_rr = 1.2
    session_start = "09:30"
    session_end = "11:00"
    use_bias = True
    close_on_friday = True
    friday_flat_time = "15:55"

    def init(self) -> None:
        self.active_zone: FvgZone | None = None
        self.current_trade_day: date | None = None
        self.trades_today = 0
        self.h1_bias = self.I(
            higher_timeframe_bias,
            self.data.Open.s,
            self.data.High.s,
            self.data.Low.s,
            self.data.Close.s,
            timeframe=self.bias_timeframe,
            ema_window=self.bias_ema_window,
            name="H1 Bias",
        )
        self.atr = self.I(
            average_true_range,
            self.data.High.s,
            self.data.Low.s,
            self.data.Close.s,
            self.atr_window,
            name="ATR",
        )

    def next(self) -> None:
        bar_index = len(self.data) - 1
        self._reset_daily_counter_if_needed()

        if bool(self.close_on_friday) and is_friday_flat_time(
            self.data.index[-1],
            flat_time=str(self.friday_flat_time),
        ):
            if self.position:
                self.position.close()
            self.active_zone = None
            return

        if self.position:
            self.active_zone = None
            return

        self._resolve_active_zone(bar_index)

        if self.active_zone is None:
            self.active_zone = self._detect_current_fvg(bar_index)

    def _resolve_active_zone(self, bar_index: int) -> None:
        if self.active_zone is None or bar_index <= self.active_zone.created_bar:
            return

        if bar_index - self.active_zone.created_bar > self.max_wait_bars:
            self.active_zone = None
            return

        side = "short" if self.active_zone.direction == "bullish" else "long"
        support, resistance = recent_support_resistance(
            self.data.High.s,
            self.data.Low.s,
            end_index=bar_index,
            lookback_bars=int(self.structure_lookback_bars),
            swing_window=int(self.swing_window),
        )
        liquidity_target = recent_liquidity_target(
            self.data.High.s,
            self.data.Low.s,
            end_index=bar_index,
            side=side,
            entry=float(self.data.Close[-1]),
            lookback_bars=int(self.structure_lookback_bars),
            swing_window=int(self.swing_window),
        )
        plan, self.active_zone = maybe_resolve_fvg(
            self.active_zone,
            bar_index=bar_index,
            high=float(self.data.High[-1]),
            low=float(self.data.Low[-1]),
            close=float(self.data.Close[-1]),
            atr=float(self.atr[-1]),
            risk_reward=float(self.risk_reward),
            stop_buffer_atr=float(self.stop_buffer_atr),
            bias=int(self.h1_bias[-1]) if bool(self.use_bias) else 0,
            support_level=support,
            resistance_level=resistance,
            liquidity_target=liquidity_target,
            min_structure_rr=float(self.min_structure_rr),
        )
        if plan is None:
            return

        if self.trades_today >= int(self.max_trades_per_day):
            return

        if not is_ny_session(
            self.data.index[-1],
            start=str(self.session_start),
            end=str(self.session_end),
        ):
            return

        self._place_trade(plan)

    def _place_trade(self, plan: TradePlan) -> None:
        risk_per_unit = abs(plan.entry - plan.stop_loss)
        if risk_per_unit <= 0:
            return

        size = calculate_position_size(
            equity=float(self.equity),
            entry=plan.entry,
            stop_loss=plan.stop_loss,
            risk_per_trade=float(self.risk_per_trade),
            max_position_value_pct=float(self.max_position_value_pct),
        )
        if size <= 0:
            return

        tag = f"{plan.case}:{plan.side}"
        if plan.side == "long":
            self.buy(size=size, sl=plan.stop_loss, tp=plan.take_profit, tag=tag)
        else:
            self.sell(size=size, sl=plan.stop_loss, tp=plan.take_profit, tag=tag)
        self.trades_today += 1

    def _reset_daily_counter_if_needed(self) -> None:
        current_day = self.data.index[-1].date()
        if current_day != self.current_trade_day:
            self.current_trade_day = current_day
            self.trades_today = 0

    def _detect_current_fvg(self, bar_index: int) -> FvgZone | None:
        if bar_index < 2:
            return None

        return detect_fvg_from_bars(
            high_two_bars_ago=float(self.data.High[-3]),
            low_two_bars_ago=float(self.data.Low[-3]),
            current_high=float(self.data.High[-1]),
            current_low=float(self.data.Low[-1]),
            created_bar=bar_index,
        )
