"""Task 14 legacy-ownership tests (offline, no MT5).

The legacy package imports ``indicators`` modules that are not
available in this VM's PYTHONPATH for every file, so ownership.py
itself is loaded standalone via importlib. The gate behaviour it
encodes is: missing key -> python; native/handoff_pending ->
Python writes refuse; unknown/malformed -> blocked.
"""

import importlib.util
import json
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location(
    "az03_ownership",
    Path(__file__).parents[1] / "src/az03_mt5/ownership.py",
)
ownership = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ownership)


def _home(tmp_path, config):
    home = tmp_path
    if config is not None:
        (home / "config.json").write_text(json.dumps(config))
    return home


def test_missing_key_defaults_to_python(tmp_path):
    assert ownership.read_owner(_home(tmp_path, {"mode": "observe"})) == "python"
    assert ownership.require_python(_home(tmp_path, {"mode": "observe"})) == "python"


def test_native_and_handoff_pending_refuse_python_writes(tmp_path):
    for owner in ("native", "handoff_pending"):
        with pytest.raises(ValueError):
            ownership.require_python(_home(tmp_path, {"execution_owner": owner}))


def test_unknown_and_malformed_block(tmp_path):
    with pytest.raises(ValueError):
        ownership.read_owner(_home(tmp_path, {"execution_owner": "bogus"}))
    home = tmp_path
    (home / "config.json").write_text("{not json")
    with pytest.raises(ValueError):
        ownership.read_owner(home)
    home2 = tmp_path / "h2"
    home2.mkdir()
    (home2 / "migration-handoff.json").write_text("{}")
    with pytest.raises(ValueError):
        ownership.read_owner(home2)


def test_python_owner_cannot_coexist_with_a_pending_handoff(tmp_path):
    home = _home(tmp_path, {"execution_owner": "python"})
    (home / "migration-handoff.json").write_text(json.dumps({"state": "staged"}))
    with pytest.raises(ValueError, match="contradict"):
        ownership.require_python(home)


def test_explicit_null_owner_is_not_the_legacy_missing_key_default(tmp_path):
    with pytest.raises(ValueError):
        ownership.read_owner(_home(tmp_path, {"execution_owner": None}))


def test_windows_deny_share_guard_excludes_m3_whole_file_open(tmp_path):
    import os
    import subprocess

    if os.name != "nt":
        pytest.skip("Windows sharing semantics")
    home = _home(tmp_path, {})
    script = tmp_path / "probe.ps1"
    script.write_text(
        "param([string]$LockPath)\n$ErrorActionPreference='Stop'; try { "
        "$f=[IO.File]::Open($LockPath,[IO.FileMode]::OpenOrCreate,"
        "[IO.FileAccess]::ReadWrite,[IO.FileShare]::None); $f.Dispose(); exit 0 } catch { exit 7 }"
    )
    command = ["powershell", "-NoProfile", "-File", str(script), str(home / "ownership.lock")]
    with ownership.python_write_guard(home):
        result = subprocess.run(command, capture_output=True, timeout=20)
        assert result.returncode == 7
    assert subprocess.run(command, capture_output=True, timeout=20).returncode == 0


def test_guard_holds_lock_through_actual_write_and_rechecks_owner(tmp_path):
    home = _home(tmp_path, {})
    with ownership.python_write_guard(home):
        with pytest.raises(RuntimeError):
            with ownership.ownership_guard(home):
                pytest.fail("second writer entered the send exclusion")
    (home / "config.json").write_text(json.dumps({"execution_owner": "native"}))
    sent = []
    with pytest.raises(ValueError):
        with ownership.python_write_guard(home):
            sent.append("financial action")
    assert not sent
