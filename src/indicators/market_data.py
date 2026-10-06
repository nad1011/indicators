"""Closed-candle data normalization and read-only terminal access."""

from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime, timedelta

import pandas as pd

from indicators.calendar import gap_signature
from indicators.domain import MINUTES, Candle, SymbolSpec, utc


def research_window(observed_at):
    end = pd.Timestamp(utc(observed_at)).floor("5min").to_pydatetime()
    start = (pd.Timestamp(end) - pd.DateOffset(months=6)).to_pydatetime()
    # Ten calendar days allow 100 closed H1 bars even across a normal weekend.
    return start, end, start - timedelta(days=10)


def normalize_bars(frame, symbol, timeframe, observed_at):
    if frame.empty:
        return []
    frame = frame.rename(columns={c: str(c).lower() for c in frame.columns}).copy()
    time_column = "open_time" if "open_time" in frame else "time"
    if time_column not in frame:
        frame["open_time"] = frame.index
        time_column = "open_time"
    values = frame[time_column]
    times = (
        pd.to_datetime(values, unit="s", utc=True)
        if pd.api.types.is_numeric_dtype(values)
        else pd.to_datetime(values, utc=True)
    )
    if times.duplicated().any():
        raise ValueError("duplicate bar timestamp")
    if not times.is_monotonic_increasing:
        raise ValueError("timestamps must be increasing")
    bars = []
    for row, stamp in zip(frame.to_dict("records"), times, strict=True):
        bar = Candle(
            symbol,
            timeframe,
            stamp.to_pydatetime(),
            *(float(row[k]) for k in ("open", "high", "low", "close")),
            float(row.get("tick_volume", row.get("volume", 0))),
            float(row["spread"]) if pd.notna(row.get("spread")) else None,
        )
        if bar.close_time <= utc(observed_at):
            bars.append(bar)
    return bars


def quality_report(candles, expected_start=None, expected_end=None):
    if not candles:
        return dict(count=0, coverage_complete=False, status="no_data", gaps=[], duplicates=0)
    times = [bar.open_time for bar in candles]
    duplicates = len(times) - len(set(times))
    duration = timedelta(minutes=MINUTES[candles[0].timeframe])
    gaps = []
    for prev, bar in zip(candles, candles[1:], strict=False):
        delta = bar.open_time - prev.close_time
        if delta > timedelta(0):
            # A repeat is evidence of an observed schedule, not proof of a broker holiday.
            gaps.append(
                dict(
                    start=prev.close_time.isoformat(),
                    end=bar.open_time.isoformat(),
                    missing_intervals=int(delta / duration),
                    classification="unresolved",
                    signature=gap_signature(prev.close_time, bar.open_time),
                )
            )
    counts = Counter(g["signature"] for g in gaps)
    for gap in gaps:
        if counts[gap["signature"]] >= 3:
            gap["classification"] = "observed_recurring_break"
        elif datetime.fromisoformat(gap["start"]).weekday() == 4 and (
            datetime.fromisoformat(gap["end"]) - datetime.fromisoformat(gap["start"])
        ) >= timedelta(hours=24):
            gap["classification"] = "possible_weekend_break"
    ordered = times == sorted(times)
    expected_end = (
        (
            pd.Timestamp(utc(expected_end))
            .floor("1h" if candles[0].timeframe == "H1" else "5min")
            .to_pydatetime()
        )
        if expected_end
        else None
    )
    complete = (not expected_start or times[0] <= utc(expected_start)) and (
        not expected_end or candles[-1].close_time >= expected_end
    )
    return dict(
        count=len(candles),
        first_open=times[0].isoformat(),
        last_close=candles[-1].close_time.isoformat(),
        duplicates=duplicates,
        monotonic=ordered,
        coverage_complete=bool(complete),
        gaps=gaps,
        status="valid" if ordered and not duplicates else "invalid",
        unresolved_gaps=sum(g["classification"] != "observed_recurring_break" for g in gaps),
    )


def _record(value):
    if value is None:
        return None
    return dict(value._asdict()) if hasattr(value, "_asdict") else dict(vars(value))


class MT5Reader:
    """Allowlisted terminal reads. Never obtains trading-method references."""

    def __init__(self, terminal=None, path=None):
        if terminal is None:
            try:
                import MetaTrader5 as terminal
            except ImportError as error:
                raise RuntimeError("Install the optional bot dependency for MT5 reads") from error
        self._terminal = terminal
        self.path = path

    def __enter__(self):
        kwargs = {"timeout": 10000}
        if self.path:
            kwargs["path"] = self.path
        if not self._terminal.initialize(**kwargs):
            raise RuntimeError(
                f"MT5 unavailable: {self._terminal.last_error()}. "
                "Open the local terminal, sign in and load M5/H1 history."
            )
        return self

    def __exit__(self, *args):
        self._terminal.shutdown()

    def metadata(self, symbol):
        if not self._terminal.symbol_select(symbol, True):
            raise RuntimeError(f"MT5 symbol unavailable: {symbol}")
        info = self._terminal.symbol_info(symbol)
        account = self._terminal.account_info()
        if info is None or account is None:
            raise RuntimeError("MT5 symbol/account metadata unavailable")
        return SymbolSpec(
            symbol=symbol,
            tick_size=info.trade_tick_size,
            tick_value=info.trade_tick_value,
            point=info.point,
            digits=info.digits,
            volume_min=info.volume_min,
            volume_max=info.volume_max,
            volume_step=info.volume_step,
            profit_currency=info.currency_profit,
            account_currency=account.currency,
            server=account.server,
            economics_verified=True,
            tick_value_loss=info.trade_tick_value_loss,
            tick_value_profit=info.trade_tick_value_profit,
        )

    def history(self, symbol, timeframe, start, end, chunk_days=7):
        if chunk_days <= 0:
            raise ValueError("chunk_days must be positive")
        tf = getattr(self._terminal, "TIMEFRAME_" + timeframe)
        self.metadata(symbol)
        cursor, end = utc(start), utc(end)
        by_time = {}
        duration = timedelta(minutes=MINUTES[timeframe])
        while cursor < end:
            chunk_end = min(cursor + timedelta(days=chunk_days), end)
            rates = self._terminal.copy_rates_range(
                symbol, tf, max(utc(start), cursor - duration), chunk_end
            )
            if rates is None:
                raise RuntimeError(f"MT5 download failed: {self._terminal.last_error()}")
            frame = pd.DataFrame(rates)
            for bar in normalize_bars(frame, symbol, timeframe, end):
                if bar.open_time >= utc(start):
                    by_time[bar.open_time] = bar
            cursor = chunk_end
        return sorted(by_time.values(), key=lambda bar: bar.open_time)

    def account_snapshot(self, start=None, end=None):
        end = utc(end or datetime.now(UTC))
        start = utc(start or end - timedelta(days=180))
        account = _record(self._terminal.account_info())
        if account is None:
            raise RuntimeError("MT5 account unavailable")
        # Login is not needed for presentation; passwords are never obtained.
        account.pop("login", None)
        output = dict(account=account, observed_at=end.isoformat(), history_start=start.isoformat())
        for key, method in [
            ("positions", "positions_get"),
            ("orders", "orders_get"),
            ("deals", "history_deals_get"),
        ]:
            rows = (
                getattr(self._terminal, method)(start, end)
                if key == "deals"
                else getattr(self._terminal, method)()
            )
            if rows is None:
                raise RuntimeError(f"MT5 {key} read failed: {self._terminal.last_error()}")
            output[key] = [_record(row) for row in rows]
        return output
