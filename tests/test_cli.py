import json
import subprocess
import sys


def test_fixture_cli_exports_all_artifacts_and_is_reproducible(tmp_path):
    args = [
        sys.executable,
        "scripts/run_research.py",
        "--source",
        "fixture",
        "--output",
        str(tmp_path),
        "--stress-spread",
        "0.1",
        "--stress-slippage",
        "0.1",
        "--stress-commission",
        "0",
    ]
    first = subprocess.run(args, capture_output=True, text=True)
    assert first.returncode == 0, first.stderr
    before = (tmp_path / "trades.json").read_bytes()
    second = subprocess.run(args, capture_output=True, text=True)
    assert second.returncode == 0, second.stderr
    assert (tmp_path / "trades.json").read_bytes() == before
    manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["source"] == "fixture"
    assert manifest["performance_status"] == "fixture_only"


def test_cli_no_data_is_actionable_and_never_generates_fake_performance(tmp_path):
    run = subprocess.run(
        [
            sys.executable,
            "scripts/run_research.py",
            "--cache",
            str(tmp_path / "empty.db"),
            "--output",
            str(tmp_path / "out"),
        ],
        capture_output=True,
        text=True,
    )
    assert run.returncode == 2
    assert "no NAS100 M5 data" in run.stderr
    assert not (tmp_path / "out" / "trades.csv").exists()
