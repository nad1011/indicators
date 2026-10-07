import pytest

from indicators.daytrade_capacity import account_goals


def account(trades):
    return dict(
        trade_count=trades,
        total_r=180,
        return_pct=100,
        max_loss_from_initial_pct=8,
        max_equity_drawdown_pct_upper=40,
        uncertain_trades=0,
        risk_reserve_breaches=0,
    )


def test_higher_frequency_is_allowed_without_relaxing_risk_or_monthly_requirements():
    for trades in (1000, 2001, 5000, 6000):
        result = account_goals(account(trades), 1000, 60)
        assert result["combined_historical_gate"]["passed"]
        assert result["frequency_gate"]["maximum_average_trades_per_day"] == 6
    assert not account_goals(account(6001), 1000, 60)["frequency_gate"]["passed"]
    assert not account_goals(account(999), 1000, 60)["frequency_gate"]["passed"]
    for change in (
        dict(max_loss_from_initial_pct=10.01),
        dict(total_r=179.99),
        dict(uncertain_trades=1),
        dict(risk_reserve_breaches=1),
    ):
        assert not account_goals(account(5000) | change, 1000, 60)["combined_historical_gate"][
            "passed"
        ]


def test_invalid_denominators_are_rejected():
    for days, months in ((0, 60), (1000, 0), (-1, 60)):
        with pytest.raises(ValueError):
            account_goals(account(5000), days, months)
