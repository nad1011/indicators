"""Journal-bound explicit native commit reflection. All native bytes are fixtures."""

import copy
import hashlib
import json
import os
import struct
from contextlib import contextmanager
from pathlib import Path

import pytest
from test_az03_native_migration_strict import BINDING, NOW, build, startup
from test_az03_native_migration_strict import book as migration_book

from az03_native import migration as m

book = migration_book


_REAL_GUARD = m.native_cutover_guard


@contextmanager
def _staging_guard(home, binding, **kw):
    root = Path(home).parent / "AZ03-Native" / m.binding_directory_hash(binding)
    with _REAL_GUARD(home, binding, staged_root=root, **kw) as staged:
        yield staged


def text(value):
    raw = value.encode()
    return struct.pack("<i", len(raw)) + raw


def checkpoint(a):
    close = a["projection"]["last_close"]
    return (
        text("az03-migration-checkpoint-v1")
        + b"".join(
            text(v)
            for v in [
                a["source_home"],
                a["hash"],
                m.REFERENCE_SHA256,
                a["source_archive_sha256"],
                a["projection_sha256"],
                "committed_native",
            ]
        )
        + struct.pack("<qqqqi", 1, 1, 2, 1, 1)
        + text(m._canonical(close["original"]).decode())
        + text(close["utc_text"])
        + struct.pack("<qq", close["utc_epoch"], close["server_epoch"])
        + text(close["clock_map_id"])
        + text(close["clock_map_sha256"])
    )


def record(sequence, generation, tail):
    # Explicit binding wire, field by field, in the native codec order
    # (Types.mqh AZBinding / StateCodec AZStateCodeAZBinding / migration.py
    # _journal_records): server, login, symbol, magic. Never spread
    # BINDING.values(): the shared BINDING dict is mutated by earlier
    # strict-envelope tests (an "undeclared" field), so spreading it leaked
    # a bool into this text field and hid the real journal bytes.
    binding_wire = [BINDING[key] for key in ("server", "login", "symbol", "magic")]
    prefix = b"".join(
        text(v) for v in ["az03-native-v1", "state", "broker", *binding_wire])
    payload = (
        prefix
        + struct.pack("<i", 0)
        + text("")
        + text("state-original")
        + struct.pack("<iqq", 2, sequence, generation)
        + tail
    )
    head = struct.pack("<qqqi", 0x415A30334A4E4C31, sequence, generation, len(payload))
    return head + hashlib.sha256(payload).hexdigest().encode() + payload + struct.pack(
        "<qq", 0x415A3033434F4D31, sequence
    ), payload


def save(root, name, value):
    raw = m._canonical(value)
    (root / name).write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


@pytest.fixture
def committed(book, tmp_path, monkeypatch):
    home, _, _ = book
    a = build(book, tmp_path)
    root = tmp_path / "AZ03-Native" / m.binding_directory_hash(BINDING)
    monkeypatch.setattr(m, "native_cutover_guard", _staging_guard)
    m.apply_observe(
        home,
        a,
        __import__("test_az03_native_migration_strict").envelope(),
        now=NOW,
        observe_startup=startup(),
    )
    tail = checkpoint(a)
    (root / "migration.checkpoint.bin").write_bytes(tail)
    first, _ = record(1, 1, text("preimport"))
    second, payload = record(2, 1, tail)
    (root / "journal.bin").write_bytes(first + second)
    receipt = dict(
        schema="az03.migration.commit.v1",
        state="committed_native",
        mode="Observe",
        binding={k: BINDING[k] for k in ("server", "login", "symbol", "magic")},
        source_home=a["source_home"],
        artifact_hash=a["hash"],
        reference_sha256=m.REFERENCE_SHA256,
        source_archive_sha256=a["source_archive_sha256"],
        projection_sha256=a["projection_sha256"],
        build_hash="b" * 64,
        owner_generation=1,
        journal_sequence=2,
        commit_sequence=2,
        commit_generation=1,
        journal_payload_sha256=hashlib.sha256(payload).hexdigest(),
        checkpoint_sha256=hashlib.sha256(tail).hexdigest(),
    )
    digest = save(root, "migration.commit.json", receipt)
    save(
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
        account=dict(
            complete=True, history_complete=True, connected=True, snapshot_digest="c" * 64
        ),
    )
    digest = save(root, "snapshot.json", snapshot)
    save(
        root,
        "snapshot.commit.json",
        dict(schema=1, sha256=digest, sequence=2, owner_generation=1, publication_sequence=1),
    )
    for p in root.iterdir():
        os.utime(p, (NOW.timestamp(), NOW.timestamp()))
    return home, a, root, receipt, snapshot


def test_finalize_reflects_existing_explicit_native_commit_without_modifying_native(committed):
    home, a, root, _, _ = committed
    native = {p.name: p.read_bytes() for p in root.iterdir()}
    result = m.finalize_observe(home, root, now=NOW)
    assert result["state"] == "committed_native" and result["artifact_hash"] == a["hash"]
    config = json.loads((home / "config.json").read_text())
    assert (
        config["execution_owner"] == "native"
        and config["mode"] == "observe"
        and config["live_authorized"] is False
    )
    assert {p.name: p.read_bytes() for p in root.iterdir()} == native
    assert m.finalize_observe(home, root, now=NOW) == result


@pytest.mark.parametrize(
    "change",
    [
        "missing_receipt",
        "torn_journal",
        "changed_checkpoint",
        "stale_snapshot",
        "wrong_generation",
        "wrong_build",
        "missing_inventory",
    ],
)
def test_unproven_commit_never_reflects_or_creates_receipts(committed, change):
    home, _, root, _, snapshot = committed
    before = (home / "config.json").read_bytes()
    if change == "missing_receipt":
        (root / "migration.commit.json").unlink()
    elif change == "torn_journal":
        p = root / "journal.bin"
        p.write_bytes(p.read_bytes()[:-1])
    elif change == "changed_checkpoint":
        p = root / "migration.checkpoint.bin"
        p.write_bytes(p.read_bytes() + b"extra")
    elif change == "stale_snapshot":
        os.utime(root / "snapshot.json", (NOW.timestamp() - 30, NOW.timestamp() - 30))
    else:
        altered = copy.deepcopy(snapshot)
        if change == "wrong_generation":
            altered["owner_generation"] = 2
        elif change == "wrong_build":
            altered["build_hash"] = "d" * 64
        else:
            altered["account"].pop("complete")
        digest = save(root, "snapshot.json", altered)
        save(
            root,
            "snapshot.commit.json",
            dict(
                schema=1,
                sha256=digest,
                sequence=2,
                owner_generation=altered["owner_generation"],
                publication_sequence=1,
            ),
        )
        os.utime(root / "snapshot.json", (NOW.timestamp(), NOW.timestamp()))
        os.utime(root / "snapshot.commit.json", (NOW.timestamp(), NOW.timestamp()))
    native = {p.name: p.read_bytes() for p in root.iterdir()}
    with pytest.raises(ValueError):
        m.finalize_observe(home, root, now=NOW)
    assert (home / "config.json").read_bytes() == before
    assert {p.name: p.read_bytes() for p in root.iterdir()} == native
