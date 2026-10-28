"""Actual migration CLI, isolated files; no account inspection or cutover."""

import json
import os
import subprocess
import sys
from pathlib import Path

from test_az03_native_migration_strict import REFERENCE
from test_az03_native_migration_strict import book as migration_book

book = migration_book

ROOT = Path(__file__).parents[1]


def cli(tmp_path, *args):
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts/migrate_az03_native.py"), *args],
        capture_output=True,
        text=True,
        timeout=20,
        env={
            **os.environ,
            "APPDATA": str(tmp_path),
            "LOCALAPPDATA": str(tmp_path),
            "PYTHONDONTWRITEBYTECODE": "1",
        },
    )


def test_cli_prepare_requires_real_reference_and_preserves_config(book, tmp_path):
    home, _, clock = book
    clockpath = tmp_path / "clock.json"
    clockpath.write_text(json.dumps(clock))
    output = tmp_path / "artifact.json"
    before = (home / "config.json").read_bytes()
    result = cli(
        tmp_path,
        "prepare",
        "--home",
        str(home),
        "--output",
        str(output),
        "--reference",
        str(REFERENCE),
        "--clock-map",
        str(clockpath),
    )
    assert result.returncode == 0, result.stderr
    assert output.is_file() and (home / "config.json").read_bytes() == before
    inspected = cli(tmp_path, "inspect", "--home", str(home), "--artifact", str(output))
    assert inspected.returncode == 0, inspected.stderr
    summary = json.loads(inspected.stdout)
    assert summary["hash"] == json.loads(output.read_text())["hash"]
    assert "sources" not in summary and "legacy_state" not in summary


def test_cli_never_defaults_to_reference_identifier(book, tmp_path):
    home, _, _ = book
    result = cli(tmp_path, "prepare", "--home", str(home), "--output", str(tmp_path / "a"))
    assert result.returncode != 0 and "reference" in result.stderr
    assert not (tmp_path / "a").exists()


def test_finalize_cannot_create_or_authorize_commit_receipt(book, tmp_path):
    home, _, _ = book
    before = {p.name: p.read_bytes() for p in home.iterdir()}
    result = cli(tmp_path, "finalize-observe", "--home", str(home), "--receipt-root", str(tmp_path))
    assert result.returncode != 0
    assert "journal-bound receipt" in result.stdout
    assert {p.name: p.read_bytes() for p in home.iterdir()} == before
