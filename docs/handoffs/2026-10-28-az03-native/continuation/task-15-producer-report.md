# Task 15 — real Observe producer, genuine adapters, certificate + activation (continuation, 2026-10-28)

Scope: Core Task 15 ONLY. Prior stages (RED, S2, Task 13, S3, Task 14)
were not redone and not regressed; their counts are re-run at the end
of this report. No push, no PR, no merge, no Live, no AlgoTrading, no
EA install/attach, no MT5 stop, no trading-rights transfer, no real
Telegram send, no orders, no optimisation, no new financial research.
Fixed parameters unchanged (NAS100 AZ03, TP 2.25R, structural SL buffer
max(tick, 0.25 original ATR), price risk near/not over planned 100 USD
at entry quote, fees/swap/slippage separate, no numeric position cap,
regional one-fill/new-structure locks, BE only after a separate earlier
close >1R then sweep/rejection 6 contiguous candles body >=0.25
original ATR, manual orders explicit consent and SLTP only preserving
TP/volume).

## Plain statements (read first)

- **Live stays disabled.** The native Controller Tester-only guard
  (`EffectiveLive()` requires MQL_TESTER + `AZ03-Test/` root, and
  `InstallActivationEvidence()` production refuses
  `release_producer_unavailable`) was NOT removed or weakened.
- **No real Observe evidence was produced on this VM.** This Linux VM
  has no MT5, no broker, and no market data. Everything produced here
  is code plus explicitly labelled test fixtures. No test-fixture data
  is presented as Observe evidence anywhere in this stage, and the
  producer never synthesises trading days, rollovers, or accepted
  setups.
- **No certificate claiming readiness exists.** `certify()` returns
  `live_activation_allowed: true` only when every gate passes; on this
  VM the full gate set (real native suites, real Observe, real monitor
  run, real installer run, independent final review of real evidence)
  is not satisfiable, so no real release certifies here.

## Task 15 criteria and status

| Item | Status |
| --- | --- |
| Observe producer with interval/heartbeat/start-stop/restart/gap + binding evidence on every record | DONE (Python reference producer + format contract; native MT5 writer outstanding, see below) |
| Genuine clock adapter | DONE |
| Genuine calendar adapter | DONE |
| Genuine migration adapter (Task 14 `verify_native_commit`) | DONE |
| Genuine monitor adapter | DONE |
| Genuine final-review adapter | DONE |
| Adapters wired into `certify()` (not self-declarations) | DONE |
| `certify()` stays pure/read-only, never activates Live by itself | DONE |
| Separate explicit activation step, bound capability | DONE (Python-side check; it does not make the MT5 EA live) |
| Coverage rules encoded (2 complete days + rollover + accepted setup, same binding, gapped days excluded, no synthetic backfill) | DONE |
| Producer/adapter/activation tests incl. refusal cases | DONE (16 new tests) |
| No regression in prior scopes | DONE (counts below; 1 pre-existing PowerShell failure only) |
| Real Observe (2 days + rollover + accepted setup) | OUTSTANDING — Windows/MT5 lane only |
| Native MT5 writer emitting this exact format | OUTSTANDING — Windows/MT5 lane only |
| Guard relaxation for production Live | OUTSTANDING — must NOT happen until the Windows evidence path below is verified |
| Final independent review of this stage | OUTSTANDING |

## Producer design (`src/az03_native/observe.py`, `ObserveProducer`)

Evidence root `observe/`:

- `manifest.json` — schema `az03-observe-v1`, producer version
  `az03-observe-producer-v1`, binding (server/login/symbol/magic),
  build hash, config id/version, reference hash, migration identity
  (receipt SHA-256, commit sequence/generation from Task 14),
  heartbeat interval (60–3600 s), first server epoch.
  `manifest.commit.json` is `{"schema": 1, "sha256": <SHA-256 of
  manifest.json>}`.
- `records.jsonl` — one canonical JSON record per line, chained:
  `sha256` = SHA-256 of the canonical JSON of the record without the
  `sha256` field; `prev_sha256` = previous record's `sha256`
  (`"0" * 64` for the first record). Sequence must be contiguous
  from 1, server epochs must not move backwards, and the first record
  must be an initial `start`.
- Every record repeats the full binding evidence: binding, build
  hash, config id/version, reference hash, migration commit identity,
  and clock evidence (`clock_proof_id`, `clock_map_id`,
  `clock_expires_server`). Clock evidence is S3 clock proof, never
  machine UTC: a record whose clock has expired at its server epoch
  is refused by the producer and by the verifier.
- Kinds: `start` (`restarted` flag), `heartbeat`, `stop`, `gap`
  (`gap_from_server`, `gap_to_server`, `reason`),
  `rollover`, `accepted_setup` (`setup_id`).
- Interval/heartbeat: the producer appends heartbeats at the
  configured interval; the verifier's completeness rule allows at
  most `2 * interval + 60` s between coverage points in a day.
- Start-stop: sessions are delimited by `start`/`stop` records; the
  uncovered interval between a `stop` and the next `start` simply
  has no heartbeat coverage and cannot count toward a complete day.
- Restart handling: reopening a root whose last record is not
  `stop` appends a `gap` record from the last server epoch to the
  resume server epoch with reason `restart_unclosed` before the new
  `start` (`restarted: true`), so a restart gap is recorded as a gap
  and never silently filled. A clean restart (last record `stop`)
  appends only `start` with `restarted: true`.
- Refusals: the producer refuses to write evidence that fails
  binding, build/reference hash shape, config, migration identity,
  clock expiry, backwards server epoch, or chain verification on
  open. It never invents records for time it did not observe.

The Python producer is the reference implementation and the format
contract. A native MT5 writer must emit byte-identical records
(same schema, chaining, and per-record binding/clock/migration
evidence) before any of its output can pass these adapters. No MQL
file was added in this stage: adding unverified native code to the
frozen closure would have been worse than documenting the port as
outstanding Windows work.

## Genuine adapters (all in `src/az03_native/observe.py`, all read-only)

Each adapter re-reads real evidence and recomputes its checks. A bare
Boolean (`{"reviewed": true}`, `{"verified": true}`,
`{"committed": true}`, summary counts/flags) has none of the required
inputs and refuses.

- **Clock adapter** (`evaluate_clock`): input must carry raw S3
  `samples` and a `clock_map`; it recomputes proof via
  `validate_clock_against_map` (two independent sources, cached/slow/
  skew refusal, 600 s expiry, map agreement within 2 s). With a
  certification server epoch it additionally requires the proof to
  be unexpired at that epoch. Refuses: flag-only input, empty
  samples, cached sample, expired proof.
- **Calendar adapter** (`evaluate_calendar`): input must be a parsed
  calendar evidence object in `parse_calendar` shape; it recomputes
  week id from week start, the exact 7-day span, verified time inside
  the week, USD High event windows inside the week, event-count
  equality, and freshness (`now_utc` inside the week). Refuses:
  flag-only input, wrong week id, stale week, out-of-week windows.
- **Migration adapter** (`evaluate_migration`): calls Task 14
  `verify_native_commit` on the real native root + full migration
  artifact (journal-bound receipt, exact checkpoint, journal chain,
  fresh committed Observe snapshot, complete flat inventory). It
  never accepts a self-declared migration claim. Refuses: tampered
  artifact hash, missing root, flag-only input.
- **Monitor adapter** (`evaluate_monitor`): reads the real monitor
  root with the read-only telemetry readers (`read_snapshot`,
  `read_service_status`, `read_events`) and requires a valid,
  non-stale snapshot, a valid non-stale service status, and an
  error-free event tail, all under the bound binding. Last-good
  display data is never presented as fresh evidence. Refuses:
  stale snapshot (10 s rule), tampered service status, event errors.
- **Final-review adapter** (`evaluate_review`): requires reviewer
  identity, a valid non-future `YYYY-MM-DD` date, a non-empty scope,
  verdict exactly `approved`, a non-empty signature, and
  `source_hashes` exactly equal to the current source closure from
  the release manifest. Refuses: missing/unsigned/undated review,
  hash-mismatched review, bare `{"reviewed": true}`. Note the limit:
  this checks signature *presence*, not cryptographic verification
  against a reviewer key; that verification is outstanding operator
  work and is not claimed from this check.

## Certificate + activation semantics (`src/az03_native/certificate.py`)

- `certify(manifest, results, observation, *, now=None)` is
  unchanged in arity for existing callers (the CLI passes three
  positional arguments). `observation` may be `{}` (pending, as
  before), a non-`az03-observe-v1` non-empty value (failed, as
  before — all old summary-flag tests still pass), or a Task 15
  bundle: `observe_root`, `expected` identity, `clock`, `calendar`,
  `migration`, `monitor`, `review`, plus optional `now_server` /
  `now_utc`.
- Bundle gate mapping: `observation` ← Observe coverage;
  `current_time_calendar` ← clock AND calendar adapters;
  `migration_audit` ← migration adapter;
  `monitor_native_integration` ← monitor adapter;
  `final_review` ← review adapter. A missing/refused adapter input
  fails its gate; it never silently stays pending once a bundle is
  claimed.
- `certify()` is pure/read-only: it writes nothing, mutates no
  input (tested), never changes account/config/EA mode, and never
  activates Live by itself.
- `live_activation_allowed` changed from hardcoded `False` to
  `status == "passed"`. That is still fail-closed: it is true only
  when *every* gate passes, including all Task 15 adapters, native
  suites, parity, browser, isolation, and reference. All pre-existing
  tests asserting `False` for pending/failed certificates still pass.
- **Separate activation** (`observe.request_activation`): pure
  check, never mutates inputs, never touches MT5. It allows only
  when certification is `passed` with `live_activation_allowed`
  true, the capability names the exact operator action
  `activate_live` with `operator_confirmed is True`, and binding,
  build hash, config id/version, reference hash, positive
  generation, and unexpired expiry all match the certified identity.
  Any mismatch refuses. Passing this check is necessary but NOT
  sufficient for Live in MT5: the native Controller guard still
  refuses production Live, and that guard may only be relaxed after
  the Windows verification listed under "What remains outstanding".

## Coverage rules as encoded (`evaluate_observe`)

A server-epoch day `[d*86400, (d+1)*86400)` counts only when
start/heartbeat/stop coverage points inside the day start within
1800 s of the day start, end within 1800 s of the day end, have no
internal gap larger than `2 * heartbeat_interval + 60` s, and are
not overlapped by any `gap` record. Release certification requires
at least 2 such complete days, at least 1 `rollover` record, and at
least 1 `accepted_setup` record whose server epoch lies inside a
complete day, all under one binding/build/config/reference/
migration identity. Odd days, restart gaps, sparse days, and
synthetic data do not count; a window without an accepted setup must
be extended, never backfilled. The verifier enforces this from
producer records (dates, rollover markers, accepted-setup markers,
gap records), not from operator assertions.

## Exact test commands and counts

Test prefix (all runs):

```text
cd /home/hatch/workspace/az03/d769dc3
PYTHONPATH=src:tests:scripts /home/hatch/workspace/az03/.venv/bin/python -m pytest -q <files>
```

Before (baseline, before this stage's changes):

- Task 15 files (certificate, compare, telemetry, monitor
  service, monitor web): **92 passed**.
- Prior scopes (RED + S2 + Task 13 + S3 + Task 14 file set below):
  **148 passed, 11 skipped, 1 failed** — the failure is
  pre-existing: `test_execution_tester_requires_explicit_capability_before_launch`
  fails with `FileNotFoundError: powershell` (no PowerShell on this
  VM). Not a regression.

After (this stage):

- New Task 15 file `tests/test_az03_native_observe.py`:
  **16 passed** (producer complete/gap/restart/tamper, clock,
  calendar, migration, monitor, review, activation, certificate
  wiring ×3).
- Certificate file alone: **61 passed** (unchanged from the
  historical 61; certificate + observe combined: **77 passed**).
- Full Task 15 scope (certificate, observe, compare, telemetry,
  monitor service, monitor web, monitor install, installer):
  **112 passed, 7 skipped**.
- Prior scopes re-run, same file set as baseline:
  **148 passed, 11 skipped, 1 failed** (the same pre-existing
  PowerShell failure; no new failure, no changed pass count).
  Files: `test_az03_native_control_pack.py`,
  `test_az03_native_migration.py`,
  `test_az03_native_migration_strict.py`,
  `test_az03_native_migration_receipt.py`,
  `test_az03_native_legacy_ownership.py`,
  `test_az03_native_send_exclusion.py`,
  `test_az03_native_installer.py`,
  `test_az03_native_service_s2.py`,
  `test_az03_native_service_s3.py`,
  `test_az03_native_strategy.py`,
  `test_az03_native_execution.py`,
  `test_az03_native_controller.py`,
  `test_az03_native_migration_native.py`.
- Scoped Ruff on changed Python files:
  `/home/hatch/workspace/az03/.venv/bin/python -m ruff check
  src/az03_native/observe.py src/az03_native/certificate.py
  tests/test_az03_native_observe.py` → **All checks passed**.

Incident during testing (not a code finding): repeated pytest runs
filled the 512 MiB `/tmp` tmpfs with pytest temp directories, which
made a mid-session run fail with `No space left on device`. The
cause was confirmed (disk-full, not test logic), the pytest temp
directories under `/tmp/pytest-of-root` were removed, and all counts
above were re-verified after cleanup. No user files were touched.

## Files changed (working tree only, no push)

- NEW `src/az03_native/observe.py` — producer, chain verifier,
  coverage evaluator, five genuine adapters, activation check.
- EDITED `src/az03_native/certificate.py` — Task 15 bundle wiring
  into `certify()`; `live_activation_allowed` now `status ==
  "passed"` instead of hardcoded `False`; docstring updated. No
  other certificate behaviour changed (all old tests pass).
- NEW `tests/test_az03_native_observe.py` — 16 tests, all fixtures
  explicitly labelled test fixtures.
- NEW this report
  `docs/handoffs/2026-10-28-az03-native/continuation/task-15-producer-report.md`
  (the old `task-15-final-review.md` was not overwritten).

No other source, test, MQL, or documentation file was changed.
No frozen-contract hash changed (old/new: none — no frozen contract
was edited, and `Execution.mqh` guards were not touched). No
migration, journal, halt, or ledger file was created, deleted, or
modified by this stage.

## Test still failing, with reason and owner

- `tests/test_az03_native_execution.py::test_execution_tester_requires_explicit_capability_before_launch`
  — pre-existing, environment-owned: it shells out to `powershell`,
  which does not exist on this Linux VM. Owner: Windows lane
  (re-run there; it must not be "fixed" by weakening the test on
  Linux). It is not a Task 15 regression: identical before/after.

## What remains outstanding (in order)

1. Native MT5 writer emitting the exact `az03-observe-v1` format
   (manifest + chained records + per-record S3 clock proof +
   Task 14 migration identity), implemented and compiled in the
   Windows/MT5 lane. Until then, no real Observe records exist.
2. Real Observe on the same broker/binding: at least 2 complete
   server trading days + 1 rollover + 1 accepted setup, with no
   restart gap breaking a day's completeness; extend the window if
   no accepted setup occurs. Odd days, restart gaps, and synthetic
   data do not count.
3. Real monitor run (actual desktop/mobile browser integration
   against the live monitor service) and real PowerShell installer
   run, in the Windows lane.
4. Real Telegram send only with separate explicit permission
   (mock only in this stage).
5. Native suites on Windows (execution 197, management 403,
   services 264, migration 28 = 27 native + 1 bootstrap, controller
   and others on current hashes) plus full pytest on the final
   frozen source.
6. Proof that the producer/adapter evidence path is the replacement
   for the Tester-only guard — i.e. native producer records passing
   these adapters from a real MT5 lane, with the S3 clock/calendar
   evidence produced inside the EA/service — before the Controller
   guard may be relaxed. Until that proof exists, keep the guard
   and keep Live disabled. Missing evidence ⇒ Observe, always.
7. Final independent review of this stage (including the noted
   limit that review-signature *presence* is checked, not
   cryptographic signature verification) and of the eventual real
   Observe evidence set.
8. Open prior item O1 (Task 13 native suite must run on current
   hashes, not Task 13-report hashes) is NOT closed by this stage
   and is not silently changed here.

---

# Fix round — Task 15 review findings B1, B2, I1, I2, I3, M1–M6 (2026-10-28 evening)

Scope: Task 15 files ONLY, in the working tree `~/workspace/az03/d769dc3/`
only. No file outside the Task 15 scope was edited. No push, no PR, no
merge, no Live, no EA install/attach, no MT5 stop, no real Telegram send,
no orders, no guard weakened, no halt/ledger deleted, no fixed parameter
changed. `docs/handoffs/2026-10-28-az03-native/continuation/task-15-final-review.md`
was NOT overwritten. No test fixture in this round is real Observe
evidence, and none is presented as such. Live stays disabled.

## Per-finding disposition

- **B1 — FIXED (producer + verifier session state machine).**
  `src/az03_native/observe.py`: `_verify_chain` now tracks
  closed/open/gap_pending states — heartbeat/rollover/accepted_setup/
  stop/gap refused while closed (so a second stop and any post-stop
  coverage are refused), a non-first start must carry
  `restarted: true` and follow a stop or a gap, a chain ending in a gap
  is refused, and a gap may not follow another gap. `ObserveProducer`
  mirrors the machine: `start()` after the first record is refused
  ("must use resume()"), `resume()` (gap + restarted start, or bare
  restarted start after a stop) is the only reopening transition, and
  `open()` derives the session state from the last record. One
  correction made during this round, with reason: a gap does NOT close
  the session — a mid-session operator gap may be followed by
  continuing heartbeats (the pre-existing gapped-day test relies on
  this, and the overlapped day still cannot count as complete), while
  a restart gap may be followed by a resumed start. An earlier strict
  version broke that pre-existing test and was corrected to this
  reading before any count was claimed. The reviewer probe shape
  (stop at +900 s, then two days of heartbeats + rollover + accepted
  setup + final stop) is now refused at the first post-stop heartbeat.
  New tests: `test_session_closed_producer_refusals`,
  `test_session_closed_chain_cannot_count`.
- **B2 — FIXED (expiry checks no longer bypassable by omitting
  `now_server`).** `src/az03_native/certificate.py` (`certify()`):
  a bundle whose `now_server` is absent or non-integer now fails the
  `current_time_calendar` gate outright instead of calling
  `evaluate_clock` without a time. `src/az03_native/observe.py`
  (`request_activation()`): an absent or non-integer `now_server`
  now refuses (reason names `now_server`) instead of skipping the
  expiry check; the reviewer probe case (capability
  `expires_server=100`, no `now_server`) now refuses. No existing
  test relied on omitting `now_server` in a bundle or in a passing
  activation case, so no existing fixture was changed for B2; the
  existing bundle fixture already supplies `now_server=1728000010`.
  `live_activation_allowed` is untouched and remains exactly
  `status == "passed"` (`certificate.py:783`). New test:
  `test_clock_gate_and_activation_require_now_server`. Backward
  compatibility preserved: `{}` still yields pending, and a non-empty
  non-`az03-observe-v1` observation still yields failed (both
  exercised by the pre-existing certificate tests, all passing).
- **I1 — FIXED in part (expiry-window bound) + DOCUMENTED limit
  (proof-id strings).** `src/az03_native/observe.py`
  (`_check_clock`, used by both producer and verifier): a record
  clock proof must now expire no later than 600 s after its server
  epoch, matching the S3 proof window (`validate_clock` issues proofs
  expiring 600 s after observation). A forged proof id with an expiry
  years in the future is therefore refused. Full binding of every
  record's `clock_proof_id`/`clock_map_id` to the certification-time
  adapter proof was NOT implemented, because it is genuinely
  impossible from the available inputs: the adapter proof is a single
  proof for the certification moment, while legitimate records span
  multiple days and each carry their own short-lived proof (the
  existing fixtures use per-record ids such as `clock-<epoch>`), so
  requiring equality would refuse legitimate multi-day evidence.
  This is now stated explicitly in the module docstring of
  `observe.py`: record clock id strings are unverified references,
  only the expiry window is bound here, and the MT5 writer must emit
  per-record proofs validated by the same S3 check; a forged proof id
  with a conforming expiry window is not detected by this module
  alone. New test: `test_record_clock_expiry_window_bound` (asserts
  the window bound in producer and verifier; it does not claim id
  authentication).
- **I2 — FIXED.** `src/az03_native/observe.py`
  (`evaluate_calendar`): the week start must now be a Monday
  (`weekday() == 0`) at 00:00 UTC (`from_utc % 86400 == 0`); a
  self-consistent Thursday week id no longer passes. Impact:
  `parse_calendar`'s actual output shape was checked first — its
  events carry NO `impact` field (`{id, currency, from_utc,
  until_utc}` only); it filters to USD High rows at parse time and
  assigns ids `ff-usd-high-<event_utc>-<row index>`. No impact field
  was invented. Instead the adapter now enforces exactly that shape
  (no extra fields), requires the `ff-usd-high-` id prefix, and
  requires each window to equal exactly that event's +/-120 s window
  clamped to the week — so a crafted USD Medium/Low window cannot
  pass as a parsed USD High event. (The row-index suffix is the index
  in the raw feed rows, not the filtered list position, so it is not
  compared against the event list position.) New test:
  `test_calendar_monday_midnight_and_usd_high_shape`.
- **I3 — DOCUMENTED (diff-level scope proof still outstanding).**
  Changed-file scope for this round was established WITHOUT git:
  this snapshot is not a git repository (no `.git` under
  `~/workspace/az03/d769dc3/`), so `git diff` is impossible here.
  Scope was established by (a) the file list below — only the three
  Task 15 files were written by this round (mtimes 2026-10-28
  15:10–15:13 UTC for `certificate.py`, `observe.py`, and
  `test_az03_native_observe.py`, versus the review snapshot's
  14:53–14:55); (b) grep of `mt5/Include/AZ03/Controller.mqh`
  confirming `InstallActivationEvidence` still production-refuses
  `release_producer_unavailable` (line 377) and the Tester-only
  `EffectiveLive` guard is untouched; (c) grep of
  `mt5/Include/AZ03/Execution.mqh` showing no Live-activation change
  (only `AZLiveClockReady` clock-readiness calls, unrelated to
  activation). Plainly: diff-level proof against the d769dc3 branch
  checkout is STILL OUTSTANDING for the parent, and "Execution.mqh
  untouched" is NOT claimed at diff level — only that inspection of
  its current content found no Live-activation change and this round
  did not write it.
- **M1 — DOCUMENTED, code unchanged (reason).** Equal server epochs
  remain allowed because rollover/accepted_setup are co-timed
  annotations at a coverage epoch: the pre-existing complete fixture
  appends a rollover at the same epoch as a heartbeat. Refusing equal
  epochs would break legitimate evidence; monotonicity stays
  non-decreasing, and the session machine (B1) now governs validity.
- **M2 — FIXED (gap anchoring).** `_verify_chain` now requires a
  gap's `gap_from_server` to equal the previous record's server
  epoch, and `ObserveProducer.record_gap` enforces the same against
  its last record. The pre-existing anchored operator gap and resume
  gap still pass. Covered by
  `test_gap_anchor_and_manifest_strictness`.
- **M3 — FIXED (manifest strictness).** `_verify_chain` now requires
  the manifest field set to equal exactly the ten producer fields
  (records already had a strict allowed-field set); an extra manifest
  key refuses even with a recomputed commit marker. Covered by
  `test_gap_anchor_and_manifest_strictness`.
- **M4 — DOCUMENTED, code unchanged (spec clarified).** The rollover
  is deliberately NOT required to lie inside a complete day: it marks
  a server-day boundary event and may sit on the boundary. This is
  now stated explicitly in the `observe.py` module docstring; only
  the accepted setup must lie inside a complete day, as before.
- **M5 — DOCUMENTED, code unchanged (reason).**
  `evaluate_review(expected_files=None)` means no source closure is
  available to compare against; it is NOT a verification of the
  hashes. This is now stated in the `evaluate_review` docstring, and
  a certificate with a failed sources gate fails overall regardless,
  so the None path cannot pass a certificate on its own.
- **M6 — FIXED (binding copy).** `certify()` now stores
  `copy.deepcopy(expected)` under
  `bindings["observation"]["expected"]` instead of the caller's
  reference, so later caller mutation cannot rewrite certified
  bindings. Covered by
  `test_certificate_observation_expected_is_copied` (which restores
  the test module's shared `BINDING` dict after mutating it, so later
  tests are unaffected).

## Files changed (this round only)

- `src/az03_native/observe.py` — B1 state machine (verifier +
  producer), B2 activation `now_server` requirement, I1 600 s expiry
  window bound + docstring limit, I2 calendar Monday/midnight +
  USD-High shape checks, M2 gap anchoring, M4/M5 docstring
  clarifications, kind-specific extra-field strictness.
- `src/az03_native/certificate.py` — B2 bundle `now_server`
  requirement, M6 deepcopy of observation expected. Line 783:
  `live_activation_allowed` still exactly `status == "passed"`.
- `tests/test_az03_native_observe.py` — 7 new tests (23 total in
  this file, up from 16), plus `DAY_SECONDS` import.
- `docs/handoffs/2026-10-28-az03-native/continuation/task-15-producer-report.md`
  — this appended section only.
- No other file was edited. In particular `Controller.mqh` and
  `Execution.mqh` were not written by this round, and the reviewer
  report `task-15-final-review.md` was not overwritten.

## Verification actually run (exact counts observed here)

- Observe + certificate:
  `PYTHONPATH=src:tests:scripts ~/workspace/az03/.venv/bin/python -m
  pytest -q tests/test_az03_native_observe.py
  tests/test_az03_native_certificate.py` → **84 passed**.
  (77 before this round's new tests + 7 new tests.)
- Full Task 15 scope (observe, certificate, compare, telemetry,
  monitor service, monitor web, monitor install, installer) →
  **119 passed, 7 skipped**.
- Prior scopes (control_pack, migration, migration_strict,
  migration_receipt, legacy_ownership, send_exclusion, installer,
  service_s2, service_s3, strategy, execution, controller,
  migration_native) → **148 passed, 4 skipped, 1 failed**.
- Combined Task 15 + prior scopes → **267 passed, 11 skipped,
  1 failed**.
- The single failure is the known pre-existing environment failure
  `tests/test_az03_native_execution.py::test_execution_tester_requires_explicit_capability_before_launch`
  (`FileNotFoundError: powershell` — this Linux VM has no
  PowerShell). It is environment-owned, identical before/after, and
  is NOT a regression from this round. No NEW failure appeared.
- Scoped Ruff on every Python file changed:
  `ruff check src/az03_native/observe.py
  src/az03_native/certificate.py tests/test_az03_native_observe.py`
  → **all checks passed** (two E501 long lines found during the
  round were fixed in the test file before claiming this).
- Note: one run during this round failed with `/tmp` full (512 MiB
  tmpfs). Only `/tmp/pytest-of-root` temp dirs were removed, no user
  files were touched, and the run was repeated to the counts above.
- NOT runnable on this VM and NOT claimed: native MQL suites,
  PowerShell installer run, real MT5 Observe, real monitor-browser
  integration, real Telegram send.

## What remains outstanding (unchanged, plus two items from this round)

1. Native MT5 writer emitting the exact `az03-observe-v1` format,
   including per-record S3 clock proofs validated by the same S3
   check (the I1 documented limit: forged proof ids with conforming
   expiry windows are not detected by this module alone).
2. Real Observe on the same broker/binding: at least 2 complete
   server trading days + 1 rollover + 1 accepted setup.
3. Real monitor run, real PowerShell installer run, real Telegram
   send only with separate explicit permission, native suites on
   Windows, full pytest on the final frozen source.
4. Proof that the producer/adapter evidence path replaces the
   Tester-only guard before that guard may be relaxed; Live stays
   disabled until then.
5. Diff-level scope proof against the d769dc3 branch checkout (I3
   above) — the parent must verify this round's three-file scope
   against the branch, since this snapshot has no `.git`.
6. Final independent re-review of this fixed stage, including the
   B1 gap-continuation reading (mid-session gap followed by
   continuing heartbeats) and the I1 documentation-only portion.

---

# Documentation-only fix round — Task 15 re-review findings IMPORTANT-1, MINOR-1–MINOR-4 (2026-10-28)

Scope: documentation only. No functional code change, no test change,
no parameter change, no guard weakened, no push, no PR, no merge, no
Live, no EA install/attach, no MT5 stop, no real Telegram send, no
orders, no halt/ledger deletion. Files edited in this round only:
docstrings/comments in `src/az03_native/observe.py`, and this appended
section of this report. `certificate.py`, test files, `Controller.mqh`,
`Execution.mqh`, and every other file were not touched.
`docs/handoffs/2026-10-28-az03-native/continuation/task-15-final-review.md`
was NOT overwritten. No test fixture in this round is real Observe
evidence, and none is presented as such. Live stays disabled. The
re-review itself left no blocking findings; the items below correct
wording only, and no `evaluate_calendar`, `evaluate_clock`,
`ObserveProducer.open()`, or `ObserveProducer.resume()` behaviour was
changed to implement any future hardening noted here.

## IMPORTANT-1 — I2 report overclaim on minted calendar ids (corrected)

Old wording (in substance, in the fix-round section above under I2,
and in the `evaluate_calendar` docstring): "a crafted USD Medium/Low
window cannot pass as a parsed USD High event."

New wording: "a crafted USD Medium/Low window cannot pass as a parsed
USD High event *without minting a conforming id*."

Minted-id probe result: a hand-crafted event minting a
`ff-usd-high-<medium-event-utc>-<any digits>` id with the matching
±120 s window PASSES `evaluate_calendar`. That is because the parsed
shape (`{id, currency, from_utc, until_utc}`, no impact field,
verified from `parse_calendar` in
`src/az03_native/service_contracts.py:245`) carries no impact to
re-derive from, and the id suffix is unchecked (only prefix + event
epoch checked). The `evaluate_calendar` docstring has been corrected
to this same precise wording.

This id-minting is operator forgery outside the adapter trust
boundary, not a certification bypass within it, and shape enforcement
itself is met: a non-conforming shape, an extra field, a wrong prefix,
a wrong currency, or a window that is not exactly that event's ±120 s
window clamped to the week still refuses.

Future hardening, recorded here and NOT implemented in this round
(documentation only): have `evaluate_calendar` take the raw feed body
and call `parse_calendar` internally instead of trusting pre-parsed
input.

## MINOR-4 — Reporting note (calendar id suffix; skip counts)

Calendar id suffix, recorded alongside IMPORTANT-1: the calendar id
suffix is unchecked. That is harmless, since the window is derived
from the event epoch in the id (the prefix + event epoch are checked,
and the window must equal exactly that event's ±120 s window clamped
to the week).

Skip-count explanation, as established by the re-reviewer: the
prior-scope 11 skips per-run is correct. The fix round's "4 skipped"
for prior scopes was prior skips net of the 7 installer skips counted
in both scopes. The deduplicated union is 267 passed / 11 skipped /
1 failed. No test was dropped, and passed counts are identical at
148 for prior scopes.

## MINOR-2 — Module docstring overstatement on clean restart (corrected)

Old wording (module docstring, restart handling): "A clean restart
(last record `stop`) appends only `start` with `restarted: true`;
the uncovered interval between `stop` and `start` simply has no
heartbeat coverage and cannot count toward a complete day."

New wording (module docstring, same paragraph): "A clean restart
(last record `stop`) appends only `start` with `restarted: true`;
the uncovered interval between `stop` and `start` simply has no
heartbeat coverage. That uncovered interval does not by itself
disqualify the day: intervals within the encoded tolerance may still
let the day count; longer intervals fail the edge/max-gap checks
(see `_complete_days`: a gap between coverage points up to
`2 * heartbeat_interval + 60` s is tolerated, the same tolerance as a
missed heartbeat, so e.g. a 900 s midday stop-to-resume gap still lets
that day count)."

Empirical basis: a 900 s midday stop→resume gap still lets that day
count, because `_complete_days` tolerates gaps up to
`2 * interval + 60` s (1860 s). This is consistent with the encoded
rule, not a bypass.

## MINOR-3 — Standalone `evaluate_clock(now_server=None)` still skips expiry (docstring warning added)

Old wording (`evaluate_clock` docstring): only "When `now_server` is
given, the proof must still be unexpired at that server epoch" — with
no statement of what `None` means.

New wording (added warning in the `evaluate_clock` docstring, behaviour
unchanged): "WARNING: callers MUST pass an integer `now_server`
explicitly. `now_server=None` means no expiry check is performed by
this function itself; only the two gated call sites — `certify()` and
`request_activation()` — enforce `now_server`. A standalone
`evaluate_clock(now_server=None)` call therefore still skips expiry,
by design of this function's signature, and must not be relied on as
an expiry gate on its own."

For the avoidance of doubt: only the two gated call sites
(`certify()` and `request_activation()`) enforce `now_server`;
`evaluate_clock` itself (`observe.py:497`) with `now_server=None`
performs no expiry check. No `evaluate_clock` behaviour was changed.

## MINOR-1 — Gap-ended producer dead-end (documentation alternative, NOT a code change)

Documented explicitly in the `observe.py` module docstring and here:
`_verify_chain` refuses chains ending in a gap, so
`ObserveProducer.open()` (`observe.py:798`) and `resume()` (`:950`)
both raise on a gap-ended root — the `gap_pending` branch in `open()`
is unreachable — even though the verifier accepts gap→heartbeat and
gap→start as intermediate transitions. Within one live producer
instance gap→heartbeat works; after any restart it dead-ends.

Consequence stated in the docstring: a gap-ended root must be
continued in the same producer session (or, equivalently, the load
path does not yet tolerate a trailing gap as intermediate state).

Suggested future fix, recorded as outstanding work and NOT
implemented in this round: give `open()` a load path tolerating a
trailing gap as intermediate state, distinct from final-chain
validation (which must still refuse a chain ending in a gap). No
`open()`/`resume()` code was changed.

## Files changed (this documentation-only round only)

- `src/az03_native/observe.py` — docstrings/comments only: module
  docstring (MINOR-2 clean-restart qualification; MINOR-1 gap-ended
  load limitation), `evaluate_calendar` docstring (IMPORTANT-1
  minted-id correction), `evaluate_clock` docstring (MINOR-3
  `now_server` warning). No logic, default, or constant changed.
- `docs/handoffs/2026-10-28-az03-native/continuation/task-15-producer-report.md`
  — this appended section only.

## Verification for this round (actually run)

- Observe + certificate:
  `PYTHONPATH=src:tests:scripts ~/workspace/az03/.venv/bin/python -m
  pytest -q tests/test_az03_native_observe.py
  tests/test_az03_native_certificate.py` → **84 passed**, unchanged
  from the re-review count.
- Scoped Ruff: `ruff check src/az03_native/observe.py` →
  **All checks passed**.
- Native suites are not runnable on this Linux VM (no PowerShell/MT5)
  and are not claimed. No real Observe evidence was produced on this
  VM.
