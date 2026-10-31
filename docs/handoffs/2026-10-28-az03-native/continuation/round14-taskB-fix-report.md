# AZ03 ROUND14 — Task B FIX report (fix-only, after the FAIL independent review)

- Base: `1fee1330b9ae42e6d9ed34d36ef928b798b5ef80`, branch `feature/az03-native-mql5`, repo `nad1011/indicators`.
- Fixing: `continuation/round14-taskB-acquisition-writer-review.md` (verdict FAIL: 1 Critical + 5 Important).
- Worker role: FIX ONLY. **Nothing was pushed, no PR, no merge, no force-push, no Live, no MT5, no Telegram, no production attach, no migration commit, no private-state handling, no private values anywhere in this report.**
- **All native cases remain NOT RUN.** This machine has no MT5/MetaEditor; every native change below is code-reading only (brace/paren/bracket balance re-checked mechanically on all touched MQL files after stripping strings/comments: all 0). Native evidence must never be called passed; the Windows lane must re-run the `clock_producer` suite.
- Fixes applied: C1, I1, I3, I4, I5. I2 was NOT code-fixed, per instruction: it stays an open design decision (see §I2).
- No other scope changed: no trading rules, risk, 600/300/3000 limits, C1b codecs, clock-policy-v1 bytes, legacy codecs, or guard weakening. No Stage/Confirm/adoption/readiness/journal wiring was added (none exists in Task B; `MarkAccepted` remains cursor-state only). F2 (absent-optional divergence) remains open and untouched.

## C1 — Critical: native renewal-split prediction omitted the broker offset — FIXED

### What was wrong (verified by reading the cited code, not applied blindly)
- `mt5/Include/AZ03/Services/ClockProducer.mqh` (producer `Poll`, renewal branch): `derived_old` is a UTC prediction (`old.observed_utc*1000 + uptime delta`), but `q_old = quote.server_msc - derived_old` compared broker server time directly against it. At offsets 7200/10800, `|q_old|` is ~7,200,000 / ~10,800,000 ms, so `q_old <= 2000` could never hold: the producer always took the seed-only branch, dropped the shared interval at every renewal, and `clockprod_renewal_split_shared_quote` was expected to fail on Windows.
- `mt5/Include/AZ03/OperatingClock.mqh` (cursor `FoldStepRow`, split exception): same defect — UTC `predicted` compared against `tq.server_msc` without subtracting `nl.offset_seconds`.

### Change
- `mt5/Include/AZ03/Services/ClockProducer.mqh:351-353` (was :345-347): now computes `quote_utc_old = quote.server_msc - (long)m_old_lease.offset_seconds*1000` and compares `q_old = quote_utc_old - derived_old`. The `<= 2000` tolerance is unchanged, as are the half-open window checks on `derived_old`.
- `mt5/Include/AZ03/OperatingClock.mqh:1312-1314` (was :1299-1301): now computes `tq_utc = tq.server_msc - (long)nl.offset_seconds*1000` and compares `dq = tq_utc - predicted`. The `<= 2000` tolerance is unchanged.
- Old behaviour: split flag never true at either site; new behaviour: split is taken when the shared quote agrees with the UTC prediction within 2000 ms, matching the Python mirror (`to_utc_msc` vs `predicted`).

### Sweep of the renewal-split paths for the same kind of comparison (both files)
Checked and found correct, left unchanged:
- `ClockProducer.mqh:295-298` (normal poll path): already converts to `quote_utc_msc` before comparing against `derived` — the pattern the fix copies.
- `ClockProducer.mqh:305` (seed historical overlap): server seconds compared against historical-map server seconds — server-vs-server, correct.
- `ClockProducer.mqh:325,329` (backwards/duplicate checks): server-vs-server, correct.
- `ClockProducer.mqh:368` (step row bounds): server seconds, correct.
- `OperatingClock.mqh:434,448` (`CAZClockRuntime` freshness): already converts to `quote_utc_msc` before comparing against UTC `derived`, correct.
- `OperatingClock.mqh:1113-1114` (candidate fit): the prediction itself adds `off*1000`, so comparing server time directly against it is the UTC-converted comparison by construction — correct, and this is the fix the Task B implementer already had right.
- No other server-vs-UTC comparison exists in either renewal-split path.

### Test evidence
- Native: NOT RUN. Windows must confirm `clockprod_renewal_split_shared_quote` and `clockprod_renewal_split_replay_ready` pass (the review's gating condition for Task C).
- Python: the already-correct Python equivalent `test_renewal_split_shared_quote` still passes (see counts below); no Python change was needed for C1.

## I1 — Important: Python/native retained-bytes and head-count semantics diverged — FIXED (Python aligned to native)

### What was wrong
- Native writer counts the full total (`OperatingClock.mqh` writer formula: retained − old pointer + 2×wrapped head + batch + artifact bytes). Python writer counted batches only, and the Python cursor demanded exact batch equality (`operating_head_count`), while the native cursor checks only the 1 GiB bound. Reviewer proof: booted Python head retained 6410 vs physical 8054; a native-style head fed to the Python cursor returned ERROR / `operating_head_count`.

### Change (Python mirror only; native writer untouched)
- `src/az03_native/clock_producer.py` `ProofWriter.commit` (writer section, ~lines 518-550): replaced the batches-only preflight (`retained + batch bytes > 1 GiB`) with the native two-pass formula. A provisional head is encoded to learn the wrapped head size; then `new_total = retained − old_pointer + 2×len(wrapped_head) + batch_bytes + artifact_bytes`, capacity-checked against 1 GiB before any write; then the head is re-encoded with `new_total` as the published head — mirroring the native writer's own two-pass encode (including its digit-width approximation on re-encode, noted here, not hidden). Artifact bytes are counted unconditionally per commit, as in the native formula, so a repeated identical artifact overstates the physical total by that artifact's size in both languages (fail-closed, same direction as the native reviewer-noted minor overcount).
- `src/az03_native/clock_producer.py` `ProofWriter` docstring: now states the full-total semantics explicitly.
- `src/az03_native/clock_producer.py` `ReplayCursor._set_target` (~line 727): a head with `retained_byte_count > 1 GiB` now returns ERROR / `operating_proof_capacity` at target setup, mirroring native `VerifyHeadBasics`.
- `src/az03_native/clock_producer.py` `ReplayCursor._finish` (~line 892): replaced exact byte equality (`_processed_bytes != retained_byte_count` → `operating_head_count`) with the bound check only (`retained_byte_count > 1 GiB` → `operating_proof_capacity`). Record-count equality is still exact. `_processed_bytes` is still accumulated for instrumentation but no longer gates acceptance. No existing bound was weakened: the 1 GiB bound, the 1,048,576-record bound, and exact record-count equality are all retained.

### Test evidence
- New regression test `test_native_style_head_accepted_by_python_cursor` (`tests/test_az03_native_clock_producer.py:801`): boots the fixture producer, asserts `count_retained_bytes` total is exactly **8054** (the reviewer's physical number) and equals the writer head's `retained_byte_count`; feeds a head carrying that full total to the Python cursor and asserts READY with error ≠ `operating_head_count`; and asserts a head with `retained_byte_count = 1 GiB + 1` still returns ERROR / `operating_proof_capacity` (bound not weakened).
- Pre-existing `test_capacity_includes_all_heads_and_bodies` still passes (physical counting unchanged).

## I3 — Important: quote-sample digest unit mismatch (Python ms vs native seconds) — FIXED (Python to seconds)

### Plan-text check first (as instructed)
- The repair plan and the operating-clock design spec were searched for a millisecond specification for this digest: none exists. The plan/design name the digest fields but do not fix the quote-digest unit to milliseconds, so the STOP condition (plan specifies milliseconds) does not trigger.
- The native form is independently anchored: the native comment states the acquisition quote digest "binds all four acquisition quote broker seconds", the native per-request sample digests already use broker seconds (`before.server_msc/1000`), and the native case asserts SHA256 of `1700010799|1700010800|1700010800|1700010802` = `9ea6db2a…8641` (recomputed independently with hashlib during this fix: exact match `9ea6db2a914656496d6ef2a292680c68dcab2f7abd07df8c13cf5fc420cb8641`).

### Change
- `src/az03_native/clock_producer.py` (~lines 1569-1572, lease construction): `quote_sample_digest` now joins `str(q["server_msc"] // 1000)` for the four acquisition quotes instead of raw `server_msc`. Old behaviour: millisecond text, refused natively with `operating_lease_proof`; new behaviour: second text, byte-identical to the native `AZClockAcquisitionQuoteDigest` input. No native side changed; no frozen bytes involved (new Task B code only).

### Test evidence
- New test `test_acquisition_quote_digest_uses_broker_seconds` (`tests/test_az03_native_clock_producer.py:830`): asserts the booted producer's lease `quote_sample_digest` equals exactly `9ea6db2a914656496d6ef2a292680c68dcab2f7abd07df8c13cf5fc420cb8641`, the digest of the seconds text above (itself asserted equal to the same constant, so the pin is not self-referential to the producer's computation alone).

## I4 — Important: native lineage id was `policy.id`, not the plan's digest-bound form — FIXED

### What was wrong
- Native producer records carried lineage `m_policy.id`; Python uses `lineage-<generation>-<policy_digest>` (SHA256 of the full encoded policy). The native structural check verified id/generation/history/offset but not build/reference bytes, so two policies sharing those fields but differing in build/reference aliased to the same native lineage id, and cross-language streams failed lineage matching outright.

### Change
- `mt5/Include/AZ03/OperatingClock.mqh:241-244` (new helpers, placed directly after `AZOperatingPolicyDigest`): `AZClockLineageId(policy, id, error)` returns `"lineage-" + generation + "-" + AZOperatingPolicyDigest(policy)`; `AZClockLineageIdMatchesPolicy(lineage, policy, error)` compares against that expected form. The digest is SHA256 of the full encoded policy (same codec the Python `policy_digest` uses), so it binds `build_hash`, `reference_hash`, config id/version, binding, historical digest, generation, and the fixed limits.
- `mt5/Include/AZ03/OperatingClock.mqh:1386` (cursor `FoldOne`, active-lease branch): after the existing `AZClockLeaseStructural` check, the active record's lineage id must now equal the digest-bound form for the retained active policy, else `operating_replay_lineage`. This is how the structural check now includes build/reference bytes: the lease struct itself carries no build/reference fields to compare, and `AZClockLeaseStructural` already calls `AZClockLeasePolicyValid` (which enforces hex64 build/reference format); the lineage-digest equality is the check that binds the actual build/reference *values*. The check applies only when a retained lineage descriptor is supplied (the producer path); the learned-active path (no descriptors) is unchanged, and frozen leases remain chain-validated only, as before.
- `mt5/Include/AZ03/Services/ClockProducer.mqh`: new member `m_lineage_id` (:63), computed in `Configure` (:169) via `AZClockLineageId` (Configure fails if the digest cannot be computed — it cannot silently fall back to the old form). All 9 lineage constructions across 7 sites now use it (:264 pair batch loop; :315 seed; :336 duplicate; :361 renewal seed; :393 quote+step; :405 tentative view records; :420 coalesce). Deliberately NOT changed: `lease.id` (:243, `az03-clock-lease-<utc>-<policy.id>`) and `lease.policy_id` (:244) — those are lease identity fields, not lineage constructions, and the plan's lineage form does not rename them.
- `mt5/Include/AZ03/Services/Loop.mqh:794` (`ConfigureProducer`): the cursor lineage descriptor id is now computed via `AZClockLineageId` (ConfigureProducer fails on digest failure) instead of `m_operating_policy.id`. This is required for consistency: producer records and the descriptor the writer's `Begin` verifies against must agree, or every replay would refuse with `operating_replay_lineage`.
- `mt5/Tests/AZ03/ClockProducerCases.mqh`: new helper `AZCPLineageId` (:101, returns `""` on digest failure — in which case the producer-Configure assert would fail anyway, so failure still surfaces); `AZCPLineages` (:107) now sets the descriptor id from it; all 6 direct-commit lineage arguments that previously passed `"policy-1"` (:230 restart quote, :235 oversize quote, :381 coalesce, :417 frozen step, :473 big quote, :483 big coalesce) now pass `cp_lineage` (:154). The frozen-step case keeps its pre-existing path (digest lineage reaches the step fold exactly as the old id did); its expected code is unchanged (see caveat below). `policy.id` itself stays `"policy-1"` (:90) — only the lineage *use* changed.
- New native case `clockprod_lineage_digest_bound` (:156): asserts `cp_lineage == "lineage-1-" + AZOperatingPolicyDigest(policy)`, pinning the digest-bound format on the native side. This is the one count change from I4 (see recount below).

### Explicitly NOT changed (recorded, not hidden)
- Generation-only lineage constructions, which are a different old form from the `policy.id` constructions this fix was scoped to, and which live outside the Task B producer path: `Loop.mqh:321` (legacy pair-wide `TryOperatingAcquire`, pre-Task-B path) and `OperatingClock.mqh:2106,2178` (Task 4 recovery checkpoint construction: `old_lineage`/`new_lineage`). Changing those would touch legacy acquisition and Task 4 recovery plus the maintenance case that asserts recovery lineage `"lineage-1"` (`ClockMaintenanceCases.mqh:555`). Task D / Task 4 should decide whether the canonical digest form extends to those paths; cross-language Task B producer streams are now consistent without them.
- Caveat (pre-existing, unchanged by I4, flagged for the Windows lane): the frozen-step native case (`clockprod_unaccepted_old_suffix_never_expands_frozen_lineage`) expects `operating_frozen_lineage`, but by code-reading the step fold after a single-lineage transition reaches the step-row check (the frozen row in the fixture does not span its quotes), so Windows may return a different refusal code. This was equally true before I4 (the lineage value change does not alter which check the step reaches); it is NOT a new I4 regression, but the Windows lane should confirm what this case actually returns and the case should not be assumed passing.

### Test evidence
- Native: NOT RUN. Windows must confirm the new `clockprod_lineage_digest_bound` case and the full `clock_producer` suite at the new total (see recount).
- Python: unchanged lineage behaviour (Python already used the digest form); all Python tests still pass, including the frozen/orphan tests that use `producer.lineages()[0]["id"]`.

## I5 — Important: native head-pointer publish was not atomic — FIXED

### What was wrong
- `CAZFileProofStore.PutBytesAtomic` (`OperatingClock.mqh`, was :1795-1796) did `FileDelete(final)` then `FileMove(staged, final)` without the rewrite flag. For `clock-proof-head.bin`, which exists on every commit after the first, every pointer publish passed through a window with no pointer file; a crash there left no pointer, and `Begin` treats a missing pointer as an empty stream (next sequence 1), forking the stream.

### Change
- `mt5/Include/AZ03/OperatingClock.mqh:1815-1819`: the delete is removed; publish is now a single `FileMove(staged, FILE_COMMON, final_path, FILE_COMMON|FILE_REWRITE)` — the exact pattern from `ServiceInputs.mqh:105,135` (and `Loop.mqh:115`, `Outbox.mqh:21`), which publish with `FILE_REWRITE` and no delete. Note one deliberate alignment with that pattern: the source flag changed from `0` to `FILE_COMMON` to match `ServiceInputs.mqh` exactly (the staged file is opened with `FILE_COMMON`, and the homes in this path are Common-Files-relative). The Windows lane must confirm the move behaves as a replace there, as the review required — this is NOT RUN here and must not be claimed verified on Windows.
- Sweep: `grep FileDelete` over `mt5/` finds no other production delete-then-move publish. The only other hits are test-file cleanups (`ServiceDeliveryCases.mqh:261`, `ServiceOptionalDeliveryCases.mqh:114`, `ServiceRuntimeCases.mqh:341,387,410`), which delete files as test setup/teardown, not as pointer publishes — left unchanged. Batch/artifact publishes go through the same fixed `PutBytesAtomic`, and their callers already return early when the final exists, so they were safe before and are unchanged in behaviour.

### Test evidence
- Native: NOT RUN (Windows must confirm pointer replacement, especially across a restart).
- Python: the mirror already uses `os.replace` (atomic); no Python change needed. The fault-injection extra test still passes (see counts).

## I2 — Important: capacity-768 — OPEN DESIGN DECISION, deliberately NOT code-fixed

- Status: **OPEN, for Task D / the Windows lane.** No encoding, wrapper, bound, or test was changed to hide this, and the Python capacity test was NOT weakened.
- The two readings, both recorded:
  - Unwrapped retained head payload: **350 bytes ≤ 768 — passes** on the payload reading (the plan's words are "each retained raw head ≤ 768 bytes", repair plan line 201).
  - The only head object actually stored on disk, the wrapped head: **817 bytes — 49 bytes over 768** on the stored-head reading.
- Totals: plan total `172800×(4096+768) + 134217728` = **974,716,928 bytes**; recomputed with wrapped heads `172800×(4096+817) + 134,217,728` = **983,184,128 bytes**; the plan total is understated by exactly `172800×49` = **8,467,200 bytes** on the stored-head reading; reserve remaining under 1 GiB on the wrapped total is **90,557,696 bytes** — bounded 48 h feasibility still stands, but the capacity test may not be claimed PASSED as specified until the bound is amended by design decision (e.g. restate 768 as the unwrapped-payload bound and re-derive the total with wrapped heads, or raise the stored-head bound to ≥ 817 with the total recomputed accordingly).
- The current Python capacity test (`test_dense_48h_record_segment_byte_budget`) asserts only the unwrapped bound (`raw_head ≤ 768`) plus the wrapped 48 h total `< 1 GiB`; it does **not** enforce any bound on the wrapped head, so under the stored-head reading it sidesteps the failing component instead of enforcing it. That test was left exactly as is, and it still passes.

## Verification

### Focused Python tests (re-run by this worker, not copied)
- Command (from `~/workspace/az03/1fee133/`): `PYTHONPATH=src:tests python3 -m pytest -q tests/test_az03_native_clock_producer.py tests/test_az03_native_clock_producer_extra.py`
- Result: **36 passed, 0 failed, 0 skipped** (baseline before this fix: 34 passed). Breakdown: main file 32 tests (30 original + 2 new: `test_native_style_head_accepted_by_python_cursor`, `test_acquisition_quote_digest_uses_broker_seconds`), extra file 4 tests. No other Python test file imports `clock_producer`, so no other Python test file needed re-running; the two changed Python files are exactly the two files run.
- MQL: verified by re-reading only. Brace/paren/bracket balance (strings/comments stripped) on all four touched MQL files: all 0. All native cases remain NOT RUN.

### Native recount and suites.json
- Mechanical recount (comment-stripped `AZAssert(` occurrences in `mt5/Tests/AZ03/ClockProducerCases.mqh`): **57** (was 56).
- Change: +1 for the new `clockprod_lineage_digest_bound` case (I4). No case was dropped or silently removed; the six direct-commit lineage arguments were changed in value only, not in count.
- `mt5/Tests/AZ03/suites.json`: `clock_producer` **56 → 57**; every other suite unchanged; new total **3529 → 3530** (recomputed sum of all suite counts = 3530). Windows must confirm the runner's reported total and 0 failures for `clock_producer`.

### Scoped Ruff (only the changed Python files, raw result, honestly)
- Command: `python3 -m ruff check src/az03_native/clock_producer.py tests/test_az03_native_clock_producer.py` (no `ruff` binary on PATH; `python3 -m ruff` used; no project Ruff config in this tree, so these are default-rule diagnostics, not project violations).
- Result: **38 errors** (12 F401, 7 RUF059, 4 UP031, 4 F841, 3 BLE001, 2 UP017, 1 SIM115, 1 S110, 1 RUF007, 1 PLR0133, 1 PERF102, 1 I001). None of the 38 falls on a newly written line: the diagnostics nearest this fix (clock_producer.py:560 BLE001, :577 S110/BLE001) are the pre-existing artifact/store-heads `except Exception` blocks, unchanged by this fix and only shifted in line number by the added writer lines. Nothing was auto-fixed and no tree-wide lint was chased, per instruction.

## Files changed (complete list)
- `mt5/Include/AZ03/Services/ClockProducer.mqh` (C1 producer site; I4 lineage member + 9 constructions)
- `mt5/Include/AZ03/OperatingClock.mqh` (C1 cursor site; I4 helpers + FoldOne check; I5 atomic publish)
- `mt5/Include/AZ03/Services/Loop.mqh` (I4 ConfigureProducer descriptor id)
- `mt5/Tests/AZ03/ClockProducerCases.mqh` (I4 helper/descriptor/6 direct-commit lineages + 1 new case)
- `mt5/Tests/AZ03/suites.json` (clock_producer 56 → 57, total 3529 → 3530)
- `src/az03_native/clock_producer.py` (I1 writer + cursor; I3 digest)
- `tests/test_az03_native_clock_producer.py` (2 new tests)
- This report.

## Confirmations and remaining items
- Nothing pushed; no git operation was run (this tree has no `.git` metadata; the pushing agent must still run a real git diff before any push). No Live, MT5, Telegram, production attach, migration commit, or private-state handling.
- No authority wiring added: no Stage/Confirm/adoption/readiness/journal code in any changed file; `MarkAccepted` remains cursor-state only. No trading-rule, risk, limit, codec, or frozen-byte change; no guard weakened (the I1 cursor change replaces exact byte equality with the native bound check only, with record count still exact and the 1 GiB bound enforced at both target setup and finish; the I5 flag change follows the codebase's existing rewrite pattern).
- F2 (absent-optional divergence) remains open and untouched, as instructed.
- I2 remains an open design decision (see §I2) — the one FAIL item not closed by code, by design.
- Windows lane must still: confirm `clockprod_renewal_split_shared_quote` + `clockprod_renewal_split_replay_ready` (C1 gating condition), confirm the 3530 total with 0 failures for `clock_producer` (including the new lineage case), confirm the `FILE_REWRITE` pointer move behaves as a replace, and confirm what the frozen-step case returns (pre-existing caveat in §I4).
- Task C gating per the review: C1 is now fixed in code at both native sites; Task C's own scope (the 2 Controller clock failures) is untouched by this fix round.
