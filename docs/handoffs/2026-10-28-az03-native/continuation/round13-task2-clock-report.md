# AZ03 Task 2 — Operating clock (subplan Tasks A, B, C, E) — implementer report

- Repo: `nad1011/indicators`, branch `feature/az03-native-mql5`, base `eac8318d39cae8e48db615b713a469f94d6caa31`.
- Local tree: `~/workspace/az03/eac8318/` (no `.git` metadata; no push made, none authorised by this task).
- Status: **implementation complete in code on Linux; native Windows evidence still pending; production stays in Observe.**
- Approvals relied upon (user, in chat, 2026-10-30, recorded here as required): clock
  option 2 / subplan approved for execution, including same-offset refresh WITH exposure
  and strict gap recovery — this supersedes the subplan header “not approved for execution”
  and the design note “no clock code step currently authorized”. Risk budget for this plan:
  USD 100000 × 1% = USD 1000 per order (not 1% of equity; fees/swap/slippage separate).
  Other fixed parameters unchanged (TP 2.25R, structural SL, sweep/rejection BE, regional
  locks, multiple positions, daily 3%, floor 90000, buffer 200, aggregate risk/margin).
- Task D (Telegram delivery) was already done at `1fc2e3f` and was NOT reimplemented.
- No Live, no AlgoTrading, no production EA install/attach, no MT5 migration commit, no
  cutover, no real Telegram send, no evaluation test trades, no halt/ledger deletion, no
  history reset, no guard weakened, no synthetic Observe evidence, no fabricated
  receipt/key/reviewer identity, no private data written.

## What was implemented, per subplan task

### Task A — contracts / codecs

- `mt5/Include/AZ03/Types.mqh`: operating structs in design field order
  (`AZClockLeasePolicy`, `AZClockLease`, `AZClockCoverage`, `AZClockProofHead`,
  `AZClockLineage`, `AZOperatingClockCheckpoint`, `AZClockProcessMarker`,
  `AZClockChallenge`, `AZClockRecoveryProposal`, quote/http/lease/step/coalesce/transition
  proof structs, `AZClockProofRecord`). `AZClockProofRecord` stores the payload as hex text
  (`payload_hex`), because `BinaryIO` has no unchecked byte primitive and the wrapper
  discipline already stores payload bytes as hex; the digest covers that hex text. This
  keeps `save_closure` parsing the whole file. `AZServiceSnapshot` gained the v2 fields
  (service/consumer/challenge, produced/pair uptimes, lease, coverage, proof head) after
  all v1 fields; `AZReadiness` gained in-memory-only `operating_clock` /
  `operating_present` (no journal/state codec impact). No new struct is referenced by
  `AZState`, so the generated `AZState` codec and its byte inventory are unchanged.
- `mt5/Include/AZ03/OperatingClock.mqh` (created): codecs, digests, trailer, runtime,
  lease validation, coverage append, effective view, bar readiness, proof store/replay,
  recovery, runtime-taking `AZServiceClock` overload, policy-authorisation helper.
- `mt5/Include/AZ03/ServiceInputs.mqh`: `AZServiceCodeV2`, `AZServiceDigestV2`,
  `AZServiceDigestAny` (v2 when operating fields present, else v1), v2 publication,
  committed process/challenge publish/read, `LoadOperating` (v2 first; only a
  wrapper-format mismatch falls back to v1 — checksum/partial/field failures are returned,
  never masked). Historical v1 `Load` and `AZServiceClock` behaviour preserved.
- `src/az03_native/service_contracts.py`: operating section — constants (600/300/3000,
  2000 ms disagreement, candidates `{7200, 10800}`, batch 256, record 64 KiB, 512 rows),
  canonical encoders/decoders, `validate_lease`, `validate_lease_structural`,
  `ClockRuntime`, service-v2 encode/decode, I2 proof record/batch/head codecs,
  `replay_proof_head`, `coverage_append`, `clock_map_append`, `operating_view`,
  `find_uncovered`/`bar_ready`, `recovery_stage`/`recovery_confirm`,
  `service_clock_operating`, and (this finishing step) `certify_operating_coverage`.
- `src/az03_native/state_codec.py`: trailer functions only (`encode_state_trailer`,
  `encode_state_with_trailer`, `decode_state_with_trailer`); the generated
  `state_codec_source` is untouched. Trailer: magic `AZ03-OPERATING-TRAILER-V1` + int32
  body length + BinaryIO body (`az03-state-operating-trailer-v1`, version 1, checkpoint
  hex, checkpoint SHA256, `COMMITTED`). No magic → legacy-only, capability absent.
  Magic present but invalid → `ValueError`, never silently legacy.
- `src/az03_native/control_pack.py`: actions `clock_lease_policy` and `clock_recovery`;
  a file cannot confirm itself for either (recovery's nested policy must be `confirmed:
  false`); 64-hex build/reference checks; `require_clock_extension_or_recovery` raises
  `clock_recovery_required` for bare `clock_extension` with operating history.
- Old `AZClockMap` bytes stay identical; historical `AZClockMap` codec and migration
  projection encoding unchanged; legacy payload exact-EOF checks not weakened
  (Journal `Load` splits the trailer before the `AZStateCodeAZState` + `End` check).

### Task B — native acquisition + durable lease validation

- `mt5/Include/AZ03/Services/ClockEvidence.mqh`: `AZClockLeaseAcquire` — two distinct
  sources, statuses 200/204, cache refusal, ≤3000 ms durations, ≤2000 ms midpoint skew,
  observed UTC within 2 s of each reference, mapped broker time within 2 s via `AZMapTime`,
  bracketing before/after bound quotes, exactly one fitting candidate offset equal to the
  policy offset, 600 s spans. Acquisition validates structure only; live use requires a
  confirmed policy via `AZClockLeaseValidate`. The caller normalises `observed_utc` as
  the minimum reference UTC (it must sit within 2 s of each reference).
- `mt5/Include/AZ03/OperatingClock.mqh`: `CAZClockRuntime.Init/Accept/Now` exactly per
  design (production uptime `GetTickCount64()`; tests inject via `SetUptimeForTest`);
  `Now` re-checks the observed marker, monotonic direction, 3000 ms check freshness,
  3000 ms frame age, 600000 ms pair age, half-open lease expiry, quote agreement/staleness.
  No caller-supplied `now_utc` is accepted anywhere. `IAZClockProofStore` with exact
  design signatures; `CAZMemoryProofStore` and `CAZFileProofStore` (`clock-proof/` under
  the bound Common Files home). `AZClockProofReplay` walks immutable batch links back to
  the accepted prefix, validates records ascending, reconstructs step/coalesce coverage,
  refuses missing/corrupt/skipped batches. `AZClockCoverageAppend` is structural;
  observed continuity is proven by replay, not by append.
- `mt5/Include/AZ03/Journal.mqh`: staged trailer for the next commit only; `Load`
  splits and validates the trailer; `Commit` appends a staged trailer after legacy state
  bytes (record digest covers the whole payload).
- `mt5/Include/AZ03/Panel.mqh`: `clock_lease_policy` / `clock_recovery` actions, fields,
  previews, file decoding. `mt5/Include/AZ03/Controller.mqh` (CRLF preserved): operating
  members, Init trailer/runtime/challenge, policy/recovery/extension-refusal branches,
  tail adoption, `ConfigureRuntime` view propagation, `RefreshReadiness` dispatch,
  Event/Drive/Timer operating dispatch. Policy authorisation requires the same
  Observe/full-flat/resolved guard as `clock_extension`; same-offset re-authorisation
  through Panel is refused (`clock_lease_policy_no_change`) because same-offset refresh
  uses the runtime path, never Panel. Bare `clock_extension` with operating history
  refuses `clock_recovery_required` before any other check.
- `mt5/Include/AZ03/Services/Loop.mqh`: v2 publication dispatch, process-marker
  publication on `Configure`, `AZServiceOperatingFrame` builder. Delivery-mode behaviour
  preserved (`AZDeliveryMode`, default `AZ_DELIVERY_DISABLED`). **Owed, stated plainly:**
  the full operating acquisition Step inside the loop's frozen Step cycle (pair →
  lease → proof flush → v2 frame) is NOT wired in; the library pieces are delivered and
  the Step integration, including policy provisioning for the service, belongs to the
  Windows/operator lane.
- Design deviations documented in code (not hidden): the design's 5-argument
  `AZClockRecoveryStage` cannot carry the old operating checkpoint (it lives in the
  trailer, not in `AZState`), so the exact-signature form is a thin wrapper that fails
  closed with `clock_recovery_checkpoint_required` when operating history exists, and
  `AZClockRecoveryStageWithCheckpoint` is the explicit-checkpoint overload. `Now` uses
  an explicit `ObserveMarker` step (production reads `clock-process.bin` and observes it).

### Task C — effective mapping, feed, evidence consumers

- Explicit effective-view propagation; historical configuration bytes and migration
  projection immutable; no fallback to machine time or service TTL alone:
  - Feed (`Feed.mqh`, CRLF): `SetOperatingView`; `Closed`, `H1AvailableThrough`, Poll
    tick/checkpoint mapping use the effective map when set; `Restore` retained-bar
    validation and checkpoint id/version checks stay on the historical map.
  - Strategy (`Strategy.mqh`): `SetOperatingView`; `Advance` uses the effective map for
    new-H1 validation, `liquidity.Step` and `AZOpeningStep` (Liquidity takes its map as a
    parameter, so no Liquidity change was needed). `Init`/`Restore` keep validating
    retained bars against the historical checkpoint map.
  - Readiness (`Readiness.mqh`): `AZPrepareReadinessOperating` attaches the effective
    map and sets `operating_present`; configuration comparisons never use the view.
    Note: `AZLiveClockReady` in this tree performs no map call (live acquisition
    identity/expiry only), so there was no snapshot mapping in it to change.
  - Risk (1 site), Execution (8 sites), Management (2 sites), ManualBE (1 site): only
    the `AZMapTime` call arguments changed to a local effective map via
    `AZReadinessClock(...)`; no other logic changed. Verified by grep: no remaining
    `AZMapTime` calls using `m_ready.clock` / `readiness.clock` / `ready.clock` in
    those four files.
  - Observe (`Observe.mqh`) and BrokerSessionsDriver (`BrokerSessionsDriver.mqh`, CRLF):
    runtime pointer, lineages, checkpoint setters; `Gate` uses the runtime-taking
    `AZServiceClock` overload plus effective-view mapping when the service snapshot
    carries operating fields, keeps the historical path byte-for-byte otherwise, and
    refuses fail-closed (never falls back to historical) when operating fields are
    present but runtime/lineages/checkpoint are absent.
  - Telemetry (`Telemetry.mqh`): `SetOperatingView`; health UTC mapping uses the
    effective map when set; published clock id/version stay configuration values.
  - Migration (`Migration.mqh`): audit only — grep found no clock mapping there (only
    `clock_map_id` / `clock_map_hash` provenance fields); no change made.
- `AZClockRecoveryStage` (via the checkpoint overload): pure candidate construction —
  append check, generation +1, conflict/consumed-span checks, transition proof, frozen
  old lineages, unchanged service sequence floor, capability `False` at Stage. A first
  recovery appends no degenerate lineage-0; the new lineage becomes the first lineage.
  Confirm rechecks the runtime `Now` against the current bound quote and the lease
  half-open window (Controller branch), and requires a fresh matching service frame
  above the old floor before new capability.
- Bare `clock_extension` with operating history refuses `clock_recovery_required`
  (native Controller branch + Python `require_clock_extension_or_recovery`).
- Python evidence helpers (this finishing step): shared `certify_operating_coverage`
  in `service_contracts.py`; `evaluate_operating_coverage` in `observe.py`;
  `operating_service_accepted` in `broker_driver.py`;
  `session_operating_coverage_accepted` in `broker_sessions.py`. All delegate to the
  shared gate: operating coverage is certified only by `az03-clock-lease-v1` evidence
  with a proof head covering every row proof reference.

### Task E — coverage / operator handoff (EXTERNAL GATES PENDING)

- Revalidation of current-source proofs/build/runtime after all approved changes is
  **Windows-pending** (see below). Unaffected evidence is reused only under exact hash
  scope; old baseline suites were not rerun merely to reproduce unchanged assertions.
- Operator gates the implementer does NOT perform: operator-resolved full-flat account,
  independently evidenced actual bootstrap span, warmup, all required successors and
  migration watermark, fresh economics/complete ledger, two UTC sources; installation /
  attachment / Review / Confirm; real runtime evidence. If any interval cannot be proved,
  the gate records a blocker and milestone A stops.
- No unconfirmed proposal was prepared in this round (none could be valid at an actual
  future Confirm from this machine); the expired ROUND11 proposal and its migration
  artifacts were not reused or overwritten; the current proposal stays immutable /
  unconfirmed. No date estimate overrides any gate.

## RED → GREEN evidence per case group

- Python tests-first RED (recorded 2026-10-30): focused pattern
  `operating or clock_lease or clock_recovery or bare_clock` — 20 failed, 1 passed
  (the pass was a control: old `az03-clock-v1` evidence is not `az03-clock-lease-v1`).
- Python GREEN (this finishing step re-verified): all 22 operating tests in the three
  focused files pass (15 service-contracts operating + 1 service-clock overload + 3
  state trailer + 3 control-pack), plus 7 new Task C evidence tests:
  - observe: operating coverage requires lease-v1 evidence; operating evidence does
    not renew an expired proof or capability; `_complete_days` gap disqualifies the day.
  - broker_sessions: session operating-coverage gate; `_session_covered` gap overlap
    disqualifies the session.
  - broker_driver: driver operating-service gate requires lease-v1;
    `service_clock_operating` accepts a valid lease-v1 frame (derived UTC
    `1699989200000`) and refuses an old-source frame (`operating_service_source`).
- Native cases written (not run — see Windows-pending): `AZOperatingClockCases()` (57
  straight-line asserts) spliced into `ClockMaintenanceCases.mqh` before
  `AZControllerClockExtensionCases()` and called at the end of that function;
  `AZOperatingTrailerCases()` (9 asserts) in `StateCases.mqh`;
  `AZOperatingServiceCases()` (4 asserts) in `ServiceCases.mqh`;
  `AZOperatingServiceRuntimeCases()` (5 asserts) in `ServiceRuntimeCases.mqh`.
  A Timer-frame integration case (real v2 + marker files through `Controller.Timer`)
  was deliberately NOT written: the fake service overrides `Load`, not `LoadOperating`,
  so such a case could not be validated on Linux; it is owed Windows work.
- Fixes made while writing native cases (implementation was otherwise as designed):
  `AZClockMapDigest` callsites corrected to the 3-argument overload; replay batch-walk
  order fixed (walk last-to-first, prepend, so records ascend by sequence); first
  recovery no longer appends a degenerate lineage-0; Journal/Controller trailer call
  argument orders and Controller `Init` if/else pairing repaired; native runtime test
  timing corrected (3000 ms allowed / 3001 ms blocked measured from the last successful
  check, with a fresh frame refreshing it); gap-map rows corrected so the internal-gap
  refusal exercises span cover, not mapping failure; recovery asserts corrected to the
  true lineage count (old lineage preserved + new lineage = 2 entries).

## Exact Python test counts actually run (Linux, 2026-10-30)

Command: `PYTHONPATH=src:tests:scripts /tmp/az03venv/bin/python -m pytest <files> -q
-p no:cacheprovider`, with `/tmp/pytest-of-root` cleaned between runs (512 MiB tmpfs)
and `cryptography` installed into the ephemeral venv (`/tmp/az03venv`, pytest 9.2.0,
ruff 0.17.3; system Python has no pytest and user pip install is PEP 668-blocked).

- Six files together (`test_az03_native_observe.py`,
  `test_az03_native_broker_sessions.py`, `test_az03_native_broker_driver.py`,
  `test_az03_native_service_contracts.py`, `test_az03_native_state.py`,
  `test_az03_native_control_pack.py`): **195 passed, 1 skipped, 21 failed.**
- New Task C evidence tests alone: **7 passed, 0 failed.**
- The 21 failures are pre-existing environmental, not regressions:
  - 18 in observe/broker_sessions: fixture setup raises `FileNotFoundError` for
    `.tmp/az03-native-reference-final/manifest.json`, which does not exist in this
    tree (a generated reference artifact, not source). These tests fail before any
    Task 2 code runs. The manifest was deliberately NOT generated here: freezing it
    on the changed closure would not match the migration module's pinned reference
    and would pollute the tree with build artifacts.
  - 3 in service_contracts: Windows-only provisioner tests invoking `powershell`
    (absent on Linux), failing with `FileNotFoundError: 'powershell'`.
- Ruff (scoped): the five files touched in this finishing step
  (`service_contracts.py`, `observe.py`, `broker_driver.py`, `broker_sessions.py`,
  `test_az03_native_observe.py`, `test_az03_native_broker_driver.py`) pass
  (`All checks passed!`). Two findings my new code introduced (import sorting in the
  driver test, one >100-char line in the observe test) were fixed. Remaining Ruff
  findings elsewhere in the operating section (mid-file imports, long lines, local
  function-level test imports, unused local imports) pre-date this finishing step and
  were left untouched to avoid churning unrelated code.

## suites.json — updated ONLY to actual added assertion counts

- `state`: 75 → **84** (+9 trailer cases, all straight-line).
- `controller`: 209 → **266** (+57 clock cases, all straight-line).
- `services`: 324 → **333** (+4 service cases + 5 runtime cases, all straight-line).
- No ROUND7/ROUND11 counts were carried over to this changed closure.

## Files changed

In `~/workspace/az03/eac8318/` (this finishing step; prior Task 2 work listed in the
coordinator's handoff):

- `mt5/Tests/AZ03/ClockMaintenanceCases.mqh` — spliced `AZOperatingClockCases()` + helpers.
- `mt5/Tests/AZ03/StateCases.mqh` — `AZOperatingTrailerCases()` + helper, called in `AZStateCases()`.
- `mt5/Tests/AZ03/ServiceCases.mqh` — `AZOperatingServiceCases()`, called in `AZServiceCases()` (BOM preserved).
- `mt5/Tests/AZ03/ServiceRuntimeCases.mqh` — `AZOperatingServiceRuntimeCases()` + helper, called in `AZServiceRuntimeCases()`.
- `mt5/Tests/AZ03/suites.json` — counts above.
- `src/az03_native/service_contracts.py` — `certify_operating_coverage`.
- `src/az03_native/observe.py` — `evaluate_operating_coverage` + import.
- `src/az03_native/broker_driver.py` — `operating_service_accepted` + import.
- `src/az03_native/broker_sessions.py` — `session_operating_coverage_accepted` + import.
- `tests/test_az03_native_observe.py` — 3 Task C tests + imports.
- `tests/test_az03_native_broker_sessions.py` — 2 Task C tests.
- `tests/test_az03_native_broker_driver.py` — 2 Task C tests + imports.
- This report: `docs/handoffs/2026-10-28-az03-native/continuation/round13-task2-clock-report.md`.

The scratch snippet `mt5/Tests/AZ03/operating_cases_snippet.mqh.txt` was spliced and deleted.

## Windows-pending list (owed, never reported as passed)

Exact commands, to run on a Windows runner with MT5/MetaEditor/PowerShell, from a fresh
unique run root each time:

1. `scripts/test_az03_mql5.ps1` — full native lane on the new closure, requiring genuine
   0 errors / 0 warnings and exact assertion counts: state 84, controller 266,
   services 333 (plus all other suites unchanged). This must confirm, among other
   things: MQL5 compiles clean, including the pointer-to-reference runtime overload
   calls from the Observe/Driver gates and the `AZServiceCode` → `AZServiceCodeV2`
   chaining; the 57/9/4/5 new native asserts execute as counted (none is inside a loop).
2. `scripts/export_az03_native_reference.py verify` against the actual checkout —
   proof revalidation of the changed native closure.
3. Timer-frame acceptance via real `service.bin` (v2) + `clock-process.bin` files
   through `Controller.Timer`, with challenge handling (deliberately not covered by a
   Linux-written case).
4. Full Windows lane on the new Python closure (ROUND7/ROUND11 evidence does not carry
   over to changed closures), Windows fence demo, real Observe-first driver run, trust
   ceremony + activation reader, user MT5 `committed_native`.
5. Service-program operating Step integration: pair acquisition (`AZClockLeaseAcquire`
   with bound before/after quotes), proof flushing, v2 frame publication
   (`AZServiceOperatingFrame`), and policy provisioning for the service.

## Blocked gates

- **Dated-evidence coverage (blocked, unchanged):** The5ers FAQ gives only GMT+2
  winter / GMT+3 summer with no dated transition. No EU/NY DST rule was selected and no
  +3h offset was derived from profit/correlation. If legitimate dated evidence is
  absent, this gate stays blocked and milestone A stops. The retained ROUND11 proposal
  expired at 2026-10-30T06:55:08Z; its original bytes, historical rows and
  `ready_to_apply=false` are untouched. A read-only capture at 2026-10-30T08:35:46Z
  (0 positions, 1 order) is not current state or a startup attestation. No
  quote+1second usability claim is made.
- **Native Windows evidence:** pending as listed above; no native approval is inferred
  from Python/static tests.
- **Task 15:** still NOT complete in full; this work does not close it.
- **Release certification:** still pending (requires, among other evidence, full pytest
  on the final frozen source, native suites, real Observe ≥2 full server trading days +
  1 rollover + 1 accepted setup, a real monitor run, a real PowerShell installer run,
  and a real Telegram send only with separate permission).
- **Production:** stays in Observe. Live disabled, migration Observe-only, no cutover.
