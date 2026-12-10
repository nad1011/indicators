"""Committed native activation telemetry reaches the real read-only monitor."""

import hashlib
import json
import os
import shutil
import threading
from datetime import datetime
from pathlib import Path
from urllib.request import urlopen

import pytest

from az03_native.monitor_service import NativeMonitorService
from az03_native.monitor_web import make_server

BINDING = {"server": "fixture", "login": "1", "symbol": "NAS100", "magic": "9713"}


def publish(root, *, publication=1, now=1700000000, activation=None):
    body = {
        "schema": 1, "sequence": 5, "owner_generation": 1,
        "publication_sequence": publication, "published_uptime_msc": publication * 1000,
        "binding": BINDING, "server_epoch": now, "effective_mode": "Observe",
        "components": [{"name": "release", "status": "waiting", "reason": "fixture_reason"}],
    }
    if activation is not None:
        body["activation"] = activation
    raw = json.dumps(body).encode()
    (root / "snapshot.json").write_bytes(raw)
    (root / "snapshot.commit.json").write_text(json.dumps({
        "schema": 1, "sequence": 5, "owner_generation": 1,
        "publication_sequence": publication, "sha256": hashlib.sha256(raw).hexdigest(),
    }))


def evidence(**changes):
    return {"slot_installed": True, "latched": False, "staged": False,
            "expires_server": 1700000300, "reason": "", **changes}


@pytest.mark.parametrize("changes,now,state,alert,seconds", [
    ({}, 1700000000, "installed", "expiring_soon", 300),
    ({}, 1699999999, "installed", None, 301),
    ({}, 1700000300, "expired", "expired", 0),
    ({"slot_installed": False, "staged": True, "expires_server": 0,
      "reason": "activation_not_confirmed"}, 1700000000, "staged", None, None),
    ({"slot_installed": False, "latched": True, "expires_server": 0,
      "reason": "activation_review_key_revoked"}, 1700000000, "latched", None, None),
    ({"slot_installed": False, "expires_server": 0}, 1700000000, "absent", None, None),
])
def test_service_projects_native_activation_and_boundary_alerts(
    tmp_path, changes, now, state, alert, seconds,
):
    publish(tmp_path, now=now, activation=evidence(**changes))
    result = NativeMonitorService(tmp_path, BINDING, warn_before_seconds=300).snapshot()
    assert result["valid"] and not result["stale"]
    view = result["activation"]
    assert view["available"] is True
    assert (view["activation_state"], view["alert"], view["seconds_to_expiry"]) == (
        state, alert, seconds,
    )
    assert view["reason"] == changes.get("reason", "")
    assert view["effective_mode"] == "Observe"  # An installed slot never grants Live in Python.


def test_service_updates_then_marks_last_good_activation_unknown_on_bad_read(tmp_path):
    publish(tmp_path, activation=evidence())
    service = NativeMonitorService(tmp_path, BINDING)
    assert service.snapshot()["activation"]["activation_state"] == "installed"
    publish(tmp_path, publication=2, activation=evidence(slot_installed=False, latched=True,
            expires_server=0, reason="activation_trust_missing"))
    assert service.snapshot()["activation"]["activation_state"] == "latched"
    (tmp_path / "snapshot.json").write_bytes(b"broken")
    result = service.snapshot()
    assert result["stale"] is True and result["valid"] is False
    assert result["activation"]["activation_state"] == "unknown"
    assert result["activation"]["available"] is False
    assert result["activation"]["alert"] is None


def test_stale_snapshot_does_not_present_an_expiry_alert_as_current(tmp_path):
    publish(tmp_path, activation=evidence())
    for name in ("snapshot.json", "snapshot.commit.json"):
        os.utime(tmp_path / name, (1, 1))
    result = NativeMonitorService(tmp_path, BINDING).snapshot()
    assert result["stale"] is True
    assert result["activation"]["activation_state"] == "unknown"
    assert result["activation"]["alert"] is None


def test_old_snapshot_without_activation_remains_valid_but_unknown(tmp_path):
    publish(tmp_path)
    result = NativeMonitorService(tmp_path, BINDING).snapshot()
    assert result["valid"] is True
    assert result["activation"]["available"] is False
    assert result["activation"]["activation_state"] == "unknown"


@pytest.mark.parametrize("changes", [
    {"slot_installed": "true"}, {"latched": 1}, {"staged": None},
    {"expires_server": True}, {"expires_server": -1}, {"reason": {}},
])
def test_malformed_activation_telemetry_is_rejected(tmp_path, changes):
    publish(tmp_path, activation=evidence(**changes))
    result = NativeMonitorService(tmp_path, BINDING).snapshot()
    assert result["valid"] is False
    assert any("activation" in error for error in result["errors"])


def test_api_serves_native_activation_without_writing_owner_home(tmp_path):
    publish(tmp_path, activation=evidence())
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    service = NativeMonitorService(tmp_path, BINDING, warn_before_seconds=60)
    server = make_server(service, port=0)
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        with urlopen(f"http://127.0.0.1:{server.server_port}/api/snapshot", timeout=3) as response:
            view = json.load(response)["activation"]
        assert view["activation_state"] == "installed" and view["alert"] is None
        assert view["warn_before_seconds"] == 60
        assert before == {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=3)


@pytest.mark.parametrize("threshold", [-1, True, 1.5])
def test_warning_threshold_rejects_invalid_values(tmp_path, threshold):
    with pytest.raises(ValueError, match="warn_before_seconds"):
        NativeMonitorService(tmp_path, BINDING, warn_before_seconds=threshold)


def test_browser_shows_committed_activation_alert_then_stale(tmp_path):
    pw = pytest.importorskip("playwright.sync_api")
    publish(tmp_path, activation=evidence(reason="activation_capability_expired"), now=1700000300)
    server = make_server(NativeMonitorService(tmp_path, BINDING), port=0)
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        with pw.sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="msedge", headless=True)
            page = browser.new_page()
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            pw.expect(page.locator("#activation-state")).to_have_text("expired")
            pw.expect(page.locator("#activation-alert")).to_contain_text("activation_capability_expired")
            (tmp_path / "snapshot.json").write_bytes(b"broken")
            page.locator("#refresh").click()
            pw.expect(page.locator("#activation-state")).to_have_text("unknown")
            pw.expect(page.locator("#activation-alert")).to_contain_text("quá hạn")
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=3)


def test_browser_hung_refresh_marks_activation_unknown(tmp_path):
    pw = pytest.importorskip("playwright.sync_api")
    publish(tmp_path, activation=evidence())
    server = make_server(NativeMonitorService(tmp_path, BINDING), port=0)
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        with pw.sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="msedge", headless=True)
            page = browser.new_page()
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            pw.expect(page.locator("#activation-state")).to_have_text("installed")
            # Keep the next request pending: no response and no immediate error.
            page.route("**/api/snapshot**", lambda route: None)
            page.locator("#refresh").click()
            pw.expect(page.locator("#activation-state")).to_have_text("unknown", timeout=8000)
            pw.expect(page.locator("#activation-alert")).to_contain_text("quá hạn")
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=3)


@pytest.mark.parametrize("magic,state,alert,seconds,mode", [
    ("9718", "installed", "expiring_soon", 57, "Observe"),  # Lifecycle Timer after Observe.
    ("9743", "absent", None, None, "Observe"),  # Idle Timer, no capability installed.
    ("9744", "installed", None, 61, "Live"),  # Management fixture, Timer before close.
    ("9745", "installed", None, 61, "Live"),  # Same management fixture, opposite phase order.
])
def test_actual_native_controller_snapshot_reaches_monitor(
    tmp_path, magic, state, alert, seconds, mode,
):
    """Opt-in: actual guarded Tester artifacts, never production liveness proof."""
    from az03_native.fixtures import validate_native_evidence

    supplied = os.environ.get("AZ03_CONTROLLER_MONITOR_EVIDENCE")
    if not supplied:
        pytest.skip("requires current-source guarded native controller artifacts")
    run = Path(supplied)
    proof = json.loads((run / "provenance.json").read_text(encoding="utf-8-sig"))
    verified = validate_native_evidence(
        proof, Path(__file__).parents[1], suite="controller", invocation_nonce=proof["nonce"],
        not_before=datetime.fromisoformat(proof["started_utc"]),
    )
    assert verified["accepted"] is True
    snapshots = [p for p in (run / "state").glob("*/snapshot.json")
                 if json.loads(p.read_text())["binding"]["magic"] == magic]
    assert len(snapshots) == 1
    snapshot = snapshots[0]
    binding = json.loads(snapshot.read_text())["binding"]
    # Archive receipt is intentionally renewed only in temporary consumer storage.
    # This verifies the bridge, not freshness of an archived/native terminal.
    shutil.copyfile(snapshot, tmp_path / "snapshot.json")
    shutil.copyfile(snapshot.with_name("snapshot.commit.json"), tmp_path / "snapshot.commit.json")
    result = NativeMonitorService(tmp_path, binding, warn_before_seconds=60).snapshot()
    assert result["valid"] is True and result["stale"] is False
    view = result["activation"]
    assert view["available"] is True
    assert (view["activation_state"], view["alert"], view["seconds_to_expiry"],
            view["effective_mode"]) == (state, alert, seconds, mode)
