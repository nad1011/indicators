from datetime import UTC, datetime, timedelta

from indicators.domain import Candle
from indicators.history_integrity import inspect_hour_starts


def streams(contaminated=False, flat=False, count=30):
    lower, higher = [], []
    start = datetime(2022, 1, 3, tzinfo=UTC)
    for hour in range(count):
        clock = start + timedelta(hours=hour)
        bars = [
            Candle(
                "NAS100",
                "M5",
                clock + timedelta(minutes=5 * i),
                100 if flat else 100 + i,
                100 if flat else 102 + i,
                100 if flat else 99 + i,
                100 if flat else 101 + i,
                10,
            )
            for i in range(12)
        ]
        h = Candle(
            "NAS100",
            "H1",
            clock,
            bars[0].open,
            max(b.high for b in bars),
            min(b.low for b in bars),
            bars[-1].close,
            120,
        )
        if contaminated:
            bars[0] = Candle("NAS100", "M5", clock, h.open, h.high, h.low, h.close, 10)
        lower.extend(bars)
        higher.append(h)
    return lower, higher


def test_aggregate_first_m5_is_detected_even_when_h1_reconstruction_matches():
    lower, higher = streams(contaminated=True)
    result = inspect_hour_starts(lower, higher)
    assert result["status"] == "suspected_aggregate_contamination"
    assert result["repeated_months"] == ["2022-01"]
    assert result["months"]["2022-01"]["suspect_hours"] == 30
    assert result["suspect_hours"][0]["hour"] == higher[0].open_time.isoformat()


def test_normal_m5_and_flat_hour_coincidence_do_not_trigger_repetition():
    for flat in (False, True):
        assert inspect_hour_starts(*streams(flat=flat))["status"] == "no_repeated_signature"


def test_missing_or_cross_symbol_bars_cannot_supply_future_close_evidence():
    lower, higher = streams(contaminated=True)
    sparse = [b for b in lower if b.open_time.minute != 55]
    assert inspect_hour_starts(sparse, higher)["suspect_hours"] == []
    other = [
        Candle("SP500", b.timeframe, b.open_time, b.open, b.high, b.low, b.close, b.volume)
        for b in lower
    ]
    assert inspect_hour_starts(other, higher)["suspect_hours"] == []


def test_isolated_collision_is_evidence_to_inspect_without_rejecting_entire_history():
    result = inspect_hour_starts(*streams(contaminated=True, count=1))
    assert len(result["suspect_hours"]) == 1
    assert result["status"] == "no_repeated_signature"


def test_calendar_months_are_evaluated_separately():
    lower, higher = streams(contaminated=True)
    shifted_lower = [
        Candle(
            b.symbol,
            b.timeframe,
            b.open_time + timedelta(days=31),
            b.open,
            b.high,
            b.low,
            b.close,
            b.volume,
        )
        for b in lower
    ]
    shifted_higher = [
        Candle(
            b.symbol,
            b.timeframe,
            b.open_time + timedelta(days=31),
            b.open,
            b.high,
            b.low,
            b.close,
            b.volume,
        )
        for b in higher
    ]
    result = inspect_hour_starts(lower + shifted_lower, higher + shifted_higher)
    assert result["repeated_months"] == ["2022-01", "2022-02"]


def test_aggregate_high_low_remain_suspicious_when_first_close_is_genuine():
    lower, higher = streams(contaminated=True)
    lower = [
        Candle(
            b.symbol,
            b.timeframe,
            b.open_time,
            b.open,
            b.high,
            b.low,
            101 if b.open_time.minute == 0 else b.close,
            b.volume,
        )
        for b in lower
    ]
    result = inspect_hour_starts(lower, higher)
    assert result["status"] == "suspected_aggregate_contamination"
    assert result["months"]["2022-01"]["suspect_extreme_hours"] == 30
    assert result["months"]["2022-01"]["suspect_close_hours"] == 0
