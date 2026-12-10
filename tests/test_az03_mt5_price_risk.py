"""The user-selected 100 USD budget is price loss to SL; costs remain additional."""

import math
from types import SimpleNamespace as NS

import pytest
from test_az03_mt5_execution import NOW, objects
from test_az03_mt5_risk import Pricing, account, config

from az03_mt5.risk import size_order


@pytest.mark.parametrize("side,stop", [("long", 950), ("short", 1050)])
def test_price_basis_maximizes_lots_under_stop_budget_without_deducting_costs(side, stop):
    plan = size_order(Pricing(), "NAS100", side, 1000, stop, 42, risk_basis="price_to_stop")
    assert plan["volume"] == 2
    assert plan["price_stop_risk"] == plan["planned_risk"] == 100
    assert plan["cost_reserve"] == 84
    assert plan["estimated_total_risk"] == plan["account_risk_budget"] == 184
    assert plan["tp"] == (1112.5 if side == "long" else 887.5)


def test_price_basis_floors_broker_step_and_rejects_unknown_basis():
    plan = size_order(Pricing(), "NAS100", "long", 1000, 891, 42, risk_basis="price_to_stop")
    assert plan["volume"] == 0.91
    assert plan["price_stop_risk"] <= 100
    assert (plan["volume"] + 0.01) * 109 > 100
    with pytest.raises(ValueError, match="risk basis"):
        size_order(Pricing(), "NAS100", "long", 1000, 950, 42, risk_basis="unknown")


@pytest.mark.parametrize("trade_risk", [184, float("nan"), -1])
def test_account_headroom_reserves_costs_above_the_price_budget(trade_risk):
    from az03_mt5.guards import entry_guard

    c, a = config(), account()
    c.update(daily_baseline=100000, daily_loss_limit=3000)
    a.balance = a.equity = a.margin_free = 97350
    assert not entry_guard(c, a, [], [], NOW, 0, 0)
    result = entry_guard(c, a, [], [], NOW, 0, 0, trade_risk=trade_risk)
    assert "daily_headroom" in result or "account_limits_unverified" in result


def test_execution_uses_price_budget_and_records_additional_cost_reserve(tmp_path):
    api, store, executor, setup, plan = objects(tmp_path, "live")
    executor.config.update(risk_basis="price_to_stop", reserve_per_lot=42)
    executor.enter(setup, plan, NOW)
    # Fake API gives an unknown send. The persisted request still proves sizing.
    assert len(api.sent) == 1
    request = api.sent[0]
    assert request["volume"] == 16.66
    saved = store.data["intent"]["plan"]
    assert saved["risk_basis"] == "price_to_stop"
    assert saved["price_stop_risk"] == pytest.approx(99.96)
    assert saved["estimated_total_risk"] > 100
    assert request["sl"] == setup.stop_loss and request["tp"] == 113.5


def test_execution_blocks_when_additional_costs_exhaust_daily_headroom(tmp_path):
    api, store, executor, setup, plan = objects(tmp_path, "live")
    executor.config.update(
        risk_basis="price_to_stop", reserve_per_lot=42, daily_baseline=100000, daily_loss_limit=3000
    )
    a = account()
    a.balance = a.equity = a.margin_free = 97350
    api.account_info = lambda: a
    assert executor.enter(setup, plan, NOW) == "daily_headroom"
    assert not api.sent and store.data["intent"] is None


@pytest.mark.parametrize("change", ["equity", "margin", "orders"])
def test_cost_headroom_is_rechecked_at_the_send_boundary(tmp_path, change):
    api, store, executor, setup, plan = objects(tmp_path, "live")
    executor.config.update(
        risk_basis="price_to_stop", reserve_per_lot=42, daily_baseline=100000, daily_loss_limit=3000
    )
    a = account()
    a.balance = a.equity = a.margin_free = 99000
    # Native MT5 returns new immutable snapshots, not a shared mutable object.
    api.account_info = lambda: NS(**vars(a))
    pending = []
    api.orders_get = lambda: list(pending)
    required_margin = [0]
    api.order_calc_margin = lambda *args: required_margin[0]
    save = store.save

    def reserve_intent():
        save()
        if store.data["intent"]:
            if change == "equity":
                a.balance = a.equity = a.margin_free = 97350
            elif change == "margin":
                required_margin[0] = 100000
            else:
                pending.append(NS(ticket=77))

    store.save = reserve_intent
    assert executor.enter(setup, plan, NOW) == "send_boundary_expired"
    assert not api.sent and store.data["intent"] is None


def test_fill_slippage_is_reported_separately_without_false_total_budget_halt(tmp_path):
    api, store, executor, setup, plan = objects(tmp_path, "live")
    executor.config.update(risk_basis="price_to_stop", reserve_per_lot=42)

    def fill():
        saved = store.data["intent"]["plan"]
        api.result = NS(retcode=10009, order=42, deal=9, volume=saved["volume"], price=100.1)
        api.positions = [
            NS(
                ticket=42,
                magic=420225,
                symbol="NAS100",
                comment="az03:" + setup.setup_id,
                type=0,
                volume=saved["volume"],
                price_open=100.1,
                sl=94,
                tp=113.83,
                time=NOW.timestamp() + 10800,
                swap=0,
            )
        ]

    api.before_send = fill
    executor.enter(setup, plan, NOW)
    assert store.data["halt"] is None and store.data["intent"] is None
    p = store.data["position"]
    assert p["price_stop_risk"] > 100 and math.isfinite(p["price_stop_risk"])
    assert p["fill_slippage_loss"] == pytest.approx(1.67, abs=0.01)
    assert p["estimated_total_risk"] > p["price_stop_risk"]


@pytest.mark.parametrize("mismatch", ["sl", "volume", "side", "tp"])
def test_price_basis_still_halts_on_fill_or_protection_mismatch(tmp_path, mismatch):
    api, store, executor, setup, plan = objects(tmp_path, "live")
    executor.config.update(risk_basis="price_to_stop", reserve_per_lot=42)

    def fill():
        saved = store.data["intent"]["plan"]
        api.result = NS(retcode=10009, order=42, deal=9, volume=saved["volume"], price=100)
        p = NS(
            ticket=42,
            magic=420225,
            symbol="NAS100",
            comment="az03:" + setup.setup_id,
            type=0,
            volume=saved["volume"],
            price_open=100,
            sl=94,
            tp=113.5,
            time=NOW.timestamp() + 10800,
            swap=0,
        )
        if mismatch == "sl":
            p.sl = 93
        if mismatch == "volume":
            p.volume -= 0.01
        if mismatch == "side":
            p.type = 1
        if mismatch == "tp":
            p.tp = 0
        api.positions = [p]

    api.before_send = fill
    executor.enter(setup, plan, NOW)
    assert store.data["halt"] == "filled_risk_or_protection_mismatch; inspect position"
    assert len(api.sent) == 1
