import pytest

from indicators.daily_three_goals import evaluate


def account(**changes):
    return dict(
        trade_count=9,
        total_r=361,
        return_pct=20,
        max_loss_from_initial_pct=0,
        max_equity_drawdown_pct_upper=40,
        risk_budget_violations=0,
        partial_profit_exits=0,
        gross_profit_exit_violations=0,
        management_violations=0,
        unresolved_open_positions=0,
        uncertain_trades=0,
        risk_reserve_breaches=0,
        advisory=dict(mean_r=0.01, positive_years=0, bootstrap_mean_r_95=[-1, 1]),
    ) | changes


def test_average_three_does_not_hide_empty_day():
    result = evaluate(account(), {"a": 6, "b": 0, "c": 3}, 60, 2.25)
    assert result["frequency"]["average"] == 3
    assert result["frequency"]["fraction_at_least_three"] == 2 / 3
    assert not result["frequency"]["passed"]
    assert result["frequency"]["deficient_days"] == {"b": 0}
    assert not result["numerical_goals"]["passed"]


def test_strict_monthly_and_gross_target_boundaries_with_advisory_stability():
    counts = {"a": 3, "b": 3, "c": 3}
    assert not evaluate(account(total_r=360), counts, 60, 2.25)["numerical_goals"]["passed"]
    assert not evaluate(account(), counts, 60, 2)["numerical_goals"]["passed"]
    good = evaluate(account(total_r=360.006), counts, 60, 2.25)
    assert good["numerical_goals"]["passed"]
    assert good["advisory"] == account()["advisory"]
    assert good["frequency"]["maximum_deficient_day_streak"] == 0


def test_fixed_floor_and_execution_budget_are_mandatory_confidence_is_separate():
    counts = {"a": 3, "b": 3, "c": 3}
    assert evaluate(account(max_loss_from_initial_pct=10), counts, 60, 2.25)[
        "numerical_goals"
    ]["passed"]
    for changes in (
        dict(max_loss_from_initial_pct=10.0001),
        dict(risk_budget_violations=1),
        dict(partial_profit_exits=1),
        dict(gross_profit_exit_violations=1),
        dict(management_violations=1),
    ):
        assert not evaluate(account(**changes), counts, 60, 2.25)["numerical_goals"]["passed"]
    uncertain = evaluate(account(uncertain_trades=1, risk_reserve_breaches=1), counts, 60, 2.25)
    assert uncertain["numerical_goals"]["passed"]
    assert not uncertain["data_confidence"]["passed"]


def test_open_position_prevents_complete_data_confidence_without_erasing_entries():
    result = evaluate(account(unresolved_open_positions=1), {"a": 3, "b": 3, "c": 3}, 60, 2.25)
    assert result["numerical_goals"]["passed"]
    assert not result["data_confidence"]["passed"]
    assert result["frequency"]["average"] == 3


def test_account_return_remains_visible_without_adding_an_undeclared_hard_gate():
    result = evaluate(account(return_pct=-0.01), {"a": 3, "b": 3, "c": 3}, 60, 2.25)
    assert result["numerical_goals"]["passed"]
    assert result["numerical_goals"]["account_return_pct"] == -0.01


def test_margin_exposure_affects_confidence_separately_from_numerical_goals():
    result = evaluate(account(margin_breach_bars=1), {"a": 3, "b": 3, "c": 3}, 60, 2.25)
    assert result["numerical_goals"]["passed"]
    assert not result["data_confidence"]["passed"]
    assert "margin_liquidation_unverified" in result["data_confidence"]["reasons"]


def test_daily_deficits_are_chronological_not_dictionary_insertion_order():
    counts = {"2026-10-05": 3, "2026-10-03": 2, "2026-10-02": 1, "2026-10-01": 3}
    result = evaluate(account(), counts, 60, 2.25)
    assert result["frequency"]["maximum_deficient_day_streak"] == 2


@pytest.mark.parametrize("months", [0, -1, float("nan"), float("inf")])
def test_invalid_duration_is_rejected(months):
    with pytest.raises(ValueError):
        evaluate(account(), {"a": 3, "b": 3, "c": 3}, months, 2.25)


@pytest.mark.parametrize("counts", [{}, {"a": -1}, {"a": 1.5}, {"a": True}, {"a": 8}])
def test_invalid_or_inconsistent_daily_counts_are_rejected(counts):
    with pytest.raises(ValueError):
        evaluate(account(), counts, 60, 2.25)


@pytest.mark.parametrize("field", ["total_r", "return_pct", "max_loss_from_initial_pct"])
def test_nonfinite_metrics_cannot_pass(field):
    with pytest.raises(ValueError):
        evaluate(account(**{field: float("nan")}), {"a": 3, "b": 3, "c": 3}, 60, 2.25)
