from dataclasses import replace

import pytest
from test_research import bars, setup
from test_research_search import SPEC

from indicators.funded_account_floor import acceptance, account_goals
from indicators.research import Costs
from indicators.research_search import ExitRule, build_episode, simulate_episodes


def test_fixed_floor_accepts_108k_to_96k_while_peak_drawdown_is_reported_separately():
    result = dict(
        max_equity_drawdown_pct_upper=11.111111,
        max_loss_from_initial_pct=4,
        return_pct=4,
        total_r=180,
        trade_count=1293,
        uncertain_trades=0,
        risk_reserve_breaches=0,
    )
    assert acceptance(result)["passed"]
    assert account_goals(result, 1293, 60)["combined_historical_gate"]["passed"]
    assert not acceptance(result | dict(max_loss_from_initial_pct=10.0001))["passed"]
    assert acceptance(result | dict(max_loss_from_initial_pct=10))["passed"]
    assert not acceptance(result | dict(uncertain_trades=1))["passed"]


def test_account_floor_includes_prior_wins_then_floating_loss_in_account_currency():
    data = bars(
        [
            (100, 101, 99, 100),
            (100, 104, 99, 104),
            (100, 101, 99, 100),
            (100, 101, 99, 100),
            (80, 81, 79, 80),
        ]
    )
    winner = build_episode(setup(data), data, SPEC, Costs(), ExitRule(hours=24))
    loser_signal = replace(setup(data), setup_id="loser", inversion_time=data[2].close_time)
    loser = build_episode(loser_signal, data, SPEC, Costs(), ExitRule(hours=24))
    result = simulate_episodes(
        [winner, loser], replace(SPEC, volume_max=5000), initial_equity=100000
    )
    assert result["trades"][0]["equity_after"] == pytest.approx(102000)
    assert result["trades"][1]["risk_money"] == pytest.approx(1020)
    # Win+2000 then adverse gap−10200 =>91800, floor drawdown8.2%, not10.2%.
    assert result["trades"][1]["equity_after"] == pytest.approx(91800)
    assert result["max_loss_from_initial_pct"] == pytest.approx(8.2)
    assert result["max_equity_drawdown_pct_upper"] > 10
    assert acceptance(result, min_trades=1, require_positive_r=False)["reasons"] == [
        "nonpositive_return"
    ]
