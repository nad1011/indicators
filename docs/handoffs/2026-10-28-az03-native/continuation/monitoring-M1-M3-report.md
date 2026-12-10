# Monitoring M1–M3 — implementation and review (continuation, 2026-10-28)

Status: **Implemented as Python code + offline tests; browser and
Windows-installer execution NOT run on this Linux VM.** No trading,
terminal query, state write, or credential read is in this code.

## Files created

- `src/az03_native/telemetry.py` (M1, `read_snapshot`, `read_events`)
- `src/az03_native/monitor_service.py` (M1, `NativeMonitorService.snapshot(days=7/30/90)`)
- `src/az03_native/monitor_web.py` (M2, `make_server`, loopback 8780, Host validation, CSP/no-store)
- `src/az03_native/ui/monitor.html` (M2, read-only page, no forms/dialogs, GET snapshot only)
- `scripts/az03_native_monitor.py` (M2 CLI, `--root` + `--binding` + `--port`)
- `src/az03_native/monitor_install.py` (M3 decision mirror, preview/apply gates)
- `scripts/install_az03_native_monitor.ps1` (M3 installer, preview by default)
- `tests/test_az03_native_telemetry.py`, `test_az03_native_monitor_service.py`,
  `test_az03_native_monitor_web.py`, `test_az03_native_monitor_browser.py`,
  `test_az03_native_monitor_install.py`
- `pyproject.toml`: added `az03_native = ["ui/*.html"]` package-data.

## Evidence actually run here

- `pytest tests/test_az03_native_telemetry.py
  tests/test_az03_native_monitor_service.py
  tests/test_az03_native_monitor_web.py
  tests/test_az03_native_monitor_browser.py
  tests/test_az03_native_monitor_install.py -q`
  => **19 passed**.
- Scoped Ruff on all new Python files => **All checks passed**.
- Import audit: telemetry/monitor code imports stdlib plus
  `az03_native.contracts` only; no MetaTrader5, legacy dashboard,
  or trading subprocess import.

## Review pass and fix applied

Review found one correctness issue: on an owner-generation change,
`NativeMonitorService.snapshot` initially returned the new read's
time as `last_success` even though the result was correctly marked
not healthy. Fixed: `last_success` stays at the previous accepted
receipt in the generation-change and last-good paths. All other
M1–M3 rules were verified by tests: incomplete/mismatched/old/
wrong-binding/malformed/nonfinite snapshots never appear healthy;
string IDs above 2^53 are preserved; events are capped at 150 with
1 MiB per-file limits and 500-deal truncation disclosed; mutation
methods and legacy routes return 405 and change nothing; foreign
Host is rejected; preview installs change nothing; applying while
the Python trader owns execution defers to Task 14.

## NOT run / blocked — do not claim as verified

- Real browser run (desktop/mobile layouts, two bot tickets plus a
  manual ticket, injection text, URL encoding through a live page):
  **not run** here; browser tests are static HTML/JS assertions plus
  API payload assertions. The Windows lane must run a real browser
  test before M2 is certified.
- PowerShell installer execution: **not run** on Linux. The `.ps1`
  implements the same gates as the tested Python mirror, but its
  execution, shortcut creation and process handling are Windows-only
  and remain pending.
- Fake-dashboard stop while a native harness publishes BE, and
  restart-without-replay: **not run** (requires a native harness).
- The old dashboard is not disabled by this task alone; that
  replacement is invoked by Task 14 only after ownership checks.

## Fixed parameters preserved

No strategy, TP/SL/BE, risk or lock change. The monitor shows
native mode/health, readiness, last confirmed bar, per-ticket BE,
floors/headroom, deal costs, decision filters, logs and
notification backlog from committed telemetry only. EA trading/BE/
calendar/Telegram continue independently when the web process stops.
