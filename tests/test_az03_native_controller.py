"""Task13 native lifecycle/publication contracts; no terminal or account access."""

import hashlib
import json
import os
import struct
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]


def read_literal_native_journal(path):
    """Independent stdlib decoder from the reviewed member inventory, not MQL codec."""
    inventory = json.loads((ROOT / "tests/fixtures/az03_native_full_state_fields.json").read_text())
    raw = Path(path).read_bytes()
    cursor = 0
    states = []
    while cursor < len(raw):
        tag, sequence, generation, size = struct.unpack_from("<qqqi", raw, cursor)
        assert tag == 0x415A30334A4E4C31 and sequence == len(states) + 1 and generation > 0
        digest = raw[cursor + 28 : cursor + 92].decode()
        payload = raw[cursor + 92 : cursor + 92 + size]
        assert len(payload) == size and hashlib.sha256(payload).hexdigest() == digest
        marker, committed = struct.unpack_from("<qq", raw, cursor + 92 + size)
        assert marker == 0x415A3033434F4D31 and committed == sequence
        offset = 0

        def number(kind, payload=payload):
            nonlocal offset
            fmt = {"bool": "<i", "int": "<i", "long": "<q", "double": "<d"}[kind]
            value = struct.unpack_from(fmt, payload, offset)[0]
            offset += struct.calcsize(fmt)
            return bool(value) if kind == "bool" else value

        def decode(kind, payload=payload):
            nonlocal offset
            if kind == "string":
                length = number("int")
                assert length >= -1
                if length == -1:
                    return None
                value = payload[offset : offset + length].decode()
                offset += length
                return value
            if not kind.startswith("AZ"):
                return number(kind)
            result = {}
            for child, name, count in inventory[kind]:
                if count is None:
                    result[name] = decode(child)
                else:
                    length = number("int") if count == "" else int(count)
                    assert 0 <= length <= len(payload)
                    result[name] = [decode(child) for _ in range(length)]
            return result

        state = decode("AZState")
        assert offset == len(payload)
        assert state["journal"]["sequence"] == sequence
        assert state["journal"]["owner_generation"] == generation
        states.append(state)
        cursor += size + 108
    return states


def test_service_status_requires_bound_versioned_clock_and_calendar_evidence():
    from az03_native.contracts import validate_record

    binding = {
        "server": "fixture",
        "login": "9007199254740993",
        "symbol": "NAS100",
        "magic": "9713",
    }
    record = {
        "version": "az03-native-v1",
        "kind": "service_snapshot",
        "schema": 1,
        "binding": binding,
        "id": "service-1",
        "sequence": 1,
        "produced_server": 1767672000,
        "expires_server": 1767672060,
        "clock_status": "absent",
        "calendar_status": "absent",
        "clock": None,
        "calendar": None,
    }
    assert validate_record(record, "service_snapshot") == record
    for field in ("binding", "sequence", "clock_status", "expires_server"):
        with pytest.raises(ValueError):
            validate_record({k: v for k, v in record.items() if k != field}, "service_snapshot")
    with pytest.raises(ValueError):
        validate_record({**record, "sequence": "1"}, "service_snapshot")


def test_snapshot_reader_rejects_half_write_checksum_and_sequence_mix():
    from az03_native.contracts import read_committed_snapshot

    payload = (
        b'{"schema":1,"sequence":7,"owner_generation":2,"publication_sequence":1,'
        b'"published_uptime_msc":100,"binding":{"login":"9007199254740993"}}'
    )
    marker = {"schema": 1, "sequence": 7, "owner_generation": 2,
              "publication_sequence": 1, "sha256": hashlib.sha256(payload).hexdigest()}
    assert read_committed_snapshot(payload, marker)["binding"]["login"] == "9007199254740993"
    for body, commit in (
        (payload[:-1], marker),
        (payload, {**marker, "sequence": 8}),
        (payload, {**marker, "sha256": "0" * 64}),
    ):
        with pytest.raises(ValueError):
            read_committed_snapshot(body, commit)


def test_ready_service_clock_requires_its_own_versioned_bound_acquisition_proof():
    from test_az03_native_execution import _wire_sample

    from az03_native.contracts import validate_record

    record = {
        **_wire_sample("service_snapshot"),
        "clock_status": "ready",
        "clock": _wire_sample("clock_map"),
        "clock_proof_id": "clock-proof-1",
        "clock_source_id": "cloudflare_trace+google_generate_204",
        "clock_source_version": "az03-clock-v1",
        "config_id": "config-1",
        "config_version": "v1",
        "clock_observed_server": 1767672000,
        "clock_expires_server": 1767672600,
    }
    assert validate_record(record, "service_snapshot") == record
    for field in ("clock_proof_id", "config_version", "clock_observed_server"):
        with pytest.raises(ValueError):
            validate_record(
                {key: value for key, value in record.items() if key != field}, "service_snapshot"
            )


def test_snapshot_publication_identity_is_distinct_from_execution_sequence():
    from az03_native.contracts import read_committed_snapshot

    body = {"schema": 1, "sequence": 7, "owner_generation": 3,
            "publication_sequence": 12, "published_uptime_msc": 12345}
    payload = json.dumps(body).encode()
    marker = {"schema": 1, "sequence": 7, "owner_generation": 3,
              "publication_sequence": 12, "sha256": hashlib.sha256(payload).hexdigest()}
    assert read_committed_snapshot(payload, marker) == body
    for field in ("owner_generation", "publication_sequence"):
        with pytest.raises(ValueError):
            read_committed_snapshot(payload, {**marker, field: marker[field] + 1})
        with pytest.raises(ValueError):
            read_committed_snapshot(payload, {k: v for k, v in marker.items() if k != field})
    for prior in (
        body,
        {**body, "owner_generation": 4},
        {**body, "publication_sequence": 13},
        {**body, "publication_sequence": 11, "sequence": 8},
        {**body, "publication_sequence": 11, "binding": {"symbol": "other"}},
        {**body, "publication_sequence": 11, "published_uptime_msc": 12346},
    ):
        with pytest.raises(ValueError):
            read_committed_snapshot(payload, marker, previous=prior)
    assert read_committed_snapshot(
        payload, marker, previous={**body, "publication_sequence": 11}
    ) == body
    assert read_committed_snapshot(
        payload, marker, previous={**body, "owner_generation": 2, "publication_sequence": 99}
    ) == body


def test_complete_controller_checkpoint_contract_includes_durable_service_floor():
    from az03_native.contracts import SCHEMA, _validate

    definitions = json.loads(SCHEMA.read_text())["$defs"]
    checkpoint = {"pending_m5": [], "pending_h1": [], "startup_server": 100,
                  "last_strategy_close": 0, "service_sequence": 4,
                  "service_digest": "a" * 64, "service_config_id": "config",
                  "service_config_version": "v1"}
    _validate(checkpoint, definitions["controller_checkpoint"], definitions, "checkpoint")
    for field in (
        "service_sequence", "service_digest", "service_config_id", "service_config_version"
    ):
        with pytest.raises(ValueError):
            _validate({k: v for k, v in checkpoint.items() if k != field},
                      definitions["controller_checkpoint"], definitions, "checkpoint")


def test_entry_result_wire_retains_ambiguous_native_receipt():
    from test_az03_native_execution import _wire_sample

    from az03_native.contracts import validate_record

    record = {
        **_wire_sample("intent"),
        "result_seen": True,
        "send_returned": False,
        "result_retcode": 10012,
        "result_comment": "timeout after possible acceptance",
        "result_deal_id": "9007199254740993",
        "result_request_id": "456",
    }
    assert validate_record(record, "intent") == record
    for field in ("result_retcode", "result_deal_id", "send_returned"):
        with pytest.raises(ValueError):
            validate_record({k: v for k, v in record.items() if k != field}, "intent")


def test_operational_and_sltp_observation_events_cannot_claim_native_deals():
    from test_az03_native_contracts import event

    from az03_native.contracts import validate_record

    operational = {
        **event(),
        "utc": None,
        "time_basis": "broker",
        "ticket": None,
        "name": "waiting",
        "proof_basis": "operational",
        "reason": "clock missing",
        "server_msc": 1767672000000,
    }
    assert validate_record(operational, "event") == operational
    observation = {
        **event(),
        "proof_basis": "native_sltp_observed",
        "name": "BE_confirmed",
        "position_id": "3001",
        "ticket_basis": "position",
        "reason": "exact_native_sltp_observed",
        "server_msc": 1767672000000,
    }
    assert validate_record(observation, "event") == observation
    for changed in (
        {**operational, "utc": event()["utc"]},
        {**operational, "proof_basis": "native_deal"},
        {**observation, "proof_basis": "native_deal"},
        {**event(), "proof_basis": "native_deal"},
        {**observation, "deal_id": "4001"},
        {**observation, "ticket_basis": "order"},
        {**observation, "order_id": "not-native"},
        {**observation, "proof_basis": "operational", "order_id": "4001", "deal_id": "5001"},
    ):
        with pytest.raises(ValueError):
            validate_record(changed, "event")


def assert_literal_controller_evidence(evidence):
    """Check retained native disk bytes without the production codec or reader."""
    from az03_native.contracts import SCHEMA, _validate, validate_record

    definitions = json.loads(SCHEMA.read_text())["$defs"]

    cases = json.loads(Path(evidence["artifacts"]["summary"]["path"]).read_text())["cases"]
    assert cases["startup_backfill"]["send_count"] == 0
    assert cases["daily_baseline_missing"]["entry_allowed"] is False
    assert cases["daily_baseline_missing"]["eligible_be_allowed"] is True
    assert cases["service_absent"]["ea_http_calls"] == 0
    assert cases["transactional_outbox"]["passed"] is True
    journals = {}
    for artifact in evidence["execution_artifacts"].values():
        path = Path(artifact["path"])
        if path.name != "journal.bin":
            continue
        states = read_literal_native_journal(path)
        state = states[-1]
        if not state["controller"]["pending_m5"] and not state["controller"]["pending_h1"]:
            _validate(state["controller"], definitions["controller_checkpoint"],
                      definitions, "checkpoint")
        journals[state["envelope"]["binding"]["magic"]] = states
        events = {}
        prior_controller = None
        for saved in states:
            checkpoint = saved["controller"]
            scope = checkpoint["service_config_id"], checkpoint["service_config_version"]
            if prior_controller and scope == prior_controller[0]:
                assert checkpoint["service_sequence"] >= prior_controller[1]
                if checkpoint["service_sequence"] == prior_controller[1] > 0:
                    assert checkpoint["service_digest"] == prior_controller[2]
            if checkpoint["service_sequence"]:
                assert len(checkpoint["service_digest"]) == 64
                assert scope == (
                    saved["controls"]["configuration"]["id"],
                    saved["controls"]["configuration"]["version"],
                )
            prior_controller = scope, checkpoint["service_sequence"], checkpoint["service_digest"]
            assert (
                len(saved["pending_events"])
                == saved["event_sequence"] - saved["published_sequence"]
            )
            for record in saved["pending_events"]:
                seq = record["sequence"]
                assert record["journal_sequence"] <= saved["journal"]["sequence"]
                assert record == events.setdefault(seq, record)
        for outbox in (path.parent / "outbox").glob("*.json"):
            raw = outbox.read_bytes()
            body = json.loads(raw)
            marker = json.loads(Path(str(outbox) + ".commit").read_bytes())
            assert marker == {
                "schema": 1,
                "sequence": body["sequence"],
                "sha256": hashlib.sha256(raw).hexdigest(),
            }
            assert body["journal_sequence"] == events[body["sequence"]]["journal_sequence"]
            event = json.loads(body["event_json"])
            assert hashlib.sha256(body["event_json"].encode()).hexdigest() == body["sha256"]
            validate_record(event, "event")
        snapshot = path.parent / "snapshot.json"
        if snapshot.exists():
            raw = snapshot.read_bytes()
            body = json.loads(raw)
            marker = json.loads((path.parent / "snapshot.commit.json").read_bytes())
            assert marker == {
                "schema": 1,
                "sequence": body["sequence"],
                "owner_generation": body["owner_generation"],
                "publication_sequence": body["publication_sequence"],
                "sha256": hashlib.sha256(raw).hexdigest(),
            }
            assert body["owner_generation"] > 0 and body["publication_sequence"] > 0
            assert body["published_uptime_msc"] >= 0
            risk = body["account_risk"]
            if not risk["baseline_current"]:
                assert all(
                    risk[name] is None
                    for name in (
                        "daily_headroom_usd", "total_headroom_usd", "margin_headroom_usd"
                    )
                )
            else:
                conservative = min(body["account"]["balance"], body["account"]["equity"])
                loss = risk["aggregate_stop_loss_usd"]
                assert risk["daily_headroom_usd"] == pytest.approx(
                    conservative - loss - body["daily_floor_usd"] - 200
                )
                assert risk["total_headroom_usd"] == pytest.approx(
                    conservative - loss - body["total_floor_usd"] - 200
                )
            if state["envelope"]["binding"]["magic"] == "9714":
                assert risk["remaining_price_loss_usd"] == 196
                assert risk["future_cost_reserve_usd"] == 168
                assert risk["aggregate_stop_loss_usd"] == 364
    flat = journals["9720"][-1]["controls"]["baseline"]
    assert flat["method"] == "flat_ledger" and flat["verified"] and not flat["official"]
    assert flat["starting_balance"] == flat["starting_equity"] == 100000
    official = journals["9721"][-1]["controls"]["baseline"]
    assert official["method"] == "the5ers_official" and official["source_id"] == "The5ers"
    assert official["starting_equity"] == 100100 and official["starting_balance"] == 100000
    receipt = journals["9722"][-1]["intents"][0]
    assert (
        receipt["status"] == "unknown" and receipt["result_seen"] and not receipt["send_returned"]
    )
    assert (
        receipt["result_retcode"] == 10012
        and receipt["result_comment"] == "timeout — native receipt"
    )
    assert receipt["result_deal_id"] == "9007199254740993" and receipt["result_request_id"] == "456"
    assert not journals["9724"][-1]["attempts"] and not journals["9724"][-1]["intents"]
    for magic in ("9725", "9730"):
        saved = journals[magic][-1]
        assert len(saved["attempts"]) == 1 and saved["intents"][0]["status"] == "cancelled"
        assert not saved["intents"][0]["result_seen"]
    assert journals["9718"][-1]["controls"]["pause_entries"]
    for magic in ("9740", "9741", "9742"):
        for saved in journals[magic]:
            config = saved["controls"]["configuration"]
            if config["confirmed"]:
                assert config["clock"]["ny_rows"]
                assert config["economics"][0]["spec"]["tick_size"] > 0
                assert config["economics"][0]["spec"]["volume_step"] > 0
    for magic in ("9744", "9745"):
        saved = journals[magic][-1]
        assert len(saved["positions"]) == 1 and saved["positions"][0]["current_stop"] == 1010
        assert saved["positions"][0]["initial_stop"] == 950
        assert len(saved["manual"]) == 2
        assert saved["manual"][0]["status"] == "be_set"
        assert saved["manual"][0]["consent"]["original_atr"] == 4
        assert saved["manual"][0]["consent"]["target"] == 1234
        assert saved["manual"][1]["status"] == "released"


@pytest.mark.skipif(
    os.environ.get("AZ03_NATIVE_INTEGRATION") != "1", reason="guarded native fixture lane"
)
def test_native_controller_observations():
    from test_az03_native_runner import _run_fresh_native

    _run_fresh_native("controller")
    evidence = json.loads(
        (ROOT / ".tmp/az03-native-tests/latest-controller.json").read_text(encoding="utf-8-sig")
    )
    assert_literal_controller_evidence(evidence)
