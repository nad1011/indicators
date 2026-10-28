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
