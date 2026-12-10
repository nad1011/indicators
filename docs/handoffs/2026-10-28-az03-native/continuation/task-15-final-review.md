# Task 15 — final whole-branch review (continuation, 2026-10-28)

Scope: every file created or changed in this continuation
(Task 13 re-review, Services S1–S3, Monitoring M1–M3, Task 14,
Task 15) plus the two deferred minors below. Core Tasks 1–12
were not redone; their code was read only where a deferred
minor or a Task 14 gate touched it.

## Deferred-minor triage (required by the handoff)

### Task 8 M1 — comparator malformed JSON row: FIXED here

Current HEAD `src/az03_native/compare.py::_rows` still called
`row.get` without an object check, so a valid header followed by
`[]` raised `AttributeError` (not caught by `compare_journals`,
whose except tuple covers `ValueError` but not `AttributeError`),
and the CLI could not write its failure report. The behaviour
was fail-closed (nonzero exit, no false acceptance) but broke
the result contract. Fix: `if not isinstance(row, dict): raise
ValueError("malformed trace row: object required")` before any
`.get`. Test added to `tests/test_az03_native_compare.py`:
`test_malformed_json_array_row_returns_failed_not_attribute_error`.
Result: **18 passed** in that file, Ruff clean.

### Task 8 M2 — runner early-catch masking: FIXED in code, NOT executed

`scripts/test_az03_mql5.ps1` `Retain-Replay` still read `$common`
before its later assignment, and the catch block called it
unguarded before writing `rejected.json`. Fix: a
`Get-Variable common` guard at the top of `Retain-Replay`, and
the catch-block call wrapped in `try/catch` so retention failure
keeps the original error and `rejected.json` is still written.
Residual risk: **no PowerShell exists on this Linux VM, so the
`.ps1` edit has not been syntax-checked or executed**; the
Windows lane must dry-run the runner before relying on it.

### Task 8 I1 — default tests requiring ignored artifacts: ALREADY FIXED

Verified in current HEAD `tests/test_az03_native_replay.py`:
the fixture skips unless `AZ03_REPLAY_INTEGRATION=1` and skips
again when any prepared input is missing. No change needed.

### Task 12 M1 — empty diagnostic paths: RESOLVED in current code

The two named sites now return explicit errors in current HEAD:
`ManualBE.Process` clock mismatch returns
`AZFail(error, "manual_clock_mismatch", ...)` and the tick-size
mismatch in `Management.SubmitAmend` returns
`AZFail(error, "be_original_tick_changed", ...)`. `Bound()` also
sets `manual_unbound` on failure. Remaining `return false`
sites propagate a callee-set `AZError` under the established
convention; no empty-error site was found in the named paths.
No code change was made for this minor, because changing
management code without the native management-403 lane to
rerun it would add risk for no demonstrated bug.

## Whole-branch checks performed here

- No new `OrderSend`, `WebRequest`, `SocketConnect` or `Sleep`
  in trading code: `WebRequest` exists only in the service
  transport; no `OrderSend` in any new service/monitor/migration
  file.
- No credential, token, DPAPI blob, `.env`, private binding,
  account snapshot or live journal/state value appears in any
  new/changed file (test dummies are format placeholders only).
- No TP/SL/BE/risk/lock/strategy change in any continuation file.
- All new Python files pass scoped Ruff; all new Python tests
  listed in the validation document pass.
- Legacy gates are narrow: `runtime.py` (main, except
  stop/status), `execution.py` (`enabled()` + pre-`order_send`),
  `web_service.py` (manual-BE enqueue, live/observe launch).
  No other legacy logic was changed.

## Certificate outcome for the real release: PENDING

`certify()` returns `pending` for the real release (0 complete
Observe days, no rollover, no accepted setup) and
`live_activation_allowed: false`. **Live stays DISABLED** until
the Windows/private-demo lane produces: full pytest, native
suites (execution 197, management 403, services, migration),
2 complete server trading days in Observe, one rollover, and
one accepted setup, plus a real browser monitor run, installer
execution, and (with explicit authorisation) a real Telegram
delivery test.
