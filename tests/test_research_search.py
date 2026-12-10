from dataclasses import replace
from datetime import timedelta

import pytest
from test_research import bars, setup

from indicators import research_search as search
from indicators.domain import SymbolSpec
from indicators.research import Costs

SPEC = SymbolSpec(
    tick_size=0.01,
    tick_value=0.01,
    point=0.01,
    volume_min=0.01,
    volume_max=500,
    volume_step=0.01,
    account_currency="USD",
    economics_verified=True,
)


def test_positive_account_return_does_not_imply_positive_total_r():
    result = dict(
        max_equity_drawdown_pct_upper=1,
        max_loss_from_initial_pct=1,
        return_pct=0.03,
        total_r=-0.3,
        trade_count=2,
        uncertain_trades=0,
    )
    gate = search.acceptance(result, min_trades=1, require_positive_r=True)
    assert not gate["passed"]
    assert "nonpositive_total_r" in gate["reasons"]


def test_equity_drawdown_includes_floating_profit_then_reversal():
    data = bars([(100, 101, 99, 100), (100, 109, 99, 100), (100, 101, 90, 90)])
    signal = setup(data, stop_loss=90, take_profit=120)
    episode = search.build_episode(signal, data, SPEC, Costs(), search.ExitRule(hours=24))
    result = search.simulate_episodes([episode], SPEC)
    # 10 lots, equity reaches 10090 then falls to 9900: 190/10090.
    assert result["max_equity_drawdown_pct_upper"] == pytest.approx(1.883052527)
    assert result["return_pct"] == pytest.approx(-1)
    assert result["trades"][0]["risk_money"] == pytest.approx(100)


def test_normal_stop_includes_slippage_within_one_percent_budget():
    data = bars([(100, 101, 99, 100), (100, 101, 97, 98)])
    episode = search.build_episode(
        setup(data), data, SPEC, Costs("stress", 0, 0.5), search.ExitRule(hours=24)
    )
    result = search.simulate_episodes([episode], SPEC)
    assert result["trades"][0]["pnl_money"] >= -100 - 1e-9
    assert result["trades"][0]["risk_money"] <= 100 + 1e-9


def test_unknown_gap_invalidates_acceptance_even_when_open_is_profitable():
    data = bars([(100, 101, 99, 100), (100, 101, 99, 100), (103, 105, 102, 104)])
    data[-1] = replace(data[-1], open_time=data[-1].open_time + timedelta(days=2))
    ep = search.build_episode(setup(data), data, SPEC, Costs(), search.ExitRule(hours=72))
    result = search.simulate_episodes([ep], SPEC)
    assert result["uncertain_trades"] == 1
    assert not search.acceptance(result, min_trades=1)["passed"]


def test_one_position_skips_overlapping_entries_without_future_outcome_selection():
    data = bars([(100, 101, 99, 100), (100, 101, 99, 100), (100, 105, 99, 104)])
    first = setup(data)
    second = replace(first, setup_id="second", inversion_time=data[1].close_time)
    episodes = [
        search.build_episode(s, data, SPEC, Costs(), search.ExitRule(hours=24))
        for s in [first, second]
    ]
    result = search.simulate_episodes(episodes, SPEC)
    assert len(result["trades"]) == 1
    assert result["skipped_overlap"] == 1


def test_target_modification_is_tick_rounded_and_filter_is_entry_only():
    data = bars([(100, 101, 99, 100), (100, 105, 99, 104)])
    s = setup(data, total=65, h1_status="aligned", sessions=("London",), smt_status="divergent")
    candidate = search.Candidate(threshold=60, session="London", h1="aligned", smt="divergent")
    assert search.matches(s, candidate)
    assert not search.matches(s, replace(candidate, threshold=70))
    assert search.retarget(s, 1.5, SPEC).take_profit == 103


def test_financing_reserve_uses_declared_deadline_not_future_exit():
    s = setup(bars([(100, 101, 99, 100)]))
    s = replace(s, inversion_time=s.inversion_time.replace(hour=23, minute=55))
    assert (
        search.financing_points(
            s.inversion_time,
            s.inversion_time + timedelta(hours=3),
            "long",
            {"long": 3.5, "short": 3.0, "triple_weekday": 4},
        )
        == 3.5
    )


def test_selection_boundary_embargo_depends_on_known_deadline_not_outcome():
    data = bars([(100, 101, 99, 100), (100, 105, 99, 104)])
    ep = search.build_episode(setup(data), data, SPEC, Costs(), search.ExitRule(hours=3))
    end = data[-1].close_time + timedelta(minutes=5)
    assert search.simulate_episodes([ep], SPEC, end=end)["trade_count"] == 0


def test_same_bar_stop_first_and_gap_loss_are_not_capped_to_risk_budget():
    data = bars([(100, 101, 99, 100), (100, 101, 99, 100), (95, 105, 94, 100)])
    ep = search.build_episode(setup(data), data, SPEC, Costs(), search.ExitRule(hours=24))
    assert ep["exit_reason"] == "gap_stop"
    result = search.simulate_episodes([ep], SPEC)
    assert result["return_pct"] == pytest.approx(-2.5)
    assert result["max_loss_from_initial_pct"] == pytest.approx(2.5)
    both = bars([(100, 101, 99, 100), (100, 105, 97, 103)])
    ep = search.build_episode(setup(both), both, SPEC, Costs(), search.ExitRule(hours=24))
    assert ep["exit_reason"] == "stop_loss"


def test_rollover_preserves_pre_charge_equity_peak_in_upper_drawdown():
    data = bars([(100, 101, 99, 100), (100, 109, 99, 100), (100, 101, 89, 90)])
    start = data[0].open_time.replace(hour=23, minute=50)
    data = [replace(b, open_time=start + timedelta(minutes=5 * i)) for i, b in enumerate(data)]
    s = setup(data, stop_loss=90, take_profit=120)
    ep = search.build_episode(
        s,
        data,
        SPEC,
        Costs(),
        search.ExitRule(hours=1),
        {"long": 3, "short": 3, "triple_weekday": 4},
    )
    # With charge reserve3 points:7.69 lots, pre-charge peak10069.21,
    # stop+swap trough9900.03 =>1.68017% DD upper.
    result = search.simulate_episodes([ep], SPEC)
    assert result["max_equity_drawdown_pct_upper"] == pytest.approx(1.68017, abs=0.00001)


def test_declared_deadline_overrun_is_quarantined_and_split_not_contaminated():
    data = bars([(100, 101, 99, 100), (100, 101, 99, 100), (100, 101, 99, 100)])
    friday = data[0].open_time.replace(day=5, hour=21, minute=45)
    data = [
        replace(data[0], open_time=friday),
        replace(data[1], open_time=friday + timedelta(minutes=5)),
        replace(data[2], open_time=friday + timedelta(days=2, hours=2, minutes=15)),
    ]
    s = setup(data)
    ep = search.build_episode(
        s,
        data,
        SPEC,
        Costs(),
        search.ExitRule(hours=1),
        {"long": 3, "short": 3, "triple_weekday": 4},
    )
    assert ep["uncertain"]
    result = search.simulate_episodes([ep], SPEC)
    assert result["risk_reserve_breaches"] == 1
    sunday_end = friday + timedelta(days=2)
    assert search.simulate_episodes([ep], SPEC, end=sunday_end)["trade_count"] == 0


def test_required_margin_does_not_create_impossible_full_risk_trade():
    data = bars([(100, 101, 99, 100), (100, 105, 99, 104)])
    ep = search.build_episode(
        setup(data, stop_loss=99.99), data, SPEC, Costs(), search.ExitRule(hours=1)
    )
    result = search.simulate_episodes([ep], replace(SPEC, volume_max=100000), margin_rate=0.04)
    assert result["trade_count"] == 0
    assert result["skipped_margin"] == 1


def test_coverage_gate_rejects_truncated_endpoints_and_missing_h1_warmup():
    data = bars([(100, 101, 99, 100), (100, 105, 99, 104)])
    gate = search.coverage_gate({"NAS100_M5": data}, data[0].open_time, data[-1].close_time)
    assert not gate["passed"]
    assert "required_streams_missing" in gate["reasons"]


def test_audit_cannot_change_frozen_development_winner():
    rows = [
        {
            "candidate_id": "first",
            "development_passed": True,
            "validation_gate": {"passed": True},
            "audit_gate": {"passed": False},
            "full_gate": {"passed": False},
        },
        {
            "candidate_id": "second",
            "development_passed": True,
            "validation_gate": {"passed": True},
            "audit_gate": {"passed": True},
            "full_gate": {"passed": True},
        },
    ]
    assert search.frozen_winner(rows)["candidate_id"] == "first"


def test_known_weekly_closure_forces_entry_known_flat_deadline():
    data = []
    base = bars([(100, 101, 99, 100)])[0]
    for day in (5, 12, 19):
        data += [
            replace(base, open_time=base.open_time.replace(day=day, hour=21, minute=55)),
            replace(base, open_time=base.open_time.replace(day=day + 3, hour=0)),
        ]
    friday = base.open_time.replace(day=26, hour=21, minute=45)
    data += [replace(base, open_time=friday + timedelta(minutes=5 * i)) for i in range(4)]
    series = search.CandleSeries(data)
    ep = search.build_episode(setup(data[-4:]), series, SPEC, Costs(), search.ExitRule(hours=1))
    assert ep["deadline"] == friday + timedelta(minutes=10)
    assert ep["exit_time"] == ep["deadline"]
    assert not ep["uncertain"]


def test_shortlist_contains_distinct_development_execution_paths():
    rows = [
        dict(
            candidate_id="a",
            rank_score=3,
            development_passed=True,
            stress={"execution_signature": "same", "trade_count": 100},
        ),
        dict(
            candidate_id="b",
            rank_score=2,
            development_passed=True,
            stress={"execution_signature": "same", "trade_count": 100},
        ),
        dict(
            candidate_id="c",
            rank_score=1,
            development_passed=True,
            stress={"execution_signature": "other", "trade_count": 100},
        ),
    ]
    assert [r["candidate_id"] for r in search.unique_shortlist(rows, 2)] == ["a", "c"]


def test_breakeven_activates_only_after_close_and_then_covers_fill_costs():
    data = bars([(100, 101, 99, 100), (100, 103, 99, 102.5), (102.5, 103, 99, 100)])
    ep = search.build_episode(
        setup(data),
        data,
        SPEC,
        Costs("slip", slippage_points=0.1),
        search.ExitRule(hours=3, breakeven_r=1),
    )
    assert ep["exit_reason"] == "breakeven_stop"
    assert ep["pnl_points"] == pytest.approx(0)
    both = bars([(100, 101, 99, 100), (100, 103, 97, 102.5)])
    ep = search.build_episode(
        setup(both), both, SPEC, Costs(), search.ExitRule(hours=3, breakeven_r=1)
    )
    assert ep["exit_reason"] == "stop_loss"
    assert ep["pnl_points"] == -2


def test_observation_control_stop_is_rounded_outward_before_risk_sizing():
    s = setup(bars([(100, 101, 99, 100)]), stop_loss=98.005)
    assert search.retarget(s, 2, SPEC).stop_loss == 98.0
    assert search.retarget(s, 2, SPEC).take_profit == 104.0
