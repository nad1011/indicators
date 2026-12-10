# ROUND20 Item 2 FIX report — FAIL review remediation (fix-only, no D1/D2/D3 rework)

- Base: local tree `~/workspace/az03/d4f497c/` only; older trees untouched.
- Source review: `round20-item2-review.md` (FAIL) and `round20-item2-report.md`
  (implementer report). This note fixes only what the review required plus
  the brief's minors. It does NOT rewrite the implementer report's history:
  wording corrections to that report are stated here (§5), not edited into it.
- **D1/D2/D3 logic was NOT reworked.** The D1 `Advance` guard, the D2
  redesign asserts and the D3 helper are unchanged in meaning; the D1
  regression assert (`round20_item2_advance_scratch_multibatch_reaches_ready_in_five_calls`,
  exactly 5 calls) and both D3 restart asserts are still present verbatim
  (verified by grep, §7). The only production-file changes are the I1
  diagnostic prints (§2), which change no gate, error code, return value
  or state transition. **All native cases remain NOT RUN** on this Linux
  machine (no MT5/MetaEditor/PowerShell/Wine/runner/private state) and
  compilation is unproven here. Nothing below is Windows/MT5 proof or
  release certification.
- Hard rules honored: no push, no Live enablement, no production EA attach,
  no migration commit (Observe-only), no real Telegram send, no guard
  loosened, no private content in any file written, no native case marked
  passed. Status unchanged: `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.

## 1. CRITICAL — suites registry off by one: CORRECTED

Recount method (same as the review): comment-stripped `AZAssert(`
occurrences (block comments and `//` comments removed). Recomputed in
this fix, after all changes below:

| File | Literal AZAssert (raw = stripped) |
|---|---|
| `ClockIntegrationCases.mqh` | **95** (unchanged by this fix: no integration assert added or removed) |
| `ClockProducerCases.mqh` | 84 |
| `ClockProvisioningCases.mqh` | 80 |
| `ServiceRuntimeCases.mqh` | **175** (was 171; +4 from the I2 asserts in §3) |

The review's correction is confirmed and the implementer's premise is
withdrawn: pre-change 86 literal + 1 harness = 87 was correct, not an
overstatement (corroborated in-tree by the untouched clock suites:
producer 84 literal → registry 85, provisioning 80 literal → registry
81). Therefore:

- `mt5/Tests/AZ03/suites.json` `clock_integration`: **95 → 96**
  (95 literal + 1 harness).
- `mt5/Tests/AZ03/suites.json` `services`: **368 → 372**. The services
  suite aggregates several files, so its harness is already inside the
  368; the delta is exactly the +4 new literals in
  `ServiceRuntimeCases.mqh` (171 → 175), not +4 plus another harness.
- **Total: 3699 → 3700 (clock fix) → 3704 (with I2).** Every other suite
  value is unchanged (controller 334, clock_producer 85,
  clock_provisioning 81, and all remaining suites as before); the total
  was recomputed from the file with a script, not hand-added.

## 2. IMPORTANT I1 — residual `operating_head_digest` provenance: bounded diagnostic ADDED

### 2.1 Why test-side placement alone is not honest

The review's point stands: health status/reason expose only the shared
code `operating_head_digest`, and the Timer path's cursor is private to
the Controller, so a test-side print of status/reason/sequence could
only repeat what the re-run log already shows. It cannot say which of
the six emitting sites fired. The stage information exists only inside
`Advance` (manifest gate vs fold-end check) and inside
`TimerOperatingReplay` (phase 1 committed-head replay vs phase 2
staged-head replay). The diagnostic therefore lives in production code
as print-only statements, justified line by line in §2.2. No
production semantics, gate, error code or return value is changed:
each print sits immediately beside an existing `SetError`/error-return
that already ran, and no print is on a PENDING or success path.

### 2.2 Where placed and what it outputs (stage + code + sequence only)

Three prints, all in the ERROR path only (one line per site per ERROR
call, so a 51-call Timer block produces at most 51 lines per site,
only while it is actually failing):

1. `mt5/Include/AZ03/OperatingClock.mqh`, `CAZClockReplayCursor::Advance`,
   `VerifyHeadBasics` failure branch (the Advance manifest gate):
   `AZ03 replay diagnostic stage=advance_manifest code=%s
   head_seq=%I64d walked_batches=%d pending_batch=%d` — printed only
   when `error.code=="operating_head_digest"`. Fields: stage tag,
   error code, the head's last sequence, walked-batch count,
   pending-batch index.
2. Same file, `Advance` fold-end check (the chain-end check, after all
   batches fold):
   `AZ03 replay diagnostic stage=advance_chain_end code=%s
   head_seq=%I64d walked_batches=%d pending_batch=%d` with the code
   fixed to `operating_head_digest` and the head sequence taken from
   `m_target_head`. Fields as in (1).
3. `mt5/Include/AZ03/Controller.mqh`, `TimerOperatingReplay`, ERROR
   branch from `Advance`: the phase is captured into
   `replay_phase_before` BEFORE the `Advance` call (the branch itself
   resets `m_replay_phase` to 0), then
   `AZ03 replay diagnostic stage=timer_advance_error phase=%d code=%s
   staged_seq=%I64d committed_seq=%I64d` — phase (1 or 2), error code,
   staged-frame sequence, committed-head last sequence.

Never logged: payload bytes, digests (no digest value appears in any
format argument), bindings, paths, accounts, keys, nonces, challenges
or any private value. Sequence numbers and batch counts are the only
numerics, and they are fixture/service sequencing, not secrets.

### 2.3 What it discriminates (Windows re-run reading guide)

| Log pattern on a blocked Timer assert | Conclusion |
|---|---|
| `advance_manifest` present | Manifest mismatch in `Advance`'s head gate — the Timer-path-only manifest failure (§2.4) is the mechanism. |
| `advance_chain_end` present, no `advance_manifest` | Chain-end mismatch after all batches folded — the replay chain does not end at the head. |
| `timer_advance_error` present, neither Advance line present | The `operating_head_digest` came from outside `Advance` on the Timer path (snapshot-load decode, phase-0/phase-1 proof stage, or `ProvesCoverageAdvance` surroundings) — report the phase value with it. |
| `timer_advance_error phase=1` vs `phase=2` | Committed-head replay vs staged-head replay, respectively. |

### 2.4 Manifest-exclusion argument: corrected and completed

The implementer report's claim that snapshot corruption was "ruled out
as the mechanism" is corrected here (the report file itself is not
rewritten): it was NOT ruled out by the cited component tests. Those
tests replay a producer head directly or publish-and-load a frame and
check only sequence, coverage equality and `last_digest` — they never
run `VerifyHeadBasics` on a snapshot-loaded head, so a corruption of
the loaded head's manifest field (or of a `HeadEqual` field such as a
retained count) would pass them and still fail Timer's `Advance`.
What IS true, and is retained: the V2 codec is structurally complete
(fields plus `manifest_digest` in `OperatingClock.mqh:199-210`, wired
through `AZServiceCodeV2` in `ServiceInputs.mqh:49-55`), so no codec
bug is evidenced — but structural completeness is not an exclusion.
The Timer-path-only manifest failure therefore remains a live
alternative, not an identified defect, and §2.3 is the instrument
that settles it on the re-run: the Windows lane must report, per
failing Timer assert, which stage tag fired. The D1 fix remains
required regardless (PENDING-forever blocks all multi-batch scratch
replay with or without a manifest defect).

## 3. IMPORTANT I2 — D3 coverage gap: production minting-path coverage ADDED

The D3 restart asserts prove restore for the per-request
`CAZClockProducer` path only. Production Loop Step mints pairs via
`TryOperatingAcquire` (`Services/Loop.mqh:1514`), and that path is now
covered — as a pinned fail-closed outcome, not as a restore claim,
because the legacy stream cannot restore under the current gates and
no gate was loosened to make it do so.

New helper (no asserts inside, following the D3 convention),
`ServiceRuntimeCases.mqh`: `AZRound20LegacyRestartHome` provisions a
fresh home (magic `9836`, unused elsewhere in these cases, so the
home cannot collide with the 9817/9818/9819/9821 homes) and drives
one legacy Loop pair through it exactly as the pre-D3 setup did
(first sample Step with `01:00:00` headers, pair Step with `01:00:01`
headers, bound quotes at `t0`/`t0+1`). It returns false unless the
pair publishes a frame with lease id
`az03-clock-lease-<utc0>-policy-1`, exactly 1 coverage row, head
last sequence 6 and `OperatingLeaseValid()`. The minting loop and its
producer are destroyed on return, releasing the journal session, so
the caller can delete `journal.bin`.

Four new asserts in `AZOperatingLoopCases`, after the r18 restart block:

- `round20_legacy_restart_home_provisioned` — helper succeeds and
  retained rows == 1 (the `TryOperatingAcquire` mint itself).
- `round20_legacy_restart_journal_absent_home` — `journal.bin`
  deleted and absent (same pattern as the r18 block, so the
  journal-tip branch in `ConfigureProducer` cannot mask the replay
  refusal).
- `round20_legacy_restart_loop_configured` — a new loop with the
  never-quoting observation source configures on the legacy home.
- `round20_legacy_restart_producer_not_restored` — the core assert:
  restart Step returns true (Step only records `m_last_error` on a
  failed producer step; the Step boolean is NOT the refusal signal)
  AND `ProducerConfigured()==false` AND
  `LastError()=="operating_http_proof"` AND `ProducerCoverage()`
  fails. Mechanism, traced in code: the writer `Begin` replays the
  single 6-record batch; the http fold refuses because the stored
  proofs carry the shared fake transport's hardcoded 0/1 request
  windows while the bracketing quotes carry real uptimes, so
  `before.observed_uptime_msc > request_start_uptime_msc` fails the
  enclosure check at `OperatingClock.mqh:1534` (fold code). The
  lease-fold mismatch documented in D3 would be the next refusal
  even with live windows, but it is not reached here.

No existing assert was weakened or changed: both r18 restart asserts
keep name and meaning (verified present, §7), and the production
minting path (`TryOperatingAcquire`) is untouched. The restart
asserts as a whole must still not be reported as proving production
service restart until `TryOperatingAcquire` is retired or upgraded
(service/design owner, carried-OPEN).

## 4. IMPORTANT I3 — restored-loop timing fragility: DE-FRAGILIZED

The restored loop in `ClockIntegrationCases.mqh`
(`sectionB_timer_marker_restored_adopts`) no longer settles 50 ms on
every non-adopted iteration. It now settles 50 ms ONLY while the
service component is NOT reporting `waiting`:

- While no replay is in progress (service still `blocked` on the
  marker refusal, or a fresh attempt was discarded as blocked), the
  call did nothing towards adoption — settling spans the 1000 ms
  service throttle exactly as before, and a discarded attempt still
  gets a fresh throttle window on retry.
- Once a Timer call reports `waiting` (`operating_replay_pending`),
  replay is stepping: pending steps run on every Timer call even
  while the refresh is throttled (`Controller.mqh:941`), so settling
  there bought nothing and only burned freshness budget.

What the test asserts is unchanged (same assert name, same 50-call
bound, same sequence-3/frame-3-digest target); only the pacing
changed. The phase accounting is now: ~20 not-due spinning
iterations to cross the throttle, then 11 phase-1 stepping calls
over the frame-2 head from the Reset cursor plus 1 phase-2 call
(12 stepping calls, unpaced). Expected commit moves from
~produced+1850 to ~produced+1150–1200, so slack to the 3000 ms
produced-freshness budget grows from ~1150 ms to ~1800 ms. The
3000 ms budget itself, and every throttle/freshness/agreement
constant, is untouched. Failure mode if the budget is ever exceeded
despite this: `Accept` freshness refuses the frame, the assert fails
fail-closed (it does not mask), and the Windows lane must report
the commit-time offset — the fix then is still never to loosen a
constant, but to reduce pre-start waiting further.

## 5. MINORS — disposition

- **M1 ("READY + commit" overstatement).** Corrected here, not by
  editing the implementer report: `Advance` returning READY means
  the cursor verified the head; it does NOT commit anything. The
  journal commit happens in `Controller.Timer` after a
  `TimerOperatingReplay` result of 1 with `m_replay_needs_commit`
  set (sequence/digest update plus `MarkAccepted` only after the
  commit). The correct D1 call-count sentence is therefore "walk
  last, walk middle, walk first + fold first, fold second, fold
  third + READY" (5 calls), with the commit as a separate Timer
  step afterwards. The same correction applies wherever the report
  §1/§2 wording merges READY and commit.
- **M2 ("13 calls" description).** Corrected IN PLACE in the code
  comment (`ClockIntegrationCases.mqh`, restored-loop comment): the
  Timer path is phase 1 (11 calls over the frame-2 head from the
  Reset cursor) + phase 2 (1 call) = **12** stepping calls, not the
  13 calls (walk 7 + fold 6) of a direct scratch over the frame-3
  head. The report §3 sentence using 13 calls is corrected by this
  note (report file not rewritten); the loop bound (50) covers both
  counts, and the ~33-iteration old total is superseded by the §4
  accounting (~20 spinning + 12 stepping).
- **M3 (Python test exact count).** The brief's condition was checked
  from code, and the answer is NOT five: the Python mirror does not
  guarantee five calls for this fixture, so pinning five would have
  fabricated precision. The mirror's `_set_target` walks the chain
  on raw bytes only, and each `_process` call decodes AND folds
  exactly one batch; the `_adopt_setup` head has exactly 4 batches
  (pair plus 3 polls, 12 records), verified empirically (decode
  positions 1→4 across 4 calls) and from the code. The test
  (`test_round20_item2_scratch_advance_resumes_to_ready`, name kept)
  now asserts exactly
  `[PENDING, PENDING, PENDING, READY]` (4 calls) and its docstring
  states the 4-vs-5 distinction explicitly: the native 3-batch
  frame-1 head needs exactly 5 native calls because the native
  cursor walks backward and folds forward as separate passes,
  while the mirror folds while decoding forward. Do not cite this
  test as the native 5-call proof; it pins the mirror's own 4-call
  contract for the same resume semantics.

## 6. Verification (re-run by this fix worker)

All with `PYTHONPATH=src`, in `~/workspace/az03/d4f497c/`:

- `tests/test_az03_native_clock_adoption.py` +
  `tests/test_az03_native_clock_producer.py` +
  `tests/test_az03_native_clock_producer_extra.py` (combined focused
  run): **77 passed, 0 failed, 0 skipped** (adoption 41, producer +
  producer_extra 36 — same totals as the review's §7, now including
  the strengthened exact-4 Python test).
- New Python test individually: **1 passed**.
- Scoped Ruff (`python -m ruff check
  tests/test_az03_native_clock_adoption.py`, the only Python file
  touched): **all checks passed**.
- NOT run: `tests/test_az03_mt5_clock_recovery.py` — still fails at
  collection on the pre-existing environmental error (missing
  `backtesting` module via the legacy `test_h1_m5` import chain),
  unrelated to any file touched here. The full pytest suite was NOT
  run and is NOT claimed.
- `__pycache__` directories created by these runs were removed
  afterwards.

## 7. Guard audit and change inventory

Files changed by this fix (and no others):

- `mt5/Tests/AZ03/suites.json` — clock_integration 95→96,
  services 368→372, total 3699→3704 (§1).
- `mt5/Include/AZ03/OperatingClock.mqh` — two I1 diagnostic prints
  plus comments only (§2.2 items 1–2). The D1 guard is byte-unchanged:
  `if(!m_has_verified && (!m_has_target ||
  !HeadEqual(head,m_target_head))) BeginScratch(head);`.
- `mt5/Include/AZ03/Controller.mqh` — one I1 diagnostic print plus
  the `replay_phase_before` capture only (§2.2 item 3).
- `mt5/Tests/AZ03/ClockIntegrationCases.mqh` — restored-loop pacing
  (§4) and its comment (M2); literal count still 95, no assert
  added, removed or weakened.
- `mt5/Tests/AZ03/ServiceRuntimeCases.mqh` — I2 helper plus 4 new
  asserts (§3); literal count 171→175; both r18 restart asserts
  unchanged in name and meaning.
- `tests/test_az03_native_clock_adoption.py` — M3 exact-4 assertion
  and docstring only; no Python mirror code changed.
- This fix note (new file).

Guard check by grep/file inspection: 258 bound, 600/300/3000 clock
limits, 2000 ms agreement, `release_producer_unavailable`,
Tester-only EffectiveLive gating and 1 GiB / 1048576-record /
256-record batch bounds are all intact; no error code string was
changed, added or removed in production code (the only new
`operating_head_digest` literal occurrences are the diagnostic
format argument and its comment, not a new refusal site); no
payload, binding, path, account, credential, key or binary content
was written to any file. No production file was modified except the
two diagnostic placements justified in §2.1–§2.2.

## 8. Carried-OPEN (unchanged by this fix)

Production `TryOperatingAcquire` retirement/upgrade (service/design
owner); the I1 residual is now instrumented but still awaits the
Windows re-run's stage-tag report; wrapped-head 768/48h decision;
native ceremony/export gaps; Windows final closure, installer/
monitor, operator Import/Commit, trust ceremony C1–C8, final
freeze/review/certificate, and the user's Live decision — all still
pending, none part of this fix. Windows lane must still confirm the
11 Item 2 dispositions, the D1 5-call adoption, the renewal/marker
timelines, and the de-fragilized restored loop's commit offset.
