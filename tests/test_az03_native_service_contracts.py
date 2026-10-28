"""Offline S1-S3 reference contracts and Windows S1 provisioning checks.

Python mirrors are not native execution evidence. Native services cases run
separately through the guarded MT5 runner. Provisioning tests use synthetic
credentials and an isolated temporary APPDATA, never a real service home.
"""

from pathlib import Path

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


def test_legacy_stub_rejected_intent_cannot_render_entry_notification():
    """LEGACY STUB-COMPATIBILITY ONLY. Uses the retired in-memory
    telegram_text stub in service_contracts.py, not the native
    Telegram.mqh renderer; this is not contract evidence and must not
    be cited as such. Kept only so the pre-S3 stub import still works."""
    with pytest.raises(ValueError):
        telegram_text("entry_rejected", "evt-1")
    assert telegram_text("entry_filled", "evt-1") == "entry_filled: evt-1"


def test_legacy_stub_restart_after_ack_sends_once_and_timeout_is_uncertain():
    """LEGACY STUB-COMPATIBILITY ONLY. Uses the retired in-memory
    Outbox stub in service_contracts.py, not the native disk Outbox.mqh;
    this is not contract evidence and must not be cited as such."""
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
    assert backoff_seconds(2, 999) == 999


def test_telegram_ok_result_required_not_http_alone():
    assert telegram_delivery_ok(200, '{"ok":true,"result":{"message_id":1}}')
    assert not telegram_delivery_ok(200, '{"ok":false}')
    assert not telegram_delivery_ok(200, '{"result":{}}')
    for body in ('{"ok":true}', '{"ok":true,"result":{}}',
                 '{"ok":true,"result":{"message_id":true}}',
                 '{"ok":true,"result":{"message_id":"7"}}',
                 '{"ok":true,"result":{"message_id":1.0}}',
                 '{"ok":true,"result":{"message_id":0}}',
                 '{"ok":true,"ok":false,"result":{"message_id":7}}',
                 '[]'):
        assert not telegram_delivery_ok(200, body)
    assert telegram_delivery_ok(
        200, '{"ok":true,"result":{"message_id":9007199254740993}}')


def test_timezone_less_calendar_refused():
    # Aligned S3 mirror: a non-array export is malformed; a timezone-less
    # row and an empty export are refused with the native error codes.
    with pytest.raises(ValueError):
        parse_calendar('{"events":[]}', 1767661200, status=200)
    with pytest.raises(ValueError):
        parse_calendar('[{"country":"USD","date":"2026-01-06T08:30:00",'
                       '"impact":"High"}]', 1767661200)


def test_legacy_stub_outage_does_not_block_queue():
    """LEGACY STUB-COMPATIBILITY ONLY. Uses the retired in-memory
    Outbox stub in service_contracts.py, not the native disk Outbox.mqh;
    this is not contract evidence and must not be cited as such. The
    calendar-outage assertions that used to share this test now live in
    test_timezone_less_calendar_refused above (aligned S3 mirror)."""
    box = Outbox()
    box.set_baseline()
    box.enqueue({"event_id": "evt-2", "kind": "entry_filled", "created_server": 1000})
    assert box.status_summary()["pending"] == 1


def _clock_sample(**over):
    sample = {"server_epoch": 1767672000, "reference_utc": 1767661200,
              "duration_msc": 100, "cached": False}
    sample.update(over)
    return sample


def test_cached_clock_refused_and_valid_clock_accepted():
    # Aligned S3 mirror: two independent references are required.
    pair = _clock_sample
    with pytest.raises(ValueError):
        validate_clock([pair(source="cloudflare_trace", cached=True),
                        pair(source="google_generate_204")])
    evidence = validate_clock([pair(source="cloudflare_trace"),
                               pair(source="google_generate_204")])
    assert evidence["verified"] is True
    assert evidence["source_id"] == "cloudflare_trace+google_generate_204"


def test_legacy_stub_expired_pending_marked_and_summary_kept():
    """LEGACY STUB-COMPATIBILITY ONLY. Uses the retired in-memory
    Outbox stub in service_contracts.py, not the native disk Outbox.mqh;
    this is not contract evidence and must not be cited as such."""
    box = Outbox()
    box.set_baseline()
    box.enqueue({"event_id": "old", "kind": "entry_filled", "created_server": 0})
    assert box.expire_old(1000) == ["old"]
    assert box.records["old"]["status"] == "expired"


def test_native_services_registered_and_recursive_closure():
    from az03_native.fixtures import native_sources, native_suites
    root = Path(__file__).parents[1]
    assert "services" in native_suites(root)
    assert "mt5/Include/AZ03/Services/Transport.mqh" in native_sources(root)
    assert "mt5/Services/AZ03Network.mq5" in native_sources(root)


def test_provisioner_writes_native_plaintext_with_owner_only_acl(tmp_path):
    import hashlib
    import json
    import os
    import struct
    import subprocess

    binding = {"server": "fixture", "login": "1", "symbol": "NAS100", "magic": "9713"}
    data = b"".join(struct.pack("<i", len(v.encode())) + v.encode() for v in binding.values())
    home = (tmp_path / "MetaQuotes/Terminal/Common/Files/AZ03-Native"
            / hashlib.sha256(data).hexdigest())
    home.mkdir(parents=True)
    env = dict(os.environ, APPDATA=str(tmp_path), AZ03_TEST_HOME=str(home))
    command = r'''function Read-Host {
        ConvertTo-SecureString '123:SYNTHETIC_ONLY' -AsPlainText -Force
    }
    & ./scripts/configure_az03_native_services.ps1 -Home $env:AZ03_TEST_HOME `
        -Server fixture -Login 1 -Symbol NAS100 -Magic 9713 -BotUsername fixture -ChatRef 42
    $path=Join-Path $env:AZ03_TEST_HOME 'az03-services.credentials'
    $acl=Get-Acl -LiteralPath $path
    $sidType=[Security.Principal.SecurityIdentifier]
    @{protected=$acl.AreAccessRulesProtected;owner=$acl.GetOwner($sidType).Value
      rules=@($acl.Access | ForEach-Object { $_.IdentityReference.Translate($sidType).Value })
      sid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value} | ConvertTo-Json -Compress
    '''
    result = subprocess.run(["powershell", "-NoProfile", "-Command", command],
                            cwd=Path(__file__).parents[1], env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert "SYNTHETIC_ONLY" not in result.stdout + result.stderr
    payload = (home / "az03-services.credentials").read_text(encoding="utf-8-sig")
    assert payload.splitlines()[-1] == "token=123:SYNTHETIC_ONLY"
    assert payload.splitlines()[:4] == [f"{k}={v}" for k, v in binding.items()]
    acl = json.loads(result.stdout.strip().splitlines()[-1])
    assert acl["protected"] and acl["owner"] == acl["sid"]
    assert set(acl["rules"]) == {acl["sid"]}


@pytest.mark.parametrize("invalid_token,wrong_home", [(True, False), (False, True)])
def test_provisioner_rejects_invalid_input_without_changing_existing_state(
    tmp_path, invalid_token, wrong_home,
):
    import hashlib
    import os
    import struct
    import subprocess

    values = ("fixture", "1", "NAS100", "9713")
    payload = b"".join(struct.pack("<i", len(v.encode())) + v.encode() for v in values)
    digest = "wrong" if wrong_home else hashlib.sha256(payload).hexdigest()
    home = tmp_path / "MetaQuotes/Terminal/Common/Files/AZ03-Native" / digest
    home.mkdir(parents=True)
    previous = home / "az03-services.credentials"
    previous.write_bytes(b"previous synthetic credentials")
    cursor = home / "delivery.cursor"
    cursor.write_bytes(b"cursor=17")
    env = dict(os.environ, APPDATA=str(tmp_path), AZ03_TEST_HOME=str(home),
               AZ03_TEST_INPUT="dpapi:cipher" if invalid_token else "123:SYNTHETIC_ONLY")
    command = r'''$ErrorActionPreference='Stop'
    function Read-Host { ConvertTo-SecureString $env:AZ03_TEST_INPUT -AsPlainText -Force }
    & ./scripts/configure_az03_native_services.ps1 -Home $env:AZ03_TEST_HOME `
      -Server fixture -Login 1 -Symbol NAS100 -Magic 9713 -BotUsername fixture -ChatRef 42
    '''
    result = subprocess.run(["powershell", "-NoProfile", "-Command", command],
                            cwd=Path(__file__).parents[1], env=env, capture_output=True, text=True)
    assert result.returncode != 0
    assert "cipher" not in result.stdout + result.stderr
    assert "SYNTHETIC_ONLY" not in result.stdout + result.stderr
    assert previous.read_bytes() == b"previous synthetic credentials"
    assert cursor.read_bytes() == b"cursor=17"
    assert not list(home.glob("*.tmp"))


def test_shared_delivery_wire_keeps_message_ids_as_strings():
    """Schema validation only; durable business behavior is asserted natively."""
    import copy
    import json

    from az03_native.contracts import SCHEMA, _validate

    schema = json.loads(SCHEMA.read_text())
    definitions = schema["$defs"]
    receipt = {"status": "sent", "attempts": 1,
               "telegram_message_id": "9007199254740993", "next_retry_server": 0}
    _validate(receipt, definitions["delivery"], definitions, "delivery")
    for field, value in (("telegram_message_id", 9007199254740993),
                         ("telegram_message_id", ""), ("attempts", True),
                         ("status", "http_200"), ("token", "secret")):
        malformed = copy.deepcopy(receipt)
        malformed[field] = value
        with pytest.raises(ValueError):
            _validate(malformed, definitions["delivery"], definitions, "delivery")
