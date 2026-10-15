from copy import deepcopy
from dataclasses import replace

import pytest
from test_h1_m5_account import SPEC, candles, signal

from indicators.earned_account import simulate
from indicators.regional_account import simulate as frozen_simulate
from indicators.research import Costs
from indicators.research_search import CandleSeries


def test_fork_preserves_full_account_economics_for_unrestricted_control():
    rows = candles(
        [(100, 100.1, 99.9, 100)] * 6
        + [(100, 102.5, 100, 102.2), (102.2, 102.7, 101, 101.2), (101.2, 101.3, 99.9, 100)],
        "M5",
    )
    s = replace(signal(), inversion_time=rows[5].close_time)
    series = CandleSeries(rows)
    old = frozen_simulate([s], series, SPEC, Costs(), None, support_mode="breakout")
    actual = simulate([s], series, SPEC, Costs(), None, support_mode="breakout")
    assert old["trade_count"] == 1
    assert actual == old


def test_original_full_target_fills_before_same_bar_earned_support_can_extend():
    rows = candles([(100, 100.1, 99.9, 100)] * 6 + [(100, 105, 100, 104.6)], "M5")
    s = replace(signal(), inversion_time=rows[5].close_time)
    result = simulate(
        [s],
        CandleSeries(rows),
        SPEC,
        Costs(),
        None,
        support_mode="breakout",
        minimum_extension_r=1,
    )
    t = result["trades"][0]
    assert t["exit_price"] == 104.5
    assert t["exit_reason"] == "take_profit"
    assert not t["management_updates"]
    assert result["balance"] == pytest.approx(10225)


def test_earned_extension_is_not_backdated_and_risk_is_not_reduced():
    rows = candles(
        [(100, 100.1, 99.9, 100)] * 6 + [(100, 102.5, 100, 102.2), (102.2, 109, 102, 108)],
        "M5",
    )
    s = replace(signal(), inversion_time=rows[5].close_time)
    actual = simulate(
        [s],
        CandleSeries(rows),
        SPEC,
        Costs(),
        None,
        support_mode="breakout",
        minimum_extension_r=1,
    )
    t = actual["trades"][0]
    assert t["entry_risk_budget_money"] == t["planned_risk_money"] == 100
    assert t["management_updates"][0]["armed_at"] == rows[6].close_time
    assert t["exit_price"] == 108
    assert actual["balance"] == pytest.approx(10400)
    assert not t["partial_fills"]
    assert t["financing_reserve_points"] == 0
    future = deepcopy(rows)
    future[-1] = replace(future[-1], high=1000, low=1)
    altered = simulate(
        [s],
        CandleSeries(future),
        SPEC,
        Costs(),
        None,
        support_mode="breakout",
        minimum_extension_r=1,
    )
    assert altered["trades"][0]["management_updates"] == t["management_updates"]
