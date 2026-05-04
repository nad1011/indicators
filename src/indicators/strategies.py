from __future__ import annotations

import math
from datetime import date

from backtesting import Strategy

from indicators.fvg import (
    FvgZone,
    TradePlan,
    average_true_range,
    detect_fvg_from_bars,
    maybe_resolve_fvg,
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


def should_move_stop_to_breakeven(
    *,
    is_long: bool,
    high: float,
    low: float,
    entry: float,
    initial_risk: float,
    breakeven_r: float,
) -> bool:
    if initial_risk <= 0 or breakeven_r <= 0:
        return False

    if is_long:
        return high >= entry + (initial_risk * breakeven_r)
    return low <= entry - (initial_risk * breakeven_r)


class FvgPullbackIfvgStrategy(Strategy):
    """Day-trading FVG strategy with fixed risk, BE management, and trade caps."""

    risk_reward = 2.0
    risk_per_trade = 0.01
    breakeven_r = 1.3
    max_trades_per_day = 2
    max_position_value_pct = 1.0
    atr_window = 14
    stop_buffer_atr = 0.1
    max_wait_bars = 30

    def init(self) -> None:
        self.active_zone: FvgZone | None = None
        self.current_trade_day: date | None = None
        self.trades_today = 0
        self.initial_risk_by_trade_id: dict[int, float] = {}
        self.breakeven_trade_ids: set[int] = set()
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
        self._manage_open_trades()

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

        plan, self.active_zone = maybe_resolve_fvg(
            self.active_zone,
            bar_index=bar_index,
            high=float(self.data.High[-1]),
            low=float(self.data.Low[-1]),
            close=float(self.data.Close[-1]),
            atr=float(self.atr[-1]),
            risk_reward=float(self.risk_reward),
            stop_buffer_atr=float(self.stop_buffer_atr),
        )
        if plan is None:
            return

        if self.trades_today >= int(self.max_trades_per_day):
            return

        self._place_trade(plan)

    def _place_trade(self, plan: TradePlan) -> None:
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

    def _manage_open_trades(self) -> None:
        active_trade_ids = {id(trade) for trade in self.trades}
        self.initial_risk_by_trade_id = {
            trade_id: risk
            for trade_id, risk in self.initial_risk_by_trade_id.items()
            if trade_id in active_trade_ids
        }
        self.breakeven_trade_ids.intersection_update(active_trade_ids)

        high = float(self.data.High[-1])
        low = float(self.data.Low[-1])
        for trade in self.trades:
            trade_id = id(trade)
            if trade_id not in self.initial_risk_by_trade_id:
                if trade.sl is None:
                    continue
                self.initial_risk_by_trade_id[trade_id] = abs(trade.entry_price - trade.sl)

            if trade_id in self.breakeven_trade_ids:
                continue

            initial_risk = self.initial_risk_by_trade_id[trade_id]
            if should_move_stop_to_breakeven(
                is_long=trade.is_long,
                high=high,
                low=low,
                entry=trade.entry_price,
                initial_risk=initial_risk,
                breakeven_r=float(self.breakeven_r),
            ):
                trade.sl = trade.entry_price
                self.breakeven_trade_ids.add(trade_id)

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
