from dataclasses import replace
from datetime import timedelta

import pytest
from test_earned_management import SPEC, state_and_series

from indicators.earned_account import simulate as original
from indicators.research import Costs
from indicators.research_search import CandleSeries
from indicators.selective_be_account import simulate


def fixture():
    state, series = state_and_series(
        [
            (100, 102.5, 100, 102.2),
            (102.2, 102.7, 101, 101.2),
            (101.2, 101.5, 99.5, 100),
            (100, 106, 99.5, 105),
        ]
    )
    bars = [replace(b, open_time=b.open_time + timedelta(hours=12)) for b in series.bars]
    setup = replace(state["setup"], inversion_time=bars[1].open_time)
    return setup, CandleSeries(bars)


def test_either_account_preserves_every_raw_field_of_original_account():
    setup, series = fixture()
    args = dict(maximum_positions=3, support_mode="breakout", trailing=False, minimum_extension_r=1)
    before = original([setup], series, SPEC, Costs(), None, **args)
    after = simulate([setup], series, SPEC, Costs(), None, be_mode="either", **args)
    assert before == after
    assert after["trade_count"] == 1


def test_single_be_policy_changes_actual_exit_without_changing_entry_risk():
    setup, series = fixture()
    args = dict(maximum_positions=3, support_mode="none", trailing=False, minimum_extension_r=1)
    a = simulate([setup], series, SPEC, Costs(), None, be_mode="liquidity", **args)
    b = simulate([setup], series, SPEC, Costs(), None, be_mode="fvg_pullback", **args)
    first, second = a["trades"][0], b["trades"][0]
    assert first["entry_equity"] == second["entry_equity"] == 10000
    assert first["entry_risk_budget_money"] == second["entry_risk_budget_money"] == 100
    assert first["lots"] == second["lots"]
    assert first["initial_stop"] == second["initial_stop"] == 98
    assert first["exit_reason"] == "breakeven_stop" and first["pnl_money"] == 0
    assert second["exit_reason"] == "take_profit" and second["pnl_money"] == 225
    assert not first["partial_fills"] and not second["partial_fills"]


def test_invalid_mode_rejected_at_account_boundary():
    setup, series = fixture()
    with pytest.raises(ValueError):
        simulate([setup], series, SPEC, Costs(), None, be_mode="disabled")
