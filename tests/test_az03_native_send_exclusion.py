"""Exercise actual legacy financial call sites, using isolated broker adapters."""

import json
import sys
from datetime import timedelta
from types import SimpleNamespace as NS

import pytest
from test_az03_mt5_execution import NOW, objects
from test_az03_mt5_manual_be import bars
from test_az03_mt5_manual_be import objects as manual_objects

from az03_mt5.ownership import ownership_guard
from az03_mt5.state import ProcessLock
from indicators.domain import Candle


def require_lock_held(home):
    with pytest.raises(RuntimeError):
        with ownership_guard(home):
            pytest.fail("financial call escaped ownership exclusion")


def test_actual_entry_send_holds_ownership_lock(tmp_path):
    api, store, e, setup, plan = objects(tmp_path, "live")
    api.before_send = lambda: require_lock_held(tmp_path)
    e.enter(setup, plan, NOW)
    assert len(api.sent) == 1 and store.data["intent"] is not None


def test_actual_sltp_repair_send_holds_ownership_lock(tmp_path):
    api, store, e, _, _ = objects(tmp_path, "live")
    api.positions = [
        NS(ticket=42, magic=e.config["magic"], symbol="NAS100", type=0, sl=94, tp=113.5)
    ]
    store.data["position"] = dict(ticket=42, tp=113.5)
    api.before_send = lambda: require_lock_held(tmp_path)
    e.amend(42, 94, 113.5, NOW, fixing_target=True)
    assert len(api.sent) == 1 and store.data["amendment"] is not None


def test_actual_manual_send_holds_ownership_lock(tmp_path):
    api, _, manager = manual_objects(tmp_path)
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
        time=manager.executor.clock().timestamp() + 10800, bid=111.0, ask=111.01
    )

    def send(request):
        require_lock_held(tmp_path)
        api.sent.append(request)
        api.positions[0].sl = request["sl"]
        return NS(retcode=10009)

    api.order_send = send
    manager.process(later, 0.01)
    assert len(api.sent) == 1


def test_entry_owner_change_preserves_intent_and_never_sends(tmp_path):
    api, store, e, setup, plan = objects(tmp_path, "live")
    save = store.save

    def transition():
        save()
        if store.data.get("intent"):
            (tmp_path / "config.json").write_text(json.dumps({"execution_owner": "native"}))

    store.save = transition
    with pytest.raises(ValueError):
        e.enter(setup, plan, NOW)
    assert not api.sent and store.data["attempts"] and store.data["intent"] and store.data["halt"]


@pytest.mark.parametrize("command", ["observe", "verify", "install"])
def test_startup_holds_bot_lock_before_mt5_initialization(tmp_path, monkeypatch, command):
    from az03_mt5.runtime import main

    calls = []

    def initialize(**kwargs):
        with pytest.raises(RuntimeError):
            with ProcessLock(tmp_path / "bot.lock"):
                pytest.fail("MT5 initialized without stopped-runner exclusion")
        calls.append("init")
        return False

    monkeypatch.setitem(sys.modules, "MetaTrader5", NS(initialize=initialize))
    with pytest.raises(RuntimeError, match="initialization failed"):
        main([command, "--home", str(tmp_path)])
    assert calls == ["init"]


def test_web_manual_enqueue_holds_ownership_exclusion(tmp_path, monkeypatch):
    from test_az03_mt5_web_service import prepare

    from az03_mt5 import web_service

    prepare(tmp_path)
    service = web_service.DashboardService(
        tmp_path, clock=lambda: NOW, collector=lambda days: {"available": False}
    )

    def enqueue(*args, **kwargs):
        require_lock_held(tmp_path)
        return {"queued": True}

    monkeypatch.setattr(web_service, "enqueue", enqueue)
    assert service.manual_be({}) == {"queued": True}
