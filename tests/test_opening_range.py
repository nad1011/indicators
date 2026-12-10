from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from test_h1_m5_account import SPEC, candles


def sample(short=False, summer=False):
    opening = datetime(
        2026, 7 if summer else 1, 6 if summer else 5, 13 if summer else 14, 30, tzinfo=UTC
    )
    start = opening - timedelta(minutes=80)
    rows = [(100, 101, 99, 100)] * 16
    rows += [
        (100, 101, 99, 100),
        (100, 101.5, 99.5, 101),
        (101, 102, 100, 101.5),
        (101.5, 104, 101, 103.5),
    ]
    bars = candles(rows, "M5", start=start)
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    return bars, opening


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("summer", [False, True])
def test_range_closes_before_break_and_cash_open_uses_ny_dst(short, summer):
    from indicators import opening_range as m

    bars, opening = sample(short, summer)
    result = m.scan(bars, [], SPEC, m.RangeRule())
    assert len(result["setups"]) == 1
    setup = result["setups"][0]
    assert setup.direction == ("short" if short else "long")
    assert setup.inversion_time == bars[-1].close_time
    evidence = setup.details["opening_range"]
    assert evidence["start"] == opening
    assert evidence["known_at"] == opening + timedelta(minutes=15)
    event = setup.details["m5_structure"]
    assert "pivot_time" not in event["protected"]
    assert setup.details["stop_regions"]["regional"]["high" if short else "low"] == (
        101 if short else 99
    )


def test_missing_range_bar_is_recorded_not_reconstructed_and_gap_cancels_retest():
    from indicators import opening_range as m

    bars, _ = sample()
    missing = bars[:17] + bars[18:]
    result = m.scan(missing, [], SPEC, m.RangeRule())
    assert result["setups"] == []
    assert any(d["reason"] == "incomplete_or_gapped_session_range" for d in result["decisions"])
    extra = candles(
        [(102, 104, 101.5, 103)], "M5", start=bars[-1].close_time + timedelta(minutes=5)
    )
    assert m.scan(bars + extra, [], SPEC, m.RangeRule("retest"))["setups"] == []


def test_retest_uses_whole_leg_and_one_candidate_per_range_with_prefix_stability():
    from indicators import opening_range as m

    bars, _ = sample()
    extra = candles([(102, 104, 101.5, 103), (103, 106, 102, 105)], "M5", start=bars[-1].close_time)
    rule = m.RangeRule("retest")
    assert m.scan(bars, [], SPEC, rule)["setups"] == []
    prefix = m.scan(bars + extra[:1], [], SPEC, rule)
    full = m.scan(bars + extra, [], SPEC, rule)
    assert len(full["setups"]) == 1
    assert full["setups"] == prefix["setups"]
    assert full["setups"][0].inversion_time == extra[0].close_time
    assert full["setups"][0].details["stop_regions"]["regional"]["high"] == 104


def test_false_break_fades_range_and_two_sided_sweep_is_consumed():
    from indicators import opening_range as m

    bars, _ = sample()
    bars[-1] = replace(bars[-1], open=102.5, high=104, low=100.5, close=101)
    result = m.scan(bars, [], SPEC, m.RangeRule("fade"))
    assert len(result["setups"]) == 1
    assert result["setups"][0].direction == "short"
    bars[-1] = replace(bars[-1], low=98)
    assert m.scan(bars, [], SPEC, m.RangeRule("fade"))["setups"] == []


def test_failed_break_must_close_inside_entire_range():
    from indicators import opening_range as m

    bars, _ = sample()
    bars[-1] = replace(bars[-1], open=102.5, high=104, low=98.95, close=98.95)
    assert m.scan(bars, [], SPEC, m.RangeRule("fade"))["setups"] == []


def test_h1_filter_must_be_completed_and_aligned_at_confirmation():
    from indicators import opening_range as m

    bars, _ = sample()
    context = dict(observed_at=bars[-1].close_time + timedelta(hours=1), slope_direction="long")
    assert m.scan(bars, [context], SPEC, m.RangeRule("break", True))["setups"] == []
    context["observed_at"] = bars[-1].close_time.replace(minute=0)
    assert len(m.scan(bars, [context], SPEC, m.RangeRule("break", True))["setups"]) == 1
