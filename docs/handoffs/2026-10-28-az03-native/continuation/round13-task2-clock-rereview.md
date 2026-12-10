# AZ03 Task 2 — Operating clock fix round — INDEPENDENT RE-REVIEW

- Repo: `nad1011/indicators`, branch `feature/az03-native-mql5`, base
  `eac8318d39cae8e48db615b713a469f94d6caa31`, local tree
  `~/workspace/az03/eac8318/` (no `.git` metadata).
- Reports reviewed: `round13-task2-clock-report.md` (implementer),
  `round13-task2-clock-review.md` (first review: Task A/B PASS WITH
  LIMITATIONS, Task C FAIL on F-C1–F-C4, Task E PASS WITH LIMITATIONS,
  plus the verified-real owed operating Step gap), and
  `round13-task2-clock-fix-report.md` (fix implementer — its claims are
  what this re-review verifies from code, not what it trusts).
- Design (API section authoritative):
  `docs/superpowers/specs/2026-10-30-az03-operating-clock-design.md`;
  subplan `docs/superpowers/plans/2026-10-30-az03-operating-clock-implementation.md`
  Tasks A, B, C, E; coordinating plan
  `docs/superpowers/plans/2026-10-30-az03-cross-device-completion.md`
  Task 2 Done criterion: "Operational clock proven on native runner with
  usable approved input coverage, not merely design PASS."
- Approvals relied upon (user, chat, 2026-10-30): clock option 2 / subplan
  approved for execution including same-offset refresh WITH exposure and
  strict gap recovery; risk budget USD 100000 × 1% = USD 1000 per order
  (not 1% of equity; fees/swap/slippage separate). Fixed parameters
  otherwise unchanged. A chat permission creates no Windows runner, MT5
  terminal, private state, reviewer identity, or key.
- This reviewer made **no** source, test, or suite edit, spawned no
  agent, pushed nothing, and used no `gpt-6-astra` model. The only file
  written is this report.
- Status, stated plainly: **native Windows evidence is still pending;
  production stays in Observe; Live disabled; migration Observe-only.**

## Verdicts

| Item | Verdict | One-line basis |
|---|---|---|
| F-C1 — 5-argument recovery wrapper | **FIXED** | Unconditional refusal in code and test; no delegation, no bypass path found; "no Python mirror" statement verified true. |
| F-C2 — Controller `clock_recovery` Confirm cases + anchor check | **FIXED, with named residual R1** | Explicit anchor check + 9 native cases exist and exercise the claimed branches; the stale-quote reading of "Confirm-expired" is confirmed (see §F-C2). |
| F-C3 — preserved-state digest contents | **FIXED, Windows-pending byte equality** | Field lists match in both languages, one canonical text, SHA-256 of UTF-8; the fix report's caveat (true cross-language byte equality only proven on Windows) is correctly stated, not over-claimed. |
| F-C4 — Python coverage gate length rule | **FIXED per first-review spec, with residual R2** | `len(row_proof_records) == len(rows)` enforced, negative test refuses, callers pass; chain-digest check is length/format only, not value-matching (see §F-C4). |
| Ruff — exact 12-file Task 2 scope | **FIXED** | Re-run by this reviewer: `All checks passed!`, no check disabled, `strict=False` semantics-preserving. The 29-vs-14 pre-fix discrepancy is unresolvable from the current tree and is not a hidden error (see §Ruff). |
| Operating Step wiring | **FIXED at Loop level; PARTIAL at system level (R4)** | Policy provisioning → collecting pair → `AZClockLeaseAcquire` → proof flush → v2 frame, 300 s / 60 s cadence, retry cannot extend expiry — all verified in `Loop.mqh`. But the production service program never calls `SetBoundQuote`, so no production run can acquire yet. |
| F-C5 — consumed-region check | **FIXED** | Real view check in native and Python; Python string-only-region skip is a documented fixture limitation. |
| F-C6(a) — replay HTTP reparse + pair tolerance | **FIXED** | Both languages reparse Date/cache, refuse cached/malformed, enforce ≤2000 ms pair tolerance, verify artifact SHA-256 explicitly. |
| F-C6(b) — replay step lease-window | **FIXED** | Both languages enforce the step UTC span inside the lease half-open window; three-renewal test update is a strengthening, not a weakening. |
| F-C6(c) — replay coalesce prior digest | **FIXED** | Prior defined identically in both languages (pre-coalesce coverage digest); native fixture now computes it; wrong-prior refuses, correct-prior replays. |
| F-C7 — first-recovery lineage count | **FIXED** | Python aligned to the native `append_old` condition exactly; 1-lineage (gen-0) and 2-lineage (gen-1 with content) tests in both languages. |
| F-B1 — `MathRand` seeding | **FIXED, residual ACCEPTABLE** | Explicit `MathSrand` at both call sites; `MathRand` nowhere else in `mt5/`. The remaining non-cryptographic unpredictability is acceptable for this challenge's actual role (see §F-B1). |
| F-A1 — Python trailer decode weaker than native | **DOCUMENTED RESIDUAL, confirmed** | No Python checkpoint-struct decoder exists; verified stronger than the fix report states: no production caller uses the Python decode at all (only tests import it). |
| F-T1 — true unknown format/version cases | **FIXED** | Both languages now feed well-formed trailers with a changed format / version; native returns `operating_trailer_partial` for that branch, Python returns `unknown` — the branch, not the code string, is what is exercised, as the fix report honestly notes. |
| F-H1 — hygiene | **NOTE, not a source fix** | `__pycache__` present in the tree (see §F-H1); `.gitignore` covers `__pycache__/` and `*.py[cod]`; the pusher must still run its own `git diff` vs `eac8318`. |
| **Fix round in code** | **CLOSED** | Every first-review blocker and Important item is fixed in code or dispositioned with a named residual below. No item requires a further Linux fix round before Task 3 code work starts. |
| **Task 2 overall** | **NOT DONE** | The coordinating-plan Done criterion is unmet: no native-runner proof, no production tick plumbing, no usable approved input coverage (dated coverage still blocked), no real Observe. These are Windows/operator-lane blockers, not Linux code-fix blockers — but they are blockers, and Task 2 must not be reported as done. |
| **Task 3** | **MAY START (code work only)** | Starting Task 3 does not close Task 2. Task 3 work must keep Task 2's Windows/operator items open, must not reuse superseded evidence, and any Task 3 change to shared files re-opens the affected Task 2 evidence. |

## F-C1 — verified

- `mt5/Include/AZ03/OperatingClock.mqh:1234` — the 5-argument
  `AZClockRecoveryStage` body is a single unconditional
  `AZFail(error,"clock_recovery_checkpoint_required",…)` at line 1246.
  It assigns nothing to `candidate`, delegates to nothing, and the
  misleading comment is corrected at lines 1126–1133 (checkpoint lives
  in the state trailer, not in `AZState`; delegation would fail closed
  only indirectly, via the generation gate, and only for generation-1
  proposals).
- Test: `mt5/Tests/AZ03/ClockMaintenanceCases.mqh:479` —
  `operating_fix_recovery_stage_five_arg_refuses`: a generation-1
  proposal still refuses with exactly that code and the candidate's
  configuration id stays empty.
- Bypass search: the only non-`WithCheckpoint` `AZClockRecoveryStage(`
  call sites in `mt5/Include/` and `mt5/Tests/` are the definition
  itself and this one test. No caller can route around the refusal.
- Python mirror statement verified: `src/az03_native/service_contracts.py:2344`
  `recovery_stage(original, proposal, store, …)` takes the checkpoint
  inside `original["checkpoint"]` — it is the `WithCheckpoint` form, so
  there is no 5-argument Python form to mirror and none was invented.

## F-C2 — verified, residual question judged

- Anchor check: `mt5/Include/AZ03/Controller.mqh:486–535` — the
  `clock_recovery` branch documents the exact sequence (Panel
  Stage/Confirm 60 s window → Apply guards → `StageWithCheckpoint`
  from the trailer checkpoint → explicit anchor check → `Now` →
  expiry recheck → journal commit plus trailer adoption) and, at line
  530, refuses with `operating_runtime_unanchored` unless the runtime
  is anchored and its service instance, challenge consumer/nonce and
  pair uptime equal the staged lease's. This restates `Now`'s own
  lease-match rules (`OperatingClock.mqh:375–385`), so it changes no
  accepted outcome — a lease passing it still faces `Now` — but Confirm
  no longer silently relies on Timer's anchor side effect.
- Cases: `mt5/Tests/AZ03/ControllerCases.mqh:728` —
  `AZControllerClockRecoveryCases`, 9 straight-line asserts (no
  `for(`/`while(` in the function; parens balanced; called exactly once
  from `AZControllerCases`), plus the new fake
  `CAZControllerOperatingService` (lines 24–32) overriding
  `LoadOperating` where the existing fake overrides `Load` only.
  The 9 asserts are: init, configuration, policy authorised (gen 1),
  challenge read, marker published, Timer-accepted frame
  (`service_sequence==1`), recovery success (gen-2 policy, extended
  map, no broker sends), Stage-valid/Confirm-stale refusal, and
  pending-order refusal. The future-uptime trick (frame uptimes 1000 ms
  ahead so the 1001 ms Timer-throttle wait lands the frame just fresh)
  and the 1 s candidate-observation offset are documented in the case
  comments and are consistent with the 3000 ms freshness bound and the
  2000 ms quote-agreement bound.
- **Residual question — confirmed.** The fix implementer's reading is
  correct, re-derived from `CAZClockRuntime.Now`
  (`OperatingClock.mqh:373–385`): `Now` checks pair age
  (`now - pair_uptime >= 600000` → `operating_runtime_freshness`)
  *before* it computes `derived = observed_utc*1000 + (now -
  pair_uptime)` and checks the half-open window
  (`derived >= expires_utc*1000` → `operating_lease_expired`). Since
  `derived - observed_utc*1000 == now - pair_uptime`, reaching the
  window check with `derived >= expires` would require
  `now - pair_uptime >= 600000 ms`, which the earlier freshness check
  already refused. A genuine `operating_lease_expired` refusal through
  `Now` is therefore unreachable, and the Controller post-`Now` recheck
  (`Controller.mqh:533`) is defense-in-depth that can never fire after
  a successful `Now`. The implemented case — a Stage-valid proposal
  whose candidate lease observation sits 700 s before the current bound
  quote, refused with `operating_quote_stale`, state digest unchanged —
  is the closest reachable analogue and **does satisfy** the subplan's
  and design's substance ("a Stage-valid proposal expires before
  Confirm and is refused"), because the proposal *is* expired
  (observed + 600 < now) and *is* refused at Confirm with state
  unchanged. What it does not do is exercise the literal
  `operating_lease_expired` code path, and no test can wait 600 s for
  one. **Coordinator action:** record acceptance of the stale-quote
  reading (or amend the design/subplan wording to name it); this needs
  no further code round. See residual R1.

## F-C3 — verified

- Native: `mt5/Include/AZ03/OperatingClock.mqh:1034–1122` —
  `AZOperatingPreservedEscape` (order `\` → `\\`, `|` → `\|`,
  newline → `\n`, carriage return → `\r`),
  `AZOperatingPreservedBinding`, `AZOperatingPreservedBar`, and
  `AZOperatingPreservedStateText`. Field order and contents, line by
  line: `az03-preserved-v1`; `config|` + binding (server|login|symbol|
  magic) + id|version|source_id|build_hash|reference_hash|confirmed
  1/0; `economics|<count>` then per-economics id|symbol|source_id|
  valid_from|valid_until|tick_size|tick_value|point|contract_size|
  volume_min|volume_max|volume_step|digits|currency|volume_limit|
  commission|swap|deviation, all floats `%.8f`; `anchor|` id|
  coverage_id|ledger_digest|from|until|sync|complete|flat|
  opening_balance; `be|` binding (4 fields)|id|source_id|version|
  reserve_present|reserve_value; `feed-m5|`, `feed-h1|`,
  `strategy|` counts with `bar|` id|timeframe|server_open|
  server_close|utc_open_present|utc_open|utc_close_present|utc_close|
  open|high|low|close|volume|spread_present|spread|
  quality_flags (comma-joined); `regions|` with region_id|
  structure_id|utc|setup_id|evidence_id|low|high|entered;
  `attempts|` with id|setup_id|utc|status; `watermark|`
  checkpoint last_server|last_utc|last_strategy_close; `collection|`
  configuration id; `floor|` accepted_service_sequence. Every line
  ends with `\n`. The clock map is deliberately excluded (committed
  separately as old/new historical digests in the transition proof).
  Digest: `AZOperatingTextDigest` = SHA-256 of the UTF-8 bytes
  (`OperatingClock.mqh:30–35`), used at line 1205.
- Python: `src/az03_native/service_contracts.py:2154–2341` —
  `_preserved_escape` (same order), `_preserved_binding`,
  `_preserved_bar`, `_preserved_economics`, `preserved_state_text`,
  `preserved_state_digest` = `hashlib.sha256(text.encode("utf-8"))`.
  The field lists match the native list field-for-field, including the
  two fields the fix round caught late (economics symbol, BE policy
  binding). Python input-shape normalisations (bar dicts with string
  or `{present, value}` utc/spread fields, economics `spec` dict or
  flat fields, BE reserve dict or number, legacy string regions/
  attempts → id-only defaults) change how a *fixture* is read, not the
  canonical text for a given logical state.
- **Caveat judged honestly correct, not over-claimed.** The one
  conditional difference is collection identity: native has no separate
  collection-id field in `AZState` (`Types.mqh:508–525`), so native
  collection is the configuration id, while Python uses
  `original["collection_id"]` when present, else the configuration id.
  True cross-language byte equality therefore holds only for a fixture
  whose Python `collection_id` equals its configuration id — exactly
  the condition the fix report states, and the condition the Windows
  fixture must meet. Python tests assert digest = SHA-256 of the
  documented text and sensitivity (region content, bar content,
  collection all change the digest at equal counts);
  `test_fix_preserved_canonical_text_field_order` pins the line order.
  Native cases assert the same sensitivity plus builder output equals
  `AZOperatingTextDigest` of the same text. Cross-language byte
  equality itself remains Windows-pending, as the fix report says.

## F-C4 — verified, with residual R2

- Gate: `src/az03_native/service_contracts.py:2545` —
  `certify_operating_coverage` now refuses unless `row_proof_records`
  is a list with `len == len(rows)` ("one proof record per row"), and,
  when `proof_chain_digests` is carried as a list, unless it also has
  `len == len(rows)` with each entry non-empty and each 64-char entry
  lowercase hex. Per-reference bounds (integer, ≥1, ≤ head
  `last_sequence`) are retained.
- Negative test: `tests/test_az03_native_observe.py:1298` —
  `test_fix_operating_coverage_three_rows_one_reference_refuses`
  (3 rows / 1 reference → `failed`, via the Observe evaluator; the
  same test also asserts the genuinely full 3-row / 3-reference case
  passes). This test passes in this reviewer's run (§Tests).
- Callers still pass for genuinely full coverage: `observe.py:641`
  (`evaluate_operating_coverage`), `broker_driver.py:202`
  (`operating_service_accepted`), `broker_sessions.py:383`
  (`session_operating_coverage_accepted`) — no caller failure in the
  six-file run, and the pre-existing 1-row/1-reference fixtures in
  observe/broker_sessions/broker_driver already satisfy the length
  rule. Coverages carrying no chain digests are not newly constrained,
  as the fix report states.
- **Residual R2 (not a fix-round blocker, coordinator to accept or
  queue):** the Python gate is still weaker than native
  `AZClockCoverageAppend` (`OperatingClock.mqh:453–458` area, length
  rule at the array check): native requires every chain digest to be
  64-hex and proof records to strictly increase with rows, while the
  Python gate accepts a non-64-char non-empty digest string and does
  not check strict increase. Value-matching of a chain digest against
  a record digest is not possible at this gate's interface at all —
  the evidence dict carries only the head (`last_sequence`,
  `last_digest`), not per-record digests — so "matching chain digests"
  in the fix scope means length-matching, which is what was
  implemented. Native append and proof replay are where value checks
  live. If the coordinator wants Python parity on hex64/strict
  increase, that is a small hardening item, not a reason to reopen the
  whole fix round.

## Ruff — verified

- Command run by this reviewer (ruff 0.17.3, same venv as the fix
  round), exactly the 12 files the fix report names (6 source:
  `service_contracts`, `state_codec`, `control_pack`, `observe`,
  `broker_sessions`, `broker_driver`; 6 test files of the same six
  areas):
  `ruff check <12 files>` → **`All checks passed!`** (exit 0),
  verbatim.
- No check disabled: no `noqa` comment exists in any of the 12 files,
  and the only `per-file-ignores` entry in `pyproject.toml` is for
  unrelated `src/indicators/reporting.py` (E501).
- `strict=False`: `src/az03_native/service_contracts.py:1873` —
  `zip(step_rows, step_rows[1:], strict=False)` in the coalesce
  adjacent-pair check. Semantics-preserving: the second list is by
  construction exactly one shorter (empty when there is one step row,
  in which case the loop is a no-op); `strict=True` would raise on
  every multi-step coalesce, while default `zip` truncates identically.
- **29-vs-14 discrepancy judged:** it cannot be re-derived from the
  current tree, because the pre-fix code no longer exists here (no
  `.git` metadata) and the fix round itself changed the files. The
  first reviewer counted 6 errors on the implementer's 6-file list and
  14 on the broader Task 2 scope (E402 ×3 in `service_contracts.py`,
  E501 ×2, B905 ×1, plus E402 ×2 in `state_codec.py` and I001 ×5 +
  F401 ×1 in test files). The fix agent's 29 plausibly counts a
  different scope, selection, or ruff version, and/or its own
  first-draft test errors (F821, F841 — both fixed by hand, per the
  report) on top of the reviewer's 14. What is verifiable now is that
  the current 12-file scope is clean with nothing disabled, and no
  error was hidden: the fixes are code changes (imports moved to the
  top, long lines rewrapped, unused imports removed), not suppressions.
  The discrepancy is therefore a reporting-accuracy note, not a live
  finding. Any future Ruff claim should name the exact file list,
  ruff version, and command, as this report does.

## Operating Step wiring — verified at Loop level

- Policy provisioning: `mt5/Include/AZ03/Services/Loop.mqh:227`
  `ReloadOperatingPolicy` — committed file `clock-policy.bin`,
  format `az03-clock-policy-v1`, payload = `AZClockLeasePolicy` codec
  bytes; validates policy limits, `confirmed=true`, binding match,
  `historical_digest == m_map_digest` when a map is loaded, and
  config id/version when config is loaded. Provisioning runs in Step's
  config block (line 796, file I/O only, so the one-request-per-Step
  rule is unaffected): missing file leaves operating unprovisioned;
  invalid file keeps the last-good policy and retries in 60 s.
  Policy removal does not unprovision a loaded policy until restart
  (last-good semantics, documented in code); the lease still expires
  600 s after observation.
- Collecting pair: Step's clock action (lines ~830–895) reuses the
  frozen historical pair (Cloudflare then Google, one HTTP request per
  Step, `m_collecting` across Steps). On pair completion, historical
  validation still runs and its evidence is kept whatever the
  operating outcome; additionally, when a policy is provisioned,
  `TryOperatingAcquire` runs.
- `TryOperatingAcquire` (line 282): challenge read via
  `AZReadClockChallenge`, pair uptime = `GetTickCount64()` at
  acquisition, observed UTC = minimum reference UTC, lease sequence
  increments, previous digest = prior lease digest (or `""` first
  time), `AZClockLeaseAcquire` with the pair's bracketing quotes.
  Coverage row: before-quote server → after-quote server at the policy
  offset, provenance `operating`, appended via
  `AZClockCoverageAppend` (`row_proof_records=[step seq]`,
  `proof_chain_digests=[step record digest]`). Proof flush in design
  order, before any memory commit: 6 records (quote-before, http-CF,
  http-Google, lease, quote-after, step) with predicted sequences,
  encoded in one batch via `AZOperatingEncodeProofBatch`, written to
  `clock-proof/<first>-<last>-<last_digest>.bin`; raw HTTP bodies to
  `clock-proof/artifacts/<sha256>`; head encoded/committed via
  `AZOperatingEncodeProofHead` to `clock-proof-head.bin` (lines
  350–368). Only after the head file is written are
  `m_operating_lease/coverage/head` assigned; a batch written without
  its head is an orphan no reader follows (head is the commit point).
  On append or flush failure, fail closed — old coverage/head kept,
  retry in 60 s, no new lease published.
- Publication: Step's end-of-Step `PublishIfChanged` (line 946) calls
  `BuildSnapshot` (line 458), which attaches operating fields via
  `AZServiceOperatingFrame` (line 480) only when a valid operating
  lease is held and `now_server` is inside its half-open server window
  `[observed_server, expires_server)`; otherwise it falls back to the
  v1 historical publication. The previously dead v2 branch is therefore
  now reachable from `Loop.Step`, and proof flush precedes publication
  (flush happens in the clock action; publication happens at Step end).
  Checkpoint rebuild paths use `AZServiceDigestAny` (3 sites) and the
  `have_bin` adoption path uses `inputs.LoadOperating` (falls back to
  v1 on wrapper-format mismatch) — the first review's rebuild gap is
  closed.
- Cadence: renew every 300 s (`policy.renew_seconds`, validated = 300)
  on success; failure retry after 60 s (lines 876–881). Retry cannot
  extend the original expiry: leases are immutable structs, expiry is
  always `observed_utc + 600`, and on failure `TryOperatingAcquire`
  returns before any assignment, keeping the old lease/coverage/head
  and original expiry (proven by the failed-renewal native case).
- Historical path preserved: when no policy is provisioned, the clock
  action is the historical action with the same validation, evidence,
  and 300 s / 60 s cadence; `BuildSnapshot` v1 fallback preserves the
  full-flat `clock_extension` behaviour.
- Task 2 delivery behaviour preserved: `CAZServiceLoop` still defaults
  to `AZ_DELIVERY_DISABLED` (line 615); `Outbox.Next` is called only
  when `m_delivery_mode==AZ_DELIVERY_TELEGRAM` (line 803); credential
  reload likewise gated (line 786). Delivery logic is untouched by the
  operating changes (the only Step addition in that area is the
  file-I/O policy block in the config block).
- Native cases: `mt5/Tests/AZ03/ServiceRuntimeCases.mqh:134` —
  `AZOperatingLoopCases`, 15 straight-line asserts (no loops; called
  exactly once), delivery disabled throughout: first sample publishes
  no v2 frame and no head file; pair publishes a frame (batch + head
  files exist, coverage 1 row, head sequence 6, lease id
  `az03-clock-lease-<utc0>-policy-1`); calendar Step keeps the frame;
  no early renewal (idle at +3 s); failed renewal keeps the original
  expiry (`expires_server`, 1 row, head sequence 6 unchanged); retry
  at +60 s renews (2 rows, lease sequence 2, `expires_server` = new
  observed + 600, head sequence 12); a separate loop with policy
  provisioned but no bound quote keeps the historical path intact
  (`clock_status` ready) and publishes no v2 frame.
- **Residuals judged:**
  - **R4 (system-level partial):** the production service program
    `mt5/Services/AZ03Network.mq5:60,66` calls `g_loop.Step(current,
    …)` with server time only and **never calls `SetBoundQuote`**
    (the only `SetBoundQuote` call sites in the tree are the Loop
    test cases). In production today, `m_bound_quote_set` is false,
    `TryOperatingAcquire` fails closed with `operating_quote`, and no
    operating frame can ever be published. The Loop wiring is done;
    the production plumbing is not. This blocks Task 2 DONE, but it is
    a Windows/operator-lane item (it needs an MT5 tick-plumbing design
    decision and a service-program change), not a reason to send the
    fix round back for another Linux pass. Exact evidence needed: a
    decision on how the service program obtains a fresh bound quote
    per Step (and whether per-request bracketing is required — see
    R5), plus a Windows run showing a real service Step acquiring and
    publishing.
  - **R5 (pair-level vs per-request bracketing):** `Loop.Step` receives
    only server time, so the wired Step uses the two Step-level quotes
    (first-sample Step quote and second-sample Step quote) as the
    pair's bracketing quotes for *both* HTTP proofs. That satisfies
    `AZClockLeaseAcquire`'s pair-level bracket check, but it does not
    prove per-request bracketing to the design's standard ("fresh tick
    before and after each request"): the Google proof's "before" quote
    predates the Cloudflare request. This is a genuine design
    deviation, honestly stated in the code comments
    (`Loop.mqh:199–214, 270–281`). It does **not** block Task 3
    starting, but it **does** block calling the operating clock fully
    design-conformant: the coordinator must either amend the design to
    pair-level bracketing at Step granularity (with the Step interval
    stated) or require per-request tick plumbing. Until that decision
    is recorded, no claim of per-request bracketing may be made.
  - **R6 (service-side build/reference binding):** `CAZServiceLoop.Configure`
    (`Loop.mqh:616`) takes no build/reference constants, so the Loop
    cannot compare `policy.build_hash` / `reference_hash` against
    anything; policy validation checks only 64-hex format, plus
    binding/map/config. This is correctly an operator-provisioning
    responsibility, and it is mitigated EA-side: the EA policy branch
    (`Controller.mqh:475`) checks policy build/reference against the
    EA's build/reference, and `AZServiceClock` checks the lease
    against the EA checkpoint policy, so a wrong-hash service policy
    produces frames the EA will reject rather than silently trust. No
    code change is owed here; the operator procedure must provision
    `clock-policy.bin` with the EA-matching build/reference, and the
    Windows lane must demonstrate an EA rejection of a mismatched
    service policy (or at least a matching-policy acceptance).
  - Additional honest limitations in the fix report, confirmed in code:
    corrupt/missing v2 `service.bin` after restart fails closed with
    `service_state_recovery` rather than rebuilding from the
    checkpoint (which holds no operating fields) — by design, never
    silently; a policy-generation change mid-run fails coverage append
    (generation mismatch) and retries with the old lease kept — a
    policy change requires recovery, not silent Loop adoption;
    `BuildSnapshot` falls back to v1 (not a publication block) if the
    operating frame builder fails — acceptable, because v1 grants no
    operating capability.

## Important items — verified

- **F-C5 FIXED.** Native: `OperatingClock.mqh:1180–1192` — every
  consumed region's `entered` UTC must lie inside the new effective
  view's UTC spans (`utc_from <= entered < utc_until`, or `entered`
  equal to the last view row's `utc_until`); otherwise
  `operating_recovery_consumed_region`. The old dead loop (comment +
  immediate `break`) is gone. Python: `service_contracts.py`
  `recovery_stage` applies the same view check to dict regions with
  an `entered` field; string-only regions carry no time and are
  skipped, documented as a fixture limitation. Native cases
  `operating_fix_consumed_region_inside_view_passes` /
  `operating_fix_consumed_region_outside_view_refused`; Python test
  `test_fix_consumed_region_entered_outside_view_refuses`. Both pass
  (Python verified by run; native uncompiled).
- **F-C6(a) FIXED.** Native replay helpers `OperatingClock.mqh:710–787`
  (`AZOperatingReplayHeaderValue`, `AZOperatingReplayCached`,
  `AZOperatingReplayHttpDate` — line-anchored, case-insensitive lookup;
  RFC 1123 GMT Date with weekday/month/digits/GMT/range checks, second
  up to 60; proleptic Gregorian days-from-civil, no server-timezone
  interpretation). Replay (lines 857–858) reparses each `http` proof's
  Date and cache headers (missing/malformed Date or cached response
  refuses), verifies the artifact body SHA-256 explicitly against
  `response_body_sha256` (not only via the store's internal check),
  and at each `lease` proof requires the two referenced HTTP records'
  parsed Dates to differ by at most 2000 ms (2 s). Python:
  `_parse_http_date` / `_http_header_cached` / `_http_header_value`
  (`service_contracts.py:1659–1675` area) with the same rules (leap
  second 60 handled explicitly, since Python `datetime` rejects it
  while native allows it). Parsed Date is deliberately NOT tied to
  lease `observed_utc` in replay — the design's pair-tolerance
  statement is between the two sources, and existing fixtures carry
  Dates differing from `observed_utc` by construction. Native cases
  `operating_fix_replay_http_date_parses` /
  `operating_fix_replay_http_cache_detected`; Python test
  `test_fix_replay_reparses_http_date_and_cache_headers` (cached Age,
  malformed Date, and 11 s pair disagreement all refuse).
- **F-C6(b) FIXED.** Native: step UTC span must lie inside the
  referenced lease's half-open window (`row.utc_from >=
  lease.observed_utc`, `row.utc_until <= lease.expires_utc`,
  `row.utc_from < lease.expires_utc`); a step ending at or after
  expiry refuses. Server-window checking is correctly NOT used:
  `observed_server` is the maximum sample server while `observed_utc`
  is the minimum reference UTC (1 s skew in fixtures). Python:
  `service_contracts.py:1849–1854`, same rule. Native case
  `operating_fix_replay_step_at_expiry_refused` (quotes agree with
  each other, so the window check is the operative refusal); Python
  test `test_fix_replay_step_must_stay_inside_lease_window`. The
  three-renewal replay test update is a strengthening, not a weakening:
  it now gives each renewal its own lease window, because a shared
  renewal-0 lease cannot cover renewal 2's step (which starts exactly
  at renewal 0's expiry) under the new rule — the test previously
  passed only because the rule did not exist.
- **F-C6(c) FIXED.** Prior defined identically in both languages as
  the coverage digest of the pre-coalesce coverage exactly as replay
  has built it at that point (binding = head binding,
  `historical_digest` = lease historical digest,
  `previous_digest = ""`, `policy_generation` = lease generation,
  `sequence` = number of pre-coalesce rows, rows/refs/digests =
  pre-coalesce rows/refs/digests). Native: `OperatingClock.mqh:943–955`;
  Python: `service_contracts.py:1886–1898`. Empty prior is only valid
  if the pre-coalesce coverage digest itself equals that computed
  value (in practice, a non-empty pre-coverage never has an empty
  digest). The existing native coalesce fixture was updated to compute
  this digest from its three step rows (proofs 6, 8, 10) before
  building the coalesce record (`ClockMaintenanceCases.mqh:303–315`);
  the Python bad-coalesce test keeps failing (now also on prior), and
  a new valid-coalesce Python test uses the computed prior. Native
  cases `operating_fix_replay_coalesce_wrong_prior_refused` /
  `operating_fix_replay_coalesce_correct_prior`; Python test
  `test_fix_replay_coalesce_prior_digest_validated`.
- **F-C7 FIXED.** Python `recovery_stage` now prepends `old_lineage`
  only if `old_policy.generation >= 1` OR checkpoint coverage has rows
  OR proof head `last_sequence > 0` — the exact native `append_old`
  condition (`OperatingClock.mqh:1169`;
  Python `service_contracts.py:2390–2400`). Python test
  `test_fix_first_recovery_lineage_count_matches_native` (empty gen-0
  checkpoint → exactly 1 lineage, id `lineage-1`; gen-1 checkpoint
  with coverage/proof → 2 lineages); native case
  `operating_fix_first_recovery_single_lineage` (gen-0 checkpoint, new
  policy gen 1, exactly 1 lineage).
- **F-B1 FIXED, residual ACCEPTABLE.** Explicit `MathSrand` at both
  call sites: runtime `Init` (`OperatingClock.mqh:327`, seeded from
  `now ^ GetMicrosecondCount() ^ (owner_generation*1103515245)`) and
  Loop `Configure` (`Loop.mqh:740`, seeded from
  `m_service_started_uptime ^ GetMicrosecondCount()`). `MathRand`
  appears nowhere else in `mt5/`, so global RNG state impact is
  contained. **Judgement on the residual:** MT5 provides no
  cryptographic RNG, so seeding from microsecond uptime + owner
  generation gives per-process freshness, not cryptographic
  unpredictability — and that is acceptable for this challenge value,
  because the challenge is not a secret: the EA publishes it in the
  clear in `clock-challenge.bin` for the same-host service to echo,
  and the binding guarantee is the equality checks (challenge echo,
  process marker, uptime freshness, lease-vs-checkpoint binding), not
  secrecy. The residual would become a blocker only if the nonce were
  ever promoted to an authentication secret or an untrusted-party
  token; it must never be described as cryptographically unpredictable.
- **F-A1 DOCUMENTED RESIDUAL, confirmed.** Python
  `decode_state_with_trailer` (`state_codec.py:127–140`) verifies
  magic/length/format/version/hex/checksum but does not decode the
  checkpoint bytes as a checkpoint struct, unlike native
  `AZOperatingTrailerDecode`. Verified stronger than the fix report's
  wording: no production caller uses the Python decode at all — the
  only imports of `decode_state_with_trailer` in the tree are in
  `tests/test_az03_native_state.py`, and no `src/` or `scripts/`
  module imports `state_codec` functions. Inventing a partial struct
  check would be worse than the honest gap. Disposition accepted.
- **F-T1 FIXED.** Python test
  `test_fix_trailer_unknown_format_and_version_refuse_as_unknown`
  builds a well-formed trailer body with format
  `az03-state-operating-trailer-v2` (version 1) and with the correct
  format but version 2, asserting refusal with `unknown`. Native:
  two new cases in `AZOperatingTrailerCases` —
  `operating_trailer_unknown_format_refused` (format's trailing `1`
  replaced by `2`, same length, so offsets/checksum-of-checkpoint-bytes
  are unaffected) and `operating_trailer_unknown_version_refused`
  (body rebuilt with version 2 and the original hex/digest/marker).
  The native decode returns `operating_trailer_partial` for the
  format/version branch (the branch, not the code string, is what the
  cases exercise); the Python side returns `unknown`. State suite
  84 → 86 (see §Counts).
- **F-H1 hygiene.** Build artifacts exist in the tree:
  `src/az03_native/__pycache__/` and `tests/__pycache__/` (23 `.pyc`
  files between them, including the six fix-area test modules),
  plus root `.pytest_cache/` and `.ruff_cache/` (my own test/Ruff
  runs regenerate these). `.gitignore` covers `__pycache__/` and
  `*.py[cod]`, and `.tmp/` is absent. No other generated files were
  found inside the deliverable source/test/suite paths. This is not a
  source change: the pusher must still run its own `git diff` against
  `eac8318` before any push and confirm the artifacts are excluded —
  this review cannot verify git exclusion from a tree with no `.git`
  metadata.

## Counts — recomputed, reconciled

Method: `AZAssert(` calls counted inside each new function body after
stripping strings/comments (so comment mentions do not count), and each
new function confirmed called exactly once. All new asserts are
straight-line (no assert inside a loop in any new function; loops in
`AZOperatingTrailerCases` build/compare bytes only).

| Suite | Remote `eac8318` | Pre-fix local | Fix-round adds (recomputed) | Local now (`suites.json`) | Reconciles? |
|---|---|---|---|---|---|
| controller | 209 | 266 | `AZOperatingClockCases` 57 (pre-existing) + `AZOperatingFixCases` 14 + `AZControllerClockRecoveryCases` 9 = +23 vs pre-fix, +80 vs remote | **289** | Yes |
| state | 75 | 84 | `AZOperatingTrailerCases` 9 → 11 = +2 F-T1 cases | **86** | Yes |
| services | 324 | 333 | `AZOperatingServiceCases` 4 + `AZOperatingServiceRuntimeCases` 5 (pre-existing) + `AZOperatingLoopCases` 15 = +15 vs pre-fix, +24 vs remote | **348** | Yes |
| all other suites | as in first review | unchanged | none | unchanged (smoke 1, smoke-red 1, contracts 93, feed 72, h1 118, ifvg 253, strategy 578, order_block 431, risk 112, replay 13, execution 220, execution_tester 64, management 403, migration 33, observe 52, broker_sessions 112) | Yes |

- Every added assert is a real new case, not a recount: the fix-round
  adds are 14 + 9 + 2 + 15 = 40 new asserts across four functions, each
  called exactly once (`AZOperatingFixCases` from
  `AZControllerClockExtensionCases`, `AZControllerClockRecoveryCases`
  from `AZControllerCases`, `AZOperatingLoopCases` from
  `AZServiceRuntimeCases`, the two new trailer asserts inside the
  existing `AZOperatingTrailerCases`). The remote `eac8318` baseline
  values (209/75/324) are taken from the first review's GitHub MCP
  verification, not re-fetched here; the local arithmetic above is
  independently recomputed and matches `suites.json` exactly.
- Note on the controller raw count, carried from the first review and
  still true: a naive whole-file `AZAssert` count overstates the
  operating-clock function by 2 because of comment mentions; the
  function-body count used here (57) excludes them.

## Tests — re-run by this reviewer (Linux, 2026-10-30)

Environment: the fix round's ephemeral venv `/tmp/az03venv` (pytest
9.2.0, ruff 0.17.3); system Python 3.12.3 has no pytest. Command per
run, `/tmp/pytest-of-root` cleaned between runs:

```
PYTHONPATH=src:tests:scripts /tmp/az03venv/bin/python -m pytest <files> -q -p no:cacheprovider
```

### Six files together — **205 passed, 1 skipped, 21 failed — confirms the fix report exactly**

Files: `test_az03_native_observe.py`,
`test_az03_native_broker_sessions.py`,
`test_az03_native_broker_driver.py`,
`test_az03_native_service_contracts.py`,
`test_az03_native_state.py`,
`test_az03_native_control_pack.py`. Total 227 tests
(205 + 1 + 21). Baseline at the start of the fix round was 195 passed,
1 skipped, 21 failed; 195 + 10 new fix tests = 205, so there are **no
regressions**.

Failure classification (all 21 environmental, none a fix-round
regression; verified with `--tb=line`, not just by name):

- **18 manifest-rooted:** 17 `FileNotFoundError:
  .tmp/az03-native-reference-final/manifest.json` (fixture setup,
  before any Task 2 code runs) — 17 in
  `test_az03_native_observe.py` (certificate wiring ×3,
  `test_two_calendar_days_*`, `test_certificate_common_identity_checks_actual_artifacts`
  ×10, stable-archive, clock-gate, observation-expected) — plus 1 in
  `test_az03_native_broker_sessions.py`
  (`test_certify_observe_passed_broker_absent_is_pending_with_valid_manifest`),
  which fails with an assertion naming the same missing manifest.
  Deliberately not regenerating the manifest on the changed closure
  remains correct.
- **3 missing `powershell` on Linux** (`FileNotFoundError:
  'powershell'`, Windows-only provisioner tests in
  `test_az03_native_service_contracts.py`).
- **0 failures name a fix line, and no failed test is a `test_fix`
  test.** Every operating/clock test in the six files passes.

### Fix tests alone — **10 passed, 217 deselected — confirms the fix report**

`-k test_fix` over the same six files: 10 passed (8
service-contracts fix + 1 state-trailer fix + 1 observe F-C4 fix).
The fix report's intermediate "12 passed" figure for `-k "test_fix or
test_operating_recovery"` (10 fix + 2 pre-existing recovery tests) is
consistent with this; the final `-k test_fix` figure of 10 is the one
re-verified here.

### Scoped Ruff — **All checks passed!** (see §Ruff)

## Findings table

Severity: **Blocker** = must be fixed before Task 2 can be called done
in any sense. **Important** = blocks Task 2 DONE (Windows/operator
lane) but not Task 3 code work starting. **Residual** = accepted or
coordinator-accepted limitation, recorded not hidden. **Minor** =
does not change behaviour.

| # | Sev. | File:line | Evidence / finding |
|---|---|---|---|
| R4 | **Important** | `mt5/Services/AZ03Network.mq5:60,66` vs `mt5/Include/AZ03/Services/Loop.mqh:753` | Production service program never calls `SetBoundQuote`; Loop wiring is complete but no production run can acquire an operating lease until MT5 tick plumbing lands. Blocks Task 2 DONE; does not block Task 3 starting. |
| R5 | **Important** | `mt5/Include/AZ03/Services/Loop.mqh:270–281` | Step-level quotes used as bracketing quotes for both HTTP proofs — pair-level bracketing, not the design's per-request bracketing. Needs a recorded design decision (amend design to pair-level, or implement per-request plumbing). No per-request claim may be made until then. |
| R1 | Residual | `mt5/Include/AZ03/Controller.mqh:533`; `mt5/Include/AZ03/OperatingClock.mqh:380` | `operating_lease_expired` branches in `Now` and in Controller Confirm are unreachable through `Now` (pair-age freshness fires first; see §F-C2). Stale-quote refusal accepted as the intended "Confirm-expired" reading; coordinator to record acceptance. Harmless defense-in-depth, not a bug. |
| R2 | Residual | `src/az03_native/service_contracts.py:2545` | Python coverage gate: length + non-empty/format only; no hex64 requirement, no strict-increase check, no value-matching (impossible at this interface). Native append + replay cover values. Coordinator may accept or queue small hardening. |
| R3 | Residual | `mt5/Include/AZ03/OperatingClock.mqh:1120`; `src/az03_native/service_contracts.py:2335` | Preserved-state collection identity: native = configuration id (no separate field in `AZState`); Python = `collection_id` override when present. Cross-language byte equality requires the Windows fixture to set them equal. Correctly stated in the fix report. |
| R6 | Residual | `mt5/Include/AZ03/Services/Loop.mqh:616` vs `mt5/Include/AZ03/Controller.mqh:475` | Loop cannot check policy build/reference (no constants passed to `Configure`); operator provisioning owns it, EA-side policy/lease checks mitigate a mismatch by rejecting the frame. Operator procedure + Windows demonstration owed. |
| R7 | Residual | `src/az03_native/service_contracts.py:2414` (recovery_stage region check) | Python F-C5 check skips string-only regions (no `entered` time); native checks every region (struct always carries `entered`). Documented fixture limitation; Python recovery is a mirror, not production authority. |
| R8 | Minor (hygiene) | `src/az03_native/__pycache__/`, `tests/__pycache__/` | 23 `.pyc` files + root `.pytest_cache/`/`.ruff_cache/` from test runs. `.gitignore` covers `__pycache__/` and `*.py[cod]`; pusher must run its own `git diff` vs `eac8318`. |
| — | — | `mt5/Include/AZ03/Services/Loop.mqh:480–484` | Observation, not a finding: `BuildSnapshot` falls back to v1 if the operating frame builder fails. Acceptable — v1 grants no operating capability — and documented in code. |

No other guard weakening was found in the fix-round surface:
`EffectiveLive` remains Tester-only (`Controller.mqh:158`, requiring
`MQLInfoInteger(MQL_TESTER)` + `AZ03-Test/` root + verified
activation); the `release_producer_unavailable` refusal is intact
(`Controller.mqh:429`); `certificate.py` still requires passed
certification for `live_activation_allowed=true` (unchanged by this
round); no Live, AlgoTrading, production install/attach, MT5 migration
commit, cutover, real Telegram send, evaluation test trade, halt/ledger
deletion, history reset, guard weakening, fake/synthetic Observe
evidence, fabricated identity/key, proof/hash/nonce change to
legitimise a new source, or private data in new files was found. The
risk constant path is unchanged (USD 100000 × 1% = USD 1000/order;
fees/swap/slippage separate); no TP 2.25R, structural SL, BE,
regional-lock, daily-3%, floor-90000, buffer-200, or aggregate-guard
constant was touched by the fix round. Task 2 delivery behaviour is
preserved (see §Operating Step wiring).

## Complete Windows / operator pending list (owed, never reported as passed)

1. **Native lane on the new closure:** `scripts/test_az03_mql5.ps1`
   from a fresh unique run root, genuine 0 errors / 0 warnings, exact
   assertion counts controller **289**, state **86**, services **348**
   (plus all other suites unchanged). This is the gate for every
   native case in this round — including the F-C2 Controller cases
   (which depend on real `GetTickCount64` timing: 1001 ms
   Timer-throttle wait vs 3000 ms runtime freshness bound) and the
   Loop operating cases. No native approval is inferred from
   Python/static tests.
2. **Cross-language preserved-digest byte equality:** a Windows native
   test and the Linux Python test over the same logical state, with
   the Python fixture's `collection_id` equal to its configuration id
   (R3), same economics/BE/bar/region/attempt/watermark/floor contents,
   proving byte-identical canonical text and digest — not merely
   same-sensitivity.
3. **Production tick plumbing decision + implementation (R4/R5):**
   decide pair-level Step bracketing (amend the design to say so, with
   the Step interval stated) or per-request bracketing; implement the
   chosen plumbing in `AZ03Network.mq5` (today it never calls
   `SetBoundQuote`); demonstrate a real service Step acquiring a lease
   and publishing a v2 frame, and an EA rejection of a mismatched
   service policy (R6).
4. **Service policy provisioning procedure:** operator steps for
   placing `clock-policy.bin` (confirmed, bound, EA-matching
   build/reference, historical digest, config id/version), last-good
   semantics on invalid file, and restart behaviour on removal.
5. **Timer-frame integration via real files:** real `service.bin`
   (v2) + `clock-process.bin` through `Controller.Timer` with
   challenge handling (the F-C2 cases cover the fake-service path;
   the real-file path is still owed, as the first review noted).
6. **Proof revalidation:** `scripts/export_az03_native_reference.py
   verify` against the actual checkout on the changed closure
   (ROUND7/ROUND11 evidence does not carry over).
7. **Full Windows lane on the new Python closure:** full pytest on the
   frozen source (the 21 environmental failures above must resolve on
   Windows — reference manifest present, PowerShell present — or be
   explicitly dispositioned); Windows fence demo; real Observe-first
   driver run; trust ceremony + activation reader; user MT5
   `committed_native`.
8. **Real operating end-to-end run:** service operating Step producing
   genuine v2 frames; EA Timer acceptance; coverage commit before
   feed/strategy watermark advance; M5/H1 full-span, internal-gap,
   developing-H1, repeated-wall-time, frozen-frame (3000 ms /
   600000 ms), EA-only and service-only restart, marker-race,
   old-challenge, machine-clock-jump, missing/corrupt proof preimage,
   coalescing-over-3-renewals, and crash-after-batch/head/publication/
   controller-commit cases on the native runner (Linux-written cases
   cover the library forms only).
9. **Recovery Confirm on the native runner:** successful
   `clock_recovery` Confirm via a Timer-accepted candidate frame,
   Stage-valid/Confirm-stale refusal (R1 reading), pending-order
   refusal, conflicting-earlier-interval refusal with former state
   byte-identical, and crash before/after transition-proof and
   controller-commit boundaries; plus the first-recovery lineage-count
   case (F-C7) on the runner.
10. **Coordinator acceptances to record (paper, not code):** the
    stale-quote reading of "Confirm-expired" (R1), the F-C4 gate limits
    (R2) or a hardening task, the F-B1 freshness-not-unpredictability
    note, the F-A1 Python decoder gap, and the R5 bracketing decision.
11. **Dated-evidence coverage (blocked, unchanged):** The5ers FAQ gives
    only GMT+2 winter / GMT+3 summer with no dated transition; no
    DST rule guessed; ROUND11 proposal immutable/unconfirmed and
    expired at 2026-10-30T06:55:08Z; no quote+1s claim.
12. **Real Observe ≥2 full server trading days + 1 rollover + 1
    accepted setup on the FINAL build**, a real monitor run, a real
    PowerShell installer run, and a real Telegram send only with
    separate permission — otherwise Telegram stays disabled with an
    explicit disabled/not-tested disposition.
13. **Release certification still pending; Task 15 still NOT complete
    in full; production stays in Observe.** The pushing agent (not
    this reviewer) must run `git diff` against `eac8318` before any
    push, confirm `.gitignore` excludes `__pycache__`, and verify
    remotely; no push is authorised by this review.

## What a further fix round would contain — if the coordinator requires one

None is required before Task 3 code work starts. If the coordinator
nevertheless wants a Linux fix round before Task 3, it would contain
exactly these three small items, and nothing else from this review:
(1) harden `certify_operating_coverage` to require 64-hex chain
digests and strictly increasing proof records (R2); (2) amend the
design/subplan wording for "Stage-valid/Confirm-expired" to name the
stale-quote refusal (R1); (3) nothing on tick plumbing — that item
belongs to the Windows lane (R4/R5), because it needs an MT5
terminal decision and a service-program change, not a Linux edit.
