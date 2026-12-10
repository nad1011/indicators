import importlib.util
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest


def test_failed_native_call_records_terminal_failure_without_fabricating_completion(
    tmp_path, monkeypatch
):
    spec = importlib.util.spec_from_file_location(
        "minute_acquisition", Path("scripts/acquire_recent_minute_history.py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "OUT", tmp_path / "reports")
    monkeypatch.setattr(module, "RAW", tmp_path / "raw")
    monkeypatch.setattr(module, "START", datetime(2025, 1, 1, tzinfo=UTC))
    monkeypatch.setattr(module, "END", datetime(2025, 1, 2, tzinfo=UTC))
    monkeypatch.setattr(module.mt5, "initialize", lambda **kw: True)
    monkeypatch.setattr(module.mt5, "account_info", lambda: None)
    monkeypatch.setattr(module.mt5, "version", lambda: (5, 1, "mock"))
    closed = []
    monkeypatch.setattr(module.mt5, "shutdown", lambda: closed.append(True))

    def fail(*args):
        raise RuntimeError("native history failed")

    monkeypatch.setattr(module.mt5, "copy_rates_range", fail)
    with pytest.raises(RuntimeError, match="native history failed"):
        module.main()
    record = json.loads((module.OUT / "acquisition-completion.json").read_text())
    assert record["status"] == "FAILED"
    assert record["completed_chunks"] == 0
    assert closed == [True]
