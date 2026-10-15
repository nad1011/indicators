from copy import deepcopy

import pytest

from indicators.monthly_consistency import consistency


def month(name, r, partial=False):
    return dict(month=name, equity_profit_r=r, partial_month=partial)


def trade(name, profit, reason="take_profit"):
    return dict(cycle_month=name, profit_money=profit, exit_reason=reason)


def test_zero_months_and_equal_month_weights_survive_partial_exclusion():
    months = [month("A", -10), month("B", 0), month("C", 10), month("D", 1000, True)]
    trades = [trade("A", -100), trade("C", 200)] * 10 + [trade("D", 100000)]
    before = deepcopy((months, trades))
    out = consistency(months, trades)
    assert (months, trades) == before
    assert out["monthly_consistency_full_months"] == 3
    assert out["monthly_r_minimum"] == -10 and out["monthly_r_maximum"] == 10
    assert out["monthly_r_q25"] == -5 and out["monthly_r_q75"] == 5
    assert out["monthly_r_iqr"] == 10
    assert out["monthly_r_p10"] == -8 and out["monthly_r_p90"] == 8
    assert out["monthly_r_std"] == pytest.approx((200 / 3) ** 0.5)
    assert out["monthly_r_mad"] == 10
    assert out["monthly_positive_fraction"] == pytest.approx(1 / 3)
    assert out["monthly_zero_count"] == 1
    assert out["monthly_win_rate_observed_months"] == 2
    assert out["full_month_closed_trades"] == 20
    assert out["full_month_net_win_rate"] == 0.5


def test_net_wins_do_not_treat_tiny_be_profit_or_open_trade_as_full_tp():
    months = [month("A", 1), month("B", 3)]
    trades = [
        trade("A", 200),
        trade("A", 0.0001, "breakeven_stop"),
        trade("A", 0, "breakeven_stop"),
        trade("A", -100, "stop_loss"),
        trade("A", None, None),
        trade("B", 200),
    ]
    out = consistency(months, trades)
    assert out["full_month_closed_trades"] == 5
    assert out["full_month_net_win_rate"] == 0.6
    assert out["full_month_tp_rate"] == 0.4
    assert out["monthly_win_rate_mean"] == 0.75
    assert out["monthly_win_rate_minimum"] == 0.5
    assert out["monthly_best_positive_share"] == 0.75


def test_no_closed_trades_or_no_full_months_are_explicit():
    out = consistency([month("A", 0)], [])
    assert out["full_month_net_win_rate"] is None
    assert out["monthly_win_rate_mean"] is None
    assert out["monthly_r_std"] == out["monthly_r_iqr"] == 0
    assert out["monthly_best_positive_share"] is None
    with pytest.raises(ValueError, match="full month"):
        consistency([month("A", 0, True)], [])
