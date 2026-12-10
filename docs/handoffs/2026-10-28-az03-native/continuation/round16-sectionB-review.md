# ROUND16 Section B — INDEPENDENT REVIEW

Reviewer: Section B independent reviewer (single worker; review only, no
fixes implemented, no subagents). Base
`2c8e2909afedfbe9aaba58f49827a68fdd8e427a`, branch
`feature/az03-native-mql5`, repo `nad1011/indicators`, local tree
`~/workspace/az03/2c8e290/` only. No push, no Live enablement, no
production EA attach, no migration commit, no real Telegram send, no
`gpt-6-astra`. This review read the implementer's report
(`continuation/round16-sectionB-report.md`), `CONTINUE-HERE-ROUND16.md`
§B (via the `docs/handoffs/.../CONTINUE-HERE-ROUND16.md` copy),
the ROUND14 clock-integration repair plan, the Section A review, and
the touched code before verifying anything. No source or test file
was modified; only this review file was written (plus the usual
pytest `__pycache__` side effects of the re-runs, which pre-existed).

## Verdict: PASS WITH LIMITATIONS

Section B is accepted at code level with the minor, explicitly listed
limitations below. None of them hides an unimplemented authorization
path, a loosened check, a wrong count, or fabricated evidence: the
bounded-replay bound holds as a per-call distinct-records bound, the
production full-prefix loops are genuinely gone from the Controller
Timer path, PENDING installs nothing, acceptance happens only after
commit, restore revives no lease and backfills no outage, and every
headline number in the implementer's report was recomputed
independently and matches exactly. No Critical or Important finding
was found.

Standing limits (not findings against the implementer — they are the
standing condition of all Linux-side work):

- All 13 new native asserts (7 producer, 6 integration) plus the
  reworked Timer/restart blocks are NOT RUN on this machine (no
  MT5/MetaEditor/PowerShell/Wine/runner/private state). They must
  never be reported as passed.
- Native compilation is UNPROVEN here.
- This review is code review + Python mirror evidence only. It is NOT
  Windows/MT5 proof, NOT native acceptance, and NOT release
  certification. Overall status remains
  `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.
- Scope-proof caveat: this tree carries no `.git` metadata, so the
  reviewer could not diff Section B against base `2c8e290` blob by
  blob. Scope was instead verified by reading every changed region,
  grepping for loosening patterns and for remaining full-prefix calls
  in the Timer path, and reconciling the full `suites.json` chain
  (3626 → 3639). No out-of-scope edit was found by those checks, but
  a blob diff at push time (with a separate go-ahead) remains the
  stronger scope proof, as in ROUND13/ROUND14.

## 1. Bounded replay — VERIFIED (with the anchor-call reading made exact)

- One `Advance` per `TimerOperatingReplay` call, one
  `TimerOperatingReplay` per `Timer` call: `Controller.mqh:710`
  (single `Advance`), `Controller.mqh:832` (single
  `TimerOperatingReplay`). No `ResetAndVerify` call exists in
  `Controller.mqh` at all — only the comment mention at `:677`.
  `Tick`/`Drive` do not replay. The three production full-prefix
  loops the report says were removed (main, proof-cursor,
  post-commit) are gone from Timer: post-commit now uses the
  persistent cursor's `MarkAccepted` plus equality/`Now`/
  marker-after checks (`Controller.mqh:841+`).
- Per-call bound, checked precisely rather than from the comments:
  `Advance` (`OperatingClock.mqh:1777+`) either walks exactly one
  batch (read + SHA + decode) or folds exactly one pending batch
  (≤256 records; batch size is enforced 1..256 at decode,
  `OperatingClock.mqh:847,864`). The one call that does both — the
  anchoring call — reads and folds the SAME batch: the walk reads
  last-first, `AnchorPending` reverses into forward order, and the
  fold takes pending batch 0, i.e. the batch just read (the first
  unverified batch, whose predecessor is the verified prefix). So
  distinct records touched per call are ≤256, not 512. The comments
  ("reads or folds at most one batch") are accurate under this
  distinct-records reading. A single-batch frame therefore still
  adopts in ONE Timer call (walk + anchor + fold of that batch, then
  completion in the same call), so the P4 single-quote recovery case
  is unaffected, as claimed. A 3-batch frame needs 5 `Advance` calls
  (3 walks + 3 folds − 1 anchor overlap), consistent with the
  reworked integration block's ≤50 bound.
- Uncached dependencies cannot blow the budget: `FoldOne` resolves
  step/lease references only through the bounded caches
  (`FindQuote`/`FindHttp`/`FindLease`); a reference outside them
  refuses (`operating_quote_unavailable` /
  `operating_lease_proof_ref`) instead of fetching another batch.
  The only store reads inside a fold are HTTP artifact bodies, one
  per folded HTTP record, content-addressed and SHA-checked — not
  proof batches, and bounded by the ≤256 folded records. `WalkBack`
  (the unbounded walk) is reachable only from `ResetAndVerify`,
  which `Advance` never calls except for the zero-record empty head
  (see Minor M5).
- PENDING installs nothing: `TimerOperatingReplay` returns 0 without
  touching `m_service`, the journal, `m_operating`, or any
  checkpoint; `Timer` on PENDING only reports waiting
  (`operating_replay_pending`) and keeps the previous service view
  (`Controller.mqh:834`). `m_replay_needs_commit` is reset to false
  at every `TimerOperatingReplay` entry, so a stale
  `m_replay_adopted` from a previous attempt cannot trigger a commit
  without a fresh return-1. On ERROR the cursor is `Reset()` and the
  phase returns to 0; a failed fold is never resumed (the partial
  batch is discarded). On a fresh frame failing scope, the phase is
  abandoned but the cursor is deliberately kept for a same-head
  retry — no state is installed by that path either
  (`m_service` is emptied, fail-closed).
- Phase discipline is sound: phase 1 verifies the committed head so
  it can be `MarkAccepted` (cursor state only, no capability), then
  returns PENDING; phase 2 verifies the staged target as a suffix of
  the verified prefix, or scratch-restarts from genesis when the
  target is not a suffix (`Advance` new-target handling). A staged
  frame that changes mid-attempt resets the phase to 0
  (`Controller.mqh:691-693`) and `Advance` re-walks; verified-prefix
  reuse happens only when the walk anchors at that prefix.

## 2. Commit semantics — VERIFIED for advancing frames; repeat-path gap is Minor (M2)

- Commit-time freshness recheck is real and pre-commit: for a
  sequence-advancing frame, `TimerOperatingReplay`
  (`Controller.mqh:749-762`) re-reads the process marker and
  requires byte-identical binding, instance, and start uptime
  against the attempt-start marker, and requires `Now` to pass on
  the current bound quote — all BEFORE `SetOperatingTrailer`.
  Any failure returns −1 with the cursor `Reset()` and sets no
  poison flag: the attempt is discarded and a retry is possible
  (the next attempt re-verifies from the retained cursor state).
- Acceptance is strictly post-commit: `Timer` commits the
  service-sequence transaction first (`Controller.mqh:836-838`),
  and only then sets `m_operating=m_replay_adopted` and calls
  `MarkAccepted` for the NEW head (`:841+`). If `Commit` fails,
  `Timer` returns false before any of that runs. The journal
  itself consumes a staged trailer even on a refused commit
  (`Journal.mqh` `Commit`: pending trailer cleared before
  validation), so a failed adoption commit cannot leak its trailer
  into a later unrelated commit. Post-commit inconsistency
  (equality/`Now`/marker-after failure) poisons, which is the
  designed fail-closed outcome for already-committed state — not a
  pre-commit poison.
- Marker change at commit refuses, marker restore adopts — for
  advancing frames, in both languages: Python
  `test_bounded_timer_marker_change_at_commit_refused` (marker
  swapped after 5 pending steps: pending steps do not fail, the
  commit recheck blocks with `operating_runtime_marker`, no journal
  commit, state unchanged; retry with the unchanged marker adopts)
  passes on re-run, and the native marker block
  (`ClockIntegrationCases.mqh:313-364`) drives the same shape
  through real `Timer` calls (swap at loop iteration 1, i.e. after
  the refresh step plus one bounded step — genuinely mid-replay;
  blocked with `operating_runtime_marker`, sequence stays 1;
  original marker republished, fresh bounded attempt adopts
  sequence 2). The native block is NOT RUN, so this is
  code-reviewed structure, not Windows evidence.
- Failed-commit no-accept is proven in the Python mirror
  (`test_bounded_timer_failed_commit_no_accept_retry_succeeds`:
  `"error"` / `operating_journal_commit_failed`, no trailer, no
  acceptance, retry commits and accepts) and holds structurally in
  native (return-before-`MarkAccepted`). The one divergence — native
  `Commit` sets the Controller poison flag on journal failure while
  Python retries clean — is Minor M3, not an accept-before-commit.

## 3. Restart restoration — VERIFIED, with the provenance scope stated exactly

- Native `RestoreView` (`Services/ClockProducer.mqh:210-260`) and
  Python `restore_from_coverage` (`clock_producer.py:1551+`) share
  the fail-closed contract the report claims: producer configured;
  a live lease refuses restore (an old pair is never revived); the
  writer head's digest + sequence must equal the supplied head;
  coverage binding/history/generation must equal this policy's;
  rows/proofs/digests lengths must align; the coverage digest is
  RE-DERIVED from the copied rows/proofs/digests and must equal the
  supplied digest. On success the view is copied, the coalesce group
  starts fresh (a later coalesce can only name the new group's own
  steps), the last quote is cleared, `m_gap=true`, the old lease is
  cleared, and the pair count is cleared. Poll before a fresh pair
  refuses (`operating_lease_missing` native /
  `operating_lease_absent` Python).
- No backfill, old mappings preserved: the restored rows end where
  they ended; the first post-pair step starts a new group, and a row
  discontinuity resets the group before counting (the `Poll` gap
  logic, unchanged). Python tests assert the new row starts after
  the old last row end, the outage second is covered by no row, and
  old rows are an exact prefix; the native restore block asserts the
  same shape (seed adds no row, new step adds exactly one row after
  the old last end, outage second uncovered, old rows unchanged,
  computed with loops and no asserts inside loops).
- Forged-head refusal, stated exactly: a head whose digest or
  sequence differs from the writer head is refused, and a coverage
  whose digest does not re-derive from its rows is refused (native
  tampered-digest assert uses 64 zeros; Python refusal tests cover
  tampered digest, non-writer head, and lease-holding producer).
  What `RestoreView` does NOT do — and the report does not hide,
  its docstring says "this method itself verifies nothing from the
  store" — is bind the supplied coverage to the cursor-verified
  stream: a self-consistent fabricated coverage (rows invented,
  digest recomputed with the public digest function) plus the
  genuine writer head would pass, because the inputs are in-process
  caller arguments, not store bytes. That is Minor M1, not a
  forged-head acceptance: there is no production caller yet (only
  tests call `RestoreView`), and any fabricated view fails closed
  at adoption, where the cursor replays coverage from the proof
  stream rather than trusting the producer view — so it cannot mint
  committed authority, only break future frames until re-restored.
- Runtime anchors: the runtime is process-local and never restored
  (`Controller.mqh:21-24` comment; `CAZClockRuntime` holds no
  persisted anchor). `Accept` requires the frame to echo the current
  process challenge (consumer/nonce from this process's `Init`) and
  the marker to match the frame's service instance, so a restarted
  service cannot revive an old pair: old-pair frames echo the old
  challenge and refuse. A marker change alone (same instance, same
  pair) is treated as same-pair continuity by `Accept` — the real
  gate is the challenge echo, and the Timer commit recheck +
  marker-after checks catch marker swaps during an advancing
  adoption. The residual window after the final marker-after read
  (before `m_service` assignment) is code-reviewed only, as the
  report honestly states (Informational I2).
- Coalescing preserved: the 256 s coalesce row is the first row of
  the 300-poll stream in Python and of the post-tail c2 stream in
  native; after restore + fresh pair + seed + step it is unchanged
  and old rows are an exact prefix (Python asserted on re-run;
  native NOT RUN).

## 4. Regression reality — VERIFIED (Python run; native structure sound)

- The restart tests publish GENUINE producer frames and drive
  Timer: Python `test_restart_genuine_frame_drives_bounded_timer`
  builds the frame from the restored producer's own head plus a
  bounded cursor's verified coverage (not from the producer's view
  dict) and adopts it through `BoundedAdoption` timer steps
  (PENDING then READY, steps > 1, max delta ≤ 256, adopted coverage
  carries old rows as an exact prefix, journal trailer equals the
  checkpoint). The native Timer/restart/marker blocks likewise drive
  real `controller.Timer()` calls with published snapshots, not
  dictionary comparisons.
- Work-count, multi-batch, skipped-head, coalescing, marker-change,
  failed-commit cases are real in Python: multi-batch (300 polls,
  steps == store batches, steps > 100, max delta ≤ 256, sum deltas
  == retained records), skipped-head (pair-only head adopted, then
  a ~300-batch jump re-verified in slices, steps > 100),
  coalescing (256 s row preserved across restore), marker-change
  (above), failed-commit (above), corrupt-batch (last batch
  corrupted BEFORE driving → blocked, non-empty code, delta 0,
  cursor discarded, no commit). Skipped-head has no new native case
  (it reuses the existing skipped-frame A/B/C pattern, as the
  report states) and failed-commit has no native Timer case (the
  report states this explicitly; `Timer` returns false on commit
  failure by existing behaviour).
- Native new blocks are straight-line asserts outside drive loops
  (verified by reading: no `AZAssert(` inside any Section B drive
  loop in either case file), with bounded loops (≤50 Timer calls
  for the 3-batch frame, which needs 5 `Advance` calls; restart
  needs ~6: phase-1 scratch re-verification of the committed head
  plus idempotent phase-2). The one timing sensitivity the report
  flags is real: the marker block relies on the 3000 ms freshness
  window across two 1001 ms `AZControllerRefreshService` waits
  (`ControllerCases.mqh:368-373`) plus tight loops — the Windows
  run must confirm it; it cannot be confirmed here.

## 5. Counts — VERIFIED mechanically

Literal `AZAssert(` occurrences recounted by script, stripping `//`
comments (no block comments in these files; all new Section B
asserts are straight-line, so literal count = runtime count for
them):

| Suite | Literal asserts | + harness | Registry | Claimed |
|---|---|---|---|---|
| clock_provisioning | 72 | +1 | 73 | 73 ✓ (unchanged) |
| clock_producer | 84 | +1 | 85 | 85 ✓ (+7) |
| clock_integration | 62 | +1 | 63 | 63 ✓ (+6) |

- Producer sectionB asserts: exactly 7 unique names, each once
  (`restore_cursor_sliced_to_ready`,
  `restore_writer_begin_step_sliced`,
  `restore_view_preserved_no_lease`,
  `restore_poll_before_pair_refused`,
  `restore_fresh_pair_seed_no_backfill`,
  `restore_new_step_preserves_outage`,
  `restore_tampered_digest_refused`).
- Integration sectionB asserts: exactly 6 unique names, each once
  (`timer_first_call_pending_not_adopted`,
  `restart_bounded_calls_service_ready`,
  `timer_marker_change_at_commit_refused`,
  `timer_marker_restored_adopts`,
  `cursor_sliced_to_ready_exact`,
  `cursor_forged_head_error_not_pending`).
- The reworked `timer_replays_producer_frame` assert still occurs
  exactly once (reworked to loop-until-adoption with calls > 1 and
  ≤ 50, not duplicated). The reworked restart block keeps the
  pre-existing `restart_requires_new_pair_and_preserves_mapping`
  journal sequence/digest assert unchanged.
- `suites.json` sums to **3639** by direct summation of all 22
  `case_count` values (= 3626 + 13). No other suite value changed
  silently: every other suite matches the Section A review table
  (smoke 1, smoke-red 1, contracts 135, feed 72, h1 118, ifvg 253,
  strategy 578, order_block 431, state 103, risk 112, replay 13,
  execution 234, execution_tester 64, controller 334, management
  403, services 348, migration 33, observe 52, broker_sessions 133).
  Python test count verified: the new file contains exactly 10
  test functions.
- Brace-balance sanity recomputed: excluding `//` comments and
  string literals, Controller 145/145, OperatingClock 324/324,
  ClockProducer 65/65, ClockProducerCases 42/42,
  ClockIntegrationCases 42/42 — exactly as claimed (a naive count
  gives Controller 148/148 because three braces sit inside JSON
  string literals). This is NOT compilation.

## 6. Guards / scope — VERIFIED (spot-checked, no loosening found)

Present and unchanged in value in the touched files and their
neighbours: 258 path bound (`clock_producer.py:78`
`PATH_CAPACITY_UNITS = 258`); 600/300/3000 clock limits
(`OperatingClock.mqh:576-578`); 2000 ms agreement (runtime `Now`
and step checks); `release_producer_unavailable`
(`Controller.mqh:464`); Tester-only EffectiveLive
(`Controller.mqh:193`: `MQL_TESTER` + `AZ03-Test/` + verified
activation); 1 GiB / record / batch limits
(`VerifyHeadBasics`: retained records ≤ 1048576, bytes ≤
1073741824; batch 1..256); USD1000/order economics (capital 100000
in `Risk.mqh:8`, 1% discipline, TP 2.25R at `Risk.mqh:55`, daily 3%
/ floor 90000 / buffer 200 at `Risk.mqh:76`).
Section A contracts untouched: F2 canonical optional-text encoder
still always emits `Bool + Text`
(`StateCodec.mqh:15-20`); strict same-head lease equality still
present (`OperatingClock.mqh:2499`,
`operating_service_lease`, line shifted by Section B additions
above it, wording unchanged); the 768 capacity test still asserts
only `raw_head <= 768` (`test_az03_native_clock_producer.py:539`)
and the wrapped-head 817 > 768 decision is still OPEN with no
limit changed. Secret/binary scan over the changed files and the
implementer's report: no credential values, private bindings,
journal/ledger contents, account data, keys, or binaries; only
synthetic fixture values (fake bindings, 64-hex fixture digests,
`nonce-test`/`nonce-1` challenge values) and the pre-existing
unrelated "tokens" word in a Controller status string. No
`gpt-6-astra` model selection is involved in this review.

## 7. Re-runs by the reviewer (exact counts)

All run from the tree root with `PYTHONPATH=src:tests` (focused
set) / `PYTHONPATH=src` (spot runs); Ruff 0.17.3:

| Run | Reviewer result | Implementer claim |
|---|---|---|
| Focused 11-file set (sectionB, adoption, producer, producer_extra, coalesce_digest_p2, controller_recovery_p2p4, operating_certification, path_bound_p1p3, controller, sectionA, broker_driver) | 209 passed, 1 skipped (pre-existing) | 209 passed, 1 skipped ✓ |
| NEW `tests/test_az03_native_sectionB.py` alone (subset of above) | 10 passed (verified inside the 209 run; file contains exactly 10 test functions) | 10 passed ✓ |
| service_contracts + control_pack + service_s3 | 100 passed, 3 failed | 100 passed, 3 failed ✓ |
| Scoped Ruff (clock_producer, clock_adoption, sectionB test) | All checks passed | All checks passed ✓ |

Failure classification (all environmental, none an assertion on
Section B code, none a Section B regression):

- service_contracts 3 failures: every failure's error is
  `FileNotFoundError: 'powershell'` — the tests shell out to
  PowerShell, which does not exist on this Linux machine. They touch
  no Section B code.
- The 1 skip in the 209-run is pre-existing (not in the new files).

A full-pytest pass is NOT claimed by the implementer and is NOT
claimed here (the full suite remains environmentally blocked on this
partial tree, as recorded in the ROUND14/ROUND16 baselines).

## 8. Findings

Severity scale: Critical / Important = blocks acceptance (wrong
contract, loosened check, wrong count, fabricated evidence). Minor =
does not block acceptance. None of the findings below is Critical or
Important.

### M1 — Minor, non-blocking: RestoreView provenance is caller-contract only; native lacks Python's fresh-view-only and row-validity checks

- Evidence: native `RestoreView`
  (`Services/ClockProducer.mqh:210-260`) refuses only a live lease,
  a writer-head mismatch, a policy/binding/history/generation
  mismatch, misaligned lengths, and a coverage digest that does not
  re-derive from the supplied rows. It does NOT refuse a
  non-empty existing view (it overwrites it), does NOT validate
  rows (`AZClockRowValid` is never called there), and does NOT
  compare the coverage against any cursor-verified coverage (no
  cursor is passed in). Python `restore_from_coverage`
  (`clock_producer.py:1551+`) is stricter: it refuses unless the
  producer is fresh (lease None AND view empty) and validates every
  row (`_validate_row`, `:234-241`: span order, offset mapping,
  allowed offsets, provenance/version present).
- Why non-blocking: there is no production caller yet (only tests
  call `RestoreView`), so no reachable path passes it unverified
  data today; its inputs are in-process caller arguments, not
  store/file bytes (the store boundary is the cursor, which does
  verify); and any fabricated view fails closed at adoption, where
  coverage is replayed from the proof stream rather than trusted
  from the producer view — so it cannot mint committed authority,
  only break future frames until re-restored. The docstring states
  the caller contract plainly ("this method itself verifies nothing
  from the store"), so nothing is hidden.
- Fix (mechanical; no full re-review needed if this is the only
  change): when `RestoreView` is wired into production (Section C
  or service startup), pass the cursor's `VerifiedCoverage` output
  directly — never a re-serialized or caller-rebuilt coverage —
  and harden native `RestoreView` to match Python (refuse a
  non-empty view, validate rows). Owner: whoever wires
  `RestoreView` into production (Section C).

### M2 — Minor, non-blocking: repeat-frame path skips commit-time and marker-after rechecks (native)

- Evidence: the commit-time marker/`Now` recheck
  (`Controller.mqh:749-762`) runs only inside
  `if (m_replay_staged.sequence > controller.service_sequence)`,
  and the marker-after poison check runs only inside
  `if (m_replay_needs_commit)`. A repeat frame (sequence equal to
  the accepted sequence) completes with only the attempt-start
  `Accept`; a marker swap between Timer calls during a repeat
  replay is therefore not caught at completion, and `m_service` is
  exposed ready.
- Why non-blocking: a repeat frame carries no new authority (its
  checkpoint is already committed); the attempt-start `Accept`
  still ran against the then-current marker and challenge; and in
  production, `Now` with a bound observation source fails closed
  on a marker mismatch at the next use (source-marker check in
  `Now`), so the stale ready status cannot silently authorize
  fresh clock reads. The Python mirror diverges here — it rechecks
  at completion for every ready frame (it has no sequence-advance
  gate and always commits) — which is why the Python marker test
  is stronger than the native repeat path.
- Fix (optional, small; re-review only the changed lines): run the
  marker + `Now` recheck on repeat completion as well, or document
  the repeat exemption explicitly in the `TimerOperatingReplay`
  comment. Owner: Section C / design owner.

### M3 — Minor, non-blocking: native failed-commit poisons the Controller flag while Python retries clean

- Evidence: native `Controller.Commit` sets `m_poisoned=true` on
  any journal failure, and `Timer` returns false before
  `MarkAccepted` — so no-accept-on-failed-commit holds, and the
  journal consumes the staged trailer even on refusal (no trailer
  leak, §2). Python `BoundedAdoption` returns `"error"` with no
  poison and a fresh driver retries cleanly. A native adoption
  retry is still possible (the cursor stays READY at the adopted
  head, phase restarts at 0, the commit-time recheck re-runs), but
  Observe/Driver stay suspended via the poison flag until the
  controller is reconciled/restarted.
- Why non-blocking: the safety property (no acceptance without a
  durable commit) holds in both languages; only the recovery shape
  differs, and the implementer disclosed the native behaviour
  ("Timer returns false on commit failure, the existing behaviour")
  rather than claiming a native retry test.
- Fix (optional): align the mirror note or document the native
  poison-on-commit-failure recovery path. Owner: whoever next
  touches Controller commit semantics.

### M4 — Minor, non-blocking: BeginScratch does not clear accepted cursor state

- Evidence: `ResetVerified` (`OperatingClock.mqh`, cursor private
  section) clears verified/target/walk/pending state but never
  touches `m_has_accepted`/`m_accepted_head`/`m_accepted_coverage`;
  only `Reset()` clears accepted state together with verified
  state. A non-suffix new target therefore scratch-restarts with
  stale accepted state retained.
- Why non-blocking (verified by reading the consumers):
  `ProvesCoverageAdvance` and `MarkAccepted` both compare the
  caller-supplied committed head/coverage against the stored
  accepted state, so stale accepted state can only match an
  unchanged commitment (correct) and refuses against a changed
  commitment. No bypass was found. The `Reset()` comment
  ("verified and accepted state are cleared together") is true for
  `Reset()` only, not for the `BeginScratch` path.
- Fix (optional, wording or one clear): either clear accepted state
  in `BeginScratch` or adjust the comment to state the exception.
  Owner: Section C.

### M5 — Minor, non-blocking (wording only): Advance's empty-head path calls ResetAndVerify despite the "never inside Advance" comment

- Evidence: `Advance` (`OperatingClock.mqh:1782`) delegates the
  empty head (`first_sequence==0 && last_sequence==0`) to
  `ResetAndVerify`, while the comment at `:1789` says
  `ResetAndVerify` remains "never inside Advance".
- Why non-blocking: the empty head carries zero records, so the
  delegation cannot verify anything unbounded; the boundedness
  claim is unaffected. It is a comment inaccuracy, not a code path
  problem.
- Fix (optional, wording only): qualify the comment ("except the
  zero-record empty head"). Owner: next touch.

### M6 — Minor, non-blocking: Python mirror divergences (caller-supplied marker, always-commit)

- Evidence: Python `timer_step` phase 0 compares the
  caller-supplied `marker_before` against `marker_now`
  (`clock_adoption.py`, phase-0 block) rather than reading a marker
  fresh as native does — a caller passing equal markers always
  bypasses that check (the tests pass honestly). Python
  `BoundedAdoption` also has no sequence-advance gate: it stages
  and commits a trailer for every ready frame, including repeats,
  where native commits only on sequence advance (see M2).
- Why non-blocking: these are mirror-interface consequences of
  dependency injection (markers/quotes are passed in, not read),
  not production paths; the safety properties the mirror is used to
  prove (bounded steps, PENDING installs nothing, commit recheck,
  no accept on failed commit) were all verified independently
  above. The mirror must not be quoted as proving native repeat
  behaviour.
- Owner: whoever next touches the Python mirror (Section C may
  align it).

### I1 — Informational, non-blocking, pre-existing scope note (NOT a Section B defect): service startup still full-replays

- Evidence: `Services/Loop.mqh:802` (`ConfigureProducer`) calls
  `m_proof_writer.Begin(...)`, which loops `BeginStep` to READY —
  a full-prefix replay once at service startup, before the first
  operating Step. `BeginStep` itself has no production caller yet;
  only tests drive it per call.
- Why recorded: the Section B boundedness claim is about the
  Controller Timer path, and that claim is true (Timer never calls
  `Begin` or `ResetAndVerify`). But bounded startup is currently
  API-only: until a production caller drives `BeginStep` once per
  Step (service startup or EA startup), the service still pays a
  full replay at startup. That cost is once-per-startup, not
  per-Timer, and is not a Timer regression.
- Owner: service owner / Section C (wire `BeginStep` per Step at
  startup if bounded startup is wanted).

### I2 — Informational, non-blocking: mid-Timer swap window after the final marker-after read

- Evidence: for advancing frames, the commit recheck (before
  commit) and the marker-after check (after commit, before
  `m_service` exposure) bracket the commit; a swap between the
  commit-recheck read and the commit is caught by marker-after
  (poison), and a swap between Timer calls is caught by the
  commit-time recheck (native marker test). A swap after the final
  marker-after read but before `m_service` assignment is not
  caught — the race itself remains code-reviewed only, exactly as
  the implementer states. No deterministic harness trigger exists
  for it (single-threaded MQL Timer call; the window is one
  assignment wide).
- Owner: Windows lane (note only; no code change proposed for
  Section B acceptance).

### I3 — Informational, non-blocking: Python work-count evidence does not mirror native walk cost

- Evidence: the Python cursor pre-reads ALL raw batch bytes at
  target setup (`ReplayCursor._set_target`), so its
  `decoded_delta` counts folds only; the report discloses this
  masking limitation honestly, and the corrupt-after-setup case is
  unobservable in Python (the native missing-middle case covers
  the same refusal shape). Correspondingly, Python multi-batch
  adoption takes steps == store batches, while native takes
  ~2B−1 `Advance` calls (walk + fold, anchor call overlapping).
  The native integration loop bounds (≤50) accommodate this for
  the 3-batch frame (needs 5) and the restart frame (needs ~6),
  but the Windows run — not the Python counts — must confirm the
  native call counts.
- Owner: Windows lane (confirm on the real run).

## 9. OPEN items (with owners) — carried, not closed by this review

1. **All 13 new native asserts + the reworked Timer/restart blocks
   — owner: Windows lane.** Require MT5 compile + run; until then
   WINDOWS-PENDING, not passes. Includes confirming the native
   call-count bounds (I3), the marker-block timing inside the
   3000 ms window across the two 1001 ms refresh waits (§4), and
   that no consumer ignores `End()`-style checks (carried Section A
   M2/M5 notes).
2. **Wrapped-head 768 decision — owner: design owner / Windows
   lane.** Still OPEN (817 > 768 under stored-head reading); no
   limit changed; options unchanged (raise the stored-head bound
   with production-binding margin and re-derive the 48 h total, or
   change the head format).
3. **Services fixture migration — owner: services owner.** Carried
   OPEN from P1P3; the 258 bound was never loosened.
4. **6 controller phase failures + ~299 s latency gap — owner:
   Windows lane (diagnostics owed).** Carried OPEN; untouched by
   Section B; no diagnostics fabricated.
5. **Registry I-4 convention — owner: Windows lane.** `suites.json`
   continues the literal+1-harness convention; before claiming any
   clock suite passes, the Windows lane must correct the registry
   to the OBSERVED runtime `case_count`, per the ROUND14 I-4 note.
6. **RestoreView production wiring — owner: Section C.** No
   production caller exists yet; wiring must pass the cursor's
   `VerifiedCoverage` output directly (M1) and should consider the
   repeat-path recheck (M2) and `BeginStep` per-Step startup
   driving (I1).
7. **Section A M1–M5, I1 — owner: as recorded in the Section A
   review.** Carried; untouched here. In particular Section A M1
   (Python mirror lacks native's empty-coverage proof-refs refusal)
   is still open; Section B deliberately did not fix it.
8. **Retained legacy Python sidecars (absent-optional) — owner:
   holder of retained sidecars / Windows lane.** Migrate by legacy
   decode → canonical re-encode before native consumption; no new
   legacy bytes may be produced.
9. **Marker-after race deterministic trigger — owner: Windows
   lane.** Between-Timer-calls case IS covered natively for
   advancing frames; the mid-Timer race itself is code-reviewed
   only (I2).
10. **Everything else from ROUND14/ROUND16 remains as previously
    recorded** (native Task 4 ceremony/export, real Observe ≥ 2
    days + rollover + accepted setup on the FINAL build, trust
    ceremony C1–C8, final freeze/review/certificate, user Live
    decision, Telegram only with separate permission, push only
    with separate go-ahead). Section B closes no gate, and the
    return status remains
    `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.

## 10. What a fix worker would need (if the minors are ever fixed)

- M1: pass cursor-verified coverage at the wiring site + optional
  native hardening (non-empty-view refusal, row validation).
  Mechanical; no full re-review needed if that is the only change.
- M2: optional repeat-completion recheck in `TimerOperatingReplay`
  or an explicit repeat-exemption comment. Re-review only the
  changed lines.
- M3: documentation only; no code change required for acceptance.
- M4, M5: wording/one-line changes; no re-review needed.
- M6: mirror alignment only; no production change.
- I1, I2, I3: owner decisions / Windows-run confirmations only.
- Any change to the replay bound, the commit ordering, the marker
  checks, or any guard/limit would need a fresh review of that
  change.
