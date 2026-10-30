"""Native sizing/account behavior and fail-closed observation validation."""

import copy
import json
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]


def _execution_records():
    from test_az03_native_contracts import event
    from test_az03_native_timepack import clock_record

    common = {k: v for k, v in event().items() if k in (
        "version", "binding", "utc", "time_basis")}
    common.update(utc=None, time_basis="broker")
    binding = common["binding"]
    history = dict(common, kind="broker_history", id="ledger", coverage_id="initial-deposit",
                   ledger_digest="a" * 64, from_server=1767567600, until_server=1767672000,
                   synchronized=True, complete=True, flat_at_start=True, opening_balance=100000,
                   deals=[dict(id="9007199254740993", kind="fee", position_id="",
                               direction="", server_epoch=1767671999,
                               server_msc=1767671999123, cash=-10, lots=0)])
    daily = dict(common, kind="daily_limit", id="baseline", day="2026-01-06",
                 snapshot_id="snapshot", history_id="ledger", ledger_digest="a" * 64,
                 method="flat_ledger", boundary_server=1767657600, valid_until_server=1767744000,
                 starting_balance=100000, starting_equity=100000, daily_fraction=.03,
                 total_floor=90000, operational_buffer=200, loss_floor=97000)
    readiness = dict(
        common, kind="readiness", id="component-proof", snapshot_id="snapshot",
        snapshot_digest="a" * 64, state_digest="b" * 64, clock=clock_record(),
        inputs=dict(binding=binding, id="feed", last_bar_id="last", map_id="clock",
                    map_version="v1", completed_server=1767672000, observed_msc=10000,
                    stable=True, synchronized=True),
        calendar=dict(binding=binding, id="official-calendar", source_id="native-service",
                      from_utc=1767567600, until_utc=1767744000,
                      events=[dict(id="CPI", currency="USD", from_utc=1767700000,
                                   until_utc=1767701800)]),
        ownership=dict(binding=binding, id="owner", generation=1, held=True),
        reconciliation=dict(binding=binding, id="reconciled", snapshot_digest="a" * 64,
                            owner_generation=1, state_sequence=4, position_tickets=[],
                            pending_intents=[]),
        daily=daily, observe=False, evaluated_msc=10000)
    return history, daily, readiness


def test_execution_wire_keeps_independent_component_and_ledger_evidence():
    from az03_native.contracts import validate_record

    history, daily, readiness = _execution_records()
    for record in (history, daily, readiness):
        assert validate_record(record, record["kind"]) == record
    for record, path in ((history, ("coverage_id",)), (history, ("deals", 0, "server_msc")),
                         (daily, ("ledger_digest",)), (readiness, ("inputs", "last_bar_id")),
                         (readiness, ("clock", "rows", 0, "provenance")),
                         (readiness, ("reconciliation", "snapshot_digest")),
                         (readiness, ("ownership", "generation"))):
        changed = copy.deepcopy(record)
        parent = changed
        for key in path[:-1]:
            parent = parent[key]
        parent.pop(path[-1])
        with pytest.raises(ValueError, match="missing required"):
            validate_record(changed, record["kind"])


NATIVE_BUNDLES = {
    "account_snapshot": (
        "id", "content_digest", "day", "server_epoch", "observed_msc", "complete", "connected",
        "trade_allowed", "expert_allowed", "quote", "economics", "positions", "orders",
        "entry_ready", "entry_error", "quote_ready", "quote_error"),
    "costs": ("economics_id", "valid_from", "valid_until"),
    "plan": ("setup", "snapshot_id", "economics_id", "proof_digest", "server_epoch", "cost_reserve",
             "required_margin"),
    "daily_evidence": ("method", "history_id", "ledger_digest", "boundary_server",
                       "valid_until_server", "starting_balance", "current_ledger_balance",
                       "official"),
}


def _wire_sample(spec, definitions):
    """Only typed wire sample values; no permission/economics decisions are computed."""
    if "$ref" in spec:
        return _wire_sample(definitions[spec["$ref"].split("/")[-1]], definitions)
    if "const" in spec:
        return spec["const"]
    if "enum" in spec:
        return spec["enum"][0]
    if "anyOf" in spec:
        return _wire_sample(spec["anyOf"][0], definitions)
    kind = spec["type"]
    if kind == "object":
        record = {key: _wire_sample(value, definitions)
                  for key, value in spec["properties"].items()}
        # Generic examples carry healthy payloads; failed producer shapes are explicit below.
        for component in ("quote", "spec"):
            if component + "_ready" in record:
                record[component + "_ready"] = True
        return record
    return {"array": [], "string": "2026-01-01T00:00:00Z" if spec.get("format") == "date-time"
            else "1", "number": 1.0, "integer": 1, "boolean": False, "null": None}[kind]


def _legacy_wire(kind, record):
    legacy = {key: value for key, value in record.items() if key not in NATIVE_BUNDLES[kind]}
    if kind == "plan":
        legacy["costs"] = _legacy_wire("costs", legacy["costs"])
    return legacy


def _failure_snapshot(which):
    """Wire projection of native producer modes7/5/6: failed structs become null."""
    definitions = json.loads((ROOT / "contracts/az03-native-v1.schema.json").read_text())["$defs"]
    snapshot = _wire_sample(definitions["account_snapshot"], definitions)
    owned = _wire_sample(definitions["broker_position"], definitions)
    owned.update(ticket="700", identifier="699", symbol="NAS100",
                 magic=snapshot["binding"]["magic"], direction="long", lots=2,
                 entry=1000, stop=950, target=1112.5,
                 quote_ready=True, spec_ready=True, valuation_ready=True)
    empty_error = {"code": "", "message": ""}
    for key in ("quote_error", "spec_error", "valuation_error"):
        owned[key] = empty_error.copy()
    snapshot.update(complete=True, quote_ready=True, entry_ready=False, positions=[owned],
                    quote_error=empty_error.copy())
    failure = {"code": "broker_quote", "message": "native quote unavailable: 4302"}
    if which == "account_quote":
        snapshot.update(quote=None, quote_ready=False, quote_error=failure.copy())
        owned.update(quote=None, quote_ready=False, quote_error=failure.copy(),
                     valuation_ready=False, valuation_error=failure.copy())
    elif which == "manual_quote":
        manual = copy.deepcopy(owned)
        manual.update(ticket="801", identifier="800", symbol="XAUUSD", magic="0", quote=None,
                      quote_ready=False, quote_error=failure.copy(), valuation_ready=False,
                      valuation_error=failure.copy())
        snapshot["positions"].append(manual)
    elif which == "target_spec":
        failure = {"code": "broker_symbol_integer", "message": "NAS100 integer unavailable: 4802"}
        owned.update(spec=None, spec_ready=False, spec_error=failure.copy(),
                     valuation_ready=False, valuation_error=failure.copy())
    else:
        raise AssertionError(which)
    snapshot["entry_error"] = failure.copy()
    return snapshot


def _failed_component(snapshot, which):
    if which == "account_quote":
        return snapshot, "quote"
    return snapshot["positions"][1 if which == "manual_quote" else 0], (
        "quote" if which == "manual_quote" else "spec")


@pytest.mark.parametrize("which", ["account_quote", "manual_quote", "target_spec"])
def test_unavailable_native_components_have_contextual_null_wire_form(which):
    from az03_native.contracts import validate_record

    snapshot = _failure_snapshot(which)
    assert validate_record(snapshot, "account_snapshot") == snapshot


@pytest.mark.parametrize("which", ["account_quote", "manual_quote", "target_spec"])
@pytest.mark.parametrize("mutation", ["ready_null", "empty_code", "empty_message", "wrong_error",
                                      "junk_payload", "stale_payload"])
def test_component_failure_requires_matching_error_and_canonical_payload(which, mutation):
    from az03_native.contracts import validate_record

    snapshot = _failure_snapshot(which)
    owner, component = _failed_component(snapshot, which)
    if mutation == "ready_null":
        owner[component + "_ready"] = True
    elif mutation in ("empty_code", "empty_message"):
        owner[component + "_error"][mutation.removeprefix("empty_")] = ""
    elif mutation == "wrong_error":
        owner[component + "_error"] = {"code": "", "message": ""}
        # Entry/valuation errors cannot replace the matching component error.
    elif mutation == "junk_payload":
        owner[component] = {"unavailable": True}
    elif mutation == "stale_payload":
        schema = json.loads((ROOT / "contracts/az03-native-v1.schema.json").read_text())
        definitions = schema["$defs"]
        owner[component] = _wire_sample(definitions["quote" if component == "quote"
                                                   else "symbol_spec"], definitions)
    with pytest.raises(ValueError):
        validate_record(snapshot, "account_snapshot")


def test_unrelated_manual_quote_failure_preserves_ready_owned_target_wire_evidence():
    from az03_native.contracts import validate_record

    snapshot = validate_record(_failure_snapshot("manual_quote"), "account_snapshot")
    owned, manual = snapshot["positions"]
    assert snapshot["complete"] is True and snapshot["entry_ready"] is False
    assert (owned["ticket"], owned["quote_ready"], owned["spec_ready"]) == ("700", True, True)
    assert owned["quote"] is not None and owned["spec"] is not None and owned["stop"] == 950
    assert (manual["ticket"], manual["quote_ready"], manual["quote"]) == ("801", False, None)


@pytest.mark.parametrize("kind,field", [("quote", "id"), ("symbol_spec", "binding")])
def test_ready_and_standalone_components_keep_strict_payload_validation(kind, field):
    from az03_native.contracts import validate_record

    definitions = json.loads((ROOT / "contracts/az03-native-v1.schema.json").read_text())["$defs"]
    payload = _wire_sample(definitions[kind], definitions)
    if field == "id":
        payload[field] = ""
    else:
        payload[field]["server"] = ""
    with pytest.raises(ValueError):
        validate_record(payload, kind)
    snapshot = _failure_snapshot("manual_quote")
    owned = snapshot["positions"][0]
    owned["quote" if kind == "quote" else "spec"] = payload
    with pytest.raises(ValueError):
        validate_record(snapshot, "account_snapshot")


@pytest.mark.parametrize(("kind", "trigger"), [
    (kind, trigger) for kind, fields in NATIVE_BUNDLES.items() for trigger in fields])
def test_any_native_bundle_member_requires_all_siblings(kind, trigger):
    from az03_native.contracts import validate_record

    definitions = json.loads((ROOT / "contracts/az03-native-v1.schema.json").read_text())["$defs"]
    full = _wire_sample(definitions[kind], definitions)
    if kind == "account_snapshot" and trigger in ("economics", "positions", "orders"):
        item_spec = definitions[kind]["properties"][trigger]["items"]
        full[trigger] = [_wire_sample(item_spec, definitions)]
    legacy = _legacy_wire(kind, full)
    assert validate_record(legacy, kind) == legacy
    assert validate_record(full, kind) == full
    with pytest.raises(ValueError, match="missing required"):
        validate_record(legacy | {trigger: full[trigger]}, kind)
    if kind == "costs":
        parent = _legacy_wire("plan", _wire_sample(definitions["plan"], definitions))
        assert validate_record(parent, "plan") == parent
        parent["costs"][trigger] = full[trigger]
        with pytest.raises(ValueError, match="missing required"):
            validate_record(parent, "plan")


def test_risk_observations_reject_missing_failed_or_changed_money():
    from az03_native.fixtures import validate_risk_cases

    valid = {
        "fifty_point_stop": {"volume": 20.0, "price_stop_risk": 1000.0, "cost_reserve": 840.0},
        "109_point_stop": {"volume": 9.17},
        "aggregate_guards": {"passed": True},
        "daily_ledger": {"passed": True},
        "readiness_components": {"passed": True},
        "adapter_boundary": {"passed": True},
    }
    assert validate_risk_cases(valid)
    for name, fields in valid.items():
        assert not validate_risk_cases({k: v for k, v in valid.items() if k != name})
        for field, value in fields.items():
            changed = {k: dict(v) for k, v in valid.items()}
            changed[name][field] = False if type(value) is bool else value + 0.01
            assert not validate_risk_cases(changed)


@pytest.mark.skipif(os.environ.get("AZ03_NATIVE_INTEGRATION") != "1",
                    reason="opt-in guarded private DEMO fixture risk gate")
def test_native_price_risk_aggregate_guards_and_independent_readiness():
    from test_az03_native_runner import _run_fresh_native

    _run_fresh_native("risk")
    evidence = json.loads((ROOT / ".tmp/az03-native-tests/latest-risk.json").read_text(
        encoding="utf-8-sig"))
    cases = json.loads(Path(evidence["artifacts"]["summary"]["path"]).read_text(
        encoding="utf-8-sig"))["cases"]
    assert cases["fifty_point_stop"] == {
        "volume": 20.0, "price_stop_risk": 1000.0, "cost_reserve": 840.0}
    assert cases["109_point_stop"]["volume"] == 9.17
    for group in ("aggregate_guards", "daily_ledger", "readiness_components", "adapter_boundary"):
        assert cases[group]["passed"] is True
