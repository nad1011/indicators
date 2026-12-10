from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, START, candles, signal

from indicators import pre_entry_sweep
from indicators.h1_m5_limit_entry import ContextTimeline
from indicators.research_search import CandleSeries


def fixture(short=False, age=3):
    rows = [(100, 101, 99, 100)] * 18
    rows[5] = (100, 101, 98, 100)
    rows[9] = (99.8, 101, 97.9, 100.5)
    i = 9 + age
    if age:
        rows[i] = (100, 101.2, 99.5, 101)
    rows[i + 1] = (rows[i][3], 112, 100, 110)
    bars = candles(rows, "M5")
    ctx = dict(
        direction="long",
        structure_known_at=START,
        observed_at=bars[i].close_time.replace(minute=0, second=0, microsecond=0),
    )
    sweep = dict(
        index=9,
        known_at=bars[9].close_time,
        low=97.9,
        high=101,
        level=dict(
            id="pivot",
            index=5,
            side="low",
            price=98,
            pivot_time=bars[5].close_time,
            known_at=bars[7].close_time,
        ),
    )
    parent = replace(
        signal(),
        inversion_time=bars[i].close_time,
        entry=bars[i].close,
        details=signal().details | dict(atr_inversion=2, h1_structure=ctx.copy(), sweep=sweep),
    )
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
        ctx = ctx | dict(direction="short")
        sweep = sweep | dict(
            low=99, high=102.1, level=sweep["level"] | dict(side="high", price=102)
        )
        parent = replace(
            parent,
            direction="short",
            entry=200 - parent.entry,
            details=parent.details | dict(sweep=sweep, h1_structure=ctx.copy()),
        )
    return parent, CandleSeries(bars), ContextTimeline([ctx])


def outcome(parent, series, timeline, **kwargs):
    return pre_entry_sweep.evaluate(
        parent, series, timeline, SPEC, pre_entry_sweep.SweepRule(**kwargs)
    )


@pytest.mark.parametrize("mode", ["pivot", "range", "either"])
@pytest.mark.parametrize("short", [False, True])
def test_known_rejection_qualifies_in_both_directions(mode, short):
    parent, series, timeline = fixture(short=short)
    d = outcome(parent, series, timeline, mode=mode)
    assert d["allowed"]
    ev = d["evidence"]["selected_sweep"]
    assert ev["known_at"] == START + timedelta(minutes=50)
    assert ev["age_bars"] == 3
    assert ev["kind"] == ("range" if mode == "range" else "pivot")


@pytest.mark.parametrize("maximum", [3, 6])
def test_pivot_sweep_age_inclusive_and_immediately_beyond(maximum):
    parent, series, timeline = fixture(age=maximum)
    assert outcome(parent, series, timeline, maximum_bars=maximum)["allowed"]
    # Next inversion decision occurs one completed bar later; no future event added.
    i = series.by_close[parent.inversion_time]
    ctx = timeline.events[0] | dict(
        observed_at=series.bars[i + 1].close_time.replace(minute=0, second=0, microsecond=0)
    )
    parent = replace(
        parent,
        inversion_time=series.bars[i + 1].close_time,
        details=parent.details | dict(h1_structure=ctx),
    )
    series.bars.append(replace(series.bars[-1], open_time=series.bars[-1].close_time))
    assert not outcome(parent, series, ContextTimeline([ctx]), maximum_bars=maximum)["allowed"]


def test_tick_crossing_is_inclusive_but_close_reclaim_is_strict():
    parent, series, timeline = fixture()
    assert outcome(parent, series, timeline)["allowed"]
    for low, close in [(97.91, 100.5), (97.9, 98)]:
        series.bars[9] = replace(series.bars[9], low=low, close=close)
        sweep = parent.details["sweep"] | dict(low=low)
        parent = replace(parent, details=parent.details | dict(sweep=sweep))
        assert not outcome(parent, series, timeline)["allowed"]


def test_forming_or_late_confirmed_pivot_cannot_justify_sweep():
    parent, series, timeline = fixture()
    sweep = parent.details["sweep"]
    level = sweep["level"] | dict(known_at=series.bars[9].close_time)
    parent = replace(parent, details=parent.details | dict(sweep=sweep | dict(level=level)))
    assert not outcome(parent, series, timeline)["allowed"]
    parent, series, timeline = fixture()
    series.bars[6] = replace(series.bars[6], low=97.9)
    assert not outcome(parent, series, timeline)["allowed"]


def test_sweep_on_inversion_bar_is_completed_and_eligible():
    parent, series, timeline = fixture(age=0)
    assert outcome(parent, series, timeline)["allowed"]
    assert outcome(parent, series, timeline, mode="range")["allowed"]


def test_range_sweep_uses_only_six_prior_completed_bars():
    parent, series, timeline = fixture()
    parent = replace(parent, details=parent.details | dict(sweep=None))
    d = outcome(parent, series, timeline, mode="range")
    assert d["allowed"]
    assert d["evidence"]["selected_sweep"]["level_price"] == 98
    assert d["evidence"]["selected_sweep"]["range_known_at"] == series.bars[9].open_time
    assert not outcome(parent, series, timeline, mode="pivot")["allowed"]


def test_two_sided_range_rejection_is_ambiguous():
    parent, series, timeline = fixture()
    series.bars[9] = replace(series.bars[9], high=101.1)
    assert not outcome(parent, series, timeline, mode="range")["allowed"]


def test_gap_between_pivot_or_range_and_entry_invalidates_sweep():
    parent, series, timeline = fixture()
    series.bars[8] = replace(
        series.bars[8], open_time=series.bars[8].open_time + timedelta(minutes=1)
    )
    assert not outcome(parent, series, timeline)["allowed"]
    assert not outcome(parent, series, timeline, mode="range")["allowed"]


def test_future_prices_do_not_change_decision_and_next_open_gap_rejects():
    parent, series, timeline = fixture()
    d = outcome(parent, series, timeline)
    series.bars[13] = replace(series.bars[13], high=9999, low=1, close=999)
    assert outcome(parent, series, timeline) == d
    series.bars[13] = replace(
        series.bars[13], open_time=series.bars[13].open_time + timedelta(minutes=5)
    )
    assert outcome(parent, series, timeline)["reason"] == "no_contiguous_next_open"


def test_body_and_current_h1_alignment_are_required():
    parent, series, timeline = fixture()
    series.bars[12] = replace(series.bars[12], open=100.9)
    assert outcome(parent, series, timeline)["allowed"]
    assert not outcome(parent, series, timeline, minimum_body_atr=0.5)["allowed"]
    series.bars[12] = replace(series.bars[12], open=101)
    assert not outcome(parent, series, timeline)["allowed"]
    parent, series, timeline = fixture()
    for context in [
        timeline.events[0] | dict(direction="short"),
        timeline.events[0] | dict(structure_known_at=parent.inversion_time + timedelta(seconds=1)),
        timeline.events[0] | dict(observed_at=START - timedelta(hours=1)),
    ]:
        parent = replace(parent, details=parent.details | dict(h1_structure=context))
        assert not outcome(parent, series, ContextTimeline([context]))["allowed"]


def test_controls_bypass_new_sweep_and_h1_gates():
    parent, series, _ = fixture()
    parent = replace(parent, details=parent.details | dict(sweep=None, h1_structure=None))
    assert outcome(parent, series, ContextTimeline([]), control=True, minimum_body_atr=None)[
        "allowed"
    ]
    assert outcome(parent, series, ContextTimeline([]), control=True, minimum_body_atr=0.5)[
        "allowed"
    ]


def test_original_parent_ids_flow_to_full_regional_risk_trade():
    from indicators.earned_account import simulate
    from indicators.regional_stop import RegionalRule, transform
    from indicators.research import Costs

    parent, series, timeline = fixture()
    selected = pre_entry_sweep.filter_source(
        [replace(parent, setup_id="z"), replace(parent, setup_id="a")],
        series,
        timeline,
        SPEC,
        pre_entry_sweep.SweepRule(),
    )
    transformed = [
        transform(p, series.bars, SPEC, RegionalRule("swing", 6, 0.05)) for p in selected["setups"]
    ]
    result = simulate(
        transformed, series, SPEC, Costs(), None, stop_mode="regional", minimum_extension_r=1
    )
    t = result["trades"][0]
    assert len(selected["decisions"]) == 2 and result["trade_count"] == 1
    assert t["setup"].details["parent_setup_id"] == "a"
    assert t["entry_risk_budget_money"] == 100 and 99 < t["planned_risk_money"] <= 100
    assert t["initial_gross_rr"] > 2 and not t["partial_fills"]
    assert t["financing_reserve_points"] == 0


@pytest.mark.parametrize(
    "kwargs",
    [dict(mode="unknown"), dict(maximum_bars=4), dict(minimum_body_atr=0.2), dict(control=1)],
)
def test_undeclared_rules_rejected(kwargs):
    with pytest.raises(ValueError):
        pre_entry_sweep.SweepRule(**kwargs)
