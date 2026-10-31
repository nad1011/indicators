# ROUND16 Priority 2 + Priority 4 — coalesce digest + controller report

Implementer report. Base `2c8e2909afedfbe9aaba58f49827a68fdd8e427a` on
`feature/az03-native-mql5`, local tree `~/workspace/az03/2c8e290/`.
Status stays `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`. No push, no
Live, no migration commit, no Telegram send, no guard weakened, no path
bound loosened. Native assertions added here are NOT RUN on this Linux
machine (no Windows/MT5/MetaEditor) and are never reported as passed.
Python tests below were run here; the Windows 2880/22 figure is NOT
inherited as validation of this closure.

## 1. Task P2 — coalesce published a reconstructed digest (FIXED)

### Exact error

Producer `Poll` in `mt5/Include/AZ03/Services/ClockProducer.mqh`, in the
three-record coalesce branch, called `BuildRecords` AGAIN after
`CommitBatch` had already advanced the writer sequence and previous
digest, and published `full_records[2].digest` as the coalesce view
digest (`m_pending_view_digest`, consumed by `ApplyCoalesceToView`).
The 300-step view mapped all seconds correctly, but its proof digests
differed from replay: the rebuilt records describe a hypothetical
later batch (sequences base+3/+4/+5, chained from the coalesce digest),
not the committed records (sequences base/+1/+2).

### Stated cause (verified in source, before the fix)

`BuildRecords` (line 92) derives base from `m_writer.NextSequence()`
and previous digest from `m_writer.LastDigest()`; `CommitBatch` (line
105) builds the records and commits them, advancing both. The
post-commit `BuildRecords` call therefore necessarily rebuilds from
advanced state. The pre-commit `BuildRecords` used for the step-record
digest, and the tentative view append rolled back on `CommitBatch`
failure, were already correct and are untouched.

### Reproduction means and evidence

- **Algorithm mirror (Linux RED demonstration).** The Python producer
  never had this defect (it chains and commits the same records it
  applies to the view), so its tests are regression guards, not the
  RED case. The RED is demonstrated by a faithful mirror in the new
  test file: a real 3-record batch is built with the real record
  builders/encoder and committed through a real `ProofWriter` on a
  `MemoryProofStore`; rebuilding from the advanced writer state
  yields a coalesce digest that differs from the committed coalesce
  digest and from the writer head digest
  (`test_old_postcommit_rebuild_digest_differs_from_committed`).
  The fix algorithm is demonstrated alongside it: the committed head
  digest equals the committed coalesce digest with
  `head.last_sequence == coalesce sequence`
  (`test_fixed_head_digest_equals_committed_coalesce_digest`).
- **What remains Windows-provable.** The native RED→GREEN itself: on
  the old native code the new `clockprod_coalesce256_*` cases fail
  the digest and replay-equality asserts (polls still succeed, head
  still reaches 521); on the fixed code they pass. That run has not
  happened on this machine.

### Fix

In `Poll`, immediately after `CommitBatch` succeeds and the
writer-independent group append, when `emit_coalesce` is true: read
`m_writer.Head(committed_head)`, require
`committed_head.last_sequence == coalesce_seq` (the precommit
coalesce sequence, preserved), and store
`committed_head.last_digest` as `m_pending_view_digest`. The
post-commit `BuildRecords` block is removed. Pre-commit code,
including the tentative view append and the `CommitBatch` failure
path that rolls it back, is untouched. Group append stays
post-commit only, as before.

New error code `operating_coalesce_commit` covers the defensive-only
capture-failure path (head read fails or sequence mismatches after a
successful commit). That path is unreachable in practice — a
successful `CommitBatch` of exactly three records guarantees a head
with `last_sequence == coalesce_seq` — and it sits in the same
structural position as the old post-commit `BuildRecords` failure
(after the group append), so its failure behavior matches the old
code's. The reviewer is asked to confirm the new code is acceptable.

### Proving tests

Python (run here, all passing after the fix):

- `tests/test_az03_native_coalesce_digest_p2.py` (new, 5 tests):
  the two mirror tests above; `test_python_producer_256_coalesce_digest_equals_replay`
  (real producer: pair 7 + seed 1 + 255 quote/step batches + the
  256th step's three-record batch gives head `last_sequence == 521`,
  one coalesce view row with proof record 521 and the head digest,
  coalesce `step_records` exactly the 256 step sequences, and replay
  READY with rows, proof records, proof-chain digests, and digest
  identical to the producer coverage); the failure-preservation test
  below; the retry test below.
- Failure behavior preservation:
  `test_python_producer_coalesce_commit_failure_preserves_state`
  drives 255 steps, forces the 256th-step commit to fail, and asserts
  writer head, committed records, and producer view (rows and
  coverage digest) are unchanged.

### Python mirror fix found while testing (in scope, RED→GREEN)

While writing the failure tests, a real Python-mirror divergence
surfaced: `_maybe_coalesce` in `src/az03_native/clock_producer.py`
mutated `_group_steps` BEFORE `writer.commit`, so a failed commit
left the group mutated, whereas native appends the group only after
commit success. Consequence: after a failed 256th-step commit, the
retry reused the failed step's sequence, the group grew to 257
entries with a duplicate, no coalesce was emitted, and the head
landed at 520 instead of 521.

Fix (producer/coalesce file only): `_maybe_coalesce` now computes
but never installs group state — it returns
`(record-or-None, group, coalesce-row-or-None)` — and `poll()`
installs `_group_steps` (and `_pending_coalesce` in the coalesce
branch) only after the commit succeeds, before the view updates
(`_apply_step_view` reads the group length for the group's first
row). The gap-reset before counting a step is deliberately
unchanged: native resets the group pre-commit too, so that behavior
is native parity, not a divergence. `_pending_coalesce` is now also
initialized in `__init__`.

RED→GREEN evidence: before this mirror fix,
`test_python_producer_coalesce_failure_then_retry_coalesces_cleanly`
FAILED with `head["last_sequence"] == 520` (expected 521); after the
fix it passes, with the retry coalesce referencing exactly the 256
distinct step sequences and the view collapsing to the single
coalesce row. The other 4 P2 tests passed before and after.

### Native assertions (NOT RUN)

In `mt5/Tests/AZ03/ClockProducerCases.mqh`, after the P1 cases, a
new `coalesce256` section (+4 asserts):

- `clockprod_coalesce256_committed_digest_equals_view` — one view
  row, proof record 521, proof-chain digest equals head last digest.
- `clockprod_coalesce256_precommit_sequence_preserved` — head
  last sequence 521.
- `clockprod_coalesce256_replay_exact_equality` — cursor READY and
  `AZClockCoverageEqual(verified, producer coverage)`.
- `clockprod_coalesce256_post_seal_step_keeps_coalesce_row` — one
  further step grows the view to two rows, the first still the
  coalesce row.

Fixture (straight-line asserts only, no assert in any loop):
`CAZCPFakeSource` arrays enlarged 128 → 400 (transports stay 128;
only 2 replies are used) to hold pair (4) + seed (1) + 256 steps +
1 post-seal step = 262 quotes. Pair replies, lease fields, and step
cadence mirror the main producer flow: seed (1700010805000, 13500),
steps (1700010806000+k\*1000, 14500+k*1000), each step 2000 ms
inside the quote-agreement bound and inside the 600 s lease window
(last step derived 1700000257000 < expiry 1700000602000; tail step
2000 ms agreement, derived 1700000260000 < expiry). Map
`row_until` 1700012000 so the seed overlap check passes.

## 2. Task P4 — controller recovery case (FIXED at code level)

### Exact error

`clock_recovery_timer_accepts_operating_frame` (in
`AZControllerClockRecoveryCases`, assert at line 769): after
`AZControllerRefreshService` (1001 ms throttle wait, then
`TradeChanged` + `Timer`), `after_frame.controller.service_sequence`
was 0, expected 1.

### Stated cause — two layers, both verified

**Layer 1 — baseline (pre-P1) failure gate, verified by reading
code.** The fixture proof head was fake: `last_sequence = 1`,
`last_digest = AZOperatingTestHex("a")` (64x "a"), but
`first_sequence = 0` (default), `manifest_digest = ""` (default),
`last_batch_name = ""`, `last_batch_sha256 = ""`.
`VerifyHeadBasics` (`OperatingClock.mqh` line 1654) fails first on
manifest digest mismatch (computed digest != ""), and would also
fail `first_sequence != 1`; `WalkBack` (line 1670) would fail
batch-name matching on the empty name/sha. So the case failed at
baseline for the unverifiable head, NOT for the path bound. The
P1P3 prediction that the reason "changes to
`operating_path_capacity`" was therefore a reason-change statement,
not the root cause, and fixing only the path still leaves the
unverifiable head.

**Layer 2 — current-tree reason, verified arithmetically.**
Timer configures its proof store on the owner directory BEFORE
`ResetAndVerify`, and the owner directory is 108 relative
characters (43-char root + 64-hex binding hash + separator). On a
58-unit Common path: resolved home 58 + 7 (`\Files\`) + 108 = 173;
artifact destination 173 + 86 = 259 > 258 → refusal
`operating_path_capacity`. On Common ≤ 57 the reason stays the
head-digest failure. Either way `service_sequence` stays 0.

### Reproduction means and evidence

- Static trace + fixture analysis (no Python controller-Drive
  mirror exists; see §3). The layer-1/layer-2 chain above is
  verified from `VerifyHeadBasics`, `WalkBack`, Timer's ordering
  (`proof_store.Configure` before `ResetAndVerify`), and the
  arithmetic; it is not a run.
- Python layer mirrors (run here, in the new
  `tests/test_az03_native_controller_recovery_p2p4.py`, 3 tests):
  the fake head is refused by replay (Python refuses at the
  batch-name walk — empty name cannot equal a canonical batch
  name — where native refuses at the manifest digest first; both
  refuse the same head, neither reaches READY); a genuinely
  published single-quote head verifies READY with empty coverage
  under BOTH empty checkpoint lineages (Timer's case: the policy
  Confirm stores no lineages, so the cursor learns) and a matching
  lineage array (the native fixture cursor's case); the owner-home
  arithmetic (long-root home 108 → resolved 173 → destination
  259 refused; short-root home 105 → resolved 170 → destination
  256 accepted, same 258 bound).
- **What remains Windows-provable.** The native case itself:
  `clock_recovery_timer_accepts_operating_frame` going 0 → 1, and
  the downstream recovery asserts (`clock_recovery_confirm_success`,
  stale refusal `operating_quote_stale`, pending-order refusal
  `clock_recovery_guard`) still passing. Downstream safety was
  verified by reading code: Stage uses the checkpoint policy
  generation (1 in both the blocked and adopted cases, so new
  policy generation 2 is valid), coverage rows (empty in both
  cases — a quote-only batch folds 0 rows), and stores the old
  proof head into a frozen lineage without validating it against
  the proposal; the anchor check compares the staged lease to the
  runtime anchor (service instance, consumer, nonce, pair uptime),
  which `Accept` installs during Timer even when later adoption is
  blocked; `Apply` clock_recovery ALSO calls
  `store.Configure(m_owner.Directory())`, so the short root also
  fixes recovery Confirm on Common ≥ 58 machines.

### Fix (in `ControllerCases.mqh` only — no production code touched)

1. **Short-root helper (P3-pattern extension, for reviewer
   decision).** `AZControllerShortRoot()` returns
   `"AZ03-T/" + AZ03_RUN_NONCE + "/"` (40 characters), the same
   Tester-only namespace P3 accepted for the Timer block. Only the
   recovery case's `controller.Init` switches from `AZStateRoot()`
   to it; challenge read, marker publish, journal, telemetry, and
   panel all derive from `controller.Directory()` and are
   root-agnostic. Justification, recorded in the code comment:
   under the long root the owner directory is 108 characters and
   no fixture-side change under the long root can move that
   number, so a positive Timer case under the long root would be
   environment-conditional and would fail again on the reporting
   machine; the short root saves exactly 3 units (259 → 256 on
   the reporting machine) while keeping the complete 32-hex nonce,
   strict isolation (distinct `AZ03-T/` prefix, still
   nonce-scoped and binding-hash-scoped), and unchanged production
   roots. Under the short root Live is impossible and an
   activation install would refuse; neither is used by this case;
   the recovery binding magic (9821) is unique, so no directory
   collides with any other case. The bound is NOT loosened: the
   capacity assert fails closed on longer Common paths (fits
   while Common ≤ 60). **Reviewer decision owed:** confirm this
   P3-pattern extension to the recovery case is acceptable.
   `Ownership.mqh` and production roots are untouched.
2. **Genuine published head, old fake head removed.** Before the
   frame is built, a `CAZFileProofStore` + `CAZClockProofWriter`
   configured on `controller.Directory()` (the same directory
   Timer's proof store reads) with `Begin` over empty retained
   state publishes one quote record (sequence 1, previous digest
   "", lineage id from `AZClockLineageId(controller_policy)`,
   payload = encoded `AZClockQuoteProof` with symbol = binding
   symbol, `server_msc` = broker epoch × 1000,
   `observed_uptime_msc` = `GetTickCount64()`,
   `active_lease_record` = 0, bid/ask from the fixture quote
   999/1000, digest via `AZOperatingProofRecordDigest`). Then
   `writer.Head` → `frame.proof_head`, and a fixture cursor
   `ResetAndVerify` (must be READY) + `VerifiedCoverage` →
   `frame.coverage`. Why this passes Timer: `Accept` needs
   `last_sequence >= 1` and a 64-hex digest (real head satisfies
   both); `proves_ok` is true without a proof cursor because
   `m_operating.proof_head.last_sequence == 0`; verified coverage
   equality holds by construction because Timer's cursor folds the
   same single quote record (quote-only batch → 0 view rows,
   historical digest "", generation 0 — no lease or transition
   ever sets the coverage historical/generation fields, and the
   transition-branch lineage assignment does not apply here);
   post-adoption checks (coverage/head/lease equality, `Now`,
   marker-after byte identity) then hold. Note: the lineage id is
   computed from the case's local policy (`confirmed=false`);
   the checkpoint policy differs by the `confirmed` flag, which
   IS encoded in the policy digest — this does not affect
   verification, because Timer's cursor uses empty checkpoint
   lineages (learn mode) and the fixture cursor uses its own
   lineage array, but it is recorded here so the reviewer is not
   surprised.
3. **New native asserts (NOT RUN, +2):**
   `clock_recovery_fixture_head_verified` (setup, commit, head,
   cursor READY, head sequence 1, verified rows 0) and
   `clock_recovery_short_root_home_fits_bound` (relative owner
   directory length 105, resolved home capacity accepts). The
   store's `PutBytesAtomic` creates the `clock-proof` subdirs on
   write, so the fixture writer commits into the fresh owner
   directory without a separate MakeDirs step.

## 3. Task P4 — six phase-progress failures (OPEN, no fix fabricated)

### Exact errors (per variant, from `round15-windows-validation.md`)

In `AZControllerManagementFixCases` (`ControllerCases.mqh` line
638), loop `order = 0..1` (the only variant difference is
`order == 1` swapping broker positions [0]/[1], tickets 3000/3002).
Both variants fail the same three asserts (lines 710–714), so six
failures total:

- `completed_rejection_reaches_controller_management_phases_0` / `_1`
  — a `manual_be` component present and last feed m5
  `server_close == close`.
- `controller_manages_both_phases_across_advancing_native_observations_0` / `_1`
  — `started && driven && broker.phase_sends == 2 &&
  ProtectionSends("1001") == 1 && ProtectionSends("3000") == 1`.
- `phase_progress_retains_independent_original_risk_and_manual_consent_0` / `_1`
  — one state position with `current_stop == 1010`,
  `initial_stop == 950`, `original_atr == 4`, and manual records
  [0] status `be_set` (target 1234, atr 4) and [1] status `released`.

### Reproduction means

Static trace + fixture analysis only. There is NO Python mirror of
the controller Drive/management phases
(`tests/test_az03_native_controller.py` covers service status,
snapshot reader, checkpoint contract, entry wire, observation
events, and native controller observations only — not management
phases), so no Linux RED→GREEN test exists for these failures, and
native execution is unavailable here. The earlier asserts in the
same function (seeded fixture, exact consent adoption, stale
consent rejection, changed manual selection rejection, consent
release) are NOT in the Windows failure list, so the failure is
localized to the final Tick sequence, not to Init, adoption, or
release.

### Elimination trace (what was ruled out, and how)

- **Activation expiry:** `EffectiveLive` requires
  `server_epoch < activation.expires_server` (here `close+60`);
  the final Ticks run at epochs `close`/`close+1`, inside the
  window. Ruled out.
- **Pending drain:** the management gate requires `pending_m5`
  empty; the final sequence drains it before the phase Ticks.
  Ruled out on the fixture's own terms (but see diagnostics owed:
  the drain is not directly evidenced in the surviving logs).
- **Developing-bar decoy:** the appended developing bar
  (`AZFixtureBar(..., close, 300)`, open `close`, close
  `close+300`) is excluded by `Feed.Closed()` at observation
  epoch `close+1`; its successor rule also means the rejection
  last bar (close `close`) counts as closed because its successor
  is observed. The rejection last bar IS the final feed bar at the
  final Drive, consistent with the first assert's
  `last close == close` expectation. Ruled out.
- **BE arithmetic:** reserve 10 (`AZManagementPolicy`) with the
  fixture economics gives proposed stop 1010, matching the
  expected `current_stop == 1010`. Ruled out.
- **Selection order-dependence:** bot `ProcessSample` iterates by
  identifier and manual `ProcessOne` finds the broker position by
  ticket/identifier/stop match, so the variant swap does not by
  itself explain a variant-specific cause; both variants share the
  same gate set. The variant difference therefore does not narrow
  the cause, and per-variant records must still be written
  separately when the Windows diagnostics arrive.
- **Feed stability at the FIRST final Tick (deterministic, from
  code):** at the first final Tick, feed `Poll` sees five bars
  grow from `[#6]` to `[#6, #7]` (rejection bars 6 and 7), so
  `Stable()` returns false (size mismatch), Poll returns Wait
  ("stabilizing"), `m_feed_ready` is false, and the management
  gate fails at the first final Tick. This part of the trace is
  deterministic from `Feed.mqh` `Poll` (line 383) and
  `Stable`/`Append` (lines 255, 280).
- **Second-Tick fresh-receipt hypothesis — REFUTED, do not reuse.**
  An earlier reading of this trace claimed the second Tick gets no
  fresh receipt because its snapshot predates the `History`
  advance. That claim is false: `ReconcileOne`
  (`Execution.mqh` line 393) increments
  `m_reconciliation_sequence` unconditionally after the
  state-equality commit check, and Controller `Reconcile` sets
  `fresh_receipt` whenever the executor sequence exceeds the
  prior sequence and `LastReconciled` succeeds. So
  `phase_receipt` is true at the second Tick as long as
  `ReconcileOne` succeeds. The second Tick's feed path was also
  re-checked gate by gate and holds on paper: `Poll` #2 sees the
  same five bars (now stable), `Closed` admits both rejection
  bars under the successor rule, `CompareOriginals` skips bars
  new to the checkpoint, `H1AvailableThrough` is satisfied by the
  observed hour bar, and the strategy cutoff/observation checks
  pass. `AZBEWalk` arms only on the final bar and `AZBEProposal`
  requires a prior bar to have earned plus sweep + rejection in
  the last 7-bar window — both satisfied on paper by the
  rejection bars (highs 1110 ×6 then 1112, last close 1108, open
  1111, shifted +90).

### Cause status: NOT VERIFIED — no fix made

No single code defect has been confirmed by static trace. The
remaining gate set has not been narrowed to one defect:
`phase_receipt` via `ReconcileOne` success at the second Tick,
`ready` via `AZReadinessComponents` (clock, reconciliation,
calendar, daily, inputs — each with its own reason), `feed_ready`
at the second Tick, `Step`/`strategy.Step` success, and
`Amend`/`AmendManual` success (including the TP-correction loop
and `SubmitAmend`/`SubmitManual` paths). The leading unproven
suspect is a `ConfigureRuntime`/`Restore` bounds failure at the
first Drive (e.g. strategy `Restore` pivot/count bounds against
the 200-bar history, which `Step` itself never checks) — but pivot
counts cannot be computed without running the strategy, and no
Python strategy engine exists to count them, so this stays a
hypothesis, NOT a finding, and no code was changed on its basis.

**Relationship to the services-fixture decision:** none established.
Nothing in the phase trace points at the services-fixture root
cause (Loop/Credentials fixed-offset root reconstruction), and no
controller failure in this task was "fixed" by loosening the bound
or migrating a fixture. The services-fixture decision remains OPEN
with its owner, untouched by this task, as the P1P3 review
requires.

### Windows diagnostics owed (exact, per variant)

The phase diagnostic Print at line 709 (`phase diagnostic order=...
ready=... started=... driven=... sends=... code=...`) exists in the
code but its values are NOT in any evidence file on disk — only
assertion names survive. The Windows lane must collect, for each
variant separately, in one run of `AZControllerManagementFixCases`:

1. The line-709 diagnostic values at each final Tick
   (`ready`, `started`, `driven`, `sends`, `code`).
2. Whether each final `Tick` returned true or false, and whether
   the controller poisoned (Drive error code, if any).
3. `AZReadinessComponents` health reasons for clock,
   reconciliation, calendar, daily, and inputs at the final Tick.
4. Feed `Poll` outcome (ready vs Wait reason) at each final Tick.
5. Whether `ReconcileOne` succeeded at the second Tick and whether
   `phase_receipt` was set.
6. The per-variant state positions and manual records after the
   final Tick (to distinguish a gate failure from a walk/amend
   failure).

Until those arrive, the six phase failures stay OPEN. No fix is
claimed, no bound is loosened, and no Loop fixture is migrated.

## 4. Latency — ~299 s gap after `local_input_bound_directory` (OPEN)

### Observed facts (Windows-reported)

Last printed assertion `local_input_bound_directory`
(`ControllerCases.mqh` line 340, in `AZControllerLocalInputCases`,
line 335) at 09:56:29; suite completed 10:01:28 local; gap about
299 s; execution later resumed and completed. NOT a demonstrated
infinite loop.

### Boundary analysis (fixture/static, this machine)

`AZAssert` prints EVERY assertion (passed and failed), so the gap
sits between two consecutive printed asserts with exactly ONE call
between them: `service.Load(output, error)` for an expected-absent
service (next assert `missing_service_cannot_supply_capability`,
expected error `local_input_absent`). `Load`
(`ServiceInputs.mqh` line 164) constructs an empty snapshot,
assigns it, then calls `AZReadCommittedBinary`, which returns
`AZFail(local_input_absent)` immediately if `FileOpen` returns
`INVALID_HANDLE`. There is no loop, Sleep, network, clock replay,
or callback on that path. `Load`, `AZReadCommittedBinary`, and
`Types.mqh` are byte-for-byte unchanged across 1fee133 / dcab4df /
current (per the latency review, re-confirmed by reading the
current tree); the 1fee133→dcab4df ServiceInputs change (short
same-directory `stg.tmp` staging) is not called by the
missing-service read path. An unexpectedly present `service.bin`
could reach the 1 MiB bounded payload loop, so absence is a
fixture expectation, not runtime evidence — but even that loop is
bounded and cannot explain 299 s. The 1001 ms busy-wait spin in
`AZControllerRefreshService` lives in the later Clock/Recovery
cases, not in this gap. Suite dispatch order for the comparison
is in `AZControllerCases()` (lines 935–936): ConfigurationFix,
IdleFix, ReceiptStageFix, ManagementFix, Publication, HistoryOnly,
ManualConfirmation, NoClock, then Baseline, Receipt, Deadline,
Bootstrap, LocalInput, Clock, Lifecycle, ClockExtension,
ClockRecovery, ActivationDormant — so LocalInputCases runs after
BootstrapCases and the earlier Fix cases, and an earlier
lifetime/memory interaction remains possible but unproven.

### Conclusion: OPEN, no fix invented

The evidence does not support a `Load` algorithm fix, and none was
made. The gap is consistent with an environmental/scheduling stall
inside the single `Load` call or in log flushing between the two
prints, but that is a hypothesis, not a finding.

### Windows probe spec (exact, owed)

1. Timestamped prints at: (a) entry into `Load`; (b) completion of
   empty snapshot construction; (c) completion of snapshot
   assignment; (d) before `FileOpen` (actual path, `FileIsExist`);
   (e) after `FileOpen` (handle, `GetLastError`); (f) return to
   `AZAssert`.
2. A standalone run of `AZControllerLocalInputCases` alone,
   compared with the full preceding-case order, to distinguish
   direct `Load` behavior from an earlier lifetime/memory
   interaction.
3. Agent/terminal log around the gap (to distinguish a process
   stall from delayed log flushing).
4. Confirmation whether `service.bin` existed at the owner
   directory at Load time (expected absent).

## 5. Files changed

| File | Change |
|---|---|
| `mt5/Include/AZ03/Services/ClockProducer.mqh` | P2 fix: head-capture after commit, post-commit rebuild removed; new defensive error `operating_coalesce_commit`. |
| `mt5/Tests/AZ03/ClockProducerCases.mqh` | P2: fake source arrays 128 → 400; new `coalesce256` section, +4 asserts (NOT RUN). |
| `mt5/Tests/AZ03/ControllerCases.mqh` | P4: `AZControllerShortRoot()` helper; recovery `Init` uses short root; genuine published head + coverage fixture, old fake head removed; +2 asserts (NOT RUN). |
| `mt5/Tests/AZ03/suites.json` | Recount (see §6). |
| `src/az03_native/clock_producer.py` | P2 mirror fix: group state installed post-commit only; `_pending_coalesce` init. |
| `tests/test_az03_native_coalesce_digest_p2.py` | New, 5 tests. |
| `tests/test_az03_native_controller_recovery_p2p4.py` | New, 3 tests. |

No other files touched. No P1 path/store code, ownership roots,
`Loop.mqh`/`Credentials.mqh`, ceremony/export code, controller
logic (the recovery change is fixture-only), or guard/limit/frozen
byte was modified.

## 6. Recount (mechanical)

Starting point 3604 (suites.json sum, verified). Changes:

- `clock_producer`: 74 → **78**. The file contains 77 literal
  `AZAssert` calls; +1 runtime harness assert under the
  established counting convention (literal asserts + 1 harness
  assert) gives a registry value of 78. The previous wording
  claiming a "pre-existing off-by-one" was wrong and is removed:
  73 literal + 1 harness = 74 was already correct; 73 + 4 new =
  77 literal, + 1 harness = 78.
- `controller`: 332 → **334** (+2 straight-line asserts, outside
  any loop, so the runtime count grows by exactly 2).
- All other suites unchanged (`clock_integration` 53,
  `clock_provisioning` 61, etc.).
- **New total: 3610** (3604 + 4 producer + 2 controller; equivalently 3609 + 1 registry correction).

## 7. Verification run here (exact)

- Focused Python tests (every file touched, plus all
  `clock_producer` importers and the controller suite):
  `python3 -m pytest tests/test_az03_native_clock_adoption.py
  tests/test_az03_native_clock_producer.py
  tests/test_az03_native_clock_producer_extra.py
  tests/test_az03_native_coalesce_digest_p2.py
  tests/test_az03_native_controller_recovery_p2p4.py
  tests/test_az03_native_operating_certification.py
  tests/test_az03_native_path_bound_p1p3.py
  tests/test_az03_native_controller.py -q`
  → **125 passed, 1 skipped, 0 failed.** The 1 skip is
  pre-existing (not in the new files).
- RED→GREEN evidence: P2 mirror test demonstrates the old-logic
  mismatch (native RED, Windows-provable for the native case);
  P2 retry test FAILED before the Python mirror fix (head 520 vs
  521) and PASSES after; P4 Python mirrors pass (they verify the
  two layers and the arithmetic — they are not a RED→GREEN for the
  native fixture, whose GREEN is Windows-provable only); the six
  phase failures have no Linux test and no RED→GREEN is claimed
  for them.
- Scoped Ruff (project config in the tree, Ruff 0.17.3):
  `python3 -m ruff check src/az03_native/clock_producer.py
  tests/test_az03_native_coalesce_digest_p2.py
  tests/test_az03_native_controller_recovery_p2p4.py`
  → **all checks passed** (3 unused-import F401s found on first
  run and fixed).
- Secret scan over every file touched (patterns for passwords,
  keys, tokens, private keys, bearer values): **clean** — only
  synthetic fixture values (fake bindings, 64-hex fixture digests,
  `nonce-test`/`nonce-1` challenge values) occur.
- Native runs: **NOT RUN** — new/changed native cases are
  `clockprod_coalesce256_committed_digest_equals_view`,
  `clockprod_coalesce256_precommit_sequence_preserved`,
  `clockprod_coalesce256_replay_exact_equality`,
  `clockprod_coalesce256_post_seal_step_keeps_coalesce_row`,
  `clock_recovery_fixture_head_verified`,
  `clock_recovery_short_root_home_fits_bound`, plus the changed
  `clock_recovery_timer_accepts_operating_frame` (same assert,
  new fixture/root) and `clock_recovery_init` (same assert, new
  root).

## 8. Open decisions left for the reviewer

1. Confirm the P3-pattern short-root extension to the recovery
   case (`AZControllerShortRoot`) is acceptable, including its
   Common ≤ 60 fail-closed ceiling.
2. Confirm the new defensive error code `operating_coalesce_commit`
   is acceptable (unreachable in practice; same failure position
   as the old post-commit rebuild failure).
3. Phase failures (6): OPEN pending the §3 Windows diagnostics;
   no fix proposed until a gate is actually identified.
4. Latency (299 s): OPEN pending the §4 Windows probes; no `Load`
   fix proposed.
5. Services-fixture decision: still OPEN with its owner; untouched
   here.
6. All native cases above: Windows execution still owed; nothing
   here is native approval, release certification, or Observe
   evidence. Live stays disabled, production stays Observe-only.
