from datetime import UTC, datetime

import pytest

from indicators import intraday_gate


def test_cash_boundaries_are_inclusive_exclusive_and_dst_aware():
    window = (570, 960)
    # New York09:30 is14:30UTC inJanuary,13:30UTC inJuly.
    for month, hour in [(1, 14), (7, 13)]:
        assert not intraday_gate.in_window(datetime(2024, month, 10, hour, 29, tzinfo=UTC), window)
        assert intraday_gate.in_window(datetime(2024, month, 10, hour, 30, tzinfo=UTC), window)
        assert intraday_gate.in_window(datetime(2024, month, 10, hour + 6, 59, tzinfo=UTC), window)
        assert not intraday_gate.in_window(
            datetime(2024, month, 10, hour + 7, 0, tzinfo=UTC), window
        )


def test_london_window_uses_ny_clock_before_cash_open():
    assert intraday_gate.in_window(datetime(2024, 1, 10, 7, tzinfo=UTC), (120, 570))
    assert not intraday_gate.in_window(datetime(2024, 1, 10, 14, 30, tzinfo=UTC), (120, 570))


def test_bad_windows_or_naive_timestamp_are_rejected():
    for window in [(960, 570), (570, 570), (-1, 600), (570, 1441), (0.5, 10)]:
        with pytest.raises(ValueError, match="window"):
            intraday_gate.in_window(datetime(2024, 1, 10, tzinfo=UTC), window)
    with pytest.raises(ValueError, match="timezone"):
        intraday_gate.in_window(datetime(2024, 1, 10), (570, 960))
