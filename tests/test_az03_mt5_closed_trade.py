"""An intent can be retired only after a complete, stable broker round trip."""

import copy
from datetime import timedelta
from types import SimpleNamespace as NS

import pytest
from test_az03_mt5_clock_recovery import recovery_objects
from test_az03_mt5_execution import NOW
from test_az03_mt5_execution import objects as execution_objects

from az03_mt5.state import StateStore, encode


def objects(tmp_path):
    api, config, store = recovery_objects(tmp_path)
    _, _, _, setup, _ = execution_objects(tmp_path / "setup")
    volume = 0.66
    at = NOW - timedelta(minutes=20)
    from dataclasses import replace

    setup = replace(setup, inversion_time=at, direction="short")
    plan = dict(type=1, volume=volume, sl=110, tp=77.5)
    intent = dict(
        setup=setup,
        at=at,
        comment="az03:" + setup.setup_id,
        plan=plan,
        result=dict(retcode=10009, order=42, volume=volume),
    )
    position = dict(
        ticket=42,
        setup=setup,
        volume=volume,
        type=1,
        entry=100,
        initial_sl=110,
        active_sl=110,
        tp=77.5,
    )
    store.data.update(
        intent=intent,
        position=position,
        halt="intent_without_verifiable_open_position; inspect orders/deals",
    )
    store.data["attempts"].append(setup.setup_id)
    store.data["consumed"].append(dict(setup_id=setup.setup_id))
    store.save()
    opened = int((at.timestamp() + 10800) * 1000)
    deals = [
        NS(
            ticket=1,
            order=42,
            position_id=42,
            time_msc=opened,
            type=1,
            entry=0,
            magic=config["magic"],
            symbol="NAS100",
            comment=intent["comment"],
            volume=volume,
            price=100,
            profit=0,
            commission=0,
            swap=0,
            fee=0,
        ),
        NS(
            ticket=2,
            order=43,
            position_id=42,
            time_msc=opened + 900000,
            type=0,
            entry=1,
            magic=config["magic"],
            symbol="NAS100",
            comment="[sl 110]",
            volume=volume,
            price=111,
            profit=-7.26,
            commission=0,
            swap=0,
            fee=0,
        ),
    ]
    orders = [
        NS(
            ticket=42,
            position_id=42,
            magic=config["magic"],
            symbol="NAS100",
            comment=intent["comment"],
            type=1,
            state=4,
            volume_initial=volume,
            volume_current=0,
            sl=110,
            tp=77.5,
        ),
        NS(
            ticket=43,
            position_id=42,
            magic=config["magic"],
            symbol="NAS100",
            type=0,
            state=4,
            volume_initial=volume,
            volume_current=0,
            sl=0,
            tp=0,
            comment="[sl 110]",
        ),
    ]
    api.history_deals_get = lambda *a, **kw: deals
    api.history_orders_get = lambda *a, **kw: orders
    return api, config, store, deals, orders


def test_verify_recovers_confirmed_closed_intent_without_replay_or_other_state_changes(tmp_path):
    from az03_mt5.closed_trade import recover_closed_trade_halt

    api, config, store, _, _ = objects(tmp_path)
    before = copy.deepcopy(store.data)
    result = recover_closed_trade_halt(api, config, tmp_path, NOW, clock=lambda: NOW)
    assert result["recovered"]
    assert encode(StateStore(store.path).data) == encode(
        before | dict(halt=None, intent=None, position=None)
    )
    assert (tmp_path / "closed-trade-recovery.json").exists()
    assert not api.sent


def test_runtime_retires_verified_closed_intent_without_latching_or_reentering(tmp_path):
    from az03_mt5.execution import Executor

    api, config, store, _, _ = objects(tmp_path)
    store.data["halt"] = None
    store.save()
    before = copy.deepcopy(store.data)
    executor = Executor(api, config, store, clock=lambda: NOW)
    executor.reconcile(NOW)
    assert encode(store.data) == encode(before | dict(intent=None, position=None))
    assert not api.sent


def test_runtime_keeps_unrelated_halt_even_after_closed_intent_retired(tmp_path):
    from az03_mt5.execution import Executor

    api, config, store, _, _ = objects(tmp_path)
    store.data["halt"] = "unrelated failure"
    store.save()
    Executor(api, config, store, clock=lambda: NOW).reconcile(NOW)
    assert store.data["halt"] == "unrelated failure" and not api.sent


@pytest.mark.parametrize(
    "problem",
    [
        "missing_exit",
        "partial_exit",
        "duplicate",
        "wrong_magic",
        "wrong_side",
        "wrong_order",
        "missing_orders",
        "different_account",
        "pending_order",
        "position",
        "amendment",
        "missing_attempt",
        "missing_region",
        "second_history",
        "second_position",
        "stale_verification",
        "offset",
        "unrelated_halt",
        "unrelated_bot_deal",
    ],
)
def test_closed_intent_recovery_refuses_uncertainty(tmp_path, problem):
    from az03_mt5.closed_trade import recover_closed_trade_halt

    api, config, store, deals, orders = objects(tmp_path)
    if problem == "missing_exit":
        deals.pop()
    if problem == "partial_exit":
        deals[-1].volume = 0.3
    if problem == "duplicate":
        deals.append(deals[-1])
    if problem == "wrong_magic":
        deals[-1].magic += 1
    if problem == "wrong_side":
        deals[-1].type = 1
    if problem == "wrong_order":
        orders[0].ticket = 999
    if problem == "missing_orders":
        api.history_orders_get = lambda **kw: None
    if problem == "different_account":
        api.account_info = lambda: NS(login=8, server="test")
    if problem == "pending_order":
        api.orders_get = lambda: [NS(ticket=77)]
    if problem == "position":
        api.positions = [NS(ticket=77)]
    if problem == "amendment":
        store.data["amendment"] = dict(ticket=42)
    if problem == "missing_attempt":
        store.data["attempts"] = []
    if problem == "missing_region":
        store.data["consumed"] = []
    if problem == "stale_verification":
        config["readiness_checked"] = (NOW - timedelta(minutes=2)).isoformat()
    if problem == "offset":
        store.data["offset"] = 2
    if problem == "unrelated_halt":
        store.data["halt"] = "archive price revision"
    if problem == "unrelated_bot_deal":
        deals.append(NS(**(vars(deals[-1]) | dict(ticket=3, position_id=99))))
    if problem in ("second_history", "second_position"):
        reads = 0

        def history(*a, **kw):
            nonlocal reads
            reads += 1
            if reads == 2:
                if problem == "second_history":
                    deals[-1].price += 1
                else:
                    api.positions = [NS(ticket=99)]
            return deals

        api.history_deals_get = history
    store.save()
    before = encode(store.data)
    result = recover_closed_trade_halt(api, config, tmp_path, NOW, clock=lambda: NOW)
    assert not result["recovered"]
    assert encode(StateStore(store.path).data) == before and not api.sent
