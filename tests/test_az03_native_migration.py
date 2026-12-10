"""Actual migration CLI, isolated files; no account inspection or cutover."""

import json
import os
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

from test_az03_native_migration_strict import REFERENCE, build, envelope, startup
from test_az03_native_migration_strict import book as migration_book

from az03_native import migration as m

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


def test_cli_apply_stages_in_explicit_observed_native_root(book, tmp_path):
    home, _, _ = book
    artifact = build(book, tmp_path)
    artifact_path = tmp_path / "prepared.json"
    artifact_path.write_bytes(m._canonical(artifact))
    now = datetime.now(UTC) - timedelta(seconds=1)
    broker = envelope()
    broker["observed_utc"] = now.isoformat()
    broker["clock"].update(
        utc=now.isoformat(), server_epoch=int(now.timestamp()) + broker["clock"]["offset"]
    )
    day = datetime.fromtimestamp(broker["clock"]["server_epoch"], UTC).date().isoformat()
    broker["server_day"] = day
    broker["daily"].update(
        server_day=day, captured_utc=now.isoformat(),
        expires_utc=(now + timedelta(hours=1)).isoformat(),
    )
    attestation = startup()
    attestation["confirmed_utc"] = now.isoformat()
    broker_path, startup_path = tmp_path / "broker.json", tmp_path / "startup.json"
    broker_path.write_text(json.dumps(broker))
    startup_path.write_text(json.dumps(attestation))
    root = tmp_path / "actual-common-files" / "AZ03-Native" / m.binding_directory_hash(
        artifact["binding"]
    )
    result = cli(
        tmp_path, "apply-observe", "--home", str(home), "--artifact", str(artifact_path),
        "--broker", str(broker_path), "--observe-startup", str(startup_path),
        "--native-root", str(root),
    )
    assert result.returncode == 0, result.stdout + result.stderr
    handoff = json.loads((home / "migration-handoff.json").read_text())
    assert handoff["native_root"] == str(root)
    assert (root / "migration.staged.json").is_file()
    assert not (root / "migration.commit.json").exists()
