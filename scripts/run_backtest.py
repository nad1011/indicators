from __future__ import annotations

import argparse
import shutil
from pathlib import Path

import pandas as pd

from indicators.backtest import run_backtest
from indicators.data import download_ohlcv
from indicators.fvg import build_fvg_trade_setups
from indicators.reporting import create_trade_report
from indicators.strategies import FvgPullbackIfvgStrategy


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the FVG pullback/IFVG backtest.")
    parser.add_argument("--symbol", default="AAPL", help="Ticker symbol accepted by Yahoo Finance.")
    parser.add_argument("--start", default="2022-01-01", help="Start date, YYYY-MM-DD.")
    parser.add_argument(
        "--end",
        default=None,
        help="End date, YYYY-MM-DD. Defaults to latest available.",
    )
    parser.add_argument("--interval", default="1d", help="Yahoo Finance interval, for example 1d.")
    parser.add_argument("--cash", type=float, default=10_000)
    parser.add_argument("--commission", type=float, default=0.001, help="Example: 0.001 = 0.1%%.")
    parser.add_argument("--risk-reward", type=float, default=2.0)
    parser.add_argument("--atr-window", type=int, default=14)
    parser.add_argument("--stop-buffer-atr", type=float, default=0.1)
    parser.add_argument("--max-wait-bars", type=int, default=30)
    parser.add_argument("--exclusive-orders", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    reports_dir = Path("reports")
    reports_dir.mkdir(exist_ok=True)

    strategy_params = {
        "risk_reward": args.risk_reward,
        "atr_window": args.atr_window,
        "stop_buffer_atr": args.stop_buffer_atr,
        "max_wait_bars": args.max_wait_bars,
    }

    data = download_ohlcv(
        args.symbol,
        start=args.start,
        end=args.end,
        interval=args.interval,
    )
    setups = build_fvg_trade_setups(data, **strategy_params)
    stats, _ = run_backtest(
        data,
        FvgPullbackIfvgStrategy,
        cash=args.cash,
        commission=args.commission,
        exclusive_orders=args.exclusive_orders,
        strategy_params=strategy_params,
    )
    trades = stats["_trades"]

    suffix = f"{args.symbol}_fvg_{pd.Timestamp.now(tz='UTC'):%Y%m%d_%H%M%S}"
    stats_path = reports_dir / f"{suffix}_stats.csv"
    trades_path = reports_dir / f"{suffix}_trades.csv"
    setups_path = reports_dir / f"{suffix}_setups.csv"
    chart_path = reports_dir / f"{suffix}.html"
    latest_chart_path = reports_dir / f"{args.symbol}_fvg_latest.html"

    stats.drop(labels=["_strategy", "_equity_curve", "_trades"], errors="ignore").to_csv(
        stats_path,
        header=["value"],
    )
    trades.to_csv(trades_path, index=False)
    setups.to_csv(setups_path, index=False)
    create_trade_report(
        data=data,
        setups=setups,
        trades=trades,
        stats=stats,
        symbol=args.symbol,
        output_path=chart_path,
    )
    shutil.copyfile(chart_path, latest_chart_path)

    print(stats.drop(labels=["_strategy", "_equity_curve", "_trades"], errors="ignore").to_string())
    print("\nLatest FVG setups:")
    if setups.empty:
        print("No resolved FVG pullback or IFVG setup found in this date range.")
    else:
        columns = ["signal_at", "case", "side", "entry", "stop_loss", "take_profit"]
        print(setups[columns].tail(10).to_string(index=False))

    print(f"\nSaved stats:  {stats_path}")
    print(f"Saved trades: {trades_path}")
    print(f"Saved setups: {setups_path}")
    print(f"Saved chart:  {chart_path}")
    print(f"Latest UI:    {latest_chart_path}")


if __name__ == "__main__":
    main()
