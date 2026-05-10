from __future__ import annotations

import pandas as pd
from backtesting import Backtest, Strategy

type StrategyType = type[Strategy]


def run_backtest(
    data: pd.DataFrame,
    strategy: StrategyType,
    *,
    cash: float = 10_000,
    commission: float = 0.001,
    margin: float = 1.0,
    exclusive_orders: bool = True,
    finalize_trades: bool = True,
    trade_on_close: bool = True,
    strategy_params: dict[str, object] | None = None,
) -> tuple[pd.Series, Backtest]:
    """Run a backtesting.py strategy against OHLCV data."""
    backtest = Backtest(
        data,
        strategy,
        cash=cash,
        commission=commission,
        margin=margin,
        exclusive_orders=exclusive_orders,
        finalize_trades=finalize_trades,
        trade_on_close=trade_on_close,
    )
    stats = backtest.run(**(strategy_params or {}))
    return stats, backtest
