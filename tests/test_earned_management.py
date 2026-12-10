from copy import deepcopy
from dataclasses import replace
from decimal import Decimal

import pytest
from test_h1_m5_management import SPEC, candles, signal

from indicators.earned_management import manage
from indicators.regional_account import initialize
from indicators.research import Costs
from indicators.research_search import CandleSeries


def state_and_series(tail, costs=None, short=False):
    rows = candles([(100, 100.1, 99.9, 100)] * 6 + tail, "M5")
    setup = signal()
    if short:
        setup = replace(
            setup,
            direction="short",
            details=setup.details
            | dict(
                stop_regions={
                    "ifvg": dict(id="z", low=101, high=101.9, known_at=setup.inversion_time),
                }
            ),
        )
    state = initialize(setup, rows[1], SPEC, costs or Costs(), None)
    state["entry_index"] = 1
    return state, CandleSeries(rows)


@pytest.mark.parametrize("minimum,first_close,last_close", [(1, 102, 102.2), (2, 104, 104.2)])
def test_extension_requires_strict_current_closed_quote_threshold(minimum, first_close, last_close):
    state, series = state_and_series(
        [
            (100, first_close + 0.1, 100, first_close),
            (last_close - 0.6, last_close + 0.1, last_close - 0.6, last_close),
        ]
    )
    manage(state, series, 6, SPEC, "breakout", False, minimum)
    assert state["active_target"] == 104.5
    assert not state["management_updates"]
    manage(state, series, 7, SPEC, "breakout", False, minimum)
    assert state["active_target"] == 108
    extension = state["management_updates"][0]
    assert extension["armed_at"] == series.bars[7].close_time
    assert extension["evidence"]["minimum_extension_r"] == minimum
    assert extension["evidence"]["extension_close_r"] > minimum


def test_retraced_support_cannot_reuse_an_earlier_one_r_crossing():
    state, series = state_and_series(
        [
            (100, 102.4, 100, 102.2),
            (100.5, 101.6, 100.5, 101.5),
        ]
    )
    manage(state, series, 6, SPEC, "none", False, 1)
    assert state["prior_closed_above_one_r"]
    # A fresh supportive continuation FVG below1R must not inherit the old close.
    state["active_target"] = 104.5
    series.bars[5] = replace(series.bars[5], open=100, close=100, high=100.1)
    from indicators.h1_m5_management import observe

    assert observe(state, series, 7, SPEC, "continuation_fvg", False)["supported"]
    manage(state, series, 7, SPEC, "continuation_fvg", False, 1)
    assert state["active_target"] == 104.5


def test_short_threshold_uses_executable_ask_close():
    state, series = state_and_series([(100, 100, 97.4, 97.5)], Costs(spread_points=1), short=True)
    manage(state, series, 6, SPEC, "breakout", False, 1)
    assert state["initial_stop"] == 102
    assert state["active_target"] == 95.5
    assert not state["management_updates"]
    assert not state["prior_closed_above_one_r"]


def test_decimal_price_exactly_one_r_does_not_extend_from_float_roundoff():
    state, series = state_and_series([(100, 102.3, 100, 102.2)])
    first = replace(series.bars[1], open=100.1)
    series.bars[1] = first
    state = initialize(signal(), first, SPEC, Costs(), None)
    state["entry_index"] = 1
    # Entry100.1, SL98.0: close102.2 is exactly1R in quoted decimal prices.
    manage(state, series, 6, SPEC, "breakout", False, 1)
    assert state["active_target"] == 104.9
    assert not state["management_updates"]
    assert not state["prior_closed_above_one_r"]


@pytest.mark.parametrize("minimum", [1, 2])
@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("historical", [False, True])
def test_exact_quoted_fill_threshold_with_spread_and_slippage(minimum, short, historical):
    costs = Costs(
        spread_points=0.02 if historical else 1.52,
        slippage_points=0.13,
        use_historical_spread=historical,
    )
    state, series = state_and_series([], short=short)
    spec = replace(SPEC, point=0.1)
    first = replace(series.bars[1], open=100.1, spread=15)
    series.bars[1] = first
    setup = state["setup"]
    state = initialize(setup, first, spec, costs, None)
    state["entry_index"] = 1
    # Hand-derived fills: long101.75/SL98; short99.97/SL102.
    exact_bid = (
        {1: "96.42", 2: "94.39"}[minimum]
        if short
        else {1: "105.50", 2: "109.25"}[minimum]
    )
    value = float(exact_bid)
    rows = candles([(100, 100.1, 99.9, 100)] * 6 + [(100, 110, 94, value)], "M5")
    series = CandleSeries([replace(b, spread=15) for b in rows])
    series.bars[1] = first
    from indicators.h1_m5_management import observe

    assert observe(state, series, 6, spec, "breakout", False)["supported"]
    initial = state["active_target"]
    manage(state, series, 6, spec, "breakout", False, minimum)
    assert state["active_target"] == initial
    assert not any(u["kind"] == "supported_target_extension" for u in state["management_updates"])
    # One quote increment beyond the threshold must qualify in either direction.
    next_bid = float(Decimal(exact_bid) + Decimal("-0.1" if short else "0.1"))
    series.bars[6] = replace(series.bars[6], close=next_bid)
    manage(state, series, 6, spec, "breakout", False, minimum)
    assert any(u["kind"] == "supported_target_extension" for u in state["management_updates"])


def test_decimal_exact_two_r_regional_stop_does_not_arm_trailing():
    state, series = state_and_series([(105, 105.5, 104.5, 105.3)])
    first = replace(series.bars[1], open=100.1)
    series.bars[1] = first
    state = initialize(signal(), first, SPEC, Costs(), None)
    state["entry_index"] = 1
    state["active_target"] = 110
    series.bars[4] = replace(series.bars[4], open=104, high=104.4, low=103.9, close=104.1)
    series.bars[5] = replace(series.bars[5], open=104.1, high=105.2, low=104, close=105.1)
    from indicators.h1_m5_management import observe

    event = observe(state, series, 6, SPEC, "either", True)
    assert event["supported"] and event["new_zone"]["low"] == 104.4
    # FVG104.4 minus0.1buffer gives SL104.3: exactly2R from100.1/SL98.
    manage(state, series, 6, SPEC, "either", True, 2)
    assert not any(u["kind"] == "trailing_stop" for u in state["management_updates"])


def test_be_remains_conditional_and_independent_of_extension_two_r_requirement():
    state, series = state_and_series(
        [
            (100, 102.5, 100, 102.2),
            (102.2, 102.7, 101, 101.2),
        ]
    )
    manage(state, series, 6, SPEC, "none", False, 2)
    assert not state["management_updates"]
    manage(state, series, 7, SPEC, "breakout", False, 2)
    assert state["management_updates"][0]["kind"] == "breakeven_stop"
    assert state["active_stop"] == 100
    assert state["active_target"] == 104.5


def test_same_bar_initial_tp_fills_before_possible_extension():
    from indicators.h1_m5_management import process_bar

    state, series = state_and_series([(100, 105, 100, 104.6)])
    fill = process_bar(state, series.bars[6], SPEC)
    assert fill["exit"] and state["exit_reason"] == "take_profit"
    assert state["exit_price"] == 104.5
    assert not state["management_updates"]


def test_baseline_delegation_and_future_perturbation_preserve_earlier_orders():
    from indicators.h1_m5_management import manage as frozen_manage

    state, series = state_and_series(
        [
            (100, 102.5, 100, 102.2),
            (102.2, 102.7, 101, 101.2),
        ]
    )
    old = deepcopy(state)
    frozen_manage(old, series, 6, SPEC, "breakout", False)
    manage(state, series, 6, SPEC, "breakout", False, None)
    assert state == old
    a, series = state_and_series([(100, 102.5, 100, 102.2), (102.2, 103, 102, 102.3)])
    b = deepcopy(a)
    alternative = CandleSeries(series.bars[:-1] + [replace(series.bars[-1], high=1000, low=1)])
    manage(a, series, 6, SPEC, "breakout", False, 1)
    manage(b, alternative, 6, SPEC, "breakout", False, 1)
    assert a == b


def test_trailing_still_requires_support_and_locks_more_than_two_r():
    state, series = state_and_series(
        [
            (104.9, 105.2, 104.5, 105),
        ]
    )
    series.bars[4] = replace(series.bars[4], open=104, high=104.2, low=103.9, close=104.1)
    series.bars[5] = replace(series.bars[5], open=104.1, high=105, low=104, close=104.9)
    state["active_target"] = 108
    manage(state, series, 6, SPEC, "either", True, 2)
    trailing = [u for u in state["management_updates"] if u["kind"] == "trailing_stop"]
    assert trailing
    assert trailing[0]["stop"] == 104.1
    assert (trailing[0]["stop"] - state["entry_price"]) / state["gross_risk_points"] > 2
