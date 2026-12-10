# ROUND20 Item 2 INDEPENDENT REVIEW — operating replay and restart

**Verdict: FAIL**

The FAIL is narrow and fixable without reworking the D1/D2/D3 logic:
the D1 product fix is correct, the D2 redesign is legitimate, and the
D3 helper is a legitimate test utility. The return is nevertheless not
acceptable as-is because (1) the suites registry repeats the exact
off-by-one trap fixed in ROUND16 P2P4 — `clock_integration` must be 96,
total 3700, not 95/3699 — and (2) no diagnostic distinguishes the
residual `operating_head_digest` provenance that the implementer
itself discloses as unresolved, while that code is shared by six
failure sites. Both are named as required changes in §9. Until they
are made, the Windows lane must not treat this return as registry- or
diagnostic-complete.

**All native cases are NOT RUN here and compilation is unproven here**
— code-level review only, not Windows/MT5 proof. No native case is
marked passed. Live stays disabled, production stays Observe-only.

## 0. Method and limits of this review

- Read first, in full: `round20-item2-report.md`. Every material claim
  below was then re-read in the changed files and, where countable,
  recomputed; nothing material is taken on the report's word.
- Tree: `~/workspace/az03/d4f497c/` only; older trees untouched.
  Changed files examined: `mt5/Include/AZ03/OperatingClock.mqh`,
  `mt5/Tests/AZ03/ClockIntegrationCases.mqh`,
  `mt5/Tests/AZ03/ServiceRuntimeCases.mqh`,
  `mt5/Tests/AZ03/suites.json`,
  `tests/test_az03_native_clock_adoption.py`.
- Two things this tree cannot prove, stated honestly rather than
  assumed: (a) the pre-fix `Advance` line is not verifiable from this
  tree (no `.git` metadata, no pre-Item-2 snapshot) — the D1 mechanism
  is verified from the current code structure plus the report's quoted
  line, not from a diff; (b) byte-identity of the Item 1 `r20_*`
  asserts against pre-Item-2 bytes is likewise unverifiable here —
  §8 records what *was* verified instead.
- Focused re-runs (§7) were executed by this reviewer, not copied
  from the report.

## 1. Diagnosis — D1 confirmed as a real defect; the manifest exclusion is incomplete

### 1.1 The PENDING-forever mechanism is real (CONFIRMED)

- `mt5/Include/AZ03/OperatingClock.mqh:1799-1805` — `BeginScratch`
  calls `ResetVerified` and then sets only target/scratch flags; it
  never sets `m_has_verified` (which becomes true only at READY).
- `mt5/Include/AZ03/OperatingClock.mqh:1402-1424` — `ResetVerified`
  clears the view rows/proofs/digests/lineages, groups, caches,
  the walk stack (`m_walk_records`, batch counts/names/shas,
  frontier), the pending queue (`m_pending_records`,
  `m_pending_batch_starts`), `m_pending_next_batch`,
  `m_pending_anchored`, and `m_has_verified`/`m_has_target`.
- Therefore, on the report's quoted pre-fix line
  (`if(!m_has_verified) BeginScratch(head);` on every call), every
  unverified `Advance` re-read only the target's last batch and
  returned PENDING: the walk never reached the first batch, anchoring
  never happened, folding never happened. Multi-batch scratch replay
  returns PENDING forever. Single-batch streams are unaffected (one
  call reads the only batch, reaches genesis, anchors, folds to READY
  in the same call) — consistent with the report's single-batch note.
- The report's call-count arithmetic for the Timer stream is also
  right: frame-1 head is 3 batches (pair 7 records, seed 1, step 2 =
  10 records), so a fixed scratch replay is walk-last, walk-middle,
  walk-first + fold-first, fold-second, fold-third + READY = 5 calls,
  within the 50-call Timer loop. The clock_producer second-writer
  timeout sharing this root cause (writer `Begin` loops `BeginStep`
  at `OperatingClock.mqh:2220`/`2225` with a 1,000,000 guard over
  `Advance` calls that never leave PENDING) is a sound inference
  from the same mechanism.

### 1.2 The manifest-verification exclusion is NOT fully closed (Important, see §6)

The implementer's argument — `VerifyHeadBasics` is shared with
`ResetAndVerify`, whose direct-use component tests are not in the
failure list — rules out a *universal* manifest defect. It does not
rule out a *Timer-path-only* manifest failure, for two code-grounded
reasons:

1. The component tests do not exercise the Timer path's head. They
   replay the producer's head directly (e.g.
   `clockint_chain_replay_verified`,
   `ClockIntegrationCases.mqh:618`), or they publish-and-load a frame
   and check only sequence, coverage equality and `last_digest`
   (`clockint_frame_published_load_operating`,
   `ClockIntegrationCases.mqh:331`) — never `VerifyHeadBasics` on the
   snapshot-loaded head. A corruption of the loaded head's manifest
   field (or of a `HeadEqual` field such as the retained counts)
   would pass those asserts and still fail Timer's `Advance`.
2. The V2 codec itself is structurally complete — fields plus
   `manifest_digest` at `OperatingClock.mqh:199-210`, wired through
   `AZServiceCodeV2` at `ServiceInputs.mqh:49-55` — so no codec bug
   is *evidenced*. But structural completeness is not the same as
   the cited component-test exclusion, and the report overstates the
   latter when it says snapshot corruption was "ruled out as the
   mechanism". It was not ruled out by those tests; at most it is
   unsupported by any positive codec evidence.

### 1.3 The residual discrepancy is fairly stated — and its disposition is insufficient

The implementer honestly discloses that PENDING-forever predicts
waiting/`operating_replay_pending` (`Controller.mqh:995`), not
blocked/`operating_head_digest` after 51 Timer calls, and that the
fold-end check can only run after all batches fold, which never
happens under D1. That disclosure is correct, and the report's
"re-run log must settle it" disposition is the wrong instrument,
because the label itself is ambiguous across six sites that all emit
the identical code `operating_head_digest`:

- `OperatingClock.mqh:939` — `AZOperatingDecodeProofHead`, manifest
  mismatch.
- `OperatingClock.mqh:1041` — `AZClockProofReplay`, manifest
  mismatch.
- `OperatingClock.mqh:1228` — legacy replay final check, chain-end
  mismatch.
- `OperatingClock.mqh:1725` — `VerifyHeadBasics`, manifest mismatch
  (the Timer-path first-call failure mode: ERROR → `Reset` →
  phase 0 again → ERROR, which would produce exactly
  blocked/`operating_head_digest`/sequence 0 across all 51 calls).
- `OperatingClock.mqh:1853` — `ResetAndVerify` final check,
  chain-end mismatch.
- `OperatingClock.mqh:1953` — `Advance` fold-end check, chain-end
  mismatch.

No second defect is *proven* from code in this review: the
Timer-path-only manifest failure in §1.2 is a live alternative, not
an identified defect, and I do not claim it. But because the D1
regression assert uses a direct producer head (not a
snapshot-loaded head), it can pass on Windows while Timer still
fails blocked/`operating_head_digest` — so the new asserts narrow
the question to the Timer path without settling manifest vs
chain-end within it. That is why the no-diagnostics decision fails
(§6) even though the D1 fix itself is required regardless.

## 2. D1 fix correctness — PASS

- `OperatingClock.mqh:1880-1881` — the guard is exactly
  `if(!m_has_verified && (!m_has_target || !HeadEqual(head,m_target_head))) BeginScratch(head);`.
  Continuing a target skips the reset, so walk/pending/fold state
  persists across calls until READY/ERROR/new target. All four paths
  check out:
  - Fresh target (no target yet): guard true → `BeginScratch`. ✓
  - New target while unverified: `HeadEqual` false → `BeginScratch`
    restart. ✓
  - Already verified, same head: `Advance` returns READY immediately
    at `OperatingClock.mqh:1861` before the guard. ✓
  - Already verified, new target: guard skipped; the new-target
    branch at `OperatingClock.mqh:1882-1890` clears walk/pending
    only and preserves the verified view. ✓
  - After ERROR: `Reset()` clears the target
    (`OperatingClock.mqh:1795`), so the next `Advance` starts fresh.
    No caller was found to depend on the old every-call reset as an
    error-recovery path: Timer resets on ERROR (`Controller.mqh:864`,
    `:871`, `:886`, `:917`, `:919`, `:924`), writer `BeginStep`
    resets on ERROR (`OperatingClock.mqh:2228`), Loop's restore
    cursor is fresh per `ConfigureProducer` and discarded on
    non-READY (`Services/Loop.mqh:925-932`), the provisioning
    Confirm cursor is fresh per call and discarded on failure
    (`ClockProvisioning.mqh:444-449`), and every test drive loop
    iterates only while PENDING. No retry path relied on re-scratch.
- No guard is loosened by the edit: one batch walked or folded per
  call, ≤256 records per call, PENDING confers no capability, ERROR
  discards cursor state — all preserved in the surrounding `Advance`
  code. The non-scratch verified-prefix restart at
  `OperatingClock.mqh:1931` (`BeginScratch` + PENDING) is unchanged
  pre-existing behavior, not a D1 regression.
- The D1 regression assert is a genuine multi-batch test, not a
  trivial one: `ClockIntegrationCases.mqh:564`
  (`round20_item2_advance_scratch_multibatch_reaches_ready_in_five_calls`)
  drives a fresh cursor over the 3-batch, 10-record frame-1 head and
  requires exactly 5 calls to READY — the traced walk/fold sequence
  of §1.1. Under the bug it could never reach READY at any call
  count, so the assert discriminates the defect rather than
  restating it.

## 3. D2 redesign scrutiny — legitimate, with one timing fragility

Each reworked fixture still tests what its name promises; the hard
paths are not dodged, they are made reachable by production-correct
means (`Accept` was not loosened, the old challenge was not reused):

| Assert | Verdict |
|---|---|
| `sectionB_restart_stale_frame_challenge_refused` (`ClockIntegrationCases.mqh:381`) | GENUINE. Bounded ≤10-call loop requires health blocked + reason exactly `operating_runtime_challenge` with sequence 1 and frame-1 digest preserved. The challenge check precedes freshness in `Accept` (`OperatingClock.mqh:487-494`), so the reason is robust even though frame 1 is already freshness-expired by restart time. |
| `restart_requires_new_pair_and_preserves_mapping` (`ClockIntegrationCases.mqh:382`) | KEPT, meaning preserved. Moved earlier (asserted right after the stale loop); the "requires new pair" half is then proven by the renewal adoption below, not merely asserted. |
| `sectionB_restart_bounded_calls_service_ready` (`ClockIntegrationCases.mqh:445`) | STRENGTHENED, not weakened. Now also requires sequence == 2 and digest == frame-2 digest, and the loop breaks on a failed Timer call instead of spinning past it. Phase accounting (phase 1: 5 calls over the frame-1 head from a fresh cursor; phase 2: 5 calls over the 3 new batches from the verified prefix) is consistent with the idempotent-READY shortcut at `OperatingClock.mqh:1861` — phase 1 is a full 5-call walk only because the restarted cursor is fresh. |
| `sectionB_timer_marker_change_at_commit_refused` (`ClockIntegrationCases.mqh:511`) | GENUINE, and marker refusal is still reachable, not merely asserted on a rebuilt frame. The swap happens at iteration 1, mid-attempt; the loop requires blocked + `operating_runtime_marker` with sequence staying 2. Refusal in ~2–3 Timer calls is consistent with phase 1 collapsing to one call via the verified-head shortcut (cursor already verified at frame 2) plus one phase-2 call to the commit-time recheck (`Controller.mqh:917`). |
| `sectionB_timer_marker_restored_adopts` (`ClockIntegrationCases.mqh:535`) | GENUINE target (sequence 3 + frame-3 digest, ≤50 calls). See timing fragility below. |
| `checkpoint_commit_before_feed_watermark` (`ClockIntegrationCases.mqh:550`) | RETARGET JUSTIFIED, not goalpost-moving. The assert's meaning is "the last adopted checkpoint is durable in the journal before any feed step"; after D2 the last adoption is frame 3, whose commit overwrote the trailer (sequence 3 > 2, `Controller.mqh:924-930` path), so comparing against frame 1 would be wrong, not stricter. The code comment states the retarget explicitly. |

Renewal/marker arithmetic was spot-checked, not assumed: renewal
windows (3950/4050, 5550/5650, pair 6700) give normalized-anchor
disagreement 600 ms; marker windows (9250/9350, 11400/11600, pair
12100) give 1200 ms — both ≤2000 ms with the same observed second
1767661198. Renewal gap/seed/step arithmetic holds (gap poll fails
on anchor disagreement >2000 ms via `Poll`, `ClockProducer.mqh:387`,
entering gap without committing; seed commits 1 record; step commits
2 records; head 10 → 20; marker pair adds 7 records, head 20 → 27,
coverage stays 2 rows). The final acquisition-quote predictions sit
exactly at the 2000 ms boundary for the last quote of each pair
(renewal and marker) — passing under `<=2000`, but with zero margin
on that one quote; this is inherent to integer-second fixture
arithmetic, not a defect, and is noted for the Windows lane.

Timing fragility (Important, §9): the paced restored loop
(`ClockIntegrationCases.mqh:521-534`, 50 ms settle per non-adopted
iteration) is coherent — ~20 not-due iterations to cross the 1000 ms
service throttle, ~11 phase-1 calls over the frame-2 head from the
Reset cursor, 1 phase-2 call, commit at ~produced+1850 against the
3000 ms freshness budget — but its slack is only ~1150 ms spread
over ~32 Timer calls (~36 ms/call of latency budget), and the 50 ms
settles are charged even on phase-1/phase-2 stepping iterations
where they buy nothing. On a slow Windows run this can push the
commit past produced+3000, after which frame 3 can never adopt
(`Accept` freshness, `OperatingClock.mqh:492`). The loop is fail-
closed if that happens (the assert fails, it does not mask), but
the Windows lane must confirm the timing rather than assume it; if
it fails, the fix is to settle only while no replay progress is
being made, never to loosen a freshness/agreement constant.

## 4. D3 services fix — legitimate utility, narrowed production scope

- The helper is a legitimate test utility, not a production change
  and not a gate bypass: `ServiceRuntimeCases.mqh:240-350` adds two
  services-local fakes (`CAZR18PairSource`, `CAZR18PairTransport`)
  and rewrites `AZRound18RestartHome` with no asserts inside it; no
  production file is touched by D3, and no cursor gate is loosened.
  The windowed transport is justified — the shared fake transport
  hardcodes `start_msc=0, end_msc=1`
  (`FakeTransport.mqh:28`), which can never be bracketed by
  real-uptime quotes under the fold check at
  `OperatingClock.mqh:1534`.
- Restored-rows equality is genuinely asserted:
  `ServiceRuntimeCases.mqh:404` requires `r18_cov_ok` and
  `ArraySize(r18_cov.rows)==r18_retained_rows`, where the retained
  count (1) is produced by the helper itself from its own coverage
  (`ServiceRuntimeCases.mqh:348-350`: pair 7 + seed 1 + step 2 = 10
  records, 1 row) — not hand-written to match.
- No-lease-on-restart semantics are preserved:
  `ServiceRuntimeCases.mqh:403` requires `ProducerConfigured()`,
  `!ProducerHasLease()`, `ProducerGap()`, and
  `!OperatingPolicyJournalVerified()`; the restore path restores
  the view directly from the cursor's verified coverage
  (`Services/Loop.mqh:907-932`) and refuses if a lease exists, and
  the never-quoting restart source establishes no pair. The journal
  release claim is sound: `CAZJournal`'s destructor closes its
  handle (`Journal.mqh:126`, `:149`), and the handle denies deletion
  while held (`Journal.mqh:22-23`), so deleting `journal.bin` after
  the helper returns is the correct sequencing.
- The D3 diagnosis itself was verified at its first blocking
  failure: the legacy Loop pair stream (single 6-record batch,
  `Services/Loop.mqh:353` and following) fails the cursor http fold
  at `OperatingClock.mqh:1534` under the 0/1 fake windows, before
  any lease-fold question arises. The deeper lease-digest/anchor
  argument was not independently recomputed in full, but it is not
  needed to explain the services failures.
- Scope narrowing, disclosed by the implementer and carried as an
  Important limitation: production Loop Step mints pairs via
  `TryOperatingAcquire` (`Services/Loop.mqh:1514`), not via
  `CAZClockProducer`. The two restart asserts therefore now prove
  restore for the per-request minting path only. The production
  minting path's retained stream remains unreplayable by
  construction, and the restart asserts must not be reported as
  proving production service restart until `TryOperatingAcquire`
  is retired or upgraded (service/design owner, carried-OPEN from
  the implementer's report §7 — this review endorses that
  ownership, and does not accept a cursor loosening as the remedy).

## 5. Suites arithmetic — RECOMPUTED, implementer wrong (Critical)

Method: comment-stripped `AZAssert(` occurrences (block comments
and `//` comments removed; the file header's own comment mentions
of `AZAssert` excluded). `AZAssert(` raw and comment-stripped
counts agree for the integration file (95).

| Item | Value |
|---|---|
| `ClockIntegrationCases.mqh` literal now | **95** |
| `suites.json` `clock_integration` now | **95** |
| Correct registry under literal+1 harness convention | **96** |
| `suites.json` total now | **3699** |
| Correct total | **3700** |
| Pre-change literal (Item 1 review: "86 literals → 87 cases"; also 95 − 9 new) | **86** |
| Pre-change registry | **87 = 86 + 1, correct, NOT an overstatement** |

The implementer's §4(d) premise is false, and it is the exact
ROUND16 P2P4 trap: 86 literal + 1 harness = 87 was already correct,
so adding 9 new asserts gives 95 literal + 1 harness = **96**, and
the total moves 3691 → **3700** (not 3699). The convention is
corroborated inside this same tree by the untouched clock suites:
`ClockProducerCases.mqh` 84 literal → registry 85, and
`ClockProvisioningCases.mqh` 80 literal → registry 81.

- The 9 new asserts each occur exactly once by name:
  `sectionB_restart_stale_frame_challenge_refused`,
  `clockint_restart_challenge_read`,
  `clockint_restart_renewal_pair_complete`,
  `clockint_restart_lease_fields`,
  `clockint_restart_renewal_coverage`,
  `clockint_restart_frame_published_load_operating`,
  `clockint_marker_pair_complete`,
  `clockint_marker_frame_published_load_operating`,
  `round20_item2_advance_scratch_multibatch_reaches_ready_in_five_calls`.
- The 5 changed asserts each occur exactly once, so the net delta
  is exactly +9 with no silent deletion:
  `restart_requires_new_pair_and_preserves_mapping`,
  `sectionB_restart_bounded_calls_service_ready`,
  `sectionB_timer_marker_change_at_commit_refused`,
  `sectionB_timer_marker_restored_adopts`,
  `checkpoint_commit_before_feed_watermark`.
- Services: `ServiceRuntimeCases.mqh` alone has 171
  comment-stripped `AZAssert(` occurrences, which is a single-file
  count, not the services suite total (the suite aggregates several
  files); 368 unchanged is consistent with 0 new services asserts
  (no new assert name appears in that file, and the two restart
  asserts are unchanged in name and meaning). No other suite value
  was silently changed: against the `d4f497c` baseline registry,
  only `services` (357 → 368, Item 1) and `clock_integration`
  (84 → 95, Items 1+2) differ; every other suite matches the
  baseline exactly.

## 6. No-diagnostics decision — NOT ACCEPTED as it stands (Important)

The implementer added no diagnostics, claiming status/reason already
discriminate. That claim is true for waiting vs blocked, and false
for the question that actually remains open: manifest mismatch vs
chain-end mismatch share the single code `operating_head_digest`
at six sites (§1.3), so the Windows re-run's per-assert log cannot
settle the residual provenance from health status/reason alone, and
the stage-discriminating asserts narrow it only to the Timer path.
The ROUND20 handoff expressly invited bounded, nonsecret diagnostics
around writer Begin / replay / RestoreView "if needed" — this
residual discrepancy is the case where they are needed. Required
action is in §9. No new diagnostic may log payloads, bindings,
accounts, keys, or digests beyond the stage/error/batch-position
tuple specified there.

## 7. Focused re-run — matches the report (re-run by this reviewer)

All with `PYTHONPATH=src`, in `~/workspace/az03/d4f497c/`:

- `tests/test_az03_native_clock_adoption.py`: **41 passed, 0 failed,
  0 skipped** (includes the new
  `test_round20_item2_scratch_advance_resumes_to_ready`, verified
  individually: 1 passed).
- `tests/test_az03_native_clock_producer.py` +
  `tests/test_az03_native_clock_producer_extra.py`: **36 passed,
  0 failed, 0 skipped**.
- Combined focused run: **77 passed, 0 failed, 0 skipped** — matches
  the report exactly.
- Scoped Ruff (`python -m ruff check
  tests/test_az03_native_clock_adoption.py`): **all checks passed**.
  (`ruff` binary not on PATH; the module invocation is the valid
  scoped check.)
- Exclusion confirmed environmental: `tests/test_az03_mt5_clock_recovery.py`
  fails at collection with `ModuleNotFoundError: No module named
  'backtesting'` via the legacy `test_h1_m5` import chain
  (`test_shared_source_m5_protection` → `test_h1_m5_account` →
  `test_h1_m5_management` → `indicators.research` →
  `indicators.strategies`), unrelated to any Item 2 file. The full
  pytest suite was not run and is not claimed here.
- The new Python test is weaker than the native assert and is
  recorded as such (Minor, §10): it requires first call PENDING,
  final call READY within 20 calls, and coverage equal to
  `reset_and_verify` replay — it does discriminate resume-vs-
  restart (a restarting mirror would stay PENDING for all 20 calls),
  but it does not pin the exact 5-call count the native assert
  pins. The mirror already implemented resume semantics, so this
  test pins a contract rather than reproducing the native bug; that
  matches the report's statement and is acceptable.

## 8. Guard audit, Item 1 separation, privacy

- No loosened guard found in the changed files. Verified intact in
  the current code: 258 bound (`OperatingClock.mqh:53`, `:2011`
  area and store capacity checks), 600/300/3000 policy limits
  (`OperatingClock.mqh:629-630`, `:492`, `:533-534`), 2000 ms
  agreement (`OperatingClock.mqh:567`, `:1259`, `:1278`, `:1285`),
  `release_producer_unavailable` (`Controller.mqh:465`),
  Tester-only EffectiveLive gating (`Controller.mqh:188`,
  `:253`, `:337`, `:386-387` and `Activation.mqh:9`), 1 GiB /
  1048576-record / 256-record batch bounds
  (`OperatingClock.mqh:1726-1727`, `:1042-1043`, batch-size checks).
  The D1 edit touches only the `BeginScratch` guard condition
  (`OperatingClock.mqh:1880-1881`); the fixture timing values
  (150 ms settle, 50 ms pacing) are test waits, not guard changes.
- No Item 1 production file carries an Item 2 marker: a search for
  "ROUND20 Item 2" over `mt5/` and `tests/` (excluding this review
  and the Item 2 report) hits only `OperatingClock.mqh`,
  `ClockIntegrationCases.mqh`, `ServiceRuntimeCases.mqh`, and
  `test_az03_native_clock_adoption.py`. Item 1 asserts remain
  present: 3 `round20_candidate_*` asserts in
  `ClockIntegrationCases.mqh:1444-1448` and the Item 1 asserts in
  `ServiceRuntimeCases.mqh`. Byte-identity against pre-Item-2 bytes
  cannot be proven from this tree (§0) and is not claimed.
- No diagnostics were added, confirmed: `OperatingClock.mqh`
  contains no `PrintFormat`; the `PrintFormat` lines in
  `ClockIntegrationCases.mqh` are pre-existing failure prints
  (e.g. `:355` Timer failure print), not new Item 2 diagnostics.
- No private content found in the changed files by pattern scan
  (no credential/key/token material; new values are synthetic
  fixture servers, uptimes, Date headers, and service names).
  The `__pycache__` directory created by this reviewer's pytest runs
  was removed afterwards.

## 9. Required actions — what the fix worker must change (FAIL items)

1. **Suites registry (Critical).** In
   `mt5/Tests/AZ03/suites.json`, set `clock_integration` from 95
   to **96** and the file total from 3699 to **3700**. Change no
   other suite value. In `round20-item2-report.md` §4(d), delete
   the "pre-existing +1 overstatement" premise and replace it with:
   pre-change 86 literal + 1 harness = 87 (correct); new 95 literal
   + 1 harness = 96; total 3691 + 9 = 3700.
2. **Bounded nonsecret diagnostic (Important, before the Windows
   re-run).** Add a single bounded diagnostic on the `Advance`
   ERROR path (and, if cheaper, at the `TimerOperatingReplay`
   ERROR return) that logs only: a stage tag distinguishing
   manifest-mismatch from chain-end-mismatch from fold error, the
   error code, and the walk/batch position (batches walked,
   pending batch index). Log no payload bytes, no binding/account
   data, no keys, and no digest values beyond what the stage tag
   already implies. The Windows lane must then report, per failing
   Timer assert, which stage tag fired — that, and only that,
   settles the §1.3 residual. Do not "fix" the residual by
   splitting the shared `operating_head_digest` code across
   production refusal sites without a separate design decision;
   a diagnostic print is the bounded change, a code split is not.
3. **Re-verify after (1)–(2) only.** Re-run the §7 focused set and
   re-count the integration literals (must still be 95) and the
   registry sum (must be 3700). No source, fixture, or guard change
   is required by this review beyond (1) and (2); in particular,
   do not loosen any guard, do not revive the legacy stream by
   loosening the cursor, and do not re-label the D2/D3 asserts.

Carried-OPEN (not FAIL items, owned elsewhere): production
`TryOperatingAcquire` retirement/upgrade (§4); restored-loop timing
confirmation on Windows (§3); wrapped-head 768/48h decision,
native ceremony/export gaps, Windows final closure, installer/
monitor, operator Import/Commit, trust ceremony C1–C8, final
freeze/review/certificate, and the user's Live decision — all still
pending, none part of Item 2.

## 10. Findings summary

- **Critical (1):** C1 — suites registry off by one:
  `clock_integration` 95, must be 96; total 3699, must be 3700
  (§5, §9 item 1).
- **Important (3):**
  - I1 — manifest-exclusion argument incomplete and residual
    `operating_head_digest` provenance unsettleable from current
    outputs; bounded diagnostic owed before the Windows re-run
    (§1.2, §1.3, §6, §9 item 2).
  - I2 — D3 restart asserts no longer cover the production minting
    path (`TryOperatingAcquire`, `Services/Loop.mqh:1514`); must
    not be reported as production restart proven (§4).
  - I3 — restored-loop timing fragility: ~1150 ms slack to the
    3000 ms freshness budget; Windows must confirm, and any timing
    failure is fixed by settling only while no replay progress is
    made, never by loosening a constant (§3).
- **Minor (3):**
  - M1 — Report §1 wording "fold third + READY + commit"
    overstates `Advance`: READY is verified, not committed
    authority; the journal commit happens in Timer, not in the
    cursor.
  - M2 — Report §3 restored-loop "13 calls: walk 7 + fold 6"
    describes a direct scratch over the frame-3 head, not the actual
    Timer path (phase 1: 11 calls over the frame-2 head from the
    Reset cursor + phase 2: 1 call = 12); the ~33-iteration loop
    total still holds because of not-due spinning. Correct the
    mechanism description; the loop bound (50) covers both counts.
  - M3 — New Python test pins resume-within-20, not the exact
    5-call count of the native assert (§7). Acceptable as a mirror
    contract; do not cite it as the 5-call proof.

Overall status unchanged by this review:
`CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`. Live disabled,
production Observe-only. The 11 Item 2 dispositions are
code-plausible as redesigned, but the return is FAIL until §9
items 1–2 are made and re-verified, and every native assertion in
it remains Windows-pending.
