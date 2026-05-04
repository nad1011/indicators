from __future__ import annotations

from indicators.strategies import calculate_position_size, should_move_stop_to_breakeven


def test_position_size_uses_one_percent_risk_budget() -> None:
    size = calculate_position_size(
        equity=10_000,
        entry=100,
        stop_loss=98,
        risk_per_trade=0.01,
    )

    assert size == 50


def test_position_size_caps_by_available_account_value() -> None:
    size = calculate_position_size(
        equity=10_000,
        entry=100,
        stop_loss=99.9,
        risk_per_trade=0.01,
    )

    assert size == 100


def test_long_stop_moves_to_breakeven_at_1_3r() -> None:
    assert should_move_stop_to_breakeven(
        is_long=True,
        high=102.6,
        low=99.0,
        entry=100.0,
        initial_risk=2.0,
        breakeven_r=1.3,
    )


def test_short_stop_moves_to_breakeven_at_1_3r() -> None:
    assert should_move_stop_to_breakeven(
        is_long=False,
        high=101.0,
        low=97.4,
        entry=100.0,
        initial_risk=2.0,
        breakeven_r=1.3,
    )
