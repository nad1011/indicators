"""BTC deposit-currency swap units and unresolved rollover must not be guessed."""

import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "btc_acquisition", Path("scripts/acquire_btcusd_native_history.py")
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def contract(**changes):
    return dict(
        swap_mode=4,
        swap_long=-68.8,
        swap_short=-60,
        swap_rollover3days=7,
        currency_profit="USD",
        trade_tick_size=0.01,
        trade_tick_value_loss=0.01,
        trade_tick_value_profit=0.01,
        point=0.01,
        **changes,
    )


def test_btc_swap_is_deposit_money_not_broker_points_or_interest():
    costs = module.contract_costs(contract(), "USD")
    assert costs["long_points_per_day"] == pytest.approx(68.8)
    assert costs["short_points_per_day"] == 60
    assert costs["money_per_price_unit_lot"] == 1
    assert costs["triple_weekday"] is None
    assert costs["rollover_schedule_verified"] is False


def test_btc_rejects_unconverted_account_currency_and_swap_modes():
    with pytest.raises(ValueError, match="USD"):
        module.contract_costs(contract(), "EUR")
    info = contract()
    info["swap_mode"] = 5
    with pytest.raises(ValueError, match="deposit"):
        module.contract_costs(info, "USD")
