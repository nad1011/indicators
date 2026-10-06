from dataclasses import replace

import pytest
from test_research import bars, setup
from test_research_search import SPEC

from indicators.research import Costs
from indicators.research_search import CandleSeries, ExitRule, build_episode, simulate_episodes


def test_r_trailing_arms_after_close_and_preserves_initial_r():
    data = bars(
        [
            (100, 101, 99, 100),
            (100, 105, 99, 104),
            (104, 107, 103, 106),
            (106, 107, 103.5, 104),
        ]
    )
    rule = ExitRule(hours=1, trail_mode="r", trail_activation_r=2, trail_distance=1)
    ep = build_episode(setup(data, take_profit=120), data, SPEC, Costs(), rule)
    # Initial risk2: first stop102 (next bar), then104; not activated on prior low99.
    assert ep["exit_price"] == pytest.approx(104)
    assert ep["exit_reason"] == "trailing_stop"
    assert [u["stop"] for u in ep["stop_updates"]] == [102, 104]
    assert ep["pnl_points"] / ep["budget_points"] == pytest.approx(2)


def test_short_trailing_and_gap_loss_fill_at_open_not_adjusted_stop():
    data = bars([(100, 101, 99, 100), (100, 101, 95, 96), (110, 111, 109, 110)])
    rule = ExitRule(hours=1, trail_mode="r", trail_activation_r=2, trail_distance=1)
    ep = build_episode(
        setup(data, direction="short", stop_loss=102, take_profit=80),
        data,
        SPEC,
        Costs(),
        rule,
    )
    assert ep["stop_updates"][0]["stop"] == pytest.approx(98)
    assert ep["exit_price"] == pytest.approx(110)
    assert ep["exit_reason"] == "gap_stop"
    assert simulate_episodes([ep], SPEC)["return_pct"] == pytest.approx(-5)


def test_high_touch_without_close_confirmation_cannot_arm_trailing():
    data = bars([(100, 101, 99, 100), (100, 106, 99, 101), (101, 102, 97, 98)])
    ep = build_episode(
        setup(data, take_profit=120),
        data,
        SPEC,
        Costs(),
        ExitRule(hours=1, trail_mode="r", trail_activation_r=2, trail_distance=1),
    )
    assert ep["exit_reason"] == "stop_loss"
    assert ep["stop_updates"] == []


def test_structure_breakeven_uses_entry_known_high_and_is_delayed():
    data = bars([(100, 103, 99, 100), (100, 104, 99, 103.5), (103.5, 104, 99, 100)])
    ep = build_episode(
        setup(data, take_profit=120),
        data,
        SPEC,
        Costs(),
        ExitRule(hours=1, structure_breakeven_bars=1),
    )
    assert ep["exit_time"] == data[2].close_time
    assert ep["exit_reason"] == "breakeven_stop"
    assert ep["pnl_points"] == 0
    changed_future = [*data[:2], replace(data[2], high=120)]
    again = build_episode(
        setup(changed_future, take_profit=120),
        changed_future,
        SPEC,
        Costs(),
        ExitRule(hours=1, structure_breakeven_bars=1),
    )
    assert ep["stop_updates"] == again["stop_updates"]


def test_structure_break_can_arm_before_half_r_when_costs_are_covered():
    data = bars([(100, 101, 99, 100), (100, 103, 99, 102), (102, 103, 89, 90)])
    ep = build_episode(
        setup(data, stop_loss=90, take_profit=120),
        data,
        SPEC,
        Costs(),
        ExitRule(hours=1, structure_breakeven_bars=1),
    )
    assert ep["stop_updates"][0]["stop"] == 100
    assert ep["exit_reason"] == "breakeven_stop"
    assert ep["pnl_points"] == 0


def test_stagnation_exit_executes_next_open_including_adverse_gap():
    data = bars(
        [(100, 101, 99, 100), (100, 101, 99, 100), (100.5, 101, 99, 100), (99, 101, 98.5, 100)]
    )
    ep = build_episode(
        setup(data, take_profit=120),
        data,
        SPEC,
        Costs(),
        ExitRule(hours=1, stagnation_bars=2, stagnation_min_r=0.25),
    )
    assert ep["exit_time"] == data[3].open_time
    assert ep["exit_price"] == 99
    assert ep["exit_reason"] == "stagnation_exit"


def test_bar_trailing_does_not_read_future_low_or_loosen_stop():
    data = bars(
        [
            (100, 101, 99, 100),
            (100, 105, 99, 104),
            (104, 108, 103, 107),
            (107, 108, 104, 105),
            (105, 106, 97, 98),
        ]
    )
    rule = ExitRule(
        hours=1, trail_mode="bars", trail_activation_r=2, trail_distance=0.1, trail_lookback=1
    )
    ep = build_episode(setup(data, take_profit=120), CandleSeries(data), SPEC, Costs(), rule)
    updates = ep["stop_updates"]
    assert all(b["stop"] >= a["stop"] for a, b in zip(updates, updates[1:], strict=False))
    assert updates[0]["stop"] == 100
    assert updates[1]["stop"] == pytest.approx(102.8)
    assert ep["exit_price"] == pytest.approx(103.8)


def test_atr_trail_uses_only_closed_bars_and_stop_first_on_dual_touch():
    data = bars([(100, 101, 99, 100), (100, 105, 99, 104), (104, 113, 102, 110)])
    ep = build_episode(
        setup(data, take_profit=112),
        data,
        SPEC,
        Costs(),
        ExitRule(
            hours=1, trail_mode="atr", trail_activation_r=2, trail_distance=0.5, trail_lookback=2
        ),
    )
    # ATR of closed bars is(2+6)/2=4: first stop102, reached on next dual-touch bar.
    assert ep["stop_updates"][0]["stop"] == 102
    assert ep["exit_price"] == 102
    assert ep["exit_reason"] == "trailing_stop"


def test_invalid_management_rules_are_rejected():
    with pytest.raises(ValueError):
        ExitRule(trail_mode="unknown")
    with pytest.raises(ValueError):
        ExitRule(trail_mode="r", trail_distance=-1)
