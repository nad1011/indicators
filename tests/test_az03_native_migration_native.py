"""Task 14 native-scope Python tests: guard, staging, restart, absent
last-close, and MQL source consistency.

These are PYTHON mirrors and source-consistency checks. They are NOT
native proof: the MQL importer/commit/restart assertions are MIG-01..27
(the twenty-eighth case is Python-only and is not a native assertion)
in mt5/Tests/AZ03/MigrationCases.mqh and run only in the guarded
MetaEditor/Windows lane. Nothing here runs MT5, places an order, or
grants Live.
"""

import base64
import copy
import hashlib
import json
import os
import re
import struct
from contextlib import contextmanager
from pathlib import Path

import pytest
from test_az03_native_migration_receipt import checkpoint as receipt_checkpoint
from test_az03_native_migration_receipt import record as receipt_record
from test_az03_native_migration_receipt import save as receipt_save
from test_az03_native_migration_strict import BINDING, NOW, startup
from test_az03_native_migration_strict import book as migration_book
from test_az03_native_migration_strict import build as strict_build
from test_az03_native_migration_strict import envelope as strict_envelope

from az03_native import migration as m

book = migration_book

ROOT = Path(__file__).parents[1]

# Independent CAZBinaryIO wire hash for BINDING (server/login/symbol/
# magic, int32 length + UTF-8 each), computed outside binding_directory_hash.
EXPECTED_BINDING_HASH = "7111bdd71f56509ad282c5f5beb8bcbb4dc138e0b48cb1799794cd42af15e312"

_REAL_GUARD = m.native_cutover_guard


@contextmanager
def _staging_guard(home, binding, **kw):
    root = Path(home).parent / "AZ03-Native" / m.binding_directory_hash(binding)
    with _REAL_GUARD(home, binding, staged_root=root, **kw) as staged:
        yield staged


def _text(value):
    raw = value.encode()
    return struct.pack("<i", len(raw)) + raw


def _committed(book, tmp_path, monkeypatch):
    """Mirror of the receipt fixture: staged apply, then a native commit."""
    home, _, _ = book
    artifact = strict_build(book, tmp_path)
    root = tmp_path / "AZ03-Native" / m.binding_directory_hash(BINDING)
    monkeypatch.setattr(m, "native_cutover_guard", _staging_guard)
    m.apply_observe(home, artifact, strict_envelope(), now=NOW, observe_startup=startup())
    tail = receipt_checkpoint(artifact)
    (root / "migration.checkpoint.bin").write_bytes(tail)
    first, _ = receipt_record(1, 1, _text("preimport"))
    second, payload = receipt_record(2, 1, tail)
    (root / "journal.bin").write_bytes(first + second)
    receipt = dict(
        schema="az03.migration.commit.v1",
        state="committed_native",
        mode="Observe",
        binding={k: BINDING[k] for k in ("server", "login", "symbol", "magic")},
        source_home=artifact["source_home"],
        artifact_hash=artifact["hash"],
        reference_sha256=m.REFERENCE_SHA256,
        source_archive_sha256=artifact["source_archive_sha256"],
        projection_sha256=artifact["projection_sha256"],
        build_hash="b" * 64,
        owner_generation=1,
        journal_sequence=2,
        commit_sequence=2,
        commit_generation=1,
        journal_payload_sha256=hashlib.sha256(payload).hexdigest(),
        checkpoint_sha256=hashlib.sha256(tail).hexdigest(),
    )
    digest = receipt_save(root, "migration.commit.json", receipt)
    receipt_save(
        root,
        "migration.commit.json.commit",
        dict(schema=1, sha256=digest, sequence=2, owner_generation=1),
    )
    snapshot = dict(
        schema=1,
        sequence=2,
        owner_generation=1,
        publication_sequence=1,
        published_uptime_msc=100,
        binding={k: BINDING[k] for k in ("server", "login", "symbol", "magic")},
        build_hash="b" * 64,
        reference_hash=m.REFERENCE_SHA256,
        effective_mode="Observe",
        positions=[],
        account_positions=[],
        orders=[],
        intents=[],
        account=dict(complete=True, connected=True, snapshot_digest="c" * 64),
    )
    digest = receipt_save(root, "snapshot.json", snapshot)
    receipt_save(
        root,
        "snapshot.commit.json",
        dict(schema=1, sha256=digest, sequence=2, owner_generation=1, publication_sequence=1),
    )
    for p in root.iterdir():
        os.utime(p, (NOW.timestamp(), NOW.timestamp()))
    return home, artifact, root, receipt, snapshot, tail


def test_binding_directory_hash_matches_ca_wire_bytes():
    assert m.binding_directory_hash(BINDING) == EXPECTED_BINDING_HASH
    other = dict(BINDING, login="2")
    assert m.binding_directory_hash(other) != EXPECTED_BINDING_HASH


def test_guard_stages_exact_bytes_and_marker_last(book, tmp_path):
    home, _, _ = book
    artifact = strict_build(book, tmp_path)
    root = tmp_path / "AZ03-Native" / EXPECTED_BINDING_HASH
    with m.native_cutover_guard(home, BINDING, staged_root=root, artifact=artifact) as staged:
        assert staged == root
        assert (root / "migration.artifact.json").read_bytes() == m._canonical(artifact)
        assert (root / "migration.projection.bin").read_bytes() == base64.b64decode(
            artifact["projection_bytes_b64"]
        )
        marker = json.loads((root / "migration.staged.json").read_text())
        assert marker["state"] == "staged" and marker["mode"] == "Observe"
        assert marker["artifact_hash"] == artifact["hash"]
        assert marker["projection_sha256"] == artifact["projection_sha256"]
        assert marker["binding"] == BINDING
        assert "halt" not in marker


def test_apply_uses_explicit_native_common_home(book, tmp_path):
    home, _, _ = book
    artifact = strict_build(book, tmp_path)
    root = tmp_path / "user-common-files" / "AZ03-Native" / EXPECTED_BINDING_HASH
    handoff = m.apply_observe(
        home, artifact, strict_envelope(), now=NOW,
        observe_startup=startup(), native_root=root,
    )
    assert handoff["native_root"] == str(root)
    assert (root / "migration.projection.bin").read_bytes() == base64.b64decode(
        artifact["projection_bytes_b64"]
    )
    assert json.loads((home / "config.json").read_text())["execution_owner"] == "handoff_pending"


def test_apply_refuses_foreign_native_root_before_fencing(book, tmp_path):
    home, _, _ = book
    artifact = strict_build(book, tmp_path)
    original = (home / "config.json").read_bytes()
    other = tmp_path / "AZ03-Native" / ("0" * 64)
    with pytest.raises(ValueError, match="bound AZ03-Native"):
        m.apply_observe(
            home, artifact, strict_envelope(), now=NOW,
            observe_startup=startup(), native_root=other,
        )
    assert (home / "config.json").read_bytes() == original
    assert not (home / "migration-handoff.json").exists()
    assert not other.exists()


def test_guard_refuses_different_artifact_and_halt_root(book, tmp_path):
    home, _, _ = book
    artifact = strict_build(book, tmp_path)
    root = tmp_path / "AZ03-Native" / EXPECTED_BINDING_HASH
    with m.native_cutover_guard(home, BINDING, staged_root=root, artifact=artifact):
        pass
    altered = copy.deepcopy(artifact)
    altered["projection_sha256"] = "0" * 64
    with pytest.raises(ValueError):
        with m.native_cutover_guard(home, BINDING, staged_root=root, artifact=altered):
            pass
    (root / "migration.halt").write_text("halted")
    with pytest.raises(ValueError, match="halt"):
        with m.native_cutover_guard(home, BINDING, staged_root=root, artifact=artifact):
            pass


def test_staging_crash_leaves_no_marker_or_fence_then_resumes(book, tmp_path, monkeypatch):
    home, _, _ = book
    artifact = strict_build(book, tmp_path)
    monkeypatch.setattr(m, "native_cutover_guard", _staging_guard)
    write = m._atomic_bytes

    def crash(path, raw):
        if Path(path).name == "migration.staged.json":
            raise OSError("isolated staging crash")
        write(path, raw)

    monkeypatch.setattr(m, "_atomic_bytes", crash)
    with pytest.raises(OSError, match="staging crash"):
        m.apply_observe(home, artifact, strict_envelope(), now=NOW, observe_startup=startup())
    root = tmp_path / "AZ03-Native" / EXPECTED_BINDING_HASH
    assert not (root / "migration.staged.json").exists()
    assert not (home / "migration-handoff.json").exists()
    assert json.loads((home / "config.json").read_text()).get("execution_owner") is None
    monkeypatch.setattr(m, "_atomic_bytes", write)
    handoff = m.apply_observe(home, artifact, strict_envelope(), now=NOW, observe_startup=startup())
    assert handoff["state"] == "staged" and handoff["native_root"] == str(root)


def test_finalize_refuses_receipt_from_a_different_root(book, tmp_path, monkeypatch):
    home, artifact, root, _, _, _ = _committed(book, tmp_path, monkeypatch)
    other = tmp_path / "other-root"
    other.mkdir()
    for p in root.iterdir():
        (other / p.name).write_bytes(p.read_bytes())
    with pytest.raises(ValueError):
        m.finalize_observe(home, other, now=NOW)
    assert json.loads((home / "config.json").read_text())["execution_owner"] == "handoff_pending"


def test_restart_republishes_with_original_commit_identity(book, tmp_path, monkeypatch):
    home, artifact, root, receipt, snapshot, tail = _committed(book, tmp_path, monkeypatch)
    assert m.finalize_observe(home, root, now=NOW)["state"] == "committed_native"
    # Native restart: a current-generation record (seq 3, gen 2) whose
    # payload still ends with the ORIGINAL checkpoint bytes, then a
    # republished receipt advancing only current fields.
    third, payload3 = receipt_record(3, 2, tail)
    journal = root / "journal.bin"
    journal.write_bytes(journal.read_bytes() + third)
    republished = dict(receipt)
    republished.update(
        owner_generation=2,
        journal_sequence=3,
        journal_payload_sha256=hashlib.sha256(payload3).hexdigest(),
    )
    digest = receipt_save(root, "migration.commit.json", republished)
    receipt_save(
        root,
        "migration.commit.json.commit",
        dict(schema=1, sha256=digest, sequence=3, owner_generation=2),
    )
    snap = copy.deepcopy(snapshot)
    snap.update(sequence=3, owner_generation=2)
    digest = receipt_save(root, "snapshot.json", snap)
    receipt_save(
        root,
        "snapshot.commit.json",
        dict(schema=1, sha256=digest, sequence=3, owner_generation=2, publication_sequence=1),
    )
    for p in root.iterdir():
        os.utime(p, (NOW.timestamp(), NOW.timestamp()))
    result = m.finalize_observe(home, root, now=NOW)
    assert result["commit_sequence"] == 2 and result["commit_generation"] == 1
    assert result["owner_generation"] == 2
    assert json.loads((home / "config.json").read_text())["execution_owner"] == "native"


def test_restart_republish_with_changed_commit_identity_refuses(book, tmp_path, monkeypatch):
    home, artifact, root, receipt, snapshot, tail = _committed(book, tmp_path, monkeypatch)
    assert m.finalize_observe(home, root, now=NOW)["state"] == "committed_native"
    third, payload3 = receipt_record(3, 2, tail)
    journal = root / "journal.bin"
    journal.write_bytes(journal.read_bytes() + third)
    tampered = dict(receipt)
    tampered.update(
        owner_generation=2,
        journal_sequence=3,
        commit_sequence=3,
        journal_payload_sha256=hashlib.sha256(payload3).hexdigest(),
    )
    digest = receipt_save(root, "migration.commit.json", tampered)
    receipt_save(
        root,
        "migration.commit.json.commit",
        dict(schema=1, sha256=digest, sequence=3, owner_generation=2),
    )
    snap = copy.deepcopy(snapshot)
    snap.update(sequence=3, owner_generation=2)
    digest = receipt_save(root, "snapshot.json", snap)
    receipt_save(
        root,
        "snapshot.commit.json",
        dict(schema=1, sha256=digest, sequence=3, owner_generation=2, publication_sequence=1),
    )
    for p in root.iterdir():
        os.utime(p, (NOW.timestamp(), NOW.timestamp()))
    with pytest.raises(ValueError):
        m.finalize_observe(home, root, now=NOW)


def test_absent_last_close_projection_and_checkpoint_exact(book, tmp_path):
    home, state, clock = book
    state["last_close"] = None
    (home / "state.json").write_text(json.dumps(state))
    artifact = strict_build(book, tmp_path)
    assert artifact["projection"]["last_close"] is None
    raw = m.projection_bytes(
        artifact["projection"],
        BINDING,
        artifact["source_home"],
        m.REFERENCE_SHA256,
        artifact["source_archive_sha256"],
    )
    assert raw == base64.b64decode(artifact["projection_bytes_b64"])
    tail = struct.pack("<i", 0) + _text("null") + _text("") + struct.pack("<qq", 0, 0)
    tail += _text("") + _text("")
    assert raw.endswith(tail)
    checkpoint = (
        _text("az03-migration-checkpoint-v1")
        + b"".join(
            _text(v)
            for v in [
                artifact["source_home"],
                artifact["hash"],
                m.REFERENCE_SHA256,
                artifact["source_archive_sha256"],
                artifact["projection_sha256"],
                "committed_native",
            ]
        )
        + struct.pack("<qqqqi", 1, 1, 2, 1, 0)
        + _text("null")
        + _text("")
        + struct.pack("<qq", 0, 0)
        + _text("")
        + _text("")
    )
    parsed = m._checkpoint(checkpoint, artifact)
    assert parsed["imported_sequence"] == 1 and parsed["commit_sequence"] == 2


def test_mql_source_consistency_for_task14():
    """Source-consistency only: checks the MQL files say what the design
    says. This does not execute MQL and is not native proof."""
    types = (ROOT / "mt5/Include/AZ03/Types.mqh").read_text()
    state_body = types.split("struct AZState", 1)[1].split("struct AZHealth", 1)[0]
    fields_body = state_body.split("AZState()", 1)[0]
    fields_body = re.sub(r"//[^\n]*", "", fields_body)
    members = [line.strip() for line in fields_body.split(";") if line.strip()]
    assert "AZMigrationCheckpoint migration" in state_body
    assert members[-1] == "AZMigrationCheckpoint migration"
    codec = (ROOT / "mt5/Include/AZ03/StateCodec.mqh").read_text()
    state_codec = codec.split("bool AZStateCodeAZState", 1)[1]
    assert state_codec.index("AZStateCodeAZMigrationCheckpoint") > state_codec.index(
        "AZStateCodeAZControllerCheckpoint"
    )
    journal = (ROOT / "mt5/Include/AZ03/Journal.mqh").read_text()
    assert "schema!=2" in journal and "schema=2" in journal
    telemetry = (ROOT / "mt5/Include/AZ03/Telemetry.mqh").read_text()
    assert "m_account.complete" in telemetry
    panel = (ROOT / "mt5/Include/AZ03/Panel.mqh").read_text()
    assert "ImportMigration" in panel and "CommitMigration" in panel
    assert "import_migration" in panel and "commit_migration" in panel
    migration = (ROOT / "mt5/Include/AZ03/Migration.mqh").read_text()
    assert "AZImportMigration" in migration and "AZWriteMigrationReceipt" in migration
    assert "az03-migration-checkpoint-v1" in migration
    cases = (ROOT / "mt5/Tests/AZ03/MigrationCases.mqh").read_text()
    listed = len(set(re.findall(r"MIG-(\d+)", cases)))
    suites = json.loads((ROOT / "mt5/Tests/AZ03/suites.json").read_text())
    # Micro-fix (re-review F1): 27 native MIG cases (MIG-01..27) PLUS the
    # harness bootstrap assertion (actual_native_version, run in OnInit
    # before any suite function and counted in az_assertions, which the
    # summary writes as case_count). Registry/summary total is therefore
    # 28 = 27 + 1 bootstrap, plus five preexisting regional-lock cases
    # and 13 ROUND32 operator migration readiness cases: total46.
    assert listed == 27
    assert cases.count('"operator_migration_') == 13
    assert suites["migration"]["case_count"] == 46
    assert suites["migration"]["expected_failures"] == 0


def test_finalize_sends_nothing_and_takes_no_native_lock(book, tmp_path, monkeypatch):
    """finalize_observe holds only home locks (bot.lock/ownership.lock)
    and writes only home files; the native root bytes must be identical."""
    home, artifact, root, _, _, _ = _committed(book, tmp_path, monkeypatch)
    before = {p.name: p.read_bytes() for p in root.iterdir()}
    result = m.finalize_observe(home, root, now=NOW)
    assert result["state"] == "committed_native"
    assert {p.name: p.read_bytes() for p in root.iterdir()} == before
    assert not (root / "owner.bin").exists()
