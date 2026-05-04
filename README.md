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
- Position size: risk 1% of current account equity per trade by default.
- Breakeven: move stop loss to entry after price reaches `1.3R`.
- Daily limit: maximum 2 new trades per day.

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
.\.venv\Scripts\python.exe scripts\run_backtest.py --symbol AAPL --interval 5m --period 30d
```

With custom risk settings:

```powershell
.\.venv\Scripts\python.exe scripts\run_backtest.py --symbol AAPL --interval 1m --period 7d --risk-per-trade 0.01 --breakeven-r 1.3 --max-trades-per-day 2
```

Useful arguments:

- `--symbol`: ticker supported by Yahoo Finance.
- `--start` / `--end`: test date range. Intraday data providers usually need recent dates.
- `--period`: Yahoo Finance relative range such as `7d`, `30d`, or `60d`.
- `--interval`: Yahoo Finance interval, default `5m`.
- `--cash`: starting cash, default `10000`.
- `--commission`: commission rate, default `0.001`.
- `--risk-reward`: TP multiple from risk, default `2`.
- `--risk-per-trade`: account risk per trade, default `0.01`.
- `--breakeven-r`: move stop to breakeven after this R multiple, default `1.3`.
- `--max-trades-per-day`: cap new entries per day, default `2`.
- `--max-position-value-pct`: cap position notional against account value, default `1.0`.
- `--atr-window`: ATR window for stop padding, default `14`.
- `--stop-buffer-atr`: stop padding as ATR fraction, default `0.1`.
- `--max-wait-bars`: expire unresolved FVGs after this many bars, default `30`.

The daily trade cap uses the timestamp date from the downloaded candles. Yahoo intraday stock data is usually timestamped in UTC.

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
