"""M1 tests: strict read-only telemetry adapter.

No terminal, MetaTrader5, legacy dashboard or trading helper is
imported. Fixtures are committed snapshot/commit pairs built with
the Task 13 publication identity, not live data.
"""

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from az03_native.telemetry import read_events, read_snapshot

BINDING = {"server": "fixture", "login": "9007199254740993", "symbol": "NAS100", "magic": "9713"}
NOW = datetime.now(UTC)


def write_snapshot(
    root: Path,
    *,
    generation=1,
    publication=1,
    uptime=1000,
    sequence=5,
    binding=None,
    extra=None,
):
    body = {
        "schema": 1,
        "sequence": sequence,
        "owner_generation": generation,
        "publication_sequence": publication,
        "published_uptime_msc": uptime,
        "binding": binding if binding is not None else BINDING,
        "positions": [{"ticket": "9007199254740993", "direction": "long"}],
    }
    if extra:
        body.update(extra)
    raw = json.dumps(body).encode()
    marker = {
        "schema": 1,
        "sequence": sequence,
        "owner_generation": generation,
        "publication_sequence": publication,
        "sha256": hashlib.sha256(raw).hexdigest(),
    }
    (root / "snapshot.json").write_bytes(raw)
    (root / "snapshot.commit.json").write_text(json.dumps(marker))
    return body


def test_valid_snapshot_and_string_large_id(tmp_path):
    write_snapshot(tmp_path)
    result = read_snapshot(tmp_path, BINDING, datetime.now(UTC))
    assert result["valid"] is True
    assert result["stale"] is False
    assert result["data"]["positions"][0]["ticket"] == "9007199254740993"


def test_partial_snapshot_never_healthy(tmp_path):
    write_snapshot(tmp_path)
    (tmp_path / "snapshot.json").write_bytes(b'{"schema":1,')
    result = read_snapshot(tmp_path, BINDING, NOW)
    assert result["valid"] is False


def test_old_sequence_wrong_binding_malformed_and_missing_root(tmp_path):
    write_snapshot(tmp_path, publication=1)
    previous = write_snapshot(tmp_path, publication=9)
    # Re-write an old publication while claiming it follows the newer one.
    write_snapshot(tmp_path, publication=1)
    result = read_snapshot(tmp_path, BINDING, NOW, previous=previous)
    assert result["valid"] is False
    other = {"server": "other", "login": "1", "symbol": "NAS100", "magic": "9713"}
    write_snapshot(tmp_path, binding=other)
    assert read_snapshot(tmp_path, BINDING, NOW)["valid"] is False
    (tmp_path / "snapshot.json").write_text("not json")
    assert read_snapshot(tmp_path, BINDING, NOW)["valid"] is False
    assert read_snapshot(tmp_path / "missing", BINDING, NOW)["valid"] is False


def test_restart_generation_never_healthy(tmp_path):
    first = write_snapshot(tmp_path, generation=1, publication=5, uptime=5000)
    first["_receipt_time"] = NOW
    write_snapshot(tmp_path, generation=2, publication=1, uptime=100)
    result = read_snapshot(tmp_path, BINDING, NOW, previous=first)
    assert result["generation_changed"] is True
    assert result["stale"] is True


def test_nonfinite_data_rejected(tmp_path):
    write_snapshot(tmp_path)
    raw = (tmp_path / "snapshot.json").read_bytes()
    body = json.loads(raw)
    body["account_risk"] = float("nan")
    raw2 = json.dumps(body, allow_nan=True).encode()
    (tmp_path / "snapshot.json").write_bytes(raw2)
    marker = json.loads((tmp_path / "snapshot.commit.json").read_text())
    marker["sha256"] = hashlib.sha256(raw2).hexdigest()
    (tmp_path / "snapshot.commit.json").write_text(json.dumps(marker))
    assert read_snapshot(tmp_path, BINDING, NOW)["valid"] is False


def test_read_events_limit_and_credential_file_never_read(tmp_path):
    from test_az03_native_monitor_integrity import commit_event

    commit_event(tmp_path, 1, {"id": "1", "binding": BINDING})
    commit_event(tmp_path, 2, {"id": "2", "binding": BINDING})
    (tmp_path / "credential.jsonl").write_text('{"token":"secret"}\n')
    result = read_events(tmp_path, limit=1)
    assert [e["id"] for e in result["events"]] == ["2"]
    assert all("secret" not in json.dumps(e) for e in result["events"])


def test_no_trading_imports():
    import sys

    assert "MetaTrader5" not in sys.modules
    source = Path(__file__).parents[1].joinpath("src/az03_native/telemetry.py").read_text()
    lines = source.splitlines()
    import_lines = [
        ln for ln in lines if ln.startswith("import ") or ln.startswith("from ")
    ]
    assert not any(
        "MetaTrader5" in ln or "DashboardService" in ln for ln in import_lines
    )
