# ROUND14 Task 1 — Baseline fetch completion and verification report

Date: 2026-10-30, Asia/Bangkok. Worker: replacement Task 1 worker (previous
worker failed with a runtime error during fetch, not a task failure).
Repo: `nad1011/indicators`, branch `feature/az03-native-mql5`,
base commit `1fee1330b9ae42e6d9ed34d36ef928b798b5ef80`.
Status of this report: BASELINE ONLY. Not a code review, not native acceptance,
not release certification. Live stays disabled.

## 1. Remote verification (GitHub MCP, read-only)

- Remote branch head, verified via `list_commits` with
  `sha=feature/az03-native-mql5`: **still `1fee1330b9ae42e6d9ed34d36ef928b798b5ef80`**.
  Message: "docs: trim copied handoff trailing whitespace",
  2026-10-30T15:14:58Z, parent `baeac12`. No newer commit was observed.
- Handoff blob SHA, verified via `get_file_contents` for
  `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND14.md` at that ref:
  remote download SHA **`57750ca72ad584100d1cc582a748141af9483df1`** —
  **MATCH** with the expected value in the task. The local tree copy of the
  same file was independently hashed as a git blob and gives the identical
  SHA `57750ca72ad584100d1cc582a748141af9483df1`.
- The two repair/cross-device plans were fetched via GitHub MCP at the same ref
  and are now also present in the tree (blob SHAs verified against the MCP
  download): repair plan
  `docs/superpowers/plans/2026-10-30-az03-round14-clock-integration-repair.md`
  (`91bd7d024b75c55e1a4a6a6abb7dc4d2384adb0f`, 54090 bytes) and cross-device plan
  `docs/superpowers/plans/2026-10-30-az03-round14-cross-device-completion.md`
  (`fe3d94bf3e9448e71b1557c64f03ac4ca417bba0`, 9790 bytes).

## 2. Tree fetch completion

- Tree path: `~/workspace/az03/1fee133/` (the pre-existing partial tree was
  NOT deleted; no older tree was touched).
- Method: `~/workspace/az03/fetch_eac8318_targeted.py` copied to
  `/tmp/fetch_1fee133.py` with REF changed to `1fee1330b9...` and BASE changed
  to `~/workspace/az03/1fee133`. Same skip rules kept: no `.tmp`/`sdd`/
  `.superpowers`/`.git`, no binaries, no files >300000 bytes, scripts
  allow-list only, tests `test_az03_native_*` / `test_az03_mt5_*` only.
  Run for `mt5`, `src`, `tests`, `scripts`, `docs`, exit 0.
- Starting count (partial tree): 645 files. Final count: **1055 files**
  (mt5 83, src 235, tests 69, scripts 12, docs 656). This task added 410 files
  (409 in the main run: 1 test file + 408 docs files; 1 src file from the
  earlier partial run before the runtime restart).
- The `mt5` run added nothing new (all files already present except the
  oversize vectors below). The `src`/`tests`/`scripts` runs were already
  essentially complete; the bulk of the new files are docs evidence/history.
- Retry: the main run logged `PARSE FAIL tests/fixtures` / `DIR FAIL
  tests/fixtures` once. Retried once per instructions: the retry listed the
  directory successfully and both files already existed
  (`tests/fixtures/az03_native_full_state_fields.json`,
  `tests/fixtures/az03_native_pure_checkpoint_fields.json`). **Not a gap.**
- Fetch gaps — all are rule-based skips, NOT failures, and no contents are
  invented for them:
  - Oversize mt5 vector files (>300000 bytes, skipped by rule):
    `mt5/Tests/AZ03/H1ExpectedVectors.mqh` (764543),
    `mt5/Tests/AZ03/IfvgExpectedVectors.mqh` (691877),
    `mt5/Tests/AZ03/OrderBlockExpectedVectors.mqh` (380961),
    `mt5/Tests/AZ03/StrategyExpectedVectors.mqh` (484588).
  - Oversize Windows-evidence JSONs (>300000 bytes, skipped by rule):
    round5 and round7 `h1`/`ifvg`/`order_block-native-summary.json`
    (326405–640726 bytes).
  - Binary zips skipped by rule: `frozen-reference.zip`,
    `round7-windows-evidence.zip`, round3/round5/round7 native broker-fixture
    zips.
  - Directory `docs/handoffs/2026-10-28-az03-native/sdd` skipped by rule.
  - Tests outside the allow-list pattern (skipped by rule, hence absent):
    all non-AZ03 legacy tests including `tests/test_h1_m5_structure.py`
    (this absence directly causes the pytest collection errors in §5),
    `tests/az03_native_state_vectors.py`, `tests/az03_native_contract_vectors.py`,
    `tests/az03_native_management_vectors.py`, and
    `tests/test_az03_raw_v2_codec.py` (matches neither allowed pattern).
  - Scripts outside the allow-list (skipped by rule).
  - No private material was fetched or copied: no `.tmp` content, no private
    binding, credentials, account journals, or terminal files appear in the
    tree or in this report. No private values are recorded anywhere here.

## 3. Capability matrix of THIS machine (direct checks)

| Capability | Result |
| --- | --- |
| OS | Ubuntu 24.04.5 LTS (Noble), kernel Linux 7.0.0-39-generic x86_64 |
| Python | 3.12.3 (`/usr/bin/python3`); no venv in the tree |
| pytest | 9.2.0, installed user-site for this run (was absent) |
| cryptography | 50.0.2, installed user-site for this run (matches the ROUND6 dependency lock; was absent) |
| Ruff | 0.17.3, installed user-site for this run (was absent: no binary, no module) |
| MT5 / MetaEditor / terminal | ABSENT — no binary found |
| PowerShell / pwsh | ABSENT — `powershell` not found (this is also why 8 runner tests fail here) |
| Wine | ABSENT |
| Windows runner | NONE provided |
| Operator channel | NONE provided |
| Private state | NONE in tree (no `.tmp`, no credentials, no bindings) |

Consequence: this machine cannot compile or run any MQL5/native suite. All
native results below are WINDOWS-REPORTED ONLY, never locally re-verified.

## 4. Windows-reported baseline (LABELLED — not locally re-verified)

Source: `CONTINUE-HERE-ROUND14.md` and
`continuation/round14-empty-sha-results.md` / `round14-codec-native-results.md`
/ `round14-windows-progress.md`, all at `1fee133`. Status per the handoff:
**CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING. Not release-ready.**

- Full Python at `f1ddeac`: **2770 passed, 22 skipped**, 138.56 s, exit 0.
  Skipped native/replay/browser prerequisites are not passes.
- Native contracts: **135/135** (after a RED run of 135/2, then GREEN 135/0).
- Native state: **103/0**. Native services: **348/0**.
- Native controller after M4: **329 assertions, 2 failed — REJECTED, NOT PASS**.
  Failing cases, both asserted in `mt5/Tests/AZ03/ClockMaintenanceCases.mqh`
  (lines 188 and 192):
  - `operating_runtime_now_3000_allowed`: the fixture leaves the quote frozen
    while uptime advances; the 2000 ms quote-agreement rule correctly refuses
    it.
  - `operating_runtime_fresh_frame_refreshes`: frozen quote plus old-pair
    refresh; a fresh frame must not hide an already-observed 3001 ms check
    gap.
  - Fix direction per the handoff: implement the approved Task 4 freshness
    behavior and correct the fixture. Never relax the guards, and never turn
    a fresh old-pair frame after an observed 3001 ms gap into an accepted
    recovery.

## 5. Local baseline checks (this machine — MY OWN numbers, not Windows')

Commands run from the tree root with `PYTHONPATH=src` (the documented
invocation from the 1b preflight / cross-device plan; the tree has no venv
and no pytest config). No source file was modified for these runs.

### 5a. Full pytest attempt — BLOCKED environmentally, NOT passed

- First full attempt (`python3 -m pytest -q -ra`): collection **interrupted:
  2 skipped, 22 errors**. Dominant cause at that point: `cryptography` was
  not installed, so every module importing Ed25519/signed-review code failed
  to collect.
- After installing `cryptography==50.0.2` (user-site, matches the lock):
  collection gives **917 tests collected, 12 errors**. All 12 errors are the
  same root cause: `ModuleNotFoundError: No module named
  'test_h1_m5_structure'` — a legacy test module outside the fetch allow-list
  (§2), imported via `test_az03_mt5_execution` / `test_az03_mt5_risk` chains.
  The 12 files are: `test_az03_mt5_account_reconnect`,
  `test_az03_mt5_clock_recovery`, `test_az03_mt5_closed_trade`,
  `test_az03_mt5_execution`, `test_az03_mt5_manual_be`,
  `test_az03_mt5_price_risk`, `test_az03_mt5_risk`, `test_az03_mt5_runtime`,
  `test_az03_mt5_safety`, `test_az03_mt5_strategy`,
  `test_az03_mt5_volume_recovery`, `test_az03_native_send_exclusion`.
- Scoped run (same command, those 12 files `--ignore`d, run twice with
  identical headline counts): **257 failed, 606 passed, 34 skipped,
  22 errors** (26.92 s first run; 19.27 s with `--tb=line`).
  Categorization of the 279 failed/error nodes by `--tb=line` error text
  (256 classifiable lines):
  - 151 × missing `contracts/` files (`contracts/az03-native-v1.schema.json`,
    `contracts/az03-verifier-dependencies.json`) — directory outside the
    fetch scope.
  - 42 × `missing or oversized migration input` — migration tests need
    reference inputs that live in `.tmp`/contracts, not in this tree.
  - 22 × missing `.tmp/az03-native-reference-final/manifest.json` —
    private/generated reference, deliberately never fetched.
  - 17 × missing legacy test-vector modules (`test_h1_m5_structure` 10,
    `az03_native_state_vectors` 5, `az03_native_contract_vectors` 1,
    `az03_native_management_vectors` 1) — outside the fetch allow-list.
  - 8 × `powershell` not found (Windows-only runner tests).
  - 7 × tests that explicitly refuse with "checkout files missing: contracts
    schema and frozen reference are required".
  - 1 × `ctypes.windll` absent on Linux (Windows-only Telegram path).
  - 8 × assertion/regex diffs NOT individually triaged (3 regex-pattern
    mismatches in migration-strict tests, 2 observe asserts, 3
    monitor/telemetry empty-list asserts) — these may be downstream of the
    missing fixtures, but that was not proven; they are NOT called
    environmental and NOT called passes.
  - 23 nodes unclassified by the `--tb=line` pass.
  - In short: at least 248 of 279 failed/error nodes are directly attributable
    to missing out-of-scope files/tools; the remainder were not triaged.
- The Windows 2770/22 figure is NOT reproduced here and must NOT be quoted as
  this machine's result. The local result is: **full pytest cannot pass on
  this partial tree on Linux** for the environmental reasons above. The
  scoped subset actually executed is the 12-file-ignored run above
  (606 passed / 257 failed / 34 skipped / 22 errors). This is NOT a pass.

### 5b. Ruff

- Ruff was unavailable before this task; 0.17.3 was installed user-site.
- `python3 -m ruff check src/az03_native/ tests/` → **461 errors** under
  DEFAULT rules (no project Ruff config exists in this tree: no
  `pyproject.toml`, `ruff.toml`, or `setup.cfg`). Largest groups: C408 295,
  TRY004 31, RUF059 30, PLW1510 24, ISC004 20, SIM117 11, SIM102 10.
  Check-only; no `--fix` was applied, no file changed.
- This 461-error default-rules count is NOT comparable to the Windows
  "scoped Ruff pass", which was scoped to changed files under the project's
  own config. Do not present either as the other's equivalent.

### 5c. suites.json registered counts

From `mt5/Tests/AZ03/suites.json` (read, not executed):

| Suite | Cases | Suite | Cases |
| --- | --- | --- | --- |
| smoke | 1 | execution_tester | 64 |
| smoke-red (1 expected failure) | 1 | controller | 329 |
| contracts | 135 | management | 403 |
| feed | 72 | services | 348 |
| h1 | 118 | migration | 33 |
| ifvg | 253 | observe | 52 |
| strategy | 578 | broker_sessions | 133 |
| order_block | 431 | state | 103 |
| risk | 112 | replay | 13 |
| execution | 234 | | |

Total registered: **3413 cases** (3412 expected pass + 1 expected failure in
smoke-red). These counts match the Windows-reported baseline figures for
contracts (135), controller (329), state (103), and services (348). All
native counts are WINDOWS-PENDING for execution on this machine.

## 6. Locator / binding / empty-SHA base state

- **71-char locator — PRESENT in tree.** `AZOperatingProofBatchName` in
  `mt5/Include/AZ03/OperatingClock.mqh` builds
  `v2-<SHA256(complete wrapped batch)>.bin` (exactly 71 ASCII characters),
  requiring a complete lowercase hex64 SHA256; replay checks the name against
  its linked SHA and the actual wrapped bytes.
- **259-UTF16-unit preflight — PRESENT in tree.**
  `AZOperatingProofPathCapacity` in the same file rejects any absolute proof
  destination exceeding 259 UTF16 units (longest destination
  `artifacts/<64hex>`). Background: the original 260-character proof path
  failed native FileOpen with MQL error 5003; identical bytes at shorter
  paths succeeded.
- **Fixture-binding fix — PRESENT.** Per the codec results doc, the optional
  services delivery fixture collision (it reused an ACTIVE binding) was
  repaired with its own binding and fail-fast setup, retaining all 52
  assertions; the fixture configures its own producer binding
  (`producer.Configure("9863")` in
  `mt5/Tests/AZ03/ServiceOptionalDeliveryCases.mqh`). Services 348/0 on
  Windows followed this fix.
- **Generic SHA256(empty) — FIXED in `f1ddeac`.** `AZBinaryDigest` in
  `mt5/Include/AZ03/BinaryIO.mqh` returns the standard empty digest
  `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
  for exactly zero bytes (MQL CryptEncode refuses zero-length input); the
  nonempty CryptEncode path is unchanged. Contracts RED 135/2 → GREEN 135/0
  on Windows proved this.
- **Empty204 artifact reading/writing — NOT fixed (remaining).** What
  `f1ddeac` did was generic SHA256(empty) only. The file proof store's
  refusal of an existing empty204 body is NOT repaired; the handoff and the
  M4 report both assign it to Task 3, which must prove present-empty valid
  versus absent refused. Do not claim empty handling is complete.
- **C1b not started.** No `mt5/Include/AZ03/ClockProvisioning.mqh` and no
  `mt5/Tests/AZ03/ClockProvisioningCases.mqh` exist in the tree, consistent
  with the handoff ("C1b was NOT started; only a read-only preflight exists").

## 7. C1b scope summary for the next worker

From `continuation/round14-implementation/task-1b-brief.md` and
`task-1b-preflight.md` (both in the tree). C1b is **codecs ONLY**:

- Implement: candidate request codec (`clock-candidate-request.bin`,
  wrapper `az03-clock-candidate-request-v1`), candidate result codec
  (`clock-candidate-result.bin`, wrapper `az03-clock-candidate-result-v1`),
  policy-authority descriptor codec (`clock-policy-authority.bin`, wrapper
  `az03-clock-policy-authority-v1`), and the raw content-addressed transition
  descriptor (exact payload `AZBinding; Text(request_digest);
  Long(old_authorization_sequence); Text(old_authorization_record_digest);
  AZClockRecoveryProposal; AZClockTransitionProof`, SHA256 = the record's
  `lineage_id` suffix `transition-<descriptor_sha256>`; no wrapper invented
  for it).
- New types live in `ClockProvisioning.mqh` (reusing `ServiceInputs.mqh` /
  `AZServiceCodeV2` and existing OperatingClock codecs); Python mirrors in
  `src/az03_native/service_contracts.py` and `control_pack.py`; native
  assertions via a focused header invoked by `ContractCases.mqh`.
  `clock-policy-v1` bytes stay exactly unchanged (confirmed policy payload).
- Shape validation is NOT authorization and NOT evidence replay: codec
  validity never grants readiness, never authorizes a policy switch, never
  resolves authority/request artifacts. Candidate result carries
  `clock_status="candidate"`, evidence-local sequence 1, zero coverage
  rows/references/digests, and must be rejected by normal `AZServiceClock`.
- Boundaries (do NOT do in C1b): no authority behavior, no Panel/Controller
  Stage/Confirm wiring (that is Task 4), no journal authority reader/export,
  no file/journal/HTTP/controller calls in the codec header, no trading/HTTP/
  account calls, no new transition payload field, no alternate authorization
  source.
- Frozen details to preserve: exact field order, complete-end/checksum/length
  limits (complete wrapper ≤1 MiB), lowerhex digests, strict
  partial/extra/unknown refusal, uppercase-digest refusal, `confirmed=false`
  in request policy vs `confirmed=true` in the policy file, request expiry =
  Stage uptime + 60000 ms (NOT challenge issuance + 60000; exact Stage
  lifetime verification stays Task 4).
- Ceremony tests stay pending in C1b (no empty tests, no xfail placeholders):
  `policy_confirm_requires_fresh_candidate`,
  `candidate_replaced_challenge_refused`,
  `candidate_stage_valid_confirm_stale_refused`,
  `candidate_pending_order_refused`,
  `policy_export_requires_committed_journal`,
  `policy_same_ids_wrong_build_reference_refused`,
  `policy_export_crash_repair_no_reconfirm` — all Task 4.
- Native execution for C1b is parent/Windows-lane only: notify source-ready,
  freeze every native byte, receive actual RED/GREEN evidence. Never claim
  native execution from this machine.

## 8. Complete pending list (nothing below is done)

- **Native runs: WINDOWS-PENDING** — every suite in §5c on final bytes
  (contracts, controller incl. the 2 failing clock cases, state, services,
  and all others). No native result in this report is locally executed.
- **C1b**: candidate request/result, policy-authority, transition-descriptor
  codecs + mirrors + independent review (§7).
- **Repair Task 2**: real per-request bound acquisition (bound quote around
  EACH HTTP request, raw body retention, monotonic renewal; production tick
  plumbing gap: AZ03Network never calls SetBoundQuote).
- **Repair Task 3**: continuous coverage, immutable global writer, bounded
  replay, present-empty vs absent empty204 proof (see §6), bounded paths
  incl. future staging, cursor verification of skipped publications.
- **Repair Task 4**: actual service-file-to-Timer adoption, evidence-only
  Stage + real fresh/full-flat/resolved Confirm, committed-journal policy
  authority/export, deterministic crash repair, and the 2 Controller clock
  fixtures with gap-preserving behavior.
- **Repair Task 5**: truthful store-backed Python evidence certification
  (shape vs store-backed validation separated; forged summaries, missing
  interior artifacts/heads, unknown lineages must fail).
- **Repair Task 6 (Windows lane)**: compile/run current final bytes, inspect
  real local inputs, installer/monitor and operator actions; fresh runtime
  defects require fix/review/retest, not weakened tests.
- **Trust ceremony C1–C8**: requires a real independent reviewer/key owner/
  channel; the production trust pin remains EMPTY; no fixture key is to be
  created or pinned.
- **Real Observe** on the FINAL build: ≥2 complete broker trading days +
  rollover + a real accepted setup. (Also outstanding: dated broker operating
  intervals — the FAQ gives only GMT+2/+3, no dated transition.)
- **Operator MT5 steps**: fresh bound config with valid historical
  warmup/successors, migration Import/Commit, authentic `committed_native`
  receipt (never fabricated), monitor install/run (real).
- **Release evaluation and Live decision**: separate user decision; Live
  stays off. Telegram stays disabled absent separate permission.
- **Push**: separate go-ahead required; nothing in this task was pushed.
- **Return status**: stays `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`
  until all implementation and source reviews are genuinely complete; only
  then may `IMPLEMENTATION_REVIEWED_WINDOWS_ACCEPTANCE_PENDING` be used.
  Neither is a release certificate.

## 9. Integrity statement

- No source file in the tree was modified by this task. The only file written
  into the tree is this report. Pytest-generated `__pycache__` /
  `.pytest_cache` and Ruff-generated `.ruff_cache` were removed after the
  runs; the final count (1055) excludes them.
- Nothing was pushed, merged, or force-pushed. No PR was created. No Live
  action, MT5 run, Telegram send, production attach, migration commit, or
  private-state handling occurred.
- Environment packages installed user-site for test execution only
  (pytest 9.2.0, cryptography 50.0.2, ruff 0.17.3); these are outside the
  tree and change no source.
- Native results in this report are WINDOWS-REPORTED ONLY. This machine
  cannot run MT5, and no native execution is claimed from it.
