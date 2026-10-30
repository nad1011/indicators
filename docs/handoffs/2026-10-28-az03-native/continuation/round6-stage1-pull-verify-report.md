# ROUND6 Stage 1 — pull / verify report (ROUND5 continuation)

- **Tree checked:** `~/workspace/az03/d226a27/` (fresh fetch snapshot; branch
  `feature/az03-native-mql5`, repo `nad1011/indicators`, claimed commit
  `d226a27e1a5978f381e1af2803358462c8fe24cc`, previous head
  `ee1bcd294d2644d1650d9fd897e362a2e9e996ee`).
- **Scope of this stage:** pull/verify ONLY. No source file was modified, no
  native suite was run on Linux, no skipped native test is marked PASS, no
  push/PR/merge, no private binding/credential/journal content was copied.
- **Inputs read:** `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND5.md`,
  `continuation/round5-windows-results.json` (schema
  `az03-round5-windows-handoff-summary-v1`), `continuation/round5-replay-comparison.json`,
  `continuation/round5-review-and-fixes.md`,
  `continuation/round5-native-broker-fixture.json`, plus the local
  `mt5/Tests/AZ03/suites.json`, `contracts/az03-native-v1.schema.json`, and the
  committed `round5-windows-evidence/` files.
- **Caveat on the local tree:** it contains **no `.git` directory**, so the
  claimed commit `d226a27` cannot be verified locally. Remote checks below
  were done with the GitHub MCP `get_file_contents` tool at ref `d226a27…`;
  every remote probe at that ref succeeded, which corroborates that the ref
  exists and contains the probed blobs, but it is not a local git verification.

## 1. Source-hash verification (80 hashes in round5-windows-results.json)

Method: SHA-256 over local file bytes; for locally absent files, SHA-256 over
the exact bytes returned by GitHub MCP `get_file_contents` at ref `d226a27`.

| Result | Count |
| --- | --- |
| MATCH (local file bytes) | 75 |
| MISMATCH | 0 |
| MISSING locally, verified remotely at `d226a27` (SHA-256 MATCH) | 5 |
| **Verified by at least one method** | **80 / 80** |
| Unverified by any method | 0 |

The 5 locally missing files (all SHA-256 MATCH remotely):

| Path | Expected SHA-256 (round5 JSON) | Remote bytes | Remote git blob SHA | Why missing locally |
| --- | --- | --- | --- | --- |
| `mt5/Tests/AZ03/H1ExpectedVectors.mqh` | `7a489e11…c72a03` | 764,543 | `2dd81e5e…` | Oversize: >300 KB fetch skip (consistent) |
| `mt5/Tests/AZ03/IfvgExpectedVectors.mqh` | `e635722b…a8671fb` | 691,877 | `410efc69…` | Oversize: >300 KB fetch skip (consistent) |
| `mt5/Tests/AZ03/OrderBlockExpectedVectors.mqh` | `bc10791f…e6ff0` | 380,961 | `162e937a…` | Oversize: >300 KB fetch skip (consistent) |
| `mt5/Tests/AZ03/StrategyExpectedVectors.mqh` | `3211cd76…a4088e18` | 484,588 | `6bff4614…` | Oversize: >300 KB fetch skip (consistent) |
| `scripts/StateLockHelper.ps1` | `13dafc9a…59297c` | 3,792 | `cf6dacb5…` | **NOT explained by size** (see Finding F1) |

Full local result: 75 MATCH / 0 MISMATCH. No local file contradicts the
ROUND5 hash table. However the **local source closure is incomplete**: the 5
files above are absent, and `scripts/test_az03_mql5.ps1:203,415,454-456`
references `scripts/StateLockHelper.ps1` (it is copied into every native run
snapshot), so a local run of that runner would fail at the helper-copy step
even before any Windows-only limitation. ROUND4's stage-1 report had verified
`StateLockHelper.ps1` as MATCH locally, so its absence here is a regression of
this snapshot, not of the repo (the file exists at `d226a27` remotely).

The 4 oversize vector hashes also equal the ROUND3 values exactly
(checked against `round3-windows-results.json` source hashes: H1, Ifvg,
OrderBlock, Strategy all equal), confirming the handoff claim that the four
expected-vector headers are unchanged since ROUND3.

## 2. Windows evidence files referenced by round5-windows-results.json (61 refs)

JSON-internal paths resolve relative to `continuation/`, not to the handoff
directory itself (see Finding F5).

| Category | Result |
| --- | --- |
| Native summaries: SHA-256 MATCH locally | 16 of 19 |
| Native summaries: missing locally, SHA-256 MATCH remotely at `d226a27` | 3 (`h1`, `ifvg`, `order_block`; remote sizes 640,726 / 394,873 / 326,405 bytes — all >300 KB, consistent with the fetch skip) |
| Compile logs (40 refs: 19 compile + 19 bootstrap + 1 EA + 1 service) | Present locally ONLY as 127-byte fetcher placeholder files (see Finding F2); SHA-256 therefore differs from the JSON-recorded Windows originals in all 40 cases. This is a snapshot artifact, not a source mismatch. Remote directory listing shows all 40 as real files (4,664–50,776 bytes) with blob SHAs identical to the SHAs named in the local placeholders. |
| Full pytest log (`round5-windows-evidence/full-pytest-final.txt`) | Present (2,845 bytes, real log, not a placeholder); tail reads `2493 passed, 22 skipped in 179.67s (0:02:59)` — matches the JSON `python` block exactly. |
| Replay report (`round5-replay-comparison.json`) | Present in `continuation/`; figures match the JSON `replay.result` block (see §5). |

## 3. Frozen manifest `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`

**Finding: it is only a recorded value in this tree; it cannot be recomputed
from the local source closure.**

- Defined as constants, not computed from the current tree:
  `src/az03_native/certificate.py:39` (`REFERENCE_HASH`),
  `src/az03_native/fixtures.py:123` (compared against
  `artifacts["reference_manifest"]["sha256"]` in `validate_ea_compile`),
  `src/az03_native/migration.py:26` (`REFERENCE_SHA256`).
- It is the SHA-256 of the **frozen reference manifest file itself**
  (`.tmp/az03-native-reference-final/manifest.json`, a provisioned,
  git-ignored artifact), not a hash over the current source closure:
  `scripts/test_az03_mql5.ps1:321-322` hashes that provisioned manifest file
  and throws unless it equals the constant.
- The provisioned reference is **absent locally**: the tree has no `.tmp/`
  directory at all, so neither the manifest file nor its hash can be
  recomputed here.
- Recorded consistently elsewhere: `docs/handoffs/2026-10-28-az03-native/verification-summary.json`
  (`reference_manifest_sha256`, `reference_files: 121`), `docs/az03-mql5-ea.md:12`,
  `CONTINUE-HERE-ROUND5.md:15`, `CONTINUE-HERE.md:61`, `README.md:141`.
- Consequence: any test or gate that needs the frozen reference
  (e.g. the three tests in §7) cannot run on this Linux tree until the
  reference is provisioned by the documented procedure; the constant's
  correctness rests on the Windows-side provisioning, not on anything
  re-derivable here.

## 4. ROUND5 corrections to ROUND4 (notes only; no prior-round report edited)

- **Services/migration 272/33 (not 264/28): VERIFIED on two independent local
  sources.** `round5-windows-results.json` native suites: `services`
  `case_count 272`, `migration` `case_count 33`. Local
  `mt5/Tests/AZ03/suites.json` agrees exactly (services 272, migration 33),
  and the whole local `suites.json` (19 suites) matches the JSON suite list
  with zero case-count/expected-failure mismatches.
- **18 ROUND3 compile logs are regular files, not dangling symlinks:
  PARTIALLY VERIFIED — the "not symlinks" half holds, the exact mode
  `100644` does not.**
  - Count: exactly 18 `*compile_log.txt` files exist in
    `continuation/round3-windows-evidence/` (controller ×3 incl. EA,
    execution ×2, execution_tester ×2, management ×2, migration ×2,
    observe ×2, services ×3 incl. service, state ×2).
  - Remote GitHub contents-API listing at `d226a27` for that directory
    reports all 27 entries (including the 18 logs) as `type: "file"` with
    real sizes (4,664–52,728 bytes) and blob SHAs identical to the SHAs
    named in the local placeholder files. A symlink entry would report
    `type: "symlink"`, so the "not symlinks" claim is supported.
  - The contents API does **not** expose git mode, and the reviewed MCP
    tools offer no git-trees call, so `100644` specifically (as opposed to
    `100755`) is **not verified** by any evidence available here.
  - Locally the 18 files are 127-byte fetcher placeholders, not symlinks
    and not logs (see Finding F2); local evidence alone would say nothing
    about mode.

## 5. Suite / replay / pending cross-check (ROUND5 JSON vs ROUND5 handoff text)

- **19 native suites:** list in JSON =
  broker_sessions, contracts, controller, execution, execution_tester, feed,
  h1, ifvg, management, migration, observe, order_block, replay, risk,
  services, smoke, smoke-red, state, strategy. All 19 report
  `accepted_by_full_current_source_validator: true`,
  `source_closure_identical_across_suites: true`,
  `protected_metadata_equal: true`, compile 0 errors / 0 warnings.
- **Total 2964:** the sum of the 19 `case_count` values is exactly 2964, so
  in these artifacts "assertions" means suite case counts (broker_sessions
  35, contracts 93, controller 165, execution 197, execution_tester 64,
  feed 72, h1 118, ifvg 253, management 403, migration 33, observe 50,
  order_block 431, replay 13, risk 110, services 272, smoke 1, smoke-red 1,
  state 75, strategy 578). No arithmetic inconsistency.
- **18 GREEN + deliberate smoke-red:** 18 suites have `failed: 0`;
  `smoke-red` has `failed: 1` with `expected_failures: 1`, and the JSON
  top-level `deliberate_red_suite` field says the same. Consistent with
  the handoff ("18 GREEN và smoke-red cố ý fail đúng một assertion").
- **broker_sessions 35:** JSON `case_count 35`, `failed 0`,
  `execution_context: tester` in the locally present (SHA-matched) summary;
  summary cases confirm `synthetic_fixture: true`,
  `retained: broker-sessions-fixture`, `passed: true`, native version 6283.
- **Replay figures — all match** between `round5-replay-comparison.json`,
  the JSON `replay.result` block, and the SHA-matched local
  `replay-native-summary.json`: 129,092 compared closes, 0 unexplained
  mismatches, 29 synthetic cases / 694 synthetic closes, step max
  15,589 µs (15.589 ms), step p95 743 µs (0.743 ms), eligible max delay
  2,451 µs (2.451 ms), eligible setups 14, timing assumption stated as
  "closed synthetic input available with empty queue; historical replay is
  not live feed latency proof".
- **Checkpoint 200/64546/120000 — NOT evidenced by the portable replay
  artifacts (Finding F3).** Neither `round5-replay-comparison.json` nor the
  replay native summary contains any checkpoint/restore field. The numbers
  exist only as code constants (`mt5/Tests/AZ03/ReplayCases.mqh:115`,
  `mt5/Tests/AZ03/ReplayStream.mqh:167`,
  `src/az03_native/certificate.py:421,471`,
  `src/az03_native/fixtures.py:498`,
  `src/az03_native/replay_pack.py:218,235` incl. control row
  `129092\t10887\t200\t64546\t120000`) and as a sentence in
  `round5-review-and-fixes.md:64`. The 13-case replay suite passing on
  Windows is consistent with checkpoints having been exercised, but the
  portable JSON does not record checkpoint outcomes separately, so the
  handoff phrase "checkpoint 200/64546/120000 khớp" is not independently
  checkable from the committed artifacts.
- **Pending list (8 items, JSON `pending`):** production BrokerSessions
  driver; operator-approved Observe startup/import and committed_native;
  real same-broker Observe (2 full trading days + rollover + accepted
  setup); actual account monitor and production installation acceptance;
  review-key provisioning / verifier trust policy; production activation
  integration and separately approved Live; real Telegram only with
  separate permission; complete certificate evidence matrix + rerun after
  driver/source changes. This matches the substance of the handoff's
  "Máy kia có thể tiếp tục ngay" and "Việc cần Windows / user" sections.
  JSON also records `release_certified: false`, `live_enabled: false`,
  scope "isolated private demo/Tester synthetic native execution; no actual
  account Observe or production installation" — consistent with the handoff.
- **Required distinctions (stated, not blurred):**
  - Replay is historical/empty-queue evidence, NOT live latency or
    market-data truth (the JSON itself says so in `eligibility_assumption`,
    and `certificate.py` limitations say "historical broker clock and
    market-data truth are not certified by native replay").
  - The native broker fixture is synthetic Tester bytes, NOT real Observe
    (`round5-native-broker-fixture.json`: `synthetic_fixture: true`,
    `real_observe: false`, 3 records, nonce `c2b2ef11653c4032b81f7b5f222ae5b0`;
    its ZIP archive hash `427521459f…172ae4` was verified remotely at
    `d226a27` — see §1 note — but the ZIP itself is absent locally).
  - The native fixture summary nonce (`c2b2ef…`) differs from the replay
    summary nonce (`808d61c3…`); that is expected (per-invocation nonces),
    not an inconsistency.

## 6. Guard audit (grep only; all guards intact)

| Guard | Location | Evidence |
| --- | --- | --- |
| Controller `EffectiveLive` is Tester-only | `mt5/Include/AZ03/Controller.mqh:126` (declaration), `:132` (return) | `return MQLInfoInteger(MQL_TESTER) && StringFind(m_root,"AZ03-Test/")==0 && m_activation.verified && …` plus verified activation, binding, build/reference, owner generation, expiry, `requested_mode=="Live"`, `confirmed`, `runtime_ready`, connected, not poisoned. Comment at `:130-131`: "There is no production release producer in Task13. This branch is only dependency injection under the runner's protected custom-symbol Tester." |
| `InstallActivationEvidence` production refusal | `mt5/Include/AZ03/Controller.mqh:386` (method), `:388-389` | `if(!MQLInfoInteger(MQL_TESTER) \|\| StringFind(m_root,"AZ03-Test/")!=0) return AZFail(error,"release_producer_unavailable","Task14/15 local release validation is not implemented; effective Observe retained");` |
| Certificate `live_activation_allowed` | `src/az03_native/certificate.py:998` | Exactly `"live_activation_allowed": status == "passed",` with the comment that it "is still not an activation" and "the native Controller Tester-only guard still refuses production Live on its own". |
| Production trust pin empty | `src/az03_native/observe.py:151` | `TRUSTED_REVIEW_KEYS = MappingProxyType({})`, documented at `:817` as "deliberately empty until an independently [provisioned key]". No other production pin definition found in `src/az03_native/*.py`. |

## 7. ROUND4 fetch-scope gap — is it closed?

- **Schema file: YES, present in this tree.**
  `contracts/az03-native-v1.schema.json` exists (192,128 bytes, parses as
  JSON, `$schema`/`$id`/`title`/`recordKinds`/`oneOf`/`$defs` present).
- **`.worktrees` dependency: GONE from code.** Zero occurrences of
  `.worktrees` in `src/`, `tests/`, or `scripts/` (remaining mentions are
  only historical doc paths and the ROUND5 handoff's own Windows working
  directory example). No schema-path monkeypatch exists anywhere in the
  native tests (all `monkeypatch.setattr` uses in native tests target
  cutover guards, `_atomic_bytes`, server/browser stubs, or
  `TRUSTED_REVIEW_KEYS` fixtures — none rewrites a schema path).
- **Current-checkout + provisioned-reference pattern: PRESENT, but the
  "7 tests" count is not re-derivable (Finding F4).** Exactly three test
  functions carry the pattern `snapshot = Path(__file__).resolve().parents[1]`
  + `schema_path = snapshot / "contracts" / "az03-native-v1.schema.json"` +
  `reference_path = snapshot / ".tmp" / "az03-native-reference-final" / "manifest.json"`
  with an assertion that both files exist and a "No sibling checkout or
  schema-path override is used" docstring:
  `tests/test_az03_native_broker_sessions.py:599-603`,
  `tests/test_az03_native_stage3_identity.py:164-168`,
  `tests/test_az03_native_stage4_signed_review.py:233-237`.
  The ROUND5 docs ("Bảy test dùng sibling HEAD checkout", baseline
  7 fail/34 pass → 41 pass) do not name the seven tests, and without a git
  diff in this tree the count 7 cannot be reconstructed. The mechanism
  claim is supported; the exact count is not independently reproducible here.
- **`.tmp/az03-native-reference-final` references REMAIN — by design, but
  unprovisioned here.** 11+ test files still reference that path (e.g.
  `tests/test_az03_native_h1.py:13`, `test_az03_native_ifvg.py:10`,
  `test_az03_native_order_block.py:10`, `test_az03_native_strategy.py:13`,
  `test_az03_native_migration_strict.py:18`, `test_az03_native_observe.py:732`,
  `test_az03_native_replay.py:26-27,43,78`,
  `test_az03_native_installer.py:36`, plus the three files above and
  `scripts/test_az03_mql5.ps1:321`). That path is the *provisioned* frozen
  reference, not the old worktree dependency — so its presence in code is
  not a gap — but since `.tmp/` is absent locally, those tests cannot run
  on this Linux tree (they assert the files exist rather than skipping).
  The schema half of the ROUND4 gap is closed in-repo; the reference half
  remains a per-machine provisioning step, as the ROUND5 handoff itself
  describes ("frozen reference đã provision").

## 8. Findings (internal inconsistencies / gaps — none presented as a pass)

- **F1 — Local snapshot incompleteness beyond the >300 KB rule.**
  The >300 KB fetch skip explains the 4 vector headers, the 3 missing
  native summaries, and plausibly other large files — but NOT
  `scripts/StateLockHelper.ps1` (3,792 bytes) or
  `round5-native-broker-fixture.zip` (1,284 bytes), both present remotely
  at `d226a27` and both verified remotely by SHA-256. Any Linux-side work
  that needs the runner helper or the fixture archive must re-fetch them;
  do not assume this tree is a complete checkout.
- **F2 — All committed compile logs in this tree are fetcher placeholders,
  not logs.** All 40 ROUND5 and all 18 ROUND3 `*compile_log.txt` files
  here are identical-shaped 127-byte files reading
  `failed to inspect repository file: blob "<sha>" is not a valid internal
  symbolic link target`. The named blob SHAs match the real remote blobs,
  and the remote listing shows real files — so the placeholders are a
  snapshot-fetcher failure mode, not repo content. Consequence: compile
  0-errors/0-warnings cannot be re-checked from any log in this tree; only
  the JSON-recorded claims and the SHA-matched native summaries stand.
- **F3 — Checkpoint claim not evidenced in portable replay artifacts**
  (see §5). The handoff/review sentence is the only ROUND5 artifact
  asserting checkpoint outcomes.
- **F4 — "7 fixed tests" count not re-derivable** (see §7); only 3
  functions carry the documented checkout pattern in this tree.
- **F5 — Evidence path base.** `round5-windows-results.json` paths such as
  `round5-windows-evidence/…` resolve relative to `continuation/`, not to
  the handoff directory. A reader resolving them against the handoff dir
  will report 60 of 61 refs missing; resolving against `continuation/`
  gives the §2 table.
- **Terminology note.** "2964 assertions" in ROUND5 artifacts equals the
  sum of suite `case_count` values; it is a case count, not a count of
  individual assert statements.

## 9. What remains UNVERIFIED on Linux (explicit)

1. Native compile (0 errors / 0 warnings) — no compiler, no real logs here (F2).
2. All 19 native suites' execution — Windows/MT5-only; nothing was rerun here.
3. Replay execution and checkpoint/restore outcomes — Windows-only; portable
   JSON lacks checkpoint fields (F3).
4. Full Python result 2493 passed / 22 skipped / 0 failed — recorded only
   via the committed `full-pytest-final.txt` tail; the suite was not rerun
   on Linux in this stage, and the provisioned frozen reference it needs is
   absent here (§3, §7).
5. Frozen manifest value — recorded constant only; not recomputable here (§3).
6. Exact git mode `100644` for the ROUND3 compile logs — contents API
   confirms `type: file`, not the mode (§4).
7. The "7 tests" ROUND5 fix count — mechanism confirmed, count not (§7, F4).
8. Real Observe, monitor, installer, Telegram, MT5 committed_native, and
   production driver — all still pending per §5; none is evidenced by
   ROUND5 artifacts, which are Tester/synthetic by their own scope field.
9. Release certification and Live — explicitly `false` in the JSON and in
   the handoff; nothing in this stage changes that.

## 10. Files verified as missing locally (complete list)

Source closure (5) — all verified remotely at `d226a27` by SHA-256:
`mt5/Tests/AZ03/H1ExpectedVectors.mqh`,
`mt5/Tests/AZ03/IfvgExpectedVectors.mqh`,
`mt5/Tests/AZ03/OrderBlockExpectedVectors.mqh`,
`mt5/Tests/AZ03/StrategyExpectedVectors.mqh`,
`scripts/StateLockHelper.ps1`.

Evidence (3 summaries + 1 archive) — all verified remotely at `d226a27`:
`continuation/round5-windows-evidence/h1-native-summary.json`,
`continuation/round5-windows-evidence/ifvg-native-summary.json`,
`continuation/round5-windows-evidence/order_block-native-summary.json`,
`continuation/round5-native-broker-fixture.zip`
(SHA-256 `427521459f66e721d26435e296b994a3eb82a9788647cc28d055459349172ae4`,
matching `round5-native-broker-fixture.json`).

Provisioned-only (expected absent from git; not a repo gap):
`.tmp/az03-native-reference-final/` (entire directory, incl. `manifest.json`).

Not counted as missing: the 58 compile-log files are present but contain
fetcher placeholder text instead of log content (F2).
