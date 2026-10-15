from datetime import timedelta
from types import SimpleNamespace as NS

from test_az03_mt5_execution import NOW, objects


def test_failed_actual_fill_target_correction_retains_intent_and_halts(tmp_path):
    api, store, executor, setup, plan = objects(tmp_path, "live")
    api.result = NS(retcode=10009, volume=plan["volume"], price=99.99, order=42, deal=9)

    def fill():
        plan["volume"] = store.data["intent"]["plan"]["volume"]
        api.result.volume = plan["volume"]
        api.positions = [
            NS(
                ticket=42,
                magic=420225,
                symbol="NAS100",
                comment="az03:" + setup.setup_id,
                type=0,
                price_open=99.99,
                volume=plan["volume"],
                sl=94,
                tp=113.5,
                time=NOW.timestamp() + 10800,
                swap=0,
            )
        ]

    api.before_send = fill
    executor.amend = lambda *args, **kwargs: "broker_stop_distance"
    executor.enter(setup, plan, NOW)
    assert store.data["intent"] is not None
    assert store.data["halt"]


def test_expired_signal_or_news_after_order_check_cannot_send(tmp_path):
    api, store, executor, setup, plan = objects(tmp_path, "live")
    current = NOW
    executor.clock = lambda: current

    def delayed_check(request):
        nonlocal current
        current = NOW + timedelta(seconds=16)
        return NS(retcode=0)

    api.order_check = delayed_check
    executor.enter(setup, plan, NOW)
    assert not api.sent


def test_crash_partial_fill_halts_after_reconciliation(tmp_path):
    api, store, executor, setup, plan = objects(tmp_path, "live")
    store.data["intent"] = dict(
        phase="sending", setup=setup, plan=plan, at=NOW, comment="az03:" + setup.setup_id
    )
    api.positions = [
        NS(
            ticket=42,
            magic=420225,
            symbol="NAS100",
            comment="az03:" + setup.setup_id,
            type=0,
            price_open=100,
            volume=0.5,
            sl=94,
            tp=113.5,
            swap=0,
            time=NOW.timestamp() + 10800,
        )
    ]
    executor.reconcile(NOW)
    assert store.data["halt"]
    assert len(store.data["consumed"]) == 1


def test_tracked_position_protection_removed_halts(tmp_path):
    api, store, executor, setup, plan = objects(tmp_path, "live")
    store.data["position"] = dict(
        ticket=42,
        setup=setup,
        entry=100,
        initial_sl=94,
        tp=113.5,
        earned=False,
        at=NOW,
        pending_sl=None,
    )
    api.positions = [
        NS(
            ticket=42,
            magic=420225,
            symbol="NAS100",
            comment="az03:" + setup.setup_id,
            type=0,
            price_open=100,
            volume=plan["volume"],
            sl=0,
            tp=0,
            swap=0,
        )
    ]
    executor.reconcile(NOW)
    assert store.data["halt"]


def test_exact_one_r_close_does_not_earn_be():
    from test_h1_m5_structure import candles

    from az03_mt5.management import be_stop

    bars = candles([(100.1, 100.3, 100, 100.2)], "M5")
    assert not be_stop(bars, 100.1, 100.0, 100.0, 1, False, "long", 0.01, 0)[1]


def test_downtime_replays_earned_closes_without_retroactive_be_orders(tmp_path):
    from test_h1_m5_account import SPEC
    from test_h1_m5_structure import candles

    from az03_mt5.runtime import Runner

    api, store, executor, setup, plan = objects(tmp_path, "live")
    bars = candles(
        [(112, 114, 110, 113)] + [(106, 114, 102, 105)] * 5 + [(115, 115, 102, 104)],
        "M5",
        NOW - timedelta(minutes=35),
    )
    store.data["position"] = dict(
        ticket=42,
        setup=setup,
        entry=100,
        initial_sl=94,
        tp=113.5,
        earned=False,
        at=NOW - timedelta(minutes=40),
        pending_sl=None,
        managed_close=NOW - timedelta(minutes=40),
    )
    api.positions = [
        NS(
            ticket=42,
            magic=420225,
            symbol="NAS100",
            type=0,
            price_open=100,
            volume=1,
            sl=94,
            tp=113.5,
            swap=0,
        )
    ]
    runner = Runner(api, executor.config, store, clock=lambda: NOW)
    amendments = []
    runner.executor.amend = lambda *args: amendments.append(args) or "amended"
    runner.manage(bars, SPEC, NOW)
    assert store.data["position"]["earned"]
    assert len(amendments) == 1
    assert store.data["position"]["managed_close"] == NOW


def test_clock_offset_change_between_feed_and_send_rejected(tmp_path):
    api, store, executor, setup, plan = objects(tmp_path, "live")
    store.data["offset"] = 3
    api.symbol_info_tick = lambda *args: NS(time=NOW.timestamp() + 7200, ask=100, bid=99.99)
    try:
        executor.enter(setup, plan, NOW)
    except ValueError:
        pass
    assert not api.sent


def test_unresolved_amendment_survives_restart_without_resending(tmp_path):
    api, store, executor, setup, plan = objects(tmp_path, "live")
    store.data["position"] = dict(
        ticket=42,
        setup=setup,
        entry=100,
        initial_sl=94,
        tp=113.5,
        earned=True,
        at=NOW,
        pending_sl=100,
    )
    store.data["amendment"] = dict(ticket=42, sl=100, tp=113.5, at=NOW)
    api.positions = [
        NS(
            ticket=42,
            magic=420225,
            symbol="NAS100",
            comment="az03:" + setup.setup_id,
            type=0,
            price_open=100,
            volume=1,
            sl=94,
            tp=113.5,
            swap=0,
        )
    ]
    store.save()
    executor.reconcile(NOW)
    assert store.data["halt"] and not api.sent


def test_netting_or_wrong_hedge_account_rejected(tmp_path):
    api, store, executor, setup, plan = objects(tmp_path, "live")
    account = api.account_info()
    account.margin_mode = 0
    api.account_info = lambda: account
    try:
        executor.enter(setup, plan, NOW)
    except ValueError:
        pass
    assert not api.sent


def test_adverse_deviation_is_added_to_cost_reserve(tmp_path):
    api, store, executor, setup, plan = objects(tmp_path, "live")
    executor.config["deviation"] = 100
    executor.enter(setup, plan, NOW)
    assert api.sent[0]["volume"] == 11.11  # 6 stop +2 costs +1 adverse price-point reserve


def test_tracked_position_volume_or_direction_change_halts(tmp_path):
    api, store, executor, setup, plan = objects(tmp_path, "live")
    store.data["position"] = dict(
        ticket=42,
        setup=setup,
        entry=100,
        initial_sl=94,
        active_sl=94,
        volume=1,
        type=0,
        tp=113.5,
        earned=False,
        at=NOW,
        pending_sl=None,
    )
    api.positions = [
        NS(
            ticket=42,
            magic=420225,
            symbol="NAS100",
            comment="az03:" + setup.setup_id,
            type=0,
            price_open=100,
            volume=2,
            sl=94,
            tp=113.5,
            swap=0,
        )
    ]
    executor.reconcile(NOW)
    assert store.data["halt"]


def test_permitted_adverse_fill_uses_deviation_reserve_once(tmp_path):
    api, store, executor, setup, plan = objects(tmp_path, "live")
    api.result = NS(retcode=10009, volume=1, price=100.1, order=42, deal=9)

    def fill():
        volume = store.data["intent"]["plan"]["volume"]
        api.result.volume = volume
        api.positions = [
            NS(
                ticket=42,
                magic=420225,
                symbol="NAS100",
                comment="az03:" + setup.setup_id,
                type=0,
                price_open=100.1,
                volume=volume,
                sl=94,
                tp=113.83,
                swap=0,
                time=NOW.timestamp() + 10800,
            )
        ]

    api.before_send = fill
    executor.enter(setup, plan, NOW)
    assert store.data["halt"] is None
    assert store.data["intent"] is None


def test_exact_decimal_target_does_not_extend_an_extra_tick(tmp_path):
    from az03_mt5.risk import size_order

    api, store, executor, setup, plan = objects(tmp_path)
    assert size_order(api, "NAS100", "long", 100.01, 99.97, 2)["tp"] == 100.10


def test_recovered_successful_amendment_preserves_confirmed_stop(tmp_path):
    api, store, executor, setup, plan = objects(tmp_path, "live")
    store.data["position"] = dict(
        ticket=42,
        setup=setup,
        entry=100,
        initial_sl=94,
        active_sl=94,
        volume=1,
        type=0,
        tp=113.5,
        earned=True,
        at=NOW,
        pending_sl=100,
    )
    store.data["amendment"] = dict(ticket=42, sl=100, tp=113.5, at=NOW)
    api.positions = [
        NS(
            ticket=42,
            magic=420225,
            symbol="NAS100",
            comment="az03:" + setup.setup_id,
            type=0,
            price_open=100,
            volume=1,
            sl=100,
            tp=113.5,
            swap=0,
        )
    ]
    executor.reconcile(NOW)
    assert store.data["halt"] is None and store.data["position"]["active_sl"] == 100


def test_foreign_position_tick_must_be_fresh(tmp_path):
    api, store, executor, setup, plan = objects(tmp_path, "live")
    api.positions = [
        NS(ticket=99, magic=1, symbol="XAUUSD", type=0, price_open=4000, volume=1, sl=3990, tp=4100)
    ]
    old_tick = api.symbol_info_tick
    api.symbol_info_tick = lambda s: (
        old_tick(s) if s == "NAS100" else NS(time=NOW.timestamp() + 10800 - 60, ask=4000, bid=3999)
    )
    try:
        executor.enter(setup, plan, NOW)
    except ValueError:
        pass
    assert not api.sent
