import json
import time
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace as NS

import pytest

from az03_mt5.state import ProcessLock, atomic_json

NOW = datetime(2026, 10, 14, 13, tzinfo=UTC)


def prepare(home):
    atomic_json(
        home / "config.json",
        dict(
            login=1,
            server="broker",
            magic=420225,
            mode="live",
            live_authorized=True,
            daily_baseline=100000,
            daily_loss_limit=3000,
            total_floor=90000,
            readiness_expires=(NOW + timedelta(hours=1)).isoformat(),
        ),
    )
    atomic_json(
        home / "state.json",
        dict(
            version=1,
            consumed=[],
            attempts=[],
            intent=None,
            position=None,
            halt=None,
            last_close=None,
            binding=None,
        ),
    )
    atomic_json(
        home / "status.json",
        dict(
            at=NOW.isoformat(),
            pid=123,
            mode="live",
            action="waiting_for_close",
            balance=98000,
            equity=98000,
        ),
    )
    (home / "events.jsonl").write_text(
        "{broken\n" + json.dumps(dict(at=NOW.isoformat(), signals=[])) + "\n"
    )


def test_monitor_never_confuses_stale_file_with_running_bot(tmp_path):
    from az03_mt5.web_service import DashboardService

    prepare(tmp_path)
    svc = DashboardService(
        tmp_path,
        clock=lambda: NOW,
        collector=lambda days: {"available": False, "error": "MT5 offline"},
    )
    out = svc.snapshot()
    assert out["bot"]["running"] is False
    assert out["events"]["invalid_lines"] == 1
    assert out["terminal"]["error"] == "MT5 offline"
    assert "login" not in out["config"]
    with ProcessLock(tmp_path / "bot.lock"):
        svc.clock = lambda: NOW + timedelta(seconds=45)
        out = svc.snapshot()
        assert out["bot"]["running"] is True and out["bot"]["stale"] is True
    (tmp_path / "status.json").write_text("{broken")
    assert svc.snapshot()["bot"]["read_error"]


def test_log_accepts_only_objects_and_includes_dashboard_actions(tmp_path):
    from az03_mt5.web_service import DashboardService

    prepare(tmp_path)
    with (tmp_path / "events.jsonl").open("a") as stream:
        stream.write("null\n123\n[]\n")
    atomic_json(tmp_path / "web-command.json", dict(action="preflight", at=NOW.isoformat()))
    (tmp_path / "web-actions.jsonl").write_text(
        json.dumps(dict(action="preflight", at=NOW.isoformat(), ok=False)) + "\n"
    )
    out = DashboardService(tmp_path, collector=lambda days: {}, clock=lambda: NOW).snapshot()
    assert out["events"]["invalid_lines"] == 4
    assert any(
        row.get("source") == "dashboard" and row.get("action") == "preflight"
        for row in out["events"]["rows"]
    )


def test_controls_refuse_unknown_action_duplicate_start_and_unapproved_live(tmp_path):
    from az03_mt5.web_service import DashboardService

    prepare(tmp_path)
    svc = DashboardService(tmp_path, clock=lambda: NOW, collector=lambda days: {})
    with pytest.raises(ValueError):
        svc.command("close_position")
    with ProcessLock(tmp_path / "bot.lock"):
        with pytest.raises(ValueError, match="already running"):
            svc.command("live")
    cfg = json.loads((tmp_path / "config.json").read_text())
    cfg["live_authorized"] = False
    atomic_json(tmp_path / "config.json", cfg)
    with pytest.raises(ValueError, match="authorization"):
        svc.command("live")


def test_terminal_account_binding_and_native_deal_times(tmp_path, monkeypatch):
    from az03_mt5.web_service import TerminalCollector

    prepare(tmp_path)
    item = NS(
        ticket=2,
        time=NOW.timestamp() + 10800,
        type=1,
        entry=1,
        symbol="NAS100",
        magic=420225,
        volume=1,
        price=30000,
        profit=-90,
        commission=0,
        swap=-3,
        fee=0,
        position_id=10,
        comment="az03:fixture",
    )
    account = NS(
        login=1,
        server="broker",
        balance=98000,
        equity=98000,
        margin=0,
        margin_free=98000,
        currency="USD",
    )
    api = NS(
        initialize=lambda **kw: True,
        shutdown=lambda: None,
        account_info=lambda: account,
        positions_get=lambda: [],
        orders_get=lambda: [],
        history_deals_get=lambda *a: [item],
        symbol_info_tick=lambda symbol: NS(time=NOW.timestamp() + 10800, bid=30000, ask=30001),
    )
    collector = TerminalCollector(tmp_path, api=api, clock=lambda: NOW)
    monkeypatch.setattr(
        "az03_mt5.web_service.time.monotonic", lambda: collector.clock().timestamp()
    )
    data = collector(7)
    assert data["available"] and data["deals"][0]["utc"] == NOW.isoformat()
    assert data["deals"][0]["net"] == -93 and data["deals"][0]["owner"] == "bot"
    account.login = 2
    collector.clock = lambda: NOW + timedelta(seconds=3)
    data = collector(7)
    assert not data["available"] and data["deals"] == [] and "binding" in data["error"]


def test_pending_intent_blocks_start_without_resetting_state(tmp_path):
    from az03_mt5.web_service import DashboardService

    prepare(tmp_path)
    state = json.loads((tmp_path / "state.json").read_text())
    state["intent"] = {"phase": "sending"}
    atomic_json(tmp_path / "state.json", state)
    svc = DashboardService(tmp_path, collector=lambda days: {})
    with pytest.raises(ValueError, match="unresolved"):
        svc.command("live")
    assert json.loads((tmp_path / "state.json").read_text())["intent"]


def test_start_pending_child_prevents_second_launch(tmp_path, monkeypatch):
    from az03_mt5.web_service import DashboardService

    prepare(tmp_path)
    svc = DashboardService(tmp_path, collector=lambda days: {})
    svc.child = NS(poll=lambda: None)
    monkeypatch.setattr(
        "az03_mt5.web_service.subprocess.Popen",
        lambda *a, **kw: (_ for _ in ()).throw(AssertionError("no real child in test")),
    )
    with pytest.raises(ValueError, match="pending"):
        svc.command("live")


def test_preflight_blockers_are_visible_as_command_failure(tmp_path, monkeypatch):
    from az03_mt5.web_service import DashboardService

    prepare(tmp_path)
    monkeypatch.setattr(
        "az03_mt5.web_service.subprocess.run",
        lambda *a, **kw: NS(
            returncode=0, stdout=json.dumps(dict(blockers=["readiness_expired"])), stderr=""
        ),
    )
    svc = DashboardService(tmp_path, collector=lambda days: {})
    svc._run("preflight")
    assert not svc.command_state["ok"]
    assert svc.command_state["blockers"] == ["readiness_expired"]
    assert "preflight" in (tmp_path / "web-actions.jsonl").read_text()


def test_failed_verify_keeps_real_stderr_instead_of_masking_it(tmp_path, monkeypatch):
    from az03_mt5.web_service import DashboardService

    prepare(tmp_path)
    diagnostic = "ValueError: local UTC disagrees with external reference\n"
    monkeypatch.setattr(
        "az03_mt5.web_service.subprocess.run",
        lambda *a, **kw: NS(returncode=1, stdout="", stderr=diagnostic),
    )
    svc = DashboardService(tmp_path, collector=lambda days: {})
    svc._run("verify")
    assert not svc.command_state["ok"]
    assert svc.command_state["error"].strip() == diagnostic.strip()
    saved = json.loads((tmp_path / "web-command.json").read_text())
    assert saved["error"].strip() == diagnostic.strip()


@pytest.mark.parametrize("report", [{}, [], {"blockers": "invalid"}, {"blockers": [3]}])
def test_verification_report_must_have_explicit_string_blockers(tmp_path, monkeypatch, report):
    from az03_mt5.web_service import DashboardService

    prepare(tmp_path)
    monkeypatch.setattr(
        "az03_mt5.web_service.subprocess.run",
        lambda *a, **kw: NS(returncode=0, stdout=json.dumps(report), stderr=""),
    )
    svc = DashboardService(tmp_path, collector=lambda days: {})
    svc._run("verify")
    assert not svc.command_state["ok"]


def test_audit_write_failure_does_not_leave_controls_permanently_busy(tmp_path, monkeypatch):
    from az03_mt5.web_service import DashboardService

    prepare(tmp_path)
    monkeypatch.setattr(
        "az03_mt5.web_service.subprocess.run",
        lambda *a, **kw: NS(returncode=0, stdout="stop requested", stderr=""),
    )

    def denied(*args):
        raise PermissionError("audit unavailable")

    monkeypatch.setattr("az03_mt5.web_service.atomic_json", denied)
    svc = DashboardService(tmp_path, collector=lambda days: {})
    svc.command_state = dict(busy=True)
    svc._run("stop")
    assert not svc.command_state["busy"]
    assert "audit" in svc.command_state["error"]


def test_fake_start_uses_bound_cli_with_no_financial_api(tmp_path, monkeypatch):
    from az03_mt5.web_service import DashboardService

    prepare(tmp_path)
    calls = []
    held = []

    def spawn(argv, **kwargs):
        calls.append((argv, kwargs))
        lock = ProcessLock(tmp_path / "bot.lock")
        lock.__enter__()
        held.append(lock)
        return NS(poll=lambda: None, pid=77)

    monkeypatch.setattr("az03_mt5.web_service.subprocess.Popen", spawn)
    svc = DashboardService(tmp_path, collector=lambda days: {})
    svc.command("live")
    deadline = time.monotonic() + 2
    while svc.command_state["busy"] and time.monotonic() < deadline:
        time.sleep(0.01)
    assert svc.command_state["ok"] and svc.command_state["result"] == "started"
    assert calls[0][0][-3:] == ["live", "--home", str(tmp_path)]
    assert "shell" not in calls[0][1]
    assert json.loads((tmp_path / "state.json").read_text())["intent"] is None
    held[0].__exit__(None, None, None)


def test_switch_during_snapshot_never_returns_wrong_account_rows(tmp_path):
    from az03_mt5.web_service import TerminalCollector

    prepare(tmp_path)
    a = NS(login=1, server="broker")

    def orders():
        a.login = 2
        return []

    api = NS(
        initialize=lambda **kw: True,
        shutdown=lambda: None,
        account_info=lambda: a,
        positions_get=lambda: [],
        orders_get=orders,
        history_deals_get=lambda *a: [],
        symbol_info_tick=lambda symbol: NS(time=NOW.timestamp() + 10800, bid=100, ask=101),
    )
    out = TerminalCollector(tmp_path, api=api, clock=lambda: NOW)(7)
    assert not out["available"] and out["positions"] == out["orders"] == out["deals"] == []


def test_stale_quote_keeps_bound_account_and_orders_visible(tmp_path):
    from az03_mt5.web_service import TerminalCollector

    prepare(tmp_path)
    a = NS(login=1, server="broker", equity=98000, balance=98000)
    api = NS(
        initialize=lambda **kw: True,
        shutdown=lambda: None,
        account_info=lambda: a,
        positions_get=lambda: [NS(ticket=42, symbol="NAS100", magic=420225)],
        orders_get=lambda: [],
        history_deals_get=lambda *a: [],
        symbol_info_tick=lambda symbol: None,
    )
    out = TerminalCollector(tmp_path, api=api, clock=lambda: NOW)(7)
    assert out["available"] and out["positions"][0]["ticket"] == 42
    assert out["quote"] is None and out["quote_error"]


def test_pending_launch_stop_holds_execution_lock_before_cancelling(tmp_path, monkeypatch):
    from az03_mt5.web_service import DashboardService, bot_running

    prepare(tmp_path)
    calls = []
    svc = DashboardService(tmp_path, collector=lambda days: {})

    def terminate():
        assert bot_running(tmp_path)
        calls.append("terminate")

    svc.child = NS(poll=lambda: None, terminate=terminate, wait=lambda **kw: calls.append("wait"))
    monkeypatch.setattr(
        "az03_mt5.web_service.subprocess.run",
        lambda *a, **kw: NS(returncode=0, stdout="stopped", stderr=""),
    )
    assert svc.snapshot()["bot"]["starting"]
    svc._run("stop")
    assert calls == ["terminate", "wait"]
    assert svc.command_state["ok"] and svc.command_state["result"] == "stopped"


def test_concurrent_command_is_rejected(tmp_path):
    from az03_mt5.web_service import DashboardService

    prepare(tmp_path)
    svc = DashboardService(tmp_path, collector=lambda days: {})
    svc.command_state = dict(busy=True)
    with pytest.raises(ValueError, match="in progress"):
        svc.command("preflight")
