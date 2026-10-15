from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import pytest
from test_h1_m5_account import SPEC, candles, signal

from indicators.monthly_reset import month_windows, simulate_month
from indicators.research import Costs
from indicators.research_search import CandleSeries


def test_month_boundaries_use_new_york_dst_and_partial_endpoints():
    windows = month_windows(datetime(2026, 2, 15, tzinfo=UTC), datetime(2026, 4, 10, tzinfo=UTC))
    assert [w["month"] for w in windows] == ["2026-02", "2026-03", "2026-04"]
    assert [w["partial_month"] for w in windows] == [True, False, True]
    assert windows[1]["start"] == datetime(2026, 3, 1, 5, tzinfo=UTC)
    assert windows[1]["end"] == datetime(2026, 4, 1, 4, tzinfo=UTC)


def test_next_month_resets_balance_risk_and_floor_after_losing_month():
    start = datetime(2026, 1, 5, 12, tzinfo=UTC)
    jan = candles([(100, 100.1, 99.9, 100)] + [(100, 100.1, 97, 99)] * 15, "M5", start)
    feb_start = datetime(2026, 2, 2, 12, tzinfo=UTC)
    feb = candles([(100, 100.1, 99.9, 100), (100, 106, 99.9, 105)], "M5", feb_start)
    data = jan + feb
    setups = [
        replace(signal(), setup_id=str(i), inversion_time=b.close_time)
        for i, b in enumerate(jan[:-1] + feb[:-1])
    ]
    windows = month_windows(
        datetime(2026, 1, 1, 5, tzinfo=UTC), datetime(2026, 3, 1, 5, tzinfo=UTC)
    )
    args = dict(
        stop_mode="ifvg", maximum_positions=1, target_r=2.25, support_mode="none", trailing=False
    )
    series = CandleSeries(data)
    a = simulate_month(setups, series, SPEC, Costs(), None, windows[0], args)
    b = simulate_month(setups, series, SPEC, Costs(), None, windows[1], args)
    assert a["trade_count"] == 10
    assert any(d["reason"] == "initial_floor_admission" for d in a["entry_decisions"])
    assert b["trade_count"] == 1
    assert b["trades"][0]["entry_equity"] == 10000
    assert b["trades"][0]["entry_risk_budget_money"] == 100
    assert b["balance"] == pytest.approx(10225)


def test_month_end_open_position_is_marked_without_future_bar_or_fake_exit():
    start = datetime(2026, 4, 1, 3, 45, tzinfo=UTC)  # March 31 in New York
    data = candles([(100, 100.1, 99.9, 100)] * 2, "M5", start)
    future = candles([(75, 76, 74, 75)], "M5", datetime(2026, 4, 1, 4, tzinfo=UTC))
    setup = replace(signal(), inversion_time=data[0].close_time)
    window = month_windows(
        datetime(2026, 3, 1, 5, tzinfo=UTC), datetime(2026, 4, 1, 4, tzinfo=UTC)
    )[0]
    args = dict(
        stop_mode="ifvg", maximum_positions=1, target_r=2.25, support_mode="none", trailing=False
    )
    result = simulate_month([setup], CandleSeries(data + future), SPEC, Costs(), None, window, args)
    assert result["unresolved_open_positions"] == 1
    assert result["trades"][0]["exit_time"] is None
    assert result["balance"] == result["equity"] == 10000
    assert all(p["time"] < window["end"] for p in result["equity_book"])


def test_exit_at_exact_month_boundary_retains_fill_time_in_previous_account_cycle(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from run_monthly_reset_journal import cycle_journal

    start = datetime(2026, 4, 1, 3, 50, tzinfo=UTC)
    data = candles([(100, 100.1, 99.9, 100), (100, 106, 99.9, 105)], "M5", start)
    setup = replace(signal(), inversion_time=data[0].close_time)
    setup = replace(setup, zone_low=98.1, zone_high=99)
    window = month_windows(
        datetime(2026, 3, 1, 5, tzinfo=UTC), datetime(2026, 4, 1, 4, tzinfo=UTC)
    )[0]
    config = dict(
        stop_mode="ifvg", maximum_positions=1, target_r=2.25, support_mode="none", trailing=False
    )
    result = simulate_month([setup], CandleSeries(data), SPEC, Costs(), None, window, config)
    month, trades = cycle_journal(result, config, window)
    assert month["month"] == "2026-03"
    assert trades[0]["cycle_month"] == "2026-03"
    assert trades[0]["exit_month"] == "2026-04"
    assert result["trades"][0]["exit_time"] == window["end"]
    assert month["profit_money"] == pytest.approx(225)
    assert month["equity_profit_money"] == pytest.approx(225)
    assert month["closed_trades"] == 1
