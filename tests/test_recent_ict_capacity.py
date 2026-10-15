from dataclasses import replace
from datetime import timedelta

from test_protected_additions_account import ARGS, SPEC, fixture

from indicators.domain import Candle
from indicators.physical_priority_account import simulate as archived
from indicators.recent_ict_capacity import simulate
from indicators.research import Costs
from indicators.research_search import CandleSeries


def test_all_historical_protected_fields_remain_exact():
    setup, series = fixture()
    args = ARGS | dict(addition_policy="protected_same_direction")
    assert simulate([setup], series, SPEC, Costs(), None, **args) == archived(
        [setup], series, SPEC, Costs(), None, **args
    )


def test_control_uses_physical_priority_without_repurposing_parent_ids():
    setup, series = fixture()
    a = replace(
        setup,
        setup_id="a",
        details=setup.details | dict(parent_setup_id="a-parent", execution_priority="z"),
    )
    b = replace(
        setup,
        setup_id="z",
        details=setup.details | dict(parent_setup_id="z-parent", execution_priority="a"),
    )
    result = simulate(
        [a, b], series, SPEC, Costs(), None, **(ARGS | dict(addition_policy="control"))
    )
    assert result["trades"][0]["setup"].setup_id == "z"
    assert result["trades"][0]["setup"].details["parent_setup_id"] == "z-parent"


def test_six_positions_keep_each_one_percent_and_floor_admission():
    setup, old = fixture()
    start = old.bars[0].open_time
    bars = [
        Candle(setup.symbol, "M5", start + timedelta(minutes=5 * i), 100, 100.1, 99.9, 100)
        for i in range(12)
    ]
    setups = [
        replace(setup, setup_id=str(i), inversion_time=bars[i + 1].open_time) for i in range(7)
    ]
    result = simulate(
        setups,
        CandleSeries(bars),
        SPEC,
        Costs(),
        None,
        **(ARGS | dict(addition_policy="control", maximum_positions=6)),
    )
    assert result["trade_count"] == 6
    assert result["entry_decisions"][-1]["reason"] == "position_capacity"
    for trade in result["trades"]:
        assert trade["planned_risk_money"] <= trade["entry_risk_budget_money"]
        assert trade["entry_risk_budget_money"] == trade["entry_equity"] * 0.01
    limited = simulate(
        setups,
        CandleSeries(bars),
        SPEC,
        Costs(),
        None,
        **(ARGS | dict(addition_policy="control", maximum_positions=6, initial_equity=1000)),
    )
    assert limited["risk_budget_violations"] == 0


def test_unprotected_addition_is_allowed_only_in_declared_control():
    setup, series = fixture()
    second = replace(setup, setup_id="second", inversion_time=series.bars[2].open_time)
    assert (
        simulate(
            [setup, second], series, SPEC, Costs(), None, **(ARGS | dict(addition_policy="control"))
        )["trade_count"]
        == 2
    )
    assert (
        simulate(
            [setup, second],
            series,
            SPEC,
            Costs(),
            None,
            **(ARGS | dict(addition_policy="protected_same_direction")),
        )["trade_count"]
        == 1
    )
