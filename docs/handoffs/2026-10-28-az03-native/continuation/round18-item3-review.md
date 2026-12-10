# ROUND18 Item 3 — INDEPENDENT REVIEW (carried items)

**Role:** Item 3 INDEPENDENT REVIEWER (single worker, no subagents; did not implement
this item). Reviewed fresh from source in the local tree only:
`~/workspace/az03/5e67416/` (base `5e67416250fd8e42281a8410da4912f6b2930775`).
No older tree was touched. Sources read in full: `round18-item3-report.md`, plus the
carried-findings sources it cites (`round16-sectionC-review.md` M1/M3/§10–§13,
`round16-sectionA-review.md` §3 on 768, `round18-item2-review.md` F1–F3).

## VERDICT: PASS WITH LIMITATIONS

No finding is graded Critical or Important. The five findings below are all Minor:
one Python-mirror parity gap, one label downgrade, one safety-case wording
overstatement, one set of stale report line citations, and one missing
design-owner ratification for the latch semantics. **No finding is on a
fail-closed, authority-minting, or bound-loosening point in production code**,
so this review does **not** block Items 4–5. The limitations with owners are
listed at the end; the two that must travel with any handoff are the Windows
native-observation limitation (all native cases NOT RUN, compilation unproven)
and the ceremony-design-owner ratification of the latch (Finding 5).

**Explicit non-claim:** native compilation is NOT proven on this machine (no
MT5/MetaEditor/PowerShell/Wine/runner/private state). PASS here means
code-level correct with Windows native observation still owed — never
"works on MT5", never release certification, never Observe acceptance, never
Live readiness. All 10 new native asserts remain NOT RUN. No push, no Live, no
production EA attach or AlgoTrading change, no migration commit, no real
Telegram send, no real trade/SLTP, no trust-key action was performed or is
authorised by this review.

## (a) M1 COVERAGE EQUALITY — VERIFIED in native; Python mirror DIVERGES (Finding 1)

**Segment-vs-whole-stream reasoning, verified independently from the cursor
code (not taken from the report):**

- The transition fold (`OperatingClock.mqh`, transition branch, ending near
  `:1715`) calls `BuildCoverage(m_frozen_coverage, ...)` to freeze coverage,
  advances `m_active_index`/`m_active_id`, and updates `m_cov_historical` /
  `m_cov_generation` from the new active lineage — but it never clears
  `m_view_rows[]`. The retained operating rows therefore stay in the view
  after a transition. Whole-stream equality of replayed coverage against a
  candidate frame's empty coverage would indeed falsely refuse every genuine
  recovery candidate with retained operating rows. The report's
  "functional regression disguised as strictness" characterisation is correct.
- The segment construction is sound: `VerifiedCoverageForLineage`
  (`OperatingClock.mqh:1818`) builds from the same verified view rows/proofs/
  digests as `BuildCoverage` (`:1418`) — never from caller bytes — restricted
  to rows whose tracked lineage equals the candidate lineage id, with that
  lineage's historical digest and policy generation, digested by the same
  `AZOperatingCoverageDigest` encoder. Lineage tracking is maintained at
  every view-mutating site I could find: step fold (`:1616-1619`), coalesce
  kept-rows (`:1668-1677`), coalesce new row (`:1679-1682`), and
  `ResetVerified` (`:1405` clears the parallel array). A stepped or coalesced
  row under the candidate lineage lands in the segment, so tampering via
  extra candidate-lineage rows is caught; frozen operating rows are excluded
  by the lineage filter, so recovery is preserved.
- Digest parity for the equality itself: `AZClockCoverageEqual` (`:2544`)
  compares digest, sequence, policy generation, historical digest, rows,
  proof references, and chain digests. The segment's historical/generation
  come from the lineage descriptor, and the Controller builds the candidate
  lineage descriptor with `cand.policy.historical_digest`
  (`Controller.mqh:530-537` region, `lineages[n].historical_digest =
  cand.policy.historical_digest`); the service producer's `Coverage()` builds
  with `m_policy.historical_digest` / `m_policy.generation` and
  `previous_digest=""` (ClockProducer.mqh `Coverage`), matching the segment's
  `previous_digest=""`. No binding/previous-digest mismatch can silently
  pass, because those fields are either bound elsewhere (request/result/frame
  binding checks in `AZValidateClockCandidate`) or not compared at all — and
  the compared fields are exactly the coverage-identity fields.
- `AZValidateClockCandidate` (`ClockProvisioning.mqh:460-474`) now, after
  READY and verified-head equality: (1) refuses when whole replayed coverage
  is empty but carries proof references/digests, and (2) requires
  `AZClockCoverageEqual(segment_coverage, result.frame.coverage)`, else
  `operating_candidate_coverage`. The function still commits nothing, and a
  missing/unverifiable replay refuses before either check. No path mints
  authority on a coverage gap.
- Observation (not a graded finding): the empty-with-refs branch is
  defence-only as built — `BuildCoverage` sizes `row_proof_records` /
  `proof_chain_digests` exactly to the row count, so a zero-row coverage
  cannot carry references through that builder. The operative gate is the
  segment equality; the branch would only fire if a future builder broke
  the parallel-array invariant. Harmless, but it should not be quoted as a
  live refusal path.
- The native stepped test (`ClockIntegrationCases.mqh:1072`,
  `round18_item3_stepped_candidate_coverage_refused`) is correctly shaped:
  a real stepped producer stream (pair + polls via `AZCIFrame`, asserted
  1 coverage row) whose frame claims encoder-built empty coverage
  (historical/generation from the staged policy, digest via the real
  encoder) with the stepped head. It isolates the equality code, because
  native D2 steps fold as active rather than hitting the `candidate-`
  kind gate. NOT RUN, like all native cases here.

**Finding 1 — Minor (mirror parity): the Python mirror does NOT implement
segment semantics.** `validate_candidate_proof` (`clock_adoption.py:213`,
equality at `:268-284`) compares the WHOLE replayed coverage
(`cursor.ready_coverage()`, `clock_producer.py:795`) to the claim, and with
no coverage claim requires the replayed coverage to be empty. On a combined
recovery store (operating rows + candidate pair), native PASSES (segment
empty = frame empty) while the mirror REFUSES (replayed non-empty, no claim).
The mirror's (b) test (`tests/test_az03_native_round18_item3.py:128`)
confirms the gap: it uses a SEPARATE pair-only candidate store, not the
combined store, so it never exercises the combined case the native test
proves. The mirror also keeps its kind gate (steps under the candidate
lineage refuse there first), which the report discloses for (a) but the
report's §(a) Python paragraph never states the whole-vs-segment divergence.
Direction is fail-closed for the mirror (false refusal, not false authority)
and the mirror has no production caller, so this does not block acceptance —
but the mirror must either gain a segment comparison or carry an explicit
"candidate-stream-only, not combined-store" limitation. Owner: mirror owner.

## (b) RECOVERY CANDIDATE TESTS — GATE SHAPE VERIFIED; "RESOLVED" DOWNGRADED (Finding 2)

- Native positive (`ClockIntegrationCases.mqh:1142`) is genuine at the gate
  level, not a hand-built summary: a real operating stream (pair + step,
  1 coverage row) under the confirmed generation-1 policy, a real transition
  record (generation 1 → 2, real operating head digest/sequence, real
  candidate-policy digest) committed through the writer, then a real
  candidate pair (no polls) under the unconfirmed generation-2 policy on
  the SAME store, validated with BOTH lineages present. It asserts validation
  passes, candidate coverage empty, derived UTC matching the candidate
  lease, AND whole verified coverage still holding the 1 operating row —
  the exact fact that forces segment (not whole-stream) comparison.
- Native negative (`:1185`) is a real load-bearing control: same operating
  stream and candidate pair with NO transition record refuses with
  `operating_replay_lineage`, because the candidate lineage is neither
  active nor frozen nor `candidate-`/`transition-`-prefixed under `RoleOf`
  (`OperatingClock.mqh` role function). The positive case cannot pass
  vacuously.
- Python mirror test (`test_az03_native_round18_item3.py:128`) is honestly
  labelled a mirror test, and the synthetic caller-retained successor
  fixture was untouched and not re-labelled. Verified by reading both.

**Finding 2 — Minor (labelling): the sub-item (b) "RESOLVED" label is
downgraded.** What the tests prove is the candidate-gate shape with
operating lineages present — which is exactly the gap the Section C review
named ("no native test covers candidate validation with operating lineages
present"). What they do NOT prove is a full Controller `clock_recovery`
Confirm (commit, `StageWithCheckpoint`, preserved-operating-coverage
install). The implementer's own limitation 7 says this, but the summary
table still says "RESOLVED in code" without the qualifier. Correct status:
**RESOLVED (candidate-gate shape only); full recovery Confirm remains OPEN**
with the Windows lane. This is a handoff-labelling correction, not a code
defect, and it does not block Items 4–5 — provided no downstream handoff
quotes (b) as proving the recovery Confirm path.

## (c) 768 OPEN — VERIFIED, AND RETURNING IT OPEN IS CORRECT, NOT EVASION

- `AZBindingValid` (`Ownership.mqh:9-10`) requires only non-empty server,
  non-empty symbol, and decimal login/magic; `AZDecimalID` (`:7-8`) checks
  digits with no length cap. I found no length bound on any binding field
  anywhere in the ownership/binding code. A finite stored-head bound
  therefore cannot be *derived* from the code today — any bound is a chosen
  cap to be enforced, or a deployment measurement with a re-measurement
  trigger. The implementer could not have "decided" a derived bound, because
  none exists; choosing a cap unilaterally would constrain production
  broker bindings (server names, suffixed symbols, magic values) without
  design-owner authority. Returning this OPEN with exact options is the
  correct action.
- Arithmetic re-derived independently (and re-checked by direct computation):
  fixture binding 23 characters (15 + 1 + 6 + 1) → binding_bytes 39 →
  wrapped 739 + 2×39 = 817 ✓. A 1024 allowance admits binding_bytes ≤ 142
  (739 + 2×142 = 1023; 143 → 1025), i.e. at most 126 total binding
  characters (126 fits, 127 does not) ✓. Re-derived 48 h total under 1024:
  172800 × (4096 + 1024) + 134217728 = 1,018,953,728, under 1 GiB
  (1,073,741,824) with 54,788,096 remaining; the reserve-use estimate
  12,696,834 sits inside that remainder ✓. The wrapped-reading total under
  the old figure is 983,184,128 with 90,557,696 remaining, so the 768
  failure is indeed "never a bound for wrapped heads", not a 1 GiB
  overflow ✓.
- No constant changed, verified: no 1024/126 allowance appears in any
  production file; `768` in the touched native files occurs only inside
  timestamps/hex-adjacent literals, never as a bound; the new Python test
  records the arithmetic (fixture 817, formula, 126/127 boundary,
  re-derived total) without adopting the allowance. The 1 GiB, record
  (1048576), and batch (4096 / 256-per-batch) limits are present and
  untouched in the writer code (`OperatingClock.mqh:2225` `Begin`,
  commit batch 1..256, caps 1048576 / 1073741824). 768 is nowhere quoted
  as a bound in this item's new code or tests.
- The exact decision needed is correctly stated (approve the 126-char cap
  with enforcement point, approve a measured binding bound with its
  re-measurement trigger, or choose a head-format change), owned by the
  design owner. Grade: correct handling; no finding.

## (d) SERVICES LONG-ROOT — VERIFIED, WITH ONE NARROW WEAKENING STATED PLAINLY

- Exactly the two claimed fixed-offset sites were replaced: `Loop.Configure`
  (`Services/Loop.mqh:679-688`) and `Credentials.Load`
  (`Services/Credentials.mqh:57-64`) now call `AZStorageRootFromHome` and
  then feed the reconstructed root through `AZStorageDirectory`, requiring
  the reconstructed home to equal the input home. A whole-tree grep for
  home-based `StringSubstr` reconstruction finds no other site: the only
  remaining `StringSubstr(home,10,32)`-style text is the explanatory comment
  in `Ownership.mqh:69`, and the other `AZ03-Test/` occurrences are prefix
  gates (Controller EffectiveLive/activation, Broker testroot), not root
  reconstruction.
- `AZStorageRootFromHome` (`Ownership.mqh:77-84`) is sound segment parsing:
  home must end with `/`, the final 64 characters before it must be hex,
  root is everything before the final 65 characters; malformed homes
  refuse. It cannot smuggle a home across namespaces, because both callers
  re-validate through `AZStorageDirectory` (`:11-63`), whose Tester branch
  accepts only the long or short fixture roots and whose production branch
  requires exactly `AZ03-Native/` (`:57`). The short root is Tester-gated
  (`fixture_short`, `:53`), exactly as the ROUND16 P3 decision established
  for the Timer block.
- Fixture migration arithmetic: short root 40 chars vs long 43 → owner
  directory 105 vs 108 relative characters (40/43 + 64-hex hash + `/`),
  a 3-unit saving, so the reporting-machine destination moves 259 → 256
  if the 259 figure is taken as given; the delta (3) is verified, and the
  new tests assert machine-relatively (`resolved + 86 ≤ 258`) rather than
  hard-coding one machine's numbers, which is the correct form. The 258
  bound itself is unchanged (`AZOperatingProofPathCapacity`,
  `OperatingClock.mqh:35-59`: `n+86>258` refuses), and long-root refusal
  stays covered by the integration cases
  (`timer_original_home_bound_consistent`,
  `timer_short_root_overlimit_still_refused`,
  `ClockIntegrationCases.mqh:414,422`) plus the new bound-consistency case
  (`ServiceRuntimeCases.mqh:280`).
- **Plainly stated weakening (observation, not a graded finding):** the
  services suite no longer runs `Loop.Configure` / `Credentials.Load`
  against a LONG-root home — that combination is now covered only at
  helper level (the segment test, `ServiceRuntimeCases.mqh:272`, which
  parses both roots directly) plus the integration timer cases. The
  production-shaped path was never exercised by the services fixture
  (fixture roots are Tester-only by construction), and the helper is
  root-length-agnostic, so the practical loss is narrow — but the report's
  "what the services suite tests is not weakened" is true only with this
  qualifier. The migration does NOT smuggle a tester-only namespace into a
  production-shaped path: production roots, the Tester gate, and
  `CAZOwnership.Acquire`'s actual-root-length key derivation are all
  untouched, and `ServiceDeliveryCases.mqh` is test-only code.
- The stale OPEN LIMIT comment in `Ownership.mqh` is updated to record the
  resolution (the comment block now ends with the ROUND18 Item 3 (d)
  resolution note); no `OPEN LIMIT` marker remains in that file.

## (e) BOUNDED WRITER DECISION — SEQUENCE VERIFIED; ONE SAFETY-CASE LEG OVERSTATED (Finding 3)

- The documented startup sequence matches `ConfigureProducer`
  (`Services/Loop.mqh:833-914`) step for step: policy/map loaded check →
  journal verify-or-repair when `journal.bin` exists, else
  descriptor-only flag false (journal-absent RETAINED-OPEN, unchanged) →
  challenge read + binding check → proof store `Configure`, writer
  `Configure` → single lineage → writer `Begin` → producer `Configure` →
  Item 2(b) restore block (`HasHead()` guard at `:904`, fresh cursor driven
  to READY with a 1,000,000 guard, `RestoreViewFromCursor`, before
  `m_producer_configured=true` at `:914`) → configured flag. The Step
  config block matches too: 300 s cadence, 60 s after any config/
  credential/policy failure (`Loop.mqh` Step block), Telegram-only
  credential reload, `ReloadOperatingPolicy` only when `clock-policy.bin`
  exists, candidate acquisition only when a request file is present and
  not yet acquired. `OperatingProducerStep` (`:1017`) calls
  `ConfigureProducer` only while unconfigured and pairs only after it
  succeeds. The service program (`AZ03Network.mq5:59-69`) calls
  `Loop.Configure` once (NULL source selects the native SymbolInfoTick
  provider) and `Step` every second (`Sleep(1000)`). Staged startup is
  correctly stated as NOT implemented, with the pending-state plumbing
  still missing — it is not implied done anywhere.
- Safety-case legs (ii)–(iv) hold: per-batch work is bounded (writer
  commits enforce 1..256 records per batch; record cap 1048576 → at most
  4096 batches; 1 GiB byte cap; `Begin` at `OperatingClock.mqh:2225` loops
  the bounded `BeginStep` primitive, one batch per call); nothing pairs,
  publishes, or grants readiness until both replays reach READY (any
  failure returns before `m_producer_configured=true`, and
  `OperatingProducerStep` returns false); no HTTP, trading, or operator
  action runs inside either replay (file reads + digest folds only).

**Finding 3 — Minor (wording/availability): safety-case leg (i) is
overstated as written.** The report says "startup happens once per service
start, not once per Step". That holds only on the SUCCESS path. On failure,
`OperatingProducerStep` retries `ConfigureProducer` on the next clock Step
(Step sets `m_next_clock = now + 60` on producer-step failure), so a
persistently failing home repeats the full bounded replays at 60 s cadence
rather than paying the cost once. Each attempt is still bounded and
fail-closed, so this is not a safety defect — but the availability cost is
recurring under persistent failure, not one-time, and a long replay on a
failing home delays that Step's delivery/calendar actions each time. The
report's availability paragraph should be corrected to "once per successful
start; failed startups retry on the next clock Step". Owner: service owner
/ report author.

## (f) F1/F3 WORDING — SUBSTANCE TRUE; LINE CITATIONS STALE (Finding 4)

- The 5 corrected places in `round18-item2-report.md` now say the true
  things: §(a) step 4 names ChartEvent →
  `PublishStagedClockCandidateRequest` →
  `PublishClockCandidateRequest` → `Panel.PublishCandidateRequest` as the
  real route, with `StageClockCandidate` zero-callers/unwired and
  `Panel.PublishStagedCandidateRequest` test-only; the repair heading and
  paragraph name `ConfigureProducer`'s automatic verify-or-repair as the
  executable path and `RepairPolicyExport` as an unwired callable; the
  call-site bullets match. Verified against code: `ChartEvent` calls
  `PublishStagedClockCandidateRequest` (`Controller.mqh:1112`, Review
  branch), which calls `PublishClockCandidateRequest` (`:783` → `:793`),
  which ends in `Panel.PublishCandidateRequest` (`Panel.mqh:111`); the
  latch note in step 4 is consistent with (g).
- Call-site greps confirm no site was added or deleted:
  `StageClockCandidate` has zero callers (definition + comments only);
  `Loop.RepairPolicyExport` has zero callers (definition at
  `Loop.mqh:985` only; its callee `AZRepairPolicyExportFromJournal` keeps
  its production caller via verify-or-repair at
  `ClockProvisioning.mqh:592` ← `Loop.mqh:864`);
  `Panel.PublishStagedCandidateRequest` callers are native integration
  tests only (`ClockIntegrationCases.mqh:1008` Item 2 block, `:1205`
  and `:1212` Item 3 latch block). `AZRepairPolicyExportFromJournal`'s
  production caller remains verify-or-repair via `ConfigureProducer`.
- No other previous report was modified, as far as the tree can show: the
  only continuation files with mtimes after the Item 2 review (15:22) are
  `round18-item2-report.md` (15:35) and the new `round18-item3-report.md`
  (15:38). (No `.git` metadata exists in this tree, so this is mtime
  evidence, not a diff proof — same caveat as the implementer's report.)

**Finding 4 — Minor (report citations): the corrected bullets' line
numbers are stale Item 2-era numbers and do not match current source.**
Actuals vs cited: `PublishClockCandidateRequest` defined at
`Controller.mqh:793` (cited :766); `PublishStagedClockCandidateRequest`
at `:783` (cited :759); `StageClockCandidate` at `:771` (cited :747);
`Panel.PublishCandidateRequest` at `Panel.mqh:111` (cited :97);
`Panel.PublishStagedCandidateRequest` at `Panel.mqh:148` (cited :124);
`AZRepairPolicyExportFromJournal` at `ClockProvisioning.mqh:561` (cited
:537); verify-or-repair call at `ClockProvisioning.mqh:592` (cited :568);
`Loop.ConfigureProducer`'s verify call at `Loop.mqh:864` (cited :859);
`Loop.RepairPolicyExport` at `Loop.mqh:985` (cited :976); ChartEvent
Review call at `Controller.mqh:1112` (cited :1080-1085). Substance is
correct, but these pointers will mislead the next verifier if reused
uncorrected. Owner: report author — refresh the citations before the
return handoff quotes them.

## (g) F2 LATCH — MECHANICS VERIFIED; CONTROLLER GATE CODE-REVIEWED ONLY; RATIFICATION OWED (Finding 5)

- Mechanics verified in full: `Panel.mqh` latch member
  (`m_candidate_publish_failed`) is set ONLY on `PublishCandidateRequest`
  failure (`:111-114`, the single choke point — both the Controller route
  and the Panel staged route funnel through it), cleared on success, on
  `Stage` (`:67` body), and on `Cancel` (`:97`, unconditional — no pending
  guard), and deliberately KEPT by `Confirm` (Confirm body touches pending/
  preview only) so the Controller's `Apply`, which runs after Confirm,
  still sees it. `Controller.mqh` `ClockCandidateCheck` (`:503`) checks
  the latch only inside the file-absent branch (`:514-515`), after the
  published gate and before the legacy absent-returns-true branch: a
  present file proceeds to full validation exactly as before, latch or
  not. The published branch itself refuses deleted-after-publish with
  `operating_candidate_absent` (`ClockProvisioning.mqh:367-368`), so the
  latch does not need to cover that case. Scope is narrow by construction:
  `ClockCandidateCheck` callers are only `clock_lease_policy` (`:577`)
  and `clock_recovery` (`:623`) — no cross-action denial of service.
- Fail-closed assessment: the change is a deliberate tightening in the
  fail-closed direction (a failed publication can no longer silently
  downgrade a candidate-evidence Confirm into a no-evidence Confirm), and
  it introduces no permanent lockout: recovery is Cancel (unconditional,
  clears the latch) followed by a fresh Stage with a legacy Confirm
  (never-attempted path, latch clear), or a fresh Stage + re-Review with
  a successful republication (clears the latch). A restart clears both
  stage and latch (in-memory Panel state). The one availability cost that
  must be named: while publication persistently fails (e.g. an over-limit
  home on that machine), that clock action cannot be Confirmed on that
  machine until publication succeeds or the operator abandons via Cancel
  and re-stages — legacy Confirm is unavailable for that stage. That is
  the intended consequence of the tightening, not a bug, but it is a
  semantic change to operator workflow, which is why ratification matters.
- Precision correction (folded into Finding 5): because `Panel.Confirm`
  consumes the stage BEFORE `Apply` runs (`Controller.mqh:807`:
  `Panel.Confirm(...) && Apply(...)`; same order via `ChartEvent`'s
  confirmed path, `Panel.mqh:187`), a latch refusal at Apply time leaves
  the stage already consumed. The report's "re-Review to republish"
  shorthand therefore means a FRESH Stage (via ReviewFile) + republish,
  not a republication of the consumed stage. Operators are not locked
  out — Cancel + fresh Stage always works — but the recovery sentence
  should say so explicitly.
- Native latch tests (`ClockIntegrationCases.mqh:1207-1216`, 4 asserts)
  correctly assert the Panel mechanics: failed publish on an over-limit
  home (resolved 173, destination 259, `operating_path_capacity`) sets
  the latch with the published flag clear; Cancel clears it; a second
  failed publish sets it again; a new Stage (here a `Pause` action, which
  correctly proves the latch is per-stage, not per-action) clears it. The
  padding loop fails closed (assert requires resolved length exactly 173)
  rather than passing vacuously, as the report's limitation 8 states.
  Python mirror tests (3) match: latch refuses absent, never-attempted
  keeps legacy, present file still validated in full
  (`clock_adoption.py:638-664`, `publish_attempted` parameter).
- Boundary observation (not a finding): the latch covers Panel publication
  attempts only. A `PublishClockCandidateRequest` failure BEFORE the
  Panel call (challenge fetch, non-clock action check) sets no latch —
  correct, because no publication was attempted and no file expectation
  was created; the operator still gets an explicit ChartEvent error.

**Finding 5 — Minor (process): the latch choice lacks recorded
ceremony-design-owner approval.** The Item 2 review assigned this exact
decision to the ceremony-design owner ("accept the legacy fallback, or add
an attempted-publish latch"). The Item 3 report chooses the latch on the
implementer's own justification and records only that the ceremony-design
owner "owns any future change to the latch semantics". Given the
fail-closed direction, narrow scope, and explicit escapes, this does not
fail the item — but the latch semantics must be ratified by the
ceremony-design owner before any handoff describes the ceremony as
design-approved. Owner: ceremony-design owner.

**Controller-gate limitation — acceptable for PASS WITH LIMITATIONS, not
for a stronger verdict.** The implementer's disclosure is accurate: the
three-line `ClockCandidateCheck` latch gate is code-reviewed only. No
native test drives a full Controller Confirm with the latch set (grep for
`PublishFailed` in `mt5/Tests/` finds only the integration Panel tests),
and the controller suite gained zero asserts deliberately (executed-count
semantics). Windows must confirm the end-to-end ChartEvent-fail →
Confirm-refused path on the real run. Panel mechanics + code-reviewed gate
+ Python mirror is enough for a code-level PASS WITH LIMITATIONS; it is
not end-to-end proof, and this review does not claim it as such.

## (h) COUNTS AND SCOPE — VERIFIED WHERE VERIFIABLE

- `suites.json` re-summed independently: total **3677** (current file sum),
  with `clock_integration` 84, `services` 357, `controller` 334,
  `clock_provisioning` 81, `clock_producer` 85. The claimed before/after
  (3667 → 3677, integration 77 → 84, services 354 → 357) is arithmetically
  consistent with those currents and the +10 delta.
- Literal `AZAssert(` recount (comment-stripping, same method as the
  baseline): `ClockIntegrationCases.mqh` 83, `ServiceRuntimeCases.mqh`
  160, `ClockProvisioningCases.mqh` 80, `ClockProducerCases.mqh` 84,
  `ControllerCases.mqh` 185 — all exactly matching the report's
  after-values. Integration suites (84) = literals (83) + 1 under the
  literal+1 harness convention, consistent with the report.
- All 10 new native asserts exist and are straight-line: integration 7
  (`:1072` (a), `:1142` + `:1185` (b), `:1207,1209,1213,1216` (g)) and
  services 3 (`ServiceRuntimeCases.mqh:262,272,280` (d)).
- Caveat carried (not a new finding): before-values cannot be
  independently verified in this tree (no `.git` metadata), so the deltas
  rest on the report's before-counts plus the verified after-counts; and
  the services +3 rests on the other services files being unchanged, as
  the report itself discloses. Windows observed counts remain the
  authority, and 3677 stays a prediction until then.
- Guard check (spot-verified, not diff-proven): 258 bound
  (`OperatingClock.mqh:53-59`), 600/300/3000 limits, 2000 ms agreement,
  `release_producer_unavailable` (`Controller.mqh:465`), Tester-only
  EffectiveLive, 1 GiB / 1048576 / 256-batch limits all present in code;
  no guard constant was changed in any file this item touched, and no
  existing assert text was altered in the files I recounted (new asserts
  are additive `round18_item3_*` names; `ServiceDeliveryCases.mqh`
  carries no new asserts, only the fixture-root migration). The existing
  Section C candidate-validate pass case now additionally traverses the
  segment-equality check (pair-only segment empty = frame empty) and
  should still pass — NOT RUN here, Windows must confirm, as the report
  states.

## RE-RUN COUNTS (independent, this review)

- New Python file `tests/test_az03_native_round18_item3.py`: **10 passed,
  0 failed, 0 skipped** — breakdown verified by test name: 4 (a), 1 (b),
  1 (c), 1 (d), 3 (g).
- Focused regression set (new file + Item 2 + Section C, clock_adoption,
  sectionB, clock_producer, clock_producer_extra, coalesce_digest_p2,
  controller_recovery_p2p4, operating_certification, path_bound_p1p3,
  controller, sectionA, broker_driver): **261 passed, 1 skipped
  (pre-existing), 0 failed** — exactly matching the report's claim
  (Item 2 review's 251 + 10 new).
- Scoped Ruff (`python -m ruff check src/az03_native/clock_adoption.py
  tests/test_az03_native_round18_item3.py`): **all checks passed**
  (standalone `ruff` binary is absent on this machine; the module
  invocation is the check that ran).
- Full pytest NOT run and NOT claimed (environmentally blocked partial
  tree, as the report states); the stale activation accounting test
  (332 vs 334) predates this work and is untouched.

## FINDINGS SUMMARY

| # | Grade | Finding | Owner |
|---|---|---|---|
| 1 | Minor | Python mirror compares WHOLE replayed coverage, not the candidate segment; on a combined recovery store native passes while the mirror refuses; mirror (b) test uses a separate candidate store. Fix mirror or document candidate-stream-only limitation. | Mirror owner |
| 2 | Minor | (b) "RESOLVED" downgraded: native tests prove the candidate-gate shape only; full Controller `clock_recovery` Confirm remains OPEN. | Windows lane (test) / report author (label) |
| 3 | Minor | Safety-case leg (i) overstated: failed startups retry `ConfigureProducer` on the next clock Step (60 s), so a persistently failing home repeats bounded replays; "once per service start" holds only on success. | Service owner / report author |
| 4 | Minor | Corrected Item 2 bullets' line citations are stale (Item 2-era numbers; actuals listed in §(f)). Substance true; refresh before reuse. | Report author |
| 5 | Minor | Latch semantics chosen by the implementer without recorded ceremony-design-owner approval (Item 2 review assigned the decision to that owner); also the recovery sentence should state the refused stage is already consumed, so recovery needs a fresh Stage. | Ceremony-design owner |

None of these is Critical or Important; none blocks Items 4–5.

## LIMITATIONS WITH OWNERS (carried, not closed by this review)

1. **Native compilation unproven, all 10 new native asserts NOT RUN**
   (owner: Windows operator). Windows must compile EA + service on the
   exact frozen source and report observed counts per suite and total
   against the 3677 prediction.
2. **Controller latch gate not natively asserted** (owner: Windows lane).
   Panel mechanics are natively asserted; the end-to-end
   ChartEvent-fail → Confirm-refused path must be confirmed on the real
   run.
3. **Latch semantics await ceremony-design-owner ratification**
   (Finding 5; owner: ceremony-design owner).
4. **Wrapped-head 768 decision OPEN** (owner: design owner) — no bound
   constant changed; 1024 / 126 characters / 1,018,953,728 must not be
   quoted as adopted.
5. **Full recovery Confirm still OPEN** (Finding 2; owner: Windows lane)
   — gate shape proven in code only; Controller `clock_recovery` Confirm
   end-to-end unproven.
6. **Python mirror segment parity OPEN** (Finding 1; owner: mirror owner).
7. **Staged service startup NOT implemented** (owner: service owner) —
   single-shot `Begin` + single-shot restore replay remain at service
   startup under the documented (corrected per Finding 3) safety case.
8. **Services +3 and suite deltas rest on the unverifiable-in-tree
   baseline** (owner: parent/coordinator at push time) — confirm by a
   push-time diff against remote head `5e67416`; no push made or
   authorised here.
9. **Section C candidate-validate pass case through the new segment check
   NOT RUN** (owner: Windows lane) — must be confirmed, not assumed.
10. **Pre-existing carried items untouched here** (owners as previously
    recorded): Section C L5 producer candidate mode, journal-absent
    RETAINED-OPEN, stale activation accounting test (332 vs 334), and all
    ROUND14/ROUND16 external gates (real Observe ≥ 2 days + rollover +
    accepted setup on the FINAL build, trust ceremony C1–C8, final
    freeze/review/certificate, user Live decision, Telegram only with
    separate permission, push only with separate go-ahead).

## WINDOWS MUST DO (explicit)

On the exact frozen source: compile EA and service (0 errors / 0 warnings
is the prior bar, not a result claimed here); run the guarded native
invocation; report observed counts per suite and total against the 3677
prediction; confirm the Section C candidate-validate pass case still
passes through segment equality; confirm the stepped-refusal, recovery
positive/negative, Panel latch mechanics, and services short-root /
segment / bound-consistency cases; confirm the end-to-end
ChartEvent-fail → Confirm-refused latch path; ratify (via the
ceremony-design owner) the latch semantics; and decide the wrapped-head
question (c) or carry it explicitly OPEN to the design owner. Until those
results exist, this item is code-complete only, and no release, Observe
acceptance, or Live claim follows from it.
