"""S3 source-consistency / mirror checks for the native services runtime.

These Python checks are NOT native proof: the real evidence is the
Windows MetaEditor services suite (see mt5/Tests/AZ03/suites.json).
These Python checks do not execute native MQL5. What these tests prove
is that the Python mirrors in az03_native/service_contracts.py match the
frozen native contracts (field order, wrapper, timers, fair cycle) and
that the native sources contain the S3 runtime (not scaffolds).
"""

import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path

import pytest

from az03_native.service_contracts import (
    CLOCK_SOURCE_ID,
    CLOCK_SOURCE_VERSION,
    CalendarError,
    checkpoint_load,
    checkpoint_save,
    decode_service_bin,
    decode_service_snapshot,
    encode_service_bin,
    encode_service_snapshot,
    parse_calendar,
    select_action,
    validate_clock,
    validate_clock_against_map,
)
from az03_native.telemetry import read_service_status

ROOT = Path(__file__).parents[1]
T0 = 1767672000  # server epoch, 2026-01-06T04:00:00Z
UTC0 = 1767661200  # UTC epoch (server minus the 10800 provisioned offset)
MONDAY = 1767571200  # 2026-01-05T00:00:00Z
WEEK_END = 1768176000


def read_mqh(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8-sig")


def calendar_row(**over):
    row = {"title": "CPI", "country": "USD", "date": "2026-01-06T08:30:00+07:00",
           "impact": "High", "forecast": "", "previous": ""}
    row.update(over)
    return row


def clock_pair(**over):
    base = {"server_epoch": T0, "reference_utc": UTC0, "duration_msc": 100, "cached": False}
    first = {**base, "source": "cloudflare_trace"}
    second = {**base, "source": "google_generate_204", "server_epoch": T0 + 1}
    first.update(over.get("first", {}))
    second.update(over.get("second", {}))
    return [first, second]


def good_map(offset=10800):
    row = {"server_from": T0 - 86400, "server_until": T0 + 259200,
           "utc_from": T0 - 86400 - offset, "utc_until": T0 + 259200 - offset,
           "offset_seconds": offset, "provenance": "fixture", "version": "az03-clock-v1"}
    return {"id": "fixture-clock-map", "map_version": "az03-clock-v1",
            "offset_seconds": offset, "verified": True,
            "evidence_id": "fixture-clock-evidence", "rows": [row]}


def snapshot_dict(**over):
    binding = {"server": "delivery-fixture", "login": "1", "symbol": "NAS100", "magic": "9814"}
    clock_map = {"envelope": {"version": "az03-native-v1", "kind": "clock_map",
                              "time_basis": "broker", "binding": binding, "utc": (False, "")},
                 "id": "fixture-clock-map", "server_from": T0 - 86400,
                 "server_until": T0 + 259200, "offset_seconds": 10800, "verified": True,
                 "evidence_id": (True, "fixture-clock-evidence"),
                 "map_version": "az03-clock-v1",
                 "rows": [{"server_from": T0 - 86400, "server_until": T0 + 259200,
                           "utc_from": T0 - 86400 - 10800, "utc_until": T0 + 259200 - 10800,
                           "offset_seconds": 10800, "provenance": "fixture",
                           "version": "az03-clock-v1"}],
                 "ny_rows": []}
    snap = {"binding": binding, "id": "az03-service-v1", "sequence": 2,
            "produced_server": T0 + 2, "expires_server": T0 + 2 + 43200,
            "clock_status": "ready", "calendar_status": "ready", "clock": clock_map,
            "calendar": {"binding": binding, "id": "ff-week-2026-01-05",
                         "source_id": "https://nfs.faireconomy.media/ff_calendar_thisweek.json",
                         "from_utc": MONDAY, "until_utc": WEEK_END,
                         "events": [{"id": "ff-usd-high-1767663000-0", "currency": "USD",
                                     "from_utc": 1767662880, "until_utc": 1767663120}]},
            "clock_proof_id": "az03-clock-1767672001-fixture-clock-map",
            "clock_source_id": CLOCK_SOURCE_ID, "clock_source_version": CLOCK_SOURCE_VERSION,
            "config_id": "cfg-v1", "config_version": "1",
            "clock_observed_server": T0 + 1, "clock_expires_server": T0 + 601}
    snap.update(over)
    return snap


def test_calendar_mirror_valid_week_and_usd_high_window():
    parsed = parse_calendar(json.dumps([calendar_row(),
                                        calendar_row(country="USD", impact="Low"),
                                        calendar_row(country="EUR", impact="Medium",
                                                     date="2026-01-07T09:00:00+07:00")]),
                            UTC0)
    assert parsed["verified"] is True
    assert parsed["week_id"] == "ff-week-2026-01-05"
    assert (parsed["from_utc"], parsed["until_utc"]) == (MONDAY, WEEK_END)
    assert parsed["event_count"] == 1
    assert parsed["events"] == [{"id": "ff-usd-high-1767663000-0", "currency": "USD",
                                 "from_utc": 1767662880, "until_utc": 1767663120}]


def test_calendar_mirror_refusals_and_empty_distinction():
    with pytest.raises(CalendarError) as exc:
        parse_calendar(json.dumps([calendar_row(date="2026-01-06T08:30:00")]), UTC0)
    assert exc.value.code == "service_calendar_timezone"
    with pytest.raises(CalendarError) as exc:
        parse_calendar(json.dumps([calendar_row(date="2025-12-30T08:30:00+07:00")]), UTC0)
    assert exc.value.code == "service_calendar_coverage" and exc.value.status == "failed"
    with pytest.raises(CalendarError) as exc:
        parse_calendar("[]", UTC0)
    assert exc.value.code == "service_calendar_coverage" and exc.value.status == "empty"
    with pytest.raises(CalendarError) as exc:
        parse_calendar(json.dumps([calendar_row(impact="Extreme")]), UTC0)
    assert exc.value.code == "service_calendar_impact"
    with pytest.raises(CalendarError) as exc:
        parse_calendar(json.dumps([calendar_row(country="US")]), UTC0)
    assert exc.value.code == "service_calendar_currency"
    with pytest.raises(CalendarError):
        parse_calendar(json.dumps([calendar_row()]), UTC0, status=500)
    # USD High rows up to 120 s outside the week are skipped, not clamped
    # into truncated in-week windows (I2; native Calendar.mqh same rule).
    parsed = parse_calendar(json.dumps([
        calendar_row(country="EUR", impact="Medium", date="2026-01-07T09:00:00+07:00"),
        calendar_row(date="2026-01-05T06:59:00+07:00"),
        calendar_row(date="2026-01-12T07:01:00+07:00")]), UTC0)
    assert parsed["verified"] is True and parsed["events"] == []
    # Non-ASCII uppercase currency and non-ASCII decimal digits are
    # refused (M3; native requires exactly A-Z and AZDigits ASCII 0-9).
    with pytest.raises(CalendarError) as exc:
        parse_calendar(json.dumps([calendar_row(country="USÉ")]), UTC0)
    assert exc.value.code == "service_calendar_currency"
    with pytest.raises(CalendarError) as exc:
        parse_calendar(json.dumps([calendar_row(date="２０２６-01-06T08:30:00+07:00")]), UTC0)
    assert exc.value.code == "service_calendar_timezone"
    # Verified week with no USD High row is a valid empty exclusion list.
    parsed = parse_calendar(json.dumps([calendar_row(country="EUR", impact="Medium",
                                                     date="2026-01-07T09:00:00+07:00")]), UTC0)
    assert parsed["verified"] is True and parsed["events"] == []


def test_clock_mirror_two_sources_map_and_expiry():
    evidence = validate_clock_against_map(clock_pair(), good_map())
    assert evidence["verified"] is True
    assert evidence["observed_server"] == T0 + 1
    assert evidence["expires_server"] == T0 + 601
    assert evidence["proof_id"] == "az03-clock-1767672001-fixture-clock-map"
    assert evidence["source_id"] == CLOCK_SOURCE_ID
    assert evidence["source_version"] == CLOCK_SOURCE_VERSION
    with pytest.raises(ValueError):
        validate_clock_against_map(clock_pair(), good_map(offset=7200))
    with pytest.raises(ValueError):
        validate_clock(clock_pair(first={"cached": True}))
    with pytest.raises(ValueError):
        validate_clock(clock_pair(first={"duration_msc": 3001}))
    with pytest.raises(ValueError):
        validate_clock(clock_pair()[:1])
    with pytest.raises(ValueError):
        validate_clock(clock_pair(second={"reference_utc": UTC0 + 10}))
    # AZMapTime validity (M2): unverified map, missing evidence id,
    # ambiguous covering rows, and an inconsistent row interval all fail.
    bad = good_map()
    bad["verified"] = False
    with pytest.raises(ValueError):
        validate_clock_against_map(clock_pair(), bad)
    bad = good_map()
    bad["evidence_id"] = ""
    with pytest.raises(ValueError):
        validate_clock_against_map(clock_pair(), bad)
    bad = good_map()
    bad["rows"] = [bad["rows"][0], dict(bad["rows"][0])]
    with pytest.raises(ValueError):
        validate_clock_against_map(clock_pair(), bad)
    bad = good_map()
    bad["rows"][0]["utc_until"] = bad["rows"][0]["utc_from"]
    with pytest.raises(ValueError):
        validate_clock_against_map(clock_pair(), bad)


def test_service_bin_mirror_field_order_matches_native_source():
    source = read_mqh("mt5/Include/AZ03/ServiceInputs.mqh")
    fragments = [
        "AZStateCodeAZBinding(io,s.binding)", "io.Text(s.id)", "io.Long(s.sequence)",
        "io.Long(s.produced_server)", "io.Long(s.expires_server)", "io.Text(s.clock_status)",
        "io.Text(s.calendar_status)", "AZStateCodeAZClockMap(io,s.clock)",
        "AZStateCodeAZBinding(io,s.calendar.binding)", "io.Text(s.calendar.id)",
        "io.Text(s.calendar.source_id)", "io.Long(s.calendar.from_utc)",
        "io.Long(s.calendar.until_utc)", "s.calendar.events", "io.Text(s.clock_proof_id)",
        "io.Text(s.clock_source_id)", "io.Text(s.clock_source_version)", "io.Text(s.config_id)",
        "io.Text(s.config_version)", "io.Long(s.clock_observed_server)",
        "io.Long(s.clock_expires_server)",
    ]
    positions = [source.index(fragment) for fragment in fragments]
    assert positions == sorted(positions), "ServiceInputs.mqh field order changed"
    snap = snapshot_dict()
    assert decode_service_snapshot(encode_service_snapshot(snap)) == snap
    encoded = encode_service_bin(snap)
    assert decode_service_bin(encoded) == snap
    tampered = bytearray(encoded)
    tampered[-5] ^= 0x01
    with pytest.raises(ValueError):
        decode_service_bin(bytes(tampered))


def test_checkpoint_mirror_preserves_sequence_and_rejects_tampering():
    # Full native 23-field checkpoint body (M1 exact field set + types).
    binding = {"server": "delivery-fixture", "login": "1", "symbol": "NAS100", "magic": "9814"}
    state = {"binding": binding,
             "sequence": 4, "digest": "a" * 64, "produced_server": T0 + 2,
             "expires_server": T0 + 2 + 43200, "config_id": "cfg-v2", "config_version": "2",
             "next_calendar_server": T0 + 7204, "next_clock_server": T0 + 301,
             "next_config_server": T0 + 300, "calendar_id": "ff-week-2026-01-05",
             "calendar_source_id": "https://nfs.faireconomy.media/ff_calendar_thisweek.json",
             "calendar_from_utc": MONDAY, "calendar_until_utc": WEEK_END,
             "calendar_verified_utc": UTC0, "calendar_server_at_fetch": T0 + 2,
             "calendar_status": "ready", "clock_status": "ready",
             "clock_proof_id": "az03-clock-1767672001-fixture-clock-map",
             "clock_observed_server": T0 + 1, "clock_expires_server": T0 + 601,
             "clock_map_digest": "b" * 64, "calendar_events": []}
    assert checkpoint_load(checkpoint_save(state)) == state
    envelope = json.loads(checkpoint_save(state))
    envelope["sha256"] = "0" * 64
    with pytest.raises(ValueError):
        checkpoint_load(json.dumps(envelope))
    # Exact field set and per-field types are enforced (M1).
    tampered = json.loads(checkpoint_save(state))
    body = json.loads(tampered["state_json"])
    body["extra_field"] = 1
    tampered["state_json"] = json.dumps(body, separators=(",", ":"))
    tampered["sha256"] = hashlib.sha256(tampered["state_json"].encode()).hexdigest()
    with pytest.raises(ValueError):
        checkpoint_load(json.dumps(tampered))
    tampered = json.loads(checkpoint_save(state))
    body = json.loads(tampered["state_json"])
    del body["digest"]
    tampered["state_json"] = json.dumps(body, separators=(",", ":"))
    tampered["sha256"] = hashlib.sha256(tampered["state_json"].encode()).hexdigest()
    with pytest.raises(ValueError):
        checkpoint_load(json.dumps(tampered))
    tampered = json.loads(checkpoint_save(state))
    body = json.loads(tampered["state_json"])
    body["sequence"] = "4"
    tampered["state_json"] = json.dumps(body, separators=(",", ":"))
    tampered["sha256"] = hashlib.sha256(tampered["state_json"].encode()).hexdigest()
    with pytest.raises(ValueError):
        checkpoint_load(json.dumps(tampered))
    tampered = json.loads(checkpoint_save(state))
    tampered["extra_envelope_key"] = 1
    with pytest.raises(ValueError):
        checkpoint_load(json.dumps(tampered))


def test_fair_selection_mirror_one_request_rotation_no_starvation():
    assert select_action(collecting=True, due_delivery=True, due_clock=True,
                         due_calendar=True, last_served="") == "clock"
    assert select_action(collecting=False, due_delivery=True, due_clock=True,
                         due_calendar=True, last_served="delivery") == "clock"
    assert select_action(collecting=False, due_delivery=True, due_clock=False,
                         due_calendar=True, last_served="clock") == "calendar"
    assert select_action(collecting=False, due_delivery=True, due_clock=False,
                         due_calendar=False, last_served="calendar") == "delivery"
    assert select_action(collecting=False, due_delivery=False, due_clock=False,
                         due_calendar=False, last_served="") == "idle"
    # Every due kind is served within one full cycle.
    served, last = [], ""
    for _ in range(3):
        action = select_action(collecting=False, due_delivery=True, due_clock=True,
                               due_calendar=True, last_served=last)
        served.append(action)
        last = action
    assert sorted(served) == ["calendar", "clock", "delivery"]


def test_native_s3_runtime_sources_and_suite_arithmetic():
    loop = read_mqh("mt5/Include/AZ03/Services/Loop.mqh")
    assert "S3 runtime integration pending" not in read_mqh("mt5/Services/AZ03Network.mq5")
    assert "service-bin" not in loop  # no placeholder wording survives
    for token in ('"delivery","clock","calendar"', "m_collecting", "service-state.json",
                  "service.status.json", "az03-service-v1", "az03-clockmap-v1",
                  "az03-services.config"):
        assert token in loop, token
    network = read_mqh("mt5/Services/AZ03Network.mq5")
    for forbidden in ("OrderSend", "OrderSendAsync", "CAZBroker", "CAZExecution"):
        assert forbidden not in network, forbidden
    assert "TimeCurrent" in network and "IsStopped" in network
    runtime = read_mqh("mt5/Tests/AZ03/ServiceRuntimeCases.mqh")
    assert runtime.count("AZAssert(") == 209
    suites = json.loads((ROOT / "mt5/Tests/AZ03/suites.json").read_text())
    # 145 base + 209 runtime (178 prior + 25 restart + 6 large-frame assertions; prior:
    # ROUND18/20 operating and candidate regressions).
    optional = read_mqh("mt5/Tests/AZ03/ServiceOptionalDeliveryCases.mqh")
    usability = read_mqh("mt5/Tests/AZ03/CandidateUsabilityCases.mqh")
    assert usability.count("AZAssert(") == 14
    assert "AZCandidateUsabilityCases();" in runtime
    assert suites["services"]["case_count"] == (
        145
        + runtime.count("AZAssert(")
        + optional.count("AZAssert(")
        + usability.count("AZAssert(")
    )
    assert suites["services"]["expected_failures"] == 0
    # Fix-round native behaviours must be present in the loop/calendar
    # sources: B1 publish-on-change is unchanged, B2 rebuild attaches
    # the loadable map and lets the digest arbitrate, I1 reloads
    # credentials in Step's config block, I2 skips out-of-week rows.
    assert "m_credentials.Reload(credential_error)" in loop
    assert "candidate.clock=m_map" in loop
    calendar = read_mqh("mt5/Include/AZ03/Services/Calendar.mqh")
    assert "event_utc<monday" in calendar and "event_utc>=week_end" in calendar


def test_optional_delivery_native_startup_wiring_and_explicit_callers():
    """Wiring guard only; the native optional-delivery cases prove behavior."""
    network = read_mqh("mt5/Services/AZ03Network.mq5")
    assert "input AZDeliveryMode InpDeliveryMode = AZ_DELIVERY_DISABLED;" in network
    assert "AZConfigureServiceDelivery(InpDeliveryMode," in network
    assert "g_loop.Configure(InpDeliveryMode," in network
    assert "g_credentials.Load(" not in network
    runtime = read_mqh("mt5/Tests/AZ03/ServiceRuntimeCases.mqh")
    operating, separator, legacy = runtime.partition("string AZServiceRuntimeCases()")
    assert separator, "legacy runtime entry point missing"
    _, separator, operating = operating.partition("void AZOperatingLoopCases()")
    assert separator, "operating loop entry point missing"
    # Check every caller in each group; an empty match or a non-explicit mode
    # must fail. Trailing Configure arguments may evolve independently.
    caller = r"\b(loop\d*)\.Configure\(([^,]+),"
    assert re.findall(caller, legacy) == [
        (name, "AZ_DELIVERY_TELEGRAM")
        for name in ("loop", "loop2", "loop3", "loop4", "loop5", "loop6", "loop7", "loop8", "loop9")
    ]
    assert re.findall(caller, operating) == [
        ("loop", "AZ_DELIVERY_DISABLED"), ("loop2", "AZ_DELIVERY_DISABLED"),
    ]
    # Operating clock coverage must stay independent of credentials, outbox
    # and Telegram. Verify all three dependencies are explicitly NULL.
    disabled = (
        r"\b(loop\d*)\.Configure\(AZ_DELIVERY_DISABLED,\s*"
        r"GetPointer\(fake\),\s*GetPointer\(fake\),\s*GetPointer\(fake\),\s*"
        r"NULL,\s*NULL,\s*NULL,"
    )
    assert re.findall(disabled, operating) == ["loop", "loop2"]
    assert len(re.findall(caller, runtime)) == 12


@pytest.mark.parametrize("mode", [None, "disabled", "telegram"])
def test_existing_status_consumer_accepts_compatible_delivery_metadata(tmp_path, mode):
    binding = snapshot_dict()["binding"]
    body = {"schema": 1, "producer_schema": "az03.service.status.v1",
            "sequence": 3, "binding": binding, "clock_status": "ready",
            "calendar_status": "ready", "outbox": "disabled"}
    if mode is not None:
        body["delivery_mode"] = mode
    raw = json.dumps(body).encode()
    (tmp_path / "service.status.json").write_bytes(raw)
    (tmp_path / "service.status.json.commit").write_text(json.dumps({
        "schema": 1, "sequence": 3, "sha256": hashlib.sha256(raw).hexdigest(),
    }))
    result = read_service_status(tmp_path, binding, datetime.now(UTC))
    assert result["valid"] and not result["stale"], result["errors"]
    assert result["data"] == body


def test_python_prototypes_aligned_or_retired_explicitly():
    contracts = (ROOT / "src/az03_native/service_contracts.py").read_text()
    assert "NATIVE IS AUTHORITATIVE" in contracts
    assert "RETIRED PROTOTYPE-ONLY" in contracts
    assert "Outbox" in contracts and "telegram_text" in contracts
    # The aligned mirrors must be the ones the S3 tests exercise.
    for name in ("parse_calendar", "validate_clock_against_map", "encode_service_bin",
                 "decode_service_bin", "checkpoint_save", "select_action"):
        assert f"def {name}" in contracts, name
