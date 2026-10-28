"""One-time local proposals must preserve native bytes and grant no permission."""

import hashlib
import struct
from pathlib import Path

import pytest

from az03_native.control_pack import encode_control_proposal, write_control_proposal

TYPES = (Path(__file__).parents[1] / "mt5/Include/AZ03/Types.mqh").read_text(encoding="utf-8-sig")
BINDING = {"server": "fixture", "login": "9007199254740993", "symbol": "NAS100", "magic": "9713"}


def proposal():
    return {"schema": "az03.input.proposal.v1", "binding": BINDING,
            "action": "release", "value": "consent-77"}


def text(value):
    raw = value.encode()
    return struct.pack("<i", len(raw)) + raw


def test_release_matches_hand_derived_native_primitive_order():
    payload = (text("fixture") + text("9007199254740993") + text("NAS100") + text("9713")
               + text("release") + text("consent-77"))
    expected = (text("az03-control-v1") + struct.pack("<i", len(payload))
                + text(payload.hex()) + text(hashlib.sha256(payload).hexdigest())
                + text("COMMITTED"))
    assert encode_control_proposal(proposal(), TYPES) == expected


@pytest.mark.parametrize("change", [
    {"action": "Live"}, {"schema": "other"}, {"confirmed": True},
    {"binding": {**BINDING, "login": 9007199254740993}}, {"value": ""},
])
def test_unsupported_permission_unknown_fields_and_numeric_ids_refuse(change):
    with pytest.raises(ValueError):
        encode_control_proposal({**proposal(), **change}, TYPES)


def test_configuration_cannot_fill_missing_evidence_or_confirm_itself():
    source = {**proposal(), "action": "configuration", "value": {"confirmed": True}}
    with pytest.raises(ValueError):
        encode_control_proposal(source, TYPES)
    source["value"] = {"confirmed": False}
    with pytest.raises(ValueError):
        encode_control_proposal(source, TYPES)


def test_preview_writes_nothing_and_explicit_write_never_overwrites(tmp_path):
    path = tmp_path / "release.bin"
    result = write_control_proposal(proposal(), TYPES, path)
    assert not path.exists() and result["written"] is False
    result = write_control_proposal(proposal(), TYPES, path, write=True)
    original = path.read_bytes()
    assert result["written"] is True and result["sha256"] == hashlib.sha256(original).hexdigest()
    with pytest.raises(ValueError):
        write_control_proposal(proposal(), TYPES, path, write=True)
    assert path.read_bytes() == original


def test_proposal_write_refuses_symlink_parent(tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    link = tmp_path / "link"
    try:
        link.symlink_to(real, target_is_directory=True)
    except OSError:
        pytest.skip("OS does not permit symlinks")
    with pytest.raises(ValueError):
        write_control_proposal(proposal(), TYPES, link / "input.bin", write=True)
    assert list(real.iterdir()) == []


def baseline():
    return {
        "envelope": {"version": "az03-native-v1", "kind": "daily_evidence",
                     "time_basis": "utc", "binding": BINDING,
                     "utc": {"present": False, "value": None}},
        "id": "official-1", "day": "2026-10-28", "source_id": "The5ers",
        "starting_equity": 100000.0, "daily_fraction": 0.03,
        "operational_buffer": 200.0, "total_floor": 90000.0, "verified": True,
        "method": "the5ers_official", "history_id": "ledger-1", "ledger_digest": "a" * 64,
        "boundary_server": 1793145600, "valid_until_server": 1793232000,
        "starting_balance": 100000.0, "current_ledger_balance": 99900.0, "official": True,
    }


def test_baseline_preserves_exact_native_optional_bool_double_and_long_bytes():
    value = baseline()
    body = b"".join(text(s) for s in ["fixture", "9007199254740993", "NAS100", "9713"])
    body += text("baseline")
    body += b"".join(text(s) for s in ["az03-native-v1", "daily_evidence", "utc",
                                      "fixture", "9007199254740993", "NAS100", "9713"])
    body += struct.pack("<ii", 0, -1)  # absent UTC, explicit NULL payload
    body += text("official-1") + text("2026-10-28") + text("The5ers")
    body += struct.pack("<ddddi", 100000.0, 0.03, 200.0, 90000.0, 1)
    body += text("the5ers_official") + text("ledger-1") + text("a" * 64)
    body += struct.pack("<qqddi", 1793145600, 1793232000, 100000.0, 99900.0, 1)
    expected = (text("az03-control-v1") + struct.pack("<i", len(body)) + text(body.hex())
                + text(hashlib.sha256(body).hexdigest()) + text("COMMITTED"))
    doc = {**proposal(), "action": "baseline", "value": value}
    assert encode_control_proposal(doc, TYPES) == expected


@pytest.mark.parametrize("value", [float("nan"), float("inf"), False])
def test_nonfinite_and_boolean_money_refuse(value):
    doc = {**proposal(), "action": "baseline", "value": {**baseline(), "starting_equity": value}}
    with pytest.raises(ValueError):
        encode_control_proposal(doc, TYPES)


def test_nested_wrong_account_and_unhashable_action_refuse_cleanly():
    value = baseline()
    value["envelope"]["binding"] = {**BINDING, "login": "2"}
    with pytest.raises(ValueError):
        encode_control_proposal({**proposal(), "action": "baseline", "value": value}, TYPES)
    with pytest.raises(ValueError):
        encode_control_proposal({**proposal(), "action": []}, TYPES)
