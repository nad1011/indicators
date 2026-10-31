# ROUND16 Section B — Bounded replay, producer restart restore — implementer report

- **Date:** 2026-10-31 (Linux side; local tree only, no push)
- **Base:** `nad1011/indicators`, branch `feature/az03-native-mql5`, base commit
  `2c8e2909afedfbe9aaba58f49827a68fdd8e427a`
- **Work tree:** `~/workspace/az03/2c8e290/` only. No older tree touched.
- **Status after this section:** `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`
  (unchanged). Section B is **NOT release-ready**: every new native assert is
  **NOT RUN** on this Linux machine (no MT5/MetaEditor/PowerShell/Wine/runner/
  private state), native compilation is **unproven** here, and code review plus
  Python mirror tests are **NOT** Windows/MT5 proof and **NOT** release
  certification. Live stays disabled; production stays Observe-only.

## 1. Files changed

| File | Before → after (what changed) |
|---|---|
| `mt5/Include/AZ03/OperatingClock.mqh` | Cursor: `m_scratch`, `Reset()`, `BeginScratch()`, bounded `Advance()` (scratch start + genesis scratch restart, no full-prefix loop inside `Advance`); writer: `BeginStep()` + `Begin()` loop over it. No guard or limit changed. |
| `mt5/Include/AZ03/Controller.mqh` | Persistent replay members + constructor inits; new `TimerOperatingReplay()`; Timer service block rewritten (pending steps on every Timer call, bounded adoption, commit-time recheck, post-commit `MarkAccepted` only). The three production full-prefix `ResetAndVerify` loops were removed from Timer; only a comment mention remains. |
| `mt5/Include/AZ03/Services/ClockProducer.mqh` | New `RestoreView()` (digest re-derivation, no lease revival, fresh group, gap). |
| `mt5/Tests/AZ03/ClockProducerCases.mqh` | Literal `AZAssert(` 77 → **84** (+7 Section B restore asserts). |
| `mt5/Tests/AZ03/ClockIntegrationCases.mqh` | Literal `AZAssert(` 56 → **62** (+6 Section B asserts; one existing Timer assert reworked, not duplicated). |
| `mt5/Tests/AZ03/suites.json` | `clock_producer` 78 → **85**; `clock_integration` 57 → **63**; `clock_provisioning` unchanged at 73. New suites total **3639** (was 3626, +13). |
| `src/az03_native/clock_producer.py` | `ProofWriter.begin_step()` + `_install_head()` + `begin()` loop; `ClockProducer.restore_from_coverage()`. |
| `src/az03_native/clock_adoption.py` | New `BoundedAdoption` + `timer_step()`; `adopt_frame()` rewritten to loop it. |
| `tests/test_az03_native_sectionB.py` | NEW, 10 tests, all passing on Linux. |

Mechanical recount (script, non-comment `AZAssert(` occurrences + 1 runtime
harness assert per suite): clock_provisioning 72+1=73 (unchanged),
clock_producer 84+1=85, clock_integration 62+1=63. The `suites.json` file sums
to 3639. Registry I-4 (Windows lane must correct `suites.json` to OBSERVED
runtime counts before claiming any clock suite passes) remains OPEN.

Brace-balance sanity (crude, NOT compilation): Controller 145/145,
OperatingClock 324/324, ClockProducer 65/65, ClockProducerCases 42/42,
ClockIntegrationCases 42/42.

No guard was loosened to make anything pass: 258 path bound, 600/300/3000
clock limits, 2000 ms agreement, `release_producer_unavailable` refusal,
Tester-only EffectiveLive, 1 GiB / record / batch limits, USD 1000/order risk
budget, TP 2.25R, structural SL, liquidity BE, regional locks, daily 3%,
floor 90000, buffer 200 — all unchanged. The 768 wrapped-head decision was not
changed (still OPEN with the design owner, 817 > 768 under stored-head
reading). No Section A contract was rewritten; no Section A defect was found
in Section B (none to report as a follow-up).

## 2. Task 1 — Controller retains pending replay/cursor state across Timer calls

**Implementation (native).** `TimerOperatingReplay()` keeps the cursor, the
staged frame, the staged marker, the verified coverage and the adopted
checkpoint in persistent Controller members across Timer calls, in phases
(0 idle, 1 verifying the committed head so it can be `MarkAccepted`, 2
verifying the staged target head). Each Timer call decodes/verifies at most
one batch (≤ 256 records, including uncached dependencies: a coalesce
reference outside the verified group is refused, never pulled in beyond the
budget). PENDING has an empty error, confers no capability and installs no
state. The 1000 ms service refresh throttle is preserved, but a pending replay
also steps on every Timer call without refreshing `m_last_service`.

**Commit-time recheck.** Before any journal mutation, the staged marker must
be byte-identical (binding, instance, start uptime) to the attempt-start
marker and `Now` must still pass on the current bound quote. A pre-commit
failure discards the attempt WITHOUT poisoning (blocked, cursor `Reset()`);
poisoning is reserved for post-commit inconsistency in Timer.
`MarkAccepted` for the NEW head happens only after the caller's journal
`Commit` in Timer; the phase-1 `MarkAccepted` for the COMMITTED head is
cursor-state bookkeeping only and grants no capability.

**Removed from production Timer.** The three full-prefix loops (main
`ResetAndVerify` + loop, proof-cursor `ResetAndVerify` + loop, post-commit
`post_cursor` `ResetAndVerify` + loop). Post-commit now uses the persistent
cursor's `MarkAccepted` plus the existing equality/`Now`/marker-after checks
(marker-after mismatch still poisons).

**Verification — Python (actually run, Linux).** `BoundedAdoption.timer_step()`
is the Timer mirror. In `test_bounded_timer_multi_batch_pending_then_ready`
(300 polls): steps == number of store batches (301), steps > 100, max decoded
delta ≤ 256 in every step, sum of deltas == writer head
`retained_record_count`, adopted coverage/head equal the frame, journal
committed trailer equals the checkpoint, input state unmutated.
`test_bounded_timer_pending_blocks_capability`: first step PENDING, delta
≤ 256, no journal commit, accepted head still None, feed watermark 0.
`test_bounded_timer_skipped_head_verifies_intermediates`: adopt a pair-only
head, then jump ~300 batches ahead — steps > 100, max delta ≤ 256, sum deltas
== retained records, advance proven, coverage/head equal the new frame.
`test_bounded_timer_corrupt_batch_is_error_not_pending`: last batch corrupted
BEFORE driving → first step blocked (not PENDING), non-empty code, decoded
delta 0, cursor discarded, no journal commit.

**Verification — native (NOT RUN, Windows-pending).** Integration:
`sectionB_timer_first_call_pending_not_adopted` (first Timer call on the
3-batch frame: sequence still 0, service waiting with
`operating_replay_pending`); the existing `timer_replays_producer_frame`
now asserts adoption only after a bounded Timer loop (calls > 1, ≤ 50);
`sectionB_cursor_sliced_to_ready_exact` (fresh cursor over the 300-step
coalesced stream: first `Advance` PENDING, calls > 10, verified coverage
equals producer coverage);
`sectionB_cursor_forged_head_error_not_pending` (forged head driven to
ERROR with a non-empty refusal code, never PENDING/READY).

**Consequence checked by reading (not by running).** A single-batch frame
still adopts in ONE Timer call (scratch walk anchors and folds in the same
call), so the P4 recovery case (genuine single-quote head) is unaffected; a
multi-batch frame needs repeated Timer calls. The existing integration Timer
block was therefore updated to loop Timer until adoption (see §4).

## 3. Task 2 — Producer coverage/proof/coalescing view restored at restart

**Implementation (native + Python).** Native `RestoreView(coverage, head,
error)` and Python `ClockProducer.restore_from_coverage()` share the same
fail-closed contract: producer configured; no live lease (an old pair is never
revived); writer head digest + sequence equal the supplied head; coverage
binding/history/generation equal this policy's; rows/proofs/digests lengths
align; the coverage digest is RE-DERIVED from the copied rows/proofs/digests
and must equal the supplied digest. On success the view is copied, the group
is cleared (a later coalesce can only name the new group's own steps), the
last quote is cleared, `m_gap=true`, the old lease is cleared and the pair
count is cleared. Poll before a fresh pair then refuses with
`operating_lease_missing` (native) / `operating_lease_absent` (Python).
Old mappings are preserved exactly; the outage is never backfilled — the
restored view's rows end where they ended, and a new row starts only after
the old last row end, leaving the outage second covered by no row.

**Marker-after race, as far as code can prove.** Pre-commit marker recheck +
post-commit marker-after poison check in Timer, plus a fresh EA challenge at
Init (a restarted service has a new marker/start uptime and cannot pass the
new challenge nonce). Deterministically triggering a mid-Timer marker swap
from the harness remains impossible (the integration file header already
notes this as code-reviewed only) — returned OPEN for the Windows lane (§5).
With bounded replay, a marker change BETWEEN Timer calls IS testable, and a
native case for it was added (§4).

**Verification — Python (actually run, Linux).**
`test_restart_producer_view_restored_no_lease_no_backfill`: bounded cursor to
READY (deltas ≤ 256, sum == retained records) + bounded writer `begin_step`
loop (steps == batches) + fresh producer restore; asserts restored rows equal
old rows, lease None, gap True, poll before a fresh pair raises
`operating_lease_absent`; fresh pair (fixture shifted by date_shift=310,
seed/step quotes at pair-last-server +1000/+2000 ms, uptimes 13500/14500)
then seed (no step, rows unchanged) then one step: new rows are old rows + 1,
new row starts after the old last row end, and the outage second (old last
`server_until`) is covered by no row.
`test_restart_producer_coalesce_row_preserved`: the 300-poll stream's first
row spans exactly 256 s (the coalesce row); after restore + fresh pair + seed
+ step, the first row is unchanged and old rows are an exact prefix.
`test_restart_producer_restore_refusals`: tampered coverage digest refuses
(view stays empty); non-writer head refuses; a producer already holding a
lease refuses restore.
`test_restart_genuine_frame_drives_bounded_timer`: the restarted producer's
fresh-pair frame is adopted through `BoundedAdoption` timer steps (PENDING
then READY, steps > 1, max delta ≤ 256, sum deltas == new writer head
retained records), adopted coverage has old rows as an exact prefix, journal
committed trailer equals the checkpoint. This test publishes a genuine
producer frame and drives Timer — it does not merely compare dictionaries.

**Verification — native (NOT RUN, Windows-pending).** Producer restore block
(post-tail c2 coalesce stream): `sectionB_restore_cursor_sliced_to_ready`
(fresh cursor `Advance` slices: first call PENDING, calls > 10, READY,
verified coverage equals post-tail coverage);
`sectionB_restore_writer_begin_step_sliced` (fresh writer `BeginStep`
slices: first step PENDING, steps > 10, head equals post-tail head);
`sectionB_restore_view_preserved_no_lease` (restored rows equal old rows,
lease absent, gap set);
`sectionB_restore_poll_before_pair_refused` (expects
`operating_lease_missing`; run on a separate restored producer with its own
single quote so it cannot consume one of the main flow's pair quotes);
`sectionB_restore_fresh_pair_seed_no_backfill`;
`sectionB_restore_new_step_preserves_outage` (new row after old last row
end; outage second covered by no row; old rows unchanged; computed with
loops, no asserts inside loops);
`sectionB_restore_tampered_digest_refused` (tampered digest = 64 zeros;
fresh producer view stays empty). The fresh-pair fixture shifts c2 by exactly
+300 s in both Dates (`22:18:20`/`22:18:21 GMT`) and quote server times
(pair quotes 1700011099900/1700011100100/1700011100900/1700011102450,
uptimes 9950/10150/10950/12500), seed 1700011103000/13500, step
1700011104000/14500, map `row_until` 1700012000. The block's comment notes
the fixture reuses the c2 challenge as test-only; production challenge
freshness comes from EA Init and is not asserted here.

**Known mirror limitation (documented, not hidden).** The Python
`ReplayCursor._set_target` pre-reads ALL raw batch bytes at target setup, so
a batch corrupted AFTER setup is masked by that read-once cache and is not
observable in the Python mirror (test 6 corrupts before driving for this
reason). The native cursor reads one batch per `Advance` call and catches
mid-replay corruption on the Windows run (the native missing-middle case
covers the same refusal shape).

## 4. Task 3 — Regression cases (measured work-count, multi-batch, restart, skipped-head, coalescing, marker-change, failed-commit)

**Python — 10 new tests, all passing** (`tests/test_az03_native_sectionB.py`):
the 8 listed in §2–§3 plus `test_bounded_timer_marker_change_at_commit_refused`
(marker changed after 5 pending steps: pending steps do not fail on it, but
the commit-time recheck blocks with `operating_runtime_marker`, no journal
commit, state unchanged; retry with the unchanged marker adopts cleanly) and
`test_bounded_timer_failed_commit_no_accept_retry_succeeds`
(`journal.fail_next_commit=True` gives `"error"` /
`operating_journal_commit_failed`, no trailer, no acceptance; retry with the
flag consumed commits and accepts). No native case was fabricated for a
failed journal commit in Timer (Timer returns false on commit failure, the
existing behaviour; the Python driver proves the no-accept-on-failed-commit
property).

**Native — 13 new asserts (NOT RUN, Windows-pending).** Producer: 7 (§3).
Integration: 6 — `sectionB_timer_first_call_pending_not_adopted`,
`sectionB_restart_bounded_calls_service_ready` (restarted controller
re-verifies the committed head in bounded slices before exposing the repeat
frame; journal sequence/digest assert kept unchanged),
`sectionB_timer_marker_change_at_commit_refused` (second frame published,
bounded adoption started, marker swapped mid-replay with
`started_uptime_msc=B0+1`, then Timer loop: blocked with
`operating_runtime_marker`, sequence stays 1),
`sectionB_timer_marker_restored_adopts` (original marker republished, fresh
bounded attempt adopts sequence 2),
`sectionB_cursor_sliced_to_ready_exact`,
`sectionB_cursor_forged_head_error_not_pending`. Coalescing is covered by the
producer restore block (coalesce row preserved) and the existing 300-step
coalesced-frame block (referenced, not duplicated). Skipped-head is covered
by the Python jumped-head test and the existing skipped-frame A/B/C pattern
(referenced, not duplicated).

**Timer block updates (required by bounded adoption, not optional).** The
existing integration Timer block called `controller.Timer()` once and asserted
`timer_replays_producer_frame`; that frame has 3 batches (pair + seed + step),
so the first Timer call now returns PENDING (walk of the last batch) and does
NOT adopt. The block now asserts the first call is PENDING/not-adopted, then
loops `TradeChanged()` + `Timer()` (bounded, no assert in the loop) until
adoption, then asserts the original adoption conditions. The restart part was
updated the same way. The P4 recovery case is unaffected (single-batch head
adopts in one Timer call — reasoning verified against the final Timer code
by reading, not by running).

## 5. Verification summary (exact counts)

- Focused Python set (11 files: sectionB, adoption, producer, producer_extra,
  coalesce_digest_p2, controller_recovery_p2p4, operating_certification,
  path_bound_p1p3, controller, sectionA, broker_driver), from tree root with
  `PYTHONPATH=src:tests`: **209 passed, 1 skipped (pre-existing), 0 failed**.
  Consistent with the prior 199 + 1 plus the 10 new Section B tests.
- service_contracts + control_pack + service_s3: **100 passed, 3 failed** —
  all 3 are the known pre-existing environmental failures
  (`FileNotFoundError: 'powershell'`; the tests shell out to PowerShell,
  which does not exist on this Linux machine). They touch no Section B code.
- Scoped Ruff (`python3 -m ruff check`) on `src/az03_native/clock_producer.py`,
  `src/az03_native/clock_adoption.py`, `tests/test_az03_native_sectionB.py`:
  **all checks passed** (one I001 import-sort error in the new test file was
  fixed with `ruff check --fix` and the Section B tests re-ran green: 10
  passed).
- Secret scan over every changed file: **clean** — no password/key/token/
  secret assignments; only synthetic fixture values (fake bindings, 64-hex
  fixture digests, `nonce-test`/`nonce-1` challenge values) and one
  pre-existing unrelated "tokens" word in a status string in
  `Controller.mqh`. No private bindings, journal/ledger contents, account
  data, credentials, keys, binaries, or local `.tmp` output appear in this
  report.

## 6. Returned OPEN, with owner

- **Wrapped-head 768 decision** — design owner / Windows lane (817 > 768 under
  stored-head reading; options: raise the stored-head bound with
  production-binding margin and re-derive the 48 h total, or change the head
  format; neither self-approved; no limit changed).
- **All 13 new native asserts + the reworked Timer/restart blocks** — Windows
  lane (MT5 compile + run; WINDOWS-PENDING, not passes). Timing sensitivity
  to note on the Windows run: the marker-restored adoption and the restart
  loop rely on the same 3000 ms freshness window as the existing Timer block;
  the loops themselves are tight (no sleeps) except the two
  `AZControllerRefreshService` 1001 ms waits in the marker block.
- **Services fixture migration** — services owner (carried from P1+P3; 258
  bound never loosened).
- **6 controller phase failures + ~299 s latency gap** — Windows lane
  (diagnostics owed; untouched by Section B; no diagnostics fabricated).
- **Registry I-4** — Windows lane (correct `suites.json` to OBSERVED runtime
  counts before claiming any clock suite passes).
- **Retained legacy Python sidecars (absent-optional)** — holder of retained
  sidecars / Windows lane (migrate by legacy decode → canonical re-encode
  before native consumption; no new legacy bytes may be produced).
- **Section A M1** (Python mirror lacks native's empty-coverage-with-proof-refs
  refusal) — whoever next touches the Python mirror (Section C may align it);
  deliberately NOT fixed in Section B. Section A M2 wording, M3 mixed combos,
  M4 legacy/canonical version sharing, M5 native renewal boundary timing —
  carried as recorded.
- **Marker-after race deterministic trigger** — Windows lane (pre-commit
  recheck + post-commit poison check implemented; a mid-Timer marker swap
  cannot be triggered deterministically from the harness, so the race itself
  is code-reviewed only; the between-Timer-calls marker case IS covered
  natively).
- **Python cursor cache masking** — documented limitation (§3), not a defect
  to fix silently: post-setup batch corruption is masked by the Python
  read-once cache; native per-call batch reads catch it.
- **Everything else from ROUND14/ROUND16 as previously recorded:** native
  Task 4 ceremony/export, real Observe ≥ 2 days + rollover + accepted setup
  on the FINAL build, trust ceremony C1–C8, final freeze/review/certificate,
  user Live decision, Telegram only with separate permission, push only with
  separate go-ahead.

## 7. What was NOT done (and why)

- No push, no Live enablement, no production EA attach, no migration commit,
  no real Telegram send — all reserved.
- No native case marked passed; no code review or Python test presented as
  Windows/MT5 proof or release certification.
- No Windows diagnostics, Observe evidence, or reviewer/key material
  fabricated.
- No change to the 768 capacity decision or Section A contracts (no genuine
  defect proven with a RED case in Section B).
