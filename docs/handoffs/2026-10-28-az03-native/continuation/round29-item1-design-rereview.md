# ROUND29 Item 1 — Independent DESIGN/SECURITY RE-REVIEW (revised design)

**Verdict: ACCEPT WITH LIMITATIONS — Item 2 may implement exactly the
revised design's normative interface spec, as bound by the rulings in
§5 below. No Critical security defect remains. No gate is weakened.
The limitations in §6 do not block any part of implementation; each
states whether it blocks or rides, and what closes it. Live stays
DISABLED. This re-review enables nothing.**

- Document re-reviewed:
  `docs/handoffs/2026-10-28-az03-native/continuation/round29-item1-activation-design.md`
  (revised in place, 2026-11-02 revision note, DESIGN ONLY, no code).
- Baseline review:
  `continuation/round29-item1-design-review.md` (verdict FAIL on C-1
  and C-2 plus I-1–I-9, M-1–M-5; its §7 is the redesign task list).
- Work order:
  `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND29.md`.
- Base tree reviewed: `~/workspace/az03/f6c64e1/` (remote head
  `f6c64e1`, branch `feature/az03-native-mql5`, repo
  `nad1011/indicators`). Older trees were not touched. No source,
  test, registry, or runner file was modified by this re-review. No
  key, evidence, or activation artifact was created.
- Linux limitation (stated, not a finding): this machine has no
  MT5/MetaEditor/PowerShell/Wine/runner/private state. Nothing here
  is native compile or runtime proof, and nothing here claims any.
  Windows/MT5 verification of any Item 2 closure remains outstanding
  (O14).
- Reviewer position: independent; this re-review did not write the
  redesign. Every file/line claim below was checked against the tree,
  not taken from the redesign's citations or its self-check.

## 1. Why ACCEPT WITH LIMITATIONS, in one paragraph

All nine §7 redesign items are present, normatively stated, and
consistent with the tree code they cite (see §2). Both Critical
defects are closed by construction, not by assertion: the corrected
selector makes legacy selection structurally impossible while a
checkpoint exists (§3, C-1 re-test), and revocation/trust-loss now
latches with slot clearance so no trust-file restoration silently
re-enables Live (§3, C-2 re-test). The explicit redesign choices all
fall inside review-allowed options and are specified tightly enough
(§4). One Important wording defect remains (N-1, §4): the C3/C7
phrase "revalidates … latch" can be read two ways against the
E7(a)/§10 fresh-install clearing path. It is fail-closed in both
readings, and the design's own E7(a) rule plus its §10 test pin the
intended reading — so §5 rules it authoritatively rather than
leaving it underspecified, and Item 2 must implement the ruled
reading and prove it with the §10 latch tests. That ruling, plus the
Minor findings N-2–N-5 and the standing outstanding gates
(O1–O15, O14 Windows proof), are why the verdict is ACCEPT WITH
LIMITATIONS rather than clean ACCEPT. No finding below is a
Critical defect, a weakened gate, or an underspecified
security-relevant interface point left open: every such point is
either closed in the design or closed by a §5 ruling.

## 2. Per-item verification: R-1–R-9 (all DONE)

### R-1 (C-1: clock selector) — DONE

- Revised design §3.6 states the corrected selector verbatim:
  operating-branch iff `AZServiceHasOperating(m_service) OR
  m_operating_present`, else legacy, with the explicit note that
  "a v1 snapshot CANNOT deselect operating once a checkpoint
  exists; the checkpoint alone holds the branch."
- All four conformance sites are named and the helper is required at
  each: `EffectiveLive` (replacing the legacy-only call at
  Controller.mqh:191), `RefreshReadiness`'s live-clock computation
  (Controller.mqh:203), `Reconcile`'s read-only check
  (Controller.mqh:262), and `Drive`'s clock status
  (Controller.mqh:375–377, whose current selector is correctly
  described as the UNCORRECTED one), including conforming Drive's
  Status clock-id expression to the same selector
  (operating-selected → `m_service.lease.id`, else
  `m_service.clock_proof_id`).
- Tree checks: `AZServiceHasOperating` is true iff
  `service_instance` non-empty OR `lease.id` non-empty
  (ServiceInputs.mqh:56–57); `m_operating_present` is declared at
  Controller.mqh:26 and set at :423 (Init trailer), :763 (Apply
  commit), and :1054 (Timer adoption); `LoadOperating` falls back
  to the v1 load only on wrapper-header mismatch
  (ServiceInputs.mqh:179–199); Drive today uses the uncorrected
  selector (Controller.mqh:375–377). All match the design's
  citations.
- Normative tests R7a–d are requirements, not suggestions:
  (a) v1-snapshot-with-checkpoint must refuse with
  `operating_service_source`; (b) restart case must fail on the
  `m_operating_present` conjunct until Timer adoption;
  (c) pure-legacy case still authorizes via legacy;
  (d) pure-operating case authorizes without any legacy check and
  a legacy failure does not veto it. §10 repeats R7a–b as Item 2
  test obligations.

### R-2 (C-2: revocation/trust-loss latch) — DONE (with ruling RUL-L1, §5)

- Revised design §3.2 T4 + §3.4 E4/E7 state the latch normatively:
  the first Drive observing, while a production slot is installed,
  a key revocation, capability revocation, verifier-hash change,
  trust-file absence, trust-file malformation, or a failed trust
  re-read MUST (a) flip to Observe with the specific reason,
  (b) CLEAR the in-memory production slot in the same Drive, and
  (c) set a process-lifetime latched flag blocking `EffectiveLive`
  for the rest of the process.
- Restore semantics are distinguished normatively: "trust file
  restored BEFORE any activation" is harmless (no slot, nothing
  latched); "trust file restored AFTER a flip while a slot was
  installed" MUST NOT restore Live. The FAIL-reviewed sentence
  ("the operator recovers by restoring the trust file") is
  explicitly DELETED as the C-2 hole.
- Read-error decision is made, not left open: a single failed
  re-read latches exactly like a successful re-read showing
  revocation, distinguished ONLY in the health reason recorded,
  NEVER in outcome; "a later 'good' trust file" may not silently
  re-enable a latched slot; recovery is ONLY by fresh install,
  never by restoring the file alone, never by EA retry with old
  trust.
- Latch clearing is pinned to exactly two paths (E7): (a) a fresh
  P3 + C1–C3 install that fully validates, replacing latched state
  with a new confirmed slot; (b) process restart, which clears slot
  and latch together leaving Observe. The latch is NEVER cleared by
  trust-file restoration, by a Drive re-read, by Revoke, or by time.
  Explicit Revoke (E5) does NOT set the latch, and Revoke-while-
  latched therefore leaves the latch in place (E7's "never cleared
  by Revoke") — consistent, not a bypass, since a fresh install is
  still required.
- Tests are normative (§10, E7): revoke → restore-old-file → still
  Observe; hash-change → restore → still Observe;
  absent/malformed → restore → still Observe;
  only-fresh-install-re-enables.
- Residual wording defect: see N-1 (§4). It does not reduce this
  item below DONE because the §7-required semantics (latch, slot
  clearance, restore-never, read-error decision, tests) are all
  present and normative; N-1 concerns one phrase in C3/C7, which
  §5 rules authoritatively.

### R-3 (I-1: trust-anchor authentication at Confirm, option (a)) — DONE

- Option (a) is chosen explicitly; option (b) (Panel-typed hash)
  is NOT adopted and would require its own design amendment +
  re-review. That choice is inside the review-allowed options.
- Specified tightly: the preview MUST display the FULL 64-hex
  verifier hash (C3 preview fields; C7 preview builder: "MUST NOT
  display a truncated verifier hash anywhere"); the operator MUST
  compare it character-for-character against the independently
  obtained C5 record BEFORE Confirm — a prefix comparison is NOT
  sufficient, and "a plausible-looking hash the operator did not
  compare authenticates nothing"; the Confirm press IS the
  comparison attestation; the journal event (C5) records the
  compared full hash plus `trust_comparison_attested=true`.
- §4.2(f) is restated honestly: "Confirm WITHOUT the full-hash
  comparison is anti-automation only, NOT anti-forgery — it
  prevents silent activation by file-drop alone … but it detects a
  forgery ONLY if the operator actually performs the
  character-for-character comparison … Confirm alone MUST NEVER be
  claimed as a forgery mitigation."
- Limit honestly stated (not a defect against the chosen option):
  option (a) normatively requires the comparison but cannot
  code-enforce it — the EA holds no independent copy of the C5
  record to compare against, so an operator who confirms without
  comparing still journals `attested=true`. That is exactly the
  residual the original review's option (a) acceptance
  contemplated, and O15 blocks any claim that the trust anchor was
  authenticated without the comparison. The underlying forgery
  residual (e) is unchanged and still requires review ruling per
  §4.2(g); see J1 in §5.

### R-4 (I-2: complete Panel wiring) — DONE (with Minor note N-2, §4)

- Action strings pinned: `activation` (install) and
  `activation_revoke` (explicit Revoke); both MUST be added to the
  Panel `Stage` allowlist (Panel.mqh:67–94 region; the design's
  "70–74" range for the allowlist is approximate — see N-5) and to
  the `Apply` dispatch. No other activation action string may be
  invented. Verified: no activation action exists in the tree today
  (Panel.mqh Stage allowlist has no activation entry; Controller
  `Apply` at :538+ has no activation branch).
- Carrier pinned (hybrid, coherent): Panel half = NEW
  `AZControlRequest` field `activation_id` (string, lookup key
  only — the capability payload never travels in the Panel request
  struct); Controller half = Controller-side staged slot holding
  the full validated capability + trust snapshot + compared full
  verifier hash. Consistency rules are normative: Stage writes
  BOTH halves in one step (either write failing drops both);
  Confirm/`Apply` looks up the Controller slot BY the Panel
  request's `activation_id`, and a mismatch (no slot, or slot id
  != request `activation_id`) refuses with the EXISTING code
  `control_unconfirmed_or_expired` (the `Apply` generic guard's
  code, Controller.mqh:545–547) and drops both halves; Cancel
  clears BOTH halves; restart clears BOTH halves (both are
  process memory, never persisted); 60 s expiry or failed Confirm
  revalidation drops BOTH halves. At no point may a half-stage be
  Confirmable.
- Preview builder pinned (C7): built at Stage time from the staged
  slot (never from the file, so preview cannot diverge from what
  Confirm revalidates), with all C3 fields including the FULL
  64-hex verifier hash, revoked counts, 7-day window result, and
  the instruction line "COMPARE the full verifier hash
  character-for-character against the independently obtained C5
  record before Confirm; Confirm attests to that comparison."
- `Apply` branch pinned (C7): placed AFTER the generic guard
  (Controller.mqh:545–547, which already enforces
  `expires_server == confirmed_server + 60`, server within
  `[confirmed_server, expires_server]`, `m_owner.Held()`,
  `request.confirmed`, binding match); it revalidates the staged
  slot against live state, installs into the C4 production slot,
  journals the C5 event, performs the C6 consume rename, and
  clears both staging halves. `Confirm` (Controller.mqh:845:
  `m_panel.Confirm(...) && Apply(request,error)`) routes through
  this branch unchanged in shape; no new Confirm entry point.
- Revoke dispatch pinned (C7/E5): `activation_revoke` is stageable
  and confirmable WITHOUT any staged capability pending; Stage
  accepts it with `binding` only; its preview names the currently
  active activation `id` (or "none active"); Confirm → `Apply`
  branch clears the C4 slot immediately (same Drive), drops any
  staged capability (both halves), journals a revoke event, and
  does NOT set the latch. If no activation is active, Revoke is a
  journaled no-op success, never an error blocking other actions.
- Loader trigger pinned (C1/C7): operator Panel Review action for
  activation is the ONLY trigger. No EA polling, no Timer
  auto-load, no file-watch trigger; a file sitting in the owner
  directory stages nothing until the operator Reviews it, and
  staging grants nothing until Confirm. The loader reads ONLY the
  exact basename `activation-capability.txt` from the owner
  directory under `FILE_COMMON`; `stg.tmp` and
  `activation-capability.consumed*` are ignored.

### R-5 (I-3: observation-source binding procedure) — DONE

- Specified in §3.3 C8, who/when/marker/failure, none left to
  Item 2: the Controller instantiates the native `SymbolInfoTick`
  provider (member holding `CAZNativeClockObservationSource`);
  timing is `ConfigureRuntime`, AFTER configuration confirmation
  and binding match — NOT `Init` (which only sets
  `m_build`/`m_reference`, Controller.mqh:414, before the
  confirmed configuration exists). Steps in order: (1)
  `provider.Configure(envelope binding)`; (2) marker via
  `AZReadClockProcessMarker(owner directory, marker, error)`
  (ServiceInputs.mqh:66–75, reads `clock-process.bin` — verified);
  (3) `provider.SetMarker(marker)`; (4)
  `m_clock_runtime.ConfigureObservationSource(provider, error)`
  (OperatingClock.mqh:441–443 setter + `ObservationSourceBound()`
  — verified).
- Failure semantics DECIDED: a binding failure at
  `ConfigureRuntime` is NOT fatal to EA startup (EA continues in
  Observe), BUT the Controller MUST re-attempt steps (2)–(4) on
  each subsequent Drive while unbound and no production slot is
  installed, and production install (C2) MUST refuse with
  `operating_source_unbound` until `ObservationSourceBound()` is
  true. Deferred, not waived: no install path, fallback, or grace
  mode proceeds without a bound source, and a harness-only
  `SetBoundQuote` quote MUST NEVER satisfy the check
  (ClockProducer.mqh header — verified: "SetBoundQuote remains
  harness-compatibility only and can never satisfy per-request
  production proof").
- Soundness check (deferred binding, no unbound-install window):
  the production slot has exactly one creation path (C1–C3
  install), and C2 refuses that path while unbound, so no slot can
  exist while unbound; the C8 re-attempt condition "while unbound
  and no slot installed" is therefore redundant but harmless, not
  a gap. Checked-and-clear: the §3.5 production predicate does
  not list a separate source-bound conjunct, which is coherent
  because binding is an install gate (C2) plus
  `ClockAuthorized` freshness (source quote match inside
  `Now()` when bound), and the provider pointer persists for the
  process; post-install marker invalidation is handled by
  `Now()`'s marker check, not by unbinding.

### R-6 (I-4: atomic publication for both files) — DONE (with Minor note N-3, §4)

- Both files use the same procedure (§3.1 P3, §3.2 T2): write
  complete bytes to the fixed short staging basename `stg.tmp`
  in the SAME directory, flush/close, then rename into the final
  basename, replacing any previous file of that name. The staging
  basename is fixed, never derived from capability content. A
  direct copy or direct write into the final basename is
  FORBIDDEN, because an EA loader reading mid-copy would see a
  torn file.
- Tree pattern verified: `AZPublishStagingPath` /
  `AZPublishCommittedFile` (ServiceInputs.mqh:87–98 region; the
  committed-file body continues past :98 — see N-5) implement
  fixed short staging basename in the same directory, then rename
  into place.
- Loader behaviour pinned: the loader reads ONLY the exact
  basenames (`activation-capability.txt`, `activation-trust.txt`)
  and MUST ignore any `stg.tmp` it ever observes; a staging file
  is never an activation input, even if a rename is in flight.
  Torn reads therefore cannot authorize: a torn final-basename
  read is impossible under rename publication, and a torn staging
  read is ignored by construction.

### R-7 (I-5: id/evidence_id constraints) — DONE

- Producer rule (P3): `id` and `evidence_id` MUST each match
  `[A-Za-z0-9_-]+` with length 1–128, and MUST NOT reuse an `id`
  or `evidence_id` from any previous producer run (uniqueness per
  run; the operator's P5 run receipt records both values so reuse
  is detectable).
- Loader rule (C2): the loader MUST reject any capability whose
  `id` or `evidence_id` violates the alphabet/length rule with
  `activation_capability_malformed`, BEFORE staging and BEFORE
  any C6 rename. The C6 rename target
  `activation-capability.consumed-<id>.txt` therefore uses a
  loader-validated id, so no separator, path escape, or
  drive-letter injection is possible in the target name.
- Tree check: the existing reader validates `id`/`evidence_id`
  for non-emptiness only (Activation.mqh: missing-field check;
  Python mirror activation.py:49–50, 76+ likewise), with no
  charset, length, or uniqueness rule — so the new check is
  additive and correctly placed, not a restatement of existing
  behaviour.
- Residual noted (bounded, not a gap): the loader cannot detect
  reuse of a never-revoked id against unknown past runs; reuse
  detection is procedural (P5 receipt). The consequence of an
  undetected reuse is bounded: E4 revocation by id would revoke
  the reused activation (fail-closed), and the C6 consumed-name
  could overwrite a prior consumed file (best-effort rename;
  authority is the in-memory slot, never the file). Rejection
  (not sanitization) is correct: sanitization could map distinct
  ids together; rejection matches the original review's
  "cleanest" option and is complete for both fields and both
  bounds.

### R-8 (I-6, I-7, I-8, I-9, M-1–M-5) — DONE

- I-6 code-enforced window: §3.4 E6 + C2 enforce at install
  `expires_server - now_server ≤ 7×86400` with `now_server` the
  account server epoch at install, else refuse with
  `activation_validity_window` (new code, §3.8). Policy-only is
  rejected per ruling J6; a longer window requires explicit
  justification in a design amendment + re-review, never silently.
  The window is an INSTALL gate only; after install the
  per-evaluation `server_epoch < expires_server` check (E1) is
  the ongoing bound. No extra life is granted by the window rule.
- I-7 RefreshReadiness mapping: §3.5 pins the SAME-field mapping
  by selected branch — operating-selected →
  `live_clock_id = m_service.lease.id` and
  `live_clock_expires_server = m_service.lease.expires_server`;
  legacy-selected → the existing `m_service.clock_proof_id` /
  `m_service.clock_expires_server`. Field names verified in the
  tree (Types.mqh:533–541 `AZClockLease` with `id`,
  `expires_server`; :559–573 `AZServiceSnapshot.lease`). The
  server-epoch choice is correct for `live_clock_expires_server`
  (the lease also carries `expires_utc`; the design picks the
  server field, matching the legacy field's semantics). When
  `ClockAuthorized` fails, the fields are left empty/zero as
  today (set only on success) and the health reason names the
  failing clock code; operating evidence is never reported
  through legacy fields while the operating branch is selected.
  Unambiguous for the monitor (§3.7 step 8: clock lease id +
  status from these fields).
- I-7 pure-state conjuncts: the FAIL-reviewed "Bootstrap account
  checks pass" / "ConfigureRuntime checks pass" conjuncts are
  DELETED as written and REPLACED by pure observable-state checks
  only (`m_runtime_ready`, `m_account.connected`,
  `!m_waiting_account`, envelope binding == confirmed
  configuration binding, account currency USD when known, margin
  mode retail hedging when identity known), with an explicit
  NEVER-call-from-`EffectiveLive` ban (a side-effectful predicate
  evaluated from RefreshReadiness, Step eligibility at
  Controller.mqh:337, and Drive status would be a design error).
  The overlap with existing conjuncts is stated, not hidden, and
  no new state is introduced. Tree check: Bootstrap
  (Controller.mqh:50–60) checks exactly the currency/margin/
  identity conditions cited, as a procedure — confirming the
  original review's diagnosis and the redesign's replacement.
- I-8 trust-file pinning (§3.2 T2/T4): first line exactly
  `az03-activation-trust-v1`; then exactly one
  `verifier_source_sha256=<lowercase hex64>` line; then zero or
  more revoked lines of the two kinds; no other fields; no blank
  line other than the final line terminator. Ordering refuses:
  a revoked line BEFORE the verifier line, a second verifier line,
  or any non-revoked line after the verifier line refuses as
  `activation_trust_malformed` (out-of-order lines are never
  silently accepted). Duplicate revoked ids are harmless under
  SET semantics (union, duplicates ignored, never an error).
  CRLF: the trust loader MUST strip a single trailing CR from
  each line, exactly as the capability reader does
  (Activation.mqh: first-line CR strip and per-line CR strip
  before the `i==n-1` trailing-line rule — verified). The trust
  file carries NO binding, NO expiry, and NO version beyond its
  first line, stated explicitly: a trust file is never
  account-scoped by itself; the capability binding check is the
  binding authority. Re-read point pinned: ONCE PER DRIVE, before
  the first `EffectiveLive` evaluation of that Drive (not at
  every evaluation within the Drive); revocation latency is
  therefore ONE DRIVE, consistent with E2's expiry-latency
  honesty. Failure codes pinned (T3): absent/unreadable at
  install → `activation_trust_missing`; malformed (wrong first
  line, missing/duplicate verifier line, unknown field, non-hex64
  verifier, empty revoked id) → `activation_trust_malformed`;
  capability verifier differing from trust →
  `activation_verifier_mismatch`; revoked key →
  `activation_review_key_revoked`; revoked capability id →
  `activation_capability_revoked`.
- I-9 scope: §3.6 R2 is PINNED to `ClockAuthorized` ONLY, with
  "NEVER a substitute" meaning NEVER inside `ClockAuthorized`,
  nowhere else. `MappedNow` (Controller.mqh:77–89, operating view
  only when `AZServiceHasOperating && m_operating_present`,
  otherwise the historical map including the pre-adoption
  bootstrap case — verified) is UNCHANGED, and no implementer may
  "fix" it on the basis of R2's wording. Entry eligibility still
  requires `EffectiveLive` (Controller.mqh:337), which under the
  corrected selector fails in the pre-adoption case — so the
  `MappedNow` fallback is not a Live gate.
- M-1 citations: re-verified against the tree in this re-review
  (see §7). Substantively exact; two approximate ranges remain
  and are Minor only (N-5).
- M-2 fixed: §3.4 E3 now states the verifiable claim only —
  broker-side SL/TP already sent remain in force; no new Live
  management runs after the flip — plus the operator-duty sentence
  (after a flip, open positions are unmanaged except by
  broker-side protection until the operator re-activates or
  manages them manually; the monitor's pre-expiry alert in §3.7
  step 8 is the mitigation; unmonitored operation after a flip is
  outside the design). The FAIL-reviewed comment-sourced Observe
  TP-correction claim is gone.
- M-3 fixed: P3 now reads "no blank line other than the final
  line terminator", matching the reader's tolerance of exactly
  one trailing empty line (Activation.mqh: `if(i==n-1) continue`
  for an empty last line — verified).
- M-4 fixed: C5 states plainly that the FULL
  `verifier_source_sha256` is journaled (a tree hash, not a
  secret), while build/reference hashes are journaled as first-16
  prefixes because the full hashes are already in
  configuration/state. One reading, no ambiguity.
- M-5 fixed: §5 latch note now states the activation revocation
  latch (T4/E7) is a SEPARATE, activation-scoped latch, not a
  change to Q1–Q3/L6–L7, and "no later item may claim this design
  pre-approved any change to those semantics." The vague
  "except" clause is deleted.
- O-row added: O15 (trust-file provisioning + Confirm-time hash
  comparison attestation at activation time, owned by the
  operator, compared against the O5 record; without the
  comparison, Confirm is anti-automation only per §4.2(f)).
  O1–O15 are complete (see §6).
- J7 amendments applied: `activation_mode_mismatch` NARROWED to
  the production-loader-in-Tester half only (the vacuous
  "Tester install used in production evaluation" half is DELETED,
  correctly, because `InstallActivationEvidence` already refuses
  outside Tester with `release_producer_unavailable`,
  Controller.mqh:462–466 — verified); `activation_not_confirmed`
  labeled HEALTH REASON ONLY in C3 and in the §3.8 table (never
  raised as a refusal code); the §3.8 closure rule stands ("No
  other new refusal code may be introduced by Item 2 without
  returning to design review"). The new-code set is exactly the
  ratified set: `activation_mode_mismatch`,
  `activation_trust_malformed`, `activation_capability_revoked`,
  `activation_not_confirmed` (health only),
  `activation_already_active`, `operating_source_unbound`,
  `activation_validity_window`. The one additional code used for
  the activation_id mismatch, `control_unconfirmed_or_expired`,
  is an EXISTING `Apply`-guard code (Controller.mqh:545–547),
  not a new code — a correct reuse, not an invention.
- J8 lifetime: 60 s, server epoch, written into C3 with the
  existing citations (Panel.mqh:75 `expires_server = server +
  60`; :92–94 Confirm window; Controller.mqh:545–547 `Apply`
  guard — all verified within a line).

### R-9 (re-review gate) — DONE

- This revision returns to independent design/security review
  (this document). The revision note accurately states it
  supersedes the FAIL-reviewed version, is a design-document
  revision ONLY (no source/test/registry/runner change, no
  key/reviewer/signature/ceremony/evidence created or pinned,
  Live stays DISABLED), and MUST NOT proceed to Item 2 until it
  passes independent re-review. Nothing in it is implemented.
- §5 verified-correct ground and J3/J4/J5 rulings are carried
  forward unchanged (revision note + §8 state this explicitly,
  and every change to a previously stated rule — selector,
  revocation, window, latch note — is stated explicitly in both
  the revision note and the section it amends). No redesign change
  in this revision justifies departing from the carried ground.

## 3. First-principles re-tests of the two Critical defects

### C-1 re-test: the downgrade scenario under the revised selector

Constructed cases, evaluated against the revised §3.6 rule and the
tree code it cites:

1. **V1 snapshot + checkpoint present (the original hole).**
   Checkpoint adopted (`m_operating_present=true`); service then
   publishes a v1 snapshot (lease lapsed, v1-mode restart, or
   `LoadOperating` header-mismatch fallback), so
   `AZServiceHasOperating(m_service)` is false — but the selector
   is `false OR true = true`, so `ClockAuthorized` enters the
   operating branch. The operating `AZServiceClock`
   (OperatingClock.mqh:2591–2630) checks source id/version first
   and refuses with `operating_service_source` (verified at
   :2596–2600: lease-v1 id/version required) because the v1 frame
   carries `az03-clock-v1`, not `az03-clock-lease-v1`. The legacy
   `AZServiceClock` is NOT consulted, NOT OR-ed, NOT a tiebreak.
   `EffectiveLive` is false even if the v1 frame carries a fresh,
   otherwise-valid legacy clock. **Hole closed.**
2. **Restart case.** After an EA restart, `m_operating_present`
   is false (operating-home recovery stays refused, J5; Init sets
   it false at Controller.mqh:420 and only a journal trailer
   re-sets it at :423) while a still-v2 service frame is present:
   selector is `true OR false = true` → operating branch → fails
   on the `m_operating_present` conjunct until Timer adoption
   commits a checkpoint (Controller.mqh:1054). `EffectiveLive`
   is false throughout; no legacy fallback authorizes in the
   interim. **Fail-closed, as specified.**
3. **Pure-legacy case.** No frame, no checkpoint: selector false →
   legacy branch, legacy check alone (ServiceInputs.mqh:139–157:
   600 s TTL, `az03-clock-v1`, exact map bytes). The corrected
   selector does not break the legacy-only path.
4. **Pure-operating case.** Frame + checkpoint + valid lease:
   operating branch authorizes without any legacy check, and a
   legacy failure alongside it does not veto it (R1).
5. **Conformance sweep.** The four call sites are the complete
   set the original review required (Drive, `EffectiveLive`,
   `RefreshReadiness`, `Reconcile`). No remaining
   legacy-selection path exists when `m_operating_present` is
   true: the OR makes legacy selection structurally impossible in
   every branch, whatever `m_service` contains. The design's own
   self-check states this, and this re-review confirms it from
   the predicate text, not from the self-check. The one
   mode-selection site NOT conformed, `MappedNow`, is explicitly
   out of scope (R2 scoping, §2 R-8) and is not a Live gate.
   **No C-1 residue found.**

### C-2 re-test: the restore scenarios under the revised latch

Constructed cases, evaluated against T4/E7 and the §3.5 predicate
(`NOT production_revocation_latched` conjunct):

1. **Install → revoke → restore old trust file.** Install +
   Panel Confirm → operator revokes the key (or capability, or
   rotates the trust record under C8) in `activation-trust.txt` →
   next Drive's re-read observes the flip → slot CLEARED + latch
   SET in the same Drive → mode Observe with the flip reason →
   operator (or a privileged owner-home writer, or a backup
   restore) restores the byte-identical pre-revocation trust file
   → next Drive re-reads a "good" file but the slot is gone and
   the latch blocks `EffectiveLive` → still Observe, latched
   reason retained. **No silent re-enablement.**
2. **Install → trust loss → restore.** Trust file absent or
   malformed mid-session → same latch on the first Drive
   observing it → restoration leaves Observe latched. **Closed.**
3. **Failed re-read → good file.** A single failed re-read while
   a slot is installed latches exactly like a revocation; the
   health reason differs (`activation_trust_missing` /
   `activation_trust_malformed` vs the revocation code) but the
   outcome does not: a later good file does not clear the latch.
   **Closed; transient-error recovery is fresh install only.**
4. **Restart after a latch.** Restart clears slot AND latch
   together → Observe. A leftover consumed file is never re-read
   (C1 reads only the exact basename); a leftover un-consumed
   capability file sitting in the owner directory stages nothing
   until the operator Reviews it and Confirms it (C1 trigger
   rule). Restart is therefore never a silent re-enablement path,
   and still requires a fresh P3 + C1–C3 install. **Closed.**
5. **Pre-activation restore (control case).** Trust file restored
   before any activation: no slot exists, nothing is latched, a
   later install proceeds normally. Correctly distinguished from
   case 1–3, as §7 required.
6. **Explicit Revoke (control case).** Panel Revoke clears the
   slot immediately, does NOT set the latch, and a later fresh
   install is a new authorization, not a latch bypass. Correctly
   distinguished from unilateral trust flips.
7. **Expiry (control case).** Expiry flips to Observe without
   latching (E2); the slot remains installed, so C2's
   `activation_already_active` rule forces an explicit Revoke
   before a fresh install — no renewal-by-file-replacement while
   active. Consistent with E1; no latch interaction, no bypass.
   **No C-2 residue found.**

## 4. New findings from the redesign

### Important

- **N-1. Latch revalidation wording (C3/C7) vs the E7(a)/§10
  clearing path — two readings, resolved by ruling RUL-L1 (§5).**
  C3 and the C7 `Apply` branch list "latch" among the items
  Confirm "revalidates … against live state," with "any change
  since staging refuses and drops the staged capability." Read
  literally as "refuse if latched at Confirm," that would make
  the E7(a) clearing path dead: a fresh install staged while
  latched could never Confirm, and the §10 test
  ("only-fresh-install-re-enables (fresh P3 + C1–C3 after a latch
  returns Live when all other conjuncts hold)") would fail.
  Read as "refuse if the latch state CHANGED since staging"
  (latched after staging → refuse; latched before staging, i.e.
  the fresh-install clearing case → proceed and clear on
  install), it is fully consistent with E7(a) and §10. Both
  readings are fail-closed — neither silently re-enables Live —
  so this is NOT a Critical defect and NOT a weakened gate; it
  is a conformance ambiguity on a security mechanism, which is
  why it is Important and why §5 rules it instead of leaving it
  to Item 2's choice. Item 2 MUST implement the ruled reading
  and MUST prove it with the §10 latch-clear test on Windows.
  Evidence: design §3.3 C3 ("revalidates … latch … any change
  since staging refuses"), §3.3 C7 `Apply` branch (same list),
  §3.4 E7 ("cleared ONLY by (a) a fresh P3 + C1–C3 install that
  fully validates … or (b) process restart"), §10
  ("only-fresh-install-re-enables").

### Minor

- **N-2. Panel Review routing detail (button/ChartEvent branch)
  is not named.** The design pins the trigger's security property
  (operator Panel Review action only; no polling, no Timer
  auto-load, no file-watch; loader reads only the owner-directory
  exact basename) but does not name the in-terminal invocation
  route (new ChartEvent button branch vs another Panel entry).
  This is NOT an R-4 gap: §7 required the trigger specified as
  polling vs operator action, and that binary is specified. But
  Item 2 must not fill the route by reusing `ReviewFile`
  (Panel.mqh:164–180): that route reads `inputs/<leaf>` under an
  `az03-control-v1` wrapper, not the owner-directory
  `activation-capability.txt`, and its payload switch has no
  activation case — so routing activation through it would
  contradict C1. Item 2 MUST add a distinct in-terminal
  invocation route to the C1 loader preserving C1 exactly, and
  Windows review must confirm the chosen route. Does not block
  implementation; rides as a documented caveat (§6).
- **N-3. Shared `stg.tmp` staging basename across independent
  writers.** Capability publication (P3), trust publication (T2),
  and the EA's own committed publications
  (`AZPublishCommittedFile`, e.g. `clock-process.bin` /
  `clock-challenge.bin` in the owner home) all stage through the
  same fixed `stg.tmp` in the same directory. The tree's own
  comment justifies this with "one writer at a time owns the
  home." If two publications ever overlap, one staging file can
  clobber the other's; the outcome is fail-closed (a swapped
  file fails its first-line/format/field checks and refuses —
  it cannot authorize, since the formats differ and all
  validations run), never a silent authorization. The §3.7
  procedure is sequential (producer run, then trust
  provisioning), which is the serialization this relies on.
  Caveat (§6): publications MUST be serialized, and a clobbered
  publication MUST be re-published through `stg.tmp` + rename,
  never written directly into the final basename (P3/T2 forbid
  direct writes). Does not block implementation.
- **N-4. Trust-loader whitespace beyond the CR strip is
  unspecified.** T2 pins the single-trailing-CR strip (mirroring
  the capability reader) but does not say whether other
  whitespace is trimmed. Item 2 MUST mirror the capability
  reader exactly: no trimming beyond the single trailing CR;
  any other whitespace is part of the value and therefore fails
  the hex64 check (verifier) or the empty/non-empty checks
  (revoked ids) as applicable. Fail-closed under either reading
  for the verifier hash; the ruling removes the only
  implementer choice. Does not block implementation.
- **N-5. Two citation ranges are approximate (substance
  unaffected).** The C7 citation "Panel.mqh:70–74 lists the
  supported actions" points at the Stage allowlist region
  (Stage itself at :67, allowlist condition spanning :68–73);
  the §3.1 citation "ServiceInputs.mqh:87–98" covers
  `AZPublishStagingPath` (:87+) and only the head of
  `AZPublishCommittedFile` (:98+). Same class as the original
  M-1 (citation drift, not substance). All other citations
  re-checked in this review are exact (see §7). Does not block
  implementation; Item 2 should cite the function names, not
  just these ranges.

No other new defect was found. In particular, checked and clear:
no new guard value change (600/300/3000/2000, lease span 600 s,
renewal 300 s, agreement 2000 ms, offsets 7200/10800 only);
no scope change to SL/TP/BE (TP 2.25R, structural SL,
sweep/rejection BE, regional locks), risk (1000 USD/trade = 1%
of 100000 USD, costs separate), exposure/margin or daily/
total-loss protections (0.03 / 90000 / 200), operating-home
recovery (refused fail-closed), latch Q1–Q3/L6–L7 or
768/stored-head/48 h budget, migration (`committed_native`
untouched, Observe-only), or Telegram (OFF, separately
authorized); no new refusal code beyond the §3.8 ratified set
(see §2 R-8); no new telemetry field beyond the same-field
remapping and the latch flag/reason state the latch design
itself defines; no key, reviewer, signature, certificate, or
trust pin invented or quoted (production pin remains EMPTY at
`src/az03_native/observe.py:150–155`); no native Ed25519
implementation added (J1 constraint kept).

## 5. Rulings (binding on Item 2)

### Rulings on the redesign's explicit choices

- **Option (a) full-hash comparison — ACCEPTED as specified.**
  Display (full 64-hex, never truncated), comparison
  (character-for-character against the independently obtained C5
  record, before Confirm), attestation (Confirm press = the
  attestation; journal records the compared full hash +
  `trust_comparison_attested=true`), and honest restatement
  (§4.2(f), O15) together satisfy the original review's option
  (a) criteria. What happens if the operator confirms without
  comparing: the journal attestation is then unfounded, and the
  activation is anti-automation only, NOT authenticated — the
  design says so, and no claim to the contrary may be made
  (O15). This residual is inherent to option (a) and unchanged
  from the original review's acceptance of it.
- **Single failed re-read latches — ACCEPTED as specified.**
  Safe in the security direction (fail-closed) and stated
  explicitly (T4/E7): transient read errors become a
  denial-of-service recoverable ONLY by fresh install (or
  restart + fresh install), never by restoring the file alone.
  That availability cost is acceptable and disclosed; it is the
  price of making trust-loss indistinguishable from attack, and
  it is bounded because pre-activation absence/malformation
  does NOT latch (no slot installed), so EA startup is not
  poisoned by a missing trust file. Item 2 must not soften this
  to a retry-count or grace window.
- **Hybrid Panel carrier — ACCEPTED as specified.** Coherent
  across Cancel (both halves cleared), restart (both halves are
  process memory, cleared), and mismatch (refusal with existing
  `control_unconfirmed_or_expired`, both halves dropped). No
  half-stage is Confirmable at any point. Revoke remains
  reachable without a staged capability. Subject only to Minor
  note N-2 (invocation route must preserve C1).
- **Deferred binding + Drive re-attempt — ACCEPTED as
  specified.** Sound: there is no window in which an unbound
  install proceeds, because the production slot has exactly one
  creation path and C2 refuses it while unbound; the EA continues
  in Observe while unbound and re-attempts binding on each Drive.
  No fallback, grace mode, or `SetBoundQuote` satisfaction.
- **Same-field lease telemetry mapping — ACCEPTED as
  specified.** Unambiguous for the monitor: the mapping is by
  SELECTED branch (operating → `lease.id` /
  `lease.expires_server`; legacy → `clock_proof_id` /
  `clock_expires_server`), fields are set only on
  `ClockAuthorized` success and left empty/zero on failure, and
  legacy fields are never reported while the operating branch is
  selected. No separate field is introduced, and none may be
  invented by Item 2.
- **Rejection (vs sanitization) for ids — ACCEPTED as
  specified.** Correct and complete: both `id` and
  `evidence_id`, alphabet `[A-Za-z0-9_-]+`, length 1–128, at the
  producer (with per-run uniqueness) and at the loader (reject
  with `activation_capability_malformed` before staging and
  before any rename). Sanitization would risk mapping distinct
  ids together; rejection is the cleanest rule, as the original
  review anticipated.

### Binding ruling on N-1

- **RUL-L1 (latch revalidation meaning).** In C3 and the C7
  `Apply` branch, "revalidates … latch" means: refuse and drop
  both staging halves if and only if the latch state CHANGED
  since staging (i.e. a latch fired after staging). A fresh
  install staged WHILE latched is the E7(a) clearing path: its
  Confirm, on full validation, installs the new confirmed slot
  and CLEARS the latch. A latch firing after staging refuses
  the Confirm even if every other revalidation passes. Item 2
  MUST implement RUL-L1 exactly, MUST store enough staging-time
  state to evaluate it (or equivalently, MUST permit staging
  while latched only as the clearing path and MUST refuse a
  Confirm whose staging predates a latch), and MUST prove it
  with the §10 latch tests on Windows, including the
  fresh-install-after-latch returns-Live test. The restrictive
  reading (refuse any Confirm while latched) is FORBIDDEN: it
  contradicts E7(a) and §10 and would deadlock re-activation
  behind a restart in a way the design does not specify.

### J1–J8 disposition (carried rulings confirmed against the revised text)

- **J1 — trusted local channel: RATIFIED as specified** (the
  FAIL review's condition is met: C-2 fixed by the T4/E7 latch,
  I-1 fixed by the C3 comparison step + §4.2(f) restatement).
  Ratification covers Item 2 implementation of the channel; it
  does NOT authorize Live enablement, which still requires
  O1–O9, O12, and O14. Item 2 MUST NOT implement native Ed25519,
  and MUST NOT proceed on a rejected channel — both constraints
  stand. Residual (e) is unchanged: a privileged owner-home
  writer knowing all live values can still craft a passing file,
  and the EA cannot detect it; review ruling per §4.2(g) remains
  that if (e) is judged unacceptable for Live, a separate
  native-verification or authenticated-channel item is required
  before Live enablement.
- **J2 — trust-file format/provisioning: RATIFIED** (format as
  pinned in T2 + comparison step in C3 + attestation in C5 +
  O15). T1 (expected hash never from the capability file)
  remains NON-NEGOTIABLE.
- **J3 — process-lifetime / no persistence / no auto-renewal:
  RATIFIED unchanged**, including the latch flag as
  process-lifetime memory alongside the slot (T4/E7). Usability
  cost (re-activation after every EA restart) is honestly stated
  and accepted against the fail-closed benefit.
- **J4 — expiry does not force-close: RATIFIED**, with the M-2
  citation correction and the operator-duty sentence as applied
  in E3, and the monitor pre-expiry alert (§3.7 step 8) as the
  mitigation.
- **J5 — operating-home recovery refused fail-closed:
  CONFIRMED, no change.** Item 2 MUST NOT touch recovery.
- **J6 — validity window: CONFIRMED as code-enforced** (7 days,
  `activation_validity_window`, install gate, account server
  epoch). Policy-only remains REJECTED.
- **J7 — refusal codes: CONFIRMED as amended** (narrowed
  `activation_mode_mismatch`; `activation_not_confirmed` as
  HEALTH REASON ONLY; the seven-code new set in §3.8; closure
  rule: no further code inventable by Item 2).
- **J8 — staged lifetime: CONFIRMED at 60 s, server epoch.**

## 6. Limitations and what Item 2 may and may not build on

### Limitations (each states block-vs-ride and closure)

1. **RUL-L1 latch reading (N-1) — does NOT block
   implementation; rides as a binding ruling.** Item 2 MUST
   implement §5 RUL-L1 exactly. Closure: Windows evidence of the
   §10 latch tests passing, including fresh-install-after-latch
   returns Live and latch-after-staging refuses and drops both
   halves (O14).
2. **Panel Review invocation route (N-2) — does NOT block
   implementation; rides as a documented caveat.** Item 2 MUST
   add a distinct in-terminal route to the C1 loader and MUST
   NOT reuse `ReviewFile`'s `inputs/` wrapper path. Closure:
   Windows review confirms the chosen route preserves C1
   (operator-only trigger, exact-basename read, no polling).
3. **Shared `stg.tmp` serialization (N-3) — does NOT block
   implementation; rides as a documented caveat.** Operator
   procedure (§3.7 sequence) and Item 2 MUST serialize
   publications; a clobbered publication is re-published via
   `stg.tmp` + rename, never direct-written. Closure: operator
   procedure note carried into the Item 2 return; no code change
   required unless Item 2 finds an overlapping writer.
4. **Trust-loader whitespace rule (N-4) — does NOT block
   implementation; rides as a binding ruling.** Item 2 MUST
   mirror the capability reader exactly (single trailing CR
   strip only). Closure: Item 2 test evidence for CRLF
   acceptance and whitespace-in-value refusal (O14 test set).
5. **Citation ranges (N-5) — do NOT block implementation; ride
   as a documented caveat.** Item 2 should cite function names
   alongside line numbers. No closure evidence needed beyond the
   Item 2 return citing the corrected ranges.
6. **Outstanding gates — do NOT block Item 2 implementation;
   BLOCK Live enablement and any "accepted" claim.** O1–O8
   ceremony inputs (pin EMPTY today — no valid capability can
   be produced), O9 explicit activation decision, O11 real
   installer/monitor/liveness, O12 acceptance-policy decision
   (Observe evidence outstanding, not waived by steering), and
   O14 Windows/MT5 verification of the Item 2 closure. None is
   completed by this re-review, by steering, or by Item 2
   implementation alone. Closure: the named owners' real inputs
   and Windows evidence, each recorded honestly when (and only
   when) it exists.

### Item 2 MAY build on (exactly, as ruled in §5)

- The mode-disjoint predicate shape (§3.5, as corrected by R-1
  and the pure-state conjunct rule), the process-lifetime
  storage and no-auto-renewal rule (J3), the no-force-close
  expiry rule (J4), the unchanged guard values and
  renewal-before-adoption / Timer-only refresh rules, the
  existing reader's check order and codes (untouched), the
  trust-file format (as pinned by R-3/R-8), the refusal-code
  table (as amended by J6/J7), the Panel wiring (C7, as ruled
  in §5), the observation-source binding procedure (C8), the
  latch semantics (T4/E7, as ruled by RUL-L1), and the scope
  preservations in §5.

### Item 2 MAY NOT build on

- The FAIL-reviewed design as written (superseded). No
  implementation, Panel wiring, loader, trust parser, predicate
  change, or test derived from the defective §3.6 selector or
  the unlatched revocation semantics.
- Any reading of C3/C7 other than RUL-L1; any staging-time
  latch rule other than RUL-L1; any Panel route reusing
  `ReviewFile`'s `inputs/` wrapper path for activation; any
  direct write into a final activation/trust basename; any
  trimming beyond the single trailing CR in the trust loader;
  any new refusal code, new Panel action string, new telemetry
  field, new guard value, or new scope change (see §4) without
  returning to design review.
- Any claim that this re-review, Item 2 implementation, or
  user steering completes, waives, or backfills Observe ≥ 2
  server trading days + rollover + accepted setup, C1–C8,
  freeze/review/certificate, installer/monitor runs, Telegram,
  native proof, Live enablement, or migration commit. Live
  stays DISABLED until all of: this re-review passes (done
  here, with limitations), Item 2 is implemented and
  Windows-verified (O14), O1–O9 exist, and the user makes the
  explicit Live decision (O9) with the O12 acceptance policy
  recorded.

## 7. Honesty and citation verification (preserved)

- No sentence in the revised design implies Live is enabled or
  any old gate is complete: §9 (unchanged in substance) lists
  Observe ≥ 2 days + rollover + setup, C1–C8, freeze/review/
  certificate, installer/monitor runs, Telegram, native proof,
  Live enablement, and migration commit as NOT done, NOT
  claimed, NOT granted. §7 records the steering consequence
  honestly (diagnostic strictness deferred — §7 scratch
  repair/rerun deferred, 30000 ms callback bound unratified and
  not a precondition; trust pin/certificate/build binding NOT
  waived; no Observe evidence created) and leaves O12 open as a
  genuine user + reviewer decision. The §7 scratch diagnostic
  repair/rerun is DEFERRED per steering and was NOT worked here.
- O1–O15 are complete, including the new O15 row for trust-file
  provisioning + comparison attestation. O12 correctly records
  that Observe is not a code conjunct of `EffectiveLive` but
  that "accepted" Live operation without it requires an explicit
  recorded decision.
- The 2026-11-02 revision note accurately describes what
  changed (R-1–R-9 mapped to §7), states it supersedes the
  FAIL-reviewed version, states it is a design revision ONLY
  with no artifacts created and Live DISABLED, and states it
  awaits re-review (pending, NOT passed) at revision time.
  This re-review is that pending re-review; its verdict is in
  the header above.
- Citations spot-verified against the tree in this re-review
  (exact unless noted as N-5): Controller.mqh EffectiveLive
  :188–198, RefreshReadiness :200+, Reconcile :256+, Drive clock
  status :375–377, Init :412–414, InstallActivationEvidence
  :462–466, Apply :538+, generic guard :545–547, Confirm :845,
  Timer adoption :1054, `m_operating_present` declaration :26
  and sets :423/:763/:1054, Bootstrap :50–60, Step eligibility
  :337 (via `EffectiveLive()` in the entry-eligibility
  conjunction); ServiceInputs.mqh `AZServiceHasOperating`
  :56–57, `AZReadClockProcessMarker` :66–75, staging pattern
  :87–98 region, legacy clock :139–157, `LoadOperating`
  :179–199; OperatingClock.mqh lease source/version :14–15 and
  :2596, `AZServiceClock` operating :2591–2630, runtime
  `Now()` :523–568, setter + `ObservationSourceBound()`
  :441–443, policy authorizable :2633–2650; Panel.mqh Stage
  :67+, Confirm :90–94, ReviewFile :164+, ChartEvent :182+;
  Activation.mqh 17-field order and CR/trailing-line handling
  (:101+); Types.mqh `AZClockLease` :533–541,
  `AZServiceSnapshot` :559–573; ClockProducer.mqh provider
  :27–60 with harness-only `SetBoundQuote` header;
  `src/az03_native/observe.py:150–155` (EMPTY production pin)
  and :162 (90-day default).
- §5 verified-correct ground from the original review
  (Tester-gate derivation, dormant-reader derivation with 17
  fields / 23 codes, EMPTY production trust pin, legacy-only
  veto location at Controller.mqh:191/262 vs
  `az03-clock-lease-v1`, guard values 600/300/3000/2000, scope
  preservations) is carried forward unchanged by the redesign
  and was not re-litigated here; this re-review re-verified the
  citations it relies on for R-1–R-9 above rather than assuming
  them.

— End of re-review —
