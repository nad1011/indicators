import json
from datetime import UTC, datetime, timedelta

import pytest

from az03_mt5.state import atomic_json

NOW = datetime(2026, 10, 16, 10, tzinfo=UTC)
TOKEN = "123456789:abcdefghijklmnopqrstuvwxyz123456789"
CONFIG = dict(login=1, server="broker", magic=420225)


def position(**overrides):
    return dict(
        ticket=50,
        identifier=500,
        symbol="NAS100",
        magic=420225,
        type=0,
        volume=1.2,
        price_open=30000,
        sl=29950,
        tp=30112.5,
        **overrides,
    )


def deal(ticket=60, **overrides):
    return dict(
        dict(
            ticket=ticket,
            position_id=500,
            symbol="NAS100",
            magic=420225,
            type=0,
            entry=0,
            reason=3,
            volume=1.2,
            price=30000,
            profit=0,
            commission=-2,
            swap=0,
            fee=0,
            native_time="2026-10-16T13:00:00+00:00",
        ),
        **overrides,
    )


def terminal(positions=(), deals=(), **extra):
    return dict(
        dict(
            available=True,
            positions=list(positions),
            orders=[],
            deals=list(deals),
            notification_binding=CONFIG,
        ),
        **extra,
    )


def service(tmp_path, monkeypatch):
    from az03_mt5 import telegram as tg

    atomic_json(tmp_path / "config.json", CONFIG)
    atomic_json(tmp_path / "status.json", dict(at=NOW.isoformat(), action="waiting_for_close"))
    monkeypatch.setattr(tg, "protect", lambda v: "encrypted:" + v[::-1])
    monkeypatch.setattr(tg, "unprotect", lambda v: v.removeprefix("encrypted:")[::-1])
    calls = []

    def request(token, method, payload):
        assert token == TOKEN
        calls.append((method, payload))
        if method == "getMe":
            return dict(id=123456789, username="test_bot", is_bot=True)
        if method == "getUpdates":
            return [
                dict(
                    message=dict(text="/start", chat=dict(id=123, type="private", first_name="Dan"))
                ),
                dict(message=dict(text="/start", chat=dict(id=-5, type="group", title="Other"))),
            ]
        if method == "getChat":
            return dict(id=int(payload["chat_id"]), type="private")
        return dict(message_id=99)

    obj = tg.TelegramNotifications(tmp_path, clock=lambda: NOW, request=request)
    obj.command(dict(action="token", token=TOKEN))
    obj.command(dict(action="enable", chat_id="123"))
    return obj, calls


def test_confirmed_entries_exits_and_deduplication_survive_restart(tmp_path, monkeypatch):
    from az03_mt5 import telegram as tg

    obj, calls = service(tmp_path, monkeypatch)
    obj.poll(terminal(), {})
    obj.poll(terminal([position()], [deal()]), {})
    obj.poll(terminal([position()], [deal()]), {})
    texts = [p["text"] for method, p in calls if method == "sendMessage"]
    assert len(texts) == 1 and "ENTRY" in texts[0]
    assert "30000" in texts[0] and "29950" in texts[0] and "30112.5" in texts[0]
    obj = tg.TelegramNotifications(tmp_path, clock=lambda: NOW, request=obj.request)
    obj.poll(terminal([], [deal(), deal(61, entry=1, type=1, reason=5, profit=135, swap=-3)]), {})
    texts = [p["text"] for method, p in calls if method == "sendMessage"]
    assert len(texts) == 2 and "TP" in texts[-1] and "128.00" in texts[-1]


def test_initial_history_is_baselined_and_no_disappearance_is_called_exit(tmp_path, monkeypatch):
    obj, calls = service(tmp_path, monkeypatch)
    obj.poll(terminal([position()], [deal()]), {})
    obj.poll(terminal(), {})
    assert not [p for method, p in calls if method == "sendMessage"]


@pytest.mark.parametrize("reason,label", [(4, "SL"), (5, "TP"), (0, "CLOSE"), (99, "CLOSE")])
def test_exit_reason_is_broker_reason_not_inferred_price(tmp_path, monkeypatch, reason, label):
    obj, calls = service(tmp_path, monkeypatch)
    obj.poll(terminal([position()]), {})
    obj.poll(terminal(deals=[deal(entry=1, reason=reason, price=31000)]), {})
    text = [p["text"] for method, p in calls if method == "sendMessage"][0]
    assert label in text and "31000" in text


def test_be_requires_changed_native_sl_and_preserves_trading_state(tmp_path, monkeypatch):
    obj, calls = service(tmp_path, monkeypatch)
    original = {"attempts": ["a"], "consumed": ["b"], "position": {"pending_sl": 30002}}
    atomic_json(tmp_path / "state.json", original)
    before = (tmp_path / "state.json").read_bytes()
    obj.poll(terminal([position()]), {})
    obj.poll(terminal([position()]), {})
    changed = position()
    changed["sl"] = 30002
    obj.poll(terminal([changed]), {})
    texts = [p["text"] for method, p in calls if method == "sendMessage"]
    assert len(texts) == 1 and "BE" in texts[0] and "30002" in texts[0]
    assert (tmp_path / "state.json").read_bytes() == before


def test_manual_position_requires_selection_but_exit_magic_can_be_zero(tmp_path, monkeypatch):
    obj, calls = service(tmp_path, monkeypatch)
    p = position()
    p["magic"] = 2022052714
    manual = {"binding": CONFIG, "records": {"50:500": dict(status="watching", expected=p)}}
    obj.poll(terminal([p]), manual)
    obj.poll(terminal(deals=[deal(entry=1, magic=0, reason=4)]), manual)
    assert "SL" in [p["text"] for method, p in calls if method == "sendMessage"][0]
    obj.poll(terminal(deals=[deal(70, position_id=999, magic=0, entry=1, reason=4)]), manual)
    assert len([p for method, p in calls if method == "sendMessage"]) == 1


def test_timeout_is_uncertain_not_retried_even_after_restart(tmp_path, monkeypatch):
    from az03_mt5 import telegram as tg

    obj, calls = service(tmp_path, monkeypatch)
    obj.poll(terminal(), {})
    attempts = []

    def uncertain(token, method, payload):
        attempts.append(method)
        raise tg.DeliveryUncertain()

    obj.request = uncertain
    obj.poll(terminal([position()], [deal()]), {})
    obj = tg.TelegramNotifications(tmp_path, clock=lambda: NOW, request=uncertain)
    obj.poll(terminal([position()], [deal()]), {})
    assert attempts == ["sendMessage"]
    assert obj.status()["counts"]["uncertain"] == 1


def test_explicit_rate_limit_retries_after_deadline(tmp_path, monkeypatch):
    from az03_mt5 import telegram as tg

    obj, calls = service(tmp_path, monkeypatch)
    obj.poll(terminal(), {})
    original = obj.request
    attempts = []

    def throttled(token, method, payload):
        attempts.append(method)
        if len(attempts) == 1:
            raise tg.TelegramRejected(429, 30)
        return original(token, method, payload)

    obj.request = throttled
    obj.poll(terminal([position()], [deal()]), {})
    obj.poll(terminal([position()], [deal()]), {})
    assert len(attempts) == 1
    obj.clock = lambda: NOW + timedelta(seconds=31)
    obj.poll(terminal([position()], [deal()]), {})
    assert len(attempts) == 2 and obj.status()["counts"]["sent"] == 1


def test_disabled_unavailable_or_changed_binding_never_sends(tmp_path, monkeypatch):
    obj, calls = service(tmp_path, monkeypatch)
    obj.poll(terminal(), {})
    obj.poll(terminal(available_override=True) | dict(available=False), {})
    atomic_json(tmp_path / "config.json", CONFIG | dict(login=2))
    obj.poll(terminal([position()], [deal()]), {})
    assert "binding" in obj.status()["error"].lower()
    assert not [p for method, p in calls if method == "sendMessage"]


def test_local_setup_hides_secret_and_only_lists_private_start_chats(tmp_path, monkeypatch):
    obj, calls = service(tmp_path, monkeypatch)
    out = obj.command(dict(action="discover"))
    assert [c["id"] for c in out["chats"]] == [123]
    assert TOKEN not in json.dumps(obj.status())
    assert TOKEN not in (tmp_path / "telegram-config.json").read_text()
    obj.command(dict(action="test"))
    assert [p for method, p in calls if method == "sendMessage"][-1]["chat_id"] == "123"
    obj.command(dict(action="disable"))
    assert obj.status()["enabled"] is False
    with pytest.raises(ValueError):
        obj.command(dict(action="test"))


def test_bot_halt_notified_once_and_terminal_outage_does_not_clear_baseline(tmp_path, monkeypatch):
    obj, calls = service(tmp_path, monkeypatch)
    obj.poll(terminal([position()]), {})
    atomic_json(
        tmp_path / "status.json", dict(at=NOW.isoformat(), action="blocked", reason="clock stale")
    )
    obj.poll(dict(available=False), {})
    obj.poll(dict(available=False), {})
    obj.poll(terminal([position()]), {})
    texts = [p["text"] for method, p in calls if method == "sendMessage"]
    assert len(texts) == 1 and "clock stale" in texts[0]


def test_destination_change_baselines_instead_of_replaying_history(tmp_path, monkeypatch):
    obj, calls = service(tmp_path, monkeypatch)
    obj.poll(terminal(), {})
    obj.command(dict(action="enable", chat_id="456"))
    obj.poll(terminal([position()], [deal()]), {})
    assert not [p for method, p in calls if method == "sendMessage"]


def test_windows_protect_roundtrip_keeps_plaintext_out_of_disk():
    from az03_mt5.telegram import protect, unprotect

    encrypted = protect(TOKEN)
    assert TOKEN not in encrypted and unprotect(encrypted) == TOKEN


def test_telegram_transport_redacts_errors_and_handles_rate_limits(monkeypatch):
    import io
    from urllib.error import HTTPError, URLError

    from az03_mt5 import telegram as tg

    def fail(request, timeout):
        assert timeout == 10
        raise URLError("secret url " + TOKEN)

    monkeypatch.setattr(tg, "urlopen", fail)
    with pytest.raises(tg.DeliveryUncertain) as error:
        tg.telegram_request(TOKEN, "sendMessage", dict(chat_id="123", text="hello"))
    assert TOKEN not in str(error.value)

    def limited(request, timeout):
        raise HTTPError(
            request.full_url,
            429,
            "limited",
            {},
            io.BytesIO(b'{"ok":false,"error_code":429,"parameters":{"retry_after":42}}'),
        )

    monkeypatch.setattr(tg, "urlopen", limited)
    with pytest.raises(tg.TelegramRejected) as error:
        tg.telegram_request(TOKEN, "sendMessage", {})
    assert error.value.code == 429 and error.value.retry_after == 42


def test_worker_rejects_truncated_history_without_losing_future_exit(tmp_path, monkeypatch):
    obj, calls = service(tmp_path, monkeypatch)
    obj.poll(terminal([position()]), {})
    obj.poll(terminal(deals=[deal(entry=1, reason=4)], truncated=True), {})
    assert not [p for method, p in calls if method == "sendMessage"]
    obj.poll(terminal(deals=[deal(entry=1, reason=4)]), {})
    assert "SL" in [p["text"] for method, p in calls if method == "sendMessage"][0]


def test_account_switch_does_not_collide_with_old_broker_deal_ids(tmp_path, monkeypatch):
    obj, calls = service(tmp_path, monkeypatch)
    obj.poll(terminal(), {})
    obj.poll(terminal([position()], [deal()]), {})
    atomic_json(tmp_path / "config.json", CONFIG | dict(login=2))
    obj.command(dict(action="enable", chat_id="123"))
    obj.poll(terminal(notification_binding=CONFIG | dict(login=2)), {})
    obj.poll(terminal([position()], [deal()], notification_binding=CONFIG | dict(login=2)), {})
    assert len([p for method, p in calls if method == "sendMessage"]) == 2


def test_discovery_advances_past_telegram_update_backlog(tmp_path, monkeypatch):
    obj, calls = service(tmp_path, monkeypatch)
    original = obj.request
    offsets = []

    def backlog(token, method, payload):
        if method != "getUpdates":
            return original(token, method, payload)
        offset = payload.get("offset", 0)
        offsets.append(offset)
        if not offset:
            return [dict(update_id=i, message=dict(text="old")) for i in range(1, 101)]
        return [
            dict(
                update_id=101,
                message=dict(text="/start", chat=dict(id=123, type="private", first_name="Dan")),
            )
        ]

    obj.request = backlog
    obj.command(dict(action="discover"))
    out = obj.command(dict(action="discover"))
    assert out["chats"][0]["id"] == 123 and offsets[-1] >= 101


def test_discovered_chat_survives_acknowledgement_and_restart(tmp_path, monkeypatch):
    from az03_mt5.telegram import TelegramNotifications

    obj, _ = service(tmp_path, monkeypatch)
    original = obj.request
    obj.command(dict(action="discover"))

    def empty_updates(token, method, payload):
        return [] if method == "getUpdates" else original(token, method, payload)

    restarted = TelegramNotifications(tmp_path, request=empty_updates)
    assert restarted.command(dict(action="discover"))["chats"] == [dict(id=123, name="Dan")]
    assert restarted.status()["chats"] == [dict(id=123, name="Dan")]
    assert TOKEN not in json.dumps(restarted.status())


def test_new_token_clears_discovered_destinations(tmp_path, monkeypatch):
    obj, _ = service(tmp_path, monkeypatch)
    obj.command(dict(action="discover"))
    obj.command(dict(action="token", token=TOKEN))
    assert obj.status()["chats"] == []


def test_late_exit_retains_prior_be_when_position_disappeared_one_poll_earlier(
    tmp_path, monkeypatch
):
    obj, calls = service(tmp_path, monkeypatch)
    p = position()
    p["sl"] = 30002
    obj.poll(terminal([p]), {})
    obj.poll(terminal(), {})
    obj.poll(terminal(deals=[deal(entry=1, reason=4)]), {})
    assert "SL / BE" in [p["text"] for method, p in calls if method == "sendMessage"][0]


def test_releasing_manual_be_stops_its_telegram_alerts(tmp_path, monkeypatch):
    obj, calls = service(tmp_path, monkeypatch)
    p = position()
    p["magic"] = 2022052714
    record = dict(status="watching", expected=p)
    obj.poll(terminal([p]), dict(binding=CONFIG, records={"50:500": record}))
    released = dict(binding=CONFIG, records={"50:500": record | dict(status="released")})
    p = p | dict(sl=30002)
    obj.poll(terminal([p]), released)
    obj.poll(terminal(deals=[deal(entry=1, magic=0, reason=4)]), released)
    assert not [p for method, p in calls if method == "sendMessage"]


def test_tp_change_is_reported_only_after_broker_snapshot(tmp_path, monkeypatch):
    obj, calls = service(tmp_path, monkeypatch)
    obj.poll(terminal([position()]), {})
    p = position()
    p["tp"] = 30115
    obj.poll(terminal([p]), {})
    text = [p["text"] for method, p in calls if method == "sendMessage"][0]
    assert "TP UPDATE" in text and "30115" in text


def test_manual_selection_from_different_account_is_ignored(tmp_path, monkeypatch):
    obj, calls = service(tmp_path, monkeypatch)
    p = position() | dict(magic=0)
    manual = dict(
        binding=CONFIG | dict(login=2), records={"50:500": dict(status="watching", expected=p)}
    )
    obj.poll(terminal([p]), manual)
    obj.poll(terminal(deals=[deal(entry=1, magic=0, reason=4)]), manual)
    assert not [p for method, p in calls if method == "sendMessage"]


def test_config_write_crash_cannot_deliver_old_queue_to_new_destination(tmp_path, monkeypatch):
    from az03_mt5 import telegram as tg

    obj, calls = service(tmp_path, monkeypatch)
    obj.poll(terminal(), {})
    original = obj.request

    def limited(token, method, payload):
        if method == "sendMessage":
            raise tg.TelegramRejected(429, 30)
        return original(token, method, payload)

    obj.request = limited
    obj.poll(terminal([position()], [deal()]), {})
    save = tg.atomic_json

    def interrupted(path, value):
        save(path, value)
        if path.name == "telegram-config.json":
            raise OSError("simulated crash after config replace")

    monkeypatch.setattr(tg, "atomic_json", interrupted)
    with pytest.raises(OSError):
        obj.command(dict(action="enable", chat_id="456"))
    obj.request = original
    obj.clock = lambda: NOW + timedelta(seconds=31)
    obj.poll(terminal([position()], [deal()]), {})
    assert not [p for method, p in calls if method == "sendMessage"]


def test_monitor_retains_warning_when_downtime_exceeds_history_window(tmp_path, monkeypatch):
    obj, calls = service(tmp_path, monkeypatch)
    obj.poll(terminal(), {})
    obj.clock = lambda: NOW + timedelta(days=9)
    obj.poll(terminal(), {})
    assert "7-day" in obj.status()["warning"]


def test_collector_snapshot_from_previous_account_cannot_seed_new_baseline(tmp_path, monkeypatch):
    obj, calls = service(tmp_path, monkeypatch)
    obj.poll(terminal(), {})
    atomic_json(tmp_path / "config.json", CONFIG | dict(login=2))
    obj.command(dict(action="enable", chat_id="456"))
    obj.poll(terminal([position()], [deal()]), {})
    assert "binding" in obj.status()["error"]
    obj.poll(terminal([position()], [deal()], notification_binding=CONFIG | dict(login=2)), {})
    assert not [p for method, p in calls if method == "sendMessage"]


def test_confirmed_be_journal_survives_exit_before_notification_poll(tmp_path, monkeypatch):
    from az03_mt5.notify_events import record_be

    obj, calls = service(tmp_path, monkeypatch)
    obj.poll(terminal([position()]), {})
    record_be(tmp_path, CONFIG, position() | dict(sl=30002), NOW, "AZ03")
    obj.poll(terminal(deals=[deal(entry=1, reason=4)]), {})
    obj.poll(terminal(deals=[deal(entry=1, reason=4)]), {})
    texts = [p["text"] for method, p in calls if method == "sendMessage"]
    assert len(texts) == 2 and "BE" in texts[0] and "SL / BE" in texts[1]


def test_be_journal_and_native_sl_change_send_only_one_be(tmp_path, monkeypatch):
    from az03_mt5.notify_events import record_be

    obj, calls = service(tmp_path, monkeypatch)
    obj.poll(terminal([position()]), {})
    p = position() | dict(sl=30002)
    record_be(tmp_path, CONFIG, p, NOW, "AZ03")
    obj.poll(terminal([p]), {})
    obj.poll(terminal([p]), {})
    assert len([p for method, p in calls if method == "sendMessage"]) == 1


def test_notification_journal_io_failure_cannot_fail_trade_management(tmp_path):
    from az03_mt5.notify_events import record_be

    (tmp_path / "confirmed-be.jsonl").mkdir()
    assert record_be(tmp_path, CONFIG, position(), NOW, "AZ03") is False


def test_cached_native_snapshot_cannot_undo_newer_confirmed_be(tmp_path, monkeypatch):
    from az03_mt5.notify_events import record_be

    obj, calls = service(tmp_path, monkeypatch)
    cached = terminal([position()], checked_utc=(NOW - timedelta(seconds=1)).isoformat())
    obj.poll(cached, {})
    record_be(tmp_path, CONFIG, position() | dict(sl=30002), NOW, "AZ03")
    obj.poll(cached, {})
    obj.poll(cached, {})
    assert len([p for method, p in calls if method == "sendMessage"]) == 1


def test_confirmed_manual_be_trade_writes_notification_journal(tmp_path):
    from test_az03_mt5_manual_be import (
        test_prior_profit_then_liquidity_rejection_sends_only_sltp_preserving_tp,
    )

    from az03_mt5.notify_events import read_confirmations

    test_prior_profit_then_liquidity_rejection_sends_only_sltp_preserving_tp(tmp_path)
    event = read_confirmations(tmp_path)[0]
    assert event["source"] == "manual BE" and event["position"]["tp"] == 140
    assert event["position"]["sl"] >= 100


def test_confirmed_bot_amendment_records_be_without_network(tmp_path):
    from types import SimpleNamespace as NS

    from test_az03_mt5_execution import NOW as TRADE_NOW
    from test_az03_mt5_execution import objects

    from az03_mt5.notify_events import read_confirmations

    api, store, executor, setup, plan = objects(tmp_path, "live")
    api.positions = [
        NS(
            ticket=50,
            identifier=500,
            symbol="NAS100",
            magic=420225,
            type=0,
            volume=1,
            price_open=90,
            sl=88,
            tp=105,
        )
    ]
    store.data["position"] = dict(ticket=50, tp=105)

    def send(request):
        api.sent.append(request)
        api.positions[0].sl = request["sl"]
        return NS(retcode=10009)

    api.order_send = send
    assert executor.amend(50, 90, 105, TRADE_NOW) == "amended"
    event = read_confirmations(tmp_path)[0]
    assert event["source"] == "AZ03" and event["position"]["sl"] == 90


def test_native_be_observed_before_journal_append_is_not_sent_twice(tmp_path, monkeypatch):
    from az03_mt5.notify_events import record_be

    obj, calls = service(tmp_path, monkeypatch)
    obj.poll(terminal([position()]), {})
    p = position() | dict(sl=30002)
    obj.poll(terminal([p]), {})
    record_be(tmp_path, CONFIG, p, NOW, "AZ03")
    obj.poll(terminal([p]), {})
    assert len([p for method, p in calls if method == "sendMessage"]) == 1
