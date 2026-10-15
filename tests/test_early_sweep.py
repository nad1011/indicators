from dataclasses import replace

import pytest
from test_h1_m5_account import SPEC
from test_sweep_reversal import sample


@pytest.mark.parametrize("short", [False, True])
def test_early_sweep_needs_prior_extreme_break_and_protects_two_bar_leg(short):
    from indicators.early_sweep import EarlyRule, scan

    bars = sample(short)[:-1]
    bars[-1] = replace(
        bars[-1],
        high=102 if not short else bars[-1].high,
        low=98 if short else bars[-1].low,
        close=98.5 if short else 101.5,
    )
    result = scan(bars, SPEC, EarlyRule())
    assert len(result["setups"]) == 1
    setup = result["setups"][0]
    assert setup.inversion_time == bars[-1].close_time
    assert setup.direction == ("short" if short else "long")
    region = setup.details["stop_regions"]["regional"]
    assert region["high" if short else "low"] == (104 if short else 96)
    assert setup.details["m5_structure"]["broken"]["formed_at"] == bars[-2].close_time
    assert setup.details["target_r"] == 1.5
    future = sample(short)[-1:]
    assert scan(bars + future, SPEC, EarlyRule())["setups"] == result["setups"]


def test_no_prior_extreme_break_weak_body_and_consumed_pivot_do_not_admit():
    from indicators.early_sweep import EarlyRule, scan

    bars = sample()[:-1]
    assert scan(bars, SPEC, EarlyRule())["setups"] == []
    bars[-1] = replace(bars[-1], high=102, open=101.4, close=101.5)
    assert scan(bars, SPEC, EarlyRule())["setups"] == []


def test_long_only_and_declared_target_and_hold_modes():
    from indicators.early_sweep import EarlyRule, scan

    assert scan(sample(), SPEC, EarlyRule("hold"))["setups"]
    bars = sample(True)[:-1]
    bars[-1] = replace(bars[-1], low=98, close=98.5)
    assert not scan(bars, SPEC, EarlyRule("early", True))["setups"]
    with pytest.raises(ValueError):
        EarlyRule(target_r=0)


@pytest.mark.parametrize("short", [False, True])
def test_isolated_initializer_and_actual_account_accept_modest_target_with_unchanged_risk(short):
    from test_protected_additions_account import fixture
    from test_structure_campaign import tagged

    from indicators.early_sweep_account import initialize, simulate
    from indicators.h1_m5_management import target
    from indicators.research import Costs

    setup, series = fixture()
    setup = tagged(setup, setup.inversion_time)
    if short:
        region = setup.details["stop_regions"]["regional"] | dict(low=100, high=102)
        setup = replace(
            setup,
            direction="short",
            details=setup.details
            | dict(stop_regions=dict(regional=region), campaign_region=region),
        )
    first = series.bars[1]
    state = initialize(setup, first, SPEC, Costs(), None, target_r=1.5, stop_mode="regional")
    assert state["initial_target"] == target(
        state["entry_price"], state["initial_stop"], 1.5, SPEC.tick_size, state["sign"]
    )
    assert state["initial_target"] == state["active_target"]
    assert state["initial_gross_rr"] >= 1.5
    result = simulate(
        [setup],
        series,
        SPEC,
        Costs(),
        None,
        campaign=True,
        target_r=1.5,
        stop_mode="regional",
        maximum_positions=6,
    )
    assert result["trades"][0]["entry_risk_budget_money"] == 100
    assert result["risk_budget_violations"] == 0


def test_isolated_account_two_point_two_five_control_exact_and_invalid_target_rejected():
    from test_protected_additions_account import fixture
    from test_structure_campaign import tagged

    from indicators.early_sweep_account import simulate
    from indicators.research import Costs
    from indicators.structure_campaign_account import simulate as previous

    setup, series = fixture()
    setup = tagged(setup, setup.inversion_time)
    args = dict(campaign=True, target_r=2.25, stop_mode="regional", maximum_positions=6)
    assert simulate([setup], series, SPEC, Costs(), None, **args) == previous(
        [setup], series, SPEC, Costs(), None, **args
    )
    for value in (0, float("nan")):
        with pytest.raises(ValueError):
            simulate([setup], series, SPEC, Costs(), None, **(args | dict(target_r=value)))
