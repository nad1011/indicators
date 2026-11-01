# ROUND20 Item 2 FIX RE-REVIEW — independent verification of the FAIL remediation

**Verdict: FIX ACCEPTED (Item 2 may proceed)**

This reviewer did NOT implement or fix this work. Every material claim
in `round20-item2-fix-report.md` was recomputed, re-read, or re-run
below; nothing material is taken on the fix worker's word. The two
FAIL items from `round20-item2-review.md` (Critical suites off-by-one;
Important I1 diagnostic) and the Important I2/I3 items and Minors
M1/M2/M3 from the brief are all verified as fixed. No new FAIL item
was found. Two reading-guide clarifications for the Windows lane are
recorded in §2.4 — they do not require a further code change.

**All native cases are NOT RUN here and compilation is unproven here**
— code-level review only, not Windows/MT5 proof. No native case is
marked passed. Live stays disabled, production stays Observe-only.
Status unchanged: `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.

## 0. Method and limits

- Read in order: `round20-item2-review.md` (original FAIL),
  `round20-item2-fix-report.md` (fix note),
  `round20-item2-report.md` (implementer report, for context).
- Tree: `~/workspace/az03/d4f497c/` only; older trees untouched.
- This reviewer edited no source or test file; this review file is
  the only file written.
- Limits stated honestly: (a) this tree has no `.git` metadata, so
  "unchanged" is verified by present-code structure, names, and
  count arithmetic, not by a diff against a pre-fix snapshot;
  (b) the full services-suite execution count is the Windows
  runner's count, not something recountable on Linux — §1
  adjudicates the services delta on the evidence available
  (old registry, new literals, single-execution proof);
  (c) "no other suite value changed" is checked as delta
  arithmetic against the original review's stated pre-fix values
  (clock 95, services 368, total 3699) plus the named unchanged
  suites below, not by a baseline file comparison.

## 1. SUITES CORRECTION — CONFIRMED (total 3704, clock 96, services 372)

Method (same as the original review): comment-stripped `AZAssert(`
occurrences (block comments and `//` comments removed).

| Item | Recomputed here |
|---|---|
| `ClockIntegrationCases.mqh` literal (raw = stripped) | **95** (unchanged by the fix: no integration assert added or removed) |
| `ServiceRuntimeCases.mqh` literal (raw = stripped) | **175** (was 171; +4) |
| `ClockProducerCases.mqh` literal | 84 → registry 85 (unchanged, corroborates literal+1) |
| `ClockProvisioningCases.mqh` literal | 80 → registry 81 (unchanged, corroborates literal+1) |
| `suites.json` `clock_integration` | **96** = 95 literal + 1 harness |
| `suites.json` `services` | **372** = 368 + 4 |
| `suites.json` `controller` / `clock_producer` / `clock_provisioning` | 334 / 85 / 81 (unchanged, as claimed) |
| Sum of all `case_count` values in `suites.json` | **3704** (= 3699 + 1 clock + 4 services) |

`suites.json` carries no separate `total` field; "total 3704" is
the sum of its `case_count` values, recomputed from the file (the
naive sum over all integers is 3705 only because `smoke-red`
carries `expected_failures: 1`, which is not a case count).

Services arithmetic, adjudicated carefully as tasked: the old
services registry 368 was indeed NOT literal+1 (old literal 171
vs registry 368 — the suite aggregates several files), so 372 is
justified ONLY by the +4 delta with single execution. Both halves
check out:

- Exactly 4 new asserts, all in `AZOperatingLoopCases`
  (`ServiceRuntimeCases.mqh:453,455,458,463`):
  `round20_legacy_restart_home_provisioned`,
  `round20_legacy_restart_journal_absent_home`,
  `round20_legacy_restart_loop_configured`,
  `round20_legacy_restart_producer_not_restored`.
- Each executes exactly once: all four are straight-line calls in
  `AZOperatingLoopCases`, with no enclosing loop or conditional;
  `AZAssert` is a plain function taking a `bool`
  (`Assert.mqh:5`), so each argument is evaluated once; and
  `AZOperatingLoopCases` itself has exactly one call site
  (`ServiceRuntimeCases.mqh:931`, in the suite entry). The helper
  call inside the first assert likewise runs once. No other new
  assert name appears, and the literal delta is exactly +4, so no
  silent deletion or rename is hiding in the count.
- Therefore the correct services registry value is **372**, and
  the correct total is **3704**. No correction to the fix note's
  numbers is needed.

## 2. I1 DIAGNOSTIC — CONFIRMED (production prints, print-only, nonsecret, discriminating)

### 2.1 Placement and error-only property

Three prints, all on ERROR paths only:

1. `OperatingClock.mqh:1871` — `Advance` manifest gate: inside
   `if(!VerifyHeadBasics(head,error))`, further guarded by
   `error.code=="operating_head_digest"`, then the pre-existing
   `SetError(error.code); return m_status;` follows unchanged.
   Format: `stage=advance_manifest code=%s head_seq=%I64d
   walked_batches=%d pending_batch=%d`.
2. `OperatingClock.mqh:1973` — `Advance` fold-end check: inside
   the already-erroring chain-end branch (after all batches
   fold, `m_last_digest`/`m_next_sequence` mismatch), printed
   before the pre-existing `SetError("operating_head_digest")`
   and return. Format as (1) with `stage=advance_chain_end`
   and the code fixed to `operating_head_digest`.
3. `Controller.mqh:871,876` — `TimerOperatingReplay`: phase
   captured into `replay_phase_before` BEFORE the `Advance`
   call (the ERROR branch itself resets `m_replay_phase` to 0),
   then printed only in the
   `replay_status==AZ_CLOCK_REPLAY_ERROR` branch, before the
   pre-existing reason/phase-reset/return -1 lines.
   Format: `stage=timer_advance_error phase=%d code=%s
   staged_seq=%I64d committed_seq=%I64d`.

No gate, error code, return value, or control flow changed:
each print sits beside an error return that already ran, no
print is on a PENDING or success path, and the only new
statement besides the prints is the `replay_phase_before`
capture (a read of existing state, no branch affected by it).
The D1 guard is byte-identical in meaning (see §6).

### 2.2 No secret logged

Format arguments verified by reading each print: stage tag,
error code, head/frame sequences, walked-batch count
(`ArraySize(m_walk_batch_counts)`), pending-batch index,
phase, staged/committed sequences. No digest VALUE, payload
byte, binding, path, account, key, nonce, or challenge appears
in any format argument — `m_walk_batch_shas` and
`last_digest` are never passed. Sequences, batch counts, and
phase are fixture/service sequencing, not secrets. This matches
the original review's §9 item 2 constraint (stage tag, error
code, walk/batch position only).

### 2.3 The three stage tags genuinely discriminate the cases claimed

- `advance_manifest` vs `advance_chain_end`: manifest gate
  (`VerifyHeadBasics`) vs fold-end chain-end check — the two
  `Advance` sites that share `operating_head_digest` on the
  Timer path. A blocked Timer assert with the manifest line is
  a manifest failure; with the chain-end line and no manifest
  line, a chain-end failure.
- `timer_advance_error` with neither `Advance` line: the
  `operating_head_digest` came from a site other than those two
  `Advance` checks on the Timer path (snapshot-load decode,
  phase-0/phase-1 proof stages, `ResetAndVerify` final check
  reached via the empty-head path, or `ProvesCoverageAdvance`
  surroundings) — reported with its error code, so it is not
  confused with the two `Advance` stages.
- Phase 1 vs 2: phase is set in the phase-0 block
  (`Controller.mqh`, phase 1 iff the committed proof head is
  non-empty, else 2), and `step_head` is the committed head in
  phase 1, the staged head in phase 2 — so phase 1 =
  committed-head replay, phase 2 = staged-head replay, exactly
  as claimed. Capturing it before `Advance` is necessary and
  correct, because the ERROR branch resets the phase to 0.

### 2.4 Manifest-exclusion argument: honest and complete (with two reading notes)

The fix note §2.4 corrects the implementer report's overclaim
in the fix note itself (the report file is not rewritten — see
§5): snapshot corruption was NOT ruled out by the component
tests, because those tests never run `VerifyHeadBasics` on a
snapshot-loaded head. The Timer-path-only manifest failure
therefore remains a live alternative, not an identified defect,
and the stage tag is the instrument that settles it on the
re-run — provided the Windows lane reports, per failing Timer
assert, which stage tag fired (and its code). That is honest,
and it is complete as to what the original review required
(§9 item 2): it settles manifest vs chain-end vs
outside-those-two-sites for the `operating_head_digest`
residual. It does not, by itself, identify WHICH manifest
field corrupted if `advance_manifest` fires — that follow-up
belongs to the Windows lane after the tag is reported, not to
another FAIL item here.

Two reading-guide clarifications (not required changes, the
Windows lane should just apply them):

- The guide is sound for the `operating_head_digest` question.
  For NON-`head_digest` codes, a timer-only line does NOT prove
  "outside `Advance`" in the strict sense: fold/batch/decode
  errors inside `Advance` also have no print and surface only
  via the timer line. The timer line always carries the code,
  so the lane must report code + tag together, never tag alone.
- If a Timer failure occurs before `Advance` (phase-0 Accept
  or proof-store Configure), no timer line prints at all. The
  lane should report that absence too, rather than treating
  "no tag" as a fourth stage.

## 3. I2 COVERAGE — CONFIRMED (genuine minting path, correct fail-closed expectation)

### 3.1 The helper genuinely exercises the production minting path

`AZRound20LegacyRestartHome` (`ServiceRuntimeCases.mqh:363-385`,
zero `AZAssert` calls inside — the one grep hit in that range
is a comment line after the helper) provisions a fresh home
with magic `9836` (verified: that literal appears nowhere else
in these cases, so no collision with the 9817/9818/9819/9821
homes) and drives one legacy Loop pair through a real
`CAZServiceLoop` with NO observation source bound — so Step
takes the legacy pair-wide sample flow, not the per-request
producer path. The second Step reaches
`TryOperatingAcquire` (`Services/Loop.mqh:1514`, called when
the policy is loaded and the second sample completes the
pair), and the helper's return conditions pin exactly the
mint's success outputs: lease id
`az03-clock-lease-<utc0>-policy-1`, exactly 1 coverage row,
head last sequence 6, and `OperatingLeaseValid()`. This is
the same Step pattern as the pre-existing
`operating_loop_pair_publishes_frame` assert — not a fake,
not a hand-built stream. The minting loop/producer are
destroyed on return, releasing the journal session, so the
caller can delete `journal.bin` (as the restart block does).

### 3.2 The fail-closed outcome is the correct expectation, not a weakened one

`round20_legacy_restart_producer_not_restored`
(`ServiceRuntimeCases.mqh:463`) requires: restart Step returns
true AND `ProducerConfigured()==false` AND
`LastError()=="operating_http_proof"` AND coverage fails.
Each conjunct is production-correct:

- Step true is pre-existing Loop semantics, not a dodge:
  `Step` returns true at its tail (`Loop.mqh`, tail `return
  true`) and records producer-step failure only in
  `m_last_error` — verified in the clock-action block, where a
  failed producer step sets `m_last_error` and retries after
  60 s rather than failing Step.
- `operating_http_proof` is the correct FIRST refusal: the
  restart loop binds the never-quoting source with the policy
  loaded, so Step takes the producer path into
  `ConfigureProducer`, whose writer `Begin` + restore cursor
  fold the legacy single batch; the fold enclosure check
  (`OperatingClock.mqh:1544`) requires
  `before.observed_uptime_msc <= request_start_uptime_msc`,
  but the stored proofs carry the shared fake transport's
  hardcoded 0/1 windows (`FakeTransport.mqh:28`,
  `CAZRuntimeTransport` extends `CAZFakeTransport` at
  `ServiceRuntimeCases.mqh:18`) while bracketing quotes carry
  real uptimes — so the enclosure fails before any lease-fold
  question arises. Pinning `operating_http_proof` (rather than
  a vague refusal) is therefore the strong expectation, and if
  the restart fails earlier for another reason the assert
  fails fail-closed instead of masking.
- Journal deletion first (assert at :455) means
  `ConfigureProducer`'s journal-tip branch is skipped
  (`Loop.mqh` journal-absent branch sets the verified flag
  false), so the journal-tip path cannot mask the replay
  refusal — as the fix note claims.

### 3.3 Nothing weakened, minting path untouched

Both r18 restart asserts keep name and meaning verbatim
(`ServiceRuntimeCases.mqh:433-434`, same conjuncts as the
original review §4). `Services/Loop.mqh` carries no
"ROUND20 Item 2 FIX" marker — the only production files with
fix markers are `OperatingClock.mqh` and `Controller.mqh`
(diagnostics only). The carried-OPEN stands and is correctly
restated in the fix note: the restart asserts as a whole must
still not be reported as proving production service restart
until `TryOperatingAcquire` is retired or upgraded.

## 4. I3 DE-FRAGILIZATION — CONFIRMED (real pacing change, budget untouched, slack plausible)

- Pacing change is real, read in the loop
  (`ClockIntegrationCases.mqh:542-551`): after each
  non-adopted Timer call the loop reads the service
  component's status and settles 50 ms (busy-wait to
  `GetTickCount64()+50`) ONLY if the status is NOT
  `waiting`. While blocked on the marker refusal or a
  discarded fresh attempt, settling spans the 1000 ms
  service throttle exactly as before; once a call reports
  `waiting` (`operating_replay_pending`), replay is stepping
  and further Timer calls step it even while throttled —
  verified in `Controller.mqh` Timer
  (`service_due || m_replay_phase!=0` gates
  `TimerOperatingReplay`, and PENDING maps to status
  `waiting`, not `blocked`).
- The 3000 ms budget is untouched: produced-freshness
  `now-frame.produced_uptime_msc>3000` still stands at
  `OperatingClock.mqh:492,603`, and the fixed 600/300/3000
  policy limits at `:629-630`. No throttle, freshness, or
  agreement constant was changed in the loop edit.
- Same assert, same target: `sectionB_timer_marker_restored_adopts`
  still requires adoption to sequence 3 / frame-3 digest with
  the same 50-call bound (loop condition and assert at
  `:551`); only the pacing inside the loop changed.
- New slack figure is plausible from the code, not merely
  asserted: ~20 spinning iterations × 50 ms ≈ 1000 ms to
  cross the throttle, then 12 stepping calls that are
  CPU-only Timer calls (no settle, no sleep) — so a commit
  near produced+1150–1200 (throttle crossing plus stepping
  and commit) is a reasonable estimate, leaving ~1800 ms to
  produced+3000, versus ~1850/1150 ms before. It is an
  estimate, not a measurement: native cases are NOT RUN, so
  the Windows lane must still report the actual commit-time
  offset, as the fix note itself requires. Failure mode
  remains fail-closed (`Accept` freshness refuses, assert
  fails, nothing masked).
- M2 comment corrected in place: the restored-loop comment
  now states phase 1 (11 calls over the frame-2 head from the
  Reset cursor) + phase 2 (1 call) = **12** stepping calls,
  explicitly "NOT the 13 calls a direct scratch over the
  frame-3 head would take" — verified in the comment text
  above the loop.

## 5. MINORS — ALL CONFIRMED

- **M1 — correct, and the implementer report was not
  rewritten.** `Advance` returning READY means the cursor
  verified the head; it commits nothing. The journal commit
  happens in `Controller.Timer` only when
  `m_replay_needs_commit` is set (`Controller.mqh:939`
  trailer staging, `:1012-1014` commit, `MarkAccepted` only
  after the commit). The fix note's corrected sentence
  ("walk last, walk middle, walk first + fold first, fold
  second, fold third + READY", 5 calls, commit as a separate
  Timer step afterwards) is accurate. Verified by grep that
  `round20-item2-report.md` still contains the old wording
  ("READY + commit" at :52, "ruled out as the mechanism" at
  :62, "13 calls: walk 7 + fold 6" at :273) — the corrections
  live in the fix note only, as the brief required.
- **M2 — corrected in place** (see §4, comment now says 12).
  The report §3 sentence is corrected by the fix note, not by
  editing the report — consistent with the brief.
- **M3 — ADJUDICATED: both counts are correct; neither is
  wrong or misnamed.** Native and mirror genuinely differ in
  BOTH fixture size and pass structure:
  - Native: 3-batch, 10-record frame-1 head (pair 7 + seed 1
    + step 2). The native cursor walks backward one batch per
    call (3 walks) and folds forward one batch per call
    (3 folds), with the last walk call also folding the first
    batch — 3 + 3 − 1 = **5 calls**, pinned by
    `round20_item2_advance_scratch_multibatch_reaches_ready_in_five_calls`
    (`ClockIntegrationCases.mqh:580`, `r20_calls==5`). The
    name is correct.
  - Mirror: `_adopt_setup` head verified empirically in this
    review by walking its batch chain: **4 batches, 12
    records** (pair batch 7 records + three poll batches of
    1, 2, 2 records). The mirror's `_set_target` walks the
    chain on raw bytes only in the first call (headers, no
    decode), and each `_process` call decodes AND folds
    exactly one batch (`clock_producer.py:936-937`,
    `_process` docstring) — so a fresh cursor reaches READY
    in exactly **4 calls**: `[PENDING, PENDING, PENDING,
    READY]`, now asserted exactly by
    `test_round20_item2_scratch_advance_resumes_to_ready`
    with a docstring stating the 4-vs-5 distinction
    explicitly. The mirror test's name contains no count, so
    it is not misnamed either.
  - Conclusion: the fix worker is right that pinning five in
    the Python test would have fabricated precision. Do not
    cite the Python test as the native 5-call proof; it pins
    the mirror's own 4-call contract for the same resume
    semantics. This is a PASS, not a finding.

## 6. D1/D2/D3 NOT reworked — SPOT-CHECKED

- **D1 guard:** `OperatingClock.mqh:1889-1890` reads
  `if(!m_has_verified && (!m_has_target ||
  !HeadEqual(head,m_target_head))) BeginScratch(head);` —
  the same condition as the original review §2 (line numbers
  shifted by the I1 diagnostic comments, meaning identical).
  The D1 regression assert (exactly 5 calls) is present
  verbatim, and the non-scratch verified-prefix restart at
  `:1940` is unchanged pre-existing behavior.
- **D2 fixture structure:** all five changed/kept asserts from
  the original review §3 are present with the same names and
  targets: stale-challenge refusal (`:381`), preserved
  mapping (`:382`), bounded ready with sequence 2 / frame-2
  digest (`:445`), marker refusal (`:512`), restored adoption
  (`:551`), checkpoint retargeted to frame 3 (`:566`).
- **D3 helper:** `AZRound18RestartHome` is present with the
  per-request pair + seed + step structure, 1 retained row,
  head sequence 10, and both r18 restart asserts unchanged
  (see §3.3). No production file was modified except the two
  diagnostic placements.

## 7. Focused re-run — RE-RUN BY THIS REVIEWER (matches the fix note)

All with `PYTHONPATH=src`, in `~/workspace/az03/d4f497c/`:

- `tests/test_az03_native_clock_adoption.py` +
  `tests/test_az03_native_clock_producer.py` +
  `tests/test_az03_native_clock_producer_extra.py`
  (combined focused run): **77 passed, 0 failed, 0 skipped**
  (adoption 41, producer + producer_extra 36).
- New Python test individually
  (`test_round20_item2_scratch_advance_resumes_to_ready`):
  **1 passed**.
- Scoped Ruff (`python -m ruff check
  tests/test_az03_native_clock_adoption.py` — the only Python
  file the fix touched, per its §7 inventory): **all checks
  passed**.
- No failure to classify: there were no failures, skips, or
  collection errors in this focused set. The full pytest suite
  was not run and is not claimed (environmentally blocked
  elsewhere, as in the original review). `__pycache__`
  directories created by this reviewer's runs were removed
  afterwards.

## 8. Guard audit (spot-checked, no loosening found)

Intact in the current code: 258 bound, 600/300/3000 policy
limits, 2000 ms agreement, `release_producer_unavailable`,
Tester-only EffectiveLive gating, 1 GiB / 1048576-record /
256-record batch bounds. No error-code string was added,
removed, or changed in production code (the only new
`operating_head_digest` literal occurrences are the diagnostic
format argument and its comment, not a new refusal site).
No private content was found in the fix's files by the
pattern of §2.2 (no payloads, bindings, paths, accounts,
keys, or digests logged or written).

## 9. Carried-OPEN (unchanged by this fix, not FAIL items)

Production `TryOperatingAcquire` retirement/upgrade
(service/design owner); the I1 residual still awaits the
Windows re-run's stage-tag report (per failing Timer assert:
tag + code, plus absence-of-any-line where applicable, plus
the restored loop's actual commit-time offset); wrapped-head
768/48h decision; native ceremony/export gaps; Windows final
closure, installer/monitor, operator Import/Commit, trust
ceremony C1–C8, final freeze/review/certificate, and the
user's Live decision — all still pending, none part of Item 2.
The Windows lane must still confirm the D1 5-call adoption,
the renewal/marker timelines, and the de-fragilized restored
loop on real MT5 — this review is code-level only.
