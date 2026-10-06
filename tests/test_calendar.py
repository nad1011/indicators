from datetime import UTC, datetime, timedelta

from indicators import calendar
from indicators.domain import Candle
from indicators.market_data import quality_report
from indicators.sessions import BucketTracker


def test_recurrence_does_not_hide_different_duration_hole():
    times = [
        datetime(2024, 1, 1, tzinfo=UTC),
        datetime(2024, 1, 1, 2, tzinfo=UTC),
        datetime(2024, 1, 8, tzinfo=UTC),
        datetime(2024, 1, 8, 2, tzinfo=UTC),
        datetime(2024, 1, 15, tzinfo=UTC),
        datetime(2024, 1, 16, 2, tzinfo=UTC),
    ]
    bars = [Candle("NAS100", "H1", t, 100, 101, 99, 100) for t in times]
    report = quality_report(bars)
    gap = next(g for g in report["gaps"] if g["start"] == "2024-01-15T01:00:00+00:00")
    assert gap["classification"] == "unresolved"


def test_h1_coverage_only_requires_last_closed_h1():
    bars = [Candle("NAS100", "H1", datetime(2024, 1, 1, 0, tzinfo=UTC), 100, 101, 99, 100)]
    report = quality_report(bars, expected_end=datetime(2024, 1, 1, 1, 35, tzinfo=UTC))
    assert report["coverage_complete"]


def test_unverified_weekend_extension_counts_as_unresolved_quality():
    bars = [
        Candle("NAS100", "H1", datetime(2024, 1, 5, 16, tzinfo=UTC), 100, 101, 99, 100),
        Candle("NAS100", "H1", datetime(2024, 1, 8, 1, tzinfo=UTC), 100, 101, 99, 100),
    ]
    report = quality_report(bars)
    assert report["gaps"][0]["classification"] == "possible_weekend_break"
    assert report["unresolved_gaps"] == 1


def test_calendar_learns_only_after_three_observed_matching_daily_breaks():
    cal = calendar.ObservedCalendar()
    for day in range(3):
        start = datetime(2024, 1, 1 + day, 23, 50, tzinfo=UTC)
        end = start + timedelta(minutes=75)
        accepted = cal.observe(start, end)
        assert accepted is (day == 2)
    assert cal.observe(
        datetime(2024, 1, 4, 23, 50, tzinfo=UTC), datetime(2024, 1, 5, 1, 5, tzinfo=UTC)
    )
    assert not cal.observe(
        datetime(2024, 1, 5, 23, 50, tzinfo=UTC), datetime(2024, 1, 8, 2, 5, tzinfo=UTC)
    )


def test_completed_day_accepts_known_closure_over_bucket_boundaries():
    tracker = BucketTracker()
    prev = Candle("NAS100", "M5", datetime(2024, 1, 1, 23, 45, tzinfo=UTC), 100, 101, 99, 100)
    tracker.on_bar(prev)
    first = Candle("NAS100", "M5", datetime(2024, 1, 2, 1, 5, tzinfo=UTC), 100, 101, 99, 100)
    tracker.on_bar(first, gap_ok=True)
    bar = first
    while bar.open_time < datetime(2024, 1, 2, 23, 45, tzinfo=UTC):
        bar = Candle("NAS100", "M5", bar.close_time, 100, 101, 99, 100)
        tracker.on_bar(bar)
    nxt = Candle("NAS100", "M5", datetime(2024, 1, 3, 1, 5, tzinfo=UTC), 100, 102, 98, 100)
    completed = tracker.on_bar(nxt, gap_ok=True)
    bucket = next(b for b in completed if b["key"] == "day:2024-01-02:UTC:0")
    assert bucket["high"] == 101
    assert bucket["low"] == 99
