from datetime import UTC, datetime, timedelta
from types import SimpleNamespace as NS

import pytest
from test_az03_mt5_risk import Pricing, account, config
from test_shared_source_m5_protection import fixture

NOW = datetime(2026, 10, 14, 12, tzinfo=UTC)


class Terminal(Pricing):
    TRADE_ACTION_DEAL = 1
    TRADE_ACTION_SLTP = 6
    ORDER_TIME_GTC = 0
    ORDER_FILLING_FOK = 0
    TRADE_RETCODE_DONE = 10009

    def __init__(self):
        self.sent = []
        self.positions = []
        self.result = None
        self.before_send = lambda: None

    def account_info(self):
        return account()

    def terminal_info(self):
        return NS(connected=True, trade_allowed=True, tradeapi_disabled=False)

    def symbol_info_tick(self, symbol):
        return NS(time=NOW.timestamp() + 10800, ask=100, bid=99.99)

    def symbol_info(self, symbol):
        return NS(
            volume_min=0.01,
            volume_step=0.01,
            volume_max=500,
            trade_tick_size=0.01,
            trade_tick_value_loss=0.01,
            point=0.01,
            trade_stops_level=10,
            filling_mode=1,
        )

    def order_calc_margin(self, *args):
        return 100

    def positions_get(self, **kwargs):
        return self.positions

    def orders_get(self):
        return []

    def history_deals_get(self, *args):
        return []

    def order_check(self, request):
        return NS(retcode=0)

    def order_send(self, request):
        self.before_send()
        self.sent.append(request)
        return self.result


def live_config():
    return config() | dict(
        mode="live",
        live_authorized=True,
        clock_confirmed=True,
        reserve_per_lot=2,
        deviation=10,
        calendar=dict(
            verified=True,
            fetched_at=NOW.isoformat(),
            events=[],
            start=(NOW - timedelta(days=1)).isoformat(),
            end=(NOW + timedelta(days=1)).isoformat(),
        ),
    )


def objects(tmp_path, mode="observe"):
    from dataclasses import replace

    from az03_mt5.execution import Executor
    from az03_mt5.risk import size_order
    from az03_mt5.state import StateStore

    api = Terminal()
    bars, setup = fixture()
    setup = replace(setup, inversion_time=NOW, setup_id="a" * 24)
    store = StateStore(tmp_path / "state.json")
    c = live_config() | dict(mode=mode)
    plan = size_order(api, "NAS100", "long", 100, 94, 2)
    return api, store, Executor(api, c, store, clock=lambda: NOW), setup, plan


def test_observe_never_sends_and_serialization_roundtrip(tmp_path):
    api, store, executor, setup, plan = objects(tmp_path)
    executor.enter(setup, plan, NOW)
    assert not api.sent
    store.data["sample"] = setup
    store.save()
    from az03_mt5.state import StateStore

    restored = StateStore(store.path).data["sample"]
    assert restored.inversion_time == NOW and restored.details == setup.details


def test_unknown_send_intent_written_first_blocks_restart_retry(tmp_path):
    api, store, executor, setup, plan = objects(tmp_path, "live")

    def check_intent():
        from az03_mt5.state import StateStore

        assert StateStore(store.path).data["intent"]["phase"] == "sending"

    api.before_send = check_intent
    executor.enter(setup, plan, NOW)
    assert len(api.sent) == 1 and store.data["halt"]
    from az03_mt5.execution import Executor
    from az03_mt5.state import StateStore

    restarted = Executor(api, live_config(), StateStore(store.path), clock=lambda: NOW)
    restarted.enter(setup, plan, NOW)
    assert len(api.sent) == 1


def test_confirmed_fill_consumes_region_and_never_amends_foreign(tmp_path):
    api, store, executor, setup, plan = objects(tmp_path, "live")
    api.result = NS(retcode=10009, volume=plan["volume"], price=100, order=42, deal=9)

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
                price_open=100,
                volume=plan["volume"],
                sl=94,
                tp=113.5,
                time=NOW.timestamp() + 10800,
                swap=0,
            )
        ]

    api.before_send = fill
    executor.enter(setup, plan, NOW)
    assert len(store.data["consumed"]) == 1
    assert store.data["position"]["ticket"] == 42
    api.positions[0].magic = 3
    with pytest.raises(ValueError, match="ownership"):
        executor.amend(42, 100, 113.5, NOW)
    assert len(api.sent) == 1


def test_partial_fill_reconciles_region_but_halts(tmp_path):
    api, store, executor, setup, plan = objects(tmp_path, "live")
    api.result = NS(retcode=10010, volume=0.5, price=100, order=42, deal=9)
    executor.enter(setup, plan, NOW)
    assert store.data["halt"]
    executor.enter(setup, plan, NOW)
    assert len(api.sent) == 1


def test_singleton_lock_and_corrupt_state_fail_closed(tmp_path):
    from az03_mt5.state import ProcessLock, StateStore

    with ProcessLock(tmp_path / "bot.lock"):
        with pytest.raises(RuntimeError):
            with ProcessLock(tmp_path / "bot.lock"):
                pass
    (tmp_path / "bad.json").write_text("{broken")
    with pytest.raises(ValueError):
        StateStore(tmp_path / "bad.json")
