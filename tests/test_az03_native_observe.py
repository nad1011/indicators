"""Task 15: Observe producer, genuine adapters, certificate wiring, activation.

Every evidence set built here is an explicitly labelled TEST FIXTURE.
Nothing in this file is real Observe evidence, and no fixture set is
presented as a real trading day, rollover, or accepted setup. Real
Observe evidence can only come from a real MT5/Windows lane.
"""

import base64
import copy
import hashlib
import json
import os
import struct
from datetime import UTC, datetime
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

import az03_native.observe as observe_module
from az03_native.certificate import certify
from az03_native.observe import (
    DAY_SECONDS,
    ObserveProducer,
    _complete_days,
    _verify_chain,
    evaluate_calendar,
    evaluate_clock,
    evaluate_migration,
    evaluate_monitor,
    evaluate_observe,
    evaluate_operating_coverage,
    evaluate_review,
    request_activation,
)
from az03_native.service_contracts import parse_calendar

BINDING = {"server": "fixture-broker", "login": "123", "symbol": "NAS100", "magic": "9713"}
BUILD = "a" * 64
REFERENCE = "b" * 64
MIGRATION = {"receipt_sha256": "c" * 64, "commit_sequence": 2, "commit_generation": 1}
CONFIG_ID = "cfg-1"
CONFIG_VERSION = "1"
BASE = 20000 * 86400  # a server-epoch day boundary, for day-bucket tests
NOW = datetime(2026, 10, 28, 10, tzinfo=UTC)
# Public, deterministic TEST FIXTURE key. Never a production reviewer key.
REVIEW_FIXTURE_KEY = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))


@pytest.fixture(autouse=True)
def fixture_reviewer_pin(monkeypatch):
    monkeypatch.setattr(observe_module, "TRUSTED_REVIEW_KEYS", {
        "fixture-key-1": (
            "independent-reviewer-fixture", REVIEW_FIXTURE_KEY.public_key().public_bytes_raw(),
        ),
    }, raising=False)


def clock(server_epoch):
    return {
        "proof_id": f"clock-{server_epoch}",
        "map_id": "map-1",
        "expires_server": server_epoch + 600,
    }


def producer(tmp_path, interval=900, identity=None):
    identity = identity or expected()
    return ObserveProducer.create(
        tmp_path / "observe",
        **identity,
        heartbeat_interval_seconds=interval,
    )


def expected():
    return {
        "binding": BINDING,
        "build_hash": BUILD,
        "config_id": CONFIG_ID,
        "config_version": CONFIG_VERSION,
        "reference_hash": REFERENCE,
        "migration": MIGRATION,
    }


def complete_fixture(tmp_path, identity=None):
    """TEST FIXTURE: 2 complete server days, 1 rollover, 1 accepted setup."""
    prod = producer(tmp_path, identity=identity)
    prod.start(BASE, clock(BASE))
    for step in range(1, 193):
        epoch = BASE + step * 900
        prod.heartbeat(epoch, clock(epoch))
        if epoch == BASE + 86400:
            prod.record_rollover(epoch, clock(epoch))
        if epoch == BASE + 86400 + 3600:
            prod.record_accepted_setup(epoch, clock(epoch), "setup-fixture-1")
    prod.stop(BASE + 192 * 900, clock(BASE + 192 * 900))
    return tmp_path / "observe"


def test_producer_complete_fixture_passes_coverage(tmp_path):
    root = complete_fixture(tmp_path)
    result = evaluate_observe(root, expected())
    assert result["status"] == "passed"
    assert result["details"]["complete_day_count"] == 2
    assert result["details"]["rollover_count"] == 1
    assert result["details"]["accepted_setup_in_complete_day_count"] == 1


def test_producer_refuses_expired_clock_and_backwards_epoch(tmp_path):
    prod = producer(tmp_path)
    prod.start(BASE, clock(BASE))
    with pytest.raises(ValueError, match="expired"):
        prod.heartbeat(BASE + 900, {"proof_id": "x", "map_id": "m", "expires_server": BASE + 900})
    with pytest.raises(ValueError, match="backwards"):
        prod.heartbeat(BASE - 1, clock(BASE - 1))
    with pytest.raises(ValueError, match="binding"):
        ObserveProducer.create(
            tmp_path / "other",
            binding={"server": "x"},
            build_hash=BUILD,
            config_id=CONFIG_ID,
            config_version=CONFIG_VERSION,
            reference_hash=REFERENCE,
            migration=MIGRATION,
        )


def test_producer_restart_records_gap_not_silent_fill(tmp_path):
    prod = producer(tmp_path)
    prod.start(BASE, clock(BASE))
    prod.heartbeat(BASE + 900, clock(BASE + 900))
    resumed = ObserveProducer.open(tmp_path / "observe")
    resumed.resume(BASE + 7200, clock(BASE + 7200))
    _, records = _verify_chain(tmp_path / "observe")
    kinds = [r["kind"] for r in records]
    assert kinds == ["start", "heartbeat", "gap", "start"]
    gap = records[2]
    assert gap["reason"] == "restart_unclosed"
    assert (gap["gap_from_server"], gap["gap_to_server"]) == (BASE + 900, BASE + 7200)
    assert records[3]["restarted"] is True
    # The gapped day cannot count as complete.
    assert evaluate_observe(tmp_path / "observe", expected())["status"] == "failed"


def test_producer_clean_restart_has_no_gap_record(tmp_path):
    prod = producer(tmp_path)
    prod.start(BASE, clock(BASE))
    prod.stop(BASE + 900, clock(BASE + 900))
    resumed = ObserveProducer.open(tmp_path / "observe")
    resumed.resume(BASE + 1800, clock(BASE + 1800))
    _, records = _verify_chain(tmp_path / "observe")
    assert [r["kind"] for r in records] == ["start", "stop", "start"]
    assert records[2]["restarted"] is True


def test_gap_ended_root_reopens_but_never_gains_restart_gap_coverage(tmp_path):
    prod = producer(tmp_path)
    prod.start(BASE, clock(BASE))
    prod.record_gap(BASE, BASE + 900, "interrupted", clock(BASE + 900))
    # A trailing gap is resumable state, never final certification evidence.
    with pytest.raises(ValueError, match="ends with a gap"):
        _verify_chain(tmp_path / "observe")
    reopened = ObserveProducer.open(tmp_path / "observe", expected=expected())
    resumed_epoch = BASE + DAY_SECONDS + 60
    reopened.resume(resumed_epoch, clock(resumed_epoch))
    for step in range(1, 193):
        epoch = resumed_epoch + step * 900
        reopened.heartbeat(epoch, clock(epoch))
        if step == 96:
            reopened.record_rollover(epoch, clock(epoch))
        if step == 4:
            reopened.record_accepted_setup(epoch, clock(epoch), "gap-day-setup")
    _, records = _verify_chain(tmp_path / "observe")
    assert [record["kind"] for record in records[:3]] == ["start", "gap", "start"]
    assert records[2]["restarted"] is True
    result = evaluate_observe(tmp_path / "observe", expected())
    assert result["status"] == "failed"
    # The first resumed day overlaps the outage, even though its first
    # heartbeat is within the normal 1800-second day-edge tolerance.
    assert result["details"]["complete_days"] == [BASE + 2 * DAY_SECONDS]
    assert result["details"]["accepted_setup_in_complete_day_count"] == 0


def test_reopened_pending_gap_requires_resume_and_hostile_chain_keeps_outage(tmp_path):
    prod = producer(tmp_path)
    prod.start(BASE - 1800, clock(BASE - 1800))
    prod.record_gap(BASE - 1800, BASE - 300, "persisted", clock(BASE - 300))
    reopened = ObserveProducer.open(tmp_path / "observe")
    with pytest.raises(ValueError, match="resume"):
        reopened.heartbeat(BASE + 600, clock(BASE + 600))
    # The verifier cannot trust API discipline. A hostile chain can put
    # annotations before its first recovered heartbeat, without resume().
    specs = [
        ("start", BASE - 1800, {"restarted": False}),
        ("gap", BASE - 300, {"gap_from_server": BASE - 1800,
                             "gap_to_server": BASE - 300, "reason": "persisted"}),
        ("rollover", BASE - 300, {}),
    ]
    for day in range(2):
        for offset in range(600, DAY_SECONDS, 900):
            specs.append(("heartbeat", BASE + day * DAY_SECONDS + offset, {}))
            if day == 1 and offset == 600:
                specs.append(("accepted_setup", BASE + DAY_SECONDS + 600,
                              {"setup_id": "after-outage"}))
    specs.append(("stop", BASE + 2 * DAY_SECONDS, {}))
    result = evaluate_observe(_craft_observe(tmp_path, specs, "hostile-gap"), expected())
    assert result["status"] == "failed"
    assert result["details"]["complete_days"] == [BASE + DAY_SECONDS]


def test_producer_chain_tamper_and_wrong_identity_refuse(tmp_path):
    root = complete_fixture(tmp_path)
    lines = (root / "records.jsonl").read_bytes().splitlines()
    tampered = json.loads(lines[5])
    tampered["clock_proof_id"] = "tampered-proof"
    lines[5] = json.dumps(tampered, sort_keys=True, separators=(",", ":")).encode()
    (root / "records.jsonl").write_bytes(b"\n".join(lines) + b"\n")
    result = evaluate_observe(root, expected())
    assert result["status"] == "failed"
    assert any("digest" in r or "chain" in r for r in result["reasons"])
    wrong = expected()
    wrong["build_hash"] = "d" * 64
    assert evaluate_observe(complete_fixture(tmp_path / "second"), wrong)["status"] == "failed"
    with pytest.raises(ValueError):
        ObserveProducer.open(root, expected=wrong)


def test_gapped_day_and_sparse_day_do_not_count(tmp_path):
    # Sparse heartbeats: a day with a 3600 s internal hole (max gap 1860).
    prod = producer(tmp_path)
    prod.start(BASE, clock(BASE))
    epoch = BASE
    while epoch < BASE + 86400:
        epoch += 900
        if BASE + 3600 <= epoch <= BASE + 7200:
            continue
        prod.heartbeat(epoch, clock(epoch))
    result = evaluate_observe(tmp_path / "observe", expected())
    assert result["status"] == "failed"
    assert result["details"]["complete_day_count"] == 0
    # Heartbeats interrupted by a chronologically appended gap record:
    # the overlapped day cannot count as complete.
    prod2 = producer(tmp_path / "gapped")
    prod2.start(BASE, clock(BASE))
    for step in range(1, 5):
        prod2.heartbeat(BASE + step * 900, clock(BASE + step * 900))
    prod2.record_gap(BASE + 3600, BASE + 7200, "operator_gap", clock(BASE + 7200))
    for step in range(9, 97):
        prod2.heartbeat(BASE + step * 900, clock(BASE + step * 900))
    gapped = evaluate_observe(tmp_path / "gapped" / "observe", expected())
    assert gapped["details"]["complete_day_count"] == 0


def test_synthetic_rollover_only_and_no_setup_fail(tmp_path):
    prod = producer(tmp_path)
    prod.start(BASE, clock(BASE))
    prod.record_rollover(BASE + 900, clock(BASE + 900))
    result = evaluate_observe(tmp_path / "observe", expected())
    assert result["status"] == "failed"
    assert "no accepted setup record" in result["reasons"]


# --- Clock adapter ---

CLOCK_MAP = {
    "verified": True,
    "id": "map-1",
    "map_version": "1",
    "evidence_id": ["ev-1", "ev-2"],
    "offset_seconds": 7200,
    "rows": [
        {
            "server_from": 1700000000,
            "server_until": 1800000000,
            "utc_from": 1699992800,
            "utc_until": 1799992800,
            "offset_seconds": 7200,
            "provenance": "fixture",
            "version": "1",
        }
    ],
}


def clock_samples():
    samples = []
    for source in ("cloudflare_trace", "google_generate_204"):
        samples.append(
            {
                "source": source,
                "cached": False,
                "duration_msc": 100,
                "server_epoch": 1728000000,
                "reference_utc": 1727992800,
                "local_msc": 1727992800000,
                "reference_msc": 1727992800000,
            }
        )
    return samples


def test_clock_adapter_passes_and_refuses_flags_and_expiry():
    result = evaluate_clock({"samples": clock_samples(), "clock_map": CLOCK_MAP})
    assert result["status"] == "passed"
    assert result["details"]["proof_id"] == "az03-clock-1728000000-map-1"
    assert evaluate_clock({"verified": True})["status"] == "failed"
    assert evaluate_clock({"samples": [], "clock_map": CLOCK_MAP})["status"] == "failed"
    cached = clock_samples()
    cached[0]["cached"] = True
    assert evaluate_clock({"samples": cached, "clock_map": CLOCK_MAP})["status"] == "failed"
    assert (
        evaluate_clock(
            {"samples": clock_samples(), "clock_map": CLOCK_MAP}, now_server=1728000601
        )["status"]
        == "failed"
    )


# --- Calendar adapter ---

def calendar_evidence():
    monday = 1792444800  # 2026-10-26 00:00 UTC Monday (multiple of 86400, weekday Monday)
    # 2026-10-26 is a Monday: verify via datetime in the test itself.
    assert datetime.fromtimestamp(monday, UTC).weekday() == 0
    event_time = datetime.fromtimestamp(monday + 3600, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    body = json.dumps(
        [
            {"title": "USD event", "country": "USD", "date": event_time, "impact": "High"},
            {"title": "EUR event", "country": "EUR", "date": event_time, "impact": "High"},
        ]
    )
    return dict(parse_calendar(body, monday + 1000), raw_body=body, http_status=200)


def test_calendar_adapter_passes_and_refuses_stale_and_flag():
    evidence = calendar_evidence()
    assert evaluate_calendar(evidence, now_utc=evidence["from_utc"] + 2000)["status"] == "passed"
    flagged = evaluate_calendar({"covered": True}, now_utc=evidence["from_utc"] + 2000)
    assert flagged["status"] == "failed"
    assert evaluate_calendar(evidence, now_utc=evidence["until_utc"] + 1)["status"] == "failed"
    tampered = dict(evidence, week_id="ff-week-1900-01-01")
    assert evaluate_calendar(tampered, now_utc=evidence["from_utc"] + 2000)["status"] == "failed"


def test_calendar_requires_raw_feed_and_rejects_minted_high_event():
    evidence = calendar_evidence()
    parsed_only = {k: v for k, v in evidence.items() if k not in ("raw_body", "http_status")}
    assert evaluate_calendar(parsed_only, now_utc=evidence["from_utc"] + 2000)["status"] == "failed"
    # Keep a genuine parsed High window, but the actual feed says Medium.
    # A conforming event id and +/-120s window cannot substitute for parsing.
    body = json.dumps([{
        "country": "USD", "impact": "Medium",
        "date": datetime.fromtimestamp(evidence["from_utc"] + 3600, UTC).isoformat(),
    }])
    forged = dict(evidence, raw_body=body, http_status=200)
    result = evaluate_calendar(forged, now_utc=evidence["from_utc"] + 2000)
    assert result["status"] == "failed"


# --- Migration adapter (real verify_native_commit over fixture files) ---

def _text(value):
    raw = value.encode()
    return struct.pack("<i", len(raw)) + raw


def migration_fixture(tmp_path, *, build_hash=None):
    from test_az03_native_migration_receipt import checkpoint as receipt_checkpoint
    from test_az03_native_migration_receipt import record as receipt_record
    from test_az03_native_migration_receipt import save as receipt_save
    from test_az03_native_migration_strict import BINDING as STRICT_BINDING

    from az03_native import migration as migration_module

    artifact = {
        "binding": dict(STRICT_BINDING),
        "source_home": str(tmp_path / "home"),
        "hash": "e" * 64,
        "source_archive_sha256": "f" * 64,
        "projection_sha256": "a" * 64,
        "projection": {
            "last_close": {
                "original": {"close": "orig"},
                "utc_text": "2026-10-27T10:00:00+00:00",
                "utc_epoch": 1793095200,
                "server_epoch": 1793106300,
                "clock_map_id": "map-1",
                "clock_map_sha256": "d" * 64,
            }
        },
    }
    root = tmp_path / "native-root"
    root.mkdir(parents=True)
    tail = receipt_checkpoint(artifact)
    (root / "migration.checkpoint.bin").write_bytes(tail)
    first, _ = receipt_record(1, 1, _text("preimport"))
    second, payload = receipt_record(2, 1, tail)
    (root / "journal.bin").write_bytes(first + second)
    receipt = {
        "schema": "az03.migration.commit.v1",
        "state": "committed_native",
        "mode": "Observe",
        "binding": dict(STRICT_BINDING),
        "source_home": artifact["source_home"],
        "artifact_hash": artifact["hash"],
        "reference_sha256": migration_module.REFERENCE_SHA256,
        "source_archive_sha256": artifact["source_archive_sha256"],
        "projection_sha256": artifact["projection_sha256"],
        "build_hash": build_hash or "b" * 64,
        "owner_generation": 1,
        "journal_sequence": 2,
        "commit_sequence": 2,
        "commit_generation": 1,
        "journal_payload_sha256": hashlib.sha256(payload).hexdigest(),
        "checkpoint_sha256": hashlib.sha256(tail).hexdigest(),
    }
    digest = receipt_save(root, "migration.commit.json", receipt)
    receipt_save(
        root,
        "migration.commit.json.commit",
        {"schema": 1, "sha256": digest, "sequence": 2, "owner_generation": 1},
    )
    snapshot = {
        "schema": 1,
        "sequence": 2,
        "owner_generation": 1,
        "publication_sequence": 1,
        "published_uptime_msc": 100,
        "binding": dict(STRICT_BINDING),
        "build_hash": build_hash or "b" * 64,
        "reference_hash": migration_module.REFERENCE_SHA256,
        "effective_mode": "Observe",
        "positions": [],
        "account_positions": [],
        "orders": [],
        "intents": [],
        "account": {"complete": True, "connected": True, "snapshot_digest": "c" * 64},
    }
    digest = receipt_save(root, "snapshot.json", snapshot)
    receipt_save(
        root,
        "snapshot.commit.json",
        {"schema": 1, "sha256": digest, "sequence": 2, "owner_generation": 1,
         "publication_sequence": 1},
    )
    for path in root.iterdir():
        os.utime(path, (NOW.timestamp(), NOW.timestamp()))
    return root, artifact, receipt


def test_migration_adapter_passes_real_receipt_and_refuses_tamper(tmp_path):
    root, artifact, _ = migration_fixture(tmp_path)
    result = evaluate_migration(root, artifact, now=NOW)
    assert result["status"] == "passed"
    assert result["details"]["commit_sequence"] == 2
    tampered = copy.deepcopy(artifact)
    tampered["hash"] = "0" * 64
    assert evaluate_migration(root, tampered, now=NOW)["status"] == "failed"
    assert evaluate_migration(tmp_path / "missing", artifact, now=NOW)["status"] == "failed"
    # A self-declared migration claim is not evidence.
    assert evaluate_migration({"committed": True}, artifact, now=NOW)["status"] == "failed"


# --- Monitor adapter ---

def monitor_fixture(tmp_path, identity=None, *, root=None):
    from test_az03_native_migration_receipt import save as receipt_save

    identity = identity or expected()
    root = root or tmp_path / "monitor-root"
    root.mkdir(parents=True, exist_ok=True)
    snapshot = {
        "schema": 1,
        "sequence": 2,
        "owner_generation": 1,
        "publication_sequence": 1,
        "published_uptime_msc": 100,
        **{k: v for k, v in identity.items() if k != "migration"},
        "effective_mode": "Observe",
        "positions": [],
        "account_positions": [],
        "orders": [],
        "intents": [],
        "account": {"complete": True, "connected": True, "snapshot_digest": "c" * 64,
                    "currency": "USD"},
    }
    digest = receipt_save(root, "snapshot.json", snapshot)
    receipt_save(
        root,
        "snapshot.commit.json",
        {"schema": 1, "sha256": digest, "sequence": 2, "owner_generation": 1,
         "publication_sequence": 1},
    )
    status = {"schema": 1, "sequence": 3, "binding": identity["binding"], "services": {}}
    raw = json.dumps(status, sort_keys=True).encode()
    (root / "service.status.json").write_bytes(raw)
    marker = {"schema": 1, "sequence": 3, "sha256": hashlib.sha256(raw).hexdigest()}
    (root / "service.status.json.commit").write_bytes(json.dumps(marker).encode())
    for path in root.iterdir():
        os.utime(path, (NOW.timestamp(), NOW.timestamp()))
    return root


def test_monitor_adapter_passes_fresh_and_refuses_stale_and_tamper(tmp_path):
    root = monitor_fixture(tmp_path)
    assert evaluate_monitor(root, BINDING, now=NOW)["status"] == "passed"
    stale = tmp_path / "stale-root"
    stale.mkdir()
    for path in root.iterdir():
        (stale / path.name).write_bytes(path.read_bytes())
        os.utime(stale / path.name, (NOW.timestamp() - 60, NOW.timestamp() - 60))
    assert evaluate_monitor(stale, BINDING, now=NOW)["status"] == "failed"
    (root / "service.status.json").write_bytes(b"tampered")
    assert evaluate_monitor(root, BINDING, now=NOW)["status"] == "failed"


# --- Review adapter ---

def review(files, identity_sha256=None):
    document = {
        "schema": "az03-final-review-v1",
        "reviewer": "independent-reviewer-fixture",
        "date": "2026-10-28",
        "scope": "Task 15 producer, adapters, certificate, activation",
        "verdict": "approved",
        "signature_algorithm": "ed25519",
        "key_id": "fixture-key-1",
        "source_hashes": dict(files),
    }
    if identity_sha256 is not None:
        document["observation_identity_sha256"] = identity_sha256
    signed = b"az03-final-review-v1\n" + json.dumps(
        document, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode()
    document["signature"] = base64.b64encode(REVIEW_FIXTURE_KEY.sign(signed)).decode("ascii")
    return document


def test_review_adapter_passes_and_refuses_unsigned_mismatch_and_flag():
    files = {"a.mqh": "a" * 64, "b.mqh": "b" * 64}
    assert evaluate_review(review(files), files, now=NOW)["status"] == "passed"
    assert evaluate_review({"reviewed": True}, files, now=NOW)["status"] == "failed"
    unsigned = review(files)
    unsigned.pop("signature")
    assert evaluate_review(unsigned, files, now=NOW)["status"] == "failed"
    undated = review(files)
    undated.pop("date")
    assert evaluate_review(undated, files, now=NOW)["status"] == "failed"
    mismatched = review({**files, "a.mqh": "0" * 64})
    assert evaluate_review(mismatched, files, now=NOW)["status"] == "failed"
    future = review(files)
    future["date"] = "2099-01-01"
    assert evaluate_review(future, files, now=NOW)["status"] == "failed"


def test_review_rejects_noncryptographic_signature_and_self_supplied_trust():
    files = {"a.mqh": "a" * 64}
    unsigned_trust = review(files)
    unsigned_trust["public_key"] = "attacker-provided"
    unsigned_trust["signature_valid"] = True
    assert evaluate_review(unsigned_trust, files, now=NOW)["status"] == "failed"
    fake_signature = dict(review(files), signature="sig-fixture-1")
    assert evaluate_review(fake_signature, files, now=NOW)["status"] == "failed"


@pytest.mark.parametrize("field,value", [
    ("reviewer", "another-reviewer"),
    ("date", "2026-10-27"),
    ("scope", "other scope"),
    ("key_id", "untrusted-key"),
    ("signature_algorithm", "none"),
    ("signature", base64.b64encode(bytes(64)).decode("ascii")),
])
def test_review_signature_binds_entire_review(field, value):
    files = {"a.mqh": "a" * 64}
    tampered = dict(review(files), **{field: value})
    assert evaluate_review(tampered, files, now=NOW)["status"] == "failed"


def test_review_requires_independent_pin_and_source_closure(monkeypatch):
    files = {"a.mqh": "a" * 64}
    signed = review(files)
    assert evaluate_review(signed, None, now=NOW)["status"] == "failed"
    monkeypatch.setattr(observe_module, "TRUSTED_REVIEW_KEYS", {})
    assert evaluate_review(signed, files, now=NOW)["status"] == "failed"
    attacker = Ed25519PrivateKey.from_private_bytes(bytes(range(1, 33)))
    monkeypatch.setattr(observe_module, "TRUSTED_REVIEW_KEYS", {
        "fixture-key-1": (signed["reviewer"], attacker.public_key().public_bytes_raw()),
    })
    assert evaluate_review(signed, files, now=NOW)["status"] == "failed"


# --- Activation ---

def passed_certification():
    return {
        "status": "passed",
        "live_activation_allowed": True,
        "artifact_bindings": {
            "binding": dict(BINDING),
            "build_hash": BUILD,
            "observation": {
                "expected": {
                    "config_id": CONFIG_ID,
                    "config_version": CONFIG_VERSION,
                    "reference_hash": REFERENCE,
                }
            },
        },
    }


def capability():
    return {
        "operator_action": "activate_live",
        "operator_confirmed": True,
        "binding": dict(BINDING),
        "build_hash": BUILD,
        "config_id": CONFIG_ID,
        "config_version": CONFIG_VERSION,
        "reference_hash": REFERENCE,
        "generation": 1,
        "expires_server": 2000000000,
    }


def test_activation_passes_only_with_passed_cert_and_exact_capability():
    before = copy.deepcopy((passed_certification(), capability()))
    result = request_activation(passed_certification(), capability(), now_server=1999999999)
    assert result["allowed"] is True
    assert (passed_certification(), capability()) == before  # pure: inputs unchanged
    pending = passed_certification()
    pending["status"] = "pending"
    pending["live_activation_allowed"] = False
    assert request_activation(pending, capability())["allowed"] is False
    for change in ("action", "confirm", "binding", "build", "generation", "expiry"):
        bad = capability()
        if change == "action":
            bad["operator_action"] = "activate"
        elif change == "confirm":
            bad["operator_confirmed"] = False
        elif change == "binding":
            bad["binding"] = {**BINDING, "login": "999"}
        elif change == "build":
            bad["build_hash"] = "0" * 64
        elif change == "generation":
            bad["generation"] = 0
        else:
            bad["expires_server"] = 100
        refused = request_activation(passed_certification(), bad, now_server=1999999999)
        assert refused["allowed"] is False


# --- Certificate wiring ---

def release_fixture(tmp_path):
    from test_az03_native_runner import _native_evidence_fixture

    from az03_native.fixtures import native_sources

    evidence, workspace, started = _native_evidence_fixture(tmp_path, "smoke")
    files = {
        name: hashlib.sha256((workspace / name).read_bytes()).hexdigest()
        for name in native_sources(workspace)
    }
    closure = "\n".join(name + "=" + files[name] for name in sorted(files))
    manifest = {
        "schema": "az03-release-v1",
        "workspace": str(workspace),
        "files": files,
        "build_hash": hashlib.sha256(closure.encode()).hexdigest(),
        "not_before_utc": started.isoformat(),
        "binding": {
            "login": "123",
            "server": "fixture-demo",
            "symbol": "NAS100",
            "currency": "USD",
        },
    }
    path = tmp_path / "run" / "provenance.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(evidence), encoding="utf-8")
    result = {
        "kind": "native",
        "suite": "smoke",
        "nonce": evidence["nonce"],
        "provenance": {
            "path": str(path.resolve()),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "size": path.stat().st_size,
        },
    }
    return manifest, [result], files


def bundle(tmp_path, manifest_files):
    observe_root = complete_fixture(tmp_path / "obs")
    migration_root, migration_artifact, _ = migration_fixture(tmp_path / "mig")
    monitor_root = monitor_fixture(tmp_path / "mon")
    # Monitor/migration snapshots are bound to different bindings than the
    # release manifest on purpose in this wiring test? No: monitor binding
    # must match its own snapshot binding (BINDING), migration binding is
    # the strict fixture binding. Both adapters check their own roots.
    return {
        "schema": "az03-observe-v1",
        "observe_root": str(observe_root),
        "expected": expected(),
        "clock": {"samples": clock_samples(), "clock_map": CLOCK_MAP},
        "now_server": 1728000010,
        "calendar": calendar_evidence_for_now(),
        "now_utc": int(NOW.timestamp()),
        "migration": {"root": str(migration_root), "artifact": migration_artifact},
        "monitor": {"root": str(monitor_root), "binding": dict(BINDING)},
        "review": review(manifest_files),
    }


def matching_bundle(tmp_path, manifest, files):
    """All bytes remain fixtures; declared target and actual adapters now agree."""
    from test_az03_native_migration_strict import BINDING as migration_binding

    from az03_native.migration import REFERENCE_SHA256

    def descriptor(path):
        return {"path": str(path.resolve()),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "size": path.stat().st_size}

    manifest["binding"] = {k: migration_binding[k] for k in ("server", "login", "symbol")}
    manifest["binding"]["currency"] = "USD"
    reference = Path(__file__).parents[1] / ".tmp/az03-native-reference-final/manifest.json"
    manifest.update(reference_manifest=descriptor(reference), reference_hash=REFERENCE_SHA256)
    target = {"schema": "az03-certification-identity-v1", "binding": dict(migration_binding),
              "build_hash": manifest["build_hash"], "reference_hash": REFERENCE_SHA256,
              "config_id": CONFIG_ID, "config_version": CONFIG_VERSION}
    target_path = tmp_path / "identity.json"
    target_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.write_text(json.dumps(target), encoding="utf-8")
    manifest["observation_identity"] = descriptor(target_path)
    migration_root, artifact, _ = migration_fixture(
        tmp_path / "mig", build_hash=manifest["build_hash"],
    )
    raw = (migration_root / "migration.commit.json").read_bytes()
    identity = {k: v for k, v in target.items() if k != "schema"}
    identity["migration"] = {"receipt_sha256": hashlib.sha256(raw).hexdigest(),
                             "commit_sequence": 2, "commit_generation": 1}
    observe_root = complete_fixture(tmp_path / "obs", identity)
    (observe_root / "migration.receipt.json").write_bytes(raw)
    (observe_root / "migration.receipt.commit.json").write_text(json.dumps({
        "schema": 1, "sha256": identity["migration"]["receipt_sha256"],
    }), encoding="utf-8")
    monitor_fixture(tmp_path / "mon", identity, root=migration_root)
    samples = clock_samples()
    for sample in samples:
        sample.update(server_epoch=int(NOW.timestamp()) + 7200,
                      reference_utc=int(NOW.timestamp()), local_msc=int(NOW.timestamp()) * 1000,
                      reference_msc=int(NOW.timestamp()) * 1000)
    return {
        "schema": "az03-observe-v1", "observe_root": str(observe_root), "expected": identity,
        "clock": {"samples": samples, "clock_map": CLOCK_MAP},
        "now_server": int(NOW.timestamp()) + 7200, "now_utc": int(NOW.timestamp()),
        "calendar": calendar_evidence_for_now(),
        "migration": {"root": str(migration_root), "artifact": artifact},
        "monitor": {"root": str(migration_root), "binding": dict(migration_binding)},
        "review": review(files, manifest["observation_identity"]["sha256"]),
    }


def calendar_evidence_for_now():
    monday = int(NOW.timestamp()) - ((NOW.weekday()) * 86400) - (10 * 3600)
    # Monday 00:00 UTC of the week containing NOW (2026-10-28 is Wednesday).
    monday = monday - (monday % 86400)
    assert datetime.fromtimestamp(monday, UTC).weekday() == 0
    event_time = datetime.fromtimestamp(monday + 3600, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    body = json.dumps(
        [{"title": "USD event", "country": "USD", "date": event_time, "impact": "High"}]
    )
    return dict(parse_calendar(body, int(NOW.timestamp())), raw_body=body, http_status=200)


def test_certificate_wiring_passes_adapter_gates_but_stays_pending(tmp_path):
    manifest, results, files = release_fixture(tmp_path)
    certificate = certify(manifest, results, matching_bundle(tmp_path, manifest, files), now=NOW)
    assert certificate["coverage"]["observation"]["status"] == "pending"
    assert certificate["coverage"]["broker_trading_days"]["status"] == "pending"
    raw_observe = certificate["artifact_bindings"]["observation"]["adapters"]["observation"]
    assert raw_observe["status"] == "passed"
    assert certificate["coverage"]["current_time_calendar"]["status"] == "passed"
    assert certificate["coverage"]["migration_audit"]["status"] == "passed"
    assert certificate["coverage"]["monitor_native_integration"]["status"] == "passed"
    assert certificate["coverage"]["final_review"]["status"] == "passed"
    # Other native suites are still missing, so overall stays pending and
    # Live stays disabled even with a complete TEST FIXTURE bundle.
    assert certificate["status"] == "pending"
    assert certificate["live_activation_allowed"] is False


def test_certificate_wiring_tampered_observe_fails_observation(tmp_path):
    manifest, results, files = release_fixture(tmp_path)
    data = matching_bundle(tmp_path, manifest, files)
    root = Path(data["observe_root"])
    lines = (root / "records.jsonl").read_bytes().splitlines()
    record = json.loads(lines[3])
    record["kind"] = "rollover"
    lines[3] = json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
    (root / "records.jsonl").write_bytes(b"\n".join(lines) + b"\n")
    certificate = certify(manifest, results, data, now=NOW)
    assert certificate["coverage"]["observation"]["status"] == "failed"
    assert certificate["status"] == "failed"
    assert certificate["live_activation_allowed"] is False
    assert request_activation(certificate, capability())["allowed"] is False


def test_certificate_pending_bundle_still_refuses_activation(tmp_path):
    manifest, results, files = release_fixture(tmp_path)
    certificate = certify(manifest, results, matching_bundle(tmp_path, manifest, files), now=NOW)
    assert request_activation(certificate, capability())["allowed"] is False


def test_certificate_rejects_unrelated_actual_observe_migration_monitor(tmp_path):
    manifest, results, files = release_fixture(tmp_path)
    certificate = certify(manifest, results, bundle(tmp_path, files), now=NOW)
    assert certificate["coverage"]["observation"]["status"] == "failed"
    assert certificate["coverage"]["migration_audit"]["status"] == "failed"
    assert certificate["coverage"]["monitor_native_integration"]["status"] == "failed"


def test_two_calendar_days_never_certify_broker_trading_days_from_flags(tmp_path):
    manifest, results, files = release_fixture(tmp_path)
    evidence = matching_bundle(tmp_path, manifest, files)
    raw = evaluate_observe(evidence["observe_root"], evidence["expected"])
    assert raw["details"]["complete_day_count"] == 2
    # These epoch days happen to include Saturday. A weekday guess is
    # equally invalid: only actual broker/symbol schedule evidence can
    # establish trading days, including holiday/session exceptions.
    assert datetime.fromtimestamp(BASE + DAY_SECONDS, UTC).weekday() == 5
    evidence["broker_trading_days"] = {
        "verified": True, "trading_days": raw["details"]["complete_days"],
    }
    certificate = certify(manifest, results, evidence, now=NOW)
    assert certificate["coverage"]["observation"]["status"] == "pending"
    assert certificate["coverage"].get("broker_trading_days", {}).get("status") == "pending"
    assert certificate["live_activation_allowed"] is False


def test_certificate_rejects_caller_calendar_time_and_unrelated_server_time(tmp_path):
    manifest, results, files = release_fixture(tmp_path)
    evidence = bundle(tmp_path, files)
    evidence["calendar"] = calendar_evidence()
    evidence["now_utc"] = evidence["calendar"]["verified_utc"]
    certificate = certify(manifest, results, evidence, now=NOW)
    assert certificate["coverage"]["current_time_calendar"]["status"] == "failed"
    evidence["calendar"] = calendar_evidence_for_now()
    evidence["now_utc"] = int(NOW.timestamp())
    certificate = certify(manifest, results, evidence, now=NOW)
    assert certificate["coverage"]["current_time_calendar"]["status"] == "failed"


def _save_pair(root, name, marker_name, document):
    raw = json.dumps(document, sort_keys=True, separators=(",", ":")).encode()
    (root / name).write_bytes(raw)
    marker = json.loads((root / marker_name).read_bytes())
    marker["sha256"] = hashlib.sha256(raw).hexdigest()
    for key in ("sequence", "owner_generation", "publication_sequence"):
        if key in marker:
            marker[key] = document.get(key, document.get("journal_sequence"))
    (root / marker_name).write_text(json.dumps(marker), encoding="utf-8")
    for path in (root / name, root / marker_name):
        os.utime(path, (NOW.timestamp(), NOW.timestamp()))


def _replace_observe_identity(root, identity):
    document = json.loads((root / "manifest.json").read_bytes())
    document.update(identity)
    _save_pair(root, "manifest.json", "manifest.commit.json", document)
    records = [json.loads(line) for line in (root / "records.jsonl").read_bytes().splitlines()]
    prior = "0" * 64
    lines = []
    for record in records:
        record.update(identity, prev_sha256=prior)
        record.pop("sha256")
        record["sha256"] = hashlib.sha256(json.dumps(
            record, sort_keys=True, separators=(",", ":"),
        ).encode()).hexdigest()
        prior = record["sha256"]
        lines.append(json.dumps(record, sort_keys=True, separators=(",", ":")).encode())
    (root / "records.jsonl").write_bytes(b"\n".join(lines) + b"\n")


@pytest.mark.parametrize("change", [
    "observe_config", "monitor_config", "monitor_currency", "archive_static", "archive_missing",
    "target_hash", "target_config", "review_target", "clock_server", "calendar_time",
])
def test_certificate_common_identity_checks_actual_artifacts(tmp_path, change):
    manifest, results, files = release_fixture(tmp_path)
    evidence = matching_bundle(tmp_path, manifest, files)
    observe_root = Path(evidence["observe_root"])
    native_root = Path(evidence["migration"]["root"])
    if change == "observe_config":
        # Rechain a self-consistent Observe set and caller expected together.
        # Only comparison to the independently retained target detects this.
        evidence["expected"]["config_id"] = "other-config"
        _replace_observe_identity(observe_root, evidence["expected"])
        assert evaluate_observe(observe_root, evidence["expected"])["status"] == "passed"
    elif change in ("monitor_config", "monitor_currency"):
        snapshot = json.loads((native_root / "snapshot.json").read_bytes())
        if change == "monitor_config":
            snapshot["config_id"] = "other-config"
        else:
            snapshot["account"]["currency"] = "EUR"
        _save_pair(native_root, "snapshot.json", "snapshot.commit.json", snapshot)
        checked = evaluate_monitor(native_root, evidence["monitor"]["binding"], now=NOW)
        assert checked["status"] == "passed"
    elif change == "archive_static":
        receipt = json.loads((observe_root / "migration.receipt.json").read_bytes())
        receipt["artifact_hash"] = "0" * 64
        _save_pair(observe_root, "migration.receipt.json", "migration.receipt.commit.json", receipt)
        evidence["expected"]["migration"]["receipt_sha256"] = hashlib.sha256(
            (observe_root / "migration.receipt.json").read_bytes(),
        ).hexdigest()
        _replace_observe_identity(observe_root, evidence["expected"])
        assert evaluate_observe(observe_root, evidence["expected"])["status"] == "passed"
        checked = evaluate_migration(
            native_root, evidence["migration"]["artifact"], now=NOW, observe_root=observe_root,
            expected_migration=evidence["expected"]["migration"],
        )
        assert checked["status"] == "failed"
        assert "static identity mismatch" in checked["reasons"][0]
    elif change == "archive_missing":
        (observe_root / "migration.receipt.json").unlink()
    elif change == "target_hash":
        Path(manifest["observation_identity"]["path"]).write_bytes(b"{}")
    elif change == "target_config":
        target_path = Path(manifest["observation_identity"]["path"])
        target = json.loads(target_path.read_bytes())
        target["config_id"] = "another-declared-config"
        raw = json.dumps(target).encode()
        target_path.write_bytes(raw)
        identity_hash = hashlib.sha256(raw).hexdigest()
        manifest["observation_identity"].update(sha256=identity_hash, size=len(raw))
        evidence["review"] = review(files, identity_hash)
    elif change == "review_target":
        evidence["review"] = review(files)
    elif change == "clock_server":
        evidence["now_server"] += 60
    else:
        evidence["now_utc"] -= 7 * DAY_SECONDS
    certificate = certify(manifest, results, evidence, now=NOW)
    gate = ("current_time_calendar" if change in ("clock_server", "calendar_time")
            else "final_review" if change == "review_target" else "observation")
    assert certificate["coverage"][gate]["status"] == "failed"
    assert certificate["live_activation_allowed"] is False


def test_certificate_stable_archive_survives_current_owner_receipt_rollover(tmp_path):
    from test_az03_native_migration_receipt import record as receipt_record

    manifest, results, files = release_fixture(tmp_path)
    evidence = matching_bundle(tmp_path, manifest, files)
    native_root = Path(evidence["migration"]["root"])
    original = evidence["expected"]["migration"]["receipt_sha256"]
    tail = (native_root / "migration.checkpoint.bin").read_bytes()
    third, payload = receipt_record(3, 2, tail)
    with (native_root / "journal.bin").open("ab") as stream:
        stream.write(third)
    receipt = json.loads((native_root / "migration.commit.json").read_bytes())
    receipt.update(owner_generation=2, journal_sequence=3,
                   journal_payload_sha256=hashlib.sha256(payload).hexdigest())
    _save_pair(native_root, "migration.commit.json", "migration.commit.json.commit", receipt)
    snapshot = json.loads((native_root / "snapshot.json").read_bytes())
    snapshot.update(owner_generation=2, sequence=3)
    _save_pair(native_root, "snapshot.json", "snapshot.commit.json", snapshot)
    current = hashlib.sha256((native_root / "migration.commit.json").read_bytes()).hexdigest()
    assert current != original
    certificate = certify(manifest, results, evidence, now=NOW)
    assert certificate["coverage"]["observation"]["status"] == "pending"
    assert certificate["coverage"]["migration_audit"]["status"] == "passed"
    assert certificate["coverage"]["monitor_native_integration"]["status"] == "passed"
    assert certificate["status"] == "pending"


# --- Fix-round tests: session state machine (B1), now_server (B2),
# clock expiry window (I1), calendar alignment/shape (I2),
# gap anchoring + manifest strictness (M2/M3), binding copy (M6) ---

def _craft_observe(tmp_path, specs, name="crafted"):
    """TEST FIXTURE builder: hand-chained records, bypassing the producer,
    so the verifier can be tested against chains the producer refuses."""
    root = tmp_path / name / "observe"
    root.mkdir(parents=True, exist_ok=True)
    manifest = {
        "schema": "az03-observe-v1",
        "producer_version": "az03-observe-producer-v1",
        "binding": dict(BINDING),
        "build_hash": BUILD,
        "config_id": CONFIG_ID,
        "config_version": CONFIG_VERSION,
        "reference_hash": REFERENCE,
        "migration": dict(MIGRATION),
        "heartbeat_interval_seconds": 900,
        "started_server": specs[0][1],
    }
    raw = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    (root / "manifest.json").write_bytes(raw)
    (root / "manifest.commit.json").write_bytes(
        json.dumps(
            {"schema": 1, "sha256": hashlib.sha256(raw).hexdigest()},
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    )
    prev = "0" * 64
    lines = []
    for index, (kind, epoch, extra) in enumerate(specs):
        record = {
            "schema": "az03-observe-v1",
            "sequence": index + 1,
            "kind": kind,
            "server_epoch": epoch,
            "binding": dict(BINDING),
            "build_hash": BUILD,
            "config_id": CONFIG_ID,
            "config_version": CONFIG_VERSION,
            "reference_hash": REFERENCE,
            "migration": dict(MIGRATION),
            "clock_proof_id": f"clock-{epoch}",
            "clock_map_id": "map-1",
            "clock_expires_server": epoch + 600,
            "prev_sha256": prev,
        }
        record.update(extra)
        record["sha256"] = hashlib.sha256(
            json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        prev = record["sha256"]
        lines.append(json.dumps(record, sort_keys=True, separators=(",", ":")).encode())
    (root / "records.jsonl").write_bytes(b"\n".join(lines) + b"\n")
    return root


def test_session_closed_producer_refusals(tmp_path):
    prod = producer(tmp_path)
    prod.start(BASE, clock(BASE))
    prod.stop(BASE + 900, clock(BASE + 900))
    # Everything except resume() is refused once the session is closed.
    with pytest.raises(ValueError, match="open session"):
        prod.heartbeat(BASE + 1800, clock(BASE + 1800))
    with pytest.raises(ValueError, match="open session"):
        prod.record_rollover(BASE + 1800, clock(BASE + 1800))
    with pytest.raises(ValueError, match="open session"):
        prod.record_accepted_setup(BASE + 1800, clock(BASE + 1800), "setup-after-stop")
    with pytest.raises(ValueError, match="open session"):
        prod.stop(BASE + 1800, clock(BASE + 1800))
    # A direct start after a stop is refused even on a reopened producer.
    reopened = ObserveProducer.open(tmp_path / "observe")
    with pytest.raises(ValueError, match="must use resume"):
        reopened.start(BASE + 1800, clock(BASE + 1800))
    # resume() remains the only reopening transition, and the new
    # session accepts coverage records again.
    reopened.resume(BASE + 1800, clock(BASE + 1800))
    reopened.heartbeat(BASE + 2700, clock(BASE + 2700))
    _, records = _verify_chain(tmp_path / "observe")
    assert records[-2]["kind"] == "start" and records[-2]["restarted"] is True


def test_session_closed_chain_cannot_count(tmp_path):
    # Reviewer probe shape: stop, then heartbeats for two days plus a
    # rollover, an accepted setup, and a final stop. The verifier
    # must refuse at the first post-stop heartbeat, not pass 2 days.
    specs = [("start", BASE, {"restarted": False}), ("stop", BASE + 900, {})]
    for step in range(2, 193):
        epoch = BASE + step * 900
        specs.append(("heartbeat", epoch, {}))
        if epoch == BASE + 86400:
            specs.append(("rollover", epoch, {}))
        if epoch == BASE + 86400 + 3600:
            specs.append(("accepted_setup", epoch, {"setup_id": "setup-after-stop"}))
    specs.append(("stop", BASE + 192 * 900, {}))
    root = _craft_observe(tmp_path, specs, "probe")
    result = evaluate_observe(root, expected())
    assert result["status"] == "failed"
    assert any("open session" in reason for reason in result["reasons"])
    assert result["details"] == {}
    # Double stop, non-resumed start after stop, and gap after stop
    # are each refused by the verifier.
    for bad in (
        [("start", BASE, {"restarted": False}), ("stop", BASE + 900, {}),
         ("stop", BASE + 1800, {})],
        [("start", BASE, {"restarted": False}), ("stop", BASE + 900, {}),
         ("start", BASE + 1800, {"restarted": False})],
        [("start", BASE, {"restarted": False}), ("stop", BASE + 900, {}),
         ("gap", BASE + 1800, {"gap_from_server": BASE + 900,
                               "gap_to_server": BASE + 1800, "reason": "late_gap"})],
    ):
        result = evaluate_observe(_craft_observe(tmp_path, bad, "bad"), expected())
        assert result["status"] == "failed"
    # A resumed start after a stop still verifies (clean restart).
    good = [("start", BASE, {"restarted": False}), ("stop", BASE + 900, {}),
            ("start", BASE + 1800, {"restarted": True})]
    _verify_chain(_craft_observe(tmp_path, good, "good"))


def test_clock_gate_and_activation_require_now_server(tmp_path):
    manifest, results, files = release_fixture(tmp_path)
    for case, bad_now in enumerate((None, "1728000010")):
        data = matching_bundle(tmp_path / f"case{case}", manifest, files)
        if bad_now is None:
            data.pop("now_server")
        else:
            data["now_server"] = bad_now
        certificate = certify(manifest, results, data, now=NOW)
        assert certificate["coverage"]["current_time_calendar"]["status"] == "failed"
        assert any(
            "now_server" in reason
            for reason in certificate["coverage"]["current_time_calendar"]["reasons"]
        )
        assert certificate["status"] == "failed"
        assert certificate["live_activation_allowed"] is False
    # Activation: omitting now_server must refuse, not skip expiry.
    refused = request_activation(passed_certification(), capability())
    assert refused["allowed"] is False
    assert any("now_server" in reason for reason in refused["reasons"])
    refused = request_activation(passed_certification(), capability(), now_server="x")
    assert refused["allowed"] is False
    # The reviewer probe case: expiry 100 with no now_server was
    # previously allowed; it must now refuse.
    expired = capability()
    expired["expires_server"] = 100
    assert request_activation(passed_certification(), expired)["allowed"] is False
    assert (
        request_activation(passed_certification(), capability(), now_server=1999999999)["allowed"]
        is True
    )


def test_record_clock_expiry_window_bound(tmp_path):
    # A forged proof id with an expiry years in the future is refused
    # by the 600 s proof-window bound, in the producer and (via the
    # crafted chain) by the verifier. The proof id string itself is
    # an unverified reference -- see the module docstring -- so this
    # test asserts the window bound, not id authentication.
    prod = producer(tmp_path)
    with pytest.raises(ValueError, match="600"):
        prod.start(BASE, {"proof_id": "forged-long", "map_id": "map-1",
                          "expires_server": BASE + 10**9})
    prod.start(BASE, clock(BASE))
    with pytest.raises(ValueError, match="600"):
        prod.heartbeat(BASE + 900, {"proof_id": "forged-long", "map_id": "map-1",
                                    "expires_server": BASE + 900 + 601})
    prod.heartbeat(BASE + 900, clock(BASE + 900))  # exactly epoch+600 passes
    root = _craft_observe(
        tmp_path,
        [("start", BASE, {"restarted": False})],
        "long-expiry",
    )
    lines = (root / "records.jsonl").read_bytes().splitlines()
    record = json.loads(lines[0])
    record["clock_expires_server"] = BASE + 10**9
    record.pop("sha256")
    record["sha256"] = hashlib.sha256(
        json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    (root / "records.jsonl").write_bytes(
        json.dumps(record, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    )
    assert evaluate_observe(root, expected())["status"] == "failed"


def test_calendar_monday_midnight_and_usd_high_shape(tmp_path):
    evidence = calendar_evidence()
    monday = evidence["from_utc"]
    # Thursday start with a self-consistent week id still refuses.
    thursday = copy.deepcopy(evidence)
    thursday["from_utc"] = monday + 3 * DAY_SECONDS
    thursday["until_utc"] = monday + 10 * DAY_SECONDS
    thursday["verified_utc"] = monday + 3 * DAY_SECONDS + 1000
    thursday["week_id"] = "ff-week-" + datetime.fromtimestamp(
        thursday["from_utc"], UTC
    ).strftime("%Y-%m-%d")
    assert evaluate_calendar(thursday, now_utc=thursday["from_utc"] + 2000)["status"] == "failed"
    # Monday at 01:00 UTC (not midnight) refuses.
    late = copy.deepcopy(evidence)
    late["from_utc"] = monday + 3600
    late["until_utc"] = monday + 7 * DAY_SECONDS + 3600
    late["verified_utc"] = monday + 4600
    assert evaluate_calendar(late, now_utc=late["from_utc"] + 2000)["status"] == "failed"
    # Parsed events carry no impact field: a Medium/Low window cannot
    # be smuggled in -- an extra field, a non-USD-High id, or a
    # re-derived-window mismatch each refuse.
    medium = copy.deepcopy(evidence)
    medium["events"][0]["impact"] = "Medium"
    assert evaluate_calendar(medium, now_utc=evidence["from_utc"] + 2000)["status"] == "failed"
    renamed = copy.deepcopy(evidence)
    renamed["events"][0]["id"] = renamed["events"][0]["id"].replace("usd-high", "usd-medium")
    assert evaluate_calendar(renamed, now_utc=evidence["from_utc"] + 2000)["status"] == "failed"
    shifted = copy.deepcopy(evidence)
    shifted["events"][0]["from_utc"] += 10
    assert evaluate_calendar(shifted, now_utc=evidence["from_utc"] + 2000)["status"] == "failed"
    assert evaluate_calendar(evidence, now_utc=evidence["from_utc"] + 2000)["status"] == "passed"


def test_gap_anchor_and_manifest_strictness(tmp_path):
    prod = producer(tmp_path)
    prod.start(BASE, clock(BASE))
    prod.heartbeat(BASE + 900, clock(BASE + 900))
    with pytest.raises(ValueError, match="anchored"):
        prod.record_gap(BASE + 123, BASE + 7200, "unanchored", clock(BASE + 7200))
    # Verifier: gap_from not equal to the previous record epoch refuses.
    bad_gap = [("start", BASE, {"restarted": False}),
               ("heartbeat", BASE + 900, {}),
               ("gap", BASE + 7200, {"gap_from_server": BASE,
                                     "gap_to_server": BASE + 7200, "reason": "unanchored"})]
    result = evaluate_observe(_craft_observe(tmp_path, bad_gap, "gap"), expected())
    assert result["status"] == "failed"
    # Manifest: an extra key refuses even with a recomputed marker.
    root = complete_fixture(tmp_path / "manifest-extra")
    manifest = json.loads((root / "manifest.json").read_bytes())
    manifest["extra"] = 1
    raw = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    (root / "manifest.json").write_bytes(raw)
    (root / "manifest.commit.json").write_bytes(
        json.dumps(
            {"schema": 1, "sha256": hashlib.sha256(raw).hexdigest()},
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    )
    result = evaluate_observe(root, expected())
    assert result["status"] == "failed"
    assert any("manifest" in reason for reason in result["reasons"])


def test_certificate_observation_expected_is_copied(tmp_path):
    manifest, results, files = release_fixture(tmp_path)
    data = matching_bundle(tmp_path, manifest, files)
    certificate = certify(manifest, results, data, now=NOW)
    stored = certificate["artifact_bindings"]["observation"]["expected"]
    data["expected"]["config_id"] = "mutated"
    data["expected"]["binding"]["login"] = "999"
    try:
        assert stored["config_id"] == CONFIG_ID
        assert stored["binding"]["login"] == "1"
    finally:
        # expected() shares the module-level BINDING dict; restore it
        # so later tests in this session see the original binding.
        BINDING["login"] = "123"


# --- Task 2 Task C operating-coverage evidence ---

def _operating_coverage():
    return {"rows": [{"server_from": 1700000000, "server_until": 1700000001}],
            "row_proof_records": [2]}


def _operating_lease_evidence():
    return {"source_version": "az03-clock-lease-v1",
            "proof_head": {"last_sequence": 4, "last_digest": "a" * 64}}


def test_operating_coverage_requires_lease_v1_evidence():
    coverage = _operating_coverage()
    old = {"source_version": "az03-clock-v1"}
    assert evaluate_operating_coverage(coverage, old)["status"] == "failed"
    assert evaluate_operating_coverage(coverage, {})["status"] == "failed"
    # ROUND14 Task 5: a summary lease-v1 head alone no longer passes;
    # certification requires a bound store and retained lineages (the
    # real-store pass lives in
    # test_az03_native_operating_certification.py).
    assert evaluate_operating_coverage(
        coverage, _operating_lease_evidence())["status"] == "failed"
    beyond_head = _operating_lease_evidence()
    coverage_ref = {"rows": [{"server_from": 1700000000, "server_until": 1700000001}],
                    "row_proof_records": [5]}
    assert evaluate_operating_coverage(coverage_ref, beyond_head)["status"] == "failed"
    assert evaluate_operating_coverage(
        {"rows": []}, _operating_lease_evidence())["status"] == "failed"


def test_operating_evidence_does_not_renew_expired_proof_or_capability():
    expired_clock = {"samples": clock_samples(), "clock_map": CLOCK_MAP,
                     "operating_evidence": _operating_lease_evidence()}
    assert evaluate_clock(expired_clock, now_server=1728000601)["status"] == "failed"
    stale_capability = capability()
    stale_capability["expires_server"] = 100
    assert request_activation(passed_certification(), stale_capability,
                              now_server=1999999999)["allowed"] is False


def test_complete_days_gap_disqualifies_the_day_only():
    day_start = BASE
    records = [{"kind": "heartbeat", "server_epoch": day_start + step * 900}
               for step in range(97)]
    assert _complete_days(records, 900) == [day_start // DAY_SECONDS]
    gapped = records + [{"kind": "gap", "gap_from_server": day_start + 3600,
                         "gap_to_server": day_start + 7200}]
    assert _complete_days(gapped, 900) == []


def test_fix_operating_coverage_three_rows_one_reference_refuses():
    """F-C4 via the Observe evaluator: 3 rows / 1 reference must fail."""
    coverage = {"rows": [{"server_from": 1700000000 + i,
                          "server_until": 1700000001 + i} for i in range(3)],
                "row_proof_records": [2],
                "proof_chain_digests": ["a" * 64]}
    assert evaluate_operating_coverage(coverage, _operating_lease_evidence())["status"] == "failed"
    full = {"rows": [{"server_from": 1700000000 + i,
                      "server_until": 1700000001 + i} for i in range(3)],
            "row_proof_records": [2, 3, 4],
            "proof_chain_digests": ["a" * 64, "b" * 64, "c" * 64]}
    # ROUND14 Task 5: even the full shape no longer passes on a summary
    # head alone; the real-store pass lives in
    # test_az03_native_operating_certification.py.
    assert evaluate_operating_coverage(full, _operating_lease_evidence())["status"] == "failed"
