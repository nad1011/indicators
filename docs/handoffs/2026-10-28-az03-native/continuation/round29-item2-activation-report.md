# ROUND29 Item 2 — Production activation implementation report (CODE ONLY, NO PUSH)

**Status: CODE ONLY. No push. Live stays DISABLED. Native suites
NOT RUN on Linux (this machine has no MT5/MetaEditor/PowerShell/
Wine/runner/private state), and nothing here claims native compile
or runtime proof. The Python mirrors below are executable on Linux;
they are never presented as native/Windows/MT5 proof or as release
certification. No key, reviewer identity, signature, certificate,
trust pin, or activation evidence was created, pinned, or written
into the tree; the production trust pin stays EMPTY.**

- Base tree: `~/workspace/az03/f6c64e1/` (remote head `f6c64e1`,
  branch `feature/az03-native-mql5`, repo `nad1011/indicators`).
  Older trees were not touched.
- Specification implemented: the revised
  `round29-item1-activation-design.md` (2026-11-02 revision), as
  bound by the independent re-review
  `round29-item1-design-rereview.md` (verdict ACCEPT WITH
  LIMITATIONS). Where the design text and the re-review disagree,
  the re-review ruling wins (§5 of this report lists the one
  tension found and how it was resolved).
- What this item does NOT do: no production entry, no production
  EA attach, no order (no evaluation-account test order is
  authorized), no migration commit, no real Telegram send, no
  §7 scratch repair/rerun (DEFERRED per steering), no guard
  loosening, no registry lowering, no native Ed25519, no producer
  crypto, no producer key pair or signature field.
- Overall project status stays
  `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`. Old gates are NOT
  complete and are NOT claimed: real Observe ≥ 2 server trading
  days + rollover + accepted setup, C1–C8, freeze/review/
  certificate, installer/monitor runs, Telegram, native proof,
  Live enablement, migration commit — all still outstanding
  (design §9 / re-review §6 O1–O15).

## 1. Production activation interface AS IMPLEMENTED

### 1.1 Producer / consumer split (design §3.1–§3.2, D2)

- Producer: UNCHANGED — the existing offline pinned Python
  verifier chain only (`evaluate_review` / `check_activation_inputs`
  / `request_activation`). No producer code was changed, no new
  producer crypto was added, no producer key or signature field
  was invented. Producer id/evidence_id rules
  (`[A-Za-z0-9_-]+`, length 1–128, unique per run) are an
  operator-procedure rule (P3/P5 run receipt); the loader
  enforces the alphabet/length half (see §1.3) and the re-review
  R-7 residual stands: the loader cannot detect reuse against
  unknown past runs (procedural detection via the P5 receipt).
- Consumer: the new EA production loader + Panel flow below.
  The EA verifies NO signature and must never claim to (J1).

### 1.2 Trust file (design §3.2 T1–T4)

- Exact basename `activation-trust.txt` in the owner directory
  under `FILE_COMMON`; format `az03-activation-trust-v1`, then
  exactly one `verifier_source_sha256=<lowercase hex64>` line,
  then zero or more `revoked_key_id=` / `revoked_capability_id=`
  lines; no other fields; no blank line other than the final
  line terminator. Ordering refuses: revoked before verifier,
  second verifier, or any non-revoked line after the verifier
  refuses as `activation_trust_malformed`. Duplicate revoked ids
  are SET semantics (union, duplicates ignored, never an error).
- Whitespace (ruling N-4): the trust loader mirrors the
  capability reader EXACTLY — a single trailing CR per line is
  stripped, nothing else is trimmed; any other whitespace stays
  part of the value and fails the hex64 / non-empty checks.
- Native: `AZActivationParseTrust` in
  `mt5/Include/AZ03/Activation.mqh`. Python mirror:
  `parse_trust` in `src/az03_native/activation.py`.
- The approved hash NEVER comes from the capability file (T1):
  the loader passes the trust file's hash as the expected value
  to the existing reader; an empty expected hash refuses as
  `activation_trust_missing` (existing reader behaviour).
- Re-read point: ONCE PER DRIVE, before the first
  `EffectiveLive` evaluation of that Drive
  (`CAZController::RefreshProductionTrust`, called from `Drive`
  after `ConfigureRuntime` and the binding re-attempt). Revocation
  latency is therefore ONE DRIVE. The re-read never fails Drive:
  with no slot installed any trust state is harmless and never
  latches (pre-activation restore/absence/malformation).

### 1.3 Production loader — operator Panel Review ONLY (design §3.3 C1–C2)

- Trigger (N-2 route): the operator Panel **ReviewActivation**
  button ONLY. The EA never polls, never auto-loads, never
  file-watches. The loader reads ONLY the exact basename
  `activation-capability.txt` from the owner directory under
  `FILE_COMMON`; `stg.tmp` and
  `activation-capability.consumed*` are ignored (the reader
  helper takes an exact basename and is never passed those
  names). The route is DISTINCT from `ReviewFile`:
  `ReviewFile` reads `inputs/<leaf>` under an `az03-control-v1`
  wrapper and has no activation case; routing activation through
  it would contradict C1 and is forbidden — the Panel
  `ChartEvent` branch for `ReviewActivation` stages nothing
  itself, it marks the request and the Controller runs the C1
  loader (`CAZController::ReviewProductionActivation`).
- Validation order in the loader (design C2, existing reader
  untouched in order/codes): (1) Tester mode →
  `activation_mode_mismatch` (production loader MUST NOT run in
  Tester; narrowed per J7 — the vacuous "Tester install in
  production" half is deleted because
  `InstallActivationEvidence` already refuses outside Tester);
  (2) ownership held, else `owner_not_held`; (3) trust presence
  (`activation_trust_missing`) and parse
  (`activation_trust_malformed`); (4) existing
  `AZActivationValidateCapability` with live expected values
  (envelope binding, confirmed config id/version, `m_build` /
  `m_reference`, owner generation, trust verifier hash, trust
  revoked-key list, account server epoch) in the existing check
  order with the existing codes; (5) capability-id revocation →
  `activation_capability_revoked` (new code; the existing reader
  covers revoked KEYS only); (6) id/evidence_id form
  (`[A-Za-z0-9_-]+`, 1–128) → `activation_capability_malformed`,
  BEFORE staging and BEFORE any C6 rename; (7) 7-day window
  (`expires_server - now_server ≤ 604800`, account server epoch
  at install) → `activation_validity_window`; (8) observation
  source bound (`ObservationSourceBound()`) →
  `operating_source_unbound`; (9) already active →
  `activation_already_active` until explicit Revoke.
- An empty id never reaches step (6): the existing reader
  refuses it first as `activation_capability_missing_field`
  (unchanged order — the Python test pins this explicitly).

### 1.4 Staging, Panel wiring, Confirm (design §3.3 C3/C7)

- Staging grants nothing: `EffectiveLive` is false while
  staged-but-unconfirmed, and the release health reason is
  `activation_not_confirmed` — HEALTH REASON ONLY, never raised
  as a refusal code (verified by grep: no `AZFail` with that
  code exists anywhere in the tree).
- Hybrid carrier: Panel half = NEW `AZControlRequest` field
  `activation_id` (string, lookup key only — the capability
  payload never travels in the Panel request struct); Controller
  half = Controller-side staged slot
  (`AZStagedActivation`: full validated capability + trust
  snapshot + compared full verifier hash + `latched_at_stage` +
  staged server epoch). Stage writes both halves (Panel first,
  then the slot; a Panel failure writes no slot). Confirm
  (`Apply`) looks the slot up BY the Panel request's
  `activation_id`; a mismatch (no slot, or slot id != request
  `activation_id`) refuses with the EXISTING Apply-guard code
  `control_unconfirmed_or_expired` and drops both halves.
  Cancel drops both halves (Panel `Cancel` + Controller
  `ChartEvent` Cancel handling + `Controller::Stage` supersede
  rule: any new non-revoke stage drops a staged activation).
  Restart clears both halves (process memory only, never
  persisted). A direct `Controller::Stage` with action
  `activation` is refused (`panel_request` — activation staging
  requires Panel ReviewActivation), so no half-stage can be
  created by the direct path.
- Panel actions: `activation` and `activation_revoke`, added to
  the Panel `Stage` allowlist and to the `Apply` dispatch. No
  other activation action string was invented.
- Preview builder: built at Stage time by the Controller from
  the staged slot (never from the file), carried in the new
  `AZControlRequest.activation_preview` field, and displayed
  verbatim by the Panel. Fields: capability id, evidence_id,
  binding (server/login/symbol/magic), config id/version,
  build/reference first-16 prefixes, owner generation,
  `expires_server` (epoch + readable server time), review key
  id, the FULL 64-hex verifier hash (never truncated anywhere),
  revoked-key and revoked-capability counts, the 7-day window
  result (window seconds, must be ≤ 604800), and the instruction
  line "COMPARE the full verifier hash character-for-character
  against the independently obtained C5 record before Confirm;
  Confirm attests to that comparison."
- `Apply` branch for `activation`, placed AFTER the generic
  guard (which already enforces `expires_server ==
  confirmed_server + 60`, server within
  `[confirmed_server, expires_server]`, `m_owner.Held()`,
  `request.confirmed`, binding match): it revalidates the staged
  slot against live state (binding/config/build/reference/
  generation/expiry/window/revocation/trust/latch/source/id —
  each failure with its specific code, dropping both halves),
  installs into the C4 production slot, journals the C5 event
  (capability id, evidence_id, binding, config, build/reference
  first-16 prefixes, FULL verifier hash, owner generation,
  `expires_server`, review key id, and
  `trust_comparison_attested=true` with the compared full hash),
  and clears both staging halves. The generic guard itself, on
  failure for an `activation` request, also drops the Controller
  staged half (the Panel half is already consumed by Confirm).
  Staged lifetime is 60 s, server epoch (Panel's existing
  staged-request lifetime; a Confirm after the window refuses
  via the Panel Confirm window and drops staging).
- Revoke dispatch (`activation_revoke`): stageable and
  confirmable WITHOUT any staged capability pending (Stage
  accepts it with `binding` only; the preview names the
  currently active activation id, or "none active"). Confirm →
  `Apply` branch clears the C4 slot immediately (same Drive),
  drops any staged capability (both halves), journals a revoke
  event, and does NOT set the latch — and does NOT clear a
  latched flag either (E7). With no activation active, Revoke
  is a journaled no-op success, never an error.

### 1.5 Storage, latch, expiry/revocation (design §3.3 C4–C6, §3.4 E1–E7)

- Storage: NEW SEPARATE in-memory slot
  (`m_production_activation` + `m_production_latched` /
  `m_production_latch_reason`), never shared with the Tester-only
  `m_activation` slot; the Tester install path never writes to
  the production slot and vice versa. Process-lifetime memory
  ONLY: never written to the journal, state file, owner
  directory, or any persistent file; never restored on
  `Init`/restart (explicitly cleared in `Shutdown`). No
  auto-renewal; no renewal-by-file-replacement while active
  (`activation_already_active` forces an explicit Revoke first).
- Latch (R-2, E7): the first Drive observing, while a slot is
  installed, a key revocation, capability revocation,
  verifier-hash change, trust absence, trust malformation, or a
  SINGLE failed re-read (read-error decision: latches exactly
  like a revocation, distinguished ONLY in the health reason)
  (a) flips to Observe with the specific flip code, (b) CLEARS
  the slot in the same Drive, and (c) sets the process-lifetime
  latch. Restoring a trust file NEVER re-enables a latched slot
  (not even byte-identical). The latch is cleared ONLY by (a) a
  fresh P3 + C1–C3 install that fully validates, or (b) process
  restart (slot + latch together, leaving Observe). It is NEVER
  cleared by trust restoration, by a Drive re-read, by Revoke,
  or by time. Explicit Revoke does NOT set it.
- RUL-L1 (binding, re-review §5): "revalidates … latch" in C3/C7
  means refuse and drop both halves IF AND ONLY IF the latch
  state CHANGED since staging. Implementation: the staged slot
  records `latched_at_stage`; `Apply` refuses with
  `control_unconfirmed_or_expired` when
  `m_production_latched != latched_at_stage`. A fresh install
  staged WHILE latched is the E7(a) clearing path: its Confirm,
  on full validation, installs the new confirmed slot and
  CLEARS the latch. The restrictive reading (refuse any Confirm
  while latched) is NOT implemented — it is forbidden by the
  ruling. See §5 for the reachability analysis of the
  latch-change guard.
- Expiry (E1–E3): `server_epoch < expires_server` checked at
  install AND every evaluation, no grace, no rounding, no
  auto-renewal. At the first evaluation where
  `server_epoch >= expires_server`, the mode flips to Observe
  with reason `activation_capability_expired` (journaled via
  the release health path; no new Live intents). Expiry does
  NOT force-close positions, does NOT cancel already-sent
  SL/TP/BE instructions, does NOT delete journal/ledger state.
  Operator duty (J4) stands: after a flip, open positions are
  unmanaged except by broker-side protection until the operator
  re-activates or manages them manually; the monitor's
  pre-expiry alert (design §3.7 step 8) is the mitigation.
- File consumption (C6): on successful Confirm, AFTER the tail
  journal commit succeeds, the EA renames
  `activation-capability.txt` to
  `activation-capability.consumed-<id>.txt` in the same owner
  directory (best-effort; the loader-validated id, matching
  `[A-Za-z0-9_-]+` 1–128, makes separator/path-escape/drive
  injection impossible in the target name). If the rename
  fails, installation still stands (authority is the in-memory
  slot) but a warning event IS journaled (second commit; its
  failure poisons, exactly like a failed migration publication).
  A consume failure is NOT a refusal and sets NO refusal code
  (the consume helper deliberately sets no `AZError` code).
  The consumed file is NEVER re-read (C1 reads only the exact
  basename).

### 1.6 EffectiveLive — mode-disjoint predicate (design §3.5)

- Mode is determined FIRST by `MQLInfoInteger(MQL_TESTER)` at
  evaluation time — never by a flag, input, file, or stored mode.
- Tester branch: every Tester gate conjunct preserved verbatim
  (`AZ03-Test/` root, Tester `m_activation` slot, binding/
  config/build/reference/generation/expiry/requested Live/
  confirmed/runtime/waiting/connected/poisoned). The clock
  element is the corrected `ClockAuthorized` selector (see §5,
  deviation D1 — the re-review's R-1 explicitly requires
  replacing the legacy-only call at old Controller.mqh:191).
  Production state (slot, trust, latch, staged) is ignored in
  Tester mode. `InstallActivationEvidence` is UNCHANGED and
  stays Tester-only (still refuses outside Tester with
  `release_producer_unavailable`).
- Production branch (`MQL_TESTER == 0`): true ONLY if every
  conjunct holds — installed confirmed production slot,
  verified, non-empty id/evidence_id matching the id rule, NOT
  latched, binding == envelope binding, config id/version ==
  confirmed config, build == `m_build`, reference ==
  `m_reference`, owner generation == current generation AND
  owner held, `server_epoch < expires_server`, review key NOT
  in the current revoked-key list, capability id NOT in the
  current revoked-capability list, trust file present,
  well-formed, verifier == capability verifier, requested_mode
  == "Live", configuration confirmed, runtime ready, NOT
  waiting, account connected, NOT poisoned, `ClockAuthorized`
  (§1.7), and pure observable-state account checks (runtime
  ready, account connected, not waiting, envelope binding ==
  confirmed configuration binding, account currency USD when
  known, margin mode retail hedging when identity known).
  Bootstrap and ConfigureRuntime are NEVER called from inside
  `EffectiveLive` (explicit ban, design R-8c): they are
  procedures with side effects, and the predicate checks only
  state already present in the EA.
- The production predicate is implemented as a PURE function,
  `AZProductionLiveEvaluate` (Activation.mqh), taking explicit
  inputs including the clock result (`clock_ok` + `clock_code`)
  from `ClockAuthorized`. The Controller computes every input
  from live state. This seam exists so the Tester harness can
  execute production-shaped evaluations (the harness runs with
  `MQL_TESTER != 0`, so the production branch itself can never
  execute under the harness — see §5, limitation L1). The
  Python mirror implements the same function field for field,
  including reason order.
- Health: when not Live in production, the release component
  reason is the SPECIFIC failing code (expiry, revocation,
  latch, trust, clock, binding, …), never a generic "observe"
  mask; `observe_release_pending` remains only as the
  pre-activation default (no slot, no Live request, not-ready
  account) and as the staged-health override below. While
  staged-but-unconfirmed, the release reason is
  `activation_not_confirmed` (health only).

### 1.7 Clock selector and observation-source binding (design §3.6, §3.3 C8)

- Single selector, `AZClockBranchOperating`: operating-branch
  iff `AZServiceHasOperating(m_service) OR m_operating_present`,
  else legacy. Conformed at ALL FOUR sites via the single
  helper `CAZController::ClockAuthorized`: `EffectiveLive`,
  `RefreshReadiness`'s live-clock computation, `Reconcile`'s
  read-only check, and `Drive`'s clock status (including
  conforming Drive's Status clock-id expression to the same
  selector: operating-selected → `m_service.lease.id`, else
  `m_service.clock_proof_id`). Failure in the selected branch
  refuses with THAT branch's code; there is NO OR-fallback.
  A v1 snapshot CANNOT deselect operating once a checkpoint
  exists (the checkpoint alone holds the branch); the operating
  branch then refuses with `operating_service_source`.
- `RefreshReadiness` telemetry mapping (R-8b): by SELECTED
  branch through the SAME fields — operating-selected →
  `live_clock_id = m_service.lease.id`,
  `live_clock_expires_server = m_service.lease.expires_server`;
  legacy-selected → `m_service.clock_proof_id` /
  `m_service.clock_expires_server`. Set only on
  `ClockAuthorized` success; left empty/zero on failure, with
  the health reason naming the failing clock code. No separate
  field was introduced.
- `MappedNow` (Controller.mqh:77–89) is UNCHANGED, per R2 scope:
  R2's "NEVER a substitute" means NEVER inside
  `ClockAuthorized`, nowhere else. Entry eligibility still
  requires `EffectiveLive`, which under the corrected selector
  fails in the pre-adoption case — so the `MappedNow` fallback
  is not a Live gate.
- Observation-source binding (C8): the Controller instantiates
  the native `SymbolInfoTick` provider
  (`CAZNativeClockObservationSource`, member
  `m_clock_observation_source`) in `ConfigureRuntime`, AFTER
  configuration confirmation and binding match (NOT in `Init`,
  which only sets `m_build`/`m_reference`). Steps in order:
  (1) `provider.Configure(envelope binding)`; (2) marker via
  `AZReadClockProcessMarker` from `clock-process.bin`;
  (3) `provider.SetMarker(marker)`; (4)
  `m_clock_runtime.ConfigureObservationSource(provider)`. A
  binding failure at `ConfigureRuntime` is NOT fatal to EA
  startup (the EA continues in Observe); the Controller
  re-attempts steps (2)–(4) on each subsequent Drive while
  unbound and no production slot is installed, and production
  install refuses with `operating_source_unbound` until
  `ObservationSourceBound()` is true. A harness-only
  `SetBoundQuote` quote can NEVER satisfy this check. Guards
  unchanged (600/300/3000, 2000 ms agreement,
  renewal-before-adoption refusal, Timer-only same-offset
  refresh).

### 1.8 Atomic publication and serialization (design §3.1 P3, §3.2 T2, ruling N-3)

- BOTH files (capability and trust) are published ONLY via
  `stg.tmp` in the same directory + rename, per
  `AZPublishStagingPath` / `AZPublishCommittedFile`; the loader
  reads only the exact basenames and ignores any `stg.tmp`.
  A direct copy or direct write into a final basename is
  FORBIDDEN (an EA loader reading mid-copy would see a torn
  file); a torn final-basename read is impossible under rename
  publication, and a torn staging read is ignored by
  construction.
- Serialization (N-3): capability publication (P3), trust
  publication (T2), and the EA's own committed publications
  (e.g. `clock-process.bin` / `clock-challenge.bin`) all stage
  through the SAME fixed `stg.tmp` in the same owner directory,
  so publications MUST be serialized. This is an operator
  procedure (design §3.7 sequence: producer run, then trust
  provisioning, then Panel Review — sequential, one writer at
  a time owns the home), documented in the production-layer
  header comment in Activation.mqh. A clobbered publication
  MUST be re-published through `stg.tmp` + rename, never
  written directly into the final basename. A clobber outcome
  is fail-closed (a swapped file fails its first-line/format/
  field checks and refuses); it can never authorize, since the
  formats differ and all validations run. No code change was
  needed for serialization itself; if the Windows lane finds
  an overlapping writer, that is a new item, not a silent fix.

### 1.9 Refusal-code closure (design §3.8)

- New codes used (exactly the ratified set, no others):
  `activation_mode_mismatch` (production loader in Tester
  ONLY), `activation_trust_malformed`, `activation_capability_revoked`,
  `activation_already_active`, `operating_source_unbound`,
  `activation_validity_window`. `activation_not_confirmed`
  is HEALTH REASON ONLY. The one additional code used for the
  activation_id mismatch, `control_unconfirmed_or_expired`, is
  an EXISTING Apply-guard code, not a new code. Every refusal
  path names a code from the §3.8 table; the Python test
  `test_no_new_refusal_code_beyond_the_ratified_set` collects
  every code the production mirror can return and asserts the
  subset (and that `activation_not_confirmed` never appears as
  a refusal code).

### 1.10 What was NOT changed (preservation)

- Tester predicate conjuncts, Tester install path, existing
  reader check order/codes, economics/SL/TP/BE code (TP 2.25R,
  structural SL, sweep/rejection BE, regional one-fill/
  new-structure locks, sent-token preservation), risk sizing
  (1000 USD price loss per trade = 1% of original 100000 USD,
  costs separate), aggregate exposure/margin, daily (0.03)
  and total-loss (90000, buffer 200) protections, operating-home
  recovery (refused fail-closed), latch Q1–Q3/L6–L7,
  768/stored-head/48 h budget, migration phase logic
  (`committed_native` untouched, Observe-only), Telegram (OFF).
  No guard value changed (600/300/3000/2000, lease span 600 s,
  renewal 300 s, offsets 7200/10800 only).

## 2. Files changed

| File | Change |
|---|---|
| `mt5/Include/AZ03/Activation.mqh` | NEW production layer only; dormant reader byte-unchanged in behaviour (same fields, order, codes). Added: `AZActivationTrust` + `AZActivationParseTrust`, `AZActivationIsIdValid`, `AZActivationWindowOk`, `AZClockBranchOperating`, `AZProductionTrustFlipCode`, `AZProductionLoaderModeOk`, `AZProductionActivationSlot` / `AZStagedActivation` / `AZProductionLiveInputs` + `AZProductionLiveEvaluate`, `AZProductionActivationPreview`, `AZActivationReadOwnerText`, `AZActivationConsumeFile`. |
| `mt5/Include/AZ03/Controller.mqh` | Includes Activation.mqh + Services/ClockProducer.mqh. New members (provider, production slot, staged slot, trust snapshot, latch, reasons). New private helpers `ClockAuthorized`, `BindClockObservationSource`, `RefreshProductionTrust`; mode-disjoint `EffectiveLive`; `RefreshReadiness` branch-mapped telemetry; `Reconcile` selector; `Drive` binding re-attempt + trust re-read + selector status + specific release reason; `Apply` guard split + `activation` / `activation_revoke` branches + post-commit C6 consume; `Stage` activation guard; public `ReviewProductionActivation` + `StageProductionRevoke`; `ChartEvent` ReviewActivation/RevokeActivation/Cancel routing; constructor init + `Shutdown` clear of process-lifetime state. |
| `mt5/Include/AZ03/Panel.mqh` | `AZControlRequest` gains `activation_id` (lookup key only), `activation_preview`, `activation_review`, `activation_revoke_review`. `Stage` allowlist gains `activation` / `activation_revoke`; activation preview displayed verbatim from `activation_preview`. New `Preview()` read-only getter (for tests). New `ReviewActivation` / `RevokeActivation` buttons and `ChartEvent` branches that stage NOTHING themselves (they defer to the Controller loader/revoke staging; never `ReviewFile`'s `inputs/` wrapper path). |
| `mt5/Tests/AZ03/ControllerCases.mqh` | NEW `AZProductionActivationCases()` (57 straight-line asserts, all uniquely named), called from `AZControllerCases()` after `AZActivationDormantCases()`. Dormant cases UNCHANGED (still 40 asserts). |
| `mt5/Tests/AZ03/suites.json` | Controller 344 → 401; total 3726 → 3783 (see §3). No other suite changed. |
| `src/az03_native/activation.py` | Dormant reader UNCHANGED except the returned capability dict now also carries `review_key_id` and `verifier_source_sha256` (additive; needed by the production slot). NEW: `parse_trust`, `is_id_valid`, `window_ok`, `clock_branch_operating`, `trust_flip_code`, `production_live_evaluate`, `production_preview`, `ProductionActivation` state machine (review/confirm/revoke/cancel/drive_trust_reread/effective_live/release_reason). |
| `tests/test_az03_native_activation_production.py` | NEW: 33 mirror tests (see §4). |
| `tests/test_az03_native_activation.py` | Pins updated to 401/3783 with derivation comment; the dormant-reader test's superseded "Activation.mqh not in Controller" assertion replaced (see §4, modified-test note). Dormant 40-count assertion UNCHANGED. |
| `tests/test_az03_native_controller_p4_diag.py` | Pins updated to 401/3783 with derivation comment (the P4 diagnostic itself still adds no assert). |
| This report | `docs/handoffs/2026-10-28-az03-native/continuation/round29-item2-activation-report.md`. |

## 3. Registry / count-pin reconciliation (recomputed from code, never forced)

- New native asserts: 57, counted mechanically from the final
  `AZProductionActivationCases()` body (`AZAssert(` occurrences
  = 57; all 57 names unique, all straight-line — the two
  `for` loops in the function build id strings only and contain
  no asserts; the function is called exactly once from
  `AZControllerCases()`).
- Derivation: controller 344 (ROUND28 registry) + 57 = **401**;
  total 3726 + 57 = **3783**. All other suites unchanged; the
  sum in `suites.json` was verified programmatically
  (401 + all other suites = 3783).
- Python pins updated to match, each with its derivation
  comment: `test_az03_native_activation.py`
  (controller 401, total 3783),
  `test_az03_native_controller_p4_diag.py` (401/3783),
  `test_az03_native_activation_production.py`
  (native count 57, controller 401, total 3783).
- The Windows lane must still confirm 401 as the OBSERVED
  runtime count (registry I-4) before any controller pass claim
  — the registry value is a prediction until the matrix runs.

## 4. Tests

### 4.1 Targeted Python (Linux-executable mirrors) — 125 passed, 0 failed

Run with `TMPDIR` redirected (see §4.3 note on `/tmp`):

| File | Result |
|---|---|
| `tests/test_az03_native_activation.py` (dormant reader + pins) | 25 passed |
| `tests/test_az03_native_activation_production.py` (NEW production mirrors) | 33 passed |
| `tests/test_az03_native_controller_p4_diag.py` | 6 passed |
| `tests/test_az03_native_certificate.py` | 61 passed |
| **Targeted total** | **125 passed** |

Production mirror coverage (each assertion fails if its property
is removed — refusal tests assert the exact code, acceptance
tests assert Observe at every step before the final Confirm):

- Refusals: no valid evidence (missing capability/trust);
  forged/tampered (binding, build, verifier, certificate,
  permission); expired; account/config/build/generation/
  review-age mismatch; unbound observation source
  (`operating_source_unbound`); over-7-day window
  (`activation_validity_window`, 8 days; exactly 7 days
  passes); malformed id (`activation_capability_malformed`
  for separator, 129 chars, space, colon; 128 passes; empty
  hits the reader's `missing_field` first — pinned);
  Tester mode (`activation_mode_mismatch`); ownership
  (`owner_not_held`); revoked key / revoked capability at
  review; trust malformed/ordering/unknown/non-hex/empty/
  blank-middle/missing-verifier; CRLF acceptance; N-4
  whitespace mirroring (trailing space in verifier refuses;
  leading space in a revoked id is part of that id).
- Acceptance ONLY with a complete valid operator-authorized
  activation in a production-shaped (non-Tester-gated) path:
  staged grants nothing (Observe + `activation_not_confirmed`
  health reason); Confirm journals the compared FULL hash +
  `trust_comparison_attested=true`; only then Live.
- Revocation/expiry afterwards: revoke → Observe; revoke →
  restore old trust → still Observe (slot gone, no
  auto-restore); trust-loss → restore → still Observe
  (latched); failed re-read → good file → still latched
  Observe; only fresh P3 + C1–C3 re-enables; explicit Revoke
  reachable without a staged capability, no-op when none
  active, never sets the latch, never clears the latch.
- RUL-L1: fresh install staged while latched IS the clearing
  path (stage succeeds while latched, Confirm installs and
  clears the latch, Live returns); latch-state change since
  staging refuses with `control_unconfirmed_or_expired` and
  drops both halves (both directions — see §5 for the
  reachability analysis).
- Clock selector R7a–d: v1-snapshot-with-checkpoint selects
  operating and refuses `operating_service_source` (legacy
  never rescues); restart case (frame, no checkpoint) selects
  operating and fails on the `m_operating_present` conjunct
  until Timer adoption; pure-legacy selects legacy; pure-
  operating authorizes without any legacy check and a legacy
  failure alongside it does not veto it. Stale clock refuses
  with the selected branch's code; the 7-day window is an
  install gate only (an installed slot with longer remaining
  life still evaluates Live).
- Panel wiring: activation staging carries the full-hash
  preview; revoke stageable without a staged capability;
  Confirm within 60 s; Cancel drops staging; mismatched
  `activation_id` refuses and drops both halves; Confirm
  revalidation failure (revoked capability, changed binding)
  drops both halves; second install while active refuses
  (`activation_already_active`) until Revoke; expiry flips to
  Observe without latching and without clearing the slot;
  restart (fresh process memory) clears slot and latch.
- Code closure: every code the mirror can return is within
  the §3.8 ratified set (+ existing codes); `activation_not_confirmed`
  never appears as a refusal code.
- Native count test: 57 asserts, 57 unique names, function
  called from `AZControllerCases()`, suites 401/3783.

Modified existing test (one, with stated cause — no assertion
was weakened): in `test_az03_native_activation.py`, the
dormant-reader test asserted `"Activation.mqh" not in
controller`. That assertion is SUPERSEDED by this item itself:
wiring the reader into the Controller via the production loader
is exactly what Item 2 does under the re-reviewed design. It
was replaced by assertions that the wiring exists
(`Activation.mqh` included, `ReviewProductionActivation`
present, production slot separate from `m_activation`) while
KEEPING the preserved guarantees (pin EMPTY,
`release_producer_unavailable` still present in the Controller,
Tester gate still present, mirror reads no pin). The dormant
40-assert count, the reader's check order/codes, and every
other existing assertion are unchanged.

### 4.2 Full available Python — 1265 passed / 117 failed / 22 errors / 35 skipped (collectable subset)

- Collection: 162 files cannot even be collected on this
  Linux machine (158 missing `backtesting`, 3 missing
  `dotenv`, 1 missing `cross_asset_sources` at run time) —
  pre-existing environment gaps, unrelated to this change.
- Collectable subset result: **1265 passed, 117 failed,
  22 errors, 35 skipped** (139 non-passing). Root-cause
  classification of all 139 (from the full run log,
  `~/workspace/tmp-pytest/full_run.log`):
  - 50 × `ValueError: missing or oversized migration input`
    (migration fixture tests; migration code untouched);
  - 36 × `FileNotFoundError: .tmp/az03-native-reference-final/manifest.json`
    (missing reference fixture directory; pre-existing);
  - 24 × lazy `backtesting` imports inside test bodies;
  - 11 × `FileNotFoundError: powershell` (Windows-only
    runner/installer tests on Linux);
  - 7 × "checkout files missing: contracts schema and frozen
    reference" (missing checkout fixture; pre-existing);
  - 3 × regex-expectation mismatches in migration-strict
    platform tests; 2 × `indicators` import; 1 × `dotenv`;
  - 1 × `MetaTrader5` import; 1 × `ctypes.windll`
    (Windows-only); 1 × CLI return-code expectation; 1 ×
    bare assertion; 2 × tracebacks inside the migration-strict
    platform tests above.
- **Zero** of the 139 failures mentions activation, the
  production predicate, `ControllerCases`, `suites.json`, or
  the registry totals; the only activation-named failures are
  two Observe tests failing on the missing reference-fixture
  directory above. The certificate suite (the file most
  sensitive to tree changes) passes in full (61/61 in the
  targeted run).
- This classification matches the known environmental bucket
  from earlier rounds (ROUND25 reported its full run with
  environmental failures separated the same way); it is NOT
  quotable as a pass, and no failure was reclassified as
  "expected" to fit — each was classified by its error text.

### 4.3 Linux test-environment notes (for the next runner)

- `/tmp` is a 512M tmpfs and was 100% full from prior
  pytest artifacts (`/tmp/pytest-of-root`, 512M). Tests that
  use `tmp_path` fail with `No space left on device` under
  the default TMPDIR. All runs reported here after discovery
  used `TMPDIR=~/workspace/tmp-pytest`; my own pytest
  artifacts there were cleaned afterwards except
  `full_run.log` (kept as evidence). The Windows lane is
  unaffected; a future Linux runner should redirect TMPDIR
  the same way (or clear stale `/tmp/pytest-of-*` dirs,
  which are disposable per-run artifacts).
- `data/processed/nas100.sqlite` was NOT touched by this round
  (mtime 2026-11-01, before this round; observed SHA-256
  `89660043f2082f7c917bf3acbd245cc1bc69f049d28b603533922510c5a096b2`
  — this tree's file, which differs from the Windows
  baseline hash quoted in earlier rounds because it is this
  Linux tree's own file, not because it changed here).

### 4.4 Ruff — clean (scoped)

- `ruff check` (0.17.3) on the four touched Python files
  (`src/az03_native/activation.py`,
  `tests/test_az03_native_activation.py`,
  `tests/test_az03_native_activation_production.py`,
  `tests/test_az03_native_controller_p4_diag.py`):
  **All checks passed** (11 initial E501 line-length findings
  in the new mirror code were fixed by wrapping; no logic
  changed in the fix, and the targeted suite was re-run
  green afterwards).

### 4.5 Native — NOT RUN (stated, not claimed)

- Native suites can NEVER run on this Linux machine (no
  MT5/MetaEditor). The 57 new native asserts are
  UNCOMPILED here. What WAS checked without MT5: brace/
  paren/bracket balance of all four edited MQL5 files
  (balanced after stripping comments and string literals);
  every new refusal code audited against the §3.8 table;
  `activation_not_confirmed` never raised; no `ReviewFile`
  use in the activation route; the Tester predicate conjuncts
  compared verbatim against the old text (only the clock
  element changed, per D1). None of that is compile proof.

## 5. Deviations, discrepancies, and rulings — read by the reviewer

**Design-vs-rereview discrepancies found: one tension, resolved
in favour of the re-review (as instructed).** Design §3.5 says
the Tester branch is "EXACTLY the existing predicate", while
design §3.6 and re-review §2 R-1 require `EffectiveLive` to use
the corrected selector "replacing the legacy-only call at
Controller.mqh:191". These conflict for a Tester operating
frame (old: legacy-only check fails on version; new: operating
branch can pass). Resolution (D1): the re-review wins —
`EffectiveLive` uses `ClockAuthorized` in BOTH branches, while
every Tester gate conjunct (root, Tester slot, binding, config,
build, reference, generation, expiry, requested mode, confirmed,
runtime, waiting, connected, poisoned) is preserved verbatim.
Effect on existing Tester tests: none expected — Tester
operating-frame tests exercise `AZServiceClock` directly, and
Tester Live tests use legacy clock proofs (selector → legacy,
same result). Windows must confirm Tester-mode-unchanged
explicitly (see §6). If the reviewer instead requires the
Tester clock element to stay legacy-only, that is a one-line
change (branch the clock call on mode inside `EffectiveLive`)
and must be ruled before the closure is frozen.

**Other deviations from the revised spec (all justified, none
security-weakening):**

- D2 — Predicate reason order: `AZProductionLiveEvaluate`
  checks latched BEFORE installed. Justification: a latched
  slot is always cleared in the same Drive (E7), so
  installed-first would mask the flip code with the default
  reason; the predicate OUTCOME is identical (false) either
  way, and E7 requires the health reason to be the latched
  flip code. Applied identically in native and Python.
- D3 — Confirm revalidation shape: the native `Apply` branch
  revalidates the staged slot field-by-field against live
  state (binding/config/build/reference/generation/expiry/
  window/revocation/trust/latch/source/id). The Python mirror's
  `confirm` does the same field comparison rather than
  re-running the full capability-text validator, because
  certificate/permission/review-age are properties of the
  staged record (validated at Review), not of live state, and
  cannot change between staging and Confirm. Coverage of C3's
  live-state list is identical.
- D4 — Preview carrier: the Panel cannot see the Controller's
  staged slot, so the Controller builds the preview text and
  carries it in the new `AZControlRequest.activation_preview`
  field; the Panel displays it verbatim and never builds it
  from file bytes. This is a carrier detail, not a new
  telemetry field and not a preview-content change.
- D5 — Direct staging guard: `Controller::Stage` refuses
  action `activation` outright (only `ReviewProductionActivation`
  may stage it). This is STRICTER than the spec's Stage
  description and exists to make a half-stage impossible by
  construction; the operator flow is unaffected (it never
  calls direct Stage for activation).
- D6 — Drive trust re-read runs in Tester mode too. The spec
  pins the re-read to Drive without a mode qualification, and
  with no production slot installable in Tester it can never
  latch there; it only refreshes a snapshot that Tester
  evaluations ignore. No Tester behaviour changes.
- D7 — RUL-L1 latch-change guard reachability: in the normal
  single-stage flow, the latch CANNOT change between staging
  and Confirm (install is refused while a slot is active, and
  the latch fires only while a slot is installed; Revoke does
  not clear it; restart clears staging too). The guard is
  nevertheless implemented exactly as ruled (staged
  `latched_at_stage` compared at Confirm) and is unit-tested
  in both languages by driving the staged record directly;
  the CLEARING path (stage while latched → Confirm installs
  and clears) IS reachable end-to-end and is tested that way.
  Windows cannot trigger the latch-change refusal through the
  normal operator flow either; it can only be triggered by
  direct state manipulation (harness seam) or by a future
  concurrent install path. The reviewer should confirm this
  analysis: if a reachable latch-change path is identified, it
  must be added to the §6 proof plan.

**No other deviations.** In particular: no new refusal code,
no new Panel action string, no new telemetry field, no guard
value change, no Tester install widening, no `MappedNow`
change, no operating-home recovery change, no migration or
Telegram change, no key/pin/evidence in the tree.

**Limitations the reviewer must carry (L1–L3):**

- L1 — The true production path (`MQL_TESTER == 0`,
  `ReviewProductionActivation` file reads, production
  `EffectiveLive`) cannot execute under the Tester harness on
  EITHER machine: the harness always runs with
  `MQL_TESTER != 0`, so the production branch is definitionally
  untestable there. What the harness CAN execute is the pure
  seam (predicate, flip classification, trust parser, selector,
  Panel) plus the Tester-mode refusal of the production loader
  — those are the 57 native asserts. True production-path
  verification on Windows is therefore (a) code review of the
  branch against this report, plus (b) the manual
  production-terminal steps in §6, NOT a harness run. Any
  claim that the harness "proved" the production path would be
  false.
- L2 — Repeated `EffectiveLive` evaluations in one Drive now
  call the operating `AZServiceClock` (via `ClockAuthorized`)
  where `RefreshReadiness` previously called only the legacy
  clock. `Now()` freshness tracking is call-count sensitive
  in principle; Drive already called the operating clock for
  status, so this adds evaluations of the same kind, but
  Windows should watch the operating clock cases for any
  freshness side effect from the extra evaluations.
- L3 — The operator-side publication serialization (N-3) and
  the producer id-uniqueness rule (P3) are procedural, not
  code-enforced (the loader cannot detect id reuse against
  unknown past runs, per re-review R-7). They are documented
  here and in the code header; compliance is an operator
  discipline item for the §6 checklist.

## 6. Windows-owed list (O14 — nothing here is Windows proof)

1. Recompile ALL THREE (EA, network service, common harness)
   at 0 errors / 0 warnings on the resulting closure
   (MetaEditor version + compile-log hashes recorded, as in
   ROUND28). In particular: the new includes
   (Activation.mqh, Services/ClockProducer.mqh) in
   Controller.mqh, the `AZProductionLiveInputs` struct, the
   Panel request-field additions, and the `AZProductionActivationCases`
   function.
2. Affected suites first: controller (expect 401 observed,
   0 unexpected failures) and clock_integration (97) plus
   Panel-adjacent controller cases; then the FULL serial
   native matrix + current-source proof revalidation + full
   Windows Python on the resulting closure, with the registry
   total 3783 reconciled against observed counts (registry I-4).
3. Explicit Tester-mode-unchanged confirmation: Tester suites
   pass in their own mode; the Tester predicate conjuncts and
   `InstallActivationEvidence` behave as before (D1 decision
   confirmed or overturned by the reviewer — see §5); the
   production slot/trust/latch/staged state is ignored in
   Tester evaluations; `ReviewProductionActivation` refuses
   in Tester with `activation_mode_mismatch`.
4. Latch proof plan (§10 latch tests — the re-review's O14
   closure for RUL-L1): the harness CAN prove the pure seam
   (native asserts: latched-without-slot keeps the flip code;
   flip classification; predicate reason order) and the Python
   state machine proves the full sequence on Linux. What the
   harness CANNOT prove (L1) must be proved on a real
   production terminal by the operator, in order: (a) provision
   trust + capability by the §3.7 sequence (serialized
   `stg.tmp` + rename, never direct writes); (b) Panel
   ReviewActivation → preview shows the FULL 64-hex hash →
   operator compares character-for-character against the
   independently obtained C5 record → Confirm → journal event
   carries the compared hash + attestation, file renamed to
   `consumed-<id>`; (c) revoke the key in the trust file →
   next Drive flips to Observe with
   `activation_review_key_revoked` and the slot is cleared →
   restore the old trust file → still Observe (latched) →
   fresh P3 + C1–C3 install → Live returns (RUL-L1 clearing
   path); (d) trust file absent/malformed mid-session →
   latch → restore → still Observe; (e) single failed re-read
   → latch → good file → still Observe; (f) explicit Panel
   Revoke → immediate Observe, no latch, re-install works;
   (g) expiry → Observe at next evaluation, positions NOT
   force-closed; (h) second install while active refuses
   until Revoke; (i) staged-but-unconfirmed grants nothing
   (release reason `activation_not_confirmed`); (j) Confirm
   after 60 s refuses and drops staging. Each step's journal/
   health evidence should be recorded; a step that cannot be
   performed on the terminal stays OPEN, not assumed.
5. Monitor/startup checklist for the operator (design §3.7):
   terminal on the bound account, single execution owner held,
   v2 service with a fresh pair/marker, checkpoint adopted via
   Timer, configuration confirmed, producer run + trust
   provisioning (serialized), Panel Review→Confirm with the
   full-hash comparison (O15), `EffectiveLive` + health
   release = ready, monitor attached READ-ONLY to the
   telemetry root (monitor never activates/confirms/revokes/
   writes to the owner home/places orders). Pre-expiry alert
   behaviour verified on the monitor (expiry flip mitigation).
6. Still outstanding after this item (unchanged): O1–O8
   ceremony inputs (pin EMPTY — no valid capability can be
   produced today), O9 explicit activation decision, O11 real
   installer/monitor/liveness, O12 acceptance-policy decision
   on real Observe (NOT waived by steering), O14 (this list),
   and the §7 scratch diagnostic repair/rerun (DEFERRED per
   steering — not worked here, not a precondition for this
   interface). Item 3 triage (latch Q1–Q3/L6–L7, 768/
   stored-head/48 h budget, operating-home recovery) is
   untouched by this item.

## 7. Honesty statement

- Live is DISABLED. Implementing the activation path is NOT
  enabling Live: without O1–O8 there is no pinned key, no
  approved trust record, and no passed certificate, so no
  valid capability can be produced at all — the loader would
  refuse every real attempt at the trust step today. The
  production branch is code, not an enabled mode.
- No Observe, signing, or certificate evidence was created,
  and none is claimed. The user steering ("prioritize Live
  and monitor") changed diagnostic strictness only (§7
  scratch deferred); it did not waive the trust chain, the
  build binding, or any guard, and it is not reported as
  doing so.
- Linux code review and Python mirrors are not native proof,
  not Windows proof, and not release certification. The next
  claim about this closure that may use the word "proved"
  must cite Windows/MT5 evidence from §6.
