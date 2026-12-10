"""Broker reconnects must not be mistaken for a change of trading account."""

import json
import sys
from types import SimpleNamespace as NS

import pytest
from test_az03_mt5_execution import NOW, Terminal, live_config


@pytest.mark.parametrize("outage", ["missing_account", "offline"])
def test_disconnected_execution_snapshot_blocks_without_claiming_account_changed(tmp_path, outage):
    from test_az03_mt5_execution import objects

    api, store, executor, setup, plan = objects(tmp_path, "live")
    if outage == "missing_account":
        api.account_info = lambda: None
    else:
        api.terminal_info = lambda: NS(connected=False, trade_allowed=True, tradeapi_disabled=False)
    with pytest.raises(ValueError) as error:
        executor.snapshot()
    assert type(error.value).__name__ == "AccountUnavailable"
    assert not api.sent and store.data["halt"] is None


def failed_loop(tmp_path, monkeypatch, account, intent=None):
    import az03_mt5.runtime as runtime
    from az03_mt5.state import StateStore, atomic_json

    api = Terminal()
    api.initialize = lambda **kw: True
    api.shutdown = lambda: None
    api.account_info = lambda: account
    monkeypatch.setitem(sys.modules, "MetaTrader5", api)
    atomic_json(tmp_path / "config.json", live_config())
    store = StateStore(tmp_path / "state.json")
    store.data["intent"] = intent
    store.save()
    monkeypatch.setattr(runtime, "preflight", lambda *a: dict(blockers=[]))
    monkeypatch.setattr(runtime, "refresh_calendar", lambda *a: live_config()["calendar"])
    assert runtime.main(["live", "--once", "--home", str(tmp_path)]) == 0
    assert not api.sent
    return StateStore(store.path).data, json.loads((tmp_path / "status.json").read_text())


def test_missing_account_waits_without_sticky_binding_halt(tmp_path, monkeypatch):
    state, status = failed_loop(tmp_path, monkeypatch, None)
    assert state["halt"] is None and status["action"] == "waiting_for_account"


def test_real_account_change_still_persists_halt(tmp_path, monkeypatch):
    state, status = failed_loop(tmp_path, monkeypatch, NS(login=999, server="other"))
    assert state["halt"] == "account binding changed" and status["action"] == "blocked"


def test_disconnect_with_uncertain_send_does_not_enable_retries(tmp_path, monkeypatch):
    state, status = failed_loop(tmp_path, monkeypatch, None, intent=dict(phase="sending"))
    assert (
        state["halt"] and state["intent"] == dict(phase="sending") and status["action"] == "blocked"
    )


@pytest.mark.parametrize(
    "missing", ["account_info", "positions_get", "orders_get", "terminal_info", "symbol_info_tick"]
)
def test_disconnect_at_final_preflight_waits_without_persisting_halt(
    tmp_path, monkeypatch, missing
):
    from test_h1_m5_account import SPEC

    import az03_mt5.runtime as runtime
    from az03_mt5.state import StateStore, atomic_json

    api = Terminal()
    api.initialize = lambda **kw: True
    api.shutdown = lambda: None
    monkeypatch.setitem(sys.modules, "MetaTrader5", api)
    atomic_json(tmp_path / "config.json", live_config())
    original = runtime.preflight
    calls = 0

    def preflight(*args):
        nonlocal calls
        calls += 1
        if calls == 1:
            return dict(blockers=[])
        setattr(api, missing, lambda *a: None)
        return original(*args)

    monkeypatch.setattr(runtime, "preflight", preflight)
    monkeypatch.setattr(runtime, "load_feed", lambda *a: ([], []))
    monkeypatch.setattr(runtime, "symbol_spec", lambda *a: SPEC)
    monkeypatch.setattr(runtime, "refresh_calendar", lambda *a: live_config()["calendar"])
    assert runtime.main(["live", "--once", "--home", str(tmp_path)]) == 0
    status = json.loads((tmp_path / "status.json").read_text())
    assert StateStore(tmp_path / "state.json").data["halt"] is None
    assert status["action"] == "waiting_for_account" and not api.sent


def test_missing_feed_quote_waits_without_modifying_archive(tmp_path):
    from az03_mt5.execution import AccountUnavailable
    from az03_mt5.feed import Archive
    from az03_mt5.runtime import load_feed
    from az03_mt5.state import StateStore

    api = Terminal()
    api.symbol_info_tick = lambda *a: None
    archive = Archive(tmp_path / "feed.sqlite")
    with pytest.raises(AccountUnavailable):
        load_feed(api, archive, StateStore(tmp_path / "state.json"), NOW)
    assert archive.bars("M5") == [] and not api.sent


def test_explicit_verified_binding_recovery_preserves_entire_other_state(tmp_path):
    from test_az03_mt5_clock_recovery import recovery_objects

    from az03_mt5.readiness import recover_binding_halt
    from az03_mt5.state import StateStore

    api, config, store = recovery_objects(tmp_path)
    store.data["halt"] = "account binding changed"
    store.save()
    before = dict(store.data)
    out = recover_binding_halt(api, config, tmp_path, NOW, clock=lambda: NOW)
    assert out["recovered"] and StateStore(store.path).data == before | dict(halt=None)
    backup = json.loads((tmp_path / "account-binding-recovery.json").read_text())
    assert backup["previous_state"]["halt"] == "account binding changed" and not api.sent


def test_verified_recovery_of_legacy_missing_symbol_halt_preserves_state(tmp_path):
    from test_az03_mt5_clock_recovery import recovery_objects

    from az03_mt5.readiness import recover_feed_halt
    from az03_mt5.state import StateStore

    api, config, store = recovery_objects(tmp_path)
    store.data["halt"] = "'NoneType' object has no attribute 'point'"
    store.save()
    before = dict(store.data)
    out = recover_feed_halt(api, config, tmp_path, NOW, clock=lambda: NOW)
    assert out["recovered"] and StateStore(store.path).data == before | dict(halt=None)
    assert not api.sent


@pytest.mark.parametrize("outage", ["missing", "disappears", "invalid", "intent", "position"])
def test_feed_recovery_refuses_symbol_or_execution_uncertainty(tmp_path, outage):
    from test_az03_mt5_clock_recovery import recovery_objects

    from az03_mt5.readiness import recover_feed_halt
    from az03_mt5.state import StateStore

    api, config, store = recovery_objects(tmp_path)
    store.data["halt"] = "'NoneType' object has no attribute 'point'"
    if outage in ("intent", "position"):
        store.data[outage] = dict(unresolved=True)
    if outage == "missing":
        api.symbol_info = lambda symbol: None
    if outage == "invalid":
        api.symbol_info = lambda symbol: NS(point=float("nan"))
    if outage == "disappears":
        samples = iter([NS(point=.01), None])
        api.symbol_info = lambda symbol: next(samples)
    store.save()
    before = dict(store.data)
    out = recover_feed_halt(api, config, tmp_path, NOW, clock=lambda: NOW)
    assert not out["recovered"] and StateStore(store.path).data == before
    assert not api.sent


@pytest.mark.parametrize(
    "problem",
    [
        "foreign_account",
        "foreign_server",
        "binding",
        "intent",
        "position",
        "amendment",
        "deal",
        "pending",
        "offline",
    ],
)
def test_binding_recovery_refuses_account_or_execution_uncertainty(tmp_path, problem):
    from test_az03_mt5_clock_recovery import recovery_objects

    from az03_mt5.readiness import recover_binding_halt
    from az03_mt5.state import StateStore

    api, config, store = recovery_objects(tmp_path)
    store.data["halt"] = "account binding changed"
    if problem == "foreign_account":
        api.account_info = lambda: NS(login=99, server="test")
    if problem == "foreign_server":
        api.account_info = lambda: NS(login=7, server="other")
    if problem == "binding":
        store.data["binding"]["login"] = 99
    if problem in ("intent", "position", "amendment"):
        store.data[problem] = dict(unresolved=True)
    if problem == "deal":
        api.history_deals_get = lambda *a: [NS(magic=420225, symbol="NAS100")]
    if problem == "pending":
        api.orders_get = lambda: [NS(ticket=1)]
    if problem == "offline":
        api.terminal_info = lambda: NS(connected=False)
    store.save()
    result = recover_binding_halt(api, config, tmp_path, NOW, clock=lambda: NOW)
    assert (
        not result["recovered"] and StateStore(store.path).data["halt"] == "account binding changed"
    )
    assert not api.sent
