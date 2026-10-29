"""Literal native-byte contract. Synthetic fixtures never count as forward Observe."""

import hashlib
import json
import os
from pathlib import Path

import pytest

from az03_native import fixtures
from az03_native.observe import ObserveProducer, _canonical, _verify_chain, evaluate_observe

ROOT = Path(__file__).resolve().parents[1]
NAMES = (
    "manifest.json", "manifest.commit.json", "records.jsonl",
    "migration.receipt.json", "migration.receipt.commit.json",
)


def reference_artifacts(tmp_path):
    root = tmp_path / "state" / "observe-fixture"
    producer = ObserveProducer.create(
        root, binding={"server": "synthetic", "login": "1", "symbol": "NAS100", "magic": "2"},
        build_hash="a" * 64, config_id="synthetic-ệ\n", config_version="1",
        reference_hash="b" * 64,
        migration={"receipt_sha256": "c" * 64, "commit_sequence": 1, "commit_generation": 1},
        heartbeat_interval_seconds=60,
    )
    producer.start(1728000000, {
        "proof_id": "synthetic-clock", "map_id": "synthetic-map", "expires_server": 1728000600,
    })
    (root / "migration.receipt.json").write_bytes(b"synthetic-receipt")
    (root / "migration.receipt.commit.json").write_bytes(b"synthetic-marker")
    summary = root.parent / "native_summary.json"
    summary.write_text("{}")
    return {
        "artifacts": {"summary": {"path": str(summary)}},
        "observe_artifacts": {
            name: {"path": str(root / name),
                   "sha256": hashlib.sha256((root / name).read_bytes()).hexdigest()}
            for name in NAMES
        },
    }


def test_native_observe_artifact_reader_consumes_bound_literal_bytes(tmp_path):
    evidence = reference_artifacts(tmp_path)
    assert fixtures.validate_observe_artifacts(evidence)
    path = Path(evidence["observe_artifacts"]["records.jsonl"]["path"])
    path.write_bytes(path.read_bytes().replace(b"synthetic-clock", b"fabricated-clock"))
    assert not fixtures.validate_observe_artifacts(evidence)


def test_native_observe_artifact_reader_refuses_unretained_path(tmp_path):
    evidence = reference_artifacts(tmp_path)
    evidence["observe_artifacts"]["records.jsonl"]["path"] = str(tmp_path / "elsewhere")
    assert not fixtures.validate_observe_artifacts(evidence)


def assert_literal_native_observe(evidence):
    assert fixtures.validate_observe_artifacts(evidence)
    root = Path(evidence["observe_artifacts"]["manifest.json"]["path"]).parent
    manifest, records = _verify_chain(root)
    assert root.joinpath("manifest.json").read_bytes() == _canonical(manifest)
    assert root.joinpath("records.jsonl").read_bytes() == b"".join(
        _canonical(record) + b"\n" for record in records
    )
    assert "ệ\n" in manifest["config_id"]
    assert {record["kind"] for record in records} >= {
        "start", "heartbeat", "gap", "rollover", "accepted_setup", "stop",
    }
    assert len([record for record in records if record["kind"] == "accepted_setup"]) == 1
    assert records[-1]["kind"] == "stop"
    # This short synthetic protocol fixture must never pass the real coverage gate.
    expected = {key: manifest[key] for key in (
        "binding", "build_hash", "config_id", "config_version", "reference_hash", "migration",
    )}
    assert evaluate_observe(root, expected)["status"] != "passed"
    assert hashlib.sha256(root.joinpath("migration.receipt.json").read_bytes()).hexdigest() == (
        manifest["migration"]["receipt_sha256"]
    )


@pytest.mark.skipif(
    os.environ.get("AZ03_NATIVE_INTEGRATION") != "1", reason="guarded native fixture lane"
)
def test_actual_mql5_observe_bytes_are_consumed_by_python_verifier():
    from test_az03_native_runner import _run_fresh_native

    _run_fresh_native("observe")
    evidence = json.loads(
        (ROOT / ".tmp/az03-native-tests/latest-observe.json").read_text(encoding="utf-8-sig")
    )
    assert_literal_native_observe(evidence)
