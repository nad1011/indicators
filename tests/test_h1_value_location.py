from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, START, candles, signal

from indicators import h1_value_location
from indicators.h1_m5_limit_entry import ContextTimeline
from indicators.research_search import CandleSeries


def fixture(short=False):
    rows = candles(
        [(105, 105.2, 104.8, 105)] * 6 + [(105, 106.1, 104.9, 106), (106, 112, 105.9, 110)], "M5"
    )
    h1 = candles([(105, 110, 100, 105)] * 12, "H1", START - timedelta(hours=12))
    ctx = dict(direction="long", structure_known_at=START, observed_at=START)
    parent = replace(
        signal(),
        inversion_time=rows[6].close_time,
        entry=106,
        details=signal().details | dict(atr_inversion=2, h1_structure=ctx.copy()),
    )
    if short:
        rows = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in rows
        ]
        h1 = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in h1
        ]
        ctx = ctx | dict(direction="short")
        parent = replace(
            parent,
            direction="short",
            entry=94,
            details=parent.details | dict(h1_structure=ctx.copy()),
        )
    return parent, CandleSeries(rows), h1, ContextTimeline([ctx])


def evaluate(parent, series, h1, timeline, **kwargs):
    return h1_value_location.evaluate(
        parent, series, h1, timeline, SPEC, h1_value_location.ValueRule(**kwargs)
    )


def test_pullback_qualifies_broad_value_but_rejects_after_price_leaves_half():
    parent, series, h1, timeline = fixture()
    assert evaluate(parent, series, h1, timeline, maximum_location=0.75)["allowed"]
    assert evaluate(parent, series, h1, timeline)["reason"] == "outside_h1_value"


@pytest.mark.parametrize("location,close", [(0.5, 105), (0.75, 107.5)])
def test_exact_value_boundary_qualifies_and_one_tick_beyond_rejects(location, close):
    parent, series, h1, timeline = fixture()
    series.bars[6] = replace(
        series.bars[6], open=close - 1, high=close + 0.1, low=close - 1.1, close=close
    )
    assert evaluate(parent, series, h1, timeline, maximum_location=location)["allowed"]
    series.bars[6] = replace(series.bars[6], high=close + 0.2, close=close + 0.1)
    assert not evaluate(parent, series, h1, timeline, maximum_location=location)["allowed"]


def test_short_reflection_preserves_location_and_decision():
    parent, series, h1, timeline = fixture(short=True)
    result = evaluate(parent, series, h1, timeline, maximum_location=0.75)
    assert result["allowed"]
    assert result["evidence"]["directional_location"] == 0.6


def test_forming_h1_future_prices_cannot_change_last_known_range():
    parent, series, h1, timeline = fixture()
    forming = candles([(105, 110, 100, 105)], "H1", START)[0]
    a = evaluate(parent, series, h1 + [forming], timeline, maximum_location=0.75)
    b = evaluate(
        parent, series, h1 + [replace(forming, high=9999, low=1)], timeline, maximum_location=0.75
    )
    assert a == b
    assert a["evidence"]["range_last_close"] == START
    assert a["evidence"]["range_high"] == 110


def test_completed_h1_at_exact_decision_clock_is_available():
    parent, series, h1, _ = fixture()
    clock = parent.inversion_time
    h1 = [replace(b, open_time=b.open_time + timedelta(minutes=35)) for b in h1]
    ctx = dict(direction="long", structure_known_at=START, observed_at=clock)
    parent = replace(parent, details=parent.details | dict(h1_structure=ctx))
    assert (
        evaluate(parent, series, h1, ContextTimeline([ctx]), maximum_location=0.75)["evidence"][
            "range_last_close"
        ]
        == clock
    )


def test_oldest_range_observation_exact_24h_and_immediately_beyond():
    parent, series, _, timeline = fixture()
    start = parent.inversion_time - timedelta(hours=24)
    h1 = candles([(105, 110, 100, 105)], "H1", start) + candles(
        [(105, 110, 100, 105)] * 5, "H1", START - timedelta(hours=5)
    )
    assert evaluate(parent, series, h1, timeline, lookback=6, maximum_location=0.75)["allowed"]
    h1[0] = replace(h1[0], open_time=h1[0].open_time - timedelta(microseconds=1))
    assert (
        evaluate(parent, series, h1, timeline, lookback=6, maximum_location=0.75)["reason"]
        == "stale_h1_range"
    )


def test_observed_range_may_include_prior_closure_without_invented_gap_extrema():
    parent, series, h1, timeline = fixture()
    h1[:6] = [replace(b, open_time=b.open_time - timedelta(hours=2)) for b in h1[:6]]
    result = evaluate(parent, series, h1, timeline, maximum_location=0.75)
    assert result["allowed"]
    assert result["evidence"]["range_observed_closures"] == 1


def test_missing_or_zero_width_h1_range_rejects():
    parent, series, h1, timeline = fixture()
    assert (
        evaluate(parent, series, h1[:5], timeline, lookback=6)["reason"]
        == "insufficient_completed_h1"
    )
    flat = [replace(b, open=100, high=100, low=100, close=100) for b in h1]
    assert evaluate(parent, series, flat, timeline)["reason"] == "zero_width_h1_range"


def test_body_strength_and_h1_alignment_are_required_before_value_entry():
    parent, series, h1, timeline = fixture()
    series.bars[6] = replace(series.bars[6], open=105.1, close=105.5)
    assert evaluate(parent, series, h1, timeline, maximum_location=0.75)["allowed"]
    assert (
        evaluate(parent, series, h1, timeline, maximum_location=0.75, minimum_body_atr=0.5)[
            "reason"
        ]
        == "weak_directional_body"
    )
    series.bars[6] = replace(series.bars[6], open=105.5)
    assert (
        evaluate(parent, series, h1, timeline, maximum_location=0.75)["reason"]
        == "weak_directional_body"
    )
    parent, series, h1, timeline = fixture()
    opposite = timeline.events[0] | dict(direction="short")
    assert not evaluate(parent, series, h1, ContextTimeline([opposite]), maximum_location=0.75)[
        "allowed"
    ]


def test_archived_controls_bypass_new_range_and_context_gates():
    parent, series, _, _ = fixture()
    parent = replace(parent, details=parent.details | dict(h1_structure=None))
    assert evaluate(parent, series, [], ContextTimeline([]), control=True, minimum_body_atr=None)[
        "allowed"
    ]
    assert evaluate(parent, series, [], ContextTimeline([]), control=True, minimum_body_atr=0.5)[
        "allowed"
    ]


def test_selection_preserves_original_ids_and_full_regional_risk():
    from indicators.earned_account import simulate
    from indicators.regional_stop import RegionalRule, transform
    from indicators.research import Costs

    parent, series, h1, timeline = fixture()
    parents = [replace(parent, setup_id="z"), replace(parent, setup_id="a")]
    filtered = h1_value_location.filter_source(
        parents, series, h1, timeline, SPEC, h1_value_location.ValueRule(maximum_location=0.75)
    )
    selected = [
        transform(p, series.bars, SPEC, RegionalRule("swing", 6, 0.05)) for p in filtered["setups"]
    ]
    result = simulate(
        selected, series, SPEC, Costs(), None, stop_mode="regional", minimum_extension_r=1
    )
    assert len(filtered["decisions"]) == 2
    assert result["trade_count"] == 1
    t = result["trades"][0]
    assert t["setup"].details["parent_setup_id"] == "a"
    assert t["entry_risk_budget_money"] == 100
    assert 99 < t["planned_risk_money"] <= 100
    assert t["initial_gross_rr"] > 2
    assert not t["partial_fills"]


@pytest.mark.parametrize(
    "kwargs",
    [dict(lookback=3), dict(maximum_location=0.6), dict(minimum_body_atr=0.2), dict(control=1)],
)
def test_undeclared_policy_rejects(kwargs):
    with pytest.raises(ValueError):
        h1_value_location.ValueRule(**kwargs)
