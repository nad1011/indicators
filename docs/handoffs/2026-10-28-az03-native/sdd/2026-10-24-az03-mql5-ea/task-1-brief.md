### Task 1: Freeze reference and establish a genuinely native isolated harness

**Files:** Create `src/az03_native/__init__.py`, `reference.py`, `fixtures.py`;
`scripts/export_az03_native_reference.py`, `scripts/test_az03_mql5.ps1`;
`mt5/Experts/AZ03Harness.mq5`, `mt5/Tests/AZ03/Assert.mqh`;
`tests/test_az03_native_reference.py`, `tests/test_az03_native_runner.py`.

**Interfaces:** `freeze_reference(workspace: Path, output: Path) -> dict` records
Git HEAD, all exact imported project-file hashes/bytes, Python version and fixtures.
`export_pack(source: Path, output: Path, *, readonly: bool=True) -> dict` produces
hashed bars/spec/clock/quality inputs without changing the archive. The runner
accepts `-Suite`, `-RunRoot`, optional `-MetaEditor`/`-Terminal`, `-InputPack`; no
account credentials, evaluation terminal data path or Live mode arguments.

- [ ] Write tests `test_reference_includes_dirty_transitive_bytes`, `test_export_preserves_all_rows_and_flags`, `test_runner_rejects_production_data_path_and_stale_nonce`. Native smoke asserts `actual_native_version>0` and exercises a deliberate failing assertion; Python must see failure.

```python
assert frozen_bytes == dirty_reference_bytes
assert exported_row_ids == original_row_ids
assert stale_nonce_result["accepted"] is False
```
- [ ] Run `.venv\Scripts\python.exe -m pytest tests/test_az03_native_reference.py tests/test_az03_native_runner.py -q`; expect missing-tool failures. Record the deliberate native RED result separately from compilation success.
- [ ] Implement export and runner. Read SQLite in read-only mode; AST/import tracing must record all project transitive dependencies actually loaded. Also freeze the complete current `src/az03_mt5/` package, its existing tests and relevant bot/clock-repair scripts before worktree overlay, including untracked closed-trade recovery. Carry only that audited authorized overlay into the execution worktree, retaining original files unchanged. Copy installed runtime support into a new guarded `.tmp` portable terminal, excluding login/config/account data. Use custom fixture symbol, no saved login and DLLs/production adapter disabled for fixture suites. Portable mode does not isolate `FILE_COMMON`: every harness/service test must use `AZ03-Test/<run-nonce>/` and a test binding, and refuse the production `AZ03-Native/` namespace. Serialize native terminal invocations to avoid tester/report collisions. Prefer discovered The5ers build6230 at `C:\Program Files\Five Percent Online MetaTrader 5`; record actual build at execution. Start helpers hidden; terminate only the owned isolated PID. Do not start/reconfigure the connected evaluation terminal.
- [ ] Make the smoke assertion correct; run Python tests and native `smoke`. Require a fresh native journal/report, zero unexplained compile warnings and evidence the isolated run touched no evaluation data. If native Tester cannot run offline, report the toolchain prerequisite; never substitute Python execution or use the real account.
- [ ] Commit named Task1 files: `test: establish isolated native AZ03 harness and frozen reference`.

