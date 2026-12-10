# ROUND21 F-TD1 fix report (test-only)

**Base:** remote head `5d8ec83298dc1c1bb10b6953b00ab4809c1bbe12`
(`feature/az03-native-mql5`, repo `nad1011/indicators`), verified before
any edit: `list_commits` head exactly `5d8ec832…`, and local blob SHAs
matched remote at that head for `mt5/Tests/AZ03/suites.json`
(`4db82da2c87bcf54e2e8472278fb2513f17a1281`, sums to 3720) and
`docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND21.md`
(`89099740f86504a9dccd59f2940ed0181cbac738`).

**New tree:** `~/workspace/az03/5d8ec832/`, created by copying
`~/workspace/az03/d4f497c/` (the ROUND20 tree). The copy was verified
byte-identical (`diff -rq` clean) before editing; no older tree was
touched. File count at delivery: **1504** (1503 copied + this report).

**Scope and direction:** the Windows machine verified head `5d8ec832`
(50 files, 5 key blobs match, registry 3720, focused runs 219 passed /
4 failed = exactly these pins) and directed F-TD1 to be fixed on this
machine FIRST, with a new head frozen for the Windows lane afterwards.
This fix follows `CONTINUE-HERE-ROUND21.md` §1 literally. It is
**test-only**: no registry, guard, or production change. The registry
values are independently confirmed correct and were NOT moved to meet
any pin.

## Per-file before/after

| File | Before (stale) | After | Comment arithmetic updated |
|---|---|---|---|
| `tests/test_az03_native_service_s2.py` | `(145 + 160) == 305`, services `== 305 + optional` (357-derived) | `(145 + 175) == 320`, services `== 320 + optional` (= 372) | Docstring: 357 → 372 assertions; 145 base, 175 runtime, 52 optional. Runtime 175 = 160 + 11 (ROUND20 Item 1) + 4 (ROUND20 Item 2 fix); base 145 unchanged |
| `tests/test_az03_native_service_s3.py` | `runtime.count("AZAssert(") == 160` | `runtime.count("AZAssert(") == 175` | `145 + 175 + 52 = 372`; runtime breakdown 131 legacy + 5 operating service + 15 operating loop + 9 ROUND18 Items 2+3 + 11 ROUND20 Item 1 + 4 ROUND20 Item 2 fix |
| `tests/test_az03_native_activation.py` | controller `== 334` | controller `== 338` | Formula recomputed: 333 executed-in-file + 4 new straight-line Item 3 asserts = 337, + 1 harness = 338; observed-runtime-count mention updated 334 → 338 (registry I-4 still owed to the Windows lane). The dormant `count == 40` pin is unchanged and passing — NOT touched |
| `tests/test_az03_native_controller_p4_diag.py` | controller `== 334`, total `== 3677` | controller `== 338`, total `== 3720` | Test intent unchanged (P4 diagnostics add no cases) — only the pinned values moved |

## Registry unchanged — confirmation

After editing, `mt5/Tests/AZ03/suites.json` blob SHA recomputed:
`4db82da2c87bcf54e2e8472278fb2513f17a1281` — identical to the
pre-edit value and to remote at `5d8ec832`. A full-tree `diff -rq`
against the `d4f497c` tree shows exactly the 4 test files above as
differing (plus this report, which is new); no other file changed, and
a grep over the 4 files finds no remaining stale pins (`305`, `160`,
`334`, `3677` in pin positions — all gone).

## Targeted test results

From the new tree root (system Python 3.12.3, pytest 9.2.0):

```
TMPDIR=~/workspace/az03/ftd1-tmp PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests \
python3 -m pytest -q -p no:cacheprovider \
tests/test_az03_native_service_s2.py tests/test_az03_native_service_s3.py \
tests/test_az03_native_activation.py tests/test_az03_native_controller_p4_diag.py
```

Result: **50 passed, 0 failed** (0.60 s). All four formerly failing
F-TD1 tests pass.

## Scoped Ruff

`python3 -m ruff check` (ruff 0.17.3) on the 4 changed files:
**All checks passed!**

## Full Python suite, isolated venv

The system interpreter is environmentally blocked for full collection
(missing `backtesting`/`dotenv`), as in ROUND20 Task D, so the full run
used a fresh venv at `~/workspace/az03/ftd1-tmp/venv` (outside the tree)
with pytest + backtesting + python-dotenv + cryptography + plotly,
same command shape as Task D §2.4:

```
TMPDIR=~/workspace/az03/ftd1-tmp PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests \
~/workspace/az03/ftd1-tmp/venv/bin/python -m pytest -q -p no:cacheprovider --tb=line -ra tests/
```

Result: **104 failed, 2867 passed, 36 skipped, 22 errors in 101.81 s**
(exit 1, driven by the environmental failures below).

Baseline for comparison — ROUND20 Task D venv run on the `d4f497c`
closure: **108 failed, 2863 passed, 36 skipped, 22 errors**, of which
exactly 4 were genuine (F-TD1) and 104 + 22 errors environmental.

Delta versus baseline: **−4 failed, +4 passed, skips and errors
unchanged** — exactly the four F-TD1 pins.

Classification of the 104 failures + 22 errors in this run, checked
per file against Task D §2.4's environmental breakdown (exact per-file
match, no file added or removed):

- Missing `.tmp/az03-native-reference-final/manifest.json`: 76 failures
  (observe 17, migration_strict 37, migration_native 8, migration 1,
  stage3_identity 2, stage4_signed_review 4, order_block 2, h1 2,
  ifvg 1, contracts 1, broker_sessions 1) + all 22 errors
  (installer 12, migration_receipt 8, strategy 2).
- Missing `powershell` binary (Windows-only): 11 failures
  (service_contracts 3, runner 7, execution 1).
- Windows-only `ctypes.windll`: 1 failure (telegram).
- Missing `MetaTrader5` module: 1 failure (recent_minute_acquisition).
- Missing `cross_asset_sources` module: 15 failures (all of
  test_cross_asset_strategy_transfer.py).

**No NEW failure appears versus the baseline, and none of the four
F-TD1 files appears in the failure list.** (Two failure names in
`test_az03_native_observe.py` contain the substring "activation";
they are part of the baseline's 17 observe manifest failures, not the
F-TD1 activation pin test, which passes.)

This is NOT a full-Python pass claim: 104 environmental failures and
22 environmental errors remain, for the same missing-Windows-tooling /
excluded-reference / missing-optional-module reasons as Task D. A
Windows full-Python re-run on the final build remains owed regardless.

## Test side-effect, handled

As Task D disclosed for its own run, the full suite rewrote
`runs.created_at` timestamps in `data/processed/nas100.sqlite`. Before
the run, the file was backed up (SHA-256
`89660043f2082f7c917bf3acbd245cc1bc69f049d28b603533922510c5a096b2`);
after the run it was restored from that backup and the `-wal`/`-shm`
sidecars removed; the post-restore hash matches the pre-run hash
exactly. A stray `.ruff_cache` directory created in the tree by the
Ruff run was removed. The scratch venv and logs
(`~/workspace/az03/ftd1-tmp/`) were removed at task end; they are not
deliverables.

## Status and what blocks the push step

- Change is test-only; the registry was not moved.
- Status after this fix stays `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`;
  native cases remain NOT RUN on this machine; operating-home recovery
  stays incomplete (a design-owner item, not closed here).
- Nothing in this fix blocks the push step: the tree is ready to be
  pushed as the new frozen head for the Windows lane (push itself is a
  separate later step, not performed by this worker — no push was made).
- Remaining for the Windows lane on the new head: compile 0/0, guarded
  serial native matrix, observed counts against registry 3720, full
  Python on Windows, then installer/monitor only after those gates
  pass.
