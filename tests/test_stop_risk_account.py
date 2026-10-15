from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest
from test_h1_m5_account import SPEC, START, candles, signal

from indicators.h1_m5_account import simulate as legacy
from indicators.research import Costs
from indicators.research_search import CandleSeries
from indicators.stop_risk_account import simulate


def test_no_swap_control_matches_legacy_fills_and_equity():
    data = candles(
        [(100, 100.1, 99.9, 100), (100, 100.3, 99.9, 100.1), (100.1, 106, 100, 105.5)], "M5"
    )
    series = CandleSeries(data)
    a = legacy([signal()], series, SPEC, Costs(), None)
    b = simulate([signal()], series, SPEC, Costs(), None)
    for field in ("balance", "equity", "trade_count", "total_r", "minimum_equity_bound"):
        assert b[field] == a[field]
    assert b["trades"][0]["entry_price"] == a["trades"][0]["entry_price"]


def test_stop_cost_budget_uses_full_risk_without_seven_day_swap_reserve():
    data = candles([(100, 100.1, 99.9, 100), (100, 100.2, 97, 99)], "M5")
    costs = Costs(slippage_points=0.1, commission_per_lot=0.2)
    swap = dict(long=3.575, short=3.438, triple_weekday=4)
    result = simulate([signal()], CandleSeries(data), SPEC, costs, swap)
    t = result["trades"][0]
    assert t["financing_reserve_points"] == 0
    assert t["financing_reserve_days"] == 0
    assert t["budget_points"] == pytest.approx(2.4)
    assert 99.9 < t["planned_risk_money"] <= 100
    assert -t["pnl_money"] == pytest.approx(t["planned_risk_money"])
    assert t["net_r"] < -0.999


def test_actual_rollover_is_charged_and_loss_overshoot_is_reported():
    start = START.replace(hour=23, minute=50)
    setup = replace(signal(), inversion_time=start + timedelta(minutes=5))
    data = candles(
        [(100, 100.1, 99.9, 100), (100, 100.2, 99.9, 100), (100, 100.1, 97, 99)], "M5", start
    )
    result = simulate(
        [setup], CandleSeries(data), SPEC, Costs(), dict(long=0.2, short=0.2, triple_weekday=4)
    )
    t = result["trades"][0]
    assert t["financing_points"] == pytest.approx(0.2)
    assert t["pnl_money"] == pytest.approx(-110)
    assert result["realized_loss_budget_violations"] == 1
    assert result["risk_budget_violations"] == 0


def test_gap_loss_is_not_clamped_to_budget():
    data = candles([(100, 100.1, 99.9, 100), (100, 100.1, 99.9, 100)], "M5")
    data += candles([(75, 76, 74, 75)], "M5", data[-1].close_time + timedelta(hours=1))
    result = simulate([signal()], CandleSeries(data), SPEC, Costs(), None)
    assert result["trades"][0]["pnl_money"] == pytest.approx(-1250)
    assert result["realized_loss_budget_violations"] == 1
    assert result["max_loss_from_initial_pct"] == pytest.approx(12.5)


def test_monthly_runner_uses_new_sizing_and_resets_without_future_marks(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from run_monthly_reset_journal import cycle_journal
    from run_stop_risk_reclaim import monthly_account, summarize

    data = candles([(100, 100.1, 99.9, 100), (100, 100.1, 97, 99)], "M5")
    window = dict(
        month="2026-01", start=data[0].open_time, end=data[-1].close_time, partial_month=False
    )
    cfg = dict(
        target_r=2.25, stop_mode="ifvg", maximum_positions=3, support_mode="none", trailing=False
    )
    setup = replace(signal(), zone_low=98.1, zone_high=99)
    result = monthly_account([setup], CandleSeries(data), SPEC, Costs(), window, cfg)
    month, trades = cycle_journal(result, cfg, window)
    summary = summarize([month], trades, result["daily_counts"])
    assert summary["financing_reserve_days"] == 0
    assert trades[0]["financing_reserve_money"] == 0
    assert month["balance_start"] == 10000
    assert summary["average_monthly_r"] == pytest.approx(-1)
