"""ROUND6 Stage 3: verifier-source trust record, review age/revocation,
dependency pinning, and activation-reader trust checks.

Every key, record, and verifier tree built here is an explicitly
labelled TEST FIXTURE. Nothing here is real Observe evidence, and no
fixture key is production trust: production ``TRUSTED_REVIEW_KEYS``
stays empty until the user ceremony in docs/az03-mql5-ea.md is done,
and in particular ``fixture-key-1`` must never be provisioned.
"""

import base64
import copy
import json
import os
from datetime import UTC, datetime
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from az03_native import observe as observe_module
from az03_native import trust_record as tr
from az03_native.observe import evaluate_review

NOW = datetime(2026, 10, 28, 10, tzinfo=UTC)
FILES = {"a.mqh": "a" * 64, "b.mqh": "b" * 64}
TARGET_A = "a" * 64


def _signed_review(private_key, *, date="2026-10-28", key_id="stage3-key-1"):
    document = {
        "schema": "az03-final-review-v1",
        "reviewer": "stage3-reviewer-fixture",
        "date": date,
        "scope": "Stage 3 trust record review",
        "verdict": "approved",
        "signature_algorithm": "ed25519",
        "key_id": key_id,
        "source_hashes": dict(FILES),
        "observation_identity_sha256": TARGET_A,
    }
    signed = (
        b"az03-final-review-v1\n"
        + json.dumps(
            document,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
        ).encode()
    )
    document["signature"] = base64.b64encode(private_key.sign(signed)).decode("ascii")
    return document


def _pin(monkeypatch, private_key):
    monkeypatch.setattr(
        observe_module,
        "TRUSTED_REVIEW_KEYS",
        {
            "stage3-key-1": (
                "stage3-reviewer-fixture",
                private_key.public_key().public_bytes_raw(),
            ),
        },
    )


# --- Review max-age (FAIL, not pending) ---


def test_review_older_than_max_age_fails_even_with_valid_signature(monkeypatch):
    key = Ed25519PrivateKey.generate()
    _pin(monkeypatch, key)
    review = _signed_review(key, date="2026-07-01")
    result = evaluate_review(
        review,
        FILES,
        now=NOW,
        expected_identity_sha256=TARGET_A,
        max_age_days=90,
    )
    assert result["status"] == "failed"
    assert "older than the maximum age" in result["reasons"][0]


def test_review_within_max_age_passes(monkeypatch):
    key = Ed25519PrivateKey.generate()
    _pin(monkeypatch, key)
    review = _signed_review(key, date="2026-10-28")
    assert (
        evaluate_review(
            review,
            FILES,
            now=NOW,
            expected_identity_sha256=TARGET_A,
            max_age_days=90,
        )["status"]
        == "passed"
    )


def test_review_exactly_at_max_age_passes_and_one_day_over_fails(monkeypatch):
    key = Ed25519PrivateKey.generate()
    _pin(monkeypatch, key)
    # 2026-07-30 is exactly 90 days before 2026-10-28; 2026-07-29 is 91.
    assert (
        evaluate_review(
            _signed_review(key, date="2026-07-30"),
            FILES,
            now=NOW,
            expected_identity_sha256=TARGET_A,
            max_age_days=90,
        )["status"]
        == "passed"
    )
    assert (
        evaluate_review(
            _signed_review(key, date="2026-07-29"),
            FILES,
            now=NOW,
            expected_identity_sha256=TARGET_A,
            max_age_days=90,
        )["status"]
        == "failed"
    )


def test_review_without_max_age_keeps_old_behaviour(monkeypatch):
    key = Ed25519PrivateKey.generate()
    _pin(monkeypatch, key)
    review = _signed_review(key, date="2026-07-01")
    assert (
        evaluate_review(
            review,
            FILES,
            now=NOW,
            expected_identity_sha256=TARGET_A,
        )["status"]
        == "passed"
    )


# --- Revocation: revoked key fails even if signature verifies ---


def test_revoked_key_fails_even_with_valid_signature_and_pinned_key(monkeypatch):
    key = Ed25519PrivateKey.generate()
    _pin(monkeypatch, key)
    review = _signed_review(key)
    result = evaluate_review(
        review,
        FILES,
        now=NOW,
        expected_identity_sha256=TARGET_A,
        revoked_key_ids=("stage3-key-1",),
    )
    assert result["status"] == "failed"
    assert "revoked" in result["reasons"][0]


def test_non_revoked_key_passes_with_revocation_list_naming_another_key(monkeypatch):
    key = Ed25519PrivateKey.generate()
    _pin(monkeypatch, key)
    review = _signed_review(key)
    assert (
        evaluate_review(
            review,
            FILES,
            now=NOW,
            expected_identity_sha256=TARGET_A,
            revoked_key_ids=("some-other-key",),
        )["status"]
        == "passed"
    )


def test_pin_removal_fails_without_any_revocation_list(monkeypatch):
    key = Ed25519PrivateKey.generate()
    monkeypatch.setattr(observe_module, "TRUSTED_REVIEW_KEYS", {})
    review = _signed_review(key)
    result = evaluate_review(
        review,
        FILES,
        now=NOW,
        expected_identity_sha256=TARGET_A,
    )
    assert result["status"] == "failed"
    assert "not independently pinned" in result["reasons"][0]


# --- Trust record: build / verify / stale detection ---


def _verifier_tree(tmp_path, *, observe_text="x = 1\n"):
    root = tmp_path / "verifier"
    (root / "src" / "az03_native").mkdir(parents=True)
    (root / "src" / "az03_native" / "observe.py").write_text(observe_text, encoding="utf-8")
    (root / "src" / "az03_native" / "trust_record.py").write_text("y = 2\n", encoding="utf-8")
    (root / "scripts").mkdir()
    (root / "scripts" / "verify_az03_native_release.py").write_text("z = 3\n", encoding="utf-8")
    (root / "contracts").mkdir()
    (root / "contracts" / "az03-native-v1.schema.json").write_text("{}", encoding="utf-8")
    (root / "contracts" / "az03-verifier-dependencies.json").write_text(
        json.dumps(
            tr.load_dependency_lock(
                Path(__file__).resolve().parents[1]
                / "contracts"
                / "az03-verifier-dependencies.json",
            )
        ),
        encoding="utf-8",
    )
    (root / "pyproject.toml").write_text("[project]\n", encoding="utf-8")
    return root


def test_trust_record_build_and_verify_passes(tmp_path, monkeypatch):
    monkeypatch.setattr(observe_module, "TRUSTED_REVIEW_KEYS", {})
    root = _verifier_tree(tmp_path)
    record = tr.build_trust_record(root)
    assert record["schema"] == tr.SCHEMA
    assert record["review_key_ids"] == []
    assert tr.verify_trust_record(record, root)["status"] == "passed"


def test_trust_record_rejects_unknown_field_key_injection(tmp_path, monkeypatch):
    monkeypatch.setattr(observe_module, "TRUSTED_REVIEW_KEYS", {})
    root = _verifier_tree(tmp_path)
    record = tr.build_trust_record(root)
    record["public_key"] = "00" * 32
    assert tr.verify_trust_record(record, root)["status"] == "failed"
    record2 = tr.build_trust_record(root)
    record2["trusted_key"] = "injected"
    assert tr.verify_trust_record(record2, root)["status"] == "failed"


def test_trust_record_detects_stale_verifier_copy_with_removed_pin(tmp_path, monkeypatch):
    """Simulated stale copy: record built from tree A, verifier tree B
    differs in observe.py (the file carrying the pin). The recomputed
    hash differs from the recorded hash, so verification refuses --
    a stale copy cannot silently gain trust from a current record."""
    monkeypatch.setattr(observe_module, "TRUSTED_REVIEW_KEYS", {})
    root = _verifier_tree(tmp_path / "current")
    record = tr.build_trust_record(root)
    stale = _verifier_tree(tmp_path / "stale", observe_text="x = 1  # old pin still here\n")
    result = tr.verify_trust_record(record, stale)
    assert result["status"] == "failed"
    assert any("observe.py" in reason or "verifier" in reason for reason in result["reasons"])


def test_trust_record_detects_changed_file_and_missing_file(tmp_path, monkeypatch):
    monkeypatch.setattr(observe_module, "TRUSTED_REVIEW_KEYS", {})
    root = _verifier_tree(tmp_path)
    record = tr.build_trust_record(root)
    (root / "src" / "az03_native" / "trust_record.py").write_text("y = 99\n", encoding="utf-8")
    assert tr.verify_trust_record(record, root)["status"] == "failed"
    root2 = _verifier_tree(tmp_path / "second")
    record2 = tr.build_trust_record(root2)
    (root2 / "scripts" / "verify_az03_native_release.py").unlink()
    assert tr.verify_trust_record(record2, root2)["status"] == "failed"


def test_trust_record_key_ids_must_match_current_pin(tmp_path, monkeypatch):
    key = Ed25519PrivateKey.generate()
    _pin(monkeypatch, key)
    root = _verifier_tree(tmp_path)
    record = tr.build_trust_record(root)
    assert record["review_key_ids"] == ["stage3-key-1"]
    assert tr.verify_trust_record(record, root)["status"] == "passed"
    # Pin removed in the current source, but the record still names it.
    monkeypatch.setattr(observe_module, "TRUSTED_REVIEW_KEYS", {})
    assert tr.verify_trust_record(record, root)["status"] == "failed"


def test_trust_record_approved_hash_must_match_both(tmp_path, monkeypatch):
    monkeypatch.setattr(observe_module, "TRUSTED_REVIEW_KEYS", {})
    root = _verifier_tree(tmp_path)
    record = tr.build_trust_record(root)
    approved = record["verifier_source_sha256"]
    assert (
        tr.verify_trust_record(record, root, approved_verifier_source_sha256=approved)["status"]
        == "passed"
    )
    assert (
        tr.verify_trust_record(
            record,
            root,
            approved_verifier_source_sha256="0" * 64,
        )["status"]
        == "failed"
    )
    tampered = copy.deepcopy(record)
    tampered["verifier_source_sha256"] = "0" * 64
    assert (
        tr.verify_trust_record(
            tampered,
            root,
            approved_verifier_source_sha256=approved,
        )["status"]
        == "failed"
    )


def test_trust_record_never_reads_environment_for_trust(tmp_path, monkeypatch):
    monkeypatch.setattr(observe_module, "TRUSTED_REVIEW_KEYS", {})
    monkeypatch.setenv("AZ03_TRUSTED_KEY", "00" * 32)
    monkeypatch.setenv("AZ03_TRUST_RECORD", "forged")
    root = _verifier_tree(tmp_path)
    record = tr.build_trust_record(root)
    # Environment values change nothing: an empty-pin record still
    # verifies against its own tree, and a forged record still fails.
    assert tr.verify_trust_record(record, root)["status"] == "passed"
    forged = copy.deepcopy(record)
    forged["verifier_source_sha256"] = "f" * 64
    assert tr.verify_trust_record(forged, root)["status"] == "failed"


# --- Dependency pinning: refusal, not warning ---


def _lock():
    return {
        "schema": tr.DEPENDENCY_LOCK_SCHEMA,
        "packages": [
            {
                "name": "cryptography",
                "pinned": "==50.0.2",
                "required_for": "Ed25519",
                "declared_in": "pyproject.toml",
            },
        ],
    }


def test_dependency_mismatch_refuses():
    assert (
        tr.check_verifier_dependencies(_lock(), installed={"cryptography": "50.0.2"})["status"]
        == "passed"
    )
    result = tr.check_verifier_dependencies(_lock(), installed={"cryptography": "44.0.0"})
    assert result["status"] == "failed"
    assert "mismatch" in result["reasons"][0]
    assert tr.check_verifier_dependencies(_lock(), installed={})["status"] == "failed"


def test_dependency_lock_file_is_strict_and_pinned():
    lock_path = (
        Path(__file__).resolve().parents[1] / "contracts" / "az03-verifier-dependencies.json"
    )
    lock = tr.load_dependency_lock(lock_path)
    assert lock["schema"] == tr.DEPENDENCY_LOCK_SCHEMA
    names = [package["name"] for package in lock["packages"]]
    assert names == ["cryptography"]
    assert lock["packages"][0]["pinned"].startswith("==")
    assert (
        tr.check_verifier_dependencies(lock, installed={"cryptography": "50.0.2"})["status"]
        == "passed"
    )


# --- Activation reader: only verified release record + trust record ---


def _passed_certificate():
    # ROUND8 Stage 2: the activation reader now requires the
    # production review-age stamp (90 days); a minimal certificate
    # without it is refused, so the passing fixture carries it.
    return {
        "status": "passed",
        "live_activation_allowed": True,
        "review_max_age_days": 90,
        "artifact_bindings": {},
    }


def _activation_inputs(tmp_path, monkeypatch, *, certificate=None):
    monkeypatch.setattr(observe_module, "TRUSTED_REVIEW_KEYS", {})
    root = _verifier_tree(tmp_path)
    record = tr.build_trust_record(root)
    return root, record, certificate or _passed_certificate()


def test_activation_reader_passes_with_certificate_and_trust_and_deps(tmp_path, monkeypatch):
    root, record, certificate = _activation_inputs(tmp_path, monkeypatch)
    result = tr.check_activation_inputs(
        certificate, record, root, dependency_lock=_lock(), installed={"cryptography": "50.0.2"}
    )
    assert result["status"] == "passed"


def test_activation_reader_refuses_trust_mismatch(tmp_path, monkeypatch):
    root, record, certificate = _activation_inputs(tmp_path, monkeypatch)
    (root / "src" / "az03_native" / "observe.py").write_text("stale\n", encoding="utf-8")
    result = tr.check_activation_inputs(
        certificate, record, root, dependency_lock=_lock(), installed={"cryptography": "50.0.2"}
    )
    assert result["status"] == "failed"
    assert any("trust record" in reason for reason in result["reasons"])


def test_activation_reader_refuses_bundle_supplied_key_and_flag(tmp_path, monkeypatch):
    root, record, certificate = _activation_inputs(tmp_path, monkeypatch)
    # A bundle that tries to supply its own key/flag as trust: the
    # trust record strict field set refuses it, and the certificate
    # check never reads bundle fields at all.
    bundle_supplied = copy.deepcopy(record)
    bundle_supplied["public_key"] = "00" * 32
    result = tr.check_activation_inputs(
        certificate,
        bundle_supplied,
        root,
        dependency_lock=_lock(),
        installed={"cryptography": "50.0.2"},
    )
    assert result["status"] == "failed"
    # A truthy-but-not-True live flag is not a passed certificate.
    fake_cert = {"status": "passed", "live_activation_allowed": 1}
    result = tr.check_activation_inputs(
        fake_cert, record, root, dependency_lock=_lock(), installed={"cryptography": "50.0.2"}
    )
    assert result["status"] == "failed"
    pending_cert = {"status": "pending", "live_activation_allowed": False}
    result = tr.check_activation_inputs(
        pending_cert, record, root, dependency_lock=_lock(), installed={"cryptography": "50.0.2"}
    )
    assert result["status"] == "failed"


def test_activation_reader_refuses_without_dependency_lock(tmp_path, monkeypatch):
    root, record, certificate = _activation_inputs(tmp_path, monkeypatch)
    result = tr.check_activation_inputs(certificate, record, root)
    assert result["status"] == "failed"
    assert any("dependency lock required" in reason for reason in result["reasons"])


def test_activation_reader_refuses_dependency_mismatch(tmp_path, monkeypatch):
    root, record, certificate = _activation_inputs(tmp_path, monkeypatch)
    result = tr.check_activation_inputs(
        certificate, record, root, dependency_lock=_lock(), installed={"cryptography": "44.0.0"}
    )
    assert result["status"] == "failed"


def test_verify_script_trust_option(tmp_path, monkeypatch):
    """The CLI with --trust-record refuses a mismatched record (exit 1)
    and, without it, reports activation_trust as not_checked."""
    import subprocess
    import sys

    monkeypatch.setattr(observe_module, "TRUSTED_REVIEW_KEYS", {})
    root = _verifier_tree(tmp_path)
    record = tr.build_trust_record(root)
    record_path = tmp_path / "record.json"
    record_path.write_text(json.dumps(record), encoding="utf-8")
    script = Path(__file__).resolve().parents[1] / "scripts" / "verify_az03_native_release.py"
    # Minimal manifest/results/observation that certify() will refuse
    # (pending/failed), so the CLI path itself is exercised without
    # needing a full release bundle; the trust branch is tested
    # directly in check_activation_inputs tests above, and here we
    # assert only that a trust-input failure is exit 1, not a crash.
    manifest = tmp_path / "manifest.json"
    manifest.write_text("{}", encoding="utf-8")
    results = tmp_path / "results.json"
    results.write_text("[]", encoding="utf-8")
    observation = tmp_path / "observation.json"
    observation.write_text("{}", encoding="utf-8")
    env = dict(os.environ)
    env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1] / "src")
    proc = subprocess.run(
        [
            sys.executable,
            str(script),
            "--manifest",
            str(manifest),
            "--results",
            str(results),
            "--observation",
            str(observation),
            "--trust-record",
            str(record_path),
            "--verifier-root",
            str(root),
        ],
        capture_output=True,
        text=True,
        env=env,
        timeout=60,
    )
    assert proc.returncode == 1
    assert "activation_trust" in proc.stdout


def test_verify_trust_refuses_root_other_than_executing_checkout(tmp_path, monkeypatch, capsys):
    """A copied approved tree cannot stand in for the code actually executing.

    Certificate/trust calls are sentinels here, not release evidence.
    Refusal must precede both, even if the other tree has identical bytes.
    """
    import importlib.util

    script = Path(__file__).resolve().parents[1] / "scripts/verify_az03_native_release.py"
    spec = importlib.util.spec_from_file_location("az03_verify_cli_root_test", script)
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)

    def unexpected(*args, **kwargs):
        raise AssertionError("different verifier tree must refuse before verification")

    monkeypatch.setattr(cli, "certify", unexpected)
    monkeypatch.setattr(cli, "check_activation_inputs", unexpected)
    manifest, results, observation = (
        tmp_path / name for name in ("manifest", "results", "observation")
    )
    for path, value in ((manifest, {}), (results, []), (observation, {})):
        path.write_text(json.dumps(value), encoding="utf-8")
    args = ["--manifest", str(manifest), "--results", str(results),
            "--observation", str(observation), "--trust-record", str(tmp_path / "trust.json"),
            "--verifier-root", str(tmp_path / "other-checkout")]
    assert cli.main(args) == 1
    output = json.loads(capsys.readouterr().out)
    assert output["activation_trust"]["status"] == "failed"
    assert "executing checkout" in output["activation_trust"]["reasons"][0]
