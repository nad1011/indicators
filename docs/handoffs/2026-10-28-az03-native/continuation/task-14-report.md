# Task 14 — migration and cutover (continuation, 2026-10-28)

Status: **Code + offline tests implemented. No cutover performed.
Account/cutover NOT ready. Live DISABLED.**

## Ruling filed first

`docs/handoffs/2026-10-28-az03-native/continuation/task-14-ruling.md`
adopts proposals 1, 3, 4, 5, 6 and proposal 2 with a narrower
registry (existing home `config.json` + `migration-handoff.json`,
no new `%LOCALAPPDATA%/AZ03-ExecutionOwners/` directory), and
amends proposal 1 so `web.py` (read-only dashboard) needs no gate
because `web_service.py` carries the gates.

## Files

- `src/az03_mt5/ownership.py` (new): `read_owner`,
  `require_python`, `python_write_guard` (OS lock, reread before
  and after). Values `python`/`native`/`handoff_pending`; missing
  key with no handoff record defaults to `python`; unknown,
  malformed, or handoff-without-owner is blocked.
- `src/az03_mt5/runtime.py`: `main` calls `require_python(home)`
  before MT5 init for every command except `stop`/`status`, which
  must always work.
- `src/az03_mt5/execution.py`: `enabled()` now also requires
  owner `python` (fail-closed on blocked reads), and `enter()`/
  `amend()` call `require_python` immediately before each
  `order_send`. No other execution logic changed.
- `src/az03_mt5/manual_be.py`: unchanged code, but its `gates()`
  calls `enabled()` at three boundary points, so the owner check
  now applies there too.
- `src/az03_mt5/web_service.py`: `manual_be()` enqueue and
  `command()` live/observe launch require Python ownership;
  `stop`/`verify`/`preflight` are not gated.
- `src/az03_native/migration.py`: `build_migration`
  (dry-run default), `verify_migration`, `apply_observe`
  (fences Python to `handoff_pending`, writes staged handoff).
- `scripts/migrate_az03_native.py`: `inspect` / `prepare` /
  `apply-observe`. No apply-live command exists.
- `scripts/install_az03_native.ps1`: preview by default,
  explicit verified paths only, no deletion/move, no chart,
  no AlgoTrading, no Live.
- `mt5/Include/AZ03/Migration.mqh`: `AZImportMigration` —
  Observe-only import, bumps `journal.owner_generation`, resets
  `journal.sequence`, refuses missing/wrong-schema/non-staged/
  halt-marker files. Full hash/binding/positions/orders/evidence
  verification is done in Python before the handoff is written;
  the MQL marker check is deliberately not presented as a full
  JSON verifier.
- `mt5/Tests/AZ03/MigrationCases.mqh`: MIG-01..06 case list.
- `docs/az03-mql5-ea.md`: Migration section appended.
- Tests: `tests/test_az03_native_migration.py`,
  `tests/test_az03_native_legacy_ownership.py`.

## Evidence actually run here

- `pytest tests/test_az03_native_migration.py
  tests/test_az03_native_legacy_ownership.py -q` => **6 passed**.
- Scoped Ruff on migration/ownership/CLI/tests => **All checks passed**.
- Legacy `runtime.py`, `execution.py`, `web_service.py`,
  `ownership.py` all parse (`ast.parse`); legacy ownership tests
  load `ownership.py` standalone because the full legacy package
  imports MT5/indicators modules unavailable on this VM.
- One review fix during implementation: a duplicated
  `require_python` line with broken indentation at the `enter`
  send boundary was caught by `ast.parse` and repaired; the
  `web_service` gate was also narrowed so `stop` still works
  under native ownership.

## NOT run / blocked

- Native MigrationCases (MetaEditor) and the `.ps1` installer:
  **not run** on Linux; Windows lane only.
- No actual migration, no cutover, no `committed_native`:
  that step requires an explicit user action in MT5 after the EA
  imports a staged handoff in Observe mode. No halt/ledger file
  was deleted and no order was closed.
