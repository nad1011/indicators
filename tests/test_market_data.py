from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pandas as pd
import pytest

from indicators import market_data as md


def test_legacy_bot_entrypoint_is_retired():
    import subprocess
    import sys

    result = subprocess.run(
        [sys.executable, "scripts/run_mt5_bot.py", "--no-dry-run"], capture_output=True, text=True
    )
    assert result.returncode == 2
    assert "retired" in result.stderr.lower()


def test_normalization_excludes_unclosed_and_records_close_time():
    frame = pd.DataFrame(
        [
            dict(time=1704067200, open=100, high=102, low=99, close=101, tick_volume=5),
            dict(time=1704067500, open=101, high=103, low=100, close=102, tick_volume=7),
        ]
    )
    bars = md.normalize_bars(frame, "NAS100", "M5", datetime(2024, 1, 1, 0, 7, tzinfo=UTC))
    assert len(bars) == 1
    assert bars[0].close_time == datetime(2024, 1, 1, 0, 5, tzinfo=UTC)


def test_normalization_rejects_invalid_ohlc_and_duplicates():
    frame = pd.DataFrame([dict(time=1704067200, open=100, high=99, low=98, close=101)])
    with pytest.raises(ValueError, match="OHLC"):
        md.normalize_bars(frame, "NAS100", "M5", datetime(2024, 1, 2, tzinfo=UTC))
    frame.loc[0, "high"] = 102
    with pytest.raises(ValueError, match="duplicate"):
        md.normalize_bars(
            pd.concat([frame, frame]), "NAS100", "M5", datetime(2024, 1, 2, tzinfo=UTC)
        )


def test_six_month_range_is_calendar_based_and_warms_up():
    start, end, warmup = md.research_window(datetime(2024, 8, 31, 12, 7, tzinfo=UTC))
    assert end == datetime(2024, 8, 31, 12, 5, tzinfo=UTC)
    assert start == datetime(2024, 2, 29, 12, 5, tzinfo=UTC)
    assert warmup <= start - timedelta(hours=100)


class FakeTerminal:
    TIMEFRAME_M5 = 5
    TIMEFRAME_H1 = 60

    def initialize(self, **kwargs):
        return True

    def shutdown(self):
        pass

    def symbol_select(self, symbol, visible):
        return True

    def symbol_info(self, symbol):
        return SimpleNamespace(
            name=symbol,
            trade_tick_size=0.1,
            trade_tick_value=1,
            trade_tick_value_loss=1,
            trade_tick_value_profit=1,
            point=0.1,
            digits=1,
            volume_min=0.1,
            volume_max=100,
            volume_step=0.1,
            currency_profit="USD",
        )

    def account_info(self):
        return SimpleNamespace(currency="USD", server="Test", equity=10000, balance=10000)

    def copy_rates_range(self, symbol, timeframe, start, end):
        times = pd.date_range(start, end, freq="5min", inclusive="left")
        return [
            dict(
                time=int(t.timestamp()),
                open=100,
                high=102,
                low=99,
                close=101,
                tick_volume=1,
                spread=2,
            )
            for t in times
        ]


def test_chunked_reader_refreshes_overlapping_boundary_and_reports_coverage():
    reader = md.MT5Reader(FakeTerminal())
    with reader:
        spec = reader.metadata("NAS100")
        assert spec.account_currency == "USD"
        bars = reader.history(
            "NAS100",
            "M5",
            datetime(2024, 1, 1, tzinfo=UTC),
            datetime(2024, 1, 3, tzinfo=UTC),
            chunk_days=1,
        )
    assert len(bars) == 576
    report = md.quality_report(bars, expected_start=datetime(2023, 12, 31, tzinfo=UTC))
    assert report["coverage_complete"] is False
    assert report["duplicates"] == 0


def test_failed_terminal_connection_is_actionable():
    terminal = FakeTerminal()
    terminal.initialize = lambda **kwargs: False
    terminal.last_error = lambda: (-1, "no terminal")
    with pytest.raises(RuntimeError, match="MT5"):
        with md.MT5Reader(terminal):
            pass
