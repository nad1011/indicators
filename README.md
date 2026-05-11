# IFVG Indicator And Backtest

Python workspace for detecting inverted Fair Value Gap setups, suggesting entry/stop-loss/take-profit levels, and backtesting the strategy.

## Strategy

The project uses one strategy only: `FvgPullbackIfvgStrategy`.

It is set up as a day-trading workflow:

- `M5` candles drive entries by default.
- `H1` candles define the trend bias.
- Long setups are only taken when `H1` bias is bullish.
- Short setups are only taken when `H1` bias is bearish.

A Fair Value Gap is detected with a three-candle rule:

- Bullish FVG: current candle low is above the high from two candles back.
- Bearish FVG: current candle high is below the low from two candles back.

After an FVG appears, the scanner only waits for an inversion:

- `ifvg`: price closes through the far edge of the FVG, making it an inverted FVG. The trade is planned immediately on that candle close.

Trade plan:

- Entry: close of the IFVG inversion candle.
- Stop loss: beyond the IFVG invalidation zone and nearest confirmed swing support/resistance, plus an ATR-based buffer.
- Take profit: nearest opposing swing liquidity if it offers enough R, otherwise the configured risk-reward multiple.
- Position size: risk 1% of current account equity per trade by default.
- Daily limit: maximum 2 new trades per day.

## Project Layout

- `src/indicators/fvg.py`: FVG detection, IFVG detection, higher-timeframe bias, and trade-plan generation.
- `src/indicators/strategies.py`: the backtesting strategy.
- `scripts/run_backtest.py`: command-line backtest runner.
- `tests/`: focused FVG and strategy tests.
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
.\.venv\Scripts\python.exe scripts\run_backtest.py --symbol AAPL --interval 5m --period 7d --risk-per-trade 0.01 --max-trades-per-day 2
```

Useful arguments:

- `--symbol`: ticker supported by Yahoo Finance.
- `--start` / `--end`: test date range. Intraday data providers usually need recent dates.
- `--period`: Yahoo Finance relative range such as `7d`, `30d`, or `60d`.
- `--interval`: Yahoo Finance interval, default `5m`.
- `--cash`: starting cash, default `10000`.
- `--commission`: commission rate, default `0.0`. This is a percent of notional in `backtesting.py`; `0.001` means 0.1%, which is usually too high for NAS100/NQ research.
- `--margin`: required margin fraction, default `1.0`. Use `0.1` for 10x leverage in `backtesting.py`.
- `--risk-reward`: TP multiple from risk, default `2`.
- `--risk-per-trade`: account risk per trade, default `0.01`.
- `--max-trades-per-day`: cap new entries per day, default `2`.
- `--max-position-value-pct`: cap position notional against account value, default `1.0`.
- `--atr-window`: ATR window for stop padding, default `14`.
- `--stop-buffer-atr`: stop padding as ATR fraction, default `0.1`.
- `--max-wait-bars`: expire unresolved FVGs after this many bars, default `30`.
- `--structure-lookback-bars`: bars used to find recent swing support/resistance, default `72`.
- `--swing-window`: bars on each side used to confirm a swing level, default `2`.
- `--min-structure-rr`: minimum R required before using a swing liquidity target, default `1.2`.
- `--session-start` / `--session-end`: New York session window, default `09:30` to `11:00`.
- `--close-on-friday` / `--no-close-on-friday`: close open positions before the weekend, default enabled.
- `--friday-flat-time`: New York Friday flat cutoff, default `15:55`.
- `--use-bias` / `--no-use-bias`: enable or disable the H1 bias filter, default enabled.

Important: Yahoo intraday stock data is usually limited to the most recent ~60 days. If you ask for `15m`, `5m`, or `1m` candles outside that window, the download will fail. Use a recent range such as `--period 30d` or switch to a daily timeframe for older history.

The daily trade cap uses the timestamp date from the downloaded candles. Yahoo intraday stock data is usually timestamped in UTC.

Each run writes these files to `reports/`:

- `*_stats.csv`: performance summary.
- `*_trades.csv`: executed trades.
- `*_setups.csv`: detected IFVG setups with entry, stop loss, and take profit.
- `*.html`: interactive chart UI with candles, FVG zones, long/short signals, trade fills, exits, stop-loss, take-profit, equity, and volume.
- `*_latest.html`: stable link to the newest dashboard for the symbol.

## Verify

```powershell
pytest
ruff check .
```

## Direct MT5 Demo Bot

The direct MT5 bot does not use TradingView. It reads closed candles from your local MT5
terminal, runs the same IFVG setup logic, and sends market orders to the connected demo account.

Install the bot dependency:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[bot]"
```

Configure `.env`:

```powershell
Copy-Item .env.example .env
```

Set at least:

- `MT5_SYMBOL`: your broker's NAS100 symbol, for example `NAS100`, `USTEC`, or `US100`.
- `MT5_DRY_RUN=true` while testing.
- `MT5_PATH` only if Python cannot find your terminal.
- `MT5_LOGIN`, `MT5_PASSWORD`, `MT5_SERVER` only if your terminal is not already logged in.

Run one dry scan:

```powershell
.\.venv\Scripts\python.exe scripts\run_mt5_bot.py --symbol NAS100 --interval 5m --once --dry-run
```

Run continuously in dry mode:

```powershell
.\.venv\Scripts\python.exe scripts\run_mt5_bot.py --symbol NAS100 --interval 5m --dry-run
```

Send demo orders after dry-run logs look correct:

```powershell
.\.venv\Scripts\python.exe scripts\run_mt5_bot.py --symbol NAS100 --interval 5m --no-dry-run
```

The bot sizes volume from `MT5_RISK_PER_TRADE`, broker tick value, and the planned stop loss.
It uses `MT5_MAGIC` to avoid managing manual trades, enforces max trades per day, closes bot
positions at the Friday flat cutoff, and stores duplicate-signal state in
`.tmp/mt5_ifvg_bot_state.json`.

## Suggestions

- Test the strategy separately by market type and timeframe. Daily stocks, crypto, and intraday futures can behave very differently.
- Add a session/time filter before using intraday data, especially for indices or futures.
- Add a trend filter if too many counter-trend IFVG trades appear.
- Keep risk per trade fixed in account terms before considering any live workflow.

This project is for research and education. Only run the MT5 bot on accounts where automated
demo trading is allowed.
