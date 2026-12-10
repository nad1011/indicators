import json

import pytest

from az03_mt5.state import atomic_json


def test_temporary_windows_replace_denial_preserves_complete_state(tmp_path, monkeypatch):
    import az03_mt5.state as state

    path = tmp_path / "status.json"
    atomic_json(path, {"mode": "observe"})
    original_replace = state.os.replace
    denied = 0

    def transient_denial(source, target):
        nonlocal denied
        if denied < 2:
            denied += 1
            raise PermissionError("Windows reader temporarily holds destination")
        original_replace(source, target)

    monkeypatch.setattr(state.os, "replace", transient_denial)
    atomic_json(path, {"mode": "live", "signals": ["new signal"]})
    assert json.loads(path.read_text()) == {"mode": "live", "signals": ["new signal"]}
    assert not path.with_suffix(".json.tmp").exists()


def test_persistent_replace_denial_is_bounded_and_keeps_previous_state(tmp_path, monkeypatch):
    import az03_mt5.state as state

    path = tmp_path / "state.json"
    atomic_json(path, {"intent": "previous durable intent"})
    denied = 0

    def persistent_denial(source, target):
        nonlocal denied
        denied += 1
        raise PermissionError("destination remains unavailable")

    monkeypatch.setattr(state.os, "replace", persistent_denial)
    with pytest.raises(PermissionError):
        atomic_json(path, {"intent": "next intent"})
    assert 1 < denied <= 6
    assert json.loads(path.read_text()) == {"intent": "previous durable intent"}
