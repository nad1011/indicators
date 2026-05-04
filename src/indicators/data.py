from __future__ import annotations

from pathlib import Path

import pandas as pd
import yfinance as yf

OHLCV_COLUMNS = ["Open", "High", "Low", "Close", "Volume"]


def download_ohlcv(
    symbol: str,
    *,
    start: str | None = None,
    end: str | None = None,
    interval: str = "1d",
    period: str | None = None,
    cache_dir: str | Path = "data/raw",
) -> pd.DataFrame:
    """Download OHLCV data from Yahoo Finance and cache it locally as CSV."""
    cache_path = Path(cache_dir)
    cache_path.mkdir(parents=True, exist_ok=True)

    range_key = period if period and not start else start
    if range_key is None:
        raise ValueError("Either start or period is required for data download.")

    safe_end = end or "latest"
    csv_path = cache_path / f"{symbol.upper()}_{interval}_{range_key}_{safe_end}.csv"
    if csv_path.exists():
        return prepare_ohlcv(pd.read_csv(csv_path, index_col=0, parse_dates=True))

    download_kwargs = {
        "tickers": symbol,
        "end": end,
        "interval": interval,
        "auto_adjust": False,
        "progress": False,
    }
    if period and not start:
        download_kwargs["period"] = period
    else:
        download_kwargs["start"] = start

    data = yf.download(**download_kwargs)
    if data.empty:
        raise ValueError(
            f"No OHLCV data returned for {symbol} interval={interval} range={range_key} end={end}. "
            "For intraday intervals, use a recent date range or a different data provider."
        )

    prepared = prepare_ohlcv(data)
    prepared.to_csv(csv_path)
    return prepared


def prepare_ohlcv(data: pd.DataFrame) -> pd.DataFrame:
    """Normalize downloaded market data into the columns expected by backtesting.py."""
    if isinstance(data.columns, pd.MultiIndex):
        data = data.droplevel(-1, axis=1)

    prepared = data.copy()
    if "Adj Close" in prepared.columns:
        prepared = prepared.drop(columns=["Adj Close"])

    missing = set(OHLCV_COLUMNS) - set(prepared.columns)
    if missing:
        raise ValueError(f"Missing required OHLCV columns: {sorted(missing)}")

    prepared = prepared[OHLCV_COLUMNS].dropna()
    prepared.index = pd.to_datetime(prepared.index)
    return prepared
