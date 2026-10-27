### Task M3: Safe launcher handoff and monitoring documentation

**Files:** install_az03_native_monitor.ps1;
`tests/test_az03_native_monitor_install.py`; setup sections of docs/az03-mql5-ea.md.

**Interfaces:** Installer arguments `-TelemetryRoot`, `-BindingConfig`, `-Apply`;
default preview only. It creates a monitor-only config/launcher and desktop
shortcut targeting the new script. It does not attach an EA or enable AlgoTrading.

- [ ] Tests assert preview changes nothing, wrong listener/other account refuses handoff and a busy old command refuses restart. Applying while the Python trader owns execution must defer to core cutover. New launcher contains no legacy bot/control commands, tokens or unrestricted user-supplied shell strings.

```python
assert preview["changed_files"] == []
assert wrong_listener["stopped_pids"] == []
assert "az03_mt5_bot.py" not in installed_launcher
```
- [ ] Run installer tests RED with mocked process/shortcut operations.
- [ ] Implement explicit validated paths and identity checks, hidden helper startup and reversible shortcut backup. Stop/restart only a proven owned web process with no command/start in progress. Store no trading credentials in monitor config. The actual active-port/shortcut replacement is invoked by main Task14 only after execution ownership checks; standalone tests never stop production processes.
- [ ] Run tests, native dashboard fixture smoke and docs review. Describe MT5-only entry pause/manual-BE/baseline controls, native service independence, read-only monitor logs and safe rollback path. No command suggests starting legacy Python alongside EA.
- [ ] Commit: `feat: install native AZ03 monitoring without execution controls`.

