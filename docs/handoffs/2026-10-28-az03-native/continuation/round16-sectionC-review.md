# ROUND16 Section C — INDEPENDENT REVIEW

Reviewer: Section C independent reviewer (single worker; review only, no
fixes implemented, no subagents). Base
`2c8e2909afedfbe9aaba58f49827a68fdd8e427a`, branch
`feature/az03-native-mql5`, repo `nad1011/indicators`, local tree
`~/workspace/az03/2c8e290/` only. No push, no Live enablement, no
production EA attach, no migration commit, no real Telegram send, no
`gpt-6-astra`. This review read the implementer's report
(`continuation/round16-sectionC-report.md`), the ROUND14
clock-integration repair plan, the Section A and Section B reviews,
and the touched code before verifying anything. No source or test
file was modified; only this review file was written (plus the usual
pytest `__pycache__` side effects of the re-runs, which pre-existed).

## Verdict: PASS WITH LIMITATIONS

Section C is accepted at code level with the minor, explicitly listed
limitations below. None of them hides an unimplemented authorization
path, a loosened check, a wrong count, or fabricated evidence: the
native candidate channel is real (request file + retained artifact +
file store + replay cursor + runtime challenge), Initial and recovery
Confirm both gate on it before any guard or commit, the export is the
already-committed authority with its descriptor written last, the
service load gates refuse absent/torn/foreign/stale/revoked exports
before acquisition, the Python mirror hardening is real, and every
headline number in the implementer's report was recomputed
independently and matches exactly — including the controller-334
registry value, which reconciles exactly as an executed count (§7).
No Critical or Important finding was found. The findings below are
genuine gaps or imprecisions, but each is fail-closed, mirror-only,
wording-only, or an unwired helper — none lets a digest, a
`confirmed=true` file, a torn export, or a forged/replayed candidate
through, and none changes an accepted outcome.

Standing limits (not findings against the implementer — they are the
standing condition of all Linux-side work):

- All 11 new native asserts (3 provisioning descriptor, 8
  integration candidate/restore) plus the reworked Timer/restart
  blocks and the new Controller/Loop/Panel/provisioning code are
  NOT RUN on this machine (no MT5/MetaEditor/PowerShell/Wine/runner/
  private state). They must never be reported as passed.
- Native compilation is UNPROVEN here. Brace/paren/bracket balance
  was recomputed with a proper string/comment scanner: all 9 touched
  `.mqh` files balance exactly (§8). That is NOT compilation.
- This review is code review + Python mirror evidence only. It is
  NOT Windows/MT5 proof, NOT native acceptance, and NOT release
  certification. Overall status remains
  `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.
- Scope-proof caveat: this tree carries no `.git` metadata, so the
  reviewer could not diff Section C against base `2c8e290` blob by
  blob. Scope was instead verified by reading every changed region,
  grepping for `sectionC_` markers (present only in
  `ClockProvisioningCases.mqh` and `ClockIntegrationCases.mqh`),
  reconciling the full `suites.json` chain (3639 → 3650, §8), and
  confirming no guard constant moved. A blob diff at push time (with
  a separate go-ahead) remains the stronger scope proof, as in
  ROUND13/ROUND14.

## 1. Candidate validation reality — VERIFIED (with one real gap, Minor M1)

Traced request → store → Confirm → export → load in code:

- Publication: `Panel.PublishCandidateRequest`
  (`Panel.mqh:80`) → `AZPublishCandidateRequest`
  (`ClockProvisioning.mqh:306`): the request payload is encoded,
  SHA-256 digested, published as a wrapped committed file
  (`clock-candidate-request.bin`, staged-temp + `FileMove` replace
  in `ServiceInputs.mqh:98`), AND retained byte-for-byte as a raw
  artifact under `clock-proof/artifacts/<digest>`.
- Read-back: `AZReadCandidateRequestFile` (`:315`) re-derives the
  digest from the wrapped payload AND requires the retained
  artifact to be byte-identical, else
  `operating_candidate_artifact`. A torn or substituted artifact
  refuses even when the wrapped file decodes.
- Controller gate: `ClockCandidateCheck` (`Controller.mqh:478`)
  runs at the start of the `clock_lease_policy` branch (`:541`)
  and, after the self-confirm check, in the `clock_recovery`
  branch (`:587`), BEFORE any guard or commit in `Apply`. Absent
  request file → legacy Panel-direct path unchanged (decision D3,
  explicit); present file → action match, staged-policy digest ==
  candidate-policy digest, result file read, file store
  configured, process marker read from disk, bound-quote readiness
  required, lineages = operating lineages (if any) + candidate
  lineage descriptor, then `AZValidateClockCandidate` on a FRESH
  local cursor (the Timer persistent cursor is untouched).
- `AZValidateClockCandidate` (`ClockProvisioning.mqh:347`):
  request/result shape → binding equality across request, result
  and frame → result names the request id → recomputed request
  digest == result digest → policy binds the exact historical map
  bytes AND the frame map binds the same history → expiry BEFORE
  frame freshness → `ValidateCandidate` → candidate lineage
  present with the exact staged policy digest → cursor `Advance`
  loop to READY (guard 1,000,000; head caps at ≤1048576 records /
  1 GiB bound the real work, and the guard fails closed on
  pathological batch counts) → `VerifiedHead` == frame head →
  `VerifiedCoverage` buildable. It commits nothing, and no path in
  it accepts a caller summary digest, a hand-built frame, or an
  unverified snapshot as proof: the head is verified from store
  bytes through the digest-chained batch walk, and the lease pair
  is recomputed from cached HTTP/quote evidence at fold time
  (`OperatingClock.mqh:1537+`).
- `ValidateCandidate` (`OperatingClock.mqh:586`) is genuinely
  read-only: it writes only the `utc_msc` out-parameter and the
  error; no anchor, pair/produced, last-check, gap, or max-uptime
  field is assigned. It checks binding, `candidate` status,
  evidence-local sequence 1, zero coverage rows/refs/digests,
  current-process challenge echo, marker binding/instance,
  monotonicity (`now >= m_max_uptime`), produced ≥ pair,
  pair ≥ marker start, now ≥ produced, now−produced ≤ 3000,
  now−pair < 600000, proof-head hex64 + sequence ≥ 1, lease
  structure (frame-matching fields, lease-v1 source, offset
  7200/10800, 600 s spans, positive observed, sequence ≥ 1),
  lease half-open window, and quote agreement (≤ 2000 ms,
  derived−quote ≤ 3000, positive bid/ask). A validated candidate
  still grants no readiness by itself.
- The native candidate test block (`ClockIntegrationCases.mqh:
  895-959`, NOT RUN) is a genuine pair-only producer run
  (`Configure` + two `PairStep` calls, no polls), with an
  UNCONFIRMED staged policy, coverage asserted zero rows, runtime
  uptime pair+1000, marker `svc-ci` started 9950, and quote
  bid 999 / ask 1000. Tampered-challenge, stale-expiry
  (expiry-before-freshness, code `operating_candidate_stale`),
  and relabelled-stepped-frame coverage refusals are ordered
  correctly (coverage is checked before challenge inside
  `ValidateCandidate`, so the coverage case reports coverage even
  though the relabelled frame's challenge would also fail).

## 2. Confirm completeness — VERIFIED for native; Python mirror has opt-in checks (Minor M2)

Native, BOTH branches, in `Controller.Apply`:

- Initial (`clock_lease_policy`, `:541+`): `ClockCandidateCheck`
  first, then Observe + confirmed configuration + flat account
  (`m_account.positions`, `m_account.orders`, `next.positions`)
  + `AZManagementExecutionResolved` (intents terminal, manual
  amendments reconciled) + build/reference identity +
  `AZClockPolicyAuthorizable` (policy limits, not already
  confirmed, policy binds the exact current historical map,
  binding + config id/version, generation exactly +1 — or 1 for
  the first policy — and same-offset refused, since same-offset
  refresh must not use policy authorization). Only then is the
  trailer staged and committed once (§3).
- Recovery (`clock_recovery`, `:587+`): `ClockCandidateCheck`
  first (including cursor proof replay of the candidate head),
  then the same Observe/flat/resolved guards, then
  `AZClockRecoveryStageWithCheckpoint`, which independently
  enforces the F-C5 consumed-mapping rules (every consumed
  region's entered UTC covered by the new effective view, spans
  covered, mapping identical — `OperatingClock.mqh:2435-2458`),
  the generation +1 rule, map-digest binding, lease structure,
  and challenge echo; then the explicit anchor precondition
  (anchored runtime, service instance, challenge, pair uptime)
  and `Now` against the current bound quote, then lease-expiry
  recheck, then the single commit. No check present in the
  initial branch is skipped on the recovery path, and vice
  versa: the two branches differ only where they must (policy
  authorizability vs. checkpoint staging), and both run the
  candidate gate plus the same guards.
- Initial-branch note (not a gap): the initial branch does not
  re-derive consumed mapping, because it does not change
  coverage: with an operating checkpoint it preserves
  `m_operating` (including its consumed regions) and only sets
  the policy, and the policy must bind the unchanged current
  map. The report's blanket "Initial AND recovery recheck
  consumed mapping" overstates the initial branch; the recovery
  branch is where F-C5 is enforced. See Minor M5 (wording).
- Python `confirm_policy` (`clock_adoption.py:259`): no safe
  defaults — account must be a dict with `positions`, `orders`,
  `resolved`, `binding` present; positions/orders empty;
  `resolved is True`; binding equal to staged binding; missing
  fields refuse with `operating_candidate_account_incomplete`.
  Also enforced: request-id match, challenge == staged AND
  current challenge == staged (replaced-challenge refusal),
  expiry (`confirm_uptime > expires` → stale), monotonicity
  (`confirm_uptime < stage_uptime` → clock_jump), produced not
  in the future and within 3000 ms of confirm and ≥ pair,
  policy/map digests == staged, policy not already confirmed,
  explicit lease (dict, offset == policy offset, positive-int
  `observed_utc`, binding if present must match),
  `consumed_digest` lowercase hex64, consumed-mapping recompute
  when regions + view are supplied (entered-UTC coverage per
  F-C5, digest recomputed from view rows, tampered digest
  refuses). No field defaults to safe when missing.
- Python divergence (Minor M2, mirror-only): runtime/quote/
  marker proof, store proof replay, and consumed recompute run
  ONLY when the caller supplies them (`runtime is not None`,
  `store is not None`, regions + view not None). The export-test
  helper `_confirmed()` in `tests/test_az03_native_sectionC.py`
  commits with none of them supplied — so Python Confirm CAN
  commit without proof replay. That is a mirror-interface
  property (dependencies are injected, and `confirm_policy` has
  no production caller in `src/`), not a production authorization
  hole: the authoritative native path validates whenever a
  candidate file exists. But the report's §2 headline ("rechecks
  ... ACTUAL proof records") must carry the when-supplied
  qualifier; as written it overstates the Python side.

## 3. Commit/export integrity — VERIFIED, with one unwired helper (Minor M3)

- Exactly once: `Apply` stages the trailer once
  (`SetOperatingTrailer`) and calls `Commit(next)` once; only
  after that commit succeeds does it adopt `m_operating` and
  publish the export. Timer adoption likewise stages once and
  commits once (Section B). The journal consumes the staged
  trailer even on a refused commit, so a failed commit cannot
  leak its trailer into a later commit (Section B finding,
  unchanged).
- Export is the committed authority: `AZPublishAuthorizedPolicy`
  (`ClockProvisioning.mqh:461`) re-encodes the CHECKPOINT policy
  (the just-committed `operating_staged`), requires it
  confirmed, publishes `clock-policy.bin` FIRST and the
  authority descriptor LAST, both via staged-temp +
  `FileMove` replace. A crash between the two leaves the OLD
  descriptor naming the old policy digest, so the new policy
  file under the old descriptor refuses as torn — never a new
  policy presented as current. On publish failure `Apply`
  poisons and returns false (`Controller.mqh:699`), mirroring
  the migration-publication pattern; the committed policy stays
  committed but no partial export is presented as current.
- Repair without another Confirm: `AZRepairPolicyExportFromJournal`
  (`:478`) re-reads the journal tip and re-publishes; it
  fabricates no record and runs no Confirm. Python
  `repair_export_from_authority` (`clock_adoption.py:464`)
  re-verifies against the journal tip and refuses torn,
  foreign, stale, and revoked descriptors.
- Descriptor last / torn handling: a descriptor present
  without a journal (or with a journal whose tip carries no
  trailer) refuses (`operating_policy_authority_absent`,
  `:451`); a journal without a descriptor refuses at the
  descriptor read; a partial descriptor refuses at decode/`End()`
  as torn. Byte-equality between the file policy and the
  checkpoint policy is enforced (`:519`, torn on mismatch), so
  a descriptor cannot bless policy bytes the journal did not
  commit.
- Minor M3: `AZRepairPolicyExportFromJournal` has NO production
  caller and NO native test (verified by grep: only its own
  internal call to `AZPublishAuthorizedPolicy` references it).
  It is an available repair helper, not a wired operational
  path: after an export publish failure poisons the Controller,
  nothing in-tree invokes the repair. The report's "Repair ...
  can re-export it" is true of the helper, not of any running
  path. Owner: service/Windows lane (wire it or document the
  operator repair step; do not present repair as operational
  until then).

## 4. Load gates — VERIFIED, with one vacuous-link caveat (Minor M4)

- `Loop.ReloadOperatingPolicy` (`Services/Loop.mqh:255`):
  policy file decode + limits + confirmed + binding + loaded-map
  and loaded-config checks, then descriptor file REQUIRED
  (absent → `operating_policy_authority_absent`, decode failure
  → torn) and verified via
  `AZVerifyPolicyAuthorityDescriptor` with the loaded config
  identity if loaded (else empty) and loaded map digest if
  loaded (else empty). It refuses BEFORE setting
  `m_operating_policy_loaded`, i.e. before any acquisition, and
  sets `m_operating_policy_journal_verified=false`.
- `Loop.ConfigureProducer` (`:816`, acquisition gate): when
  `journal.bin` exists in the home it REQUIRES full
  `AZVerifyCommittedPolicyAuthority` (policy + descriptor +
  journal-tip checks, §3 order below) and sets the verified
  flag true; otherwise the flag stays false. Step reload order
  (`:919-931`) runs config reload BEFORE policy reload in the
  same block, so in steady state the config link is checked
  against a real loaded config.
- `AZVerifyCommittedPolicyAuthority` (`ClockProvisioning.mqh:
  493`): policy read (absent → absent, other failure → torn),
  decode/`End()` (torn), limits, confirmed, descriptor read
  (absent → absent, other → torn), decode (torn), descriptor
  verification (binding/config/history → foreign; digest
  mismatch → torn; sequence/record → torn), journal-tip read
  (absent/corrupt → absent/corrupt), checkpoint policy digest
  ≠ authority digest → REVOKED (`:514`), sequence/generation/
  record-digest ≠ tip → STALE (`:516`), checkpoint policy
  bytes ≠ file policy bytes → torn (`:519`), checkpoint
  policy must be confirmed. Absent, torn, foreign, stale, and
  revoked ALL refuse before acquisition, and `confirmed=true`
  alone is genuinely insufficient on every load path found:
  `ReloadOperatingPolicy` (descriptor required), 
...[truncated 11064 chars]`ConfigureProducer` (journal-tip required when a journal
  exists), and `AZVerifyCommittedPolicyAuthority` itself. No
  fallback path was found that loads a policy on
  `confirmed=true` alone: `Loop.TryOperatingAcquire`
  (`:325`) re-checks limits, confirmed, binding, loaded-map
  digest, and loaded-config identity before any acquisition,
  and the running producer holds a by-value copy of the policy
  from `Configure` (`ClockProducer.mqh:159`), so later Step
  policy reloads cannot mutate a running producer's policy
  without a fresh `ConfigureProducer`.
- Minor M4: when no config is loaded, the config link is
  vacuous on both paths — `ReloadOperatingPolicy` passes
  empty config (check skipped), and `ConfigureProducer`
  passes the policy's OWN config id/version (check trivially
  passes). Mitigations, verified: Step reloads config before
  policy, so the vacuous case arises only when config load
  has failed; and the journal-tip byte-equality check means
  the file policy must equal the committed checkpoint policy
  byte-for-byte, so a config-mismatched policy cannot be
  smuggled in without a matching journal commit. The residual
  is that a config change after commit is detected only at
  the next policy reload with the new config loaded (last-good
  semantics keep the old policy meanwhile). Fail-closed,
  documented here, not a bypass.
- Deliberate limitation L4 (carried, not a new finding):
  journal-absent homes acquire on descriptor verification
  alone (`m_operating_policy_journal_verified=false`). The
  production-home equality rationale is recorded in code;
  tightening it stays OPEN with the Windows lane until that
  equality is confirmed on the real service host.

## 5. Python alignment — VERIFIED, with three mirror-only divergences (Minor M2, M5, M6)

- Complete bound account, explicit lease, monotonic
  non-future time, runtime/source quote, real store replay:
  all verified in `confirm_policy` / `validate_candidate_proof`
  as described in §2, with the when-supplied qualifier for the
  last three (M2).
- Consumed-mapping partitions are recomputed, not trusted:
  `consumed_mapping_digest(view_rows)` rebuilds the digest
  from actual view rows and `check_consumed_mapping` enforces
  F-C5 entered-UTC coverage; a tampered digest or an
  uncovered region refuses (tests pass on re-run).
- B-M2 alignment VERIFIED (both languages): native completion
  recheck now runs for EVERY frame reaching completion
  (`Controller.mqh:824-847`: marker byte-identity + `Now`
  recheck before any staging or exposure); only trailer
  staging differs (advancing → stage +
  `m_replay_needs_commit=true`; repeat → stage nothing, commit
  nothing). Timer's repeat branch adds the marker-after poison
  check (`:959-961`). Python `timer_step`
  (`clock_adoption.py:700+`): repeat (same coverage digest,
  same lease id, same head, same accepted sequence) returns
  ready with the checkpoint UNCHANGED and the journal
  untouched, AFTER the commit-time marker + `Now` recheck;
  same-sequence changed lease/head blocks with
  `operating_service_lease`; advancing same-coverage frames
  commit (lease/head/cursor updated, coverage unchanged),
  per the plan's equality case. The earlier over-broad
  "any same-coverage = no commit" rule and its failing test
  are consistent with this correction.
- B-M6 alignment VERIFIED except the documented limitation:
  Python phase-0 now also requires the attempt-start marker to
  name the frame's service instance, and binding is checked
  only when the frame carries one (producer frames carry no
  `binding` key). The residual is honestly documented in code
  and in the report: the mirror receives both markers from its
  caller, so it proves marker consistency, not the fresh
  disk-read freshness the native Timer gets from
  `AZReadClockProcessMarker`. A caller fabricating two equal
  markers is outside what the mirror can prove. Not hidden.
- A-M1 VERIFIED (mechanical, exact): `service_contracts.py:
  3295-3303` now refuses empty coverage carrying proof
  references UNCONDITIONALLY after the equality/append
  branches, mirroring native `OperatingClock.mqh:2417-2419`.
  The pre-existing broker-driver operating test (empty
  coverage, no refs) still passes on re-run.
- B-M1 VERIFIED (both languages): native
  `RestoreViewFromCursor` (`ClockProducer.mqh:216`) passes the
  cursor's `VerifiedCoverage` output DIRECTLY into
  `RestoreView`, requires `VerifiedHead` == supplied head, and
  `RestoreView` now refuses a non-empty view, validates every
  row with `AZClockRowValid`, and re-derives the coverage
  digest from the copied rows before installing. Python
  cursor-READY coverage goes directly into
  `restore_from_coverage` on a fresh producer, and a second
  restore onto the non-empty view refuses (test passes).
  Residual (stated, not hidden): `RestoreView` itself remains
  directly callable with caller-supplied coverage; only tests
  call it today, and no production caller exists (verified by
  grep: only `ClockProducerCases.mqh` and
  `ClockIntegrationCases.mqh` reference it outside
  `ClockProducer.mqh`). Any future production wiring must use
  `RestoreViewFromCursor`, never a rebuilt coverage.
- Minor M5 (wording + mirror gap): (a) the report's refusal
  order "absent → torn → foreign → stale → revoked" is
  misstated: BOTH languages check REVOKED before STALE
  (native `:514` before `:516`; Python `clock_adoption.py:
  452` before `:458`). The languages AGREE with each other;
  only the report's ordering sentence is wrong. Both refuse
  either way, so no safety impact. (b) Python
  `verify_authorized_policy` takes no loaded config/map
  arguments, so it cannot detect a config-change-after-commit
  the way native does; config/history are bound in Python
  only through exact policy == trailer-policy equality. The
  native path is authoritative and does check them when
  loaded, so this is a mirror-coverage gap, not a production
  gap.
- Minor M6 (mirror gap, carried): Python `validate_candidate_proof`
  takes the candidate lineage id from the caller-supplied
  candidate dict rather than deriving it from the policy
  (`lineage-<generation>-<policy_digest>`) as native does.
  The test states this explicitly (producer has no candidate
  mode; the id used is the producer's actual lineage id).
  The replay + kind gate over real store bytes are genuine,
  but the lineage binding itself is caller-asserted in the
  mirror. Native derives it from the staged policy
  (`AZValidateClockCandidate` + `AZClockLineageId`), so the
  authoritative path does not share this weakness.

## 6. Genuine recovery test, synthetic fixture, hex fix — VERIFIED (with one wording correction)

- Genuine test: `test_sectionC_export_descriptor_roundtrip_and_
  repair` (`tests/test_az03_native_sectionC.py:325`) commits,
  exports policy + descriptor, builds a second journal object
  from the COMMITTED state/trailer/count/record-digest/
  generation only (pending stages lost, as after a restart),
  and repairs from that journal tip without a new Confirm.
  The authorization comes from the journal tip, not from a
  caller dict — that is what makes it genuine, and it passes
  on re-run.
- Wording correction (Minor M5, continued): the report's §3
  describes this test as "export deleted, journal state
  retained, repair re-authorized". The Python test deletes no
  files — there are no files in the mirror; it re-verifies a
  copied journal object. The file-deletion + file-reload
  crash-repair path is the NATIVE
  `AZRepairPolicyExportFromJournal`, which is NOT RUN and has
  no native test (M3). The Python test proves journal-tip
  re-authorization, not file-level crash repair. Do not quote
  it as the latter.
- Synthetic fixture: `test_sectionC_synthetic_successor_is_not_
  journal_recovery` (`:396`) is labelled in its docstring for
  exactly what it is — a caller-retained successor dict with
  no journal, NOT genuine journal-authorized recovery, which
  must NOT be presented as one — and it asserts the synthetic
  fixture REFUSES. Nowhere in the report or the test is it
  presented as genuine. The genuine pair-only proof test
  (`:261`) is likewise labelled: the replay + kind gate are
  real, the candidate-lineage naming is a native-side
  contract, and the id used is the producer's actual lineage
  id because the Python producer has no candidate mode.
- Hex fix VERIFIED correct and not a journal claim:
  `AZOperatingRuntimeHex` (`ServiceRuntimeCases.mqh:63`)
  repeats its argument 64 times, so it yields a valid hex64
  ONLY for a single hex-character argument. The old call with
  the 19-character `"test-authority-record"` produced a
  1216-character non-hex string that
  `AZProvisioningPolicyAuthorityValid`'s hex64 requirement
  would refuse, breaking operating Loop tests on Windows.
  The fix changes the argument to `"e"` (`:120`), yielding
  64 `e` characters — a valid hex64 format placeholder. The
  helper comment states it proves descriptor linkage only,
  NOT journal-tip linkage (standalone service homes carry no
  `journal.bin`), and the wrapper string matches
  `AZ03_CLOCK_POLICY_AUTHORITY_WRAPPER`
  (`"az03-clock-policy-authority-v1"`). The fix itself is
  NOT RUN and must be confirmed on the Windows run, as the
  report states. It is a fixture-format fix, not a journal
  claim: the fixture sequence/generation (1/1) are not journal
  values, and no journal-tip check runs in those homes.

## 7. CONTROLLER COUNT DISCREPANCY (334) — RECONCILED EXACTLY as an executed count

Finding: 334 is NOT a literal count and NOT an error. It is the
EXECUTED assert count (333 executed controller asserts + 1
harness smoke assert), and it reconciles to the unit. This
does, however, break the literal+1 convention used for the
clock suites (where literal == runtime because no asserts sit
in loops). Detail:

- Literal counts (comment-stripped): `ControllerCases.mqh`
  = 185. But the controller suite executes MORE than that
  file: `AZControllerCases()` (`ControllerCases.mqh:988`)
  calls 18 case functions, one of which —
  `AZControllerClockExtensionCases` — is defined in the
  `#include`d `ClockMaintenanceCases.mqh` (`:574`), and it in
  turn calls four further case functions. Literal lines in
  called functions: 185 (ControllerCases functions) + 10
  (ClockExtension itself) = 195.
- Loop/conditional multiplication on the called functions
  (each verified by reading the loop body, not by assuming
  every literal line repeats):
  - ConfigurationFix (mode<3): Init + corrected + restart
    every mode, replacement only on mode 2 → 13 executed
    (literal 5, +8).
  - Baseline (mode<2): mode 0 executes 3, mode 1 executes 5
    → 8 (literal 6, +2).
  - Deadline (mode<4): owner + one branch assert per mode
    → 8 (literal 4, +4).
  - ManagementFix (order<2): 8 asserts per order → 16
    (literal 8, +8).
  - ClockCases (mode<9): 1 assert × 9 + 15 outside → 24
    (literal 16, +8).
  - ClockExtension own: reject × 13 + exposure once
    (mode 12 only) + 8 outside → 22 (literal 10, +12).
  - All other called functions execute their literals once
    (Idle 6, ReceiptStage 7, Publication 21, HistoryOnly 5,
    ManualConfirmation 5, NoClock 5, Receipt 3, Bootstrap 5,
    LocalInput 13, Lifecycle 25 — its components loop
    contains no assert; the assert follows it — ClockRecovery
    11, ActivationDormant 40).
  - Direct executed subtotal: 237 (literal 195, +42).
- Subfunction executed counts: AppendBoundary (1 assert × 6
  modes + 2 outside = 8), Populated (3 per mode × 4 + restart
  on the 2 success modes = 14), OperatingClockCases 60
  (straight-line only, per its own comment and the loop
  bodies, which contain assignments, not asserts),
  OperatingFixCases 14 → subtotal 96 (literal 81, +15).
- Total: 237 + 96 = 333 executed controller asserts; + 1
  harness smoke assert (`AZ03Harness.mq5:171`,
  `actual_native_version`) = 334 = the registry value. EXACT.
- Consequences, stated plainly:
  (a) The literal+1 convention does NOT hold for the
  controller suite: literal-file count (185, or 195
  including ClockExtension) + 1 ≠ 334. The registry value is
  correct ONLY under executed-count semantics. Any tool or
  check that assumes literal+1 for all suites will misjudge
  the controller suite.
  (b) The in-tree accounting pin is stale by 2:
  `tests/test_az03_native_activation.py:322` asserts
  `suites["controller"] == 289 + 40 + 3` (= 332), and that
  test FAILS against the current registry (334) — verified
  by running it (see §9). The +2 relative to that formula
  predates Section C (the Section A review table already
  lists controller 334, and Section C did not touch
  `ControllerCases.mqh` or the controller registry value),
  and this review's executed tally accounts for the full
  334 without needing to attribute the +2 to a specific
  added assert — but no in-tree test pins WHICH two
  executions make up the delta from the old formula. That
  is a pre-existing accounting staleness, not a Section C
  defect, and it is why registry I-4 (below) must be settled
  by OBSERVED runtime counts, not by either formula.
  (c) The Windows ROUND15 observed controller count (332
  assertions / 7 failures, on the older source whose registry
  was also 332) is consistent with executed-count semantics
  for THAT source; it does not validate the current 334,
  which is UNOBSERVED (NOT RUN).

## 8. Section C counts — VERIFIED mechanically

Literal `AZAssert(` occurrences recounted by script,
stripping `//` and `/* */` comments and string literals with
a proper scanner (so `//` inside strings cannot corrupt the
count); all new Section C asserts are straight-line, so
literal count = runtime count for them:

| Suite | Literal asserts | + harness | Registry | Claimed |
|---|---|---|---|---|
| clock_provisioning | 75 | +1 | 76 | 76 ✓ (+3) |
| clock_integration | 70 | +1 | 71 | 71 ✓ (+8) |
| clock_producer | 84 | +1 | 85 | 85 ✓ (unchanged) |

- Provisioning +3, each once, straight-line
  (`ClockProvisioningCases.mqh:488-492`):
  `sectionC_policy_authority_descriptor_valid`,
  `..._torn_refused`, `..._foreign_refused`. Descriptor
  linkage only, NOT journal-tip linkage — the file's own
  comment (`:480`) says the journal-tip side is covered by
  the Python mirror tests, and standalone provisioning homes
  carry no journal. Honest scope.
- Integration +8, each once, straight-line
  (`ClockIntegrationCases.mqh:923,929,944,949,953,959,972,
  974`): candidate publish/read digest, artifact torn
  refused, candidate validate pass, tampered challenge
  refused, stale expiry refused, coverage refused, restore
  from cursor, restore nonempty refused. No asserts inside
  drive loops (the `AZCIReplay` helper loop contains no
  assert; the asserts sit outside it).
- `suites.json` sums to 3650 by direct summation of all 22
  `case_count` values (= 3639 + 11). No other suite changed
  silently: every other suite matches the Section B review
  table exactly (smoke 1, smoke-red 1, contracts 135, feed
  72, h1 118, ifvg 253, strategy 578, order_block 431, state
  103, risk 112, replay 13, execution 234, execution_tester
  64, controller 334, management 403, services 348,
  migration 33, observe 52, broker_sessions 133).
- `ServiceRuntimeCases.mqh`: no assert count change (the
  helper call adds no assert; `sectionC_` markers appear
  nowhere in it, `ClockProducerCases.mqh`, or
  `ControllerCases.mqh`).
- Brace/paren/bracket balance (proper string/comment
  scanner) on all 9 touched `.mqh` files: OperatingClock
  326/326, ClockProducer 66/66, ClockProvisioning 47/47,
  Controller 153/153, Panel 18/18, Loop 139/139,
  ClockProvisioningCases 12/12, ClockIntegrationCases 42/42,
  ServiceRuntimeCases 14/14 — all exact. This is NOT
  compilation and NOT a pass claim.

## 9. Guards / scope — VERIFIED (no loosening found)

Present and unchanged in value in the touched files and
their neighbours: 258 path bound
(`clock_producer.py:78`); 600/300/3000 clock limits
(`OperatingClock.mqh:628-630`); 2000 ms agreement
(`ValidateCandidate`, pair normalization); 
`release_producer_unavailable` (`Controller.mqh:465`);
Tester-only EffectiveLive (unchanged Controller guard
shape); 1 GiB / 1048576-record / 1..256-batch limits
(`VerifyHeadBasics`); USD1000/order economics (capital
100000 in `Risk.mqh:8`, TP 2.25R at `:55`, daily 3% /
floor 90000 / buffer 200 at `:76`); regional locks,
structural SL, liquidity BE unchanged (no touched file
alters them). Section A/B contracts untouched: F2
canonical optional-text encoder unchanged; strict
same-head lease equality still present
(`OperatingClock.mqh:2551` in Timer adoption, equality
path unchanged); the 768 wrapped-head decision still OPEN
with no limit changed; bounded replay, accept-only-after-
commit, and RestoreView semantics from Section B are
extended, not rewritten (B-M1/B-M2/B-M6 carried as
verified in §5; B-M3/M4/M5/I1/I2/I3 carried in §10).
Secret/binary scan over the changed files and the
implementer's report: no credential values, private
bindings, journal/ledger contents, account data, keys, or
binaries; only synthetic fixture values (fake bindings,
64-hex fixture digests, `nonce-test`/`nonce-1` challenge
values, `journal.bin` path strings in code) and the
pre-existing unrelated "tokens" word in a Controller
status string. No `gpt-6-astra` model selection is
involved in this review. No `.tmp` output, no private data
in the report.

## 10. Re-runs by the reviewer (exact counts)

All run from the tree root with `PYTHONPATH=src:tests`
(focused set) / `PYTHONPATH=src` semantics as in prior
reviews; Ruff 0.17.3:

| Run | Reviewer result | Implementer claim |
|---|---|---|
| Focused 12-file set (sectionC, clock_adoption, sectionB, clock_producer, clock_producer_extra, coalesce_digest_p2, controller_recovery_p2p4, operating_certification, path_bound_p1p3, controller, sectionA, broker_driver) | 237 passed, 1 skipped (pre-existing) | 237 passed, 1 skipped ✓ |
| NEW `tests/test_az03_native_sectionC.py` alone | 28 passed (file contains exactly 28 test functions) | 28 ✓ |
| Scoped Ruff (clock_adoption, service_contracts, sectionC test, clock_adoption test) | All checks passed | All checks passed ✓ |
| `tests/test_az03_native_activation.py::test_native_activation_case_count_matches_suites_json` (NOT in the implementer's focused set) | 1 FAILED (expects 332, registry is 334) | Not claimed — pre-existing staleness, §7(b) |

Failure classification: the single failure above is the
stale accounting formula, not a Section C assertion and
not a Section C regression (registry 334 and the formula
332 both predate Section C). The 1 skip in the 237-run is
pre-existing (not in the new files). A full-pytest pass is
NOT claimed by the implementer and is NOT claimed here
(the full suite remains environmentally blocked on this
partial tree, as recorded in the ROUND14/ROUND16
baselines). In particular, no full-pytest claim may be
made while the activation count test fails: it must be
updated to the observed-count convention (see §11, item 2)
or the registry corrected to the observed count, whichever
the Windows lane establishes.

## 11. Findings

Severity scale: Critical / Important = blocks acceptance
(wrong contract, loosened check, wrong count, fabricated
evidence). Minor = does not block acceptance. None of the
findings below is Critical or Important.

### M1 — Minor, non-blocking: native candidate validation does not compare replayed coverage to the frame's claimed (empty) coverage

- Evidence: `AZValidateClockCandidate`
  (`ClockProvisioning.mqh:347`) requires
  `VerifiedCoverage` to be BUILDABLE, but never compares
  it to `result.frame.coverage` (which `ValidateCandidate`
  requires to be empty). And the cursor's `RoleOf`
  (`OperatingClock.mqh:1437`) assigns the `"candidate"`
  role ONLY to lineage ids starting with `"candidate-"`;
  the Section C lineage naming (decision D2) produces
  `"lineage-<generation>-<policy_digest>"`, never that
  prefix. Consequence: when the candidate lineage is the
  ACTIVE lineage (the single-lineage initial case, or after
  a transition advances the active index to it), step and
  coalesce records under it fold as ACTIVE and build
  non-empty verified coverage, yet validation still passes
  (head equality + buildable coverage). The report's L7
  framing ("kind gate not re-checked record-by-record
  natively") is therefore imprecise: steps under a
  `"candidate-"` id ARE refused natively
  (`operating_candidate_coverage`), but D2 ids never carry
  that prefix, so the single-lineage stepped-stream case
  passes natively while the Python mirror refuses it
  (kind gate, §6 test). The Python mirror is stricter here
  than native.
- Why non-blocking: verified coverage is DISCARDED by
  `AZValidateClockCandidate` — it is never installed, and
  the committed checkpoint's coverage comes from elsewhere
  (preserved `m_operating` coverage on initial Confirm;
  `StageWithCheckpoint` on recovery). Frame freshness,
  lease structure/window, challenge echo, digest-chained
  head verification, and the Confirm guards all still run,
  so a stepped stream proves a live pair with MORE evidence,
  not less, and mints no extra authority. No forged or
  replayed candidate passes: forgery would still require
  breaking the digest chain or the pair recomputation.
- Fix (small; re-review only the changed lines): in
  `AZValidateClockCandidate`, after READY, require the
  verified coverage to equal the frame coverage (or to be
  empty, for the candidate case), plus one native test with
  a stepped candidate stream. Owner: whoever next touches
  candidate validation (Section D / Windows lane).
- Related coverage gap (same fix batch): no native test
  covers candidate validation with operating lineages
  present (the recovery-branch shape). By code reading it
  works when the store stream is continuous (a transition
  record advances the active index to the candidate
  lineage) or when `m_operating.lineages` is empty, and
  fails closed (`operating_replay_lineage`) otherwise — but
  it is unproven. Owner: Windows lane (add a recovery
  candidate test; do not claim the recovery candidate path
  proven until then).

### M2 — Minor, non-blocking: Python Confirm's runtime/store/consumed checks are opt-in

- Evidence: `clock_adoption.py:259` (`confirm_policy`)
  runs the runtime/quote/marker recheck only `if runtime
  is not None`, store proof replay only `if store is not
  None`, and consumed recompute only when regions + view
  are supplied. The export-test helper confirms with none
  of them. See §2 for why this does not block: the mirror
  has no production caller, and the authoritative native
  path validates whenever a candidate file exists.
- Fix (wording + optional hardening): qualify the report's
  §2 headline with "when supplied", and consider requiring
  store proof in `confirm_policy`'s success-path tests.
  Owner: whoever next touches the Python mirror. No
  production change.

### M3 — Minor, non-blocking: native journal-tip repair helper is unwired and untested

- Evidence: `AZRepairPolicyExportFromJournal`
  (`ClockProvisioning.mqh:478`) has no production caller
  and no native test (grep-verified). See §3.
- Fix: wire it into an operator/service repair step or
  document the manual repair procedure, plus one native
  test (publish, delete export files, repair from journal,
  verify). Owner: service/Windows lane. Until then, repair
  must be described as a helper, not an operational path.

### M4 — Minor, non-blocking: config link vacuous when no config is loaded

- Evidence: `Loop.mqh:278` (empty config → check skipped)
  and `:830` (unloaded config → policy's own config id
  passed, trivially passing). See §4 for mitigations
  (config-before-policy reload order; journal-tip byte
  equality). Fail-closed; no bypass.
- Fix (optional): pass empty (not the policy's own id) at
  `:830` so the journal-tip path records the same
  loaded-only semantics as `ReloadOperatingPolicy`, or
  document the fallback explicitly. Owner: service owner.

### M5 — Minor, non-blocking (wording only): three report overstatements

- (a) Refusal order: the report says "absent → torn →
  foreign → stale → revoked"; both languages actually check
  revoked BEFORE stale (native `:514` before `:516`;
  Python `:452` before `:458`). The languages agree; only
  the sentence is wrong.
- (b) Initial-branch consumed mapping: the initial branch
  preserves consumed regions rather than re-deriving them;
  F-C5 re-derivation is a recovery-branch check (§2).
- (c) Python repair test: it re-verifies a copied journal
  object; it deletes no files and reloads no file journal
  (§6). The file-level repair path is native-only and
  NOT RUN (M3).
- Fix: three sentence corrections in the Section C report.
  No code change. Owner: report author / coordinator.

### M6 — Minor, non-blocking: Python mirror lineage binding and config/history coverage

- Evidence: `validate_candidate_proof` takes
  `candidate_lineage_id` from the caller dict instead of
  deriving it from the policy, and
  `verify_authorized_policy` takes no loaded config/map
  arguments (config/history bound only via exact policy ==
  trailer-policy equality). See §5.
- Why non-blocking: native derives the lineage id from the
  staged policy and checks loaded config/history when
  loaded; the mirror gaps cannot affect the authoritative
  path. Fix (optional, mirror-only): derive the lineage id
  from the policy digest in `validate_candidate_proof`, and
  accept optional loaded config/map arguments in
  `verify_authorized_policy`. Owner: mirror owner.

### I1 — Informational, non-blocking: Confirm-time replay loop guard vs. head caps

- Evidence: `AZValidateClockCandidate`'s `Advance` loop
  guard is 1,000,000 iterations, but head basics cap the
  stream at ≤1048576 records / 1 GiB, so a pathological
  many-tiny-batch stream fails closed at the guard
  (`operating_replay_error`) rather than hanging. The
  guard is not itself a record bound; the head caps are.
  No change proposed; Windows lane should note the
  fail-closed behaviour if a Confirm ever reports
  replay-error on a very fragmented stream.

### I2 — Informational, non-blocking: candidate request-id collision within one millisecond

- Evidence: `PublishClockCandidateRequest`
  (`Controller.mqh:712+`) builds
  `"candidate-<tick>-<nonce>"` from `GetTickCount64()` and
  the process challenge nonce. Two publications inside the
  same millisecond tick produce the same id, and the second
  publication overwrites the first request file (the first
  candidate then fails request linkage, fail-closed). No
  authority impact; operator semantics only. No change
  proposed for Section C acceptance (a monotonic counter
  could disambiguate if the operator path ever publishes
  rapidly).

## 12. OPEN items (with owners) — carried, not closed by this review

1. **All 11 new native asserts + reworked Timer/restart/
   Controller/Loop/Panel/provisioning code — owner: Windows
   lane.** Require MT5 compile + run; until then
   WINDOWS-PENDING, not passes. Includes the candidate
   timing inside the 3000 ms window, the hex-fix
   confirmation, and the recovery-branch candidate test
   (M1 related coverage gap).
2. **Registry I-4 + activation accounting test — owner:
   Windows lane.** Correct `suites.json` to OBSERVED
   runtime counts before claiming any clock suite passes
   (clock suites: literal+1 happens to equal the predicted
   runtime count because their asserts are straight-line;
   controller: 334 is the predicted EXECUTED count per §7,
   not a literal count). Update
   `test_az03_native_activation.py:322` (currently expects
   332 and FAILS) to the observed-count convention, and
   record which executions account for the +2 delta from
   the old 289+40+3 formula. Until then, no full-pytest
   pass may be claimed.
3. **Native journal-tip repair wiring + test — owner:
   service/Windows lane (M3).** Wire
   `AZRepairPolicyExportFromJournal` or document the
   operator repair step; add the delete-export-files +
   repair-from-journal native test.
4. **Native verified-coverage comparison — owner: whoever
   next touches candidate validation (M1).** Require
   verified coverage == frame coverage (empty) in
   `AZValidateClockCandidate`, plus a stepped-stream
   native test. Small; re-review only the changed lines.
5. **Loop journal-absent tightening (L4) — owner: Windows
   lane.** Refuse acquisition when no `journal.bin`
   exists, once deployment home equality is confirmed on
   the real service host.
6. **Native service-side candidate acquisition mode (L5) —
   owner: service owner.** Producer candidate mode for
   literal `candidate-<request_digest>` lineage naming;
   validation currently binds to the unconfirmed-policy
   lineage id (decision D2), which is sound but is not the
   plan's literal naming.
7. **Native per-record kind gate wording (L7, corrected by
   M1) — owner: service owner / Windows lane.** The gate
   as built depends on active-index position for D2 ids,
   not on the `"candidate-"` role; M1's coverage
   comparison closes the practical gap.
8. **Python mirror fresh-disk-read limitation (M6 residual
   from Section B, L6) — owner: mirror owner.** Mirror
   proves marker consistency, not fresh disk reads; native
   Timer provides the fresh read. Documented, not hidden.
9. **Wrapped-head 768 decision — owner: design owner /
   Windows lane.** Still OPEN (817 > 768 under stored-head
   reading); no limit changed.
10. **Services fixture migration — owner: services owner.**
    Carried OPEN from P1P3; the 258 bound was never
    loosened.
11. **6 controller phase failures + ~299 s latency gap —
    owner: Windows lane (diagnostics owed).** Carried OPEN;
    untouched here; no diagnostics fabricated.
12. **Section B review carryovers — owner: as recorded in
    the Section B review.** M3 (native failed-commit
    poisons vs Python clean retry), M4 (`BeginScratch`
    does not clear accepted cursor state), M5 (Advance
    empty-head comment wording), I1 (service startup still
    full-replays via `Begin`; bounded startup is API-only
    until a production caller drives `BeginStep` per Step),
    I2 (mid-Timer marker-after race, code-reviewed only).
13. **Everything else from ROUND14/ROUND16 remains as
    previously recorded** (real Observe ≥ 2 days + rollover
    + accepted setup on the FINAL build, trust ceremony
    C1–C8, final freeze/review/certificate, user Live
    decision, Telegram only with separate permission, push
    only with separate go-ahead). Section C closes no gate,
    and the return status remains
    `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.

## 13. What a fix worker would need (if the minors are ever fixed)

- M1: one comparison + one native test in
  `AZValidateClockCandidate` / `ClockIntegrationCases.mqh`;
  re-review only the changed lines. Plus one recovery-branch
  candidate native test (Windows lane).
- M2, M5: wording/qualification only, plus optional
  mirror-only hardening; no production change, no
  re-review of production code.
- M3: wire the repair helper or document the operator step
  + one native test; re-review only that wiring/test.
- M4: one argument change or one comment in `Loop.mqh`;
  no re-review needed.
- M6: mirror-only derivation/arguments; no production
  change.
- I1, I2: no code change for Section C acceptance.
- Any change to the candidate gate ordering, the commit
  ordering, the export ordering, the descriptor/journal-tip
  checks, or any guard/limit would need a fresh review of
  that change. A fix worker must NOT loosen the 258 bound,
  the 600/300/3000 limits, the 2000 ms agreement, the
  `release_producer_unavailable` refusal, Tester-only
  EffectiveLive, or the USD1000/order budget to make a test
  pass.
