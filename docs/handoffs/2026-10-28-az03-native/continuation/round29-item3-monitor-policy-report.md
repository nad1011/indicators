# ROUND29 Item 3 — Monitor/startup flow + Windows deployment/monitor checklist + acceptance-policy reconciliation (CODE + SPEC, NO PUSH)

**Status: CODE + SPECIFICATION. No push. Live stays DISABLED.
Native suites NOT RUN on Linux (this machine has no MT5/MetaEditor/
PowerShell/Wine/runner/private state), and nothing here claims native
compile or runtime proof. No key, reviewer identity, signature,
certificate, trust pin, or activation evidence was created, pinned,
or written into the tree; the production trust pin stays EMPTY.
Overall project status stays
`CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.**

- Base tree: `~/workspace/az03/f6c64e1/` (remote head `f6c64e1`,
  branch `feature/az03-native-mql5`, repo `nad1011/indicators`).
  Older trees were not touched. No native (MQL5) file was changed
  by this item at all — see §5.
- Specification implemented: the revised
  `round29-item1-activation-design.md` (2026-11-02 revision, re-review
  ACCEPT WITH LIMITATIONS) as implemented by Item 2
  (`round29-item2-activation-report.md`) and bound by the Item 2
  implementation review (`round29-item2-implementation-review.md`,
  verdict ACCEPT WITH LIMITATIONS). Where this report and the Item 2
  review disagree, the review wins; §1 records the one Item 2
  review finding this item FIXED, and §6 carries the rest.
- What this item does NOT do: no production entry, no production
  EA attach, no order (no evaluation-account test order is
  authorized), no migration commit, no real Telegram send, no
  §7 scratch repair/rerun (DEFERRED per steering, not worked here),
  no guard loosening, no registry lowering, no native Ed25519, no
  producer crypto, no producer key pair or signature field, no
  change to the Item 2 loader/predicate/selector semantics (only
  the I-1 mirror fix in §1 is authorized as a behavior change
  beyond the monitor additions — no other Item 2 defect was found
  by this item; had one been found it would be reported as a
  finding, not silently refactored).
- User steering applied, recorded exactly (see §4.4): "ko cần phải
  quá chặt chẽ nếu các function cơ bản đã hoạt động thì tôi ưu
  tiên là sẽ live và monitor trước" — prioritize a usable
  production Live path and monitor; deeper callback instrumentation
  deferred. This steering changes diagnostic strictness/priority
  ONLY. It does not waive O1–O8, does not create Observe evidence,
  does not decide O12, and is not reported as doing so anywhere
  in this document.

## 1. Prerequisite fix FIRST — Item 2 review finding I-1 (FIXED)

### 1.1 What was wrong

Item 2 review I-1: the Python mirror's `confirm()` grouped
binding, config, build, reference, generation, verifier-hash,
revoked-key, and expiry changes into a single invented return,
`activation_capability_mismatch` — a string that appears nowhere
in MQL5, nowhere in design §3.8, and in no other Python file.
The native `Apply` activation branch returns the specific
existing code per field. The mirror therefore proved the
drop-both-halves OUTCOME but not the native Confirm codes, and
the code-closure test never probed the confirm path, so its
subset assertion passed vacuously for the invented code. The
Item 2 report's §1.9 closure claim was therefore FALSE for the
mirror. Production native code was correct and is UNCHANGED by
this fix.

### 1.2 The fix (mirror only, no native change, no new code)

- File: `src/az03_native/activation.py`, `ProductionActivation.confirm()`,
  lines 626–695 (the revalidation block after the Confirm trust
  re-parse). The grouped `if (... or ...)` returning
  `activation_capability_mismatch` was REPLACED by sequential
  per-field checks in the native `Apply` order
  (`Controller.mqh` activation branch, revoked-capability →
  revoked-key → verifier → binding → config → build →
  reference → generation → id form → expiry → 7-day window →
  bound source), each returning its specific existing code and
  dropping both halves:
  `activation_capability_revoked`,
  `activation_review_key_revoked`, `activation_verifier_mismatch`,
  `activation_binding_mismatch`, `activation_config_mismatch`,
  `activation_build_mismatch`, `activation_reference_mismatch`,
  `activation_generation_mismatch`, `activation_capability_malformed`,
  `activation_capability_expired`, `activation_validity_window`,
  `operating_source_unbound`.
  No new refusal code was invented; one invented string was
  removed. The earlier confirm checks (no staged slot, Panel
  `activation_id` mismatch, 60 s window, RUL-L1 latch change,
  already-active, trust absent/malformed) are unchanged and in
  the same order as before.
- Test expectation fixed: `tests/test_az03_native_activation_production.py`,
  `test_confirm_revalidation_failure_drops_both_halves` — the
  binding-change case now expects `activation_binding_mismatch`
  (was the invented code), and the test was extended with
  single-change cases for verifier change
  (`activation_verifier_mismatch`), revoked key
  (`activation_review_key_revoked`), expiry
  (`activation_capability_expired`, staged with a 30 s expiry
  and confirmed at +31 s, inside the 60 s window), and
  unbound source (`operating_source_unbound`), each asserting
  the specific code AND that both halves dropped with no slot.
- Closure test extended: `test_no_new_refusal_code_beyond_the_ratified_set`
  now (a) probes Review refusals it previously missed (revoked
  capability, malformed trust, 8-day window), and (b) probes the
  Confirm revalidation path with one live-state change per probe
  (revoked capability, revoked key, verifier, binding, config,
  build, reference, generation, expiry, unbound source), asserting
  each probe's SPECIFIC code (non-vacuity), not only collecting
  codes. It additionally asserts
  `activation_capability_mismatch` is NOT in `seen`. Two Confirm
  codes are documented as unreachable through staged-record inputs
  (not a test gap): id-form (a staged record already passed it
  at Review) and window (the window only shrinks as `now_server`
  advances inside the 60 s Confirm window; a backward
  `now_server` hits the 60 s guard first). Both ARE probed
  through Review (bad id, 8-day window).
- After the fix, `activation_capability_mismatch` occurs in
  `src/` + `tests/` exactly once: the negative assertion in the
  closure test pinning its absence. It occurs nowhere in MQL5.

### 1.3 Test evidence for the fix

Targeted run (see §5.2): the 33 production mirror tests pass,
including the corrected revalidation test and the extended
closure test. Before the fix, the corrected binding expectation
would have failed (mirror returned the grouped code); after the
fix, every single-change probe returns the native-specific code.
The fix is mirror-only: it changes no native behavior, no
registry value, and no Item 2 semantic — it makes the mirror
prove what the native code already did.

## 2. Monitor/startup flow — as implemented (Python) vs specified-for-Windows

### 2.1 What the monitor observes (i)

IMPLEMENTED (Python mirror, `src/az03_native/monitor_activation.py`,
`monitor_view` + `activation_state` + `clock_health`):

- Liveness: `effective_mode` (`Live`/`Observe`, from the
  caller's predicate result — this module never evaluates Live
  itself), component counts (ready/waiting/blocked, supplied by
  the caller from Drive Status), and the single `error_code`
  (the Drive release reason; default `observe_release_pending`
  when Live is false and no code is supplied, matching native
  Drive behavior).
- Activation state: `absent` / `staged` / `installed` /
  `expired` / `latched`, from slot/latch/staged/expiry inputs.
  Latch dominates; an installed slot past expiry is `expired`
  (expiry flips to Observe WITHOUT clearing the slot, E2);
  `staged` grants nothing (C3).
- Clock/calendar health: `clock_branch` (`operating`/`legacy`,
  the corrected R-1 selector), `seconds_to_lease_expiry`,
  `clock_ok`, `clock_code`. Guards unchanged: lease expiry →
  `operating_lease_expired`; quote age > 3000 ms or agreement >
  2000 ms → `operating_quote_stale` (both failures map to that
  code per design §1.4); boundaries pass (2000/3000 exactly).
  On the operating branch, missing quote timings fail CLOSED
  (`operating_quote_stale`, freshness unproven); the legacy
  branch has no quote-pair concept and ignores them.
- Execution ownership: `owner_held` boolean (generation
  sameness is a predicate input on the terminal, not a monitor
  value — the monitor shows held/not-held only).
- Risk/exposure state: DISPLAY ONLY — `position_count`,
  `daily_protection_ok` (daily 0.03), `total_loss_protection_ok`
  (total floor 90000, buffer 200), `exposure_ok`, all
  caller-supplied from terminal readiness. This module enforces
  no risk limit; risk sizing (1000 USD price loss per trade =
  1% of original 100000 USD, costs separate), SL/TP/BE
  (TP 2.25R, structural SL, sweep/rejection BE, regional
  one-fill/new-structure locks), aggregate exposure/margin, and
  daily/total-loss protections are enforced by the native
  readiness/predicate paths, and a breach surfaces here only as
  a boolean/count the terminal supplied.
- Error states: the specific failing code (activation, clock,
  binding, ownership, account, migration — see §2.2), never a
  generic "observe" mask, except the pre-activation default.

SPECIFIED-FOR-WINDOWS (not implemented here, because each
requires a production terminal — put in the checklist, §3,
instead of pretending code covers it):

- The native sources of the above: per-Drive `Status` rows
  (`release` with live id / `activation_not_confirmed` health
  reason / specific production reason / default; `clock` with
  the branch-mapped id — operating lease id or legacy proof id;
  `account`, `configuration`, `reconciliation`, `calendar`,
  `baseline`), `RefreshReadiness` branch-mapped
  `live_clock_id`/`live_clock_expires_server` (set only on
  `ClockAuthorized` success), and `AZHealth`
  (`effective_mode`, `release_ready`, component states).
- The actual read-only monitor launch (monitor-only launcher,
  `az03_native_monitor.py --root <telemetry-root>`) attached to
  the telemetry root, and observed liveness evidence (mode /
  release / clock values updating per Drive). The existing
  monitor scaffolding (`monitor_install.py` preview/install
  decisions, `monitor_service.py`/`monitor_web.py` read-only
  service) is unchanged by this item; this item adds the
  activation-aware view logic above, not a new monitor program.
- Position/ticket-level execution detail: deliberately NOT in
  this module's outputs (see §2.3). The terminal's own
  reconciliation/telemetry remains the source for that detail;
  the activation monitor needs only counts and booleans.

### 2.2 How startup validates BEFORE any production activity (ii)

IMPLEMENTED (Python mirror, `validate_startup`):

- Scope, stated precisely: this gates STARTING the session, not
  going Live. A session with no activation installed starts in
  Observe (decision `ok`); Live itself is decided ONLY by the
  native `EffectiveLive` predicate on the terminal. `refuse`
  means the terminal/EA state is inconsistent and must be
  repaired before any production activity; `warn` never grants
  anything.
- REFUSE (each with its existing code; no new code minted):
  binding mismatch → `controller_binding_changed`; configuration
  unconfirmed → `configuration_missing`; build/reference
  mismatch OR installer identity mismatch →
  `configuration_build_or_binding`; owner not held →
  `owner_not_held`; account disconnected →
  `broker_disconnected`; migration phase outside
  (`""`, `imported_observe`, `committed_native`) — the only
  phases the native code assigns (Migration.mqh) plus empty =
  no checkpoint — → `migration_checkpoint_conflict` (reuse of
  the existing migration checkpoint code for unsettled state);
  clock not ok → the selected branch's clock code (fallback
  `clock_live_source_or_status`); latched → the latch reason
  (fallback `observe_release_pending`); installed slot expired
  → `activation_capability_expired`. First refusal in that
  order wins; refusal dominates warning.
- WARN (labels, not codes): staged-but-unconfirmed →
  `activation_not_confirmed:health_reason_only` (HEALTH REASON
  ONLY per C3/J7 — the decision is `warn` with `code` empty,
  so the label can never be mistaken for a raised refusal
  code); installed activation inside the caller's pre-expiry
  threshold → `pre_expiry`.
- Installer/build identity: the caller supplies
  `installer_identity_ok` (Windows-verified manifest/build
  match — see checklist item 24) alongside `build_same` /
  `reference_same` against the frozen closure. A mismatch
  refuses startup; identity is never inferred from a file the
  EA itself wrote.

SPECIFIED-FOR-WINDOWS: the native startup order itself (design
§3.7 steps 1–7: bound account + single owner held; v2 service
with a fresh pair/marker; checkpoint adopted via Timer; configuration
confirmed in-terminal; atomic producer + trust publication;
Panel Review→Confirm with full-hash comparison; EffectiveLive +
health release = ready). Each step's terminal evidence is a
checklist item (§3); none is performed or claimed here.

### 2.3 How failures surface fail-closed with NONSECRET diagnostics (iii)

IMPLEMENTED: `sanitize_diagnostic` enforces a key allowlist
(enums, booleans, counts, durations, error codes ONLY) and drops
every other key and every dict/list value. `monitor_view`
output passes through it by construction (tested:
`sanitize(view) == view`). No output of this module contains a
binding, payload, digest, path, price, ticket, setup id, key, or
credential — activation presence is a boolean and an expiry
countdown, never an id or hash. The native release Status
already carries the active activation id per design C5; this
module adds no identifier channel of its own, and the distinction
is stated here so the id in native telemetry is not mistaken for
something this module introduced.
Fail-closed: every refuse/warn path above defaults to Observe
(the predicate, not the monitor, decides Live, and it is false
on every refused input); missing operating quote timings fail
closed (§2.1); a negative pre-expiry threshold raises instead
of silently disabling the alert (§2.4).

SPECIFIED-FOR-WINDOWS: native journal/health events keep the
design C5 shape (full verifier hash + attestation on Confirm;
latch events naming the flip code and stating only-fresh-install
re-enables). The Windows lane must confirm no new native print/log
added by this closure leaks a forbidden field — this item added
no native print/log at all.

### 2.4 Pre-expiry alerting (iv)

IMPLEMENTED (`pre_expiry_alert`): returns None while expiry is
further than the caller's threshold, `expiring_soon` inside it,
and `expired` once expiry has passed — the point at which the
mode flips to Observe and open positions are unmanaged except
by broker-side protection (J4 operator duty). The threshold
(`warn_before_seconds`) is a CALLER-SUPPLIED operator choice,
not a ratified guard: no threshold value is blessed here, and
checklist item 28 requires the operator to record the chosen
threshold before relying on the alert. The 7-day install window
(E6) bounds how far ahead an expiry can be; it does not set the
alert threshold.

SPECIFIED-FOR-WINDOWS: the operator's response to the alert
(re-issue via a fresh P3 + C1–C3 install BEFORE expiry, or
accept Observe and manage positions manually) and the observed
alert firing on a real terminal are checklist items (§3, item
28); until a valid capability exists (O1–O8) the alert can only
be exercised through this mirror, and that limitation is stated,
not hidden.

## 3. Windows deployment/monitor checklist (ORDERED — do in this order)

Preamble (read first): items 1–6 are executable on this closure
today. Items 7–19 (terminal production-path proof) REQUIRE a
valid capability and therefore O1–O8 (pinned key, C5 trust
record, C7 certificate); until O1–O8 exist they are OPEN by
construction, not failed and not assumed. Item 20 records the
L1 proof limit that governs all of them. Items 21–28 are
deployment/monitor items; item 26 (monitor launch + Observe-mode
liveness) is executable without a capability, while items 27–28
(activation-state liveness + pre-expiry alert on a terminal)
require one. STOP at the first failed item; do not proceed to
later items on a failed earlier one. Each item states its pass
criterion and what to return.

1. **Recompile ALL THREE products 0 errors / 0 warnings FIRST.**
   EA, network service, common harness, same MetaEditor version
   discipline as ROUND28. Pay particular attention to: the new
   includes in `Controller.mqh` (Activation.mqh,
   Services/ClockProducer.mqh), the `AZProductionLiveInputs`
   struct, the Panel request-field additions
   (`activation_id`, `activation_preview`), and
   `AZProductionActivationCases`. PASS: 0/0 on all three.
   RETURN: MetaEditor version + compile-log hashes for all
   three, as in ROUND28. STOP at any defect — no later item
   runs on a defective closure.
2. **Affected suites first.** Controller suite and
   clock_integration suite, plus Panel-adjacent controller
   cases. PASS: controller 401 observed with 0 unexpected
   failures (item 4 reconciles the count); clock_integration
   97/0. RETURN: per-suite observed counts + named failures
   (must be none unexpected).
3. **Full serial native matrix + current-source proof
   revalidation + full Windows Python on the resulting
   closure.** PASS: full matrix green with 0 unexpected
   failures; proof revalidation accepted with 0 rejected
   (including both affected reruns); full Windows Python exit
   0. RETURN: matrix totals, proof counts, Python
   passed/skipped/failed + duration. L2 watch (item 6) applies
   throughout.
4. **Registry reconciliation (I-4).** PASS: observed controller
   count is 401 (predicted: 344 ROUND28 + 57 Item 2 asserts),
   observed registry total is 3783, clock_integration is 97;
   smoke-red's expected RED is inside the 3783, not an extra
   case. RETURN: observed-vs-predicted table for all 22 suites.
   A mismatch is a STOP: never lower the registry to fit an
   observation; report the discrepancy.
5. **Explicit Tester-mode-unchanged confirmation (D1 ruling).**
   PASS, all of: Tester suites pass in their own mode; the
   Tester predicate conjuncts behave as before — every old
   conjunct preserved verbatim (`AZ03-Test/` root, Tester
   `m_activation` slot, non-empty id/evidence_id, binding,
   config id/version, build, reference, generation, expiry,
   requested Live, confirmed, runtime ready, not waiting,
   connected, not poisoned) with ONLY the R-1 clock element
   changed (legacy-only call replaced by `ClockAuthorized`);
   `InstallActivationEvidence` still refuses outside Tester
   with `release_producer_unavailable` and writes
   `m_activation` only; production slot/trust/latch/staged
   state is ignored in Tester evaluations;
   `ReviewProductionActivation` refuses in Tester with
   `activation_mode_mismatch` (native seam assert
   `production_controller_review_refuses_in_tester` covers the
   last point); no Tester home carries an unexplained
   `clock-process.bin` marker engaging the Drive binding
   re-attempt (D6), or its effect is explained. RETURN: Tester
   suite results + a written conjunct-by-conjunct confirmation
   (or the D1 decision overturned by the reviewer, with the
   one-line branch change that overturn requires — see Item 2
   report §5 D1).
6. **L2 watch — extra operating-clock evaluations.** While
   items 2–3 run, watch the operating clock cases for any
   freshness side effect from the extra `ClockAuthorized`
   evaluations per Drive (EffectiveLive/RefreshReadiness now
   call the operating clock where RefreshReadiness previously
   called only legacy). PASS: operating clock cases green with
   no freshness regression vs ROUND28. RETURN: operating clock
   case results + any freshness anomaly, or "none observed".
7. **(Terminal, O1–O8-gated) Provision trust + capability by
   the §3.7 sequence.** Serialized `stg.tmp` + rename for
   BOTH files, never a direct write into a final basename;
   producer run receipt recorded out-of-bundle (P5). PASS:
   both files present under exact basenames, staging files
   absent afterwards. RETURN: publication order + receipt
   reference (ids/hashes stay in the operator record, not in
   this checklist return beyond the C5 comparison in item 8).
8. **(Terminal) Panel ReviewActivation → full-hash compare →
   Confirm → journal → consume.** Preview shows the FULL
   64-hex verifier hash; the operator compares it
   character-for-character against the independently obtained
   C5 record BEFORE Confirm (O15); Confirm journals the
   compared full hash + `trust_comparison_attested=true`;
   the file is renamed to `consumed-<id>`. PASS: journal event
   carries the compared hash + attestation; consumed rename
   observed; `EffectiveLive` + health release = ready only
   after Confirm (Observe + `activation_not_confirmed` before
   it). RETURN: journal event text (hash + attestation) +
   pre/post release reasons.
9. **(Terminal) Key-revocation latch + restore + fresh
   install (RUL-L1 clearing path).** Revoke the key in the
   trust file → next Drive flips to Observe with
   `activation_review_key_revoked` and the slot is cleared →
   restore the old trust file → still Observe (latched) →
   fresh P3 + C1–C3 install → Live returns. PASS: each step's
   mode/reason exactly as stated; restore never re-enables.
   RETURN: per-step mode + release reason + journal/latch
   evidence.
10. **(Terminal) Trust absent/malformed mid-session → latch.**
    Remove or corrupt the trust file mid-session → latch →
    restore → still Observe. PASS: latch with
    `activation_trust_missing` / `activation_trust_malformed`
    as the reason; restore never re-enables. RETURN: per-step
    mode + reason.
11. **(Terminal) Single failed re-read → latch.** Cause one
    failed trust re-read → latch → good file → still Observe.
    PASS: latched reason distinguishes the read failure from a
    revocation code, outcome identical (still Observe).
    RETURN: per-step mode + reason.
12. **(Terminal) Explicit Panel Revoke.** Revoke → immediate
    Observe in the same Drive, no latch set, re-install works;
    Revoke with none active is a journaled no-op success, never
    an error; Revoke never clears a latched flag (verify by
    revoking while latched: latch remains). PASS: all three
    behaviors observed. RETURN: revoke journal events + mode
    before/after + latch flag before/after.
13. **(Terminal) Expiry → Observe, positions NOT force-closed.**
    At the first evaluation with `server_epoch >=
    expires_server`, mode flips to Observe with
    `activation_capability_expired`, no latch, slot retained
    (so `activation_already_active` correctly forces explicit
    Revoke before re-install). PASS: flip observed; no
    force-close, no cancellation of sent SL/TP/BE, no
    journal/ledger deletion. RETURN: flip evaluation evidence
    + position state before/after (counts only in any shared
    return).
14. **(Terminal) Second install while active refuses until
    Revoke.** PASS: refusal with `activation_already_active`;
    Live unaffected. RETURN: refusal code + mode.
15. **(Terminal) Staged-but-unconfirmed grants nothing.**
    PASS: release reason `activation_not_confirmed` (health
    reason only) and Observe throughout staging. RETURN:
    release reason during staging.
16. **(Terminal) Confirm after 60 s refuses and drops staging.**
    PASS: refusal with `control_unconfirmed_or_expired`;
    both halves dropped; a second Confirm without fresh Review
    still refuses. RETURN: refusal code + staged/slot state
    after (both absent).
17. **(Terminal, I-3a) Apply revalidation failure.** Change
    binding/config/build/generation, or revoke the capability,
    between Review and Confirm → Confirm refuses with the
    SPECIFIC code (`activation_binding_mismatch` /
    `activation_config_mismatch` / `activation_build_mismatch`
    / `activation_generation_mismatch` /
    `activation_capability_revoked` — mirror-fixed per §1, but
    the native code is what must show it here) and drops both
    halves; a second Confirm without fresh Review still
    refuses. PASS: specific code per change, not a grouped
    code. RETURN: per-change refusal code.
18. **(Terminal, I-3b) C6 consume-failure path.** Block the
    consume rename → warning event journaled, in-memory slot
    remains authority, NO refusal code, Live unaffected.
    PASS: warning event present; slot authority + Live
    unchanged; no code set by the consume helper. RETURN:
    warning event + mode before/after.
19. **(Terminal, I-3c) Unbound-install refusal.** Attempt
    Review with no observation source bound → refuses with
    `operating_source_unbound` → succeeds after Drive binding
    (ConfigureRuntime instantiation + marker via
    `AZReadClockProcessMarker` + Drive re-attempt while
    unbound). PASS: refusal code, then successful install
    after binding. RETURN: refusal code + binding evidence +
    install result.
20. **L1 proof-limit acknowledgment (record, not a run).**
    Record in the Windows return, verbatim in substance: the
    harness proves ONLY the pure seam (predicate, flip
    classification, trust parser, selector, Panel) plus the
    Tester-mode refusal of the production loader; it cannot
    execute `MQL_TESTER == 0` production Review, production
    `EffectiveLive`, the Apply activation branch, the preview
    builder output, the C6 rename, or the Drive latch. NO
    production-path proof claim may be made until items 7–19
    are performed AND recorded; a step that cannot be performed
    stays OPEN, not assumed. PASS: the acknowledgment is written
    in the return. RETURN: the acknowledgment + the per-item
    OPEN/DONE table for items 7–19.
21. **Deployment — bound configuration/economics/clock.**
    Terminal on the bound account; confirmed configuration
    matches the frozen build (build/reference); economics
    unchanged (risk 1000 USD/trade, TP 2.25R, structural SL,
    sweep/rejection BE, regional locks); clock status ready
    under the §3.6 selector (operating iff frame OR
    checkpoint, else legacy; no OR-fallback). PASS: all match;
    any mismatch refuses startup (checklist §2.2 codes).
    RETURN: binding/config/build match statement + clock
    branch + clock status + guard values confirmed unchanged
    (600/300/3000, 2000 ms).
22. **Deployment — one execution owner.** Single execution
    owner held with the current generation; no second owner,
    no stale generation. PASS: `Held()` true, generation
    current. RETURN: held boolean + generation sameness
    (counts/booleans only in shared returns).
23. **Deployment — migration state.** Migration phase is
    settled (`imported_observe` or `committed_native`, or no
    checkpoint) with no in-flight commit. PASS: settled phase
    observed. RETURN: phase + the explicit statement that
    activation does NOT grant operator Import/Commit and does
    NOT change the migration phase (O10, separate
    authorization, MT5 only).
24. **Deployment — installer/build identity.** Installer and
    build identity verified against the frozen closure
    (reference manifest + build/reference hashes match the
    closure items 1–4 ran on). PASS: identities match; a
    mismatch refuses startup per §2.2. RETURN: match statement
    + manifest/build references (hashes stay in the operator
    record).
25. **Deployment — N-3 serialization + P3 id-uniqueness
    (operator discipline).** One writer at a time owns the
    owner home; every publication via `stg.tmp` + rename;
    producer `id`/`evidence_id` unique per run (P5 receipt
    checked for reuse). PASS: procedure followed; any clobbered
    publication re-published via staging + rename, never
    written directly. RETURN: procedure confirmation + P5
    receipt reference. Note (review N-3): concurrent publication
    remains a live AVAILABILITY hole, not an authorization hole
    (a swapped file fails format/field checks and refuses) —
    accepted as a caveat, not fixed by code here.
26. **Monitor — actual launch + Observe-mode liveness
    (executable without a capability).** Launch the read-only
    monitor (monitor-only launcher) attached to the telemetry
    root; observe liveness: effective mode, release reason,
    and clock status updating per Drive. PASS: monitor runs,
    values update, and the monitor never activates, confirms,
    revokes, writes to the owner home, or places orders.
    RETURN: launcher command + telemetry root + observed
    updating values (mode/reason/clock branch) + the
    never-does confirmation.
27. **Monitor — activation-state liveness (O1–O8-gated).**
    Once items 7–19 run, observe the monitor tracking installed
    → latched → expired transitions with the specific codes,
    and the staged state showing `activation_not_confirmed`.
    PASS: transitions observed with matching codes. RETURN:
    transition log (states + codes + counts/timings only).
28. **Monitor — pre-expiry alert verified (O1–O8-gated).**
    Record the chosen `warn_before_seconds` threshold FIRST
    (operator choice, not a guard — §2.4), then, on a
    short-expiry test activation, observe the alert firing
    inside the threshold and the expiry flip to Observe at
    expiry with positions unmanaged except by broker-side
    protection (J4). PASS: alert observed before expiry; flip
    observed at expiry; operator response recorded (re-issue
    or accept Observe + manual management). RETURN: chosen
    threshold + alert evidence + flip evidence + operator
    response. Until O1–O8 exist, this item is OPEN and the
    alert is mirror-only (§2.4).

## 4. Acceptance-policy reconciliation

### 4.1 What this round verifies (exact)

- Design: ACCEPTED after redesign + re-review (Item 1
  re-review, ACCEPT WITH LIMITATIONS) — a design verdict, not
  a code verdict.
- Implementation (Item 2): ACCEPTED WITH LIMITATIONS (Item 2
  implementation review) — the limitations are §6 of this
  report, not waived by this item.
- This item: I-1 mirror fix (§1) + Python monitor/startup
  logic (§2) + this checklist and reconciliation. Registry
  401/3783 UNCHANGED (no native asserts added — §5.1).
- Targeted Python as run on Linux: 134 passed (§5.2). Full
  available Python as run on Linux: 1291 passed / 147 failed /
  183 errors / 35 skipped, all non-passing classified as
  environmental/pre-existing with the delta vs Item 2
  explained (§5.3) — NOT quotable as a pass.
- Scoped Ruff clean on all changed Python files (§5.4).
- The Item 2 review limitations disposition: I-1 FIXED by
  this item (§1); I-3 CLOSED as a plan by this item (the three
  missing terminal steps are checklist items 17–19); I-2 and
  L1 RIDE (see §4.2/§6) — they are closed only by the Windows
  terminal steps, not by anything in this item.

### 4.2 What this round does NOT verify (exact — nothing softened)

- Native compile/runtime on ANY closure — NOT RUN on Linux,
  never claimed otherwise. The Item 2 closure (401/3783) and
  this item's closure (same native code, Python-only changes)
  both await Windows items 1–6.
- True production-path behavior — the harness cannot execute
  `MQL_TESTER == 0`, so native Apply / RUL-L1 guard /
  preview-builder output / C6 rename / Drive latch proof is
  Python-only plus Windows manual steps still owed (items
  7–19, L1 item 20). No claim that native proves the Apply
  branch, the RUL-L1 guard, the preview builder, or the Drive
  latch may be made (I-2).
- Real Observe ≥ 2 server trading days + rollover + accepted
  setup — NOT done, NOT claimed.
- C1–C8 — NOT done, NOT claimed; trust pin EMPTY; no valid
  capability can be produced today, so the production loader
  would refuse every real attempt at the trust step today.
- Freeze / independent final review / release certificate —
  NOT done, NOT claimed. This item is not a review of the
  whole closure and not a certificate.
- Real installer/monitor runs (beyond the existing
  monitor-only scaffolding, never run for real) — NOT done,
  NOT claimed, except as specified in §2/§3 for Windows.
- Real Telegram send — NOT done, NOT claimed, NOT authorized
  (separate permission required).
- The §7 scratch diagnostic repair/rerun and any callback-bound
  ratification — DEFERRED per steering, NOT done, NOT claimed;
  the ~25–26 s synthetic-fixture callback latency remains an
  open diagnostic item, and the unratified 30000 ms
  fixture-only bound remains unratified.

### 4.3 What remains USER-ONLY (exact)

- O9 explicit activation decision: producer-side
  `request_activation` (`activate_live` +
  `operator_confirmed is True`) AND in-terminal Panel
  Review→Confirm for activation. No code makes this decision.
- Trust ceremony material O1–O8, including the pin (still
  EMPTY): reviewer identity (C1), key fingerprint via a second
  channel (C2), out-of-bundle trust decision record (C3), pin
  into reviewed verifier source (C4), second-channel pin
  verification + fresh trust record over the FINAL FROZEN tree
  (C5), dependency pin audit (C6), fresh certification only
  with the current approved record and a review signed by the
  pinned key within 90 days (C7), revocation procedure
  including demonstrated stale-copy refusal (C8).
- O15 at activation time: trust-file provisioning from the C5
  record via the second channel AND the Confirm-time
  character-for-character FULL-hash comparison + attestation.
  Without the comparison, Confirm is anti-automation only,
  not anti-forgery.
- Operator Import/Commit for migration (O10, MT5 only,
  separate authorization) — activation does not grant it.
- Live decision itself (going Live after all of the above) —
  implementing the path is NOT enabling Live.
- Acceptance-policy decision O12: whether ≥ 2 server trading
  days + rollover + accepted setup remain preconditions, are
  waived by explicit user decision, or are replaced — recorded
  honestly with the decision-maker named. Until that decision
  is recorded, the honest description is: "Live mode has not
  been accepted as validated; Observe acceptance evidence
  outstanding." This item does not pre-decide O12.
- Windows/MT5 verification O14 (checklist §3, items 1–6 at
  minimum, items 7–28 in full before any production-path or
  Live claim).

### 4.4 The steering, recorded accurately

User's words: "ko cần phải quá chặt chẽ nếu các function cơ
bản đã hoạt động thì tôi ưu tiên là sẽ live và monitor trước"
— "no need to be too strict; if the basic functions work, I
prioritize going live and monitoring first." The decision it
actually changes: diagnostic strictness/priority ONLY — the
§7 scratch diagnostic repair/rerun is deferred, the proposed
30000 ms fixture-only callback bound is NOT a precondition,
and no further diagnostic-package round is required before the
activation interface. The decision it does NOT change: the
trust chain (without O4/O5/O7 no valid capability can be
produced except by fabrication, which is forbidden), the build
binding, any guard (600/300/3000, 2000 ms, renewal-before-
adoption, Timer-only refresh), O9, O12, or any old gate. The
steering is a priority decision about diagnostics, not a waiver
of trust, Observe, or acceptance evidence, and it must never be
quoted as one.

### 4.5 Triage of each carried design item for its ACTUAL impact on the activation path

- **Operating-home lineage / policy-2 — AFFECTS activation,
  with a stated mitigation (does NOT block the activation
  interface).** Lineage (operating frame/checkpoint) selects
  the clock branch (frame OR checkpoint → operating, else
  legacy), and committed policy authority is what the
  operating clock authorization checks. If lineage is
  unadopted or policy-2 authority is unconfirmed,
  `ClockAuthorized` fails and `EffectiveLive` is false — the
  activation loader/install still work, but Live evaluation
  refuses. Mitigation: Timer adoption + policy confirmation
  BEFORE activation (checklist items 7, 21); the monitor
  displays the selected branch + clock code so the failure is
  visible, never silent. Failure mode is fail-closed Observe,
  never silent Live.
- **Legacy acquisition — AFFECTS activation (evaluation only),
  with a stated mitigation (does NOT block the activation
  interface).** Legacy acquisition supplies the legacy-branch
  clock; when operating is not selected, Live requires legacy
  authorization, and acquisition failure → Observe. Mitigation:
  the mode-selected (never fallback, never OR) selector —
  a legacy failure never vetoes an operating authorization and
  an operating failure is never rescued by a legacy clock.
  The activation loader, staging, Confirm, latch, and predicate
  shape are unchanged by legacy acquisition behavior.
- **Latch Q1–Q3 / L6–L7 (carried general latch questions) —
  UNRELATED to activation authorization as implemented, and
  CARRIED.** No evidence in the Item 2 closure ties those
  questions to the activation predicate's inputs: the
  activation revocation latch is specified independently
  (T4/E7 + RUL-L1: first Drive observing a flip while a slot
  is installed clears the slot and latches for the process;
  restore never re-enables; only fresh P3 + C1–C3 or restart
  clears) and is implemented as its own flag
  (`m_production_latched`), not by reading older latch state.
  The carried questions remain open for the general latch
  design. Re-check condition, stated now so it is not lost:
  any future change to general latch semantics must re-check
  interaction with `m_production_latched` before it can be
  claimed activation-safe.
- **768 / stored-head / 48 h budget — UNRELATED to activation
  as implemented, and CARRIED.** These are clock/service
  capacity and coverage-budget design decisions (stored-head
  limit, 48 h budget). They change no activation input: the
  loader, staging, Confirm, latch, and predicate do not read
  them. Noted fail-closed interaction only: if the operating
  service hits the cap/budget, clock authorization fails and
  evaluation is Observe, never silent Live — so a Windows
  symptom of "activation installed but Live false with a clock
  code" should check capacity/budget before suspecting the
  activation path.
- **Operating-home recovery (refused fail-closed) —
  PRESERVED, affects only as a fail-closed clock input.**
  Recovery refusal leaves the clock unready → Observe. No
  change by this item; recovery is never loosened to rescue an
  activation.

## 5. Files changed, registry, and tests

### 5.1 Files changed (this item only; no native file touched)

| File | Change |
|---|---|
| `src/az03_native/activation.py` | I-1 fix only (§1.2): `confirm()` per-field specific codes, lines 626–695. Dormant reader, trust parser, predicate, review path: untouched. |
| `tests/test_az03_native_activation_production.py` | Binding expectation corrected (§1.2); revalidation cases extended; closure test extended to probe Confirm + the missed Review paths. |
| `src/az03_native/monitor_activation.py` | NEW (374 lines): `sanitize_diagnostic`, `activation_state`, `clock_health`, `pre_expiry_alert`, `monitor_view`, `validate_startup` (§2). |
| `tests/test_az03_native_monitor_activation.py` | NEW (276 lines, 9 tests): state matrix, clock guards/boundaries, pre-expiry threshold, sanitizer, view sanitization, Observe default reason, startup refuse/warn/ok decisions. |
| This report | `docs/handoffs/2026-10-28-az03-native/continuation/round29-item3-monitor-policy-report.md`. |

- Registry: UNCHANGED — controller 401 / total 3783 (verified
  from `mt5/Tests/AZ03/suites.json`: controller 401, sum over
  all 22 suites 3783). Derivation: no native assert was added,
  removed, or renamed by this item, so 344 + 57 = 401 and
  3726 + 57 = 3783 from Item 2 stand as-is. The registry value
  remains a PREDICTION until the Windows matrix observes 401
  (checklist item 4).
- Self-check of the new code against the spec (not a review):
  guard constants 2000/3000 match design §1.4; refusal codes
  in `validate_startup` are all pre-existing codes (no new code
  minted — the one new-looking label,
  `activation_not_confirmed:health_reason_only`, is explicitly
  a health-reason label with an empty `code` field, never a
  raised code); migration phases match Migration.mqh; the
  monitor view emits no identifiers (tested, §2.3). This
  self-check is NOT an independent review — Item 3 review
  (part of Task D's gate) still owes its own verdict.

### 5.2 Targeted Python — 134 passed, 0 failed

Run with `TMPDIR` redirected to workspace disk (`/tmp` on this
machine is a 512M tmpfs at 100% — see Item 2 report §4.3, same
condition here):

| File | Result |
|---|---|
| `tests/test_az03_native_activation.py` (dormant + pins) | 25 passed |
| `tests/test_az03_native_activation_production.py` (production mirrors, incl. I-1 fix) | 33 passed |
| `tests/test_az03_native_controller_p4_diag.py` | 6 passed |
| `tests/test_az03_native_certificate.py` | 61 passed |
| `tests/test_az03_native_monitor_activation.py` (NEW) | 9 passed |
| **Targeted total** | **134 passed** |

### 5.3 Full available Python — 1291 passed / 147 failed / 183 errors / 35 skipped (NOT a pass)

- Run with `--continue-on-collection-errors` (without it,
  pytest interrupts at collection on this machine's 161
  collection-error files). Full log:
  `~/workspace/tmp-pytest/item3_full_run.log` (kept as
  evidence; per-run pytest dirs cleaned).
- Composition of the 183 errors: 161 collection errors
  (pre-existing environment gaps: missing `backtesting`,
  `dotenv`, `cross_asset_sources` and similar imports — the
  same bucket Item 2 reported) + 22 runtime errors (the same
  runtime-error count Item 2 reported).
- Delta vs Item 2 (1265 / 117 / 22 / 35), explained, not
  hidden: +26 passed = 9 new monitor tests + 17 tests from
  `test_cross_asset_strategy_transfer.py` that collected in
  the full-run context (its imports resolve only when earlier
  test files have run — standalone it still collection-errors
  on import, as in Item 2's run); +30 failed = exactly the 30
  runtime failures of that same file in the full-run context.
  The file's imports are research modules
  (`cross_asset_sources`, `cross_asset_strategy_catalog`, …),
  none of which touches activation or monitor code — the
  difference is test-order-dependent collection, not a
  regression from this item.
- Classification of the non-passing set: every FAILED/ERROR
  line was swept for activation/monitor/suites/controller/
  registry names. The ONLY activation-named failures are the
  same two Observe tests Item 2's reviewer already classified
  (`test_certificate_pending_bundle_still_refuses_activation`,
  `test_clock_gate_and_activation_require_now_server`), and I
  confirmed both still fail inside the `matching_bundle` /
  reference-fixture helper on the missing reference fixture —
  the missing-reference-fixture bucket, not activation logic.
  No FAILED/ERROR line names `monitor_activation`,
  `activation_production`, `controller_p4`, `suites.json`, or
  the registry totals. `tests/test_monitor.py` collection-errors
  on import (pre-existing, unrelated to the new
  `monitor_activation` module — different file, and the new
  module's own tests pass). Remaining failures sit in the
  known environmental buckets (migration-input, missing
  reference fixture, lazy `backtesting` imports, Windows-only
  runner/installer tests, missing checkout fixture, and the
  cross-asset order-dependent set above). This run is NOT
  quotable as a pass, and no failure was reclassified as
  "expected" to fit — each was classified by its error text
  or file.

### 5.4 Ruff — clean (scoped)

- `ruff check` (0.17.3, via `python3 -m ruff`) on the four
  touched Python files (`src/az03_native/activation.py`,
  `src/az03_native/monitor_activation.py`,
  `tests/test_az03_native_activation_production.py`,
  `tests/test_az03_native_monitor_activation.py`):
  **All checks passed** (one initial F401 unused-import finding
  in the new monitor test was fixed by removing the unused
  import; no logic changed, and the targeted suite was re-run
  green afterwards).

### 5.5 Native — NOT RUN (stated, not claimed)

- Native suites can NEVER run on this Linux machine (no
  MT5/MetaEditor). No native file was changed, so no new
  native assert exists to be uncompiled — but the 57 Item 2
  native asserts remain UNCOMPILED here, exactly as in Item 2.
  Nothing in §5.2–§5.4 is compile proof.

## 6. What was NOT done, left out, or carried (explicit)

- **I-2 RIDES (not closed by this item).** Native Apply /
  RUL-L1 / preview-builder / Drive-latch proof remains
  Python-only + code review. Closes ONLY by Windows checklist
  items 7–19 + item 20 acknowledgment. No native test can
  close it under the Tester harness (production branch
  unreachable there; staged slot private with no setter).
- **L1 RIDES (not closed by this item).** Production-path
  proof limits (§3 item 20) govern every Live/production-path
  claim until items 7–19 are performed and recorded.
- **L2 RIDES as a Windows watch item** (checklist item 6).
- **L3 RIDES as operator discipline** (checklist item 25:
  N-3 serialization, P3 id-uniqueness).
- **M-1 (Apply mutates the slot before the journal commit,
  poison-gated, near-infallible residual) — NOT fixed here.**
  It needs a separately reviewed change (defer mutation until
  after `Commit`, or clear the slot on post-install failure),
  not a silent fold into Item 3. Carried.
- **M-2 (ReviewFile supersede leaves a stale Controller staged
  slot; misleading `activation_not_confirmed` release reason) —
  NOT fixed here.** Small separately reviewed fix (drop the
  Controller staged half on ReviewFile supersede, or scope the
  release reason to Panel-pending stages). Carried. Note the
  interaction with this item: the monitor view reports
  `staged` from the Controller slot, so until M-2 is fixed the
  monitor can show a staged state the Panel no longer shows —
  the Windows lane should confirm the release reason matches
  the Panel state during item 27.
- **M-3 (stale Activation.mqh header comments stating the file
  is not included / never called / wiring is a future step) —
  NOT fixed here.** Documentation drift only; the production
  layer below the header carries its own accurate ROUND29
  comment. Carried — and this item deliberately did not touch
  the native header, since only the I-1 mirror fix was
  authorized as a behavior change and header fixes belong with
  a native touch that gets its own review.
- **M-4 (derivation-comment typo "confirm 400" should be 401,
  `tests/test_az03_native_activation.py:349`) — NOT fixed
  here.** Comment-only; the asserted value is 401. This item
  did not touch that file, and the Item 2 reviewer's rule
  ("fix with any touch to that file") does not trigger.
  Carried.
- **M-5 (Python trust parser stricter than the dormant reader
  on multi-CR lines, fail-closed) — no action**, per the
  review: do not "fix" it by loosening the trust parser.
- **M-6 (Panel preview fallback, production-unreachable) — no
  action.**
- **No file I could not change for a task reason:** every file
  this task authorized was changed. Files deliberately NOT
  changed: all native MQL5 files (no native change authorized
  or needed — monitor logic is Python-side, and a native
  monitor helper would have added registry/compile risk for no
  terminal benefit); `tests/test_az03_native_activation.py`
  (M-4 lives there; untouched per above).
- **§7 scratch diagnostic repair/rerun — DEFERRED, not worked,
  not a precondition** (steering, §4.4).
- **No push was made or attempted** (not pre-authorized for
  ROUND29 Item 3). The next push decision belongs to the
  coordinator/Task D gate after independent Item 3 review.

## 7. Honesty statement

- Live is DISABLED. Implementing the activation path (Item 2)
  and the monitor/startup flow (this item) is NOT enabling
  Live: without O1–O8 there is no pinned key, no approved trust
  record, and no passed certificate, so no valid capability can
  be produced at all.
- No Observe, signing, or certificate evidence was created,
  and none is claimed. The user steering changed diagnostic
  strictness/priority only (§4.4); it did not waive the trust
  chain, the build binding, or any guard, and it is not
  reported as doing so.
- Linux code review and Python mirrors are not native proof,
  not Windows proof, and not release certification. The next
  claim about this closure that may use the word "proved" must
  cite Windows/MT5 evidence from §3.
- An independent reviewer will examine this work next (Item 3
  review is part of Task D's gate, not a separate round). The
  reviewer should check, in particular: the I-1 reorder
  against native `Apply` (§1), the startup refuse/warn table
  against existing codes (§2.2), the NONSECRET property of
  every monitor output (§2.3), and whether checklist §3
  states a pass criterion + return evidence for every item
  the task required (compile-first, matrix/proof/Python,
  Tester-unchanged + D1, 401/97, latch steps a–j, I-3 steps
  k–m, L1 limits, deployment/monitor items).
