"""Real telemetry boundaries, independent of financial execution."""

import hashlib
import json
import os
from datetime import UTC, datetime, timedelta

import pytest
from test_az03_native_contracts import event as example_event
from test_az03_native_telemetry import BINDING, write_snapshot

from az03_native.monitor_service import NativeMonitorService
from az03_native.telemetry import read_events, read_snapshot


def commit_event(root, sequence, event, *, broken=False):
    event = {**example_event(), **event}
    outbox = root / "outbox"
    outbox.mkdir(exist_ok=True)
    text = json.dumps(event, ensure_ascii=False)
    wrapper = {"schema": 1, "sequence": sequence, "journal_sequence": sequence,
               "sha256": hashlib.sha256(text.encode()).hexdigest(), "event_json": text}
    raw = json.dumps(wrapper, ensure_ascii=False).encode()
    name = outbox / f"{sequence:020}.json"
    name.write_bytes(raw)
    marker = {"schema": 1, "sequence": sequence,
              "sha256": "bad" if broken else hashlib.sha256(raw).hexdigest()}
    name.with_suffix(".json.commit").write_text(json.dumps(marker))
    with (root / "events.jsonl").open("ab") as stream:
        stream.write(raw + b"\r\n")


def test_cold_monitor_does_not_renew_old_heartbeat(tmp_path):
    now = datetime.now(UTC)
    write_snapshot(tmp_path)
    old = (now - timedelta(hours=2)).timestamp()
    for name in ("snapshot.json", "snapshot.commit.json"):
        os.utime(tmp_path / name, (old, old))
    result = read_snapshot(tmp_path, BINDING, now)
    assert result["valid"] and result["stale"]
    assert result["age_seconds"] >= 7200


def test_repeated_unchanged_snapshot_keeps_original_receipt(tmp_path):
    now = datetime.now(UTC)
    write_snapshot(tmp_path)
    first = read_snapshot(tmp_path, BINDING, now)
    again = read_snapshot(tmp_path, BINDING, now + timedelta(seconds=15), first["data"])
    assert again["valid"] and again["stale"]
    assert again["data"]["_receipt_time"] == first["data"]["_receipt_time"]


def test_event_requires_both_native_commit_and_inner_checksum(tmp_path):
    event = {"id": "9007199254740993", "binding": BINDING, "reason": "operational"}
    commit_event(tmp_path, 1, event)
    commit_event(tmp_path, 2, {**event, "id": "bad"}, broken=True)
    (tmp_path / "events.uncertain-1.jsonl").write_text('{"id":"untrusted"}\n')
    result = read_events(tmp_path, binding=BINDING)
    assert [row["id"] for row in result["events"]] == [event["id"]]
    assert result["errors"]


def test_long_event_log_still_shows_recent_committed_events(tmp_path):
    for number in range(1, 5):
        event = {"id": str(number), "binding": BINDING, "reason": "x" * 300000}
        commit_event(tmp_path, number, event)
    result = read_events(tmp_path, binding=BINDING, limit=1)
    assert [row["id"] for row in result["events"]] == ["4"]
    assert result["truncated"]


def test_account_positions_are_never_reported_as_deals(tmp_path):
    write_snapshot(tmp_path, extra={"account_positions": [{"ticket": "77"}]})
    result = NativeMonitorService(tmp_path, BINDING).snapshot()
    assert result["deals"] == []


def test_snapshot_size_is_bounded_before_decode(tmp_path):
    (tmp_path / "snapshot.json").write_bytes(b" " * (1048576 + 1))
    (tmp_path / "snapshot.commit.json").write_text("{}")
    result = read_snapshot(tmp_path, BINDING, datetime.now(UTC))
    assert any("1 MiB" in error for error in result["errors"])


def test_symlink_telemetry_is_rejected(tmp_path):
    actual = tmp_path / "actual"
    actual.mkdir()
    write_snapshot(actual)
    link = tmp_path / "link"
    try:
        link.symlink_to(actual, target_is_directory=True)
    except OSError:
        pytest.skip("OS does not permit symlinks for current user")
    result = read_snapshot(link, BINDING, datetime.now(UTC))
    assert not result["valid"]
    assert any("reparse" in error for error in result["errors"])


@pytest.mark.parametrize("change", [{"binding": [1]}, {"deals": {}},
                                    {"positions": [{"ticket": 9007199254740992.0}]}])
def test_hostile_snapshot_shapes_return_invalid_without_crashing(tmp_path, change):
    write_snapshot(tmp_path, extra=change)
    assert not read_snapshot(tmp_path, BINDING, datetime.now(UTC))["valid"]


def test_malformed_commit_and_event_shapes_never_crash(tmp_path):
    write_snapshot(tmp_path)
    (tmp_path / "snapshot.commit.json").write_text("[]")
    assert not read_snapshot(tmp_path, BINDING, datetime.now(UTC))["valid"]
    (tmp_path / "events.jsonl").write_text("[]\n")
    assert read_events(tmp_path)["errors"]


def test_unknown_monitor_binding_refuses_even_matching_empty_snapshot(tmp_path):
    write_snapshot(tmp_path, binding={})
    assert not read_snapshot(tmp_path, {}, datetime.now(UTC))["valid"]


def test_native_history_151_deals_not_silently_capped_at_event_limit(tmp_path):
    for sequence in range(1, 152):
        commit_event(tmp_path, sequence, {
            "id": str(sequence), "binding": BINDING, "name": "fill", "server_msc": 100000,
            "ticket_basis": "position", "proof_basis": "native_deal", "deal_id": str(sequence),
            "order_id": str(sequence), "position_id": str(sequence), "reason": "DEAL_REASON_TP",
            "utc": datetime.now(UTC).isoformat(),
        })
    write_snapshot(tmp_path)
    result = NativeMonitorService(tmp_path, BINDING).snapshot()
    assert len(result["deals"]) == 151, result["errors"]
    assert len(result["events"]) == 150


def test_independent_service_status_is_checked_and_exposed(tmp_path):
    write_snapshot(tmp_path)
    body = {"schema": 1, "sequence": 1, "binding": BINDING,
            "notifications": {"sent": 3}, "clock_status": "ready"}
    raw = json.dumps(body).encode()
    (tmp_path / "service.status.json").write_bytes(raw)
    (tmp_path / "service.status.json.commit").write_text(json.dumps({
        "schema": 1, "sequence": 1, "sha256": hashlib.sha256(raw).hexdigest(),
    }))
    service = NativeMonitorService(tmp_path, BINDING)
    first = service.snapshot()
    assert first["services"]["valid"]
    assert first["services"]["data"]["notifications"]["sent"] == 3
    (tmp_path / "service.status.json").write_bytes(b"bad")
    assert not service.snapshot()["services"]["valid"]


def test_committed_event_payload_must_be_text_not_array(tmp_path):
    wrapper = {"schema": 1, "sequence": 1, "event_json": [], "sha256": "bad"}
    raw = json.dumps(wrapper).encode()
    outbox = tmp_path / "outbox"
    outbox.mkdir()
    path = outbox / "00000000000000000001.json"
    path.write_bytes(raw)
    path.with_suffix(".json.commit").write_text(json.dumps({
        "schema": 1, "sequence": 1, "sha256": hashlib.sha256(raw).hexdigest(),
    }))
    (tmp_path / "events.jsonl").write_bytes(raw + b"\r\n")
    assert read_events(tmp_path)["errors"]


def test_server_clock_shape_cannot_crash_deal_filter(tmp_path):
    write_snapshot(tmp_path, extra={"server_epoch": [1],
                                   "deals": [{"ticket": "1", "server_msc": 1}]})
    result = NativeMonitorService(tmp_path, BINDING).snapshot()
    assert not result["valid"]


@pytest.mark.parametrize("field", ["login", "magic"])
def test_binding_must_use_declared_numeric_identifiers(tmp_path, field):
    wrong = {**BINDING, field: "invalid"}
    write_snapshot(tmp_path, binding=wrong)
    assert not read_snapshot(tmp_path, wrong, datetime.now(UTC))["valid"]
