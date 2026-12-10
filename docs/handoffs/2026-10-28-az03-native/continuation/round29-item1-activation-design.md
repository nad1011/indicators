# ROUND29 Item 1 — Production activation design (DESIGN ONLY, NO CODE)

**Status: DESIGN ONLY. No source, test, registry, or runner file was changed
by this item. Live stays DISABLED. This document does not enable production
entries, does not attach a production EA, does not place any order, and does
not complete any activation. It is the interface specification that Item 2
will implement exactly, subject to independent design/security review. A
review FAIL means redesign + re-review, not implementation over an unreviewed
design.**

## REVISION NOTE — 2026-11-02 (REDESIGN, AWAITS RE-REVIEW)

**This revision supersedes the FAIL-reviewed version of this document
(review:
`continuation/round29-item1-design-review.md`, verdict FAIL on C-1 and
C-2 plus Important findings I-1–I-9 and Minors M-1–M-5). It is a design
document revision ONLY: no source, test, registry, or runner file was
changed, no key/reviewer/signature/ceremony/activation evidence was
created or pinned, and Live stays DISABLED. This revision MUST NOT
proceed to Item 2 implementation until it passes independent
design/security re-review; a PASS (or PASS WITH LIMITATIONS with no
Critical/underspecified item outstanding) is required first.**

What changed, mapped to the review's §7 task list:

- **R-1 (C-1):** §3.6 clock selector corrected to operating-branch iff
  `AZServiceHasOperating(m_service) OR m_operating_present`, else
  legacy; Drive, `EffectiveLive`, `RefreshReadiness`, and `Reconcile`
  conformed to this single selector; v1-snapshot-with-checkpoint and
  restart test cases added as normative Item 2 requirements.
- **R-2 (C-2):** Revocation/trust-loss now LATCHES: the first Drive
  observing a key revocation, capability revocation, verifier-hash
  change, or trust-file absence/malformation while a production slot
  is installed clears the slot and sets a process-lifetime latched
  flag; restoring a trust file NEVER re-enables a latched slot; only
  a fresh P3 + C1–C3 install does. Single failed re-read latches
  (see §3.2 T4). Revoke → restore-old-file → still-Observe and
  only-fresh-install-re-enables tests added.
- **R-3 (I-1):** Trust-anchor authentication at Confirm is now
  normative option (a): the Panel preview displays the FULL 64-hex
  verifier hash, the operator compares it character-for-character
  against the independently obtained C5 record before Confirm, and
  the journal event records the compared hash and the comparison
  attestation. §4.2(f) restated honestly: Confirm without comparison
  is anti-automation only, not anti-forgery. The Panel-typed-hash
  alternative (option (b)) is NOT adopted by this revision; adopting
  it later requires its own design amendment + re-review.
- **R-4 (I-2):** Complete Panel wiring specified (§3.3 C3/C7):
  action strings `activation` / `activation_revoke`, staged-payload
  carrier (Panel `activation_id` lookup key + Controller-side staged
  slot, with Cancel/restart consistency rules), preview builder
  fields, the `Apply` branch, Revoke dispatch reachable without a
  staged capability, and the loader trigger (operator Panel Review
  action; the EA NEVER auto-loads an appearing capability file).
- **R-5 (I-3):** Production observation-source binding procedure
  specified (§3.3 C8): Controller instantiates the native
  `SymbolInfoTick` provider in `ConfigureRuntime`, marker via
  `AZReadClockProcessMarker` from `clock-process.bin`, Drive
  re-attempt while unbound; install refuses with
  `operating_source_unbound` until `ObservationSourceBound()`.
- **R-6 (I-4):** Atomic publication specified for BOTH files (§3.1
  P3, §3.2 T2): write `stg.tmp` in the same directory, then rename
  into place, per `AZPublishStagingPath` /
  `AZPublishCommittedFile`; the loader reads only the exact
  basenames and ignores any staging file.
- **R-7 (I-5):** Capability `id` / `evidence_id` constrained at the
  producer (alphabet `[A-Za-z0-9_-]+`, length 1–128, unique per run)
  and rejected by the loader with
  `activation_capability_malformed` before any C6 rename.
- **R-8 (I-6, I-7, I-8, I-9, M-1–M-5):** Code-enforced 7-day window at
  install (`activation_validity_window`, §3.4 E6/§3.8);
  `RefreshReadiness` operating telemetry mapping (lease id /
  lease expiry, §3.5); Bootstrap/ConfigureRuntime conjuncts
  redefined as pure observable state checks, NEVER calls from
  inside `EffectiveLive` (§3.5); trust-file format pinned
  (ordering refuses, duplicates are set semantics, CRLF stripped,
  no binding/expiry/version beyond the first line, re-read once
  per Drive before the first `EffectiveLive` evaluation,
  revocation latency one Drive, §3.2 T2/T4); R2 scoped to
  `ClockAuthorized` only with `MappedNow` UNCHANGED (§3.6);
  citations re-verified (M-1), M-2 TP-correction citation softened
  to the verifiable claim, M-3 trailing-blank-line wording fixed,
  M-4 verifier-hash journaling stated plainly, M-5 latch-note
  "except" clause deleted; O15 row added for trust-file
  provisioning + comparison attestation; J7 amendments applied
  (`activation_mode_mismatch` narrowed,
  `activation_not_confirmed` labeled HEALTH REASON ONLY, no
  further code inventable by Item 2); staged-capability lifetime
  written as 60 s (J8).
- **R-9 (re-review gate):** This revision returns to independent
  design/security review. Nothing in it is implemented, and no
  sentence in it implies Live is enabled or any old gate is
  complete (see §9, unchanged in substance).

Carried forward UNCHANGED (review §5 verified-correct ground and
J3/J4/J5 rulings): Tester-gate derivation, dormant-reader derivation
(`az03-activation-v1`, 17 fields, 23 refusal codes, production trust
pin EMPTY at `src/az03_native/observe.py:150–155`, no valid capability
producible today), legacy-only veto location
(Controller.mqh:191, 262 vs `az03-clock-lease-v1`), operating
clock/guard values (600/300/3000, 2000 ms agreement,
renewal-before-adoption refusal, Timer-only same-offset refresh),
and scope preservations (SL/TP/BE, risk 1000 USD/trade = 1% of
100000 USD costs separate, exposure/margin, daily/total-loss
protections, operating-home recovery refused fail-closed, latch
Q1–Q3/L6–L7 and 768/stored-head/48 h budget design-owned, migration
`committed_native` untouched, Telegram OFF). J3 (process-lifetime /
no persistence / no auto-renewal) RATIFIED unchanged; J4 (expiry
does not force-close) RATIFIED with the M-2 citation correction and
the operator-duty sentence; J5 (operating-home recovery refused)
CONFIRMED unchanged. No redesign change in this revision justifies
departing from any of these; where this revision changes a
previously stated rule (selector, revocation, window, latch note),
the change is stated explicitly above and in the section it amends.

- Base tree: `~/workspace/az03/f6c64e1/` (remote head `f6c64e1`, branch
  `feature/az03-native-mql5`, repo `nad1011/indicators`).
- Windows-verified baseline (ROUND28 return on the ROUND27 closure
  `3c916020`): EA/service/harness compile 0/0; full serial native matrix 22
  accepted suites / 3726 observed cases / 0 unexpected failures (smoke-red
  expected RED inside the 3726); integration 97/0, controller 344/0; full
  Windows Python 3014 passed / 22 skipped / 0 failed.
- Overall project status stays `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.
- User steering applied (relayed in the ROUND29 handoff, restated by the user
  in chat): "ko cần phải quá chặt chẽ nếu các function cơ bản đã hoạt động
  thì tôi ưu tiên là sẽ live và monitor trước" — prioritize a usable
  production Live path and monitor; do NOT make deeper callback
  instrumentation or another diagnostic-package round the critical path.
  The §7 scratch diagnostic repair/rerun (package defect E-1:
  `Execution.mqh:547` error 219, L2/G1–G7 measurements missing) is DEFERRED
  and is not worked here. This steering does not complete any old gate (see
  §9).
- No evaluation-account test order is authorized by this design.
- Citation convention used throughout: `[EXISTING: <file>:<lines>]` means the
  behaviour already exists in the tree at that location; `[NEW — review]`
  means a new decision introduced by this design that the Item 1
  design/security review must explicitly ratify or reject before Item 2
  implements it. Every normative claim below carries one of these two marks.
  No key, reviewer, signature, certificate, trust pin, or ceremony is
  invented, quoted, or claimed anywhere in this document.

## 1. Baseline: what exists today and why it cannot go Live

### 1.1 The Tester-only gate

`EffectiveLive()` in `mt5/Include/AZ03/Controller.mqh` [EXISTING:
Controller.mqh:188–198] returns true only if ALL of the following hold:

- legacy clock check passes (see §1.4),
- `MQLInfoInteger(MQL_TESTER)` is true AND `m_root` starts with `AZ03-Test/`,
- `m_activation.verified` with non-empty `id` and `evidence_id`,
- activation binding equals the envelope binding, config id/version equal
  the confirmed configuration, build hash equals `m_build`, reference hash
  equals `m_reference`, owner generation equals the current owner generation,
- `server_epoch < m_activation.expires_server`,
- `requested_mode == "Live"`, configuration confirmed, runtime ready, account
  not waiting, account connected, controller not poisoned.

In a normal (non-Tester) terminal the second conjunct is false, so the whole
predicate is false regardless of any other evidence. That is deliberate and
is preserved, not deleted (see §3.5).

`InstallActivationEvidence()` [EXISTING: Controller.mqh:462–466]
independently refuses outside Tester with `release_producer_unavailable`
("Task14/15 local release validation is not implemented; effective Observe
retained") and only then stores the capability. It has exactly two callers
in tests (`mt5/Tests/AZ03/ControllerCases.mqh:543,771`) and no production
caller. The Tester path is dependency injection under the runner's protected
custom-symbol Tester; fixture `mode=Live` state is synthetic Tester state
only.

### 1.2 The dormant reader (binding re-checker, NOT a signature verifier)

`mt5/Include/AZ03/Activation.mqh` is NOT included by `Controller.mqh`, is
never called by any production path, and its output is never stored into the
Controller's `m_activation` [EXISTING: Activation.mqh header comment]. Its
Python mirror is `src/az03_native/activation.py` (same fields, same check
order, same refusal codes). What it does:

- Format `az03-activation-v1`: first line exactly that string, then plain
  `key=value` lines, no unknown fields, no duplicate fields.
- Exactly 17 required fields, all non-empty: `id`, `evidence_id`,
  `binding_server`, `binding_login`, `binding_symbol`, `binding_magic`,
  `config_id`, `config_version`, `build_hash`, `reference_hash`,
  `owner_generation`, `expires_server`, `certificate_status`,
  `live_activation_allowed`, `review_max_age_days`, `review_key_id`,
  `verifier_source_sha256` [EXISTING: Activation.mqh `AZActivationFieldName`,
  `AZActivationValidateCapability`].
- Check order and refusal codes (existing, unchanged by this design):
  `activation_capability_missing`, `activation_capability_version`,
  `activation_capability_malformed`, `activation_capability_missing_field`,
  `activation_revoked_type`, `activation_binding_invalid`,
  `activation_binding_mismatch`, `activation_config_mismatch`,
  `activation_build_invalid`, `activation_build_mismatch`,
  `activation_reference_invalid`, `activation_reference_mismatch`,
  `activation_generation_invalid`, `activation_generation_mismatch`,
  `activation_expires_invalid`, `activation_capability_expired`,
  `activation_certificate_not_passed`, `activation_not_allowed`,
  `activation_review_age_invalid`, `activation_review_key_revoked`,
  `activation_trust_missing`, `activation_verifier_invalid`,
  `activation_verifier_mismatch` [EXISTING: Activation.mqh header;
  activation.py docstring].
- Field rules that matter for the design: `build_hash`, `reference_hash`,
  and `verifier_source_sha256` must be lowercase hex64; `owner_generation`,
  `expires_server`, `review_max_age_days` must be non-negative integers;
  `certificate_status` must be exactly `passed`;
  `live_activation_allowed` must be exactly `true`;
  `review_max_age_days` must be ≤ 90 (the 90-day production policy);
  `review_key_id` must not be in the supplied revoked list; the approved
  verifier-source hash is a CALLER-SUPPLIED parameter — an empty supplied
  hash refuses as `activation_trust_missing`, and a mismatch refuses as
  `activation_verifier_mismatch`. The reader never supplies its own trust.
- What it does NOT do: verify any Ed25519 signature; read economics, SL/TP,
  or BE policy; contain a private key; contain account credentials. The file
  lives OUTSIDE Git, in the operator's private setup area, transported over
  a private channel [EXISTING: Activation.mqh header; activation.py
  docstring].

### 1.3 Signature verification lives only in the Python verifier

- `src/az03_native/observe.py:873–1034` `evaluate_review()` verifies a final
  review: algorithm must be `ed25519`; signature must be canonical base64
  of exactly 64 Ed25519 bytes; the signed payload is the review object
  minus `signature`, prefixed with `b"az03-final-review-v1\n"`; the public
  key is looked up by `key_id` in the pinned map `TRUSTED_REVIEW_KEYS`;
  review age is enforced (production default `REVIEW_MAX_AGE_DAYS = 90`)
  [EXISTING: observe.py:150–165, 873–1034].
- The production pin is EMPTY: `TRUSTED_REVIEW_KEYS = MappingProxyType({})`
  with the comment that no reviewer key has been independently provisioned
  and that no fixture key (in particular never `fixture-key-1`) may be
  pinned [EXISTING: observe.py:150–155]. Consequence, stated plainly: **as
  of this design, the Python producer cannot produce a valid capability at
  all, because there is no pinned key for any review to verify against.**
  Nothing in this design fills that map. Only the C1–C4 ceremony (§7) can.
- `src/az03_native/trust_record.py:587+` `check_activation_inputs()`
  requires: a certificate with status `passed` AND `live_activation_allowed`
  exactly `True` (boolean identity, not truthiness); a trust record that
  passes `verify_trust_record()` against the verifier root and, when
  supplied, the approved verifier-source hash; a dependency lock when
  supplied (omitted lock refuses); `review_max_age_days` an integer ≤ 90
  (`None` refuses). No bundle field, environment variable, caller flag, or
  key carried in any input is ever read as trust [EXISTING:
  trust_record.py:587–645 docstring].
- `src/az03_native/observe.py:1292+` `request_activation()` is a separate,
  explicit, pure check: certification passed + live allowed; capability
  `operator_action` exactly `activate_live`; `operator_confirmed` exactly
  `True`; binding/build/config/reference/generation/expiry bound to the
  certified values; `now_server` a required integer (omitted refuses, so
  expiry can never be skipped). It explicitly does NOT make the MT5 EA
  live on its own [EXISTING: observe.py:1292–1360 docstring].
- The C1–C8 ceremony is specified in `docs/az03-mql5-ea.md` (§"Trusted
  review-key provisioning ceremony", C1–C8): C1 reviewer identity via an
  independent channel; C2 public-key fingerprint via a second channel, no
  private key ever transmitted; C3 out-of-bundle trust decision record; C4
  pin into reviewed verifier source (diff confined to the pin); C5
  second-channel pin verification + fresh trust record over the FINAL
  FROZEN tree only, yielding `verifier_source_sha256`; C6 dependency pin
  audit (`cryptography == 50.0.2`, AST import scan exactly `["cryptography"]`,
  run on the final frozen tree); C7 fresh certification only, with the
  current approved record, review signed by the pinned key within 90 days;
  C8 revocation procedure including demonstrated stale-copy refusal
  [EXISTING: docs/az03-mql5-ea.md C1–C8].

### 1.4 The operating-clock path, and the legacy-only veto

- Legacy clock authorization [EXISTING: ServiceInputs.mqh:139–157]
  `AZServiceClock(service, configuration, now)`: confirmed configuration;
  binding/config match; `clock_status == "ready"`;
  `clock_source_id == "cloudflare_trace+google_generate_204"` AND
  `clock_source_version == "az03-clock-v1"`; observed server time in range;
  clock span ≤ 600 s; age < 600 s; `now < clock_expires_server`; exact
  confirmed clock-map bytes (no automatic adoption).
- Operating clock authorization [EXISTING: OperatingClock.mqh:2591–2630]
  `AZServiceClock(service, configuration, checkpoint, runtime, quote)`:
  confirmed configuration; binding/config match;
  `clock_status == "ready"` AND source id
  `cloudflare_trace+google_generate_204` AND source version
  `az03-clock-lease-v1` [EXISTING: OperatingClock.mqh:14–15, 2596];
  service sequence ≥ accepted checkpoint floor; lease structurally valid
  against the checkpoint policy; lease binding match; coverage
  equality-or-append against the checkpoint (equal coverage additionally
  requires proof-head equality AND lease-id equality — a renewal must go
  through Timer adoption first, which updates checkpoint lease/head
  together; a different lease id against the same committed head refuses
  with `operating_service_lease`); empty coverage must carry no proof
  references; runtime anchored; `runtime.Now()` passes (see below).
- Runtime `Now()` [EXISTING: OperatingClock.mqh:523–568]: anchored runtime
  required; process marker must equal the anchored marker (else anchor
  invalidated); monotonic uptime (backward jump refuses and invalidates);
  freshness: ≤ 3000 ms since previous successful check, frame/pair age
  limits, lease must match the anchored process (service/consumer/nonce/
  pair uptime), lease source/version, offset 7200 or 10800 only, fixed
  600 s span (`expires == observed + 600` in both UTC and server time),
  derived UTC inside the half-open lease window; when an observation
  source is bound, the supplied quote must equal a fresh source
  observation (server second, bid, ask) or refuse with
  `operating_quote_source_mismatch`; final quote agreement within
  2000 ms and at most 3000 ms stale or refuse with
  `operating_quote_stale`. Guard values 600/300/3000 are unchanged.
- Production observation source [EXISTING:
  Services/ClockProducer.mqh header + `CAZNativeClockObservationSource`]:
  one fresh `SymbolInfoTick` quote before AND after EACH HTTP request;
  `SetBoundQuote` remains harness-compatibility only and can never satisfy
  per-request production proof. The EA-side runtime binding of a production
  observation source is therefore a normative production requirement
  (§3.6), not an option.
- Operating service production [EXISTING: Services/Loop.mqh:290–309,
  355–361, 550–558]: operating policy must be confirmed by the operator,
  binding-matched, map-bound, config-bound, with committed policy authority
  present and untorn; acquisition requires a bound bracketing quote pair;
  a lease is valid only while `observed_server ≤ now_server < expires_server`
  and is immutable (a failure keeps the previous lease and its original
  expiry; a retry can never extend it).
- The legacy-only veto, located exactly: `EffectiveLive()` calls ONLY the
  legacy overload [EXISTING: Controller.mqh:191], and `Reconcile()`'s
  read-only readiness check also calls ONLY the legacy overload
  [EXISTING: Controller.mqh:262], while `Drive()`'s clock status today
  mode-selects on the UNCORRECTED selector only
  [EXISTING: Controller.mqh:375–377] (operating iff
  `AZServiceHasOperating(m_service)`, saying nothing about
  `m_operating_present`) and §3.6 conforms it to the corrected
  selector, and `MappedNow()` mode-selects [EXISTING:
  Controller.mqh:77–89] and is UNCHANGED by this design (§3.6 R2
  scope). Because the operating
  source version is `az03-clock-lease-v1` and the legacy check demands
  `az03-clock-v1`, **every operating frame fails the legacy check on
  version alone** — so a fully valid operating lease can never satisfy
  `EffectiveLive()` today, and a valid operating session is forced to
  Observe on every reconcile. That is the veto this design removes, by
  mode selection (§3.6), not by loosening either check.
- Load fallback boundary [EXISTING: ServiceInputs.mqh `LoadOperating`]:
  a v2 wrapper-format mismatch (`local_input_header`) falls back to the
  historical v1 load, which "can never grant operating capability"; any
  other v2 failure is returned directly and never masked by the v1
  fallback. This boundary is preserved: a v1 snapshot in production with
  an operating checkpoint present fails the operating branch closed, it
  does not silently downgrade to legacy authority.

### 1.5 Surrounding guards that the gate sits on top of

- Account/bootstrap [EXISTING: Controller.mqh:50–60 (`Bootstrap`)]: known
  account identity/currency/mode contradicting the explicit binding
  refuses (`controller_binding_changed`); disconnected terminal means
  native account proof unavailable (`broker_disconnected`); currency must
  be USD; margin mode must be retail hedging when identity is known.
- Configuration/runtime [EXISTING: Controller.mqh `ConfigureRuntime`]:
  configuration must be confirmed; binding must equal the envelope
  binding; `build_hash`/`reference_hash` must equal `m_build`/`m_reference`
  (set at `Init`, Controller.mqh:414); feed/strategy/broker configure
  against the confirmed configuration; operating lineages, when present,
  are installed into feed/strategy/telemetry/observe/driver.
- Execution ownership [EXISTING: Ownership.mqh:90–137, 182–189]:
  `Held()` requires the marker held and valid AND the global-variable
  value equal to the generation; heartbeat and clean release refuse with
  `owner_not_held` when not held. Ownership generation is what the
  capability's `owner_generation` binds to.
- Operator authorization model [EXISTING: Panel.mqh:62 (buttons),
  67–88 (Stage), 90–94 (Confirm), 164+ (ReviewFile)]: Panel Review
  then Confirm; files can propose evidence but cannot
  confirm it ("a file cannot confirm a policy" is the same rule in
  `AZClockPolicyAuthorizable`, OperatingClock.mqh:2633–2645, which refuses
  `clock_lease_policy_self_confirm`); Confirm revalidates everything;
  Cancel explicitly abandons. Activation follows this model (§3.3): a file
  proposes, only an in-terminal operator Confirm authorizes.
- Monitor today [EXISTING: src/az03_native/monitor_install.py]:
  monitor-only launcher design — planned files
  `monitor-only-config.json` and `az03-native-monitor-launcher.ps1`,
  launcher runs `az03_native_monitor.py --root <telemetry-root>` with no
  legacy bot/control commands. The monitor is read-only by design; it
  never activates, confirms, writes to the owner home, or places orders.
  No real installer/monitor run has occurred (see §9).

## 2. Core decisions (summary)

| # | Decision | One line |
|---|----------|----------|
| D1 | Artifact | Keep `az03-activation-v1` byte-format and its 17 fields exactly; add a separate operator-provisioned trust file (§3.2). No new capability format, no signature field inside the capability. |
| D2 | Producer | The offline, pinned Python verifier run on the operator machine is the ONLY signature authority. It produces the capability file only after certificate + trust + review-signature + lock checks all pass (§3.1). |
| D3 | Consumer | The EA re-validates every capability field against live EA state with the existing reader (unchanged order/codes), plus production-only checks (§3.3). The EA verifies NO signature and must never claim to. |
| D4 | Signature handling | NO native Ed25519 implementation in MQL5 for Item 2 (see §4 for why, and for the residual risk the review must accept or reject). Trust travels via the verified trusted local channel (§4.2), not via a new native crypto implementation. |
| D5 | Authorization expression | Three separate, all-required expressions: (a) producer-side `request_activation` (`activate_live` + `operator_confirmed is True`); (b) in-terminal Panel Review→Confirm of the staged capability; (c) the `EffectiveLive` predicate itself. File presence alone is never authorization. |
| D6 | Gate shape | `EffectiveLive` becomes a mode-disjoint predicate: Tester branch preserved byte-for-byte in behaviour; production branch added, strictly stronger in its trust inputs (§3.5). The Tester gate is NOT deleted, NOT widened, NOT reused for production. |
| D7 | Clock rule | Mode-selected, never conjunctive, never fallback: operating-selected failure refuses with the operating code; legacy is not consulted; legacy-selected failure refuses with the legacy code; operating is not consulted (§3.6). |
| D8 | Lifetime | Activation is process-lifetime only, never persisted, never restored across EA restart, never auto-renewed. Expiry/revocation flip the mode to Observe at the next evaluation; they never force-close positions (§3.4). |
| D9 | What steering waives | Only diagnostic strictness (§7): no §7 rerun, no callback-bound ratification as a precondition. It does NOT waive the trust pin, the certificate, the build binding, or any guard. The trust pin is unwaivable by steering because without it no valid capability can be produced at all (§1.3). |
| D10 | Revocation latch (REDESIGN R-2) | A revocation, verifier-hash change, or trust-file absence/malformation observed while a production slot is installed LATCHES for the process: the slot is cleared and no trust-file restoration re-enables it; only a fresh P3 + C1–C3 install does (§3.2 T4, §3.4 E4/E7). |
| D11 | Validity window code gate (REDESIGN R-8a) | The 7-day window is CODE-ENFORCED at install (`expires_server - now_server ≤ 7×86400`, account server epoch), refusal `activation_validity_window` (§3.4 E6, §3.8). Policy-only is rejected per review ruling J6. |

## 3. NORMATIVE interface specification (Item 2 implements exactly this)

Normative keywords: MUST / MUST NOT / NEVER. Anything marked `[NEW — review]`
is a decision of this design, not existing behaviour; Item 2 MUST NOT
implement a `[NEW — review]` item that the design/security review has
rejected, and MUST implement an accepted one exactly as written here.

### 3.1 Producer (offline Python verifier run, operator machine)

The producer is not a new program. It is the existing, pinned verifier
invocation, run by the operator on the Windows machine that will host (or
is the same trusted machine as) the terminal. Producer steps:

- P1. Inputs, all pre-existing and all required [EXISTING: §1.3]:
  (a) the FINAL FROZEN source tree; (b) the C5 approved trust record over
  that tree, obtained independently (not from the bundle alone) with its
  `verifier_source_sha256`; (c) a final review signed by the C1–C4 pinned
  key; (d) a certificate produced under C7 (status `passed`,
  `live_activation_allowed` exactly `True`); (e) the dependency lock
  (`cryptography == 50.0.2`) installed; (f) the revocation list current
  at production time (C8).
- P2. Verification order [EXISTING: trust_record.py:587+; observe.py:873+,
  1292+]: `verify_trust_record()` against the verifier root AND the
  approved hash; `check_verifier_dependencies()` (locked packages at
  pinned versions); `evaluate_review()` (Ed25519 signature, key pinned,
  not revoked, review age ≤ 90 days, source closure match);
  `check_activation_inputs()` (certificate + trust + lock + age);
  `request_activation()` (`operator_action == "activate_live"`,
  `operator_confirmed is True`, binding/build/config/reference/
  generation/expiry bound to certified values, `now_server` integer).
  ANY failure stops production: no capability file is written, no partial
  file is left behind, and a previous capability file is NOT refreshed by
  a failed run. [NEW — review: the "no partial file, no refresh on
  failure" atomicity rule for the producer output step.] Atomicity is
  achieved ONLY by the publication procedure in P3 (staging file +
  rename); a direct copy or direct write into the final basename is
  FORBIDDEN, because an EA loader reading mid-copy would see a torn
  file.
- P3. Output artifact [EXISTING format, NEW — review placement and
  publication]: on success only, the producer writes ONE file, by local
  filesystem copy only (never Git, never email, never a network share,
  never a download), into the EA owner directory (the directory returned by
  `m_owner.Directory()` for the bound account, under `FILE_COMMON`),
  under the exact basename `activation-capability.txt`, by ATOMIC
  PUBLICATION: write the complete bytes to the fixed short staging
  basename `stg.tmp` in the SAME directory (the tree's own pattern
  [EXISTING: ServiceInputs.mqh:87–98 `AZPublishStagingPath` /
  `AZPublishCommittedFile` — fixed short staging basename in the same
  directory, then rename into place]), flush/close, then rename
  `stg.tmp` into `activation-capability.txt`, replacing any previous
  file of that name. The staging basename is fixed (`stg.tmp`), never
  derived from capability content. The loader (C1) reads ONLY the exact
  basename and MUST ignore any `stg.tmp` it ever observes (a staging
  file is never an activation input, even if a rename is in flight).
  Content rules: first line exactly `az03-activation-v1`; then exactly
  the 17 fields of §1.2, one `key=value` per line, no extra fields, no
  blank line other than the final line terminator, no duplicate fields.
  [NEW — review: capability `id` and `evidence_id` constraints] The
  producer MUST generate `id` and `evidence_id` each matching
  `[A-Za-z0-9_-]+` with length 1–128 characters, and MUST NOT reuse an
  `id` or `evidence_id` from any previous producer run (uniqueness per
  run; the operator's P5 run receipt records both values so reuse is
  detectable). The loader MUST reject any capability whose `id` or
  `evidence_id` violates the alphabet/length rule at validation with
  `activation_capability_malformed`, BEFORE any C6 rename — a
  non-conforming id can never be a genuine producer output, and no
  attacker-influenced string may be interpolated into a filename.
  Field values are exactly the certified/bound values: binding = the certified account binding; config
  id/version = the confirmed configuration; build/reference = the frozen
  build/reference hashes; owner generation = the generation the operator
  will activate against (the producer MUST read it from the operator's
  confirmed owner state, never invent it); `expires_server` = a server
  epoch in the future (see §3.4 E6 for the code-enforced 7-day validity
  window at install);
  `certificate_status = passed`; `live_activation_allowed = true`;
  `review_max_age_days` = the certificate's stamped integer (≤ 90);
  `review_key_id` = the pinned reviewer's key id;
  `verifier_source_sha256` = the C5 approved hash. The file MUST NOT
  contain a private key, an account password, a signature, or any secret:
  it contains only binding identifiers already present in the EA
  configuration, plus hashes and ids [EXISTING: Activation.mqh header].
- P4. Producer identity [NEW — review]: the producer has no separate
  producer key and no new producer signature. Producer authority IS the
  chain in P1–P2 (pinned review key + trust record + certificate). Item 2
  MUST NOT invent a producer key pair, a producer signature field, or a
  producer identity string. If the review requires producer authentication
  stronger than this chain, the review MUST say so explicitly and the
  design returns for a producer-signature amendment; Item 2 MUST NOT
  improvise one.
- P5. Producer run receipt [NEW — review]: the producer run that wrote
  the file SHOULD be logged by the operator outside the EA (command,
  tree hash, trust-record reference, certificate reference, capability
  `id`/`evidence_id`, expiry) in the operator's out-of-bundle record.
  The EA does not read this receipt and does not depend on it; it is an
  audit record, not an authority input.

### 3.2 Trust-anchor provisioning (how the EA knows the approved hash)

This is the step the current code leaves as a caller parameter, and it is
where a naive wiring would silently trust the capability file itself.
The rule is:

- T1. The approved `verifier_source_sha256` and the current revoked lists
  MUST come from operator-provisioned state that is independent of the
  capability file [NEW — review]. Item 2 MUST NOT read
  `verifier_source_sha256` from the capability file and treat it as the
  expected value (that would make the check vacuous), and MUST NOT
  default, hard-code, or fall back to any hash.
- T2. Provisioning channel [NEW — review]: the operator provisions the
  trust state through the existing confirmed-configuration / Panel model:
  a second file in the owner directory, exact basename
  `activation-trust.txt`, published ATOMICALLY by the same procedure as
  P3 (write complete bytes to `stg.tmp` in the same directory, then
  rename into `activation-trust.txt`; the loader reads only the exact
  basename and ignores any `stg.tmp`). Format, PINNED (no implementer
  invention): first line exactly `az03-activation-trust-v1`; then
  exactly one line `verifier_source_sha256=<lowercase hex64>`; then
  zero or more lines `revoked_key_id=<non-empty id>` and zero or more
  lines `revoked_capability_id=<non-empty id>`; no other fields; no
  blank line other than the final line terminator. Ordering rule:
  lines AFTER the verifier line may appear in any order among the two
  revoked kinds, but a revoked line BEFORE the verifier line, a second
  verifier line, or any line after the revoked block that is not a
  revoked line REFUSES as `activation_trust_malformed` (out-of-order
  lines refuse; they are never silently accepted). Duplicate revoked
  ids are harmless under SET semantics: the revoked sets are the
  union of listed ids, duplicates ignored, never an error. CRLF
  handling: the trust loader MUST strip a single trailing CR from
  each line, exactly as the capability reader does, so a CRLF-written
  trust file does not spuriously refuse. The trust file carries NO
  binding, NO expiry, and NO version beyond its first line — stated
  explicitly: a trust file is never account-scoped by itself; the
  capability binding check (binding == envelope binding, C2) is the
  binding authority, and a trust file provisioned for one account
  must never be treated as evidence about another account's
  capability. The operator creates this file from the C5 record via
  the second channel (the same out-of-bundle discipline as C5), then
  confirms it in-terminal through the Panel Review→Confirm step for
  activation (§3.3). The Panel preview MUST display the FULL 64-hex
  verifier hash (not a prefix) and the revoked counts so the operator
  confirms exactly what will be trusted — and the operator MUST
  compare that displayed full hash character-for-character against
  the independently obtained C5 record BEFORE pressing Confirm
  (§3.3 C3, R-3 authentication step). A trust file the operator has
  not compared is not authenticated trust, whatever the preview
  showed.
- T3. Failure semantics [NEW — review, reusing existing codes where they
  exist]: trust file absent or unreadable at install time refuses with
  `activation_trust_missing`; trust file malformed (wrong first line,
  missing/duplicate verifier line, unknown field, non-hex64 verifier
  value, empty revoked id) refuses with `activation_trust_malformed`
  [NEW code]; verifier value in the capability differing from the trust
  file refuses with the existing `activation_verifier_mismatch`;
  capability `review_key_id` in the trust file's revoked-key list
  refuses with the existing `activation_review_key_revoked`; capability
  `id` in the revoked-capability list refuses with
  `activation_capability_revoked` [NEW code]. A bare-string revoked list
  is impossible in native code (string-array type) and refuses as
  `activation_revoked_type` [EXISTING: Activation.mqh header].
- T4. Trust state is re-read, not cached blindly, and revocation
  LATCHES [NEW — review]: the EA re-reads `activation-trust.txt`
  ONCE PER DRIVE, before the first `EffectiveLive` evaluation of
  that Drive (not at every evaluation within the Drive — the
  re-read point is pinned here so Item 2 cannot invent a second
  one). Revocation latency is therefore ONE DRIVE, not
  instantaneous — consistent with E2's honesty about expiry
  latency: the guarantee is "no Live evaluation passes after the
  first Drive that observes the flip", never "instant". If, at that
  re-read, the trust file shows a key revocation, a capability
  revocation, or a verifier-hash change, or is absent/malformed,
  WHILE a production slot is installed, the EA MUST at that first
  Drive: (a) flip the mode to Observe with the specific reason
  (`activation_review_key_revoked` /
  `activation_capability_revoked` / `activation_verifier_mismatch` /
  `activation_trust_missing` / `activation_trust_malformed`),
  (b) CLEAR the in-memory production slot, and (c) set a
  process-lifetime latched flag (e.g.
  `m_production_revocation_latched`; exact name is Item 2's) that
  blocks `EffectiveLive` for the rest of the process. The latch is
  process-lifetime memory ONLY, like the slot itself: an EA restart
  clears both latch and slot, returning the EA to Observe, which
  still requires a fresh install — restart is never a silent
  re-enablement path because the slot is gone. Restoring a trust
  file NEVER re-enables a latched slot: after a latch, a restored
  (even byte-identical pre-revocation) trust file leaves the mode
  at Observe with the latched reason, and ONLY a fresh P3 + C1–C3
  install (new producer run or re-copy of a still-valid capability
  + Panel Review→Confirm, §3.3) clears the latch and re-enables
  Live. The two restoration cases are distinguished normatively:
  "trust file restored BEFORE any activation" is harmless (no slot
  exists, nothing is latched, a later install proceeds normally);
  "trust file restored AFTER a flip while a slot was installed"
  MUST NOT restore Live (slot cleared, latch set). Read-error case,
  DECIDED here (no implementer choice left): a single failed
  re-read LATCHES exactly like a successful re-read showing
  revocation — a failed re-read is distinguished from a successful
  re-read showing revocation ONLY in the health reason recorded
  (`activation_trust_missing` / `activation_trust_malformed` vs the
  revocation code), NEVER in outcome: in neither case may a later
  "good" trust file silently re-enable a latched slot. Transient
  read errors therefore fail closed AND latched; the operator
  recovers ONLY by a fresh install, never by the EA retrying with
  old trust and never by restoring the file alone. Stale trust is
  NEVER silently retained. The previous sentence in the
  FAIL-reviewed version ("the operator recovers by restoring the
  trust file") is DELETED as the C-2 hole: file restoration alone
  is not recovery after a latch.

### 3.3 Consumer (EA-side install, staging, confirmation, storage)

- C1. Loader [NEW — review]: Item 2 adds a production loader (new
  function; placement in `Activation.mqh` or a new include is an Item 2
  file-layout decision, but the behaviour below is normative). LOADER
  TRIGGER, PINNED (R-4): the loader runs ONLY when the operator
  invokes the Panel Review action for activation (action
  `activation`, §3.3 C7) in-terminal. The EA NEVER polls the owner
  directory for appearing capability files and NEVER auto-loads or
  auto-stages a file that merely appears: a file sitting in the
  owner directory stages nothing until the operator Reviews it, and
  staging still grants nothing until Confirm (C3). The loader
  reads ONLY the exact basename `activation-capability.txt` from the
  owner directory under `FILE_COMMON`. It MUST NOT read a capability
  from an EA input string, a chart object, a network source, or any
  other path. A file named `activation-capability.consumed*`, a file
  named `stg.tmp`, or any other name is ignored (see C6, §3.1 P3).
- C2. Validation [EXISTING + NEW — review]: the loader calls the
  EXISTING `AZActivationValidateCapability` with live expected values —
  binding from the envelope binding, config id/version from the
  confirmed configuration, build/reference from `m_build`/`m_reference`,
  owner generation from `m_owner.Generation()`, approved verifier hash
  from the provisioned trust file (T1–T2), revoked key ids from the trust
  file, `now_server` = the current account server epoch — in the
  EXISTING check order with the EXISTING codes (§1.2). Item 2 MUST NOT
  reorder, loosen, or skip any of these checks, and MUST NOT add a
  bypass for any of them. Additional production checks (all
  [NEW — review], all fail-closed):
  - production mode: `MQLInfoInteger(MQL_TESTER) == 0`, else refuse
    with `activation_mode_mismatch` [NEW code] (the production loader
    MUST NOT run in Tester at all; Tester keeps its own install path.
    The code is NARROWED to this half only: the FAIL-reviewed
    "Tester install used in production evaluation" half is DELETED
    as vacuous, because `InstallActivationEvidence` already refuses
    outside Tester with `release_producer_unavailable` — there is no
    second half to name);
  - ownership held: `m_owner.Held()` true, else refuse with the
    existing `owner_not_held`;
  - capability id / evidence_id form: `id` and `evidence_id` MUST each
    match `[A-Za-z0-9_-]+` with length 1–128, else refuse with
    `activation_capability_malformed` BEFORE staging and before any
    C6 rename (P3 producer rule, enforced here at the loader);
  - validity window (CODE GATE, R-8a): `expires_server - now_server`
    ≤ 7×86400 where `now_server` is the account server epoch at
    install, else refuse with `activation_validity_window` [NEW
    code, §3.8]. A longer window requires explicit justification
    recorded in a design amendment and re-review; it MUST NEVER
    arrive silently by a producer issuing a longer expiry, and the
    loader MUST NOT accept one on policy grounds;
  - observation source bound: the EA's clock runtime MUST have a
    production `IAZClockObservationSource` bound (the native
    `SymbolInfoTick` provider, §1.4; binding procedure §3.3 C8), else
    refuse with `operating_source_unbound` [NEW code, RATIFIED per
    review ruling J7: the bound-source check is
    `ObservationSourceBound()`];
  - not already active: if a production activation is already installed
    and confirmed in this process, a second install refuses with
    `activation_already_active` [NEW code] until the operator first
    Revokes (§3.4). Silent overwrite is forbidden.
- C3. Staging and explicit confirmation [NEW — review, following the
  Panel model of §1.5]: a validated capability is STAGED ONLY. Staging
- C3. Staging and explicit confirmation [NEW — review, following the
  Panel model of §1.5; wiring pinned in C7]: a validated capability is
  STAGED ONLY. Staging grants nothing: `EffectiveLive` MUST remain
  false while staged-but-unconfirmed, and the health reason for the
  release component MUST be `activation_not_confirmed` — labeled
  HEALTH REASON ONLY, not a refusal code (review ruling J7). The
  operator MUST then perform an explicit in-terminal Panel
  Review→Confirm for the activation action, in the same Panel session,
  with the preview displaying: capability `id`, `evidence_id`, binding
  (server/login/symbol/magic), config id/version, build/reference hash
  prefixes, owner generation, `expires_server` (as a readable server
  time), review key id, the FULL 64-hex verifier hash, the trust
  file's revoked-key and revoked-capability counts, and the 7-day
  window result (window length in seconds, must be ≤ 604800).
  TRUST-AUTHENTICATION STEP, NORMATIVE (R-3, option (a)): BEFORE
  pressing Confirm, the operator MUST compare the preview's FULL
  64-hex verifier hash character-for-character against the
  independently obtained C5 record (second channel, O5) — a prefix
  comparison is NOT sufficient, and a plausible-looking hash the
  operator did not compare authenticates nothing. The operator's
  Confirm press IS the comparison attestation: Confirm is only
  meaningful after that comparison, and the journal event (C5)
  records the compared full hash plus
  `trust_comparison_attested=true` as the meaning of that press.
  Confirm revalidates the staged capability against live state
  (binding/config/build/generation/expiry/window/revocation/trust/
  latch) before installing; any change since staging refuses and
  drops the staged capability. STAGED-CAPABILITY LIFETIME, PINNED
  (review ruling J8): 60 s, server epoch — the Panel's existing
  staged-request lifetime [EXISTING: Panel.mqh:75
  (`expires_server = server + 60`), 92–94 (Confirm requires `server`
  within `[confirmed_server, expires_server]`), Controller.mqh:545–
  547 (`Apply` guard: `expires_server == confirmed_server + 60`)].
  A Confirm after the 60 s window refuses and drops staging; Item 2
  MUST NOT invent a different staging timeout. Cancel, EA restart,
  terminal restart, expiry of the 60 s window, or a failed
  revalidation drops the staged capability without installing it —
  and drops BOTH halves of the carrier (Panel staged request AND
  Controller-side staged slot, C7); a half-dropped stage (Panel
  staged but Controller slot present, or vice versa) MUST be
  impossible, because Stage writes both in one step and every drop
  path clears both.
- C4. Storage [NEW — review]: on Confirm, the capability is stored in a
  NEW, SEPARATE in-memory slot (e.g. `m_production_activation` plus a
  `m_production_activation_confirmed` flag; exact names are Item 2's).
  It MUST NOT overwrite or share storage with the Tester-only
  `m_activation` slot, and the Tester install path MUST NOT write to the
  production slot. Alongside the slot, the EA holds the
  process-lifetime revocation latch flag (T4, §3.4 E7; e.g.
  `m_production_revocation_latched`), initially false, set only by a
  T4/E7 flip, cleared only by a fresh P3 + C1–C3 install or by
  process restart (which also clears the slot). Storage is
  process-lifetime memory ONLY: it is NEVER written to the journal,
  the state file, the owner directory, or any persistent file, and it
  is NEVER restored on `Init`/restart. A restart therefore always
  returns the EA to Observe until the operator repeats
  P3 + C1–C3 with a fresh (or still-valid, unexpired) capability file.
- C5. Journal/audit [NEW — review]: Confirm journals an activation
  event recording: capability `id`, `evidence_id`, binding, config,
  the first 16 hex chars of `build_hash` and of `reference_hash`
  (full hashes are already in configuration/state), the FULL
  `verifier_source_sha256` (a tree hash, not a secret — journaled in
  full, stated plainly), owner generation, `expires_server`, review
  key id, the operator-confirm action, and
  `trust_comparison_attested=true` with the compared full hash (C3).
  The journal event MUST NOT contain any secret (there is none in the
  capability). Revoke, expiry-flip, and latch events are journaled the
  same way (§3.4), with the latch event naming the flip code and
  stating that only a fresh install re-enables. Telemetry/health MUST
  expose: effective mode, release status, active activation `id` (not
  a secret), `expires_server`, the latched flag and latched reason
  when latched, and the current refusal code when not Live, so the
  monitor (§3.7) can display and alert on them without any control
  capability.
- C6. File consumption [NEW — review]: on successful Confirm, the EA
  renames `activation-capability.txt` to
  `activation-capability.consumed-<id>.txt` in the same owner directory
  (best-effort: if the rename fails, installation still stands because
  authority is the in-memory slot, but a warning event MUST be
  journaled). The consumed file is NEVER re-read as an activation input
  (C1 reads only the exact basename). A subsequent activation therefore
  always requires the operator to place a fresh `activation-capability.txt`
  (a new producer run, or a re-copy of a still-valid capability after
  an explicit Revoke) — a leftover file alone can never re-activate a
  restarted EA. The rename target uses the loader-validated `id`,
  which by C2/P3 matches `[A-Za-z0-9_-]+` length 1–128, so no
  separator, path escape, or drive-letter injection is possible in
  the target name.
- C7. Panel wiring (R-4, NORMATIVE — no implementer invention; the
  gaps the review found in `Panel.mqh` are closed here, not left to
  Item 2):
  - Action strings [NEW — review]: `activation` (install) and
    `activation_revoke` (explicit Revoke, E5). Item 2 MUST add both
    to the Panel `Stage` allowlist [EXISTING: Panel.mqh:70–74 lists
    the supported actions today; no activation action exists there
    today] and to the `Apply` dispatch (below). No other activation
    action string may be invented.
  - Staged-payload carrier [NEW — review]: TWO halves, one
    authorization. (i) Panel half: a NEW `AZControlRequest` field
    `activation_id` (string; the staged capability's `id`, a lookup
    key only — NOT the capability payload, which never travels in
    the Panel request struct). The Panel staged request for action
    `activation` carries `binding`, `action="activation"`,
    `activation_id`, and the standard `confirmed_server` /
    `expires_server` 60 s window (C3). (ii) Controller half: a
    Controller-side staged slot (e.g. `m_staged_activation` holding
    the full validated capability + the trust snapshot it was
    validated against + the compared full verifier hash; exact type
    is Item 2's). Consistency rules, normative: Stage writes BOTH
    halves in one step — the Review action (C1 loader) validates,
    then the Controller stores the slot and the Panel stores the
    staged request with the matching `activation_id`; if either
    write fails, BOTH are dropped and staging fails. Confirm
    (`Apply`) looks up the Controller slot BY the Panel request's
    `activation_id`; a mismatch (no slot, or slot id != request
    `activation_id`) refuses with `control_unconfirmed_or_expired`
    and drops both halves. Cancel clears BOTH halves. Restart
    clears BOTH halves (both are process memory: Panel `m_staged` /
    `m_pending` and the Controller slot are in-memory members, never
    persisted). Expiry of the 60 s window or a failed Confirm
    revalidation drops BOTH halves. At no point may a Panel staged
    request without a matching Controller slot, or a Controller slot
    without a matching Panel staged request, be Confirmable.
  - Preview builder [NEW — review]: a new preview branch for action
    `activation`, built at Stage time from the staged slot (never
    from the file, so the preview cannot diverge from what Confirm
    will revalidate): capability `id`, `evidence_id`, binding
    (server/login/symbol/magic), config id/version, build/reference
    hash prefixes, owner generation, `expires_server` as a readable
    server time, review key id, the FULL 64-hex verifier hash, the
    trust file's revoked-key and revoked-capability counts, the
    7-day window result (≤ 604800 s), and the instruction line
    "COMPARE the full verifier hash character-for-character against
    the independently obtained C5 record before Confirm; Confirm
    attests to that comparison." The preview MUST NOT display a
    truncated verifier hash anywhere.
  - `Apply` branch [NEW — review]: a new branch in Controller
    `Apply` [EXISTING: Controller.mqh:538+; generic guard :545–547
    already enforces `expires_server == confirmed_server + 60` and
    `server` within `[confirmed_server, expires_server]`, plus
    `m_owner.Held()`, `request.confirmed`, and binding match] for
    `request.action == "activation"`, placed AFTER that generic
    guard: it revalidates the staged slot against live state
    (binding/config/build/generation/expiry/window/revocation/trust/
    latch, C3), then installs into the C4 production slot, journals
    the C5 event (with the comparison attestation), performs the C6
    consume rename, and clears both staging halves. `Confirm`
    [EXISTING: Controller.mqh:845: `m_panel.Confirm(...) &&
    Apply(request,error)`] routes through this branch unchanged in
    shape; no new Confirm entry point is invented.
  - Revoke dispatch [NEW — review]: action `activation_revoke` is
    stageable and confirmable WITHOUT any staged capability pending
    (E5 requires this): Stage accepts `activation_revoke` with
    `binding` only (no `activation_id`, no payload); its preview
    names the currently active activation `id` (or "none active");
    Confirm → `Apply` branch for `activation_revoke` clears the C4
    production slot immediately (same Drive), drops any staged
    capability (both halves), journals a revoke event, and does NOT
    set the revocation latch (explicit Revoke is itself the
    authorization to deactivate; a later fresh install is a new
    authorization, not a latch bypass). If no activation is active,
    Revoke is a no-op success (journaled), never an error that
    blocks other Panel actions.
  - Loader trigger restated (C1): operator Panel Review for action
    `activation` is the ONLY trigger. There is no EA polling
    trigger, no Timer auto-load trigger, and no file-watch trigger.
    Staging is therefore operator-triggered but NOT operator-
    authorized until Confirm (C3) — automatic staging is forbidden
    even as a convenience, so that a file drop alone stages nothing.
- C8. Production observation-source binding procedure (R-5,
  NORMATIVE): who, when, marker, failure — specified so Item 2
  invents none of it.
  - Who instantiates: the Controller. Item 2 adds a Controller
    member holding the provider (e.g. `CAZNativeClockObservationSource
    m_clock_observation_source`; exact member name is Item 2's).
    No service, script, or Panel action instantiates it.
  - When: in `ConfigureRuntime`, AFTER configuration confirmation
    and binding match (not in `Init`, which only sets
    `m_build`/`m_reference` [EXISTING: Controller.mqh:414] and
    runs before the confirmed configuration exists). Steps, in
    order: (1) `provider.Configure(envelope binding)`; (2) read
    the process marker via `AZReadClockProcessMarker(owner
    directory, marker, error)` [EXISTING: ServiceInputs.mqh:66–75,
    reads `clock-process.bin` published by the service via
    `AZPublishClockProcessMarker`]; (3) `provider.SetMarker(marker)`;
    (4) `m_clock_runtime.ConfigureObservationSource(provider, error)`
    [EXISTING: OperatingClock.mqh:441–443 setter +
    `ObservationSourceBound()`]. The binding is process-lifetime;
    a service restart publishes a new marker/pair and the runtime
    anchor is invalidated per `Now()` (marker mismatch), never
    silently re-bound to the old marker.
  - Failure semantics, DECIDED here: a binding failure at
    `ConfigureRuntime` (marker absent/unreadable, provider
    Configure failure, setter failure) is NOT fatal to EA startup
    — the EA continues in Observe — BUT the Controller MUST
    re-attempt steps (2)–(4) on each subsequent Drive while unbound
    and no production slot is installed, and production install
    (C2) MUST refuse with `operating_source_unbound` until
    `ObservationSourceBound()` is true. Binding is therefore
    DEFERRED, not waived: there is no install path, fallback, or
    grace mode that proceeds without a bound source, and a
    harness-only `SetBoundQuote` quote MUST NEVER satisfy this
    check [EXISTING: ClockProducer.mqh header]. The
    `operating_source_unbound` code is RETAINED as the install
    refusal (review ruling J7).

### 3.4 Expiry and revocation semantics (fail-closed, no silent continuation)

- E1. Expiry check, every evaluation [EXISTING predicate element,
  extended normatively here]: `EffectiveLive` requires
  `server_epoch < expires_server` at install AND at every evaluation.
  There is NO grace period, NO grace window, NO rounding, NO
  auto-renewal, and NO renewal-by-file-replacement while active
  (C2's `activation_already_active` rule forces an explicit Revoke
  first). `expires_server` is a server epoch in seconds, compared
  against the account server epoch, never against local wall-clock
  time and never against the operating-clock derived UTC (the two
  clocks are independent authorities; expiry is a server-epoch rule).
- E2. Expiry mid-session [NEW — review behaviour, EXISTING code for the
  reason]: at the first evaluation where `server_epoch >= expires_server`,
  the mode flips to Observe immediately: no new entries, no new Live
  intents, health release status becomes waiting with reason
  `activation_capability_expired`, and an expiry event is journaled.
  The flip happens at the next Drive/evaluation; Item 2 MUST NOT add a
  background timer solely to flip faster, and MUST NOT claim
  instantaneous flipping — the guarantee is "no Live evaluation passes
  after expiry", which the per-evaluation check provides.
- E3. What expiry does NOT do [NEW — review]: expiry does NOT
  force-close open positions, does NOT cancel already-sent SL/TP/BE
  instructions, and does NOT delete journal/ledger state. Open
  positions continue under the existing Observe-safe paths only
  (reconciliation) — they receive no new Live entry management that
  requires `EffectiveLive`. Stated as the verifiable claim (M-2
  correction: the FAIL-reviewed version cited a code comment for
  Observe TP correction, which is not a code-path citation):
  broker-side SL/TP already sent remain in force; no new Live
  management runs after the flip. Forcing a close on expiry would
  itself be a trading action taken without Live authority, so it is
  forbidden. OPERATOR DUTY (review ruling J4): after an
  expiry/revocation flip, open positions are unmanaged except by
  broker-side protection until the operator re-activates or manages
  them manually — the monitor's pre-expiry alert (§3.7 step 8) is
  the mitigation, and unmonitored operation after a flip is outside
  this design. (If the re-review disagrees and requires an expiry
  close-out policy, that is a separate, explicitly ratified design
  decision, not a silent consequence of this design.)
- E4. Revocation, two levels, WITH LATCH [NEW — review, EXISTING codes
  where noted; latch per T4/E7]: (a) KEY revocation: adding a
  `review_key_id` to the trust file's revoked list (T2) takes effect
  at the next Drive's trust re-read (T4) and flips the mode to Observe
  with reason `activation_review_key_revoked`, AND latches (slot
  cleared, latch set, §3.4 E7); a later install with that key refuses
  at validation with the same code. (b) CAPABILITY revocation:
  adding a capability `id` to the revoked-capability list takes effect
  the same way, with reason `activation_capability_revoked` [NEW code]
  and the same latch. (c) Durable revocation (C8) — removing the pin
  from reviewed verifier source, issuing a new approved trust record,
  re-certifying — retires the old trust record; the EA enforces it
  through T4 because the trust file's verifier hash will no longer
  match a capability bound to the retired record
  (`activation_verifier_mismatch`), and that mismatch LATCHES like
  any other trust flip. C8 rotation procedure, normative: the
  operator MUST Revoke (E5) BEFORE updating `activation-trust.txt`
  to the new approved hash as part of the C8 step; updating the
  trust file without Revoking first fires the latch anyway, so the
  outcome is identical (fresh install required) — there is no
  rotation path that preserves a live slot across a trust change.
  Revocation is never retroactive to already-journaled events, and
  never deletes history.
- E5. Explicit operator Revoke [NEW — review; wiring §3.3 C7]: the
  Panel MUST offer an explicit Revoke action for an active production
  activation. Revoke clears the in-memory production slot immediately
  (same Drive), flips the mode to Observe, journals a revoke event
  (capability `id`, reason), and does NOT depend on file deletion
  (file deletion, if the operator also removes the consumed file, is
  hygiene, not authority). After Revoke, a fresh install requires
  P3 + C1–C3 again. Revoke MUST NOT require a terminal restart and
  MUST NOT be blockable by a pending staged capability (a staged
  capability is dropped on Revoke, both halves, C7). Revoke does NOT
  set the revocation latch (it is the operator's own authorization to
  deactivate; the latch exists for UNILATERAL trust flips, not for
  the operator's explicit action).
- E6. Validity window, CODE-ENFORCED (REDESIGN, review ruling J6 —
  policy-only REJECTED): at install, the loader MUST enforce
  `expires_server - now_server ≤ 7×86400` where `now_server` is the
  account server epoch at install, else refuse with
  `activation_validity_window` [NEW code, §3.8] (check site: C2).
  The 7-day value matches the original recommendation; the change is
  enforcement, not length. A longer window may be proposed only with
  explicit justification in a design amendment + re-review, never
  silently. The operator SHOULD still re-issue before expiry via a
  fresh producer run rather than letting expiry interrupt a session.
  The window is an INSTALL gate only: after install, the per-
  evaluation `server_epoch < expires_server` check (E1) is the
  ongoing bound; a capability valid at install does not gain extra
  life from the window rule, and the window rule does not extend
  expiry.
- E7. Latch semantics, complete (REDESIGN R-2; the normative home of
  the latch, supplementing T4): the latch flag is set ONLY by the
  first Drive observing, while a production slot is installed, one
  of: key revocation, capability revocation, verifier-hash change,
  trust-file absence, trust-file malformation, or a failed trust
  re-read. Setting the latch ALWAYS clears the slot in the same
  Drive. While latched, `EffectiveLive` is false (predicate conjunct
  §3.5), the health reason is the latched flip code, and NO trust-
  file content — including a byte-identical restoration of the
  pre-flip file — changes that. The latch is cleared ONLY by (a) a
  fresh P3 + C1–C3 install that fully validates (which replaces the
  latched state with a new confirmed slot), or (b) process restart
  (which clears slot and latch together, leaving Observe). The latch
  is NEVER cleared by trust-file restoration, by a Drive re-read,
  by Revoke (Revoke does not set it, E5), or by the passage of time.
  Tests (normative for Item 2, §10): revoke → restore-old-file →
  still Observe; hash-change → restore-old-file → still Observe;
  absent/malformed → restore → still Observe; only-fresh-install-
  re-enables (fresh P3 + C1–C3 after a latch returns Live when all
  other conjuncts hold).

### 3.5 The new EffectiveLive predicate (without deleting the Tester gate)

Mode is determined FIRST, by `MQLInfoInteger(MQL_TESTER)` at evaluation
time — never by a flag, input, file, or stored mode [NEW — review]:

- Tester mode (`MQL_TESTER != 0`): `EffectiveLive` is EXACTLY the existing
  predicate [EXISTING: Controller.mqh:188–198], including the
  `AZ03-Test/` root condition and the Tester-only `m_activation` slot.
  Tester suites keep passing in their own mode; the production slot,
  trust file, and production loader are ignored in Tester mode.
  Production state MUST NOT leak into a Tester evaluation and Tester
  state MUST NOT leak into a production evaluation.
- Production mode (`MQL_TESTER == 0`): `EffectiveLive` is true ONLY if
  every conjunct below holds (all fail-closed; any missing/invalid piece
  refuses, and the health reason names the failing code):

```
EffectiveLive_production =
    production_activation_installed_in_this_process   // C4 slot, confirmed via C3
  AND production_activation.verified
  AND production_activation.id non-empty AND evidence_id non-empty
  AND production_activation.id AND evidence_id match [A-Za-z0-9_-]+ length 1–128   // C2/P3
  AND NOT production_revocation_latched   // T4/E7; latched until fresh install or restart
  AND binding == envelope binding
  AND config_id == confirmed config id AND config_version == confirmed config version
  AND build_hash == m_build AND reference_hash == m_reference
  AND owner_generation == m_owner.Generation() AND m_owner.Held()
  AND account server_epoch < expires_server
  AND review_key_id NOT in current revoked-key list
  AND capability id NOT in current revoked-capability list
  AND trust file present, well-formed, and verifier hash == capability verifier_source_sha256
  AND requested_mode == "Live"
  AND configuration confirmed AND runtime_ready
  AND NOT waiting_account AND account connected AND NOT poisoned
  AND ClockAuthorized (Section 3.6)
  AND account-state checks (pure state, see below — NEVER procedure calls)
```

  ACCOUNT-STATE CONJUNCTS, DEFINED PURELY (R-8c — this REPLACES the
  FAIL-reviewed version's "Bootstrap account checks pass" and
  "ConfigureRuntime checks pass" conjuncts, which are DELETED as
  written): `Bootstrap` [EXISTING: Controller.mqh:50–60] and
  `ConfigureRuntime` are PROCEDURES with side effects (broker
  configure, state mutation), not pure predicates, and Item 2 MUST
  NEVER call either from inside `EffectiveLive` — a side-effectful
  predicate evaluated from `RefreshReadiness`, Step eligibility
  (Controller.mqh:337), and Drive status would be a design error,
  not a strengthening. The predicate instead checks ONLY observable
  state already present in the EA: `m_runtime_ready` true;
  `m_account.connected` true; `!m_waiting_account`; envelope binding
  == confirmed configuration binding; account currency USD (when
  known); margin mode retail hedging (when identity known). These
  overlap existing conjuncts deliberately and are Drive
  prerequisites (Bootstrap/ConfigureRuntime run on the Drive path
  before evaluation, never inside the predicate); the overlap is
  stated, not hidden, and no new state is introduced by this clause.
  The Tester-only conditions (`MQL_TESTER`, `AZ03-Test/` root) MUST NOT
  appear in the production branch, and no production condition may be
  satisfied by Tester state. `InstallActivationEvidence()` is UNCHANGED
  and stays Tester-only; the production install is a NEW function
  (C1–C3) that refuses in Tester mode with `activation_mode_mismatch`.
  `InstallActivationEvidence`'s `release_producer_unavailable` refusal
  outside Tester is thereby superseded ONLY by the new production path
  — Item 2 MUST NOT simply delete the Tester gate from either function,
  and MUST NOT widen `InstallActivationEvidence` to production. The new
  gate is at least as strict as the old Tester gate because it retains
  every old conjunct (adapted to production mode) AND adds: production
  observation-source binding, trust-file provisioning, Panel confirmation,
  process-lifetime storage, per-Drive revocation re-checks, the
  revocation latch, and the code-enforced 7-day window — none of
  which the Tester gate has.
- Health/status and operating telemetry mapping [EXISTING behaviour,
  extended; mapping PINNED, R-8b]: `RefreshReadiness` sets
  `effective_mode = EffectiveLive() ? "Live" : "Observe"` and
  `release_ready = EffectiveLive()` [EXISTING: Controller.mqh:201–253,
  health assignment at :253, Drive status at :386]. Its live-clock
  computation [EXISTING: Controller.mqh:203–205] today sets
  `r.live_clock_id` / `r.live_clock_expires_server` from legacy
  service fields only (`m_service.clock_proof_id`,
  `m_service.clock_expires_server`) and calls the legacy clock only.
  Under this design it MUST use the corrected `ClockAuthorized`
  selector (§3.6) and map the telemetry fields by SELECTED branch:
  operating-selected → `live_clock_id = m_service.lease.id` and
  `live_clock_expires_server = m_service.lease.expires_server`
  [EXISTING field names: Types.mqh:533–541 `AZClockLease`
  (`id`, `expires_server`), 559–573 `AZServiceSnapshot.lease`];
  legacy-selected → the existing legacy fields
  (`m_service.clock_proof_id`, `m_service.clock_expires_server`).
  Operating clock evidence is therefore reported through the SAME
  `live_clock_id` / `live_clock_expires_server` fields with the
  operating mapping above — NOT through a separate field, and never
  by reporting legacy fields while the operating branch is selected
  (a wrong mapping would silently misreport clock evidence to the
  monitor, §3.7 step 8). When `ClockAuthorized` fails, the fields
  are left empty/zero as today (set only on success) and the health
  reason names the failing clock code. In production, when not Live,
  the release component reason MUST be the specific failing code
  (expiry, revocation, latch, trust, clock, binding, etc.), never a
  generic "observe" reason that hides which piece failed.
  `observe_release_pending` remains only as the pre-activation default
  reason, not as a mask for a specific failure.

### 3.6 Operating-clock path in production (the exact clock/lease rule)

Define `ClockAuthorized` as a mode-selected predicate. It MUST be used
at ALL of these call sites (Item 2 refactors them to a single helper;
exact helper name is Item 2's, behaviour is normative here):

- `EffectiveLive` (replacing the legacy-only call at
  Controller.mqh:191),
- `RefreshReadiness`'s live-clock computation (Controller.mqh:203),
- `Reconcile`'s read-only readiness check (Controller.mqh:262),
- `Drive`'s clock status (Controller.mqh:375–377; its CURRENT selector
  is the UNCORRECTED one and MUST be conformed to this helper — do
  not leave a second divergent selection rule, and conform its
  Status clock-id expression to the same selector: operating-selected
  → `m_service.lease.id`, else `m_service.clock_proof_id`).

THE RULE (normative, no exceptions) — CORRECTED SELECTOR (R-1, fixing
review C-1; the FAIL-reviewed version selected on
`AZServiceHasOperating` alone, which reintroduced the OR-fallback
the design forbids):

```
IF AZServiceHasOperating(m_service) OR m_operating_present
  // AZServiceHasOperating: service_instance non-empty OR lease.id non-empty [ServiceInputs.mqh:56-57]
  // m_operating_present: committed operating checkpoint present in EA state [Controller.mqh:26, 423, 763, 1054]
  // The OR is the whole point: EITHER an operating frame OR a committed checkpoint selects operating.
  // A v1 snapshot CANNOT deselect operating once a checkpoint exists; the checkpoint alone holds the branch.
  THEN ClockAuthorized =
         m_operating_present
       AND m_account.quote_ready
       AND operating AZServiceClock(m_service, configuration, m_operating, m_clock_runtime, m_account.quote) passes
       // = OperatingClock.mqh:2591-2630 checks (Section 1.4) in full, including
       //   runtime.Now() with its 600 s lease window, 2000 ms agreement, 3000 ms staleness,
       //   and observation-source quote match when a source is bound.
       // The legacy AZServiceClock result is NOT consulted, NOT OR-ed, NOT used as a tiebreak.
       // If this branch fails, Live refuses with THAT branch's error code (operating_* / clock_*).
       // There is NO fallback to the legacy clock on operating failure.
       // NOTE: the C-1 hole case lands here: v1 snapshot (AZServiceHasOperating false)
       //   WITH checkpoint present (m_operating_present true) → operating branch →
       //   operating AZServiceClock refuses (v1 frame carries no operating source/version:
       //   operating_service_source) → Live refuses. It MUST NOT reach the legacy branch.
  ELSE ClockAuthorized =
         legacy AZServiceClock(m_service, configuration, server_epoch) passes
       // = ServiceInputs.mqh:139-157 checks in full (600 s TTL, az03-clock-v1, exact map bytes).
       // If this branch fails, Live refuses with THAT branch's error code (clock_live_*).
       // Operating checks are not consulted when no operating frame exists AND no checkpoint exists.
```

SELF-CHECK (the redesign's own gate, to be re-verified by the
re-reviewer): the selector CANNOT select legacy when
`m_operating_present` is true — the OR makes that structurally
impossible, whatever `m_service` contains. Any Item 2 code that
selects legacy while `m_operating_present` is true violates this
section.

Corollaries, all normative:

- R1. A legacy-only failure MUST NOT veto an operating lease, and an
  operating failure MUST NOT be rescued by a legacy clock. The selection
  is by frame-or-checkpoint type (the corrected OR selector), not by
  "either passes". An OR-fallback ("pass if either clock passes") is
  FORBIDDEN: it would let a stale legacy clock authorize entries after
  an operating lease failed, and let a legacy clock mask a broken
  operating adoption.
- R2. SCOPE, PINNED (R-8e): this corollary applies to
  `ClockAuthorized` ONLY. Operating-present but checkpoint-absent
  (`m_operating_present` false) WITH an operating frame present
  selects the operating branch under the corrected selector and
  FAILS on the `m_operating_present` conjunct (not a legacy fallback):
  the historical map is NEVER a substitute for `ClockAuthorized`
  after the operating path has begun. The operator recovers by
  completing Timer adoption of the checkpoint, not by falling back.
  `MappedNow` [EXISTING: Controller.mqh:77–89] is UNCHANGED: it
  selects the operating view only when `AZServiceHasOperating &&
  m_operating_present` and otherwise uses the historical map,
  including the pre-adoption bootstrap case (operating frame
  present, checkpoint absent). That fallback is NOT a Live gate —
  entry eligibility requires `EffectiveLive` (Controller.mqh:337),
  which under the corrected selector fails in that case — and no
  implementer may "fix" `MappedNow` on the basis of R2's wording.
  R2's "NEVER a substitute" sentence means NEVER inside
  `ClockAuthorized`, nowhere else.
- R3. Renewal-before-adoption is refused, not silently accepted: when
  coverage is equal to the checkpoint, the frame lease id MUST equal
  the checkpoint lease id, else `operating_service_lease`
  [EXISTING: OperatingClock.mqh:2605–2620]. A same-offset lease renewal
  (same offset, new lease) is adopted ONLY through the Timer adoption
  path, which updates checkpoint lease/head together; it MUST NOT be
  accepted directly by `AZServiceClock`, and it MUST NOT route through
  policy authorization (`AZClockPolicyAuthorizable` refuses
  same-offset refresh with `clock_lease_policy_no_change` and refuses
  file self-confirmation with `clock_lease_policy_self_confirm`
  [EXISTING: OperatingClock.mqh:2633–2650]).
- R4. Legacy-only state can never grant operating capability: a v1
  service snapshot (via the `LoadOperating` header-mismatch fallback)
  with an operating checkpoint present fails the operating branch
  closed [EXISTING: ServiceInputs.mqh `LoadOperating` comment] —
  under the CORRECTED selector this is now structurally true (the
  checkpoint alone selects operating), whereas under the
  FAIL-reviewed selector it was false (the v1 frame deselected
  operating). The operator recovers by running the v2 service, not
  by downgrading.
- R5. Production observation-source binding is mandatory for operating
  authorization in production (C2, procedure C8): the runtime MUST
  have a production observation source bound (native `SymbolInfoTick`
  provider, instantiated by the Controller in `ConfigureRuntime`,
  marker via `AZReadClockProcessMarker`); a harness-only
  `SetBoundQuote` quote MUST NOT satisfy production freshness
  [EXISTING: ClockProducer.mqh header]. In Tester mode this
  requirement does not apply (Tester suites use harness quotes by
  design); the requirement is production-only and mode-gated with the
  predicate in §3.5.
- R6. No guard is loosened by this rule: lease span stays 600 s, renewal
  cadence 300 s, gap/staleness bounds stay 3000/2000 ms, quote agreement
  stays 2000 ms, offset stays 7200/10800 only, map bytes must still
  match exactly, and coverage equality/append rules are unchanged.
  This rule changes WHICH check authorizes the clock, never the
  strictness of either check.
- R7. Normative Item 2 test cases for the corrected selector (R-1;
  these are REQUIREMENTS, not suggestions): (a)
  v1-snapshot-with-checkpoint: committed checkpoint present
  (`m_operating_present` true), service snapshot replaced by a v1
  snapshot (via the `LoadOperating` header-mismatch fallback or a
  v1-mode service publication) carrying a fresh, otherwise-valid
  legacy clock — `ClockAuthorized` MUST select the operating branch
  and MUST refuse with `operating_service_source` (operating source/
  version mismatch), and `EffectiveLive` MUST be false; the legacy
  clock MUST NOT rescue it. (b) Restart case: after an EA restart,
  `m_operating_present` is false (operating-home recovery stays
  refused, §5/J5) while a still-v2 service frame is present —
  `ClockAuthorized` MUST select the operating branch (frame present)
  and MUST fail on the `m_operating_present` conjunct until Timer
  adoption commits a checkpoint; `EffectiveLive` MUST be false
  throughout, and no legacy fallback may authorize in the interim.
  (c) Pure-legacy case (no frame, no checkpoint) still authorizes
  via the legacy branch when the legacy check passes — the corrected
  selector must not break the legacy-only path. (d) Pure-operating
  case (frame + checkpoint + valid lease) authorizes without any
  legacy check, and a legacy failure alongside it does not veto it.

### 3.7 Startup and monitor flow (design; the actual runs are outstanding)

Designed startup order for a production session (each step is an
operator/terminal action; none is performed by this design):

1. Terminal connected to the bound account; single execution owner held
   (ownership generation current).
2. v2 service running with a fresh operating pair/marker for this EA
   process (challenge echo: service instance, consumer instance, nonce
   must match the EA runtime's current challenge; a service restart
   needs a new marker/pair — runtime is never restored).
3. Operating checkpoint adopted via Timer (lease/head/coverage committed);
   clock status ready under §3.6.
4. Configuration confirmed in-terminal (Panel Review/Confirm for the
   configuration itself, as today); build/reference match the frozen
   build.
5. Producer run (P1–P3) writes `activation-capability.txt` into the owner
   home by atomic publication (`stg.tmp` + rename, P3); operator
   provisions `activation-trust.txt` (T2) from the C5 record by the
   same atomic publication. Neither file is ever written directly
   into its final basename.
6. Operator Panel Review→Confirm for activation (C3/C7): Review
   triggers the loader (C1) and displays the preview including the
   FULL 64-hex verifier hash; the operator compares that hash
   character-for-character against the independently obtained C5
   record (O5/O15) BEFORE pressing Confirm; Confirm attests to that
   comparison, revalidates, installs, journals the event (C5), and
   consumes the file (C6).
7. `EffectiveLive` evaluation ( §3.5) + health release = ready; only then
   is the EA in Live mode. Any step failing leaves Observe.
8. Monitor attached read-only to the telemetry root (monitor-only
   launcher, §1.5). Monitor displays and alerts on: effective mode,
   release status + current refusal code, active activation `id` and
   `expires_server` (with a pre-expiry alert so the operator can re-issue
   before E2 flips the mode), clock lease id + status, account
   connected/binding, and health components. The monitor MUST NOT
   activate, confirm, revoke, write to the owner home, or place orders;
   any monitor control capability would be a separate design.
9. Shutdown/restart: activation is gone (C4); the operator repeats
   steps 2–7. Expiry/revocation during a session follows §3.4; the
   monitor alert is the operator's cue to re-issue or to accept Observe.

### 3.8 Refusal-code table (complete for this design)

Existing codes reused exactly (from §1.2, §1.4, and surrounding code):
`activation_capability_missing`, `activation_capability_version`,
`activation_capability_malformed`, `activation_capability_missing_field`,
`activation_revoked_type`, `activation_binding_invalid`,
`activation_binding_mismatch`, `activation_config_mismatch`,
`activation_build_invalid`, `activation_build_mismatch`,
`activation_reference_invalid`, `activation_reference_mismatch`,
`activation_generation_invalid`, `activation_generation_mismatch`,
`activation_expires_invalid`, `activation_capability_expired`,
`activation_certificate_not_passed`, `activation_not_allowed`,
`activation_review_age_invalid`, `activation_review_key_revoked`,
`activation_trust_missing`, `activation_verifier_invalid`,
`activation_verifier_mismatch`, `release_producer_unavailable`
(Tester install outside Tester — retained for the old function only),
`owner_not_held`, `controller_binding_changed`,
`broker_disconnected`, `configuration_missing`,
`configuration_build_or_binding`, `clock_live_configuration`,
`clock_live_source_or_status`, `clock_live_expired`,
`clock_live_map_changed`, `operating_service_configuration`,
`operating_service_source`, `operating_service_sequence_floor`,
`operating_service_binding`, `operating_service_head`,
`operating_service_lease`, `operating_service_coverage`,
`operating_service_runtime`, `operating_runtime_*` (unanchored, marker,
challenge, freshness, lease, clock_jump, stale_check),
`operating_quote_stale`, `operating_quote_source_mismatch`,
`operating_lease_expired`, `operating_policy_*`,
`clock_lease_policy_guard`, `clock_lease_policy_self_confirm`,
`clock_lease_policy_no_change`, `clock_lease_policy_generation`,
`clock_lease_policy_map`, `clock_lease_policy_binding`.

NEW codes introduced by this design (each requires review ratification
before Item 2 implements it; if the review rejects a code, it MUST name
the replacement code — Item 2 MUST NOT invent one silently):

| Code | Meaning | Raised when |
|---|---|---|
| `activation_mode_mismatch` | Production loader used in Tester ONLY (narrowed per J7; the vacuous "Tester install in production" half is deleted — that function already refuses outside Tester) | C2 mode check |
| `activation_trust_malformed` | Trust file present but malformed (including out-of-order lines, T2) | T3 |
| `activation_capability_revoked` | Capability `id` in revoked-capability list | T3 / E4 |
| `activation_not_confirmed` | HEALTH REASON ONLY (J7) — staged but unconfirmed capability evaluated; NOT a refusal code, never raised as one | C3 health reason |
| `activation_already_active` | Second install while a production activation is active | C2 |
| `operating_source_unbound` | No production observation source bound at production install (check: `ObservationSourceBound()`) | C2 / C8 |
| `activation_validity_window` | Capability window exceeds 7 days at install (`expires_server - now_server > 7×86400`, account server epoch) | C2 / E6 |

No other new refusal code may be introduced by Item 2 without returning
to design review. Every refusal path in Item 2 MUST name one code from
this table. `activation_not_confirmed` appears in the table ONLY as a
labeled health reason so Item 2 does not mistake it for a raisable
code.

## 4. Signature handling — the decision the review must rule on

### 4.1 Why there is no native Ed25519 verification in this design

MQL5 provides no Ed25519 verification primitive to call. A native
implementation would therefore mean hand-implementing RFC 8032 scalar
arithmetic (field arithmetic mod 2^255−19, point decompression,
cofactor handling, canonical-encoding checks) in MQL5, then auditing
that implementation as cryptographic code. That is a large, high-risk,
unaudited-crypto undertaking whose failure modes (a verification bug
that accepts a forged review) are worse than the problem it solves,
while the operator machine that runs the terminal is the same trusted
machine that runs the Python verifier — so native verification would
not add an independent trust domain in the actual deployment, only a
second implementation of the same check in a weaker language for it.
**Decision: Item 2 MUST NOT implement native Ed25519 verification.**
This is a judgment call (J1, §8). If the design/security review
disagrees, the review MUST require a native-verification design as a
separate, explicitly scoped item with its own test/audit plan — Item 2
MUST NOT improvise one inside the activation implementation.

### 4.2 The verified trusted local channel (what is actually trusted)

The production consumer trusts the capability file ONLY through this
channel, whose guarantees and non-guarantees are stated exactly:

Channel definition: a same-operator-machine, local-filesystem-only
handoff. The producer (pinned Python verifier, §3.1) writes
`activation-capability.txt` directly into the EA owner directory; the
operator copies nothing over a network, and no service, script, or
remote party writes into that directory. The EA reads it only from that
directory (C1), re-validates every field against live EA state (§1.2),
requires the independently provisioned trust file (T1–T2), and requires
in-terminal Panel Confirm (C3).

What the channel guarantees:
- (a) The file was produced only after the full Python chain passed
  (certificate + trust + Ed25519 review signature + lock + age +
  explicit `activate_live` + confirmation) — because the producer
  writes the file only on success (P2), and the operator's out-of-bundle
  record (P5) attests to the run.
- (b) A stale, foreign, or mismatched file cannot authorize: any
  binding/config/build/reference/generation/expiry/certificate/
  permission/age/key/trust mismatch refuses with its existing code
  (§1.2), even if the file is well-formed.
- (c) A file alone cannot authorize: staging without Panel Confirm
  grants nothing (C3), and a consumed/renamed file is never re-read (C6).
- (d) The file contains no secret, so its disclosure (e.g. via a
  directory listing) leaks only binding ids and hashes already present
  in the EA configuration.

What the channel does NOT guarantee (residual risk, stated plainly):
- (e) It does NOT authenticate the file's author to the EA. A writer
  who already has write access to the owner directory AND knows all
  live binding/config/build/generation/verifier values (all of which
  are visible in the EA configuration and terminal) could craft a
  file that passes every EA-side check. The EA cannot detect that
  forgery, because the EA has no signature to check (§4.1) and the
  capability carries no signature field.
- (f) Mitigations for (e), all outside the EA except where noted, and
  all required as deployment discipline (not code, except the window
  and latch gates): OS access control on the owner directory (operator
  account only; no network service, shared folder, or second user with
  write access); short capability validity, NOW CODE-ENFORCED at
  install (§3.4 E6: ≤ 7 days, `activation_validity_window`), not
  policy-only; Panel Confirm as a human second step, stated HONESTLY
  (R-3): Confirm WITHOUT the full-hash comparison is
  anti-automation only, NOT anti-forgery — it prevents silent
  activation by file-drop alone (a forged file still needs the
  operator to press Confirm in-terminal), but it detects a forgery
  ONLY if the operator actually performs the character-for-character
  comparison of the displayed FULL 64-hex verifier hash against the
  independently obtained C5 record before Confirm (C3). Confirm
  alone MUST NEVER be claimed as a forgery mitigation; the claim
  "Confirm detects forgery" is true ONLY with the comparison
  performed, and the journal attestation (C5) records that the
  operator attested to it. Journal audit (C5) so any activation is
  visible after the fact; revocation lists (E4) so a compromised key
  or capability can be killed at the next Drive — and, since this
  redesign, that kill LATCHES (T4/E7), so restoring the old trust
  file cannot silently undo it.
- (g) If the review judges (e) unacceptable for Live, the review MUST
  reject this channel design and require either native verification
  (§4.1, as a separate item) or a different authenticated channel
  (e.g. a hardware-backed operator confirmation) before any Live
  enablement. Item 2 MUST NOT proceed on a rejected channel.

Forged-channel-input refusal matrix (how each forgery class is refused):

| Forged input | Refusal |
|---|---|
| Empty/missing file | `activation_capability_missing` |
| Wrong first line / unknown or duplicate field / bad line shape | `activation_capability_version` / `activation_capability_malformed` |
| Any of the 17 fields missing/empty | `activation_capability_missing_field` |
| Binding not well-formed / not the live binding | `activation_binding_invalid` / `activation_binding_mismatch` |
| Wrong config id/version | `activation_config_mismatch` |
| Bad/mismatched build or reference hash | `activation_build_invalid` / `activation_build_mismatch`, `activation_reference_invalid` / `activation_reference_mismatch` |
| Bad/mismatched owner generation | `activation_generation_invalid` / `activation_generation_mismatch` |
| Bad expiry / expired | `activation_expires_invalid` / `activation_capability_expired` |
| Certificate not `passed` / permission not `true` | `activation_certificate_not_passed` / `activation_not_allowed` |
| Review age bad or > 90 | `activation_review_age_invalid` |
| Revoked review key / revoked capability id | `activation_review_key_revoked` / `activation_capability_revoked` [NEW] |
| No/invalid/mismatched verifier hash (trust file) | `activation_trust_missing` / `activation_verifier_invalid` / `activation_verifier_mismatch` |
| Fully correct values, forged by a privileged owner-home writer | NOT detectable by the EA (residual (e); mitigations (f); review must rule per (g)) |

## 5. What this design does NOT change

Each item below is unchanged by this design; any Item 2 interaction with
it MUST be stated as a no-change conformance, not assumed away:

- Account/config/build binding: Bootstrap binding/currency/margin checks
  (§1.5) and `ConfigureRuntime` confirmed/binding/build/reference checks
  are retained as conjuncts of the production predicate (§3.5). Activation
  never overrides, relaxes, or re-binds them.
- Current clock/calendar: the clock rule (§3.6) keeps both clocks at full
  strictness; calendar readiness (service calendar `ready`, produced ≤
  now < expires) and the historical-map exact-bytes rule are unchanged.
  Activation does not refresh, extend, or substitute for clock or
  calendar evidence ("calendar export cannot refresh [clock TTL]"
  remains true for the legacy clock).
- Execution ownership: single-owner rule, `Held()` (global variable +
  marker), generation binding, and `owner_not_held` refusals are
  unchanged. Activation adds a generation conjunct; it does not create,
  transfer, or bypass ownership. A second EA instance/owner cannot
  activate against the first owner's generation.
- Original SL/TP/BE behaviour: strategy, execution, management, and
  manual-BE code are untouched. TP 2.25R, structural SL, sweep/rejection
  BE, regional one-fill/new-structure locks, and sent-token preservation
  are unchanged. Activation reads no economics and writes no SL/TP/BE
  policy (as the dormant reader already does not).
- Risk sizing: 1000 USD price loss per trade (1% of the original
  100000 USD), costs (fees/swap/slippage) separate, per the approved
  cross-device plan budget [EXISTING: Activation.mqh header]. Activation
  does not change volume computation, the economics arrays, or any
  per-order risk input.
- Aggregate exposure/margin, daily and total-loss protections: daily
  fraction 0.03, total floor 90000, operational buffer 200
  [EXISTING: Controller.mqh:236, 737], account guards, and ledger
  coherence checks are unchanged and remain conjuncts of readiness.
  Activation does not raise, lower, or suspend any of them.
- Operating-home recovery: stays refused fail-closed. The runtime is
  never restored across EA restart, a service restart needs a new
  marker/pair, and producer-view restoration rules are unchanged. This
  design does NOT justify any change to operating-home recovery; any
  such change is a separate design decision for review, flagged here
  explicitly and not buried (see J5, §8).
- Latch semantics (Q1–Q3, L6–L7) and the 768/stored-head/48 h budget:
  design-owned, unchanged by this item. Activation neither depends on
  nor alters them. (The activation revocation latch in T4/E7 is a
  SEPARATE, activation-scoped latch defined by this design; it is not
  a change to Q1–Q3/L6–L7, and no later item may claim this design
  pre-approved any change to those semantics.)
- Migration: activation does NOT change migration phase, does NOT
  import Observe state, and does NOT commit `committed_native`.
  Migration commit remains an explicit operator Panel action in MT5
  only, under its own authorization, and migration stays Observe-only
  unless separately authorized. An active Live activation does not
  imply a migration commit and vice versa.
- Telegram: remains OFF and separately authorized. No Telegram send,
  transport, or outbox operation is added, used, or implied by this
  design.
- Tester suites and registry: the Tester predicate, Tester install path,
  and registry totals (controller 344 / total 3726) are unchanged in
  behaviour. Item 2 MUST keep Tester suites passing in Tester mode; any
  registry change caused by Item 2's new tests is Item 2's to justify
  to the reviewer, not something this design pre-approves.

## 6. What the operator/user must STILL provide (outstanding inputs)

Nothing in this table is done, invented, or claimed. Each row names the
input, its owner, and what blocks until it exists. "Owner" means who
must act, not who the agent can impersonate.

| # | Outstanding input | Owner | Blocks |
|---|---|---|---|
| O1 | Reviewer identity, confirmed via a channel independent of the evidence bundle (C1) | User/operator (confirming) + reviewer (identity) | Any pinned key; therefore any valid capability |
| O2 | Reviewer Ed25519 public key (raw 32 bytes) + fingerprint via a second independent channel; no private key ever transmitted (C2) | Reviewer (provides) + operator (records exactly) | Pin (O3/O4) |
| O3 | Out-of-bundle trust decision record: reviewer identity, key id, fingerprint, date, exact verifier source (C3) | Operator (writes) + separate reviewer of that change | Pin change review |
| O4 | Pin into reviewed verifier source: key id + reviewer identity + raw public key in `TRUSTED_REVIEW_KEYS`, diff confined to the pin (C4) | Operator (change) + code reviewer (review) | Producer signature verification (today the pin is EMPTY, so the producer refuses every review) |
| O5 | Second-channel pin verification + fresh trust record over the FINAL FROZEN tree only, yielding the approved `verifier_source_sha256` (C5) | Second party or operator via a second channel | Trust file (T2); any capability's verifier check |
| O6 | Dependency audit on the final frozen tree: `cryptography == 50.0.2` installed, AST import scan exactly `["cryptography"]`, lock audit passes (C6) | Windows lane / operator | `check_activation_inputs` with a lock |
| O7 | Fresh certificate, signed by the pinned key, review within 90 days, `live_activation_allowed` True, produced only after C1–C6 with the current approved record (C7) | Reviewer (signs) + operator (runs verify CLI with trust record) | Producer output (P1d, P2) |
| O8 | Revocation procedure readiness, including demonstrated stale-copy refusal: old verifier tree vs new record refuses (C8) | Operator + second party | Safe revocation (E4c); without the demonstration, revocation claims are unproven |
| O9 | Explicit activation decision: producer-side `request_activation` (`activate_live` + `operator_confirmed True`) AND in-terminal Panel Review→Confirm for activation (C3, §3.5) | User/operator, in MT5 | Any Live mode, even after O1–O8 |
| O10 | Operator Import/Commit for migration state, if migration is to move at all (MT5 only, separate authorization) | Operator, in MT5 | Migration phase change only — NOT a Live precondition, and NOT granted by activation |
| O11 | Real installer run + monitor launch + liveness evidence: installer/build identity, telemetry root, monitor attached read-only, liveness signals observed (§3.7 step 8) | Windows lane / operator | Monitored Live operation (monitoring is not a code gate in the predicate, but unmonitored Live operation is outside this design's startup flow) |
| O12 | Acceptance-policy decision on real Observe (see §7): whether ≥2 server trading days + rollover + accepted setup remain preconditions, are waived by explicit user decision, or are replaced — recorded honestly, with the decision-maker named | User (decision) + reviewer (record) | Any claim that Live operation is "accepted" (as opposed to merely technically enabled) |
| O13 | Design/security review verdict on this document, including rulings on J1–J8 (§8) and re-review of this REDESIGN (R-1–R-9) | Independent design/security reviewer | Item 2 implementation (a FAIL means redesign + re-review) |
| O14 | Windows/MT5 verification of the Item 2 closure (compile 0/0, native matrix, Python mirrors) on the final build | Windows lane | Any claim about the implemented closure (Linux review alone never proves it) |
| O15 | Trust-file provisioning + Confirm-time hash comparison attestation at activation time (REDESIGN R-3): the operator provisions `activation-trust.txt` from the C5 record via the second channel AND, at Panel Review, compares the displayed FULL 64-hex verifier hash character-for-character against the independently obtained C5 record before Confirm; the journal event records the compared hash and the attestation (C3/C5) | Operator, at activation time (comparison against the O5 record) | Any claim that the trust anchor was authenticated (without the comparison, Confirm is anti-automation only, §4.2(f)) |

Note on O12 and steering: the user's steering prioritizes Live + monitor
over strictness, but steering alone does not supply O1–O8 (a human
ceremony cannot be waived by a preference statement), does not supply
O9 (an explicit decision still has to be made in-terminal), and does
not retroactively create Observe evidence. §7 records the actual policy
consequence honestly.

## 7. Acceptance policy under the user steering (recorded honestly)

- The old rollout policy (real Observe ≥ 2 server trading days + 1
  rollover + 1 accepted setup; C1–C8 trust ceremony; final freeze;
  independent final review; release certificate) has NOT occurred, in
  whole or in part, as of this design. No part of this document claims
  otherwise, and no historical certificate is generated or implied.
- What the steering DOES change (policy, recorded as the user's
  decision): diagnostic strictness is no longer the critical path.
  Concretely: the §7 scratch diagnostic repair/rerun is deferred; the
  proposed 30000 ms fixture-only callback bound remains unratified and
  is NOT a precondition for this activation design; no further
  diagnostic-package round is required before Item 2. The callback
  latency question (~25–26 s in synthetic Tester fixtures) remains
  open as a diagnostic item, but it is not a gate on the activation
  interface, because it concerns synthetic fixture timing, not the
  activation predicate.
- What the steering does NOT change (and cannot change by preference
  alone): the trust chain is a technical precondition, not a paperwork
  preference. Without O4 (a pinned key), `evaluate_review` cannot pass;
  without O5 (an approved trust record), `check_activation_inputs`
  cannot pass; without O7 (a passed certificate with live allowed),
  the capability's `certificate_status`/`live_activation_allowed`
  fields cannot honestly be `passed`/`true`. Any attempt to produce a
  capability without those inputs would require fabricating a review,
  a trust record, or a certificate — which this design forbids.
  Steering therefore simplifies the diagnostic queue, not the trust
  queue.
- What remains a genuine open policy decision (O12): real Observe
  evidence is NOT a conjunct of the `EffectiveLive` predicate (no code
  checks it), so Observe is not a technical gate on activation — but
  whether Live operation without it counts as "accepted" is a user +
  reviewer decision that MUST be recorded explicitly (who decided, when,
  on what basis) before anyone describes Live operation as accepted.
  Until that decision is recorded, the honest description is: "Live mode
  has not been accepted as validated; Observe acceptance evidence
  outstanding." This design does not pre-decide O12.
- Freeze consequence (technical, not policy): because the capability
  binds `build_hash`/`reference_hash` and the trust record covers the
  frozen verifier tree, ANY source change after O5/O7 invalidates the
  trust record and the capability binding. A post-freeze change
  therefore requires a fresh C5 record and a fresh C7 certificate (and
  a fresh producer run) — there is no "small change, same activation"
  path. Item 2's own source changes are therefore part of a NEW freeze,
  and O5/O7 must be performed against the Item 2 closure, not against
  the ROUND27/ROUND28 closure.

## 8. Judgment calls the design/security review MUST rule on
(REDESIGN: rulings from the FAIL review are carried here as the
starting position; the RE-REVIEW must confirm or overturn each one
against this revised text — Item 2 implements nothing until that
re-review passes.)

- J1. No native Ed25519 verification (§4.1). Rule: accept the trusted
  local channel (§4.2) for Live, or require a separate native-
  verification item before Live. The FAIL review ruled the channel
  ratifiable ONLY after redesign fixing C-2 and I-1 (R-2, R-3, both
  done in this revision: latch T4/E7, comparison step C3). Item 2
  MUST NOT proceed on a rejected channel, and MUST NOT implement
  native Ed25519.
- J2. Trust-file format and provisioning (§3.2, T2): a new file
  `activation-trust.txt` with a new format `az03-activation-trust-v1`.
  The FAIL review RATIFIED the format in principle and retained T1
  (expected hash never from the capability file) as NON-NEGOTIABLE,
  but did NOT ratify unauthenticated same-directory provisioning
  without a comparison step and format pinning. This revision adds
  both (C3 comparison + attestation, T2 format pinning, O15). Rule
  for re-review: ratify the format + comparison step as the
  authentication, or require a different provisioning channel (e.g.
  Panel-typed hash with no file, as a new amendment). The
  anti-self-trust rule (T1) is not negotiable: whatever the channel,
  the expected verifier hash MUST NOT come from the capability file.
- J3. Process-lifetime activation with no persistence and no auto-
  renewal (§3.3 C4, §3.4 E1–E2). CARRIED RULING (FAIL review):
  RATIFIED unchanged, including the latch flag as process-lifetime
  memory alongside the slot (T4/E7). Note the usability cost of the
  chosen rule: every EA restart requires operator re-activation; the
  re-review should weigh that against the fail-closed benefit
  explicitly.
- J4. Expiry does not force-close positions (§3.4 E3). CARRIED RULING
  (FAIL review): RATIFIED, with the M-2 citation correction (applied
  in E3) and the operator-duty sentence (applied in E3). Silence on
  this point is not ratification.
- J5. Operating-home recovery stays refused fail-closed (§5). This
  design makes NO change and offers NO justification for a change.
  CARRIED RULING (FAIL review): CONFIRMED, no change. Item 2 MUST
  NOT smuggle a recovery change into the activation implementation.
- J6. Validity window (§3.4 E6): CODE-ENFORCED, per the FAIL review's
  ruling (policy-only REJECTED). This revision writes the gate in:
  at install, `expires_server - now_server ≤ 7×86400` (account server
  epoch), refusal `activation_validity_window` (§3.8). Rule for
  re-review: confirm the 7-day length and the code, or require a
  different length WITH explicit justification. Item 2 MUST NOT ship
  a different window unratified.
- J7. New refusal codes (§3.8 table): `activation_mode_mismatch`
  (NARROWED: production loader in Tester only),
  `activation_trust_malformed`, `activation_capability_revoked`,
  `activation_already_active`, `operating_source_unbound`
  (check: `ObservationSourceBound()`),
  `activation_validity_window` (added by the FAIL review, J6).
  `activation_not_confirmed` is a HEALTH REASON ONLY, not a refusal
  code. Rule for re-review: ratify each code and its raising site,
  or name replacements. Item 2 MUST NOT invent further codes
  without returning to review.
- J8. Staged-capability lifetime (§3.3 C3): PINNED at 60 s, server
  epoch [EXISTING: Panel.mqh:75, 92–94; Controller.mqh:545–547],
  written into C3 by this revision (not "reuse the existing
  mechanism"). Rule for re-review: confirm 60 s, or specify a
  different staging rule (e.g. Confirm must occur in the same Drive
  cycle). An unpinned lifetime MUST NOT ship.

## 9. Not verified / not claimed (explicit)

None of the following has occurred, and none is claimed, implied, or
pre-approved by this design:

- Real Observe ≥ 2 full server trading days, plus 1 rollover, plus 1
  accepted setup — NOT done, NOT claimed.
- C1–C8 trust ceremony (reviewer, key, pin, trust record, dependency
  audit, certificate, revocation demonstration) — NOT done, NOT claimed.
  The production trust pin is EMPTY.
- Final freeze, independent final review, release certificate — NOT
  done, NOT claimed. This document is a design, not a review and not a
  certificate.
- Real installer run, real monitor run, real monitor liveness evidence
  — NOT done, NOT claimed. The monitor flow in §3.7 is a design for a
  future run.
- Real Telegram send — NOT done, NOT claimed, NOT authorized by this
  design (separate permission required).
- Native compile or native runtime proof for this design — NOT done,
  NOT claimable from Linux. This Linux machine has no MT5, MetaEditor,
  PowerShell, Wine, runner, or private state; native suites can never
  run here. Any Item 2 implementation requires Windows/MT5 verification
  (O14) before any claim about the implemented closure.
- Live enablement — NOT done. Live stays DISABLED. This design enables
  nothing, attaches nothing, and places no order.
- Migration commit (`committed_native`), EA attach, operator
  Import/Commit — NOT done, NOT claimed, NOT granted by activation.
- §7 scratch diagnostic repair/rerun and callback-bound ratification —
  DEFERRED per user steering, NOT done, NOT claimed. The ~25–26 s
  synthetic-fixture callback latency remains an open diagnostic item.
- Old gates are NOT reported complete, waived by implication, or
  backfilled with generated evidence. Where steering simplifies policy
  (§7), the simplification and its limits are recorded in words, not
  converted into a passing record.

## 10. What Item 2 must do (checklist for the implementer, not implementation)

1. Implement §3 exactly: producer output discipline is operator-side
   (no producer code change is required by this design unless the
   re-review requires one; the producer id/uniqueness rule (P3) and
   atomic publication (P3/T2) are operator-procedure requirements
   the re-review must confirm as implementable in the operator run);
   EA-side, implement the production loader (C1, operator-Review
   trigger only), validation (C2, existing reader untouched in
   order/codes, plus id-form, 7-day window, and bound-source checks),
   staging + Panel Confirm (C3, 60 s lifetime, full-hash comparison
   step + attestation), separate process-lifetime slot + latch flag
   (C4), journal/telemetry (C5, full verifier hash + attestation),
   file consumption (C6), Panel wiring (C7: `activation` /
   `activation_revoke` actions, `activation_id` carrier + Controller
   staged slot, preview builder, `Apply` branches), observation-
   source binding (C8: `ConfigureRuntime` instantiation, marker via
   `AZReadClockProcessMarker`, Drive re-attempt while unbound),
   trust provisioning + once-per-Drive re-read + latch (T1–T4),
   expiry/revocation/latch (E1–E7), the mode-disjoint
   `EffectiveLive` predicate (§3.5, pure-state account conjuncts,
   operating telemetry mapping), and the single `ClockAuthorized`
   helper applied at all four call sites (§3.6, corrected selector).
2. Do NOT touch: Tester predicate behaviour, Tester install path,
   `AZActivationValidateCapability` check order/codes, economics/
   SL/TP/BE code, risk sizing, daily/total-loss protections, operating-
   home recovery, latch semantics, the 768/stored-head/48 h budget,
   migration phase logic, or Telegram code. Any deviation returns to
   design review.
3. Tests (Item 2's obligation, to be specified by Item 2 + reviewer):
   Tester suites MUST keep passing in Tester mode (controller 344 /
   total 3726 baseline, plus any new cases Item 2 justifies); new native
   cases MUST cover at least: production-mode refusal of the Tester
   install path; production install refusal on every §3.8 code that
   Item 2 implements (including `activation_validity_window` for an
   8-day window and `activation_capability_malformed` for a
   separator-bearing `id`); staged-without-Confirm grants nothing;
   staged capability past the 60 s window refuses and drops staging;
   Confirm revalidation failure drops BOTH staging halves; expiry flip
   to Observe with no new entries; key and capability revocation flip
   at the next Drive AND latch (revoke → restore-old-file → still
   Observe; hash-change → restore → still Observe; absent/malformed
   → restore → still Observe; only-fresh-install-re-enables);
   explicit Revoke clears immediately without setting the latch and
   is reachable without a staged capability pending; operating clock
   authorizes without the legacy check and legacy failure does not
   veto it; operating failure is not rescued by a legacy clock;
   v1-snapshot-with-checkpoint refuses with
   `operating_service_source` (§3.6 R7a); restart case fails on
   `m_operating_present` until Timer adoption (§3.6 R7b);
   pure-legacy and pure-operating cases (§3.6 R7c–d); Panel wiring
   (mismatched `activation_id` refuses and drops both halves;
   Cancel drops both halves); staging file (`stg.tmp`) ignored by
   the loader; trust-file ordering refusal, duplicate-id set
   semantics, and CRLF acceptance; restart clears activation and
   latch. Python mirrors MUST be updated/added for the new
   native checks where a mirror exists, and the mirror set MUST NOT be
   presented as native proof.
4. Return to review with: the implemented closure, the exact file/line
   changes, the Tester-suite results on Windows/MT5 (O14), and a
   disposition of J1–J8. Implementation over an unreviewed or
   FAIL-reviewed design is forbidden by this document's own terms —
   and this REDESIGN itself implements nothing until its re-review
   passes.
