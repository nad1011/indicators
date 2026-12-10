# Task 13 fix round 1 — scoped re-review (continuation, 2026-10-28)

Scope: fix diff only, base `6e35b58ea28f9df563656921a655a5f392d1ea23`
to checkpoint HEAD `d3afe18fbe4574d700032cebae5b257a82b53e6a`.
Reviewer did not redo Core Tasks 1–12 and did not rerun the whole branch.
Production remains Observe/DISARMED; no Live activation, cutover, account,
network, credential, Pine, database or research change is in this diff.

## Diff inspected (11 files)

| File | Lines base -> HEAD | Change in one line |
|---|---|---|
| contracts/az03-native-v1.schema.json | 7574 -> 7652 | M1 fields + snapshot_publication/snapshot_commit |
| docs/az03-mql5-ea.md | 147 -> 168 | Snapshot identity, heartbeat, reconciled-phase docs |
| mt5/Include/AZ03/Controller.mqh | 465 -> 507 | Preflight, fresh receipt, reconciled phases |
| mt5/Include/AZ03/Execution.mqh | 603 -> 607 | ReconciliationSequence |
| mt5/Include/AZ03/Management.mqh | 160 -> 187 | AZManagementPhaseSnapshot + ProcessReconciled |
| mt5/Include/AZ03/ManualBE.mqh | 143 -> 166 | AdoptReconciled + ProcessReconciled, Sample refactor |
| mt5/Include/AZ03/Telemetry.mqh | 236 -> 241 | SnapshotMarker, health components, publication counter |
| mt5/Tests/AZ03/ControllerCases.mqh | 488 -> 701 | Configuration/idle/receipt/management fix cases |
| mt5/Tests/AZ03/suites.json | 62 -> 62 | controller case_count 119 -> 165 |
| src/az03_native/contracts.py | 106 -> 123 | read_committed_snapshot identity/replay checks |
| tests/test_az03_native_controller.py | 318 -> 396 | Snapshot identity, watermark, uptime tests |

Added-line trailing-whitespace check on the diff: clean.
No new `OrderSend`, `WebRequest`, `SocketConnect` or `Sleep` site was added
by this diff (the two pre-existing `Broker.mqh` OrderSend sites are outside
the diff and unchanged here). No TP/SL/BE, risk, lock or numeric-cap change
is in this diff. `gpt-6-astra` was not selected or used.

## Verdicts

### I1 — ADDRESSED

`Controller.mqh: PreflightConfiguration` validates the candidate with staged
local broker/feed/strategy objects before durable adoption: every economics
policy must be complete, current and bound to the exact primary symbol,
duplicate symbols are rejected, strategy `Init` and feed/strategy restore
run against the staged candidate, and a rejected proposal does not reset
the functioning feed, strategy or native adapter. `Apply` calls preflight
before committing a configuration change. Native cases
`AZControllerConfigurationFixCases` cover invalid first and invalid
replacement proposals (uncommitted, prior configuration and journal
sequence unchanged), successful correction, and literal disk restart.
Genuine journal/ownership failures still fail closed; this review found
no relaxation of that path in the diff.

### I2 — ADDRESSED

`FlushStatus` no longer takes a heartbeat argument, and `Timer` now calls
it without forcing a commit, so a no-op status no longer appends a full
execution state. `CaptureFeed` compares state digests with only
`feed.last_server_epoch` normalised, then commits the complete original
checkpoint for real changes. Telemetry publication is separated:
`snapshot.json` carries `owner_generation`, `publication_sequence` and
`published_uptime_msc` (local monotonic time, not certified UTC), and
`snapshot.commit.json` carries the matching `SnapshotMarker`; the
publication counter advances on every attempt, including a failed attempt,
so a failed attempt cannot be replayed as a fresh identity. Components in
a snapshot now come from volatile health, not from committed state.
Native cases `AZControllerIdleFixCases` assert idle Timer publication
leaves journal sequence and journal bytes unchanged while snapshot
freshness changes, and that restart gives a new owner generation without
appending execution state. The projected 11.41 GB/day no-transition growth
is removed for the idle path; real control/state/event/ack transitions
still journal completely, with no truncation or compaction.

### I3 — ADDRESSED

`Execution.mqh` adds a volatile `ReconciliationSequence` that advances
only at the existing complete native reconciliation assignment, after
`OwnHistory`, full state reconciliation and durable commit. Early or
partial history failures do not advance it (native receipt cases assert
sequence 0, then 1 after a late-readiness failure, still 1 after a partial
failure, then 2 after a fresh complete recovery). The controller requires
a fresh receipt in the current call for entry/management phases and for
manual adoption, refreshes readiness independently between phases, and
calls `ProcessReconciled` / `AdoptReconciled` with the exact reconciled
snapshot; those paths derive processing time from that receipt via
`AZManagementPhaseSnapshot`, which requires the exact executor digest,
readiness digest, owner generation and journal sequence. Direct
`Process`/`Adopt` APIs and their caller-time checks are retained.
Native cases `AZControllerManagementFixCases` prove both phase orders
across advancing native observations, with two phase sends
(`ProtectionSends("1001")==1` and `ProtectionSends("3000")==1`) and
independent target progress, plus adoption across fresh uptime, expired
consent refusal, and changed-selection refusal. Original 15-second
source deadline, clock expiry, consent (60 seconds), tuple, ATR, policy
and original-risk checks are unchanged in this diff, and executor
amendment paths still take final native samples.

Observation O1 (non-blocking, recorded for a future fix round, not a
new Important finding): the sequence increments after the durable
commit but before the post-commit `Unresolved` / `Rebind` / TP-submit
returns in `Execution.mqh`. A failed post-commit step therefore leaves
a fresh sequence value, but controller phases still require independent
readiness — and readiness denies unresolved intents/amendments — plus
the exact phase snapshot, so no case in this diff shows a phase
progressing after such a failure. Moving the increment to after all
post-commit success returns would harden this, but it was deliberately
NOT changed here: without a guarded MT5 lane to rerun the receipt
cases, an untested native change would be riskier than documenting
the observation.

### M1 — ADDRESSED

`controller_checkpoint` in the schema now requires `service_sequence`,
`service_digest`, `service_config_id` and `service_config_version`, with
matching types, and `additionalProperties: false` is retained. The
Python contracts module and the focused complete-checkpoint-shape tests
cover the full shape. This was synchronised in the same schema change
as I2, as the fix brief allowed.

## Evidence actually produced or re-checked in this continuation

- Offline, on current HEAD source (Linux, Python 3.12, local venv):
  `PYTHONPATH=src:tests:.tmp/az03-native-reference-final/bytes/src
  pytest tests/test_az03_native_controller.py
  tests/test_az03_native_contracts.py
  tests/test_az03_native_management.py -q`
  => **58 passed, 3 skipped**. The 3 skips are the native opt-in tests,
  which are not native runs. This reproduces the handoff's saved
  58/3 counts on current source; it is a new run, not a relabelled
  saved result. Frozen reference manifest SHA256 verified:
  `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`.
- Scoped Ruff with the repo `pyproject.toml`:
  `ruff check src/az03_native/contracts.py tests/test_az03_native_controller.py`
  => **All checks passed**.
- Diff check on added lines: clean (see above).

## Evidence NOT produced here — Task 13 approval withheld on this point

- Native controller proof `8dbb335ddfac434fb60fc71c31a6ab50` (165/0,
  accepted, 61 current source hashes) is a **saved** result from the
  previous machine. It was not rerun on this Linux VM, and it must not
  be presented as a new run.
- Native execution 197 and management 403 on the current fix source
  remain **NOT RUN**. This VM has no Windows MT5 terminal, no private
  demo binding, and no guarded Tester lane. Earlier proofs at
  `6e35b58` do not cover the changed Execution/Management/ManualBE
  interfaces and must not be substituted.
- Earlier native runs `f1b0016` (144/14, guard rejected),
  `7056e77` (150/4, genuine I3 RED, guard rejected) and `669ebe7`
  (158/6, gate starvation, guard rejected) are **not** successes.

## Overall scoped verdict

**I1, I2, I3 and M1 are ADDRESSED in the fix diff, with no new
Important or Critical breakage found in the scoped diff and offline
checks, and observation O1 recorded above.**

**Task 13 completion approval is WITHHELD until native execution 197
and management 403 are run on the current fix source in a guarded
MT5/private-demo lane and pass.** Until then, later tasks in this
continuation are implemented as code, docs and offline tests only;
their native suites are likewise pending, and no task in this
continuation is certified on native evidence that was not actually
produced here. Live stays DISABLED and the production adapter stays
DISARMED, default Observe.
