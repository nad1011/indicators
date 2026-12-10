from indicators.minute_history_validation import compare_minutes


def records(count=5):
    return [
        dict(time=1704067200 + 60 * i, open=100 + i, high=102 + i, low=99 + i, close=101 + i)
        for i in range(count)
    ]


def aggregate(rows):
    return dict(
        time=rows[0]["time"],
        open=rows[0]["open"],
        high=max(r["high"] for r in rows),
        low=min(r["low"] for r in rows),
        close=rows[-1]["close"],
    )


def test_exact_five_and_sixty_minute_aggregates():
    for count in (5, 60):
        rows = records(count)
        result = compare_minutes(rows, aggregate(rows), count)
        assert result["status"] == "matched"
        assert result["minutes_present"] == count


def test_future_hour_extremes_or_close_in_five_minute_bar_are_mismatches():
    rows = records(60)
    result = compare_minutes(rows, aggregate(rows), 5)
    assert result["status"] == "ohlc_mismatch"
    assert set(result["different_fields"]) == {"high", "close"}


def test_missing_minutes_are_not_interpolated_or_ignored():
    rows = records()
    result = compare_minutes(rows[:1] + rows[2:], aggregate(rows), 5)
    assert result["status"] == "missing_minutes"
    assert result["missing_times"] == [rows[1]["time"]]


def test_duplicate_minute_clock_is_invalid_even_if_values_equal():
    rows = records()
    assert compare_minutes(rows + [rows[0]], aggregate(rows), 5)["status"] == "invalid_minute_data"


def test_nonminute_clock_and_invalid_geometry_are_invalid():
    rows = records()
    bad = [dict(r) for r in rows]
    bad[1]["time"] += 1
    assert compare_minutes(bad, aggregate(rows), 5)["status"] == "invalid_minute_data"
    bad = [dict(r) for r in rows]
    bad[1]["high"] = 1
    assert compare_minutes(bad, aggregate(rows), 5)["status"] == "invalid_minute_data"


def test_complete_flat_minutes_are_valid_and_outside_minutes_do_not_enter_aggregate():
    rows = [
        dict(time=1704067200 + 60 * i, open=100, high=100, low=100, close=100) for i in range(6)
    ]
    rows[-1]["high"] = 200
    assert compare_minutes(rows, aggregate(rows[:5]), 5)["status"] == "matched"


def test_incomplete_endpoint_and_missing_whole_block_remain_visible():
    rows = records()
    assert compare_minutes([], aggregate(rows), 5)["missing_times"] == [r["time"] for r in rows]
    assert compare_minutes(rows[:3], aggregate(rows), 5)["status"] == "missing_minutes"
