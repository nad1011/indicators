"""ROUND4 Stage 4: trusted signed final-review workflow + release-evidence path.

Every evidence set built here is an explicitly labelled TEST FIXTURE.
Nothing in this file is real Observe evidence, and no fixture set is
presented as a real trading day. Real Observe evidence can only come
from the native writer running in a real MT5/Windows lane against the
bound broker account.

Adapter tests generate fresh keys inside the test (never a production
key, never committed outside this file). The certify-level tests reuse
the established test-observe ``review()`` helper, whose fixture private
key bytes are literally present in ``test_az03_native_observe.py`` --
that key id (``fixture-key-1``) must NEVER be provisioned as production
trust: anyone reading the test file holds its private half.

Covered here:

* A valid Ed25519 signature under the pinned key passes; a signature
  under any other key fails -- the verifier checks cryptography, not
  signature presence, and only against the pinned key.
* A signature over a different target hash fails, and a review whose
  signed identity field is tampered after signing fails even when the
  tampered value matches the expected hash -- the signature binds the
  exact retained target artifact hash, not a caller-chosen hash.
* An empty trust pin fails closed (production default: no key trusted).
* Caller ``now_utc`` cannot replace certification time: certification
  time comes from ``certify(now=...)`` or system UTC, a conflicting
  bundle value fails the calendar gate, and the certificate now records
  the certification UTC actually used (Stage 4 F2).
* Stage 4 F1: a review that passed against a descriptor hash no longer
  keeps its ``final_review`` gate passing when the descriptor does not
  name a valid retained target artifact (corrupted target bytes).
  The overall certificate already failed in that case; the gate itself
  must not report a pass on an unverified target hash.
"""

import base64
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from az03_native import observe as observe_module
from az03_native.certificate import certify
from az03_native.observe import evaluate_review

NOW = datetime(2026, 10, 28, 10, tzinfo=UTC)
FILES = {"a.mqh": "a" * 64, "b.mqh": "b" * 64}
TARGET_A = "a" * 64
TARGET_B = "b" * 64
BASE = 20000 * 86400  # server-epoch day boundary, shared with the broker tests


def _signed_review(private_key, *, identity_sha256, reviewer="stage4-reviewer-fixture"):
    """TEST FIXTURE: a strict az03-final-review-v1 document signed by ``private_key``."""
    document = {
        "schema": "az03-final-review-v1",
        "reviewer": reviewer,
        "date": "2026-10-28",
        "scope": "Stage 4 signed final review",
        "verdict": "approved",
        "signature_algorithm": "ed25519",
        "key_id": "stage4-key-1",
        "source_hashes": dict(FILES),
        "observation_identity_sha256": identity_sha256,
    }
    signed = b"az03-final-review-v1\n" + json.dumps(
        document, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode()
    document["signature"] = base64.b64encode(private_key.sign(signed)).decode("ascii")
    return document


def _pin(monkeypatch, private_key, *, reviewer="stage4-reviewer-fixture"):
    """TEST FIXTURE pin: only ``private_key``'s public half is trusted."""
    monkeypatch.setattr(observe_module, "TRUSTED_REVIEW_KEYS", {
        "stage4-key-1": (
            reviewer,
            private_key.public_key().public_bytes_raw(),
        ),
    })


def test_valid_ed25519_signature_passes(monkeypatch):
    """TEST FIXTURE control: a genuine signature under the pinned key passes."""
    key = Ed25519PrivateKey.generate()
    _pin(monkeypatch, key)
    review = _signed_review(key, identity_sha256=TARGET_A)
    assert evaluate_review(
        review, FILES, now=NOW, expected_identity_sha256=TARGET_A,
    )["status"] == "passed"


def test_wrong_key_signature_fails(monkeypatch):
    """TEST FIXTURE: a valid signature under a different key fails -- the
    verifier checks against the pinned key, not any signature."""
    pinned = Ed25519PrivateKey.generate()
    attacker = Ed25519PrivateKey.generate()
    _pin(monkeypatch, pinned)
    review = _signed_review(attacker, identity_sha256=TARGET_A)
    result = evaluate_review(review, FILES, now=NOW, expected_identity_sha256=TARGET_A)
    assert result["status"] == "failed"
    assert "verification failed" in result["reasons"][0]


def test_signature_over_different_target_hash_fails(monkeypatch):
    """TEST FIXTURE: a review signed over target hash A, verified against
    the retained target hash B, fails -- the signature must bind the
    exact retained target, not a self-declared hash."""
    key = Ed25519PrivateKey.generate()
    _pin(monkeypatch, key)
    review = _signed_review(key, identity_sha256=TARGET_A)
    result = evaluate_review(review, FILES, now=NOW, expected_identity_sha256=TARGET_B)
    assert result["status"] == "failed"
    assert "target identity hash" in result["reasons"][0]


def test_tampered_identity_field_fails_even_when_it_matches_expected(monkeypatch):
    """TEST FIXTURE: tampering the signed identity field after signing
    fails even when the tampered value equals the expected hash -- the
    signature covers the field, so a re-pointed review is not rescued
    by matching the new target."""
    key = Ed25519PrivateKey.generate()
    _pin(monkeypatch, key)
    review = _signed_review(key, identity_sha256=TARGET_A)
    review["observation_identity_sha256"] = TARGET_B
    result = evaluate_review(review, FILES, now=NOW, expected_identity_sha256=TARGET_B)
    assert result["status"] == "failed"
    assert "verification failed" in result["reasons"][0]


@pytest.mark.parametrize("field,value", [
    ("scope", "a different scope"),
    ("verdict", "rejected"),
    ("date", "2026-10-27"),
    ("source_hashes", {"a.mqh": "0" * 64, "b.mqh": "b" * 64}),
    ("reviewer", "another-reviewer-fixture"),
])
def test_tampered_review_bundle_fails(monkeypatch, field, value):
    """TEST FIXTURE: any post-signing change to the review bundle fails,
    because the signature covers the whole review except the signature."""
    key = Ed25519PrivateKey.generate()
    _pin(monkeypatch, key)
    review = _signed_review(key, identity_sha256=TARGET_A)
    review[field] = value
    assert evaluate_review(
        review, FILES, now=NOW, expected_identity_sha256=TARGET_A,
    )["status"] == "failed"


def test_tampered_signature_bytes_fail(monkeypatch):
    """TEST FIXTURE: flipping one signature byte (re-encoded canonically)
    fails cryptographic verification."""
    key = Ed25519PrivateKey.generate()
    _pin(monkeypatch, key)
    review = _signed_review(key, identity_sha256=TARGET_A)
    raw = bytearray(base64.b64decode(review["signature"]))
    raw[0] ^= 1
    review["signature"] = base64.b64encode(bytes(raw)).decode("ascii")
    result = evaluate_review(review, FILES, now=NOW, expected_identity_sha256=TARGET_A)
    assert result["status"] == "failed"
    assert "verification failed" in result["reasons"][0]


def test_empty_trust_pin_fails_closed(monkeypatch):
    """TEST FIXTURE: with the production-empty pin (no key trusted), even
    a cryptographically genuine signature fails -- there is no fallback
    to an unpinned or trusted-by-default path."""
    key = Ed25519PrivateKey.generate()
    monkeypatch.setattr(observe_module, "TRUSTED_REVIEW_KEYS", {})
    review = _signed_review(key, identity_sha256=TARGET_A)
    result = evaluate_review(review, FILES, now=NOW, expected_identity_sha256=TARGET_A)
    assert result["status"] == "failed"
    assert "not independently pinned" in result["reasons"][0]


def test_unpinned_key_id_fails(monkeypatch):
    """TEST FIXTURE: a genuine signature under a key id that is not pinned
    fails, even though the signature itself is valid."""
    key = Ed25519PrivateKey.generate()
    _pin(monkeypatch, key)
    review = _signed_review(key, identity_sha256=TARGET_A)
    review["key_id"] = "unpinned-key-fixture"
    # Re-signing under the unpinned id still must fail: the id is not pinned.
    signed = b"az03-final-review-v1\n" + json.dumps(
        {k: v for k, v in review.items() if k != "signature"},
        sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode()
    review["signature"] = base64.b64encode(key.sign(signed)).decode("ascii")
    result = evaluate_review(review, FILES, now=NOW, expected_identity_sha256=TARGET_A)
    assert result["status"] == "failed"
    assert "not independently pinned" in result["reasons"][0]


def _certify_bundle(tmp_path, monkeypatch):
    """TEST FIXTURE: full release manifest + retained target (cfg-1) with
    an Observe/broker bundle matching it, plus a signed final review.
    Returns (manifest, results, bundle). Adapted from the Stage 3
    builder; the HEAD snapshot supplies the contracts schema and frozen
    reference that the bd34aee tree's fetch scope lacks. Clock gates
    are not asserted here (fixture clock samples are dated for the
    certification moment, not the broker-era server epochs)."""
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
        REVIEW_FIXTURE_KEY,
        calendar_evidence_for_now,
        clock_samples,
        complete_fixture,
        migration_fixture,
        monitor_fixture,
        release_fixture,
        review,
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
    monkeypatch.setattr(observe_module, "TRUSTED_REVIEW_KEYS", {
        "fixture-key-1": (
            "independent-reviewer-fixture",
            REVIEW_FIXTURE_KEY.public_key().public_bytes_raw(),
        ),
    })

    def descriptor(path):
        return {
            "path": str(path.resolve()),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "size": path.stat().st_size,
        }

    manifest, results, files = release_fixture(tmp_path)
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
    observe_root = complete_fixture(tmp_path / "obs", identity)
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
        day["identity"] = identity
    sessions_root = write_sessions(tmp_path / "sessions", days)
    bundle = {
        "schema": "az03-observe-v1",
        "observe_root": str(observe_root),
        "expected": identity,
        "clock": {"samples": samples, "clock_map": CLOCK_MAP},
        "now_server": BASE + 176400,
        "now_utc": int(NOW.timestamp()),
        "calendar": calendar_evidence_for_now(),
        "migration": {"root": str(migration_root), "artifact": artifact},
        "monitor": {"root": str(migration_root), "binding": dict(migration_binding)},
        "broker_sessions_root": str(sessions_root),
        "review": review(files, manifest["observation_identity"]["sha256"]),
    }
    return manifest, results, bundle


def test_certify_final_review_passes_and_records_certification_utc(tmp_path, monkeypatch):
    """TEST FIXTURE control: a signed review over the retained target
    passes final_review, and the certificate records the certification
    UTC actually used (from certify(now=...), not from the bundle)."""
    manifest, results, bundle = _certify_bundle(tmp_path, monkeypatch)
    certificate = certify(manifest, results, bundle, now=NOW)
    assert certificate["coverage"]["final_review"]["status"] == "passed"
    assert certificate["certification_utc"] == int(NOW.timestamp())
    assert certificate["live_activation_allowed"] is False


def test_certify_final_review_fails_when_target_artifact_corrupted(tmp_path, monkeypatch):
    """TEST FIXTURE (Stage 4 F1): corrupting the retained target artifact
    bytes after the review was signed -- so the descriptor hash no
    longer names a valid target -- fails final_review, not just the
    overall certificate."""
    manifest, results, bundle = _certify_bundle(tmp_path, monkeypatch)
    Path(manifest["observation_identity"]["path"]).write_bytes(b"{}")
    certificate = certify(manifest, results, bundle, now=NOW)
    assert certificate["coverage"]["final_review"]["status"] == "failed"
    assert any(
        "target artifact invalid" in reason
        for reason in certificate["coverage"]["final_review"]["reasons"]
    )
    assert certificate["live_activation_allowed"] is False


def test_certify_caller_now_utc_conflict_fails_calendar_not_cert_time(tmp_path, monkeypatch):
    """TEST FIXTURE: a bundle now_utc one week before the certification
    time fails the calendar gate, while the recorded certification UTC
    stays at the certify(now=...) value -- the caller value never
    replaces certification time."""
    manifest, results, bundle = _certify_bundle(tmp_path, monkeypatch)
    bundle["now_utc"] -= 7 * 86400
    certificate = certify(manifest, results, bundle, now=NOW)
    adapters = certificate["artifact_bindings"]["observation"]["adapters"]
    assert adapters["calendar"]["status"] == "failed"
    assert any(
        "caller now_utc differs" in reason for reason in adapters["calendar"]["reasons"]
    )
    assert certificate["coverage"]["current_time_calendar"]["status"] == "failed"
    assert certificate["certification_utc"] == int(NOW.timestamp())
    assert certificate["live_activation_allowed"] is False


def test_certify_missing_caller_now_utc_still_uses_certification_time(tmp_path, monkeypatch):
    """TEST FIXTURE: with no bundle now_utc at all, the calendar adapter
    is still evaluated against certification time -- a missing caller
    value is ignored, not treated as certification time."""
    manifest, results, bundle = _certify_bundle(tmp_path, monkeypatch)
    del bundle["now_utc"]
    certificate = certify(manifest, results, bundle, now=NOW)
    adapters = certificate["artifact_bindings"]["observation"]["adapters"]
    assert adapters["calendar"]["status"] == "passed"
    assert certificate["certification_utc"] == int(NOW.timestamp())
