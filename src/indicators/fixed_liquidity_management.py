"""Immutable TP with liquidity-sweep rejection as the only defensive BE trigger."""

from indicators.selective_be_management import manage as reviewed_manage


def manage(
    state, series, index, spec, support_mode, trailing, minimum_extension_r=1, be_mode="liquidity"
):
    if (
        support_mode != "none"
        or trailing is not False
        or type(minimum_extension_r) is not int
        or minimum_extension_r != 1
        or be_mode != "liquidity"
    ):
        raise ValueError("fixed TP and liquidity-rejection BE required")
    before = state["active_target"]
    reviewed_manage(state, series, index, spec, "none", False, 1, "liquidity")
    assert state["active_target"] == before == state["initial_target"]
