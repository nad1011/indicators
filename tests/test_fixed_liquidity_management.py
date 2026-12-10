from copy import deepcopy
from dataclasses import replace

import pytest
from test_earned_management import SPEC
from test_selective_be_management import event_fixture


@pytest.mark.parametrize("short", [False, True])
def test_fixed_manager_sweep_rejection_moves_be_without_target_change(short):
    from indicators.fixed_liquidity_management import manage

    state, series = event_fixture("liquidity", short)
    tp = state["active_target"]
    for i in (6, 7):
        manage(state, series, i, SPEC, "none", False, 1, "liquidity")
    assert state["active_target"] == tp
    assert state["active_stop"] == 100
    assert [u["kind"] for u in state["management_updates"]] == ["breakeven_stop"]


@pytest.mark.parametrize(
    "kwargs", [dict(support_mode="breakout"), dict(trailing=True), dict(be_mode="either")]
)
def test_fixed_manager_rejects_other_policies_before_mutation(kwargs):
    from indicators.fixed_liquidity_management import manage

    state, series = event_fixture()
    before = deepcopy(state)
    args = dict(support_mode="none", trailing=False, minimum_extension_r=1, be_mode="liquidity")
    with pytest.raises(ValueError):
        manage(state, series, 6, SPEC, **(args | kwargs))
    assert state == before


def test_profit_threshold_or_fvg_rejection_alone_never_moves_be():
    from indicators.fixed_liquidity_management import manage

    for kind in ("liquidity", "fvg_pullback"):
        state, series = event_fixture(kind)
        manage(state, series, 6, SPEC, "none", False, 1, "liquidity")
        assert not state["management_updates"]
        if kind == "fvg_pullback":
            manage(state, series, 7, SPEC, "none", False, 1, "liquidity")
            assert not state["management_updates"]


def test_exact_one_r_close_does_not_arm_later_sweep_be():
    from indicators.fixed_liquidity_management import manage

    state, series = event_fixture()
    series.bars[6] = replace(series.bars[6], close=102, high=102.1)
    manage(state, series, 6, SPEC, "none", False, 1, "liquidity")
    manage(state, series, 7, SPEC, "none", False, 1, "liquidity")
    assert not state["management_updates"]
