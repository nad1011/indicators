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


def test_explicit_cost_profile_is_saved_with_provenance(tmp_path):
    profile = tmp_path / "costs.json"
    profile.write_text(
        json.dumps(
            {
                "source": "The5ers official NAS100 $0 commission",
                "costs": [
                    {"name": "zero"},
                    {"name": "history", "use_historical_spread": True},
                    {"name": "stress", "spread_points": 2, "slippage_points": 1},
                ],
            }
        )
    )
    output = tmp_path / "report"
    run = subprocess.run(
        [
            sys.executable,
            "scripts/run_research.py",
            "--source",
            "fixture",
            "--cost-config",
            str(profile),
            "--output",
            str(output),
        ],
        capture_output=True,
        text=True,
    )
    assert run.returncode == 0, run.stderr
    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    assert len(manifest["costs"]) == 3
    assert manifest["provenance"]["cost_profile"]["source"].startswith("The5ers")


def test_cached_acquisition_range_is_preserved_when_tail_is_missing(tmp_path):
    from indicators.cli import STREAMS, fixture_streams
    from indicators.domain import canonical_json
    from indicators.storage import Store

    path = tmp_path / "cache.sqlite"
    streams = fixture_streams()
    with Store(path) as store:
        for key in STREAMS:
            store.upsert_candles(streams[key])
    path.with_suffix(".acquisition.json").write_text(
        canonical_json(
            dict(source="mt5", start="2024-01-01T00:00:00+00:00", end="2024-01-03T00:00:00+00:00")
        )
    )
    output = tmp_path / "out"
    result = subprocess.run(
        [sys.executable, "scripts/run_research.py", "--cache", str(path), "--output", str(output)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["end"] == "2024-01-03T00:00:00+00:00"
    assert manifest["coverage"]["NAS100_M5"]["coverage_complete"] is False
