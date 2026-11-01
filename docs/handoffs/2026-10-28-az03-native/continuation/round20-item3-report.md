# ROUND20 Item 3 — Controller startup / service / recovery: implementation report

- **Role:** ROUND20 Item 3 implementer (single worker, no subagents).
- **Tree:** `~/workspace/az03/d4f497c/` (base `d4f497c`), branch `feature/az03-native-mql5`.
- **Scope:** the 36 Windows ROUND19 controller failures only. Items 1 and 2 were NOT redone.
- **Status of this closure:** code-level fixes + regression asserts only. **All native cases are
  NOT RUN on this Linux machine** (no MT5 / MetaEditor / PowerShell / Wine / runner / private
  state) and **compilation is unproven here**. Nothing below is Windows/MT5 proof or release
  certification. Overall AZ03 status stays `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.
- **Hard rules kept:** no push, no Live enablement, no production EA attach or AlgoTrading
  change, no migration commit (Observe-only), no real Telegram send, no real trade/SLTP, no
  trust-key action, no private bindings/journal/ledger/account/credential/key/binary/`.tmp`
  content in any file written. No guard was loosened: 258 bound, 600/300/3000 clock limits,
  2000 ms agreement, `release_producer_unavailable` refusal, Tester-only EffectiveLive,
  1 GiB/record/batch limits, USD1000/order risk budget, TP 2.25R, structural SL, liquidity
  BE, regional locks, daily 3%, floor 90000, buffer 200 — all unchanged (verified by grep:
  no guard constant was edited).

## 1. Disposition summary (36 = 25 addressed in code + 11 carried-OPEN)

| Category | Count | Mechanism |
|---|---|---|
| Product defect fixed — F1, Timer non-operating floor commit | 21 | calendar 9 + service 9 + extension 3 |
| Product defect fixed + fixture margin fixed — F2 + F3, recovery path | 4 | lineage authority (F2a/F2b) + Confirm budget (F3) |
| Carried-OPEN | 11 | lifecycle/startup/Observe/Pause/restart — root not provable from here (see §5) |
| **Total** | **36** | |

"Fixed" above means fixed in code with a traced mechanism and a regression assert where one
is meaningful. It does NOT mean proven on Windows: the Windows lane must re-run and confirm
every one of the 25 (see §6 for the exact confirmation ask per group).

## 2. The fixes

### F1 — proven product defect: Timer never committed the non-operating service floor

**File:** `mt5/Include/AZ03/Controller.mqh`, `Timer`, non-operating branch, ~line 1085.

- **Before:** the branch only reset `m_replay_phase` and set `m_service = staged` plus a ready
  status. `state.controller.service_sequence` / `service_digest` stayed at the
  configuration-reset value forever, even for a scope-passing frame.
- **After:** when `staged.sequence > accepted.service_sequence`, Timer commits
  `next.controller.service_sequence = staged.sequence` and
  `next.controller.service_digest = digest` (the already-computed
  `AZServiceDigestAny(staged)`, i.e. the V1 digest for non-operating frames) via
  `Commit(next, error)`, returning false on commit failure — mirroring the operating path,
  which commits on adoption.
- **Why this covers exactly 21 asserts:** every one of those asserts reads the *committed*
  `state.controller.service_sequence` / `service_digest`, not the in-memory frame:
  - Calendar 9: the mode loop expects committed sequence `mode+1` (1..9) after each frame.
    Before the fix the committed value never left the reset value, so all nine failed.
  - Service 9: corrupt / different-body / future / lower checks need floor 10 (or 11 after
    restart) to refuse against; before the fix the floor never reached 10, so the refusals
    could not be observed as committed. Newer-service recovery (11, then 12) and the
    confirmed-configuration scope reset (sequence 1 in the new scope) likewise could never
    be observed as committed.
  - Extension 3: preservation of sequence 7, matching-newer sequence 8, and literal-restart
    sequence 8 all read committed state.
- **Why scope acceptance is not capability:** `AZServiceClock` in `Drive` /
  `RefreshReadiness` still decides readiness separately. Capability-rejected frames (absent,
  stale, map-changed, unconfirmed version, expired) advance the floor but grant no clock —
  exactly what the calendar asserts require (sequence `mode+1` AND `ready.clock.id == 0` for
  modes 0–8 except the good frame's capability).
- **Frames that correctly never commit:** a repeat frame (same sequence and digest) commits
  nothing; a same-sequence different-body frame is refused earlier as a `reused` scope
  failure; a lower sequence is refused by the sequence-floor scope check. None of those
  paths reach the new commit.
- **Lifecycle-neutrality check:** the lifecycle function never asserts on
  `service_sequence`/`service_digest`, and the daily-check Timer commit happens before the
  idle snapshot, so F1 cannot change any lifecycle assert outcome in either direction.
  ClockIntegration already expects Timer to commit the operating-path floor
  (`service_sequence == 1` after adoption), so F1 makes the non-operating path consistent
  with an existing accepted contract rather than inventing a new one.

### F2a — proven product gap on the recovery path: authorized policy lineage was never installed

**File:** `mt5/Include/AZ03/Controller.mqh`, `Apply`, `clock_lease_policy` branch, ~lines 593–615.

- **Before:** the staged checkpoint carried policy / confirmed / last_server / last_utc /
  accepted_service_sequence, but `staged.lineages` stayed empty. The first Timer replay
  after authorization therefore ran in cursor "learn" mode instead of against the retained
  authorized policy: lease records skipped the retained-policy structural check and the
  digest-qualified anti-aliasing check (`FoldOne`'s lease branch applies those only when
  retained lineages exist), and coverage historical/generation tracking stayed empty.
- **After:** when NOT `m_operating_present`, exactly one lineage is installed, built from
  the CONFIRMED policy bytes: id via `AZClockLineageId(staged.policy, ...)`,
  `historical_digest = staged.policy.historical_digest`,
  `historical = next.controls.configuration.clock`, `policy = staged.policy`,
  `coverage.binding = request.binding`, `proof_head.binding = request.binding` with empty
  coverage / empty proof head (sequence 0), `transition_digest = ""`.
- **Deliberately NOT done here (carried-OPEN, owner: design owner):** the operating-home
  lineage append. On an operating home the checkpoint already carries lineages, and
  appending an authorization lineage there would risk duplicating or shadowing the live
  lineage chain; that append needs a design decision, not a silent edit. This is the same
  open point as Item 1's operating-home transition question (see §5). The recovery test
  in scope here uses the legacy Panel-direct Stage/Confirm path on a non-operating home,
  so it does not need the operating-home append.
- `staged.lineage_root` is left empty (no invented root).

### F2b — proven duplicate-lineage rule gap: `pd`/`hd` computed but never compared

**File:** `mt5/Include/AZ03/OperatingClock.mqh`, `AZClockRecoveryStageWithCheckpoint`,
already-check, ~line 2483.

- **Before:** `already` required generation + coverage-sequence + proof-head-sequence
  equality only, while `pd` (last lineage policy digest) and `hd` (checkpoint policy
  digest) were computed but unused. Once F2a installs the lineage, Timer adoption advances
  the checkpoint head past the lineage's authorization-time values, so the old check would
  stop matching and recovery would append a duplicate old lineage.
- **After:** `already` is also true when `pd == hd` (same policy bytes). A different policy
  still falls through to the old-lineage append. This is the mirror image of the Python
  mirror's rule (see §4).

### F3 — fixture timing defect on the recovery Confirm path (no gate changed)

**File:** `mt5/Tests/AZ03/ControllerCases.mqh`, recovery fixture, header comment ~lines 791–794
and lease observation lines.

- **Before:** the candidate lease observation was set 1 s after the bound quote's UTC image
  (`broker.account.server_epoch - 10800 + 1`). At Confirm, derived − quote = 1000 ms +
  (now − pair_uptime). The 1001 ms throttle wait inside `AZControllerRefreshService` plus
  real Timer work (Drive, Observe Pump, BrokerDriver Pump, Telemetry Publish / file I/O in
  the Tester) already pushes now − pair_uptime past ~1000 ms on a slow run, so Confirm
  could refuse with `operating_quote_stale` even though every gate is correct. The ROUND16
  P4 comment's "~100–600 ms" assumption for derived time after the quote image assumed
  Timer work under ~1000 ms, which no contract bounds; the only contract is the 2000 ms
  agreement gate.
- **After:** the candidate observation is AT the bound quote
  (`candidate_lease.observed_utc = broker.account.server_epoch - 10800`,
  `candidate_lease.observed_server = broker.account.server_epoch`; expires fields remain
  observed + 600). Derived − quote is now exactly now − pair_uptime, restoring the full
  2000 ms budget, while derived time still sits strictly after the observation (now > pair),
  so the lease window, anchor, and agreement gates are unchanged and unweakened.
- **No-mutation properties preserved:** the stale lease (candidate lease minus 700 s) is
  unchanged, so its refusal code (`operating_quote_stale`) and no-mutation property are
  preserved; the pending-order guard still fires first with `clock_recovery_guard` before
  staging / anchor / `Now`.
- **Honesty note:** the Windows journal gives assert names only, not the failing conjunct
  or error code, so F3's timing contribution is inferred from the arithmetic above (plus
  Tester slowness noted in ROUND19), not measured on Windows. The Windows re-run must
  confirm the per-assert codes (see §6).

### Recovery path otherwise traced as sound for the quote-only fixture

Timer phase-0 `Accept` (challenge echo, marker, freshness), single-batch `Advance` (walk +
fold to READY in one call), coverage equality (both empty, historical "" / generation 0),
`ProvesCoverageAdvance` (committed head sequence 0), commit-time marker / `Now` recheck,
journal commit of sequence 1, post-commit `MarkAccepted` and marker-after checks, then
`Apply` recovery guards (Observe / flat / resolved), `AZClockRecoveryStageWithCheckpoint`
(generation 1→2, map-append of the extension map, lease structural, challenge echo, lineage
construction, transition digest), explicit anchor check (service / challenge / pair must
match the staged lease), `Now` against the bound quote, expiry recheck, journal commit plus
trailer adoption, and `AZPublishAuthorizedPolicy` export. No further product change was
made on this path, because no further defect was provable from code + names alone.

## 3. Disposition table — one row per failure (exact assert names)

Legend: **FIXED (code)** = mechanism traced and implemented; Windows re-run must still
confirm. **OPEN** = carried-OPEN with owner + reason.

### Calendar capability (9) — all FIXED (code) by F1

| Assert | Disposition |
|---|---|
| `fresh_calendar_independent_clock_capability_0` | FIXED (code) by F1 — absent frame: committed sequence must be 1; before F1 it never advanced. Capability still refused (`ready.clock.id == 0`). |
| `fresh_calendar_independent_clock_capability_1` | FIXED (code) by F1 — stale frame: committed sequence must be 2; capability still refused. |
| `fresh_calendar_independent_clock_capability_2` | FIXED (code) by F1 — changed provenance map: committed sequence must be 3; capability still refused (map-changed). |
| `fresh_calendar_independent_clock_capability_3` | FIXED (code) by F1 — observed −600 s: committed sequence must be 4; capability still refused (expired). |
| `fresh_calendar_independent_clock_capability_4` | FIXED (code) by F1 — untrusted source version: committed sequence must be 5; capability still refused. |
| `fresh_calendar_independent_clock_capability_5` | FIXED (code) by F1 — good frame: committed sequence must be 6; capability granted. |
| `fresh_calendar_independent_clock_capability_6` | FIXED (code) by F1 — unconfirmed version: committed sequence must be 7; capability still refused. |
| `fresh_calendar_independent_clock_capability_7` | FIXED (code) by F1 — observed +1 s (future image): committed sequence must be 8; capability still refused. |
| `fresh_calendar_independent_clock_capability_8` | FIXED (code) by F1 — expires +1 s (601 s window): committed sequence must be 9; capability still refused. |

### Service acceptance / floor (9) — all FIXED (code) by F1

| Assert | Disposition |
|---|---|
| `valid_service_acceptance_is_durable_before_capability` | FIXED (code) by F1 — sequence-10 frame must commit sequence 10 + V1 digest before any capability grant. |
| `corrupt_service_cannot_reset_or_advance_accepted_floor` | FIXED (code) by F1 — corrupt frame must leave floor at 10 with the old digest; before F1 there was no floor 10 to preserve. |
| `different_body_same_sequence_rejected_without_floor_reset` | FIXED (code) by F1 — same-sequence different-body frame is refused as `reused` and must leave floor 10 + old digest; before F1 the floor was never 10. |
| `future_service_does_not_poison_sequence_floor` | FIXED (code) by F1 — future frame is scope-refused and must leave floor 10; before F1 the floor was never 10. |
| `lower_service_sequence_rejected_after_invalid_payload` | FIXED (code) by F1 — sequence 9 after an invalid payload must be refused by the floor at 10; before F1 the floor was never 10. |
| `valid_newer_service_recovers_without_reset` | FIXED (code) by F1 — sequence-11 frame must commit 11 and grant capability; before F1 neither the commit nor the recovery could be observed. |
| `persisted_service_floor_rejects_replay_after_restart` | FIXED (code) by F1 — after restart the persisted floor 11 must refuse the sequence-10 replay; before F1 nothing persisted 11. |
| `restart_newer_service_preserves_clock_acquisition_expiry` | FIXED (code) by F1 — sequence-12 frame must commit 12 with expiry preserved; before F1 the commit never happened. |
| `confirmed_configuration_transition_opens_explicit_new_sequence_scope` | FIXED (code) by F1 — after a confirmed configuration transition (sequence reset to 0, new scope id), a sequence-1 frame must commit 1 and grant capability; before F1 the commit never happened. |

### Startup (3) — all OPEN

| Assert | Disposition |
|---|---|
| `startup_history_recovers_without_entry` | OPEN — owner: Windows lane for per-assert evidence, then controller owner for any defect the log identifies. Reason: no product defect provable from code + names alone (see §5). |
| `interleaved_startup_respects_feed_and_publication_work_caps` | OPEN — owner: Windows lane, then controller owner. Reason: same as above; the 8-step Drive cap × 26 iterations = 208 ≥ 200 pending bars, feed stability, and 16-per-pump publication cap trace as internally consistent in code. |
| `empty_rates_recover_without_state_deletion` | OPEN — owner: Windows lane, then controller owner. Reason: same as above; depends on an unpoisoned controller and on `Apply` not failing at its poison / owner / snapshot checks. |

### Observe / Pause (6) — all OPEN

| Assert | Disposition |
|---|---|
| `freshly_closed_setup_processed_once_in_observe` | OPEN — owner: Windows lane, then controller owner. Reason: same cascade hypothesis as §5; no independent defect provable from here. |
| `daily_baseline_missing_blocks_entry_only` | OPEN — owner: Windows lane, then controller owner. Reason: same as above; the daily-check Timer commit in F1 is lifecycle-neutral (see §2, F1). |
| `native_pause_confirmation` | OPEN — owner: Windows lane, then controller owner. Reason: same as above. |
| `pause_preserves_effective_live_management` | OPEN — owner: Windows lane, then controller owner. Reason: same as above. |
| `native_observe_confirmation` | OPEN — owner: Windows lane, then controller owner. Reason: same as above. |
| `idle_volatile_health_advances_without_overwriting_committed_feed` | OPEN — owner: Windows lane, then controller owner. Reason: same as above; the idle-feed comparison excludes `last_server_epoch` in code, so volatile health advances cannot overwrite committed feed by that comparison. |

### Restart / extension (5) — 3 FIXED (code) by F1, 2 OPEN

| Assert | Disposition |
|---|---|
| `controller_literal_disk_restart` | OPEN — owner: Windows lane, then controller owner. Reason: restart mechanics trace as consistent in code; the failure is consistent with the same cascade as §5, and no restart-specific defect (journal restore, control restore, feed cursor restore) was provable from names alone. |
| `controller_controls_and_feed_cursor_recovered` | OPEN — owner: Windows lane, then controller owner. Reason: same as above. |
| `clock_extension_preserves_collection_and_service_floor` | FIXED (code) by F1 — extension frame sequence 7 must commit and preserve the 2-row collection; before F1 the floor never reached 7. |
| `clock_extension_requires_matching_newer_service` | FIXED (code) by F1 — sequence-8 frame must commit 8 and grant capability; before F1 the commit never happened. |
| `clock_extension_literal_restart_without_send` | FIXED (code) by F1 — after restart the persisted sequence 8 must survive with 0 sends; before F1 nothing persisted 8. |

### Recovery Confirm (4) — all FIXED (code) by F2 + F3, Windows confirmation still required

| Assert | Disposition |
|---|---|
| `clock_recovery_timer_accepts_operating_frame` | FIXED (code) by F2a + F3 — Timer adoption now runs against the retained authorized lineage (F2a) instead of learn mode, and the quote-only head adopts at sequence 1; the fixture margin (F3) keeps the downstream Confirm inside the 2000 ms agreement gate. |
| `clock_recovery_confirm_success` | FIXED (code) by F2a + F2b + F3 — Confirm now stages against the installed lineage, commits exactly 2 lineages (policy-1, policy-2) with no duplicate old lineage (F2b), and the observation-at-quote margin (F3) keeps derived − quote inside the agreement gate. Pinned by the new journal-tip assert `round20_item3_recovery_checkpoint_lineages_committed`. |
| `clock_recovery_confirm_stale_refused_without_mutation` | FIXED (code) by F2 + F3 — stale branch unchanged: refuses with `operating_quote_stale` before trailer/commit, so the committed digest is unchanged. The stale lease derivation (candidate lease − 700 s) is untouched, preserving both the refusal code and the no-mutation property. Windows re-run must confirm the code + unchanged digest (see §6). |
| `clock_recovery_pending_order_refused_without_mutation` | FIXED (code) by F2 + F3 — pending-order branch unchanged: refuses with `clock_recovery_guard` before staging / anchor / `Now`, so no mutation. Windows re-run must confirm the code + unchanged digest (see §6). |

**Recovery no-mutation verification (code level):** the stale branch returns from `Apply`
before any trailer write or journal commit, and the pending-order branch returns before
staging; neither path writes the journal. This is a code trace, not a Windows observation —
the re-run must confirm the digest is byte-identical before/after each refusal.

## 4. Files changed — before / after behaviour

### `mt5/Include/AZ03/Controller.mqh` (Item 2's file — different functions edited, Item 2's `TimerOperatingReplay` diagnostics untouched)

1. **Timer non-operating branch (~line 1085), F1.** Before: scope-passing frame exposed
   only in memory. After: sequence + digest committed to journal state when the frame is
   newer than the accepted floor; commit failure returns false.
2. **Apply `clock_lease_policy` branch (~lines 593–615), F2a.** Before: staged checkpoint
   carried no lineages. After: exactly one lineage installed from the confirmed policy bytes
   when NOT `m_operating_present` (see §2 for fields). The operating-home append is
   deliberately NOT done here (carried-OPEN, design owner).

### `mt5/Include/AZ03/OperatingClock.mqh` (Item 2's file — `AZClockRecoveryStageWithCheckpoint` edited, Item 2's `Advance` fix untouched)

- **Already-check (~line 2483), F2b.** Before: `already` required generation + coverage
  sequence + proof-head sequence equality; `pd`/`hd` computed but unused. After: `already`
  is also true when `pd == hd`. Different policy still appends the old lineage.

### `mt5/Tests/AZ03/ControllerCases.mqh` (CRLF preserved; no existing assert text changed)

- **Recovery fixture, F3.** Candidate lease observation moved from +1 s after the bound
  quote to AT the bound quote (`observed_utc = server_epoch − 10800`,
  `observed_server = server_epoch`); expires fields unchanged (observed + 600); header
  comment updated with the budget arithmetic. Stale derivation unchanged.
- **3 new asserts** (see §7).

### `mt5/Tests/AZ03/ClockMaintenanceCases.mqh` (LF)

- **1 new assert** (see §7). No existing assert text changed.

### `mt5/Tests/AZ03/suites.json`

- Controller `334 → 338`; total `3704 → 3708` (prediction, not a completed total). No other
  suite count changed. Full per-suite sum verified after the edit (see §7).

### `src/az03_native/service_contracts.py` (Python mirror — F2b alignment)

- `recovery_stage` already-rule: in addition to the existing triple-equality check, the
  last lineage is treated as already-retained when
  `policy_digest(last["policy"]) == policy_digest(old_policy)`. This mirrors the native
  `pd == hd` rule exactly; without it the mirror would stage a duplicate old lineage where
  the native now does not.

### `tests/test_az03_native_service_contracts.py`

- **1 new test:** `test_round20_item3_recovery_installed_lineage_not_duplicated` — a
  checkpoint with an installed policy-1 lineage (authorization-time empty head) whose head
  later advanced to sequence 1 must stage exactly [installed, new] (policy-2), with
  distinct lineage ids. Under the old mirror rule this staged 3 lineages.
- Ruff import-format fix only (blank line between `import copy` and the `from` import).

### `tests/test_az03_native_controller_recovery_p2p4.py`

- Docstring update only: the empty-lineages case is now described as the legacy learn case
  (before Item 3 the policy Confirm stored no lineages); Item 3 installs the lineage at
  authorization. No assertion changed.

### Item 1 files — NOT touched

No Item 1 file was edited. Item 1's `r20_*` asserts, candidate-mode producer/writer pair,
and staged UNCONFIRMED policy are untouched. The recovery test in scope here uses the
legacy Panel-direct Stage/Confirm path, not Item 1 candidate mode, so Item 1's open
transition method is not required for this test's recovery Confirm — but it remains
carried-OPEN for recovery on an operating home (see §5).

## 5. Carried-OPEN items with owners

1. **Lifecycle 11 (startup 3 + Observe/Pause 6 + restart 2). Owner: Windows lane first,
   controller owner second.** The startup loop mechanics trace as internally consistent in
   code (Drive caps Steps at 8 per call; 26 iterations × 8 = 208 ≥ 200 pending bars; Feed
   Poll stability — first poll stabilizing, second poll ready after the +2000 ms monotonic
   advance; 200 M5 / 100 H1 closed bars; publication cap 16 per Telemetry Pump; idle-feed
   comparison excludes `last_server_epoch`). Downstream asserts all depend on an
   unpoisoned controller and on `Apply` not failing at its poison / owner / snapshot
   checks, so a single early Drive/Timer failure — whose code is NOT in the sanitized
   ROUND19 JSON, and whose discriminating evidence (the test's own "Task13 first startup
   failure" print) is not included in it — would cascade through the whole function. The
   honest disposition is therefore carried-OPEN, not a fabricated fix. **Windows ask:**
   re-run the lifecycle function and supply, per assert, the failing conjunct, the error
   code, and that print. Do not re-litigate the P4 management phases: they are not the
   failing group.
2. **Operating-home policy-lineage append (F2a gap). Owner: design owner.** Whether the
   authorization path appends a lineage on an operating home, and how it interacts with
   the live lineage chain, needs a design decision.
3. **Item 1's open transition method. Owner: design owner / Item 1 owner.** Recovery
   candidate production on an operating home is refused fail-closed with
   `operating_candidate_transition_required` because no production transition-record
   publisher exists. Open question (unchanged): whether Loop gains a transition-commit
   method fed by the recovery proposal, or the EA publishes the transition record first.
   **Recovery on an operating home still needs this method** — it is carried-OPEN, never
   silently downgraded, and the recovery test fixed here does not exercise it.
4. **Item 1's literal `candidate-<request_digest>` lineage naming — NOT adopted** (Section C
   D2 staged-policy lineage, `AZClockLineageId`, retained). Owner: design owner if
   revisited.
5. **All standing Item 2 carried-OPEN items** (Windows re-run + proof revalidation;
   residual `operating_head_digest` provenance if it reappears after the Item 2 fix — treat
   as a new defect; legacy `TryOperatingAcquire` minting path to be retired or upgraded,
   never accommodated by loosening the cursor; wrapped-head 768/48h decision;
   journal-absent acquisition; native ceremony/export gaps; installer/monitor; operator
   Import/Commit; trust ceremony C1–C8; final freeze/review/certificate; user Live
   decision). Unchanged by this item.

## 6. Windows re-run confirmation ask (exact)

- **F1 groups (21):** confirm each assert's committed sequence/digest matches the table
  in §3 (calendar `mode+1`; service floor 10/11/12; extension 7/8) AND that capability
  (`ready.clock.id`) is 0 for capability-rejected frames and > 0 for good frames.
- **Recovery (4):** confirm Timer acceptance (sequence 1); Confirm success (new map rows,
  sends 0, journal tip lineages exactly [policy-1, policy-2]); stale refusal code
  `operating_quote_stale` with the committed digest byte-identical before/after;
  pending-order refusal code `clock_recovery_guard` with the committed digest byte-identical
  before/after.
- **Lifecycle (11):** per assert, the failing conjunct, the error code, and the "Task13
  first startup failure" print.
- **New asserts (4):** confirm all four execute and pass; any failure is a new defect, not
  a fixture adjustment, unless the Windows log proves the expectation itself wrong.

## 7. New / changed native asserts and registry totals

### New native asserts (4, all straight-line, all NOT RUN)

| Assert | Suite | Location |
|---|---|---|
| `round20_item3_newer_service_digest_tracks_newest_frame` | controller | `ControllerCases.mqh:478`, right after `restart_newer_service_preserves_clock_acquisition_expiry`. Computes `AZServiceDigest` for the sequence-12 frame and asserts committed `accepted.controller.service_digest == digest12` with length 64. Discriminates F1: without the fix the committed digest stays "". |
| `round20_item3_extension_service_digest_persists_across_restart` | controller | `ClockMaintenanceCases.mqh:637` (digest captured line 633), in the extension cases. After Shutdown/restart asserts the committed digest equals the sequence-8 digest (length 64) alongside the unchanged `clock_extension_literal_restart_without_send` assert. Discriminates F1 digest commit + journal persistence. |
| `round20_item3_policy_checkpoint_lineage_installed` | controller | `ControllerCases.mqh:838`, right after `clock_recovery_policy_authorized`. Reads the journal tip via `AZReadCommittedOperatingCheckpoint` and asserts exactly 1 lineage, `lineages[0].policy.id == "policy-1"`, `policy.id == "policy-1"`, `policy.confirmed`. Proves F2a end-to-end. |
| `round20_item3_recovery_checkpoint_lineages_committed` | controller | `ControllerCases.mqh:912`, right after `clock_recovery_confirm_success`. Reads the journal tip and asserts exactly 2 lineages, `[0].policy.id == "policy-1"`, `[1].policy.id == "policy-2"`, distinct lineage ids, `policy.id == "policy-2"`, `policy.confirmed`. Proves F2a + F2b (no duplicate lineage) end-to-end. |

No existing assert text was changed; existing asserts were only followed by new lines. No
new lifecycle asserts were added (no lifecycle fix to pin).

### Literal assert counts (verified, not executed counts)

- `ControllerCases.mqh` AZAssert occurrences: 185 → 188 (+3).
- `ClockMaintenanceCases.mqh` AZAssert occurrences: 91 → 92 (+1).
- All four new asserts are straight-line (executed once each), so the controller suite
  prediction grows by exactly 4.

### suites.json before / after

| | Before | After |
|---|---|---|
| controller | 334 | **338** |
| clock_integration | 96 | 96 (unchanged) |
| services | 372 | 372 (unchanged) |
| clock_producer | 85 | 85 (unchanged) |
| **Total (22 suites)** | **3704** | **3708** |

The total was recomputed as the sum over all 22 suites after the edit. This is a
prediction, not a completed/accepted total; the ROUND19 prediction was 3677, not a
completed total, and the same caveat applies here.

### Balance check (not compilation)

A comment/string-aware brace/paren/bracket scan over the four touched MQL files
(`Controller.mqh`, `OperatingClock.mqh`, `ControllerCases.mqh`,
`ClockMaintenanceCases.mqh`) returned 0/0/0 for each. This is NOT compilation.

## 8. Focused Python tests + Ruff (exact counts)

Focused files (touched areas + regressions): `test_az03_native_service_contracts.py`,
`test_az03_native_round20_item1.py`, `test_az03_native_sectionC.py`,
`test_az03_native_clock_producer.py`, `test_az03_native_clock_producer_extra.py`,
`test_az03_native_controller_recovery_p2p4.py`, `test_az03_native_clock_adoption.py`,
`test_az03_native_controller.py`.

- **Final focused run: 176 passed, 3 failed, 1 skipped.**
- The 3 failures are all pre-existing and environmental, unrelated to this item:
  `test_provisioner_writes_native_plaintext_with_owner_only_acl` and
  `test_provisioner_rejects_invalid_input_without_changing_existing_state[True-False]` /
  `[False-True]` fail with `FileNotFoundError: 'powershell'` — they shell out to PowerShell
  for Windows ACL provisioning, which does not exist on this Linux machine. This is the
  same environmental class as Item 1's `test_az03_native_runner.py` powershell failures.
- The new test `test_round20_item3_recovery_installed_lineage_not_duplicated` passes, as
  do the existing `test_fix_first_recovery_lineage_count_matches_native` and all recovery /
  adoption / controller / sectionC / round20-item1 / clock-producer tests in the focused set.
- **Ruff (scoped to touched Python files): all checks passed** after one auto-fixable
  import-format fix in the new test (blank line between `import copy` and the `from`
  import). Command: `ruff check src/az03_native/service_contracts.py
  tests/test_az03_native_service_contracts.py
  tests/test_az03_native_controller_recovery_p2p4.py`.
- **Full pytest is NOT claimed:** the full suite remains environmentally blocked on this
  partial tree by missing legacy `test_h1_m5` modules (standing state). Focused results
  are not Windows proof.

## 9. Secret scan

Scanned all changed files for credentials / keys / private content (bindings, journal,
ledger, account, credential, key, binary, `.tmp`). Result: **no new secrets**. The only
matches are pre-existing and unrelated to this item's edits (redaction fixtures with
`<redacted>` values, the word "tokens" in a pre-existing status string, the `secrets`
module import, and a redacted Telegram endpoint in an existing test). New values in this
item are synthetic fixture data only (policy ids `policy-1` / `policy-2`, digests computed
in-test, server epochs, uptimes).

## 10. Limitations (explicit)

1. All native cases — new and changed — are NOT RUN here; compilation is unproven here.
   The Windows lane must compile (EA, service, common harness) and run all 22 suites
   serially before any of §3's FIXED rows can be called proven.
2. The exact ROUND19 failing conjunct / error code for each lifecycle failure and for
   each recovery failure is undetermined from the sanitized journal (names only). F1/F2/F3
   are therefore NOT presented as proven to fix the lifecycle 11, and the recovery 4 are
   presented as fixed in code with a traced mechanism, pending the §6 confirmation.
3. The F3 timing contribution is justified by gate arithmetic (1001 ms throttle + unbounded
   Timer work vs the 2000 ms agreement contract), not by a measured Windows timing.
4. No DST was guessed, no receipt was manufactured, no previous report or old evidence was
   altered, and no Item 1/2 assert or production line was altered (only the stated
   different-function edits in Item 2's files).
5. Recovery on an operating home still needs Item 1's open transition-commit method (§5.3);
   this item does not close it.
