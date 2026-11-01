# ROUND20 Item 2 report — operating replay and restart

- Base: local tree `~/workspace/az03/d4f497c/` (base `d4f497c`); older trees untouched.
- Item 1 (producer candidate mode) NOT redone; none of its files touched except
  where noted (no Item 1 section changed: the `r20_*` asserts in
  `ClockIntegrationCases.mqh` are byte-identical, and no candidate-mode
  production file was edited).
- Status of this work: code + fixture changes only. **All native cases are
  NOT RUN on this Linux machine** (no MT5/MetaEditor/PowerShell/Wine/runner/
  private state) and **compilation is unproven here**. Nothing below is
  Windows/MT5 proof or release certification.
- Hard rules honored: no push, no Live enablement, no production EA attach or
  AlgoTrading change, no migration commit (Observe-only), no real Telegram
  send, no real trade/SLTP, no trust-key action, no guard loosened (258 bound,
  600/300/3000 clock limits, 2000 ms agreement, `release_producer_unavailable`,
  Tester-only EffectiveLive, 1 GiB/record/batch limits, USD1000/order,
  TP 2.25R, structural SL, liquidity BE, regional locks, daily 3%, floor
  90000, buffer 200), no private bindings/journal/ledger/account/credential/
  key/binary/`.tmp` content in any file written, no native case marked passed.

## 1. Diagnosis (manifest verification vs replay-chain termination) — DECIDED

**Conclusion: replay-chain termination, NOT manifest verification.**
The integration block is a product defect in the replay cursor's bounded
walk/fold state machine (`Advance`), not in the manifest check and not in
shared fold logic. A second, independent fixture defect (stale-challenge
frames) and a third, independent fixture defect (unreplayable legacy stream)
account for the restart/marker and services failures respectively.

### D1 — product defect: `Advance` scratch-reset (the integration block)

File: `mt5/Include/AZ03/OperatingClock.mqh`, `CAZClockReplayCursor::Advance`
(~line 1858).

- `Advance` contained, on every call while unverified:
  `if(!m_has_verified) BeginScratch(head);`
- `BeginScratch` calls `ResetVerified`, which clears the walk stack
  (`m_walk_records`, batch counts/names/shas, frontier), the pending queue,
  `m_pending_next_batch`, view state, and sets `m_has_verified=false`.
  `BeginScratch` itself sets only target/scratch flags, never
  `m_has_verified` (which becomes true only at READY, at the final-fold
  check ~line 1944).
- Traced consequence: for a multi-batch scratch target, **every** `Advance`
  call reset the walk and read only the last batch, then returned PENDING.
  The walk never reached the first batch, anchoring never happened, folding
  never happened. `Advance` returned PENDING forever for any multi-batch
  scratch replay. Single-batch streams are unaffected (one call reads the
  only batch, anchors, folds to READY) — consistent with the Section B claim
  that a single-batch frame adopts in one Timer call.
- The integration Timer stream is 3 batches (pair 7 records, seed 1, step 2
  = 10 records). Correct behavior is 5 calls (walk last, walk middle, walk
  first + fold first, fold second, fold third + READY + commit), well within
  the 50-call loop. Under the bug it never adopts, so sequence stays 0.
- Why manifest verification is ruled out: `VerifyHeadBasics`
  (~line 1725, manifest check) is shared by both `ResetAndVerify` (~line
  1830, final chain check ~line 1853) and `Advance`; component tests using
  `ResetAndVerify` directly on producer heads (e.g.
  `clockint_chain_replay_verified`, skipped-frame chain) are NOT in the
  failure list, while every `Advance`-based path fails. The V2 snapshot
  codec (`mt5/Include/AZ03/ServiceInputs.mqh`, `AZServiceCodeV2` →
  `AZOperatingCodeAZClockProofHead`, fields + `manifest_digest`) round-trips
  the head fully, so snapshot corruption was ruled out as the mechanism.
  The defect is in `Advance`'s walk/fold state, not the manifest check and
  not `FoldBatchRecords`/`FoldOne`.
- The same defect explains the clock_producer suite timeout recorded in
  ROUND19 (timeout after 33 passing assertions, immediately after
  `clockprod_proves_coverage_advance`, before a second writer's
  Configure/Begin): writer `Begin` loops `BeginStep` (~line 2199, `Begin`
  ~line 2225) with a 1,000,000 guard, each step calling `Advance` that
  returns PENDING forever. That timeout is outside Item 2's assigned failure
  list but shares this root cause; it is noted, not silently scoped in.

### D1 discrepancy, NOT papered over

PENDING-forever predicts a final service state of waiting /
`operating_replay_pending` (`TimerOperatingReplay` returns 0 for PENDING,
`Controller.mqh` `Timer` reports waiting, ~line 929+). The task/review
diagnostic says blocked / `operating_head_digest` after 51 Timer calls.
That label does **not** match the Timer-block path under D1 alone:
the final chain check that produces `operating_head_digest` (~line 1944,
and the fold-end check ~line 1228) can only run after all batches fold,
which never happens under the bug; and the policy-Confirm checkpoint
carries an empty proof head (sequence 0), so phase 2 is entered directly
(no phase-1 path that could produce it either). Possible reconciliations,
unproven from here: the diagnostic was captured at a different stage of
the Windows log (the forged-head component test legitimately yields
`operating_head_digest` at the ~line 1725 manifest check), or a second
defect exists in a non-Timer path. The `Advance` fix is required
regardless (PENDING-forever alone blocks all 9 integration assertions),
and the new regression asserts below discriminate the question on the
Windows re-run. **No diagnostics were added** (see §5): the existing
service status/reason surface already distinguishes waiting from blocked,
so new logging would add scope without adding discrimination.

### D2 — fixture defect: restart/marker blocks use stale-challenge frames

- `CAZClockRuntime.Init` (`OperatingClock.mqh` ~line 460) generates a fresh
  consumer/nonce every Init, and Controller `Init` (`Controller.mqh`
  ~line 417) publishes it to `clock-challenge.bin`, overwriting the old
  challenge.
- `TimerOperatingReplay` phase-0 gate (`Controller.mqh` ~line 838) calls
  `CAZClockRuntime.Accept`, which requires the frame to echo the CURRENT
  runtime's consumer/nonce. After `restarted.Init`, the repeat frame
  (echoing the original challenge) must fail Accept with
  `operating_runtime_challenge` — it can never become ready by looping
  Timer on the old frame.
- Therefore `sectionB_restart_bounded_calls_service_ready` as written
  encoded a false assumption. The companion name
  `restart_requires_new_pair_and_preserves_mapping` is literally true in
  production: an EA restart requires a new pair (service re-pairs under
  the new challenge at renewal); journal sequence/digest are preserved.
- The marker block had the same problem: frame2 built from the original
  producer (old challenge) would fail Accept under `restarted` even after
  D1 was fixed. The checkpoint assert comparing the reloaded journal
  trailer to frame-1 coverage/head passes only if frame2 never adopts, so
  its comparison target was stale once adoption works.
- **Decision (D2): full redesign, not re-labeling.** The restart section
  now drives a genuine renewal pair under the fresh challenge, adopts it
  to ready, builds the marker frame from a second renewal pair, and points
  the checkpoint at the last adopted frame. Rationale: the assert names
  (`..._bounded_calls_service_ready`, `..._marker_restored_adopts`) then
  stay TRUE by production-correct behavior instead of being renamed to
  describe a refusal. `Accept` was NOT loosened and the old challenge was
  NOT reused. The redesign's timing arithmetic is the delicate part and is
  documented in §3; it is unverifiable natively and must be confirmed by
  the Windows re-run.

### D3 — fixture defect: services restart helper mints an unreplayable stream

- Restart helper (`mt5/Tests/AZ03/ServiceRuntimeCases.mqh` ~lines 249–320)
  provisioned via `AZOperatingLoopProvision`, drove one legacy Loop pair
  through `CAZServiceLoop` Steps, returned home/binding/rows=1; the test
  deleted `journal.bin`, configured a new loop with a never-quoting fake
  source, and Stepped once. `Step` returns true even when
  `OperatingProducerStep` fails (it only sets `m_last_error`), so the
  step boolean is consistent with a failed restore; the two failing
  asserts require `ProducerConfigured()`, no lease, gap,
  journal-unverified false, and coverage rows == retained.
- The legacy pair stream (built by `TryOperatingAcquire`,
  `mt5/Include/AZ03/Services/Loop.mqh` ~line 353) is ONE batch of 6 records
  (quote, http, http, lease, quote, step). A single-batch `Advance` works
  even under D1, so D1 alone does not explain the services failures.
- First blocking failure on replay: cursor `FoldOne` http bracketing
  requires `before.observed_uptime_msc <= request_start_uptime_msc` and
  `request_end_uptime_msc <= after.observed_uptime_msc`. The fake transport
  (`mt5/Tests/AZ03/FakeTransport.mqh`, `CAZFakeTransport::Request`)
  hardcodes `start_msc=0, end_msc=1`, while the bracketing quotes carry
  real `GetTickCount64()` uptimes (large and positive). Any positive
  before-uptime exceeds request start 0, so the fold refuses with
  `operating_http_proof`. Writer `Begin` therefore fails,
  `ConfigureProducer` (`Loop.mqh` ~line 851, restore block ~lines 907–932)
  fails, `ProducerConfigured()` stays false, and both restart asserts fail.
  Neighboring asserts pass because none of them replays.
- Even with live request times, the legacy stream still cannot pass the
  cursor lease fold, by direct formula comparison (this is the proof the
  old expectation is wrong):
  - Cursor recomputes per-request digests (`AZClockPerRequestSampleDigest`
    with the http proof's own before-quote broker second, reparsed Date,
    duration; `AZClockAcquisitionQuoteDigest` with all four acquisition
    quote seconds in request order).
  - Legacy lease (`AZClockLeaseAcquire`,
    `mt5/Include/AZ03/Services/ClockEvidence.mqh` ~line 211) computes sample
    digests from Step server epochs (google sample uses Step-2 server
    `t0+1`, while both legacy http proofs carry the same before-quote at
    `t0`) and a 2-value quote digest (`before_epoch|after_epoch`). The
    google sample digest and quote digest therefore differ by construction.
  - Cursor `AZClockPairNormalizeAndFit` (`OperatingClock.mqh` ~line 1253)
    derives observed UTC from request midpoints and `pair_uptime`; the
    legacy lease uses `MathMin` of sample reference UTCs. With fake 0/1
    request windows and a real large `pair_uptime`, the normalized anchor
    diverges by thousands of seconds from the legacy observed UTC, so the
    lease-observed-UTC equality check also fails.
- **Fix direction (implemented):** the helper now provisions the home the
  same way but drives the pair through the NEW per-request
  `CAZClockProducer` (pair + seed + step → 1 row, 3 batches), keeping all
  production gates intact. Carried-OPEN for the service owner (see §7):
  the legacy `TryOperatingAcquire` minting path produces proof the current
  per-request cursor refuses; it should be retired or upgraded to mint
  replayable per-request proof. The restart test must not be used to claim
  legacy streams restore.

## 2. Per-failure disposition (all 11)

| # | Failure | Disposition |
|---|---------|-------------|
| 1 | `sectionB_timer_first_call_pending_not_adopted` | **Product defect fixed (D1).** First call is PENDING/waiting/sequence 0 by design; the fix makes later calls progress. Residual note: the exact failing conjunct on Windows (`timer_ok` vs status/reason) is undetermined from the journal — the re-run must confirm all conjuncts, since a `timer_ok` failure would be a separate Drive issue, not adoption. |
| 2 | `timer_replays_producer_frame` | **Product defect fixed (D1).** 3-batch frame adopts in 5 Timer calls (walk 3 + fold 3, last walk call also folds), within the 50-call loop. |
| 3 | `repeat_frame_idempotent` | **Product defect fixed (D1).** Repeat adoption is idempotent via RefreshService → phase-1 READY → no commit, sequence/digest unchanged. |
| 4 | `restart_requires_new_pair_and_preserves_mapping` | **Fixture fixed (D2 redesign).** Name/meaning kept; now true via the renewal pair (stale frame refused, sequence/digest preserved through the refusal). |
| 5 | `sectionB_restart_bounded_calls_service_ready` | **Fixture fixed (D2 redesign).** Ready via the new-pair frame in ~10 bounded calls (phase 1: 5, phase 2: 5); assert strengthened with sequence==2 and digest equality. |
| 6 | `sectionB_timer_marker_change_at_commit_refused` | **Fixture fixed (D2 redesign).** Marker frame rebuilt from a second renewal pair (pair-only, sequence 3); mid-replay marker swap now reaches the commit-time recheck and refuses with `operating_runtime_marker`, sequence stays 2. |
| 7 | `sectionB_timer_marker_restored_adopts` | **Fixture fixed (D2 redesign).** Restored adoption via a paced loop (50 ms/iteration) that spans the refusal detour + 1000 ms service throttle and still commits inside produced+3000 (see §3). |
| 8 | `checkpoint_commit_before_feed_watermark` | **Fixture fixed (D2 redesign).** Comparison target updated frame1 → frame3 (the last adopted frame); comparing against frame1 would now fail because the trailer holds the frame3 checkpoint. Assert name kept; meaning change stated here. |
| 9 | `sectionB_cursor_sliced_to_ready_exact` | **Product defect fixed (D1).** Fresh-cursor `Advance` loop over the 300-step coalesced stream now terminates (walk + fold, ~606 calls) instead of spinning the 100000-iteration guard; this also removes the suite-timeout mechanism. |
| 10 | `round18_restart_producer_restored_without_lease` | **Fixture fixed (D3).** Per-request helper stream restores via `ConfigureProducer`: `ProducerConfigured()` true, no lease, gap true, journal-unverified false. No cursor gate loosened. |
| 11 | `round18_restart_producer_coverage_preserved` | **Fixture fixed (D3).** Same helper: restored coverage rows == retained rows (1). |

## 3. Files changed, before/after behavior

### (a) `mt5/Include/AZ03/OperatingClock.mqh` — D1 product fix

- **Before:** `Advance` ran `BeginScratch(head)` on every call while
  unverified, resetting walk/pending/view state each call; multi-batch
  scratch replay returned PENDING forever.
- **After:** `Advance` runs `BeginScratch(head)` only when starting a fresh
  scratch replay — no target yet, or a new target:
  `if(!m_has_verified && (!m_has_target || !HeadEqual(head,m_target_head))) BeginScratch(head);`
  A continuing target skips the reset, so walk/pending/fold state persists
  across calls until READY/ERROR/new target. Verified cursors never enter
  the branch (unchanged: new-target walk reset keeps the verified view).
  After an ERROR, `Reset()` clears the target, so the next `Advance`
  starts fresh (unchanged). One batch walked or folded per call, ≤256
  records per call, PENDING confers no capability, ERROR discards cursor
  state — all preserved. `ResetAndVerify`, writer `BeginStep`/`Begin`,
  `TimerOperatingReplay`, and `RestoreViewFromCursor` callers are
  unaffected except that multi-batch `Advance` now terminates.
- **Also fixes (shared root cause, outside Item 2's list):** the
  clock_producer second-writer `Begin` timeout (writer `Begin` loop over
  multi-batch retained heads) and the services writer `Begin` in the
  restart restore. To be confirmed on the Windows re-run.

### (b) `mt5/Tests/AZ03/ClockIntegrationCases.mqh` — restart/marker rework

- **Restart block (replaces the stale-frame ready loop):**
  - *Before:* restarted controller looped Timer on the old frame expecting
    ready; it could only ever hit the phase-0 challenge refusal.
  - *After:* (i) a bounded stale loop (≤10 calls) asserts blocked /
    `operating_runtime_challenge` with sequence/digest preserved (new
    assert `sectionB_restart_stale_frame_challenge_refused`); (ii) the
    preserved-mapping assert is kept (moved earlier, same meaning);
    (iii) a renewal pair under the fresh challenge (re-`Configure` of the
    same producer — `Configure` never resets view/lease/group; renewal
    saves the old lease and installs the new one), with scripted quotes
    (servers 1767671997/1997/1998/2000, uptimes B0+3900/4100/5500/6700)
    and enclosed windows (cloudflare B0+3950/4050, google B0+5550/5650,
    same Date replies 00:59:56/57) giving observed UTC 1767661198 again
    (anchor 1767661198400); (iv) gap poll (server 1767672002, B0+7700)
    fails with the observation gap (outage preserved, never backfilled),
    seed (1767672000, B0+8700) commits, step (1767672001, B0+9700) adds
    the second row — coverage 1 → 2 rows, head sequence 20; (v) frame2
    (sequence 2, lease2, produced B0+9700, pair B0+6700) publishes, loads,
    and adopts in ~10 Timer calls (phase 1: 5, phase 2: 5).
- **Marker block (replaces polls-on-old-lease frame2):**
  - *Before:* frame2 built from the original producer's polls (old
    challenge, old lease) — unadoptable under `restarted` even after D1,
    and its timeline could never satisfy `Now` agreement (see below).
  - *After:* a second renewal pair under the same fresh challenge (quotes
    1767671997/1997/1999/2000, uptimes B0+9200/9400/11300/12100; windows
    B0+9250/9350 and B0+11400/11600; anchor 1767661198200 → observed
    1767661198 again; pair B0+12100) produces a **pair-only** frame3
    (sequence 3, coverage still 2 rows, head 27 records, produced =
    pair = B0+12100). A 150 ms post-publish settle puts the marker loop's
    phase-0 `Now` mid-window (agreement diff ~1850, not on the 2000
    boundary) and makes its first call service-due without a
    RefreshService. Marker swap at iteration 1 → commit-time refusal
    (`operating_runtime_marker`, sequence stays 2) in ~3 calls.
- **Why the marker frame needs its own pair (timing analysis):** the bound
  quote is fixed (server 1767672000, from `AZRiskFixture`), so `Now`
  agreement (|derived − quote_utc| ≤ 2000 ms, `OperatingClock.mqh` `Now`)
  holds only while (now − pair_uptime) ∈ [0, 4000] ms for observed 1198.
  The renewal pair (B0+6700) is already ~5000 ms behind the marker
  sequence's real time, and the 1001 ms service-refresh wait pushes any
  marker attempt past the window — so polls on the renewal lease can
  never produce an adoptable marker frame, with or without D1. The second
  pair re-anchors the window at marker time. `Accept`'s produced freshness
  (now − produced ≤ 3000) and `Now`'s 3000 ms last-check rule (a new pair
  resets `m_last_check` and clears an observed gap; a same-pair frame
  preserves them) are both satisfied by the new timeline: marker phase-0
  at (now − pair) ≈ 150, refusal at ~+250, restored commit at
  ~produced+1850.
- **Restored loop (pacing, not a guard change):** the refusal leaves
  phase 2 retained with a Reset cursor, so the first restored calls
  replay the frame3 head from scratch (13 calls: walk 7 + fold 6) and then
  fail `ProvesCoverageAdvance` (no accepted state) before a fresh phase-0
  attempt can run — and that fresh attempt needs the 1000 ms service
  throttle to elapse. A tight 50-iteration loop would exhaust itself
  spinning on not-due calls before the throttle elapses, while a 1001 ms
  RefreshService first would push the commit past produced+3000. Each
  restored-loop iteration therefore settles 50 ms in real time, so the
  loop spans the throttle boundary with margin (~33 iterations total)
  and commits at ~produced+1850. No throttle, freshness, or agreement
  constant was changed.
- **Checkpoint:** target retargeted frame1 → frame3 (see disposition 8).
- **D1 cursor regression:** fresh cursor over the 3-batch frame-1 head
  must reach READY in exactly 5 `Advance` calls (new assert
  `round20_item2_advance_scratch_multibatch_reaches_ready_in_five_calls`).
- **Item 1 untouched:** the `r20_*` candidate-mode asserts and all
  candidate-mode production code are unchanged.

### (c) `mt5/Tests/AZ03/ServiceRuntimeCases.mqh` — restart helper rework

- **Before:** `AZRound18RestartHome` drove a legacy Loop pair (single
  6-record batch, legacy-minted lease proof); the restart restore failed
  at the http fold (`operating_http_proof`) and would fail at the lease
  fold even with live windows (see D3). No asserts lived in the helper.
- **After:** two new services-local fakes (`CAZR18PairSource`, scripted
  server/uptime quotes; `CAZR18PairTransport`, windowed replies — the
  shared services fake transport cannot script windows) and a rewritten
  helper that decodes the provision map + policy back from the provision
  files (never rebuilt by hand, so the restart loop's policy reload sees
  the provision policy byte-for-byte and the lineage id matches), reads
  the provision challenge, configures a fresh writer (fresh home → `Begin`
  READY immediately), and drives a per-request `CAZClockProducer` pair +
  seed + step (quotes 1767671995900/10150/10950/198450 with uptimes
  9950/10150/10950/12500; windows 10000/10100 and 11000/11100; Dates
  00:59:56/57 → observed 1767661198, server 1767671998, pair 12500;
  seed 1767671999000/13500, step 1767672000000/14500; coverage 1 row,
  head sequence 10). The helper still keeps `CAZServiceProducer`
  provisioning (so `journal.bin` is created and the deletion assert still
  works) and still returns home/binding/rows; the restart block's asserts
  are unchanged in name and meaning. The local producer/store/writer are
  destroyed on return, so the journal session is released before deletion.
- **No new services asserts.** The two restart asserts now test the
  production restore path instead of an unreplayable legacy stream.

### (d) `mt5/Tests/AZ03/suites.json` — counts

- Before: total 3691; clock_integration 87, services 368, clock_producer
  85, controller 334.
- After: total **3699**; clock_integration **95**, services 368 (unchanged),
  clock_producer 85 (unchanged), controller 334 (unchanged).
- Arithmetic, stated exactly: Item 2 adds 9 net new native asserts in
  clock_integration (listed in §4). The registry's pre-change
  clock_integration count (87) already overstated the file's literal
  `AZAssert` count before this change (86, verified by token count;
  the file header's own methodology is "suites.json grows by exactly the
  number of AZAssert calls"). The after-count (95) is the exact literal
  count now, so the registry delta is +8 net (+9 new − 1 pre-existing
  overstatement). The Windows lane should reconcile the pre-existing
  off-by-one against the runner's executed count; it is not an Item 2
  change.

### (e) `tests/test_az03_native_clock_adoption.py` — Python regression test

- New test `test_round20_item2_scratch_advance_resumes_to_ready`: a fresh
  Python cursor driven ONLY by `advance()` over a multi-batch head must
  return PENDING first, then READY within a bounded loop, with coverage
  equal to the `reset_and_verify` replay. No Python mirror code changed:
  the mirror's `advance` already resumes mid-replay targets
  (`src/az03_native/clock_producer.py`, `advance` → `_process`, no reset
  on continuation) and therefore does not have the native D1 bug — which
  is why Python sectionB tests passed while native `Advance` failed. The
  Python restart test (`test_restart_requires_new_pair_and_preserves_mapping`)
  already encodes the D2 semantics (restarted runtime with a new challenge
  cannot Accept the old frame), so no mirror change was needed there
  either. `clock_producer.restore_from_coverage` and
  `clock_adoption.BoundedAdoption`/`timer_step` needed no alignment: the
  changed behavior is native-`Advance`-only, and the mirrors already
  implement the corrected semantics.

## 4. New/changed native asserts (all in clock_integration unless noted)

New (+9):

- `sectionB_restart_stale_frame_challenge_refused` — stale frame blocked
  with `operating_runtime_challenge`, sequence/digest preserved.
- `clockint_restart_challenge_read` — fresh challenge readable after
  restarted Init.
- `clockint_restart_renewal_pair_complete` — renewal pair calls/stages and
  total transport requests == 4.
- `clockint_restart_lease_fields` — lease2 observed 1767661198 / server
  1767672000 / pair B0+6700 / challenge2 consumer+nonce.
- `clockint_restart_renewal_coverage` — gap failed, seed committed without
  step, step committed, coverage 2 rows, head sequence 20.
- `clockint_restart_frame_published_load_operating` — frame2 published and
  loaded (sequence 2, coverage + head digest equal).
- `clockint_marker_pair_complete` — second renewal pair calls/stages,
  total requests == 6, lease3 fields (observed 1767661198 / server
  1767672000 / pair B0+12100 / challenge2).
- `clockint_marker_frame_published_load_operating` — frame3 published and
  loaded (sequence 3, coverage + head digest equal).
- `round20_item2_advance_scratch_multibatch_reaches_ready_in_five_calls` —
  D1 cursor regression (exactly 5 `Advance` calls to READY).

Changed, same count (5):

- `restart_requires_new_pair_and_preserves_mapping` — moved earlier
  (asserted right after the stale loop); meaning kept.
- `sectionB_restart_bounded_calls_service_ready` — strengthened: now also
  requires sequence == 2 and digest == frame2_digest.
- `sectionB_timer_marker_change_at_commit_refused` — sequence expectation
  1 → 2 (marker frame is now frame3, pre-marker state is frame2).
- `sectionB_timer_marker_restored_adopts` — adoption target 2/frame2 →
  3/frame3.
- `checkpoint_commit_before_feed_watermark` — comparison target frame1 →
  frame3 (see disposition 8).

Services: no new or changed asserts (helper-only change; the two restart
asserts keep name and meaning).

## 5. Diagnostics decision

**No new diagnostics were added.** Justification: (i) the D1 trace is
conclusive from code (reset-on-every-call → PENDING forever); (ii) the
existing service status/reason surface already discriminates the
candidate states (waiting/`operating_replay_pending` vs blocked/reason);
(iii) the residual `operating_head_digest` provenance question is best
settled by the Windows re-run's per-assert log (the new asserts
distinguish the Timer, restart, marker, and cursor stages), not by new
file logging. If the re-run still reports blocked/`operating_head_digest`
after this fix, that is a NEW defect in a non-Timer path and must be
diagnosed from the re-run log, not assumed here. Verified-coverage and
no-lease-on-restart semantics are intact: restored coverage is still
fully verified by the cursor, outage gaps are never backfilled (the
renewal gap poll fails and no row spans it), leases are never revived
(the restore holds no lease; each renewal installs a fresh lease), and
runtime anchors stay invalid until a fresh process/challenge pair
(the stale frame is refused, not grandfathered).

## 6. Focused Python + Ruff results

- `tests/test_az03_native_clock_adoption.py`: **41 passed** (includes the
  new `test_round20_item2_scratch_advance_resumes_to_ready`, verified
  individually: 1 passed, 40 deselected).
- `tests/test_az03_native_clock_producer.py` +
  `tests/test_az03_native_clock_producer_extra.py`: **36 passed**.
- Combined focused run: **77 passed, 0 failed, 0 skipped.**
- Ruff on the touched Python file
  (`tests/test_az03_native_clock_adoption.py`): **all checks passed**.
- NOT run: `tests/test_az03_mt5_clock_recovery.py` — collection fails on a
  pre-existing environmental error (missing `backtesting` module via the
  legacy `test_h1_m5` import chain), unrelated to this change. The full
  pytest suite was NOT run and is NOT claimed: it remains environmentally
  blocked on this partial tree (missing legacy `test_h1_m5` modules),
  per standing state; do not conflate that with Item 2 results.
- Secret scan of all changed files: no new secrets. The only
  secret-pattern hits are pre-existing (`private:` keywords; a
  pre-existing Telegram-rotation fixture line with a `<redacted>` token).
  All new values are synthetic fixture data (servers, uptimes, Date
  headers, service names); no bindings, journals, ledgers, accounts,
  credentials, keys, binaries, or `.tmp` content were written.

## 7. Limitations and carried-OPEN items (with owners)

- **All native cases NOT RUN here; compilation unproven here.** Every
  native assertion above is a code-reviewed prediction for the Windows
  re-run, not evidence. No release certification is claimed.
- **Windows re-run + proof revalidation (owner: Windows lane).** Must
  confirm: the 11 dispositions, the D1 5-call adoption, the renewal/marker
  timelines (especially the (now − pair) windows and the paced restored
  loop's ~33 iterations), the sliced-test termination, and the
  clock_producer second-writer timeout resolution (shared D1 root cause).
- **Residual `operating_head_digest` provenance (owner: Windows lane).**
  If the re-run still reports blocked/`operating_head_digest` anywhere
  after this fix, treat it as a new, separate defect and diagnose from
  the re-run's per-assert log; do not re-attribute it to D1.
- **First-call conjunct (owner: Windows lane, verification only).** The
  exact conjunct that failed `sectionB_timer_first_call_pending_not_adopted`
  on Windows is undetermined from the journal; the re-run must confirm
  all conjuncts (a `timer_ok` failure would be a separate Drive issue).
- **Legacy `TryOperatingAcquire` minting path (owner: service/design
  owner).** It produces proof the current per-request cursor refuses by
  construction (D3). Retire it or upgrade it to mint replayable
  per-request proof; do NOT loosen the cursor to accept it. The restart
  test no longer covers legacy streams.
- **Pre-existing OPEN items, unchanged by Item 2:** wrapped-head 768/48h
  decision (design owner); journal-absent acquisition RETAINED-OPEN
  (Windows lane — closure requires confirming on the real service host
  that the service home IS the EA owner directory); native ceremony/export
  gaps, Windows final closure, installer/monitor, operator
  Import/Commit, trust ceremony C1–C8, final freeze/review/certificate,
  and the user's Live decision (all still pending, not part of Item 2).
- **Overall status unchanged:** `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.
  Live stays disabled, production stays Observe-only.
