# AZ03 native — RED-fix stage report (local Python only, 2026-10-28)

Working tree only: `/home/hatch/workspace/az03/d769dc3/` (base commit
`d769dc331f2e90d63d9028a2d8dcdec4e329816e`, branch
`feature/az03-native-mql5`). The old tree `~/workspace/az03/HEAD/` was not
modified. Nothing was pushed, no PR was created, no merge was done, no
Live/AlgoTrading/order/Telegram action was taken, and no synthetic data was
presented as Observe evidence. The frozen reference under
`.tmp/az03-native-reference-final/` was read only, never edited, and is not
listed as a changed file for push.

## Test commands and counts

All runs below used, from the working tree:

```
cd /home/hatch/workspace/az03/d769dc3
PYTHONPATH=src:tests:scripts /home/hatch/workspace/az03/.venv/bin/python -m pytest -q \
  tests/test_az03_native_control_pack.py \
  tests/test_az03_native_migration.py \
  tests/test_az03_native_migration_strict.py \
  tests/test_az03_native_migration_receipt.py \
  tests/test_az03_native_legacy_ownership.py \
  tests/test_az03_native_send_exclusion.py \
  tests/test_az03_native_installer.py
```

### Before changes (reproduced, coordinator baseline confirmed)

- **5 failed, 69 passed, 8 skipped, 8 errors** (90 collected).
- Failed: `test_az03_native_control_pack.py::test_nested_wrong_account_and_unhashable_action_refuse_cleanly`
  (TypeError at `control_pack.py:89`), and
  `test_az03_native_migration_strict.py::test_unknown_broker_envelope_fields_are_not_silently_accepted`
  for `root`, `clock`, `daily`, `binding` (assert not True).
- Errors (8): all `test_az03_native_migration_receipt.py` tests, fixture
  setup, `AttributeError: 'bool' object has no attribute 'encode'` from
  `record()` spreading `*BINDING.values()`.
- Skipped (8): installer tests skipping because PowerShell is absent on
  this Linux VM. No PowerShell was faked; on Windows those tests are
  expected to pass, which is how the checkpoint's 77-pass figure arises.

### After changes

- **107 passed, 8 skipped, 0 failed, 0 errors** (115 collected).
- Arithmetic: the 13 previously failed/error tests now pass (69 passed
  before → 82 passed after the source/fixture fixes, same 90 collected),
  and 25 new guard/CLI tests were then added in this stage, giving
  82 + 25 = 107 passed (115 collected). No existing assertion was deleted or
  weakened; one pre-existing test line in `test_az03_native_control_pack.py`
  was only re-wrapped for line length, with identical behaviour.
- Crash/fence-resume tests still pass inside this run:
  `test_crash_after_fence_resumes_with_durable_backup` and
  `test_every_owner_record_interruption_resumes_fenced` (writeahead, fenced,
  staged), plus `test_apply_rechecks_sources_and_stopped_runner`.

### Individual scopes

- Receipt tests alone: 8 passed (previously 8 errors when run in the
  7-file scope; they also passed alone before, which is what exposed the
  cross-file pollution described below).
- Strict migration tests alone: previously 1 failed
  (`test_manual_consent_is_archived_without_importing_permission`) after the
  strict fix until the test-pollution fix; now all pass.

## Files changed and why

### `src/az03_native/control_pack.py` — control-pack guards (Group 1)

- Type checks before membership: `schema` and `action` must be `str`
  before any `in ACTIONS` test, so an unhashable action (`[]`, `{}`) or
  non-string schema refuses with a controlled `ValueError`, never
  `TypeError`. This is the original `control_pack.py:89` failure.
- Non-string hashes: configuration `build_hash`/`reference_hash` are now
  checked with `type(...) is str` before `re.fullmatch`, so an int, list,
  dict, `None`, or bool hash refuses with `ValueError` instead of
  `TypeError` from `re`.
- Memory bound before encode: new `_check_input_bound()` runs before
  `save_closure` and `_encode`. It walks the already-in-memory document
  once, counting UTF-8 string bytes plus per-node overhead, and refuses
  any single string, any list over `LIMIT // 4`, or any total over the
  1MiB limit before the encoder can build a payload and its doubled hex
  wrapped form. It also bounds and type-checks the types source.
- UNC/network/reparse output: new `_check_output_path()` refuses any
  output starting with `\\`, `//`, `\\?\`, or `\??\` (and any resolved
  path starting with `//`) before encoding, and
  `write_control_proposal()` re-checks symlinks/junctions before and after
  encoding. The existing symlink-parent refusal and never-overwrite
  behaviour are unchanged.

### `scripts/prepare_az03_native_input.py` — NEW strict bounded JSON CLI (Group 1)

- Did not exist before; now created. Preview is the default and writes
  nothing; only an explicit `--write` writes, via
  `write_control_proposal()`.
- Input JSON is bounded (raw file over 4MiB refused before parsing) and
  strict: duplicate keys at any nesting level are refused via
  `object_pairs_hook`, `NaN`/`Infinity`/`-Infinity` are refused via
  `parse_constant`, non-finite floats (including `1e999`) are refused via
  `parse_float` and a post-parse walk, and a non-object top level is
  refused.
- Errors are clean: `refused: <message>` on stderr, exit code 1, no
  traceback. `--types` defaults to the repo `mt5/Include/AZ03/Types.mqh`.
  The CLI grants no permission and does not apply anything; MT5
  review/confirmation remains required downstream.

### `src/az03_native/migration.py` — strict broker-envelope schema (Group 2)

- New `_strict_binding()` plus exact-set checks in `_validate_broker()`:
  root must be exactly the 12 declared fields; `clock` exactly
  `{verified, utc, server_epoch, offset, source}`; `daily` exactly
  `{binding, server_day, captured_utc, expires_utc, ledger_sha256,
  history_complete}`; root binding exactly
  `{server, login, symbol, magic}`; daily binding exactly those four plus
  `program`.
- Typed hardening alongside the exact sets: daily `ledger_sha256` must
  be a `str` (previously `str(...)` coerced other types) matching the
  64-hex pattern, and daily `program` must be a nonempty `str`.
- Legacy `_binding()` was deliberately left non-exact: legacy
  `config.json`/`state.json` legitimately carry `mode`/`live_authorized`,
  so making it exact would have broken `build_migration`. All other
  strict tests still pass unchanged: exact archive, incomplete envelope
  unknown-not-flat, stale/malformed/dayroll, tampering, crash-after-fence,
  owner-record interruption resume, duplicate JSON, zero region bounds,
  manual consent archiving.
- Crash recovery was not weakened: no change to the write-ahead /
  durable-backup / resume-fenced logic in `apply_observe()`; the
  crash/fence tests above pass after these changes.

### `tests/test_az03_native_migration_strict.py` — test-pollution fix, not a weakening

- Finding: `envelope()` returned the shared `BINDING` dict by reference.
  The unknown-field test mutated `broker["binding"]` in place, adding
  `"undeclared": True` to the global. Before the strict fix this was
  masked because the implementation ignored extra fields; after the
  strict fix it correctly broke every later test that used a clean
  envelope (`test_manual_consent_...` and the receipt tests).
- Fix, assertions unchanged: `envelope()` now returns
  `binding=dict(BINDING)` (daily binding was already a copy), and the
  `book` fixture's state binding is `dict(BINDING)`, so a mutated test
  envelope stays inside that test. The unknown-field test still mutates
  its own copy and still must be refused — and is.

### `tests/test_az03_native_migration_receipt.py` — explicit binding wire (Group 3)

- `record()` no longer spreads `*BINDING.values()`. It now wires
  `[BINDING[key] for key in ("server", "login", "symbol", "magic")]`,
  field by field, in the native codec order verified against
  `mt5/Include/AZ03/Types.mqh` (`struct AZBinding { string server; string
  login; string symbol; string magic; }`),
  `mt5/Include/AZ03/StateCodec.mqh`
  (`AZStateCodeAZBinding`: server, login, symbol, magic, in that order),
  and `migration.py::_journal_records` (envelope texts, then server,
  login, symbol, magic, then bool/text/text, then v2 `2, sequence,
  generation`). This matches the journal prefix the verifier decodes.
- Receipt and snapshot `binding` fields are likewise built from exactly
  those four keys instead of the shared dict reference, so a polluted
  global cannot leak into a fixture receipt.
- No assertions were deleted and no verifier behaviour was changed to
  make these tests pass.

### `tests/test_az03_native_control_pack.py` — new guard/CLI tests only

- Added, without deleting or weakening existing assertions:
  - unhashable/non-string action (`[]`, `{}`, `1`, `None`, bytes) and
    non-string schema refuse as `ValueError`;
  - non-string/malformed configuration hashes refuse as `ValueError`;
  - total memory bound: two 600,000-character strings (each under 1MiB,
    total over 1MiB) refuse; a single `LIMIT + 1` string refuses;
  - non-string types source refuses as `ValueError`;
  - UNC/network outputs (`//server/share/input.bin`,
    `\\server\share\input.bin`) refuse with `UNC/network` before writing;
  - CLI: preview default writes nothing and reports `written: false`,
    explicit `--write` writes and reports `written: true`; duplicate-key,
    `NaN`, and `Infinity` inputs refuse cleanly (`refused:` on stderr,
    no `Traceback`, no output file); UNC CLI output refuses cleanly.

## Findings fixed (summary)

1. Control-pack `TypeError` on unhashable action — now `ValueError`.
2. Non-string configuration hash could raise `TypeError` from `re` — now
   `ValueError`.
3. No pre-encode memory bound; oversized input was only caught after
   payload/hex construction — now bounded before `save_closure`/`_encode`.
4. UNC/network output paths were not explicitly banned in
   `write_control_proposal` — now refused before encoding.
5. Missing `prepare_az03_native_input.py` CLI — now created, preview
   default, explicit `--write` only, duplicate/non-finite JSON refused,
   clean errors.
6. `verify_migration` silently accepted unknown broker envelope fields at
   root, clock, daily, and binding — now a strict typed schema refuses
   them at all four levels.
7. Receipt fixture leaked a bool into journal bytes via
   `*BINDING.values()` — now an explicit server/login/symbol/magic wire.
8. Test pollution: the strict unknown-field test mutated the shared
   `BINDING` global, breaking later clean-envelope tests once strict
   validation landed — now envelope/fixture bindings are copies; the
   unknown-field assertion itself is unchanged.

## Tests still failing — none in this scope

- **No test in the 7-file RED scope is still failing.** In particular,
  after the fixture fix, `finalize_observe` /
  `verify_native_commit` did **not** fail on implementation: the receipt
  tests pass against the existing Python verifier, including the
  unproven-commit cases (missing receipt, torn journal, changed
  checkpoint, stale snapshot, wrong generation, wrong build, missing
  inventory). Nothing was faked and no test was deferred to the Task 14
  native stage on implementation grounds. The native importer / native
  journal themselves are still Task 14 native work (see Outstanding),
  but the Python receipt-verification code in scope passes its tests.

## Scoped Ruff and whitespace

- New CLI script, clean: `ruff check scripts/prepare_az03_native_input.py`
  — all checks passed; also passes `ruff check --select E,F,W` on that
  file. `ruff check src/az03_native/control_pack.py` (default rules) —
  all checks passed.
- Scoped `ruff check --select E,F,W` over all six changed Python files
  reports 57 errors, almost entirely pre-existing `E501` line-length
  hits in files that already exceeded 88 columns before this stage
  (including pre-existing lines in `migration.py`, `control_pack.py`,
  and the test files). No new `E501` was left in code added by this
  stage; the two pre-existing long lines in `control_pack.py`
  (the exact-schema-set line and the return-dict line) were left
  untouched to avoid unrelated churn.
- Whitespace check on all six changed Python files: no trailing
  whitespace, all LF, all end with a newline.

## What remains outstanding (not runnable / not claimed here)

- **Windows native suites:** MQL suites, MetaEditor compile, and the
  PowerShell installer run were not run — this Linux VM has no
  PowerShell and no MT5/MetaEditor. The 8 installer skips in the scope
  run are exactly that limitation, not passes.
- **Real MT5 Observe:** no real Observe evidence, no real monitor
  run, no real monitor-browser integration, and no real Telegram send
  (the last would need separate permission in any case). Python mirror
  tests above are not native proof.
- **Task 14 native stage (later, not this stage):** native importer,
  native journal/commit production, shared native/Python execution
  guard, and operator-confirmed native commit receipts. The Python
  `finalize_observe` verifier in scope only reflects an already-existing
  explicit MT5 commit; it creates none.
- **Release certification:** still pending, per the standing
  certification note — it requires full pytest on final frozen source,
  native suites, at least 2 full server trading days plus 1 rollover
  plus 1 accepted setup of real Observe, a real monitor run, a real
  PowerShell installer run, and a real Telegram send only with separate
  permission. None of that is claimed by this report.
- Fixed parameters were not changed: NAS100 AZ03, TP 2.25R, structural
  SL buffer `max(tick, 0.25 original ATR)`, price risk near/not over
  planned 100 USD at entry quote (fees/swap/slippage separate), no
  numeric position cap, regional one-fill/new-structure locks, BE only
  after a separate earlier close >1R then sweep/rejection 6 contiguous
  candles body >=0.25 original ATR, manual orders explicit consent and
  SLTP only preserving TP/volume.
