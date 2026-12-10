### Spec Compliance

- ❌ Issues found. This is a reusable checkpoint, not completed Task 1. All nine named files are present in the diff, but fixture-symbol/history provisioning is absent, the mandatory genuine native assertion RED/GREEN is still unavailable, and export/native-evidence reliability issues remain below. Keep dependent native tasks blocked.
- ✅ Scope is controlled: the diff contains the nine Task 1 source/test files only; no strategy, Pine, database, account execution, or research changes appear.
- ⚠️ Native execution is explicitly blocked, not represented as success. The reviewed `compile.log` ends with `Result: 0 errors, 0 warnings`; the corresponding Tester journal says `tester not started because the account is not specified`. The native-gate evidence log records two missing-evidence failures. Compilation does not verify harness execution, assertion propagation, fixture setup, or native runtime isolation.
- ⚠️ Exact transfer of every authorized overlay byte into this worktree predates this task's diff. The freezer and dirty/untracked-byte regression are present (`src/az03_native/reference.py:46`, `tests/test_az03_native_reference.py:12`), but this review does not independently certify all 121 frozen files against the original workspace.

### Strengths

- `src/az03_native/reference.py:14` combines static dependency discovery with fresh-interpreter loaded-module tracing, and `src/az03_native/reference.py:82` saves current filesystem bytes with hashes rather than reconstructing files from Git HEAD. `tests/test_az03_native_reference.py:12` exercises dirty transitive CRLF bytes and untracked recovery code.
- `scripts/test_az03_mql5.ps1:43` confines run roots to the worktree `.tmp`, rejects production namespace components and reparse-point paths, and uses a GUID-specific run directory. `scripts/test_az03_mql5.ps1:89` copies an executable allowlist instead of account/configuration data.
- `scripts/test_az03_mql5.ps1:73` serializes native invocations; `scripts/test_az03_mql5.ps1:104` and `scripts/test_az03_mql5.ps1:158` start copied helpers hidden. Cleanup targets captured process IDs, not broad process-name matches (`scripts/test_az03_mql5.ps1:209`).
- `mt5/Experts/AZ03Harness.mq5:13` requires Tester plus the fixture symbol. The harness records the observed terminal build and a real assertion counter, and has no order, network, DLL, or production-adapter implementation (`mt5/Experts/AZ03Harness.mq5:19`).
- `scripts/test_az03_mql5.ps1:191` rejects stale/misbound native summaries and requires a fresh journal with the nonce before publishing a latest-result pointer. Compile success alone cannot publish a native pass.
- `tests/test_az03_native_reference.py:54` checks original row identities, quality flags, archive bytes, sidecar contents, and output hashes. These are behavioral checks rather than implementation-only mocks.

### Issues

#### Critical (Must Fix)

- None identified in this checkpoint. No successful native runtime or account execution is claimed.

#### Important (Should Fix)

1. **The custom fixture environment is not provisioned.** `scripts/test_az03_mql5.ps1:143` requests `AZ03-FIXTURE` in a newly created portable root, while `mt5/Experts/AZ03Harness.mq5:13` rejects every other symbol. Neither file creates the custom symbol or loads any fixture rates/ticks before Tester must select it. An authorized account alone cannot fill this implementation gap. Add an isolated native provisioning stage and deterministic fixture history, then demonstrate both deliberate assertion failure and successful smoke in that environment. The report acknowledges this; it remains an unmet Task 1 requirement rather than a completed implementation.

2. **The recorded archive hash does not bind the SQLite snapshot actually exported.** `src/az03_native/fixtures.py:20` and `src/az03_native/fixtures.py:61` hash only the main database file, while `src/az03_native/fixtures.py:25` reads through SQLite and therefore sees committed WAL contents. A focused temporary-database probe produced `same_source_sha256=true`, `first_rows=1`, `second_rows=2`, `wal_exists=true`: two different exported input snapshots share the same asserted source hash, and changes confined to WAL bypass the final archive-change check. Reject WAL-mode/uncheckpointed archives with an explicit diagnostic, or bind and verify the complete database state without modifying the archive. Add a regression for this case. `mode=ro` alone also does not establish that auxiliary SQLite files will remain untouched.

3. **SQLite connections are not explicitly closed.** `src/az03_native/fixtures.py:25` uses `with sqlite3.connect(...)`, whose context manager controls transactions but does not close the connection. The focused probe finished exporting but failed temporary-directory cleanup with `PermissionError: [WinError 32]` on `archive.sqlite`, even after closing its separate writer connection. Input handles therefore survive the export until garbage collection. Use `contextlib.closing` or a `try/finally` close around the transaction and ensure cursors are finalized; verify immediate cleanup/reopen after return.

4. **The Python native gate can accept saved evidence from unrelated/currently obsolete code.** `tests/test_az03_native_runner.py:47` and `tests/test_az03_native_runner.py:74` load fixed `latest-*.json` pointers without requiring a new invocation or comparing evidence to current sources. The RED test additionally omits binding, Tester-context, case-count, and fresh-journal checks. A stale prior run with a self-consistent nonce remains sufficient after source changes. Provenance at `scripts/test_az03_mql5.ps1:170` records only the harness source hash, not `Assert.mqh`, generated binding/suite content, the runner, or InputPack identity, and the Python checks do not validate even the recorded source/binary hashes. Bind the evidence to the requested suite, invocation freshness, complete compiled inputs, and current code; apply equivalent structural/native validation to RED evidence. Add a stale-but-self-consistent evidence rejection test. Keep both gates blocked until a genuine run of the corrected checkpoint exists.

#### Minor (Nice to Have)

- `tests/test_az03_native_runner.py:19` exercises an outside-`.tmp` path; it does not specifically reach the production-component rejection inside an otherwise valid `.tmp` root (`scripts/test_az03_mql5.ps1:50`). Add that focused boundary case when adjusting runner tests.

### Inability to Verify and Checks

- Reviewed the supplied `e06e4b3..17526ec` diff once. No Git commands, source edits, commits, terminal launches, credentials, installed/evaluation-terminal reconfiguration, or completed-suite reruns were performed. The requested review document is the only checkout write.
- Named outside-diff check: distinguish genuine compile evidence from claimed native runtime. Read only the first run's `compile.log`, `provenance.json`, Tester journal, and `.tmp/task1-native-evidence-gate.log`; they support compile success and blocked execution, not native RED/GREEN.
- Named focused experiment: determine whether main-file SHA256 binds WAL-backed exports and whether export releases the archive. The single temporary SQLite probe confirmed the hash collision across differing snapshots and exposed the unclosed-handle cleanup failure. It did not launch MT5 or run a test suite.
- Probe housekeeping limitation: automatic approval review rejected both recursive and exact-file cleanup as `blocked by policy`. The exited probe left `archive.sqlite`, `archive.sqlite-shm`, and `archive.sqlite-wal` under `C:\Users\HaiDan\AppData\Local\Temp\tmpts6acluk`; no further cleanup attempt was made.
- `scripts/test_az03_mql5.ps1:27` snapshots metadata beneath the executable installation, not the separately located connected evaluation terminal's actual data root. `scripts/test_az03_mql5.ps1:172` declares the intended portable data path. These are useful isolation measures, but do not independently certify absence of evaluation-data access or complete cleanup of any spawned Tester agents after genuine harness execution. Those remain runtime checks for the authorized isolated environment.
- Reported full-suite/socket-reset history was not rerun. No pristine native-runtime result is available; ordinary-suite skips must continue to be described as blocked integration, not Task 1 completion.

### Assessment

**Task quality: Needs fixes.**

**Reasoning:** The checkpoint has disciplined scope, useful exact-byte tests, and cautious terminal isolation, and its report accurately discloses the native prerequisite. Fixture provisioning, SQLite snapshot/resource handling, and current-code native evidence binding must be corrected before Task 1 can satisfy its native gate.
