from __future__ import annotations

from pathlib import Path

import pandas as pd
import yfinance as yf

OHLCV_COLUMNS = ["Open", "High", "Low", "Close", "Volume"]


def download_ohlcv(
    symbol: str,
    *,
    start: str,
    end: str | None = None,
    interval: str = "1d",
    cache_dir: str | Path = "data/raw",
) -> pd.DataFrame:
    """Download OHLCV data from Yahoo Finance and cache it locally as CSV."""
    cache_path = Path(cache_dir)
    cache_path.mkdir(parents=True, exist_ok=True)

    safe_end = end or "latest"
    csv_path = cache_path / f"{symbol.upper()}_{interval}_{start}_{safe_end}.csv"
    if csv_path.exists():
        return prepare_ohlcv(pd.read_csv(csv_path, index_col=0, parse_dates=True))

    data = yf.download(
        symbol,
        start=start,
        end=end,
        interval=interval,
        auto_adjust=False,
        progress=False,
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

