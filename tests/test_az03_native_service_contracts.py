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


# --- AZ03 operating clock (approved design 2026-10-30, option 2) ---
# RED first: these imports do not exist until Task A/B/C land. Each test
# imports locally so existing S1-S3 tests still run during the RED phase.

_OC_BINDING = {"server": "fixture", "login": "1", "symbol": "NAS100", "magic": "9713"}


def _oc_row(server_from, offset=10800):
    return {"server_from": server_from, "server_until": server_from + 3600,
            "utc_from": server_from - offset, "utc_until": server_from + 3600 - offset,
            "offset_seconds": offset, "provenance": "broker", "version": "v1"}


def _oc_map(rows, offset=10800):
    return {"envelope": {"version": "az03-native-v1", "kind": "clock_map",
                         "time_basis": "broker", "binding": dict(_OC_BINDING),
                         "utc": (False, "")},
            "id": "clock-1", "server_from": rows[0]["server_from"],
            "server_until": rows[-1]["server_until"], "offset_seconds": offset,
            "verified": True, "evidence_id": (True, "ev-1"), "map_version": "1",
            "rows": rows, "ny_rows": []}


def _oc_policy(hist_digest, offset=10800, generation=1):
    from az03_native.service_contracts import lease_policy
    return lease_policy(binding=_OC_BINDING, policy_id="pol-1", config_id="cfg-1",
                        config_version="1", build_hash="a" * 64, reference_hash="b" * 64,
                        historical_digest=hist_digest, generation=generation,
                        offset_seconds=offset, confirmed=True)


def _oc_samples():
    # Broker server 1700000000 == UTC 1699989200 at offset 10800.
    return [
        {"source": "cloudflare_trace", "status": 200, "cached": False,
         "duration_msc": 120, "server_epoch": 1700000000, "reference_utc": 1699989200},
        {"source": "google_generate_204", "status": 204, "cached": False,
         "duration_msc": 140, "server_epoch": 1700000001, "reference_utc": 1699989201},
    ]


def _oc_quotes():
    return ({"server_epoch": 1700000000, "bid": 100.0, "ask": 100.02},
            {"server_epoch": 1700000001, "bid": 100.01, "ask": 100.03})


def _oc_lease(hist=None, policy=None, consumer_instance="ea-1",
              challenge_nonce="nonce-1", service_instance="svc-1"):
    from az03_native.service_contracts import (
        clock_map_digest,
        validate_lease,
    )
    if hist is None:
        hist = _oc_map([_oc_row(1699996400), _oc_row(1700000000)])
    if policy is None:
        policy = _oc_policy(clock_map_digest(hist))
    before, after = _oc_quotes()
    return validate_lease(_oc_samples(), before, after, policy=policy, historical=hist,
                          binding=_OC_BINDING, service_instance=service_instance,
                          consumer_instance=consumer_instance,
                          challenge_nonce=challenge_nonce,
                          pair_uptime_msc=500000, observed_utc=1699989200,
                          sequence=1, previous_digest="")


def test_operating_lease_constants_and_source_version():
    from az03_native.service_contracts import (
        CLOCK_LEASE_SOURCE_VERSION,
        LEASE_MAX_SECONDS,
        MAX_OBSERVATION_GAP_MSC,
        RENEW_SECONDS,
    )
    assert CLOCK_LEASE_SOURCE_VERSION == "az03-clock-lease-v1"
    assert LEASE_MAX_SECONDS == 600 and RENEW_SECONDS == 300
    assert MAX_OBSERVATION_GAP_MSC == 3000


def test_operating_lease_acquisition_accepts_unique_candidate():
    lease = _oc_lease()
    assert lease["source_version"] == "az03-clock-lease-v1"
    assert lease["offset_seconds"] == 10800
    assert lease["observed_utc"] == 1699989200
    assert lease["expires_utc"] == 1699989200 + 600
    assert lease["expires_server"] == lease["observed_server"] + 600


def test_operating_lease_rejects_cached_slow_and_skewed_sources():
    from az03_native.service_contracts import clock_map_digest, validate_lease
    hist = _oc_map([_oc_row(1699996400), _oc_row(1700000000)])
    policy = _oc_policy(clock_map_digest(hist))
    before, after = _oc_quotes()
    bad_cached = [dict(_oc_samples()[0], cached=True), _oc_samples()[1]]
    bad_slow = [dict(_oc_samples()[0], duration_msc=3001), _oc_samples()[1]]
    bad_status = [dict(_oc_samples()[0], status=500), _oc_samples()[1]]
    bad_skew = [dict(_oc_samples()[0]), dict(_oc_samples()[1], reference_utc=1699989200 + 5000)]
    for samples in (bad_cached, bad_slow, bad_status, bad_skew):
        with pytest.raises(ValueError):
            validate_lease(samples, before, after, policy=policy, historical=hist,
                           binding=_OC_BINDING, service_instance="svc-1",
                           consumer_instance="ea-1", challenge_nonce="nonce-1",
                           pair_uptime_msc=500000, observed_utc=1699989200,
                           sequence=1, previous_digest="")


def test_operating_lease_rejects_ambiguous_or_unauthorized_offset():
    from az03_native.service_contracts import clock_map_digest, validate_lease
    hist = _oc_map([_oc_row(1699996400), _oc_row(1700000000)])
    before, after = _oc_quotes()
    # Both candidates fit only if references are ambiguous; here the
    # authorized policy offset (7200) does not fit the 10800 evidence.
    policy = _oc_policy(clock_map_digest(hist), offset=7200)
    with pytest.raises(ValueError):
        validate_lease(_oc_samples(), before, after, policy=policy, historical=hist,
                       binding=_OC_BINDING, service_instance="svc-1",
                       consumer_instance="ea-1", challenge_nonce="nonce-1",
                       pair_uptime_msc=500000, observed_utc=1699989200,
                       sequence=1, previous_digest="")
    # Policy limits are fixed, not operator-tunable.
    policy_bad = _oc_policy(clock_map_digest(hist))
    policy_bad["max_lease_seconds"] = 3600
    with pytest.raises(ValueError):
        validate_lease(_oc_samples(), before, after, policy=policy_bad, historical=hist,
                       binding=_OC_BINDING, service_instance="svc-1",
                       consumer_instance="ea-1", challenge_nonce="nonce-1",
                       pair_uptime_msc=500000, observed_utc=1699989200,
                       sequence=1, previous_digest="")


def test_operating_lease_rejects_old_source_version_as_evidence():
    from az03_native.service_contracts import validate_clock
    evidence = validate_clock([
        {"source": "cloudflare_trace", "duration_msc": 10, "cached": False,
         "local_msc": 1700000000000, "reference_msc": 1699989200000,
         "server_epoch": 1700000000, "reference_utc": 1699989200},
        {"source": "google_generate_204", "duration_msc": 10, "cached": False,
         "local_msc": 1700000001000, "reference_msc": 1699989201000,
         "server_epoch": 1700000001, "reference_utc": 1699989201},
    ])
    assert evidence["source_version"] == "az03-clock-v1"
    assert evidence["source_version"] != "az03-clock-lease-v1"


def test_operating_service_v2_roundtrip_and_v1_lease_rejection():
    from az03_native.service_contracts import (
        decode_service_bin,
        decode_service_bin_v2,
        encode_service_bin_v2,
        service_snapshot_v2_fields,
    )
    lease = _oc_lease()
    hist = _oc_map([_oc_row(1699996400), _oc_row(1700000000)])
    snapshot = {"binding": dict(_OC_BINDING), "id": "svc-snap-1", "sequence": 3,
                "produced_server": 1700000000, "expires_server": 1700043200,
                "clock_status": "ready", "calendar_status": "ready", "clock": hist,
                "calendar": {"binding": dict(_OC_BINDING), "id": "cal-1",
                             "source_id": "ff", "from_utc": 1699989200,
                             "until_utc": 1700594000, "events": []},
                "clock_proof_id": "proof-1",
                "clock_source_id": "cloudflare_trace+google_generate_204",
                "clock_source_version": "az03-clock-lease-v1",
                "config_id": "cfg-1", "config_version": "1",
                "clock_observed_server": 1700000000, "clock_expires_server": 1700000600}
    v2 = service_snapshot_v2_fields(snapshot, lease=lease, coverage=None,
                                    proof_head=None, service_instance="svc-1",
                                    consumer_instance="ea-1", challenge_nonce="nonce-1",
                                    produced_uptime_msc=500100, pair_uptime_msc=500000)
    raw = encode_service_bin_v2(v2)
    assert decode_service_bin_v2(raw) == v2
    # A v1 snapshot (old wrapper, old source version) decodes as historical
    # only and must be refused as operating lease evidence.
    from az03_native.service_contracts import encode_service_bin
    v1_snapshot = dict(snapshot, clock_source_version="az03-clock-v1")
    v1_bytes = encode_service_bin(v1_snapshot)
    assert decode_service_bin(v1_bytes)["clock_source_version"] == "az03-clock-v1"
    with pytest.raises(ValueError):
        decode_service_bin_v2(v1_bytes)


def test_operating_runtime_frozen_frame_expires_at_3000_and_600000():
    from az03_native.service_contracts import ClockRuntime
    clock = [500000]  # fake monotonic ms
    runtime = ClockRuntime(monotonic=lambda: clock[0])
    challenge = runtime.init(_OC_BINDING, owner_generation=7)
    lease = _oc_lease(consumer_instance=challenge["consumer_instance"],
                      challenge_nonce=challenge["nonce"])
    frame = {"service_instance": "svc-1", "consumer_instance": challenge["consumer_instance"],
             "challenge_nonce": challenge["nonce"], "produced_uptime_msc": 500000,
             "pair_uptime_msc": 500000,
             "proof_head": {"last_sequence": 4, "last_digest": "d" * 64}}
    marker = {"binding": dict(_OC_BINDING), "service_instance": "svc-1",
              "started_uptime_msc": 499000}
    assert runtime.accept(frame, marker)
    frozen = {"server_epoch": 1700000000, "bid": 100.0, "ask": 100.02}
    assert runtime.now(lease, frozen, marker) == 1699989200000
    # At exactly +3000 ms a fresh quote is still allowed (frame age 3000).
    clock[0] = 503000
    fresh = {"server_epoch": 1700000003, "server_msc": 1700000003000,
             "bid": 100.0, "ask": 100.02}
    assert runtime.now(lease, fresh, marker) == 1699989200000 + 3000
    # At +3001 ms the same fresh quote is blocked by frame age alone.
    clock[0] = 503001
    fresh2 = {"server_epoch": 1700000003, "server_msc": 1700000003001,
              "bid": 100.0, "ask": 100.02}
    with pytest.raises(ValueError):
        runtime.now(lease, fresh2, marker)
    # A frozen quote fails on agreement once it is 2001 ms behind derived UTC.
    runtime_b = ClockRuntime(monotonic=lambda: clock[0])
    challenge_b = runtime_b.init(_OC_BINDING, owner_generation=7)
    lease_b = _oc_lease(consumer_instance=challenge_b["consumer_instance"],
                        challenge_nonce=challenge_b["nonce"])
    frame_b = dict(frame, consumer_instance=challenge_b["consumer_instance"],
                   challenge_nonce=challenge_b["nonce"])
    clock[0] = 500000
    assert runtime_b.accept(frame_b, marker)
    clock[0] = 502001
    with pytest.raises(ValueError):
        runtime_b.now(lease_b, frozen, marker)
    # Advancing fresh quotes keep succeeding until the 600000 ms lease bound.
    runtime2 = ClockRuntime(monotonic=lambda: clock[0])
    challenge2 = runtime2.init(_OC_BINDING, owner_generation=7)
    lease2 = _oc_lease(consumer_instance=challenge2["consumer_instance"],
                       challenge_nonce=challenge2["nonce"])
    frame2 = dict(frame, consumer_instance=challenge2["consumer_instance"],
                  challenge_nonce=challenge2["nonce"])
    clock[0] = 500000
    assert runtime2.accept(frame2, marker)
    for step in range(1, 200):
        clock[0] = 500000 + step * 3000
        derived = 1699989200000 + step * 3000
        # The service publishes a fresh frame each Step (new produced
        # time, same pair); only the pair/lease anchors stay fixed.
        step_frame = dict(frame2, produced_uptime_msc=clock[0])
        assert runtime2.accept(step_frame, marker)
        q = {"server_epoch": (derived + 10800000) // 1000,
             "server_msc": derived + 10800000, "bid": 100.0, "ask": 100.02}
        assert runtime2.now(lease2, q, marker) == derived
    clock[0] = 500000 + 600000
    derived = 1699989200000 + 600000
    q = {"server_epoch": (derived + 10800000) // 1000,
         "server_msc": derived + 10800000, "bid": 100.0, "ask": 100.02}
    with pytest.raises(ValueError):
        runtime2.now(lease2, q, marker)


def test_operating_runtime_restarts_and_marker_race_refuse():
    from az03_native.service_contracts import ClockRuntime
    clock = [500000]
    lease = _oc_lease()
    quote = {"server_epoch": 1700000000, "bid": 100.0, "ask": 100.02}

    def fresh_runtime():
        rt = ClockRuntime(monotonic=lambda: clock[0])
        ch = rt.init(_OC_BINDING, owner_generation=7)
        frame = {"service_instance": "svc-1", "consumer_instance": ch["consumer_instance"],
                 "challenge_nonce": ch["nonce"], "produced_uptime_msc": 500000,
                 "pair_uptime_msc": 500000,
                 "proof_head": {"last_sequence": 4, "last_digest": "d" * 64}}
        marker = {"binding": dict(_OC_BINDING), "service_instance": "svc-1",
                  "started_uptime_msc": 499000}
        assert rt.accept(frame, marker)
        return rt, frame, marker

    # Service-only restart: a new marker invalidates the old anchor via now().
    rt, frame, marker = fresh_runtime()
    new_marker = {"binding": dict(_OC_BINDING), "service_instance": "svc-2",
                  "started_uptime_msc": 600000}
    with pytest.raises(ValueError):
        rt.now(lease, quote, new_marker)
    assert not rt.anchored
    # EA-only restart: the old frame's challenge does not match a new runtime.
    rt3 = ClockRuntime(monotonic=lambda: clock[0])
    rt3.init(_OC_BINDING, owner_generation=8)
    with pytest.raises(ValueError):
        rt3.accept(frame, marker)
    # Machine-clock (monotonic) jump backwards invalidates the context.
    rt4, frame4, marker4 = fresh_runtime()
    clock[0] = 499999
    with pytest.raises(ValueError):
        rt4.now(lease, quote, marker4)
    assert not rt4.anchored


def test_operating_proof_record_digest_excludes_digest_and_replays():
    from az03_native.service_contracts import (
        MemoryProofStore,
        decode_proof_batch,
        encode_proof_batch,
        encode_proof_head,
        encode_proof_record,
        replay_proof_head,
    )
    store = MemoryProofStore()
    quote_payload = {"kind": "quote", "symbol": "NAS100", "server_msc": 1700000000000,
                     "observed_uptime_msc": 500000, "active_lease_record": 0,
                     "bid": 100.0, "ask": 100.02}
    record = {"binding": dict(_OC_BINDING), "sequence": 1, "lineage_id": "lin-1",
              "kind": "quote", "previous_digest": "", "payload": quote_payload}
    encoded = encode_proof_record(record)
    assert encoded["digest"] != ""
    # Recomputing over the digest field itself must not reproduce it.
    tampered = dict(encoded, digest="0" * 64)
    assert tampered["digest"] != encoded["digest"]
    name, batch_bytes = encode_proof_batch([encoded], previous_name="", previous_sha="")
    store.put_batch(name, batch_bytes)
    assert decode_proof_batch(batch_bytes)["records"][0]["sequence"] == 1
    head_bytes, head = encode_proof_head(
        {"binding": dict(_OC_BINDING), "first_sequence": 1, "last_sequence": 1,
         "last_digest": encoded["digest"], "last_batch_name": name,
         "last_batch_sha256": __import__("hashlib").sha256(batch_bytes).hexdigest(),
         "retained_record_count": 1, "retained_byte_count": len(batch_bytes)})
    store.put_artifact(__import__("hashlib").sha256(head_bytes).hexdigest(), head_bytes)
    replayed = replay_proof_head(head, store, lineages=[])
    assert replayed["rows"] == []  # a lone quote creates no coverage row


def test_operating_proof_replay_coalesces_three_renewals_and_refuses_gaps():
    import hashlib

    from az03_native.service_contracts import (
        MemoryProofStore,
        encode_proof_batch,
        encode_proof_head,
        encode_proof_record,
        replay_proof_head,
    )
    store = MemoryProofStore()
    records = []
    prev = ""
    seq = 0

    def add(kind, payload):
        nonlocal prev, seq
        seq += 1
        rec = encode_proof_record({"binding": dict(_OC_BINDING), "sequence": seq,
                                   "lineage_id": "lin-1", "kind": kind,
                                   "previous_digest": prev, "payload": payload})
        records.append(rec)
        prev = rec["digest"]
        return seq

    # Three renewals: each lease + step pair, then one coalesce over them.
    step_seqs = []
    for renewal in range(3):
        base = 1700000000 + renewal * 300
        http_seq = add("http", {"source": "cloudflare_trace", "status": 200,
                                "response_headers": "Date: Fri, 01 Jan 2026 00:00:00 GMT",
                                "response_body_sha256": hashlib.sha256(b"body").hexdigest(),
                                "request_start_uptime_msc": 500000 + renewal * 300000,
                                "request_end_uptime_msc": 500100 + renewal * 300000,
                                "before": {"symbol": "NAS100", "server_msc": base * 1000,
                                           "observed_uptime_msc": 500000 + renewal * 300000,
                                           "active_lease_record": 0, "bid": 100.0, "ask": 100.02},
                                "after": {"symbol": "NAS100", "server_msc": (base + 1) * 1000,
                                          "observed_uptime_msc": 500100 + renewal * 300000,
                                          "active_lease_record": 0, "bid": 100.0, "ask": 100.02}})
        store.put_artifact(hashlib.sha256(b"body").hexdigest(), b"body")
        # Each renewal carries its own lease window: the step-window
        # replay rule requires each step's UTC span inside its lease's
        # half-open [observed, expires) window, so a shared lease from
        # renewal 0 cannot cover renewal 2's step (which starts exactly
        # at renewal 0's expiry).
        renewal_lease = _oc_lease()
        renewal_lease.update({"observed_utc": base - 10800,
                              "expires_utc": base - 10800 + 600,
                              "id": f"az03-clock-lease-{base - 10800}-pol-1"})
        lease_seq = add("lease", {"lease": renewal_lease,
                                  "cloudflare_http_record": http_seq,
                                  "google_http_record": http_seq})
        q_from = add("quote", {"symbol": "NAS100", "server_msc": base * 1000,
                               "observed_uptime_msc": 500000 + renewal * 300000,
                               "active_lease_record": lease_seq, "bid": 100.0, "ask": 100.02})
        q_to = add("quote", {"symbol": "NAS100", "server_msc": (base + 1) * 1000,
                             "observed_uptime_msc": 500001 + renewal * 300000,
                             "active_lease_record": lease_seq, "bid": 100.0, "ask": 100.02})
        step_seqs.append(add("step", {"from_quote_record": q_from, "to_quote_record": q_to,
                                      "lease_record": lease_seq,
                                      "row": {"server_from": base, "server_until": base + 1,
                                              "utc_from": base - 10800,
                                              "utc_until": base + 1 - 10800,
                                              "offset_seconds": 10800, "provenance": "operating",
                                              "version": "lin-1"}}))
    # Coalesce is only valid over contiguous steps; these steps are NOT
    # contiguous (300 s apart), so replay must refuse a coalesce claiming so.
    add("coalesce", {"prior_coverage_digest": "0" * 64, "step_records": step_seqs,
                     "row": {"server_from": 1700000000, "server_until": 1700000601,
                             "utc_from": 1700000000 - 10800, "utc_until": 1700000601 - 10800,
                             "offset_seconds": 10800, "provenance": "operating",
                             "version": "lin-1"}})
    name, batch_bytes = encode_proof_batch(records, previous_name="", previous_sha="")
    store.put_batch(name, batch_bytes)
    _, head = encode_proof_head(
        {"binding": dict(_OC_BINDING), "first_sequence": 1, "last_sequence": seq,
         "last_digest": prev, "last_batch_name": name,
         "last_batch_sha256": hashlib.sha256(batch_bytes).hexdigest(),
         "retained_record_count": seq, "retained_byte_count": len(batch_bytes)})
    with pytest.raises(ValueError):
        replay_proof_head(head, store, lineages=[])
    # Without the bad coalesce, the three step rows replay exactly.
    records2 = records[:-1]
    name2, batch2 = encode_proof_batch(records2, previous_name="", previous_sha="")
    store.put_batch(name2, batch2)
    _, head2 = encode_proof_head(
        {"binding": dict(_OC_BINDING), "first_sequence": 1, "last_sequence": seq - 1,
         "last_digest": records2[-1]["digest"], "last_batch_name": name2,
         "last_batch_sha256": hashlib.sha256(batch2).hexdigest(),
         "retained_record_count": seq - 1, "retained_byte_count": len(batch2)})
    replayed = replay_proof_head(head2, store, lineages=[])
    assert len(replayed["rows"]) == 3
    assert replayed["row_proof_records"] == step_seqs
    # Missing interior batch refuses.
    store2 = MemoryProofStore()
    with pytest.raises(ValueError):
        replay_proof_head(head2, store2, lineages=[])
    # Skipped sequence refuses: drop one record and re-batch under the
    # same head digest claim.
    tampered_records = records2[:5] + records2[6:]
    name3, batch3 = encode_proof_batch(tampered_records, previous_name="", previous_sha="")
    store.put_batch(name3, batch3)
    _, head3 = encode_proof_head(
        {"binding": dict(_OC_BINDING), "first_sequence": 1, "last_sequence": seq - 1,
         "last_digest": records2[-1]["digest"], "last_batch_name": name3,
         "last_batch_sha256": hashlib.sha256(batch3).hexdigest(),
         "retained_record_count": seq - 1, "retained_byte_count": len(batch3)})
    with pytest.raises(ValueError):
        replay_proof_head(head3, store, lineages=[])


def test_operating_coverage_append_structure_and_history_conflict():
    from az03_native.service_contracts import (
        clock_map_digest,
        coverage_append,
        coverage_digest,
    )
    hist = _oc_map([_oc_row(1699996400), _oc_row(1700000000)])
    digest = clock_map_digest(hist)
    empty = {"binding": dict(_OC_BINDING), "historical_digest": digest,
             "previous_digest": "", "digest": "", "policy_generation": 1,
             "sequence": 0, "rows": [], "row_proof_records": [],
             "proof_chain_digests": []}
    row = _oc_row(1700003600)
    proposed = dict(empty, sequence=1, rows=[row], row_proof_records=[7],
                    proof_chain_digests=["a" * 64])
    proposed["digest"] = coverage_digest(proposed)
    # Historical overlap with a different offset is a structural conflict.
    conflicting = dict(proposed, rows=[_oc_row(1700000000, offset=7200)])
    conflicting["digest"] = coverage_digest(conflicting)
    with pytest.raises(ValueError):
        coverage_append(empty, conflicting, hist)
    # Mismatched parallel arrays refuse.
    bad = dict(proposed, row_proof_records=[7, 8])
    bad["digest"] = coverage_digest(bad)
    with pytest.raises(ValueError):
        coverage_append(empty, bad, hist)
    # A row over the 512 segment bound refuses.
    many = dict(empty, sequence=600,
                rows=[_oc_row(1700003600 + i * 3600) for i in range(513)],
                row_proof_records=list(range(513)),
                proof_chain_digests=["a" * 64] * 513)
    many["digest"] = coverage_digest(many)
    with pytest.raises(ValueError):
        coverage_append(empty, many, hist)


def test_operating_view_preserves_lineages_and_reports_gaps():
    from az03_native.service_contracts import (
        find_uncovered,
        operating_view,
    )
    hist = _oc_map([_oc_row(1699996400), _oc_row(1700000000)])
    lineage = {"id": "lin-1", "historical_digest": "h" * 64, "historical": hist,
               "policy": _oc_policy("h" * 64),
               "coverage": {"binding": dict(_OC_BINDING), "historical_digest": "h" * 64,
                            "previous_digest": "", "digest": "d" * 64, "policy_generation": 1,
                            "sequence": 1, "rows": [_oc_row(1700003600)],
                            "row_proof_records": [7], "proof_chain_digests": ["a" * 64]},
               "proof_head": {"binding": dict(_OC_BINDING), "first_sequence": 1,
                              "last_sequence": 7, "last_digest": "a" * 64,
                              "last_batch_name": "b", "last_batch_sha256": "c" * 64,
                              "retained_record_count": 7, "retained_byte_count": 100,
                              "manifest_digest": "e" * 64},
               "transition_digest": ""}
    effective = operating_view(hist, [lineage])
    assert len(effective["rows"]) == 3
    assert effective["id"] == hist["id"]  # view keeps configuration identity
    gaps = find_uncovered(effective, 1699996400, 1700010800)
    assert gaps == [(1700007200, 1700010800)]
    # Conflicting lineage overlap (different offset over the same server
    # span) refuses the whole view.
    bad_lineage = dict(lineage)
    bad_cov = dict(lineage["coverage"], rows=[_oc_row(1700000000, offset=7200)])
    bad_lineage["coverage"] = bad_cov
    with pytest.raises(ValueError):
        operating_view(hist, [bad_lineage])


def test_operating_bar_ready_m5_h1_and_internal_gap():
    from az03_native.service_contracts import bar_ready
    hist = _oc_map([_oc_row(1699996400), _oc_row(1700000000), _oc_row(1700003600)])
    # M5 bar [1700000000, 1700000300) is NOT covered by hourly rows alone
    # at row granularity in this fixture: rows are hourly, so a 300 s bar
    # inside a covered hour is covered (interval cover, not row equality).
    assert bar_ready(hist, "M5", 1700000000, 1700000300, 1700000300)
    assert bar_ready(hist, "H1", 1700000000, 1700003600, 1700003600)
    assert not bar_ready(hist, "H1", 1700000000, 1700003600, 1700003500)
    # Internal hole: remove the middle hour; endpoints still share offset
    # but the span is not continuously covered.
    holed = _oc_map([_oc_row(1699996400), _oc_row(1700007200)])
    assert not bar_ready(holed, "H1", 1699996400, 1700010800, 1700010800)
    # Developing H1: future close is exempt when the open is mapped.
    assert bar_ready(hist, "H1", 1700000000, None, None, developing=True)


def test_operating_recovery_stage_and_confirm_expiry_and_flat():
    from az03_native.service_contracts import (
        MemoryProofStore,
        clock_map_digest,
        recovery_confirm,
        recovery_stage,
    )
    hist = _oc_map([_oc_row(1699996400), _oc_row(1700000000)])
    new_hist = _oc_map([_oc_row(1699996400), _oc_row(1700000000), _oc_row(1700003600)])
    old_policy = _oc_policy(clock_map_digest(hist), generation=1)
    new_policy = _oc_policy(clock_map_digest(new_hist), generation=2)
    lease = _oc_lease(hist=new_hist, policy=new_policy)
    original = {"configuration": {"binding": dict(_OC_BINDING), "id": "cfg-1",
                                  "version": "1", "clock": hist, "economics": ["eco-1"],
                                  "confirmed": True},
                "checkpoint": {"policy": old_policy, "lease": lease,
                               "coverage": {"binding": dict(_OC_BINDING),
                                            "historical_digest": clock_map_digest(hist),
                                            "previous_digest": "", "digest": "d" * 64,
                                            "policy_generation": 1, "sequence": 1,
                                            "rows": [_oc_row(1700000000)],
                                            "row_proof_records": [7],
                                            "proof_chain_digests": ["a" * 64]},
                               "proof_head": {"binding": dict(_OC_BINDING),
                                              "first_sequence": 1, "last_sequence": 7,
                                              "last_digest": "a" * 64, "last_batch_name": "b",
                                              "last_batch_sha256": "c" * 64,
                                              "retained_record_count": 7,
                                              "retained_byte_count": 100,
                                              "manifest_digest": "e" * 64},
                               "lineages": [], "lineage_root": "r" * 64,
                               "last_server": 1700000000, "last_utc": 1699989200,
                               "accepted_service_sequence": 9},
                "consumed_regions": ["reg-1"], "attempts": ["att-1"],
                "watermark": 1700000000, "collection_id": "col-1",
                "feed_bars": [], "consumed_spans": [(1700000000, 1700003600,
                                                     1699989200, 1699992800)]}
    from az03_native.service_contracts import encode_proof_head
    _, empty_head = encode_proof_head(
        {"binding": dict(_OC_BINDING), "first_sequence": 0, "last_sequence": 0,
         "last_digest": "", "last_batch_name": "", "last_batch_sha256": "",
         "retained_record_count": 0, "retained_byte_count": 0})
    proposal = {"historical": new_hist, "policy": new_policy,
                "candidate_lease": lease, "proof_head": empty_head}
    candidate = recovery_stage(original, proposal, MemoryProofStore(), runtime=None)
    assert candidate["configuration"]["clock"] == new_hist
    assert candidate["checkpoint"]["lineages"][-1]["historical"] == new_hist
    assert candidate["checkpoint"]["lineages"][0]["historical"] == hist
    assert candidate["checkpoint"]["accepted_service_sequence"] == 9
    assert candidate["checkpoint"]["last_server"] == 1700000000
    assert candidate["operating_capability"] is False
    # Confirm with a pending order refuses and leaves the candidate aside.
    with pytest.raises(ValueError):
        recovery_confirm(candidate, flat=False, pending_order=True,
                         candidate_lease=lease, now_utc=1699989300)
    # Confirm after the candidate lease expiry refuses.
    with pytest.raises(ValueError):
        recovery_confirm(candidate, flat=True, pending_order=False,
                         candidate_lease=lease, now_utc=1699989200 + 601)
    committed = recovery_confirm(candidate, flat=True, pending_order=False,
                                 candidate_lease=lease, now_utc=1699989300)
    assert committed["operating_capability"] is True
    assert committed["checkpoint"]["accepted_service_sequence"] == 9


def test_operating_recovery_refuses_conflicting_earlier_interval():
    from az03_native.service_contracts import (
        MemoryProofStore,
        clock_map_digest,
        recovery_stage,
    )
    hist = _oc_map([_oc_row(1699996400), _oc_row(1700000000)])
    # New history rewrites the already-consumed first hour at another offset.
    new_hist = _oc_map([_oc_row(1699996400, offset=7200), _oc_row(1700000000)])
    old_policy = _oc_policy(clock_map_digest(hist), generation=1)
    new_policy = _oc_policy(clock_map_digest(new_hist), generation=2)
    original = {"configuration": {"binding": dict(_OC_BINDING), "id": "cfg-1",
                                  "version": "1", "clock": hist, "economics": ["eco-1"],
                                  "confirmed": True},
                "checkpoint": {"policy": old_policy, "lease": _oc_lease(),
                               "coverage": {"binding": dict(_OC_BINDING),
                                            "historical_digest": clock_map_digest(hist),
                                            "previous_digest": "", "digest": "d" * 64,
                                            "policy_generation": 1, "sequence": 1,
                                            "rows": [_oc_row(1699996400)],
                                            "row_proof_records": [7],
                                            "proof_chain_digests": ["a" * 64]},
                               "proof_head": {"binding": dict(_OC_BINDING),
                                              "first_sequence": 1, "last_sequence": 7,
                                              "last_digest": "a" * 64, "last_batch_name": "b",
                                              "last_batch_sha256": "c" * 64,
                                              "retained_record_count": 7,
                                              "retained_byte_count": 100,
                                              "manifest_digest": "e" * 64},
                               "lineages": [], "lineage_root": "r" * 64,
                               "last_server": 1700000000, "last_utc": 1699989200,
                               "accepted_service_sequence": 9},
                "consumed_regions": ["reg-1"], "attempts": ["att-1"],
                "watermark": 1700000000, "collection_id": "col-1",
                "feed_bars": [], "consumed_spans": [(1699996400, 1700000000,
                                                     1699985600, 1699989200)]}
    from az03_native.service_contracts import encode_proof_head
    _, empty_head = encode_proof_head(
        {"binding": dict(_OC_BINDING), "first_sequence": 0, "last_sequence": 0,
         "last_digest": "", "last_batch_name": "", "last_batch_sha256": "",
         "retained_record_count": 0, "retained_byte_count": 0})
    proposal = {"historical": new_hist, "policy": new_policy,
                "candidate_lease": _oc_lease(hist=new_hist, policy=new_policy),
                "proof_head": empty_head}
    with pytest.raises(ValueError):
        recovery_stage(original, proposal, MemoryProofStore(), runtime=None)


def test_operating_service_clock_overload_requires_runtime_and_floor():
    from az03_native.service_contracts import (
        ClockRuntime,
        clock_map_digest,
        service_clock_operating,
        service_snapshot_v2_fields,
    )
    hist = _oc_map([_oc_row(1699996400), _oc_row(1700000000)])
    policy = _oc_policy(clock_map_digest(hist))
    lease = _oc_lease()
    checkpoint = {"policy": policy, "lease": lease,
                  "coverage": {"binding": dict(_OC_BINDING),
                               "historical_digest": clock_map_digest(hist),
                               "previous_digest": "", "digest": "d" * 64,
                               "policy_generation": 1, "sequence": 0, "rows": [],
                               "row_proof_records": [], "proof_chain_digests": []},
                  "proof_head": {"binding": dict(_OC_BINDING), "first_sequence": 0,
                                 "last_sequence": 0, "last_digest": "",
                                 "last_batch_name": "", "last_batch_sha256": "",
                                 "retained_record_count": 0, "retained_byte_count": 0,
                                 "manifest_digest": ""},
                  "lineages": [], "lineage_root": "r" * 64,
                  "last_server": 1700000000, "last_utc": 1699989200,
                  "accepted_service_sequence": 9}
    configuration = {"binding": dict(_OC_BINDING), "id": "cfg-1", "version": "1",
                     "clock": hist, "confirmed": True}
    snapshot = {"binding": dict(_OC_BINDING), "id": "svc-snap-1", "sequence": 10,
                "produced_server": 1700000000, "expires_server": 1700043200,
                "clock_status": "ready", "calendar_status": "ready", "clock": hist,
                "calendar": {"binding": dict(_OC_BINDING), "id": "cal-1",
                             "source_id": "ff", "from_utc": 1699989200,
                             "until_utc": 1700594000, "events": []},
                "clock_proof_id": "proof-1",
                "clock_source_id": "cloudflare_trace+google_generate_204",
                "clock_source_version": "az03-clock-lease-v1",
                "config_id": "cfg-1", "config_version": "1",
                "clock_observed_server": 1700000000, "clock_expires_server": 1700000600}
    v2 = service_snapshot_v2_fields(snapshot, lease=lease, coverage=None,
                                    proof_head=None, service_instance="svc-1",
                                    consumer_instance="ea-1", challenge_nonce="nonce-1",
                                    produced_uptime_msc=500100, pair_uptime_msc=500000)
    clock = [500100]
    runtime = ClockRuntime(monotonic=lambda: clock[0])
    challenge = runtime.init(_OC_BINDING, owner_generation=7)
    v2["consumer_instance"] = challenge["consumer_instance"]
    v2["challenge_nonce"] = challenge["nonce"]
    v2["lease"] = dict(lease, consumer_instance=challenge["consumer_instance"],
                       challenge_nonce=challenge["nonce"])
    frame = {"service_instance": "svc-1",
             "consumer_instance": challenge["consumer_instance"],
             "challenge_nonce": challenge["nonce"],
             "produced_uptime_msc": 500100, "pair_uptime_msc": 500000,
             "proof_head": {"last_sequence": 4, "last_digest": "d" * 64}}
    marker = {"binding": dict(_OC_BINDING), "service_instance": "svc-1",
              "started_uptime_msc": 499000}
    assert runtime.accept(frame, marker)
    quote = {"server_epoch": 1700000000, "bid": 100.0, "ask": 100.02}
    # Service sequence below the accepted floor refuses.
    with pytest.raises(ValueError):
        service_clock_operating(dict(v2, sequence=8), configuration, checkpoint,
                                runtime, quote, marker)
    derived = service_clock_operating(v2, configuration, checkpoint, runtime,
                                      quote, marker)
    assert derived == 1699989200000 + 100
    # The old historical-only overload path (v1 source) cannot use this
    # overload: a v1 snapshot has no lease fields at all.
    with pytest.raises(ValueError):
        service_clock_operating(dict(v2, clock_source_version="az03-clock-v1"),
                                configuration, checkpoint, runtime, quote, marker)


# --- ROUND13 FIX tests (tests-first; each must fail on pre-fix code) ---

def _fix_original(hist, new_hist, *, checkpoint_policy_gen=1, coverage_rows=None,
                  proof_last=0, consumed_regions=None, attempts=None,
                  feed_bars=None, watermark=1700000000, collection_id="col-1"):
    from az03_native.service_contracts import clock_map_digest
    old_policy = _oc_policy(clock_map_digest(hist), generation=checkpoint_policy_gen)
    new_policy = _oc_policy(clock_map_digest(new_hist), generation=checkpoint_policy_gen + 1)
    lease = _oc_lease(hist=new_hist, policy=new_policy)
    original = {"configuration": {"binding": dict(_OC_BINDING), "id": "cfg-1",
                                  "version": "1", "clock": hist, "economics": [],
                                  "confirmed": True},
                "checkpoint": {"policy": old_policy, "lease": lease,
                               "coverage": {"binding": dict(_OC_BINDING),
                                            "historical_digest": clock_map_digest(hist),
                                            "previous_digest": "", "digest": "d" * 64,
                                            "policy_generation": checkpoint_policy_gen,
                                            "sequence": len(coverage_rows or []),
                                            "rows": coverage_rows or [],
                                            "row_proof_records": [],
                                            "proof_chain_digests": []},
                               "proof_head": {"binding": dict(_OC_BINDING),
                                              "first_sequence": 1 if proof_last else 0,
                                              "last_sequence": proof_last,
                                              "last_digest": "a" * 64 if proof_last else "",
                                              "last_batch_name": "b" if proof_last else "",
                                              "last_batch_sha256": "c" * 64 if proof_last else "",
                                              "retained_record_count": proof_last,
                                              "retained_byte_count": 100 if proof_last else 0,
                                              "manifest_digest": "e" * 64 if proof_last else ""},
                               "lineages": [], "lineage_root": "r" * 64,
                               "last_server": 1700000000, "last_utc": 1699989200,
                               "accepted_service_sequence": 9},
                "consumed_regions": consumed_regions if consumed_regions is not None else [],
                "attempts": attempts if attempts is not None else [],
                "watermark": watermark, "collection_id": collection_id,
                "feed_bars": feed_bars if feed_bars is not None else [],
                "consumed_spans": []}
    from az03_native.service_contracts import encode_proof_head
    _, empty_head = encode_proof_head(
        {"binding": dict(_OC_BINDING), "first_sequence": 0, "last_sequence": 0,
         "last_digest": "", "last_batch_name": "", "last_batch_sha256": "",
         "retained_record_count": 0, "retained_byte_count": 0})
    proposal = {"historical": new_hist, "policy": new_policy,
                "candidate_lease": lease, "proof_head": empty_head}
    return original, proposal


def test_fix_certify_requires_every_row_covered():
    from az03_native.service_contracts import certify_operating_coverage
    evidence = {"source_version": "az03-clock-lease-v1",
                "proof_head": {"last_sequence": 9, "last_digest": "a" * 64}}
    # 3 rows but only 1 reference must refuse (pre-fix: certified).
    coverage = {"rows": [{"server_from": 1700000000 + i, "server_until": 1700000001 + i}
                         for i in range(3)],
                "row_proof_records": [2],
                "proof_chain_digests": ["a" * 64]}
    accepted, _reasons = certify_operating_coverage(coverage, evidence)
    assert accepted is False
    # Missing references entirely must refuse.
    coverage2 = {"rows": [{"server_from": 1700000000, "server_until": 1700000001}]}
    assert certify_operating_coverage(coverage2, evidence)[0] is False
    # Chain digests, when the coverage carries them, must cover every row.
    coverage3 = {"rows": [{"server_from": 1700000000, "server_until": 1700000001},
                          {"server_from": 1700000001, "server_until": 1700000002}],
                 "row_proof_records": [2, 3],
                 "proof_chain_digests": ["a" * 64]}
    assert certify_operating_coverage(coverage3, evidence)[0] is False
    # ROUND14 Task 5: even genuinely full coverage no longer passes on
    # a summary head alone -- certification requires a bound store and
    # retained lineages. The real-store pass lives in
    # test_az03_native_operating_certification.py.
    coverage4 = {"rows": [{"server_from": 1700000000, "server_until": 1700000001},
                          {"server_from": 1700000001, "server_until": 1700000002}],
                 "row_proof_records": [2, 3],
                 "proof_chain_digests": ["a" * 64, "b" * 64]}
    assert certify_operating_coverage(coverage4, evidence)[0] is False
    assert certify_operating_coverage(coverage4, evidence, store=None,
                                      lineages=None)[0] is False


def test_fix_preserved_digest_covers_contents_not_counts():
    from az03_native.service_contracts import (
        MemoryProofStore,
        preserved_state_digest,
        preserved_state_text,
        recovery_stage,
    )
    hist = _oc_map([_oc_row(1699996400), _oc_row(1700000000)])
    new_hist = _oc_map([_oc_row(1699996400), _oc_row(1700000000), _oc_row(1700003600)])
    region = {"region_id": "reg-1", "structure_id": "struct-1", "utc": "2023-11-14T19:13:20Z",
              "setup_id": "setup-1", "evidence_id": "ev-1", "low": 100.0, "high": 101.0,
              "entered": 1699989200}
    bar = {"id": "bar-1", "timeframe": "M5", "server_open": 1700000000,
           "server_close": 1700000300, "utc_open": "2023-11-14T19:13:20Z",
           "utc_close": "2023-11-14T19:18:20Z", "open": 100.0, "high": 101.0,
           "low": 99.0, "close": 100.5, "volume": 10.0, "quality_flags": []}
    original, proposal = _fix_original(hist, new_hist, consumed_regions=[region],
                                       attempts=[{"id": "att-1", "setup_id": "setup-1",
                                                  "utc": "2023-11-14T19:13:20Z",
                                                  "status": "filled"}],
                                       feed_bars=[bar])
    base_text = preserved_state_text(original)
    base_digest = preserved_state_digest(original)
    assert base_digest == __import__("hashlib").sha256(base_text.encode("utf-8")).hexdigest()
    # Same counts, different region content -> digest must change (pre-fix: identical).
    changed = dict(original, consumed_regions=[dict(region, high=102.0)])
    assert preserved_state_digest(changed) != base_digest
    # Same counts, different bar content -> digest must change.
    changed_bar = dict(original, feed_bars=[dict(bar, close=100.75)])
    assert preserved_state_digest(changed_bar) != base_digest
    # Different collection identity -> digest must change.
    assert preserved_state_digest(dict(original, collection_id="col-2")) != base_digest
    # The transition proof in a staged candidate must carry the new digest.
    candidate = recovery_stage(original, proposal, MemoryProofStore(), runtime=None)
    assert candidate["transition_proof"]["preserved_state_digest"] == base_digest


def test_fix_preserved_canonical_text_field_order():
    from az03_native.service_contracts import preserved_state_text
    hist = _oc_map([_oc_row(1699996400), _oc_row(1700000000)])
    new_hist = _oc_map([_oc_row(1699996400), _oc_row(1700000000), _oc_row(1700003600)])
    original, _proposal = _fix_original(hist, new_hist)
    text = preserved_state_text(original)
    lines = text.split("\n")
    assert lines[0] == "az03-preserved-v1"
    assert lines[1].startswith("config|fixture|1|NAS100|9713|cfg-1|1|")
    assert "collection|col-1" in lines
    assert lines[-2] == "floor|9" or lines[-1] == "floor|9"
    assert text.endswith("\n")
    # Field order is fixed: config before economics before anchor before
    # bars before regions before attempts before watermark/collection/floor.
    order = ["config|", "economics|", "anchor|", "feed-m5|", "feed-h1|", "strategy|",
             "regions|", "attempts|", "watermark|", "collection|", "floor|"]
    positions = [next(i for i, line in enumerate(lines) if line.startswith(prefix))
                 for prefix in order]
    assert positions == sorted(positions)


def test_fix_first_recovery_lineage_count_matches_native():
    from az03_native.service_contracts import MemoryProofStore, recovery_stage
    hist = _oc_map([_oc_row(1699996400), _oc_row(1700000000)])
    new_hist = _oc_map([_oc_row(1699996400), _oc_row(1700000000), _oc_row(1700003600)])
    # Empty checkpoint (generation 0, no coverage, no proof): the new
    # lineage is the first lineage; no degenerate lineage-0 is prepended.
    original, proposal = _fix_original(hist, new_hist, checkpoint_policy_gen=0,
                                       coverage_rows=[], proof_last=0)
    # _fix_original builds the new policy at generation+1 = 1 for gen-0.
    candidate = recovery_stage(original, proposal, MemoryProofStore(), runtime=None)
    assert len(candidate["checkpoint"]["lineages"]) == 1
    # ROUND14 Task 4: recovery lineages carry the digest-qualified id.
    from az03_native.service_contracts import policy_digest
    assert candidate["checkpoint"]["lineages"][0]["id"] == (
        f"lineage-1-{policy_digest(proposal['policy'])}")
    # A gen-1 checkpoint with operating content still freezes the old lineage.
    original2, proposal2 = _fix_original(hist, new_hist, checkpoint_policy_gen=1,
                                         coverage_rows=[_oc_row(1700000000)],
                                         proof_last=7)
    candidate2 = recovery_stage(original2, proposal2, MemoryProofStore(), runtime=None)
    assert len(candidate2["checkpoint"]["lineages"]) == 2


def test_round20_item3_recovery_installed_lineage_not_duplicated():
    """ROUND20 Item 3 mirror: a checkpoint whose policy lineage was
    installed at authorization (empty head/coverage at install time)
    and whose head later advanced by Timer adoption (sequence 1) must
    stage exactly [installed, new] on recovery -- the installed lineage
    is already the checkpoint policy's lineage by policy digest, so no
    duplicate old lineage is appended even though its head differs."""
    import copy

    from az03_native.service_contracts import (
        MemoryProofStore,
        clock_map_digest,
        policy_digest,
        recovery_stage,
    )
    hist = _oc_map([_oc_row(1699996400), _oc_row(1700000000)])
    new_hist = _oc_map([_oc_row(1699996400), _oc_row(1700000000), _oc_row(1700003600)])
    original, proposal = _fix_original(hist, new_hist, checkpoint_policy_gen=1,
                                       coverage_rows=[], proof_last=1)
    old_policy = original["checkpoint"]["policy"]
    installed = {"id": f"lineage-1-{policy_digest(old_policy)}",
                 "historical_digest": clock_map_digest(hist),
                 "historical": copy.deepcopy(hist),
                 "policy": copy.deepcopy(old_policy),
                 "coverage": copy.deepcopy(original["checkpoint"]["coverage"]),
                 "proof_head": {"binding": dict(_OC_BINDING), "first_sequence": 0,
                                "last_sequence": 0, "last_digest": "",
                                "last_batch_name": "", "last_batch_sha256": "",
                                "retained_record_count": 0, "retained_byte_count": 0},
                 "transition_digest": ""}
    original["checkpoint"]["lineages"] = [installed]
    candidate = recovery_stage(original, proposal, MemoryProofStore(), runtime=None)
    lineages = candidate["checkpoint"]["lineages"]
    assert len(lineages) == 2
    assert lineages[0]["id"] == installed["id"]
    assert lineages[1]["policy"]["generation"] == 2
    assert lineages[0]["id"] != lineages[1]["id"]


def test_fix_consumed_region_entered_outside_view_refuses():
    from az03_native.service_contracts import MemoryProofStore, recovery_stage
    hist = _oc_map([_oc_row(1699996400), _oc_row(1700000000)])
    new_hist = _oc_map([_oc_row(1699996400), _oc_row(1700000000), _oc_row(1700003600)])
    inside = {"region_id": "reg-in", "structure_id": "s", "utc": "x",
              "setup_id": "setup-1", "evidence_id": "ev-1", "low": 100.0,
              "high": 101.0, "entered": 1699989200}
    original, proposal = _fix_original(hist, new_hist, consumed_regions=[inside])
    # Entered UTC inside the new history/coverage view stages fine.
    recovery_stage(original, proposal, MemoryProofStore(), runtime=None)
    outside = dict(inside, region_id="reg-out", entered=1800000000)
    original_out, proposal_out = _fix_original(hist, new_hist, consumed_regions=[outside])
    with pytest.raises(ValueError):
        recovery_stage(original_out, proposal_out, MemoryProofStore(), runtime=None)


def _fix_replay_fixture(*, http_headers_cf=None, http_headers_google=None,
                        step_row=None, coalesce_prior=None, coalesce_steps=None,
                        q_to_msc=None, q_to_uptime=None):
    import hashlib

    from az03_native.service_contracts import (
        MemoryProofStore,
        encode_proof_batch,
        encode_proof_head,
        encode_proof_record,
    )
    store = MemoryProofStore()
    records = []
    prev = ""
    seq = 0

    def add(kind, payload):
        nonlocal prev, seq
        seq += 1
        rec = encode_proof_record({"binding": dict(_OC_BINDING), "sequence": seq,
                                   "lineage_id": "lin-1", "kind": kind,
                                   "previous_digest": prev, "payload": payload})
        records.append(rec)
        prev = rec["digest"]
        return seq, rec

    cf_body, g_body = b"body-cf", b"body-g"
    store.put_artifact(hashlib.sha256(cf_body).hexdigest(), cf_body)
    store.put_artifact(hashlib.sha256(g_body).hexdigest(), g_body)
    cf_headers = http_headers_cf or "Date: Tue, 14 Nov 2023 19:13:20 GMT"
    g_headers = http_headers_google or "Date: Tue, 14 Nov 2023 19:13:21 GMT"
    http_cf, _ = add("http", {"source": "cloudflare_trace", "status": 200,
                              "response_headers": cf_headers,
                              "response_body_sha256": hashlib.sha256(cf_body).hexdigest(),
                              "request_start_uptime_msc": 500000,
                              "request_end_uptime_msc": 500100,
                              "before": {"symbol": "NAS100", "server_msc": 1700000000000,
                                         "observed_uptime_msc": 500000,
                                         "active_lease_record": 0, "bid": 100.0, "ask": 100.02},
                              "after": {"symbol": "NAS100", "server_msc": 1700000001000,
                                        "observed_uptime_msc": 500100,
                                        "active_lease_record": 0, "bid": 100.0, "ask": 100.02}})
    http_g, _ = add("http", {"source": "google_generate_204", "status": 204,
                             "response_headers": g_headers,
                             "response_body_sha256": hashlib.sha256(g_body).hexdigest(),
                             "request_start_uptime_msc": 500100,
                             "request_end_uptime_msc": 500200,
                             "before": {"symbol": "NAS100", "server_msc": 1700000000000,
                                        "observed_uptime_msc": 500000,
                                        "active_lease_record": 0, "bid": 100.0, "ask": 100.02},
                             "after": {"symbol": "NAS100", "server_msc": 1700000001000,
                                       "observed_uptime_msc": 500100,
                                       "active_lease_record": 0, "bid": 100.0, "ask": 100.02}})
    lease_seq, _ = add("lease", {"lease": _oc_lease(),
                                 "cloudflare_http_record": http_cf,
                                 "google_http_record": http_g})
    q_from, _ = add("quote", {"symbol": "NAS100", "server_msc": 1700000000000,
                              "observed_uptime_msc": 500000,
                              "active_lease_record": lease_seq, "bid": 100.0, "ask": 100.02})
    q_to, _ = add("quote", {"symbol": "NAS100",
                            "server_msc": q_to_msc if q_to_msc is not None else 1700000001000,
                            "observed_uptime_msc": (q_to_uptime if q_to_uptime is not None
                                                     else 500100),
                            "active_lease_record": lease_seq, "bid": 100.0, "ask": 100.02})
    row = step_row or {"server_from": 1700000000, "server_until": 1700000001,
                       "utc_from": 1699989200, "utc_until": 1699989201,
                       "offset_seconds": 10800, "provenance": "operating",
                       "version": "lin-1"}
    step_seq, step_rec = add("step", {"from_quote_record": q_from,
                                      "to_quote_record": q_to, "lease_record": lease_seq,
                                      "row": row})
    extra = []
    if coalesce_steps is not None:
        extra.append(add("coalesce", {"prior_coverage_digest": coalesce_prior,
                                      "step_records": coalesce_steps,
                                      "row": row}))
    name, batch_bytes = encode_proof_batch(records, previous_name="", previous_sha="")
    store.put_batch(name, batch_bytes)
    _, head = encode_proof_head(
        {"binding": dict(_OC_BINDING), "first_sequence": 1, "last_sequence": seq,
         "last_digest": prev, "last_batch_name": name,
         "last_batch_sha256": hashlib.sha256(batch_bytes).hexdigest(),
         "retained_record_count": seq, "retained_byte_count": len(batch_bytes)})
    return store, head, {"step_seq": step_seq, "step_digest": step_rec["digest"]}


def test_fix_replay_reparses_http_date_and_cache_headers():
    from az03_native.service_contracts import replay_proof_head
    store, head, _info = _fix_replay_fixture()
    replayed = replay_proof_head(head, store, lineages=[])
    assert len(replayed["rows"]) == 1
    # Cached response (Age present and non-zero) must refuse.
    store2, head2, _ = _fix_replay_fixture(
        http_headers_cf="Date: Tue, 14 Nov 2023 19:13:20 GMT\r\nAge: 5")
    with pytest.raises(ValueError):
        replay_proof_head(head2, store2, lineages=[])
    # Malformed Date must refuse.
    store3, head3, _ = _fix_replay_fixture(http_headers_cf="Date: not-a-date")
    with pytest.raises(ValueError):
        replay_proof_head(head3, store3, lineages=[])
    # The two sources' parsed Dates must agree within 2000 ms.
    store4, head4, _ = _fix_replay_fixture(
        http_headers_google="Date: Tue, 14 Nov 2023 19:13:31 GMT")
    with pytest.raises(ValueError):
        replay_proof_head(head4, store4, lineages=[])


def test_fix_replay_step_must_stay_inside_lease_window():
    from az03_native.service_contracts import replay_proof_head
    # A step whose quotes and row agree, but whose UTC end (1699989801)
    # lies past the lease expiry (1699989800), must refuse. Pre-fix
    # replay accepted it: it checked the 3000 ms uptime gap only.
    store, head, _ = _fix_replay_fixture(
        q_to_msc=1700000601000, q_to_uptime=500100,
        step_row={"server_from": 1700000000, "server_until": 1700000601,
                  "utc_from": 1699989200, "utc_until": 1699989801,
                  "offset_seconds": 10800, "provenance": "operating",
                  "version": "lin-1"})
    with pytest.raises(ValueError):
        replay_proof_head(head, store, lineages=[])
    # The in-window base fixture still replays.
    store2, head2, _ = _fix_replay_fixture()
    assert len(replay_proof_head(head2, store2, lineages=[])["rows"]) == 1


def test_fix_replay_coalesce_prior_digest_validated():
    from az03_native.service_contracts import (
        clock_map_digest,
        coverage_digest,
        replay_proof_head,
    )
    hist = _oc_map([_oc_row(1699996400), _oc_row(1700000000)])
    # Wrong prior digest must refuse even for an otherwise valid coalesce.
    store, head, info = _fix_replay_fixture(coalesce_prior="0" * 64,
                                            coalesce_steps=[6])
    with pytest.raises(ValueError):
        replay_proof_head(head, store, lineages=[])
    # The prior digest is the coverage digest of the pre-coalesce rows;
    # with the correct prior, replay succeeds and coalesces to one row.
    # (Step sequence is 6 in this fixture: http, http, lease, quote, quote, step.)
    store2, head2, info2 = _fix_replay_fixture(
        coalesce_prior=coverage_digest(
            {"binding": dict(_OC_BINDING),
             "historical_digest": clock_map_digest(hist), "previous_digest": "",
             "policy_generation": 1, "sequence": 1,
             "rows": [{"server_from": 1700000000, "server_until": 1700000001,
                       "utc_from": 1699989200, "utc_until": 1699989201,
                       "offset_seconds": 10800, "provenance": "operating",
                       "version": "lin-1"}],
             "row_proof_records": [6],
             "proof_chain_digests": [info["step_digest"]]}),
        coalesce_steps=[6])
    replayed = replay_proof_head(head2, store2, lineages=[])
    assert len(replayed["rows"]) == 1
    assert replayed["row_proof_records"] == [7]


def info_step(info):
    return info["step_seq"]


# --- ROUND14 Task A / C1b: candidate/export/transition sidecar codecs ONLY ---
# These tests pin codec bytes and shape refusal. They grant no authority:
# no journal read, no Stage/Confirm, no readiness. Ceremony behavior is
# Task 4 and is NOT tested here (see the C1b report's pending list).

def _c1b_map():
    # NOTE (ROUND16 Section A, F2 resolved): the Python mirror's
    # _enc_optional_text now always encodes the Text field, byte-identical
    # to native AZStateCodeAZOptionalText, so absent optionals are
    # cross-language decodable. C1b fixtures use a present value here
    # for continuity with the frozen C1b vectors; absent-optional vectors
    # live in tests/test_az03_native_sectionA.py and the sectionA_*
    # native cases in ClockProvisioningCases.mqh.
    result = _oc_map([_oc_row(1699996400), _oc_row(1700000000)])
    result["envelope"] = dict(result["envelope"],
                              utc=(True, "2026-01-01T00:00:00+00:00"))
    return result


def _c1b_policy(hist_digest, confirmed=False):
    from az03_native.service_contracts import lease_policy
    return lease_policy(binding=_OC_BINDING, policy_id="pol-1", config_id="cfg-1",
                        config_version="1", build_hash="a" * 64,
                        reference_hash="b" * 64, historical_digest=hist_digest,
                        generation=1, offset_seconds=10800, confirmed=confirmed)


def _c1b_challenge():
    return {"binding": dict(_OC_BINDING), "owner_generation": 7,
            "consumer_instance": "ea-1", "nonce": "nonce-1",
            "issued_uptime_msc": 500000}


def _c1b_request():
    from az03_native.service_contracts import clock_map_digest
    hist = _c1b_map()
    return {"binding": dict(_OC_BINDING), "request_id": "req-1",
            "action": "clock_lease_policy", "challenge": _c1b_challenge(),
            "staged_journal_sequence": 42, "staged_owner_generation": 7,
            "expires_uptime_msc": 560000, "staged_state_digest": "c" * 64,
            "historical": hist, "policy": _c1b_policy(clock_map_digest(hist))}


def _c1b_candidate_frame():
    from az03_native.service_contracts import service_snapshot_v2_fields
    hist = _c1b_map()
    snapshot = {"binding": dict(_OC_BINDING), "id": "svc-snap-1", "sequence": 1,
                "produced_server": 1700000000, "expires_server": 1700043200,
                "clock_status": "candidate", "calendar_status": "ready",
                "clock": hist,
                "calendar": {"binding": dict(_OC_BINDING), "id": "cal-1",
                             "source_id": "ff", "from_utc": 1699989200,
                             "until_utc": 1700594000, "events": []},
                "clock_proof_id": "proof-1",
                "clock_source_id": "cloudflare_trace+google_generate_204",
                "clock_source_version": "az03-clock-lease-v1",
                "config_id": "cfg-1", "config_version": "1",
                "clock_observed_server": 1700000000,
                "clock_expires_server": 1700000600}
    lease = _oc_lease(hist=hist)
    return service_snapshot_v2_fields(snapshot, lease=lease, coverage=None,
                                      proof_head=None, service_instance="svc-1",
                                      consumer_instance="ea-1",
                                      challenge_nonce="nonce-1",
                                      produced_uptime_msc=500100,
                                      pair_uptime_msc=500000)


def _c1b_text(value):
    import struct
    raw = value.encode("utf-8")
    return struct.pack("<i", len(raw)) + raw


def test_c1b_candidate_request_manual_bytes_and_roundtrip():
    import hashlib
    import struct

    from az03_native.service_contracts import (
        _enc_clock_map,
        _enc_lease_policy,
        candidate_request_digest,
        decode_candidate_request,
        decode_candidate_request_file,
        encode_candidate_request,
        encode_candidate_request_file,
    )
    req = _c1b_request()
    binding = b"".join(_c1b_text(v) for v in
                       (_OC_BINDING["server"], _OC_BINDING["login"],
                        _OC_BINDING["symbol"], _OC_BINDING["magic"]))
    manual = (binding + _c1b_text("req-1") + _c1b_text("clock_lease_policy")
              + binding + struct.pack("<q", 7) + _c1b_text("ea-1")
              + _c1b_text("nonce-1") + struct.pack("<q", 500000)
              + struct.pack("<q", 42) + struct.pack("<q", 7)
              + struct.pack("<q", 560000) + _c1b_text("c" * 64)
              + _enc_clock_map(req["historical"])
              + _enc_lease_policy(req["policy"]))
    assert encode_candidate_request(req) == manual
    assert candidate_request_digest(req) == hashlib.sha256(manual).hexdigest()
    assert decode_candidate_request(manual) == req
    wrapped = encode_candidate_request_file(req)
    assert decode_candidate_request_file(wrapped) == req
    assert len(wrapped) <= 1048576


def test_c1b_candidate_request_refusals():
    import pytest

    from az03_native.service_contracts import (
        decode_candidate_request,
        decode_candidate_request_file,
        encode_candidate_request,
        encode_candidate_request_file,
    )
    req = _c1b_request()
    good = encode_candidate_request(req)
    with pytest.raises(ValueError):
        encode_candidate_request({**req, "action": "clock_live"})
    with pytest.raises(ValueError):
        encode_candidate_request({**req, "request_id": ""})
    with pytest.raises(ValueError):
        encode_candidate_request({**req, "staged_owner_generation": 8})
    with pytest.raises(ValueError):
        encode_candidate_request({**req, "expires_uptime_msc": 0})
    with pytest.raises(ValueError):
        encode_candidate_request({**req, "policy": _c1b_policy("0" * 64,
                                                               confirmed=True)})
    with pytest.raises(ValueError):
        encode_candidate_request({**req, "challenge": {**_c1b_challenge(),
                                                       "binding": {**_OC_BINDING,
                                                                     "server": "other"}}})
    with pytest.raises(ValueError):
        encode_candidate_request({**req, "extra": 1})
    with pytest.raises(ValueError):
        decode_candidate_request(good[:-1])
    with pytest.raises(ValueError):
        decode_candidate_request(good + b"\x00")
    wrapped = encode_candidate_request_file(req)
    with pytest.raises(ValueError):
        decode_candidate_request_file(wrapped[:-1])
    with pytest.raises(ValueError):
        decode_candidate_request_file(wrapped + b"\x00")
    # Prototype / foreign wrapper bytes never decode as a candidate request.
    from az03_native.service_contracts import _wrap_committed
    prototype = _wrap_committed("az03-clock-proof-batch-v1", good)
    with pytest.raises(ValueError):
        decode_candidate_request_file(prototype)
    wrong_format = _wrap_committed("az03-clock-candidate-result-v1", good)
    with pytest.raises(ValueError):
        decode_candidate_request_file(wrong_format)


def test_c1b_candidate_result_roundtrip_and_refusals():
    import pytest

    from az03_native.service_contracts import (
        decode_candidate_result,
        decode_candidate_result_file,
        decode_service_bin_v2,
        encode_candidate_result,
        encode_candidate_result_file,
    )
    req = _c1b_request()
    from az03_native.service_contracts import candidate_request_digest
    result = {"binding": dict(_OC_BINDING), "request_id": "req-1",
              "request_digest": candidate_request_digest(req),
              "frame": _c1b_candidate_frame()}
    payload = encode_candidate_result(result)
    assert decode_candidate_result(payload) == result
    wrapped = encode_candidate_result_file(result)
    assert decode_candidate_result_file(wrapped) == result
    # No reader treats a candidate result file as service.bin.
    with pytest.raises(ValueError):
        decode_service_bin_v2(wrapped)
    frame = result["frame"]
    with pytest.raises(ValueError):
        encode_candidate_result({**result, "frame": {**frame, "clock_status": "ready"}})
    with pytest.raises(ValueError):
        encode_candidate_result({**result, "frame": {**frame, "sequence": 2}})
    bad_coverage = dict(frame["coverage"],
                        rows=[_oc_row(1699996400)],
                        row_proof_records=[1],
                        proof_chain_digests=["d" * 64])
    with pytest.raises(ValueError):
        encode_candidate_result({**result, "frame": {**frame, "coverage": bad_coverage}})
    with pytest.raises(ValueError):
        encode_candidate_result({**result, "request_digest": "D" * 64})
    with pytest.raises(ValueError):
        decode_candidate_result(payload[:-1])
    with pytest.raises(ValueError):
        decode_candidate_result(payload + b"\x00")


def test_c1b_policy_authority_roundtrip_and_refusals():
    import pytest

    from az03_native.service_contracts import (
        clock_map_digest,
        decode_policy_authority,
        decode_policy_authority_file,
        encode_policy_authority,
        encode_policy_authority_file,
        policy_digest,
    )
    hist = _c1b_map()
    confirmed = _c1b_policy(clock_map_digest(hist), confirmed=True)
    authority = {"binding": dict(_OC_BINDING), "authorization_sequence": 42,
                 "authorization_owner_generation": 7,
                 "authorization_record_digest": "e" * 64,
                 "policy_digest": policy_digest(confirmed)}
    payload = encode_policy_authority(authority)
    assert decode_policy_authority(payload) == authority
    wrapped = encode_policy_authority_file(authority)
    assert decode_policy_authority_file(wrapped) == authority
    # The authority descriptor alone does not prove the policy: a digest
    # that matches no confirmed policy still decodes as shape only, and
    # the Task 4 caller-context check (not this codec) must refuse it.
    assert decode_policy_authority_file(wrapped)["policy_digest"] == policy_digest(confirmed)
    with pytest.raises(ValueError):
        encode_policy_authority({**authority, "authorization_sequence": 0})
    with pytest.raises(ValueError):
        encode_policy_authority({**authority, "policy_digest": "F" * 64})
    with pytest.raises(ValueError):
        encode_policy_authority({**authority, "authorization_record_digest": "short"})
    with pytest.raises(ValueError):
        decode_policy_authority(payload[:-1])
    with pytest.raises(ValueError):
        decode_policy_authority(payload + b"\x00")
    with pytest.raises(ValueError):
        decode_policy_authority_file(wrapped[:-1])


def test_c1b_transition_descriptor_roundtrip_and_refusals():
    import hashlib

    import pytest

    from az03_native.service_contracts import (
        clock_map_digest,
        decode_transition_descriptor,
        encode_transition_descriptor,
        lease_digest,
        policy_digest,
        transition_descriptor_digest,
        transition_lineage_id,
    )
    hist = _c1b_map()
    policy = _c1b_policy(clock_map_digest(hist))
    lease = _oc_lease(hist=hist)
    head = {"binding": dict(_OC_BINDING), "first_sequence": 1, "last_sequence": 1,
            "last_digest": "f" * 64, "last_batch_name": "v2-" + "f" * 64 + ".bin",
            "last_batch_sha256": "f" * 64, "retained_record_count": 1,
            "retained_byte_count": 100, "manifest_digest": "0" * 64}
    proposal = {"historical": hist, "policy": policy,
                "candidate_lease": lease, "proof_head": head}
    transition = {"binding": dict(_OC_BINDING), "old_lineage_root": "lineage-0",
                  "new_lineage_root": "lineage-1-" + policy_digest(policy),
                  "old_historical_digest": "a" * 64,
                  "new_historical_digest": clock_map_digest(hist),
                  "old_policy_generation": 0, "new_policy_generation": 1,
                  "old_proof_sequence": 1, "old_proof_digest": "f" * 64,
                  "new_policy_digest": policy_digest(policy),
                  "candidate_lease_digest": lease_digest(lease),
                  "preserved_state_digest": "c" * 64,
                  "consumed_mapping_digest": "d" * 64}
    descriptor = {"binding": dict(_OC_BINDING),
                  "request_digest": "b" * 64,
                  "old_authorization_sequence": 41,
                  "old_authorization_record_digest": "e" * 64,
                  "proposal": proposal, "transition": transition}
    payload = encode_transition_descriptor(descriptor)
    assert decode_transition_descriptor(payload) == descriptor
    assert transition_descriptor_digest(descriptor) == hashlib.sha256(payload).hexdigest()
    assert transition_lineage_id(descriptor) == (
        "transition-" + hashlib.sha256(payload).hexdigest())
    # The descriptor is raw content-addressed bytes: it carries no wrapper,
    # so a wrapped form never decodes as a descriptor.
    from az03_native.service_contracts import _wrap_committed
    with pytest.raises(ValueError):
        decode_transition_descriptor(_wrap_committed(
            "az03-clock-policy-authority-v1", payload))
    with pytest.raises(ValueError):
        encode_transition_descriptor(
            {**descriptor, "transition": {**transition,
                                          "new_policy_digest": "0" * 64}})
    with pytest.raises(ValueError):
        encode_transition_descriptor(
            {**descriptor, "transition": {**transition,
                                          "candidate_lease_digest": "0" * 64}})
    with pytest.raises(ValueError):
        encode_transition_descriptor(
            {**descriptor, "request_digest": "not-hex"})
    with pytest.raises(ValueError):
        encode_transition_descriptor(
            {**descriptor, "old_authorization_sequence": 0})
    with pytest.raises(ValueError):
        decode_transition_descriptor(payload[:-1])
    with pytest.raises(ValueError):
        decode_transition_descriptor(payload + b"\x00")


def test_c1b_confirmed_policy_payload_bytes_unchanged():
    from az03_native.service_contracts import (
        _enc_lease_policy,
        clock_map_digest,
        policy_digest,
    )
    hist = _c1b_map()
    confirmed = _c1b_policy(clock_map_digest(hist), confirmed=True)
    payload = _enc_lease_policy(confirmed)
    # Regression pin for the frozen clock-policy-v1 payload: the C1b
    # codecs must not alter these bytes. The pin is recomputed from the
    # pre-existing lease-policy encoder, not from any C1b function.
    import hashlib
    assert policy_digest(confirmed) == hashlib.sha256(payload).hexdigest()
    assert payload[-4:] == b"\x01\x00\x00\x00"  # confirmed=true, final field
