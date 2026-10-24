"""Task 2 boundaries: real wire records and independently frozen native vectors."""

import copy
import json
import math
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]


def event():
    return {"version": "az03-native-v1", "kind": "event", "id": "e1",
            "utc": "2026-01-01T00:00:00+00:00", "time_basis": "utc",
            "binding": {"server": "demo", "login": "9007199254740993",
                        "symbol": "NAS100", "magic": "260324"},
            "name": "fill", "ticket": "9007199254740993", "money": 100.0}


def test_wire_roundtrip_preserves_large_string_identifiers():
    from az03_native.contracts import validate_record

    value = event()
    assert validate_record(json.loads(json.dumps(value)), "event") == value


@pytest.mark.parametrize("mutation", [
    lambda r: r.pop("binding"), lambda r: r.update(version="az03-native-v2"),
    lambda r: r.update(money=math.inf), lambda r: r.update(money=math.nan),
    lambda r: r.update(ticket=9007199254740993),
    lambda r: r.update(utc="2026-01-01T00:00:00"),
    lambda r: r.update(utc="2026-01-01T00:00:00+07:00"),
    lambda r: r["binding"].update(login=9007199254740993),
    lambda r: r.update(extra=True),
])
def test_wire_rejects_unsafe_or_undeclared_records(mutation):
    from az03_native.contracts import validate_record

    value = copy.deepcopy(event())
    mutation(value)
    with pytest.raises(ValueError):
        validate_record(value, "event")


def test_generated_identity_vectors_match_frozen_reference():
    from az03_native_contract_vectors import generate

    assert generate(ROOT) == (ROOT / "mt5/Tests/AZ03/ContractVectors.mqh").read_text()


def test_schema_keeps_broker_epochs_and_multiple_position_state():
    from az03_native.contracts import validate_record

    schema = json.loads((ROOT / "contracts/az03-native-v1.schema.json").read_text())
    common = {key: value for key, value in event().items()
              if key in ("version", "kind", "binding", "utc", "time_basis")}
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
            return {key: sample(value) for key, value in spec["properties"].items()}
        return {"array": [], "string": "1" if spec.get("format") != "date-time"
                else common["utc"], "number": 1.0, "integer": 1, "boolean": False}[kind]
    records = {}
    for kind in schema["recordKinds"]:
        value = sample(schema["$defs"][kind])
        value.update(common, kind=kind, utc=common["utc"])
        assert validate_record(value, kind) == value
        records[kind] = value
    state = records["state"]
    state["positions"] = [copy.deepcopy(records["position_state"]) for _ in range(20)]
    assert len(validate_record(state, "state")["positions"]) == 20
    state["position"] = state["positions"][0]
    with pytest.raises(ValueError):
        validate_record(state, "state")
    bar = records["bar"]
    bar.update(time_basis="broker", utc=None, utc_open=None, utc_close=None)
    assert validate_record(bar, "bar")["server_open"] == 1


def test_nonfinite_nested_money_is_rejected():
    from az03_native.contracts import validate_record

    value = event()
    value.update(kind="costs", spread=1, commission=None, slippage=None,
                 financing=float("-inf"), proxy=True)
    for key in ("id", "name", "ticket", "money"):
        value.pop(key)
    with pytest.raises(ValueError):
        validate_record(value, "costs")


@pytest.mark.skipif(os.environ.get("AZ03_NATIVE_INTEGRATION") != "1",
                    reason="opt-in native contracts gate")
def test_native_contract_observations_match_python_freeze():
    from az03_native_contract_vectors import expected_vectors
    from test_az03_native_runner import _run_fresh_native

    _run_fresh_native("contracts")
    evidence = json.loads((ROOT / ".tmp/az03-native-tests/latest-contracts.json").read_text(
        encoding="utf-8-sig"))
    actual = json.loads(Path(evidence["artifacts"]["summary"]["path"]).read_text())["cases"]
    assert actual["python_identity"]["ids"] == expected_vectors(ROOT)["ids"]
    assert actual["python_identity"]["texts"] == expected_vectors(ROOT)["texts"]
    assert actual["large_ticket"]["ticket"] == "9007199254740993"
    assert actual["tick_threshold"]["decisions"] == [True, False]
    from az03_native.contracts import validate_record

    validate_record(actual["large_ticket"], "event")
