"""Task 2 boundaries: real wire records and independently frozen native vectors."""

import copy
import json
import math
import os
import re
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


def test_source_setup_keeps_required_finite_entry_quote():
    from az03_native.contracts import validate_record

    common = event()
    value = {key: common[key] for key in ("version", "binding", "utc", "time_basis")}
    value.update(
        kind="setup",
        id="e942c91ba924fe84b77432b0",
        source="ifvg",
        family="h1-m5-session-continuity-v1",
        parent_ids=[],
        priority="original-source",
        direction="long",
        original_times=["2026-01-06T01:25:00+00:00"],
        inversion_time="2026-01-06T01:35:00+00:00",
        fvg_time="2026-01-06T01:25:00+00:00",
        h1_evidence=[],
        sweep_evidence=[],
        region_evidence=[],
        protection_evidence=[],
        atr=1.8857142857142861,
        entry=101.0,
        stop=98.4,
        target=106.85,
        structure_id="78fa21182f42c5b0007890b5",
        region_ids=["78fa21182f42c5b0007890b5"],
    )
    assert validate_record(json.loads(json.dumps(value)), "setup")["entry"] == 101.0
    missing = {key: item for key, item in value.items() if key != "entry"}
    with pytest.raises(ValueError, match="missing required"):
        validate_record(missing, "setup")
    for invalid in (None, "101.0", True, math.inf, math.nan):
        with pytest.raises(ValueError, match="finite number"):
            validate_record(value | {"entry": invalid}, "setup")


def broker_bar():
    return {"version": "az03-native-v1", "kind": "bar", "binding": event()["binding"],
            "utc": None, "time_basis": "broker", "id": "raw-row-1", "timeframe": "M5",
            "server_open": 1767225600, "server_close": 1767225900,
            "utc_open": None, "utc_close": None, "open": 100.0, "high": 101.0,
            "low": 99.0, "close": 100.5, "volume": 20.0, "spread": None,
            "quality_flags": []}


def test_independent_broker_and_converted_bar_records_are_valid():
    from az03_native.contracts import validate_record

    raw = broker_bar()
    assert validate_record(raw, "bar") == raw
    converted = {**raw, "time_basis": "utc", "utc": "2026-01-01T00:05:00Z",
                 "utc_open": "2026-01-01T00:00:00Z", "utc_close": "2026-01-01T00:05:00Z"}
    assert validate_record(converted, "bar") == converted


@pytest.mark.parametrize("updates", [
    {"time_basis": "utc"},
    {"time_basis": "utc", "utc": "2026-01-01T00:05:00Z"},
    {"time_basis": "utc", "utc": "2026-01-01T00:05:00Z",
     "utc_open": "2026-01-01T00:00:00Z"},
    {"time_basis": "utc", "utc_open": "2026-01-01T00:00:00Z",
     "utc_close": "2026-01-01T00:05:00Z"},
    {"utc": "2026-01-01T00:05:00Z"},
    {"utc_open": "2026-01-01T00:00:00Z"},
    {"utc_close": "2026-01-01T00:05:00Z"},
])
def test_independent_clock_basis_contradictions_are_rejected(updates):
    from az03_native.contracts import validate_record

    with pytest.raises(ValueError):
        validate_record({**broker_bar(), **updates}, "bar")


@pytest.mark.parametrize("stamp", [
    "2026-01-01X00:00:00+00:00", "2026-01-01 00:00:00+00:00",
    "2026-01-01t00:00:00+00:00", "2026-01-01T00:00:00z",
    "2026-01-01T00:00:00-00:00", "2026-01-01T00:00:00+07:00",
    "2026-01-01T00:00:00.1Z", "2026-01-01T00:00:00.000000Z",
    "2026-01-01T00:00:00Z\n",
])
def test_independent_utc_lexemes_are_rejected_by_schema_and_validator(stamp):
    from az03_native.contracts import validate_record

    schema = json.loads((ROOT / "contracts/az03-native-v1.schema.json").read_text())
    pattern = schema["$defs"]["event"]["properties"]["utc"].get("pattern", "")
    assert re.search(pattern, stamp) is None
    with pytest.raises(ValueError):
        validate_record({**event(), "utc": stamp}, "event")


@pytest.mark.parametrize("stamp", ["2026-01-01T00:00:00Z", "2026-01-01T00:00:00+00:00",
                                  "2026-01-01T00:00:00.123456Z",
                                  "2026-01-01T00:00:00.000001+00:00"])
def test_declared_utc_lexemes_are_accepted(stamp):
    from az03_native.contracts import validate_record

    assert validate_record({**event(), "utc": stamp}, "event")["utc"] == stamp


@pytest.mark.parametrize("field", ["login", "magic", "ticket"])
@pytest.mark.parametrize("lexeme", ["wrong123account", "123\n", "-123", ""])
def test_decimal_string_grammar_matches_portable_schema(field, lexeme):
    from az03_native.contracts import validate_record

    schema = json.loads((ROOT / "contracts/az03-native-v1.schema.json").read_text())
    container = schema["$defs"]["event" if field == "ticket" else "binding"]
    assert re.search(container["properties"][field]["pattern"], lexeme) is None
    record = event()
    (record if field == "ticket" else record["binding"])[field] = lexeme
    with pytest.raises(ValueError):
        validate_record(record, "event")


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
            record = {key: sample(value) for key, value in spec["properties"].items()}
            if record.get("time_basis") == "utc":
                record["utc"] = common["utc"]
                if record.get("kind") == "bar":
                    record.update(utc_open=common["utc"], utc_close=common["utc"])
            return record
        return {"array": [], "string": "1" if spec.get("format") != "date-time"
                else common["utc"], "number": 1.0, "integer": 1, "boolean": False}[kind]
    records = {}
    for kind in schema["recordKinds"]:
        value = sample(schema["$defs"][kind])
        value.update(common, kind=kind, utc=common["utc"])
        if kind == "intent":
            value["snapshot_digest"] = "a" * 64
        if kind == "event":
            value["ticket"] = "1"  # The generic native-deal sample needs an actual string ID.
        if kind == "service_snapshot":
            value["clock_status"] = "absent"  # Null evidence is an unavailable component.
        if kind == "bar":
            value.update(utc_open=common["utc"], utc_close=common["utc"])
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
    assert actual["clock_contract"] == {"negative_zero_identity_accepted": False,
                                        "negative_zero_identity_error": "unsupported_datetime"}
    from az03_native.contracts import validate_record

    validate_record(actual["large_ticket"], "event")
