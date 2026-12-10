# ROUND8 fix stage — Stage 2 (f) CLI wiring, closed

- **Tree:** `~/workspace/az03/448dcb2/` (repo `nad1011/indicators`,
  branch `feature/az03-native-mql5`, base `448dcb2`).
- **Task:** wire the Stage 2 (f) fix into the migrate CLI, and
  (optionally, with no validator change) add the Stage 3 reviewer's
  validator-symmetry tests.
- **Hard rules honoured:** no push/PR/merge, no Live, no production
  guard weakening, no strategy-parameter change, no fake evidence,
  no `gpt-6-astra`, no subagents. No `mt5/` file, `suites.json`,
  `docs/az03-mql5-ea.md`, `src/az03_native/certificate.py`,
  `trust_record.py`, `observe.py`, `broker_sessions.py`, or
  `broker_driver.py` was touched. `src/az03_native/migration.py`
  was NOT changed either — the helper already existed; only the
  CLI call site was wired to it (see §1).
- **Native verdict: NOT RUN on Linux.** No native suite was run
  here and no native PASS is claimed.

## 1. What was wired (Stage 2 (f), the code limitation)

**Before:** `scripts/migrate_az03_native.py` loaded
`--observe-startup` with `_document(_bytes(...))`, and
`migration._document` refused a non-dict JSON value with the
generic `migration object required` message. The Stage 2 review
confirmed this empirically (CLI run with a `[1, 2]` startup file:
`refused: migration object required`, exit 1, no home created).

**After (one-call replacement, that option only):**
`scripts/migrate_az03_native.py` now loads `--observe-startup`
with `migration.parse_observe_startup(_bytes(...))`, imported
from `az03_native.migration` alongside the existing imports.
Artifact, broker, and clock-map loads stay on `_document`;
only the startup load changed.

**Exact interface used (no adaptation was needed):**

```python
parse_observe_startup(raw)  # src/az03_native/migration.py:807
```

- Input: the raw bytes returned by `_bytes(path)` — the same
  bytes `_document` previously took. `_bytes` behaviour is
  unchanged (missing/oversized/symlink inputs still refuse
  before parsing, via the existing loader errors).
- Output: the parsed JSON object only. Validation still belongs
  to `_validate_observe_startup`, reached via `apply_observe`,
  exactly as the helper's docstring specifies.
- Failure: raises `ValueError` naming the Observe startup
  self-attach procedure in `docs/az03-mql5-ea.md` for malformed
  JSON, duplicate keys, or any non-object JSON value, naming
  the actual type found.
- `migration.py` semantics were not changed, and no
  `migration.py` line was edited. The CLI layer needed no
  interface adaptation: the helper already accepted bytes and
  returned a dict, matching the previous `_document(...)` call
  shape.

**Consequence, stated explicitly:** malformed and
duplicate-key startup files now also refuse with the
procedure-named message instead of the generic
`invalid migration JSON input` message. That is still a
refusal in every case (never a proceed path); it follows
directly from using the procedure-named parser for this one
option, and it is the behaviour the Stage 2 helper was
written to provide.

**Preserved behaviour, verified by tests still passing:**

- Missing attestation (no `--observe-startup` option at all):
  `startup` stays `None`, `apply_observe` calls
  `_validate_observe_startup` and refuses with the full
  procedure message, exit 1, no home created/fenced
  (pre-existing
  `test_cli_apply_observe_refuses_without_startup_file`).
- Valid attestation: passes the startup gate; with the dummy
  artifact used in the CLI tests the later artifact gate is
  what refuses, and nothing is fenced (pre-existing
  `test_cli_apply_observe_refuses_malformed_startup_and_passes_gate_on_valid`
  plus the new gate-pass test in §3).
- Cosmetic nit carried over, not changed: for a JSON `null`
  startup file the parser reports `got NoneType` (the Python
  type name) rather than `null`. The refusal and procedure
  naming are correct; fixing the wording would require
  changing `migration.py`, which this stage was told not to
  do (adapt at the CLI layer only, do not change
  `migration.py` semantics).

## 2. Exact refusal messages (CLI, verified by direct run and by test)

A non-dict startup file given to
`apply-observe --observe-startup <file>` now prints, with
exit code 1 and no handoff created:

```
refused: observe startup refused: no running Observe EA is established; stop before apply-observe, complete the Observe startup self-attach procedure in docs/az03-mql5-ea.md: Observe startup self-attach procedure, and supply a fresh --observe-startup attestation for the bound EA: startup attestation must be a JSON object, got <type>; write the attestation exactly as specified in the Observe startup self-attach procedure
```

where `<type>` is, per file content:

| Startup file content | `<type>` in the message |
| --- | --- |
| `[1, 2]` (JSON list) | `list` |
| `"not an object"` (JSON string) | `str` |
| `42` (JSON number) | `int` |

The output contains `Observe startup self-attach procedure`
and `docs/az03-mql5-ea.md`, and does NOT contain
`migration object required`. The home stays unfenced: no
`migration-handoff.json`, no `migration-transaction.json`,
and (for the fresh test homes) no file at all is created
inside the home directory.

## 3. New CLI tests (Stage 2 (f))

File: `tests/test_az03_native_observe_startup.py` (the existing
CLI/startup test file; no other test file's startup tests were
moved). Four new tests:

1. `test_cli_apply_observe_refuses_non_dict_startup_file_with_procedure_message`
   (parametrized, 3 cases: list `[1, 2]`, string
   `"not an object"`, number `42`) — asserts exit code exactly
   1, stdout contains `refused: observe startup refused`, the
   procedure name, `docs/az03-mql5-ea.md`,
   `startup attestation must be a JSON object`, and
   `got <type>`; asserts stdout does NOT contain
   `migration object required`; asserts the home is unfenced
   (no `migration-handoff.json`, no
   `migration-transaction.json`, home directory empty).
2. `test_cli_apply_observe_valid_startup_still_passes_startup_gate`
   — a fresh, valid attestation through the CLI: exit 1 only
   because the dummy artifact gate refuses afterwards, stdout
   contains no `observe startup refused` and no
   `migration object required`, nothing fenced.

**Honest scope note on "valid attestation still stages":**
with the dummy artifact used in these CLI tests, a fully
staged handoff cannot be observed on Linux — staging past the
artifact gate needs the provisioned frozen reference
(`.tmp/az03-native-reference-final/`), which is absent from
this Linux tree (the documented Stage 1 provisioning gap).
What the new valid-attestation test proves is the observable
staging progression available here: the attestation passes
the startup gate (it is not startup-refused) and the refusal
moves to the later artifact gate, with nothing fenced. It
does not claim a staged handoff file was produced. The
Windows lane, with the reference provisioned, should run a
full valid apply-observe CLI staging check on the frozen
source before any claim stronger than gate-pass is made.

## 4. Validator-symmetry tests (Stage 3 review note, optional item)

**No validator change was needed or made.**
`src/az03_native/fixtures.py` was read only and untouched;
the validator already refuses both cells, by two independent
mechanisms (hash read / chain check — see below).

New test, in the runner/fixtures scope as suggested:
`tests/test_az03_native_runner.py::test_broker_sessions_validator_symmetry_commit_tamper_and_manifest_deletion`.
For EACH bundle separately (writer
`broker-sessions-fixture` and driver
`broker-sessions-driver-fixture`), with the other bundle left
valid throughout:

- **(a) `manifest.commit.json` content tamper with updated
  evidence hash refused:** the marker's `sha256` is changed to
  `"0" * 64`, the file is rewritten in canonical form, and
  the evidence hash is updated to the tampered bytes. The
  validator refuses because `_verify_sessions_chain` finds the
  commit marker no longer matches the manifest digest.
- **(b) `manifest.json` deletion refused:** the file is
  removed from disk (evidence hash left at the original).
  The validator refuses because the hash read fails
  (`OSError`, caught as a refusal).

After each refusal the tampered/deleted file is restored to
its original bytes (and its original evidence hash) and the
validator accepts again, proving the other bundle was valid
throughout and the tampered/deleted bundle alone caused the
refusal. This closes the two symmetry cells the Stage 3
review noted as untested in §6/§10 item 4
(`manifest.commit.json` content tamper with updated hash,
`manifest.json` deletion, both bundles); the Stage 3 owned
tests already covered driver `records.jsonl` /
`manifest.json` content tamper and driver file deletion, and
the pre-existing runner test already covered missing driver
key and wrong driver hash.

## 5. Files changed (this stage only)

| File | Change |
| --- | --- |
| `scripts/migrate_az03_native.py` | Import `parse_observe_startup`; `--observe-startup` load replaced with `parse_observe_startup(_bytes(...))` (that option only). No other CLI behaviour changed. |
| `tests/test_az03_native_observe_startup.py` | 4 new CLI tests (§3: 3 parametrized non-dict cases + 1 valid gate-pass test). No existing test modified. |
| `tests/test_az03_native_runner.py` | 1 new validator-symmetry test (§4, both bundles × 2 cells). No existing test modified. |
| This report | New file. |

NOT touched: `mt5/` files, `suites.json`,
`docs/az03-mql5-ea.md`, `src/az03_native/certificate.py`,
`trust_record.py`, `observe.py`, `broker_sessions.py`,
`broker_driver.py`, `src/az03_native/migration.py`,
`src/az03_native/fixtures.py`, and every other source file.
No file outside the three changed files above plus this
report was edited by this stage.

## 6. Tests actually run (Linux scope only)

Environment: the shared venv `~/workspace/az03/.venv/bin/python`
(pytest 9.1.1), run from the tree root with
`PYTHONPATH=src:tests:scripts`. **No native suite was run
on Linux, and no skipped native test is marked PASS.**

- **Touched scope, final run: 71 passed, 0 failed, 0 skipped.**
  - `tests/test_az03_native_observe_startup.py`: 29 passed
    (25 pre-existing + 4 new from §3).
  - `tests/test_az03_native_stage2_followups.py`: 40 passed
    (unchanged file, run as a regression check on the
    neighbouring startup/parser code — it was not edited).
  - `tests/test_az03_native_runner.py` (2 selected tests):
    the new symmetry test plus the pre-existing both-bundle
    test
    `test_broker_session_native_artifacts_require_fixed_hash_bound_bytes`:
    2 passed.
  - 29 + 40 + 2 = 71. New tests in total: 5 (4 CLI + 1 runner).
- **Ruff (lint only):** `ruff check` on the three changed
  files — **all checks passed**. `ruff format` was not
  applied (the project does not enforce it, per the Stage 2
  report).
- **Manual CLI spot check (before the test run, not counted
  in the 71):** list/string/number startup files each gave
  exit 1 with the §2 procedure message and no handoff file.

## 7. Verdict: Stage 2 (f) limitation — CLOSED in code

The Stage 2 (f) limitation — "a non-dict startup *file*
given to the CLI still refuses with the generic loader
message" — is now closed at the code level: the CLI wires
`--observe-startup` through `parse_observe_startup()`, the
non-dict file refuses with the procedure-named message
(§2), and CLI tests lock that message in for list, string,
and number inputs (§3). The direct-API path was already
fixed in Stage 2 and is unchanged here.

What is NOT closed by this Linux stage, and must not be
over-claimed:

1. **Windows re-run on the changed closure:** the CLI wiring
   changes `scripts/migrate_az03_native.py`, so ROUND7
   evidence does not prove the new closure. Required before
   any release claim repeats earlier figures: the touched
   Python tests on Windows on the frozen source, a CLI run
   with a non-dict startup file on Windows asserting the §2
   message, and (with the reference provisioned) a full
   valid apply-observe CLI staging check — the stronger
   "valid attestation stages" claim in §3's scope note.
2. **Unchanged from ROUND7/Stage 2 (still open, not this
   stage's scope):** real same-broker Observe (2 complete
   trading days + rollover + accepted setup); operator MT5
   `committed_native`; real monitor/installer/Telegram
   evidence; trust ceremony (pin still EMPTY); signed final
   review; release certification still pending; Live stays
   disabled. O1 remains informational.
