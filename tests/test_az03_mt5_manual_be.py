"""Manual opt-in must permit SLTP only, with durable per-position ownership."""

from datetime import timedelta
from types import SimpleNamespace as NS

import pytest
from test_az03_mt5_execution import NOW, Terminal, live_config

from az03_mt5.state import StateStore
from indicators.domain import Candle


def bars(reject=False):
    result = [
        Candle("NAS100", "M5", NOW - timedelta(minutes=5 * (17 - i)), 100, 101, 99, 100, 1, 0.01)
        for i in range(17)
    ]
    if reject:
        result[-2] = Candle("NAS100", "M5", result[-2].open_time, 110, 112, 109, 111, 1, 0.01)
        result[-1] = Candle("NAS100", "M5", result[-1].open_time, 113, 114, 110, 111, 1, 0.01)
    return result


def objects(tmp_path):
    from az03_mt5.execution import Executor
    from az03_mt5.manual_be import ManualBE, enqueue

    api = Terminal()
    api.positions = [
        NS(
            ticket=50,
            identifier=500,
            symbol="NAS100",
            magic=0,
            type=0,
            volume=1.0,
            price_open=100.0,
            sl=90.0,
            tp=140.0,
            swap=0.0,
        )
    ]
    config = live_config()
    store = StateStore(tmp_path / "state.json")
    executor = Executor(api, config, store, clock=lambda: NOW)
    manager = ManualBE(executor)
    expected = {
        k: getattr(api.positions[0], k)
        for k in (
            "ticket",
            "identifier",
            "symbol",
            "magic",
            "type",
            "volume",
            "price_open",
            "sl",
            "tp",
        )
    }
    enqueue(
        tmp_path,
        config,
        dict(action="adopt", expected=expected, initial_sl=90.0, confirmed=True),
        now=NOW,
    )
    manager.process(bars(), 0.01)
    return api, store, manager


def record(manager):
    return manager.snapshot()["records"]["50:500"]


def test_optin_persists_without_sending_or_touching_bot_state(tmp_path):
    api, store, manager = objects(tmp_path)
    r = record(manager)
    assert r["initial_sl"] == 90 and r["entry"] == 100 and r["status"] == "watching"
    assert not r["earned"] and not api.sent and store.data["position"] is None
    assert not store.data["attempts"] and not store.data["consumed"]
    from az03_mt5.manual_be import ManualBE

    assert record(ManualBE(manager.executor)) == r


def test_prior_profit_then_liquidity_rejection_sends_only_sltp_preserving_tp(tmp_path):
    api, store, manager = objects(tmp_path)
    # Adoption skips all old signals. These closes occur after opt-in.
    later = [
        Candle(
            b.symbol,
            b.timeframe,
            b.open_time + timedelta(minutes=10),
            b.open,
            b.high,
            b.low,
            b.close,
            b.volume,
            b.spread,
        )
        for b in bars(True)
    ]
    manager.executor.clock = lambda: NOW + timedelta(minutes=10, seconds=5)
    api.symbol_info_tick = lambda symbol: NS(
        time=(NOW + timedelta(minutes=10, seconds=5)).timestamp() + 10800, bid=111.0, ask=111.01
    )

    def send(request):
        from az03_mt5.manual_be import read_state

        assert read_state(tmp_path)["records"]["50:500"]["amendment"]
        api.sent.append(request)
        api.positions[0].sl = request["sl"]
        return NS(retcode=10009)

    api.order_send = send
    manager.process(later, 0.01)
    assert len(api.sent) == 1
    req = api.sent[0]
    assert req["action"] == api.TRADE_ACTION_SLTP and req["position"] == 50
    assert req["tp"] == 140 and req["sl"] >= 100 and "volume" not in req
    assert record(manager)["status"] == "be_set" and store.data["halt"] is None


def test_profit_without_sweep_never_sends(tmp_path):
    api, _, manager = objects(tmp_path)
    later = [
        Candle("NAS100", "M5", NOW + timedelta(minutes=i * 5), 110, 112, 109, 111, 1, 0.01)
        for i in range(2)
    ]
    manager.executor.clock = lambda: NOW + timedelta(minutes=10, seconds=5)
    api.symbol_info_tick = lambda symbol: NS(
        time=manager.executor.clock().timestamp() + 10800, bid=111.0, ask=111.01
    )
    manager.process(bars() + later, 0.01)
    assert record(manager)["earned"] and not api.sent


@pytest.mark.parametrize(
    "field,value",
    [
        ("identifier", 999),
        ("magic", 1),
        ("volume", 0.5),
        ("price_open", 101),
        ("tp", 150),
        ("sl", 89),
    ],
)
def test_changed_manual_position_pauses_without_sending(tmp_path, field, value):
    api, _, manager = objects(tmp_path)
    setattr(api.positions[0], field, value)
    manager.process(bars(), 0.01)
    assert record(manager)["status"] == "blocked" and not api.sent


def test_uncertain_amendment_never_retries_after_restart(tmp_path):
    api, _, manager = objects(tmp_path)
    from az03_mt5.manual_be import ManualBE

    data = manager.snapshot()
    data["records"]["50:500"]["amendment"] = dict(sl=102.0, tp=140.0)
    manager.save(data)
    restarted = ManualBE(manager.executor)
    restarted.process(bars(), 0.01)
    assert record(restarted)["status"] == "blocked" and record(restarted)["amendment"]
    assert not api.sent


def test_unmanage_preserves_server_sl_tp_and_audit(tmp_path):
    from az03_mt5.manual_be import enqueue

    api, _, manager = objects(tmp_path)
    enqueue(tmp_path, manager.executor.config, dict(action="release", key="50:500"), now=NOW)
    manager.process(bars(), 0.01)
    assert record(manager)["status"] == "released" and not api.sent
    assert api.positions[0].sl == 90 and api.positions[0].tp == 140


@pytest.mark.parametrize(
    "problem",
    [
        "other_symbol",
        "bot_magic",
        "no_sl",
        "no_confirm",
        "invalid_initial",
        "nan",
        "stale_snapshot",
    ],
)
def test_adoption_rejects_unsafe_or_stale_selection(tmp_path, problem):
    from az03_mt5.execution import Executor
    from az03_mt5.manual_be import ManualBE, enqueue

    api = Terminal()
    p = NS(
        ticket=50,
        identifier=500,
        symbol="NAS100",
        magic=0,
        type=0,
        volume=1.0,
        price_open=100.0,
        sl=90.0,
        tp=140.0,
        swap=0.0,
    )
    api.positions = [p]
    cfg = live_config()
    if problem == "other_symbol":
        p.symbol = "XAUUSD"
    if problem == "bot_magic":
        p.magic = cfg["magic"]
    if problem == "no_sl":
        p.sl = 0
    expected = {
        k: getattr(p, k)
        for k in (
            "ticket",
            "identifier",
            "symbol",
            "magic",
            "type",
            "volume",
            "price_open",
            "sl",
            "tp",
        )
    }
    payload = dict(action="adopt", expected=expected, initial_sl=90.0, confirmed=True)
    if problem == "no_confirm":
        payload["confirmed"] = False
    if problem == "invalid_initial":
        payload["initial_sl"] = 101
    if problem == "nan":
        payload["initial_sl"] = float("nan")
    if problem == "stale_snapshot":
        p.tp = 150
    manager = ManualBE(Executor(api, cfg, StateStore(tmp_path / "state.json"), clock=lambda: NOW))
    try:
        enqueue(tmp_path, cfg, payload, now=NOW)
        manager.process(bars(), 0.01)
    except ValueError:
        pass
    assert not manager.snapshot()["records"] and not api.sent


def test_runner_polls_manual_be_even_while_waiting_for_same_close(tmp_path):
    from test_h1_m5_account import SPEC

    from az03_mt5.runtime import Runner

    api, store, manager = objects(tmp_path)
    store.data["last_close"] = NOW
    api.positions[0].tp = 150
    runner = Runner(api, manager.executor.config, store, scanner=lambda *a: [], clock=lambda: NOW)
    out = runner.process(bars(), [], SPEC, NOW)
    assert out["action"] == "waiting_for_close"
    assert record(manager)["status"] == "blocked" and not api.sent


def test_dashboard_queues_consent_only_and_exposes_registry(tmp_path, monkeypatch):
    import az03_mt5.web_service as web
    from az03_mt5.state import atomic_json

    api, _, manager = objects(tmp_path)
    # Existing record is retained; queue a release without invoking MT5 writes.
    atomic_json(tmp_path / "config.json", manager.executor.config)
    atomic_json(tmp_path / "status.json", dict(at=NOW.isoformat(), mode="live"))
    svc = web.DashboardService(
        tmp_path, collector=lambda days: dict(available=True, positions=[]), clock=lambda: NOW
    )
    svc.manual_be(dict(action="release", key="50:500"))
    out = svc.snapshot()
    assert out["manual_be"]["records"]["50:500"]["status"] == "watching"
    assert out["manual_be"]["commands"][-1]["action"] == "release" and not api.sent


@pytest.mark.parametrize("gate", ["deadline", "readiness", "news"])
def test_slow_durable_send_write_rechecks_all_gates_before_native_send(tmp_path, gate):
    api, _, manager = objects(tmp_path)
    current = [NOW + timedelta(minutes=10, seconds=5)]
    manager.executor.clock = lambda: current[0]
    api.symbol_info_tick = lambda symbol: NS(
        time=current[0].timestamp() + 10800, bid=111.0, ask=111.01
    )
    if gate == "readiness":
        manager.executor.config.update(
            readiness_required=True,
            readiness_expires=(current[0] + timedelta(seconds=2)).isoformat(),
        )
    if gate == "news":
        manager.executor.config["calendar"]["events"] = [
            dict(
                currency="USD",
                impact="High",
                time=(current[0] + timedelta(minutes=2, seconds=2)).isoformat(),
            )
        ]
    original_save = manager.save

    def slow_save(data):
        original_save(data)
        if (data["records"]["50:500"].get("amendment") or {}).get("phase") == "sending":
            current[0] += timedelta(seconds=20 if gate == "deadline" else 3)

    manager.save = slow_save
    later = [
        Candle(
            b.symbol,
            b.timeframe,
            b.open_time + timedelta(minutes=10),
            b.open,
            b.high,
            b.low,
            b.close,
            b.volume,
            b.spread,
        )
        for b in bars(True)
    ]
    manager.process(later, 0.01)
    assert not api.sent and record(manager)["amendment"] is None


def test_web_manual_be_lock_contention_is_retryable_validation_error(tmp_path):
    from az03_mt5.state import ProcessLock, atomic_json
    from az03_mt5.web_service import DashboardService

    _, _, manager = objects(tmp_path)
    atomic_json(tmp_path / "config.json", manager.executor.config)
    svc = DashboardService(tmp_path, clock=lambda: NOW)
    with ProcessLock(tmp_path / "manual-be.lock"):
        with pytest.raises(ValueError, match="busy"):
            svc.manual_be(dict(action="release", key="50:500"))


def test_explicit_selection_can_manage_position_sizer_magic(tmp_path):
    from az03_mt5.execution import Executor
    from az03_mt5.manual_be import ManualBE, enqueue

    api = Terminal()
    api.positions = [
        NS(
            ticket=50,
            identifier=500,
            symbol="NAS100",
            magic=2022052714,
            type=0,
            volume=1.0,
            price_open=100.0,
            sl=90.0,
            tp=140.0,
            swap=0.0,
        )
    ]
    cfg = live_config()
    p = api.positions[0]
    expected = {
        k: getattr(p, k)
        for k in (
            "ticket",
            "identifier",
            "symbol",
            "magic",
            "type",
            "volume",
            "price_open",
            "sl",
            "tp",
        )
    }
    enqueue(
        tmp_path,
        cfg,
        dict(action="adopt", expected=expected, initial_sl=90.0, confirmed=True),
        now=NOW,
    )
    manager = ManualBE(Executor(api, cfg, StateStore(tmp_path / "state.json"), clock=lambda: NOW))
    manager.process(bars(), 0.01)
    assert record(manager)["expected"]["magic"] == 2022052714 and not api.sent


def test_released_position_can_be_opted_in_again_with_fresh_consent(tmp_path):
    from az03_mt5.manual_be import enqueue

    api, _, manager = objects(tmp_path)
    enqueue(tmp_path, manager.executor.config, dict(action="release", key="50:500"), now=NOW)
    manager.process(bars(), 0.01)
    expected = record(manager)["expected"]
    enqueue(
        tmp_path,
        manager.executor.config,
        dict(action="adopt", expected=expected, initial_sl=90.0, confirmed=True),
        now=NOW,
    )
    manager.process(bars(), 0.01)
    assert (
        record(manager)["status"] == "watching"
        and record(manager)["history"][-1]["status"] == "released"
    )
    assert not api.sent


def ready_rejection(api, manager):
    manager.executor.clock = lambda: NOW + timedelta(minutes=10, seconds=5)
    api.symbol_info_tick = lambda symbol: NS(
        time=manager.executor.clock().timestamp() + 10800, bid=111.0, ask=111.01
    )
    return [
        Candle(
            b.symbol,
            b.timeframe,
            b.open_time + timedelta(minutes=10),
            b.open,
            b.high,
            b.low,
            b.close,
            b.volume,
            b.spread,
        )
        for b in bars(True)
    ]


def test_actual_unknown_send_stays_blocked_after_restart_and_release(tmp_path):
    from az03_mt5.manual_be import ManualBE, enqueue

    api, _, manager = objects(tmp_path)
    later = ready_rejection(api, manager)
    manager.process(later, 0.01)
    assert len(api.sent) == 1 and record(manager)["amendment"]
    enqueue(
        tmp_path,
        manager.executor.config,
        dict(action="release", key="50:500"),
        now=manager.executor.clock(),
    )
    restarted = ManualBE(manager.executor)
    restarted.process(later, 0.01)
    assert (
        len(api.sent) == 1
        and record(restarted)["amendment"]
        and record(restarted)["status"] == "blocked"
    )


@pytest.mark.parametrize("gate", ["observe", "halt", "expired", "news", "wrong_account"])
def test_no_manual_send_when_execution_gates_fail(tmp_path, gate):
    api, store, manager = objects(tmp_path)
    later = ready_rejection(api, manager)
    if gate == "observe":
        manager.executor.config["mode"] = "observe"
    if gate == "halt":
        store.data["halt"] = "test hold"
    if gate == "expired":
        manager.executor.config.update(readiness_required=True, readiness_expires=NOW.isoformat())
    if gate == "news":
        manager.executor.config["calendar"]["events"] = [
            dict(currency="USD", impact="High", time=manager.executor.clock().isoformat())
        ]
    if gate == "wrong_account":
        api.account_info = lambda: NS(login=999, server="other")
    try:
        manager.process(later, 0.01)
    except ValueError:
        assert gate == "wrong_account"
    assert not api.sent


def test_downtime_rejection_cannot_be_executed_late(tmp_path):
    api, _, manager = objects(tmp_path)
    later = ready_rejection(api, manager)
    manager.executor.clock = lambda: NOW + timedelta(minutes=11)
    api.symbol_info_tick = lambda symbol: NS(
        time=manager.executor.clock().timestamp() + 10800, bid=111.0, ask=111.01
    )
    manager.process(later, 0.01)
    assert record(manager)["earned"] and not api.sent


def test_short_be_uses_ask_and_never_changes_target(tmp_path):
    from az03_mt5.execution import Executor
    from az03_mt5.manual_be import ManualBE, enqueue

    api = Terminal()
    p = NS(
        ticket=50,
        identifier=500,
        symbol="NAS100",
        magic=0,
        type=1,
        volume=1.0,
        price_open=100.0,
        sl=110.0,
        tp=60.0,
        swap=0.0,
    )
    api.positions = [p]
    cfg = live_config()
    expected = {
        k: getattr(p, k)
        for k in (
            "ticket",
            "identifier",
            "symbol",
            "magic",
            "type",
            "volume",
            "price_open",
            "sl",
            "tp",
        )
    }
    enqueue(
        tmp_path,
        cfg,
        dict(action="adopt", expected=expected, initial_sl=110.0, confirmed=True),
        now=NOW,
    )
    manager = ManualBE(Executor(api, cfg, StateStore(tmp_path / "state.json"), clock=lambda: NOW))
    manager.process(bars(), 0.01)
    later = ready_rejection(api, manager)
    later = [
        Candle(
            b.symbol,
            b.timeframe,
            b.open_time,
            200 - b.open,
            200 - b.low,
            200 - b.high,
            200 - b.close,
            b.volume,
            b.spread,
        )
        for b in later
    ]
    api.symbol_info_tick = lambda symbol: NS(
        time=manager.executor.clock().timestamp() + 10800, bid=88.99, ask=89.0
    )

    def send(request):
        api.sent.append(request)
        p.sl = request["sl"]
        return NS(retcode=10009)

    api.order_send = send
    manager.process(later, 0.01)
    assert len(api.sent) == 1 and api.sent[0]["sl"] <= 100 and api.sent[0]["tp"] == 60
