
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
