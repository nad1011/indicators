from dataclasses import replace

import pytest
from test_breaker import sample
from test_h1_m5_account import SPEC as BREAKER_SPEC
from test_protected_additions_account import ARGS, SPEC, fixture

from indicators.breaker import BreakerRule
from indicators.breaker import scan as original_scan
from indicators.breaker_confirmation import ConfirmationRule, scan
from indicators.breaker_execution_priority import prioritize
from indicators.physical_priority_account import simulate
from indicators.protected_additions_account import simulate as original_account
from indicators.research import Costs


@pytest.mark.parametrize("short", [False, True])
def test_physical_priority_matches_old_breaker_for_every_confirmation_policy(short):
    bars, contexts = sample(short)
    old = original_scan(bars, contexts, BREAKER_SPEC, BreakerRule("near"))["setups"][0]
    assert prioritize(old).details["execution_priority"] == old.setup_id
    for timing in ("failure_and_entry", "entry_only"):
        for body in (0, 0.5):
            new = scan(bars, contexts, BREAKER_SPEC, ConfirmationRule(timing, body))["setups"][0]
            tagged = prioritize(new)
            assert tagged.details["execution_priority"] == old.setup_id
            assert tagged.setup_id == new.setup_id and tagged.stop_loss == new.stop_loss
            assert {
                k: v for k, v in tagged.details.items() if k != "execution_priority"
            } == new.details


def test_same_clock_actual_entry_uses_priority_and_preserves_parent_ids():
    setup, series = fixture()
    first = replace(
        setup,
        setup_id="a-child",
        details=setup.details | dict(parent_setup_id="a-parent", execution_priority="z"),
    )
    second = replace(
        setup,
        setup_id="z-child",
        details=setup.details | dict(parent_setup_id="z-parent", execution_priority="a"),
    )
    args = ARGS | dict(addition_policy="single")
    historical = original_account([first, second], series, SPEC, Costs(), None, **args)
    assert historical["trades"][0]["setup"].setup_id == "a-child"
    for candidates in ([first, second], [second, first]):
        result = simulate(candidates, series, SPEC, Costs(), None, **args)
        assert result["trade_count"] == 1
        chosen = result["trades"][0]
        assert chosen["setup"].setup_id == "z-child"
        assert chosen["setup"].details["parent_setup_id"] == "z-parent"
        assert chosen["pnl_money"] == historical["trades"][0]["pnl_money"]
        assert chosen["planned_risk_money"] == 100


def test_untagged_account_retains_every_historical_field():
    setup, series = fixture()
    args = ARGS | dict(addition_policy="protected_same_direction")
    assert simulate([setup], series, SPEC, Costs(), None, **args) == original_account(
        [setup], series, SPEC, Costs(), None, **args
    )
