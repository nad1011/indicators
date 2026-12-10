# ROUND18 Item 3 — carried items (report)

**Role:** Item 3 IMPLEMENTER (single worker, no subagents).
**Tree:** `~/workspace/az03/5e67416/` only (base `5e67416250fd8e42281a8410da4912f6b2930775`).
Never touched any older tree.
**Status:** IMPLEMENTED IN SOURCE, NOT RUN NATIVELY. All native cases are NOT RUN here and
native compilation is UNPROVEN on this machine (no MT5/MetaEditor/PowerShell/Wine/runner/
private state). Python mirrors were run; they are not Windows/MT5 proof and never imply
release certification. No push, no Live, no production EA attach or AlgoTrading change, no
migration commit (Observe-only), no real Telegram send, no real trade/SLTP, no trust-key
action. No guard was loosened and no test was weakened (see "Guard check" below).
Item 2 is closed and was not redone, except the two wording corrections its review
required (F1/F3, logged exactly below); no Item 2 wiring was restructured.

## Summary

Five of the seven sub-items are resolved in code; two are returned explicitly OPEN with
their owner, analysis, and the exact decision needed — nothing was silently dropped:

| Sub-item | Verdict |
|---|---|
| (a) Section C M1 replayed/frame coverage equality | RESOLVED in code (candidate-segment comparison) |
| (b) Recovery-branch candidate tests | RESOLVED in code (real store/transition/pair chain + negative) |
| (c) Wrapped-head 768 / 48-hour decision with real binding margin | OPEN with the design owner (analysis + proposed numbers below) |
| (d) Services long-root fixture compatibility | RESOLVED in code (option (a): segment-parse fix + short-root migration) |
| (e) Bounded writer / service startup decision | DECIDED and documented (single-shot retained at service startup, with safety case; staged startup is a future service-owner change, not claimed as done) |
| (f) Item 2 findings F1/F3 wording | RESOLVED (report + code comments corrected; no call site deleted or added) |
| (g) Item 2 finding F2 failed-publication seam | RESOLVED in code (attempted-publish latch implemented, with stated semantic change) |

The single most important design judgment in this item is in (a), and it must not be
flattened in any handoff: the comparison is **candidate-segment**, not whole-stream.
A recovery candidate's retained stream legitimately still holds frozen operating rows
from before the transition, so whole-stream equality against the frame's empty coverage
would falsely refuse genuine recovery candidates. The segment comparison closes the M1
gap exactly where it lives — rows created under the candidate lineage — while leaving
recovery intact. Section (a) below proves both halves (stepped sole-lineage refuses;
recovery with operating rows passes).

## (a) SECTION C M1 — replayed/frame coverage equality: RESOLVED

### Why segment, not whole-stream

`AZValidateClockCandidate` previously required the replayed coverage to be merely
*buildable* and then discarded it. In the single-lineage initial case, steps under the
D2 lineage id (`lineage-<generation>-<policy_digest>`) fold as ACTIVE (they never carry
the `candidate-` prefix that the cursor's kind gate refuses), so a stepped stream passed
while the frame claimed empty coverage. The naive fix — require whole verified coverage
to equal the frame coverage — is wrong for recovery: after a transition, the cursor's
view still holds the operating rows (the transition freezes coverage but does not clear
the view), while a candidate frame claims empty coverage by definition
(`ValidateCandidate` requires zero rows/refs/digests). Whole-stream equality would turn
every recovery candidate with retained operating coverage into a refusal. That is a
functional regression disguised as strictness, so it was not implemented.

### What was implemented (native)

- `OperatingClock.mqh`: the replay cursor now carries the lineage id of every view row
  (`m_view_lineages[]`, parallel to rows/proofs/digests, maintained through step folds,
  coalesce kept-rows, and `ResetVerified`), plus
  `VerifiedCoverageForLineage(lineage_id, historical_digest, generation, coverage, error)`,
  which builds a coverage from the same verified view rows/proofs/digests — never from
  caller bytes — restricted to one lineage, with that lineage's historical digest and
  policy generation, so its digest is computed by the same encoder as a producer's.
- `ClockProvisioning.mqh` `AZValidateClockCandidate`, after READY and verified-head
  equality, now:
  1. refuses unconditionally when the replayed coverage is empty but carries proof
     references or chain digests (`operating_candidate_coverage`) — the replay side of
     the empty-with-refs rule (the frame side was already refused by `ValidateCandidate`
     / `AZProvisioningCandidateResultValid`);
  2. builds the candidate-segment coverage for the candidate lineage descriptor and
     requires `AZClockCoverageEqual(segment, result.frame.coverage)` — digest, sequence,
     rows, proof references, and chain digests — else `operating_candidate_coverage`.
  A stepped stream under the candidate lineage lands in the segment and refuses, even
  though the frame claims empty coverage. Verified coverage is never installed by this
  function (unchanged: it commits nothing); the comparison only gates validation.
  Fail-closed in every direction: a mismatch, a missing coverage (cursor without
  verified state refuses), or an unverifiable replay refuses; no path mints authority
  on a coverage gap.

### Python mirror

`clock_adoption.py` `validate_candidate_proof`: after READY, the replayed coverage
(`cursor.ready_coverage()`) is compared — an explicit `"coverage"` claim on the
candidate must equal it field by field (digest, sequence, rows, proof references,
chain digests, historical digest, policy generation); with no coverage claim, the
replayed coverage must be empty (a candidate frame claims zero rows by definition);
empty-with-refs refuses unconditionally. `confirm_policy`'s store path inherits this
automatically, since it calls `validate_candidate_proof` when a store is supplied.

### Tests

- Native (NOT RUN): `round18_item3_stepped_candidate_coverage_refused`
  (`ClockIntegrationCases.mqh`) — a real stepped producer stream (pair + polls via
  `AZCIFrame`) whose frame claims encoder-built empty coverage but whose proof head is
  the stepped head; validation must refuse with `operating_candidate_coverage`.
  The claimed empty coverage is built with the real coverage encoder; it is the claim
  under test, while the stream is real.
- Python (RUN): claimed-empty/replayed-empty passes (the check is a comparison, not a
  blanket refusal); claimed-nonempty/replayed-empty refuses (isolates the equality code
  in the reverse direction, since the Python kind gate passes on a pair-only stream);
  claimed-empty-with-proof-refs refuses; stepped-stream-without-claim refuses (in the
  Python mirror the kind gate fires first for steps under the candidate lineage — stated
  here, not hidden; the native stepped test is what isolates the equality code, because
  native D2 steps fold as active).

## (b) RECOVERY CANDIDATE TESTS: RESOLVED

The ROUND16 review forbade claiming the recovery candidate path without a genuine test.
That test now exists, and it drives the real recovery path — real store, real replay,
not a hand-built summary:

- Native positive (NOT RUN): `round18_item3_recovery_candidate_validate_pass`
  (`ClockIntegrationCases.mqh`) — an operating producer stream (pair + step, one
  coverage row) under the confirmed generation-1 policy, then a real transition record
  (generation 1 → 2, real operating head digest/sequence, real candidate-policy digest)
  committed through the writer, then a real candidate pair (no polls) under the
  unconfirmed generation-2 policy on the SAME store, validated with BOTH lineages
  present. It asserts validation passes, the candidate coverage is empty, the derived
  UTC matches the candidate lease, AND the whole verified coverage still holds the one
  operating row — the exact fact that makes segment (not whole-stream) comparison
  necessary. This is the recovery-branch *shape* (candidate gate with operating lineages
  present, as the review framed the gap); it is not a full Controller `clock_recovery`
  Confirm, and it is not labelled as one.
- Native negative (NOT RUN): `round18_item3_recovery_candidate_without_transition_refused`
  — the same operating stream and candidate pair with NO transition record; the
  candidate records replay as unknown-lineage and refuse with `operating_replay_lineage`.
  This proves the transition is load-bearing and the positive case is not passing
  vacuously.
- Python mirror (RUN): `test_item3_recovery_candidate_proof_preserves_operating_coverage`
  — a stepped operating producer (retained operating view) plus a separate pair-only
  candidate stream whose proof replays to READY; Confirm with the candidate store passes
  and the resulting checkpoint coverage is the preserved operating coverage, never the
  candidate's empty coverage. Labelled honestly as a mirror test, not a native recovery
  Confirm.
- The synthetic caller-retained successor fixture from Section C
  (`test_sectionC_synthetic_successor_is_not_journal_recovery`) was NOT touched and
  remains labelled as what it is — a caller-retained successor dict, NOT genuine
  journal-authorized recovery. Nothing in this item re-labels it as genuine.

## (c) WRAPPED-HEAD 768 / 48-HOUR DECISION: OPEN with the design owner

### Margin analysis (recomputed from the actual encoders, not assumed)

Wrapped-head size, from the encoder structure:

- Wrapped = wrapper-format text + int + payload-hex text + digest text + `COMMITTED`
  text = 28 + 4 + (4 + 2 × raw) + 68 + 13.
- Raw head payload = binding bytes + fixed fields (sequences, digests, batch name,
  counts, manifest) = binding bytes + 311. Fixture binding
  (`server="round14-fixture"`, `login="1"`, `symbol="NAS100"`, `magic="1"`) encodes to
  39 bytes (16 length-prefix bytes + 23 characters), so raw = 350 and wrapped = 817.
- Therefore **wrapped = 739 + 2 × binding_bytes**, where binding_bytes = 16 + total
  binding characters (ASCII; UTF-8 bytes in general). Verified by direct encoder calls
  in the new Python test: fixture wrapped is exactly 817, and the formula reproduces it.

What determines the worst-case stored-head size:

- Every field except the binding is fixed-size: sequences/counts are longs, digests and
  the batch name are fixed 64/71 characters, the wrapper format is fixed. The binding
  is the ONLY variable-length field.
- **Production binding is unbounded in code.** `AZBindingValid` (`Ownership.mqh`)
  requires only a non-empty server, a non-empty symbol, and decimal login/magic — no
  length bound anywhere on any binding field. Broker server names, logins, symbols with
  suffixes, and magic values therefore have no code-level maximum, so no finite
  stored-head bound can be *derived* from the code today; any bound is a *chosen cap*
  that must be enforced (or a deployment measurement that must be re-checked when the
  binding changes). The fixture binding (23 characters) is a lower bound for production,
  never a production measurement, and 817 must never be adopted as a bound: it is
  fixture-specific by construction.

What follows from the proposed (not adopted) allowance:

- A 1024-byte stored-head allowance admits binding_bytes ≤ 142, i.e. **at most 126
  total binding characters** (boundary-tested: 126 fits, 127 does not) — 103 characters
  of margin above the 23-character fixture binding.
- Re-derived 48-hour total under a 1024 allowance:
  172800 × (4096 + 1024) + 134217728 = **1,018,953,728** bytes, under the 1 GiB cap
  (1,073,741,824) with **54,788,096** bytes remaining. The reserve-use estimate
  (12,696,834, from Section A) sits inside that remainder.
- For the record: the wrapped-reading total under the old figure is 983,184,128 with
  90,557,696 remaining, so the 768 failure is *not* a 1 GiB overflow — it is that 768
  was never a bound for wrapped heads (817 > 768). The plan's 768 figure is retained
  in this report only as the arithmetic consequence it always was, never as a bound.

### Decision returned OPEN — owner: design owner

**Exact decision needed, one of:** (1) approve a binding-length cap (proposed: 126
total binding characters) enforced at binding validation or proof-head encoding, with
the 1024 allowance and the 1,018,953,728 re-derived 48-hour total above; or
(2) approve a deployment-measured production binding bound (measured binding + margin,
with the re-measurement trigger when the binding changes) and its corresponding
allowance/total; or (3) choose a head-format change instead. Until one is approved in
writing, **no bound constant was changed, no limit was touched, and 768 is not
presented as a stored-head bound anywhere in this item's new code or tests** — the new
Python test records the arithmetic (fixture 817, formula, 126/127 boundary,
re-derived total) without adopting the allowance. The 1 GiB, record (1048576), and
batch (4096) limits were NOT changed to hide this issue, and no retained evidence was
deleted or pruned.

## (d) SERVICES LONG-ROOT FIXTURE COMPATIBILITY: RESOLVED (option (a))

The long root (259) still refuses under the 258 bound — that refusal was never loosened
and is still covered, machine-relatively, by the integration suite
(`timer_original_home_bound_consistent`, `timer_short_root_overlimit_still_refused`).
What changed is the services fixture, via the P1P3 review's option (a), whose
precondition is now satisfied:

- **Precondition fixed first:** `Loop.Configure` and `Credentials.Load` reconstructed
  the storage root from a home by fixed offsets (`"AZ03-Test/"+StringSubstr(home,10,32)+"/"`),
  which assumed the 43-character root and broke under the short root. Both now use a
  new shared helper, `AZStorageRootFromHome` (`Ownership.mqh`): a home is root +
  64-hex binding hash + `/`, so the root is everything before the final 65 characters
  and the hash segment must be 64 hex characters; a malformed home refuses. The
  reconstructed root is fed back through `AZStorageDirectory`, which still enforces
  the namespace itself (Tester: long or short fixture root; production: exactly
  `AZ03-Native/`), so segment parsing can never smuggle a home across namespaces.
  A whole-tree grep confirms these were the only two fixed-offset sites. The stale
  OPEN LIMIT comment in `Ownership.mqh` is updated to record the resolution.
- **Fixture migrated:** `CAZServiceProducer.Configure` (`ServiceDeliveryCases.mqh`)
  now uses the 40-character short root `"AZ03-T/<32hex>/"` instead of the 43-character
  root. The owner directory goes from 108 to 105 relative characters, so the artifact
  destination on a 58-unit Common path goes from 259 (must refuse) to 256 (fits, 2
  units of margin). The complete 32-hex nonce, the distinct `AZ03-T/` prefix, and
  binding-hash isolation are unchanged; `CAZOwnership.Acquire`'s key derivation uses
  the actual root length, not a fixed offset, so it is unaffected.
- **What the services suite tests is not weakened:** delivery, outbox, credentials,
  and Loop Step/pair/proof behaviour are unchanged — only the fixture namespace
  shortens. The existing Loop cases now exercise the segment-parse fix directly
  (Loop.Configure and Credentials.Load run on short-root homes on every services run),
  and the positive Loop case fits only while the machine's Common path is at most 60
  units (reporting machine: 58), exactly as for the Timer block; beyond that it refuses
  fail-closed like any overlimit home.
- Native (NOT RUN, `ServiceRuntimeCases.mqh`, +3): short-root home fits
  (105, resolved + 86 ≤ 258, store Configures); segment parsing recovers BOTH roots
  and refuses a malformed home; long-root bound-consistency (long store Configure
  accepts exactly when its destination fits, i.e. refuses at 259 on the reporting
  machine). Python (RUN): short-root 105 → 256-unit destination passes the preflight
  while long-root 108 → 259 refuses, on the reporting-machine Common path.

## (e) BOUNDED WRITER / SERVICE STARTUP DECISION: DECIDED and documented

### The exact startup sequence that now runs (reconciled with Item 2(b))

Service program `AZ03Network.mq5`: `Loop.Configure(...)` once at startup (NULL source
selects the native SymbolInfoTick provider), then `Step` every second (`Sleep(1000)`)
with the current time. Inside `Step`:

1. Config block (every 300 s, or 60 s after a config/credential/policy failure — file
   I/O only): `ReloadConfig`, credential reload (Telegram only),
   `ReloadOperatingPolicy` when `clock-policy.bin` exists, and the Item 2(a) candidate
   acquisition attempt when a request file is present and not yet acquired.
2. Clock action (when due/collecting/cycled): `OperatingProducerStep` → if the producer
   is not configured, `ConfigureProducer`, in this order:
   a. policy/map loaded check;
   b. journal verify-or-repair (Item 2(c)) when `journal.bin` exists, else the
      descriptor-only flag stays false (journal-absent RETAINED-OPEN, Windows lane);
   c. challenge read + binding check;
   d. proof store `Configure`, proof writer `Configure`;
   e. single lineage built from the operating policy;
   f. writer `Begin(lineages)` — the single-shot convenience;
   g. producer `Configure` (fresh service instance, challenge frozen from
      `clock-challenge.bin`);
   h. **Item 2(b) restore block, before any pair and before `m_producer_configured=true`:**
      when the writer has a head, a fresh replay cursor is driven to READY over the
      retained head (guard 1,000,000) and `RestoreViewFromCursor` restores the view
      directly from the cursor's verified coverage — retained rows preserved, no lease
      revived, outage gap never backfilled; a fresh home skips the restore; any restore
      failure leaves the producer unconfigured for retry on the next clock Step;
   i. `m_producer_configured=true`.
3. The same Step then proceeds to `PairStep`/poll; later Steps use the configured
   producer (continuity polls on non-clock Steps when a lease is held).

### Decision

- **Where the bounded path is used:** the EA Timer adoption path drives the persistent
  replay cursor with one `Advance` per Timer call (at most one batch, ≤ 256 records,
  per call; partial progress survives across calls; ERROR resets only) — that is the
  production bounded-adoption path, and it is unchanged. The writer's `BeginStep`
  primitive itself is bounded per call (one batch per call, resumable state in the
  writer) and is exercised by tests.
- **Where single-shot `Begin` remains, and why it is safe there:** service startup
  (`ConfigureProducer` step (f)) and the Item 2(b) restore block (step (h)) both run
  single-shot full replays. This is retained explicitly, not by inertia:
  (i) startup happens once per service start, not once per Step — the cost is a
  one-time availability delay, not a per-Step stall;
  (ii) per-batch work is bounded (≤ 256 records per batch) and total work is capped by
  the 1,048,576-record / 1 GiB head limits (at most 4096 batches), so the replay
  terminates instead of looping unboundedly;
  (iii) nothing pairs, publishes, or grants readiness until both replays reach READY —
  any failure leaves the producer unconfigured and fails closed;
  (iv) no HTTP, trading, or operator action runs inside either replay.
  The availability cost is stated honestly: a near-cap retained stream can delay the
  first clock Step (and, while `Step` is blocked in startup, delivery/calendar actions
  in the same loop) for the duration of that one-time replay.
- **What is NOT claimed:** staged `BeginStep`-per-Step startup is NOT implemented.
  Doing it correctly requires pending-state plumbing that does not exist today:
  `ConfigureProducer` would need a pending state distinct from failure (so
  `OperatingProducerStep` defers rather than retrying from scratch), writer `Configure`
  must run once without discarding `BeginStep` progress, and the restore cursor would
  need to become a staged Loop member rather than a local. That is a service-owner
  change with its own failure modes, and it is carried as a future enhancement — it
  must not be described as done, and the single-shot calls above must not be
  re-labelled as bounded.

## (f) ITEM 2 FINDINGS F1/F3 — wording corrections only: RESOLVED

Corrected, with no call site deleted, added, or rewired (the structural drift risk —
two candidate-construction sites — stays carried with the service/EA owner):

- **F1:** `StageClockCandidate` is NOT the production Panel route. The real route is
  ChartEvent → `PublishStagedClockCandidateRequest` → `PublishClockCandidateRequest` →
  `Panel.PublishCandidateRequest`, and `Panel.PublishStagedCandidateRequest` is
  test-only (whole-tree grep: its only callers are native integration tests;
  `StageClockCandidate` has zero callers). Corrected in the Item 2 report (§(a) step 4
  and both call-site bullets) and in code comments (`Controller.mqh`
  `ClockCandidateCheck` and `StageClockCandidate`, `Panel.mqh`
  `PublishStagedCandidateRequest`).
- **F3:** `Loop.RepairPolicyExport` has zero callers and is NOT called at startup. The
  real executable repair path is `ConfigureProducer`'s automatic verify-or-repair
  sequence (which a restart re-runs); `RepairPolicyExport` is an unwired callable a
  future service owner may wire to a real trigger. Corrected in the Item 2 report
  (section heading, paragraph, and both call-site bullets) and in the `Loop.mqh`
  `RepairPolicyExport` comment (plus a precision fix to the `AcquireClockCandidateRequest`
  comment, which now names Step's config block as its caller instead of "the service
  program").
- No previous report was modified except these F1/F3 corrections in
  `round18-item2-report.md` (exact edit log in "Previous-report modifications" below).

## (g) ITEM 2 FINDING F2 — failed-publication seam: RESOLVED with a latch

### Decision options and their fail-closed consequences

- **Option A — accept the legacy fallback explicitly:** after a failed publication,
  a bare Confirm with no file passes via the legacy Panel-direct path, exactly as if
  no publication had ever been attempted. Consequence: the ceremony is not fully
  fail-closed for the Review-publish route — the only thing standing between a failed
  publication and a candidate-less Confirm is operator discipline (the operator does
  get an explicit error from ChartEvent, so the failure is reported, but the gate
  itself does not distinguish "never published" from "publish attempted and failed").
  This option was NOT chosen, because it silently downgrades a candidate-evidence
  Confirm into a no-evidence Confirm.
- **Option B — attempted-publish latch (implemented):** the Panel records a failed
  publication in a latch. Consequence, stated as the semantic change it is: **a failed
  publication now BLOCKS a bare Confirm** where it previously allowed a legacy Confirm.
  This is a deliberate tightening of fail-closed semantics, justified because the
  failure was operator-visible but gate-invisible, and because the staged action's
  authorization basis must not silently change from "candidate evidence" to "no
  evidence" mid-ceremony. The escape hatches are explicit, not silent: re-Reviewing
  (a successful republication clears the latch) or Cancelling (explicit abandonment
  clears it); a new Stage supersedes the attempt and clears it. A restart already
  clears the stage itself, so no latch can outlive its stage, and a present file is
  still validated in full regardless of the latch — valid evidence is never blocked
  by a stale latch.

### Implementation (native + mirror)

- `Panel.mqh`: new member `m_candidate_publish_failed`, set only by
  `PublishCandidateRequest` on failure (the single choke point, so both the Controller
  route and the Panel staged route latch identically), cleared on success, on `Stage`,
  and on `Cancel`; deliberately KEPT by `Confirm`, because the Controller's `Apply`
  runs after Confirm and must still see it. Accessor `CandidatePublishFailed()`.
- `Controller.mqh` `ClockCandidateCheck`: after the published gate and before the
  legacy absent-returns-true branch — and only when no request file exists — a set
  latch refuses with `operating_candidate_publish_failed` ("re-Review to republish or
  Cancel to abandon it before Confirm"). A present file proceeds to full validation
  exactly as before.
- Python mirror (`clock_adoption.py` `published_candidate_gate`, new optional
  `publish_attempted=False`): attempted + absent + no published digest refuses with
  `operating_candidate_publish_failed`; attempted + present file is returned for full
  validation; never-attempted keeps the legacy path exactly.
- Tests: native Panel latch mechanics (NOT RUN, 4 asserts) — failed publish on an
  over-limit home (resolved 173, destination 259, `operating_path_capacity`) sets the
  latch with the published flag clear; Cancel clears it; a second failed publish sets
  it again; a new Stage clears it. Python (RUN, 3 tests) — latch refuses absent,
  never-attempted keeps legacy, present file still validated in full.
- **Stated limitation:** the Controller latch gate itself (three lines in
  `ClockCandidateCheck`) is code-reviewed, not natively asserted: no native test drives
  a full Controller Confirm with the latch set, because the controller suite uses
  executed-count semantics and Item 2 deliberately added zero controller asserts for
  that reason. Windows must confirm the end-to-end ChartEvent-fail → Confirm-refused
  path on the real run; until then the latch is code-complete, not Windows-proven.

## Files changed (all under `~/workspace/az03/5e67416/`)

Production code:

- `mt5/Include/AZ03/OperatingClock.mqh` — view-row lineage tracking +
  `VerifiedCoverageForLineage`.
- `mt5/Include/AZ03/ClockProvisioning.mqh` — candidate-segment coverage equality in
  `AZValidateClockCandidate`.
- `mt5/Include/AZ03/Panel.mqh` — attempted-publish latch + F1 comment correction.
- `mt5/Include/AZ03/Controller.mqh` — latch gate in `ClockCandidateCheck` + F1 comments.
- `mt5/Include/AZ03/Services/Loop.mqh` — F3 comment correction, Acquire comment
  precision, segment-parsed root in `Configure`.
- `mt5/Include/AZ03/Services/Credentials.mqh` — segment-parsed root in `Load`.
- `mt5/Include/AZ03/Ownership.mqh` — `AZStorageRootFromHome` + OPEN LIMIT comment
  resolution.
- `src/az03_native/clock_adoption.py` — coverage equality in
  `validate_candidate_proof`, `publish_attempted` latch in `published_candidate_gate`.

Native tests (all NOT RUN):

- `mt5/Tests/AZ03/ClockIntegrationCases.mqh` — (a) 1 assert, (b) 2 asserts,
  (g) 4 asserts.
- `mt5/Tests/AZ03/ServiceRuntimeCases.mqh` — (d) 3 asserts.
- `mt5/Tests/AZ03/ServiceDeliveryCases.mqh` — services fixture root migration only
  (no asserts added or removed).

Python tests:

- `tests/test_az03_native_round18_item3.py` — new, 10 tests.

Registry:

- `mt5/Tests/AZ03/suites.json` — updated (see below).

Reports:

- `docs/handoffs/2026-10-28-az03-native/continuation/round18-item2-report.md` —
  F1/F3 wording corrections ONLY (see log below).
- `docs/handoffs/2026-10-28-az03-native/continuation/round18-item3-report.md` —
  this report (new).

## Production call-site evidence (grep, verified at report time)

- `VerifiedCoverageForLineage`: defined `OperatingClock.mqh`, called only by
  `ClockProvisioning.mqh` `AZValidateClockCandidate` — the production candidate gate.
- `CandidatePublishFailed`: accessor in `Panel.mqh`, read by `Controller.mqh`
  `ClockCandidateCheck`; set/cleared only through `Panel.PublishCandidateRequest` /
  `Stage` / `Cancel`.
- `AZStorageRootFromHome`: defined `Ownership.mqh`, called by `Loop.Configure` and
  `Credentials.Load` — the only two former fixed-offset sites (whole-tree grep).
- `StageClockCandidate`: still zero callers (unwired API, kept, not deleted).
- `Loop.RepairPolicyExport`: still zero callers (unwired callable, kept, not deleted).
- `Panel.PublishStagedCandidateRequest`: callers are native integration tests only
  (Item 2 Panel block + the new Item 3 latch block).
- `AZRepairPolicyExportFromJournal` production caller remains
  `AZVerifyOrRepairCommittedPolicyAuthority` via `Loop.ConfigureProducer`.

## Test evidence

### Native — NOT RUN (all 10 new asserts, WINDOWS-PENDING)

- `ClockIntegrationCases.mqh` — 7 new asserts, all straight-line:
  `round18_item3_stepped_candidate_coverage_refused` (a),
  `round18_item3_recovery_candidate_validate_pass` and
  `round18_item3_recovery_candidate_without_transition_refused` (b),
  `round18_item3_panel_failed_publish_sets_latch`,
  `round18_item3_panel_cancel_clears_latch`,
  `round18_item3_panel_failed_publish_sets_latch_again`,
  `round18_item3_panel_new_stage_clears_latch` (g).
- `ServiceRuntimeCases.mqh` — 3 new asserts, all straight-line:
  `round18_item3_services_short_root_home_fits_bound`,
  `round18_item3_services_segment_root_parses_both_roots`,
  `round18_item3_services_long_root_bound_consistent` (d).
- Literal `AZAssert(` recount (comment/string-stripping script, same method as the
  baseline): provisioning 80 → 80 (0), integration 76 → 83 (+7), services file
  `ServiceRuntimeCases.mqh` 157 → 160 (+3), clock_producer 84 → 84 (0),
  controller 185 → 185 (0, deliberately — controller uses executed-count semantics).

### Python — RUN, exact counts

- New file `tests/test_az03_native_round18_item3.py`: **10 passed, 0 failed,
  0 skipped** (4 (a) + 1 (b) + 1 (c) + 1 (d) + 3 (g)).
- Focused regression set (new file + Item 2 file + Section C, clock_adoption,
  sectionB, clock_producer, clock_producer_extra, coalesce_digest_p2,
  controller_recovery_p2p4, operating_certification, path_bound_p1p3, controller,
  sectionA, broker_driver): **261 passed, 1 skipped (pre-existing), 0 failed** —
  exactly the Item 2 review's 251 focused tests plus the 10 new ones. No failure in
  the focused set; the 1 skip is pre-existing.
- Scoped Ruff on the touched Python files (`src/az03_native/clock_adoption.py`,
  `tests/test_az03_native_round18_item3.py`): **all checks passed**.
- The full pytest suite was NOT run and is NOT claimed: it remains environmentally
  blocked on this partial tree (missing legacy `test_h1_m5` modules), and the stale
  activation accounting test expecting 332 vs registry 334 predates this work.

### Brace/paren/bracket balance (NOT compilation)

With a proper string/comment scanner, all ten touched `.mqh` files balance exactly
(`OperatingClock.mqh` 2476/2476, 560/560, 328/328; `ClockProvisioning.mqh` 530/530,
47/47, 50/50; `Panel.mqh` 139/139, 1/1, 25/25; `Controller.mqh` 923/923, 87/87,
158/158; `Services/Loop.mqh` 766/766, 86/86, 151/151; `Services/Credentials.mqh`
109/109, 10/10, 22/22; `Ownership.mqh` 201/201, 4/4, 34/34;
`ClockIntegrationCases.mqh` 1059/1059, 249/249, 43/43; `ServiceRuntimeCases.mqh`
737/737, 76/76, 19/19; `ServiceDeliveryCases.mqh` 494/494, 31/31, 42/42).
**Balance is NOT compilation and proves nothing about MT5 acceptance.**

## suites.json before/after (baseline re-verified before editing)

| Suite | Before | After | Delta |
|---|---|---|---|
| clock_provisioning | 81 | 81 | 0 |
| clock_integration | 77 | 84 | +7 |
| services | 354 | 357 | +3 |
| clock_producer | 85 | 85 | 0 |
| controller | 334 | 334 | 0 (no controller asserts added, deliberately — controller uses executed-count semantics) |
| **Total** | **3667** | **3677** | **+10** |

The 3677 total is a **prediction** until Windows runs the suites and reports observed
counts. The integration +7 uses the literal+1 harness convention; the services +3 rests
on the other services files being unchanged (only `ServiceRuntimeCases.mqh` was
literally recounted, as in Item 2), so Windows observed counts are the authority.

## Guard check

No guard constant was changed and no test was weakened: 258 bound, 600/300/3000 limits,
2000 ms agreement, `release_producer_unavailable`, Tester-only EffectiveLive, 1 GiB/record/
batch limits, USD1000/order, TP 2.25R, structural SL, liquidity BE, regional locks, daily
3%, floor 90000, buffer 200 — all untouched. Existing asserts were not altered. One
behaviour strengthening to note for Windows: the existing Section C candidate-validate
pass case now additionally passes through the segment-equality check (pair-only segment
is empty, equal to the frame's empty coverage), so it should still pass — but that is
NOT RUN here and must be confirmed on the Windows run, not assumed. No private
bindings/journal/ledger/account/credential/key/binary/`.tmp` content appears in this
report.

## Previous-report modifications (exact log — F1/F3 only)

Only `round18-item2-report.md` was modified, in exactly these places; no other previous
report was touched:

1. §(a) step 4 rewritten: `StageClockCandidate` is NOT the production Panel route
   (zero callers, available-but-unwired); `Panel.PublishStagedCandidateRequest` is
   test-only; the real route is ChartEvent → `PublishStagedClockCandidateRequest` →
   `PublishClockCandidateRequest` → `Panel.PublishCandidateRequest`; failed-publication
   behaviour now notes the Item 3 latch.
2. Repair section heading renamed from "Documented executable operator repair step" to
   "Callable repair method (CORRECTED: not an operator-invokable step)".
3. Repair paragraph rewritten: the service program never calls `RepairPolicyExport`;
   the executable path is `ConfigureProducer`'s automatic verify-or-repair; the method
   is available for a future service owner to wire.
4. Call-site bullet for `PublishClockCandidateRequest` rewritten: production caller is
   `PublishStagedClockCandidateRequest` via ChartEvent; `StageClockCandidate` is an
   unwired wrapper, not a production caller.
5. Call-site bullets for `AZRepairPolicyExportFromJournal` and
   `AZPublishCandidateRequest` rewritten accordingly (production caller is
   verify-or-repair via `ConfigureProducer`; `RepairPolicyExport` is unwired).

The Item 2 report's historical limitation "Section C M1 not fixed here" was deliberately
left as written: it was true when Item 2 was written, and this Item 3 report is the
record that M1 is now closed in code.

## Resolution table (every carried item, resolved vs OPEN-with-owner)

| Item | Status | Owner / next step |
|---|---|---|
| (a) Section C M1 coverage equality | RESOLVED in code | Windows lane: run new native asserts + confirm Section C pass case still passes |
| (b) Recovery candidate tests | RESOLVED in code | Windows lane: run new native asserts |
| (c) Wrapped-head 768 / 48 h decision | OPEN | Design owner: approve binding cap (proposed 126 chars / 1024 allowance / 1,018,953,728 total), or a measured binding bound, or a format change — in writing |
| (d) Services long-root fixture | RESOLVED in code (option (a)) | Windows lane: run services suite on a Common ≤ 60 machine; long-root refusal stays covered by integration cases |
| (e) Bounded writer / service startup | DECIDED (single-shot retained at startup; staged startup future) | Service owner: staged `BeginStep`-per-Step startup, if ever pursued, with pending-state plumbing |
| (f) Item 2 F1/F3 wording | RESOLVED | None (structural drift risk stays with service/EA owner; neither site deleted) |
| (g) Item 2 F2 failed-publication seam | RESOLVED in code (latch) | Windows lane: confirm end-to-end ChartEvent-fail → Confirm-refused; ceremony-design owner owns any future change to the latch semantics |
| Producer candidate mode (Section C L5) | Still OPEN (untouched here) | Service owner |
| Journal-absent acquisition (Section C L4 / Item 2(c)) | Still RETAINED-OPEN (untouched here) | Windows lane: confirm service home IS the EA owner directory on the real host |
| Stale activation accounting test (332 vs 334) | Still OPEN (predates this work) | Windows lane: correct to observed-count convention |
| Native compilation / all new native asserts | WINDOWS-PENDING | Windows operator |

## Limitations explicitly retained, with owners

1. **Native compilation unproven, all 10 new native cases NOT RUN** (owner: Windows
   operator). Windows must run the guarded native invocation and the new suites on the
   exact frozen source and report compiler results and observed counts per suite and
   total against the 3677 prediction. 3677 is a prediction until then.
2. **Controller latch gate not natively asserted** (see (g)): Panel latch mechanics are
   natively asserted; the three-line `ClockCandidateCheck` latch check is code-reviewed
   only. Windows must confirm the end-to-end failed-publish → Confirm-refused path.
3. **Wrapped-head decision OPEN** (see (c)): no bound constant was changed, so nothing
   in this item may be quoted as adopting 1024, 126 characters, or any other allowance.
4. **Staged service startup NOT implemented** (see (e)): single-shot `Begin` and the
   single-shot restore replay remain at service startup, with the documented safety
   case and availability cost.
5. **No baseline diff available in this tree** (owner: parent/coordinator at push time):
   the tree carries no `.git` metadata, so the changed-file set must be confirmed by a
   push-time diff against remote head `5e67416` before any push. No push has been made
   or authorised in this task.
6. **Services +3 and suite deltas rest on the unverifiable-in-tree baseline** (see
   suites table): Windows observed counts are the authority, not this arithmetic.
7. **Integration (a)/(b) test caveats:** the stepped test's frame claims encoder-built
   empty coverage (the claim under test; the stream is real); the recovery test covers
   the candidate-gate shape with operating lineages present, not a full Controller
   `clock_recovery` Confirm. Both are NOT RUN.
8. **Integration (g) latch test caveat:** the over-limit Panel home is grown by padding
   until the resolved home is exactly 173 (machine-relative, like the existing
   over-limit cases); on a machine where the resolved length cannot reach 173 by
   padding within the guard, the case fails closed rather than passing vacuously.

## Windows must do (explicit)

Windows must, on the exact frozen source: compile the EA and service (0 errors /
0 warnings is the prior bar, not a result claimed here); run the guarded native
invocation; run the new suites and report observed counts per suite and total against
the 3677 prediction; confirm the Section C candidate-validate pass case still passes
through the new segment-equality check; confirm the recovery candidate pair (positive
and no-transition negative) and the Panel latch mechanics; confirm the services
short-root migration (Loop/credentials on short-root homes) and the long-root
bound-consistency case; confirm the end-to-end ChartEvent-fail → Confirm-refused latch
path; and decide the wrapped-head question (c) or carry it explicitly OPEN to the
design owner. Until those results exist, this item is code-complete only, and no release,
Observe acceptance, or Live claim follows from it.
