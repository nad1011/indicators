# ROUND23 Item 5 — Controller recovery Timer rejects its initial policy-1 frame

Date: 2026-11-01. Tree: `~/workspace/az03/1e3f488/` (base remote head
`1e3f488cc2b3c7a165dab8d3dce80baffd56d52e`, branch
`feature/az03-native-mql5`, repo `nad1011/indicators`). No push was made.
Live remains disabled; production stays Observe.

## Result in one line

**Fixture defect, not a production defect.** The recovery fixture published
its one-record producer batch under a lineage id computed from the local
**pre-Confirm (unconfirmed)** policy copy, while the controller's retained
lineage was computed from the **confirmed** policy bytes at Confirm time.
Because the `confirmed` flag is part of the encoded policy, the two digests
— and therefore the two lineage ids — differ, so Timer's replay cursor
refused the record as foreign. The fix makes the fixture publish under the
committed lineage read back from the journal tip. No production file was
touched and no lineage validation was loosened, bypassed, or weakened.

## 1. The failing diagnostic, decoded

Windows ROUND22 diagnostic (from `round22-windows-diagnostics.json`):

```
AZ03 replay diagnostic stage=timer_advance_error phase=2 code=operating_replay_lineage staged_seq=1 committed_seq=0
```

Failing assertion: `clock_recovery_timer_accepts_operating_frame`
(`mt5/Tests/AZ03/ControllerCases.mqh:954` after this fix; `:932` before it).

Each field decodes as follows:

- `phase=2` — `mt5/Include/AZ03/Controller.mqh:892`:
  `m_replay_phase=(m_operating.proof_head.last_sequence==0) ? 2 : 1`.
  The policy-1 checkpoint carries an **empty proof head** (no operating
  evidence exists yet at authorization), so Timer takes the phase-2 path:
  the step head is the staged frame's head (`Controller.mqh:896`), not the
  committed head.
- `staged_seq=1` — the staged service frame's sequence
  (`frame.sequence=1`, `ControllerCases.mqh:876`; the diagnostic
  prints `staged.sequence` at `Controller.mqh:914`). It is the frame
  sequence, not a lineage sequence.
- `committed_seq=0` — `m_operating.proof_head.last_sequence`
  (`Controller.mqh:914`): the retained checkpoint's proof head is still
  empty. It is **not** a missing commit: the policy itself was committed
  (see the passing tip assertion below); only the proof stream is empty.
- `stage=timer_advance_error` + `code=operating_replay_lineage` — the
  refusal came from inside cursor `Advance`
  (`Controller.mqh:910`), i.e. after the phase-0 gates (process marker,
  runtime `Accept`, bound-quote `Now`) had already passed. Had a phase-0
  gate failed, the Timer block would carry a different `m_replay_reason`
  and no `timer_advance_error` print.

## 2. Lineage comparison: staged consumer vs producer fixture

### 2a. What the consumer retains (committed, correct)

Policy authorization runs in `CAZController::Apply`, clock_lease_policy
branch, `mt5/Include/AZ03/Controller.mqh`:

- `:592`: `staged.policy=policy; staged.policy.confirmed=true;` — Apply
  copies the staged (unconfirmed) policy and flips **only** `confirmed`.
- `:611`: `AZClockLineageId(staged.policy, lineage_id, error)` — the
  retained lineage id is derived from the **confirmed** policy bytes.
- `:613-615`: that lineage (id, historical digest, configuration clock,
  confirmed policy, empty coverage/proof-head bindings) is installed in
  `staged.lineages[0]`, then committed as the journal trailer and adopted
  as `m_operating` (`Controller.mqh:763`).

The fixture proves this commit happened: `ControllerCases.mqh:871`
(`round20_item3_policy_checkpoint_lineage_installed`) reads the journal tip
via `AZReadCommittedOperatingCheckpoint` and asserts exactly 1 lineage,
`tip1.lineages[0].policy.id=="policy-1"`,
`tip1.policy.id=="policy-1"`, and `tip1.policy.confirmed`. That assertion
**passed** on Windows. The tip checkpoint (`tip1`) is the same trailer
bytes adopted as `m_operating`, so
`tip1.lineages[0].id == m_operating.lineages[0].id` exactly.

### 2b. What the producer fixture published (wrong)

Before this fix, `ControllerCases.mqh:901-904` (old lines):

```mql5
string rec_lineage_id=""; bool rec_id_ok=AZClockLineageId(controller_policy,rec_lineage_id,error);
AZClockLineage rec_lineages[]; ArrayResize(rec_lineages,1);
rec_lineages[0].id=rec_lineage_id; rec_lineages[0].historical_digest=configured_digest;
rec_lineages[0].historical=configured.controls.configuration.clock; rec_lineages[0].policy=controller_policy;
```

`controller_policy` is the local copy built at `ControllerCases.mqh:867`
with `controller_policy.confirmed=false`, and it is **never flipped** after
Confirm — the fixture hands the same unconfirmed struct to
`AZClockLineageId` and stores it as `rec_lineages[0].policy`. The record
itself (`:931`, old `:909`) carries that id:
`rec_record.lineage_id=rec_lineage_id; rec_record.sequence=1; kind="quote"`.

### 2c. The single mismatching field

**Only `confirmed` differs.** Every other policy field is identical on both
sides: binding `b`, id `policy-1`, config id/version, build/reference
hashes, `historical_digest=configured_digest`, generation 1, offset 10800,
600/300/3000 limits. But `confirmed` is part of the digest input:

- `mt5/Include/AZ03/OperatingClock.mqh:149-154`
  (`AZOperatingCodeAZClockLeasePolicy`): the encoding ends with
  `!io.Bool(v.confirmed)`.
- `OperatingClock.mqh:301-310`: `AZOperatingPolicyDigest` is SHA-256 of
  that full encoding, and `AZClockLineageId` returns
  `"lineage-<generation>-<policy_digest>"`.

Therefore:

- committed/retained id = `lineage-1-SHA256(policy-1, confirmed=true)`
- fixture-published id = `lineage-1-SHA256(policy-1, confirmed=false)`

Different digests, different lineage ids, same policy id/generation/history.
The lineage *id* is the field that mismatches; no other lineage field
(binding, historical digest, historical map, policy id) is involved.

### 2d. Why staged_seq=1 meets committed_seq=0, and why the refusal fires

Timer calls `m_replay_cursor.Advance(step_head, proof_store,
m_operating.lineages, op_error)` (`Controller.mqh:910`) with the retained
(confirmed-policy) lineages. The fresh cursor has `m_active_index=0`
(`OperatingClock.mqh:1788`, constructor; `:1412`, reset). For the batch's
only record (sequence 1, quote, fixture lineage id), `FoldOne` computes
`RoleOf` (`OperatingClock.mqh:1444-1452`):

- not `candidate-`/`transition-` prefixed;
- lineages are non-empty, so the pre-ROUND20 "learn" branch is unreachable;
- `lineage == lineages[0].id` is **false** (unconfirmed vs confirmed digest);
- the frozen loop (`i < m_active_index == 0`) is empty;
- hence role = `"unknown"`.

`FoldOne` then refuses at `OperatingClock.mqh:1512`:

```mql5
if(role=="unknown") return AZFail(error,"operating_replay_lineage","proof record binds no retained lineage");
```

That is the exact Windows code. The two other `operating_replay_lineage`
sites do not apply here: `:1232` (full-replay lease coverage binding)
requires a lease record, and `:1561` (active lineage anti-aliasing)
requires a lease record; this batch is quote-only, so neither is reached.
`staged_seq=1` (the frame) meets `committed_seq=0` (the empty retained
proof head) simply because this is the **first** operating frame after a
policy authorization that committed a lineage but no proof records yet —
the expected phase-2 shape, not evidence of a skipped commit step. No
commit step is missing: the policy commit is proven by the passing tip
assertion, and the proof batch is published by the fixture itself into the
controller's owner directory, which is the directory Timer's proof store
reads.

### 2e. Why the independent head verification passed anyway

`clock_recovery_fixture_head_verified` (`ControllerCases.mqh:941`) passed
because it is self-consistent, not because the lineage was right:

- The writer's `Begin` with no latest head present returns READY
  immediately (`OperatingClock.mqh:2234`, `BeginStep`) without
  checking lineage ids against policies, and `CommitInner` checks
  sequence, chain, binding, digest, and kind — never lineage
  (`OperatingClock.mqh:2280`, `CommitInner`). The foreign id therefore sails into the
  store unchallenged.
- The independent check `rec_cursor.ResetAndVerify(rec_head, rec_store,
  rec_lineages, error)` is handed the **same** wrong `rec_lineages`, so
  `RoleOf` matches, the quote folds as active, and the empty coverage
  verifies. A check that verifies a batch against the batch's own claimed
  lineage cannot detect that the lineage is foreign to the consumer.

This is a fixture self-consistency trap, not a validation hole: the
consumer-side Timer check (which uses the retained lineages, not the
batch's claimed ones) is exactly the layer that caught it.

## 3. Repair (fixture only, production untouched)

### Before (old `ControllerCases.mqh:901-904`)

Recomputed the lineage id from the unconfirmed local policy copy (see §2b).

### After (new `ControllerCases.mqh:902-926`)

```mql5
// ROUND23 Item 5 FIX: the producer fixture MUST publish under
// the lineage the consumer actually retained, read back from the
// committed journal tip above (tip1), NOT recomputed from the
// local pre-Confirm policy copy. ... (full comment in source)
// Taking tip1.lineages[0] wholesale makes divergence
// structurally impossible: tip1 is the journal-trailer checkpoint
// adopted as m_operating at the policy Confirm commit, so its
// lineage id is byte-identical to the retained lineage Timer
// validates against. No validation code is touched. ...
string rec_lineage_id=""; bool rec_id_ok=ArraySize(tip1.lineages)==1;
if(rec_id_ok) rec_lineage_id=tip1.lineages[0].id;
AZClockLineage rec_lineages[]; ArrayResize(rec_lineages,1);
if(rec_id_ok) rec_lineages[0]=tip1.lineages[0];
```

Downstream uses are unchanged and now carry the correct id:
`rec_record.lineage_id=rec_lineage_id` (`:931`), `rec_writer.Begin` /
`rec_cursor.ResetAndVerify` use `rec_lineages` (now the committed lineage).
`controller_policy` itself is **not** mutated, so the later policy-2
proposal construction (which copies it and explicitly sets
`confirmed=false` before Stage, as the self-confirm refusal requires) is
unaffected.

A stale comment in the same block was also corrected: it claimed Timer's
cursor computes "under its empty checkpoint lineages (a quote folds in
learn mode)". Since ROUND20 Item 3 (F2a) the checkpoint lineages are not
empty and learn mode is unreachable in Timer; the comment now reads
"under the retained policy-1 lineage (a quote folds as an
active-lineage record)". Comment-only; no assert or behavior change.

### Why this repair is legitimate

- The producer fixture is supposed to simulate a service that read the
  committed authority (the exported policy / journal tip) and published
  evidence under it. Publishing under the read-back committed lineage is
  what a genuine producer would do; recomputing an id from a stale local
  copy is what a hand-built fixture did. The fix aligns the fixture with
  the producer contract instead of relaxing the consumer's check.
- Fail-closed: if the tip carried anything other than exactly one lineage,
  `rec_id_ok` is false, `rec_setup` is false, and the existing
  `clock_recovery_fixture_head_verified` assert fails instead of
  publishing under a default lineage. No silent fallback exists.
- The fix changes only what the fixture *presents* (the record's lineage
  id and the verification lineages). It does not change what any
  validation *accepts*.

### Why lineage validation is unweakened

No production file was changed at all (verified: the only source edit is
`mt5/Tests/AZ03/ControllerCases.mqh`, a test fixture). In particular,
these validation sites are byte-identical to the ROUND22 head:

- `OperatingClock.mqh:1444-1452` (`RoleOf`): active/frozen/unknown
  classification unchanged; a lineage id that is not the retained active
  id (and not a prior frozen id) is still `"unknown"`.
- `OperatingClock.mqh:1512` (`FoldOne`): an unknown lineage still refuses
  with `operating_replay_lineage`, exactly as before.
- `OperatingClock.mqh:1560-1561` (lease anti-aliasing) and `:1232`
  (replayed-coverage lineage binding) are untouched.
- `Controller.mqh:592,611` (confirmed-policy lineage installation) and
  `Controller.mqh:892,910,914` (phase selection, Advance call, diagnostic)
  are untouched.

Consequence: after this fix, a genuinely foreign lineage (any id other
than the committed `lineage-1-SHA256(confirmed policy-1)`) is still
refused at the same site with the same code. The only lineage that newly
passes is the committed one — which is precisely the lineage the check is
defined to accept. The expected post-fix Timer path is: quote folds as
active, empty coverage matches the staged frame coverage,
`proves_ok=true` via the `m_operating.proof_head.last_sequence==0`
branch (`Controller.mqh:932`), the adopted checkpoint is staged as the
journal trailer, the commit sets `service_sequence=1`, and
`clock_recovery_timer_accepts_operating_frame` passes. Windows must still
prove this by running it (§7); it is a prediction from the code path,
not a Linux observation.

### Explicit non-finding: no genuine product defect

The Timer path does **not** mis-present a committed frame. It passes the
retained lineages, the frame's own head, and the frame's coverage to the
cursor exactly as designed, and the cursor refuses a record whose lineage
id differs from every retained lineage — the behavior the anti-aliasing
design requires (a bare policy id must not alias a digest-qualified
lineage). Production is therefore left untouched, as the task requires
absent proof of a product defect.

## 4. Scoping distinction: NOT the post-authorization policy-2 / operating-home design issue

This Timer failure **precedes** the policy-2 recovery proposal and is
unrelated to the already-carried design issue:

- **This item (closed in code, pending Windows proof):** the *first*
  Timer call, *before* any recovery proposal exists. The recovery
  proposal (`proposal`, policy-2) is built only after the Timer assertion
  (`ControllerCases.mqh:955+`, after the `:954` Timer assertion). Its only actors are policy-1,
  the committed policy-1 lineage, and one quote record. The defect is a
  one-field fixture mismatch (`confirmed`) inside the policy-1 lineage
  derivation.
- **Carried-OPEN design issue (ROUND21 §3, still OPEN with the design
  owner, untouched here):** what happens *after* authorization on an
  operating home — whether a second lineage may be appended to the
  retained lineages (operating-home lineage append vs refuse) and the
  transition-commit method for the policy-2 recovery. That is the
  `Controller.mqh` comment at `:605-608` ("appending a second lineage
  there stays a design-owner decision (carried-OPEN), not done here")
  and the `AZClockRecoveryStageWithCheckpoint` path used by the later
  `clock_recovery_confirm_success` step. It concerns policy-2 lineage
  installation during recovery Confirm, not policy-1 lineage matching
  during Timer replay.

The design issue was **not** used as an explanation for this failure, and
nothing in this fix touches, pre-empts, or ratifies it. The later recovery
assertions passing on Windows does not close it either; it remains OPEN
with the design owner exactly as carried.

## 5. OPEN evidence gaps (explicitly NOT closed by this fix)

These gaps were noted in CONTINUE-HERE-ROUND23 §5 and remain **OPEN**.
This item implements none of them; they are listed here so they are not
silently bundled into the Timer fix:

| Gap | Status |
| --- | --- |
| Before/after journal-sequence invariance across the recovery Timer + Confirm sequence | OPEN — no new assertion added |
| Before/after record-digest invariance across the recovery Timer + Confirm sequence | OPEN — no new assertion added |
| Exported policy content checks (the committed `clock-policy.bin` bytes for the recovered policy) | OPEN — no new assertion added |
| Exported authority content checks (the `clock-policy-authority.bin` descriptor: sequence, generation, record digest naming the recovery tip) | OPEN — no new assertion added |

The currently passing assertions (`clock_recovery_confirm_success`, the
`[policy-1, policy-2]` checkpoint assertion
`round20_item3_recovery_checkpoint_lineages_committed`, stale refusal,
pending-order refusal) do **not** prove the four checks above, and this
report does not claim otherwise. Closing them needs new assertions (and,
for the exports, reads of the post-recovery policy/authority files) in a
separate item.

## 6. Assert counts and `suites.json` disposition

- File touched (source): `mt5/Tests/AZ03/ControllerCases.mqh` only.
- Comment-stripped literal `AZAssert(` count in that file: **188 before,
  188 after** (raw count likewise 188/188). The edit changes statements
  and comments only; no assert was added, removed, moved across a loop
  boundary, or renamed. The `clock_recovery_timer_accepts_operating_frame`
  assert itself is unchanged (moved from line 932 to 954 only because the
  fix comment block above it is longer).
- `mt5/Tests/AZ03/suites.json` was **not modified**: it is byte-identical,
  git blob SHA-1 `4db82da2c87bcf54e2e8472278fb2513f17a1281`, SHA-256
  `ed4ab26c5a4f445162c59492c90da14e89f5084d7a68066b1529314ff6b25d9c`,
  controller `case_count` 338, registry total 3720 across 22 suites.
- No `suites.json` update was made and none is needed: the count did not
  change, so no derivation-to-a-pin was performed.
- No Python file was touched, so no Python mirror was updated. This is
  correct: no native behavior mirrored in Python changed (the policy
  encoding, including the trailing `confirmed` boolean, is already
  mirrored in `src/az03_native/service_contracts.py`
  `_enc_lease_policy`, and production encoding is untouched). Scoped Ruff
  therefore does not apply (no Python file touched).

## 7. Python verification (Linux)

Run on this Linux machine (native cannot run here — see §8):

- `tests/test_az03_native_controller.py`,
  `tests/test_az03_native_controller_recovery_p2p4.py`,
  `tests/test_az03_native_clock_adoption.py`,
  `tests/test_az03_native_clock_producer.py`,
  `tests/test_az03_native_clock_producer_extra.py`,
  `tests/test_az03_native_operating_certification.py`,
  `tests/test_az03_native_activation.py`:
  **127 passed, 1 skipped**, exit 0.
- Registry pin checks: `tests/test_az03_native_runner.py -k
  clock_registry`: **3 passed**; `tests/test_az03_native_controller_p4_diag.py`:
  **6 passed** (pins controller 338 / registry 3720).
- `data/processed/nas100.sqlite` SHA-256 before and after all runs:
  `89660043f2082f7c917bf3acbd245cc1bc69f049d28b603533922510c5a096b2`
  — unchanged; no `-wal`/`-shm` sidecars were created or left behind, so
  no restore was needed.

## 8. Native status: NOT RUN on Linux — Windows verification still owed

This Linux machine has no Windows, MT5, MetaEditor, PowerShell, Wine,
runner, or private state. **No native suite was run here, and no skipped
native run is reported as PASS.** The fix above is a code-level repair
with a traced code path; closure requires Windows evidence.

Windows must, on the returned head:

1. Recompile EA, service, and common harness (0 errors / 0 warnings) and
   rerun the **controller** suite.
2. Confirm `clock_recovery_timer_accepts_operating_frame` now **passes**
   (previously failed with `timer_advance_error phase=2
   code=operating_replay_lineage staged_seq=1 committed_seq=0`).
3. Confirm no regression in the neighboring recovery assertions in the
   same case: `clock_recovery_fixture_head_verified`,
   `clock_recovery_short_root_home_fits_bound`,
   `clock_recovery_confirm_success`,
   `round20_item3_recovery_checkpoint_lineages_committed`,
   `clock_recovery_confirm_stale_refused_without_mutation`, and
   `clock_recovery_pending_order_refused_without_mutation`.
4. If the Timer assertion still fails, capture the new diagnostic line
   (phase/code/staged_seq/committed_seq) and any `advance_manifest` /
   `advance_chain_end` lines — do not re-attribute it to this lineage
   mismatch without that evidence, since the lineage presented is now
   the committed one.

## Files changed

- `mt5/Tests/AZ03/ControllerCases.mqh` — fixture only: lineage
  derivation at new lines 902-926 (old 901-904), stale learn-mode comment
  corrected at new lines 895-898. No production file, no Python file, no
  `suites.json` change.
- `docs/handoffs/2026-10-28-az03-native/continuation/round23-item5-report.md`
  — this report.
