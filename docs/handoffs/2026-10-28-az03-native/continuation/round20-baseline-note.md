# ROUND20 baseline note — Linux tree for `d4f497c`

Status: **CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING** (unchanged).
Live disabled. No push, no EA attach, no migration commit, no Telegram send,
no guard loosening. All native cases remain **NOT RUN** on this Linux machine
(no MT5 / MetaEditor / PowerShell / Wine / runner / private state here).
Nothing in this note is Windows/MT5 proof; the Windows evidence below is
quoted from the sanitized ROUND19 results JSON and review, not re-proven here.
Code review or Python mirrors must never be presented as Windows/MT5 proof.

## 1. Base verification (done first, before any copying)

- Remote head on branch `feature/az03-native-mql5`, repo `nad1011/indicators`,
  verified via `github list_commits` with the branch SHA parameter:
  `d4f497c1a5d6036afc653f1e14c7feb57e356337`
  — "docs(az03): record ROUND19 Windows failures and ROUND20 implementation handoff".
- Parent (next commit listed): `9e73bf2825cf6ad4a5f741e7c646a65d8291d9e3`
  — the ROUND18 push. Matches the expected parent exactly.
- ROUND20 handoff at that head, via `get_file_contents` with
  `ref feature/az03-native-mql5`:
  `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND20.md`,
  blob SHA `1ddd212ebb6979a2ff18736a04b4b9bdc34e93ad` — matches exactly.
- The head had NOT moved and the handoff blob did NOT differ, so construction
  proceeded. Had either differed, work would have stopped and been reported
  as a blocker instead.
- Results/review JSON verification: schema `az03-round19-windows-review-v1`,
  `source_commit 9e73bf2825cf6ad4a5f741e7c646a65d8291d9e3`.

## 2. Construction method

- Starting point: local tree `~/workspace/az03/5e67416/` — the tree as pushed
  for ROUND18 (head `9e73bf28`; 43 files in the ROUND18 push manifest
  `~/workspace/az03/az03-push-manifest-round18`).
- Older trees were never modified; `5e67416` was only READ/COPY source.
- Copied with rsync to the NEW local tree only:
  `~/workspace/az03/d4f497c/`
- Exclusion list applied at every depth:
  `__pycache__/`, `.pytest_cache/`, `.ruff_cache/`, `.tmp/`, `*.pyc`,
  `*.muse-github-snapshot-sync.json*`, symlinks, and manifest/sync-record
  files (`az03-push-manifest*`).
- Then the Windows-added documents at `d4f497c` were overlaid, each fetched
  via `get_file_contents` (`ref feature/az03-native-mql5`) and blob-verified
  before placement. The `/tmp` convenience copies (`/tmp/r20-handoff.md`,
  `/tmp/r20-review.md`, `/tmp/r20-results.json`) were confirmed to blob-match
  the remote fetches exactly, and were used as the placement bytes.
- The `round19-p4-*.txt` files are Windows-local evidence under `.tmp` and
  are NOT published: they were not expected, not fetched, and not fabricated.
  Only their sanitized summary objects inside `round19-windows-results.json`
  are present (see §5).
- No `.git` metadata is present in the new tree (none was expected).

## 3. Overlaid files (all three were NEW — no matching copy existed in `5e67416`)

| File | Remote blob SHA (at `d4f497c`) | Local blob after placement |
|---|---|---|
| `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND20.md` | `1ddd212ebb6979a2ff18736a04b4b9bdc34e93ad` | `1ddd212ebb6979a2ff18736a04b4b9bdc34e93ad` — MATCH |
| `docs/handoffs/2026-10-28-az03-native/continuation/round19-windows-review.md` | `2212835f1a3bb8e2d10dfaf15142834f22193956` | `2212835f1a3bb8e2d10dfaf15142834f22193956` — MATCH |
| `docs/handoffs/2026-10-28-az03-native/continuation/round19-windows-results.json` | `19fc31f75f34dcae12161abb39baecdae1aa1f0c` | `19fc31f75f34dcae12161abb39baecdae1aa1f0c` — MATCH |

No other Windows-added document was overlaid; the handoff references only
these two continuation documents besides itself. No file in `5e67416` was
overwritten by an identical-content overlay — all three were additions.

## 4. Verification

### (a) Registry totals — `mt5/Tests/AZ03/suites.json`

- Sum over all 22 suites: **3677** — matches the registry prediction.
- Required suites: services **357**, controller **334**, clock_producer **85**,
  clock_integration **84**, clock_provisioning **81** — all match.
- Full registry: smoke 1, smoke-red 1, contracts 135, feed 72, h1 118,
  ifvg 253, strategy 578, order_block 431, state 103, risk 112, replay 13,
  execution 234, execution_tester 64, controller 334, management 403,
  services 357, migration 33, observe 52, broker_sessions 133,
  clock_provisioning 81, clock_producer 85, clock_integration 84.
- 3677 is a PREDICTION, not a completed/accepted total (see §5: only 19
  suites completed, 2930 cases; 3 suites timed out without a final summary).

### (b) Blob spot-checks

Pre-existing files — local blob vs remote at `9e73bf28` (via
`get_file_contents`):

| File | Local blob | Remote blob at `9e73bf28` | Result |
|---|---|---|---|
| `mt5/Tests/AZ03/suites.json` | `40e08b2143b852c4c2f4320ca5a3f1f16ba59d09` | `40e08b2143b852c4c2f4320ca5a3f1f16ba59d09` | MATCH |
| `mt5/Include/AZ03/OperatingClock.mqh` | `c515c5756631fd70f4c50465b1ecbab01dea76ff` | `c515c5756631fd70f4c50465b1ecbab01dea76ff` | MATCH |
| `mt5/Include/AZ03/Services/Loop.mqh` | `d04a7d60d562f7752c793622e511aa0718ad9bd0` | `d04a7d60d562f7752c793622e511aa0718ad9bd0` | MATCH |
| `mt5/Include/AZ03/Controller.mqh` | `5a564442366b9dd4081aef8953e0cc11e3b70772` | `5a564442366b9dd4081aef8953e0cc11e3b70772` | MATCH |

Overlaid files — local blob vs remote at `d4f497c`: see §3, all three MATCH
(`CONTINUE-HERE-ROUND20.md`, `round19-windows-results.json`, plus the review).

### (c) File count and private-content check

- Copied files (excluding the excluded categories): **1470**.
- Plus 3 overlaid files: **1473** at baseline verification.
- This note is an additional file, so the tree holds **1474** files with it.
- Private-content check on the new tree: 0 symlinks; 0 `__pycache__` /
  `.pytest_cache` / `.ruff_cache` / `.tmp` directories; 0 `*.pyc` files;
  0 `*.muse-github-snapshot-sync.json*` files; 0 `*.bin` / `*.ex5` /
  `*.key` / `*.pem` files; 0 `round19-p4-*.txt` files; no `.tmp` content
  copied. No bindings, journal/ledger contents, account data, credentials,
  keys, or binaries were copied. (Pre-existing source filenames containing
  "journal"/"account"/"credentials" — e.g. `Journal.mqh`,
  `Services/Credentials.mqh`, research docs — are ordinary tracked source
  and docs from the `5e67416` tree, not private Windows state.)
- Read in full from the remote head (authoritative): `CONTINUE-HERE-ROUND20.md`,
  `continuation/round19-windows-review.md`,
  `continuation/round19-windows-results.json`.

## 5. Failure inventory — drawn from `round19-windows-results.json` (not summaries alone)

Windows context recorded in the JSON/review (quoted, not re-proven here):

- EA / service / harness compile, MetaEditor/MT5 build 6230: **0 errors /
  0 warnings** (EA 19.763 s, service 5.917 s; harness also 0/0).
- Full Windows Python: **2988 passed / 22 skipped / 0 failed**, 164.26 s,
  exit 0. Scoped Ruff PASS; received-diff whitespace check PASS.
- Registry: 22 suites invoked serially; **19 completed with 2930 cases**;
  **14 ordinary suites PASS**; smoke-red is the independently verified
  expected RED; **4 completed suites FAIL**; **3 suites TIME OUT** without
  a final summary. Unexpected failures in completed suites: **42**
  (controller 36 + services 2 + contracts 2 + broker_sessions 2).
- P4 standalone: **14/14**, accepted (nonce
  `45fad17aa4af416280ed40970cd406e9`).
- Full Controller (P4 full order): **334 cases / 36 failed**, rejected
  (nonce `7ef800ec3c3149b7b2b9c70a5a9ac531`).
- Six earlier management-phase failures now pass in both orders.
- Missing local-input load: **0 monotonic ms in both runs**
  (standalone wall 00:32:32.619, mono 17794546→17794546; full-order wall
  00:37:31.953, mono 18093875→18093875) — not the old ~299 s stall.
- Tick2 callbacks: **22024.830 ms / 21870.429 ms** (≈22.025 s / ≈21.870 s).
  Controller summary `processing_latency.max_callback_ms = 906.571` is
  scoped differently and does NOT bound those paths.
- Common data path: **58 UTF16 units**.
- Replay: **13/13** on the frozen task8 pack (existing frozen
  129092-M5-close pack) — software parity validation, not a live latency
  proof or financial study.
- Installer/monitor gates were not opened because native acceptance failed.
  No operator Commit, trust action, real Observe, Live, or real Telegram
  was performed.

### Per-suite table (expected = registry, observed = completed-case count; `—` = no final summary)

| Suite | Status | Expected | Observed | Failed | Journal (assertions / failed) |
|---|---|---|---|---|---|
| smoke | PASS | 1 | 1 | 0 | 1 / 0 |
| smoke-red | EXPECTED_RED_VERIFIED | 1 | 1 | 1 (deliberate) | 2 / 1 |
| contracts | FAIL | 135 | 135 | 2 | 135 / 2 |
| feed | PASS | 72 | 72 | 0 | 72 / 0 |
| h1 | PASS | 118 | 118 | 0 | 118 / 0 |
| ifvg | PASS | 253 | 253 | 0 | 253 / 0 |
| strategy | TIMEOUT_NO_SUMMARY | 578 | — | — | 486 / 4 (partial) |
| order_block | PASS | 431 | 431 | 0 | 431 / 0 |
| state | PASS | 103 | 103 | 0 | 103 / 0 |
| risk | PASS | 112 | 112 | 0 | 112 / 0 |
| replay | PASS | 13 | 13 | 0 | 13 / 0 |
| execution | PASS | 234 | 234 | 0 | 234 / 0 |
| execution_tester | PASS | 64 | 64 | 0 | 64 / 0 |
| controller | FAIL | 334 | 334 | 36 | 334 / 36 |
| management | PASS | 403 | 403 | 0 | 403 / 0 |
| services | FAIL | 357 | 357 | 2 | 357 / 2 |
| migration | PASS | 33 | 33 | 0 | 33 / 0 (first setup attempt was SETUP_NO_RESULT after disk exhaustion; fresh run passed) |
| observe | PASS | 52 | 52 | 0 | 52 / 0 |
| broker_sessions | FAIL | 133 | 133 | 2 | 133 / 2 |
| clock_provisioning | PASS | 81 | 81 | 0 | 81 / 0 |
| clock_producer | TIMEOUT_NO_SUMMARY | 85 | — | — | 33 / 0 (partial) |
| clock_integration | TIMEOUT_NO_SUMMARY | 84 | — | — | 72 / 9 (partial) |

Partial-journal counts are diagnostics, NOT accepted suite counts.

### Failed assertion names

**Controller — all 36:**

1. `fresh_calendar_independent_clock_capability_0`
2. `fresh_calendar_independent_clock_capability_1`
3. `fresh_calendar_independent_clock_capability_2`
4. `fresh_calendar_independent_clock_capability_3`
5. `fresh_calendar_independent_clock_capability_4`
6. `fresh_calendar_independent_clock_capability_5`
7. `fresh_calendar_independent_clock_capability_6`
8. `fresh_calendar_independent_clock_capability_7`
9. `fresh_calendar_independent_clock_capability_8`
10. `valid_service_acceptance_is_durable_before_capability`
11. `corrupt_service_cannot_reset_or_advance_accepted_floor`
12. `different_body_same_sequence_rejected_without_floor_reset`
13. `future_service_does_not_poison_sequence_floor`
14. `lower_service_sequence_rejected_after_invalid_payload`
15. `valid_newer_service_recovers_without_reset`
16. `persisted_service_floor_rejects_replay_after_restart`
17. `restart_newer_service_preserves_clock_acquisition_expiry`
18. `confirmed_configuration_transition_opens_explicit_new_sequence_scope`
19. `startup_history_recovers_without_entry`
20. `interleaved_startup_respects_feed_and_publication_work_caps`
21. `empty_rates_recover_without_state_deletion`
22. `freshly_closed_setup_processed_once_in_observe`
23. `daily_baseline_missing_blocks_entry_only`
24. `native_pause_confirmation`
25. `pause_preserves_effective_live_management`
26. `native_observe_confirmation`
27. `idle_volatile_health_advances_without_overwriting_committed_feed`
28. `controller_literal_disk_restart`
29. `controller_controls_and_feed_cursor_recovered`
30. `clock_extension_preserves_collection_and_service_floor`
31. `clock_extension_requires_matching_newer_service`
32. `clock_extension_literal_restart_without_send`
33. `clock_recovery_timer_accepts_operating_frame`
34. `clock_recovery_confirm_success`
35. `clock_recovery_confirm_stale_refused_without_mutation`
36. `clock_recovery_pending_order_refused_without_mutation`

**Clock_integration — all 9 (timeout suite; 72 partial assertions / 9 failures):**

1. `sectionB_timer_first_call_pending_not_adopted`
2. `timer_replays_producer_frame`
3. `repeat_frame_idempotent`
4. `restart_requires_new_pair_and_preserves_mapping`
5. `sectionB_restart_bounded_calls_service_ready`
6. `sectionB_timer_marker_change_at_commit_refused`
7. `sectionB_timer_marker_restored_adopts`
8. `checkpoint_commit_before_feed_watermark`
9. `sectionB_cursor_sliced_to_ready_exact`

Diagnostic recorded in the handoff: service blocked with
`operating_head_digest`, sequence 0, 51 Timer calls.

**Strategy — all 4 (timeout suite; 486 partial assertions / 4 failures):**

1. `strategy_bad_step_rejected_5`
2. `strategy_bad_step_valid_retry_5`
3. `strategy_bad_step_rejected_6`
4. `strategy_bad_step_valid_retry_6`

**Services — 2:**

1. `round18_restart_producer_restored_without_lease`
2. `round18_restart_producer_coverage_preserved`

**Broker_sessions — 2:**

1. `g3_wednesday_finalized`
2. `g3_wednesday_quote_counted_for_wednesday_only`

**Contracts — 2:**

1. `raw_v2_final_path_limit`
2. `raw_v2_utf16_path_limit`

(Per the handoff, these two positives request 259-unit paths against the
approved 258-unit production limit — a confirmed fixture arithmetic defect,
not a Common-path cause. The supplementary-character positive is also
173 units; home 173 + artifact suffix 86 = 259.)

**Timeout suites — partial journals:**

- clock_integration: 72 assertions / 9 failures (listed above), no summary.
- clock_producer: 33 assertions / 0 failures, no summary; timeout occurred
  immediately after `clockprod_proves_coverage_advance`, before the next
  source block's second writer Configure/Begin.
- strategy: 486 assertions / 4 failures (listed above), no summary.

**Smoke-red (deliberate, not an unexpected failure):**

- `actual_native_version` — expected RED, independently verified.

## 6. What this baseline does NOT claim

- No native suite was run on this machine; all native counts above are
  Windows-reported, quoted from the sanitized JSON/review.
- No source file was changed in this baseline step apart from adding the
  three overlaid Windows documents and this note.
- Next work (ROUND20 implementation) starts from this tree at
  `~/workspace/az03/d4f497c/`, with the failure inventory above as the
  authoritative fix list, under the same hard rules: no push, no Live,
  no EA attach, no migration commit, no Telegram send, no guard loosening.
