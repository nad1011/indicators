# AZ03 ROUND14 — Short re-review of the Task B fix ONLY

- Base: `1fee1330b9ae42e6d9ed34d36ef928b798b5ef80`, branch `feature/az03-native-mql5`, repo `nad1011/indicators`.
- Re-reviewed: `continuation/round14-taskB-fix-report.md` (fix claims) against the FAIL review
  `continuation/round14-taskB-acquisition-writer-review.md` (C1 Critical, I1–I5 Important).
- Reviewer role: REVIEW ONLY. **No source, test, or registry file was modified. Nothing was
  pushed. No Live, no MT5, no Telegram, no production attach, no migration commit, no
  private state, no private values anywhere in this review.**
- **All native cases remain NOT RUN.** This machine has no MT5/MetaEditor; every native
  verdict below is code-reading only and must never be called passed. Windows must still
  re-run the `clock_producer` suite.

## Verdicts

### C1 — FIX ACCEPTED (in code; Windows confirmation still required)

- `mt5/Include/AZ03/Services/ClockProducer.mqh:351-353`: renewal branch now computes
  `quote_utc_old = quote.server_msc - (long)m_old_lease.offset_seconds*1000` and compares
  `q_old = quote_utc_old - derived_old` with the `<= 2000` tolerance unchanged.
- `mt5/Include/AZ03/OperatingClock.mqh:1312-1314`: cursor split exception now computes
  `tq_utc = tq.server_msc - (long)nl.offset_seconds*1000` and compares `dq = tq_utc -
  predicted`, tolerance `<= 2000` unchanged.
- Sweep of the renewal-split paths found no remaining direct server-vs-UTC comparison:
  normal poll path (already UTC-converted), seed historical overlap, gap/duplicate checks,
  and step-row bounds are server-vs-server or UTC-vs-UTC; runtime freshness converts to
  UTC before comparing; candidate fit adds `off*1000` to the prediction, i.e. correct by
  construction; `FoldStepRow`'s only other time comparisons use server seconds or UTC
  row fields. The fix matches the Python mirror's UTC comparison.

### I1 — FIX ACCEPTED

- `src/az03_native/clock_producer.py` `ProofWriter.commit` now implements the native
  two-pass full-total formula: provisional head encoded to learn the wrapped head size,
  then `new_total = retained − old_pointer + 2×len(wrapped_head) + batch_bytes +
  artifact_bytes`, capacity-checked against 1 GiB **before** any flush write, then the head
  re-encoded with `new_total`. Artifact bytes are counted unconditionally per commit, as
  natively (fail-closed overcount on repeated identical artifacts, same direction).
- Cursor: `_set_target` refuses `retained_byte_count > 1 GiB` with
  `operating_proof_capacity`; `_finish` keeps exact record-count equality but checks bytes
  only against the 1 GiB bound — no exact batch equality remains.
- New test `test_native_style_head_accepted_by_python_cursor` feeds a full-total head and
  asserts READY with error ≠ `operating_head_count`; booted head total is **8054** exactly
  as claimed, and a head of `1 GiB + 1` still returns ERROR / `operating_proof_capacity`.

### I3 — FIX ACCEPTED

- Independently recomputed with hashlib: SHA256 of
  `1700010799|1700010800|1700010800|1700010802` =
  `9ea6db2a914656496d6ef2a292680c68dcab2f7abd07df8c13cf5fc420cb8641` — exact match
  with the pinned digest.
- Python `quote_sample_digest` now joins `str(q["server_msc"] // 1000)` for the four
  acquisition quotes. Native anchor confirmed independently: `AZClockAcquisitionQuoteDigest`
  takes broker seconds, and both native call sites pass `server_msc/1000`.
- Plan/design spot-check: the repair plan contains no `quote_sample_digest` hit and no
  `millisecond` hit, and the operating-clock design spec contains no quote-sample-digest
  hit — no millisecond specification for this digest was found, so the fix's STOP
  condition does not trigger. New test pins the lease digest to the recomputed constant.

### I4 — FIX ACCEPTED (in code; one pre-existing Windows-lane caveat, unchanged)

- New `AZClockLineageId` (`OperatingClock.mqh:241-244`) returns
  `lineage-<generation>-<policy_digest>` where the digest is SHA256 of the full encoded
  policy via `AZOperatingPolicyDigest`, binding build/reference/config/binding/history/
  generation/limits.
- Producer computes `m_lineage_id` in `Configure` (fails on digest failure, no silent
  fallback); all 9 lineage constructions across 7 producer sites use it; `Loop.mqh`
  `ConfigureProducer` builds the cursor descriptor id the same way. `lease.id`
  (`az03-clock-lease-<utc>-<policy.id>`) and `lease.policy_id` are deliberately untouched,
  as claimed.
- Cursor `FoldOne` active-lease branch refuses a lineage id that does not equal the
  digest-bound form for the retained policy with `operating_replay_lineage`; the check is
  gated on a retained descriptor being supplied, so the no-descriptor learned-active path
  is unchanged.
- Deliberately-unchanged generation-only sites confirmed as described and outside the Task
  B producer path: `Loop.mqh:321` (legacy pair-wide acquire) and `OperatingClock.mqh:2106,
  2178` (Task 4 recovery checkpoint construction).
- Frozen-step caveat (pre-existing, unchanged by I4, Windows-lane confirmation item):
  `clockprod_unaccepted_old_suffix_never_expands_frozen_lineage` still expects
  `operating_frozen_lineage`, but the step carries the retained (active) lineage, so by
  code-reading it reaches the step-row check rather than the frozen-role refusal — exactly
  as before the fix, since the lineage-value change does not alter the role path.

### I5 — FIX ACCEPTED (in code; Windows replace-behaviour confirmation still required)

- `PutBytesAtomic` (`OperatingClock.mqh:1815-1819`) no longer delete-then-moves: publish is
  a single `FileMove(staged, FILE_COMMON, final_path, FILE_COMMON|FILE_REWRITE)`, matching
  the `ServiceInputs.mqh:105,135` pattern including the `FILE_COMMON` source flag.
- Sweep: `grep FileDelete` over `mt5/` finds no production publish outside tests; the only
  hits are test setup/teardown deletions. Batch/artifact publishes go through the same
  fixed function and were already safe via early-return when the final exists.

### I2 — CONFIRMED OPEN DESIGN DECISION, nothing hidden

- No encoding, wrapper, bound, or capacity-test change was made to hide it: the capacity
  test still asserts only `raw_head <= 768` plus the wrapped 48 h total `< 1 GiB`, and the
  measuring function still documents the discrepancy honestly.
- Both totals confirmed by this reviewer's recomputation: plan total
  `172800×(4096+768) + 134217728` = **974,716,928**; wrapped total
  `172800×(4096+817) + 134,217,728` = **983,184,128**; understatement exactly
  `172800×49` = **8,467,200**; reserve remaining under 1 GiB on the wrapped total =
  **90,557,696**. I2 stays open for Task D / the Windows lane, and the capacity test may
  still not be claimed PASSED as specified under the stored-head reading.

## Reviewer's own counts (re-run, not copied)

- Command (from `~/workspace/az03/1fee133/`):
  `PYTHONPATH=src:tests python3 -m pytest -q tests/test_az03_native_clock_producer.py
  tests/test_az03_native_clock_producer_extra.py`
- Result: **36 passed, 0 failed, 0 skipped** (main file 32 including the 2 new tests,
  extra file 4). Fix claims of 36/0 confirmed.
- Mechanical recount (comment-stripped `AZAssert(` in `mt5/Tests/AZ03/ClockProducerCases.mqh`):
  **57** (raw count also 57; the 2 comment lines from the earlier review are gone/changed
  in this tree — the count itself matches). `suites.json`: `clock_producer` **57**,
  recomputed total **3530**, all other suites unchanged (controller 329, broker_sessions
  133, execution 234 match the previously recorded values). Fix claims of 57 / 3530
  confirmed. All 57 native cases remain NOT RUN.

## Scope discipline

- Confirmed: no Stage/Confirm/adoption/readiness/journal wiring was added
  (`MarkAccepted` remains cursor-state only); no trading-rule, limit, or frozen-byte
  change and no C1b codec change in the changed files; the changed-file set is the fix
  report's 7 files plus this review. **F2 (absent-optional divergence) still open**,
  still recorded as LIMITED in the Python module docstring.

## Task C proceed-or-wait

**Task C may now proceed on the fixed Task B code — to start, not to complete on native
evidence.** The code-level gate from the FAIL review is cleared: C1 is fixed at both
native sites and I1/I3/I4/I5 are fixed as specified. Hard preconditions before Task C
completes or relies on native behaviour: Windows must re-run the `clock_producer` suite
and confirm `clockprod_renewal_split_shared_quote` and
`clockprod_renewal_split_replay_ready` pass, the 3530 total with 0 failures, the
`FILE_REWRITE` pointer move behaving as a replace, and what the frozen-step case actually
returns. I2 and F2 remain open design decisions and must not be claimed resolved. The 2
Controller clock failures remain Task C's own scope and are not addressed here.
