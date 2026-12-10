from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_management import SPEC
from test_h1_m5_management import signal as raw_signal
from test_h1_m5_structure import START as RAW_START
from test_h1_m5_structure import candles as raw_candles

from indicators.h1_m5_account import floor_admission, simulate
from indicators.research import Costs
from indicators.research_search import CandleSeries

START = RAW_START + timedelta(hours=12)


def candles(rows, timeframe, start=START):
    return raw_candles(rows, timeframe, start)


def signal():
    return replace(raw_signal(), inversion_time=START + timedelta(minutes=5))


def test_floor_admission_uses_remaining_loss_without_double_count():
    assert floor_admission(9300, 100, 93, 10000)
    assert not floor_admission(9100, 100, 91, 10000)


def test_account_tracks_realized_and_floating_and_current_equity_risk():
    data = candles(
        [(100, 100.1, 99.9, 100), (100, 100.3, 99.9, 100.1), (100.1, 106, 100, 105.5)], "M5"
    )
    out = simulate([signal()], CandleSeries(data), SPEC, Costs(), None)
    assert out["trade_count"] == 1
    assert out["unresolved_open_positions"] == 0
    assert out["total_r"] == pytest.approx(2.25)
    assert out["balance"] == pytest.approx(10225)
    assert out["equity"] == out["balance"]
    assert out["trades"][0]["planned_risk_money"] == pytest.approx(100)
    assert out["risk_budget_violations"] == 0


def test_future_close_never_funds_earlier_entry():
    data = candles(
        [
            (100, 100.1, 99.9, 100),
            (100, 100.3, 99.9, 100.1),
            (100.1, 100.3, 99.9, 100.2),
            (100.2, 106, 100, 105.5),
        ],
        "M5",
    )
    second = replace(signal(), setup_id="s2", inversion_time=data[1].close_time)
    alt = data[:-1] + [replace(data[-1], low=97, close=99)]
    a = simulate([signal(), second], CandleSeries(data), SPEC, Costs(), None, maximum_positions=2)
    b = simulate([signal(), second], CandleSeries(alt), SPEC, Costs(), None, maximum_positions=2)
    assert a["entry_decisions"] == b["entry_decisions"]
    assert a["trades"][1]["entry_equity"] == pytest.approx(10005)


def test_same_time_zones_are_not_multiple_entries_and_open_position_stays_visible():
    data = candles([(100, 100.1, 99.9, 100), (100, 100.3, 99.9, 100.1)], "M5")
    other = replace(signal(), setup_id="other")
    out = simulate([signal(), other], CandleSeries(data), SPEC, Costs(), None, maximum_positions=3)
    assert out["trade_count"] == 1
    assert out["unresolved_open_positions"] == 1
    assert out["equity"] == pytest.approx(10005)
    assert out["balance"] == 10000
    assert out["total_r"] == 0
    assert out["entry_decisions"][1]["reason"] == "same_time_opportunity"


def test_aggregate_floor_gate_stops_new_risk_after_losses():
    rows = [(100, 100.1, 99.9, 100)] + [(100, 100.1, 97, 99)] * 15
    data = candles(rows, "M5")
    setups = [
        replace(signal(), setup_id=str(i), inversion_time=b.close_time)
        for i, b in enumerate(data[:-1])
    ]
    out = simulate(setups, CandleSeries(data), SPEC, Costs(), None)
    assert out["max_loss_from_initial_pct"] <= 10
    assert out["trade_count"] == 10
    assert any(d["reason"] == "initial_floor_admission" for d in out["entry_decisions"])


def test_gap_can_breach_floor_despite_planned_risk_and_counts_uncertainty():
    data = candles([(100, 100.1, 99.9, 100), (100, 100.1, 99.9, 100)], "M5")
    data += candles([(75, 76, 74, 75)], "M5", data[-1].close_time + timedelta(hours=1))
    out = simulate([signal()], CandleSeries(data), SPEC, Costs(), None)
    assert out["max_loss_from_initial_pct"] == pytest.approx(12.5)
    assert out["uncertain_trades"] == 1
    assert out["trades"][0]["path"][-1]["exit"]
    assert out["equity_book"][-1]["equity"] == out["equity"]
    assert out["equity_book"][-1]["time"] == data[-1].open_time


def test_two_positions_share_floor_and_simultaneous_equity_trough():
    data = candles([(100, 100.1, 99.9, 100)] * 3, "M5")
    data += candles([(88, 89, 87, 88)], "M5", data[-1].close_time + timedelta(hours=1))
    second = replace(signal(), setup_id="second", inversion_time=data[1].close_time)
    together = simulate(
        [signal(), second], CandleSeries(data), SPEC, Costs(), None, maximum_positions=2
    )
    alone = simulate([signal()], CandleSeries(data), SPEC, Costs(), None)
    assert alone["max_loss_from_initial_pct"] == pytest.approx(6)
    assert together["max_loss_from_initial_pct"] == pytest.approx(12)
    assert together["maximum_initial_open_risk_fraction"] == pytest.approx(0.02)


def test_entry_needs_observed_signal_bar_not_merely_matching_open():
    data = candles([(100, 100.1, 99.9, 100), (100, 101, 99.9, 100)], "M5")
    data[1] = replace(data[1], open_time=data[1].open_time + timedelta(minutes=5))
    fabricated = replace(signal(), inversion_time=data[1].open_time)
    out = simulate([fabricated], CandleSeries(data), SPEC, Costs(), None)
    assert out["trade_count"] == 0
