"""Data acquisition guardrails, independent of any strategy outcome."""

import importlib.util
from datetime import UTC, datetime
from pathlib import Path

import pytest

module_spec = importlib.util.spec_from_file_location(
    "xau_native_acquisition", Path("scripts/acquire_xauusd_native_history.py")
)
acquisition = importlib.util.module_from_spec(module_spec)
module_spec.loader.exec_module(acquisition)
closed_rows = acquisition.closed_rows
contract_costs = acquisition.contract_costs
ensure_new = acquisition.ensure_new
reconcile = acquisition.reconcile


def row(time, **changes):
    return dict(time=time, open=10, high=12, low=9, close=11, spread=51, **changes)


def test_closed_endpoint_and_clock_validation():
    end = datetime.fromtimestamp(600, UTC)
    assert closed_rows([row(0), row(300), row(600)], 300, end) == [row(0), row(300)]
    with pytest.raises(ValueError, match="clock"):
        closed_rows([row(300), row(0)], 300, end)
    with pytest.raises(ValueError, match="clock"):
        closed_rows([row(301)], 300, end)


def test_contract_costs_are_gold_units_and_do_not_clamp_rebates():
    info = dict(
        point=0.01,
        swap_mode=1,
        swap_long=-89.1,
        swap_short=-89.1,
        swap_rollover3days=5,
        trade_tick_size=0.01,
        trade_tick_value_loss=1,
        trade_tick_value_profit=1,
    )
    costs = contract_costs(info)
    assert costs["long_points_per_day"] == pytest.approx(0.891)
    assert costs["money_per_price_unit_lot"] == 100
    assert costs["triple_weekday"] == 4
    with pytest.raises(ValueError):
        contract_costs(info | dict(swap_mode=2))
    with pytest.raises(ValueError):
        contract_costs(info | dict(swap_long=1))


def test_native_prices_are_preserved_on_missing_minutes_and_mismatch():
    bar = row(0)
    minutes = {i * 60: row(i * 60) for i in range(5)}
    original = bar.copy()
    assert reconcile(minutes, bar, 5)["status"] == "matched"
    minutes[60]["high"] = 13
    assert reconcile(minutes, bar, 5)["status"] == "ohlc_mismatch"
    del minutes[60]
    assert reconcile(minutes, bar, 5)["missing_times"] == [60]
    assert bar == original


def test_archived_inputs_cannot_be_overwritten(tmp_path):
    path = tmp_path / "declaration.json"
    ensure_new(path)
    path.write_text("{}")
    with pytest.raises(FileExistsError):
        ensure_new(path)
