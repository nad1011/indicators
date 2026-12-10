# ROUND20 Item 1 — Independent review: producer candidate mode

**Verdict: FAIL** — test-only failure, not a production safety failure.
The production candidate flow passes code review (see §1–§2), but
finding C1 is deterministic: three new native asserts as written
cannot pass on Windows because they assert `CAZServiceLoop::Step`
returns false on a candidate refusal, and `Step` never returns false.
The fix worker must correct those three asserts before this item can
be reported as Windows-ready. No other finding blocks the production
flow, but I1–I3 should be fixed or explicitly accepted in the same pass.

**Scope and honesty statement.** This review is code-level only.
All native cases are **NOT RUN** here (no MT5/MetaEditor/PowerShell/
Wine/runner/private state on this Linux machine) and compilation is
**unproven**. Nothing here is Windows/MT5 proof or release
certification. The reviewer did not implement this work, did not edit
any source or test file, and wrote only this review file. No push,
no Live, no EA attach, no migration commit, no Telegram send, and no
model selection was made. Base tree: `~/workspace/az03/d4f497c/`
(local tree only; older trees untouched). The implementer report
reviewed is
`docs/handoffs/2026-10-28-az03-native/continuation/round20-item1-report.md`.
Its factual claims were re-checked against the files, not trusted;
§7 lists where it is confirmed and where it overstates.

## 1. Wired call sites — REAL production paths, confirmed

- `mt5/Include/AZ03/Services/Loop.mqh:1398` — `Step` overrides the
  selected action to `"candidate"` when `CandidateWorkDue()` is true.
- `mt5/Include/AZ03/Services/Loop.mqh:1421` — the candidate branch
  calls `CandidateProducerStep(cand_error)`; success sets
  `m_next_clock` (300 s if published, immediate if in progress) and
  clears `m_last_error`; failure sets a 60 s retry and
  `m_last_error = cand_error.code`.
- `mt5/Include/AZ03/Services/Loop.mqh:1175-1224`
  (`CandidateProducerStep`) — configure → per-step linkage recheck →
  `PairStep(false, stage)` (renewal always false) → `BuildCandidateResult`
  → gated `PublishClockCandidateResult`. Stored-result republish is
  file I/O only and is the only alternative action in a candidate Step,
  so the one-request-per-Step rule holds.
- `mt5/Include/AZ03/Services/Loop.mqh:1080`
  (`ConfigureCandidateProducer`) → `VerifyCandidateLinkage` (line 1018)
  → candidate store/writer `Begin` under the single D2 lineage →
  candidate producer `Configure` with the current file challenge.
  The candidate producer/writer/store are separate members
  (`Loop.mqh:257-260`); the operating producer is never touched by
  this path, and `BuildSnapshot` was not changed, so no candidate
  frame can leak into `service.bin`.
- Controller side, unchanged and already wired:
  `mt5/Include/AZ03/Controller.mqh:807` (`Confirm` → `Apply`),
  `:538` (`Apply` → `ClockCandidateCheck`), `:503`
  (`ClockCandidateCheck` → `AZValidateClockCandidate` at
  `ClockProvisioning.mqh:408`, which reads the published result file).
  The integration test (`ClockIntegrationCases.mqh:1315-1322`) drives
  this for real: Panel stages `clock_lease_policy` without Confirm,
  publishes the staged candidate request, three Loop Steps publish the
  result, and controller `Confirm` commits the policy — the result is
  **not** hand-published in this block (unlike the older Section C
  tests). The end-to-end claim is therefore real, not test-only
  wiring, subject to the NOT RUN caveat.
- No Panel/Controller production change was needed for this leg, and
  none was smuggled in: the changed-file list contains no Controller
  or Panel file. Correctly scoped.

## 2. Linkage / freshness — real and fail-closed, verified line by line

`VerifyCandidateLinkage` (`Loop.mqh:1018-1050`) re-reads the request
file on every configure/step/build and checks, in order: acquired
state → artifact re-read with byte-identity (`AZReadCandidateRequestFile`)
→ digest equals acquired digest → request_id equals acquired id →
`AZProvisioningCandidateRequestValid` (binding, clock action, challenge
shape, staged fields, **unconfirmed policy**,
`ClockProvisioning.mqh:75-99`, policy-history digest) → binding →
clock action (`clock_lease_policy` or `clock_recovery`) → live expiry
against `GetTickCount64()` → loaded config identity vs policy
config_id/version → `ReloadClockMap` and loaded map digest vs policy
historical_digest → challenge file equality on all five fields
(binding, owner_generation, consumer_instance, nonce,
issued_uptime_msc) → marker binding + service_instance equals this
service instance (`m_service_instance`). Each mismatch refuses with a
distinct code; there is no accept path for a stale, substituted,
expired, wrong-marker, or wrong-config candidate.

- `BuildCandidateResult` (`Loop.mqh:1110-1139`) re-verifies linkage
  fresh, requires a completed pair lease, refuses any coverage row /
  reference / digest (`operating_candidate_coverage`), requires head
  sequence ≥ 1 and hex64 digest, requires `AZClockLeaseStructural`
  against the request policy plus service/consumer/nonce/pair_uptime
  binding, and finally passes `AZProvisioningCandidateResultValid`.
  The frame is constructed only from the pair (lease, head, zero
  coverage, request history), with `clock_status="candidate"` and
  sequence 1 hard-coded. It never reads a ready snapshot.
- Ready-frame refusal is genuine, at two independent gates:
  `AZProvisioningCandidateResultValid`
  (`ClockProvisioning.mqh:101-122`) refuses non-candidate status with
  `operating_candidate_status`, and runtime `ValidateCandidate`
  (`OperatingClock.mqh:586+`) repeats the status/sequence/zero-coverage/
  challenge-echo/marker/3000 ms freshness/600 s lease/2000 ms quote
  checks. `ValidateCandidate` gate semantics are unchanged by this
  item (no file containing it was changed).
- `PublishClockCandidateResult` (`Loop.mqh:983-993`) is itself gated
  on acquired state, request_id + digest match, and result shape.
  Its only fresh-frame caller is `CandidateProducerStep` via
  `BuildCandidateResult`, as the corrected comment states.
- `ConfigureCandidateProducer` refuses an operating home with
  `operating_candidate_transition_required` (`Loop.mqh:1085`) before
  any pair request, and refuses a NULL observation source
  (`operating_candidate_source`). A retained head verifying under
  the candidate lineage only is kept via writer `Begin`
  (`OperatingClock.mqh:2225`); a retained operating prefix fails
  `Begin` and is terminal. This matches the report.
- `AbortPair` (`ClockProducer.mqh:188`) resets only pair staging
  (`m_pair_count`, `m_pair_renewal`, `m_next_retry_uptime`); it
  touches no committed view, lease, writer head, or coverage, and its
  only callers are the Loop candidate paths (`Loop.mqh:1058,1189`).
  The operating path never calls it (failed operating pairs use
  `FailPair`, which arms the 60 s retry). Confirmed by whole-tree grep.

## 3. Suites arithmetic — CONFIRMED (with one stated limit)

- Recounted literal `AZAssert(` occurrences: `ServiceRuntimeCases.mqh`
  = **171**, `ClockIntegrationCases.mqh` = **86** — exactly the
  post-change figures in the report.
- Recounted new asserts by name: services = **11**
  (`round20_candidate_home_provisioned` … `round20_candidate_expired_refused`,
  lines 388–495), integration = **3**
  (`round20_candidate_loop_published`,
  `round20_candidate_confirm_commits_policy`,
  `round20_candidate_result_unchanged_after_confirm`, lines 1318–1322).
- `suites.json`: `services` = **368**, `clock_integration` = **87**,
  as claimed; the sum of all 22 suite values recomputed from the file
  is **3691**, exactly the claimed total. The +11/+3 deltas are
  consistent with the new-assert counts, and the clock-suite
  literal+1 convention (86 literals → 87 cases) is applied as before.
- Limit stated plainly: this tree carries no git/base metadata, so
  the *pre-change* literals (160/83) and the *other* suite values
  cannot be independently re-derived here; the delta claim rests on
  the new-assert recount, which matches. No other suite value in the
  file contradicts the report.

## 4. Python mirror alignment — mostly aligned; three divergences

Confirmed aligned: `candidate=True` skips the confirmed-policy check
in `ClockProducer.__init__` (`clock_producer.py:1472-1482`) while the
operating producer still refuses unconfirmed; `poll()` refuses on a
candidate producer (`:1845-1852`); `acquire_pair(renewal=True)`
refuses on a candidate producer (`:1639-1644`); `produce_candidate_result`
(`clock_adoption.py:711+`) re-verifies linkage, refuses confirmed
policy, config/history/challenge/marker/expiry/operating-home cases,
and publishes only through `publish_candidate_result_checked`. The
documented divergences (a)–(e) in the report are real and, for
(a) one-call pair vs staged Steps, (b) ready-refusal code
`operating_candidate_coverage` (mirror shape gate) vs native
`operating_candidate_status`, and (c) poll-guard placement, are
**acceptable**: both sides refuse, and the code difference does not
change the accept set. Divergence (d) (renewal) is enforcement of the
same Loop rule at a different layer — acceptable. Divergence (e)
(retained-candidate-prefix restart) is code-reviewed, not executed,
in both languages — acceptable as a stated limit.

Additional divergences the implementer did **not** document are
findings I1–I3 and M4–M5 below. None of them affects native
production, but the mirror must not be cited as proof of the
corresponding native property until they are fixed or accepted.

## 5. Focused re-run — exact counts (recomputed, not copied)

All with `PYTHONPATH=src` from the tree root:

- New Item 1 file `tests/test_az03_native_round20_item1.py`:
  **13 passed / 0 failed / 0 skipped** (0.10 s).
- Touched-module regressions (`clock_producer`, `sectionC`,
  `clock_adoption`, `round18_item2`): **114 passed / 0 failed**.
- Extras listed in the report (`clock_producer_extra`,
  `coalesce_digest_p2`, `controller_recovery_p2p4`,
  `operating_certification`, `path_bound_p1p3`, `round18_item3`,
  `sectionA`, `sectionB`): **79 passed / 0 failed**.
- Scoped Ruff (`python3 -m ruff check` on the three touched Python
  files; the bare `ruff` binary is absent on this machine):
  **All checks passed!**
- The implementer's `test_az03_native_runner.py` PowerShell failures
  were **not** re-run (out of the assigned set; the report's
  environmental classification — PowerShell absent on Linux — is
  plausible and no runner code is in the changed-file list).
- No failure in any re-run set was implementation-related; all
  failures in scope: none.

## 6. Guard audit — no loosening found in the changed files

- The changed production files (`Loop.mqh`, `ClockProducer.mqh`)
  introduce no change to the 258 record bound, the 600/300/3000
  policy limits (enforced by the unchanged
  `AZClockLeasePolicyValid`), the 2000 ms agreement, the
  `release_producer_unavailable` refusal, Tester-only EffectiveLive,
  the 1 GiB / record / batch limits (unchanged writer/store code),
  or any risk / TP 2.25R / SL / BE / regional-lock logic (none of
  those files are in the changed set). The new 3000 ms stored-result
  freshness check (`Loop.mqh:1195`) is an *additional* bound, not a
  loosening. `CandidateWorkDue`/`CandidateProducerStep` change no
  operating, delivery, calendar, or clock cadence except adding the
  candidate action slot, which is taken only when a candidate is
  acquired and unpublished.
- Secret scan of all changed files: no credentials, keys, private
  bindings, journal/ledger/account content, binaries, or `.tmp`
  artifacts. The only `token` hits in the test files are the
  pre-existing fixture lines the report names
  (`ServiceRuntimeCases.mqh:768` `<redacted>` placeholder and `:781`
  `ROTATED` fixture); new lines use only synthetic values
  (`ea-cand`, `nonce-cand`, `svc-foreign`, `nonce-tampered`).
  No previous report was overwritten; only this review file is new.

## 7. Findings

### Critical

- **C1 — Three new services negative asserts assert a Step return
  contract that does not exist, so they will fail on Windows even
  though production refuses correctly.**
  Evidence: `CAZServiceLoop::Step` (`Loop.mqh:1317-1582`) has exactly
  three return sites, all `return true` (stopped, clock-unavailable,
  and the final `snapshot=m_snapshot; return true;`). It never
  returns false; candidate refusal is signalled only via
  `m_last_error` and `CandidateFailed()`. Yet the new asserts
  require a false Step return:
  `ServiceRuntimeCases.mqh:450`
  (`... && !r20c_s2 && ... LastError()=="operating_candidate_challenge" ...`,
  `round20_candidate_stale_challenge_refused`),
  `:466` (`!r20m_s2`, `round20_candidate_wrong_marker_refused`),
  `:482` (`!r20d_s2`, `round20_candidate_substituted_digest_refused`).
  The `LastError` / `CandidateFailed` / no-result-file conjuncts in
  those asserts are correct; the `!s2` conjunct makes each whole
  assert deterministically false. The implementer report's phrasing
  ("Step 2 must refuse terminally") is true of the production
  behaviour and false of the Step return value as encoded.
  **Required action (fix worker, test files only):** in
  `ServiceRuntimeCases.mqh` at lines 450, 466, and 482, delete the
  `!r20c_s2` / `!r20m_s2` / `!r20d_s2` conjuncts (keep the `s1`,
  tamper/swap/substitution, `LastError`, `CandidateFailed`,
  `!CandidatePublished`, and no-result-file conjuncts); optionally
  assert `LastAction()=="candidate"` instead. Do **not** change
  `Step` to return `cand_ok` to satisfy the tests: that would be a
  production return-contract change affecting every Step caller, and
  it is not needed — the existing signals already prove refusal.
  Re-review after this change is a three-line check, not a redesign.
  (Contrast: the expired assert at line 495 correctly asserts `s1`
  true plus `LastError()=="operating_candidate_stale"`; and the
  expired-test premise the report flags — the first-sample success
  path does not clear `m_last_error`, verified at
  `Loop.mqh:1485-1525`, where only failure branches assign it —
  holds.)

### Important

- **I1 — Python marker check compares against a mirror-only
  challenge field, not against the service instance.**
  Evidence: native `AZClockChallenge` (`Types.mqh:600-606`) has
  **no** `service_instance` field, and native linkage compares the
  marker to the Loop's own instance
  (`Loop.mqh:1048-1049`: `marker.service_instance!=m_service_instance`).
  The mirror instead checks
  `clock_adoption.py` (in `produce_candidate_result`)
  `marker.service_instance == challenge.service_instance`, where the
  mirror challenge fixture invents `service_instance: "svc-1"`
  (`tests/test_az03_native_clock_producer.py:113`) and the marker
  fixture is also `"svc-1"`, masking the difference. A combined swap
  of challenge `service_instance` + marker would pass the mirror and
  refuse natively. Mirror-only; no native bypass.
  **Required action:** pass an explicit `service_instance` into
  `produce_candidate_result` and compare the marker to it (native
  semantics), or record this as an explicitly accepted mirror
  simplification with a test proving the combined-swap case refuses.
  Until then, do not cite the mirror wrong-marker test as proof of
  the native marker binding.
- **I2 — Python mirror has no loaded-clockmap check.**
  Evidence: native linkage reloads the map file and checks
  `m_map_digest == policy.historical_digest` (`Loop.mqh:1043-1045`).
  `produce_candidate_result` takes no clockmap input; it recomputes
  the history digest from the request's own `historical` rows, which
  is only the `RequestValid` internal check. A substituted
  `clockmap.bin` (map file differing from request history) is caught
  natively and invisible to the mirror. Mirror-only.
  **Required action:** add a clockmap argument and digest check to
  `produce_candidate_result`, or record as an explicit mirror gap.
- **I3 — Python candidate producer cannot re-pair, so the native
  stale-stored-result re-pair path is unmodelled.**
  Evidence: native `PairStep` (`ClockProducer.mqh:289+`) restages a
  pair over a completed lease with renewal=false, which is exactly
  what the Loop does when a stored result goes stale
  (`Loop.mqh:1193-1213`: clear `result_ready`, fall through to
  `PairStep`). The mirror `acquire_pair`
  (`clock_producer.py`, lease-present guard) refuses
  `operating_lease_present` for a non-renewal pair when a lease
  already exists, with no candidate exemption. The mirror's 13 tests
  pass because `produce_candidate_result` is one-shot and never
  re-pairs. Mirror-only.
  **Required action:** exempt candidate producers from the
  lease-present guard (mirroring native re-pair), or document the
  re-pair path as unmodelled in the mirror.

### Minor

- **M1 — `CandidateStepIsTerminal` omits some terminal-shaped codes.**
  Evidence: `Loop.mqh:1152-1161` lists 15 codes but not
  `operating_candidate_request_id`, `operating_candidate_stage`
  (both reachable from `RequestValid` inside linkage/build),
  `operating_candidate_frame`, or `operating_candidate_sequence`
  (reachable from `ResultValid`). Effect is bounded, not a bypass:
  the Step pre-check branch clears the acquisition unconditionally
  on any linkage failure, `Build`'s own frame is deterministic
  (candidate, sequence 1, zero coverage), and a hypothetical
  mid-Step mutation would only retry fail-closed until request
  expiry. **Required action:** add the four codes to the terminal
  set, or record the omission as accepted with this reasoning.
- **M2 — Report overstatement on "OPEN" wording.**
  Evidence: `Loop.mqh:273` and `:867` still contain `RETAINED-OPEN`,
  but for the unrelated journal-absent topic, not the candidate
  flow. The candidate-specific "one day"/OPEN wordings are indeed
  gone; the report's file-level sentence ("Both 'one day' / OPEN
  wordings in this file are gone") is literally false.
  **Required action:** correct the report wording to
  candidate-specific scope. No code change.
- **M3 — `AbortPair` does not erase staged request bytes.**
  Evidence: `ClockProducer.mqh:188` resets count/renewal/retry only;
  `m_pair_requests` / `m_pair_raw_bodies` survive until overwritten.
  Verified safe: `PairStep` indexes from `m_pair_count` and rewrites
  both slots before `CommitBatch`, so a stale first request cannot
  be committed as the next ceremony's first request. The Loop
  comment (`Loop.mqh:1056-1058`, "must never be mistaken") overstates
  clearing where the mechanism is overwrite.
  **Required action:** none for safety; optionally clear the arrays
  in `AbortPair` or soften the comment in a follow-up.
- **M4 — Python stale-check ordering differs from native.**
  Evidence: native checks expiry before config/map/challenge/marker
  (`Loop.mqh:1037-1049`); the mirror checks expiry after
  challenge/marker (`clock_adoption.py`, `produce_candidate_result`).
  Both refuse on every multi-fault input; only the reported code
  differs. **Acceptable; no action required** beyond noting it for
  test-code alignment.
- **M5 — `produce_candidate_result` does not assert
  `producer.candidate`.** Native relies on the separate
  `m_candidate_producer` object; the mirror relies on the caller
  passing a candidate producer from the factory. **Optional
  hardening only:** assert the flag in `produce_candidate_result`
  or in the test factory.

## 8. Open questions — judged

- **(a) Recovery on an operating home refused fail-closed
  (`operating_candidate_transition_required`), pending a
  transition-commit method — ACCEPTABLE LIMITATION for this item,
  not a blocking gap for the initial `clock_lease_policy` ceremony.**
  Inventing a transition record in the Loop would be worse than
  refusing: transition proofs need EA preserved-state and
  consumed-mapping digests the service does not hold. The refusal is
  explicit, terminal, and re-acquirable after a real transition is
  committed. It becomes blocking only for the recovery-ceremony
  scope, where the owner question (Loop method fed by the recovery
  proposal vs EA-published transition record before candidate mode)
  must be decided before any recovery candidate work is claimed.
  Carry it as an open item for the service/EA owner; do not let a
  later item silently downgrade the refusal.
- **(b) Literal `candidate-<request_digest>` lineage naming NOT
  adopted; D2 staged-policy lineage retained — ACCEPT.**
  The D2 lineage id is already digest-bound: `AZClockLineageId`
  (`OperatingClock.mqh:309`) yields
  `lineage-<generation>-<policy_digest>`, and `AZValidateClockCandidate`
  requires the lineage to carry the exact staged policy bytes
  (`ClockProvisioning.mqh:427-440`). Literal request-digest naming
  would require validation changes for naming cosmetics and risks
  weakening the gate the item just proved. No validation change is
  required; record D2 as the decided binding.
- **(c) Native positives requiring prompt Steps + Confirm within the
  3000 ms freshness window — ACCEPTABLE BY CONSTRUCTION, with a
  Windows-run instruction, not a fragility to fix by override.**
  Freshness is a security property: a >3000 ms stall between pair
  completion and Confirm *should* refuse as stale. The integration
  block's arithmetic supports this reading (fixture quote agreement
  holds while pair-to-Confirm elapsed stays under 5000 ms, but the
  3000 ms freshness bound in `ValidateCandidate` is stricter, so it
  binds first). This is the same class as the existing Timer block,
  and the services positive is less fragile because it drives the
  runtime with test uptime. A test-only freshness override would
  itself be a gate change and must not be introduced. Windows-run
  instruction: run the block promptly, and treat a stale refusal
  there as an inconclusive timing run to be retried promptly, not
  as a production failure — and never as a reason to loosen the
  bound.

## 9. What the fix worker must change (FAIL closure list)

1. `mt5/Tests/AZ03/ServiceRuntimeCases.mqh:450,466,482` — remove
   the `!r20c_s2` / `!r20m_s2` / `!r20d_s2` conjuncts as specified
   in C1 (test-only change; no `Step` contract change).
2. `suites.json` — no change required (368/87/3691 already correct
   for the 11+3 asserts; the fix changes no assert count).
3. Optionally in the same pass, resolve I1–I3 (mirror) and M1–M2
   (terminal set, report wording) or record them as explicitly
   accepted; they do not change the FAIL closure, but they must not
   be silently dropped.
4. After the fix, the Windows lane must still run the native suites
   (including the corrected negatives and the integration
   Loop→Confirm block) — this review does not substitute for that
   run, and the item must not be reported as PASS until the Windows
   run confirms the corrected asserts.

## 10. Report corrections (implementer report vs this review)

- Confirmed: wired call sites, linkage checklist, ready-frame
  refusal, suites values and total, Python counts (13/114/79),
  Ruff clean, guard preservation, secret scan, open-question framing.
- Corrected: (i) the "Step 2 refuses" encoding — production refuses,
  but `Step` returns true (C1); (ii) the file-level "OPEN wordings
  are gone" sentence — candidate wordings are gone, unrelated
  `RETAINED-OPEN` lines remain (M2); (iii) the mirror divergence
  list is incomplete — I1–I3 and M4–M5 are additional divergences,
  all mirror-only.
