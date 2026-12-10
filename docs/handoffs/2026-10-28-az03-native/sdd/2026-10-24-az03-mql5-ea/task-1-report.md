# Task 1 implementation report

Current status after fix round 1/5: **offline checks and genuine native RED/GREEN PASS; scoped independent rereview pending**. The original blocked checkpoint evidence below is historical; the appended round-1 section records the authorized private demo reuse and actual runtime evidence. Controller decides task acceptance after rereview.

Workspace: `C:\Dev\indicators\.worktrees\az03-native`.
Branch: `feature/az03-native-mql5`.
Base: `e06e4b37e7b330e16701d564e929cd492f39ec42`.
No subagents/reviewers were spawned; controller supplies independent review.
No GPT-6 Astra selection. No original strategy, bot, Pine, database or research changes.

## Deliverables and frozen reference

Created only the nine Task1 source/test files:

- `src/az03_native/__init__.py`: empty offline tooling package initializer.
- `src/az03_native/reference.py`: exact current-byte freezer with AST dependency closure and fresh-process loaded project module tracing; all current `az03_mt5` files, existing AZ03 tests and relevant existing bot/clock support scripts included.
- `src/az03_native/fixtures.py`: read-only SQLite export retaining every table, row identity, value and quality flag; unchanged optional spec/clock/quality sidecars and output hashes; native result binding validator.
- `scripts/export_az03_native_reference.py`: offline freeze/pack command.
- `scripts/test_az03_mql5.ps1`: guarded isolated portable compilation/Tester invocation, executable-only runtime copy, unique `AZ03-Test/<nonce>/` FILE_COMMON namespace, global serialization mutex, explicit hash-validated InputPack copy, fresh native result/journal checks and owned-PID cleanup.
- `mt5/Experts/AZ03Harness.mq5`: fixture Tester-only smoke and deliberate failure mode; actual observed terminal build written by native code if executed; no production broker adapter, DLL, network or order APIs.
- `mt5/Tests/AZ03/Assert.mqh`: native assertion recorder.
- `tests/test_az03_native_reference.py`, `tests/test_az03_native_runner.py`: exact-byte/export/safety tests and explicitly opt-in blocked native evidence checks.

Authoritative frozen reference: `.tmp/az03-native-reference-final/`.

```powershell
$env:PYTHONPATH='src;tests;scripts'
.venv\Scripts\python.exe scripts/export_az03_native_reference.py freeze . .tmp/az03-native-reference-final
```

Freeze records HEAD `e06e4b37e7b330e16701d564e929cd492f39ec42`, Python `3.13.0`, **121 files**, **26 dynamically loaded project files**, **21 existing AZ03 test fixtures**. Every frozen source byte and recorded hash was independently compared with the current corresponding file: zero discrepancies. Existing `closed_trade.py` recovery is included with SHA256 `9df1fa23a2d4bb8063f68b0f281e88768c51ac77e91476f27645f404662469d7`. Manifest SHA256: `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`.

An earlier exploratory `.tmp/az03-native-reference/` inadvertently included the new native exporter/runner themselves through broad script selection. A failing regression test exposed this; the freezer now excludes new native tools from the Python reference seeds. The final directory above is authoritative. Original authorized overlay bytes remain unchanged relative to the base commit. No worktree overlay was reset, stashed or reconstructed from HEAD.

## TDD and offline verification

Initial RED command:

```powershell
$env:PYTHONPATH='src;tests;scripts'
.venv\Scripts\python.exe -m pytest tests/test_az03_native_reference.py tests/test_az03_native_runner.py -q
```

Result: **6 failed**, expected missing `az03_native` implementation and missing genuine native evidence. Additional RED tests exposed: guard matching the worktree name instead of exact production namespace components; native validator accepting `execution_context="python"`; reference seed accidentally freezing new native tools. Each failed before its corresponding fix and then passed.

Final focused offline command uses the same two test files with `-q -rs`: **5 passed, 2 explicitly skipped**, 0.75s. The two skips require `AZ03_NATIVE_INTEGRATION=1`; their reasons explicitly state the native prerequisite and missing deliberate native assertion. This is an offline PASS only, not a native PASS.

Scoped Ruff command:

```powershell
.venv\Scripts\python.exe -m ruff check src/az03_native scripts/export_az03_native_reference.py tests/test_az03_native_reference.py tests/test_az03_native_runner.py
```

Result: **All checks passed**. `git diff --check` passed. No base Python reference changes.

Separate native evidence-gate command:

```powershell
$env:PYTHONPATH='src;tests;scripts'
$env:AZ03_NATIVE_INTEGRATION='1'
.venv\Scripts\python.exe -m pytest tests/test_az03_native_runner.py -q
```

Result: **2 failed, 2 passed**, 0.50s; genuine `latest-smoke.json` and `latest-smoke-red.json` do not exist. Log `.tmp/task1-native-evidence-gate.log`. No synthetic report or copied expected native observations were supplied.

The first full suite before opt-in separation reported **1958 passed, 3 skipped, 2 failed** in 39.83s; its two failures were the intentional absent-native-evidence gates. Subsequent ordinary full runs encountered existing local HTTP socket resets: `tests/test_az03_mt5_web.py::test_manual_be_uses_same_origin_authenticated_route` and, separately, `tests/test_az03_mt5_web.py::test_mutations_require_token_and_same_origin[override2]`, both `ConnectionAbortedError: [WinError 10053]`. Each run reported **1957 passed, 5 skipped, 1 failed** (35.16s and 34.89s). The affected focused route cases then passed **4/4** in 2.78s. No web behavior or test was changed. The latter failure log is `.tmp/task1-pytest-web-flake.log`.

Final ordinary full-suite command `.venv\Scripts\python.exe -m pytest -q`:
**1958 passed, 5 skipped in 38.15s**, exit0. Log `.tmp/task1-pytest-full-final-attempt.log`.
The five skips are the three baseline unavailable S04 browser replay checks plus the two explicitly blocked native runtime evidence checks. This green ordinary suite does not satisfy the separate native gate.

## Genuine compile and blocked execution provenance

Native source compiler and terminal discovered at `C:\Program Files\Five Percent Online MetaTrader 5`; actual executable file version **5.0.0.6230** and fresh terminal journals independently state **MetaTrader 5 x64 build 6230**. Installed terminal SHA256: `B38C89A602B3EF1EEF4FA6A9E157ED277B24DAC210F0DD04401C02E372ED1B98`.

First genuine native command:

```powershell
& .\scripts\test_az03_mql5.ps1 -Suite smoke-red -RunRoot .tmp\az03-native-tests
```

Run nonce: `9122f48cd64649dc9384b81439879d7c`.
Native compilation: **0 errors, 0 warnings**, 480ms; actual EX5 generated.
Native EX5 SHA256: `EFE4D0F1EDA7FAD5EBE54C857319FA2D9BD3626C5CEB01C819E4A0FB1B5F3335`.
Harness source SHA256: `23340B02BBB11F4D90E3028C191D8F0565B308F771C3CDB9A5650C76411AAA59`.
Start: `2026-10-24T14:41:39.5428914Z`.
Owned terminal PID: `20984`, executable/data path `.tmp/az03-native-tests/9122f48cd64649dc9384b81439879d7c/portable/`.

Fresh terminal and Tester journals state exactly: **`tester not started because the account is not specified`**, terminal shutdown **`-1000012353`**. Harness `OnInit` did not execute; no assertion ran. Compilation success is not native smoke RED or GREEN.

Controller authorized exactly one bounded synthetic offline fixture experiment. It used only generated isolated Common settings `Login=990000000001`, `Server=127.0.0.1:1`, `Password=`. No production account login/auth/server files were copied, no external demo was created, and no real broker endpoint was used. Generated exact config is retained at `.tmp/az03-native-tests/ae7308aa897541909bc8fb82621bdd5b/tester.ini`.

Synthetic run nonce: `ae7308aa897541909bc8fb82621bdd5b`.
Start: `2026-10-24T14:52:45.2198564Z`.
Owned terminal PID: `20528`.
Compilation again **0 errors, 0 warnings**.
EX5 SHA256: `106F155F576DAFE6F90A88136C91978E78F65D4B56B9F150EAD245B5494F8802`.
Result: the same **account not specified** error and shutdown **-1000012353**, before any harness execution. Synthetic defaults were removed after this single experiment; the committed runner has no credentials/account arguments or synthetic account defaults.

Both runs retain genuine `compile.log`, `provenance.json`, `portable/logs/20261024.log`, and `portable/Tester/logs/20261024.log`. Neither produced `native_summary.json`. The installed terminal was never launched or reconfigured. Only allowlisted executables were copied; Config/Bases/Profiles/login/account data were excluded. Protected installed `Config`, `Bases`, `Profiles`, `MQL5/Files` file metadata snapshots before/after both runs are equal:

`f47ebf1925335f6f57e7f32e417971629850877fd97bd0736fd475f02f4a28e7`.

FILE_COMMON reserved paths were unique `AZ03-Test/<nonce>/`, each empty after blocked execution; production `AZ03-Native/` was not opened. No terminal/editor/tester processes remained after cleanup. This is filesystem/process isolation evidence, not a claim that native assertions passed or that a broker connection was certified.

## Remaining concerns and controller ruling

- **Mandatory native smoke RED/GREEN still absent.** Genuine Tester execution requires a separately authorized, locally initialized non-evaluation account prerequisite; the controller is requesting it. Do not use the evaluation account or copy its credentials/cache.
- **Custom fixture symbol provisioning/runtime must still be completed and exercised in the authorized isolated test environment.** The runner requests only `AZ03-FIXTURE` and the harness rejects other symbols, but the offline no-account terminal could not reach fixture initialization or Tester execution. Compilation alone cannot validate this path.
- **Plan/runtime prerequisite defect:** a brand-new portable root each run has no authorized account, while copying evaluation account/auth files is forbidden. A separately user-authenticated isolated demo root will need a separately reviewed runner extension that reuses that root without copying credentials, verifies a distinct non-evaluation binding, retains test-only adapters and does not attach production experts. That extension is not implemented or implicitly authorized by this checkpoint.
- InputPack is validated and copied under the unique test namespace; no native consumer/parity claim is made before runtime becomes available. Python is an offline exporter, not an execution substitute.
- Existing web socket-reset observations remain disclosed above; no unrelated source changes were made.
- Per controller ruling, this is a reviewable reusable checkpoint with explicitly opt-in blocked native checks. Do not mark Task1 complete or proceed to dependent native implementation.

## Safe unlaunched user demo setup

Controller requested a safe local terminal path for the user's own demo-registration instructions. Prepared, but did not launch:

`C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-demo-setup\portable\terminal64.exe`.

The directory contains only the three installed executables `terminal64.exe`, `MetaEditor64.exe`, `metatester64.exe`. Verified no Config, Profiles, StartUp Expert, Tester config, auth or account files exist. This directory is separate from both blocked test runs. User-controlled launch command:

```powershell
& 'C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-demo-setup\portable\terminal64.exe' /portable
```

No account was created and no personal/password information was requested or collected. Opening this path is a user's setup step, not native-gate evidence or automatic EA activation. The ordinary runner still creates fresh guarded roots and does not consume this directory's eventual account state.

Task-only checkpoint commit: `17526ec7e5310890733907db7729a0bab15b1ab5`
(`test: establish isolated native AZ03 harness and frozen reference`). Nine Task1 source/test files only; ignored local report/evidence remains available to the controller. Working tree clean after commit; exact original AZ03 Python reference files unchanged against the base. This commit is not Task1 completion or a native-gate pass.

## Fix round 1/5: review Important 1-4 and production-component boundary

All findings in `task-1-review.md` were read verbatim before changes. Controller explicitly authorized a revised runtime prerequisite: reuse only the user's separately registered and locally authenticated private DEMO root, preserving credentials in place. The controller supplied `.superpowers/native-demo-binding.json`, containing only root and nonsecret allowed/forbidden bindings. Registration process PID20900 remained untouched while registration was pending; it was closed/restarted only after the controller verified registration and explicitly authorized the exact private root. No external account was created by this implementation and no credentials were collected, exported or copied.

Changed six Task1 files: `fixtures.py`, both new Task1 test files, native harness, PowerShell runner, and offline export/verification CLI. The local shared-contract artifact was updated for the authorized private-demo invocation. All original Python reference/authorized overlay bytes remain unchanged; controller independently verified all26 original overlay hashes.

### Important 2 and 3: SQLite snapshot binding and closure

Added RED regressions `test_export_rejects_wal_snapshot_without_touching_archive` and `test_export_releases_archive_handle_before_return`. Initial focused result: **2 failed, 3 passed**. The WAL case previously exported uncheckpointed rows instead of rejecting; the handle case raised actual Windows `PermissionError: [WinError 32]` on immediate rename with GC disabled.

Exporter now rejects WAL-mode headers and existing WAL/SHM/rollback journal sidecars before creating output. It never checkpoints, rewrites or drops source history. Accepted rollback-mode frozen archives are opened using `mode=ro&immutable=1`, which cannot create source-side SQLite auxiliary files; journal state and main-file hash are checked again after export. Connection closure uses `contextlib.closing` and row cursors are finalized. GREEN: **5 reference tests passed**. The WAL regression compares all source/sidecar bytes before and after rejection; the handle regression immediately renames and deletes the archive with GC disabled.

### Important 4 and Minor: complete fresh proof and guarded production component

Added both-suite stale/current-source proof regressions and a real runner invocation rejecting an unapproved private root. Initial focused result: **3 failed, 1 passed** (missing validator/private-demo parameter; the new inside-`.tmp/AZ03-Native/` guard boundary already passed). The source validator now rejects a self-consistent old invocation, changed current assertion code, wrong binding, wrong execution context and wrong case count for both GREEN and RED. It hashes current native/Assert/runner sources, the complete compiled source/header closure for both harness and bootstrap, actual EX5s, generated suite/nonce headers, both compile logs, summary, journal, InputPack identity when supplied, and runtime/compiler binary snapshots. It verifies native observed build against actual runtime file version. Private-demo proof also requires native bootstrap counts/binding and zero remaining private tester agents.

Integration tests no longer accept a preexisting latest pointer as proof: each executes a fresh runner invocation, captures the request's UTC floor, and validates nonce, requested suite, current sources and all actual artifacts. Deliberate RED receives the same structural/journal/current-source checks as GREEN, with exactly one expected native assertion failure and a nonzero runner result.

Controller identified a further concrete issue during self-review: shared private Tester journals append on the next invocation. Reproduced RED by verifying the earlier GREEN after RED appended: `{\"accepted\": false}`. Runner now copies a run-local immutable `native-journal.log` before hashing it. The RED integration test revalidates retained GREEN evidence after RED completes, and both standalone validators also accepted both retained proofs after sequential execution.

### Important 1: genuine native fixture provisioning and safe private-demo reuse

Runner accepts optional `-PrivateDemoBinding <nonsecret-manifest>` and permits reuse only of exact root `.tmp/az03-native-demo-setup/portable`. It rejects reparse points, non-USD/non-DEMO declarations, malformed bindings, and either forbidden evaluation login or server. Before provisioning any custom data, actual native bootstrap checks exact terminal data root, actual DEMO mode, USD, expected login/server, and forbidden evaluation binding. Auth files stay in place; no password/login credential arguments or auth-file copying exist. The bootstrap is a compile-time script variant of the same hashed `AZ03Harness.mq5`; Tester-only smoke guard remains intact.

Native bootstrap creates only custom `AZ03-FIXTURE`, with trading disabled, and **4320 deterministic M1 rates plus17280 deterministic ticks** spanning Dec31-Jan2, including warmup. Native output records actual counts, actual DEMO mode and matched nonsecret login/server. Subsequent native Tester uses only that custom symbol. No order, broker transaction, DLL or network APIs were added to harness/bootstrap. Terminal scripts provision fixture data; there are no test orders.

First genuine bootstrap `d8ff090679b54178aa535f10337296d3` succeeded, but the initial portable process exited because MT5 auto-updated itself and relaunched. Its replacement native journal and bootstrap JSON prove actual execution; that attempt was not promoted as a passing suite. Private runtime became **build6283** while installed compiler/tools remain **build6230**. Runner now tracks an updater replacement only if executable path is the exact approved private terminal and its command line contains the exact current invocation config; bounded55s wait and owned-PID cleanup remain. No installed/evaluation terminal was launched or reconfigured.

The next native run genuinely reached the deliberate assertion, but PowerShell's native `-c` quoting stripped Python string quotes and rejected proof processing. Replaced that fragile inline command with structured CLI file invocation. `TesterStop()` was moved from `OnInit` to `OnTick`, eliminating the observed Tester initialization-stop error. These unsuccessful intermediate attempts remain raw evidence and were not called successful GREEN runs.

### Final genuine runtime evidence

Fresh final command:

```powershell
$env:PYTHONPATH='src;tests;scripts'
$env:AZ03_NATIVE_INTEGRATION='1'
.venv\Scripts\python.exe -m pytest tests/test_az03_native_reference.py tests/test_az03_native_runner.py -q
```

Result: **13 passed in29.54s**, exit0. Log `.tmp/task1-round1-native-final.log`. This includes a genuine deliberate native RED whose runner returns nonzero and Python verifies exactly one actual native failure, plus genuine native GREEN.

| Suite | Fresh nonce | Native observation | Start UTC | Private invocation PIDs |
|---|---|---|---|---|
| smoke | `db4330e72a554e6f9d8ad51bfd840c2e` | failed0, case_count1, actual_native_version6283 | `2026-10-24T16:07:05.7630873Z` | 7528,13480 |
| smoke-red | `fc3aa624890d40bcb537b07316aa408d` | failed1, case_count1, actual_native_version6283 | `2026-10-24T16:07:20.6259709Z` | 15104,22456 |

Both runs: actual private runtime file version `5.0.0.6283`; actual compiler file version `5.0.0.6230`; both native compilations zero errors/zero warnings. Compiler binary snapshot SHA256 `cf2750bde55d98a1f3b4e56bcdd4f59300d0cff5caa6760985f7ef2c2cc12229`; runtime snapshot SHA256 `d29ac351c88fa15819cd3d8743060c867be5bb3a9db0c636b11310f72d57dff4`. GREEN EX5 SHA256 `b2f6a20602c01dd9a31a24ac3de53e6e59ab37d9148a19b9b8a64676ebd9f6ba`; RED EX5 SHA256 `e71efac0d6ff7acf225279f0af890f4c9fb0e4b8b39668ecc30be7164d89741a`.

Immutable per-run evidence is under `.tmp/az03-native-tests/<nonce>/provenance.json`, `native-journal.log`, compile logs, complete compiled inputs and toolchain snapshots. Unique native summary/bootstrap files remain under `FILE_COMMON/AZ03-Test/<nonce>/`, never production `AZ03-Native/`. GREEN journal SHA256 `f5e8fedd5505e7b677e11f804c32568855f7788b5f14000b784c7dca4a99fe36`; RED journal SHA256 `8fb4d38946ef3fee71274c09fd045d6169e2ca4e0916640e2b61228fee9b6246`.

After sequential runs, both commands independently returned `{\"accepted\": true}`:

```powershell
.venv\Scripts\python.exe scripts/export_az03_native_reference.py verify .tmp/az03-native-tests/latest-smoke.json .
.venv\Scripts\python.exe scripts/export_az03_native_reference.py verify .tmp/az03-native-tests/latest-smoke-red.json .
```

### Isolation evidence, separate from installed-tool guard

Installed protected metadata hash before/after both runs remains `f47ebf1925335f6f57e7f32e417971629850877fd97bd0736fd475f02f4a28e7`. In addition, read-only `origin.txt` mapping identified actual installed/evaluation data root `C:\Users\HaiDan\AppData\Roaming\MetaQuotes\Terminal\10CE948A1DFC9A8C27E56E827008EBD4`. Narrow file metadata snapshots under its Config/Bases/Profiles/MQL5 Files hashed identically before/after each native run: `c1d0f8ad32d18219627a4e7af18185b4a853ff8ca1c218626390ac4cc8f8c6be`. No sensitive config/auth contents were opened or copied for this check. These are metadata guards, not a claim of operating-system auditing of every read.

Actual terminal invocations and controlled PIDs belong only to the exact approved private root and per-run configs. Both proofs record zero remaining private tester agents; final process check found no terminal/tester processes left. No evaluation financial API, account login, source, database, Pine or research changes were made.

### Ordinary full suite, lint and follow-on invocation

Ordinary full command `.venv\Scripts\python.exe -m pytest -q`: **1964 passed,5 skipped in40.63s**, exit0. Log `.tmp/task1-round1-full.log`. The five ordinary skips are three baseline unavailable S04 browser replay checks and two explicitly opt-in native checks; the separate opt-in run above executes and passes both native checks. No web socket-reset failure occurred in this final full run. Scoped Ruff and `git diff --check` pass.

Later tasks must use the updated native gate shorthand:

```powershell
$env:PYTHONPATH='src;tests;scripts'
& .\scripts\test_az03_mql5.ps1 -Suite smoke -RunRoot .tmp\az03-native-tests -PrivateDemoBinding .superpowers\native-demo-binding.json
# Deliberate RED is expected to return nonzero after publishing fully verified evidence:
& .\scripts\test_az03_mql5.ps1 -Suite smoke-red -RunRoot .tmp\az03-native-tests -PrivateDemoBinding .superpowers\native-demo-binding.json
```

Native source/runner/assertion edits require new native evidence: old proofs intentionally fail current-source binding. No dependent tasks were implemented. Round1 checkpoint is ready for controller's scoped independent rereview; no remaining native prerequisite blocker is claimed. Future suites must retain explicit private DEMO binding, test namespace and no production adapter.

Fix commit: `4f4687350f9de1ab507ec5d32ccae95d4fe8c708`
(`test: fix native AZ03 fixture provisioning and evidence binding`). Six Task1 files only. Working tree clean. Native evidence source hashes remain exact after commit; report/shared-contract updates are local ignored controller artifacts.
