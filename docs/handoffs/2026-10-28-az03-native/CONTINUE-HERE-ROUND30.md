# CONTINUE HERE — ROUND30 (Windows lane first)

**Read this first. This handoff is for the Windows lane. The Linux
ROUND29 closure is code-review only: no native suite has run on
it anywhere, and nothing in it is native compile/runtime proof,
release certification, Observe evidence, C1–C8, freeze/review/
certificate, a real installer/monitor run, or a real Telegram
send. Status stays `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.
Live stays DISABLED. Trust pin stays EMPTY.**

- Linux tree: `~/workspace/az03/f6c64e1/` (base remote head
  `f6c64e1`, branch `feature/az03-native-mql5`, repo
  `nad1011/indicators`). No push was made for ROUND29 and none
  is pre-authorized by this handoff: the push decision belongs
  to the coordinator after this review, and any future push
  manifest must be built from the Task D inventory
  (`round29-taskd-review.md` §6: 8 changed files + 9 docs + 3
  code/test files vs the pre-ROUND29 baseline, cache noise
  excluded), with the push-time remote diff against base
  `f6c64e1` still owed.
- ROUND29 Task D verdict: **ACCEPT WITH LIMITATIONS**
  (`round29-taskd-review.md`, `round29-return-status.json`).
  Registry prediction: **controller 401 / total 3783**
  (controller = 343 literals + 1 harness + 57 loop-derived;
  production function exactly 57 straight-line asserts; dormant
  unchanged at 40). Naive sum 3784 is WRONG: the extra 1 is
  smoke-red's expected RED, inside the 3783, not an extra case.
  Linux Python: targeted 134 passed; full 1291 passed / 147
  failed / 183 errors / 35 skipped — NOT a pass, all non-passing
  environmental/pre-existing, zero genuine failures attributable
  to ROUND29 code, delta vs Item 3 = 0. Scoped Ruff clean.
- What ROUND29 delivered (all in
  `docs/handoffs/2026-10-28-az03-native/continuation/`):
  Item 1 activation design (FAIL → redesign → re-review ACCEPT
  WITH LIMITATIONS); Item 2 production activation implementation
  (loader + Panel flow, latch + RUL-L1, mode-disjoint
  EffectiveLive, corrected clock selector, trust parser,
  id/window/consume rules, 57 native asserts) with
  implementation review ACCEPT WITH LIMITATIONS; Item 3
  monitor/startup flow (Python mirror + 28-item Windows
  checklist + policy reconciliation) including the I-1 mirror
  fix (per-field specific Confirm codes, verified by Task D).
  Task D review, return status, and final-tree hash note are
  alongside them.

## 0. Order of work — do in this order, STOP at the first failure

Do NOT proceed to later items on a failed earlier one. Do NOT
reuse this closure's native proof for changed source: if any
item below changes source, the matrix and proof revalidation
must be re-run on the changed closure, and the registry
reconciled again. Never lower the registry to fit an
observation; report the discrepancy and stop.

## 1. Recompile ALL THREE products 0 errors / 0 warnings FIRST

EA, network service, common harness, same MetaEditor version
discipline as ROUND28. Pay particular attention to: the new
includes in `Controller.mqh` (`Activation.mqh`,
`Services/ClockProducer.mqh`), the `AZProductionLiveInputs`
struct, the Panel request-field additions (`activation_id`,
`activation_preview`), and `AZProductionActivationCases`.
PASS: 0/0 on all three. RETURN: MetaEditor version +
compile-log hashes for all three, as in ROUND28. STOP at any
defect — no later item runs on a defective closure.

## 2. Affected suites first

Controller suite and clock_integration suite, plus
Panel-adjacent controller cases. PASS: controller **401**
observed with 0 unexpected failures; clock_integration **97/0**.
RETURN: per-suite observed counts + named failures (must be
none unexpected). The 57 production asserts must pass by name,
including the trust-parser, id-form, window, selector, Panel,
latch, and RUL-L1 seam cases the harness can reach.

## 3. Full serial native matrix + current-source proof revalidation + full Windows Python on the resulting closure

PASS: full matrix green with 0 unexpected failures against
registry **3783**; proof revalidation accepted with 0 rejected
(including both affected reruns); full Windows Python exit 0.
RETURN: matrix totals, proof counts, Python
passed/skipped/failed + duration. The L2 watch (item 6) applies
throughout.

## 4. Registry reconciliation (I-4)

PASS: observed controller count is 401 (predicted: 344 ROUND28
+ 57 Item 2 asserts; Task D decomposition: 343 literals + 1
harness + 57 loop-derived), observed registry total is 3783,
clock_integration is 97; smoke-red's expected RED is inside
the 3783, not an extra case. RETURN: observed-vs-predicted
table for all 22 suites. A mismatch is a STOP: never lower the
registry to fit an observation; report the discrepancy.

## 5. Explicit Tester-mode-unchanged confirmation (D1 ruling)

PASS, all of: Tester suites pass in their own mode; the Tester
predicate conjuncts behave as before — every old conjunct
preserved verbatim (`AZ03-Test/` root, Tester `m_activation`
slot, non-empty id/evidence_id, binding, config id/version,
build, reference, generation, expiry, requested Live,
confirmed, runtime ready, not waiting, connected, not
poisoned) with ONLY the R-1 clock element changed
(legacy-only call replaced by `ClockAuthorized`);
`InstallActivationEvidence` still refuses outside Tester with
`release_producer_unavailable` and writes `m_activation` only;
production slot/trust/latch/staged state is ignored in Tester
evaluations; `ReviewProductionActivation` refuses in Tester
with `activation_mode_mismatch` (native seam assert
`production_controller_review_refuses_in_tester` covers the
last point); no Tester home carries an unexplained
`clock-process.bin` marker engaging the Drive binding
re-attempt (D6), or its effect is explained. RETURN: Tester
suite results + a written conjunct-by-conjunct confirmation
(or the D1 decision overturned by the reviewer, with the
one-line branch change that overturn requires — see Item 2
report §5 D1).

## 6. L2 watch — extra operating-clock evaluations

While items 2–3 run, watch the operating clock cases for any
freshness side effect from the extra `ClockAuthorized`
evaluations per Drive (EffectiveLive/RefreshReadiness now call
the operating clock where RefreshReadiness previously called
only legacy). PASS: operating clock cases green with no
freshness regression vs ROUND28. RETURN: operating clock case
results + any freshness anomaly, or "none observed".

## 7–19. Terminal production-path steps (O1–O8-gated)

Items 7–19 REQUIRE a valid capability and therefore O1–O8
(pinned key, C5 trust record, C7 certificate); until O1–O8
exist they are OPEN by construction, not failed and not
assumed. Each item states its pass criterion and what to
return (full text in `round29-item3-monitor-policy-report.md`
§3 — follow that text, not a summary here):

7. **Provision trust + capability by the §3.7 sequence.**
   Serialized `stg.tmp` + rename for BOTH files, never a direct
   write into a final basename; producer run receipt recorded
   out-of-bundle (P5). RETURN: publication order + receipt
   reference.
8. **Panel ReviewActivation → full-hash compare → Confirm →
   journal → consume.** Preview shows the FULL 64-hex verifier
   hash; the operator compares it character-for-character
   against the independently obtained C5 record BEFORE Confirm
   (O15); Confirm journals the compared full hash +
   `trust_comparison_attested=true`; the file is renamed to
   `consumed-<id>`. RETURN: journal event text (hash +
   attestation) + pre/post release reasons.
9. **Key-revocation latch + restore + fresh install (RUL-L1
   clearing path).** Revoke → Observe with
   `activation_review_key_revoked`, slot cleared → restore old
   trust → still Observe (latched) → fresh P3 + C1–C3 install →
   Live returns. RETURN: per-step mode + release reason +
   journal/latch evidence.
10. **Trust absent/malformed mid-session → latch.** Latch with
    `activation_trust_missing` / `activation_trust_malformed`;
    restore → still Observe.
11. **Single failed re-read → latch.** Latched reason
    distinguishes the read failure from a revocation code;
    outcome identical (still Observe).
12. **Explicit Panel Revoke.** Immediate Observe in the same
    Drive, no latch set, re-install works; Revoke with none
    active is a journaled no-op success; Revoke never clears a
    latched flag.
13. **Expiry → Observe, positions NOT force-closed.** Flip at
    `server_epoch >= expires_server` with
    `activation_capability_expired`, no latch, slot retained
    (so `activation_already_active` forces explicit Revoke
    before re-install); no force-close, no cancellation of sent
    SL/TP/BE, no journal/ledger deletion.
14. **Second install while active refuses until Revoke**
    (`activation_already_active`); Live unaffected.
15. **Staged-but-unconfirmed grants nothing** (release reason
    `activation_not_confirmed`, health reason only, Observe
    throughout staging).
16. **Confirm after 60 s refuses and drops staging**
    (`control_unconfirmed_or_expired`; both halves dropped; a
    second Confirm without fresh Review still refuses).
17. **(I-3a) Apply revalidation failure.** Change
    binding/config/build/generation, or revoke the capability,
    between Review and Confirm → Confirm refuses with the
    SPECIFIC code (`activation_binding_mismatch` /
    `activation_config_mismatch` / `activation_build_mismatch` /
    `activation_generation_mismatch` /
    `activation_capability_revoked` — mirror-fixed per Item 3,
    but the native code is what must show it here) and drops
    both halves.
18. **(I-3b) C6 consume-failure path.** Block the consume rename
    → warning event journaled, in-memory slot remains
    authority, NO refusal code, Live unaffected.
19. **(I-3c) Unbound-install refusal.** Review with no
    observation source bound → refuses with
    `operating_source_unbound` → succeeds after Drive binding
    (ConfigureRuntime instantiation + marker via
    `AZReadClockProcessMarker` + Drive re-attempt while unbound).

## 20. L1 proof-limit acknowledgment (record, not a run)

Record in the Windows return, verbatim in substance: the
harness proves ONLY the pure seam (predicate, flip
classification, trust parser, selector, Panel) plus the
Tester-mode refusal of the production loader; it cannot
execute `MQL_TESTER == 0` production Review, production
`EffectiveLive`, the Apply activation branch, the preview
builder output, the C6 rename, or the Drive latch. NO
production-path proof claim may be made until items 7–19 are
performed AND recorded; a step that cannot be performed stays
OPEN, not assumed. RETURN: the acknowledgment + the per-item
OPEN/DONE table for items 7–19.

## 21–25. Deployment checklist (concrete, in order)

21. **Bound configuration/economics/clock.** Terminal on the
    bound account; confirmed configuration matches the frozen
    build (build/reference); economics unchanged (risk 1000
    USD/trade, TP 2.25R, structural SL, sweep/rejection BE,
    regional locks); clock status ready under the §3.6 selector
    (operating iff frame OR checkpoint, else legacy; no
    OR-fallback). Any mismatch refuses startup (Item 3 report
    §2.2 codes). RETURN: binding/config/build match statement
    + clock branch + clock status + guard values confirmed
    unchanged (600/300/3000, 2000 ms).
22. **One execution owner.** Single execution owner held with
    the current generation; no second owner, no stale
    generation. RETURN: held boolean + generation sameness
    (counts/booleans only in shared returns).
23. **Migration state.** Migration phase settled
    (`imported_observe` or `committed_native`, or no
    checkpoint) with no in-flight commit. RETURN: phase + the
    explicit statement that activation does NOT grant operator
    Import/Commit and does NOT change the migration phase
    (O10, separate authorization, MT5 only).
24. **Installer/build identity.** Installer and build identity
    verified against the frozen closure (reference manifest +
    build/reference hashes match the closure items 1–4 ran on).
    A mismatch refuses startup. RETURN: match statement +
    manifest/build references (hashes stay in the operator
    record).
25. **N-3 serialization + P3 id-uniqueness (operator
    discipline).** One writer at a time owns the owner home;
    every publication via `stg.tmp` + rename; producer
    `id`/`evidence_id` unique per run (P5 receipt checked for
    reuse). RETURN: procedure confirmation + P5 receipt
    reference. Note: concurrent publication remains a live
    AVAILABILITY hole, not an authorization hole (a swapped
    file fails format/field checks and refuses) — accepted as a
    caveat, not fixed by code here.

## 26–28. Monitor checklist (concrete, in order)

26. **Actual launch + Observe-mode liveness (executable
    WITHOUT a capability).** Launch the read-only monitor
    (monitor-only launcher) attached to the telemetry root;
    observe liveness: effective mode, release reason, and clock
    status updating per Drive. PASS: monitor runs, values
    update, and the monitor never activates, confirms, revokes,
    writes to the owner home, or places orders. RETURN:
    launcher command + telemetry root + observed updating
    values (mode/reason/clock branch) + the never-does
    confirmation.
27. **Activation-state liveness (O1–O8-gated).** Once items
    7–19 run, observe the monitor tracking installed → latched
    → expired transitions with the specific codes, and the
    staged state showing `activation_not_confirmed`. During
    this item, confirm the release reason matches the Panel
    state (M-2 carried: until fixed, the monitor can show a
    staged state the Panel no longer shows after a ReviewFile
    supersede). RETURN: transition log (states + codes +
    counts/timings only).
28. **Pre-expiry alert verified (O1–O8-gated).** Record the
    chosen `warn_before_seconds` threshold FIRST (operator
    choice, not a guard), then, on a short-expiry test
    activation, observe the alert firing inside the threshold
    and the expiry flip to Observe at expiry with positions
    unmanaged except by broker-side protection (J4). RETURN:
    chosen threshold + alert evidence + flip evidence +
    operator response (re-issue or accept Observe + manual
    management). Until O1–O8 exist, this item is OPEN and the
    alert is mirror-only.

## Explicitly NOT in the Windows lane for this closure

- **§7 scratch diagnostic repair/rerun is DEFERRED, not in
  this lane**, unless the design owner re-prioritizes it. The
  §7 package's E-1 compile defect
  (`Execution.mqh:547` error 219) and its missing measurements
  are not to be repaired or rerun as part of this closure's
  verification. The ~25–26 s synthetic-fixture callback latency
  remains an open diagnostic item, and the unratified 30000 ms
  fixture-only bound remains unratified; no production bound
  is set by any decision in this handoff.
- **No Live enablement, no EA attach for Live, no orders, no
  migration commit, no real Telegram send** as part of this
  handoff. Those each need their own separate user go-ahead.
- **No trust ceremony material is to be invented on the
  Windows side to satisfy items 7–19.** If O1–O8 do not exist,
  items 7–19 stay OPEN; fabrication is forbidden.

## What remains user-only (do not decide on the Windows lane)

- O9 explicit activation decision; O1–O8 ceremony material
  incl. the pin (EMPTY); O15 full-hash comparison at
  activation time; O10 operator Import/Commit (separate
  authorization); the Live decision itself; O12
  acceptance-policy decision (whether ≥ 2 server trading days
  + rollover + accepted setup remain preconditions, are waived,
  or are replaced — until decided: "Live mode has not been
  accepted as validated; Observe acceptance evidence
  outstanding"); O14 Windows/MT5 verification (this handoff);
  real Telegram send (separate permission); the ROUND29 push
  decision (not pre-authorized).
- Carried design items for the design owner (not settled by
  code change alone): operating-home lineage/policy-2, legacy
  acquisition, latch Q1–Q3/L6–L7, 768/stored-head/48h budget,
  operating-home recovery (refused fail-closed, never
  loosened), M-1/M-2/M-3/M-4 (M-4: change "400" to "401" in the
  derivation comment at
  `tests/test_az03_native_activation.py` ~line 349 with any
  future touch to that file; comment-only, asserted values
  already correct).

## Return format

Return once, completely: compile 0/0 evidence (item 1),
affected-suite counts (item 2), full matrix + proof + Python
(item 3), registry reconciliation table (item 4), D1
confirmation (item 5), L2 watch result (item 6), per-item
OPEN/DONE table for items 7–19 with the L1 acknowledgment
(item 20), deployment confirmations (items 21–25), monitor
evidence (items 26–28), and any failure with its item number
and evidence — never a summary claim without the per-item
evidence behind it. The next Linux round (if any) starts from
the Windows return, not from this handoff's predictions.
