from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from test_h1_m5_account import SPEC, START, candles, signal

from indicators import fresh_impulse
from indicators.h1_m5_limit_entry import ContextTimeline
from indicators.research_search import CandleSeries


def fixture(start=START, short=False):
    rows = candles(
        [(100, 100.4, 99.9, 100.1)] * 6 + [(100, 102, 99.9, 101.5), (101.5, 107, 101.4, 105)],
        "M5",
        start,
    )
    context = dict(
        direction="long",
        structure_known_at=start,
        observed_at=rows[6].close_time.replace(minute=0, second=0, microsecond=0),
    )
    parent = replace(
        signal(),
        inversion_time=rows[6].close_time,
        fvg_time=rows[2].close_time,
        entry=101.5,
        details=signal().details | dict(atr_inversion=2, h1_structure=context.copy()),
    )
    if short:
        rows = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in rows
        ]
        context = context | dict(direction="short")
        parent = replace(
            parent, direction="short", details=parent.details | dict(h1_structure=context.copy())
        )
    return parent, CandleSeries(rows), ContextTimeline([context])


def outcome(parent, series, timeline, **kwargs):
    return fresh_impulse.evaluate(parent, series, timeline, SPEC, fresh_impulse.FreshRule(**kwargs))


def test_policy_selects_unchanged_parent_without_outcome_fitted_tier():
    parent, series, timeline = fixture()
    result = fresh_impulse.filter_source(
        [parent], series, timeline, SPEC, fresh_impulse.FreshRule()
    )
    assert result["setups"] == [parent]
    assert result["decisions"][0]["allowed"]
    assert parent.tier is None


def test_exact_body_and_close_quarter_boundaries_are_inclusive():
    parent, series, timeline = fixture()
    series.bars[6] = replace(series.bars[6], open=100.5, low=100, high=102, close=101.5)
    assert outcome(parent, series, timeline)["allowed"]
    series.bars[6] = replace(series.bars[6], open=100.51)
    assert outcome(parent, series, timeline)["reason"] == "weak_directional_body"
    series.bars[6] = replace(series.bars[6], open=100.4, close=101.49)
    assert outcome(parent, series, timeline)["reason"] == "weak_close_location"


def test_short_reflection_qualifies_equally():
    parent, series, timeline = fixture(short=True)
    result = outcome(parent, series, timeline)
    assert result["allowed"]
    assert result["evidence"]["directional_body"] == 1.5


@pytest.mark.parametrize("hours", [4, 8])
def test_structure_age_exact_boundary_and_immediately_beyond(hours):
    parent, series, _ = fixture()
    clock = parent.inversion_time
    context = parent.details["h1_structure"] | dict(
        observed_at=clock.replace(minute=0, second=0, microsecond=0),
        structure_known_at=clock - timedelta(hours=hours),
    )
    parent = replace(parent, details=parent.details | dict(h1_structure=context))
    assert outcome(parent, series, ContextTimeline([context]), maximum_h1_hours=hours)["allowed"]
    stale = context | dict(
        structure_known_at=context["structure_known_at"] - timedelta(microseconds=1)
    )
    parent = replace(parent, details=parent.details | dict(h1_structure=stale))
    assert (
        outcome(parent, series, ContextTimeline([stale]), maximum_h1_hours=hours)["reason"]
        == "stale_h1_structure"
    )


def test_future_opposite_missing_or_unobserved_current_hour_h1_cannot_qualify():
    parent, series, timeline = fixture()
    original = timeline.events[0]
    for ctx in [
        original | dict(structure_known_at=parent.inversion_time + timedelta(seconds=1)),
        original | dict(direction="short"),
        original | dict(observed_at=START - timedelta(hours=1)),
    ]:
        modified = replace(parent, details=parent.details | dict(h1_structure=ctx))
        assert not outcome(modified, series, ContextTimeline([ctx]))["allowed"]
    assert not outcome(parent, series, ContextTimeline([]))["allowed"]


def test_zone_age_inclusive_and_gap_or_future_zone_rejected():
    parent, series, timeline = fixture()
    parent = replace(parent, fvg_time=series.bars[0].close_time)
    assert outcome(parent, series, timeline)["allowed"]
    extra = replace(parent, fvg_time=series.bars[0].open_time)
    assert not outcome(extra, series, timeline)["allowed"]
    future = replace(parent, fvg_time=series.bars[7].close_time)
    assert outcome(future, series, timeline)["reason"] == "future_fvg"
    series.bars[3] = replace(
        series.bars[3], open_time=series.bars[3].open_time + timedelta(minutes=1)
    )
    assert outcome(parent, series, timeline)["reason"] == "noncontiguous_fvg_history"


def test_relaxed_body_requires_positive_body_and_still_strong_close():
    parent, series, timeline = fixture()
    series.bars[6] = replace(series.bars[6], open=101.4)
    assert outcome(parent, series, timeline, minimum_body_atr=0)["allowed"]
    series.bars[6] = replace(series.bars[6], open=101.5)
    assert (
        outcome(parent, series, timeline, minimum_body_atr=0)["reason"] == "weak_directional_body"
    )


@pytest.mark.parametrize("month,utc_hour", [(1, 14), (7, 13)])
def test_ny_cash_session_opens_at_0930_including_dst(month, utc_hour):
    # Jan5/Jul6 2026 are Mondays; entry from lastclosedbar occurs exactly09:30NY.
    day = 5 if month == 1 else 6
    entry = datetime(2026, month, day, utc_hour, 30, tzinfo=UTC)
    parent, series, timeline = fixture(entry - timedelta(minutes=35))
    assert outcome(parent, series, timeline, ny_cash_only=True)["allowed"]
    parent, series, timeline = fixture(entry - timedelta(minutes=40))
    assert (
        outcome(parent, series, timeline, ny_cash_only=True)["reason"] == "outside_ny_cash_session"
    )


def test_ny_cash_session_excludes_1600_and_weekends():
    for entry in [datetime(2026, 7, 6, 20, tzinfo=UTC), datetime(2026, 7, 4, 14, tzinfo=UTC)]:
        parent, series, timeline = fixture(entry - timedelta(minutes=35))
        # Ensure an observed currenthour H1 snapshot for this synthetic fixture.
        context = timeline.events[0] | dict(
            observed_at=entry.replace(minute=0, second=0, microsecond=0)
        )
        parent = replace(parent, details=parent.details | dict(h1_structure=context))
        assert (
            outcome(parent, series, ContextTimeline([context]), ny_cash_only=True)["reason"]
            == "outside_ny_cash_session"
        )


def test_future_prices_do_not_change_qualification_and_next_open_gap_rejects():
    parent, series, timeline = fixture()
    original = outcome(parent, series, timeline)
    series.bars[7] = replace(series.bars[7], high=9999, low=1, close=999)
    assert outcome(parent, series, timeline) == original
    series.bars[7] = replace(
        series.bars[7], open_time=series.bars[7].open_time + timedelta(minutes=5)
    )
    assert outcome(parent, series, timeline)["reason"] == "no_contiguous_next_open"


def test_archived_control_body_filter_preserves_old_behavior_without_new_gates():
    parent, series, _ = fixture()
    parent = replace(parent, fvg_time=None, details=parent.details | dict(h1_structure=None))
    assert outcome(parent, series, ContextTimeline([]), control=True)["allowed"]
    series.bars[6] = replace(series.bars[6], open=101.4)
    assert not outcome(parent, series, ContextTimeline([]), control=True)["allowed"]
    assert outcome(parent, series, ContextTimeline([]), control=True, minimum_body_atr=None)[
        "allowed"
    ]


@pytest.mark.parametrize(
    "kwargs",
    [
        dict(maximum_h1_hours=3),
        dict(maximum_fvg_bars=7),
        dict(minimum_close_location=0.6),
        dict(ny_cash_only=1),
    ],
)
def test_undeclared_rules_reject(kwargs):
    with pytest.raises(ValueError):
        fresh_impulse.FreshRule(**kwargs)


def test_quality_selection_flows_into_actual_one_percent_regional_trade():
    from indicators.earned_account import simulate
    from indicators.regional_stop import RegionalRule, transform
    from indicators.research import Costs

    parent, series, timeline = fixture()
    result = fresh_impulse.filter_source(
        [parent], series, timeline, SPEC, fresh_impulse.FreshRule()
    )
    regional = transform(result["setups"][0], series.bars, SPEC, RegionalRule("swing", 6, 0.05))
    account = simulate(
        [regional], series, SPEC, Costs(), None, stop_mode="regional", minimum_extension_r=1
    )
    trade = account["trades"][0]
    assert trade["entry_time"] == parent.inversion_time
    assert trade["entry_risk_budget_money"] == trade["entry_equity"] * 0.01 == 100
    assert 99 < trade["planned_risk_money"] <= 100
    assert trade["initial_stop"] < min(b.low for b in series.bars[1:7])
    assert trade["initial_gross_rr"] > 2
    assert trade["financing_reserve_points"] == 0
    assert not trade["partial_fills"]
    assert trade["exit_reason"] == "take_profit"
