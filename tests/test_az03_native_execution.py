"""Execution wire and isolation boundaries; account operations stay native-only."""

import json
import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]


def test_execution_tester_requires_explicit_capability_before_launch():
    result = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-File",
            str(ROOT / "scripts/test_az03_mql5.ps1"),
            "-Suite",
            "execution_tester",
            "-RunRoot",
            str(ROOT / ".tmp/az03-native-tests"),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert (
        "ExecutionTestTrading requires execution_tester and private demo binding" in result.stderr
    )


@pytest.mark.skipif(
    os.environ.get("AZ03_NATIVE_INTEGRATION") != "1",
    reason="explicit guarded native execution only",
)
def test_native_execution_observations():
    from test_az03_native_runner import _run_fresh_native

    _run_fresh_native("execution")
    evidence = json.loads(
        (ROOT / ".tmp/az03-native-tests/latest-execution.json").read_text(encoding="utf-8-sig")
    )
    cases = json.loads(Path(evidence["artifacts"]["summary"]["path"]).read_text())["cases"]
    assert cases["unknown_acceptance_restart"]["send_count"] == 1
    assert cases["execution_guards"]["passed"] is True


def _wire_sample(kind):
    from test_az03_native_contracts import event

    schema = json.loads((ROOT / "contracts/az03-native-v1.schema.json").read_text())
    common = event()

    def sample(spec):
        if "$ref" in spec:
            return sample(schema["$defs"][spec["$ref"].split("/")[-1]])
        if "anyOf" in spec:
            return None
        if "const" in spec:
            return spec["const"]
        if "enum" in spec:
            return spec["enum"][0]
        kind = spec["type"]
        if kind == "object":
            result = {
                key: sample(value)
                for key, value in spec["properties"].items()
                if key in spec.get("required", [])
            }
            if "binding" in result:
                result["binding"] = common["binding"]
            if result.get("time_basis") == "utc":
                result["utc"] = common["utc"]
            return result
        if kind == "array":
            return []
        return {
            "string": common["utc"] if spec.get("format") == "date-time" else "1",
            "number": 1.0,
            "integer": 1,
            "boolean": False,
        }[kind]

    return sample(schema["$defs"][kind])


@pytest.mark.parametrize(
    "kind,fields",
    [
        (
            "position_state",
            {
                "identifier": "9007199254740993",
                "order_id": "9007199254740995",
                "filled_lots": 2.0,
                "closed_lots": 0.5,
                "price_loss": 100.06,
            },
        ),
        (
            "intent",
            {
                "order_id": "9007199254740995",
                "position_id": "9007199254740993",
                "created_server": 123456789,
                "requested_sl": 950.0,
                "requested_tp": 1112.60,
            },
        ),
    ],
)
def test_execution_wire_members_are_complete_bundles(kind, fields):
    from az03_native.contracts import validate_record

    record = _wire_sample(kind)
    if kind == "intent":
        fields = {**fields, "plan": _wire_sample("plan")}
    record.update(fields)
    assert validate_record(record, kind) == record
    for field in fields:
        broken = {key: value for key, value in record.items() if key != field}
        with pytest.raises(ValueError):
            validate_record(broken, kind)


def test_execution_wire_rejects_numeric_native_identifiers():
    from az03_native.contracts import validate_record

    record = _wire_sample("position_state")
    record.update(
        identifier=9007199254740993,
        order_id="1",
        filled_lots=2.0,
        closed_lots=0.0,
        price_loss=100.0,
    )
    with pytest.raises(ValueError):
        validate_record(record, "position_state")


def test_execution_tick_provenance_checks_every_native_time_and_price():
    import struct
    from datetime import UTC, datetime

    from az03_native.fixtures import validate_execution_ticks

    first = int(datetime(2025, 12, 30, tzinfo=UTC).timestamp())
    data = bytearray()
    for minute in range(4320):
        opening = 100.0 + (minute % 10) * 0.01
        for index, bid in enumerate((opening, opening + 0.03, opening - 0.03, opening + 0.01)):
            stamp = first + minute * 60 + index * 15
            data.extend(struct.pack("<qqddd", stamp, stamp * 1000, bid, bid + 0.02, bid))
    assert validate_execution_ticks(bytes(data))
    for offset in (0, 8, 16, 24, 32, len(data) - 1):
        changed = bytearray(data)
        changed[offset] ^= 1
        assert not validate_execution_ticks(bytes(changed))
    assert not validate_execution_ticks(bytes(data[:-1]))


def test_execution_events_preserve_native_identity_reason_and_time():
    from test_az03_native_contracts import event

    from az03_native.contracts import validate_record

    record = {
        **event(),
        "ticket": "9007199254740995",
        "ticket_basis": "order",
        "order_id": "9007199254740995",
        "position_id": "9007199254740997",
        "deal_id": "9007199254740999",
        "reason": "4",
        "server_msc": 1234567890123,
    }
    assert validate_record(record, "event") == record
    for name in ("ticket_basis", "order_id", "position_id", "deal_id", "reason", "server_msc"):
        with pytest.raises(ValueError):
            validate_record({key: value for key, value in record.items() if key != name}, "event")
    for name in ("order_id", "position_id", "deal_id"):
        with pytest.raises(ValueError):
            validate_record({**record, name: 9007199254740997}, "event")
    with pytest.raises(ValueError):
        validate_record({**record, "ticket_basis": "inferred_position"}, "event")


def test_protection_conflict_wire_requires_expected_and_observed_proof():
    from az03_native.contracts import validate_record

    record = {
        **_wire_sample("intent"),
        "action": "protection_conflict",
        "plan": _wire_sample("plan"),
        "order_id": "701",
        "position_id": "901",
        "created_server": 123456789,
        "requested_sl": 950.0,
        "requested_tp": 1112.5,
        "observed_sl": 940.0,
        "observed_tp": 1120.0,
        "snapshot_digest": "a" * 64,
    }
    assert validate_record(record, "intent") == record
    for name in ("observed_sl", "observed_tp", "snapshot_digest", "requested_sl", "requested_tp"):
        with pytest.raises(ValueError):
            validate_record({key: value for key, value in record.items() if key != name}, "intent")

    for invalid in ("", "a" * 63, "g" * 64, "a" * 64 + "\n"):
        with pytest.raises(ValueError):
            validate_record({**record, "snapshot_digest": invalid}, "intent")
