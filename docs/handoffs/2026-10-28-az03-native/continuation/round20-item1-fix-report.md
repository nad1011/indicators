# ROUND20 Item 1 — Fix note (FAIL closure: review C1 + mirror I1–I3 + minors)

- Base: local tree `~/workspace/az03/d4f497c/` only; older trees untouched.
- Fixes the FAIL review at
  `docs/handoffs/2026-10-28-az03-native/continuation/round20-item1-review.md`
  for the implementer report at
  `docs/handoffs/2026-10-28-az03-native/continuation/round20-item1-report.md`.
  The implementer report was NOT edited (see M2 below).
- Status: fixed in code and Python mirror only. **All native cases
  remain NOT RUN on this machine** (no MT5/MetaEditor/PowerShell/
  Wine/runner/private state) and **compilation is unproven here**.
  Nothing below is Windows/MT5 proof or release certification.
- Hard rules kept: no push, no Live, no EA attach, no migration
  commit, no Telegram send, no guard loosening, no production file
  touched (see §6), no private content in any file written, no
  model selection made. The production candidate wiring was verified
  real by the review and was NOT redesigned.

## 1. Critical C1 — FIXED (test-only, exactly as prescribed)

Root cause, re-verified before editing: `CAZServiceLoop::Step`
(`mt5/Include/AZ03/Services/Loop.mqh:1317–1582`) has exactly three
return sites, all `return true` (stopped, clock-unavailable, final
`snapshot=m_snapshot; return true;`). It never returns false;
candidate refusal is signalled only via `LastError()` and
`CandidateFailed()`. The three new services negative asserts
therefore could not pass on Windows even though production refuses
correctly.

Fix: deleted ONLY the `!s2` conjunct from each of the three asserts
in `mt5/Tests/AZ03/ServiceRuntimeCases.mqh`. The Step return
contract, production refusal signalling, and assert counts are all
unchanged. The `s2` variables are still assigned from real Step 2
calls, so Step 2 is still driven; the asserts now prove refusal via
`LastError()` / `CandidateFailed()` / `!CandidatePublished()` /
no-result-file, which are the real refusal signals. No
`LastAction()=="candidate"` conjunct was added, keeping the change
to exactly the prescribed deletion.

Before (lines 450, 466, 482):

- Line 450: `AZAssert(... && r20c_tamper && !r20c_s2 && r20c_loop.LastError()=="operating_candidate_challenge" && ...,"round20_candidate_stale_challenge_refused");`
- Line 466: `AZAssert(... && r20m_swap && !r20m_s2 && r20m_loop.LastError()=="operating_runtime_marker" && ...,"round20_candidate_wrong_marker_refused");`
- Line 482: `AZAssert(... && r20d_sub_pub && !r20d_s2 && r20d_loop.LastError()=="operating_candidate_digest" && ...,"round20_candidate_substituted_digest_refused");`

After (same lines, `!s2` conjunct removed, everything else identical):

- Line 450: `AZAssert(r20c_home_ok && r20c_pub && r20c_conf && r20c_s1 && r20c_tamper && r20c_loop.LastError()=="operating_candidate_challenge" && r20c_loop.CandidateFailed() && !r20c_loop.CandidatePublished() && !FileIsExist(r20c_home+"clock-candidate-result.bin",FILE_COMMON),"round20_candidate_stale_challenge_refused");`
- Line 466: `AZAssert(r20m_home_ok && r20m_pub && r20m_conf && r20m_s1 && r20m_swap && r20m_loop.LastError()=="operating_runtime_marker" && r20m_loop.CandidateFailed() && !r20m_loop.CandidatePublished() && !FileIsExist(r20m_home+"clock-candidate-result.bin",FILE_COMMON),"round20_candidate_wrong_marker_refused");`
- Line 482: `AZAssert(r20d_home_ok && r20d_pub && r20d_conf && r20d_s1 && r20d_sub_pub && r20d_loop.LastError()=="operating_candidate_digest" && r20d_loop.CandidateFailed() && !r20d_loop.CandidatePublished() && !FileIsExist(r20d_home+"clock-candidate-result.bin",FILE_COMMON),"round20_candidate_substituted_digest_refused");`

Confirmation by grep: no `!r20c_s2`, `!r20m_s2`, or `!r20d_s2`
remains anywhere in the file; the Step 2 call sites at lines 449,
465, 481 are intact. The expired assert (line 495, `s1` true plus
`LastError()=="operating_candidate_stale"`) was already correct
and is untouched. The Windows lane must still run the corrected
negatives — this fix does not substitute for that run.

## 2. Important mirror fixes — all three FIXED (mirror-only)

No native production file was changed for any of I1–I3, and no
native behaviour or test intent was changed. All three fixes are in
`src/az03_native/clock_adoption.py` /
`src/az03_native/clock_producer.py` plus the Item 1 mirror test file.

### I1 — FIXED: marker now compared against the Loop instance

- Change (`clock_adoption.py`, `produce_candidate_result`): new
  required keyword parameter `service_instance` — the Loop's own
  instance (native `m_service_instance`, `Loop.mqh:1048-1049`).
  The marker check is now
  `marker.service_instance != service_instance` (plus binding
  match), replacing the old comparison against the mirror-only
  `challenge.service_instance`.
- The challenge comparison now covers only native
  `AZClockChallenge` fields present on either side (binding,
  owner_generation, consumer_instance, nonce, issued_uptime_msc);
  a challenge `service_instance` value is mirror-only fixture data
  (native `Types.mqh` challenge has no such field) and is ignored.
  The result frame's `service_instance` is now the Loop instance
  parameter, matching native `BuildCandidateResult`
  (`frame.service_instance=m_service_instance`), not the
  challenge's value.
- Evidence — new test
  `test_round20_combined_challenge_marker_swap_refused`: a combined
  swap of challenge `service_instance` AND marker to `svc-foreign`
  refuses with `operating_runtime_marker` and publishes no result
  file. Under the old mirror code this case refused only with the
  challenge code (whole-dict challenge mismatch), masking the
  binding gap; under native semantics the marker code is the
  correct verdict. The existing stale-challenge test (nonce
  tamper) still refuses with `operating_candidate_challenge`.
- The sole caller, the Item 1 test helper `_produce`, now passes
  `service_instance="svc-1"` (the Loop instance matching the
  test's own marker).

### I2 — FIXED: loaded-clockmap check added

- Change (`clock_adoption.py`, `produce_candidate_result`): new
  required keyword parameter `clockmap` (the loaded map, as a
  `{"binding": ..., "rows": [...]}` map). After the loaded-config
  check and before the challenge check — the native order
  (`Loop.mqh:1043-1045`, `ReloadClockMap` then
  `m_map_digest == policy.historical_digest`) — the mirror now
  requires `history_digest(clockmap rows, binding) ==
  policy.historical_digest`, else `operating_candidate_history`.
  The request's own historical rows are still checked first, but
  that is only the `RequestValid` internal check, as before.
- Evidence — new test `test_round20_substituted_clockmap_refused`:
  a clockmap built from different history rows (different digest)
  refuses with `operating_candidate_history` and publishes no
  result file, even though the request's own rows still match the
  policy. All existing tests pass the matching map via `_produce`
  (`clockmap` = the test's `hist_map`).

### I3 — FIXED: candidate producer may re-pair

- Change (`clock_producer.py`, `ClockProducer.acquire_pair`): the
  lease-present guard now reads `not renewal and lease is not None
  and not gap and not candidate`. Native `PairStep` restages a pair
  over a completed lease (it resets `m_pair_count` on completion
  and never checks lease presence), which is exactly what the
  native Loop does when a stored candidate result goes stale
  (`Loop.mqh:1193-1213`: clear `result_ready`, fall through to
  `PairStep`). The guard is unchanged for operating producers,
  whose leases are installed; the candidate renewal refusal
  (`operating_candidate_renewal`) is unchanged.
- Evidence — new test `test_round20_candidate_repair_after_lease`:
  a candidate producer pairs twice over doubled scripted fixtures
  (second pair at uptimes 20000/20100/21000/21100/22500); the
  second lease has a later `pair_uptime_msc`, its
  `previous_digest` equals the first lease's digest, coverage stays
  zero rows, and the writer head stays valid. Under the old guard
  the second `acquire_pair` refused with
  `operating_lease_present`.

## 3. Minors — disposition

- M1 (terminal-code set omissions in `CandidateStepIsTerminal`,
  `Loop.mqh:1152-1161`): CARRIED-OPEN, not silently dropped.
  Fixing it requires editing production `Loop.mqh`, which is
  outside this fix's expected file set (test file + Python mirror
  files + this note only). The review's bounded-effect reasoning is
  recorded here: the Step pre-check branch clears the acquisition
  unconditionally on any linkage failure, the `Build` frame is
  deterministic (candidate, sequence 1, zero coverage), and a
  hypothetical mid-Step mutation would only retry fail-closed
  until request expiry. A future production-touching pass should
  either add `operating_candidate_request_id`,
  `operating_candidate_stage`, `operating_candidate_frame`, and
  `operating_candidate_sequence` to the terminal set or record the
  omission as accepted with that reasoning.
- M2 (implementer-report overstatement): CARRIED CORRECTION,
  documented here, NOT fixed by editing the implementer report, as
  instructed. Correction: the report's file-level sentence ("Both
  'one day' / OPEN wordings in this file are gone") is literally
  false at file level — `Loop.mqh:273` and `:867` still contain
  `RETAINED-OPEN`, but for the unrelated journal-absent topic, not
  the candidate flow. The candidate-specific "one day" / OPEN
  wordings are indeed gone. The implementer report's history is
  preserved as written.
- M3 (`AbortPair` does not erase staged request bytes): LEFT AS IS,
  verified safe — `PairStep` indexes from `m_pair_count` and
  rewrites both request slots before `CommitBatch`, so a stale
  first request cannot be committed as the next ceremony's first
  request. No change made.
- M4 (Python stale-check ordering differs from native): FIXED
  (mirror-only, trivially correct). `produce_candidate_result`
  now checks in native order: request/history (`RequestValid`)
  → expiry → loaded config → loaded clockmap → challenge →
  marker → operating-loaded. Previously expiry was checked last
  (after challenge/marker), so a multi-fault input reported a
  different code than native; single-fault outcomes are unchanged,
  proven by the unchanged regression counts in §4.
- M5 (`produce_candidate_result` does not assert
  `producer.candidate`): NOT CHANGED — review marks it optional
  hardening only, and the existing test already asserts
  `producer.candidate is True` for the factory-built producer.
  No producer-candidate assertion was added beyond what the mirror
  already supports.

## 4. Verification (all with PYTHONPATH=src:tests from the tree root, unless noted)

- New Item 1 mirror file
  `tests/test_az03_native_round20_item1.py`: **16 passed / 0
  failed / 0 skipped** (0.17 s) — the 13 original tests plus the 3
  new I1/I2/I3 proof tests above.
- Touched-module regressions (`clock_producer`, `sectionC`,
  `clock_adoption`, `round18_item2`): **114 passed / 0 failed** —
  identical to the review's pre-fix count.
- Extras (`clock_producer_extra`, `coalesce_digest_p2`,
  `controller_recovery_p2p4`, `operating_certification`,
  `path_bound_p1p3`, `round18_item3`, `sectionA`, `sectionB`):
  **79 passed / 0 failed** — identical to the review's count.
- Scoped Ruff (`python3 -m ruff check` on the three touched Python
  files: `clock_producer.py`, `clock_adoption.py`,
  `test_az03_native_round20_item1.py`): **All checks passed!**
- The review's `test_az03_native_runner.py` PowerShell failures
  were not re-run (environmental, PowerShell absent on Linux; no
  runner code touched).

## 5. Suites recount confirmation (no suites.json change needed)

- Literal `AZAssert(` counts: `ServiceRuntimeCases.mqh` = **171**,
  `ClockIntegrationCases.mqh` = **86** — unchanged, because the C1
  fix deletes conjuncts, not asserts.
- `mt5/Tests/AZ03/suites.json` recomputed: `services` = **368**,
  `clock_integration` = **87**, sum of all 22 suite values =
  **3691**. Exactly as before the fix, as the review required
  (§9: no suites.json change for the 11+3 asserts). `suites.json`
  was not edited.

## 6. Files touched — and the no-production-change statement

Files touched (5 total):

1. `mt5/Tests/AZ03/ServiceRuntimeCases.mqh` — C1 only (three
   conjunct deletions at lines 450, 466, 482).
2. `src/az03_native/clock_producer.py` — I3 guard exemption only.
3. `src/az03_native/clock_adoption.py` — I1 parameters/checks,
   I2 clockmap check, M4 check reordering, docstring updates.
4. `tests/test_az03_native_round20_item1.py` — `_produce` helper
   passes the two new parameters; 3 new proof tests.
5. This fix note (new file only).

**Explicit statement: no production file was touched.** In
particular `mt5/Include/AZ03/Services/Loop.mqh` and
`mt5/Include/AZ03/Services/ClockProducer.mqh` were not modified;
the Step return contract, production refusal signalling, guards,
and all production logic are byte-identical to the reviewed item.
**All native cases remain NOT RUN** — the corrected services
negatives and the integration Loop→Confirm block still require the
Windows/MT5 lane, and this item must not be reported as PASS until
that run confirms them.
