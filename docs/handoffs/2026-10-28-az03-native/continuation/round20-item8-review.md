# ROUND20 Item 8 — INDEPENDENT REVIEW (carried source/design items)

- Reviewer: independent of the Item 8 implementer. Nothing below takes the
  implementer report on trust: every native line, mirror recompute, latch
  path, arithmetic figure, registry total, and test count cited below was
  re-read, recomputed, or re-run by this reviewer from source in
  `~/workspace/az03/d4f497c/` only. Older trees untouched.
- Reviewed: `docs/handoffs/2026-10-28-az03-native/continuation/round20-item8-report.md`
  (implementer report), `CONTINUE-HERE-ROUND20.md` (item 8), the Item 3 fix
  note (`round20-item3-fix-report.md`) and fix review
  (`round20-item3-fix-review.md`), and the Item 7 review
  (`round20-item7-review.md`) for the carried observations.
- **All native cases are NOT RUN on this machine** (no MT5 / MetaEditor /
  PowerShell / Wine / runner / private state) and **compilation is unproven
  here**. This review is code review only: not Windows/MT5 proof, not
  release certification, not native acceptance, not real Observe evidence.
- Hard rules kept: no push, no Live enablement, no production EA attach or
  AlgoTrading change, no migration commit (Observe-only), no real Telegram
  send, no real trade/SLTP, no trust-key action, no guard or production
  bound loosened, no implementer report or source file edited. This review
  file is the only file written. No private bindings / journal / ledger /
  account / credential / key / binary / `.tmp` content is included below.
  Latch semantics are NOT ratified by this review.

## Verdict: PASS WITH LIMITATIONS

Item 8 may proceed to Task D with the limitations below carried as
documented limitations. **No fix worker is required before Task D** for
any finding here: all three findings are Minor (documentation line
drift, one undisclosed mirror-descriptor gap, one test-strength
weakness), none changes a disposition, a code behavior, or a count,
and none is a production defect. Task D must, however, carry findings
M-1 and M-2 explicitly (do not re-quote the report's drifted line
numbers without re-grepping, and do not describe mirror
`validate_candidate_proof` as fully native-equivalent on descriptor
handling until M-2 is closed or accepted). If Task D prefers, M-1 can
be closed by a one-paragraph erratum note appended to the Item 8
report file family (never by editing the Item 8 report itself); M-2
and M-3 need no code change before Task D.

- Critical: 0. Important: 0. Minor: 3.
- Claims: (a1) CONFIRMED, (a2) CONFIRMED with residual honestly scoped,
  (a3) CONFIRMED as fail-closed OPEN, (b) CONFIRMED as PARTLY CLOSED /
  NOT ratified, (c) CONFIRMED as OPEN (not adopting is the right call),
  (d) CONFIRMED in substance (line ranges drifted, see M-1), (e)
  CONFIRMED complete, scope CONFIRMED with the no-git caveat, tests
  CONFIRMED by re-run.

## 1. (a1) Transition-proof digest — CONFIRMED (mirror only)

Native derivation chain, re-read from source (not copied):

- `mt5/Include/AZ03/Controller.mqh:661` is exactly
  `proposal.policy.confirmed=true;`, after the self-confirm refusal
  (`:642-643`) and `ClockCandidateCheck` (`:647`, so the candidate-file
  digest check still sees unconfirmed bytes) and before
  `AZClockRecoveryStageWithCheckpoint` (`:669`).
- Inside `StageWithCheckpoint` (`mt5/Include/AZ03/OperatingClock.mqh`),
  `new_policy` is that flipped copy, and every field the report names
  derives from it at the exact lines cited: `new_policy_digest` `:2529`,
  lineage root binding it `:2540`, transition `new_lineage_root` `:2542`
  and `new_policy_digest` `:2546`, transition digest `:2549`, lineage id
  via `AZClockLineageId` `:2550`, new lineage transition digest `:2552`.
- Confirmed-flag encoding: `AZOperatingCodeAZClockLeasePolicy`
  (`OperatingClock.mqh:149`) encodes `confirmed` as a bool, and Python
  `_enc_lease_policy` (`src/az03_native/service_contracts.py:866`)
  encodes it identically (same field order, bool last), so pre-confirm
  and flipped digests genuinely differ on the flag alone. Confirmed.

Mirror recompute, re-read (`service_contracts.py`, `recovery_confirm`,
`:3224` ff.):

- On the success path only (all refusal paths raise before any flip),
  on a `copy.deepcopy` of the candidate, it flips checkpoint policy and
  last-lineage policy (Item 3 C1 behavior, unchanged), then, only when
  a staged transition proof with all three flip-independent fields
  (`old_lineage_root`, `new_historical_digest`,
  `consumed_mapping_digest`) is present AND the new lineage already
  carries a transition digest, recomputes: flipped policy digest via
  `policy_digest`, new root as
  `_sha_text(old + new_hist + flipped + consumed)` (exactly the native
  `:2540` formula with `old_lineage_root == checkpoint.lineage_root`,
  `new_historical_digest == new_map_digest`,
  `consumed_mapping_digest == consumed_digest`), transition proof
  `new_policy_digest` / `new_lineage_root`, lineage id
  `lineage-<generation>-<flipped_digest>`, and the new lineage
  transition digest as SHA256 of the re-encoded transition proof.
  This covers exactly the flipped-derived fields and nothing else:
  prior lineages are never touched (only `lineages[-1]` is written),
  and the staged input is never mutated (all writes are on the
  deepcopy). The digest-failure early return and the already-flipped
  identity return are both present as described.
- The Panel-direct `confirm_policy` path (`clock_adoption.py:321`) was
  not given transition recompute; it carries no transition proof, so
  the report's "untouched" claim holds (grep finds no
  `transition_proof` handling added there).
- Discriminating test, re-run and read
  (`tests/test_az03_native_round20_item8.py:114`): pre-confirm vs
  flipped bytes differ ONLY in `confirmed`, the staged proof binds
  the pre-confirm digest, the committed proof binds the flipped digest
  (and differs), lineage id / root / transition fields follow flipped
  bytes, the new lineage transition digest equals an independently
  re-encoded transition digest, the prior lineage is byte-identical,
  and the staged input object is unmutated. The test genuinely
  discriminates: under the pre-Item 8 code the committed proof would
  still bind the pre-confirm digest. The identity control (`:161`)
  honestly notes it is mirror-only (native Apply refuses self-confirm
  before staging), so it makes no false native claim.

## 2. (a2) Candidate-segment — CONFIRMED (mirror only), residual honestly scoped

Segment definition, compared field by field:

- Native `VerifiedCoverageForLineage` (`OperatingClock.mqh:1818` ff.):
  requires verified state, filters view rows by lineage id, heads the
  result with the caller-supplied historical digest / generation,
  sets `previous_digest=""`, `sequence` = filtered count, and digests
  the result. Mirror `ReplayCursor.segment_coverage`
  (`src/az03_native/clock_producer.py:800-819`): requires READY,
  active lineage → `_view`, any other lineage →
  `_frozen_coverages.get(id, [])` (empty, never another lineage's
  rows), headed by the caller-supplied descriptor values via
  `_coverage_dict` (`:880`, same `previous_digest=""`, sequence =
  view length, digest over the same shape). Same definition, same
  edge cases (no rows → empty coverage; unready → refusal).
  The active/frozen partition matches the native filter because
  `_fold_step` / `_fold_coalesce` route active-role rows to `_view`
  and frozen-role rows to `_frozen_coverages`, and `_lineage_role`
  (`:1015` ff.) selects the active lineage as the last descriptor
  (or the `active`-flagged one).
- Descriptor-before-replay ordering matches native: native
  `AZValidateClockCandidate` (`mt5/Include/AZ03/ClockProvisioning.mqh:408`
  ff.) resolves the lineage descriptor (loop over `lineages[]`) BEFORE
  `cursor.Advance`, and refuses `operating_candidate_lineage` when
  none matches. Mirror `validate_candidate_proof`
  (`clock_adoption.py:213` ff.) resolves the descriptor before
  `cursor.advance` and refuses `operating_candidate_lineage` for a
  missing descriptor or one without a historical digest / generation,
  accepting both producer-style (`generation` direct) and
  checkpoint-style (`policy.generation`) descriptors. The no-claim
  rule is now segment-empty and the empty-with-proof-refs check runs
  on the segment, as claimed.
- Two-lineage fixture, read and re-run
  (`test_az03_native_round20_item8.py:256,290`): stepped producer A
  plus a pair-only lineage B in one chain, no transition record, B
  pair records remapped (sequences, chain digests, quote
  `active_lease_record`, lease HTTP refs) with the same policy fields
  so lease continuity passes. Cursor level: segment(A) equals A's full
  stepped coverage (rows, proof records, chain digests, digest,
  sequence) while ready coverage is B's empty view and segment(B) is
  empty. Validate level: candidate B with an empty claim PASSES when
  B is non-active (lineages `[b_desc, a_desc]`, so A is last/active —
  the discriminating order; the old active comparison refused here
  because ready coverage was A's stepped rows), passes when B is
  active, a stepped lineage claimed empty still refuses via the kind
  gate (`operating_candidate_coverage`), and a missing descriptor
  refuses `operating_candidate_lineage`. The discriminating
  non-active-candidate case is real and passes.
- Residual limitation, judged honestly scoped and correctly owned:
  a combined store WITH a post-transition lease still cannot be
  replayed to READY by the mirror cursor. Verified in code:
  `_fold_transition` (`clock_producer.py:1275` ff.) only sets
  `_frozen=True` and does not reset the active lease, so a
  new-generation lease after the transition trips the active-lease
  continuity check in `_fold_lease` (historical / generation /
  policy-id mismatch → `operating_lease_proof`). The report states
  exactly this mechanism, scopes it to the cursor (not the segment
  comparison, which is now native-shaped), assigns it to the mirror
  owner, and makes no replay-semantics change here. That is the
  correct scope and owner for a mirror-cursor limitation; it does not
  undermine the segment CLOSED disposition, but end-to-end
  combined-store validation through a transition remains unproven in
  the mirror and must not be quoted as proven.

## 3. (a3) Journal-absent — CONFIRMED fail-closed OPEN

- Mirror: `service_startup_policy` (`clock_adoption.py:547` ff.)
  still defaults `allow_descriptor_only=False`, and only an explicit
  opt-in with a digest- and binding-matching descriptor returns mode
  `descriptor_only_retained_open` (`:584-592`). I ran the default
  path myself: a journal-absent input refuses with
  `operating_policy_authority_absent` — a refusal, not silent
  acceptance. The fail-closed claim is therefore behaviorally true,
  not just a default-value claim.
- Native divergence confirmed: `Services/Loop.mqh:273` and `:867`
  comments still contain `RETAINED-OPEN` for the journal-absent
  descriptor-only branch, with the unchanged closure condition
  (confirmation on the real service host that the service home IS
  the EA owner directory, then the else-branch must refuse).
- Disposition judged right: deliberately NOT flipping the mirror
  default to the riskier native default is correct — flipping it
  would loosen a fail-closed mirror gate toward production behavior
  that is itself unconfirmed. Parity is NOT claimed by the report,
  and this review agrees parity must not be claimed.

## 4. (b) Latch — CONFIRMED PARTLY CLOSED, semantics NOT ratified

Coverage map, checked path by path against code (names, not the
report's line numbers — see M-1 for the drift):

- L1 failed-publish sets latch, published flag clear: real.
  `Panel.mqh:113` is the single choke point (both the Controller
  route and the Panel staged route funnel through
  `Panel.PublishCandidateRequest`; `Controller.mqh:831` ff. builds
  the candidate and returns `m_panel.PublishCandidateRequest`,
  and `Panel.mqh:162` does the same). Native assert
  `round18_item3_panel_failed_publish_sets_latch` exists.
- L2 Cancel clears latch: real (`Panel.mqh:97`, unconditional).
  L3 second failed publish sets latch again: real, assert exists.
- L4 new Stage clears latch: real (`Panel.mqh:76`, Stage resets the
  latch; the native assert stages a Pause action, proving per-stage
  rather than per-action semantics).
- L5 successful republication clears latch: CLOSED by this item,
  NOT RUN. The new assert
  `round18_item3_panel_success_clears_latch`
  (`ClockIntegrationCases.mqh:1434`) exists exactly once (grep count
  1), is straight-line (no loop or guard around it), and sits in
  `AZClockIntegrationCases()` which the harness calls once
  (`mt5/Experts/AZ03Harness.mq5:229`), so it executes exactly once
  in the clock_integration suite only. It tests what its name
  claims: after two failed publishes (with Cancel + re-Stage
  between), the same panel is re-Configured to a fitting home
  (`AZCIHome("ok")`, `AZCIMakeDirs`) and the still-pending stage2
  publishes — asserting publish success AND published flag set AND
  latch clear. `Panel.Configure` (`Panel.mqh:53` ff.) touches only
  binding/directory/visible, never latch or pending state, so the
  "still-pending stage2" premise holds. The 206-unit arithmetic
  checks out given the reporting machine's inputs (relative 55 =
  10 + 32 nonce + 1 + 12 `clockint-ok/`; 55 + 65 Common/Files + 86
  suffix = 206, 52 under the 258 bound); the Common-58 input itself
  is a reporting-machine value and cannot be re-verified on this
  machine, but the assert fails closed (publish must succeed) on a
  longer-Common machine rather than passing vacuously, as claimed.
  It asserts the existing `:114` clear-on-success and changes no
  semantics.
- L6 latch + absent file → Confirm refuses: correctly OPEN
  (Windows lane). The gate is exactly three lines in
  `ClockCandidateCheck` (`Controller.mqh:503` ff., file-absent
  branch: latch set → `operating_candidate_publish_failed`, latch
  clear → legacy `true`), callers are only `:577`
  (`clock_lease_policy`) and `:647` (`clock_recovery`), and the
  mirror tests (`test_item3_latch_absent_after_failed_publish_refused`
  etc. in `test_az03_native_round18_item3.py`) test the gate
  function only, not end-to-end ChartEvent-fail → Confirm-refused.
  Not closing L6 with a new controller assert here is defensible:
  the controller suite uses executed-count semantics and ROUND18
  Item 2 deliberately added zero controller asserts for that reason;
  a suite-count change belongs to a future controller item.
- L7 latch + present file → full validation: correctly OPEN with
  L6. The published branch validates in full regardless of the
  latch (present-file path proceeds past the latch branch), and no
  native test drives a full Controller Confirm with the latch set.
- L8 never-attempted + absent → legacy path: correctly COVERED in
  mirror and code-reviewed natively — the gate sits after the
  published gate and before the legacy `return true`, so the
  legacy path is unchanged when no publication was attempted.
- L9 published-then-deleted → `operating_candidate_absent` (not a
  latch case): confirmed at `ClockProvisioning.mqh:367-368`; the
  latch correctly does not need to cover it.
- L10 pre-Panel failure sets NO latch: correctly OPEN and
  correctly characterized as a boundary observation, not a semantic
  change to close. Verified the mechanism:
  `Controller.PublishClockCandidateRequest` (`Controller.mqh:831`
  ff.) fails on a non-clock action (`panel_request`) or a challenge
  fetch failure BEFORE reaching `m_panel.PublishCandidateRequest`,
  so no latch is set and no file expectation is created. No native
  or mirror assert covers it, as the report states.
- L11 restart clears stage + latch: constructor-evident
  (`Panel.mqh:52` initializes the latch false; Panel state is
  in-memory), correctly described as not meaningfully testable
  natively and not a gate for this item.
- L12 latch kept by Confirm so Apply sees it: confirmed by code
  read — `Panel.Confirm` (`Panel.mqh:90-96`) touches only the
  staged request, pending flag, and preview, never the latch; and
  `Controller.Confirm` (`Controller.mqh:845`) is exactly
  `Panel.Confirm(...) && Apply(...)`, so Apply runs after Confirm
  and still sees the latch. Folds into the L6 Windows confirmation,
  as stated.
- L13 refused stage is consumed → recovery needs fresh Stage +
  republish: correctly OPEN with the ceremony-design owner via
  §2.3 Q2. The in-code message at `Controller.mqh:515` still reads
  "re-Review to republish" (verified, not edited), and the
  correction logic holds: `Panel.Confirm` consumes the stage
  before `Apply` runs, so a latch refusal at Apply time leaves
  the stage already consumed.
- No ratification anywhere: searched the report and the changed
  code for ratifying language. Every ratification-adjacent sentence
  in the report says the opposite — "Semantics are stated as
  IMPLEMENTED, not as ratified", "still UNRATIFIED", "no handoff
  may describe the ceremony as design-approved on this item's
  authority", and §2.3 is framed entirely as questions owed
  (Q1–Q3) with evidence owed back (owner name + date, Windows
  L6/L7 confirmation). The §2.3 text itself is complete and
  exact: semantics 1–4 as implemented, the availability cost, and
  Q1 (ratify vs legacy-fallback), Q2 (correct "re-Review" to
  "fresh Stage (via ReviewFile) + republish"), Q3 (any additional
  escape). No latch set/clear condition, gate position, error code,
  or scope was altered by this item (the only latch touch is the
  new test assert).
- "In-code message text not edited" decision: AGREED. The message
  is production user-facing text and its correction is inseparable
  from the ratification decision (Q2): editing it silently would
  pre-empt the ceremony-design owner's answer while leaving the
  misleading guidance in operator hands either way. The cost is
  real (the current text misdescribes recovery until ratification),
  but it is disclosed, carried OPEN via Q2, and the corrected
  sentence is stated in the report (§2.1 item 6, §4 entry 21) for
  all future handoffs to use. A silent implementer edit would have
  been the worse option.

## 5. (c) Stored-head 768 / budget — CONFIRMED OPEN, not adopting is the right call

Arithmetic recomputed by this reviewer from the code, all figures
reproduced exactly:

- `measure_capacity_components` (`clock_producer.py:2181` ff.)
  returns raw head payload 350, complete wrapped head 817,
  reserve-use estimate 12,696,834.
- Fixture binding is 23 characters
  (`round14-fixture` 15 + `1` + `NAS100` 6 + `1`), so
  `binding_bytes = 23 + 16 = 39` (4 length prefixes) and
  `wrapped = 739 + 2 × 39 = 817`. General form
  `771 + 2N`: at N = 126, `771 + 252 = 1023 ≤ 1024`; at N = 127,
  `1025 > 1024`. The 126 figure is arithmetically correct AS a
  consequence of a 1024 allowance.
- 48 h model: `172800 × (4096 + 1024) + 134217728 = 1,018,953,728`
  (remainder 54,788,096); at measured wrapped 817:
  `172800 × (4096 + 817) + 134217728 = 983,184,128` (remainder
  90,557,696). Reserve-use 12,696,834 is below either remainder.
  768 fails definitionally: `817 > 768`, so 768 was never a bound
  for wrapped heads — but the 1 GiB total still fits at 817.
- Enforced bounds verified: `PROOF_MAX_BYTES = 1073741824`,
  `PROOF_MAX_RECORDS = 1048576` (`service_contracts.py:837-840`),
  batch ≤ 256 records / record ≤ 65536 bytes
  (`clock_producer.py:538-556`, cursor gates `:814`, `:979`).
  These already bound retained bytes independently of any head bound.
- `AZBindingValid` (`mt5/Include/AZ03/Ownership.mqh:9-10`) checks
  ONLY server/symbol non-empty and decimal login/magic — no length
  cap on any binding field. All production call sites
  (`ClockProducer.mqh`, `Credentials.mqh`, `Loop.mqh`,
  `Activation.mqh`, `Broker.mqh`, `BrokerSessionsDriver.mqh`)
  funnel through this one function, so adopting 126 would
  genuinely add a new production refusal for previously accepted
  bindings (at `AZBindingValid`, head encode, or writer preflight
  — none of which caps length today). That is a design decision,
  not arithmetic, and an implementer must not adopt it by
  arithmetic. Likewise the 4096/s and per-second-head model inputs
  are plan assumptions, not code paths (batches are bounded by
  256 records / 65536 bytes per record, not 4096 bytes; retained
  bytes are enforced only against the 1 GiB total). Returning OPEN
  with the exact A/B/C decision question (§3.3: 126-cap with
  enforcement point + error code, measured bound with
  re-measurement trigger, or head-format change) is the right
  call, and the single disposition correctly covers both the
  ROUND18 stored-head decision and Item 2's wrapped-head 768/48h
  decision (same decision, not two).

## 6. (d) Stale wording — CONFIRMED in substance (see M-1 for line drift)

- Rule honored: no earlier report was rewritten. The addendum
  (§4, 21 entries) re-states corrections in one place, and the
  single in-file correction is the Item 7 M-3 comment, fixed in
  place because the comment itself was wrong.
- Spot-checked against source (7 entries, including Item 2 wording
  and Item 7 minors):
  - Entry 5 (Item 3 M3): `ControllerCases.mqh:801` still reads
    "is the full 2000 ms" — deliberately byte-unchanged — and
    assert `:912` is still at line 912 with its
    `tip2.policy.confirmed` conjunct intact. The decision to
    leave the comment (editing it would shift every later line,
    including `:912`, for no behavioral gain) is preserved, and
    this addendum does not override it.
  - Entry 14 (Item 7 I-1): the tracked script's parameter block
    (`scripts/test_az03_mql5.ps1:2-12`) contains no general
    timeout parameter — only `ReplayTimeoutSeconds`, applied to
    the replay suite alone (`:430-432`); clock_producer,
    clock_integration, and strategy fall through to the 55 s
    default (`:432`, controller 600 at `:431`). The corrected
    routing (user go-ahead for a temporary tracked-script change
    OR explicit user approval of an untracked invocation; the
    Windows lane cannot authorize it alone) is accurate.
  - Entry 15 (Item 7 M-1): `StrategyCases.mqh:166` confirms the
    Seed loop is `i<=stop` (valid seeds 347, valid total 361,
    corrected total ≤ 844), so "<~900" and FINITE stand.
  - Entry 16 (Item 7 M-2): sliced loops at
    `ClockProducerCases.mqh:698/:706` are hard-guarded at 100,000;
    "~520" is an approximation, as stated.
  - Entry 17 (Item 7 M-3): substance correct — the next file
    assert after `clockint_bar_developing_h1_exemption` (`:1044`)
    is `clockint_bar_no_late_signal` (`:1046`, file assert 72),
    and the orphan asserts follow after the bar-done print. The
    new comment text states exactly this and marks the correction
    as Item 8 / review M-3. (Its cited line range drifts; see M-1.)
  - Entry 18 (Item 7 M-4): `AZPathPadRelative` is at
    `ClockProducerCases.mqh:123` with its guarded loop at `:129`;
    the integration observation `while` is at
    `ClockIntegrationCases.mqh:331` (deadline `:330`); the Loop
    restore block is at `mt5/Include/AZ03/Services/Loop.mqh:924-930`
    (Advance loop `:925-927`, `RestoreViewFromCursor` `:930`).
    All match the addendum's corrected actuals.
  - Entry 19 (Item 7 M-5): `AZControllerManagementFixCases` is
    called only from the full-order path (`ControllerCases.mqh:1071`);
    the standalone path (`:1067-1069`) calls only
    `AZControllerLocalInputCases`. The "phase Tick2 callbacks from
    the management-fix cases" wording is the correct carry.
  - Item 5 M1 (via §5): `BrokerSessionsDriverCases.mqh:311`
    confirms the Fixture H assert checks Pump failure +
    `Sequence()==2` + `ActiveDay()==wednesday` without the
    `StringFind(driver.Diagnostics(), "trade index=8 present")`
    conjunct that Fixture A has at `:99`. Correctly left OPEN
    (adding it blind risks breaking a passing native assert if
    Fixture H's Diagnostics text differs).
- Item 3 M3 `:801` claim verified in full: the comment is in
  `ControllerCases.mqh`, byte-unchanged per the Item 3 fix
  decision, and assert `:912`'s line is preserved (see above).

## 7. (e) Other carried items — CONFIRMED complete, no silent drops

Every carried item in §5 was checked against the task's carried
list; each has a disposition, a named owner, and owed evidence or
an exact question. No carried item from Items 1–7 is silently
dropped:

- Item 1 transition-commit OPEN (service/EA owner; Loop
  transition-commit vs EA-side publication; refusal never
  downgraded) — correctly linked to Item 3's operating-home
  append as the same decision family.
- Item 1 D2 retention CONFIRMED standing (literal
  `candidate-<request_digest>` naming not adopted; digest-bound
  `lineage-<generation>-<policy_digest>` retained).
- Item 1 fix M1 terminal-set OPEN (future production pass /
  service owner; add the four codes or record the omission as
  accepted with the bounded-effect reasoning).
- Item 2 TryOperatingAcquire OPEN (service/design owner; retire
  vs upgrade, with the gate-change question stated).
- Item 2 journal-absent OPEN (Windows lane; see §3 above).
- Item 3 operating-home append OPEN (design owner; append vs
  refuse, with the interim rule that Windows must not treat
  operating-home authorization as working).
- Item 3 eleven lifecycle items OPEN, carry CONFIRMED (Windows
  lane first, then controller owner; narrowed ask including
  `tick_calls = 2, timer_calls = 0` and the extended export /
  journal-identity ask; explicitly not marked fixed on F1/F2).
- Item 4 strategy component OPEN (Windows lane; `item4_isolated`
  diagnostics including `good_target_error` / `good_clean_error`;
  confirm `clean_restore` first, with the determinism caveat).
- Item 4 / Item 7 strategy timeout OPEN (Windows lane + user
  decision per Item 7 I-1; no permanent timeout change made or
  recommended; WalkBack cap correctly kept as a separate
  follow-up, not an Item 8 gate).
- Item 5 M1 OPEN-optional (next Fixture H touch / broker owner).
- Item 6 M1 OPEN at push time (coordinator at push + Windows
  re-run; two fill literals only, contracts 135 re-run).
- Item 7 I-1 OPEN (user + Windows lane; see §6 entry 14).
- Item 7 M-1 / M-2 / M-5 / M-6 CLOSED via addendum (entries
  15, 16, 19, 20), M-3 CLOSED in place (entry 17), M-4 CLOSED via
  addendum (entry 18).
- Services fixture migration OPEN (services owner; short-root
  migration vs Common ≤ 57 machine, ROUND16 Task D fail-closed
  rule retained, 258 bound untouched).
- Staged startup OPEN, future enhancement (service owner),
  explicitly NOT implemented, and single-shot work explicitly NOT
  described as bounded (corrected safety-case sentence quoted).
No disposition was found vague: each OPEN item names its owner
and either its exact decision question or its exact evidence
owed. The one softness is inherent, not a gap: several owners
are roles ("design owner", "service owner") rather than named
individuals, which is the standing convention of this project,
not an Item 8 omission.

## 8. Scope, counts, and re-run — CONFIRMED (with the no-git caveat)

- Scope: files changed are exactly the claimed set —
  `src/az03_native/service_contracts.py`,
  `src/az03_native/clock_producer.py`,
  `src/az03_native/clock_adoption.py`,
  `tests/test_az03_native_round20_item8.py` (NEW),
  `mt5/Tests/AZ03/ClockIntegrationCases.mqh` (1 new assert + M-3
  comment only), `mt5/Tests/AZ03/suites.json`, plus the report.
  Evidence: the changed files cluster at 21:16–21:20 on 2026-10-31
  with the report at 21:23, while every production file
  (`Panel.mqh` 15:31, `OperatingClock.mqh` 19:52,
  `Controller.mqh` 20:10) and every other Items 1–7 test file
  (`ControllerCases.mqh` 20:10, `ClockProducerCases.mqh` 20:55,
  `StrategyCases.mqh` 20:56, `RawProofCodecCases.mqh` 20:47)
  predates the Item 8 session; a find for files newer than
  21:00 returns exactly the claimed set plus the pre-existing
  Item 7 review. Caveat, stated plainly as in prior reviews:
  this tree has no git metadata, so scope is NOT diff-proven —
  it rests on mtime + content-marker evidence. Within that
  caveat, no production file was modified (the Controller flip
  at `:661` is the Item 3 fix, not Item 8, and Item 8 claims
  nothing there), and no other Items 1–7 file was touched.
- Native asserts: 1 new
  (`round18_item3_panel_success_clears_latch`), 0 existing
  asserts changed. `ClockIntegrationCases.mqh` literal `AZAssert(`
  count recomputed: 96 code lines, 0 comment lines (Item 7's
  code count was 95; +1 = 96, matching the report's 95 → 96).
  Registry convention (literals + 1 harness version assert)
  gives clock_integration 97. `suites.json` recomputed over all
  22 suites: total **3720** (clock_integration 97, contracts 135,
  broker_sessions 134, strategy 588, controller 338, services
  372, clock_producer 85, all others unchanged). Spot-checked
  Item 2 / Item 7 asserts in the file are intact
  (`sectionB_cursor_sliced_to_ready_exact` present once, bar
  asserts present, latch asserts present by name).
- Focused Python re-run by this reviewer (8 files, clean
  tree TMPDIR, `PYTHONPATH=src:tests`): **180 passed, 3 failed,
  0 skipped** — exactly the claimed counts. The 3 failures are
  genuinely the pre-existing environmental PowerShell failures
  in `test_az03_native_service_contracts.py`
  (`test_provisioner_writes_native_plaintext_with_owner_only_acl`
  and both
  `test_provisioner_rejects_invalid_input_without_changing_existing_state`
  parameters), each `FileNotFoundError: 'powershell'` raised
  while shelling out to PowerShell, before any changed code
  runs, on a machine with no PowerShell. The new Item 8 file
  alone: **4/4 passed**. Scoped Ruff on the 4 touched Python
  files: **all checks passed**. Note on environment: my first
  run with the default `/tmp` TMPDIR failed a 4th test with
  `No space left on device` because `/tmp` (512 MB tmpfs) was
  100% full with accumulated pytest scratch — the known
  Item 7-review failure mode the implementer also reported —
  and the quotable run used a clean tree TMPDIR (removed
  afterwards, as were `__pycache__` / `.pytest_cache` /
  `.ruff_cache`). The full pytest suite was not run and is not
  claimed, matching the report.
- Secret scan: no private content appears in any file written
  or changed by this item (synthetic fixtures only); this
  review file likewise contains none.

## Findings

### Minor

- **M-1 — Several line numbers in the Item 8 report itself have
  drifted, including inside the addendum that corrects drifted
  references.** Substance is correct in every case below (names,
  formulas, and conclusions all check out; grep finds each item
  uniquely), so this is documentation accuracy, not a defect —
  but a report whose job is precise citation should not need
  re-grepping, and the irony of drift inside a drift correction
  deserves recording:
  - §2.2 latch table: L1 cited `:1410`, actual `:1414`; L2
    cited `:1412`, actual `:1416`; L3 cited `:1416`, actual
    `:1420`; L4 cited `:1419`, actual `:1437` (and L4 follows
    the new L5 assert in file order, not before it as the table
    order suggests). L5 `:1434` and §7 are correct.
  - §4 entry 17 (M-3): new comment cited as lines 1047-1053
    and the bar-done print as `:1053`; actual comment is
    1047-1056 (10 lines) and the print is `:1057` — the edit
    itself shifted the print by 4 lines, which the entry's own
    numbers do not reflect. The comment text and the
    next-assert claim are correct.
  - §1.3: mirror default cited as `clock_adoption.py:515`
    with mode at `:540-558`; actual signature is `:549` and
    the opt-in mode block is at `:584-592`. The default value
    (`False`) and the mode name are correct.
  Required handling: none before Task D. Task D must re-grep
  line numbers rather than quoting these, and may append a
  one-paragraph erratum note (never editing the Item 8 report)
  if it wants the record clean.
- **M-2 — Mirror descriptor gate is header-only; it does not
  reproduce native's exact-staged-policy check.** Native
  `AZValidateClockCandidate` requires the lineage descriptor's
  policy digest to equal the staged policy digest
  (`operating_candidate_lineage` on mismatch) before replay.
  Mirror `validate_candidate_proof` requires only a descriptor
  with a non-empty historical digest and an integer generation;
  it never compares a policy digest, and the candidate's
  `candidate_lineage_id` is caller-supplied rather than derived
  via the lineage-id formula from staged policy bytes. The
  report does not claim a policy-digest check (it claims only
  the descriptor requirement and native ordering, both true),
  and the segment comparison plus kind gate still catch the
  stepped/empty mismatches — so this does not overturn the
  segment CLOSED disposition. But it is an undisclosed residual
  parity gap: `validate_candidate_proof` must not be described
  as fully native-equivalent on descriptor handling. Carry as
  a documented mirror limitation to Task D (a full fix would
  need the staged policy plumbed into the function, which is a
  signature change, not a one-line patch — hence carried, not
  fixed here).
- **M-3 — Segment test header is trivially shared, so it does
  not discriminate descriptor-header vs active-lease header.**
  In the two-lineage fixture both descriptors carry the same
  historical digest and generation (same policy fields by
  construction, so frozen/active lease continuity passes), so
  `segment_coverage`'s header equality with the producer's
  coverage does not prove the header came from the descriptor
  rather than the active lease. The code is correct on
  inspection (it passes only the caller-supplied descriptor
  values to `_coverage_dict`, never the active lease), and the
  test does genuinely discriminate the lineage filter itself
  (segment(A) vs ready coverage, segment(B) empty, validate
  pass/fail across active orders). This is a test-strength
  note only: a future test that gives A and B distinct
  historical digests / generations would pin the header source
  as well. No code change required before Task D.

## What Task D / the Windows lane must still carry (Item 8 subset)

- Compile the tree (EA, service, common harness, 0/0 bar) —
  including the 1 new latch assert and the M-3 comment edit —
  and run `clock_integration`, confirming the new latch assert
  passes (with the reporting machine's Common length stated)
  and no new failure; the new assert is NOT RUN here.
- Execute the Item 7 I-1 diagnostic rerun only under the
  corrected authorization (user go-ahead for a temporary
  tracked-script timeout change, or explicit user approval of
  an untracked invocation); confirm L6/L7 end-to-end
  (ChartEvent-fail → Confirm-refused, present-file-validates-
  despite-latch).
- Obtain the ceremony-design owner's written ratification (or
  amendment / rejection) per §2.3 Q1–Q3, including the Q2
  message-text correction; until then the ceremony stays
  code-complete, not Windows-proven, and not design-approved.
- Obtain the design owner's stored-head decision per §3.3
  (A, B, or C); until then 1024 / 126 / 1,018,953,728 remain
  proposals only and no stored-head bound may be quoted as
  adopted.
- Carry every §5 OPEN item to its named owner, plus findings
  M-1 and M-2 of this review as documented limitations.
- Status stays `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.
  Live stays disabled, migration stays Observe-only, no push
  happened here, no real Telegram send, no trust-key action.
