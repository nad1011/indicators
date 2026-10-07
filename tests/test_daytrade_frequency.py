import importlib.util
from datetime import UTC, datetime
from pathlib import Path

import pytest


def module():
    path = Path("scripts/run_daytrade_frequency.py")
    spec = importlib.util.spec_from_file_location("frequency", path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def test_frequency_includes_zero_days_and_counts_accepted_entries_not_exit_days():
    f = module()
    days = ["2026-01-05", "2026-01-06", "2026-01-07"]
    trades = [
        dict(entry_time="2026-01-05T15:00:00+00:00", exit_time="2026-01-06T01:00:00+00:00"),
        dict(entry_time="2026-01-05T16:00:00+00:00"),
        dict(entry_time="2026-01-07T15:00:00+00:00"),
    ]
    r = f.frequency(trades, days)
    assert r["trades"] == 3
    assert r["observed_market_days"] == 3
    assert r["average_trades_per_market_day"] == 1
    assert r["zero_trade_days"] == 1
    assert r["zero_trade_day_fraction"] == pytest.approx(1 / 3)
    assert r["within_target_1_to2_per_day"]
    assert r["daily_counts"] == dict(zip(days, [2, 0, 1], strict=True))
    assert not f.frequency([], days)["within_target_1_to2_per_day"]
    assert f.frequency(trades * 2, days)["within_target_1_to2_per_day"]
    assert not f.frequency(trades * 3, days)["within_target_1_to2_per_day"]


def test_observed_cash_sessions_handle_dst_and_ignore_sunday_evening():
    f = module()
    from indicators.domain import Candle

    bars = [
        Candle("NAS100", "M5", datetime(2026, 3, 6, 14, 30, tzinfo=UTC), 100, 101, 99, 100),
        Candle("NAS100", "M5", datetime(2026, 3, 9, 13, 30, tzinfo=UTC), 100, 101, 99, 100),
        Candle("NAS100", "M5", datetime(2026, 3, 8, 23, 0, tzinfo=UTC), 100, 101, 99, 100),
    ]
    assert f.market_days(
        bars, datetime(2026, 3, 1, tzinfo=UTC), datetime(2026, 4, 1, tzinfo=UTC)
    ) == ["2026-03-06", "2026-03-09"]
    with pytest.raises(ValueError):
        f.frequency([], [])
    with pytest.raises(ValueError):
        f.frequency([dict(entry_time="2026-01-01T15:00:00+00:00")], ["2026-01-02"])
