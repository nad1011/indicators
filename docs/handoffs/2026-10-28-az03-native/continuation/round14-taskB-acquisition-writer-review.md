# AZ03 ROUND14 — Independent review of Task B ONLY (repair Tasks 2 + 3)

- Base: `1fee1330b9ae42e6d9ed34d36ef928b798b5ef80`, branch `feature/az03-native-mql5`, repo `nad1011/indicators`.
- Reviewed document: `continuation/round14-taskB-acquisition-writer-report.md` (implementer's claims),
  repair plan `docs/superpowers/plans/2026-10-30-az03-round14-clock-integration-repair.md`
  Tasks 2 and 3, the operating-clock design spec, and the C1b fix re-review (F1 harness
  lesson, open F2 absent-optional decision).
- Reviewer role: REVIEW ONLY. **No source, test, or registry file was modified. Nothing was
  pushed. No Live, no MT5, no Telegram, no production attach, no migration commit, no
  private state, no private values anywhere in this review.**
- **All 56 new native cases are NOT RUN.** This machine has no MT5/MetaEditor; native
  evidence below is code-reading only and must never be called passed.

## Verdict: FAIL

Task B is not acceptable as the foundation for Task C in its current state. The Python
mirror is largely correct and its 34 focused tests pass, but the native (production) path
contains a Critical defect in renewal-split handling (Finding C1) that breaks a
plan-required behavior and makes the dedicated native renewal-split case expected to fail
on Windows. Task C (Task 4 adoption, including the 2 Controller clock failures) must
**WAIT** for the C1 fix and a Windows re-run of the `clock_producer` suite — see
"Task C proceed-or-wait" at the end. The Important findings (I1–I5) should also be fixed
or explicitly decided before Task C completes; I1 and I3 in particular must be resolved
before any cross-language (Python) certification is claimed (Task 5).

## Reviewer's own test counts (re-run, not copied from the implementer)

- Command: `PYTHONPATH=src:tests python3 -m pytest -q
  tests/test_az03_native_clock_producer.py tests/test_az03_native_clock_producer_extra.py`
  from `~/workspace/az03/1fee133/`.
- Result: **34 passed, 0 failed, 0 skipped** in ~1 s. Breakdown by file content (counted
  from the test files, matching the run): main file 30 tests (11 Task 2 + 19 Task 3),
  extra file 4 tests. The implementer's 34/11/19/4 counts are confirmed.
- Native: **not run** (no MT5/MetaEditor on this machine). Recount only (see §6).

## Findings

### Critical

#### C1 — Native renewal-split prediction omits the broker offset, so a native split step is never taken and the native renewal-split case is expected to fail on Windows

- `mt5/Include/AZ03/Services/ClockProducer.mqh:345-347` (producer `Poll`, renewal branch):
  `derived_old = old.observed_utc*1000 + (uptime - old.pair_uptime_msc)` is a UTC
  prediction, but `q_old = quote.server_msc - derived_old` compares broker **server**
  time directly against it. With the only authorized offsets (7200/10800), `|q_old|` is
  ~7,200,000 / ~10,800,000 ms, so `q_old <= 2000` can never hold. The correct pattern is
  three lines above in the same function (`ClockProducer.mqh:296-298`): convert to UTC
  first (`quote_utc_msc = quote.server_msc - offset*1000`) and compare against the
  derived prediction — exactly what the Python mirror does
  (`src/az03_native/clock_producer.py:1015-1028`, `to_utc_msc` vs `predicted`).
- `mt5/Include/AZ03/OperatingClock.mqh:1299-1301` (cursor `FoldStepRow`, split exception):
  same defect: `predicted = nl.observed_utc*1000 + (uptime - pair_uptime)` (UTC) is
  compared against `tq.server_msc` (server time) without subtracting `nl.offset_seconds`.
  The split flag therefore never becomes true in the cursor either.
- Consequence in the producer: on the first post-renewal poll the code always takes the
  "shared quote valid under the new lease only" seed-only branch
  (`ClockProducer.mqh:348-362`): it commits a quote record only, retires the old lease,
  and never emits the closing step under the old lease. The shared interval
  (`[last_old_second+1, shared_second+1)`) is left uncovered at **every** native renewal,
  instead of being closed by the plan-required split step. The native case
  `clockprod_renewal_split_shared_quote` (`mt5/Tests/AZ03/ClockProducerCases.mqh:309`)
  asserts `renew_stepped && rows==2 && rows[1].server_from==1700010807 &&
  rows[1].server_until==1700010808`; with this bug the poll returns `stepped=false` and
  the view keeps 1 row, so that assertion is expected to **fail** on Windows. (The
  Python equivalent, `test_renewal_split_shared_quote`, passes because the Python
  producer/cursor compare in UTC correctly.)
- Consequence in the cursor: a genuine split step whose row extends past the old lease's
  expiry (the exact case the split exception exists for — a shared quote one second below
  the new lease anchor second) falls through to the non-split window check
  (`OperatingClock.mqh:1303-1307`, `utc_until > expires_utc` refuses) and is rejected.
  Split steps whose rows happen to stay inside the old window are still accepted via the
  non-split path, which is why the defect is latent for mid-window renewals and fatal at
  the boundary the exception was written for.
- Required fix (implementer-side, not applied by this reviewer): in
  `ClockProducer.mqh:345-347`, compare `quote.server_msc - old.offset_seconds*1000`
  against `derived_old`; in `OperatingClock.mqh:1299-1301`, compare
  `tq.server_msc - nl.offset_seconds*1000` against `predicted` (equivalently, add
  `offset*1000` to `predicted`). Then re-run the native `clock_producer` suite on
  Windows and confirm `clockprod_renewal_split_shared_quote` and
  `clockprod_renewal_split_replay_ready` pass. This is a fix to new Task B code, not a
  change to any legacy check.
- This finding is independent of the implementer's (correct) candidate-fit fix: the
  candidate-fit code (`OperatingClock.mqh:1092-1123`) does subtract the candidate offset
  before comparing against `ref_i`, and it matches the Python mirror's
  `check_candidate_offset` algebraically (`|mid - (ref + offset*1000)|`); that fix is
  verified correct and is **not** the defect reported here.

### Important

#### I1 — Python mirror does NOT implement the claimed full-total retained-byte semantics, and its cursor rejects native-produced heads (proven empirically)

- The implementer's report states `head.retained_byte_count` under the Task 3 writer is
  the FULL retained total (batches + artifacts + distinct head payloads + current pointer).
  That is true of the **native** writer only (`OperatingClock.mqh:1933`:
  `new_total = Retained - old_pointer + 2*wrapped_head + batch + artifact_bytes`).
- The **Python** writer counts batches only (`clock_producer.py:501,513-514`:
  `retained_byte_count += sum(len(wrapped batches))`; head payloads, artifacts, and the
  pointer are never added), and its capacity preflight (`clock_producer.py:501`) checks
  batches only against 1 GiB, undercounting physical retention by ~141 MB over a dense
  48 h run (172800 × 817-byte heads) plus artifacts.
- The **Python** cursor enforces exact batch equality (`clock_producer.py:851`:
  `_processed_bytes != head["retained_byte_count"]` → `operating_head_count`), while the
  **native** cursor enforces only the 1 GiB bound (`OperatingClock.mqh:1528`, no byte
  equality in `ResetAndVerify`/`Advance` final checks). The two cursors therefore disagree
  on what a valid head is.
- Empirical proof (reviewer-run, using the implementer's own fixtures): a booted Python
  producer's head has `retained_byte_count = 6410` (batches only) while
  `count_retained_bytes` reports physical total `8054` (batches 6410 + artifacts 10 +
  head payload 817 + pointer 817). Feeding the native-style head (retained = 8054) into
  the Python cursor returns `ERROR / operating_head_count`; the Python-style head
  returns `READY`. So a Python replay/certification of any native-produced stream (every
  pair carries artifacts) fails, while the native path is self-consistent. Task 5
  (truthful Python certification) cannot proceed on this mirror until one semantics is
  chosen and both languages implement it.
- Related minor overcount in the native formula: `artifact_bytes` is added unconditionally
  even when `PutArtifact` is a no-op because the artifact already exists
  (`OperatingClock.mqh:1799` early-return), so a repeated identical body (e.g. a repeated
  trace body) makes the native counter overstate the physical total. The direction is
  fail-closed (blocks earlier), but it breaks the "counted once by physical artifact"
  claim in that case.

#### I2 — Capacity: the stored (wrapped) head is 817 bytes, 49 over the plan's 768 figure as a stored-head bound; the 48 h total still passes, but the capacity test as specified does not

- Reviewer recomputation (independent run of `measure_capacity_components`): ordinary
  quote+step batch **1906 ≤ 4096** ✓; unwrapped retained head payload **350 ≤ 768** ✓;
  complete wrapped head **817**; 1024-reference coalesce record **8612**; record bound
  **355572 < 1048576** ✓; view segments **424 ≤ 512** ✓ (169 groups: 168 sealed + 1
  current + 255 tail); plan total **974716928** ✓; recomputed wrapped total
  **983184128**, reserve remaining **90557696** under 1 GiB ✓; reserve-use estimate
  **12696834 < 134217728** ✓. All implementer numbers reproduce exactly.
- Adjudication: the plan (`2026-10-30-az03-round14-clock-integration-repair.md:201`) says
  "each retained raw head <= 768 bytes" and builds its conservative total as
  `172800*(4096+768)+134217728`. The word "raw" supports the implementer's payload
  reading (350 ≤ 768 passes), and a wrapped head separately satisfies the plan's
  wrapper ≤ 1 MiB bound. **However**, the only head object actually retained on disk is
  the wrapped head: native `PutHead` (`OperatingClock.mqh:1810-1816`) stores the wrapped
  bytes as the head-payload artifact and again as the pointer file; the unwrapped payload
  is never stored separately. Read as a bound on the stored head — the object the
  capacity total must pay for per commit — 817 > 768 **violates** the component bound,
  and the plan states "a failed component bound fails this capacity test." The plan's own
  total is understated by exactly `172800 × 49 = 8467200` bytes on this reading.
- Judgement: **Important, not a footnote, and not a release-blocker on feasibility.**
  The corrected total (983184128) still fits 1 GiB with 90.6 MB margin, so bounded
  48 h feasibility stands; but Task B may not claim the capacity test PASSED as
  specified until the bound is amended by design decision (e.g. restate 768 as the
  unwrapped-payload bound and re-derive the total with wrapped heads, or raise the
  stored-head bound to ≥ 817 with the total recomputed accordingly). The current Python
  capacity test (`test_dense_48h_record_segment_byte_budget`) asserts only
  `raw_head <= 768` and `total_48h_wrapped < 1 GiB`; it does **not** enforce any bound
  on the wrapped head, so under the stored-head reading the test sidesteps the failing
  component instead of enforcing it. (The single pointer file, ~817 bytes, is not
  multiplied per commit and is immaterial against the 90.6 MB margin; it is covered by
  the plan's reserve class "pointers".)

#### I3 — Python mirror's acquisition quote digest uses milliseconds; native uses seconds, so a Python-produced lease is refused by the native cursor

- Python (`clock_producer.py:1528-1532`): `quote_sample_digest = SHA256("|".join(
  server_msc for all four quotes))` — raw millisecond values.
- Native (`ClockProducer.mqh:254`, `AZClockAcquisitionQuoteDigest` at
  `OperatingClock.mqh:1137-1143`): the digest text uses broker **seconds**
  (`before/1000`, `after/1000`, …). The native case's expected digest is verified by
  this reviewer: `SHA256("1700010799|1700010800|1700010800|1700010802") =
  9ea6db2a…8641`, exactly the value asserted at `ClockProducerCases.mqh:178`. The
  per-request sample digests agree in both languages (verified: cloudflare
  `3840d0b0…27900`, google `92be99c4…5c83`).
- The native cursor recomputes all three sample digests and refuses on mismatch
  (`OperatingClock.mqh:1375-1382`); the Python cursor never recomputes sample digests
  (`clock_producer.py:945-985` fold-lease checks structure, refs, Dates, normalization,
  and candidate fit only). So Python tests pass while a Python-produced lease would be
  refused natively with `operating_lease_proof`. The Python mirror is the outlier
  (the native seconds text is the one independently computed for the native fixture);
  the fix is to use `server_msc // 1000` in the Python quote digest. Fail-closed
  direction (refusal, not wrongful acceptance), but it blocks cross-language replay and
  Task 5 certification. No frozen bytes are involved (new Task B code only).

#### I4 — Native producer stamps `policy.id` as the record lineage id, not the plan's digest-bound `lineage-<generation>-<policy_digest>`; Python uses the digest-bound form

- Native: every producer record lineage is `m_policy.id` (`ClockProducer.mqh:262, 313,
  334, 355, 387, 414`), and `Loop.ConfigureProducer` builds the cursor lineage with
  `id = m_operating_policy.id` (`Loop.mqh:797`). Python: `lineage-<generation>-
  <policy_digest>` (`clock_producer.py`, `ClockProducer.lineage_id`, where
  `policy_digest` is SHA256 of the full encoded policy, `service_contracts.py:954-955`).
- The plan requires the digest-bound form precisely so that "service policy
  build/reference alteration with otherwise identical id/generation/history/offset cannot
  hide behind the lease's shorter fields." The native structural check
  (`AZClockLeaseStructural`, `OperatingClock.mqh:463-472`) verifies id, generation,
  historical digest, and offset — but **not** build/reference/config bytes — so two
  policies sharing id/generation/history/offset but differing in build/reference produce
  the same native lineage id, and a lineage list containing two entries with the same id
  breaks the cursor's index-based active/frozen distinction (`RoleOf`,
  `OperatingClock.mqh:1273-1281`). A Python-produced stream replayed natively (or vice
  versa) also fails lineage matching outright, since the ids differ for the same policy.
- This does not by itself grant authority (the supplied lineage descriptor's policy is
  still structurally checked, and Task 4 adoption checks go further), so it is graded
  Important rather than Critical — but Task C must not assume `lineage_id` alone binds
  policy bytes on the native path, and the divergence must be resolved (one canonical
  form) before adoption relies on lineage identity.

#### I5 — Native head-pointer publish is not atomic: delete-then-move loses the only pointer on a crash in the window, and `Begin` then resets the stream

- Native `CAZFileProofStore.PutBytesAtomic` (`OperatingClock.mqh:1785-1800`) does
  `FileDelete(final)` then `FileMove(staged, final)` without the rewrite flag. For the
  head pointer (`clock-proof-head.bin`), which exists on every commit after the first,
  **every** pointer publish passes through a window in which the old pointer is deleted
  and the new one is not yet moved. A crash in that window leaves no pointer file.
- `Begin` (`OperatingClock.mqh:1878-1886`) treats a missing pointer as an empty stream
  (`m_has_head=false`, next sequence 1). The retained batches/artifacts survive, but the
  new head forks from sequence 1 and the previously accepted head/coverage becomes
  unreachable through the new head — an availability/continuity loss for Observe (the
  controller side would fail closed, since the new head would not equal the accepted
  head, but continuity is still broken).
- The codebase already demonstrates the safer pattern in the same task:
  `ServiceInputs.mqh:113-116,135` publishes via `FileMove(..., FILE_COMMON|FILE_REWRITE)`
  with no delete. The Python mirror uses `os.replace` (atomic). Fix: use the rewrite
  flag in `PutBytesAtomic` (and confirm on Windows that the move is a replace, not
  delete-then-create). Batch/artifact publishes are safe under the current code because
  their callers return early when the final already exists, so the delete path only runs
  when the final is absent; only the pointer is destructively replaced.

### Minor

- **M1 — Native `ResetAndVerify` folds the whole prefix synchronously; Python slices it.**
  Native `ResetAndVerify` (`OperatingClock.mqh:1598-1624`) walks all batches
  (`WalkBack`, `OperatingClock.mqh:1540-1569`, materializing every record) and folds them
  in one call, while the Python cursor decodes one batch (≤ 256 records) per
  `_process` call and returns PENDING for multi-batch targets (proven by the Python test
  `test_replay_pending_distinct_from_corrupt`, which asserts PENDING for a > 256-record
  target). `Advance` is correctly bounded to one batch per call in both languages, and
  `Begin` does verify the full prefix before allocating sequence, as required — but the
  plan's "restart verifies all retained bytes in ≤ 256-record slices" is not met by the
  native startup path, and the native walk's full materialization is the memory-heavy
  shape the plan's bounded-replay design was trying to avoid. Not authority-affecting;
  flag for the Task C/Windows lane to confirm startup latency on a long stream.
- **M2 — Native record-size check is payload-only; Python checks the full encoded record.**
  Native `CommitInner` (`OperatingClock.mqh:1917`) refuses only when
  `ArraySize(record.payload) > 65536`; Python checks the full canonical record bytes
  (`clock_producer.py:476-481`). A payload just under 64 KiB plus record framing could
  exceed 64 KiB encoded in native. No Task B payload comes close (largest measured:
  1024-reference coalesce record 8612 bytes), so this is latent only.
- **M3 — Native writer refuses multi-batch commits instead of splitting; Python splits.**
  Native `CommitInner` refuses `n > 256` (`OperatingClock.mqh:1913`); Python splits a
  commit into ≤ 256-record batches (`clock_producer.py:484-496`). Fail-closed and
  unreachable from the Task B producer (max 7 records per pair batch, 3 per poll batch);
  noted for API parity only.
- **M4 — Transition descriptor linkage is not verified in either replay.**
  Neither cursor checks that a transition record's `lineage_id` suffix equals
  `transition-<SHA256(descriptor payload)>` as the plan specifies; both accept any
  `transition-` prefix and validate only field presence/generation ordering (Python
  `clock_producer.py:1040-1056`; native `OperatingClock.mqh:1485-1500`). Transitions
  install nothing (evidence only), and Task 4 activation must resolve the descriptor
  anyway, so this is a completeness gap in replay validation, not an authority hole.
  The Python orphan tests use placeholder descriptor digests, which is consistent with
  this gap — the "valid transition" in those tests is field-valid only.
- **M5 — Native staged pair does not recheck the challenge between its two `PairStep`
  calls; Python rechecks after each request.** Native freezes the challenge at
  `Configure` (`ClockProducer.mqh:198-206`, "never re-read during the pair"). If the
  challenge changed mid-pair, the resulting lease would carry a stale nonce and the
  runtime's `Now()` challenge-equality check (`OperatingClock.mqh:437-444`) would refuse
  it at consumption — fail-closed, but a liveness consideration for Task 4's challenge
  lifecycle, not a Task B correctness failure. Also noted: `CAZClockRuntime.
  ConfigureObservationSource` (`OperatingClock.mqh:355-359`) exists as the plan requires
  but has **no caller** in Task B; binding the controller runtime's source is Task 4 work.
- **M6 — Test weaknesses (Python).** `test_pair_normalizes_sequential_dates` admits in
  its own comment that the rollover/minute-boundary case is not actually exercised (the
  second pair reuses the same fixture, so equality is trivial); the 2000/2001 boundary is
  tested on the normalizer only, not on the candidate-fit midpoint check; and the
  quote-sample digest is asserted nowhere in Python (which is how I3 survived). These do
  not invalidate the passing suite, but the rollover and candidate-fit-boundary vectors
  should be added when I3/C1 are fixed.

## Claim-by-claim verification summary (Task 2)

- Per-request bracketing (fresh quote before AND after EACH HTTP request, 4 reads per
  pair): **verified** — native `PairStep` (`ClockProducer.mqh:213-227`, staged one request
  per call) and Python `acquire_pair` both bracket each request; native case asserts
  `QuotesUsed()==4` (`ClockProducerCases.mqh:170`); Python test asserts `source.calls==4`.
- Actual server/login/symbol checks, `SymbolInfoTick` bid/ask/`time_msc`, uptime
  independent of tick epoch: **verified** — `CAZNativeClockObservationSource.Quote`
  (`ClockProducer.mqh:54-68`): account server/login equality, exact-symbol
  `SymbolInfoTick`, `bid>0`, `ask>=bid`, `time_msc>0`, `observed_uptime_msc =
  GetTickCount64()`.
- Transport brackets `WebRequest` with same-host uptime; `raw_body[]` before decoding:
  **verified** — `Transport.mqh:100-108` (`start_msc`/`end_msc` around `WebRequest`) and
  `AZServiceDecodeResponse` (`Transport.mqh:55-62`, raw bytes copied before `body` text
  decoding, empty body kept as zero-length).
- Exact normalization (`mid_i`, `ref_i = Date_i*1000+500`, pair-uptime freeze, `p_i`
  projection, `|p_0-p_1| <= 2000`, anchor, `lease.observed_utc`): **verified** in both
  languages (`OperatingClock.mqh:1083-1091`; `clock_producer.py:normalize_pair`).
  Candidate-fit fix (subtract candidate offset before comparing broker midpoints against
  UTC `ref_i`): **verified correct** and exactly matching the Python mirror
  (`OperatingClock.mqh:1098-1105` vs `clock_producer.py:check_candidate_offset`).
  7200/10800 unique fit, exactly one equal to authorized offset: **verified** in both.
- One HTTP per Step; no second scheduler in Loop: **verified** — `PairStep` performs
  exactly one request per call, `Poll` performs none, `Loop.Step` selects a single action
  per Step and polls on non-clock Steps without HTTP (`Loop.mqh:911-920, 927-947`).
- Zero Telegram operations in the acquisition path: **verified** — no Telegram reference
  in `ClockProducer.mqh` (only the comment stating its absence) and `telegram_ops`
  stays 0 in the Python producer.
- Historical mapping only for first bootstrap overlap; renewals use prior validated
  continuation: **verified** — Python `_check_bootstrap` gated on `_pending_first`;
  native seed overlap gated on `m_first_post_pair_pending` (set false for renewals).
- 300/60 s scheduling from provider uptime: **verified** — `PairDue` uses
  `uptime >= pair_uptime + 300000` and `FailPair` arms `UptimeMsc() + 60000`
  (`ClockProducer.mqh:147,180`); Loop's `m_next_clock` server-second values are
  scheduling hints only and cannot move the uptime-gated renewal deadline.
- `SetBoundQuote` harness-only; production uses the `SymbolInfoTick` provider:
  **verified** — `AZ03Network.mq5:59-61` calls the `Configure` overload with `NULL`
  (native provider bound in `Loop.mqh:775-780`, marker set from the published process
  marker), and never calls `SetBoundQuote`; `Loop.Configure` overload with the
  optional source parameter and `CAZClockRuntime.ConfigureObservationSource` exist as
  the plan requires (runtime binding itself unwired until Task 4 — see M5).
- Renewal split under both adjacent leases: **NOT verified — fails natively (C1)**;
  Python correct, native broken in both producer and cursor.

## Claim-by-claim verification summary (Task 3)

- Flush order artifacts → batch → head payload → latest pointer → frame; writer state
  advances only after pointer publish: **verified** in both (native `CommitInner`
  `OperatingClock.mqh:1938-1947`; Python `commit`, `clock_producer.py:523-545`), with
  the I5 pointer-atomicity caveat on the native side and the honestly-reported Python
  fault-injection semantics (pointer stage publishes the pointer but no frame references
  the new head; writer state stays old).
- `Begin` restores + verifies the FULL retained prefix before allocating sequence:
  **verified** (native `Begin` → cursor `ResetAndVerify`; Python `begin` → cursor to
  READY), with the M1 slicing caveat.
- One writer transaction at a time: **verified natively** (`m_in_transaction`,
  `OperatingClock.mqh:1905-1909`); Python relies on caller serialization (no busy flag).
- Bounded staging basenames (`a.tmp`/`b.tmp`/`h.tmp`, `stg.tmp`) + 259-unit preflight +
  specific refusal: **verified** — native `PutBytesAtomic` staging, `ServiceInputs.mqh:
  84-96,132-135`, `AZOperatingProofPathCapacity` (`OperatingClock.mqh:35-49`: finals
  +83/+86/+20 ≤ 259, `operating_path_capacity` refusal); staging paths are strictly
  shorter than the finals they shadow, so final-capacity preflight covers them.
- Half-open second+1 step rows (`floor(server_msc/1000)+1`, `provenance="operating"`,
  `version="observed-second-v1"`), no seed/backfill, first post-pair quote produces no
  step until a subsequent advancing quote: **verified** in both producer and cursor.
- Renewal split: **Python verified; native failed (C1)**.
- Fresh process marker before any usable frame: **verified natively** (base `Configure`
  publishes the marker; the overload calls base `Configure` exactly once,
  `Loop.mqh:770-780`); Python mirrors it as an initial `marker_published=True`
  simplification.
- Cursor semantics (ResetAndVerify full replay; Advance ≤ 256 records per call; suffix
  walks to the exact verified last batch; PENDING empty error/no capability; ERROR with
  refusal code; READY verified-not-authority; idempotent repeated head; `MarkAccepted`
  cursor-state only): **verified** in both, except the M1 ResetAndVerify slicing
  divergence and the I1 byte-semantics divergence.
- `ProvesCoverageAdvance` against exact last `MarkAccepted` state + completely verified
  READY target with intervening transitions replayed in temporary state: **verified** in
  substance — Python temp-folds intervening step/coalesce records and compares
  byte-for-byte (`clock_producer.py:1147-1210`); native checks accepted/target head and
  coverage equality against the verified coverage plus transition sequence order
  (`OperatingClock.mqh:1697-1720`). Both require the READY target; neither rewrites
  `C.previous_digest` or manufactures a replacement final coverage.
- PENDING vs ERROR vs READY; idempotent repeated head; suffix links to the exact accepted
  head: **verified** (native `Advance` walk must reach `m_verified_last_batch_*`;
  Python `_is_suffix` must reach the old chain's last batch; corrupt-head case returns
  ERROR with a non-empty code in both).
- Coalescing (≤ 1024 raw refs, never a coalesce as a raw step, groups after 256/512/768/
  1024, seal at 1024, ≤ 255 tail rows, gaps/offsets/lineages force separate groups):
  **verified** — Python thresholds + group-reset-before-counting + 1200-step
  instrumentation (max coalesce-ref count ≤ 4, view ≤ 424); native group-prefix
  requirement (`OperatingClock.mqh:1435-1445`, refs must equal the current group's raw-step
  prefix in order), seal at 1024, group reset on discontinuity/lineage change. Native
  proves the mechanism at small scale (3-step coalesce, 1025-ref and nesting refusals)
  as the report honestly states; the 256/512/768/1024 thresholds at full scale are
  Python-only evidence.
- Batch/record/wrapper size enforcement (record ≤ 64 KiB, wrapper ≤ 1 MiB, split batches
  never reduce retention): **verified in Python** (full-record check + split into
  ≤ 256-record batches); **native with M2/M3 caveats** (payload-only record check,
  single-batch refusal instead of split, wrapper bound via the committed wrapper codec).
- Empty-artifact fix (present-empty SHA-valid in both Python and native `ReadArtifact`,
  absent still fails with `operating_artifact_missing`): **verified** — native
  `ReadArtifact` (`OperatingClock.mqh:1761-1779`, `size <= 1048576` allows 0 + SHA check,
  absent → open failure); Python `FileProofStore.read_artifact` (present-empty returned,
  absent raises) and the pair-fixture empty Google body replaying READY, then ERROR after
  deletion. The generic SHA256(empty) fix from `f1ddeac` is correctly not redone.

## The two reviewer-awareness items — judgements

### (a) Retained-byte semantics count the full total; legacy batch-only replay check claimed not applicable to writer heads

**Judgement: the legacy check itself is NOT weakened, but the claim as implemented is
only half true and creates a contract hazard.** `AZClockProofReplay` is untouched: it
still enforces batch-byte equality and the 4096-batch cap (`OperatingClock.mqh:867-909`),
so no frozen check was relaxed — it simply does not accept writer-produced heads, and
the new cursor is the designated path for them. That fork is plan-directed (the plan's
counting rule counts batches, bodies, descriptors, head payloads, and pointers). The
hazard is that "writer head" now means two different things: native heads carry the full
total (I1), Python heads carry batches only, and a reader cannot tell from the head
alone which semantics produced it. The legacy function is safe; the cross-language head
contract is not yet coherent. This must be resolved (one semantics, both languages)
before Task 5 certification, but it is not a reason to re-open the legacy replay.

### (b) The new cursor drops the legacy 4096-batch cap in favor of the plan's record/byte bounds

**Judgement: plan-directed, and NOT a weakening of a frozen guard.** The legacy replay
keeps its cap untouched (`OperatingClock.mqh:903`); the new cursor's `WalkBack`
explicitly documents the removal (`OperatingClock.mqh:1557-1564`: a per-poll writer
exceeds 4096 batches within ~68 minutes of dense operation, so the plan's
≤ 1048576-record and ≤ 1 GiB-byte bounds are the operative limits, enforced in
`VerifyHeadBasics` and the writer preflight). The residual risk is not the missing cap
but M1: `ResetAndVerify`'s synchronous full fold, which is where a long chain could
block a Step. `Advance` remains bounded (one batch per call) in both languages.

## RED-quality judgement

The implementer's "RED then GREEN" narrative is **accurately reported but overstated as
RED evidence**: the reported RED was a test-collection `ImportError` because
`clock_producer.py` did not exist yet. No test ever failed against a wrong
implementation, so RED here demonstrates test-first file creation, not
behavioral failure detection. That said, the tests themselves are **genuinely
mutation-sensitive by reading** (no source was modified to prove this — review-only):
- `test_gap_3000_allowed_3001_refused` fails if the gap bound is `>= 3000` (first case)
  or `> 3001` (second case) — a true boundary pair.
- `test_empty_artifact_sha_valid` fails if empty is treated as missing (READY leg) or
  if absent returns empty (ERROR leg) — a true present-vs-absent pair.
- `test_orphan_transition_head_before_controller_commit` fails if a transition installed
  coverage/policy/lineage (rows would change) — a true authority-separation test.
- `test_pair_normalized_disagreement_2000_allowed_2001_refused` fails on any tolerance
  change in the normalizer; the 1200-step instrumentation fails on any re-read,
  re-decode, or > 4 coalesce-reference regression.
- Weak spots (M6): rollover is admitted untested, candidate-fit midpoint boundaries are
  not directly tested in Python, and the quote-sample digest is asserted nowhere in
  Python (hence I3). Overall test strength for the **Python** implementation: **good**.
  For the **native** implementation: **unproven** — the native cases are well-shaped
  (straight-line asserts, exact lease fields, exact digests, boundary values) but NOT RUN,
  and code reading shows at least one of them (renewal split) is expected to fail. GREEN
  Python tests must not be read as evidence about native behavior.

## Registration and harness

- Mechanical recount (comment-stripped `AZAssert(` occurrences in
  `mt5/Tests/AZ03/ClockProducerCases.mqh`): **56** — the raw `grep -c` of 58 includes 2
  comment lines (lines 6–7) that mention `AZAssert` in prose. `suites.json`:
  `clock_producer` **0 → 56**, total **3473 → 3529** (recomputed sum of all suite counts
  = 3529; all other suite counts match the previously recorded values, e.g. controller
  329, broker_sessions 133, execution 234). No `.git` metadata exists in this tree, so
  this is arithmetic verification against the recorded baseline, not a git diff — the
  pushing agent must still run a real git diff before any push.
- F1 lesson applied: `AZClockProducerCases()` returns `string` (line 127) and returns a
  real JSON fragment (lines 485–486: `"clock_producer":{"passed":…,"failed":…}`); no
  void-in-expression defect.
- Harness + ps1 mapping consistent: `AZ03Harness.mq5:224-225` (`#ifdef
  AZ03_CLOCK_PRODUCER_SUITE` → `extra_cases=","+AZClockProducerCases()`) matches the
  `clock_provisioning` block pattern directly above it; `scripts/test_az03_mql5.ps1:249`
  defines `AZ03_CLOCK_PRODUCER_SUITE` for suite `clock_producer`, matching every other
  suite's pattern.
- **All native cases remain NOT RUN and must never be called passed.** The Windows lane
  must confirm the 3529 total and 0 failures for `clock_producer`.

## Scope discipline

- **Confirmed absent:** no Stage/Confirm/adoption/readiness/journal wiring in any Task B
  file (`MarkAccepted` is cursor-state only in both languages; the journal transaction
  behind it is explicitly Task 4 and unwired). No trading-rule, risk, limit, or
  frozen-byte change was found: legacy `AZClockLeaseAcquire` (pair-wide) is still present
  with its original signature (`ClockEvidence.mqh:211`), legacy `AZClockProofReplay`
  retains its 4096-batch cap and batch-byte equality, and the Task B additions are new
  functions/classes or the additive internal struct field `AZHttpReply.raw_body[]`
  (not a serialized contract). No C1b codec function was modified in the files reviewed.
- **F2 still open, correctly not silently fixed:** absent-optional coverage is recorded
  as LIMITED in the Python module docstring (`clock_producer.py:33-37`) and in the
  implementer's report; all fixtures use present optionals only. Task B cannot be
  accepted complete for general maps with absent optionals until F2 is decided.
- **Unapproved authority-changing refinement:** none found in the authority sense — no
  change to who can authorize policy, admit readiness, or alter a frozen encoding.
  Two plan-fidelity deviations are recorded instead as I2 (capacity bound reading) and
  I4 (lineage-id form); neither grants authority, but both need a design decision before
  Task C relies on them.

## Task C proceed-or-wait

**Task C MUST WAIT.** Gating fix (Critical C1, both native sites, no other file needs to
change for this item):

1. `mt5/Include/AZ03/Services/ClockProducer.mqh:345-347` — compare the shared quote in
   UTC: `quote_utc = quote.server_msc - old.offset_seconds*1000`, then
   `|quote_utc - derived_old| <= 2000`.
2. `mt5/Include/AZ03/OperatingClock.mqh:1299-1301` — compare the to-quote in UTC:
   `dq = (tq.server_msc - nl.offset_seconds*1000) - predicted`, `|dq| <= 2000`.
3. Re-run the native `clock_producer` suite on Windows and confirm
   `clockprod_renewal_split_shared_quote` and `clockprod_renewal_split_replay_ready`
   pass, plus the 3529 total with 0 failures for the suite.

Before Task C **completes** (not just starts), I1–I5 should also be fixed or explicitly
decided: I1 (one retained-byte semantics, both languages) and I3 (Python quote digest
to seconds) before any Python certification is claimed; I4 (one canonical lineage-id
form) before adoption relies on lineage identity; I2 (capacity-bound amendment) before
the capacity test is claimed PASSED; I5 (atomic pointer replace) before Observe
continuity is trusted across crashes. The 2 Controller clock failures remain Task C's
own scope and are not addressed by this Task B review; nothing here should be read as
clearing them.
