from __future__ import annotations

from backtesting import Strategy

from indicators.fvg import (
    FvgZone,
    average_true_range,
    detect_fvg_from_bars,
    maybe_resolve_fvg,
)


class FvgPullbackIfvgStrategy(Strategy):
    """Trade only two FVG outcomes: normal pullback or inverted FVG pullback."""

    risk_reward = 2.0
    atr_window = 14
    stop_buffer_atr = 0.1
    max_wait_bars = 30

    def init(self) -> None:
        self.active_zone: FvgZone | None = None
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

        tag = f"{plan.case}:{plan.side}"
        if plan.side == "long":
            self.buy(sl=plan.stop_loss, tp=plan.take_profit, tag=tag)
        else:
            self.sell(sl=plan.stop_loss, tp=plan.take_profit, tag=tag)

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
