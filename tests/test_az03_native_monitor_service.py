"""M1 service tests: last-good handling, day validation, deal caps."""

import json
from pathlib import Path

import pytest

from az03_native.monitor_service import NativeMonitorService

BINDING = {"server": "fixture", "login": "9007199254740993", "symbol": "NAS100", "magic": "9713"}


def _write(root: Path, **kw):
    import hashlib

    body = {
        "schema": 1,
        "sequence": kw.get("sequence", 5),
        "owner_generation": kw.get("generation", 1),
        "publication_sequence": kw.get("publication", 1),
        "published_uptime_msc": kw.get("uptime", 1000),
        "binding": BINDING,
        "positions": [{"ticket": "9007199254740993"}],
        "deals": [{"ticket": str(i)} for i in range(600)],
    }
    raw = json.dumps(body).encode()
    marker = {
        "schema": 1,
        "sequence": body["sequence"],
        "owner_generation": body["owner_generation"],
        "publication_sequence": body["publication_sequence"],
        "sha256": hashlib.sha256(raw).hexdigest(),
    }
    (root / "snapshot.json").write_bytes(raw)
    (root / "snapshot.commit.json").write_text(json.dumps(marker))


def test_snapshot_days_and_deal_cap(tmp_path):
    _write(tmp_path)
    service = NativeMonitorService(tmp_path, BINDING)
    result = service.snapshot(days=30)
    assert result["valid"] is True
    assert result["days"] == 30
    assert len(result["deals"]) == 500
    assert result["deals_truncated"] is True
    with pytest.raises(ValueError):
        service.snapshot(days=8)


def test_failed_read_returns_last_good_stale(tmp_path):
    _write(tmp_path)
    service = NativeMonitorService(tmp_path, BINDING)
    first = service.snapshot()
    assert first["valid"] is True
    (tmp_path / "snapshot.json").write_bytes(b"broken")
    second = service.snapshot()
    assert second["valid"] is False
    assert second["stale"] is True
    assert second["data"] is not None
    assert second["errors"]
