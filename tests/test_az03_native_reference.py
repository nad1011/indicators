"""Catch HEAD-only freezes and filtered or rewritten archive exports."""

import gc
import hashlib
import json
import sqlite3
import subprocess
from pathlib import Path


def test_reference_includes_dirty_transitive_bytes(tmp_path):
    from az03_native.reference import freeze_reference

    workspace = tmp_path / "workspace"
    package = workspace / "src/az03_mt5"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("")
    (package / "strategy.py").write_text("from dependency import VALUE\n")
    dependency = workspace / "src/dependency.py"
    dependency.write_bytes(b"VALUE = 'committed'\n")
    subprocess.run(["git", "init", str(workspace)], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(workspace), "add", "."], check=True)
    subprocess.run(
        ["git", "-C", str(workspace), "-c", "user.name=Fixture", "-c",
         "user.email=fixture@example.invalid", "commit", "-qm", "fixture"], check=True,
    )
    dirty_reference_bytes = b"VALUE = 'dirty transitive reference'\r\n"
    dependency.write_bytes(dirty_reference_bytes)
    recovery = package / "closed_trade.py"
    recovery.write_bytes(b"# untracked recovery\r\n")
    fixture = workspace / "tests/test_az03_mt5_recovery.py"
    fixture.parent.mkdir()
    fixture.write_text("# exact existing test\n")
    scripts = workspace / "scripts"
    scripts.mkdir()
    (scripts / "repair_az03_windows_time.ps1").write_bytes(b"# clock support\r\n")
    (scripts / "export_az03_native_reference.py").write_text("# new native tooling\n")
    result = freeze_reference(workspace, tmp_path / "frozen")
    frozen_bytes = (tmp_path / "frozen/bytes/src/dependency.py").read_bytes()
    assert frozen_bytes == dirty_reference_bytes
    assert result["files"]["src/dependency.py"]["sha256"] == hashlib.sha256(
        dirty_reference_bytes
    ).hexdigest()
    assert "src/dependency.py" in result["loaded_project_files"]
    assert (tmp_path / "frozen/bytes/src/az03_mt5/closed_trade.py").read_bytes() == (
        recovery.read_bytes()
    )
    assert "tests/test_az03_mt5_recovery.py" in result["files"]
    assert "scripts/repair_az03_windows_time.ps1" in result["files"]
    assert "scripts/export_az03_native_reference.py" not in result["files"]
    assert result["git_head"] and result["python_version"] and result["fixtures"]


def test_export_preserves_all_rows_and_flags(tmp_path):
    from az03_native.fixtures import export_pack

    source = tmp_path / "archive.sqlite"
    with sqlite3.connect(source) as db:
        db.executescript("""
            CREATE TABLE bars (id TEXT PRIMARY KEY, epoch INTEGER, close REAL);
            INSERT INTO bars VALUES ('gap', 1770000300, 104.25), ('first',1770000000,101.0);
            CREATE TABLE quality (id TEXT, flag TEXT);
            INSERT INTO quality VALUES ('gap','missing_minute'), ('first','clock_unknown');
        """)
    source.with_suffix(".clock.json").write_text('{"time_basis":"broker"}')
    before = source.read_bytes()
    result = export_pack(source, tmp_path / "pack")
    rows = [json.loads(line) for line in (
        tmp_path / "pack/tables/bars.jsonl"
    ).read_text().splitlines()]
    exported_row_ids = [row["values"][0] for row in rows]
    original_row_ids = ["gap", "first"]
    assert exported_row_ids == original_row_ids
    assert [row["rowid"] for row in rows] == [1, 2]
    flags = [json.loads(line)["values"][1] for line in (
        tmp_path / "pack/tables/quality.jsonl"
    ).read_text().splitlines()]
    assert flags == ["missing_minute", "clock_unknown"]
    assert source.read_bytes() == before
    assert json.loads((tmp_path / "pack/archive.clock.json").read_text()) == {
        "time_basis": "broker"
    }
    for name, entry in result["files"].items():
        actual = hashlib.sha256((tmp_path / "pack" / name).read_bytes()).hexdigest()
        assert actual == entry["sha256"]


def test_freeze_refuses_existing_output(tmp_path):
    import pytest

    from az03_native.reference import freeze_reference

    with pytest.raises(FileExistsError):
        freeze_reference(Path(__file__).parents[1], tmp_path)


def test_export_rejects_wal_snapshot_without_touching_archive(tmp_path):
    import pytest

    from az03_native.fixtures import export_pack

    source = tmp_path / "wal.sqlite"
    writer = sqlite3.connect(source)
    try:
        writer.execute("PRAGMA journal_mode=WAL")
        writer.execute("CREATE TABLE bars(id INTEGER)")
        writer.execute("INSERT INTO bars VALUES(1)")
        writer.commit()
        original = {path.name: path.read_bytes() for path in tmp_path.iterdir()}
        with pytest.raises(ValueError, match="WAL|journal"):
            export_pack(source, tmp_path / "pack")
        assert {path.name: path.read_bytes() for path in tmp_path.iterdir()} == original
        assert not (tmp_path / "pack").exists()
    finally:
        writer.close()


def test_export_releases_archive_handle_before_return(tmp_path):
    from az03_native.fixtures import export_pack

    source = tmp_path / "archive.sqlite"
    writer = sqlite3.connect(source)
    writer.execute("CREATE TABLE bars(id INTEGER)")
    writer.commit()
    writer.close()
    gc.disable()
    try:
        export_pack(source, tmp_path / "pack")
        source.rename(tmp_path / "renamed.sqlite")
        (tmp_path / "renamed.sqlite").unlink()
        assert not list(tmp_path.glob("*.sqlite*"))
    finally:
        gc.enable()
