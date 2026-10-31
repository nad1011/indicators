# AZ03 ROUND14 — Task B report: per-request pair acquisition (Task 2) + continuous coverage, immutable global writer, bounded replay (Task 3)

- Base: `1fee1330b9ae42e6d9ed34d36ef928b798b5ef80`, branch `feature/az03-native-mql5`, repo `nad1011/indicators`.
- Local tree only. **Nothing pushed, no PR, no merge, no Live, no MT5, no Telegram, no production attach, no migration commit, no private state.**
- **Every native case below is NOT RUN.** This machine has no MT5/MetaEditor; all 56 new native cases are WINDOWS-PENDING and must never be called passed.
- Python evidence is GREEN (34 passed) on this machine. Native evidence is code-review only (re-reading: brace/paren balance checked mechanically on all touched MQL files — all balanced; field order checked against the plan; identifiers checked against existing headers).
- No private values anywhere in this report.

## Part 1 — Task 2: real per-request pair acquisition

### What was built

- `mt5/Include/AZ03/Services/ClockProducer.mqh` (new): `CAZNativeClockObservationSource` (GetTickCount64 + SymbolInfoTick on the exact bound symbol + actual server/login check + `MqlTick.time_msc` + independent observation uptime) and `CAZClockProducer` (staged pair acquisition, continuity polls, coalesce groups, producer view).
- `mt5/Include/AZ03/Services/ClockEvidence.mqh` (+): `AZClockPairRequest` + `AZClockPairRequestFromReply` — one request's validation (status, duration ≤ 3000 ms, Date parse, cache refusal, enclosure by its OWN before/after quote uptimes). Legacy `AZClockLeaseAcquire` (pair-wide) is untouched.
- `mt5/Include/AZ03/Services/Transport.mqh` (+): `AZHttpReply.raw_body[]`, populated from the actual WebRequest result BEFORE text decoding (internal struct field, not a serialized contract). Artifacts hash/store these exact bytes, including an empty 204 body.
- `mt5/Include/AZ03/Services/Loop.mqh` (+): `Configure` overload with an optional `IAZClockObservationSource*` parameter (NULL binds the native provider); `ConfigureProducer`, `OperatingProducerStep`, `SyncOperatingFromProducer`; Step fork (producer owns the clock action when a source is bound and a policy is provisioned; continuity polls run on every non-clock Step too). HTTP fairness is unchanged: the loop still performs at most one HTTP request per Step, and the producer performs exactly one request per `PairStep` call (staged: cloudflare first, google second) and zero per `Poll`. No second scheduler was added. `SetBoundQuote` is kept and documented as harness-compatibility only.
- `mt5/Services/AZ03Network.mq5` (+): calls the new `Configure` overload with NULL (native provider). It still never calls `SetBoundQuote`.
- `mt5/Include/AZ03/OperatingClock.mqh` (+): `IAZClockObservationSource` declaration, `CAZClockRuntime.ConfigureObservationSource` (when bound, `Now()` requires the supplied quote to match a fresh source observation for the bound symbol), `AZClockPairNormalizeAndFit` + `AZClockPairCandidateFit` (exact plan formula, shared by producer and cursor), per-request sample-digest helpers.

### Production-provider resolution (explicit, as required)

- The ROUND13 residual — AZ03Network never called SetBoundQuote — is answered in code by the per-request `SymbolInfoTick` provider, NOT by calling SetBoundQuote. SetBoundQuote remains harness-compatibility only and can never satisfy per-request production proof.
- The approved per-request bracket design is kept: one fresh quote before AND after EACH HTTP request. A single quote before each Step or a pair-wide bracket cannot satisfy it, and there is no pair-level alternative in this plan.
- Provider behavior: checks actual server/login and the requested symbol, the SymbolInfoTick result, bid/ask and `time_msc`; records quote observation uptime independently of tick epoch; Transport brackets the actual WebRequest with current same-host uptime.
- Zero Telegram transport/credential/outbox operations exist in the acquisition path (the producer has no Telegram reference at all).
- Exact normalization is pinned with fixtures (see below): `mid_i`, `ref_i = Date_i*1000+500`, `p_i = ref_i + (pair_uptime - mid_i)`, `|p_0-p_1| <= 2000`, `anchor_msc`, `lease.observed_utc = floor(anchor_msc/1000)`. Candidate fit (7200/10800) checks each request's broker quote midpoint and each before/after quote prediction, all within 2000 ms after quantization; exactly one candidate must equal the authorized offset. Date rounding and lease-second quantization live inside the existing tolerance — no extra tolerance. Replay recomputes the same values from raw timestamps.
- Historical mapping is checked ONLY for first startup/bootstrap overlap and candidate-map validation; renewals of the same confirmed policy use prior validated continuation, independent UTC and actual quotes. A fresh post-gap pair cannot reconstruct coverage inside the gap. Scheduling uses provider uptime for the 300/60 s cadences; broker time and machine UTC cannot move renewal deadlines.

### Finding fixed during this task (native candidate-fit midpoint bug)

While designing the native fixture, the first draft of `AZClockPairCandidateFit` compared the broker quote midpoint directly against `ref_i`. That is wrong: broker quotes are server time and `ref_i` is UTC, so no genuine pair could fit. The fix subtracts the candidate offset before comparing (`midpoint - offset*1000` against `ref_i`), which matches the Python mirror's `check_candidate_offset` (`abs(midpoint - (ref + offset*1000))`) exactly, verified by reading the Python code. This is a fix to new Task B code, not a change to any legacy check (the legacy replay's pair check uses Date difference only and is untouched).

### Python tests — Task 2 (RED then GREEN)

- RED demonstrated first: test collection failed with `ImportError: cannot import name 'clock_producer'` (module did not exist yet).
- GREEN: **11 passed** (Task 2 group in `tests/test_az03_native_clock_producer.py`): `producer_exact_bound_symbol`, `producer_wrong_account_refuses`, `http_each_request_has_actual_before_after`, `pair_challenge_frozen_before_first_http`, `pair_normalizes_sequential_dates`, `pair_normalized_disagreement_2000_allowed_2001_refused`, `initial_pair_bootstrap_overlap_required`, `renewal_past_historical_endpoint`, `retry_never_extends_expiry`, `slow_step_creates_gap`, `one_http_per_step_disabled_delivery`.
- A completed pair asserts four actual quote reads, request timestamps enclosed by their own quote uptimes, HTTP 200/204/cache rules, unique 7200/10800 fit, and unchanged confirmed policy/lease on failed renewal.

### Native cases — Task 2 (NOT RUN, WINDOWS-PENDING)

Native Task 2 cases live in the new `clock_producer` suite (see Part 3 for the full count). Fixture (mirrors the Python fixture, independent vectors): binding `round14-fixture` / `1` / `NAS100` / `1`, offset 10800, pair uptimes (10000, 10100, 11000, 11100, 12500), Dates 1700000000/1700000001 (Tue, 14 Nov 2023 22:13:20/21 GMT), acquisition quote seconds (1700010799, 1700010800, 1700010800, 1700010802). Lease pins asserted natively: `observed_utc` 1700000002, `observed_server` 1700010802, `expires_utc` 1700000602, `expires_server` 1700011402, id `az03-clock-lease-1700000002-policy-1`. Sample digests asserted natively (SHA256 of the per-request texts, computed independently in Python with hashlib, not re-encoded by the header under test): cloudflare `3840d0b0…27900`, google `92be99c4…5c83`, quotes `9ea6db2a…8641`; renewal digests `df6da1c7…`, `326be260…`, `2df42582…`.

## Part 2 — Task 3: continuous coverage, immutable global writer, bounded replay

### What was built

- `mt5/Include/AZ03/OperatingClock.mqh` (+):
  - `CAZClockReplayCursor` — `ResetAndVerify` (startup full replay), `Advance` (resumes without resetting; at most one new batch, ≤ 256 records, per call; PENDING has an empty error and confers no capability; ERROR supplies a refusal code; READY means completely verified, not committed authority), `ProvesCoverageAdvance` (accepted head/coverage must equal the exact last `MarkAccepted` state, target must equal the completely verified READY target, intervening retained transitions replayed in temporary state from the stored transition list), `MarkAccepted` (cursor operation only — see "No authority wiring" below). Repeated head is idempotent. Suffix links must reach the EXACT accepted head, not merely any older hash. Every record is validated under its own retained lineage; frozen old-lineage coverage is compared, never expanded; only current active-lineage coverage is returned. New record kind/schema/lineage refuses; prefix corruption found by re-read/startup refuses.
  - `CAZClockProofWriter` — `Begin` restores the global writer head and verifies the full retained prefix at process startup BEFORE allocating the next sequence, and restores no runtime anchors. One bound transaction at a time. Preflight (record ≤ 64 KiB, batch 1..256, wrapper ≤ 1 MiB, record/byte capacity, absolute path capacity) runs before any store write. Flush order: artifacts → immutable batch → immutable head payload → latest head pointer → referencing frame (the frame is the producer's job; writer state advances only after the pointer publish).
  - `CAZFileProofStore` (+) — `PutBatch`/`PutArtifact`/`PutHead`/`LatestHead` with bounded short same-directory staging basenames (`a.tmp`, `b.tmp`, `h.tmp`); **the empty-artifact fix** (below); path-capacity preflight for absolute homes (relative Common homes skip it — their absolute expansion is MT5-controlled — and are never guessed/relocated).
  - Step rows: `provenance="operating"`, `version="observed-second-v1"`, boundaries `floor(from_quote.server_msc/1000)+1` and `floor(to_quote.server_msc/1000)+1`. The first post-pair active-lease quote requires historical overlap through its second+1 and produces NO step until a subsequent advancing quote — no seed/backfill record, no uncovered initial second. Renewal quotes must be valid under both adjacent leases; split there (with the principled split exception: the original second-window check is wrong for a shared quote that sits one second below the new lease anchor second while agreeing within 2000 ms — replaced by the agreement check).
  - Coalescing: ≤ 1024 raw-step references per payload, never a coalesce as a raw step; within one contiguous same-offset/policy/lineage group, coalesces after 256/512/768/1024 raw steps, each naming the full group's raw-step prefix; a subsequent coalesce removes existing view rows wholly covered by its reconstructed exact span (including the prior coalesced prefix) only after proving their mappings and raw-step membership; seal at 1024, ≤ 255 uncoalesced tail rows. Gaps/offsets/lineages force separate groups; a gap resets the group BEFORE counting the new step. 512-segment capacity still blocks if fragmentation exhausts it.
- `mt5/Include/AZ03/Services/ClockProducer.mqh` (producer side): `Poll` every Step (including calendar/idle Steps, via the Loop hook), lease age / monotonic elapsed / quote agreement / staleness / backwards validation, observed-second-v1 steps, renewal split/seed, duplicate-tick handling (quote record only, no coverage advance, pair age never reset), gap handling (refuse, emit nothing, clear last quote/group, next poll seeds — never spans the gap).
- `mt5/Include/AZ03/ServiceInputs.mqh` (+): committed publications now stage via the fixed short basename `stg.tmp` in the same directory instead of `final + ".tmp"` (the diagnosed 263-unit case: a long final name plus `.tmp` could exceed path capacity). Final names and committed bytes are unchanged.
- `mt5/Include/AZ03/Services/Loop.mqh` (+): fresh service process marker is still published in `Configure` before any frame (unchanged behavior, now also true for the producer path since the overload calls base `Configure` exactly once).

### Empty-artifact proof (Task 3's owned piece; generic SHA256(empty) was already fixed in `f1ddeac` — not redone)

- Python: the pair fixture's Google generate_204 body is empty; its artifact is present with SHA256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` (SHA256 of empty), and full cursor replay over the pair head is READY. After deleting that artifact from the store, the same cursor replay returns ERROR (not PENDING, not READY). The on-disk `FileProofStore` test independently proves present-empty valid (empty file returned) vs absent refused (`operating_artifact_missing`).
- Native: `CAZFileProofStore.ReadArtifact` previously required `size > 0`, wrongly refusing empty 204 bodies. Fixed to accept size 0 with SHA match; absent still fails. Native cases assert present-empty valid (0 bytes returned) and absent refused. The memory store already distinguished present-empty vs absent and is unchanged.
- The fix is implemented in both writer and replay paths: the writer stores the empty artifact (PutArtifact accepts zero bytes with the empty SHA), and the replay cursor reads it through `ReadArtifact` (SHA-verified).

### Capacity evidence (actual measured encoder sizes, fixture binding above)

- Ordinary quote+step batch (wrapped): **1906 bytes ≤ 4096** — PASS.
- Retained raw head payload (unwrapped): **350 bytes ≤ 768** — PASS on the payload reading.
- Complete wrapped head: **817 bytes** — this EXCEEDS the plan's 768-byte figure if 768 is read as applying to the wrapped head. Reported honestly, not hidden: the plan's 768 bound holds for the unwrapped retained head payload (350 bytes), but the complete wrapped head is 817 bytes (49 bytes over). This is a measurement finding for independent contract review, NOT a schema change, and no encoding was altered to hide it.
- 1024-reference coalesce record: ~8.3–8.6 KiB; reserve-use estimate (676 coalesces + 577 renewal pair batches + 577 × 2 HTTP bodies at ≤ 4096 bytes + 1 MiB allowance) is under the 128 MiB reserve (asserted in the capacity test).
- Record bound 48 h: **355572** (= 2×172800 + 16×(ceil(172800/300)+1) + 4×ceil(172800/1024) + 64) < 1048576 — PASS.
- View segments 48 h: **424** (168 sealed groups + 1 current coalesce + 255 tail; 169 groups total) ≤ 512 — PASS.
- Plan total: **974716928** = 172800×(4096+768) + 134217728, reserve remaining 99024896 bytes under 1 GiB.
- Total recomputed with wrapped heads: 172800×(4096+817) + 134217728 = **983184128 bytes**, reserve remaining **90557696 bytes** under 1 GiB — still PASS overall despite the wrapped-head component discrepancy.
- 1200-step instrumentation (Python mirror, 3 blocks of 400 polls with 2 contiguous renewals, ≥ 2 complete 1024-step groups): initial verification read each batch exactly once (`batch_reads == number of batches`), `decode_count == retained_record_count`, maximum per-raw-step coalesce-reference count ≤ 4, view rows ≤ 424, incremental advance after 3 more polls read ≤ 3 additional batches. No O(N²) normal replay, no pruning.
- A failed component bound fails the capacity test; no component failed except the wrapped-head reading noted above, and the recomputed total still passes.

### Python tests — Task 3 (RED then GREEN)

- RED demonstrated first: same collection failure as Task 2 (module did not exist yet).
- GREEN: **19 passed** (Task 3 group in the main file): `valid_step_publishes_new_produced_uptime`, `same_lease_pair_uptime_not_renewed`, `duplicate_tick_no_coverage_advance`, `gap_3000_allowed_3001_refused`, `renewal_split_shared_quote`, `coalesce_preserves_every_prior_mapping`, `coalesce_1024_raw_refs_no_nesting`, `dense_48h_record_segment_byte_budget`, `global_stream_restart_sequence_not_reset`, `exact_retained_head_not_latest`, `empty_artifact_sha_valid`, `capacity_includes_all_heads_and_bodies`, `wrapped_size_preflight`, `incremental_replay_reads_only_suffix`, `restart_replays_all_accepted_prefix`, `replay_pending_distinct_from_corrupt`, `orphan_transition_head_before_controller_commit`, `orphan_transition_restart_no_authority`, `unaccepted_old_suffix_never_expands_frozen_lineage`.
- GREEN: **4 passed** (`tests/test_az03_native_clock_producer_extra.py`): `fault_injection_no_publication_references_incomplete` (writer `fail_after` at artifact/batch/head/pointer; writer state never advances; for pointer stage the pointer itself is the commit point but no frame references the new head), `file_store_staging_and_empty_artifact`, `instrumentation_1200_steps_bounded_replay`, `proves_coverage_advance_skipped_versions` (accept A, retain B unread, read C; True for the real chain, False for wrong accepted head/coverage).
- Combined Python result: **34 passed, 0 failed, 0 skipped** in ~1 s (`PYTHONPATH=src:tests python3 -m pytest -q tests/test_az03_native_clock_producer.py tests/test_az03_native_clock_producer_extra.py`; the extra file imports helpers from the main file, so `tests` must be on PYTHONPATH for that run).
- Scoped Ruff on ONLY the three changed Python files (raw, honestly): **42 errors under default rules** (15 F401, 7 RUF059, 4 UP031, 4 F841, 3 BLE001, 2 UP017, 2 I001, 1 SIM115, 1 S110, 1 RUF007, 1 PLR0133, 1 PERF102). There is no project Ruff config in this tree, so these are default-rule style/import diagnostics, not project violations; they were not chased, and no Windows scoped-Ruff pass is claimed.

### Native cases — Task 3 (NOT RUN, WINDOWS-PENDING)

Same names as the Python tests where the mechanism transfers; the native file states its scope honestly: the 256/512/768/1024 group-emission thresholds and the exact-1024 success are proven in the Python mirror (1200-step instrumentation); the native cases prove the same mechanism at small scale (3-step coalesce with exact union span and prior-digest absorption) plus the 1025-ref and nesting refusals. Native Task 3 coverage also includes: writer restart sequence restoration, exact older-head replay, wrapped-size preflight (70000-byte record refuses), multi-batch Advance PENDING→READY (one batch per call, empty error while PENDING) vs corrupt-head ERROR (non-empty code), orphan transition (READY, coverage digest unchanged, no accepted state), frozen-lineage step refusal (`operating_frozen_lineage`), and renewal-split replay READY.

### Findings requiring reviewer awareness (not UNAPPROVED items — see below)

1. **Retained-byte semantics.** `head.retained_byte_count` under the Task 3 writer is the FULL retained total (batches + artifacts + distinct head payloads + current pointer bytes), per the plan's counting rule. The legacy `AZClockProofReplay` byte-equality check sums batch bytes only, so it is NOT applicable to writer-produced heads; the new cursor checks record count exactly and byte total against the 1 GiB bound. The head codec field order is unchanged; only the counter's meaning is extended per the plan. Flagged so Task 4 does not assume legacy replay accepts writer heads.
2. **New-cursor batch-count bound.** The legacy replay caps the batch chain at 4096 batches; a per-poll writer exceeds that within ~68 minutes of dense operation, so the new cursor enforces only the plan's record (≤ 1048576) and byte (≤ 1 GiB) bounds. The legacy function keeps its cap, untouched.
3. **Native bounded caches.** The cursor keeps the last 16 quote proofs and last 8 HTTP proofs (lease preimages are retained for the whole verified prefix — one per 600 s pair). The producer emits each pair's quotes/HTTP/lease inside one batch and each step's quotes immediately before the step, so every legitimate reference falls inside these caches; a reference outside them refuses (`operating_quote_unavailable` / `operating_lease_proof_ref`) rather than being silently accepted. Documented in code.
4. **Wrapped-head 817 vs 768** (see Capacity above) — carried forward for independent contract review.

### No authority wiring (explicit confirmation)

- `MarkAccepted` is implemented as the cursor operation only; it records cursor state when head/coverage exactly equal the READY target and wires no journal transaction. The journal transaction itself belongs to Task 4 and was NOT built here.
- No Stage/Confirm/adoption/readiness wiring exists in any Task B file. Transition records ride the global sequence WITHOUT creating coverage: the orphan tests prove a valid transition with NO matching committed controller transaction installs no policy/lineage/coverage/floor, and a restart writer restores the same (advanced) head without rolling back or requiring an uncommitted lineage. The controller-commit wiring itself is Task 4 and was NOT built here.
- PENDING confers no capability; READY means completely verified, not committed authority.

## Part 3 — Files changed/created, suites.json, boundaries

### Files created

- `src/az03_native/clock_producer.py` (new Python mirror module).
- `tests/test_az03_native_clock_producer.py` (new; 30 tests).
- `tests/test_az03_native_clock_producer_extra.py` (new; 4 tests).
- `mt5/Include/AZ03/Services/ClockProducer.mqh` (new: native provider, per-request pair acquisition, continuous proof writer client).
- `mt5/Tests/AZ03/ClockProducerCases.mqh` (new native cases; function `AZClockProducerCases()` returns a real JSON fragment per the C1b F1 lesson — `string`, not `void`).

### Files modified

- `mt5/Include/AZ03/OperatingClock.mqh` (observation-source interface + runtime binding, pair normalize/candidate-fit, replay cursor, proof writer, file-store puts + empty-artifact fix, candidate-fit midpoint fix, cursor batch-cap removal, retained-byte semantics note).
- `mt5/Include/AZ03/Services/ClockEvidence.mqh` (per-request request validation; legacy pair-wide acquire untouched).
- `mt5/Include/AZ03/Services/Transport.mqh` (`raw_body[]` on `AZHttpReply`, populated before text decoding).
- `mt5/Include/AZ03/Services/Loop.mqh` (ClockProducer include, observation-source members, Configure overload, producer Step wiring, SetBoundQuote harness-only comment).
- `mt5/Include/AZ03/ServiceInputs.mqh` (bounded `stg.tmp` staging).
- `mt5/Services/AZ03Network.mq5` (Configure overload with NULL = native provider; still never calls SetBoundQuote).
- `mt5/Experts/AZ03Harness.mq5` (include + `AZ03_CLOCK_PRODUCER_SUITE` block).
- `mt5/Tests/AZ03/suites.json` (new suite entry; see below).
- `scripts/test_az03_mql5.ps1` (`clock_producer` suite define).

### suites.json count changes

- `clock_producer`: 0 → **56** (new suite, 56 straight-line `AZAssert` calls, counted mechanically).
- Every other suite unchanged.
- **New total: 3473 → 3529** (baseline 3473 plus the 56 new cases, by arithmetic — Windows must confirm the runner's reported total and 0 failures for `clock_producer`).

### Boundaries honored

- No change to trading rules, risk (USD1000/order on original 100000 for this plan), TP/SL/BE, regional locks, historical map, legacy codecs, StateCodec, migration bytes, frozen evidence, or the 600/300/3000 limits. No guard weakening.
- C1b codecs unchanged except where Task 2/3 genuinely required it: no C1b codec function was modified (all Task B additions are new functions/classes or additive struct fields — `raw_body[]` is an internal struct field, not a serialized contract).
- **F2 OPEN DESIGN DECISION (unchanged, from the C1b review):** Python `_enc_optional_text` omits an absent Text while native `AZStateCodeAZOptionalText` always encodes it. Either fix changes frozen bytes, so it was NOT fixed here. Task B works on present-optional paths only; absent-optional coverage is LIMITED. Task B cannot be accepted complete for general maps with absent optionals until F2 is decided.
- **UNAPPROVED items: none.** No schema refinement was encountered that would change who can authorize policy, admit candidate readiness, change a frozen encoding, or weaken full-flat/bootstrap checks. (The retained-byte counter semantics in Finding 1 above follows the plan's explicit counting rule and changes no encoding; it is flagged for the reviewer rather than hidden.)
- No full pytest attempted (environmentally blocked per Task 1). Only the focused files above were run.

## Remaining pending list (complete)

- Native compile + native suite runs on Windows (all 56 new cases WINDOWS-PENDING; runner must confirm the 3529 total and 0 failures for `clock_producer`).
- Task 4 (actual service-file-to-Timer adoption, evidence-only Stage + real fresh/full-flat/resolved Confirm, committed-journal policy authority/export, deterministic crash repair, the 2 Controller clock fixtures with gap-preserving behavior, and the 8 Task 4 ceremony tests left pending by C1b; the journal transaction behind `MarkAccepted`).
- Task 5 (truthful store-backed Python evidence certification).
- Task 6 (Windows lane).
- F2 decision (absent-optional encoding).
- Trust ceremony C1–C8 (real independent reviewer/key owner/channel; production trust pin remains EMPTY; no fixture key created or pinned).
- Real Observe ≥ 2 full server trading days + 1 rollover + 1 accepted setup on the FINAL build; real monitor run; real PowerShell installer run; real Telegram send only with separate permission.
- User MT5 `committed_native` (Task 14 Observe-only migration).
- Task 13 observation O1 (still open); Task 13 native acceptance on the post-Task 14 hash table.
- Dated broker operating intervals (FAQ gives only GMT+2/+3, no dated transition).
- Independent contract review of the wrapped-head 817 vs 768 reading and of Finding 1 (retained-byte semantics vs legacy replay).
- Release certification still PENDING; Live stays DISABLED; production stays Observe throughout.
- Push requires a separate go-ahead; nothing in Task B has been pushed.
