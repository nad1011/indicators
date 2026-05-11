from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

import pandas as pd

from indicators.backtest import run_backtest
from indicators.data import download_ohlcv
from indicators.fvg import build_fvg_trade_setups
from indicators.reporting import create_trade_report
from indicators.strategies import FvgPullbackIfvgStrategy


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the IFVG backtest.")
    parser.add_argument("--symbol", default="AAPL", help="Ticker symbol accepted by Yahoo Finance.")
    parser.add_argument(
        "--start",
        default=None,
        help="Start date, YYYY-MM-DD. Defaults to recent data for intraday intervals.",
    )
    parser.add_argument(
        "--end",
        default=None,
        help="End date, YYYY-MM-DD. Defaults to latest available.",
    )
    parser.add_argument(
        "--period",
        default=None,
        help=(
            "Yahoo Finance period. Defaults to 30d for intraday intervals when --start is omitted."
        ),
    )
    parser.add_argument("--interval", default="5m", help="Yahoo Finance interval, for example 5m.")
    parser.add_argument("--cash", type=float, default=10_000)
    parser.add_argument("--commission", type=float, default=0.0, help="Example: 0.001 = 0.1%%.")
    parser.add_argument("--margin", type=float, default=1.0, help="Example: 0.1 = 10x leverage.")
    parser.add_argument("--risk-reward", type=float, default=2.0)
    parser.add_argument("--risk-per-trade", type=float, default=0.01, help="Example: 0.01 = 1%%.")
    parser.add_argument("--max-trades-per-day", type=int, default=2)
    parser.add_argument("--max-position-value-pct", type=float, default=1.0)
    parser.add_argument("--atr-window", type=int, default=14)
    parser.add_argument("--stop-buffer-atr", type=float, default=0.1)
    parser.add_argument("--max-wait-bars", type=int, default=30)
    parser.add_argument("--structure-lookback-bars", type=int, default=72)
    parser.add_argument("--swing-window", type=int, default=2)
    parser.add_argument("--min-structure-rr", type=float, default=1.2)
    parser.add_argument("--session-start", default="09:30", help="New York session start, HH:MM.")
    parser.add_argument("--session-end", default="11:00", help="New York session end, HH:MM.")
    parser.add_argument(
        "--close-on-friday",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Close open positions at the Friday flat cutoff.",
    )
    parser.add_argument(
        "--friday-flat-time",
        default="15:55",
        help="New York Friday flat time, HH:MM.",
    )
    parser.add_argument(
        "--use-bias",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Enable or disable H1 bias filtering.",
    )
    parser.add_argument(
        "--exclusive-orders",
        action=argparse.BooleanOptionalAction,
        default=True,
    )
    parser.add_argument(
        "--trade-on-close",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Fill market entries on the signal candle close.",
    )
    return parser.parse_args()


def default_start_for_interval(interval: str) -> str:
    if interval.endswith("m") or interval.endswith("h"):
        raise ValueError("Use --period or --start for intraday intervals.")
    return "2022-01-01"


def default_period_for_interval(interval: str) -> str | None:
    if interval.endswith("m") or interval.endswith("h"):
        return "30d"
    return None


def main() -> None:
    args = parse_args()
    reports_dir = Path("reports")
    reports_dir.mkdir(exist_ok=True)

    setup_params = {
        "risk_reward": args.risk_reward,
        "atr_window": args.atr_window,
        "stop_buffer_atr": args.stop_buffer_atr,
        "max_wait_bars": args.max_wait_bars,
        "structure_lookback_bars": args.structure_lookback_bars,
        "swing_window": args.swing_window,
        "min_structure_rr": args.min_structure_rr,
        "use_bias": args.use_bias,
    }
    strategy_params = {
        **setup_params,
        "risk_per_trade": args.risk_per_trade,
        "max_trades_per_day": args.max_trades_per_day,
        "max_position_value_pct": args.max_position_value_pct,
        "session_start": args.session_start,
        "session_end": args.session_end,
        "close_on_friday": args.close_on_friday,
        "friday_flat_time": args.friday_flat_time,
    }

    period = args.period or (None if args.start else default_period_for_interval(args.interval))
    start = args.start or (None if period else default_start_for_interval(args.interval))

    try:
        data = download_ohlcv(
            args.symbol,
            start=start,
            end=args.end,
            interval=args.interval,
            period=period,
        )
    except ValueError as exc:
        print(f"\n{exc}", file=sys.stderr)
        raise SystemExit(2) from exc
    setups = build_fvg_trade_setups(data, **setup_params)
    stats, _ = run_backtest(
        data,
        FvgPullbackIfvgStrategy,
        cash=args.cash,
        commission=args.commission,
        margin=args.margin,
        exclusive_orders=args.exclusive_orders,
        trade_on_close=args.trade_on_close,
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
    print("\nLatest IFVG setups:")
    if setups.empty:
        print("No IFVG setup found in this date range.")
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
