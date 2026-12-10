from copy import deepcopy
from dataclasses import replace

import pytest
from test_earned_management import SPEC, state_and_series

from indicators.earned_management import manage as original
from indicators.selective_be_management import manage


def event_fixture(kind="liquidity", short=False):
    state, series = state_and_series(
        [(100, 102.5, 100, 102.2), (102.2, 102.7, 101, 101.2)], short=short
    )
    if short:
        series.bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in series.bars
        ]
    if kind == "fvg_pullback":
        if short:
            series.bars[7] = replace(series.bars[7], low=97.6)
            low, high = 98.2, 98.5
        else:
            series.bars[7] = replace(series.bars[7], high=102.4)
            low, high = 101.5, 101.8
        state["continuation_zones"] = [
            dict(id="known-zone", low=low, high=high, known_at=series.bars[4].close_time, index=4)
        ]
    return state, series


@pytest.mark.parametrize("kind", ["liquidity", "fvg_pullback"])
@pytest.mark.parametrize("short", [False, True])
def test_single_selected_trigger_moves_be_and_other_trigger_does_not(kind, short):
    state, series = event_fixture(kind, short)
    other = deepcopy(state)
    rejected = "fvg_pullback" if kind == "liquidity" else "liquidity"
    for s, mode in [(state, kind), (other, rejected)]:
        manage(s, series, 6, SPEC, "none", False, 1, mode)
        manage(s, series, 7, SPEC, "none", False, 1, mode)
    updates = [u for u in state["management_updates"] if u["kind"] == "breakeven_stop"]
    assert len(updates) == 1
    assert updates[0]["evidence"]["be_mode"] == kind
    assert state["active_stop"] == 100
    assert not any(u["kind"] == "breakeven_stop" for u in other["management_updates"])


@pytest.mark.parametrize("mode", ["either", "liquidity", "fvg_pullback"])
def test_same_close_cannot_supply_earlier_threshold_and_exact_one_r_does_not_arm(mode):
    state, series = event_fixture()
    series.bars[6] = replace(series.bars[6], close=102, high=102.1)
    manage(state, series, 6, SPEC, "none", False, 1, mode)
    assert not state["prior_closed_above_one_r"]
    manage(state, series, 7, SPEC, "none", False, 1, mode)
    assert not any(u["kind"] == "breakeven_stop" for u in state["management_updates"])


@pytest.mark.parametrize(
    "support,trailing", [("none", False), ("breakout", False), ("either", True)]
)
def test_either_control_matches_every_state_field_of_original_manager(support, trailing):
    state, series = event_fixture()
    before = deepcopy(state)
    for i in (6, 7):
        original(before, series, i, SPEC, support, trailing, 1)
        manage(state, series, i, SPEC, support, trailing, 1, "either")
    assert state == before


@pytest.mark.parametrize("mode", ["liquidity", "fvg_pullback"])
def test_selected_be_mode_keeps_support_extension_and_zone_inventory(mode):
    state, series = state_and_series([(100, 102.5, 100, 102.2)])
    manage(state, series, 6, SPEC, "breakout", False, 1, mode)
    assert state["active_target"] == 108
    assert state["prior_closed_above_one_r"]
    assert not any(u["kind"] == "breakeven_stop" for u in state["management_updates"])
    assert state["management_updates"][0]["evidence"]["extension_close_r"] > 1


def test_future_prices_cannot_change_earlier_be_or_support_orders():
    state, series = event_fixture()
    other = deepcopy(state)
    alternate = deepcopy(series)
    alternate.bars[7] = replace(alternate.bars[7], high=9999, low=1, close=999)
    manage(state, series, 6, SPEC, "breakout", False, 1, "liquidity")
    manage(other, alternate, 6, SPEC, "breakout", False, 1, "liquidity")
    assert state == other


@pytest.mark.parametrize("mode", ["disabled", "both", None])
def test_invalid_be_mode_is_rejected_before_any_mutation(mode):
    state, series = event_fixture()
    before = deepcopy(state)
    with pytest.raises(ValueError):
        manage(state, series, 6, SPEC, "none", False, 1, mode)
    assert state == before
