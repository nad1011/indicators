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

