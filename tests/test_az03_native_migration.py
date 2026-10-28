"""Task 14 tests: artifact build/verify/apply-observe refusals."""

import json
from pathlib import Path

import pytest

from az03_native.migration import apply_observe, build_migration, verify_migration

BINDING = {"server": "s", "login": "1", "symbol": "NAS100", "magic": "9713"}
BROKER = {
    "schema": "az03.migration.broker.v1",
    "server": "s",
    "login": "1",
    "symbol": "NAS100",
    "magic": "9713",
    "positions": [],
    "orders": [],
    "amendments": [],
    "halt": None,
    "daily_evidence_age_hours": 2,
}


def _home(tmp_path, *, halt=None, intent=None):
    home = tmp_path / "home"
    home.mkdir(parents=True)
    (home / "config.json").write_text(json.dumps({**BINDING, "mode": "observe"}))
    state = {"halt": halt, "intent": intent, "amendment": None, "consumed": []}
    (home / "state.json").write_text(json.dumps(state))
    return home


def test_prepare_dry_run_writes_nothing_and_apply_observe_fences(tmp_path):
    home = _home(tmp_path)
    artifact = build_migration(home, "ref", tmp_path / "out.json", dry_run=True)
    assert not (tmp_path / "out.json").exists()
    assert artifact["state"] == "prepared"
    artifact = build_migration(home, "ref", tmp_path / "out.json", dry_run=False)
    assert (tmp_path / "out.json").exists()
    ok, errors = verify_migration(artifact, BROKER)
    assert ok, errors
    handoff = apply_observe(home, artifact, BROKER)
    assert handoff["state"] == "staged"
    assert json.loads((home / "config.json").read_text())["execution_owner"] == "handoff_pending"
    assert (home / "migration-handoff.json").exists()


def test_refusals(tmp_path):
    home = _home(tmp_path)
    artifact = build_migration(home, "ref", tmp_path / "out.json")
    assert verify_migration(artifact, {**BROKER, "positions": [{"ticket": "1"}]})[0] is False
    assert verify_migration(artifact, {**BROKER, "daily_evidence_age_hours": 25})[0] is False
    assert verify_migration(artifact, {**BROKER, "server": "other"})[0] is False
    tampered = dict(artifact)
    tampered["binding"] = {**BINDING, "magic": "9999"}
    assert verify_migration(tampered, BROKER)[0] is False
    halted_home = _home(tmp_path / "h", halt="some_halt")
    halted = build_migration(halted_home, "ref", tmp_path / "o2.json")
    assert verify_migration(halted, BROKER)[0] is False
    with pytest.raises(ValueError):
        apply_observe(home, artifact, {**BROKER, "orders": [{"ticket": "2"}]})
    # Nothing was deleted or fenced by the refused apply.
    assert json.loads((home / "config.json").read_text()).get("execution_owner") is None
    assert (home / "state.json").exists()


def test_ps1_has_no_chart_or_algotrading_activation():
    ps1 = Path(__file__).parents[1].joinpath("scripts/install_az03_native.ps1").read_text()
    assert "AlgoTrading" in ps1  # only in prohibition comments
    assert "ChartOpen" not in ps1
    assert "Remove-Item" not in ps1
    assert "Move-Item" not in ps1
