# ROUND29 Item 2 — Independent IMPLEMENTATION REVIEW (production activation)

**Verdict: ACCEPT WITH LIMITATIONS — Item 3 may proceed with the limitations
in §8. No Critical security defect was found, no guard was weakened, and no
security-relevant behavior is left underspecified. The limitations below do
not block Item 3 triage; each states what it blocks and what closes it.
Nothing here is native compile or runtime proof, and nothing here enables
Live. Live stays DISABLED.**

- Implementation reviewed: `round29-item2-activation-report.md` (the
  implementer's claims — verified against code, not trusted) implementing
  the revised `round29-item1-activation-design.md` (2026-11-02 revision) as
  bound by `round29-item1-design-rereview.md` (ACCEPT WITH LIMITATIONS,
  rulings RUL-L1, N-1–N-5).
- Base tree: `~/workspace/az03/f6c64e1/` (remote head `f6c64e1`, branch
  `feature/az03-native-mql5`, repo `nad1011/indicators`). Older trees were
  not touched. This review modified NO source, test, registry, or runner
  file; its only write is this report. No key, reviewer identity,
  signature, certificate, trust pin, or activation evidence was created.
- Linux limitation (stated, not a finding): this machine has no
  MT5/MetaEditor/PowerShell/Wine/runner/private state. Native suites can
  NEVER run here. Every native claim below is a code-reading claim
  (structure, order, codes, wiring), never a compile/runtime claim.
  Windows/MT5 verification of the Item 2 closure remains outstanding
  (O14, §9).
- Reviewer position: independent; this review did not write the
  implementation. Every file/line claim below was checked against the
  tree, not taken from the implementation report's prose. Where the
  report is wrong, this review says so (I-1, I-2, M-3, M-4).

## 1. What was verified, in one paragraph

The production loader, staging/Panel wiring, latch, mode-disjoint
predicate, corrected clock selector, observation-source binding, trust
parser, window/id gates, C6 consume, and refusal-code closure all match
the revised spec as bound by the re-review, with the deviations D1–D7
ruled in §6. The registry recomputation (§3) confirms 401/3783 exactly.
The targeted Python suite reproduces exactly at 125 passed (§4), Ruff is
clean on the four touched Python files, and the full available Python run
reproduces exactly at 1265/117/22/35 with the non-passing set consistent
with the implementer's environmental classification (§4). The three
Important findings are all evidence/coverage defects, not production
authorization defects: the Python mirror's Confirm path returns an
invented code the native code does not (I-1); the native Apply branch —
including the RUL-L1 guard — is untested in native, contrary to the
report's "both languages" wording (I-2); and the report's §6 manual
proof list omits three harness-unprovable behaviors, so L1's closure
plan is incomplete as written (I-3). None of these lets an unvalidated,
unconfirmed, or revoked capability authorize Live on the normal path,
and none blocks Item 3 triage — but I-1 must be fixed and I-2/I-3 must
be carried explicitly before any Windows production-path proof claim or
any Live claim may be made (§8).

## 2. Method

Read in full before judging: the revised design, the original FAIL
review (for the superseded text), the re-review with binding rulings,
the implementation report, and the ROUND29 work order. Then, against the
code:

- Read `mt5/Include/AZ03/Activation.mqh` (479 lines) in full: dormant
  reader, trust parser, id/window/selector/flip/predicate/preview/read/
  consume helpers.
- Read the Item 2 regions of `mt5/Include/AZ03/Controller.mqh`:
  members (:40–42), `ClockAuthorized` (:219–227),
  `BindClockObservationSource` (:232–238), `RefreshProductionTrust`
  (:249–263), `EffectiveLive` (:264–321), `RefreshReadiness` telemetry
  (:323–336), Drive binding/trust/status (:508–513) and release reason
  (:527–531), `Apply` generic guard (:690–698) and activation/revoke
  branches (:918–999), post-commit consume (:1026–1031), `Stage` guard
  (:1034–1045), `ReviewProductionActivation` (:1061–1088),
  `StageProductionRevoke` (:1093–1098), `ChartEvent` (:1478–1505),
  `Shutdown` (:1554–1556), Init reset (:556–557).
- Read `mt5/Include/AZ03/Panel.mqh` in full (244 lines): carrier fields
  (:21), allowlist + preview display (:114), ReviewActivation/
  RevokeActivation routes (:226–227), `ReviewFile` (distinct route).
- Read `AZProductionActivationCases()` in full
  (`mt5/Tests/AZ03/ControllerCases.mqh:1216–1334`) and its single call
  site (:1342); counted asserts and names mechanically (§3).
- Read the Python mirror (`src/az03_native/activation.py`, 792 lines)
  in full: `parse_trust` (:287), `trust_flip_code` (:372),
  `production_live_evaluate` (:394), `production_preview` (:463),
  `ProductionActivation.review` (:533), `.confirm` (:583), `.revoke`
  (:680), `.drive_trust_reread` (:694), `.effective_live` (:728).
- Re-ran tests myself (§4); re-checked guards, codes, pin, and scope
  preservation by grep (§7).

## 3. Registry recomputation (my own numbers — CONFIRMED)

Counted mechanically from the final tree, not copied from the report:

| Check | Result |
|---|---|
| `AZAssert(` occurrences in `AZProductionActivationCases()` body | 57 |
| Distinct test names in that body (second argument) | 57, zero duplicates |
| `for` loops in that body | 2, building id strings only, containing no asserts |
| Call sites of `AZProductionActivationCases()` | 1 (from `AZControllerCases()`, :1342), plus its definition |
| `AZAssert(` occurrences in `AZActivationDormantCases()` | 40, unchanged |
| `suites.json` controller | 401 = 344 (ROUND28) + 57 |
| `suites.json` sum over all 22 suites | 3783 = 3726 + 57 |
| All other suites | Unchanged; non-controller subtotal 3382 in both registries |

The report's derivation (344 → 401, 3726 → 3783) is correct. The
registry value remains a PREDICTION until the Windows matrix observes
401 (registry I-4, §9 item 2). One prose typo rides with it: see M-4
("confirm 400" in a derivation comment; the asserted value is 401).

## 4. Test verification (what I ran and what I confirmed)

### 4.1 Targeted Python — reproduced exactly: 125 passed, 0 failed

Ran with `TMPDIR` redirected to workspace disk (see the `/tmp` note
below), because `/tmp` on this machine is a 512M tmpfs at 100% and the
default TMPDIR fails tests with `No space left on device` — I
reproduced that failure mode first, then the green run:

| File | My result | Report claim |
|---|---|---|
| `tests/test_az03_native_activation.py` | 25 passed | 25 passed ✓ |
| `tests/test_az03_native_activation_production.py` (33 test functions) | 33 passed | 33 passed ✓ |
| `tests/test_az03_native_controller_p4_diag.py` (6 test functions) | 6 passed | 6 passed ✓ |
| `tests/test_az03_native_certificate.py` (24 test functions, parametrized) | 61 passed | 61 passed ✓ |
| **Targeted total** | **125 passed** | **125 passed ✓** |

### 4.2 Ruff — clean (scoped)

`ruff check` 0.17.3 on the four touched Python files
(`src/az03_native/activation.py`,
`tests/test_az03_native_activation.py`,
`tests/test_az03_native_activation_production.py`,
`tests/test_az03_native_controller_p4_diag.py`): **All checks passed**,
confirmed by my own run (the bare `ruff` binary is not on PATH here;
`python3 -m ruff` was used).

### 4.3 Full available Python — reproduced exactly: 1265 / 117 / 22 / 35

My collectable-subset run (162 uncollectable files ignored: 161
collection errors plus `tests/test_cross_asset_strategy_transfer.py`,
which errors at collection in this run) gives **1265 passed, 117
failed, 22 errors, 35 skipped** — identical totals to the report.
Spot-check of the non-passing set (139 lines): no FAILED/ERROR line
names the production predicate, `ControllerCases`, `suites.json`, or
the registry totals. The only activation-named failures are two
`tests/test_az03_native_observe.py` tests
(`test_certificate_pending_bundle_still_refuses_activation`,
`test_clock_gate_and_activation_require_now_server`), and I confirmed
both fail inside the release-fixture/`matching_bundle` helper on the
missing reference fixture — the missing-reference-fixture bucket, not
activation logic. I did NOT reclassify all 139 individually; the
bucket totals I could count mechanically (migration-input 50, see log)
match the report's leading bucket, and the exact total match plus the
activation-name sweep support, but do not by themselves prove, the
environmental classification. This run is NOT quotable as a pass.

### 4.4 Native — NOT RUN (stated, not claimed)

Native suites were not run here and cannot be run on this machine.
What WAS checked without MT5: brace/paren/bracket balance of all four
edited MQL5 files (balanced after stripping comments and string
literals); every new refusal code audited against the §3.8 table (§7);
`activation_not_confirmed` never raised (§7); no `ReviewFile` use in
the activation route (§5, N-2); Tester predicate conjuncts compared
against the design §1.1 list (D1). None of that is compile proof.

### 4.5 Linux test-environment note (carried forward)

`/tmp` is 100% full on this machine. Any future Linux runner must
redirect TMPDIR to workspace disk (as the implementer did and as I
did) or clear stale `/tmp/pytest-of-*` directories. My scratch
directories were removed after the runs; no scratch file remains in
the tree.

## 5. Findings

### Critical — none

No Critical security defect was found. In particular: no path lets a
missing, forged, expired, revoked, mismatched, unbound, over-window, or
malformed-id capability reach `EffectiveLive` true; no path lets a
staged-but-unconfirmed capability authorize; no path lets trust-file
restoration silently re-enable a latched slot; no guard value was
loosened (§7); no new refusal code, action string, or telemetry field
beyond the spec plus ratified amendments was introduced in production
code (the one invented code string lives in the Python mirror only,
I-1).

### Important

- **I-1. Python mirror Confirm returns an invented code, and the
  code-closure test does not catch it.**
  Evidence: `src/az03_native/activation.py:640–660` — the mirror's
  `confirm()` groups binding, config, build, reference, generation,
  verifier-hash, revoked-key, and expiry changes into a single return
  of `activation_capability_mismatch`. That string appears nowhere in
  MQL5, nowhere in design §3.8, and in no other Python file; the
  native `Apply` activation branch instead returns the specific
  existing code per field (`Controller.mqh:949–964`:
  `activation_verifier_mismatch`, `activation_binding_mismatch`,
  `activation_config_mismatch`, `activation_build_mismatch`,
  `activation_reference_mismatch`, `activation_generation_mismatch`,
  `activation_capability_expired`, plus `activation_review_key_revoked`
  at :948). The mirror's confirm therefore proves the
  drop-both-halves OUTCOME but not the native Confirm codes, and the
  test at `tests/test_az03_native_activation_production.py:409`
  pins the invented code as expected.
  The closure test (`test_no_new_refusal_code_beyond_the_ratified_set`,
  :672–736) claims to collect "every code the production mirror can
  return", but its probes exercise only review paths and
  already-active; they never exercise the grouped confirm path, so
  `activation_capability_mismatch` is never in `seen` and the subset
  assertion passes vacuously for it. The report's §1.9 claim ("every
  refusal path names a code from the §3.8 table; the Python test
  collects every code the production mirror can return and asserts
  the subset") is therefore FALSE for the mirror's confirm path.
  Production code is unaffected and correct. Fix required before any
  code-closure claim is repeated: make mirror `confirm()` return the
  native-specific code per field (matching `Controller.mqh:946–964`
  order: revoked-cap, revoked-key, verifier, binding, config, build,
  reference, generation, id-form, expiry, window, source), update the
  :409 expectation, and extend the closure test's probes to cover
  confirm revalidation (binding change, verifier change, revoked key,
  expiry) so `seen` actually enumerates the mirror's returnable
  codes. Blocks: only the code-closure claim and any Windows
  Confirm-code proof that relies on the mirror; does NOT block Item 3
  triage. Closes by: the mirror fix plus a re-run of the 33 production
  mirror tests, reviewed (not necessarily by a full round).
- **I-2. The native Apply branch — including the RUL-L1 guard — is
  untested in native, contrary to the report's "both languages"
  wording.**
  Evidence: no occurrence of `latched_at_stage` exists in
  `mt5/Tests/AZ03/ControllerCases.mqh` at all; the 57 new native
  asserts cover the trust parser, id/window rules, selector,
  flip classification, predicate, Panel stage/cancel, direct-Stage
  refusal, and Tester-mode Review refusal — but no native test calls
  `Controller::Apply` with action `activation` or
  `activation_revoke`, and none constructs a staged record to drive
  the `Controller.mqh:933` latch-change guard. This is structural,
  not an oversight in test writing alone: in the Tester harness,
  `ReviewProductionActivation` refuses with
  `activation_mode_mismatch`, direct `Controller::Stage` refuses
  activation, and `m_staged_activation` is private with no setter,
  so the Apply activation branch is unreachable under the harness.
  The report's §5 D7 sentence ("unit-tested in both languages by
  driving the staged record directly") is therefore WRONG for
  native: the staged-record driving exists only in the Python mirror
  (`tests/test_az03_native_activation_production.py:569–592`,
  both RUL-L1 directions). The Python tests plus this code review
  are the evidence for the guard; the native suite proves the guard's
  inputs (flip classification, predicate latched reason) but not the
  guard comparison itself. The same holds for the native preview
  builder (`AZProductionActivationPreview`, `Activation.mqh:438`):
  it is never called by any native test — the Panel full-hash assert
  (`production_panel_activation_stage_carries_full_hash_preview`)
  uses a caller-supplied preview string, so it proves Panel
  displays verbatim, NOT that the Controller builder emits the full
  hash. Likewise the C6 consume rename and the Drive latch have no
  native test (L1 consequences). Blocks: only any claim that native
  proves the Apply branch, the RUL-L1 guard, the preview builder, or
  the Drive latch; does NOT block Item 3 triage. Closes by: the
  extended §6 terminal steps (I-3) plus a corrected report wording;
  no new native test can close it under the Tester harness.
- **I-3. The report's §6 manual proof list does not cover every
  harness-unprovable production behavior, so L1's closure plan is
  incomplete as written.**
  Evidence: report §6 step 4(a)–(j) covers provisioning, Review→
  full-hash compare → Confirm → journal → consume success, key
  revocation latch + restore + fresh install, absent/malformed
  latch, failed re-read latch, explicit Revoke, expiry flip,
  second-install refusal, staged-grants-nothing, and the 60 s
  window. It does NOT include: (a) an Apply revalidation failure on
  the terminal (change binding/config/build/generation, or revoke
  the capability, between Review and Confirm → Confirm refuses
  with the specific code and drops both halves, and a second
  Confirm without fresh Review still refuses); (b) the C6
  consume-failure path on the terminal (rename blocked → warning
  event journaled, in-memory slot remains authority, no refusal
  code); (c) the unbound-install refusal on the terminal (attempt
  Review while no observation source is bound → refuses with
  `operating_source_unbound`, then succeeds after Drive binding).
  These three are all code-reviewed correct here, and none is an
  authorization hole; the gap is in the proof plan, not the code.
  Blocks: only any claim that the production path is "proved" once
  §6(a)–(j) are done; does NOT block Item 3 triage. Closes by:
  extending the Windows proof list with (a)–(c) above (§9, items
  4k–4m) and recording each step's journal/health evidence; a step
  that cannot be performed stays OPEN, not assumed.

### Minor

- **M-1. Apply mutates the production slot before the journal commit
  (mitigated; hardening recommended).**
  Evidence: `Controller.mqh:976–978` installs the slot, updates the
  trust snapshot, and clears the latch BEFORE the tail
  `Commit(next)` (:1005 area). On the realistic failure path this
  is fail-closed: `Commit` itself sets `m_poisoned=true` on journal
  failure (`Controller.mqh:61–65`), the production predicate
  refuses when poisoned (:316), and poison is cleared only at Init
  (:556) — while restart also clears the slot (`Shutdown`,
  :1554–1556). The residual window is only a near-infallible
  `AZQueueEvent` failure (binding mismatch or sequence exhaustion,
  `Wire.mqh:75–87`; the activation event's binding is set from the
  envelope binding, so the mismatch arm is effectively dead):
  that path returns false with the slot installed, unpoisoned, and
  unjournaled. The Revoke branch (:994–999) has the same shape but
  fails closed (slot cleared without a journal event is an audit
  gap only). Recommendation (not a verdict condition for Item 3):
  defer slot/trust/latch mutation until after `Commit` succeeds,
  mirroring the `operating_commit` pattern, or clear the slot on
  any post-install failure; re-review that hunk before any Live
  claim. Not Important because the realistic path is poison-gated
  and the residual requires a practically impossible queue failure.
- **M-2. ReviewFile supersede leaves a stale Controller staged slot.**
  Evidence: staging a clock action via Panel `ReviewFile`
  (`Panel.mqh` ReviewFile → `Stage`) replaces the Panel half, but
  no path clears the Controller half — `Controller::Stage`'s
  supersede rule (:1044) is bypassed because ReviewFile does not
  route through it, and `Controller::ChartEvent`'s Review path
  (:1505–1511) does not drop the slot either. The stale slot is NOT
  Confirmable (Confirm requires a Panel activation request whose
  `activation_id` matches the slot, and the Panel half is now a
  clock action; a later `ReviewProductionActivation` overwrites
  the slot), and Cancel/restart clear both halves. The visible
  effect is a misleading Drive release reason: with the slot
  present, `Controller.mqh:529` reports `activation_not_confirmed`
  even though the Panel shows no staged activation. Fix (small,
  separately reviewed): drop the Controller staged half when a
  ReviewFile stage supersedes it, or scope the release reason to
  Panel-pending stages. Does not block Item 3.
- **M-3. Stale header comments in `Activation.mqh` now state false
  things.**
  Evidence: the file header (lines ~4–30) still says the file "is
  NOT included by Controller.mqh", "is never called by any
  production path", and that wiring it "is a separately-reviewed
  future step". All three are false after Item 2:
  `Controller.mqh:6` includes it, `ReviewProductionActivation`
  calls the reader, and the wiring is this item. The dormant
  reader's own checks are unchanged (verified §7), so this is
  documentation drift only — but it will mislead the next reader
  about what is live. Fix: update the header to describe the
  production layer below it (which already carries its own
  accurate ROUND29 comment). Does not block Item 3.
- **M-4. Derivation-comment typo: "confirm 400" should be 401.**
  Evidence: `tests/test_az03_native_activation.py:349` says the
  Windows lane must "confirm 400 as the OBSERVED runtime count";
  the asserted value on the surrounding lines is 401 and §3 of
  this review confirms 401. Comment-only; the test enforces the
  right number. Fix with any touch to that file. Does not block
  Item 3.
- **M-5. Python trust parser is stricter than the Python dormant
  reader on multi-CR lines (fail-closed, no hole).**
  Evidence: Python `parse_trust` strips exactly one trailing CR
  (`activation.py:309`), matching the native capability reader
  and the N-4 ruling; the Python dormant capability reader uses
  `rstrip("\r")` (all trailing CRs). A trust line ending `\r\r`
  therefore refuses in the trust parser where the dormant reader
  would accept — the fail-closed direction. Native parsers match
  exactly (single CR strip each, §6 N-4). No action required
  beyond noting the divergence; do not "fix" it by loosening the
  trust parser.
- **M-6. Panel preview fallback (production-unreachable, noted).**
  Evidence: `Panel.mqh` Stage shows `activation_preview` verbatim
  when present, else a fallback line without a hash. The
  production route always sets the preview
  (`Controller.mqh:1085` for activation, :1096 for revoke), so
  the fallback is reachable only via direct Panel staging (tests).
  No code path treats the preview as authority (Apply never reads
  `activation_preview`; it reads `activation_id`, §6 D4). No
  action required.

## 6. Rulings on deviations D1–D7

- **D1 — Tester clock element (ClockAuthorized in both branches):
  ACCEPTED as implemented, with a Windows-owed confirmation.**
  The re-review's R-1 wins over design §3.5's "EXACTLY the existing
  predicate" for the clock element only. Verified: the Tester branch
  (`Controller.mqh:280–285`) preserves every old conjunct verbatim
  against the design §1.1 list (AZ03-Test/ root, Tester `m_activation`
  slot, non-empty id/evidence_id, binding, config id/version, build,
  reference, generation, expiry, requested Live, confirmed, runtime
  ready, not waiting, connected, not poisoned) — only the clock
  call changed, from legacy-only to `ClockAuthorized` (:280). No
  production artifact can satisfy Tester: the Tester branch reads
  `m_activation` only and ignores the production slot, trust,
  latch, and staged state. No Tester artifact leaks into production:
  the production branch (:296–318) reads `m_production_activation`
  only and never `m_activation`. One intended consequence, not a
  leak: a Tester operating frame that old code failed on version
  alone can now pass via the operating branch — that IS the R-1
  change. Windows must confirm Tester-mode-unchanged explicitly
  (§9 item 3): Tester suites green in their own mode, Tester
  predicate conjuncts and `InstallActivationEvidence` behaving as
  before, production state ignored in Tester evaluations, and
  `ReviewProductionActivation` refusing in Tester with
  `activation_mode_mismatch` (native assert
  `production_controller_review_refuses_in_tester` already covers
  the last point at the seam). This confirmation is owed, not
  proven here.
- **D2 — Predicate reason order (latched before installed):
  ACCEPTED; outcome-equivalence CONFIRMED.**
  `AZProductionLiveEvaluate` (`Activation.mqh:398–410`) and the
  Python mirror (`activation.py:413–417`) both check latched first.
  The outcome is false either way; the order exists so the latched
  flip code, not the default `observe_release_pending`, is the
  health reason, as E7 requires. Native assert
  `production_live_latched_without_slot_keeps_flip_code` pins
  exactly this. No live evaluation can return true by this order.
- **D3 — Confirm revalidation shape (field comparison, not full
  text revalidation): ACCEPTED; no exploitable live-state property
  left uncompared.**
  Native `Apply` (:938–968) re-reads and re-parses the trust file
  fresh and compares, field by field: revoked-capability,
  revoked-key, verifier hash, binding, config, build, reference,
  generation, id form, expiry, 7-day window, source bound — plus
  the generic guard's owner-held, binding-match, snapshot, and
  60 s window checks. Certificate status, permission, and review
  age are properties of the staged record itself, validated at
  Review by the full reader; they have no live source that could
  change between Review and Confirm (the staged slot is in-memory
  authority; the capability file is not re-read at Confirm, so a
  file swap in the window is irrelevant). Properties NOT compared
  at Confirm but checked at every evaluation — configuration
  confirmed, requested mode, poisoned, account connected, clock —
  can only delay Live on change, never grant it. The one
  granularity caveat is mirror-only (I-1): native codes are
  specific per field, as the spec's C3 list requires.
- **D4 — Preview carrier (`activation_preview` field): ACCEPTED as
  a pure display carrier, not a trust input and not telemetry.**
  `Panel.mqh` Stage displays `activation_preview` verbatim
  (:114) and never builds it from file bytes; the Controller
  builds it from the staged slot (`Controller.mqh:1085`,
  `AZProductionActivationPreview` at `Activation.mqh:438`, full
  64-hex verifier hash, build/reference first-16 prefixes only).
  No code path treats it as authority: `Apply` looks the slot up
  by `activation_id` and never reads `activation_preview`, and
  `Confirm` merely carries it through the request struct. The
  fallback line for an empty preview (M-6) is production-
  unreachable. It is not a new telemetry field: readiness/status
  fields are unchanged, mapped by selected branch only (§5).
- **D5 — Direct Stage guard (refuse activation outright):
  ACCEPTED; no existing Stage path broken.**
  `Controller::Stage` (:1043) refuses action `activation` with
  `panel_request`; only `ReviewProductionActivation` may stage it.
  This is stricter than the spec's Stage description and makes a
  half-stage impossible by construction on the direct path.
  No pre-existing path used action `activation` (the string did
  not exist in the Panel allowlist or Apply dispatch before this
  item), and the guard preserves the supersede rule for all other
  actions (:1044: any new non-revoke stage drops a staged
  activation). The operator flow never calls direct Stage for
  activation (it uses the ReviewActivation button route). Native
  assert `production_controller_direct_stage_activation_refused`
  pins it.
- **D6 — Drive trust re-read also runs in Tester: ACCEPTED; it can
  never latch or alter Tester behavior.**
  `Drive` calls `RefreshProductionTrust()` unconditionally
  (:510), and `AZProductionTrustFlipCode` returns "" whenever no
  slot is installed (`Activation.mqh:360–361`). A production slot
  is uninstallable in Tester (`ReviewProductionActivation`
  refuses in Tester; the Tester install path writes `m_activation`
  only), so the Tester re-read can never set the latch, and the
  Tester `EffectiveLive` branch ignores the refreshed snapshot
  entirely. The same unqualified-Drive shape applies to the
  binding re-attempt (:508): it can only bind if a real
  `clock-process.bin` marker exists in the Tester owner home, in
  which case the operating `Now()` source-match would engage —
  that is spec-literal (C8 has no mode qualification) and is
  covered by the Windows Tester-matrix check (§9 item 3), not a
  deviation to fix here. No Tester behavior change was found in
  code; Windows must still show the Tester matrix green.
- **D7 — RUL-L1 latch-change guard reachability: the implementer's
  analysis is CONFIRMED, with one correction (native coverage).**
  Traced end to end from code. The latch can be SET only in
  `RefreshProductionTrust` (`Controller.mqh:255–262`), and only
  when a slot is installed (flip classification gates on
  `slot_installed`). The latch can be CLEARED only by an Apply
  install (`Controller.mqh:976–978`) or by restart/Init
  (:1554–1556, :556–557). Revoke never clears it (revoke branch
  :984–999 touches neither `m_production_latched` nor the reason).
  Staging is refused whenever a slot is installed, at Review
  (:1080–1081) and at Apply (:935–936). Therefore, between staging
  and Confirm: the latch cannot go false→true (that requires an
  installed slot, which staging forbids and which staging itself
  is not); and it cannot go true→false (that requires this
  Confirm or a restart, and a restart clears staging too).
  **The guard at `Controller.mqh:933`
  (`m_production_latched != latched_at_stage`, recorded at
  staging at :1083) is therefore unreachable via the normal
  operator flow in BOTH directions, exactly as the implementer
  claims — it is reachable only by direct manipulation of
  controller state through a harness seam, which has no
  production setter.** The guard is nevertheless implemented
  exactly as ruled (staged `latched_at_stage` compared at
  Confirm, refusal with the existing `control_unconfirmed_or_expired`,
  both halves dropped), and the restrictive reading (refuse any
  Confirm while latched) is correctly NOT implemented.
  **The CLEARING path IS reachable end-to-end and is the live
  path:** staging while latched is allowed (Review has no latch
  check), the guard passes when `latched == latched_at_stage ==
  true`, and Confirm installs and clears the latch (:976–978).
  Correction to the report: the clearing path and both guard
  directions are tested in the Python mirror only
  (`test_only_fresh_install_reenables_after_latch_rul_l1_clearing_path`,
  `test_rul_l1_latch_change_since_staging_refuses`); they are NOT
  tested in native (I-2). No reachable latch-change path was
  identified by this review; if Windows or Item 3 identifies one,
  it must be added to the §9 proof plan rather than assumed away.

## 7. Further checks (all verified against code)

- **Loader validation order (spec C2): exact.** `ReviewProductionActivation`
  (:1061–1088): Tester mode → owner held → trust presence → trust
  parse → existing reader (unchanged order/codes, live expected
  values incl. trust verifier hash and revoked-key list) → revoked
  capability → id/evidence_id form → 7-day window → bound source →
  already active. The Python mirror's `review()` follows the same
  order. An empty id never reaches the form check: the reader
  refuses it first as `activation_capability_missing_field`
  (pinned by a Python test).
- **Hybrid Panel carrier: exact.** Panel half `activation_id`
  (lookup key only, `Panel.mqh:21`); Controller half staged slot
  with full capability + trust snapshot + compared full verifier
  hash + `latched_at_stage` + staged server epoch
  (`Activation.mqh:249–252`, `Controller.mqh:1082–1087`). Stage
  writes Panel first, then the slot; a Panel failure writes no
  slot (:1087 returns before assignment on failure — order is
  Panel Stage at :1086, slot assignment at :1087 only on success;
  read carefully: the slot assignment follows the Panel Stage
  call, so a Panel failure leaves no slot). Mismatch → existing
  `control_unconfirmed_or_expired`, both halves dropped (:926–927,
  plus generic-guard drop at :698). Cancel drops both halves
  (Panel `Cancel` + `Controller::ChartEvent` Cancel at :1491 +
  Stage supersede at :1044). Restart clears both (process memory
  only, :1554–1556). Revoke stageable/confirmable without a staged
  capability (:1093–1098, :984–999), clears immediately, never
  sets or clears the latch, journaled no-op when none active.
- **Latch + restore semantics: exact.** First Drive observing a
  flip while a slot is installed clears the slot and latches in
  the same Drive (`RefreshProductionTrust`, :255–262); restore
  never re-enables (slot gone, latch blocks the predicate);
  only fresh P3 + C1–C3 or restart clears (Apply install
  :976–978, Shutdown/Init). Expiry flips without latching and
  without clearing the slot (predicate expiry arm), so
  `activation_already_active` correctly forces explicit Revoke
  before re-install after expiry. Pre-activation trust
  absence/malformation never latches (flip gate).
- **Mode-disjoint EffectiveLive: exact.** Mode determined first by
  `MQLInfoInteger(MQL_TESTER)` at evaluation time (:271). Tester
  branch conjuncts verbatim except the R-1 clock element (D1).
  `InstallActivationEvidence` unchanged and Tester-only
  (:609–615, still refuses outside Tester with
  `release_producer_unavailable`, writes `m_activation` only).
  Production branch adds owner-held slot, trust match, per-Drive
  revocation checks, latch, Panel confirmation (install path
  only), process-lifetime install, and pure-state account checks
  (currency USD when known, retail-hedging margin when identity
  known); `Bootstrap`/`ConfigureRuntime` are never called from
  the predicate (verified by reading `EffectiveLive` in full).
  Pure predicate seam `AZProductionLiveEvaluate` takes the clock
  result as an input and performs no clock, account, or file
  access.
- **Corrected clock selector at all four sites: exact.**
  `AZClockBranchOperating` = frame OR checkpoint
  (`Activation.mqh:344–347`), via the single helper
  `ClockAuthorized` (:219–227, operating branch requires
  `m_operating_present` + quote-ready + operating clock, no
  OR-fallback; legacy branch otherwise). Applied at EffectiveLive
  (:280, :318), RefreshReadiness (:330–336, branch-mapped
  `live_clock_id`/`live_clock_expires_server` through the SAME
  fields, set only on success), Reconcile (:394, read-only check),
  and Drive status (:512–513, including the Status clock-id
  expression conformed to the same selector). `MappedNow`
  (:91–110) is UNCHANGED (operating view only when frame AND
  checkpoint, else historical map) per R2 scope, and is not a
  Live gate (entry eligibility requires `EffectiveLive`).
  `Event()`'s legacy clock use (:110) is timestamping only, not
  one of the four sites. R7a–d are covered in the Python mirror
  (`test_clock_selector_r7a_to_r7d`, `test_stale_clock_refuses…`);
  native selector asserts cover the selector function itself
  (frame-only, checkpoint-only, both, neither) but not the
  full R7a–d clock outcomes — a Windows native-matrix item (§9),
  not a code defect.
- **Observation-source binding (C8): exact.** Controller member
  `m_clock_observation_source` (:40); instantiated steps in order
  in `ConfigureRuntime` (:209, after confirmation/binding) and in
  `BindClockObservationSource` (:232–238: Configure → marker via
  `AZReadClockProcessMarker` → SetMarker → runtime
  `ConfigureObservationSource`). Binding failure at startup is
  non-fatal (EA continues in Observe); Drive re-attempts while
  unbound and no slot installed (:508); install refuses with
  `operating_source_unbound` until `ObservationSourceBound()`
  (Review :1079, Apply :967). A harness-only `SetBoundQuote`
  quote cannot satisfy the check (only the bound native provider
  sets the runtime pointer, `OperatingClock.mqh:439–443`).
- **Trust parser (T2, N-4): exact in native; see M-5 for Python.**
  Native `AZActivationParseTrust` (`Activation.mqh:277–334`):
  first line exact, exactly one verifier line before all revoked
  lines, revoked-before-verifier / second-verifier / unknown-field
  / non-hex64 / empty-revoked all refuse as
  `activation_trust_malformed`, blank line allowed only as the
  final terminator, duplicates are set semantics. Whitespace
  mirrors the capability reader exactly: a single trailing CR
  stripped per line, nothing else trimmed — compared line by line
  against `AZActivationValidateCapability`'s loop. The approved
  hash never comes from the capability file (loader passes the
  trust file's hash as the expected value, :1066–1071); an empty
  expected hash refuses as `activation_trust_missing` (existing
  reader behavior). Id rule `[A-Za-z0-9_-]+`, 1–128, enforced
  before staging and before any rename (Review :1074–1075, Apply
  :961–962); 7-day window `expires - now ≤ 604800` at install
  (Review :1076–1077, Apply :965–966; install gate only, per
  E6 — the predicate correctly does NOT re-impose it, pinned by
  native assert `production_live_window_is_install_only_not_evaluation_gate`).
  C6 consume rename after journal commit (:1026–1031), best-effort
  + journaled warning on failure, second-commit failure poisons
  (same pattern as migration publication); no invented code (the
  consume helper sets no `AZError` code, `Activation.mqh:472–479`).
  Atomic `stg.tmp` + rename publication for both files is the
  operator procedure (design §3.7 sequence); the loader reads
  only the exact basenames (`activation-capability.txt`,
  `activation-trust.txt`) in all three read sites (:252, :938,
  :1066–1068) and never `stg.tmp` or `consumed*` (see N-3, §8).
- **Refusal-code closure (§3.8): exact in production code.**
  New codes used in MQL5: exactly `activation_mode_mismatch`,
  `activation_trust_malformed`, `activation_capability_revoked`,
  `activation_already_active`, `operating_source_unbound`,
  `activation_validity_window` (grep over all three MQL5 files;
  no other new `activation_*` or `operating_*` code string).
  `activation_not_confirmed` is never raised: its only production
  occurrences are comments and the Drive release-reason assignment
  (`Controller.mqh:529`, health reason only). `activation_id`
  mismatch correctly reuses the existing Apply-guard code
  `control_unconfirmed_or_expired`. Action strings added: exactly
  `activation` / `activation_revoke` (Panel allowlist + Apply
  dispatch). No new telemetry field: readiness/status fields are
  the same fields, branch-mapped (§5 above); `activation_preview`
  is a Panel request carrier, not telemetry (D4). No
  `MappedNow`, recovery, migration, or Telegram change: no
  Telegram reference in the three edited MQL5 files; migration
  phase logic untouched (`committed_native` branches pre-existing);
  operating-home recovery untouched (no change to replay/adoption
  paths). No key, reviewer identity, signature, certificate, trust
  pin, or activation evidence in the tree: production pin still
  EMPTY (`src/az03_native/observe.py:150–155`,
  `TRUSTED_REVIEW_KEYS = MappingProxyType({})`), the dormant test
  still asserts pin-EMPTY, `release_producer_unavailable`, and the
  Tester gate, and the mirror never reads the pin. No fixture key.
- **Guards: unchanged.** Lease span 600 s, renewal 300 s,
  freshness/staleness 3000 ms, quote agreement 2000 ms, offsets
  7200/10800 only, all still present at their existing sites
  (`OperatingClock.mqh:492, 533–538, 567–568`); renewal-before-
  adoption refusal and Timer-only same-offset refresh untouched
  (no change to those paths). Economics/SL/TP/BE, risk (1000 USD/
  trade), exposure/margin, daily/total-loss protections, and the
  768/stored-head/48 h budget are untouched by this item (no
  change to those files or paths; new production symbols appear
  only in Activation/Controller/Panel/ControllerCases plus the
  Python mirror and its tests).
- **Modified existing test: cause genuine, no assertion weakened.**
  `tests/test_az03_native_activation.py`: the dormant assertion
  `"Activation.mqh" not in controller` is superseded by this item
  itself — wiring the reader into the Controller IS Item 2 under
  the re-reviewed design. It was replaced by wiring-exists
  assertions (`Activation.mqh` included, `ReviewProductionActivation`
  present, production slot separate from `m_activation`) while
  KEEPING pin-EMPTY, `release_producer_unavailable`, Tester-gate,
  and mirror-reads-no-pin assertions. The dormant 40-count
  assertion and every other existing assertion are unchanged
  (verified: dormant body still 40 asserts; the test file still
  passes 25/25 in my run). P4-diag and count pins were updated
  only for the 401/3783 derivation (§3). One comment typo rides
  (M-4).
- **Non-vacuity (security-critical asserts): established except
  where noted.** Trust ordering/second-verifier/unknown/nonhex/
  empty/missing-verifier asserts check the exact code and fail if
  the parser loosens. Flip asserts check the exact code per cause.
  Predicate asserts mutate one input at a time from a passing
  baseline (latched, expired, revoked-key, revoked-capability,
  verifier mismatch, operating/legacy clock failure, malformed id,
  binding mismatch, unconfirmed config) and fail if that check is
  removed. Window (604800 pass / 604801 refuse) and id (128 pass /
  129 refuse) asserts pin both boundaries. Selector asserts pin
  all four frame/checkpoint combinations. Direct-Stage refusal and
  Tester-mode Review refusal execute real code paths. Python
  refusal tests assert exact codes and acceptance tests assert
  Observe at every pre-Confirm step; RUL-L1 both directions are
  driven through the mirror's staged record. NOT established
  (because untestable in the harness, I-2): native Apply branch,
  native preview builder output, native C6 consume, native Drive
  latch — for these, the evidence is code review plus Python
  mirror, and the Panel full-hash native assert proves
  display-verbatim only.

## 8. Limitations carried (each states block-vs-ride and closure)

- **L1 — True production path unprovable under the Tester harness:
  RIDES as a documented caveat; BLOCKS only production-path proof
  and Live claims, NOT Item 3.** The report's §5 L1 statement is
  honest and complete as a statement of the limit (the harness
  runs with `MQL_TESTER != 0` on either machine, so the production
  branch, file-backed Review, Apply activation branch, and Drive
  latch can never execute there; the harness proves only the pure
  seam plus Tester-mode refusal). BUT its closure plan (report §6)
  is incomplete as written (I-3): it must be extended with the
  three terminal steps in §9 items 4k–4m before anyone may claim
  the production path is proved. Nothing in the implementation
  report is worded as if the production path were proven — §7 of
  the report states Live DISABLED, no valid capability producible
  today (pin EMPTY), and Linux/Python evidence never presented as
  native proof — and this review confirms that wording is honest.
  Closure: code review (this document) + extended §6 terminal
  steps on a real production terminal + Windows matrix (§9).
- **L2 (report) — Extra operating-clock evaluations per Drive:
  RIDES as a Windows watch item; does NOT block Item 3.**
  `EffectiveLive`/`RefreshReadiness` now call the operating
  `AZServiceClock` via `ClockAuthorized` where RefreshReadiness
  previously called only the legacy clock; `Now()` freshness
  tracking is call-count sensitive in principle. Drive already
  called the operating clock for status, so this adds evaluations
  of the same kind. Windows should watch the operating clock cases
  for any freshness side effect. Closure: Windows matrix green
  with no operating-clock regression (§9 item 2).
- **L3 (report) — Procedural serialization and id uniqueness:
  RIDES as an operator-discipline caveat; does NOT block Item 3.**
  See N-3 below. Closure: operator procedure note carried into
  the Windows/operator checklist (§9 item 5); no code change
  unless the Windows lane finds an overlapping writer.
- **I-1 (mirror Confirm code): RIDES for Item 3 triage; BLOCKS the
  code-closure claim and any mirror-based Confirm-code proof.**
  Closure: mirror fix + 33-test re-run + re-review of that hunk.
- **I-2 (native Apply coverage): RIDES for Item 3 triage; BLOCKS
  any claim that native proves Apply/RUL-L1/preview-builder/Drive-
  latch.** Closure: extended §6 terminal steps + corrected
  wording; no native test can close it under the harness.
- **M-1–M-6: RIDE as documented caveats/fixes; block nothing in
  Item 3.** M-1 hardening and M-2 supersede-drop should be
  separately reviewed changes, not folded silently into Item 3.

## 9. Rulings on N-3, N-4, N-5, and the Windows-owed list

- **N-3 serialization: the operator-procedure documentation is
  SUFFICIENT as specified, and concurrent publication remains a
  live AVAILABILITY hole, not an authorization hole.** The rule is
  documented in the production-layer header comment
  (`Activation.mqh` ROUND29 comment), the report §1.8, and design
  §3.7 sequence (producer run, then trust provisioning, then Panel
  Review — sequential, one writer at a time). A clobbered
  publication is fail-closed: rename publication is atomic per
  file, a swapped file fails first-line/format/field checks and
  refuses, and the formats differ so a trust/capability swap
  cannot authorize. What procedure cannot guarantee is that two
  overlapping writers do not lose one publication (requiring
  re-publication through `stg.tmp` + rename, never a direct
  write). That residual is accepted by the re-review as a caveat,
  and this review concurs: no code lock is specified, and none may
  be improvised here. It stays on the operator checklist.
- **N-4 whitespace: the trust loader mirrors the capability reader
  EXACTLY in native (single trailing CR strip, nothing else
  trimmed); Python is fail-closed-stricter on multi-CR lines
  (M-5).** Compared parser-to-parser in both languages. No
  trimming beyond the single CR exists in either trust parser, so
  whitespace-in-value refuses (verifier hex64, revoked-id
  non-empty) as the ruling requires. CRLF acceptance and
  whitespace-in-value refusal are covered in both native asserts
  and Python tests.
- **N-5 citations: substance correct; some report line numbers use
  pre-Item 2 numbering.** Example: the report cites
  `MappedNow (Controller.mqh:77–89)`; in the final tree it sits
  at :91–110 (the file grew by the Item 2 members/helpers).
  Function-name citations throughout the report are correct and
  were verified here; line-only citations should be re-based to
  the final tree or quoted by function name. No implementation
  decision in this review relied on a stale range. Does not
  block Item 3.

### Windows-owed list (O14 — nothing here is Windows proof)

1. Recompile ALL THREE (EA, network service, common harness) at
   0 errors / 0 warnings on the resulting closure (MetaEditor
   version + compile-log hashes recorded, as in ROUND28). In
   particular: the new includes in `Controller.mqh`, the
   `AZProductionLiveInputs` struct, the Panel request-field
   additions, and `AZProductionActivationCases`.
2. Affected suites first: controller (expect 401 observed, 0
   unexpected failures) and clock_integration (97) plus
   Panel-adjacent controller cases; then the FULL serial native
   matrix + current-source proof revalidation + full Windows
   Python on the resulting closure, with the registry total 3783
   reconciled against observed counts (registry I-4). Watch L2:
   operating clock cases for freshness side effects from the
   extra `ClockAuthorized` evaluations.
3. Explicit Tester-mode-unchanged confirmation (D1, D6): Tester
   suites pass in their own mode; Tester predicate conjuncts and
   `InstallActivationEvidence` behave as before; production
   slot/trust/latch/staged state is ignored in Tester evaluations;
   `ReviewProductionActivation` refuses in Tester with
   `activation_mode_mismatch`; no Tester home carries a
   `clock-process.bin` marker that would engage the Drive
   binding re-attempt (or, if one does, its effect is explained).
4. Terminal production-path proof (L1 closure, report §6
   steps 4(a)–(j) PLUS the three missing steps):
   a. Provision trust + capability by the §3.7 sequence
      (serialized `stg.tmp` + rename, never direct writes).
   b. Panel ReviewActivation → preview shows the FULL 64-hex
      hash → operator compares character-for-character against
      the independently obtained C5 record → Confirm → journal
      event carries the compared hash + attestation, file renamed
      to `consumed-<id>`.
   c. Revoke the key in the trust file → next Drive flips to
      Observe with `activation_review_key_revoked` and the slot
      is cleared → restore the old trust file → still Observe
      (latched) → fresh P3 + C1–C3 install → Live returns
      (RUL-L1 clearing path).
   d. Trust file absent/malformed mid-session → latch → restore
      → still Observe.
   e. Single failed re-read → latch → good file → still Observe.
   f. Explicit Panel Revoke → immediate Observe, no latch,
      re-install works.
   g. Expiry → Observe at next evaluation, positions NOT
      force-closed.
   h. Second install while active refuses until Revoke.
   i. Staged-but-unconfirmed grants nothing (release reason
      `activation_not_confirmed`).
   j. Confirm after 60 s refuses and drops staging.
   k. **(Added by this review, I-3a)** Apply revalidation
      failure: change binding/config/build/generation, or revoke
      the capability, between Review and Confirm → Confirm
      refuses with the specific code and drops both halves; a
      second Confirm without fresh Review still refuses.
   l. **(Added by this review, I-3b)** Consume-failure path:
      block the rename → warning event journaled, in-memory slot
      remains authority, no refusal code, Live unaffected.
   m. **(Added by this review, I-3c)** Unbound-install refusal:
      attempt Review with no observation source bound → refuses
      with `operating_source_unbound` → succeeds after Drive
      binding.
   Each step's journal/health evidence should be recorded; a
   step that cannot be performed stays OPEN, not assumed.
5. Monitor/startup checklist for the operator (design §3.7):
   terminal on the bound account, single execution owner held,
   v2 service with a fresh pair/marker, checkpoint adopted via
   Timer, configuration confirmed, producer run + trust
   provisioning (serialized, N-3 procedure), Panel Review→Confirm
   with the full-hash comparison (O15), `EffectiveLive` + health
   release = ready, monitor attached READ-ONLY to the telemetry
   root (monitor never activates/confirms/revokes/writes to the
   owner home/places orders). Pre-expiry alert behaviour verified
   on the monitor. N-3 serialization and P3 id-uniqueness
   compliance are operator-discipline items on this checklist.
6. Still outstanding after this item (unchanged): O1–O8 ceremony
   inputs (pin EMPTY — no valid capability can be produced
   today), O9 explicit activation decision, O11 real
   installer/monitor/liveness, O12 acceptance-policy decision on
   real Observe (NOT waived by steering), O14 (this list), and
   the §7 scratch diagnostic repair/rerun (DEFERRED per steering
   — not worked here, not a precondition for this interface).
   The mirror Confirm-code fix (I-1) and the M-1/M-2/M-3/M-4
   cleanups should land as separately reviewed changes, not
   silently inside Item 3.

## 10. What Item 3 may and may not build on

### Item 3 MAY build on

- The production loader + Panel flow exactly as implemented
  (operator ReviewActivation only, exact basenames, C2 order,
  hybrid carrier, 60 s staged lifetime, mismatch/cancel/restart
  drop-both-halves).
- The latch semantics exactly as implemented (T4/E7 + RUL-L1:
  latch-change-only refusal at Confirm, staged-while-latched as
  the clearing path, Revoke never setting or clearing the latch,
  expiry without latching).
- The mode-disjoint predicate shape (Tester conjuncts verbatim
  except the R-1 clock element; production branch with pure-state
  account checks only, never Bootstrap/ConfigureRuntime calls).
- The corrected clock selector (frame OR checkpoint) at all four
  sites, with `MappedNow` unchanged and out of scope.
- The trust format, id/window gates, observation-source binding
  procedure, C6 consume discipline, and the §3.8 refusal-code
  table as implemented in production code (subject to I-1 for the
  mirror only).
- The registry values 401/3783 as predictions to be confirmed by
  the Windows matrix, not as observed counts.

### Item 3 MAY NOT build on

- Any claim that native suites prove the Apply branch, the
  RUL-L1 guard, the preview builder, the C6 consume, or the
  Drive latch (I-2) — those rest on Python mirror + code review
  + the extended §9 terminal steps, and must be cited that way.
- Any claim that the Python mirror's Confirm codes equal the
  native Confirm codes (I-1) until the mirror fix lands.
- Any claim that report §6(a)–(j) alone proves the production
  path (I-3) — steps 4k–4m are required additions.
- Any reading of C3/C7 other than RUL-L1; any staging-time latch
  rule other than RUL-L1; any Panel route reusing `ReviewFile`'s
  `inputs/` wrapper path for activation; any direct write into a
  final activation/trust basename; any trimming beyond the single
  trailing CR in the trust loader; any new refusal code, Panel
  action string, telemetry field, guard value, or scope change
  without returning to design review.
- Any claim that this review, Item 2 implementation, or user
  steering completes, waives, or backfills Observe ≥ 2 server
  trading days + rollover + accepted setup, C1–C8,
  freeze/review/certificate, installer/monitor runs, Telegram,
  native proof, Live enablement, or migration commit. Live stays
  DISABLED until all of: this review (done here, with
  limitations), Item 2 Windows verification (O14, §9), O1–O9
  existing, and the user making the explicit Live decision (O9)
  with the O12 acceptance policy recorded.
- The Apply atomicity hardening (M-1), the ReviewFile supersede
  drop (M-2), and the header/comment cleanups (M-3, M-4) must NOT
  be folded silently into Item 3: they are separately reviewed
  changes, and no production-path proof claim may be made until
  M-1's hunk is re-reviewed (its realistic path is already
  poison-gated, which is why it does not block Item 3 triage).

## 11. Honesty statement

- Live is DISABLED. Implementing the activation path is NOT
  enabling Live: without O1–O8 there is no pinned key, no approved
  trust record, and no passed certificate, so no valid capability
  can be produced at all — the loader would refuse every real
  attempt at the trust step today. The production branch is code,
  not an enabled mode.
- No Observe, signing, or certificate evidence was created, and
  none is claimed. User steering changed diagnostic strictness
  only (§7 scratch deferred); it did not waive the trust chain,
  the build binding, or any guard, and it is not reported as
  doing so.
- Linux code review and Python mirrors are not native proof, not
  Windows proof, and not release certification. The next claim
  about this closure that may use the word "proved" must cite
  Windows/MT5 evidence from §9.

— End of implementation review —
