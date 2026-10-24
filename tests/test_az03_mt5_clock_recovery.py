"""Clock failures must block writes without permanently latching a stale quote."""

import json
import sys
from datetime import timedelta

import pytest
from test_az03_mt5_execution import NOW, Terminal, live_config


def test_stale_quote_is_distinct_from_invalid_offset_or_future_timestamp():
    from az03_mt5.feed import infer_offset

    with pytest.raises(ValueError) as stale:
        infer_offset(NOW.timestamp() + 10800 - 20, NOW)
    assert type(stale.value).__name__ == "StaleBrokerQuote"
    assert stale.value.age_seconds == 20 and stale.value.offset == 3
    for epoch in (NOW.timestamp() + 14400, NOW.timestamp() + 10810):
        with pytest.raises(ValueError) as invalid:
            infer_offset(epoch, NOW)
        assert type(invalid.value).__name__ != "StaleBrokerQuote"


def run_failed_loop(tmp_path, monkeypatch, epoch, intent=None, offset=None):
    import az03_mt5.runtime as runtime
    from az03_mt5.feed import infer_offset
    from az03_mt5.state import StateStore, atomic_json

    api = Terminal()
    api.initialize = lambda **kw: True
    api.shutdown = lambda: None
    monkeypatch.setitem(sys.modules, "MetaTrader5", api)
    atomic_json(tmp_path / "config.json", live_config())
    store = StateStore(tmp_path / "state.json")
    store.data["intent"] = intent
    store.data["offset"] = offset
    store.save()
    monkeypatch.setattr(runtime, "refresh_calendar", lambda *a: live_config()["calendar"])
    monkeypatch.setattr(runtime, "preflight", lambda *a: dict(blockers=[]))

    def bad_feed(*args):
        infer_offset(epoch, NOW, expected_offset=store.data.get("offset"))

    monkeypatch.setattr(runtime, "load_feed", bad_feed)
    assert runtime.main(["live", "--once", "--home", str(tmp_path)]) == 0
    assert not api.sent
    return StateStore(store.path).data, json.loads((tmp_path / "status.json").read_text())


def test_live_readonly_quote_outage_waits_without_sticky_halt(tmp_path, monkeypatch):
    state, status = run_failed_loop(tmp_path, monkeypatch, NOW.timestamp() + 10800 - 20)
    assert state["halt"] is None and state["intent"] is None
    assert status["action"] == "waiting_for_quote"
    assert status["clock"]["age_seconds"] == 20


def test_quote_outage_never_unlatches_unresolved_intent(tmp_path, monkeypatch):
    intent = dict(phase="sending", at=NOW.isoformat())
    state, status = run_failed_loop(tmp_path, monkeypatch, NOW.timestamp() + 10800 - 20, intent)
    assert state["halt"] and state["intent"] == intent
    assert status["action"] == "blocked"


def test_invalid_broker_offset_remains_a_durable_halt(tmp_path, monkeypatch):
    state, status = run_failed_loop(tmp_path, monkeypatch, NOW.timestamp() + 14400)
    assert state["halt"] and status["action"] == "blocked"


def test_session_quote_outage_does_not_infer_a_different_offset(tmp_path, monkeypatch):
    state, status = run_failed_loop(tmp_path, monkeypatch, NOW.timestamp() + 7200 - 20, offset=3)
    assert state["halt"] is None and status["action"] == "waiting_for_quote"
    assert status["clock"] == dict(offset=3, age_seconds=3620)


@pytest.mark.parametrize("age", [1801, 3600, 3620, 4500, 7200, 86400])
def test_verified_offset_keeps_old_ticks_stale_across_hour_boundaries(age):
    from az03_mt5.feed import StaleBrokerQuote, infer_offset

    with pytest.raises(StaleBrokerQuote) as caught:
        infer_offset(NOW.timestamp() + 10800 - age, NOW, expected_offset=3)
    assert caught.value.offset == 3 and caught.value.age_seconds == age


def test_future_quote_under_verified_offset_still_blocks():
    from az03_mt5.feed import StaleBrokerQuote, infer_offset

    with pytest.raises(ValueError) as caught:
        infer_offset(NOW.timestamp() + 10800, NOW, expected_offset=2)
    assert not isinstance(caught.value, StaleBrokerQuote)


def test_different_quote_offset_is_never_silently_adopted():
    from az03_mt5.feed import StaleBrokerQuote, infer_offset

    with pytest.raises(StaleBrokerQuote) as caught:
        infer_offset(NOW.timestamp() + 7200, NOW, expected_offset=3)
    assert caught.value.offset == 3 and caught.value.age_seconds == 3600


@pytest.mark.parametrize("epoch", [float("nan"), float("inf"), -float("inf")])
def test_verified_offset_cannot_make_nonfinite_quote_time_executable(epoch):
    from az03_mt5.feed import infer_offset

    with pytest.raises(ValueError, match="ambiguous broker clock"):
        infer_offset(epoch, NOW, expected_offset=3)


def test_load_feed_uses_saved_offset_when_session_tick_is_old(tmp_path):
    from types import SimpleNamespace

    from az03_mt5.feed import StaleBrokerQuote
    from az03_mt5.runtime import load_feed
    from az03_mt5.state import StateStore

    api = Terminal()
    api.symbol_info_tick = lambda symbol: SimpleNamespace(time=NOW.timestamp() + 7180)
    store = StateStore(tmp_path / "state.json")
    store.data["offset"] = 3
    with pytest.raises(StaleBrokerQuote) as caught:
        load_feed(api, None, store, NOW, clock=lambda: NOW)
    assert caught.value.offset == 3 and caught.value.age_seconds == 3620
    assert not api.sent


def test_pending_fill_reconciliation_cannot_shift_fill_time_with_old_tick(tmp_path):
    from types import SimpleNamespace

    from test_az03_mt5_execution import objects

    from az03_mt5.feed import StaleBrokerQuote

    api, store, executor, setup, plan = objects(tmp_path, "live")
    intent = dict(comment="pending-fill", setup=setup, plan=plan, at=NOW)
    store.data.update(offset=3, intent=intent)
    api.positions = [
        SimpleNamespace(
            ticket=42,
            magic=420225,
            symbol="NAS100",
            comment="pending-fill",
            time=NOW.timestamp() + 10800,
            type=0,
            price_open=100,
            volume=plan["volume"],
            sl=94,
            tp=113.5,
            swap=0,
        )
    ]
    api.symbol_info_tick = lambda symbol: SimpleNamespace(time=NOW.timestamp() + 7200)
    with pytest.raises(StaleBrokerQuote) as caught:
        executor.reconcile(NOW)
    assert caught.value.offset == 3 and caught.value.age_seconds == 3600
    assert store.data["intent"] == intent and store.data["consumed"] == []
    assert not api.sent


def test_stale_quote_wait_logs_only_on_transition_not_each_age_update():
    from az03_mt5.runtime import event_key

    first = dict(
        action="waiting_for_quote",
        mode="live",
        halt=None,
        reason="broker quote stale age20",
        clock=dict(offset=3, age_seconds=20),
    )
    later = first | dict(reason="broker quote stale age21", clock=dict(offset=3, age_seconds=21))
    assert event_key(first) == event_key(later)
    assert event_key(first) != event_key(first | dict(halt="unresolved transaction"))


def test_fresh_quote_read_after_slow_api_is_compared_to_observation_clock(tmp_path):
    from test_az03_mt5_execution import objects

    api, _, executor, _, _ = objects(tmp_path, "live")
    observed = NOW

    def slow_tick(symbol):
        nonlocal observed
        observed = NOW + timedelta(seconds=5)
        from types import SimpleNamespace

        return SimpleNamespace(time=observed.timestamp() + 10800, bid=100, ask=100.01)

    executor.clock = lambda: observed
    api.symbol_info_tick = slow_tick
    assert executor.fresh_tick("NAS100", NOW).bid == 100


def test_slow_last_quote_read_cannot_send_after_entry_window(tmp_path):
    from types import SimpleNamespace

    from test_az03_mt5_execution import objects

    api, store, executor, setup, plan = objects(tmp_path, "live")
    observed = NOW + timedelta(seconds=14)
    reads = 0

    def tick(symbol):
        nonlocal observed, reads
        reads += 1
        if reads == 3:
            observed += timedelta(seconds=5)
        return SimpleNamespace(time=observed.timestamp() + 10800, bid=99.99, ask=100)

    api.symbol_info_tick = tick
    executor.clock = lambda: observed
    assert executor.enter(setup, plan, observed) == "send_boundary_expired"
    assert not api.sent and store.data["intent"] is None


@pytest.mark.parametrize("boundary", ["readiness", "news"])
def test_slow_last_quote_cannot_amend_after_readiness_or_news_boundary(tmp_path, boundary):
    from types import SimpleNamespace

    from test_az03_mt5_execution import objects

    api, store, executor, _, _ = objects(tmp_path, "live")
    store.data["position"] = dict(ticket=42, tp=113.5, active_sl=94)
    api.positions = [
        SimpleNamespace(ticket=42, magic=420225, symbol="NAS100", type=0, sl=94, tp=113.5)
    ]
    if boundary == "readiness":
        executor.config.update(
            readiness_required=True, readiness_expires=(NOW + timedelta(seconds=2)).isoformat()
        )
    else:
        executor.config["calendar"]["events"] = [
            dict(currency="USD", impact="High", time=(NOW + timedelta(seconds=122)).isoformat())
        ]
    observed = NOW
    reads = 0

    def tick(symbol):
        nonlocal observed, reads
        reads += 1
        if reads == 2:
            observed += timedelta(seconds=5)
        return SimpleNamespace(time=observed.timestamp() + 10800, bid=100, ask=100.01)

    api.symbol_info_tick = tick
    executor.clock = lambda: observed
    outcome = executor.amend(42, 95, 113.5, NOW)
    assert outcome in ("readiness_expired", "calendar_blocked")
    assert not api.sent and store.data["amendment"] is None and store.data["halt"]


def recovery_objects(tmp_path):
    from az03_mt5.state import StateStore

    api = Terminal()
    cfg = live_config() | dict(
        readiness_required=True,
        readiness_expires=(NOW + timedelta(hours=1)).isoformat(),
        readiness_checked=NOW.isoformat(),
        verified_live_offset=3,
    )
    store = StateStore(tmp_path / "state.json")
    store.data.update(
        halt="stale or ambiguous broker clock",
        last_close=NOW - timedelta(minutes=5),
        offset=3,
        binding=dict(login=7, server="test", symbol="NAS100", magic=420225),
        consumed=[dict(setup_id="retained")],
        attempts=["retained"],
    )
    store.save()
    return api, cfg, store


def test_verified_flat_clock_recovery_preserves_other_durable_state(tmp_path):
    from az03_mt5.readiness import recover_clock_halt
    from az03_mt5.state import StateStore

    api, cfg, store = recovery_objects(tmp_path)
    before = dict(store.data)
    out = recover_clock_halt(api, cfg, tmp_path, NOW, clock=lambda: NOW)
    after = StateStore(store.path).data
    assert out["recovered"] and after == before | dict(halt=None)
    evidence = json.loads((tmp_path / "clock-halt-recovery.json").read_text())
    assert evidence["previous_state"]["halt"] == "stale or ambiguous broker clock"
    assert not api.sent


def test_false_offset_halt_recovers_only_with_same_verified_offset(tmp_path):
    from az03_mt5.readiness import recover_clock_halt
    from az03_mt5.state import StateStore

    api, cfg, store = recovery_objects(tmp_path)
    store.data["halt"] = "broker offset changed; clock revalidation required"
    store.save()
    before = dict(store.data)
    result = recover_clock_halt(api, cfg, tmp_path, NOW, clock=lambda: NOW)
    assert result["recovered"]
    assert StateStore(store.path).data == before | dict(halt=None)
    assert not api.sent


@pytest.mark.parametrize(
    "problem",
    [
        "intent",
        "amendment",
        "position",
        "offset",
        "expired",
        "foreign_halt",
        "active_bot",
        "untracked_deal",
    ],
)
@pytest.mark.parametrize(
    "halt",
    ["stale or ambiguous broker clock", "broker offset changed; clock revalidation required"],
)
def test_clock_recovery_cannot_erase_execution_or_binding_uncertainty(tmp_path, problem, halt):
    from types import SimpleNamespace

    from az03_mt5.readiness import recover_clock_halt
    from az03_mt5.state import ProcessLock, StateStore

    api, cfg, store = recovery_objects(tmp_path)
    store.data["halt"] = halt
    if problem in ("intent", "amendment", "position"):
        store.data[problem] = {"unresolved": True}
    if problem == "offset":
        store.data["offset"] = 2
    if problem == "expired":
        cfg["readiness_expires"] = NOW.isoformat()
    if problem == "foreign_halt":
        store.data["halt"] = "unknown_order_send; reconcile before any further action"
    if problem == "untracked_deal":
        api.history_deals_get = lambda *a: [SimpleNamespace(magic=420225, symbol="NAS100")]
    store.save()
    if problem == "active_bot":
        with ProcessLock(tmp_path / "bot.lock"):
            with pytest.raises((ValueError, RuntimeError)):
                recover_clock_halt(api, cfg, tmp_path, NOW, clock=lambda: NOW)
    else:
        result = recover_clock_halt(api, cfg, tmp_path, NOW, clock=lambda: NOW)
        assert not result["recovered"]
    assert StateStore(store.path).data["halt"] == store.data["halt"] and not api.sent
