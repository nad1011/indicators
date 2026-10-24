"""Exercise the real runner boundary without touching an account terminal."""

import json
import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
RUNNER = ROOT / "scripts/test_az03_mql5.ps1"


def test_runner_rejects_production_data_path_and_stale_nonce(tmp_path):
    from az03_native.fixtures import validate_native_summary

    production = tmp_path / "AZ03-Native"
    result = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(RUNNER),
         "-Suite", "smoke", "-RunRoot", str(production)], capture_output=True, text=True,
    )
    assert result.returncode != 0
    assert "RunRoot must be inside" in result.stderr
    assert not production.exists()
    valid = {"nonce": "fresh", "failed": 0, "case_count": 1,
             "binding": "AZ03-Test/fresh/", "execution_context": "tester",
             "cases": {"actual_native_version": 6230}}
    assert validate_native_summary(valid, "fresh")["accepted"] is True
    stale_nonce_result = validate_native_summary({**valid, "nonce": "old"}, "fresh")
    assert stale_nonce_result["accepted"] is False
    assert validate_native_summary({**valid, "failed": 1}, "fresh")["accepted"] is False
    assert validate_native_summary({**valid, "binding": "AZ03-Native/"}, "fresh")[
        "accepted"
    ] is False
    assert validate_native_summary({**valid, "execution_context": "python"}, "fresh")[
        "accepted"
    ] is False


@pytest.mark.skipif(
    os.environ.get("AZ03_NATIVE_INTEGRATION") != "1",
    reason="opt-in native gate BLOCKED: isolated MT5 Tester requires account authorization",
)
def test_native_smoke_has_fresh_real_assertions():
    from az03_native.fixtures import validate_native_summary

    latest = ROOT / ".tmp/az03-native-tests/latest-smoke.json"
    assert latest.is_file(), "run the native smoke suite; Python execution is not native evidence"
    evidence = json.loads(latest.read_text())
    summary = json.loads(Path(evidence["summary_path"]).read_text())
    assert validate_native_summary(summary, evidence["nonce"])["accepted"] is True
    assert summary["cases"]["actual_native_version"] > 0
    assert summary["case_count"] == 1
    assert evidence["compile_errors"] == evidence["compile_warnings"] == 0
    assert Path(evidence["journal_path"]).is_file()


def test_runner_accepts_guarded_worktree_name_before_checking_tools():
    result = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(RUNNER),
         "-Suite", "smoke", "-RunRoot", str(ROOT / ".tmp/az03-native-tests"),
         "-Terminal", str(ROOT / ".tmp/missing-terminal.exe")],
        capture_output=True, text=True,
    )
    assert result.returncode != 0
    assert "Native MetaEditor and Terminal prerequisites are missing" in result.stderr


@pytest.mark.skipif(
    os.environ.get("AZ03_NATIVE_INTEGRATION") != "1",
    reason="opt-in native gate BLOCKED: genuine native deliberate assertion has not executed",
)
def test_native_deliberate_failure_reaches_python():
    latest = ROOT / ".tmp/az03-native-tests/latest-smoke-red.json"
    assert latest.is_file(), "run native smoke-red to prove assertion failures reach Python"
    evidence = json.loads(latest.read_text())
    summary = json.loads(Path(evidence["summary_path"]).read_text())
    assert evidence["accepted"] is False
    assert summary["nonce"] == evidence["nonce"]
    assert summary["failed"] == 1
    assert summary["cases"]["actual_native_version"] > 0
