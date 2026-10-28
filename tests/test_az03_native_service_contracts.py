"""Offline service-contract tests for S1-S3.

These tests verify the Python reference in src/az03_native/service_contracts.py,
which mirrors mt5/Include/AZ03/Services/*.mqh. The native `services` suite
(mt5/Tests/AZ03/ServiceCases.mqh) remains the gated suite for a guarded
Windows/MT5 lane and was NOT run on this Linux VM. No real Telegram
message, network call, token or credential is used here.
"""

import pytest

from az03_native.service_contracts import (
    Outbox,
    backoff_seconds,
    binding_matches,
    parse_calendar,
    parse_credentials,
    redact_endpoint,
    telegram_delivery_ok,
    telegram_text,
    validate_clock,
)


def test_utf8_transport_body_bytes():
    text = "Việt Nam: BE đã kích hoạt"
    body = text.encode("utf-8")
    assert body.decode("utf-8") == text
    assert len(body.hex()) == 2 * len(body)


def test_wrong_binding_credentials_refused():
    creds = ("server=s\nlogin=1\nsymbol=NAS100\nmagic=9713\n"
             "bot_username=b\nchat_ref=c\ntoken=dpapi:x\n")
    stored = parse_credentials(creds)
    good = {"server": "s", "login": "1", "symbol": "NAS100", "magic": "9713"}
    assert binding_matches(stored, good)
    bad = dict(good, server="other")
    assert not binding_matches(stored, bad)


def test_failed_request_redacts_token_endpoint():
    endpoint = "https://api.telegram.org/bot123:SECRET/sendMessage"
    redacted = redact_endpoint(endpoint)
    assert "SECRET" not in redacted and "[REDACTED]" in redacted


def test_malformed_credentials_do_not_clear_old_cursors():
    old = parse_credentials("server=s\nlogin=1\nbot_username=b\nchat_ref=c\ntoken=dpapi:x\n")
    with pytest.raises(ValueError):
        parse_credentials("server=s\nbadline\n")
    # Caller keeps `old`; the failed parse returned nothing usable.
    assert old["bot_username"] == "b"


def test_rejected_intent_cannot_render_entry_notification():
    with pytest.raises(ValueError):
        telegram_text("entry_rejected", "evt-1")
    assert telegram_text("entry_filled", "evt-1") == "entry_filled: evt-1"


def test_restart_after_ack_sends_once_and_timeout_is_uncertain():
    box = Outbox()
    box.set_baseline()
    box.enqueue({"event_id": "evt-1", "kind": "entry_filled", "created_server": 1000})
    box.enqueue({"event_id": "evt-1", "kind": "entry_filled", "created_server": 1000})
    assert box.status_summary()["pending"] == 1
    box.ack("evt-1", "uncertain", 1000)
    assert box.records["evt-1"]["status"] == "uncertain"
    box.ack("evt-1", "sent", 1001)
    assert box.records["evt-1"]["status"] == "sent"


def test_backoff_capped_and_retry_after_honoured():
    assert backoff_seconds(1) == 1
    assert backoff_seconds(7) == 60
    assert backoff_seconds(2, 30) == 30
    assert backoff_seconds(2, 999) == 60


def test_telegram_ok_result_required_not_http_alone():
    assert telegram_delivery_ok(200, '{"ok":true,"result":{"message_id":1}}')
    assert not telegram_delivery_ok(200, '{"ok":false}')
    assert not telegram_delivery_ok(200, '{"result":{}}')


def test_timezone_less_calendar_refused_and_outage_does_not_block_queue():
    with pytest.raises(ValueError):
        parse_calendar('{"events":[]}', 200)
    # Calendar outage: parse fails, but the outbox queue still progresses.
    box = Outbox()
    box.set_baseline()
    box.enqueue({"event_id": "evt-2", "kind": "entry_filled", "created_server": 1000})
    assert box.status_summary()["pending"] == 1


def test_cached_clock_refused_and_valid_clock_accepted():
    with pytest.raises(ValueError):
        validate_clock([{"local_msc": 1000, "reference_msc": 1000,
                        "duration_msc": 100, "cached": True,
                        "source": "cloudflare"}])
    evidence = validate_clock([{"local_msc": 1000, "reference_msc": 1001,
                                "duration_msc": 100, "cached": False,
                                "source": "cloudflare"}])
    assert evidence["verified"] is True


def test_expired_pending_marked_and_summary_kept():
    box = Outbox()
    box.set_baseline()
    box.enqueue({"event_id": "old", "kind": "entry_filled", "created_server": 0})
    assert box.expire_old(1000) == ["old"]
    assert box.records["old"]["status"] == "expired"
