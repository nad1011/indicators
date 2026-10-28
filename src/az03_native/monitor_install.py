"""M3: monitor launcher handoff decisions (pure, testable logic).

The PowerShell installer (scripts/install_az03_native_monitor.ps1)
implements the same decisions on Windows. This module is the
offline-testable mirror: it never stops a process, never writes a
launcher, and never touches a production process. Preview mode
changes nothing. Applying while the Python trader owns execution
defers to the core Task 14 cutover; it does not stop production
processes from here.
"""

from pathlib import Path


def validate_binding(binding: dict) -> list[str]:
    errors = []
    for key in ("server", "login", "symbol", "magic"):
        if not binding.get(key):
            errors.append(f"binding missing {key}")
    return errors


def preview_install(telemetry_root: Path, binding: dict, *, apply: bool = False,
                    listener_account: str | None = None,
    expected_account: str | None = None,
                    old_command_busy: bool = False,
                    execution_owner: str | None = None,
                    cutover_done: bool = False) -> dict:
    """Return the install decision without performing it.

    ``changed_files`` and ``stopped_pids`` are always empty in
    preview. In apply mode they describe what *would* be done only
    after every gate passes; the actual Windows installer performs
    the writes, and tests here mock process/shortcut operations.
    """
    errors = validate_binding(binding)
    if not Path(telemetry_root).is_dir():
        errors.append("telemetry root missing")
    listener_mismatch = (
        listener_account is not None
        and expected_account is not None
        and listener_account != expected_account
    )
    if listener_mismatch:
        errors.append("wrong listener account refuses handoff")
    if old_command_busy:
        errors.append("busy old command refuses restart")
    if apply and (execution_owner != "native" or not cutover_done):
        errors.append("applying requires completed native ownership; defer to Task14 cutover")
    if errors:
        return {"changed_files": [], "stopped_pids": [], "errors": errors, "applied": False}
    if not apply:
        return {"changed_files": [], "stopped_pids": [], "errors": [], "applied": False}
    return {
        "changed_files": [],
        "planned_files": ["monitor-only-config.json", "az03-native-monitor-launcher.ps1"],
        "stopped_pids": [],
        "errors": [],
        "applied": False,
        "launcher_commands": ["az03_native_monitor.py"],
    }


def launcher_content() -> str:
    """Launcher content: monitor only, no legacy bot/control commands."""
    return (
        "# AZ03 native monitor launcher (read-only)\n"
        "python scripts/az03_native_monitor.py --root $env:AZ03_TELEMETRY_ROOT "
        "--binding $env:AZ03_MONITOR_BINDING\n"
    )
