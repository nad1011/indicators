from datetime import UTC, datetime

from indicators import sessions


def test_dst_and_overlapping_session_labels():
    assert "New York" in sessions.session_labels(datetime(2024, 7, 1, 12, 30, tzinfo=UTC))
    assert "New York" not in sessions.session_labels(datetime(2024, 1, 1, 12, 30, tzinfo=UTC))
    labels = sessions.session_labels(datetime(2024, 7, 1, 13, tzinfo=UTC))
    assert set(labels) == {"London", "New York"}


def test_day_rollover_labels_source_day():
    start, end, key = sessions.day_bucket(datetime(2024, 1, 2, 1, tzinfo=UTC), "UTC", 2)
    assert start == datetime(2024, 1, 1, 2, tzinfo=UTC)
    assert end == datetime(2024, 1, 2, 2, tzinfo=UTC)
    assert key == "day:2024-01-01:UTC:2"
