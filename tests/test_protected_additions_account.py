from dataclasses import replace

import pytest
from test_selective_be_account import SPEC, fixture

from indicators.protected_additions_account import simulate
from indicators.research import Costs
from indicators.research_search import CandleSeries
from indicators.selective_be_account import simulate as original

ARGS = dict(
    maximum_positions=3,
    support_mode="breakout",
    trailing=False,
    minimum_extension_r=1,
    be_mode="liquidity",
)


def test_control_preserves_every_archived_raw_field():
    setup, series = fixture()
    before = original([setup], series, SPEC, Costs(), None, **ARGS)
    assert (
        simulate([setup], series, SPEC, Costs(), None, addition_policy="control", **ARGS) == before
    )


@pytest.mark.parametrize("policy", ["single", "protected_same_direction", "fresh_zone"])
def test_new_policy_rejects_unprotected_repeated_entry_without_early_exit_or_less_risk(policy):
    setup, series = fixture()
    second = replace(
        setup,
        setup_id="second",
        inversion_time=series.bars[2].open_time,
        fvg_time=series.bars[0].open_time,
    )
    out = simulate([setup, second], series, SPEC, Costs(), None, addition_policy=policy, **ARGS)
    assert out["trade_count"] == 1
    trade = out["trades"][0]
    assert trade["entry_risk_budget_money"] == 100
    assert trade["planned_risk_money"] == 100
    assert out["entry_decisions"][1]["reason"] in (
        "single_position_policy",
        "unprotected_same_direction",
        "formation_predates_live_entry",
    )
    base = original([setup], series, SPEC, Costs(), None, **ARGS)["trades"][0]
    assert trade["exit_time"] == base["exit_time"]
    assert trade["pnl_money"] == base["pnl_money"]


def test_intrabar_future_exit_cannot_fund_the_earlier_open_addition():
    setup, series = fixture()
    second = replace(setup, setup_id="second", inversion_time=series.bars[2].open_time)
    alt = list(series.bars)
    alt[2] = replace(alt[2], high=110, close=109)
    a = simulate([setup, second], series, SPEC, Costs(), None, addition_policy="single", **ARGS)
    b = simulate(
        [setup, second], CandleSeries(alt), SPEC, Costs(), None, addition_policy="single", **ARGS
    )
    assert a["entry_decisions"] == b["entry_decisions"]


def test_gap_exit_at_open_releases_capacity_before_same_open_entry():
    setup, series = fixture()
    second = replace(setup, setup_id="second", inversion_time=series.bars[2].open_time)
    bars = list(series.bars)
    bars[2] = replace(bars[2], open=110, high=111, low=109, close=110)
    out = simulate(
        [setup, second], CandleSeries(bars), SPEC, Costs(), None, addition_policy="single", **ARGS
    )
    assert out["trade_count"] == 2
    assert out["trades"][0]["exit_time"] == out["trades"][1]["entry_time"]
    assert out["trades"][1]["entry_risk_budget_money"] == pytest.approx(
        out["trades"][1]["entry_equity"] * 0.01
    )


def test_invalid_policy_rejected():
    setup, series = fixture()
    with pytest.raises(ValueError):
        simulate([setup], series, SPEC, Costs(), None, addition_policy="unlimited", **ARGS)
