from dataclasses import replace
from datetime import timedelta

import pytest
from test_earned_management import SPEC, state_and_series

from indicators import protected_additions
from indicators.research import Costs


def live(short=False, fee=0):
    state, series = state_and_series([(100, 101, 99, 100)], Costs(slippage_points=fee), short=short)
    state["lots"] = 1
    return state, series


def admission(states, setup, bar, policy):
    return protected_additions.addition_admission(states, setup, bar, SPEC, policy)


@pytest.mark.parametrize("short", [False, True])
def test_protection_requires_nonnegative_net_stop_including_fill_fee(short):
    state, series = live(short, fee=0.5)
    fee = 0.5
    state["active_stop"] = state["entry_price"] + state["sign"] * fee
    setup = state["setup"]
    at = series.bars[-1]
    assert admission([state], setup, at, "protected_same_direction")["allowed"]
    state["active_stop"] -= state["sign"] * 0.01
    out = admission([state], setup, at, "protected_same_direction")
    assert not out["allowed"]
    assert out["reason"] == "unprotected_same_direction"
    assert out["live_evidence"][0]["net_stop_points"] == pytest.approx(-0.01)


def test_accrued_financing_can_remove_previous_be_protection():
    state, series = live()
    state["active_stop"] = state["entry_price"]
    state["swap"] = {"long": 1, "short": 1, "triple_weekday": 4}
    tomorrow = replace(series.bars[-1], open_time=state["entry_time"] + timedelta(days=1))
    out = admission([state], state["setup"], tomorrow, "protected_same_direction")
    assert not out["allowed"]
    assert out["live_evidence"][0]["financing_points"] == 1


def test_all_same_direction_positions_must_be_protected_and_opposite_is_separate():
    first, series = live()
    second, _ = live()
    other, _ = live(short=True)
    first["active_stop"] = first["entry_price"]
    at = series.bars[-1]
    assert admission([first, other], first["setup"], at, "protected_same_direction")["allowed"]
    assert not admission([first, second, other], first["setup"], at, "protected_same_direction")[
        "allowed"
    ]
    assert admission([other], first["setup"], at, "protected_same_direction")["allowed"]


def test_fresh_zone_must_complete_strictly_after_every_same_direction_entry():
    state, series = live()
    at = series.bars[-1]
    setup = replace(state["setup"], fvg_time=state["entry_time"])
    assert not admission([state], setup, at, "fresh_zone")["allowed"]
    setup = replace(setup, fvg_time=state["entry_time"] + timedelta(minutes=5))
    assert admission([state], setup, at, "fresh_zone")["allowed"]
    later = state | dict(entry_time=setup.fvg_time)
    assert not admission([state, later], setup, at, "fresh_zone")["allowed"]


def test_single_rejects_any_live_direction_control_never_adds_new_gate():
    state, series = live()
    other, _ = live(short=True)
    assert not admission([other], state["setup"], series.bars[-1], "single")["allowed"]
    assert admission([], state["setup"], series.bars[-1], "single")["allowed"]
    assert admission([state], state["setup"], series.bars[-1], "control")["allowed"]


def test_undeclared_policy_rejected():
    state, series = live()
    with pytest.raises(ValueError):
        admission([state], state["setup"], series.bars[-1], "loss_clipped")
