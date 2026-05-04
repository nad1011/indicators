# FVG Indicator And Backtest

Python workspace for detecting Fair Value Gap setups, suggesting entry/stop-loss/take-profit levels, and backtesting the strategy.

## Strategy

The project uses one strategy only: `FvgPullbackIfvgStrategy`.

A Fair Value Gap is detected with a three-candle rule:

- Bullish FVG: current candle low is above the high from two candles back.
- Bearish FVG: current candle high is below the low from two candles back.

After an FVG appears, the scanner resolves it into one of two cases:

- `fvg_pullback`: price pulls back into the FVG and rejects it in the original direction.
- `ifvg`: price closes through the far edge of the FVG, making it an inverted FVG, then pulls back and rejects it in the opposite direction.

Trade plan:

- Entry: close of the rejection candle.
- Stop loss: beyond the FVG zone plus an ATR-based buffer.
- Take profit: entry plus configured risk-reward multiple.

## Project Layout

- `src/indicators/fvg.py`: FVG detection, IFVG detection, and trade-plan generation.
- `src/indicators/strategies.py`: the single backtesting strategy.
- `scripts/run_backtest.py`: command-line backtest runner.
- `tests/`: focused FVG tests.
- `data/`: local market data cache.
- `reports/`: generated stats, trades, setup CSVs, and HTML charts.

## Run A Backtest

From PowerShell:

```powershell
cd C:\Dev\indicators
.\.venv\Scripts\python.exe scripts\run_backtest.py --symbol AAPL --start 2023-01-01 --end 2024-01-01
```

With custom risk settings:

```powershell
.\.venv\Scripts\python.exe scripts\run_backtest.py --symbol AAPL --start 2023-01-01 --end 2024-01-01 --risk-reward 2 --stop-buffer-atr 0.1 --max-wait-bars 30
```

Useful arguments:

- `--symbol`: ticker supported by Yahoo Finance.
- `--start` / `--end`: test date range.
- `--interval`: Yahoo Finance interval, default `1d`.
- `--cash`: starting cash, default `10000`.
- `--commission`: commission rate, default `0.001`.
- `--risk-reward`: TP multiple from risk, default `2`.
- `--atr-window`: ATR window for stop padding, default `14`.
- `--stop-buffer-atr`: stop padding as ATR fraction, default `0.1`.
- `--max-wait-bars`: expire unresolved FVGs after this many bars, default `30`.

Each run writes these files to `reports/`:

- `*_stats.csv`: performance summary.
- `*_trades.csv`: executed trades.
- `*_setups.csv`: detected FVG/IFVG setups with entry, stop loss, and take profit.
- `*.html`: interactive chart UI with candles, FVG zones, long/short signals, trade fills, exits, stop-loss, take-profit, equity, and volume.
- `*_latest.html`: stable link to the newest dashboard for the symbol.

## Verify

```powershell
pytest
ruff check .
```

## Suggestions

- Test the strategy separately by market type and timeframe. Daily stocks, crypto, and intraday futures can behave very differently.
- Add a session/time filter before using intraday data, especially for indices or futures.
- Add a trend filter if too many counter-trend IFVG trades appear.
- Keep risk per trade fixed in account terms before considering any live workflow.

This project is for research and education. It does not place live trades.
