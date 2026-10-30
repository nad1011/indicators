# AZ03 Task 2 FIX report — clock findings F-C1–F-C4, Ruff, operating Step wiring, Important items

- Base: `nad1011/indicators`, branch `feature/az03-native-mql5`, commit
  `eac8318d39cae8e48db615b713a469f94d6caa31`, local tree
  `~/workspace/az03/eac8318/` (no `.git` metadata in that tree).
- This report fixes the independent review in
  `docs/handoffs/2026-10-28-az03-native/continuation/round13-task2-clock-review.md`.
  The review report and Task 1 files were NOT touched.
- Authority: user approval in chat 2026-10-30 — clock option 2 / subplan
  approved for execution including same-offset refresh WITH exposure and
  strict gap recovery; risk budget USD 100000 × 1% = USD 1000 per order
  (not 1% of equity; fees/swap/slippage separate). No push, no Live, no
  production EA install/attach, no MT5 migration commit, no real Telegram
  send, no evaluation test trades. Production stays in Observe.
- Honest status of this round: **Python fixes are implemented and proven
  by actually running the tests (GREEN). Native fixes are implemented in
  code with new cases written, brace/paren-balanced after stripping
  strings/comments, helper names unique — but UNCOMPILED on Linux.
  Native Windows evidence is still PENDING (see § Windows-pending).
  Nothing in this report claims native PASS, release certification, or
  real Observe evidence.**

## Evidence summary (actually run)

- Tests-first RED, 2026-10-30 (before any source fix):
  `PYTHONPATH=src:tests:scripts /tmp/az03venv/bin/python -m pytest
  tests/test_az03_native_service_contracts.py -q -p no:cacheprovider -k
  "test_fix or test_operating_recovery"` → **8 failed, 2 passed,
  31 deselected**. The 8 failures were exactly the 8 new service-contracts
  fix tests; the 2 passes were the pre-existing operating-recovery tests.
- After the Python fixes, fix tests GREEN:
  `pytest tests/test_az03_native_service_contracts.py
  tests/test_az03_native_state.py tests/test_az03_native_observe.py -q -p
  no:cacheprovider -k "test_fix or test_operating_recovery"` →
  **12 passed, 89 deselected** (8 service-contracts fix + 1 state-trailer
  fix + 1 observe fix + 2 pre-existing recovery).
  Final re-run of `-k test_fix` alone: **10 passed, 91 deselected**.
- Full six-file re-run (observe, broker_sessions, broker_driver,
  service_contracts, state, control_pack) with
  `PYTHONPATH=src:tests:scripts`, `/tmp/pytest-of-root` cleaned between
  runs: **205 passed, 1 skipped, 21 failed**.
  Baseline at the start of this round was 195 passed, 1 skipped,
  21 failed; 195 + 10 new fix tests = 205, so there are **no regressions**.
  All 21 failures are the known environmental causes, classified here:
  18 from the missing generated reference manifest
  `.tmp/az03-native-reference-final/manifest.json` (fixture setup, before
  any Task 2 code runs; deliberately NOT regenerated on the changed
  closure) — 17 in `test_az03_native_observe.py` (certificate/common-
  identity tests) and 1 in `test_az03_native_broker_sessions.py` — and
  3 from missing `powershell` on Linux (Windows-only provisioner tests in
  `test_az03_native_service_contracts.py`). No failure names any fix
  line.
- Ruff, exact 12-file Task 2 Python scope (6 source: `service_contracts`,
  `state_codec`, `control_pack`, `observe`, `broker_sessions`,
  `broker_driver`; 6 test files of the same six areas): before this round
  the agent's own run gave 29 errors (the reviewer reported 14 on a
  narrower reading; the discrepancy is reported, not hidden — the extra
  errors are I001 import-sorting findings in test files and F401 unused
  imports that the reviewer's scope counted differently, plus 1 F821 and
  1 F841 introduced by this round's own first-draft tests, both fixed by
  hand below). After fixes: **`ruff check` on exactly those 12 files →
  All checks passed!** No check was disabled; the one `strict=False`
  addition is semantics-preserving (see Ruff section).
- Native: **WINDOWS-PENDING, never passed** (see § Windows-pending).
  New native assertion counts (counted as `AZAssert(` calls):
  controller suite 266 → **289** (+23: 14 `AZOperatingFixCases` + 9
  `AZControllerClockRecoveryCases`), state suite 84 → **86** (+2 trailer
  cases), services suite 333 → **348** (+15 `AZOperatingLoopCases`).
  `mt5/Tests/AZ03/suites.json` was updated to exactly those totals.

## F-C1 — exact-signature recovery wrapper (FIXED)

- What was wrong: `OperatingClock.mqh:984–992` (old numbering) delegated
  the 5-argument `AZClockRecoveryStage` to `AZClockRecoveryStageWithCheckpoint`
  with an empty checkpoint, while the comment at `:883–886` claimed it
  refused with `clock_recovery_checkpoint_required`; that string existed
  nowhere in code or tests. Failure was only indirect, via the generation
  gate, and only for proposals whose generation was not exactly 1.
- What changed:
  - `mt5/Include/AZ03/OperatingClock.mqh` — the 5-argument form now
    **unconditionally and explicitly** returns
    `AZFail(error,"clock_recovery_checkpoint_required","recovery requires
    the trailer checkpoint; use AZClockRecoveryStageWithCheckpoint")`,
    fail closed, no state change, no delegation. The misleading comment
    above the recovery section was corrected to state the refusal rule
    and why delegation is impossible (the checkpoint lives in the state
    trailer, not in `AZState`).
  - `mt5/Tests/AZ03/ClockMaintenanceCases.mqh` — new case
    `operating_fix_recovery_stage_five_arg_refuses` in
    `AZOperatingFixCases`: a generation-1 proposal still refuses with
    exactly that code and the candidate stays empty.
- Python mirror: **none exists and none was invented**. The Python
  `recovery_stage` always takes the checkpoint inside `original`, so
  there is no 5-argument Python form to mirror; that is stated here, not
  papered over.
- RED→GREEN: native case only (UNCOMPILED on Linux — Windows gate
  pending). No Python test applies.

## F-C2 — native Controller `clock_recovery` Confirm cases (FIXED, with one residual question for the re-reviewer)

- What was wrong: no recovery-Confirm case existed, and the Confirm path
  depended on an undocumented Timer side effect: `Controller.Timer`
  calls `m_clock_runtime.Accept` on a candidate frame, then the
  runtime-taking `AZServiceClock` rejects it (wrong policy generation /
  digest vs the checkpoint policy) and discards it (`m_service`
  emptied) — but the runtime anchor installed by `Accept` persists, and
  `Controller.Apply`'s `clock_recovery` branch then calls
  `m_clock_runtime.Now(staged.lease, …)`, which only works because of
  that anchor.
- What changed (explicit path, spec-consistent, no new semantics):
  - `mt5/Include/AZ03/Controller.mqh` — the `clock_recovery` branch now
    carries a comment documenting the exact sequence (Panel Stage/Confirm
    60 s window → Apply guards → `StageWithCheckpoint` from the trailer
    checkpoint → explicit anchor check → `Now` against the current bound
    quote → expiry recheck → journal commit plus trailer adoption), and
    an **explicit pre-`Now` anchor check**: the runtime must be anchored
    and its service instance, challenge consumer/nonce and pair uptime
    must equal the staged lease's, else
    `operating_runtime_unanchored`. This restates `Now`'s own lease-match
    rules, so it changes no accepted outcome — a lease that passes it
    still faces `Now` — but Confirm no longer silently relies on Timer's
    anchor side effect. (This file uses CRLF; the edit was applied with a
    byte-exact replacement preserving CRLF.)
  - `mt5/Tests/AZ03/ControllerCases.mqh` — new fake
    `CAZControllerOperatingService` overriding `LoadOperating` (the
    existing `CAZControllerService` overrides `Load` only), and new
    function `AZControllerClockRecoveryCases` (9 asserts), called from
    `AZControllerCases`: init → configuration → `clock_lease_policy`
    (gen 1) → challenge read via `AZReadClockChallenge` → process marker
    published → Timer-accepted operating frame (sequence 1, frame
    produced/pair uptimes set 1000 ms in the future at build time so the
    1001 ms Timer-throttle wait lands the frame just fresh instead of
    consuming most of the 3000 ms runtime freshness bound) → recovery
    success (gen-2 policy, extended map, candidate lease from the same
    anchored pair/challenge, observation 1 s after the bound quote's UTC
    image so derived time sits inside the 2000 ms agreement bound with
    margin) → Stage-valid / Confirm-stale refusal → pending-order
    refusal. The candidate lease observation offset and the future
    uptime trick are documented in the case comments.
- Residual question for the re-reviewer (flagged, not invented around):
  the subplan's "Stage-valid/Confirm-expired" case cannot be a
  derived-window `operating_lease_expired` refusal through this path,
  because `Now`'s pair-age freshness check (600000 ms) fires before the
  window check can see an elapsed time ≥ 600 s, and `Apply`'s post-`Now`
  recheck is defense-in-depth after a `Now` that already guarantees the
  window. The implemented case is therefore a Stage-valid proposal whose
  candidate lease observation sits 700 s before the current bound quote:
  Stage builds the candidate (generation, map, binding, challenge all
  valid), Confirm refuses with `operating_quote_stale`, state unchanged.
  The re-reviewer is asked to confirm this stale-quote refusal is the
  intended reading, since no test can wait 600 s for a genuine window
  expiry. The pending-order case refuses with `clock_recovery_guard`,
  state unchanged.
- RED→GREEN: native cases only (UNCOMPILED on Linux).

## F-C3 — native preserved-state digest is counts-only (FIXED, both languages)

- What was wrong: the native digest was
  `config.id|config.version|count(regions)|count(attempts)|last_server|last_utc|accepted_service_sequence`
  — no region/attempt contents, no feed/strategy bars, no collection ID,
  no separate watermark — against design I3 (non-clock configuration,
  feed/strategy raw bars and timestamps, consumed regions, attempts,
  service sequence floor, completed-close watermark, collection ID).
- What changed — canonical text, byte-identical in both languages, then
  SHA-256 of its UTF-8 bytes; every line ends with `\n`; field order:
  `az03-preserved-v1`; `config|<binding server>|<login>|<symbol>|<magic>|<id>|<version>|<source_id>|<build_hash>|<reference_hash>|<confirmed 1/0>`;
  `economics|<count>` then per economics
  `economics|<id>|<symbol>|<source_id>|<valid_from>|<valid_until>|<tick_size:.8f>|<tick_value:.8f>|<point:.8f>|<contract_size:.8f>|<volume_min:.8f>|<volume_max:.8f>|<volume_step:.8f>|<digits>|<currency>|<volume_limit:.8f>|<commission:.8f>|<swap:.8f>|<deviation:.8f>`;
  `anchor|<id>|<coverage_id>|<ledger_digest>|<from>|<until>|<sync 1/0>|<complete 1/0>|<flat 1/0>|<opening_balance:.8f>`;
  `be|<binding 4 fields>|<id>|<source_id>|<version>|<reserve_present 1/0>|<reserve_value:.8f>`;
  `feed-m5|<count>`, `feed-h1|<count>`, `strategy|<count>`, each bar
  `bar|<id>|<timeframe>|<server_open>|<server_close>|<utc_open_present>|<utc_open>|<utc_close_present>|<utc_close>|<open:.8f>|<high:.8f>|<low:.8f>|<close:.8f>|<volume:.8f>|<spread_present>|<spread:.8f>|<quality_flags comma-joined>`;
  `regions|<count>`, each
  `region|<region_id>|<structure_id>|<utc>|<setup_id>|<evidence_id>|<low:.8f>|<high:.8f>|<entered>`;
  `attempts|<count>`, each `attempt|<id>|<setup_id>|<utc>|<status>`;
  `watermark|<checkpoint last_server>|<checkpoint last_utc>|<last_strategy_close>`;
  `collection|<collection_id>`; `floor|<accepted_service_sequence>`.
  Escaping in both languages, in order: `\` → `\\`, `|` → `\|`,
  newline → `\n`, carriage return → `\r`. Native uses `StringReplace`
  and `StringFormat("%.8f", …)`; Python uses `f"{value:.8f}"`. The clock
  map itself is deliberately excluded (committed separately as old/new
  historical digests in the transition proof); bar envelopes are excluded
  in both languages (Python bar dicts carry no envelope).
  - `mt5/Include/AZ03/OperatingClock.mqh` — new
    `AZOperatingPreservedEscape`, `AZOperatingPreservedBinding`,
    `AZOperatingPreservedBar`, `AZOperatingPreservedStateText` (native
    feed bars = `original.feed.m5` / `original.feed.h1`, strategy bars =
    `original.strategy.history`, collection = configuration id,
    last_strategy_close = `original.controller.last_strategy_close`);
    `AZClockRecoveryStageWithCheckpoint` now digests that text instead
    of the counts-only string.
  - `src/az03_native/service_contracts.py` — new `preserved_state_text` /
    `preserved_state_digest`, used by `recovery_stage` for
    `transition_proof["preserved_state_digest"]`. Two fields the first
    draft omitted were caught against the native structs and added:
    economics symbol and BE policy binding. Python mapping notes:
    collection = `original["collection_id"]` if present else
    configuration id; last_strategy_close = `original.get(
    "last_strategy_close", original.get("watermark"))` (fallback for old
    fixtures); legacy fixtures (string regions/attempts, string economics,
    missing anchor/BE) normalise to id-only / empty / zero defaults so old
    tests keep running; bar dicts may carry `utc_open`/`utc_close` as
    strings or `{present, value}` and `spread` as a number or
    `{present, value}`; economics dicts may carry a `spec` dict or flat
    tick fields; BE reserve may be `{present, value}` or a number.
  - No native/Python test pinned the old counts-only digest value
    (existing recovery tests assert lineage counts/floor only), so no
    old test needed a digest update.
- Cross-mirror honesty: Python tests assert digest = SHA-256 of the
  documented text and sensitivity (region-content, bar-content and
  collection changes all change the digest at the same counts); native
  cases assert the same sensitivity and that the native builder output
  equals `AZOperatingTextDigest` of the same canonical text for the same
  fixture. **True cross-language byte equality is only proven when both
  the Linux Python test and the Windows native test pass** — it is not
  claimed from Linux alone. For a cross-mirror comparison, the Windows
  fixture must use collection id == configuration id (the Python
  `collection_id` override otherwise differs by design, documented in
  code).
- RED→GREEN: Python tests `test_fix_preserved_digest_covers_contents_not_counts`
  and `test_fix_preserved_canonical_text_field_order` failed before,
  pass after; native cases `operating_fix_preserved_*` (4 asserts)
  written, UNCOMPILED on Linux.

## F-C4 — Python coverage gate weaker than claimed (FIXED)

- What was wrong: `certify_operating_coverage`
  (`service_contracts.py`, old `:2229–2263`) checked each *provided*
  `row_proof_records` entry was within the head, but never required
  `len(row_proof_records) == len(rows)`; a 3-row coverage with 1 in-head
  reference certified despite the "covering every row" claim. Native
  `AZClockCoverageAppend` already enforced one record + one chain digest
  per row, but Observe/broker Python evaluators call only this gate, so
  the Python path was load-bearing.
- What changed (`src/az03_native/service_contracts.py`,
  `certify_operating_coverage`): `row_proof_records` must now be present
  with `len == len(rows)`; `proof_chain_digests`, when the coverage
  carries them, must be present with `len == len(rows)` and each
  non-empty (64-char values must be lowercase hex). Existing genuine
  1-row/1-reference fixtures in `test_az03_native_observe.py`,
  `test_az03_native_broker_sessions.py` and
  `test_az03_native_broker_driver.py` already satisfy this (the observe
  fixtures carry `["a"*64]` chain digests; coverages without chain
  digests are not newly constrained), and all existing callers still pass
  for genuinely full coverage: `evaluate_operating_coverage` in
  `observe.py:632`, `operating_service_accepted` in `broker_driver.py:186`,
  `session_operating_coverage_accepted` in `broker_sessions.py:372` —
  proven by the full six-file run above (no caller failure). The native
  append enforcement and this gate now agree on the length rule.
- RED→GREEN: Python test
  `test_fix_operating_coverage_three_rows_one_reference_refuses` (in
  `test_az03_native_observe.py`: 3 rows / 1 reference must refuse)
  failed before, passes after; the full six-file run shows no caller
  regression.

## Ruff (FIXED, clean on the exact 12-file scope)

- Fix by code change throughout, no check disabled. Moved mid-file
  imports to the top (`secrets`/`time`/`uuid` in `service_contracts.py`,
  `hashlib`/`struct` in `state_codec.py` — all still used, no F401
  introduced); rewrapped long lines (including two the fix round itself
  added); added `strict=False` to the coalesce adjacent-pair `zip` in
  `replay_proof_head` — semantics-preserving, because adjacent-pair
  zipping intentionally has lengths differing by 1 and `strict=True`
  would break it; removed unused imports (including unused `pytest` in
  `test_az03_native_control_pack.py:307` and unused imports in
  `test_az03_native_service_contracts.py:854` area) via `ruff --fix`
  for I001/F401, then re-ran the tests. Two first-draft fix-test bugs
  (F821 undefined name from a leftover `if False else` fragment, F841
  unused `pre` dict) were fixed by hand, not by the auto-fixer.
- Final: `ruff check` on exactly the 12 files listed in § Evidence
  summary → **All checks passed!** One documented non-exception: none.
  `ruff --fix` touched import blocks only within those 12 files; the
  full six-file run after it still passes (205/1/21, same environmental
  failures).

## Owed operating Step wiring (FIXED in code; production tick plumbing residual)

- What was wrong (reviewer-verified): `CAZServiceLoop.Step`'s clock
  action (`Services/Loop.mqh`, old `:600–660`) did only historical pair
  validation; it never called `AZClockLeaseAcquire`, never flushed proof
  batches/head, never called `AZServiceOperatingFrame`; `BuildSnapshot`
  set only v1 fields, so `PublishIfChanged`'s v2 branch was dead code in
  the loop; no service policy provisioning, no operating 300 s / 60 s
  cadence. Checkpoint rebuild paths used v1 `AZServiceDigest`, not
  `AZServiceDigestAny`, so a future v2 snapshot would fail checkpoint
  recovery.
- What changed (`mt5/Include/AZ03/Services/Loop.mqh`):
  - Policy provisioning: new committed file `clock-policy.bin` in the
    bound home, format `az03-clock-policy-v1`, payload =
    `AZClockLeasePolicy` codec bytes. `ReloadOperatingPolicy` validates
    policy limits, `confirmed=true`, binding matches loop binding,
    `historical_digest == m_map_digest` when a map is loaded, and
    `config_id`/`config_version == m_config` when config is loaded.
    It runs in Step's config block (file I/O only, so the
    one-request-per-Step rule is unaffected): missing file leaves
    operating unprovisioned; invalid file keeps the last-good policy and
    retries in 60 s, like config/credential reloads. Policy removal does
    not unprovision a loaded policy until restart (last-good semantics,
    documented in code); the lease still expires 600 s after observation.
  - Quote injection: new `SetBoundQuote(const AZQuote &quote)`; the
    service program must call it before each Step. The clock action
    records the first sample Step's quote/uptime and each Step's raw
    HTTP reply for the proof flush.
  - Collecting pair: when the operating policy is provisioned, the clock
    action runs an operating collecting pair (Cloudflare then Google,
    one HTTP request per Step, frozen fairness rule unchanged); when no
    operating policy is provisioned, the historical clock action is
    byte-for-byte unchanged (same validation, same evidence, same
    cadence). On pair completion, historical validation still runs and
    its evidence is kept whatever the operating outcome; additionally,
    `TryOperatingAcquire` runs: challenge read via
    `AZReadClockChallenge(m_home, …)`, pair uptime =
    `GetTickCount64()` at acquisition, observed UTC = minimum reference
    UTC, lease sequence increments, previous digest = prior lease digest
    (or `""` first time).
  - Proof flush before publication, in design order: 6 records
    (quote-before, http-CF, http-Google, lease, quote-after, step) with
    predicted sequences, encoded in one batch (1–256 records) via
    `AZOperatingEncodeProofBatch`, written to
    `clock-proof/<first>-<last>-<last_digest>.bin`; raw HTTP bodies to
    `clock-proof/artifacts/<sha256>`; head encoded/committed via
    `AZOperatingEncodeProofHead` to `clock-proof-head.bin`; only then
    does Step's end-of-Step `PublishIfChanged` publish the v2 frame via
    `AZServiceOperatingFrame` + the existing v2 branch. Coverage row:
    from before-quote server to after-quote server at the policy offset,
    provenance `operating`, appended via `AZClockCoverageAppend`
    (previous coverage + new row, sequence = row count,
    `row_proof_records=[step seq]`,
    `proof_chain_digests=[step record digest]`); on append or flush
    failure, fail closed — old coverage/head kept, retry in 60 s, no new
    lease published. Memory is committed only after the head file is
    written; a batch written without its head is an orphan no reader
    follows (content-addressed, head is the commit point).
  - Cadence: renew every 300 s (`policy.renew_seconds`) on success;
    failure retry after 60 s. Retry **cannot** extend the original
    expiry: leases are immutable structs, expiry is always
    `observed_utc + 600`, and on failure the old lease/coverage/head and
    original expiry are kept (proven by the failed-renewal native case).
  - `BuildSnapshot` attaches operating fields only when a valid
    operating lease is held and `now_server` is inside its half-open
    server window `[observed_server, expires_server)`; otherwise it
    falls back to the v1 historical publication, preserving the
    historical path, the full-flat `clock_extension` behaviour and the
    Task 2 delivery-mode behaviour (`AZ_DELIVERY_DISABLED` default,
    `Outbox.Next` skipped when disabled — delivery logic untouched).
  - Checkpoint rebuild fixes: rebuild-path digest calls changed from
    `AZServiceDigest` to `AZServiceDigestAny` (3 sites), and the
    `have_bin` adoption path changed from `inputs.Load` (v1 only) to
    `inputs.LoadOperating` (falls back to v1 on wrapper-format mismatch).
  - Operating state is process-local: on service restart the instance
    changes, so the old lease cannot be reused; operating
    lease/coverage/head are NOT persisted in `service-state.json`
    (whose `LoadCheckpoint` `Only()` check enforces an exact 23-field
    body, so adding operating fields there would break old checkpoints).
    The first Step after restart republishes v1 until a fresh pair
    completes; the old v2 publication is superseded, never reused.
- Residuals, stated precisely (owners: re-reviewer / Windows lane):
  1. **Production MT5 tick plumbing**: `Loop.Step` receives only server
     time and the service program has no quote plumbing today, so the
     wired Step uses the two Step-level quotes as the pair's bracketing
     quotes for both HTTP proofs. That satisfies
     `AZClockLeaseAcquire`'s pair-level bracket check but does not prove
     per-request bracketing to the same standard as the design's "fresh
     tick before and after each request". Needs a production MT5
     tick-plumbing design decision; must not be claimed as fully proven.
  2. **Service-side build/reference binding**: the Loop has no
     build/reference constants to compare `policy.build_hash` /
     `reference_hash` against (the service program passes no
     build/reference to `CAZServiceLoop.Configure`); 64-hex format is
     checked by policy validation, but service-side build binding remains
     an operator-provisioning responsibility. The EA side still checks
     policy build/reference in its Controller policy branch.
  3. **Corrupt/missing v2 `service.bin` after restart still fails
     closed**: the normal restart path is adoption of the existing v2
     `service.bin` via `LoadOperating`; a corrupt/missing v2 bin cannot
     be rebuilt from the checkpoint (which holds no operating fields)
     and fails with `service_state_recovery` rather than resetting —
     by design, never silently.
  4. A policy-generation change mid-run (new policy file with a
     different generation) fails coverage append (generation mismatch)
     and retries with the old lease kept; a policy change requires
     recovery, not silent Loop adoption.
- Native cases (`mt5/Tests/AZ03/ServiceRuntimeCases.mqh`,
  `AZOperatingLoopCases`, 15 asserts, delivery disabled throughout):
  lease acquired and frame published (batch + head files exist, coverage
  1 row, head sequence 6, lease id
  `az03-clock-lease-<utc0>-policy-1`); first sample publishes no v2
  frame and no head file; calendar Step keeps the operating frame;
  no early renewal (idle at +3 s); failed renewal keeps the original
  expiry (lease `expires_server`, 1 coverage row, head sequence 6
  unchanged); retry at +60 s renews (2 rows, lease sequence 2,
  `expires_server` = new observed + 600, head sequence 12); and a
  separate loop with policy provisioned but no bound quote keeps the
  historical path intact (`clock_status` ready) and publishes no v2
  frame. UNCOMPILED on Linux — Windows gate pending.

## Important items (each fixed or dispositioned, none silently dropped)

- **F-C5, dead consumed-region loop** (`OperatingClock.mqh`, old
  `:935–944`): FIXED. The loop contained only a comment and an immediate
  `break`; the real check ran over checkpoint coverage rows only.
  Replaced with a real check: each consumed region's `entered` UTC must
  lie inside the new effective view's UTC spans (any view row with
  `utc_from <= entered < utc_until`, or `entered` equal to the last view
  row's `utc_until`); otherwise refuse
  `operating_recovery_consumed_region`. Rationale: old history and
  checkpoint-coverage rows are both in the view (new history is a prefix
  extension, old lineage is frozen into `before`), so a genuine consumed
  region is covered. Python mirror: for each `consumed_regions` entry
  that is a dict with an `entered` (integer `utc` is not used — only
  `entered` is checked, matching the native struct) field, the same view
  check applies; string-only regions carry no time and are skipped,
  documented as a fixture limitation. Native cases
  `operating_fix_consumed_region_inside_view_passes` /
  `operating_fix_consumed_region_outside_view_refused`; Python test
  `test_fix_consumed_region_entered_outside_view_refuses`. RED→GREEN for
  Python (failed before, passes after); native UNCOMPILED.
- **F-C6(a), replay does not reparse HTTP body Date/cache headers**:
  FIXED in both languages. Native: new replay helpers in
  `OperatingClock.mqh` (`AZOperatingReplayHeaderValue`,
  `AZOperatingReplayCached`, `AZOperatingReplayHttpDate` — same rules as
  `AZParseHttpDate`, mirrored locally because `ClockEvidence.mqh`
  includes `OperatingClock.mqh` and cannot be included back; days use
  the proleptic Gregorian days-from-civil algorithm, no server-timezone
  interpretation). Replay now reparses each `http` proof's Date and
  cache headers (missing/malformed Date or cached response refuses),
  verifies the artifact body SHA-256 explicitly against
  `response_body_sha256` (not only via the store's internal check), and
  at each `lease` proof requires the two referenced HTTP records'
  parsed Dates to differ by at most 2000 ms. Python: `_parse_http_date`
  / `_http_header_cached` / `_http_header_value` in
  `service_contracts.py` with the same rules (leap second 60 handled
  explicitly, since Python `datetime` rejects it while native allows it).
  Parsed Date is deliberately NOT tied to lease `observed_utc` in replay:
  existing fixtures (native CF 2023-12-01 00:00:00 GMT / Google
  00:00:01 GMT; Python both refs often the same record) would break,
  and the design's pair-tolerance statement is between the two sources.
  Native cases `operating_fix_replay_http_date_parses` /
  `operating_fix_replay_http_cache_detected`; Python test
  `test_fix_replay_reparses_http_date_and_cache_headers`.
- **F-C6(b), replay does not check step lease-window expiry**: FIXED in
  both languages. For each `step` proof, using its referenced lease, the
  step row's UTC span must lie inside the lease half-open window
  (`row.utc_from >= lease.observed_utc`,
  `row.utc_until <= lease.expires_utc`,
  `row.utc_from < lease.expires_utc`); a step ending at or after expiry
  refuses. Server-window checking is NOT used: `observed_server` is the
  maximum sample server while `observed_utc` is the minimum reference
  UTC (1 s skew in fixtures: native step from-quote server 1700000000 <
  lease `observed_server` 1700000001, but its derived UTC equals
  `observed_utc`). Native case
  `operating_fix_replay_step_at_expiry_refused` (a step whose quotes
  agree with each other, so the window check is the operative refusal);
  Python test `test_fix_replay_step_must_stay_inside_lease_window`.
  One existing Python test was updated for the new rule (not weakened):
  the three-renewal replay test now gives each renewal its own lease
  window, since a shared renewal-0 lease cannot cover renewal 2's step
  (which starts exactly at renewal 0's expiry).
- **F-C6(c), replay never validates `coalesce.prior_coverage_digest`**:
  FIXED in both languages. Defined as the coverage digest of the
  pre-coalesce coverage exactly as replay has built it at that point
  (binding = head binding, `historical_digest` = lease historical
  digest, `previous_digest = ""`, `policy_generation` = lease
  generation, `sequence` = number of pre-coalesce rows, rows/refs/digests
  = pre-coalesce rows/refs/digests). Empty prior is only valid if the
  pre-coalesce coverage digest itself equals that computed value (in
  practice, a non-empty pre-coverage never has an empty digest). The
  existing native coalesce fixture (`prior_coverage_digest=""` in
  `ClockMaintenanceCases.mqh`) was updated to compute this digest from
  its three step rows (proofs 6, 8, 10) before building the coalesce
  record; the Python bad-coalesce test keeps failing (now also on
  prior), and a new valid-coalesce Python test uses the computed prior.
  Native cases `operating_fix_replay_coalesce_wrong_prior_refused` /
  `operating_fix_replay_coalesce_correct_prior`; Python test
  `test_fix_replay_coalesce_prior_digest_validated`.
- **F-C7, Python/native first-recovery lineage divergence**: FIXED
  (Python aligned to native, which was already correct). Python
  `recovery_stage` always prepended an old lineage when `lineages` was
  empty, even for a first recovery from an empty checkpoint; native
  deliberately appends no degenerate lineage-0 in that case. Python
  `else` branch now prepends `old_lineage` only if
  `old_policy.generation >= 1` OR checkpoint coverage has rows OR proof
  head `last_sequence > 0` — the exact native `append_old` condition.
  Python test `test_fix_first_recovery_lineage_count_matches_native`
  (empty gen-0 checkpoint → exactly 1 lineage, the new one, id
  `lineage-1`; gen-1 checkpoint with coverage/proof → 2 lineages);
  native case `operating_fix_first_recovery_single_lineage` (gen-0
  checkpoint, new policy gen 1, exactly 1 lineage).
- **F-B1, unseeded `MathRand` unpredictability**: FIXED in both call
  sites (`OperatingClock.mqh` runtime `Init`, `Loop.mqh` `Configure`):
  explicit `MathSrand` before generating instance/nonce material —
  runtime seeds from `now ^ GetMicrosecondCount() ^
  (owner_generation*1103515245)`; Loop seeds from
  `m_service_started_uptime ^ GetMicrosecondCount()`. `MathRand` is used
  nowhere else in the tree, so global RNG state impact is contained.
  Residual, stated explicitly: MT5 provides no cryptographic RNG;
  seeding from microsecond uptime + owner generation makes
  instance/nonce fresh per process and never reused from disk, but does
  not make them cryptographically unpredictable. The binding guarantee
  remains the challenge-equality checks, not unpredictability alone.
- **F-A1, minor** (Python `decode_state_with_trailer` verifies
  magic/length/format/version/hex/checksum but does not decode
  checkpoint bytes as a checkpoint struct, unlike native): DISPOSITIONED
  as a documented residual, not fixed. Python has no checkpoint-struct
  decoder (checkpoint bytes are native BinaryIO), and no production
  caller relies on the Python decode for authority (reviewer-confirmed).
  Inventing a partial struct check would be worse than the honest gap.
- **F-T1, minor** (StateCases trailer "unknown" assert; Python
  `test_az03_native_state.py:120–134`): FIXED. Both "unknown trailer"
  tests actually exercised corruption (mutated last byte →
  marker/checksum mismatch), not the unknown-format/version branch.
  Python: new test `test_fix_trailer_unknown_format_and_version_refuse_as_unknown`
  builds a well-formed trailer body with format
  `az03-state-operating-trailer-v2` (version 1) and with the correct
  format but version 2, asserting refusal with `unknown`. Native: two
  new cases in `AZOperatingTrailerCases` —
  `operating_trailer_unknown_format_refused` (encoded trailer with the
  format's trailing `1` replaced by `2`, same length, so
  offsets/checksum-of-checkpoint-bytes are unaffected) and
  `operating_trailer_unknown_version_refused` (body rebuilt with version
  2 and the original hex/digest/marker). Note: the native decode returns
  code `operating_trailer_partial` for the format/version branch (the
  branch, not the code, is what the cases exercise); the Python side
  returns `unknown`. State suite 84 → 86.
- **F-H1, hygiene** (`src/az03_native/__pycache__/`,
  `tests/__pycache__/`): NOT a source change. Build artifacts from test
  runs exist in the tree; they must be excluded from any push (confirm
  `.gitignore` coverage at push time). The pushing agent must still run
  its own `git diff` against `eac8318` before pushing, since this tree
  has no `.git` metadata.

## Files changed

Source:
- `src/az03_native/service_contracts.py` — preserved-state builder +
  `recovery_stage` use, lineage condition, consumed-region view check,
  replay HTTP reparse/pair-tolerance/step-window/coalesce-prior,
  `certify_operating_coverage` length/chain rules, Ruff fixes (imports
  to top, long lines, `strict=False` coalesce zip).
- `src/az03_native/state_codec.py` — Ruff fix only (mid-file imports
  moved to top).
- `mt5/Include/AZ03/OperatingClock.mqh` — F-C1 explicit refusal +
  comment correction, F-C3 preserved builder + use, F-C5 region check,
  F-C6 replay helpers + three checks, F-B1 runtime seeding.
- `mt5/Include/AZ03/Controller.mqh` — F-C2 explicit anchor check +
  sequence documentation (CRLF preserved).
- `mt5/Include/AZ03/Services/Loop.mqh` — operating Step wiring
  (policy provisioning, `SetBoundQuote`, collecting pair, proof flush,
  v2 `BuildSnapshot`, 300 s / 60 s cadence, `DigestAny`/`LoadOperating`
  checkpoint fixes, F-B1 Loop seeding, header documentation).

Tests (new cases only, plus the two documented existing-test updates):
- `tests/test_az03_native_service_contracts.py` — 8 new fix tests;
  three-renewal replay test updated to per-renewal lease windows (see
  F-C6(b)); Ruff import fixes.
- `tests/test_az03_native_state.py` — 1 new fix test; Ruff import fixes.
- `tests/test_az03_native_observe.py` — 1 new fix test (F-C4 negative).
- `tests/test_az03_native_broker_sessions.py`,
  `tests/test_az03_native_broker_driver.py`,
  `tests/test_az03_native_control_pack.py` — Ruff import fixes only.
- `mt5/Tests/AZ03/ClockMaintenanceCases.mqh` — existing coalesce
  fixture prior digest computed (F-C6(c)); new `AZOperatingFixCases`
  (14 asserts) + `AZOperatingFixBuildReplay` helper, called from
  `AZControllerClockExtensionCases`.
- `mt5/Tests/AZ03/ControllerCases.mqh` — new
  `CAZControllerOperatingService` fake + `AZControllerClockRecoveryCases`
  (9 asserts), called from `AZControllerCases` (CRLF preserved).
- `mt5/Tests/AZ03/StateCases.mqh` — 2 new trailer cases (F-T1).
- `mt5/Tests/AZ03/ServiceRuntimeCases.mqh` — new
  `AZOperatingLoopCases` (15 asserts) + provision/quote/policy helpers,
  called from `AZServiceRuntimeCases`.
- `mt5/Tests/AZ03/suites.json` — controller 266 → 289, state 84 → 86,
  services 333 → 348 (actual assertion counts added, nothing else).

Deliverable:
- This report:
  `docs/handoffs/2026-10-28-az03-native/continuation/round13-task2-clock-fix-report.md`.

NOT touched: `round13-task2-clock-review.md`,
`round13-task2-clock-report.md`, Task 1 files, Task D delivery code paths
(`AZDeliveryMode`, default `AZ_DELIVERY_DISABLED`, disabled path still
skips `Outbox.Next`/Telegram — delivery logic untouched in Loop).

## Per-item status

- F-C1: FIXED (native; no Python mirror exists).
- F-C2: FIXED in code with explicit anchor check + 9 native cases;
  PARTIAL only in the sense that the re-reviewer must confirm the
  stale-quote reading of "Confirm-expired" (see F-C2 residual).
- F-C3: FIXED in both languages; cross-language byte equality is
  Windows-pending, not claimed from Linux alone.
- F-C4: FIXED (Python gate; native append already agreed).
- Ruff: FIXED — 12-file scope clean, no disabled checks.
- Operating Step wiring: FIXED in code with 15 native cases; PARTIAL
  only for the two stated residuals (production tick plumbing,
  service-side build/reference binding) plus the fail-closed
  corrupt/missing-v2-bin limitation.
- Important items: F-C5 FIXED, F-C6(a)(b)(c) FIXED, F-C7 FIXED,
  F-B1 FIXED (with unpredictability residual stated), F-A1 documented
  residual, F-T1 FIXED, F-H1 hygiene note for the pushing agent.

## Windows-pending list (owed, never passed)

1. `scripts/test_az03_mql5.ps1` — fresh unique run root each time,
   genuine 0 errors / 0 warnings, exact counts: controller 289, state
   86, services 348 (plus all other suites unchanged). This is the gate
   for every native case in this round, including the F-C2 Controller
   cases (which depend on real `GetTickCount64` timing: 1001 ms
   Timer-throttle wait vs 3000 ms runtime freshness bound) and the
   Loop operating cases.
2. `scripts/export_az03_native_reference.py verify` against the actual
   checkout (proof revalidation on the new closure).
3. Timer-frame integration via real `service.bin` (v2) +
   `clock-process.bin` through `Controller.Timer` with challenge
   handling (the F-C2 cases cover the fake-service path; the real-file
   path is still owed).
4. Full Windows lane on the new Python closure (ROUND7 full-Python
   result does not carry over to the changed Python closure), Windows
   fence demo, real Observe-first driver run, trust ceremony + activation
   reader, user MT5 `committed_native`.
5. Dated-evidence coverage remains BLOCKED (The5ers FAQ only GMT+2
   winter / GMT+3 summer, no dated transition; no DST rule guessed;
   ROUND11 proposal immutable/unconfirmed and expired at
   2026-10-30T06:55:08Z; no quote+1s claim).

## Standing constraints reaffirmed

Production stays in Observe. Live disabled. Migration Observe-only: no
cutover, no deletion of halt/ledger, no closing of orders, no MT5 commit
of migration, no installing/attaching production EA, no AlgoTrading. No
real Telegram send without separate permission (Telegram stays disabled).
No fake/synthetic Observe evidence, no fabricated receipt/key/reviewer
identity, no self-approved trust, no changing proof/hash/nonce to
legitimise a new source, no native approval inferred from Python/static
tests, no optimisation, no financial rerun, no Pine/frozen-data edits,
no private binding/credential/ledger/binaries in Git or reports. Task 15
still NOT complete in full; release certification still pending.
