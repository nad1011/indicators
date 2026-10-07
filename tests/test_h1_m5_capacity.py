from datetime import timedelta

from test_h1_m5_structure import SPEC, candles, higher, lower

from indicators.h1_m5_capacity import summarize
from indicators.h1_m5_structure import SignalRule, scan


def test_capacity_includes_zero_days_and_same_time_duplicates():
    data = lower()[:-1] + candles(
        [(98.6, 99, 98, 98.5), (98.5, 100.3, 98.4, 100.1), (100.1, 101, 99.9, 100.2)],
        "M5",
        lower()[-1].open_time,
    )
    result = scan(data, higher(), SPEC, SignalRule())
    start, end = data[0].open_time, data[-1].close_time + timedelta(days=1)
    dates = ["2026-01-05", "2026-01-06"]
    out = summarize(result, data, start, end, dates)
    assert out["raw_annotations"] == 2
    assert out["unique_executable_next_open_opportunities"] == 1
    assert out["daily_counts"] == dict(zip(dates, (1, 0), strict=True))
    assert out["funded_frequency_claim"] is False


def test_last_signal_and_retest_wait_are_not_executable_opportunities():
    data = lower()
    out = summarize(
        scan(data, higher(), SPEC, SignalRule()),
        data,
        data[0].open_time,
        data[-1].close_time + timedelta(minutes=5),
        ["2026-01-05"],
    )
    assert out["raw_annotations"] == 1
    assert out["unique_executable_next_open_opportunities"] == 0
    assert out["daily_counts"]["2026-01-05"] == 0
