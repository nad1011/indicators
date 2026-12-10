from dataclasses import replace
from datetime import UTC, datetime

from indicators import domain, storage


def test_sqlite_upsert_refresh_and_restart(tmp_path):
    path = tmp_path / "research.sqlite"
    bar = domain.Candle("NAS100", "M5", datetime(2024, 1, 1, tzinfo=UTC), 100, 102, 99, 101, 1)
    with storage.Store(path) as store:
        store.upsert_candles([bar])
        store.upsert_candles([replace(bar, close=100.5)])
        store.save_setup({"setup_id": "abc", "entry": 100})
        store.save_setup({"setup_id": "abc", "entry": 100})
    with storage.Store(path) as store:
        bars = store.load_candles("NAS100", "M5")
        assert len(bars) == 1
        assert bars[0].close == 100.5
        assert len(store.setups()) == 1


def test_finite_json_preserves_reason_for_undefined_metrics():
    value = domain.json_safe({"profit_factor": float("inf"), "expectancy": float("nan")})
    assert value["profit_factor"] is None
    assert value["expectancy"] is None
    assert value["nonfinite_reasons"]["profit_factor"]


def test_scoring_snapshots_are_isolated_by_run_and_variant(tmp_path):
    with storage.Store(tmp_path / "store.db") as store:
        store.save_setup({"setup_id": "one", "total": 80}, run_id="run1", variant="new_as")
        store.save_setup({"setup_id": "one", "total": 60}, run_id="run1", variant="smt_ablation")
        store.save_setup({"setup_id": "one", "total": 85}, run_id="run2", variant="new_as")
        assert store.setups(run_id="run1", variant="new_as")[0]["total"] == 80
        assert store.setups(run_id="run1", variant="smt_ablation")[0]["total"] == 60
        assert store.setups(run_id="run2", variant="new_as")[0]["total"] == 85


def test_unknown_newer_schema_is_rejected_without_downgrade(tmp_path):
    import sqlite3

    import pytest

    path = tmp_path / "future.db"
    connection = sqlite3.connect(path)
    connection.execute("PRAGMA user_version=99")
    connection.close()
    with pytest.raises(ValueError, match="unsupported"):
        storage.Store(path)
    connection = sqlite3.connect(path)
    assert connection.execute("PRAGMA user_version").fetchone()[0] == 99
    connection.close()
