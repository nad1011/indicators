"""Execute the actual Windows installer only against temporary fixtures."""

import hashlib
import json
import os
import socket
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(os.name != "nt", reason="actual Windows installer")
ROOT = Path(__file__).parents[1]
BINDING = {"server": "fixture", "login": "1", "symbol": "NAS100", "magic": "9713"}


def prepared(tmp_path, owner="native"):
    home, telemetry = tmp_path / "legacy", tmp_path / "telemetry"
    home.mkdir()
    telemetry.mkdir()
    (home / "config.json").write_text(json.dumps({**BINDING, "execution_owner": owner}))
    (home / "binding.json").write_text(json.dumps({**BINDING, "password": "must-not-copy"}))
    handoff = {"schema": "az03.migration.v1", "state": "committed_native",
               "binding": BINDING, "artifact_hash": "a" * 64}
    (home / "migration-handoff.json").write_text(json.dumps(handoff))
    native = {**handoff, "schema": "az03.migration.commit.v1", "mode": "Observe",
              "owner_generation": 1}
    raw = json.dumps(native).encode()
    (telemetry / "migration.commit.json").write_bytes(raw)
    (telemetry / "migration.commit.json.commit").write_text(json.dumps({
        "schema": 1, "sha256": hashlib.sha256(raw).hexdigest(),
    }))
    return home, telemetry


def install(tmp_path, home, telemetry, *, apply=False, port=0):
    if not port:
        with socket.socket() as candidate:
            candidate.bind(("127.0.0.1", 0))
            port = candidate.getsockname()[1]
    args = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
            str(ROOT / "scripts/install_az03_native_monitor.ps1"),
            "-TelemetryRoot", str(telemetry), "-BindingConfig", str(home / "binding.json"),
            "-OwnershipHome", str(home), "-InstallRoot", str(tmp_path / "installed"),
            "-PythonExecutable", str(Path(sys.executable).resolve()),
            "-ShortcutPath", str(tmp_path / "fixture-monitor.lnk"), "-Port", str(port)]
    if apply:
        args.append("-Apply")
    return subprocess.run(args, capture_output=True, text=True, timeout=20)


def test_real_preview_writes_nothing(tmp_path):
    home, telemetry = prepared(tmp_path)
    before = {str(p): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    result = install(tmp_path, home, telemetry)
    assert result.returncode == 0, result.stderr
    assert {str(p): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == before


def test_real_apply_creates_readonly_launcher_and_shortcut(tmp_path):
    home, telemetry = prepared(tmp_path)
    result = install(tmp_path, home, telemetry, apply=True)
    assert result.returncode == 0, result.stderr
    folder = tmp_path / "installed"
    config = (folder / "monitor-only-config.json").read_text(encoding="utf-8-sig")
    assert json.loads(config) == BINDING
    assert "must-not-copy" not in config
    launcher = (folder / "az03-native-monitor-launcher.ps1").read_text(encoding="utf-8-sig")
    assert "az03_native_monitor.py" in launcher
    assert "az03_mt5_bot.py" not in launcher
    assert (tmp_path / "fixture-monitor.lnk").is_file()


def test_real_apply_refuses_python_owner_and_occupied_listener(tmp_path):
    home, telemetry = prepared(tmp_path, owner="python")
    assert install(tmp_path, home, telemetry, apply=True).returncode != 0
    assert not (tmp_path / "installed").exists()
    (home / "config.json").write_text(json.dumps({**BINDING, "execution_owner": "native"}))
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        result = install(tmp_path, home, telemetry, apply=True, port=listener.getsockname()[1])
    assert result.returncode != 0
    assert not (tmp_path / "installed").exists()


def test_actual_reinstall_retains_shortcut_and_config_backups(tmp_path):
    home, telemetry = prepared(tmp_path)
    assert install(tmp_path, home, telemetry, apply=True).returncode == 0
    link = tmp_path / "fixture-monitor.lnk"
    original = link.read_bytes()
    assert install(tmp_path, home, telemetry, apply=True).returncode == 0
    backups = list(tmp_path.glob("fixture-monitor.lnk.before-native-*"))
    assert len(backups) == 1 and backups[0].read_bytes() == original
    assert len(list((tmp_path / "installed").glob("monitor-only-config.json.before-native-*"))) == 1


def test_wrong_native_binding_refuses_before_installation(tmp_path):
    home, telemetry = prepared(tmp_path)
    path = telemetry / "migration.commit.json"
    native = json.loads(path.read_text())
    native["binding"]["login"] = "2"
    raw = json.dumps(native).encode()
    path.write_bytes(raw)
    path.with_suffix(".json.commit").write_text(json.dumps({
        "schema": 1, "sha256": hashlib.sha256(raw).hexdigest(),
    }))
    assert install(tmp_path, home, telemetry, apply=True).returncode != 0
    assert not (tmp_path / "installed").exists()


@pytest.mark.parametrize("generation", ["not-a-generation", 1.5, True])
def test_import_generation_requires_positive_integer(tmp_path, generation):
    home, telemetry = prepared(tmp_path)
    path = telemetry / "migration.commit.json"
    native = json.loads(path.read_text())
    native["owner_generation"] = generation
    raw = json.dumps(native).encode()
    path.write_bytes(raw)
    path.with_suffix(".json.commit").write_text(json.dumps({
        "schema": 1, "sha256": hashlib.sha256(raw).hexdigest(),
    }))
    assert install(tmp_path, home, telemetry, apply=True).returncode != 0
    assert not (tmp_path / "installed").exists()


@pytest.mark.parametrize("leaf", ["config.json", "migration-handoff.json", "ownership.lock"])
def test_owner_evidence_and_lock_leaf_reparses_refused(tmp_path, leaf):
    home, telemetry = prepared(tmp_path)
    path = home / leaf
    content = path.read_bytes() if path.exists() else b"0"
    if path.exists():
        path.unlink()
    outside = tmp_path / "outside-evidence.json"
    outside.write_bytes(content)
    try:
        path.symlink_to(outside)
    except OSError:
        pytest.skip("OS does not permit current user to create symlink")
    assert install(tmp_path, home, telemetry, apply=True).returncode != 0
    assert not (tmp_path / "installed").exists()
    assert outside.read_bytes() == content
