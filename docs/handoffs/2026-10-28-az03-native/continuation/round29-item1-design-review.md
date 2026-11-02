# ROUND29 Item 1 — Independent DESIGN/SECURITY REVIEW

**Verdict: FAIL — design must NOT proceed to Item 2 implementation.
Redesign + re-review required. The redesign task is §7 below; it is
narrow, not a rejection of the whole approach.**

- Document under review:
  `docs/handoffs/2026-10-28-az03-native/continuation/round29-item1-activation-design.md`
  (DESIGN ONLY, no code).
- Base tree reviewed: `~/workspace/az03/f6c64e1/` (remote head `f6c64e1`,
  branch `feature/az03-native-mql5`). No source, test, registry, or
  runner file was modified by this review. No key, evidence, or
  activation artifact was created.
- Reviewer position: independent; this review did not write the design
  and does not defend it. All file/line evidence below was checked
  against the tree, not taken from the design's citations.
- Linux limitation (stated, not a finding): this machine has no
  MT5/MetaEditor/PowerShell/Wine/runner/private state. Nothing here
  is native compile or runtime proof, and nothing here claims any.
- Live stays DISABLED. This review enables nothing.

## 1. Why FAIL, in one paragraph

The design's core shape is sound (mode-disjoint gate, process-lifetime
storage, no native crypto, no scope creep — see §5 for what verified
correct), but it contains two Critical gate defects that cannot ride
as limitations, because the task for this review forbids exactly that
for Critical security defects and weakened gates:

- **C-1 (§2): the §3.6 clock selector reintroduces the OR-fallback the
  design forbids.** When an operating checkpoint is present but the
  service snapshot has lost its operating fields (v1 fallback), the
  rule as written selects the legacy clock — the historical map the
  design claims can "NEVER" substitute after the operating path has
  begun. Operating lease/coverage/head controls are thereby bypassable
  by a frame downgrade.
- **C-2 (§2): revocation and trust-loss are not latched.** A trust-file
  revocation (or trust loss) flips the mode to Observe only while the
  offending trust file is in place. Restoring the pre-revocation trust
  file silently re-enables Live from the still-installed in-memory
  slot, with no new Panel Confirm — contradicting the design's own
  invariant that "a file alone cannot authorize" and its mitigation
  claim that silent activation by file-drop alone is impossible.

Either defect alone is FAIL. Together they mean the trust file — the
design's entire trust anchor — is both unauthenticated (§2, I-1) and
reversible (C-2), and the clock gate has a downgrade hole (C-1).
Item 2 must not implement this design as written, and must not
improvise fixes for C-1/C-2 during implementation: the fixes change
normative predicate and revocation semantics, so they belong in a
redesign that is itself re-reviewed.

## 2. Critical findings

### C-1. Clock selector downgrades to legacy when a checkpoint exists — contradicts R2/R4, reintroduces fallback

- Design sections: §3.6 rule ("IF `AZServiceHasOperating(m_service)`
  THEN operating … ELSE legacy"), §3.6 R1 (OR-fallback "FORBIDDEN"),
  R2 ("operating-present but checkpoint-absent is a clock failure,
  not a legacy fallback"), R4 ("a v1 service snapshot … with an
  operating checkpoint present fails the operating branch closed").
- Tree evidence:
  - `mt5/Include/AZ03/Controller.mqh:375–377` — Drive already uses
    exactly this selector (operating iff `AZServiceHasOperating`,
    else legacy). The design extends an existing selector, it does
    not correct it.
  - `mt5/Include/AZ03/ServiceInputs.mqh:56–57` —
    `AZServiceHasOperating` is true iff `service_instance` non-empty
    OR `lease.id` non-empty. It says nothing about
    `m_operating_present`.
  - `mt5/Include/AZ03/ServiceInputs.mqh:175–199` — `LoadOperating`
    falls back to the historical v1 load on wrapper-header mismatch
    (`local_input_header`); a v1 snapshot has no operating fields,
    so `AZServiceHasOperating` is false for it.
  - `mt5/Include/AZ03/Services/Loop.mqh:550–558` — when no valid
    operating lease is held, the service publishes the v1 historical
    base unchanged ("a builder failure likewise falls back to v1
    rather than blocking publication").
  - `mt5/Include/AZ03/Controller.mqh:999–1054` — Timer service-load
    scope checks (sequence monotonicity, binding, digest) do not
    require operating fields, so a v1 snapshot with a current
    sequence can replace `m_service` while the EA's committed
    checkpoint (`m_operating`, `m_operating_present=true`, set at
    Controller.mqh:423, 763, 1054) survives in state.
- The hole, step by step: checkpoint adopted → service publishes a
  v1 snapshot (lease lapsed, service restarted in v1 mode, or header
  fallback) → `AZServiceHasOperating(m_service)` is false →
  §3.6 ELSE branch authorizes via the legacy clock
  (`ServiceInputs.mqh:139–157`: confirmed, binding, `az03-clock-v1`,
  600 s TTL, exact map bytes) → Live continues even though the
  operating lease/coverage/head checks (OperatingClock.mqh:2591+)
  were never consulted. The legacy check is strict on its own terms,
  so this is not a trivial forgery — but it is precisely the
  fallback R1 forbids and R4 denies: a stale/failed operating
  authority is rescued by a legacy clock, and operating revocation
  by lease lapse is bypassed while a fresh legacy proof exists.
- Required redesign change (§7, R-1): the selector must be
  operating-branch iff `AZServiceHasOperating(m_service) OR
  m_operating_present`, else legacy. Under that selector a v1
  snapshot with a checkpoint present enters the operating branch
  and fails closed (`operating_service_source`, version mismatch),
  as R4 claims. The redesign must also state the restart case
  explicitly: after an EA restart `m_operating_present` is false
  (operating-home recovery stays refused), so a still-v2 service
  frame enters the operating branch and fails on the
  `m_operating_present` conjunct until Timer adoption — which is
  the correct fail-closed behaviour and must be asserted in tests.
  The existing Drive selector (Controller.mqh:375–377) must be
  conformed to the same corrected selector, not left divergent.

### C-2. Revocation / trust-loss is reversible by restoring the old trust file — silent Live re-enablement without Confirm

- Design sections: §3.2 T4 ("re-reads `activation-trust.txt` on every
  Drive … If the trust file becomes absent/malformed mid-session,
  the mode flips to Observe … the operator recovers by restoring
  the trust file"), §3.4 E4 (key/capability revocation "takes effect
  at the next Drive's trust re-read and flips the mode to Observe"),
  §3.3 C4 (slot cleared on restart only), §3.4 E5 (explicit Revoke
  "clears the in-memory production slot immediately").
- Tree/design evidence: no design clause clears the production slot
  (or latches a revoked/trust-lost state) on an E4/T4 flip. E5's
  immediate clear applies only to the explicit Panel Revoke action.
  The §3.5 production predicate is a pure per-evaluation conjunction
  over the still-installed slot plus the *current* trust file, so
  every E4/T4 conjunct (revoked lists, verifier hash, trust-file
  presence/form) is re-evaluated from scratch each Drive.
- The hole, step by step: activation installed + Panel-confirmed →
  operator revokes the key (or the capability, or rotates the trust
  record under C8) in `activation-trust.txt` → next Drive flips to
  Observe (correct) → a privileged owner-home writer — the exact
  threat actor of the design's own residual (e), §4.2 — or an
  operator restoring a backup restores the pre-revocation trust
  file → next Drive finds all §3.5 conjuncts true again (slot
  intact, hash matches, id/key no longer listed) → Live resumes
  with **no Panel Confirm, no new producer run, no operator action
  at all**. T4's own sentence ("the operator recovers by restoring
  the trust file") sanctions this restoration path, so the hole is
  not an implementation accident; it is specified behaviour.
- Why this is Critical and not merely the accepted residual (e):
  residual (e) still requires the operator to be induced to press
  Confirm on a forged file; the design's mitigation (f) rests on
  "silent activation by file-drop alone is impossible". C-2 breaks
  even that weaker claim for the already-installed case: file
  restoration alone silently re-activates after an explicit
  revocation. A revocation control that can be undone by restoring
  the revoked file, without any new authorization, is not a
  revocation control.
- Required redesign change (§7, R-2): revocation, verifier-hash
  change, and trust-file loss/malformation during an active session
  must LATCH — clear the production slot (or set a persistent-for-
  the-process revoked-latched flag that only a fresh P3 + C1–C3
  install can clear) at the first Drive that observes the flip.
  Distinguish, normatively, "trust file restored before any
  activation" (harmless, no slot exists) from "trust file restored
  after a flip while a slot was installed" (must NOT restore Live).
  The redesign must also decide and state the malformed/absent
  case: transient read-error recovery must not become a revocation
  bypass, e.g. a single failed re-read latches, or a failed re-read
  is distinguished from a successful re-read showing revocation —
  but in neither case may a later "good" trust file silently
  re-enable a latched slot. Tests must cover: revoke → restore old
  file → still Observe, and only fresh install re-enables.

## 3. Important findings

### I-1. The trust file is self-asserting; Panel Confirm as specified does not authenticate it

- Design sections: §3.2 T1–T2, §4.2(f).
- T1 correctly prevents the vacuous check (expected hash must not
  come from the capability file). That part holds and is a real
  improvement over naive wiring.
- But T2 provisions the trust anchor as a second file in the *same*
  owner directory (`m_owner.Directory()`, `FILE_COMMON` —
  Ownership.mqh:139, 146–148) that the capability file lives in,
  written by the same operator filesystem copy, with no
  authentication of its own. A writer who can forge a capability
  (residual (e)) can forge a *matching* trust file with equal ease.
  The only remaining check is Panel Confirm (C3), whose preview
  "MUST display the verifier hash" — but no design clause requires
  the operator to **compare the displayed full 64-hex hash against
  the C5 record obtained via the second channel before pressing
  Confirm**, nor to attest to that comparison, nor for the journal
  event to record it. An operator confirming a plausible-looking
  64-hex string they did not compare detects nothing; Confirm then
  provides anti-automation (no silent file-drop activation), not
  anti-forgery, and §4.2(f) must say so honestly.
- Required redesign change (§7, R-3): either (a) specify the
  Confirm-time comparison as a normative operator step — display
  the full hash (not only a prefix), operator compares character-
  for-character against the independently obtained C5 record,
  journal records the compared hash and the comparison attestation
  — or (b) replace file provisioning of the expected hash with a
  Panel-typed hash (operator types/pastes it from the C5 record
  into Panel, stored in memory only, never read from a file), so a
  filesystem writer cannot inject trust at all. Option (b) is
  stronger; option (a) is acceptable only with the comparison step
  made explicit and with the residual restated to say Confirm
  detects forgery *only if* the comparison is actually performed.
  The redesign must not claim Confirm alone as a forgery mitigation.

### I-2. Panel wiring and loader trigger are unspecified — the implementer would have to invent the activation UI path

- Design sections: §3.3 C1, C3 ("Panel Review→Confirm for the
  activation action, in the same Panel session", "reuse the Panel's
  existing staged-request lifetime mechanism").
- Tree evidence:
  - `mt5/Include/AZ03/Panel.mqh:5–15` — `AZControlRequest` has no
    activation field (fields: binding, action, consent_id,
    configuration, baseline, consent, lease_policy,
    recovery_proposal). There is no carrier for a staged capability.
  - `mt5/Include/AZ03/Panel.mqh:67–94, 110–192` — Stage/Confirm/
    ReviewFile/preview builders cover configuration, baseline,
    adopt, release, import/commit migration, clock_lease_policy,
    clock_recovery. There is no activation action string, no
    activation preview builder, and no dispatch for it.
  - `mt5/Include/AZ03/Controller.mqh:538+` (`Apply`) and `:845`
    (`Confirm` → `m_panel.Confirm(...) && Apply(request,error)`) —
    no activation branch exists; `Apply`'s generic guard
    (Controller.mqh:545–547) already enforces the 60 s window (see
    J8 ruling), but nothing routes an activation request through it.
  - Nothing in C1–C3 states what *triggers* the production loader:
    EA polling of the owner directory on Drive/Timer, a Panel
    button, or a Panel file-review action. If the EA auto-loads
    any appearing file, staging is automatic (Confirm still gates
    authority — acceptable, but must be stated); if it is operator-
    triggered, the trigger must be named.
- Required redesign change (§7, R-4): specify the action string, the
  staged-payload carrier (new `AZControlRequest` field or a
  Controller-side staged slot referenced by the Panel action — and
  how the two stay consistent across Cancel/restart), the preview
  builder fields, the `Apply` branch, the Revoke dispatch (E5),
  and the loader trigger. The Revoke action must be reachable
  without a staged capability pending (E5 already requires this;
  the wiring must show how).

### I-3. Production observation-source binding procedure is unspecified, and no EA code binds one today

- Design sections: §3.3 C2 (install refuses unless a production
  `IAZClockObservationSource` is bound), §3.6 R5, §1.4.
- Tree evidence:
  - `mt5/Include/AZ03/OperatingClock.mqh:441–443` — the runtime has
    a setter and `ObservationSourceBound()`; the mechanism exists.
  - `mt5/Include/AZ03/Services/ClockProducer.mqh:27–60` —
    `CAZNativeClockObservationSource` (SymbolInfoTick provider)
    exists, with `SetMarker`.
  - No call in `mt5/Include/AZ03/Controller.mqh` binds an observation
    source to `m_clock_runtime` (only `SetClockRuntime` pointers at
    Controller.mqh:181–182; runtime `Init` at :424). The design's
    §1.4 sentence ("the EA-side runtime binding … is therefore a
    normative production requirement") identifies the requirement
    but no clause says who instantiates the provider, when
    (Init vs ConfigureRuntime), where the process marker comes from
    (`AZReadClockProcessMarker`, ServiceInputs.mqh:68–75, reads
    `clock-process.bin`), or what happens if marker publication
    lags (refuse install with `operating_source_unbound`, or defer
    binding — must be stated).
- This matters because `Now()` without a bound source
  (OperatingClock.mqh:523+ — the source block is conditional on
  `m_observation_source != NULL`) skips the fresh-observation quote
  match and trusts the supplied quote. An unbound-source install
  refusal is therefore load-bearing, not cosmetic.
- Required redesign change (§7, R-5): specify the binding step,
  its timing, marker source, and failure semantics. Ratify
  `operating_source_unbound` as the install-refusal code (see J7).

### I-4. Producer output atomicity is asserted, not specified

- Design sections: §3.1 P2 ("no partial file is left behind"), P3
  ("writes ONE file, by local filesystem copy only").
- A plain filesystem copy is not atomic: an EA loader reading
  mid-copy sees a torn file. Torn reads fail closed under the
  existing reader (malformed/missing-field), so this is a
  correctness/operability gap, not a silent-authorization hole —
  but P2's "no partial file" claim is unimplementable as written
  without a staging step, and a torn read at the wrong moment
  produces a confusing refusal that an operator may "fix" by
  retrying blindly.
- Required redesign change (§7, R-6): specify atomic publication
  for both the capability file and the trust file, following the
  tree's own pattern (`AZPublishStagingPath` /
  `AZPublishCommittedFile`, ServiceInputs.mqh:100–130: fixed short
  staging basename `stg.tmp` in the same directory, then rename
  into place). State the loader's behaviour if it ever observes a
  staging file (ignore — C1 reads only the exact basenames).

### I-5. Capability `id` is unconstrained, and C6 interpolates it into a filename

- Design sections: §3.1 P3, §3.3 C6 (rename to
  `activation-capability.consumed-<id>.txt`).
- Tree evidence: `mt5/Include/AZ03/Activation.mqh` validation of
  `id`/`evidence_id` is non-emptiness only (missing-field check);
  there is no charset, length, or uniqueness rule in either the
  native reader or the Python mirror
  (`src/az03_native/activation.py:49–50, 76+`). An `id` containing
  `\`, `/`, `..`, or `:` therefore makes the C6 rename target
  escape the owner directory or fail unpredictably. The rename is
  best-effort and authority is the in-memory slot, so impact is
  bounded — but a normative spec must not interpolate an
  attacker-influenced string into a path.
- Required redesign change (§7, R-7): producer MUST generate a
  unique `id` and `evidence_id` per run in a constrained alphabet
  (specify it, e.g. `[A-Za-z0-9_-]+` with a length bound), and the
  loader MUST reject-or-sanitize separators before any rename
  (specify which; rejection at validation with
  `activation_capability_malformed` is cleanest, since a
  non-conforming id can never be a genuine producer output).
  Uniqueness also matters for E4 capability revocation by id:
  reused ids would revoke unrelated activations (fail-closed, but
  a specified uniqueness rule prevents the ambiguity).

### I-6. Validity window is policy-only, leaving unbounded Live from one Confirm

- Design sections: §3.4 E6 (recommends ≤ 7 days, "deliberately a
  policy recommendation, NOT a code gate"), §8 J6.
- The existing reader imposes no window cap (Activation.mqh:
  expiry check is only `expires <= now_server` refuses), so a
  producer following the design literally may issue a capability
  expiring years out, and one Panel Confirm then authorizes Live
  for that whole period (subject only to trust-file revocation,
  which C-2 shows is reversible). That contradicts the short-
  validity mitigation in §4.2(f) and makes the 7-day recommendation
  unenforceable.
- Ruling (J6, §6): policy-only is REJECTED. The redesign must add a
  code-enforced window at install (suggested, ratified here:
  `expires_server - now_server ≤ 7×86400`, refusal code
  `activation_validity_window`), with `now_server` the account
  server epoch at install. Re-issue before expiry (E6's workflow)
  remains the operator procedure; the code gate only bounds a
  single Confirm's blast radius. Item 2 must not add this gate
  unratified — this review ratifies it, the redesign must write it
  into §3.4/§3.8.

### I-7. RefreshReadiness operating mapping and predicate "Bootstrap/ConfigureRuntime" conjuncts are unmapped

- Design sections: §3.5 production predicate (lists "Bootstrap
  account checks pass" and "ConfigureRuntime checks pass" as
  conjuncts), §3.6 (helper "MUST be used at … RefreshReadiness's
  live-clock computation", Controller.mqh:203).
- Tree evidence: `Controller.mqh:201–253` (`RefreshReadiness`) sets
  `r.live_clock_id` / `r.live_clock_expires_server` from legacy
  service fields only (`m_service.clock_proof_id`,
  `m_service.clock_expires_server`). The design never states the
  operating mapping (lease id? proof id? lease expiry?) for those
  telemetry/health fields, so Item 2 would invent it — and a wrong
  mapping silently misreports clock evidence to the monitor (§3.7
  step 8 relies on these fields for alerts).
- `Bootstrap` (Controller.mqh:50–60) and `ConfigureRuntime` are
  procedures with side effects (broker configure, state mutation),
  not pure predicates. Listing them as `EffectiveLive` conjuncts
  without mapping invites an implementer to call them from inside
  `EffectiveLive` — a side-effectful predicate evaluated from
  RefreshReadiness, Step eligibility (Controller.mqh:337), and
  Drive status — which would be a design error, not a
  strengthening.
- Required redesign change (§7, R-8): define both conjuncts purely
  in terms of observable state already present in the predicate
  (e.g. `m_runtime_ready`, `m_account.connected`, binding match,
  currency USD, retail-hedging mode — noting these overlap existing
  conjuncts and are Drive prerequisites, not `EffectiveLive`
  internals), and specify the operating telemetry mapping for
  RefreshReadiness or explicitly state that operating clock
  evidence is reported through a separate field.

### I-8. Trust-file format and re-read point need pinning

- Design sections: §3.2 T2–T4, §3.4 E4.
- Gaps that force invention: (a) revoked-line ordering — T2 says
  "then exactly one line …, then zero or more revoked lines", but
  never states whether out-of-order lines refuse or are accepted;
  (b) duplicate revoked ids — harmless under set semantics, but
  must be stated; (c) CRLF handling — the capability reader strips
  a trailing CR (Activation.mqh line handling); the trust loader
  must be specified to do the same or CRLF-written trust files
  spuriously refuse; (d) trust file carries no binding, no expiry,
  and no version beyond its first line — acceptable only because
  the capability binding check still binds the account, but the
  redesign must state that explicitly and state that a trust file
  is never account-scoped by itself; (e) re-read point — T4 says
  "on every Drive", while §3.5 says "current revoked-key list"
  and E4 says "next Drive's trust re-read": specify whether the
  trust file is re-read once per Drive before the first
  `EffectiveLive` evaluation or at every evaluation, and define
  revocation latency accordingly (one Drive, not instantaneous —
  consistent with E2's honesty about expiry latency).
- Required redesign change (§7, R-9): pin (a)–(e). None of these is
  individually Critical; together they are a completeness FAIL
  contributor because the trust file is the anchor and its parser
  is new code.

### I-9. MappedNow fallback is out of scope of R2 as written — scope it explicitly

- Design sections: §3.6 R2 ("the historical map is NEVER a
  substitute after the operating path has begun").
- Tree evidence: `Controller.mqh:77–89` (`MappedNow`) selects the
  operating view only when `AZServiceHasOperating(m_service) &&
  m_operating_present`; otherwise it uses the historical map —
  including the case "operating frame present, checkpoint absent".
  That fallback is the pre-adoption bootstrap the MappedNow comment
  describes, and the design does not list `MappedNow` among the
  §3.6 conformance sites.
- The design's R2 wording, read literally, would also forbid the
  `MappedNow` fallback and invite an implementer to "fix" it. The
  fallback is not itself a Live gate (entry eligibility requires
  `EffectiveLive`, Controller.mqh:337, which under corrected C-1
  fails in that case), but the redesign must scope R2 to
  `ClockAuthorized` only and state `MappedNow` is unchanged, so
  no implementer widens the change on the basis of R2's wording.

## 4. Minor findings

- **M-1. Citation drift (does not affect substance).** §3.5 cites
  RefreshReadiness as "Controller.mqh:203–…" — the function spans
  ~201–253 with the health assignment at :253; Drive release status
  at :386 is exact. §1.5 Panel ranges ("62, 90–147, 200") are
  approximate (Stage ~67, Confirm ~90–94, ReviewFile ~110+). The
  redesign should re-verify line numbers against the final tree
  rather than copying them forward.
- **M-2. E3's Observe TP-correction claim is comment-sourced.**
  "Automatic TP correction as already implemented for Observe mode"
  rests on the Controller.mqh:260 comment ("Missing current proof
  forces Observe, including automatic TP correction"). The redesign
  should cite the executor TP-correction code path or soften the
  sentence to the verifiable claim: broker-side SL/TP already sent
  remain in force; no new Live management runs after the flip.
  This does not change the E3 ruling (J4, §6).
- **M-3. P3 trailing-blank-line wording vs reader tolerance.** P3
  forbids "no trailing blank line", but the reader tolerates
  exactly one trailing empty line (Activation.mqh line loop:
  `if(i==n-1) continue` for an empty last line), i.e. a normal
  final newline is accepted. Redesign: define P3 as "no blank line
  other than the final line terminator".
- **M-4. C5 wording.** "Full hashes are already in
  configuration/state; the event records at least the first 16 hex
  chars plus the full verifier hash reference" is ambiguous about
  whether the full verifier hash itself is journaled. The verifier
  hash is not a secret (it is a tree hash), so either reading is
  safe — but the redesign should say one thing plainly.
- **M-5. §5 latch note.** "Design-owned, unchanged by this item,
  except as triaged in Item 3 (not this item)" is vague. It does
  not change this design, but the redesign should delete the
  "except" clause or name what Item 3 may triage, so no later item
  claims this design pre-approved a latch change.

## 5. What verified CORRECT (derivation, security posture, scope, honesty)

The following were checked against the tree and are **not** findings.
Recording them so the redesign does not re-litigate settled ground:

- **Tester gate derivation (§1.1): exact.** `EffectiveLive`
  (Controller.mqh:188–198) is legacy-clock + `MQL_TESTER` +
  `AZ03-Test/` root + verified/id/evidence + binding/config/build/
  reference/generation + `server_epoch < expires` + Live mode +
  confirmed/runtime/connected/not-poisoned. `InstallActivationEvidence`
  (Controller.mqh:462–466) refuses outside Tester with
  `release_producer_unavailable`; its two test callers are at
  ControllerCases.mqh:543, 771 (fixture-only injection).
- **Dormant reader derivation (§1.2): exact.** Activation.mqh is
  not included by Controller.mqh (grep: no include), never called
  by production, output never stored into `m_activation` (header
  comment states this). Format `az03-activation-v1`, exactly 17
  fields (`AZActivationFieldName` 0–16), check order and all 23
  refusal codes match the code order in
  `AZActivationValidateCapability`, including: hex64 build/
  reference/verifier, non-negative-integer generation/expiry/age,
  age ≤ 90 refuses, `certificate_status == "passed"`,
  `live_activation_allowed == "true"`, empty expected verifier
  hash → `activation_trust_missing`, mismatch →
  `activation_verifier_mismatch`. The reader verifies no signature
  and reads no economics/SL/TP/BE — header comment verified.
- **Python verifier derivation (§1.3): exact.** Production pin
  EMPTY: `src/az03_native/observe.py:150–155`
  (`TRUSTED_REVIEW_KEYS = MappingProxyType({})`, "never
  fixture-key-1"); `REVIEW_MAX_AGE_DAYS = 90` (:162);
  `evaluate_review` (:873+), `request_activation` (:1292+,
  `activate_live` + `operator_confirmed is True`, `now_server`
  required integer); `trust_record.py:587+`
  `check_activation_inputs` (certificate `passed` +
  `live_activation_allowed is True`, trust record verification,
  omitted lock refuses, age stamp integer ≤ 90, `None` refuses).
  Consequence stated by the design is correct: **no valid
  capability can be produced today**, and nothing in the design
  fills the pin. No key, reviewer, signature, certificate, or pin
  is invented or quoted anywhere in the design.
- **Legacy-only veto derivation (§1.4): exact and located.**
  `EffectiveLive` (Controller.mqh:191) and `Reconcile`
  (Controller.mqh:262) call only the legacy overload
  (ServiceInputs.mqh:139–157, demanding `az03-clock-v1`), while
  Drive (Controller.mqh:375–377) and `MappedNow` (77–89) already
  mode-select, and operating frames carry `az03-clock-lease-v1`
  (OperatingClock.mqh:14–15, 2596). Every valid operating lease
  therefore fails the legacy check on version alone. The design's
  diagnosis of the veto is correct; only its §3.6 selector fix is
  defective (C-1).
- **Operating clock / guard derivation (§1.4, §3.6 R3/R6): exact.**
  Operating `AZServiceClock` (OperatingClock.mqh:2591–2630),
  runtime `Now()` (523–568: anchor/marker, monotonic uptime,
  3000 ms freshness, 600 s lease span, 7200/10800 offsets only,
  2000 ms agreement, 3000 ms staleness, source quote match),
  renewal-before-adoption refusal (`operating_service_lease`,
  equal-coverage lease-id equality), policy self-confirm refusal
  (`clock_lease_policy_self_confirm`) and same-offset refusal
  (`clock_lease_policy_no_change`, OperatingClock.mqh:2633–2650),
  `LoadOperating` fallback boundary (ServiceInputs.mqh:175–199:
  header mismatch → v1, any other v2 failure returned directly).
  No guard is loosened by the design's *stated* rule; the defect
  is the selector (C-1), not the guard values.
- **ClockProducer / Loop derivation (§1.4): exact with one
  noted caveat.** `CAZNativeClockObservationSource` uses
  SymbolInfoTick (ClockProducer.mqh:27–60); `SetBoundQuote`
  remains harness-only per the file header. Loop acquisition
  requires a bound bracketing pair and leases are immutable with
  original expiry (Loop.mqh:355–361, 550–558). Caveat for the
  redesign's awareness (not a finding against this design): Loop's
  own comment records that per-request bracketing is not yet
  proven to the design's "fresh tick before and after each
  request" standard in `Loop.Step`'s signature — the design does
  not claim otherwise for the service side.
- **Gate strictness, apart from C-1/C-2: genuinely stronger.**
  The §3.5 production predicate retains every Tester conjunct
  (adapted: Tester-only conditions correctly absent from the
  production branch) and adds process-lifetime storage, Panel
  Confirm, trust-file provisioning, per-Drive revocation re-checks,
  and production observation-source binding. Mode-disjointness
  (Tester state never satisfies production, production state never
  leaks into Tester evaluation) is correctly specified, and no
  OR-fallback, grace period, auto-renewal, or silent continuation
  on expiry exists in the design (E1–E2: strict `server_epoch <
  expires_server`, server epoch never local clock, no background
  flip timer, guarantee honestly stated as "no Live evaluation
  passes after expiry"). Expiry/revocation do not force-close
  positions (E3) — see J4 ruling; no zombie *entry* authority
  survives a flip, because entry eligibility requires
  `EffectiveLive` (Controller.mqh:337) and Drive management
  requires it (Controller.mqh:387).
- **Residual risk honesty (§4.2): substantially honest, with the
  I-1/C-2 corrections.** Residual (e) is stated plainly (a
  privileged owner-home writer knowing all live values can craft
  a passing file; the EA cannot detect it), mitigations (f) are
  named as deployment discipline rather than code guarantees (OS
  ACLs, short validity, Panel Confirm, journal audit, revocation),
  and (g) correctly routes a rejection to a separate native-
  verification or authenticated-channel item rather than letting
  Item 2 improvise. The design does not wire the unsigned
  capability as-is in the naive sense: binding/config/build/
  generation/expiry/certificate/permission/age/key/trust checks are
  all retained, staging grants nothing, consumed files are never
  re-read, and the anti-self-trust rule (T1) holds *against the
  capability file*. What fails is the trust file's own
  authentication (I-1) and revocation latching (C-2), not the
  reader checks.
- **Scope discipline (§5): clean.** No change is specified to
  SL/TP/BE (TP 2.25R, structural SL, sweep/rejection BE, regional
  locks), risk sizing (1000 USD/trade = 1% of 100000 USD, costs
  separate — Activation.mqh header), aggregate exposure/margin
  or daily/total-loss protections (0.03 / 90000 / 200,
  Controller.mqh:236 and the baseline branch), operating-home
  recovery (refused fail-closed, no justification smuggled in),
  latch Q1–Q3/L6–L7 or 768/stored-head/48 h budget, migration
  (`committed_native` untouched, Observe-only), or Telegram
  (OFF, separately authorized). Tester predicate/install path and
  registry totals (controller 344 / total 3726) are correctly
  stated as behaviour-preserving.
- **Honesty / outstanding inputs (§6, §7, §9): complete and
  correct.** O1–O14 cover reviewer identity (C1), key+fingerprint
  via second channel (C2), trust decision record (C3), pin (C4),
  second-channel pin verification over the FINAL FROZEN tree (C5),
  dependency audit (`cryptography == 50.0.2`, AST scan
  `["cryptography"]`, C6), fresh certificate ≤ 90 days (C7),
  revocation demonstration (C8), explicit activation decision
  (O9), operator Import/Commit correctly scoped as NOT a Live
  precondition (O10), real installer/monitor/liveness (O11),
  acceptance-policy decision (O12), this review (O13), and
  Windows/MT5 verification of the Item 2 closure (O14). §7
  correctly records that steering waives diagnostic strictness
  only (§7 scratch deferred, 30000 ms callback bound unratified),
  does not waive the trust pin/certificate/build binding, does not
  create Observe evidence, and does not pre-decide O12. §9
  correctly disclaims Observe ≥ 2 days + rollover + setup, C1–C8,
  freeze/review/certificate, installer/monitor runs, Telegram,
  native proof, Live enablement, and migration commit. No part of
  the design implies Live is enabled or any old gate is complete.
  One addition for the redesign: an O-row for trust-file
  provisioning + the Confirm-time hash comparison attestation
  (I-1), owned by the operator at activation time.

## 6. Judgment-call rulings (J1–J8)

- **J1 — No native Ed25519 (§4.1): NOT RATIFIED as written;
  ratifiable after redesign.** The reasoning (no MQL5 primitive,
  hand-rolled RFC 8032 is higher-risk than the problem, same-machine
  deployment adds no independent trust domain) is sound, and the
  user steering prioritizes a usable Live path. But the trusted
  local channel as specified is not yet an acceptable substitute
  because its revocation is reversible (C-2) and its Confirm step
  does not authenticate the trust anchor (I-1). Ruling: the
  channel approach may proceed **only** in a redesign that fixes
  C-2 and I-1 (R-2, R-3). Item 2 must not implement native
  Ed25519, and must not proceed on a rejected channel — both
  constraints from §4.1 stand.
- **J2 — Trust-file format/provisioning (§3.2): format RATIFIED
  in principle; provisioning NOT RATIFIED as written.** The
  `az03-activation-trust-v1` format (one verifier line, revoked
  key/capability lines, no other fields) is acceptable, and T1
  (expected hash never from the capability file) is NON-NEGOTIABLE
  and retained. But provisioning via an unauthenticated file in
  the same writable directory, without a Confirm-time comparison
  step (I-1) and without format pinning (I-8), is not ratified.
  Redesign per R-3 and R-9; a Panel-typed-hash alternative is
  acceptable if the redesign specifies it fully.
- **J3 — Process-lifetime, no persistence, no auto-renewal
  (§3.3 C4, §3.4 E1–E2): RATIFIED.** Fail-closed benefit outweighs
  the usability cost (re-activation after every EA restart), and
  the cost is honestly stated. This ruling is unaffected by the
  FAIL verdict and should be carried into the redesign unchanged.
- **J4 — Expiry does not force-close positions (§3.4 E3):
  RATIFIED, with the M-2 citation correction.** Forcing a close
  without Live authority would itself be an unauthorized trading
  action; broker-side SL/TP already sent remain in force, and no
  new Live entry management runs after the flip. The redesign
  must fix the TP-correction citation (M-2) and state the
  operator's duty explicitly: after an expiry/revocation flip,
  open positions are unmanaged except by broker-side protection
  until the operator re-activates or manages them manually — the
  monitor's pre-expiry alert (§3.7 step 8) is the mitigation, and
  unmonitored operation after a flip is outside the design.
- **J5 — Operating-home recovery stays refused fail-closed (§5):
  CONFIRMED, no change.** The design offers no justification for
  a change and none is smuggled in. Item 2 (and the redesign)
  must not touch recovery.
- **J6 — Validity window (§3.4 E6): policy-only REJECTED;
  code-enforced window REQUIRED.** Ratified here: at install,
  `expires_server - now_server ≤ 7×86400` (account server epoch),
  refusal code `activation_validity_window` (new code, added to
  the §3.8 table by the redesign). The 7-day value matches the
  design's own recommendation; the change is enforcement, not
  length. A longer window may be proposed in redesign only with
  explicit justification — it must not arrive silently.
- **J7 — New refusal codes (§3.8): RATIFIED with amendments.**
  Ratified: `activation_mode_mismatch` (narrowed: production
  loader in Tester only — the "Tester install used in production
  evaluation" half is vacuous because that function already
  refuses outside Tester, and must be deleted or explained),
  `activation_trust_malformed`, `activation_capability_revoked`,
  `activation_already_active`, `operating_source_unbound`
  (bound-source check via `ObservationSourceBound()`).
  `activation_not_confirmed` is ratified as a **health reason
  only**, not a refusal code, and the redesign must label it so.
  Added by this review: `activation_validity_window` (J6).
  No further code may be invented by Item 2 without returning to
  review — the design's §3.8 closure rule stands.
- **J8 — Staged-capability lifetime (§3.3 C3): PINNED at 60
  seconds (server epoch).** Evidence: Panel Stage sets
  `expires_server = server + 60` (Panel.mqh:75) and Confirm
  requires `server` within `[confirmed_server, expires_server]`
  (Panel.mqh:92–94, "within 60 seconds"); Controller `Apply`
  independently enforces `expires_server ==
  confirmed_server + 60` (Controller.mqh:545–547). The redesign
  must write "60 s" into C3 (not "reuse the existing mechanism")
  and must still solve the I-2 wiring gap: a pinned lifetime
  does not create the missing action, carrier, preview, or trigger.

## 7. What the redesign must change (unambiguous task list)

The redesign is a revision of the design document, followed by
re-review. It must not be folded into Item 2 implementation.

1. **R-1 (C-1):** Correct the §3.6 selector to operating-branch
   iff `AZServiceHasOperating(m_service) OR m_operating_present`,
   else legacy. Conform Drive (Controller.mqh:375–377),
   `EffectiveLive`, `RefreshReadiness`, and `Reconcile` to this
   single corrected selector. Add the v1-snapshot-with-checkpoint
   test case (must refuse with `operating_service_source`) and
   the restart case (checkpoint absent → operating branch fails
   on `m_operating_present` until Timer adoption).
2. **R-2 (C-2):** Latch revocation/trust-loss: on the first Drive
   observing a key revocation, capability revocation, verifier-
   hash change, or trust-file absence/malformation while a
   production slot is installed, clear the slot (or latch it
   revoked for the process). State that restoring a trust file
   never re-enables a latched slot; only fresh P3 + C1–C3 does.
   Add revoke → restore-old-file → still-Observe tests.
3. **R-3 (I-1):** Specify trust-anchor authentication at Confirm:
   either the normative full-hash comparison step against the
   independently obtained C5 record (with journal attestation) or
   a fully specified Panel-typed-hash channel. Restate §4.2(f)
   honestly: Confirm without comparison is anti-automation only.
4. **R-4 (I-2):** Specify the complete Panel wiring: action
   string, staged-payload carrier, preview builder, `Apply`
   branch, Revoke dispatch, and loader trigger (polling vs
   operator action).
5. **R-5 (I-3):** Specify production observation-source binding:
   instantiation, timing (Init vs ConfigureRuntime), marker
   source, and failure semantics; retain
   `operating_source_unbound` as the install refusal.
6. **R-6 (I-4):** Specify atomic publication (staging basename +
   rename, per the ServiceInputs pattern) for capability and
   trust files, and loader behaviour for staging files.
7. **R-7 (I-5):** Constrain and uniquify capability `id` /
   `evidence_id` at the producer; reject-or-sanitize separators
   before the C6 rename.
8. **R-8 (I-6, I-7, I-8, I-9, M-1–M-5):** Add the code-enforced
   7-day window + `activation_validity_window`; specify the
   RefreshReadiness operating telemetry mapping; define
   Bootstrap/ConfigureRuntime conjuncts as pure state checks
   (never calls from inside `EffectiveLive`); pin trust-file
   ordering/duplicates/CRLF/re-read point; scope R2 to
   `ClockAuthorized` (`MappedNow` unchanged); fix citations and
   the M-2/M-3/M-4 wording; add the O-row for trust-file
   provisioning + comparison attestation.
9. **Re-review gate:** the redesign returns to independent
   design/security review. A PASS (or PASS WITH LIMITATIONS with
   no Critical/underspecified item outstanding) is required
   before Item 2 implements anything. The redesign must carry
   forward the §5 verified-correct derivations and the J3/J4/J5
   rulings unchanged unless it justifies a change.

## 8. What Item 2 may and may not build on

- **Item 2 may NOT build on this design as written.** No
  implementation, no Panel wiring, no loader, no trust parser, no
  predicate change, and no test derived from the defective §3.6
  selector or the unlatched revocation semantics may proceed on
  the basis of this FAIL review. In particular, Item 2 must not
  "fix" C-1/C-2 silently during implementation: those are
  normative design changes requiring redesign + re-review.
- **Item 2 may, after a redesign passes re-review, build on:**
  the mode-disjoint predicate shape (§3.5, as corrected by R-1),
  the process-lifetime storage and no-auto-renewal rule (J3),
  the no-force-close expiry rule (J4), the unchanged guard values
  and renewal-before-adoption / Timer-only refresh rules, the
  existing reader's check order and codes (untouched), the
  trust-file format (as pinned by R-3/R-9), the refusal-code
  table (as amended by J6/J7), and the scope preservations in §5.
- **Still outstanding regardless of redesign (unchanged):**
  O1–O8 ceremony inputs (pin EMPTY today — no valid capability
  can be produced), O9 explicit activation decision, O10
  operator Import/Commit (separate authorization, not a Live
  precondition), O11 real installer/monitor/liveness, O12
  acceptance-policy decision (Observe evidence outstanding and
  not waived by steering), O14 Windows/MT5 verification of any
  implementation. Live stays DISABLED until all of: redesign
  passes re-review, Item 2 is implemented and Windows-verified,
  O1–O9 exist, and the user makes the explicit Live decision.
  Nothing in this review waives, completes, or backfills any of
  those gates.

— End of review —
