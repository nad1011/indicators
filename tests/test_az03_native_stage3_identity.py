"""ROUND4 Stage 3: common-identity and Observe-contract regression tests.

Every evidence set built here is an explicitly labelled TEST FIXTURE.
Nothing in this file is real Observe evidence, and no fixture set is
presented as a real trading day. Real Observe evidence can only come
from the native writer running in a real MT5/Windows lane against the
bound broker account.

Covered here:

* The Python verifier and producer now refuse a duplicated accepted
  setup identity, matching the native writer (idempotent: one
  annotation per setup) and native Recover (duplicate refused).
  Before this stage the Python chain accepted a duplicate the native
  lane would reject.
* The certificate broker gate now fails when the broker session
  bundle's identity differs from the retained release target, even
  when the bundle agrees with the caller expected identity and its
  own adapter passes. Before this stage the broker gate stayed
  "passed" in that refusal path while the overall certificate failed
  through the other legs; the overall failure was already correct,
  but the broker gate's own status was misleading.
"""

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from az03_native.certificate import certify
from az03_native.observe import (
    ObserveProducer,
    _canonical,
    _digest,
    evaluate_observe,
)

BINDING = {"server": "fixture-broker", "login": "123", "symbol": "NAS100", "magic": "9713"}
BUILD = "a" * 64
REFERENCE = "b" * 64
MIGRATION = {"receipt_sha256": "c" * 64, "commit_sequence": 2, "commit_generation": 1}
BASE = 20000 * 86400  # server-epoch day boundary, shared with the broker tests
NOW = datetime(2026, 10, 28, 10, tzinfo=UTC)


def expected():
    return {
        "binding": BINDING,
        "build_hash": BUILD,
        "config_id": "cfg-1",
        "config_version": "1",
        "reference_hash": REFERENCE,
        "migration": MIGRATION,
    }


def clock(epoch):
    return {"proof_id": f"clock-{epoch}", "map_id": "map-1", "expires_server": epoch + 600}


def test_producer_refuses_duplicate_accepted_setup(tmp_path):
    """TEST FIXTURE: a second record for the same setup id is refused."""
    prod = ObserveProducer.create(tmp_path / "observe", **expected())
    prod.start(BASE, clock(BASE))
    prod.record_accepted_setup(BASE + 900, clock(BASE + 900), "setup-fixture-1")
    with pytest.raises(ValueError, match="duplicated"):
        prod.record_accepted_setup(BASE + 1800, clock(BASE + 1800), "setup-fixture-1")
    prod.record_accepted_setup(BASE + 1800, clock(BASE + 1800), "setup-fixture-2")
    prod.stop(BASE + 2700, clock(BASE + 2700))
    result = evaluate_observe(tmp_path / "observe", expected())
    assert result["status"] == "failed"  # coverage only; chain itself is valid
    assert "only 0 covered" in result["reasons"][0]


def test_reopened_producer_refuses_setup_from_before_restart(tmp_path):
    """TEST FIXTURE: reopening does not forget setup ids from the old session."""
    prod = ObserveProducer.create(tmp_path / "observe", **expected())
    prod.start(BASE, clock(BASE))
    prod.record_accepted_setup(BASE + 900, clock(BASE + 900), "setup-fixture-1")
    prod.stop(BASE + 1800, clock(BASE + 1800))
    reopened = ObserveProducer.open(tmp_path / "observe")
    reopened.resume(BASE + 2700, clock(BASE + 2700))
    with pytest.raises(ValueError, match="duplicated"):
        reopened.record_accepted_setup(BASE + 3600, clock(BASE + 3600), "setup-fixture-1")


def test_hand_built_duplicate_setup_chain_fails_verification(tmp_path):
    """TEST FIXTURE: a hostile chain with a recomputed hash chain and a
    duplicated setup id still fails, because the verifier (not just the
    producer) refuses the duplicate -- the same rule native Recover
    enforces on the preserved bytes."""
    prod = ObserveProducer.create(tmp_path / "observe", **expected())
    prod.start(BASE, clock(BASE))
    prod.record_accepted_setup(BASE + 900, clock(BASE + 900), "setup-fixture-1")
    prod.heartbeat(BASE + 1800, clock(BASE + 1800))
    records_path = tmp_path / "observe" / "records.jsonl"
    lines = records_path.read_bytes().splitlines()
    records = [json.loads(line) for line in lines]
    duplicate = {
        "schema": "az03-observe-v1",
        "sequence": len(records) + 1,
        "kind": "accepted_setup",
        "server_epoch": BASE + 2700,
        "binding": BINDING,
        "build_hash": BUILD,
        "config_id": "cfg-1",
        "config_version": "1",
        "reference_hash": REFERENCE,
        "migration": MIGRATION,
        "clock_proof_id": "clock-x",
        "clock_map_id": "map-1",
        "clock_expires_server": BASE + 3300,
        "prev_sha256": records[-1]["sha256"],
        "setup_id": "setup-fixture-1",
    }
    duplicate["sha256"] = _digest(_canonical(duplicate))
    with records_path.open("ab") as stream:
        stream.write(_canonical(duplicate) + b"\n")
    result = evaluate_observe(tmp_path / "observe", expected())
    assert result["status"] == "failed"
    assert any("duplicated" in reason for reason in result["reasons"])


def _certify_with_broker(tmp_path, monkeypatch, *, evidence_config_id):
    """TEST FIXTURE: full release manifest + target (config cfg-1) with an
    Observe/broker bundle built for ``evidence_config_id``.

    With cfg-1 the bundle matches the target and the broker gate passes.
    With cfg-2 the bundle agrees with caller expected identity and its
    own adapters pass, but it differs from the retained release target,
    so the common-identity refusal must now fail the broker gate too.
    Clock/calendar gates are not asserted here: the fixture clock
    samples are dated for the certification moment, not for the
    broker-era server epochs, so the clock gate fails in both cases
    and is irrelevant to the identity question.
    """
    from test_az03_native_broker_sessions import (
        BASE as BROKER_BASE,
    )
    from test_az03_native_broker_sessions import (
        CONFIG_VERSION,
        two_trading_days,
        write_sessions,
    )
    from test_az03_native_broker_sessions import (
        NOW as BROKER_NOW,
    )
    from test_az03_native_migration_strict import BINDING as migration_binding
    from test_az03_native_observe import (
        CLOCK_MAP,
        calendar_evidence_for_now,
        clock_samples,
        complete_fixture,
        migration_fixture,
        monitor_fixture,
        release_fixture,
    )

    from az03_native import contracts as contracts_module
    from az03_native.migration import REFERENCE_SHA256

    assert BROKER_BASE == BASE and BROKER_NOW == NOW
    snapshot = Path(__file__).resolve().parents[2] / "HEAD"
    schema_path = snapshot / "contracts" / "az03-native-v1.schema.json"
    reference_path = snapshot / ".tmp" / "az03-native-reference-final" / "manifest.json"
    assert schema_path.is_file() and reference_path.is_file(), (
        "fetch-scope snapshot files missing: contracts schema and frozen "
        "reference are required for the valid-manifest identity branch"
    )
    monkeypatch.setattr(contracts_module, "SCHEMA", schema_path)

    def descriptor(path):
        return {
            "path": str(path.resolve()),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "size": path.stat().st_size,
        }

    manifest, results, _files = release_fixture(tmp_path)
    manifest["binding"] = {k: migration_binding[k] for k in ("server", "login", "symbol")}
    manifest["binding"]["currency"] = "USD"
    manifest.update(
        reference_manifest=descriptor(reference_path), reference_hash=REFERENCE_SHA256,
    )
    target = {
        "schema": "az03-certification-identity-v1",
        "binding": dict(migration_binding),
        "build_hash": manifest["build_hash"],
        "reference_hash": REFERENCE_SHA256,
        "config_id": "cfg-1",
        "config_version": CONFIG_VERSION,
    }
    target_path = tmp_path / "identity.json"
    target_path.write_text(json.dumps(target), encoding="utf-8")
    manifest["observation_identity"] = descriptor(target_path)
    migration_root, artifact, _receipt = migration_fixture(
        tmp_path / "mig", build_hash=manifest["build_hash"],
    )
    raw = (migration_root / "migration.commit.json").read_bytes()
    identity = {k: v for k, v in target.items() if k != "schema"}
    identity["migration"] = {
        "receipt_sha256": hashlib.sha256(raw).hexdigest(),
        "commit_sequence": 2,
        "commit_generation": 1,
    }
    evidence_identity = dict(identity, config_id=evidence_config_id)
    observe_root = complete_fixture(tmp_path / "obs", evidence_identity)
    (observe_root / "migration.receipt.json").write_bytes(raw)
    (observe_root / "migration.receipt.commit.json").write_text(
        json.dumps({"schema": 1, "sha256": identity["migration"]["receipt_sha256"]}),
        encoding="utf-8",
    )
    monitor_fixture(tmp_path / "mon", identity, root=migration_root)
    samples = clock_samples()
    for sample in samples:
        sample.update(
            server_epoch=int(NOW.timestamp()) + 7200,
            reference_utc=int(NOW.timestamp()),
            local_msc=int(NOW.timestamp()) * 1000,
            reference_msc=int(NOW.timestamp()) * 1000,
        )
    days = two_trading_days()
    for day in days:
        day["identity"] = evidence_identity
    sessions_root = write_sessions(tmp_path / "sessions", days)
    bundle = {
        "schema": "az03-observe-v1",
        "observe_root": str(observe_root),
        "expected": evidence_identity,
        "clock": {"samples": samples, "clock_map": CLOCK_MAP},
        "now_server": BASE + 176400,
        "now_utc": int(NOW.timestamp()),
        "calendar": calendar_evidence_for_now(),
        "migration": {"root": str(migration_root), "artifact": artifact},
        "monitor": {"root": str(migration_root), "binding": dict(migration_binding)},
        "broker_sessions_root": str(sessions_root),
    }
    return certify(manifest, results, bundle, now=NOW)


def test_certify_broker_gate_passes_when_identity_matches_target(tmp_path, monkeypatch):
    """TEST FIXTURE control: matching broker identity still passes its gate."""
    certificate = _certify_with_broker(tmp_path, monkeypatch, evidence_config_id="cfg-1")
    adapters = certificate["artifact_bindings"]["observation"]["adapters"]
    assert adapters["broker_trading_days"]["status"] == "passed"
    assert certificate["coverage"]["broker_trading_days"]["status"] == "passed"
    assert certificate["coverage"]["observation"]["status"] == "passed"
    assert certificate["live_activation_allowed"] is False


def test_certify_broker_gate_fails_when_identity_differs_from_target(tmp_path, monkeypatch):
    """TEST FIXTURE: broker bundle matches caller expected identity (cfg-2)
    and its own adapter passes, but differs from the retained release
    target (cfg-1); the broker gate must fail with the common-identity
    refusal, not report a pass."""
    certificate = _certify_with_broker(tmp_path, monkeypatch, evidence_config_id="cfg-2")
    adapters = certificate["artifact_bindings"]["observation"]["adapters"]
    # The adapter itself passed against caller expected identity (cfg-2);
    # the gate fails only because of the release-target anchoring, so the
    # stored adapter record carries the failure and the identity that
    # caused it.
    assert adapters["broker_trading_days"]["status"] == "failed"
    assert adapters["broker_trading_days"]["details"]["identity"]["config_id"] == "cfg-2"
    assert certificate["coverage"]["broker_trading_days"]["status"] == "failed"
    assert any(
        "common identity refused" in reason
        for reason in certificate["coverage"]["broker_trading_days"]["reasons"]
    )
    assert certificate["status"] == "failed"
    assert certificate["live_activation_allowed"] is False
