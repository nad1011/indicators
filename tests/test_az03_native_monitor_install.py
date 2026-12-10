"""M3 installer tests: preview changes nothing, gates refuse, launcher clean."""

from pathlib import Path

from az03_native.monitor_install import launcher_content, preview_install

BINDING = {"server": "s", "login": "1", "symbol": "NAS100", "magic": "9713"}


def test_preview_changes_nothing(tmp_path):
    result = preview_install(tmp_path, BINDING, apply=False)
    assert result["changed_files"] == []
    assert result["stopped_pids"] == []
    assert result["applied"] is False


def test_wrong_listener_and_busy_command_refuse(tmp_path):
    result = preview_install(
        tmp_path, BINDING, apply=True, listener_account="other", expected_account="main"
    )
    assert result["stopped_pids"] == []
    assert result["errors"]
    result = preview_install(tmp_path, BINDING, apply=True, old_command_busy=True)
    assert result["stopped_pids"] == []
    assert result["errors"]


def test_apply_while_python_owns_execution_defers(tmp_path):
    result = preview_install(
        tmp_path, BINDING, apply=True, execution_owner="python", cutover_done=False
    )
    assert result["applied"] is False
    assert result["changed_files"] == []
    result = preview_install(
        tmp_path, BINDING, apply=True, execution_owner="python", cutover_done=True
    )
    assert result["applied"] is False
    assert result["errors"]
    result = preview_install(
        tmp_path, BINDING, apply=True, execution_owner="native", cutover_done=True
    )
    assert result["applied"] is False
    assert result["planned_files"]
    assert result["changed_files"] == []


def test_launcher_has_no_legacy_commands_or_tokens():
    content = launcher_content()
    assert "az03_mt5_bot.py" not in content
    assert "az03_native_monitor.py" in content
    ps1 = Path(__file__).parents[1].joinpath("scripts/install_az03_native_monitor.ps1").read_text()
    assert "az03_mt5_bot.py" not in ps1
    assert "Invoke-Expression" not in ps1
    assert "Invoke-Expression" not in ps1
