# AZ03 Native Monitoring Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the control dashboard with a local read-only view of the native EA, all relevant trades and reasons for missed entries.

**Architecture:** A new file-backed native-monitor service reads committed EA/service telemetry. Existing presentation patterns are reused in a separate read-only app; legacy Python trading/control code is not imported. Launcher replacement occurs only during audited core migration.

**Tech Stack:** Python standard-library loopback HTTP server, existing HTML/CSS/JavaScript and browser-test tooling, pytest and PowerShell.

**Spec:** `docs/superpowers/specs/2026-10-24-az03-mql5-ea-design.md`; core Task13 telemetry from [main plan](2026-10-24-az03-mql5-ea.md).

## Global Constraints

- Dashboard monitoring only: no entry, amendment, close, Verify, baseline input, consent or process-control mutation route.
- No MetaTrader5 adapter, subprocess trading runner, Telegram worker or credential read in the new web process.
- Bind127.0.0.1:8780; reject foreign Host; explicit fresh/stale/invalid state. No secrets in HTTP responses.
- IDs are strings; distinguish broker/UTC time and deals from round-trip results; preserve Vietnamese copy.
- EA trading/BE/calendar/Telegram works when web stops; multiple positions have independent management state.
- No live-account writes during browser tests and no `gpt-6-astra`; begin only after written-plan review/execution selection.

## Review Focus

- A truncated snapshot or old commit marker must not be presented as fresh healthy status (M1).
- Sequence resets after restart and account-binding changes must not silently mix another account's trades (M1).
- JavaScript ticket precision above2^53 and missing optional prices must not merge rows or create false zero values (M2).
- Unknown/hostile telemetry text must render as text, not executable HTML (M2).
- Old shortcut/open web clients must not retain functional Python trade-control endpoints at cutover (M3 and core Task14).

## File map and shared interfaces

Create `src/az03_native/{telemetry,monitor_service,monitor_web}.py`,
`src/az03_native/ui/monitor.html`, `scripts/az03_native_monitor.py`,
`scripts/install_az03_native_monitor.ps1` and native-monitor tests below.
Modify `pyproject.toml` package-data for the new UI and only relevant setup
sections of `docs/az03-mql5-ea.md`. Keep legacy app files for audited rollback.

Native file access is confined to an explicit bound Common Files root; reject
reparse/path traversal and unknown binding. Browser/API never supplies a path.
`read_snapshot(root: Path,binding: dict,now: datetime) -> dict` returns data plus
`valid`, `stale`, `last_success`, `age_seconds`, `errors` and caps/provenance.
`make_server(service,port=8780)` permits only GET health/snapshot/page routes.

Python gate prefix: `$env:PYTHONPATH='src;tests;scripts'`;
`.venv\Scripts\python.exe -m pytest <named-tests> -q`.
Each task requires RED/GREEN, review, explicit named-file staging,
`git diff --cached --check` and its named commit.

### Task M1: Strict read-only telemetry adapter

**Files:** telemetry.py, monitor_service.py;
`tests/test_az03_native_telemetry.py`, `tests/test_az03_native_monitor_service.py`.

**Interfaces:** `read_snapshot` above; `read_events(root: Path,limit: int=150) -> dict`;
`NativeMonitorService.snapshot(days: int=7) -> dict`, accepting7/30/90days.
Input wire schema is the core Task2/13 contract, including independent service
status and account positions/orders/deals supplied by EA.

- [ ] Assert incomplete checksum/marker, old sequence, wrong binding, malformed JSON/nonfinite data, nonexistent root and restart generation changes never appear healthy. Valid IDs above2^53 remain strings and no credential filename is read.

```python
assert partial_snapshot["valid"] is False
assert old_snapshot["stale"] is True
assert valid_snapshot["data"]["positions"][0]["ticket"] == "9007199254740993"
```
- [ ] Run the two test modules RED.
- [ ] Implement bounded file reads, commit sequence/checksum validation, schema version and generation tracking. Use last-good data only with stale/error labels; heartbeat older than10seconds is stale. Read<=1MiB per event file and show last150events, history capped500deals with disclosed truncation. No terminal query or state write. Missing optional values remain null. Cache only accepted snapshots and keep failures visible.
- [ ] Run tests with fixture telemetry while a process rewrites partial/complete files. Validate imports do not reach MetaTrader5, legacy DashboardService or trading subprocess helpers.
- [ ] Commit: `feat: read native AZ03 telemetry without trading dependencies`.

### Task M2: Read-only HTTP app and multiple-position presentation

**Files:** monitor_web.py, ui/monitor.html, az03_native_monitor.py;
`tests/test_az03_native_monitor_web.py`, `tests/test_az03_native_monitor_browser.py`;
modify `pyproject.toml` package-data.

**Interfaces:** `make_server` above; CLI accepts `--root <local-root>` and
`--binding <local-config>` from a locally provisioned monitor-only config.
GET `/`, `/api/health`, `/api/snapshot?days=7`; POST/PUT/PATCH/DELETE return405,
including legacy command/manual-BE/Telegram paths. Other paths return404.

- [ ] HTTP tests assert all mutation methods/legacy routes fail and leave files/processes unchanged. Browser assertions cover two bot tickets plus a manual one, distinct BE/SL/TP, string IDs, unknown/null fields, missed-entry reasons, stale/invalid inputs, URL encoding and HTML/script injection text.

```python
assert client.post("/api/command", json={"action": "live"}).status_code == 405
assert files_after == files_before
assert rendered_position_ids == ["9007199254740993", "9007199254740994", "77"]
```
- [ ] Run HTTP/browser suites RED using fixtures only.
- [ ] Implement the loopback server with Host validation and existing CSP/no-store patterns. Adapt current layout into a new monitor-only UI; remove control dialogs/forms entirely. Show native mode/health, readiness by capability, last confirmed bar/send timing, per-ticket BE, account floors/headroom, deal costs, stage decision filters, logs and notification backlog. Keep original timestamp provenance and browser-local rendering only for explicit UTC. Both desktop/mobile layouts must expose blockers without requiring log downloads.
- [ ] Run HTTP and browser tests; navigation/filtering must never call a mutation route. Stop the fake dashboard while an independent native harness continues publishing and processing BE; restarting web shows current state without replaying notifications or trading.
- [ ] Commit: `feat: add read-only native AZ03 monitoring dashboard`.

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

## Handoff

This app is independently runnable against fixture files. Core Tasks14-15 own
the actual existing-dashboard handoff and release certification. Existing
Telegram settings/control routes disappear only at that audited handoff.
