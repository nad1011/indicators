from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from indicators import research
from indicators.domain import Candle, Setup, SymbolSpec


def bars(values):
    return [
        Candle("NAS100", "M5", datetime(2024, 1, 2, tzinfo=UTC) + timedelta(minutes=5 * i), *v, 1)
        for i, v in enumerate(values)
    ]


def setup(data, **kwargs):
    base = Setup("s1", "NAS100", "long", data[0].close_time, 100, 98, 104, 2, total=75, tier="A")
    return replace(base, **kwargs)


def test_reference_entry_ignores_signal_bar_range_and_exact_setup_identity():
    data = bars([(100, 110, 90, 100), (100, 101, 99, 100)])
    result = research.simulate([setup(data)], data)
    assert len(result.trades) == 1
    trade = result.trades[0]
    assert trade["exit_reason"] == "forced_end"
    assert trade["setup_id"] == "s1"
    assert trade["net_r"] == 0
    assert trade["mfe_lower_r"] == 0.5
    assert trade["mae_upper_r"] == 0.5
    assert trade["pnl_money"] is None


def test_dual_touch_is_stop_first_and_excursion_is_bounded():
    data = bars([(100, 101, 99, 100), (100, 105, 97, 101)])
    trade = research.simulate([setup(data)], data).trades[0]
    assert trade["exit_reason"] == "stop_loss"
    assert trade["net_r"] == -1
    assert trade["ambiguous_intrabar"] is True
    assert trade["mfe_lower_r"] == 0
    assert trade["mfe_upper_r"] == 2.5
    assert trade["mae_lower_r"] == 1
    assert trade["mae_upper_r"] == 1.5


def test_adverse_stop_gap_fills_at_open():
    data = bars([(100, 101, 99, 100), (95, 96, 94, 95)])
    trade = research.simulate([setup(data)], data).trades[0]
    assert trade["exit_price"] == 95
    assert trade["exit_reason"] == "gap_stop"
    assert trade["net_r"] == -2.5


def test_delayed_entry_rejects_price_beyond_stop_or_bad_rr():
    data = bars([(100, 101, 99, 100), (103, 105, 102, 104)])
    result = research.simulate([setup(data)], data, execution="next_open")
    assert result.trades == []
    assert result.skipped[0]["reason"] == "delayed_rr_below_minimum"


def test_spread_slippage_commission_and_broker_lot_rounding():
    data = bars([(100, 101, 99, 100), (101, 105, 100, 104)])
    costs = research.Costs("stress", spread_points=0.2, slippage_points=0.1, commission_per_lot=2)
    spec = SymbolSpec(
        tick_size=0.1,
        tick_value=1,
        tick_value_loss=1,
        tick_value_profit=1,
        volume_min=0.1,
        volume_max=100,
        volume_step=0.1,
        account_currency="EUR",
        economics_verified=True,
    )
    trade = research.simulate([setup(data)], data, costs=costs, spec=spec).trades[0]
    assert trade["entry_price"] == pytest.approx(100.3)
    assert trade["exit_price"] == pytest.approx(103.9)
    assert trade["lots"] == 4.3
    assert trade["initial_risk_money"] == pytest.approx(98.9)
    assert trade["pnl_money"] == pytest.approx(146.2)
    assert trade["account_currency"] == "EUR"


def test_lot_below_minimum_is_skipped_not_rounded_up():
    data = bars([(100, 101, 99, 100), (101, 105, 100, 104)])
    spec = SymbolSpec(
        tick_size=0.1,
        tick_value=1000,
        volume_min=1,
        volume_max=10,
        volume_step=1,
        account_currency="USD",
        economics_verified=True,
    )
    result = research.simulate([setup(data)], data, spec=spec)
    assert result.trades == []
    assert result.skipped[0]["reason"] == "lot_below_minimum"


def test_open_position_preserves_skipped_setup_ledger():
    data = bars([(100, 101, 99, 100), (100, 101, 99, 100), (100, 101, 99, 100)])
    second = setup(data, setup_id="s2", inversion_time=data[1].close_time)
    result = research.simulate([setup(data), second], data)
    assert len(result.trades) == 1
    assert result.skipped[0]["setup_id"] == "s2"
    assert result.skipped[0]["reason"] == "position_open"


def test_each_scenario_has_unique_trade_id():
    data = bars([(100, 101, 99, 100), (100, 105, 99, 104)])
    ref = research.simulate([setup(data)], data).trades[0]
    delayed = research.simulate([setup(data)], data, execution="next_open").trades[0]
    assert ref["trade_id"] != delayed["trade_id"]
    assert ref["setup_id"] == delayed["setup_id"]


def test_performance_profit_factor_empty_and_no_loss_are_explicit():
    assert research.metrics([])["profit_factor"] is None
    values = [{"net_r": 2, "holding_minutes": 5, "pnl_money": None}]
    result = research.metrics(values)
    assert result["profit_factor"] is None
    assert result["profit_factor_reason"] == "no_losing_trades"
    assert result["max_drawdown_r"] == 0


def test_research_has_all_variants_and_holdout_by_entry_time():
    from test_strategy_core import sequence

    data = sequence()
    data.append(
        replace(data[-1], open_time=data[-1].close_time, open=107, high=140, low=106, close=130)
    )
    result = research.run_research(
        data, [], [], [], start=data[0].open_time, end=data[-1].close_time
    )
    assert set(result.setups) == {
        "legacy_original",
        "ifvg_control_all_session",
        "new_ungated",
        "new_as",
        "smt_ablation",
    }
    assert len(result.sensitivity) == 3
    assert all(t["split"] == "development" for t in result.trades)
    assert len({t["trade_id"] for t in result.trades}) == len(result.trades)
    assert {t["setup_id"] for t in result.trades} <= {
        s.setup_id for values in result.setups.values() for s in values
    }


def test_short_dual_touch_stop_first():
    data = bars([(100, 101, 99, 100), (100, 103, 95, 99)])
    trade = research.simulate(
        [setup(data, direction="short", stop_loss=102, take_profit=96)], data
    ).trades[0]
    assert trade["net_r"] == -1
    assert trade["ambiguous_intrabar"]
