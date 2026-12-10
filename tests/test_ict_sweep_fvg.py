from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from test_h1_m5_account import SPEC, START, candles

from indicators.ict_sweep_fvg import PatternRule, scan, window_key


def fixture(short=False):
    rows = [(100, 101, 99, 100)] * 22
    rows[4] = (100, 105, 99, 100)
    rows[8] = (100, 101, 95, 100)
    rows += [
        (100, 101, 94, 100),
        (100, 108, 99.8, 107),
        (107, 109, 106, 107.5),
        (105, 108, 102, 107),
        (107, 112, 106, 111),
    ]
    bars = candles(rows, "M5")
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    events = [
        dict(
            direction="short" if short else "long",
            structure_known_at=START - timedelta(hours=1),
            observed_at=START + timedelta(hours=i),
            protected_level=90 if not short else 110,
        )
        for i in range(4)
    ]
    return bars, events


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("sweep", ["pivot", "range"])
def test_sweep_then_displacement_mss_then_ordinary_fvg_reclaim(short, sweep):
    bars, events = fixture(short)
    result = scan(bars, events, SPEC, PatternRule(sweep))
    assert len(result["setups"]) == 1
    setup = result["setups"][0]
    ev = setup.details["ict_pattern"]
    assert setup.direction == ("short" if short else "long")
    assert setup.sweep_time == bars[22].close_time
    assert setup.mss_time == bars[23].close_time
    assert setup.fvg_time == bars[24].close_time
    assert setup.inversion_time == bars[25].close_time
    assert setup.entry == bars[25].close
    assert ev["sweep"]["level"]["known_at"] <= bars[22].open_time
    assert ev["opposite_level"]["known_at"] <= bars[22].open_time
    assert setup.details["stop_regions"]["pullback"]["low"] == (102 if not short else 92)
    assert setup.details["stop_regions"]["pullback"]["high"] == (108 if not short else 98)
    assert ev["entry_type"] == "completed_retest_then_next_open"


def test_no_sweep_or_same_bar_only_break_cannot_create_sequence():
    bars, events = fixture()
    bars[22] = replace(bars[22], low=99)
    assert scan(bars, events, SPEC, PatternRule())["setups"] == []
    bars, events = fixture()
    bars[22] = replace(bars[22], high=108, close=107)
    bars[23] = replace(bars[23], open=107, low=106, close=107)
    assert scan(bars, events, SPEC, PatternRule())["setups"] == []


def test_future_extremes_and_context_cannot_change_existing_prefix_entries():
    bars, events = fixture()
    original = scan(bars, events, SPEC, PatternRule())
    prefix = scan(bars[:26], events, SPEC, PatternRule())
    assert prefix["setups"] == original["setups"]
    bars[-1] = replace(bars[-1], low=1, high=200, close=10)
    future = dict(
        direction="short",
        structure_known_at=START + timedelta(days=1),
        observed_at=START + timedelta(days=1),
    )
    assert scan(bars, events + [future], SPEC, PatternRule())["setups"] == original["setups"]


def test_gap_or_missing_current_h1_cancels_pending_retest():
    bars, events = fixture()
    bars[25] = replace(bars[25], open_time=bars[25].open_time + timedelta(minutes=5))
    assert scan(bars[:26], events, SPEC, PatternRule())["setups"] == []
    bars, events = fixture()
    assert scan(bars, events[:1], SPEC, PatternRule())["setups"] == []
    opposite = [e | dict(direction="short") for e in events]
    assert scan(bars, opposite, SPEC, PatternRule())["setups"] == []


def test_silver_bullet_uses_new_york_wall_clock_with_dst_and_boundaries():
    winter = datetime(2026, 1, 5, 15, tzinfo=UTC)
    summer = datetime(2026, 7, 6, 14, tzinfo=UTC)
    assert window_key(winter) == "2026-01-05/10"
    assert window_key(summer) == "2026-07-06/10"
    assert window_key(winter + timedelta(hours=1)) is None
    assert window_key(datetime(2026, 1, 5, 8, tzinfo=UTC)) == "2026-01-05/03"
    assert window_key(datetime(2026, 1, 5, 19, tzinfo=UTC)) == "2026-01-05/14"


def test_silver_bullet_rejects_outside_window_even_with_valid_pattern():
    bars, events = fixture()
    assert scan(bars, events, SPEC, PatternRule(window="silver_bullet"))["setups"] == []


def test_invalid_declared_rules_and_nonchronological_data_reject():
    with pytest.raises(ValueError, match="declared"):
        PatternRule("future")
    bars, events = fixture()
    with pytest.raises(ValueError, match="ordered"):
        scan(list(reversed(bars)), events, SPEC, PatternRule())


def test_sweeping_candle_cannot_already_have_closed_through_frozen_opposite_swing():
    bars, events = fixture()
    bars[22] = replace(bars[22], high=108, close=107)
    bars[23] = replace(bars[23], open=107, high=115, low=106, close=114)
    bars[24] = replace(bars[24], open=114, high=116, low=113, close=115)
    bars[25] = replace(bars[25], open=112, high=116, low=110, close=114)
    assert scan(bars, events, SPEC, PatternRule())["setups"] == []


def test_first_weak_break_cannot_be_relabelled_as_later_displacement_mss():
    bars, events = fixture()
    bars[23] = replace(bars[23], open=106.9)
    bars[24] = replace(bars[24], open=107, high=113, low=106, close=112)
    bars[25] = replace(bars[25], open=112, high=114, low=110, close=113)
    bars[26] = replace(bars[26], open=109, high=113, low=109, close=112)
    assert scan(bars, events, SPEC, PatternRule())["setups"] == []


def test_exact_tick_gap_and_strict_close_reclaim_thresholds():
    bars, events = fixture()
    # One exact tick of bullish gap is valid; a smaller gap cannot form.
    bars[24] = replace(bars[24], low=101.1)
    bars[25] = replace(bars[25], open=101.1, low=101.05, close=101.2)
    assert len(scan(bars, events, SPEC, PatternRule())["setups"]) == 1
    bars[24] = replace(bars[24], low=101.099999)
    assert scan(bars, events, SPEC, PatternRule())["setups"] == []


def test_two_sided_liquidity_sweep_cancels_existing_zone_before_entry():
    bars, events = fixture()
    bars[25] = replace(bars[25], low=93, high=110)
    assert scan(bars, events, SPEC, PatternRule("range"))["setups"] == []


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("index", [14, 21])
def test_opposite_pivot_broken_before_sweep_cannot_be_reused_after_return(short, index):
    bars, events = fixture(short)
    bars[index] = replace(
        bars[index],
        high=108 if not short else bars[index].high,
        low=92 if short else bars[index].low,
        close=93 if short else 107,
    )
    assert scan(bars, events, SPEC, PatternRule())["setups"] == []


@pytest.mark.parametrize("short", [False, True])
def test_closed_broken_pivot_during_atr_warmup_is_not_revived(short):
    bars, events = fixture(short)
    if short:
        bars[10] = replace(bars[10], low=92, close=93)
        bars[11] = replace(bars[11], low=92)
    else:
        bars[10] = replace(bars[10], high=108, close=107)
        bars[11] = replace(bars[11], high=108)
    assert scan(bars, events, SPEC, PatternRule())["setups"] == []


@pytest.mark.parametrize("short", [False, True])
def test_already_swept_liquidity_during_atr_warmup_is_consumed(short):
    bars, events = fixture(short)
    for i in (12, 13):
        bars[i] = replace(
            bars[i], high=106 if short else bars[i].high, low=94 if not short else bars[i].low
        )
    assert scan(bars, events, SPEC, PatternRule())["setups"] == []


@pytest.mark.parametrize("delay,allowed", [(10, True), (11, True), (12, False)])
def test_mss_on_twelfth_bar_has_time_to_form_fvg_but_thirteenth_expires(delay, allowed):
    bars, events = fixture()
    waiting = candles([(100, 101, 99, 100)] * delay, "M5", bars[23].open_time)
    later = [replace(b, open_time=b.open_time + timedelta(minutes=5 * delay)) for b in bars[23:]]
    result = scan(bars[:23] + waiting + later, events, SPEC, PatternRule())
    assert bool(result["setups"]) == allowed


@pytest.mark.parametrize("short", [False, True])
def test_any_completed_close_beyond_far_edge_invalidates_even_less_than_one_tick(short):
    bars, events = fixture(short)
    bars[25] = replace(
        bars[25],
        open=95 if short else 105,
        high=99.1 if short else 108,
        low=92 if short else 100.9,
        close=99.05 if short else 100.95,
    )
    assert scan(bars, events, SPEC, PatternRule())["setups"] == []


@pytest.mark.parametrize("short", [False, True])
def test_positive_silver_bullet_path_and_all_prefixes_are_causal(short):
    bars, events = fixture(short)
    shift = timedelta(hours=1)
    bars = [replace(b, open_time=b.open_time + shift) for b in bars]
    events = [
        {k: (v + shift if k in ("observed_at", "structure_known_at") else v) for k, v in e.items()}
        for e in events
    ]
    rule = PatternRule(window="silver_bullet")
    full = scan(bars, events, SPEC, rule)
    assert len(full["setups"]) == 1
    for length in range(1, len(bars) + 1):
        prefix = scan(bars[:length], events, SPEC, rule)
        clock = bars[length - 1].close_time
        assert prefix["setups"] == [s for s in full["setups"] if s.inversion_time <= clock]
        assert prefix["decisions"] == [d for d in full["decisions"] if d["known_at"] <= clock]


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("body,allowed", [(1.3, True), (1.299999, False)])
def test_exact_decimal_half_atr_displacement_equal_and_below(short, body, allowed):
    bars, events = fixture()
    for i in range(9, 22):
        bars[i] = replace(bars[i], high=101.2, low=99)
    bars[22] = replace(bars[22], high=101.8)
    bars[23] = replace(bars[23], open=107 - body, low=105)
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
        events = [e | dict(direction="short") for e in events]
    assert bool(scan(bars, events, SPEC, PatternRule())["setups"]) == allowed
