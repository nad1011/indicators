from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, candles, signal

from indicators.local_structure import LocalRule, select
from indicators.research import Costs
from indicators.research_search import CandleSeries


def example(short=False):
    rows = candles([(100, 100.5, 99.5, 100)] * 6 + [(100, 110, 90, 105)], "M5")
    known = rows[5].close_time
    regions = {
        "ifvg": dict(id="f", low=98.1, high=101.9, known_at=known),
        "sweep": dict(id="s", low=94.1, high=105.9, known_at=rows[2].close_time),
        "origin": dict(id="o", low=97.1, high=102.9, known_at=rows[4].close_time),
    }
    setup = replace(
        signal(),
        direction="short" if short else "long",
        inversion_time=known,
        zone_low=98.1,
        zone_high=101.9,
        details=dict(atr_inversion=2, stop_regions=regions),
    )
    return setup, CandleSeries(rows)


def test_nearest_region_is_real_support_and_preserves_parent_atr():
    setup, series = example()
    result = select(setup, series, SPEC, Costs(), LocalRule())
    assert result["allowed"] and result["selected_region"] == "ifvg"
    child = result["setup"]
    assert child.inversion_time == setup.inversion_time
    assert child.details["parent_setup_id"] == setup.setup_id
    assert child.details["atr_inversion"] == 2
    assert child.details["stop_regions"]["regional"]["low"] == 98.1
    assert result["features"]["initial_stop"] == 98
    assert result["features"]["gross_risk_points"] == 2


def test_cost_gate_can_choose_farther_real_region_without_stretching_a_stop():
    setup, series = example()
    costs = Costs(slippage_points=0.5)
    result = select(setup, series, SPEC, costs, LocalRule(maximum_friction_r=0.2))
    assert result["allowed"] and result["selected_region"] == "sweep"
    assert result["features"]["initial_stop"] == 94
    assert result["features"]["entry_price"] == 100.5
    assert result["features"]["friction_points"] == 1
    rejected = {d["name"]: d["reason"] for d in result["candidates"] if not d["allowed"]}
    assert rejected == {"ifvg": "friction_exceeds_policy", "origin": "friction_exceeds_policy"}


def test_compact_gate_rejects_all_regions_without_forcing_a_fill():
    setup, series = example()
    result = select(
        setup,
        series,
        SPEC,
        Costs(slippage_points=0.5),
        LocalRule(maximum_friction_r=0.2, maximum_risk_atr=1.5),
    )
    assert not result["allowed"] and result["setup"] is None
    assert result["reason"] == "no_eligible_local_region"


def test_short_quote_cost_and_region_geometry_are_executable():
    setup, series = example(short=True)
    result = select(setup, series, SPEC, Costs(spread_points=1, slippage_points=0.5), LocalRule())
    assert result["allowed"] and result["selected_region"] == "ifvg"
    assert result["features"]["entry_price"] == 99.5
    assert result["features"]["initial_stop"] == 102
    assert result["features"]["friction_points"] == 2
    assert result["features"]["gross_risk_points"] == 2.5


def test_exact_friction_and_atr_limits_are_inclusive():
    setup, series = example()
    # Entry100,SL98: friction.4 equals.2R and stopdistance2 equals1ATR.
    result = select(
        setup,
        series,
        SPEC,
        Costs(commission_per_lot=0.4 * SPEC.money_per_point),
        LocalRule(maximum_friction_r=0.2, maximum_risk_atr=1.5),
    )
    assert result["allowed"] and result["selected_region"] == "ifvg"
    result = select(setup, series, SPEC, Costs(), LocalRule(maximum_risk_atr=1.5))
    assert result["allowed"]
    # Origin SL97 gives quotedrisk3, exactly1.5 times originalATR2.
    setup = replace(
        setup,
        details=setup.details
        | dict(atr_inversion=2, stop_regions={"origin": setup.details["stop_regions"]["origin"]}),
    )
    result = select(setup, series, SPEC, Costs(), LocalRule(maximum_risk_atr=1.5))
    assert result["allowed"] and result["features"]["gross_risk_points"] == 3


def test_future_invalid_or_breached_regions_never_become_selected():
    setup, series = example()
    regions = {name: dict(r) for name, r in setup.details["stop_regions"].items()}
    regions["ifvg"]["known_at"] += timedelta(minutes=5)
    regions["origin"]["low"] = 110
    setup = replace(setup, details=setup.details | dict(stop_regions=regions))
    result = select(setup, series, SPEC, Costs(), LocalRule())
    assert result["selected_region"] == "sweep"
    assert {c["name"]: c["reason"] for c in result["candidates"] if not c["allowed"]} == {
        "ifvg": "future_stop_region",
        "origin": "invalid_stop_region",
    }
    series.bars[6] = replace(series.bars[6], open=93)
    result = select(setup, series, SPEC, Costs(), LocalRule())
    assert not result["allowed"]


def test_entrybar_and_future_ohlc_are_not_selection_inputs():
    setup, series = example()
    original = select(setup, series, SPEC, Costs(), LocalRule())
    series.bars[6] = replace(series.bars[6], high=10000, low=1, close=999)
    assert select(setup, series, SPEC, Costs(), LocalRule()) == original
    future = candles([(999, 10000, 1, 100)], "M5", series.bars[-1].close_time)
    assert select(setup, CandleSeries(series.bars + future), SPEC, Costs(), LocalRule()) == original


def test_equal_distance_selection_is_canonical_and_missing_next_open_rejects():
    setup, series = example()
    r = dict(setup.details["stop_regions"]["ifvg"])
    setup = replace(setup, details=setup.details | dict(stop_regions={"sweep": r, "ifvg": r}))
    assert select(setup, series, SPEC, Costs(), LocalRule())["selected_region"] == "ifvg"
    reversed_setup = replace(
        setup, details=setup.details | dict(stop_regions={"ifvg": r, "sweep": r})
    )
    assert select(reversed_setup, series, SPEC, Costs(), LocalRule()) == select(
        setup, series, SPEC, Costs(), LocalRule()
    )
    assert not select(setup, CandleSeries(series.bars[:-1]), SPEC, Costs(), LocalRule())["allowed"]
    series.bars[6] = replace(
        series.bars[6], open_time=series.bars[6].open_time + timedelta(minutes=5)
    )
    assert select(setup, series, SPEC, Costs(), LocalRule())["reason"] == "no_contiguous_next_open"


def test_local_selection_keeps_actual_one_percent_account_risk_and_full_tp():
    from indicators.earned_account import simulate

    setup, series = example()
    selected = select(setup, series, SPEC, Costs(), LocalRule())["setup"]
    series.bars[6] = replace(series.bars[6], high=105, low=99.5, close=104.5)
    result = simulate(
        [selected], series, SPEC, Costs(), None, stop_mode="regional", minimum_extension_r=1
    )
    t = result["trades"][0]
    assert t["planned_risk_money"] == t["entry_risk_budget_money"] == 100
    assert t["initial_stop"] == 98
    assert t["exit_price"] == 104.5
    assert result["balance"] == 10225
    assert not t["partial_fills"] and t["financing_reserve_points"] == 0


@pytest.mark.parametrize(
    "kwargs",
    [{"maximum_friction_r": -1}, {"maximum_risk_atr": 0}, {"maximum_friction_r": float("nan")}],
)
def test_invalid_rules_raise(kwargs):
    with pytest.raises(ValueError):
        LocalRule(**kwargs)
