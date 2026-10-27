"""Offline contracts and guarded native management evidence; no account operations."""

import json
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]


def test_management_vectors_are_frozen_reference_outputs():
    from az03_native_management_vectors import management_vectors

    assert (
        ROOT / "mt5/Tests/AZ03/ManagementExpectedVectors.mqh"
    ).read_text() == management_vectors()


def test_manual_consent_requires_every_identity_and_original_evidence_member():
    from test_az03_native_execution import _wire_sample

    from az03_native.contracts import validate_record

    record = _wire_sample("manual_consent")
    assert validate_record(record, "manual_consent") == record
    for name in (
        "ticket",
        "identifier",
        "magic",
        "initial_stop",
        "original_atr",
        "original_tick_size",
        "confirmed_server",
        "expires_server",
        "be_policy",
    ):
        with pytest.raises(ValueError):
            validate_record(
                {key: value for key, value in record.items() if key != name}, "manual_consent"
            )
    for name in ("ticket", "identifier", "magic"):
        with pytest.raises(ValueError):
            validate_record({**record, name: 9007199254740993}, "manual_consent")


@pytest.mark.skipif(
    os.environ.get("AZ03_NATIVE_INTEGRATION") != "1",
    reason="guarded private demo native fixtures only",
)
def test_native_management_observations():
    from test_az03_native_runner import _run_fresh_native

    _run_fresh_native("management")
    evidence = json.loads(
        (ROOT / ".tmp/az03-native-tests/latest-management.json").read_text(encoding="utf-8-sig")
    )
    cases = json.loads(Path(evidence["artifacts"]["summary"]["path"]).read_text())["cases"]
    assert cases["one_r_without_sweep"]["amendments"] == []
    assert cases["two_position_be"]["amended_position_ids"] == ["901"]
    assert cases["manual_be"]["request_actions"] == ["TRADE_ACTION_SLTP"]
    assert cases["management_guards"]["passed"] is True
    for family in ("bot", "manual", "bot_manual", "manual_bot"):
        for outcome in ("resume", "expire", "unknown"):
            observed = cases["serialized_be"][f"{family}_{outcome}"]
            assert observed["first_send_count"] == 1
            assert observed["waiting_second_send_count"] == 0
            assert observed["second_send_count"] == (0 if outcome == "expire" else 1)
            assert observed["close_retained"] is True
            assert observed["unknown_reconcile_waits"] is True



def test_management_observations_reject_missing_and_wrong_operations():
    from az03_native.fixtures import validate_management_cases

    valid = {
        "one_r_without_sweep": {"amendments": []},
        "two_position_be": {"amended_position_ids": ["901"]},
        "manual_be": {"request_actions": ["TRADE_ACTION_SLTP"]},
        "management_guards": {"passed": True},
    }
    assert validate_management_cases(valid)
    for name in valid:
        assert not validate_management_cases(
            {key: value for key, value in valid.items() if key != name}
        )
    for action in ("TRADE_ACTION_DEAL", "TRADE_ACTION_CLOSE_BY", "", None):
        assert not validate_management_cases({**valid, "manual_be": {"request_actions": [action]}})
    assert not validate_management_cases({**valid, "management_guards": {"passed": False}})


def test_manual_durable_member_inventory_is_complete_literal_contract():
    inventory = json.loads((ROOT / "tests/fixtures/az03_native_full_state_fields.json").read_text())
    # Literal reviewed inventory, independent of the production parser/generator.
    assert inventory["AZBEPolicy"] == [
        ["AZBinding", "binding", None], ["string", "id", None],
        ["string", "source_id", None], ["string", "version", None],
        ["AZOptionalNumber", "reserve_per_lot", None],
    ]
    assert inventory["AZManualConsent"] == [
        ["AZEnvelope", "envelope", None], ["string", "id", None],
        ["string", "ticket", None], ["string", "identifier", None],
        ["string", "symbol", None], ["string", "magic", None],
        ["string", "direction", None], ["double", "lots", None],
        ["double", "entry", None], ["double", "current_stop", None],
        ["double", "target", None], ["double", "initial_stop", None],
        ["double", "original_atr", None], ["double", "original_tick_size", None],
        ["long", "confirmed_server", None], ["long", "expires_server", None],
        ["bool", "confirmed", None], ["AZBEPolicy", "be_policy", None],
    ]
    assert inventory["AZManualRecord"] == [
        ["AZManualConsent", "consent", None], ["string", "status", None],
        ["string", "reason", None], ["string", "amendment_id", None],
        ["string", "amendment_phase", None], ["long", "adopted_server", None],
        ["long", "managed_close", None], ["long", "amendment_close", None],
        ["bool", "earned", None], ["double", "expected_stop", None],
        ["double", "pending_sl", None],
    ]
    assert inventory["AZPositionState"][-5:] == [
        ["long", "management_start", None], ["long", "managed_close", None],
        ["long", "be_signal_close", None], ["double", "original_tick_size", None],
        ["AZBEPolicy", "be_policy", None],
    ]
    assert ["AZManualRecord", "manual", ""] in inventory["AZState"]
    assert ["AZBEPolicy", "be_policy", None] in inventory["AZIntent"]
