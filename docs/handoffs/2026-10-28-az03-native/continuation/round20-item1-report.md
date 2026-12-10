# ROUND20 Item 1 — Producer candidate mode (implementer report)

- Base: `d4f497c` (`feature/az03-native-mql5`), local tree only.
- Status: implemented and reviewed in code; **all native cases NOT RUN
  on this machine** (no MT5/MetaEditor/PowerShell/Wine/runner/private
  state) and **compilation is unproven here**. Nothing below is
  Windows/MT5 proof or release certification.
- Hard rules kept: no push, no Live enablement, no production EA
  attach or AlgoTrading change, no migration commit (Observe-only),
  no real Telegram send, no real trade/SLTP, no trust-key action.
  No guard loosened (258 bound, 600/300/3000 clock limits, 2000 ms
  agreement, `release_producer_unavailable` refusal, Tester-only
  EffectiveLive, 1 GiB/record/batch limits, USD1000/order risk budget,
  TP 2.25R, structural SL, liquidity BE, regional locks, daily 3%,
  floor 90000, buffer 200). No private bindings/journal/ledger/
  account/credential/key/binary/`.tmp` content in any file written.
  All previous reports and old evidence preserved; no model
  selection was made or claimed (tree `AGENTS.md` restriction kept).

## The gap, closed

`Services/Loop.mqh` acquired a candidate request (ROUND18 Item 2 (a))
but its own comments said the producer would emit the candidate frame
"one day", and `Step` never produced or published a candidate result.
Authorization plumbing alone was not an end-to-end ceremony (Section C
limitation L5). This item wires the real flow: Loop Step → candidate
pair → candidate result → gated publication → controller Confirm.

## Design decisions (implementer decisions, for the reviewer)

1. **Candidate mode = staged producer pair under the staged UNCONFIRMED
   policy, reusing proven `PairStep`.** No new proof-code path. The
   candidate producer is a SEPARATE producer/writer pair in Loop (never
   the operating producer/writer): it Configures under the staged
   policy, runs `PairStep` only (never `Poll`, so coverage stays zero
   rows), and its frame is published only through the existing gated
   `PublishClockCandidateResult`. It never reads or builds a ready
   frame; `BuildCandidateResult` constructs only a candidate frame and
   `AZProvisioningCandidateResultValid` is the final shape gate.
2. **Lineage stays the Section C D2 binding** (`AZClockLineageId` of
   the staged policy), NOT the plan's literal
   `candidate-<request_digest>` naming. Literal naming would require
   validation changes, and gates must not be weakened to adopt it;
   D2 passes current `AZValidateClockCandidate` unchanged (proven by
   Section C tests). The literal-naming deviation stays explicitly
   open for the ceremony owner (see Open questions).
3. **Scope: initial `clock_lease_policy` ceremony on a home without an
   operating stream.** Recovery with an existing operating policy /
   stream is refused fail-closed with
   `operating_candidate_transition_required`. Rationale: a recovery
   candidate pair appended without a transition record replays as
   unknown-lineage under current gates (the cursor advances the
   active lineage only on a transition record), and no production
   transition-record publisher exists, so the service cannot invent
   one (transition proofs need EA preserved-state/consumed-mapping
   digests). A retained head that verifies under the candidate-only
   lineage IS allowed (covers Loop restart mid-ceremony and re-pairing
   after a re-Review under the same policy); a retained operating
   prefix fails `Begin` and is terminal. This recovery limitation is
   an open item for the service/EA owner (see Open questions).
4. **One-request-per-Step preserved.** A candidate Step performs at
   most one `PairStep` request, or one file-I/O-only publication,
   never both a pair request and a clock/calendar/delivery request.
   During a pair retry wait the candidate action is NOT selected, so
   delivery/clock/calendar keep their normal cycle instead of
   starving behind a waiting pair.

## Files changed, before / after

### 1. `mt5/Include/AZ03/Services/Loop.mqh` (production)

- Before: candidate members existed (acquired/digest) but no producer,
  no result, no Step path; Step config comment said the producer
  candidate mode "will one day emit (Section C limitation L5, still
  open)"; `PublishClockCandidateResult` comment said the candidate
  frame "remains OPEN".
- After:
  - Constructor initializes `m_candidate_producer_configured`,
    `m_candidate_published`, `m_candidate_in_progress`,
    `m_candidate_failed`, `m_candidate_result_ready` (all false).
  - `AcquireClockCandidateRequest` success additionally resets all
    candidate-attempt state (a fresh acquisition supersedes any
    earlier failed/published attempt; the candidate producer must be
    reconfigured per request).
  - New `VerifyCandidateLinkage(request, digest, challenge, marker,
    error)`: requires acquired; re-reads the request file via
    `AZReadCandidateRequestFile` (artifact byte-identity included);
    digest must equal the acquired digest
    (`operating_candidate_digest`), request_id must match
    (`operating_candidate_request`); `AZProvisioningCandidateRequestValid`
    (incl. unconfirmed policy); binding match; clock action; live
    expiry (`operating_candidate_stale`); loaded config identity
    equals policy config_id/version
    (`operating_candidate_config`); `ReloadClockMap` then loaded map
    digest equals policy historical_digest
    (`operating_candidate_history`); challenge file equals the
    request challenge on binding, owner_generation,
    consumer_instance, nonce, issued_uptime_msc
    (`operating_candidate_challenge`); marker file binding match and
    service_instance equals this service instance
    (`operating_runtime_marker`). Run at configure time AND before
    every pair step and before building.
  - New `ConfigureCandidateProducer(error)`: linkage first;
    idempotent for the same acquired digest (never resets pair
    progress); refuses an operating home
    (`operating_candidate_transition_required`); refuses a NULL
    observation source (`operating_candidate_source` — SetBoundQuote
    alone never satisfies per-request proof); configures the
    candidate store/writer, `Begin` with a single candidate lineage
    (id from `AZClockLineageId(policy)`, historical_digest,
    historical = request.historical, policy, empty coverage /
    proof_head, transition_digest ""), then `Configure`s the
    candidate producer with binding, request.policy,
    request.historical, service instance, the CURRENT file
    challenge, candidate writer, observation source, cloudflare,
    google.
  - New `BuildCandidateResult(result, error)`: linkage re-verified
    fresh; requires configured producer and a completed pair lease
    (`operating_candidate_lease`); coverage must be zero rows /
    references / digests (`operating_candidate_coverage` — this is
    the poll/step guard); head sequence >= 1 and hex64 digest
    (`operating_candidate_proof_head`); lease must pass
    `AZClockLeaseStructural` against the request policy and bind
    service/consumer/nonce/pair_uptime; frame fields: binding, id
    `az03-candidate-1`, sequence 1, clock_status `candidate`,
    clock = request.historical, lease source id/version, service /
    consumer / nonce, produced/pair uptimes from the producer,
    lease, zero coverage, proof head, config from policy,
    produced_server = lease.observed_server, expires_server =
    observed_server + 600; final
    `AZProvisioningCandidateResultValid` must pass.
  - New `CandidateProducerStep(error)`: true = step executed without
    refusal (pair in progress, published, or stored-result
    republished); false = refusal/failure. Published → true no-op.
    Not acquired → `operating_candidate_absent`. Not configured →
    configure; ANY configure failure is terminal (clear acquisition
    + configured, set failed, return false — next config pass can
    re-acquire and retry). Pre-step linkage recheck every step
    (terminal codes → same cleanup; an expired mid-pair pair is
    aborted first). Stored-result retry: fresh (now − produced <=
    3000 ms) → republish; stale → clear and re-pair. Retry-wait
    (producer `NextRetryUptime` not yet reached) → false with
    `operating_pair_retry`. `PairStep(false, stage)` always with
    renewal=false (a candidate lease is evidence-only, never
    installed; a re-pair replaces the lease). Transient `PairStep`
    failure keeps acquired+configured (FailPair arms the 60 s
    retry). Stage 0 → in progress, true. Stage 1 → build once and
    store, then publish; publish success → published, stored
    cleared; publish failure → stored result/acquired/configured
    kept, false. Build failure with a terminal code → cleanup;
    other build failures → state kept, false.
  - New `CandidateWorkDue()`: acquired && !published && (!configured
    || result_ready || producer `PairInProgress()` || source NULL
    || retry <= 0 || source uptime >= retry).
  - New `CandidateStepIsTerminal(code)`: the terminal linkage/build
    code set (stale/challenge/digest/request/binding/policy/history/
    config/action/source/transition/marker/unconfirmed/lease/
    coverage/proof_head).
  - New `ClearCandidateAcquisition()`: aborts any staged
    (uncommitted) pair first — the producer object survives for the
    next ceremony and its Configure does not reset pair staging, so
    a leftover first request must never be mistaken for the next
    ceremony's first request — then clears acquired/digest/
    configured/in-progress/result-ready and sets failed.
  - New accessors `CandidatePublished()`, `CandidateFailed()`,
    `CandidateInProgress()` (beside existing
    `CandidateRequestAcquired()`).
  - Step config-block comment corrected to describe actual
    `CandidateProducerStep` production; `PublishClockCandidateResult`
    comment corrected (its only legitimate caller for a fresh frame
    is `CandidateProducerStep` via `BuildCandidateResult`).
  - Both "one day" / OPEN wordings in this file are gone (verified
    by grep).

### 2. `mt5/Include/AZ03/Services/ClockProducer.mqh` (production)

- Before: no way to discard a staged pair; a failed/expired candidate
  ceremony could leave a first request staged in the producer object.
- After: new public `AbortPair()` (after `PairInProgress()`): resets
  `m_pair_count=0`, `m_pair_renewal=false`,
  `m_next_retry_uptime=0`; touches no committed view/lease/writer
  head/coverage. Used ONLY by the Loop candidate mode on expiry /
  acquisition clear. The operating path never calls it (a failed
  operating pair uses `FailPair`, which arms the 60 s retry).

### 3. `mt5/Tests/AZ03/ServiceRuntimeCases.mqh` (native tests, NOT RUN)

- Before: no candidate-production tests; `CAZFakeTransport` cannot do
  producer pairs (scripted uptimes fail the pair enclosure check
  against live uptimes).
- After: `CAZR20CandSource` / `CAZR20CandTransport` (live fakes:
  fixed Section C servers 1767671995900/1767671996100/1767671996900/
  1767671998450 with REAL `GetTickCount64()` uptimes; live transport
  sets reply start=end=live uptime, duration 0, fixed Date headers
  cloudflare `00:59:56 GMT` status 200 body `trace-body`, google
  `00:59:57 GMT` status 204 body empty; calendar transport status
  500 empty body so the calendar Step fails as intended) and
  `AZR20CandidateHome` (config file, clock map, challenge file, but
  NO `clock-policy.bin` and NO proof head; staged policy UNCONFIRMED
  bound to the provisioned map digest and config `cfg-cand/1`).
  No asserts inside any helper. 11 new straight-line asserts (see
  list below).

### 4. `mt5/Tests/AZ03/ClockIntegrationCases.mqh` (native tests, NOT RUN)

- Before: no Loop-production-to-Confirm test; Section C candidate
  tests hand-published results via `AZPublishCommittedFile`.
- After: `CAZR20CILiveSource` / `CAZR20CILiveTransport` (same live
  rationale as the services fakes, distinct class names so the
  single-program harness has no collisions) and the ROUND20 block:
  fresh controller fixture magic `9798` (distinct from the Timer
  block `9799`), config Stage+Confirm, `clock_lease_policy` Stage
  WITHOUT Confirm, `PublishStagedClockCandidateRequest`, Loop on the
  same home (service config `native-fixture-config/v1`, clockmap.bin
  written and READ BACK before config/policy construction so the
  config clock, policy historical digest and Loop loaded map are the
  same decoded bytes — no codec round-trip assumption), 3 Loop
  Steps, then controller Confirm. 3 new straight-line asserts (see
  list below).

### 5. `mt5/Tests/AZ03/suites.json`

- `services`: 357 → 368 (+11). `clock_integration`: 84 → 87 (+3).
  All other suites unchanged. **Total: 3677 → 3691** (prediction,
  not a completed total — native suites are NOT RUN here). Counts
  match literal `AZAssert(` deltas exactly in both files (services
  file 171, integration file 86 after the change); the clock-suite
  literal+1 harness convention is unchanged (constant offset).

### 6. `src/az03_native/clock_producer.py` (Python mirror)

- Before: `ClockProducer.__init__` REQUIRED a confirmed policy
  (`operating_policy_unconfirmed`), diverging from native (which
  accepts unconfirmed); no candidate concept.
- After: `__init__(..., candidate=False)`; when True, the confirmed
  check is skipped (mirroring native) and `self.candidate` is stored.
  `poll()` refuses with `operating_candidate_coverage` on a candidate
  producer (mirror of native's BuildCandidateResult zero-coverage
  guard; native simply never polls a candidate producer).
  `acquire_pair(renewal=True)` refuses with
  `operating_candidate_renewal` on a candidate producer (mirror
  enforcement of the Loop's renewal=false rule; a candidate lease is
  evidence-only, never installed or renewed).

### 7. `src/az03_native/clock_adoption.py` (Python mirror)

- Before: `publish_candidate_result_checked` docstring said the
  candidate frame "still comes from the producer candidate mode,
  which remains OPEN in native (service-side limitation L5)".
- After: docstring corrected (the frame comes from
  `produce_candidate_result`). New `produce_candidate_result`
  (acquired, files, home, config, current_challenge, marker,
  now_uptime_msc, make_producer, operating_loaded=False): mirrors
  native linkage order — acquired None → absent; request file
  re-read, digest mismatch → digest, request_id mismatch → request,
  binding mismatch → binding, non-clock action → action, confirmed
  policy → `operating_candidate_unconfirmed`, config id/version
  mismatch → config, history digest (real `history_digest` over the
  request rows) mismatch → history, challenge mismatch → challenge,
  marker binding/service_instance (against the challenge's
  service_instance) mismatch → `operating_runtime_marker`, now >
  expires → stale, operating_loaded → transition_required; then the
  factory-built producer's writer `begin()` under the candidate
  lineage only (any retained-head verification failure →
  transition_required), `acquire_pair()`, coverage rows must be empty
  → coverage, head sequence >= 1 and hex64 → proof_head, then the
  candidate frame (candidate status, sequence 1, zero coverage rows,
  pair lease and proof head, produced/pair uptimes, service /
  consumer / nonce) is published through
  `publish_candidate_result_checked`. A ready frame can never pass
  that gate.

### 8. `tests/test_az03_native_round20_item1.py` (new, 13 tests)

- Positive: candidate producer accepts unconfirmed (and the
  operating producer still refuses it); candidate pair produces
  zero coverage with a valid head; poll refused; renewal refused;
  full produce → publish → `validate_candidate_proof` (real store
  replay) → `confirm_policy` (real journal commit, checkpoint policy
  confirmed) end to end with REAL history digests and an unconfirmed
  policy (not round18 placeholder digests).
- Negatives mirroring native: ready frame refused; stale/replaced
  challenge refused; wrong marker refused; substituted digest
  refused; expired refused; config mismatch refused; confirmed
  policy refused; operating-home transition refused.

### 9. This report (new file, not a code change).

## Exact production call sites wired

1. `CAZServiceLoop::Step` (in `mt5/Include/AZ03/Services/Loop.mqh`,
   after action selection and `m_last_action` assignment):
   `if (CandidateWorkDue()) { action="candidate";
   m_last_action="candidate"; }`, then the action chain changed from
   `if (action=="clock")` to `if (action=="candidate") { ... } else
   if (action=="clock") { existing body unchanged }`.
2. The candidate branch calls `CandidateProducerStep(cand_error)`:
   on success sets `m_next_clock = now_server+300` if published,
   `now_server` if in progress, else `now_server+300`, and clears
   `m_last_error`; on failure sets `m_next_clock = now_server+60`
   and `m_last_error = cand_error.code`; sets
   `m_clock_resolved=true`, `m_last_served="candidate"`.
3. Inside `CandidateProducerStep`: `ConfigureCandidateProducer` →
   `VerifyCandidateLinkage` → candidate producer `PairStep(false,
   stage)` → `BuildCandidateResult` → gated
   `PublishClockCandidateResult`. No Panel/Controller production
   change was required: the approved flow already wires ChartEvent →
   `PublishStagedClockCandidateRequest` →
   `PublishClockCandidateRequest` → `Panel.PublishCandidateRequest`
   → `AZPublishCandidateRequest` (ROUND18 Item 2), and controller
   `Confirm` → `Apply` → `ClockCandidateCheck` already validates a
   published result; this item supplies the missing producer leg.
4. Candidate Steps never attach the candidate frame to `service.bin`
   (`BuildSnapshot` only attaches the operating lease, untouched).
   The continuity-poll block stays inactive for candidate homes
   because the operating producer is not configured there.

## Freshness / linkage checks implemented (native)

- Request file re-read with artifact byte-identity on every
  configure/step/build (substitution → digest/request).
- Challenge file equality on all five fields (replacement → challenge).
- Marker file binding + service instance (foreign → marker).
- Live expiry at linkage and at Confirm (expired → stale).
- Loaded config identity vs policy (config substitution → config).
- Loaded map digest vs policy historical_digest (history
  substitution → history).
- Policy must stay unconfirmed; binding; clock action only.
- Operating home → transition_required (no silent recovery stream).
- Candidate pair: lease structural validity + service/consumer/
  nonce/pair_uptime binding; head sequence/digest; zero coverage.
- Stored-result freshness: republish only within 3000 ms of
  production, else re-pair (mirrors the 3000 ms Confirm freshness).
- `ValidateCandidate` gate semantics UNCHANGED (binding, candidate
  status, seq 1, zero coverage, challenge echo, marker, 3000 ms /
  600 s freshness, lease-v1 structure, 2000 ms quote agreement).
  No gate was weakened to make the flow pass.

## New native asserts (NOT RUN — literal counts for the Windows lane)

Services suite (`ServiceRuntimeCases.mqh`, inside
`AZOperatingLoopCases()`), 11:

1. `round20_candidate_home_provisioned`
2. `round20_candidate_request_published`
3. `round20_candidate_loop_configured`
4. `round20_candidate_acquired_via_step`
5. `round20_candidate_result_published`
6. `round20_candidate_result_validates`
7. `round20_candidate_ready_frame_refused`
8. `round20_candidate_stale_challenge_refused`
9. `round20_candidate_wrong_marker_refused`
10. `round20_candidate_substituted_digest_refused`
11. `round20_candidate_expired_refused`

Integration suite (`ClockIntegrationCases.mqh`), 3:

1. `round20_candidate_loop_published`
2. `round20_candidate_confirm_commits_policy`
3. `round20_candidate_result_unchanged_after_confirm`

## Verification performed here

- Brace/paren/bracket balance (comment/string-aware scan, NOT
  compilation): `Loop.mqh`, `ClockProducer.mqh`,
  `ServiceRuntimeCases.mqh`, `ClockIntegrationCases.mqh` all 0/0/0.
- Focused Python, new file: **13 passed / 0 failed** in 0.25 s.
- Focused Python regressions for touched modules: **114 passed /
  0 failed** (`clock_producer`, `sectionC`, `clock_adoption`,
  `round18_item2`); **79 passed / 0 failed** (`clock_producer_extra`,
  `coalesce_digest_p2`, `controller_recovery_p2p4`,
  `operating_certification`, `path_bound_p1p3`, `round18_item3`,
  `sectionA`, `sectionB`).
- `test_az03_native_runner.py`: 18 passed, 3 skipped, **7 failed —
  environmental only**: each failure is `FileNotFoundError:
  'powershell'` (the runner shells out to PowerShell, absent on this
  Linux machine). Unrelated to this change; no runner code touched.
- Scoped Ruff on the three touched Python files:
  `clock_producer.py`, `clock_adoption.py`,
  `test_az03_native_round20_item1.py` — **All checks passed!**
- Secret scan of all changed files: no credentials/keys/private
  content. The only `token` hits are pre-existing fixture lines in
  `ServiceRuntimeCases.mqh` (a `<redacted>` placeholder and a
  `ROTATED` fixture), not lines added by this item; new lines use
  only synthetic values (`ea-cand`, `nonce-cand`, `svc-foreign`,
  `nonce-tampered`).

## Limitations (explicit — for the reviewer)

1. **Native cases NOT RUN here; compilation unproven here.** All 14
   new asserts are literal counts for the Windows lane. Nothing in
   this report is Windows/MT5 proof or release certification.
2. **Recovery candidate production stays open, refused fail-closed.**
   A home with an operating policy/stream cannot run candidate mode
   until a transition record is committed first (see Open questions).
3. **Literal `candidate-<request_digest>` lineage naming NOT adopted.**
   D2 staged-policy lineage is retained; adopting literal naming
   would require a validation change (see Open questions).
4. **Timing assumptions (same class as the existing Timer block).**
   Native positives require the Loop Steps and the Confirm to run
   promptly: the pair must be fresh at validation/Confirm (3000 ms)
   and inside the request's 60 s expiry. The integration Confirm's
   quote agreement is tight by construction: the Section C pair's
   derived UTC is 1767661198 + delta vs the fixture broker quote UTC
   1767661200, so it passes while delta stays under 5000 ms (the
   3000 ms freshness bound is stricter). A >3000 ms stall between
   pair completion and Confirm correctly refuses as stale, not as a
   fixture failure to be worked around. The services positive test
   uses a quote epoch equal to the lease observed_server, so its
   agreement margin is 0–1000 ms.
5. **Mirror divergences (documented, not hidden).** (a) The mirror
   pairs in one `acquire_pair()` call; native stages one request per
   Step. (b) The mirror's ready-frame refusal code is
   `operating_candidate_coverage` (the ROUND18 shape gate's single
   code); native reports `operating_candidate_status` for a bad
   status. (c) The mirror's poll refusal sits at the poll call;
   native's guard sits in `BuildCandidateResult` (native never polls
   a candidate producer). (d) The mirror's renewal refusal enforces
   the Loop's renewal=false rule; native `PairStep` itself does not
   special-case candidate renewal. (e) The mirror's existing-head
   rule (writer `begin()` under the candidate lineage only) models
   native `Begin` semantics; the retained-candidate-prefix restart
   path is code-reviewed, not executed, in either language.
6. **Services expired test relies on a verified Step property:** the
   legacy first-sample success path does not clear `m_last_error`
   (read in `Loop.mqh`: only failure branches assign it), so the
   config-block `operating_candidate_stale` survives the Step. If
   the Windows run shows a different last error, this assert's
   premise — not the production refusal — is what changed.
7. **Integration block premise:** `AZServiceWrite` (defined in
   `Outbox.mqh`) and the shared harness single-program inclusion are
   relied on for the integration file, as existing blocks already
   rely on cross-file helpers; the Windows run will confirm
   inclusion, as it does for every case in this file.

## Open questions for the reviewer

1. Recovery candidate production: should Loop gain a
   transition-commit method fed by the recovery proposal, or should
   the EA publish the transition record before service candidate mode
   runs? (Loop currently refuses this case fail-closed.)
2. Literal `candidate-<request_digest>` lineage naming vs retained
   D2 staged-policy lineage: accept D2 as the implemented binding, or
   require a validation change to adopt literal naming?
3. Integration Confirm test timing: is the existing Timer-block
   timing assumption (prompt Steps + Confirm within 3000 ms)
   acceptable for this new block, or should the reviewer require a
   different freshness arrangement (e.g. a test-only freshness
   override, which would itself be a gate change and is NOT
   proposed here)?
