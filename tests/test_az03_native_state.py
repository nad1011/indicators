"""Durable state native observations; fixture execution remains explicitly opt-in."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]


def test_full_state_codec_member_inventory_and_independent_bytes():
    from az03_native_state_vectors import full_state_vectors

    from az03_native.replay_codec import save_closure
    from az03_native.state_codec import state_codec_source

    types = (ROOT / "mt5/Include/AZ03/Types.mqh").read_text()
    inventory = json.loads((ROOT / "tests/fixtures/az03_native_full_state_fields.json").read_text())
    assert json.loads(json.dumps(save_closure(types, roots=("AZState",)))) == inventory
    assert {name for _, name, _ in inventory["AZState"]} == {
        "envelope", "id", "journal", "positions", "manual", "consumed_regions", "attempts",
        "intents",
        "last_event_id", "feed", "h1", "liquidity", "ifvg", "order_block", "strategy",
        "controls", "components", "event_sequence", "published_sequence", "pending_events",
        "controller", "migration",
    }
    assert (ROOT / "mt5/Include/AZ03/StateCodec.mqh").read_text() == state_codec_source(types)
    fixture, raw = full_state_vectors()
    assert len(raw) > 10000  # Real nested values, not an all-empty AZState.
    assert (ROOT / "mt5/Tests/AZ03/StateVectors.mqh").read_text() == fixture


def test_state_result_rejects_missing_or_failed_observed_boundaries():
    from az03_native.fixtures import validate_state_cases

    valid = {"ledger_restart": {"consumed": ["campaign-a", "campaign-b"]},
             "fresh_original_structure": {"allowed": True},
             "competing_owner": {"acquired": False}, "full_state_roundtrip": {"equal": True},
             "state_faults": {"passed": True}, "feed_handoff": {"passed": True}}
    assert validate_state_cases(valid)
    for name, fields in valid.items():
        assert not validate_state_cases({k: v for k, v in valid.items() if k != name})
        for field, value in fields.items():
            changed = {k: dict(v) for k, v in valid.items()}
            changed[name][field] = not value if type(value) is bool else []
            assert not validate_state_cases(changed)


def test_state_regeneration_requires_no_shipped_oracle_or_production_codec(tmp_path):
    """A circular fixture reader or shared codec cannot independently regenerate."""
    for relative in (
        "scripts/regenerate_az03_state_vectors.py",
        "tests/az03_native_state_vectors.py",
        "tests/fixtures/az03_native_full_state_fields.json",
    ):
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, target)
    output = tmp_path / "mt5/Tests/AZ03/StateVectors.mqh"
    output.parent.mkdir(parents=True)
    environment = dict(os.environ, PYTHONPATH="")
    command = [sys.executable, str(tmp_path / "scripts/regenerate_az03_state_vectors.py")]
    first = subprocess.run(command, cwd=tmp_path, env=environment, capture_output=True, text=True)
    assert first.returncode == 0, first.stdout + first.stderr
    generated = output.read_bytes()
    assert generated == (ROOT / "mt5/Tests/AZ03/StateVectors.mqh").read_bytes()
    # Replacing the output with garbage must not feed garbage back into the oracle.
    output.write_bytes(b"not a state fixture\r\n")
    second = subprocess.run(command, cwd=tmp_path, env=environment, capture_output=True, text=True)
    assert second.returncode == 0, second.stdout + second.stderr
    assert output.read_bytes() == generated


@pytest.mark.skipif(os.environ.get("AZ03_NATIVE_INTEGRATION") != "1",
                    reason="opt-in guarded private DEMO state gate")
def test_native_state_restart_faults_and_ownership():
    from test_az03_native_runner import _run_fresh_native

    _run_fresh_native("state")
    evidence = json.loads((ROOT / ".tmp/az03-native-tests/latest-state.json").read_text(
        encoding="utf-8-sig"))
    cases = json.loads(Path(evidence["artifacts"]["summary"]["path"]).read_text(
        encoding="utf-8-sig"))["cases"]
    assert cases["ledger_restart"]["consumed"] == ["campaign-a", "campaign-b"]
    assert cases["fresh_original_structure"]["allowed"] is True
    assert cases["competing_owner"]["acquired"] is False
    assert cases["full_state_roundtrip"]["equal"] is True
    assert cases["state_faults"]["passed"] is True
    assert cases["feed_handoff"]["passed"] is True


# --- AZ03 operating clock state trailer (Task A) ---
# RED first: local imports only, so the existing state tests still run.

def test_operating_trailer_absent_means_no_capability_and_legacy_exact():
    from az03_native.state_codec import decode_state_with_trailer
    legacy = b"legacy-state-bytes-0123456789"
    found_legacy, checkpoint = decode_state_with_trailer(legacy)
    assert found_legacy == legacy
    assert checkpoint is None


def test_operating_trailer_complete_roundtrip_and_strip_restores_legacy():
    from az03_native.state_codec import (
        decode_state_with_trailer,
        encode_state_with_trailer,
    )
    legacy = b"legacy-state-bytes-0123456789"
    checkpoint = b"operating-checkpoint-bytes"
    combined = encode_state_with_trailer(legacy, checkpoint)
    assert combined[:len(legacy)] == legacy
    found_legacy, found_checkpoint = decode_state_with_trailer(combined)
    assert found_legacy == legacy
    assert found_checkpoint == checkpoint


def test_operating_trailer_partial_and_unknown_refuse_not_legacy():
    import pytest

    from az03_native.state_codec import (
        decode_state_with_trailer,
        encode_state_with_trailer,
    )
    legacy = b"legacy-state-bytes-0123456789"
    combined = encode_state_with_trailer(legacy, b"operating-checkpoint-bytes")
    with pytest.raises(ValueError):
        decode_state_with_trailer(combined[:-5])
    with pytest.raises(ValueError):
        decode_state_with_trailer(combined[:-1] + b"X")
    unknown = bytearray(combined)
    unknown[-12] = (unknown[-12] + 1) % 256
    with pytest.raises(ValueError):
        decode_state_with_trailer(bytes(unknown))


def test_fix_trailer_unknown_format_and_version_refuse_as_unknown():
    """A well-formed trailer with a different format string or version
    must refuse via the unknown branch, not via checksum/corruption."""
    import struct

    from az03_native.state_codec import (
        _TRAILER_FORMAT,
        _TRAILER_MAGIC,
        _trailer_text,
        decode_state_with_trailer,
    )
    legacy = b"legacy-state-bytes-0123456789"
    checkpoint = b"operating-checkpoint-bytes"
    import hashlib

    def build(fmt, version):
        body = (_trailer_text(fmt) + struct.pack("<i", version)
                + _trailer_text(checkpoint.hex())
                + _trailer_text(hashlib.sha256(checkpoint).hexdigest())
                + _trailer_text("COMMITTED"))
        return legacy + _TRAILER_MAGIC + struct.pack("<i", len(body)) + body

    with pytest.raises(ValueError, match="unknown"):
        decode_state_with_trailer(build("az03-state-operating-trailer-v2", 1))
    with pytest.raises(ValueError, match="unknown"):
        decode_state_with_trailer(build(_TRAILER_FORMAT, 2))
