from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, START, candles, signal

from indicators.h1_m5_limit_entry import ContextTimeline
from indicators.ifvg_m5_break import BreakRule, PivotBook, confirm, confirmed_source
from indicators.research_search import CandleSeries


def fixture(short=False):
    rows = candles(
        [
            (100, 100.2, 99.8, 100),
            (100, 101, 99.8, 100),
            (100, 100.4, 99.8, 100),
            (100, 100.3, 99.8, 100),
            (100, 100.5, 99.8, 100.4),
            (100.4, 101.2, 100.3, 101.1),
            (101.1, 107, 101, 105),
        ],
        "M5",
    )
    parent = replace(
        signal(), inversion_time=rows[4].close_time, entry=100.4, zone_low=98.1, zone_high=100.1
    )
    if short:
        rows = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in rows
        ]
        parent = replace(
            parent,
            direction="short",
            zone_low=200 - parent.zone_high,
            zone_high=200 - parent.zone_low,
        )
    context = [dict(direction=parent.direction, structure_known_at=START, observed_at=START)]
    return parent, CandleSeries(rows), ContextTimeline(context)


def test_right_bar_confirmation_is_not_available_on_its_own_open():
    _, series, _ = fixture()
    book = PivotBook(series, 1, SPEC)
    assert book.level(2, "long") is None
    assert book.level(3, "long")["price"] == 101
    assert book.level(3, "long")["known_at"] == series.bars[2].close_time
    assert book.level(6, "long") is None  # pivot consumed by bar5's closedbreak.


def test_locked_pivot_break_entry_is_next_open_and_future_does_not_change_it():
    parent, series, timeline = fixture()
    out = confirm(parent, series, timeline, PivotBook(series, 1, SPEC), SPEC, BreakRule())
    assert out["status"] == "confirmed"
    assert out["setup"].inversion_time == series.bars[5].close_time
    assert out["evidence"]["pivot"]["price"] == 101
    assert out["evidence"]["directional_body"] == pytest.approx(0.7)
    assert out["setup"].mss_time == series.bars[5].close_time
    assert out["setup"].details["atr_inversion"] == parent.details["atr_inversion"]
    alternative = CandleSeries(
        series.bars[:-1] + [replace(series.bars[-1], high=10000, low=1, close=999)]
    )
    assert (
        confirm(parent, alternative, timeline, PivotBook(alternative, 1, SPEC), SPEC, BreakRule())
        == out
    )


def test_inversion_bar_itself_can_break_an_already_known_pivot():
    parent, series, timeline = fixture()
    parent = replace(parent, inversion_time=series.bars[5].close_time)
    out = confirm(parent, series, timeline, PivotBook(series, 1, SPEC), SPEC, BreakRule())
    assert out["status"] == "confirmed"
    assert out["evidence"]["bars_after_inversion"] == 0


def test_wick_crossing_or_weak_body_cannot_license_closed_structure_break():
    parent, series, timeline = fixture()
    series.bars[5] = replace(series.bars[5], open=100.6, high=101.5, close=100.9)
    series.bars[6] = replace(series.bars[6], open=101.05, high=101.5, low=100.8, close=101.1)
    out = confirm(parent, series, timeline, PivotBook(series, 1, SPEC), SPEC, BreakRule())
    assert out["status"] == "pending_at_data_end"


def test_short_break_confirmation_is_reflected_and_uses_same_known_pivot():
    parent, series, timeline = fixture(short=True)
    out = confirm(parent, series, timeline, PivotBook(series, 1, SPEC), SPEC, BreakRule())
    assert out["status"] == "confirmed"
    assert out["evidence"]["pivot"]["price"] == 99
    assert out["setup"].entry == 98.9


def test_required_sweep_must_be_earlier_and_fresh():
    parent, series, timeline = fixture()
    rule = BreakRule(sweep_required=True)
    assert (
        confirm(parent, series, timeline, PivotBook(series, 1, SPEC), SPEC, rule)["status"]
        == "missing_recent_sweep"
    )
    parent = replace(
        parent,
        sweep_time=series.bars[4].close_time,
        details=parent.details | dict(sweep=dict(known_at=series.bars[4].close_time)),
    )
    out = confirm(parent, series, timeline, PivotBook(series, 1, SPEC), SPEC, rule)
    assert out["status"] == "confirmed"
    same = replace(
        parent,
        inversion_time=series.bars[5].close_time,
        sweep_time=series.bars[5].close_time,
        details=parent.details | dict(sweep=dict(known_at=series.bars[5].close_time)),
    )
    short_series = CandleSeries(series.bars[:6])
    assert (
        confirm(same, short_series, timeline, PivotBook(short_series, 1, SPEC), SPEC, rule)[
            "status"
        ]
        != "confirmed_no_next_open"
    )


def test_future_pivot_cannot_replace_locked_level_or_supply_missing_pivot():
    parent, series, timeline = fixture()
    early = replace(parent, inversion_time=series.bars[1].close_time)
    assert (
        confirm(early, series, timeline, PivotBook(series, 1, SPEC), SPEC, BreakRule())["status"]
        == "missing_open_known_pivot"
    )
    # New later pivot is much easier, but confirmation keeps inversion's101level.
    series.bars[4] = replace(series.bars[4], high=100.8)
    series.bars[5] = replace(series.bars[5], open=100, high=100.4, low=99.9, close=100.3)
    series.bars[6] = replace(series.bars[6], open=100.3, high=101, low=100.2, close=100.9)
    out = confirm(parent, series, timeline, PivotBook(series, 1, SPEC), SPEC, BreakRule())
    assert out["status"] == "pending_at_data_end"
    assert out["pivot"]["price"] == 101


def test_gap_resets_pivots_and_cancels_pending_confirmation():
    parent, series, timeline = fixture()
    series.bars[5] = replace(
        series.bars[5], open_time=series.bars[5].open_time + timedelta(minutes=5)
    )
    book = PivotBook(series, 1, SPEC)
    assert book.level(5, "long") is None
    assert (
        confirm(parent, series, timeline, book, SPEC, BreakRule())["status"]
        == "missing_bar_cancelled"
    )


@pytest.mark.parametrize(
    "context",
    [
        dict(direction="short", structure_known_at=START, observed_at=START),
        dict(direction="long", structure_known_at=START - timedelta(hours=25), observed_at=START),
        dict(direction="long", structure_known_at=START, observed_at=START + timedelta(hours=1)),
    ],
)
def test_opposite_stale_or_future_h1_cancels(context):
    parent, series, _ = fixture()
    assert (
        confirm(
            parent,
            series,
            ContextTimeline([context]),
            PivotBook(series, 1, SPEC),
            SPEC,
            BreakRule(),
        )["status"]
        == "h1_context_cancelled"
    )


def test_zone_close_invalidates_before_later_break_and_missing_next_open_is_audited():
    parent, series, timeline = fixture()
    series.bars[5] = replace(series.bars[5], low=97.9, close=98)
    assert (
        confirm(parent, series, timeline, PivotBook(series, 1, SPEC), SPEC, BreakRule())["status"]
        == "zone_close_invalidated"
    )
    parent, series, timeline = fixture()
    short_series = CandleSeries(series.bars[:6])
    out = confirm(
        parent, short_series, timeline, PivotBook(short_series, 1, SPEC), SPEC, BreakRule()
    )
    assert out["status"] == "confirmed_no_next_open"
    series.bars[6] = replace(
        series.bars[6], open_time=series.bars[6].open_time + timedelta(minutes=5)
    )
    gap = confirm(parent, series, timeline, PivotBook(series, 1, SPEC), SPEC, BreakRule())
    assert gap["status"] == "confirmed_next_open_gap"
    assert gap["setup"] == out["setup"]


def test_canonical_parent_id_controls_same_clock_selection():
    parent, series, timeline = fixture()
    parents = [replace(parent, setup_id="z"), replace(parent, setup_id="a")]
    result = confirmed_source(parents, series, timeline, SPEC, BreakRule())
    assert len(result["setups"]) == 1
    assert result["setups"][0].details["original_parent_setup_id"] == "a"
    assert sum(d["selected"] for d in result["decisions"]) == 1


def test_parent_id_controls_same_clock_even_when_original_inversions_differ():
    parent, series, timeline = fixture()
    earlier = replace(parent, setup_id="z", inversion_time=series.bars[3].close_time)
    later = replace(parent, setup_id="a")
    result = confirmed_source([earlier, later], series, timeline, SPEC, BreakRule())
    assert len(result["setups"]) == 1
    assert result["setups"][0].details["original_parent_setup_id"] == "a"


def test_exact_tick_and_body_are_inclusive_and_weaker_body_is_not():
    parent, series, timeline = fixture()
    series.bars[5] = replace(series.bars[5], open=100.85, close=101.1)
    result = confirm(parent, series, timeline, PivotBook(series, 1, SPEC), SPEC, BreakRule())
    assert result["status"] == "confirmed"
    assert result["evidence"]["directional_body"] == 0.25
    series.bars[5] = replace(series.bars[5], open=100.86)
    series.bars[6] = replace(series.bars[6], open=100.9, low=100.8, close=100.9)
    result = confirm(parent, series, timeline, PivotBook(series, 1, SPEC), SPEC, BreakRule())
    assert result["status"] == "pending_at_data_end"


def test_sixth_following_close_qualifies_but_seventh_is_expired():
    parent, series, timeline = fixture()
    rows = series.bars[:5] + candles(
        [(100.4, 100.8, 100.2, 100.4)] * 7, "M5", series.bars[5].open_time
    )
    rows[10] = replace(rows[10], open=100.85, high=101.2, close=101.1)
    working = CandleSeries(rows)
    result = confirm(parent, working, timeline, PivotBook(working, 1, SPEC), SPEC, BreakRule())
    assert result["status"] == "confirmed"
    assert result["evidence"]["bars_after_inversion"] == 6
    rows[10], rows[11] = (
        replace(rows[10], open=100.4, close=100.4),
        replace(rows[11], open=100.85, high=101.2, close=101.1),
    )
    working = CandleSeries(rows)
    assert (
        confirm(parent, working, timeline, PivotBook(working, 1, SPEC), SPEC, BreakRule())["status"]
        == "expired"
    )


@pytest.mark.parametrize(
    "kwargs", [dict(pivot_width=0), dict(body_atr=0.1), dict(expiry_bars=0), dict(sweep_required=1)]
)
def test_invalid_declared_rules_reject(kwargs):
    with pytest.raises(ValueError):
        BreakRule(**kwargs)


def test_width_two_pivot_waits_for_both_right_bars_and_expires_after_72_bars():
    rows = candles(
        [(100, 100.1, 99.9, 100)] * 2
        + [(100, 101, 99.9, 100)]
        + [(100, 100.1, 99.9, 100)] * 74,
        "M5",
    )
    book = PivotBook(CandleSeries(rows), 2, SPEC)
    assert book.level(4, "long") is None
    assert book.level(5, "long")["known_at"] == rows[4].close_time
    assert book.level(74, "long")["price"] == 101
    assert book.level(75, "long") is None


def test_h1_current_hour_observation_is_required_at_exact_hour_confirmation():
    parent, series, _ = fixture()
    series = CandleSeries(
        [replace(b, open_time=b.open_time + timedelta(minutes=30)) for b in series.bars]
    )
    parent = replace(parent, inversion_time=series.bars[4].close_time)
    events = [dict(direction="long", structure_known_at=START, observed_at=START)]
    book = PivotBook(series, 1, SPEC)
    assert (
        confirm(parent, series, ContextTimeline(events), book, SPEC, BreakRule())["status"]
        == "h1_context_cancelled"
    )
    events.append(events[0] | dict(observed_at=series.bars[5].close_time))
    assert (
        confirm(parent, series, ContextTimeline(events), book, SPEC, BreakRule())["status"]
        == "confirmed"
    )


def test_confirmed_entry_keeps_regional_stop_full_target_and_one_percent_account_risk():
    from indicators.earned_account import simulate
    from indicators.regional_stop import RegionalRule, transform
    from indicators.research import Costs

    parent, series, timeline = fixture()
    confirmed = confirmed_source([parent], series, timeline, SPEC, BreakRule())["setups"]
    regional = transform(confirmed[0], series.bars, SPEC, RegionalRule("swing", 6, 0.05))
    result = simulate(
        [regional], series, SPEC, Costs(), None, stop_mode="regional", minimum_extension_r=1
    )
    assert result["trade_count"] == 1
    trade = result["trades"][0]
    assert trade["entry_time"] == series.bars[6].open_time
    assert trade["entry_risk_budget_money"] == trade["entry_equity"] * 0.01 == 100
    assert 99 < trade["planned_risk_money"] <= 100
    assert trade["initial_stop"] < min(b.low for b in series.bars[:6])
    assert trade["initial_gross_rr"] > 2
    assert not trade["partial_fills"]
    assert trade["financing_reserve_points"] == 0
    assert trade["exit_reason"] == "take_profit"
    assert result["risk_budget_violations"] == 0
