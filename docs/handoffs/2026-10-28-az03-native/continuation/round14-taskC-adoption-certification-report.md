# AZ03 ROUND14 — Task C report: service-file-to-Timer adoption (Task 4) + truthful Python evidence certification (Task 5)

- Base: `1fee1330b9ae42e6d9ed34d36ef928b798b5ef80`, branch `feature/az03-native-mql5`, repo `nad1011/indicators`.
- Local tree only: `~/workspace/az03/1fee133/`. NO push, PR, merge, force-push, Live action, MT5 run, Telegram send, production attach, migration commit, or private-state handling occurred in this task.
- No native run is possible on this machine (no MT5/MetaEditor/PowerShell/Wine/Windows runner). Every native case below is NOT RUN until Windows and must never be called passed.
- No guard was weakened, no release was enabled, production stays Observe-only, the production trust pin stays EMPTY, and no fixture key was created or pinned.
- No private values appear in this report.

## Part 1 — Task 4: actual service-file-to-Timer adoption

### What was implemented (native)

- `mt5/Include/AZ03/Controller.mqh`, operating branch of `Timer()`:
  - Keeps the marker read and runtime `Accept()`; adds, BEFORE any journal/feed mutation: pre-adoption runtime `Now()` with the current bound quote; a `CAZFileProofStore` on the owner directory; a `CAZClockReplayCursor` `ResetAndVerify`/`Advance` loop to READY on the staged proof head with the committed checkpoint lineages; complete equality between verified coverage and staged coverage; and, when an accepted head exists, a second cursor that replays the accepted head, `MarkAccepted`s it, advances to the target head, and must pass `ProvesCoverageAdvance(accepted_head, accepted_coverage, target_head, error)` (native 4-argument form: the target coverage is the cursor's verified coverage, not a proposed argument).
  - Builds the adopted checkpoint byte-for-byte equal to target C (coverage = verified, proof_head = staged head, lease = staged lease, accepted_service_sequence = staged sequence, last_server/last_utc from the last verified row when rows exist); encodes it with `AZOperatingTrailerEncode` and stages it with `m_journal.SetOperatingTrailer()`; commits ONCE with the existing service-sequence `Commit(next)`; only after that commit succeeds sets `m_operating`/`m_operating_present`, calls the target cursor's `MarkAccepted()` (failure poisons, `m_poisoned=true`), then runs the post-commit check (exact C coverage/lease/head equality plus fresh runtime `Now()`; failure poisons), then a marker-after re-read that must be byte-identical to the marker-before (binding, instance, start uptime) or poisons. Only then is `m_service=staged` exposed.
  - Exact-repeat frames (staged sequence ≤ accepted sequence, digest equal) are idempotent with no journal change. A failed or pending proof or commit cannot advance the accepted cursor, feed, regions, or attempts; the verified suffix cache stays evidence-only.
  - Also adds `AZClockLeaseStructural(staged.lease, m_operating.policy, …)` plus lease-binding checks in the adoption path, because the old `AZServiceClock` call (which carried those checks) was replaced by the replay/proves order; the append/equality decision itself is not duplicated in Timer.
- `mt5/Include/AZ03/OperatingClock.mqh`:
  - `CAZClockRuntime` gap/source fix: `Accept()` preserves the previous successful-check uptime and any observed gap for the SAME pair/service instance and resets both only for a fresh pair; a separate `max_uptime_msc` watermark keeps clock-jump detection working after a fresh frame; `Now()` jump-checks against the watermark, refuses on a set gap with `operating_runtime_stale_check` until a fresh pair, and sets the gap on a new >3000 ms check gap. Source-bound `Accept()`/`Now()` blocks require the independently observed process marker and quote to match (else `operating_quote_source_mismatch`). The 600/300/3000 limits, the 2000 ms agreement rule, production refusal, and Tester-only EffectiveLive are unchanged.
  - New `AZClockCoverageEqual()` helper (digest, sequence, policy generation, historical digest, rows, proof references, chain digests).
  - Runtime-taking `AZServiceClock` equality path: when frame coverage equals checkpoint coverage exactly, it requires head equality (when the checkpoint head is set) and then relies on `AZClockLeaseStructural` plus runtime `Now()` freshness. Growth frames keep the append path unchanged; the historical overload is unchanged for v1.
  - CORRECTION found during this task and fixed (not a guard weakening): the first version of the equality path also required lease-id equality. A renewed lease carries a new id by design (observed time is in the id), so that check would have refused every legitimate lease renewal in `Drive()`. Lease identity is now bound by `AZClockLeaseStructural` plus the runtime anchor/freshness checks instead. Reviewers should confirm this reasoning on Windows.
- `mt5/Include/AZ03/Controller.mqh`, `MappedNow()`: once an operating checkpoint is committed, "now" comes from the independently checked runtime plus the committed effective mapping (`AZOperatingView` over the checkpoint lineages; the runtime is the UTC authority and the effective-view mapping gates coverage of the current server epoch). Before adoption (no checkpoint yet) the historical path remains, because that is the policy-authorization bootstrap before any operating authority exists and its staged `last_utc` is only a watermark seed, never operating evidence. This is a documented exception, not a fallback for adopted operation.
- `mt5/Include/AZ03/Services/Loop.mqh` (line 321 in the Task B report; line 326 after Task 4 edits): legacy pair-wide acquisition records now carry the digest-qualified lineage id via `AZClockLineageId` instead of the bare generation form. See the lineage decision below.
- `mt5/Include/AZ03/OperatingClock.mqh` recovery checkpoint construction (Task B lines 2106/2178; now 2150/2222): old and new recovery lineages now carry digest-qualified ids via `AZClockLineageId`. See the lineage decision below.

### What was implemented (Python mirror)

- NEW `src/az03_native/clock_adoption.py`: `OperatingJournal` (committed trailer is the only authority; staged trailer applies only on `commit()`; abandoned/failed stages never apply; legacy no-trailer journals stay trailer-free; `restart()` returns committed state/trailer only); `stage_candidate()` (pure local validation + evidence-only request; freezes map/policy/challenge; `confirmed=False`; grants no authority; expiry = stage uptime + 60000 ms); `confirm_policy()` (rechecks request id, challenge equality and current-challenge replacement, stage expiry, candidate pair freshness with Confirm − produced ≤ 3000 ms, byte-identical staged map/policy digest, offset 7200/10800, not self-confirmed, full-flat, resolved, consumed digest present; commits policy/trailer ONCE; any refusal leaves state/trailer byte-identical); `export_authorized_policy()` (only after a committed confirmed trailer with matching digest; a failed export cannot expose an obsolete policy); `repair_export()` (re-export from the committed checkpoint without a new Confirm); `adopt_frame()` (candidate-status refusal first; marker-before == marker-after and marker matches frame service instance; store/lineages required; coverage digest check; runtime `accept()` then `now()` with the independently refreshed quote; cursor replay to READY with PENDING/ERROR refusing; claimed coverage must equal replayed coverage field-for-field; for a non-empty accepted state a second cursor replays the accepted head, `mark_accepted`s it, advances to the target, and `proves_coverage_advance()` must pass BEFORE any journal/feed mutation; equality case updates lease/head/service cursor only with coverage unmutated; new checkpoint staged with ordinary state and committed ONCE, only then `mark_accepted()` on the target cursor, only then `feed_watermark` set; input state is never mutated, so refusals leave state/feed/regions/attempts unchanged); `fresh_pair_frame()` (new pair uptime is the only way to clear a gap); `bar_boundary()` wrapper over `service_contracts.bar_ready`.
- `src/az03_native/service_contracts.py`, class `ClockRuntime`: the same gap/source behavior as the native runtime (same-pair preservation, fresh-pair reset, `max_uptime_msc` watermark, source binding with `bind_observation_source()`/`observation_source_bound()`; source uptime is NOT substituted for the monotonic clock). Recovery lineage ids changed to the digest-qualified form (see below).
- Limitation, stated explicitly (also in the `clock_adoption.py` docstring): present-optional paths only. Task 4 does NOT assume absent-optional sidecars round-trip cross-language (open F2, below).

### Consumer audit (Readiness / Observe / Driver / Execution / Management / ManualBE)

- `Observe.mqh` and `BrokerSessionsDriver.mqh`: already compliant — operating frames require a bound runtime, lineages, and checkpoint and validate through the runtime-taking `AZServiceClock` plus `AZOperatingView`; absent runtime/lineages they refuse fail-closed and never fall back to historical. No edit.
- `Execution.mqh`, `Management.mqh`, `ManualBE.mqh`: already use `AZReadinessClock`, which prefers the committed effective operating map when present. No edit. `Readiness.mqh` `AZPrepareReadinessOperating` attaches the effective map in memory only and never journal-encodes it. No edit.
- Failure behavior, verified by reading (not by a new mechanism): `Drive()` blocks on `MappedNow` failure; bound read-only broker reconciliation/telemetry continues through the existing `Reconcile` path; a grep over `Controller.mqh`, `Execution.mqh`, `Management.mqh`, `ManualBE.mqh`, `Observe.mqh`, and `BrokerSessionsDriver.mqh` finds no `TimeCurrent`/`TimeLocal` fallback in the operating path (only `GetTickCount64()` for monotonic uptime and readiness timestamps, which carry no wall-clock authority). No close/SL widening was added.
- Partial, stated honestly: when the operating clock fails, time-dependent decisions are blocked and nothing is recorded as a new signal (backfill eligibility simply stays false), so later coverage cannot replay them as new signals. An explicit "unavailable decision" record (a durable marker naming the blocked source-close decision) was NOT added; that remains a Task D item. Nothing in this task claims otherwise.

### The 2 Controller clock failures (owned defect fix)

1. `operating_runtime_now_3000_allowed` — exact error: the fixture left the quote frozen (server 1700000000) while uptime advanced to 503000, so the 2000 ms quote-agreement rule correctly refused with `operating_quote_stale` (derived UTC 1699989203000 vs frozen quote UTC 1699989200000, diff 3000 > 2000). The rule was right; the fixture was wrong. Fix: the Task 4 freshness behavior (runtime `Now()` independently reads current uptime, the bound quote, and the stable process marker; the supplied quote must match the fresh observation and cannot supply authority) plus a CORRECTED FIXTURE that uses an advancing quote (server 1700000003 at 503000, giving UTC 1699989203000). Proving tests: native `operating_runtime_now_3000_allowed` (corrected fixture, NOT RUN until Windows) and Python `operating_runtime_now_3000_allowed_advancing_quote` (passing; the frozen-quote variant at the same uptime still refuses with `operating_quote_stale`). No guard, limit, production refusal, or Tester-only EffectiveLive was weakened.
2. `operating_runtime_fresh_frame_refreshes` — exact behavior: frozen quote plus an old-pair refresh must NOT hide an already observed 3001 ms check gap. Fix: gap-preserving runtime behavior (a fresh frame from the old pair cannot clear a 3001 ms observed gap; the gap requires a fresh pair and remains uncovered). The native case was renamed to the approved behavior and split: `operating_runtime_frozen_quote_3000_refused` (frozen quote at 503000 refuses `operating_quote_stale`), `operating_runtime_now_3001_blocked` (advancing quote at 506001 refuses `operating_runtime_stale_check`, which fires before quote agreement), `operating_runtime_fresh_frame_gap_preserved` (old-pair fresh frame at 506001 Accepts, but `now()` still refuses `operating_runtime_stale_check`), `operating_runtime_fresh_pair_accepts`, `operating_runtime_fresh_pair_now_ok` (fresh-pair lease at 506001 with quote 1700000006 gives UTC 1699989206000). Proving tests: those native cases (NOT RUN until Windows) and Python `operating_runtime_fresh_frame_refreshes_gap_preserved`, `operating_runtime_3000_equality_and_3001_refusal`, and `operating_runtime_source_bound_quote_must_match_fresh` (all passing). The later asserts in the same native function were re-traced by reasoning (stale-frame Accept at 506001 still refuses, pair-old Accept at 1100000 still refuses, restarted/marker-race/old-nonce Accepts still refuse, final `now()` at 503000 still gives `operating_runtime_clock_jump` because 503000 < watermark 506001).
3. Native fixture change count: the old 3-assert segment became 6 asserts, net +3 for the controller suite (see suites.json below). The trace above is reasoning only until Windows runs it.

### The 8 ceremony tests (all passing in Python; native equivalents are WINDOWS-PENDING)

All eight use the Task 2/3 producer/store (real producer stream, real cursor-replayed coverage), never hand-built success summaries. Each refusal leaves old state/trailer byte-identical, sends nothing, and changes no accepted service floor:

1. `candidate_stage_no_authority` — PASS (staged candidate grants no authority; operating readiness still refused).
2. `policy_confirm_requires_fresh_candidate` — PASS (Confirm at stage uptime + 60001 ms refused).
3. `candidate_replaced_challenge_refused` — PASS (nonce-2 replacement refused).
4. `candidate_stage_valid_confirm_stale_refused` — PASS (produced 500000, Confirm 510000 refused: 10000 ms > 3000 ms freshness).
5. `candidate_pending_order_refused` — PASS (non-flat account refuses Confirm).
6. `policy_export_requires_committed_journal` — PASS (export before commit refused; export after commit succeeds).
7. `policy_same_ids_wrong_build_reference_refused` — PASS (changed build hash refused).
8. `policy_export_crash_repair_no_reconfirm` — PASS (re-export from the committed checkpoint without a new Confirm; no obsolete policy exposed).

### Native integration file (NOT RUN)

- NEW `mt5/Tests/AZ03/ClockIntegrationCases.mqh`, function `AZClockIntegrationCases()` returning `string` (F1 lesson honored), straight-line `AZAssert` calls only (none inside loops or helpers).
- Timer-level (REAL `CAZController.Timer` with a REAL `CAZServiceInputs` on the controller owner directory, REAL `CAZClockProducer` through the REAL file proof store, REAL Panel Stage/Confirm policy authorization, REAL bound challenge/marker files, REAL `LoadOperating` round-trip): `timer_replays_producer_frame` (Timer adopts a real producer frame: sequence 1, service digest equals the published v2 digest, health service component ready), `repeat_frame_idempotent` (second Timer leaves sequence/digest unchanged), `restart_requires_new_pair_and_preserves_mapping` (after Shutdown + restart under a fresh challenge, the old frame is refused and sequence/digest are unchanged), `checkpoint_commit_before_feed_watermark` (journal reloaded after both controllers shut down shows the adopted trailer with coverage/head equal to the adopted frame).
- Component-level (the exact adoption decision chain Timer wires, with the same real classes; NOT Timer executions and never to be reported as such): `clockint_chain_replay_verified`, `missing_interior_body_blocks_before_feed` (cloudflare artifact deleted → replay never READY), `arbitrary_summary_head_refused` (forged `last_digest` → replay never READY), `skipped_frame_setup_chain`, `skipped_frame_chain_continuation` (accept A, retain B unread, read C within 3000 ms: complete A/B/C evidence verified, exact C bytes), `skipped_frame_forged_summary_wrong_accepted_head_refused` (`MarkAccepted` with a forged head refused), `skipped_frame_target_not_ready_refused` (nonexistent batch name/sha → never READY), `skipped_frame_proves_tampered_accepted_refused` (`ProvesCoverageAdvance` with a tampered accepted head refused), `coalesced_frame_postcommit_readiness` (300 polls → replay READY, 300 rows, digest consistent), `skipped_frame_missing_middle_refused` (a non-head batch file deleted → replay never READY), `postcommit_operating_readiness` (adopted frame passes the runtime-taking `AZServiceClock` equality path plus the effective view), `new_fresh_frame_same_coverage` (sequence-2 republication with identical coverage/head passes the equality path; note the native/Python difference: a native duplicate poll does not advance the proof head, so the service sequence is what advances), `new_frame_old_pair_cannot_clear_check_gap` (old-pair refresh Accepts but `Now()` still refuses; fresh pair recovers — plus `clockint_fresh_pair_recovers_gap`), `marker_race_refused` (a frame from a different process instance cannot reuse the old anchor), `candidate_never_operating_ready` (unconfirmed configuration and unanchored runtime both refuse), the six journal cases below, five bar cases below, and the orphan case below.
- Journal cases (via `CAZOwnership`/`CAZJournal` with fresh bindings, mirroring `AZControllerOpen`): `fresh_journal_flags_deterministic` (fresh journal has no trailer; the same checkpoint encodes to identical bytes twice), `confirm_then_ordinary_commits_keep_trailer` plus `clockint_ordinary_commit_preserves_trailer` (trailer committed, then an ordinary commit, both verified by journal reload), `coverage_then_ordinary_commit_restart_keeps_checkpoint` (checkpoint with 1 coverage row survives an ordinary commit and a restart with generation, rows, and head intact), `failed_staged_commit_keeps_old_authority` (stale-sequence commit fails and consumes the staged trailer; the following correct commit plus reload shows the OLD trailer), `abandoned_stage_not_applied_later` (staged trailer with no commit is lost on restart; the old trailer remains), `legacy_no_trailer_exact_bytes` (a journal that never had a trailer reloads with no trailer and the same state id).
- Bar cases (effective map via `AZOperatingView` over lineage coverage extending beyond the historical endpoint): `clockint_bar_m5_completed`, `clockint_bar_h1_completed_successor`, `clockint_bar_internal_gap_refused` (gap inside the span despite equal 10800 endpoint offsets), `clockint_bar_developing_h1_exemption` (developing H1 with no close returns ready), `clockint_bar_no_late_signal` (completed H1 without a mappable successor open refuses).
- Orphan crash case: `orphan_restart_keeps_old_checkpoint` (file-store head advances with no journal write; journal restart shows the old checkpoint byte-identical) and `orphan_old_policy_append_adopts_without_activation` (the later old-policy append adopts normally: generation stays 1, coverage extends to 1 row, head equals the orphan head; no policy activation, no stream reset).
- Honest limitations of this file, to be carried to the Windows lane: (a) the marker-after race inside `Timer()` cannot be triggered deterministically from the harness (it would require replacing the marker file between two reads inside one `Timer()` call), so that code path is review-only; (b) the Timer block scripts fake uptimes from the live `GetTickCount64()` because the controller runtime cannot use test uptime, so the whole Timer block must execute inside the 3000 ms freshness window — inherent to the production rule, and a slow Windows host could false-fail it; (c) the coalesced row count (300 rows) and the ≥2 batch-file expectation assume one row per step and the Task B 256-record group-emission thresholds; if Windows shows different batching, that is a finding about the writer, not a test typo to paper over; (d) the adopted checkpoint's lineages remain the policy-authorization lineages — `Timer()` does not synthesize a producer lineage from the frame (replay uses the learn path when checkpoint lineages are empty). Task D should decide whether the writer's lineage belongs in the adopted checkpoint.
- NEW GAP FOUND (fail-closed, availability only, NOT a guard weakening): after a service restart, a fresh producer's in-memory coverage view is empty while the writer head is restored, so a snapshot built from `producer.Coverage()` cannot equal cursor-verified coverage and `Timer()` will refuse it by coverage mismatch. Production therefore needs producer view restoration from the writer head (replay head → view rows) before a restarted service can publish adoptable frames, or an equivalent recovery step. Until then, post-restart frames are refused (safe) but the service cannot resume adoption (unavailable). This is owed to Task D / the Windows lane, not fixed here, because it changes producer/Loop behavior beyond the adoption wiring.

### Open decisions carried (NOT silently fixed)

- I2 (capacity-768 stored-head reading; wrapped head 817 bytes vs 768): still OPEN. Task 4 changes no bound and no test to hide it.
- F2 (absent-optional cross-language divergence: Python `_enc_optional_text` omits an absent Text, native `AZStateCodeAZOptionalText` always encodes it): still OPEN. Task 4 handles present-optional paths only and records the explicit limitation (module docstring of `clock_adoption.py` and this report). No absent-optional sidecar is assumed to round-trip.
- Loop:321 / OperatingClock:2106,2178 (generation-only lineage sites left by the Task B fix): DECIDED AND FIXED in Task 4, for these reasons: the digest-qualified form is already the established contract in four places (`AZClockLineageId`, the cursor anti-aliasing check at `OperatingClock.mqh:1426`, Task 5 certification, `ClockProducer.mqh:169`, `Loop.mqh:794`); the generation-only form is the outlier. Concretely: a record stamped with a generation-only id replays as role `unknown` and is refused with `operating_replay_lineage`, so legacy Loop evidence could never replay; and a recovery checkpoint carrying generation-only lineage ids makes every later producer frame (digest-qualified record ids) replay as `unknown` against it — which would have broken Task 4's own adoption replay for any recovery-produced checkpoint and failed Task 5 certification (which requires the digest-bound form for policy-carrying lineages). The fix changes `Loop.mqh` (records), `OperatingClock.mqh` recovery old/new lineages (now lines 2150/2222), and the Python mirror `service_contracts.py` recovery old/new lineages, all to `lineage-<generation>-<policy_digest(policy)>`. Transition digests are unaffected (the lineage root is computed from map/policy/consumed digests, not lineage ids). Tests that pinned the old form were updated to the new contract with the same assert count: `tests/test_az03_native_service_contracts.py` (first-recovery lineage id) and `mt5/Tests/AZ03/ClockMaintenanceCases.mqh` (recovery stage lineage, first-recovery single lineage). Residual note: checkpoints already stored with generation-only ids remain unreplayable for new producer frames; no live checkpoint exists to migrate (migration is not `committed_native` and production is Observe-only), so no migration step is owed today — but Task D should confirm that no test or fixture checkpoint still depends on the old form.

## Part 2 — Task 5: truthful Python evidence certification

### What was implemented

- NEW `validate_operating_coverage_shape(coverage: dict, evidence: dict) -> tuple[bool, list[str]]` in `src/az03_native/service_contracts.py` — SHAPE ONLY: binding server/login/symbol/magic, hex64 historical digest, empty-or-hex64 previous digest, hex64 coverage digest, policy_generation ≥ 1, sequence ≥ 0, ≥ 1 well-formed row (server/UTC spans, offset 7200/10800, provenance/version, server − offset == UTC), exact array lengths (F-C4 retained), strictly increasing positive proof references, hex64 chain digests, lease-v1 source version, proof head with positive last_sequence, first_sequence 1, non-empty last_batch_name, hex64 last_batch_sha256 and manifest_digest, retained_record_count ≥ last_sequence, positive retained_byte_count, refs ≤ last_sequence, head binding == coverage binding.
- REPLACED `certify_operating_coverage(coverage, evidence, *, store=None, lineages=None) -> tuple[bool, list[str]]`: missing store/lineages returns failure, NEVER a summary pass. It shape-checks, then replays via a lazily imported `clock_producer.ReplayCursor` (lazy import avoids the circular import, since `clock_producer.py` imports from `service_contracts.py`), looping `advance()` while PENDING and requiring READY, then compares the COMPLETE reconstructed coverage (rows, refs, digests, digest, binding, historical digest, generation, sequence) and the recomputed `coverage_digest()`, then requires an authorized lineage (matching historical digest and generation; if the lineage carries a policy, its id must equal `lineage-<generation>-<policy_digest(policy)>`). Any replay/store exception fails closed. A forged `replay_summary` object in evidence is ignored (it cannot pass). Historical v1 evidence never certifies; clock proof does not renew economics/release authority (those gates stay independent).
- Adapters updated to require/forward the keywords or fail closed: `observe.evaluate_operating_coverage(coverage, evidence, *, store=None, lineages=None)`, `broker_driver.operating_service_accepted(service, *, store=None, lineages=None)`, `broker_sessions.session_operating_coverage_accepted(coverage, evidence, *, store=None, lineages=None)`.
- Interpretation recorded for review: the certify signature uses `store=None, lineages=None` defaults returning failure rather than required keywords raising TypeError, so old call sites fail closed instead of crashing. This matches the task wording "Missing store/lineages returns failure."
- Existing tests updated because summary-only passes are now failures BY DESIGN (not regressions): `test_az03_native_service_contracts.py::test_fix_certify_requires_every_row_covered` (full coverage now False without store; the real-store pass moved to the new file), `test_az03_native_observe.py` operating-coverage tests (summary lease-v1 now "failed"; full 3-row shape now "failed" without store), `test_az03_native_broker_sessions.py::test_session_operating_coverage_gate` (summary now False), `test_az03_native_broker_driver.py::test_operating_service_gate_requires_lease_v1` (summary now False).
- Cross-language bytes: Task 4/5 introduce no new sidecar or wire format, so there are no new sidecar bytes to pin. The lineage-id change alters only the id STRING field of newly created recovery checkpoints (transition digests unaffected, above). No normalization fixture was touched.

### Tests (tests first; RED demonstrated, then GREEN)

- RED first: running the two new test files before implementation gave collection errors (`ModuleNotFoundError: No module named 'az03_native.clock_adoption'`, `ImportError: cannot import name 'validate_operating_coverage_shape'`).
- NEW `tests/test_az03_native_operating_certification.py` — 15 passed: real-stream shape-valid-but-not-evidence, real-stream certify pass with store+lineages (real producer stream: booted pair + 3 advancing polls, cursor-replayed coverage), absent/non-list/short chain digests, malformed rows, duplicate/reversed/out-of-head references, wrong binding/generation/digest, missing interior preimage (deleted middle batch), missing interior body (deleted artifact), missing head (forged batch name/sha), unknown candidate lineage, forged replay summary (with and without store), missing store/lineages never a summary pass, hex64/increasing-ref shape rules, F-C4 length tests retained.
- NEW `tests/test_az03_native_clock_adoption.py` — 40 passed (see Part 1 for the ceremony and clock-failure cases it contains).

## Test counts (Python, this machine only; full suite NOT rerun — environmentally blocked per the Task 1 baseline)

Run from the tree root with `PYTHONPATH=src:tests python3 -m pytest -q <files>`:

| Group | Result |
|---|---|
| `test_az03_native_clock_adoption.py` (new, Task 4) | 40 passed |
| `test_az03_native_operating_certification.py` (new, Task 5) | 15 passed |
| `test_az03_native_clock_producer.py` | 32 passed |
| `test_az03_native_clock_producer_extra.py` | 4 passed |
| `test_az03_native_control_pack.py` | 44 passed |
| `test_az03_native_broker_driver.py` | 61 passed |
| Subtotal, first command | 196 passed, 0 failed |
| `test_az03_native_service_contracts.py` | 43 passed, 4 failed (all environmental: 3 × `powershell` not found, 1 × missing `contracts/az03-native-v1.schema.json`) |
| `test_az03_native_broker_sessions.py` | 22 passed, 1 failed (environmental: missing contracts schema/frozen reference for the valid-manifest pending branch) |
| `test_az03_native_observe.py` | 33 passed, 19 failed (all environmental/pre-existing: 17 × missing `.tmp/az03-native-reference-final/manifest.json`, plus the pre-existing untriaged observe/monitor adapter asserts, which do NOT call any Task C function and match the Task 1 baseline's untriaged diffs) |
| Subtotal, second command | 98 passed, 24 failed, all environmental/pre-existing |
| Touched-file total | 294 passed, 24 failed (no failure on any Task C code path) |

- Scoped Ruff (default rules; no project Ruff config exists in this tree, so these are default-rule diagnostics, NOT a Windows scoped-Ruff pass; nothing was auto-fixed): new files only (`clock_adoption.py`, adoption test, certification test) = 12 errors (I001 import sorting ×2, RUF059 unused unpacked variables ×10); all 11 changed Python files = 40 errors (the rest pre-existing in touched files, including 2 intentional BLE001 blind-except fail-closed handlers in `certify_operating_coverage`). Tree-wide lint was not chased.

## Native verification (re-reading only — NOT a compile or run)

- Brace/paren/bracket balance (strings/comments stripped) is 0 on every touched MQL file: `Controller.mqh`, `OperatingClock.mqh`, `Services/Loop.mqh`, `ClockMaintenanceCases.mqh`, `ClockIntegrationCases.mqh`, `AZ03Harness.mq5`.
- Field order checked against the plan for the adoption checkpoint (coverage, proof_head, lease, accepted_service_sequence, last_server/last_utc), the snapshot v2 fields, and the trailer encode/decode order.
- Identifiers checked against existing headers (`AZClockCoverageEqual`, `AZOperatingTrailerEncode`/`Decode`, `AZClockLineageId`, `AZReadClockChallenge`, `AZPublishClockProcessMarker`, `AZPublishServiceSnapshotV2`, `AZServiceDigestV2`, `AZOperatingView`, `AZOperatingBarReady`, `AZOperatingCoverageDigest`, `CAZFileProofStore`, `CAZClockReplayCursor`, `CAZServiceInputs`, `AZStorageDirectory`, `AZControllerFixture`, `AZControllerRefreshService`, `AZClockProofHead`/`AZClockCoverage`/`AZClockLease` fields).
- The new cases function returns `string` (F1 lesson: never void-in-expression).
- ALL native cases are NOT RUN / WINDOWS-PENDING. No native case is called passed anywhere in this report.

## suites.json count changes (old → new per suite, new total)

| Suite | Old | New |
|---|---|---|
| `controller` | 329 | 332 (+3: the corrected 2-failure fixture segment went from 3 asserts to 6) |
| `clock_integration` | — (new) | 48 |
| All other suites | unchanged | unchanged |
| **Total** | **3530** | **3581** |

- The 48 `clock_integration` asserts were counted mechanically (comment-stripped `AZAssert(` count) and are all straight-line: none inside loops or helpers.
- The 2 recovery lineage-id assert updates in `ClockMaintenanceCases.mqh` changed expected VALUES, not counts.

## Files changed/created (all under `~/workspace/az03/1fee133/`)

Created:

- `src/az03_native/clock_adoption.py`
- `tests/test_az03_native_clock_adoption.py`
- `tests/test_az03_native_operating_certification.py`
- `mt5/Tests/AZ03/ClockIntegrationCases.mqh`

Modified (Python):

- `src/az03_native/service_contracts.py` (ClockRuntime gap/source fix; `validate_operating_coverage_shape`; replaced `certify_operating_coverage`; recovery lineage ids)
- `src/az03_native/observe.py` (`evaluate_operating_coverage` keywords)
- `src/az03_native/broker_driver.py` (`operating_service_accepted` keywords)
- `src/az03_native/broker_sessions.py` (`session_operating_coverage_accepted` keywords)
- `tests/test_az03_native_service_contracts.py` (summary-pass expectations → fail-closed; recovery lineage id)
- `tests/test_az03_native_observe.py` (summary-pass expectations → fail-closed)
- `tests/test_az03_native_broker_driver.py` (summary-pass expectation → fail-closed)
- `tests/test_az03_native_broker_sessions.py` (summary-pass expectation → fail-closed)

Modified (native, NOT RUN):

- `mt5/Include/AZ03/Controller.mqh` (Timer adoption; marker-after; `MappedNow` operating-aware)
- `mt5/Include/AZ03/OperatingClock.mqh` (runtime gap/source fix; `AZClockCoverageEqual`; `AZServiceClock` equality path; recovery lineage ids)
- `mt5/Include/AZ03/Services/Loop.mqh` (record lineage id)
- `mt5/Tests/AZ03/ClockMaintenanceCases.mqh` (2 clock-failure fixture corrections, +3 asserts; recovery lineage id asserts)
- `mt5/Tests/AZ03/suites.json` (controller 329 → 332; `clock_integration` 48; total 3530 → 3581)
- `mt5/Experts/AZ03Harness.mq5` (include + `AZ03_CLOCK_INTEGRATION_SUITE` dispatch)
- `scripts/test_az03_mql5.ps1` (`clock_integration` → `AZ03_CLOCK_INTEGRATION_SUITE`)

NOT modified (audited, already compliant or out of scope for edits): `ServiceInputs.mqh`, `Journal.mqh`, `Readiness.mqh`, `Observe.mqh`, `BrokerSessionsDriver.mqh`, `Execution.mqh`, `Management.mqh`, `ManualBE.mqh` (see the consumer audit above for what each already satisfies).

## UNAPPROVED items found

None. The three judgment calls inside the assigned scope, named here for review rather than hidden: (1) the Loop/recovery lineage-id fix (the task explicitly assigned Task 4 to decide those sites); (2) removing lease-id equality from the `AZServiceClock` equality path (a renewal would otherwise always fail; binding is by structural + runtime checks); (3) the `certify_operating_coverage` `store=None, lineages=None` → failure default (fail-closed instead of TypeError). No other scope expansion, no private-state handling, no release enablement, no Telegram, no Live, no push.

## Complete remaining pending list

- Windows compile + run of ALL new native work (51 new asserts: 48 `clock_integration` + 3 controller; plus the Timer adoption code, `MappedNow`, the equality path, and the lineage-id change). Nothing native is passed until then.
- Task D independent final review (including confirmation of: the lease-id removal reasoning; the pre-adoption bootstrap exception in `MappedNow`; the adopted-checkpoint lineage gap; the explicit unavailable-decision record, if wanted).
- Task 6 Windows lane (final closure + migration + monitor on the final build).
- I2 (capacity-768 stored-head reading) and F2 (absent-optional cross-language divergence) design decisions — still open.
- Producer view restoration after service restart (new gap found in this task; fail-closed today, availability gap until fixed).
- Trust ceremony C1–C8 (pin still EMPTY); no fixture key created or pinned.
- Real Observe on the FINAL build (≥ 2 full server trading days + 1 rollover + 1 accepted setup); user MT5 `committed_native`; Task 13 observation O1 (still open, informational).
- Telegram stays disabled (no separate real-send permission); release certification still pending; Live decision still owed by the user.
- Push of this work requires a separate user go-ahead plus a real git diff against `1fee133` (this tree has no `.git` metadata; no push was attempted).
- The Windows lane should also confirm: the coalesced 300-row / ≥2-batch expectations, the Timer-block 3000 ms freshness window on a slow host, and that no test or fixture checkpoint still depends on generation-only lineage ids.
