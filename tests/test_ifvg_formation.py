from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, START, candles, signal

from indicators import ifvg_formation
from indicators.h1_m5_limit_entry import ContextTimeline
from indicators.pre_entry_sweep import SweepRule
from indicators.pre_entry_sweep import evaluate as baseline
from indicators.research_search import CandleSeries


def fixture(short=False):
    rows = [(100, 101, 99, 100)] * 25
    # Original bearish FVG: older low 99, third high 98, middle body -2.
    rows[17] = (100, 100.5, 97.5, 98)
    rows[18] = (98, 98, 97, 97.5)
    rows[20] = (98, 101, 97.5, 100)
    if short:
        rows = [(200 - o, 200 - low, 200 - high, 200 - c) for o, high, low, c in rows]
    bars = candles(rows, "M5")
    context = dict(
        direction="short" if short else "long",
        structure_known_at=START,
        observed_at=bars[20].close_time.replace(minute=0, second=0, microsecond=0),
    )
    parent = replace(
        signal(),
        direction=context["direction"],
        inversion_time=bars[20].close_time,
        fvg_time=bars[18].close_time,
        zone_low=101 if short else 98,
        zone_high=102 if short else 99,
        entry=bars[20].close,
        details=signal().details | dict(atr_inversion=2, h1_structure=context),
    )
    return parent, CandleSeries(bars), ContextTimeline([context])


def decision(parent, series, timeline, **kwargs):
    return ifvg_formation.evaluate(
        parent, series, timeline, SPEC, ifvg_formation.FormationRule(**kwargs)
    )


@pytest.mark.parametrize("short", [False, True])
def test_real_opposing_formation_uses_pre_middle_atr_and_exact_geometry(short):
    parent, series, timeline = fixture(short)
    out = decision(parent, series, timeline, minimum_body_atr=1, minimum_gap_atr=0.2)
    assert out["allowed"]
    ev = out["evidence"]["formation"]
    assert ev["atr"] == 2
    assert ev["body"] == 2
    assert ev["gap"] == 1
    assert ev["atr_last_close"] == series.bars[16].close_time
    assert ev["middle_close"] == series.bars[17].close_time
    assert ev["known_at"] == parent.fvg_time


@pytest.mark.parametrize("short", [False, True])
def test_body_boundary_inclusive_and_wrong_direction_rejected(short):
    parent, series, timeline = fixture(short)
    assert decision(parent, series, timeline, minimum_body_atr=1)["allowed"]
    series.bars[17] = replace(series.bars[17], close=102 - 0.01 if short else 98 + 0.01)
    assert decision(parent, series, timeline, minimum_body_atr=1)["reason"] == "weak_formation_body"
    series.bars[17] = replace(series.bars[17], close=99.75 if short else 100.25)
    assert (
        decision(parent, series, timeline, minimum_body_atr=0.5)["reason"] == "weak_formation_body"
    )


def test_gap_boundary_uses_exact_width_and_can_qualify_without_body_filter():
    parent, series, timeline = fixture()
    series.bars[18] = replace(series.bars[18], high=98.8)
    parent = replace(parent, zone_low=98.8)
    series.bars[17] = replace(series.bars[17], close=100)
    assert decision(parent, series, timeline, minimum_gap_atr=0.1)["allowed"]
    series.bars[18] = replace(series.bars[18], high=98.81)
    parent = replace(parent, zone_low=98.81)
    assert (
        decision(parent, series, timeline, minimum_gap_atr=0.1)["reason"] == "narrow_formation_gap"
    )


def test_atr_uses_true_range_with_prior_close_and_excludes_middle_and_later():
    parent, series, timeline = fixture()
    series.bars[2] = replace(series.bars[2], high=105, close=105)
    out = decision(parent, series, timeline, minimum_gap_atr=0.1)
    assert out["evidence"]["formation"]["atr"] == pytest.approx(32 / 14)
    series.bars[17] = replace(series.bars[17], high=150, low=50)
    again = decision(parent, series, timeline, minimum_gap_atr=0.1)
    assert again["evidence"]["formation"]["atr"] == out["evidence"]["formation"]["atr"]


@pytest.mark.parametrize("field", ["zone_low", "zone_high", "fvg_time"])
def test_inconsistent_frozen_formation_rejected(field):
    parent, series, timeline = fixture()
    value = (
        parent.fvg_time + timedelta(minutes=5)
        if field == "fvg_time"
        else getattr(parent, field) + 0.01
    )
    assert not decision(replace(parent, **{field: value}), series, timeline, minimum_body_atr=0.5)[
        "allowed"
    ]


def test_missing_history_or_gap_rejected_without_using_future_history():
    parent, series, timeline = fixture()
    series.bars[8] = replace(
        series.bars[8], open_time=series.bars[8].open_time + timedelta(minutes=1)
    )
    assert (
        decision(parent, series, timeline, minimum_body_atr=0.5)["reason"]
        == "noncontiguous_formation_context"
    )
    parent, series, timeline = fixture()
    short_series = CandleSeries(series.bars[5:])
    assert (
        decision(parent, short_series, timeline, minimum_body_atr=0.5)["reason"]
        == "insufficient_formation_history"
    )


def test_future_changes_cannot_change_formation_decision():
    parent, series, timeline = fixture()
    before = decision(parent, series, timeline, minimum_body_atr=0.5)
    series.bars[21] = replace(series.bars[21], high=10000, low=0.01, close=1000)
    assert decision(parent, series, timeline, minimum_body_atr=0.5) == before


def test_control_is_exact_baseline_and_does_not_require_formation_context():
    parent, series, timeline = fixture()
    parent = replace(parent, fvg_time=None)
    assert decision(parent, series, timeline, control=True) == baseline(
        parent, series, timeline, SPEC, SweepRule(control=True, minimum_body_atr=0.5)
    )


def test_filter_preserves_original_parents_and_same_clock_id_order():
    parent, series, timeline = fixture()
    other = replace(parent, setup_id="zz")
    out = ifvg_formation.filter_source(
        [other, parent], series, timeline, SPEC, ifvg_formation.FormationRule(minimum_body_atr=0.5)
    )
    assert out["setups"] == sorted([other, parent], key=lambda p: (p.inversion_time, p.setup_id))
    assert all(
        a is b
        for a, b in zip(
            out["setups"], sorted([other, parent], key=lambda p: p.setup_id), strict=True
        )
    )


def test_undeclared_threshold_rejected():
    with pytest.raises(ValueError):
        ifvg_formation.FormationRule(minimum_body_atr=0.7)
