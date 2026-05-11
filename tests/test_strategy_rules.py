from __future__ import annotations

from indicators.strategies import calculate_position_size, is_friday_flat_time, is_ny_session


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


def test_ny_session_can_be_extended() -> None:
    assert not is_ny_session("2024-01-02 16:30:00+00:00")
    assert is_ny_session(
        "2024-01-02 16:30:00+00:00",
        start="09:30",
        end="16:00",
    )


def test_friday_flat_time_uses_new_york_time() -> None:
    assert not is_friday_flat_time("2024-01-05 20:54:00+00:00", flat_time="15:55")
    assert is_friday_flat_time("2024-01-05 20:55:00+00:00", flat_time="15:55")
    assert not is_friday_flat_time("2024-01-08 20:55:00+00:00", flat_time="15:55")
