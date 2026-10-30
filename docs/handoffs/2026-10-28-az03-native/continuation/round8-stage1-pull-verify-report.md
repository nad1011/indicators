# ROUND8 Stage 1 — pull / verify report (ROUND7 continuation)

- **Tree checked:** `~/workspace/az03/448dcb2/` (fresh fetch snapshot; repo
  `nad1011/indicators`, branch `feature/az03-native-mql5`, claimed commit
  `448dcb2c3352ffcc5b78669ec408926ad37cf142`, previous head
  `a4ec73e7e83b172a68e53aaea8ba5dc15d13e005` = ROUND6 push).
- **Scope of this stage:** pull/verify ONLY. No source file was modified, no
  native suite was run on Linux, no skipped native test is marked PASS, no
  push/PR/merge, no Live, no AlgoTrading change, no production EA
  install/attach, no MT5 commit, no real Telegram send, no evaluation
  orders, no guard weakening, no fake Observe evidence, no private
  binding/credential/journal content was copied, no strategy optimisation
  or new financial research.
- **Fetcher:** `~/workspace/az03/fetch_448_targeted.py` (copy of
  `fetch_bd34_targeted.py`; the original was not overwritten), with
  `REF=448dcb2c3352ffcc5b78669ec408926ad37cf142`,
  `BASE=~/workspace/az03/448dcb2`, and `scripts/StateLockHelper.ps1` added
  to the script allowlist. Fetch log: `~/workspace/az03/fetch_448_targeted.log`.
  The older trees `d226a27/`, `bd34aee/`, `d769dc3/`, `HEAD/` were not
  overwritten. The fixture/evidence ZIPs were NOT fetched into production
  paths (see §6).
- **Inputs read via GitHub MCP at `448dcb2`:**
  `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND7.md`,
  `continuation/round7-windows-results.json` (schema
  `az03-round7-windows-handoff-summary-v1`, 82-file closure),
  `continuation/round7-replay-comparison.json`,
  `continuation/round7-windows-fence-demo.json`,
  `continuation/round7-review-and-fixes.md`,
  `continuation/round7-progress.md`, and `CONTINUE-HERE-ROUND6.md` (context;
  also present from the ROUND6 tree).
- **Caveat on the local tree:** it contains **no `.git` directory**, so the
  claimed commit `448dcb2` cannot be verified locally. Remote checks below
  were done with the GitHub MCP (`list_commits` on the branch and
  `get_file_contents` at ref `448dcb2`); every remote probe at that ref
  succeeded, which corroborates that the ref exists and contains the
  probed blobs, but it is not a local git verification.

## 1. Remote head verification

- `list_commits` with `sha=feature/az03-native-mql5`, perPage 3, returns as
  tip: `448dcb2c3352ffcc5b78669ec408926ad37cf142` —
  "fix: validate native quote activity and Windows rollout evidence",
  committed `2026-10-30T01:28:56Z`.
- Second entry: `a4ec73e7e83b172a68e53aaea8ba5dc15d13e005` (ROUND6 push),
  third: `d226a27e1a5978f381e1af2803358462c8fe24cc` (ROUND5 Windows).
  Parent chain matches the task's stated history exactly.
- (An earlier probe that passed the branch name as `branch` instead of
  `sha` returned default-branch commits; the `sha` parameter is the
  correct one for this MCP tool. That probe is not evidence against the
  head claim.)

## 2. Fetch counts

- Fetcher run: `EXIT=0`, **952 OK**, 430 SKIP (binaries, `.tmp`/`sdd`/
  `.superpowers` paths, out-of-allowlist scripts/tests), 1 PARSE FAIL
  (see Finding F5 — recovered, see §6).
- Local tree file count after the run: **953** (952 fetched + 1 recovered
  doc, §6). No `.zip` file and no `*binding*.json` file exists anywhere
  in the tree. No `.tmp/` and no `.superpowers/` directory exists locally
  (both are git-ignored/provisioned paths, not repo content).
- The fetched tree covers `docs/`, `mt5/`, `scripts/`, `src/`, `tests/`
  (native/mt5 patterns only, per the fetcher pattern), `contracts/`,
  `config/`, plus root `pyproject.toml` and `AGENTS.md`.

## 3. Source-hash verification (82 hashes in round7-windows-results.json)

Method: SHA-256 over local file bytes, no line-ending normalisation
(CRLF bytes matter — see Finding F7). For locally absent files, SHA-256
over the exact bytes returned by GitHub MCP `get_file_contents` at ref
`448dcb2`.

| Result | Count |
| --- | --- |
| MATCH (local file bytes) | 78 |
| MISMATCH | 0 |
| MISSING locally, verified remotely at `448dcb2` (SHA-256 MATCH) | 4 |
| **Verified by at least one method** | **82 / 82** |
| Unverified by any method | 0 |

The 4 locally missing files (all SHA-256 MATCH remotely, byte counts
identical to the ROUND6 remote check):

| Path | Expected SHA-256 (round7 JSON, prefix) | Remote bytes | Why missing locally |
| --- | --- | --- | --- |
| `mt5/Tests/AZ03/H1ExpectedVectors.mqh` | `7a489e11…c72a03` | 764,543 | Oversize: >300 KB fetch skip (consistent) |
| `mt5/Tests/AZ03/IfvgExpectedVectors.mqh` | `e635722b…a8671fb` | 691,877 | Oversize: >300 KB fetch skip (consistent) |
| `mt5/Tests/AZ03/OrderBlockExpectedVectors.mqh` | `bc10791f…e6ff0` | 380,961 | Oversize: >300 KB fetch skip (consistent) |
| `mt5/Tests/AZ03/StrategyExpectedVectors.mqh` | `3211cd76…a4088e18` | 484,588 | Oversize: >300 KB fetch skip (consistent) |

All four hashes equal the ROUND3/ROUND5 values exactly — the expected
vector headers are unchanged since ROUND3. No local file contradicts the
ROUND7 hash table.

**`scripts/StateLockHelper.ps1` is PRESENT locally in this snapshot**
(3,792 bytes, SHA-256 MATCH `13dafc9a…59297c`, same value as ROUND5/6/7):
the allowlist fix worked, and ROUND6 Finding F1 (helper missing locally)
does NOT recur here. The runner references it at
`scripts/test_az03_mql5.ps1:203,415,454-456` as before.

## 4. Windows evidence files referenced by round7-windows-results.json

JSON-internal paths resolve relative to `continuation/`, not to the
handoff directory itself (ROUND6 Finding F5 still applies; resolving
against the handoff dir would falsely report ~60 refs missing).

| Category | Result |
| --- | --- |
| Native summaries: SHA-256 MATCH locally | 16 of 19 |
| Native summaries: missing locally, SHA-256 MATCH remotely at `448dcb2` | 3 (`h1` 640,726 bytes, `ifvg` 394,873, `order_block` 326,405 — all >300 KB, consistent with the fetch skip) |
| Compile logs (40 refs: 19 compile + 19 bootstrap + 1 EA + 1 service) | Present locally ONLY as 127-byte fetcher placeholder files (see Finding F3); SHA-256 therefore differs from the JSON-recorded Windows originals in all 40 cases. This is a snapshot artifact, not a source mismatch. Remote directory listing shows all 40 as real files (4,700–57,388 bytes) with sizes exactly equal to the archive listing, and every local placeholder's named blob SHA matches the remote listing's blob SHA (40/40). |
| Full pytest log (`round7-windows-evidence/full-pytest-final.txt`) | Present (3,005 bytes, real log, not a placeholder); tail reads `2611 passed, 22 skipped in 136.08s (0:02:16)` — matches the JSON `python` block exactly (136.08 s = 2 min 16.08 s). |
| Replay report (`round7-replay-comparison.json`) | Present in `continuation/`; SHA-256 MATCH `10fc5c5c…9900940` against `replay_binding.sha256`. Figures match the JSON `replay_binding` block (see §5). |
| Fence demo (`round7-windows-fence-demo.json`) | Present in `continuation/`; SHA-256 MATCH `eaca7356…338f05f` against `windows_fence_demo.sha256`. |
| Results JSON itself | Present (45,766 bytes, same size as the remote blob). |
| Portable evidence archive listing (63 files) | Local dir check: 20 MATCH, 3 MISSING (the 3 large summaries above), 40 PLACEHOLDER (compile logs). The 20 MATCH = 16 suite summaries + `quote-green` + `quote-red` summaries + full-pytest log + `ruff-final.txt`. Remote evidence directory listing: exactly the same 63 entries, zero size mismatches against the archive listing. |

**Compile 0/0 cannot be re-proved from any log in this tree** (Finding
F3). Only the JSON-recorded claims and the SHA-matched native summaries
stand locally. This is stated explicitly, as required: local compile logs
are fetcher placeholders, not logs.

## 5. Suite / replay / fence cross-check (ROUND7 JSON vs artifacts)

- **19 native suites, all `accepted_by_full_current_source_validator:
  true`, `source_closure_identical_across_suites: true`,
  `protected_metadata_equal: true`, compile 0 errors / 0 warnings,**
  runtime build **6283** (also recorded in the local SHA-matched
  summaries, e.g. `broker_sessions` and `smoke-red` summaries'
  `actual_native_version: 6283`).
- **Total 3056:** the sum of the 19 `case_count` values is exactly 3056,
  and the local `mt5/Tests/AZ03/suites.json` (SHA-256 MATCH against the
  closure hash `3d9a90b2…`) lists the same 19 suites with the same counts.
  In these artifacts "assertions" means suite case counts.
- **18 GREEN + deliberate smoke-red:** 18 suites have `failed: 0`;
  `smoke-red` has `failed: 1` with `expected_failures: 1`, and the JSON
  top-level `deliberate_red_suite` field says the same. The local
  SHA-matched `smoke-red-native-summary.json` agrees (`case_count: 1`,
  `failed: 1`, `execution_context: tester`). **This is the expected
  failure the provenance validator must accept; it is not an unfixed
  runtime error, and the suite must not be dropped.**
- **broker_sessions 110 = 34 writer + 75 driver + 1 harness — VERIFIED by
  direct local count:** `BrokerSessionsCases.mqh` contains 34 `AZAssert`
  occurrences, `BrokerSessionsDriverCases.mqh` contains 75, and
  `AZ03Harness.mq5:168` holds the 1 harness version assert
  (`actual_native_version > 0 && !AZ03_DELIBERATE_FAILURE`).
  34 + 75 + 1 = 110. The local SHA-matched `broker_sessions` summary
  agrees (`case_count: 110`, `failed: 0`, `execution_context: tester`,
  binding `AZ03-Test/61f025437ed9485e8d8e58251c7652c1/`, i.e. the same
  nonce as both fixture bundles) and its `cases` dict carries both
  bundle markers (`broker_sessions_writer` and
  `broker_sessions_driver`, each `synthetic_fixture: true`,
  `passed: true`, with the two retained fixture names).
- **execution 214 = 197 + 17 O1 — VERIFIED by direct local count:** the
  O1 function `AZExecutionTPCorrectionJournalFailureCases`
  (`ExecutionCases.mqh:315-359`) contains exactly 17 `AZAssert`
  statements, all named `tp_correction_journal_failure_*`, with the seam
  at `:335` (`file.fail_write_index=4`) and fixture magic `9700` at
  `:319`. (An earlier count of 29 over lines 315–430 crossed into the
  following function `AZExecutionCases`; the corrected range is
  315–359, function close at `:359`.)
- **Full Python: 2611 passed / 22 skipped / 0 failed in 136.08 s,
  `external_PYTHONPATH_required: false`.** This is a **Windows claim**,
  recorded in the JSON and corroborated by the committed log tail (§4);
  it is **NOT claimed on Linux here** — the suite was not rerun on Linux
  in this stage, and the provisioned frozen reference it needs is absent
  here (§7).
- **Replay — all figures match, each outcome/hash in its own field:**
  `compared_closes: 129092`, `unexplained_mismatches: 0`,
  `synthetic_cases: 29`, `synthetic_closes: 694`, in the JSON
  `replay_binding` block, the local replay comparison file, and the
  handoff/review text alike. Incremental outcome: 129092 closes,
  `passed: true`, own SHA-256 `7ec84cce…`. Checkpoint outcomes (each
  `passed: true`, each with its own SHA-256; arithmetic holds exactly):
  sequence 200 → 128892 closes (`129092 − 200`, SHA `1d93c1f7…`),
  sequence 64546 → 64546 closes (`129092 − 64546`, SHA `2edcfb48…`),
  sequence 120000 → 9092 closes (`129092 − 120000`, SHA `a13aa78a…`).
  `live_feed_latency_proven: false`, eligibility assumption "closed
  synthetic input available with empty queue; historical replay is not
  live feed latency proof". **ROUND5 Finding F3 is closed for ROUND7:**
  checkpoint outcomes are now separate portable fields, not just code
  constants and a review sentence.
- **Fence demo — synthetic fixture, no MT5 liveness, no commit:**
  `synthetic_fixture: true`, `real_mt5_liveness_proven: false`,
  `committed_native: false`, `live_enabled: false`,
  `production_root_touched: false`. Steps (exit codes):
  `prepare` 0, `missing_attestation_refused` 1,
  `stale_attestation_refused` 1, `fresh_attestation_staged` 0,
  `cannot_finalize_without_MT5_commit` 1. The demo proves CLI fence
  behaviour on an isolated synthetic home, not that a real Observe EA
  is running.
- **Pending list (8 items, JSON `pending`):** real same-broker Observe
  (2 complete trading days + rollover + accepted setup);
  operator-reviewed startup/import and `committed_native` in MT5; real
  account monitor and production installation acceptance; production
  reviewer key ceremony and independently approved verifier trust
  record; ROUND6 deferred trust/API-policy/startup consistency
  follow-ups; separately approved native activation integration and
  explicit user Live action; actual endpoint evidence and independent
  signed final review on frozen release; real Telegram only with
  separate permission. JSON also records `release_certified: false`,
  `live_enabled: false`, scope "isolated private demo/Tester synthetic
  native execution; no actual account Observe or production
  installation" — consistent with the handoff.
- **Required distinctions (stated, not blurred):** replay is
  historical/empty-queue evidence, NOT live latency or market-data
  truth; both broker fixtures are synthetic Tester bytes, NOT real
  Observe (`synthetic_fixture: true`, `real_observe: false`; writer
  nonce = driver nonce = `61f025437ed9485e8d8e58251c7652c1`, 3 writer
  records / 1 driver record, 3 files each); the replay nonce
  (`df3c3af81a7c4db78101f51448a4d8be`) differs from the fixture nonce,
  as expected (per-invocation nonces).

## 6. ROUND7 fixes — presence confirmed in the tree (not deep re-verification)

Later stages re-verify these deeply; this stage confirms presence only.

| Fix | Local evidence |
| --- | --- |
| Driver quote-activity rules | `BrokerSessionsDriver.mqh:60-61` (comment: require `quote_ready`, exact binding, `AZQuoteValid`, quote epoch in active day, distinct quote ID), `SampleQuote` at `:260-271`: `quote_ready` + binding match + `AZQuoteValid` + epoch within `[active_day, active_day+86400)` + `q.id != m_last_quote_id`, else return without counting; records `q.server_epoch` (quote time, not Timer time) at `:269`, then `m_last_quote_id = q.id` at `:270`. Missing/invalid/duplicate quotes do not block rollover — zero-activity day path at `:263` and header comment `:62-63`. No cross-day fill: the epoch-bounds check rejects an old quote for the new day. `AZQuoteValid` itself (`Broker.mqh:61-63`): non-empty ID, symbol match, positive bid, `ask >= bid`, spread consistency, `server_epoch > 0`, `server_epoch <= server`, `server − server_epoch <= 15` (≤15 s fresh, not future). Fixture G at `BrokerSessionsDriverCases.mqh:196`, with `broker_driver_timer_no_synthetic_ticks` at `:215` and `broker_driver_actual_quote_time_preserved` at `:237`. No OnTick wiring: `Controller.mqh:532-534` ("its Pump samples distinct actual bound quotes… Timer/server-clock progress alone never creates symbol activity. Explicit NoteTick is not wired in Controller.Tick."). Note: `AZ03.mq5:23` has an `OnTick()` that calls `Tick()` only; that is the EA tick entry, not a `NoteTick` wiring. |
| Both-bundle verification | `scripts/test_az03_mql5.ps1:517-527`: for suite `broker_sessions`, both `broker_sessions_artifacts` (writer, fixed path `broker-sessions-fixture/`) and `broker_sessions_driver_artifacts` (driver, fixed path `broker-sessions-driver-fixture/`), each with the same 3 files (`manifest.json`, `manifest.commit.json`, `records.jsonl`). Both markers are also present in the local SHA-matched broker_sessions summary (§5). |
| Trust CLI `--verifier-root` refusal | `scripts/verify_az03_native_release.py:67-68` (refuse before certify/trust when a trust record is given and the resolved verifier root differs from the executing checkout) with the refusal reason at `:73-75` ("verifier root must be the executing checkout; a different tree cannot attest executing code"). Test: `tests/test_az03_native_trust_record.py:484-513` (`test_verify_trust_refuses_root_other_than_executing_checkout`, loads the CLI via absolute file spec at `:493`). |
| CLI portability without PYTHONPATH | `scripts/compare_az03_native.py:8` self-loads `src` from the checkout (`Path(__file__).resolve().parents[1] / "src"`). Regression test `tests/test_az03_native_compare.py:147,156` invokes the comparator with `PYTHONPATH` removed from the environment. (The absolute-file-spec test load for the verify CLI is the trust test at `:493` above.) |
| Stale cross-suite count assertions fixed | Review text only in this stage (S2 execution=197 and O1 total=3038 assertions updated to own-suite counts); the registry counts in §5 are the current enforcement. No count gate was removed from the native runner per the review. |

## 7. Guard audit (local grep; all guards intact)

| Guard | Location | Evidence |
| --- | --- | --- |
| Controller `EffectiveLive` is Tester-only | `mt5/Include/AZ03/Controller.mqh:127` (declaration), `:133` (return) | `return MQLInfoInteger(MQL_TESTER) && StringFind(m_root,"AZ03-Test/")==0 && m_activation.verified && …` |
| `InstallActivationEvidence` production refusal | `mt5/Include/AZ03/Controller.mqh:388` (method), `:390-391` | Condition at `:390`, `return AZFail(error,"release_producer_unavailable","Task14/15 local release validation is not implemented; effective Observe retained");` at `:391` |
| Certificate `live_activation_allowed` | `src/az03_native/certificate.py:1073` | Exactly `"live_activation_allowed": status == "passed",` |
| Production trust pin empty | `src/az03_native/observe.py:154` | `TRUSTED_REVIEW_KEYS = MappingProxyType({})`. No other production pin definition found in `src/az03_native/*.py` by the same grep. |
| TP 2.25R / price risk near-not-over 100 USD | `mt5/Include/AZ03/Risk.mqh:50`, `:38,43,80` | `:50` `target=entry+(buy ? 1 : -1)*2.25*MathAbs(entry-setup.stop)`; `:38` sizing `MathMin(100.0/per_lot,upper)`; `:43,80` refuse when price loss exceeds `100.00000001` |
| Sweep-rejection BE / exact-target guard | `mt5/Include/AZ03/Management.mqh:28`, `:169` | `:28` rejection test with `-0.25*position.original_atr`; `:169` `return AZFail(error,"be_position_changed","exact original owned position required");` |
| Frozen reference manifest | `src/az03_native/certificate.py:49`, `src/az03_native/migration.py:44`, `scripts/test_az03_mql5.ps1:321-322` | Constant `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a` in all three; the runner hashes the provisioned manifest file and throws unless it equals the constant |

**Frozen manifest: recorded value only, not recomputable here.** It is
the SHA-256 of the provisioned, git-ignored file
`.tmp/az03-native-reference-final/manifest.json`, not a hash over the
current source closure. The tree has no `.tmp/` directory at all, so
neither the manifest file nor its hash can be recomputed here. Any test
or gate that needs the frozen reference cannot run on this Linux tree
until the reference is provisioned by the documented procedure
(`docs/az03-mql5-ea.md`; runner check at `test_az03_mql5.ps1:321-322`).
The constant's correctness rests on the Windows-side provisioning, not
on anything re-derivable here.

## 8. ROUND7-vs-ROUND6 change note (context for later stages)

Comparing files at `a4ec73e` (ROUND6 push) with `448dcb2` via MCP
SHA-256: CHANGED in ROUND7 — `BrokerSessionsDriver.mqh`,
`BrokerSessionsDriverCases.mqh`, `scripts/test_az03_mql5.ps1`,
`scripts/verify_az03_native_release.py`,
`scripts/compare_az03_native.py`, `src/az03_native/broker_driver.py`,
`tests/test_az03_native_broker_driver.py`,
`tests/test_az03_native_trust_record.py`,
`tests/test_az03_native_compare.py`, `docs/az03-mql5-ea.md`,
`mt5/Tests/AZ03/suites.json`, `mt5/Include/AZ03/Controller.mqh`.
UNCHANGED — `mt5/Include/AZ03/BrokerSessions.mqh`
(`2c0f95fc…ddb`, identical at both refs): the writer was not touched
in ROUND7. (The runner PS1 at `a4ec73e` equals the ROUND5 hash
`775bcd42…`, i.e. the runner was unchanged in ROUND6 and changed in
ROUND7.)

## 9. Findings

- **F1 — Oversize fetch skip (expected, fully covered remotely).** The
  4 vector headers (§3) and 3 native summaries (§4) are absent locally
  only because they exceed the fetcher's 300 KB limit. All 7 were
  verified remotely by SHA-256 MATCH at `448dcb2`. No local file
  contradicts the ROUND7 tables.
- **F2 — ROUND6 F1 closed.** `scripts/StateLockHelper.ps1` is present
  locally and hash-MATCHED (§3), thanks to the allowlist fix. A local
  run of the runner would no longer fail at the helper-copy step for
  this reason (Windows-only limits still apply).
- **F3 — All committed compile logs in this tree are fetcher
  placeholders, not logs.** All 40 ROUND7 `*compile_log.txt` files here
  are identical-shaped 127-byte files reading `failed to inspect
  repository file: blob "<sha>" is not a valid internal symbolic link
  target`. The named blob SHAs match the real remote blobs 40/40, and
  the remote listing shows real files — so the placeholders are a
  snapshot-fetcher failure mode, not repo content. Consequence:
  **compile 0-errors/0-warnings cannot be re-checked from any log in
  this tree**; only the JSON-recorded claims and the SHA-matched native
  summaries stand. (The same applies to the ROUND3/ROUND5 logs in this
  tree, carried over unchanged.)
- **F4 — ZIP archives absent locally by design (recorded hashes only).**
  `round7-native-broker-fixture.zip`, `round7-native-broker-driver-fixture.zip`,
  and `round7-windows-evidence.zip` were skipped (binary skip; also per
  the stage instruction, synthetic bytes are not to be fetched into
  production paths). Remote directory listing confirms all three exist
  at `448dcb2` (writer 1,284 bytes, blob `055dbd1f…`; driver 1,207
  bytes, blob `a73c6acd…`; evidence 116,175 bytes, blob `c69f1714…`).
  Their recorded SHA-256 values (writer `23b2f49d…65d108`, driver
  `e003e212…f3ba75`, evidence `4fc86fa4…38b3a`) are **recorded-only**:
  the MCP text path cannot return ZIP bytes for recomputation, so
  these three hashes are not re-proved here. The two fixture JSONs
  (fetched remotely) match the results JSON exactly (same nonces,
  records, per-file hashes/sizes; `synthetic_fixture: true`,
  `real_observe: false`).
- **F5 — One fetcher PARSE FAIL, recovered, out of native scope.** The
  fetch log's single failure is
  `docs/superpowers/plans/2026-10-12-m15-structure-context.md`. A retry
  with a corrected MCP-response parser (handling the nested-resource
  shape) retrieved it (1,911 bytes, 29 CRLF) and it has been placed in
  the tree at the same path. There is no recorded hash for this file,
  so its bytes are **not** hash-verified; the file is a research plan
  doc, not part of the AZ03 native closure or evidence, so this does
  not affect any verification above. The fetcher's parser gap for
  nested-resource MCP responses is a robustness observation (Finding
  F6), not a data gap for the closure: every closure file fetched in
  the main run hash-verified MATCH.
- **F6 — Fetcher parser shape variance (observation).** During probing,
  `scripts/test_az03_mql5.ps1` once arrived in the nested-resource MCP
  shape that the fetcher's `raw_fetch` would miss (returning `None` and
  skipping the file silently). In the main run the same file fetched
  fine (34,767 bytes, SHA-256 MATCH). Later stages reusing this
  fetcher should treat a silently skipped file as suspicious and
  re-fetch with a shape-tolerant parser rather than assuming absence
  means absence from the repo.
- **F7 — ROUND7 line-ending flips (why some closure hashes changed).**
  Several files flipped LF → CRLF in ROUND7: `Controller.mqh` (607
  lines: 0 CRLF at `a4ec73e` → 606 CRLF at `448dcb2`),
  `BrokerSessionsDriver.mqh` (370 lines: 0 → 380 CRLF, plus real
  content growth), `suites.json` (78 lines: 0 → 78 CRLF),
  `test_az03_mql5.ps1` (LF at `a4ec73e` → 582 CRLF at `448dcb2`, plus
  the driver-artifacts code). CR-stripped diff of `Controller.mqh`
  between the two refs shows exactly one content change: the comment
  block at `:532-534` (Timer/NoteTick wording updated to the
  quote-sampling rule; the ROUND6 wording about Timer-cadence
  NoteTicks is gone). No logic change in `Controller.mqh` is visible
  in that diff — but that is a Stage 1 diff observation, not a deep
  review; later stages own the "no trading logic change" claim.
  **Raw bytes must be used for every hash check; normalising line
  endings would break the closure hashes** (e.g. the 448 PS1 hashes
  `b7e9edc8…` as-delivered with CRLF, but `8f416091…` if LF-normalised).
- **F8 — Cross-artifact consistency: no material inconsistency found.**
  Results JSON, replay comparison, fence demo, review-and-fixes,
  progress, and ROUND7 handoff agree on: 19 suites, 3056 assertions,
  broker_sessions 110, execution 214, compile 0/0, build 6283, Python
  2611/22/0 in 136.08 s without PYTHONPATH, replay 129092/0 with
  29/694, checkpoint outcomes, fence step outcomes, pending items,
  and `release_certified: false` / `live_enabled: false`. Two
  narrative nuances, neither an inconsistency: (a) the review records
  a first full Python run at 2609/22/2-failed in 136.29 s — that was
  the RED run caused by the two stale count assertions, fixed before
  the final 2611/22/0 run; (b) replay timing values differ from
  ROUND5 (step max 16,738 vs 15,589 µs, p95 649 vs 743 µs, eligible
  max delay 1,929 vs 2,451 µs) — expected, as these are measurements
  of a new run, not constants.
- **F9 — `numpy` is not a fetch gap.** The task's gap list mentions
  numpy; in ROUND6 it appeared only as a Linux environmental gap
  (numpy missing on Linux for some test scopes), not as a missing
  file. No numpy-dependent file is missing from this tree, and no
  Python test was run in this stage, so numpy's absence here proves
  nothing either way.
- **F10 — O1 count note (self-corrected).** An initial count over
  lines 315–430 of `ExecutionCases.mqh` returned 29 asserts; that
  range crosses into `AZExecutionCases` (which starts at `:360`).
  The correct O1 function range 315–359 contains exactly 17 asserts
  (§5). Later stages should use the 315–359 range.

## 10. What remains UNVERIFIED on Linux (explicit)

1. Native compile (0 errors / 0 warnings) — no compiler, no real logs
   here (F3).
2. All 19 native suites' execution — Windows/MT5-only; nothing was
   rerun here.
3. Replay execution and checkpoint/restore outcomes — Windows-only;
   portable JSON now carries checkpoint fields (§5), but the run
   itself was not reproduced here.
4. Full Python result 2611 passed / 22 skipped / 0 failed — recorded
   only via the committed log tail and the JSON; the suite was not
   rerun on Linux in this stage, and the provisioned frozen reference
   it needs is absent here (§7).
5. Frozen manifest value — recorded constant only; not recomputable
   here (§7).
6. ZIP archive SHA-256 values (writer/driver/evidence) — recorded
   only; not recomputed here (F4).
7. The single recovered plan doc's bytes — no recorded hash exists
   (F5).
8. Real Observe, monitor, installer, Telegram, MT5 `committed_native`,
   production driver coverage, trust ceremony, activation integration,
   and signed final review — all still pending per §5; none is
   evidenced by ROUND7 artifacts, which are Tester/synthetic by their
   own scope field.
9. Release certification and Live — explicitly `false` in the JSON and
   in the handoff; nothing in this stage changes that.

## 11. Explicit scope statement

**ROUND7 proofs prove the `448dcb2` closure only and do NOT prove any
later-changed source.** Any change to a closure file, to `suites.json`,
or to the runner after `448dcb2` invalidates the ROUND7 native
evidence for the changed closure, and the affected lanes must run again
on Windows. The 82 hashes verified here are the fingerprint of that
closure: 78 matched from local bytes, 4 matched remotely, 0 mismatched.
