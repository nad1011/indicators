# ROUND20 Item 1 — Re-review of the FAIL-closure fix (C1 + I1–I3 + minors)

**Verdict: FIX ACCEPTED (Item 1 may proceed)**

Every fix claim was re-checked independently (re-read, re-grepped,
recomputed, re-run, and probed with new cases — not copied from the
fix note). All of C1, I1, I2, I3, and the minors dispositions hold.
The fix is test-file + Python-mirror only, exactly as prescribed.

**Scope and honesty statement.** This re-review is code-level only.
All native cases are **NOT RUN** here (no MT5/MetaEditor/PowerShell/
Wine/runner/private state on this Linux machine) and compilation is
**unproven**. Nothing here is Windows/MT5 proof or release
certification, and Item 1 must not be reported as PASS until the
Windows lane runs the corrected asserts (see §8). The re-reviewer
did not implement or fix this work, edited no source or test file,
and wrote only this review file (plus ephemeral `/tmp` probe scripts
and normal pytest/ruff caches). No push, no Live, no EA attach, no
migration commit, no Telegram send, and no model selection was made.
Base tree: `~/workspace/az03/d4f497c/` (local tree only; older trees
untouched). Documents re-read in order: the original FAIL review
(`round20-item1-review.md`), the fix note
(`round20-item1-fix-report.md`), and the implementer report
(`round20-item1-report.md`, for context only).

## 1. Critical C1 — CONFIRMED FIXED

- The three negative asserts in `mt5/Tests/AZ03/ServiceRuntimeCases.mqh`
  at lines 450 (`round20_candidate_stale_challenge_refused`), 466
  (`round20_candidate_wrong_marker_refused`), and 482
  (`round20_candidate_substituted_digest_refused`) now match the
  fix note's after-strings exactly: the `!r20c_s2` / `!r20m_s2` /
  `!r20d_s2` conjuncts are gone, and every other conjunct
  (`home_ok`, `pub`, `conf`, `s1`, tamper/swap/substitution,
  `LastError`, `CandidateFailed`, `!CandidatePublished`,
  no-result-file) is intact.
- Whole-tree grep over `mt5/Tests/`: zero occurrences of `!r20c_s2`,
  `!r20m_s2`, or `!r20d_s2`. The Step 2 calls remain intact as
  assignments at lines 449, 465, 481, so Step 2 is still driven.
- `CAZServiceLoop::Step` (`mt5/Include/AZ03/Services/Loop.mqh:1317–1582`)
  still has exactly three return sites, all `return true` (stopped,
  clock-unavailable, final `snapshot=m_snapshot; return true;`);
  zero `return false` in that range. The return contract is
  unchanged.
- Satisfiability, traced rather than assumed, for each corrected
  assert: Step 2 selects the candidate action (`CandidateWorkDue`
  true: acquired, unpublished, pair in progress), `CandidateProducerStep`
  re-verifies linkage and fails (challenge nonce tamper →
  `operating_candidate_challenge` at `Loop.mqh:1046-1048`; foreign
  marker → `operating_runtime_marker` at `:1048-1049`; substituted
  request file → `operating_candidate_digest` at `:1024-1025`),
  `ClearCandidateAcquisition` sets `m_candidate_failed=true`
  (`:1060`), the Step candidate branch sets
  `m_last_error=cand_error.code` (`:1421-1430`), and Step falls
  through to the final `return true` — so the asserts' refusal
  signals (`LastError`, `CandidateFailed`, `!CandidatePublished`,
  no result file) are all true while no false Step return is
  required. The expired assert (line 495) is untouched, as claimed.
- No-production-change evidence: `Loop.mqh` (mtime 18:32) and
  `ClockProducer.mqh` (18:32) both predate the fix window, and a
  find over files modified after 18:44 shows only the five claimed
  fix files (test file, two Python files, test file, fix note)
  plus tool caches. Limit stated plainly: this tree carries no
  git/base metadata, so byte-diff proof against the pre-fix tree
  is impossible; the "only change" conclusion rests on the exact
  after-state of the three lines, the zero `!r20*_s2` grep, the
  unchanged assert counts (§6), and the mtime window — all
  consistent with the claim.
- Non-blocking observation: the three `s2` variables are now
  assigned but never read. The Step 2 calls still execute, and the
  prescribed fix explicitly kept the assignments, so this is not a
  rejection reason; if the Windows lane reports an unused-variable
  warning here, the trivial remedy is a `LastAction()=="candidate"`
  conjunct or a void cast, not a redesign.

## 2. Important I1 — CONFIRMED FIXED

- `produce_candidate_result` (`src/az03_native/clock_adoption.py:711-714`)
  now takes `service_instance` as a required keyword-only argument
  (no default; a probe omitting it raises `TypeError: missing 2
  required keyword-only arguments: 'service_instance' and
  'clockmap'`).
- Marker check (`:804-807`) is now
  `marker.service_instance != service_instance` (the Loop instance
  parameter), plus binding match. No comparison against
  `challenge.service_instance` remains in the produce path; the
  only `service_instance` comparisons elsewhere are marker-to-marker
  (`_marker_equal`, `:843-847`) and frame/marker validation in the
  confirm path, not the produce comparison path.
- Challenge comparison (`:796-802`) covers only the five native
  fields (binding, owner_generation, consumer_instance, nonce,
  issued_uptime_msc) with a present-on-either-side guard, so a
  mirror-only challenge `service_instance` value is ignored. The
  native premise re-verified: `AZClockChallenge`
  (`mt5/Include/AZ03/Types.mqh:600-606`) has no `service_instance`
  field; that field belongs to `AZClockProcessMarker` (`:594-599`).
  The result frame's `service_instance` is now the Loop parameter
  (`:831`), matching native `BuildCandidateResult`.
- The new test genuinely proves it: `test_round20_combined_challenge_marker_swap_refused`
  swaps both challenge `service_instance` and marker to
  `svc-foreign` and refuses with `operating_runtime_marker` with
  no result file. Independent probe P1 (foreign challenge alone,
  correct marker) succeeds, proving the challenge field is truly
  ignored rather than the test passing for another reason; probe
  P2 re-runs the combined swap and confirms the marker code. The
  sole caller, test helper `_produce`, passes
  `service_instance="svc-1"`, matching the test marker.

## 3. Important I2 — CONFIRMED FIXED

- `produce_candidate_result` now takes `clockmap` as a required
  keyword-only argument (`clock_adoption.py:713`) and, after the
  loaded-config check and before the challenge check (`:790-794`),
  requires `history_digest(clockmap rows, binding) ==
  policy.historical_digest`, else `operating_candidate_history`.
  This is exactly the native order (`Loop.mqh:1043-1045`,
  `ReloadClockMap` then map-digest check): request/history
  (`RequestValid`) → expiry → loaded config → loaded clockmap →
  challenge → marker. The request's own historical rows are still
  checked first (`:782-784`), which is only the `RequestValid`
  internal check, as before.
- The new test genuinely proves it:
  `test_round20_substituted_clockmap_refused` supplies a clockmap
  built from different history rows while the request's own rows
  still match the policy, and refuses with
  `operating_candidate_history` with no result file. Probe P4
  (substituted clockmap + tampered challenge) reports the history
  code, confirming clockmap-before-challenge ordering.

## 4. Important I3 — CONFIRMED FIXED

- `ClockProducer.acquire_pair` (`src/az03_native/clock_producer.py:1655-1657`)
  guard is now `not renewal and lease is not None and not gap and
  not candidate`. The exemption is candidate-only: for a
  non-candidate producer the guard is logically identical to
  before, and the candidate renewal refusal
  (`operating_candidate_renewal`, `:1643-1644`) is unchanged.
- The native premise re-verified: `PairStep`
  (`mt5/Include/AZ03/Services/ClockProducer.mqh:289+`) has no
  lease-presence check and resets `m_pair_count=0` on completion,
  so restaging over a completed lease is the native behaviour the
  Loop relies on for the stale-stored-result path
  (`Loop.mqh:1193-1213`).
- The new test genuinely proves it:
  `test_round20_candidate_repair_after_lease` pairs twice over
  doubled scripted fixtures (second pair at uptimes
  20000/20100/21000/21100/22500); the second lease has a later
  `pair_uptime_msc`, its `previous_digest` equals the first lease's
  digest, coverage stays zero rows, and the writer head stays
  valid. Independent probes confirm the boundaries: P6 (operating
  producer re-pair) still refuses with `operating_lease_present`,
  P7 (candidate renewal) still refuses with
  `operating_candidate_renewal`.

## 5. Minors disposition — CONFIRMED

- **M4 (check order) — FIXED, verified.** Full mirror order is now
  request/history → expiry → loaded config → loaded clockmap →
  challenge → marker → operating-loaded
  (`clock_adoption.py:760-809`), matching native
  `VerifyCandidateLinkage` (`Loop.mqh:1018-1050`). Probes P3
  (expired + config mismatch → `operating_candidate_stale`) and
  P5 (tampered challenge + foreign marker →
  `operating_candidate_challenge`) confirm the multi-fault codes
  now match native. Single-fault outcomes are unchanged, proven by
  the identical regression counts in §7.
- **M3 (AbortPair staged bytes) — LEFT AS IS, verified safe.**
  `AbortPair` (`ClockProducer.mqh:188`) still resets only count /
  renewal / retry, and `PairStep` indexes from `m_pair_count`
  (`idx=m_pair_count`) and overwrites both `m_pair_requests[idx]`
  and `m_pair_raw_bodies[idx]` before the batch is committed at
  count 2, so a stale first request cannot be committed as the
  next ceremony's first request. Its only callers remain the Loop
  candidate paths (`Loop.mqh:1058,1189`).
- **M5 (no producer.candidate assert) — UNCHANGED, acceptable.**
  `produce_candidate_result` still asserts no `producer.candidate`
  flag (zero occurrences in `clock_adoption.py`); the review
  marked this optional hardening only, and the existing test
  asserts `producer.candidate is True` for the factory-built
  producer. No change was required.
- **M1 (terminal-code set) — CARRIED-OPEN, correctly kept out.**
  `CandidateStepIsTerminal` (`Loop.mqh:1152-1161`) still lists the
  same 15 codes; grep finds zero occurrences of
  `operating_candidate_request_id`, `operating_candidate_stage`,
  `operating_candidate_frame`, or `operating_candidate_sequence`
  in `Loop.mqh`. Adding them genuinely requires a production
  `Loop.mqh` edit, which is outside this fix's file set (test file
  + Python mirror + fix note), so keeping it open is correct, not
  a silent drop. The bounded-effect reasoning from the original
  review (pre-check branch clears acquisition unconditionally on
  any linkage failure; `Build` frame deterministic; mid-Step
  mutation retries fail-closed until expiry) is recorded in the
  fix note §3 for a future production-touching pass.
- **M2 (report overstatement) — CARRIED CORRECTION, correctly
  handled.** The implementer report was NOT edited: it still says
  at line 172 that both "one day" / OPEN wordings in the file are
  gone, and its mtime (18:43) predates the fix note (18:51). The
  correction is recorded in the fix note §3 instead, and it is
  accurate: `Loop.mqh:273` and `:867` still contain `RETAINED-OPEN`
  for the unrelated journal-absent topic, while the
  candidate-specific wordings are gone. History preserved as
  written, as instructed.

## 6. Suites recount — CONFIRMED, suites.json untouched by the fix

- Literal `AZAssert(` counts recomputed from the files:
  `ServiceRuntimeCases.mqh` = **171**,
  `ClockIntegrationCases.mqh` = **86** — unchanged, as expected
  (the C1 fix deletes conjuncts, not asserts).
- `mt5/Tests/AZ03/suites.json` recomputed: **22** suites,
  `services` = **368**, `clock_integration` = **87**, sum of all
  suite values = **3691**. Its mtime (18:39) predates the fix
  window, consistent with the claim that the fix did not edit it,
  and no suites.json change is required (the fix changes no assert
  count).

## 7. Focused re-run — exact counts (recomputed, not copied)

All with `PYTHONPATH=src:tests` from the tree root:

- Item 1 file `tests/test_az03_native_round20_item1.py`:
  **16 passed / 0 failed / 0 skipped** (0.10 s) — 16 test
  functions defined in the file: the 13 original plus the 3 new
  I1/I2/I3 proof tests.
- Touched-module regressions (`clock_producer`, `sectionC`,
  `clock_adoption`, `round18_item2` — four files run explicitly):
  **114 passed / 0 failed / 0 skipped** — identical to the
  pre-fix count.
- Extras (`clock_producer_extra`, `coalesce_digest_p2`,
  `controller_recovery_p2p4`, `operating_certification`,
  `path_bound_p1p3`, `round18_item3`, `sectionA`, `sectionB` —
  eight files run explicitly): **79 passed / 0 failed /
  0 skipped** — identical to the pre-fix count.
- Scoped Ruff (`python3 -m ruff check` on the three touched
  Python files — `clock_producer.py`, `clock_adoption.py`,
  `test_az03_native_round20_item1.py`; ruff 0.17.3 via the module
  path): **All checks passed!**
- Independent probes P1–P8 (ephemeral `/tmp` script, no tree
  edits): all 8 OK — foreign-challenge-only succeeds, combined
  swap → marker code, expired+config → stale, bad-clockmap+
  bad-challenge → history, bad-challenge+foreign-marker →
  challenge, operating re-pair still refused, candidate renewal
  still refused, missing required kwargs raise TypeError.
- The `test_az03_native_runner.py` PowerShell failures were not
  re-run (environmental, PowerShell absent on Linux; no runner
  code touched). No failure in any re-run set was
  implementation-related; all failures in scope: none.

## 8. What still must happen (does not block this verdict)

1. The Windows lane must run the native suites, including the
   three corrected services negatives and the integration
   Loop→Confirm block. This re-review does not substitute for
   that run, and Item 1 must not be reported as PASS until the
   Windows run confirms the corrected asserts.
2. M1 remains carried-open for a future production-touching pass:
   add `operating_candidate_request_id`,
   `operating_candidate_stage`, `operating_candidate_frame`, and
   `operating_candidate_sequence` to `CandidateStepIsTerminal`, or
   record the omission as accepted with the bounded-effect
   reasoning in §5.
3. No other change is required by this re-review. In particular,
   no production return-contract change (Step must NOT be changed
   to return `cand_ok`), no guard loosening, and no suites.json
   change are needed or authorized by this verdict.
