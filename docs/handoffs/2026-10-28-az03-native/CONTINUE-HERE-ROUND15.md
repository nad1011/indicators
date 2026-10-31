# ROUND15 handoff draft — Windows lane first, then any further implementation

Date: 2026-10-31, Asia/Bangkok. Branch: `feature/az03-native-mql5`.
Base for this return: `1fee1330b9ae42e6d9ed34d36ef928b798b5ef80`
(repo `nad1011/indicators`). Local tree of this return:
`~/workspace/az03/1fee133/` (no push yet — pushing requires a separate user
go-ahead plus a real git diff vs `1fee133`; this tree has no `.git` metadata).

**Status: CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING. Not release-ready.**
This is a DRAFT handoff written by the ROUND14 Task D worker (review + handoff
only). It does not claim release certification, native acceptance, or real
Observe evidence. Live stays disabled. Production stays in Observe. Telegram
stays disabled absent separate permission. No production EA/service attach, no
migration commit, no real Telegram send occurred in ROUND14.

Read this together with the Task D return review
(`continuation/round14-taskD-return-review.md`) and the machine-readable return
status (`continuation/round14-return-status.json`). Do not rewrite old evidence;
the ROUND14 Task 1 / A / B / C reports and reviews are preserved by reference
under `continuation/`.

## 1. What ROUND14 fixed (exact tests / commands / results)

ROUND14 worked from the ROUND14 handoff (`CONTINUE-HERE-ROUND14.md`) and the
repair plan (`docs/superpowers/plans/2026-10-30-az03-round14-clock-integration-repair.md`),
in dependency order: Task 1 baseline → Task A (C1b) → Task B (Tasks 2+3) →
Task C (Tasks 4+5) → Task D (this review). All native cases below are NOT RUN
— this machine has no MT5/MetaEditor/PowerShell/Wine — and must never be
called passed until the Windows lane runs them (§3).

### Task 1 — baseline (report: `round14-task1-baseline-report.md`)

- Remote head verified at `1fee133`; handoff blob SHA matched
  (`57750ca72ad584100d1cc582a748141af9483df1`); tree completed to 1055 files
  (mt5 83, src 235, tests 69, scripts 12, docs 656); gaps are rule-based skips
  only (4 oversize vector files, oversize evidence JSONs, binary zips, `.tmp`,
  out-of-scope tests/scripts).
- Windows-reported baseline (labelled, not re-verified here): full Python at
  f1ddeac 2770 passed / 22 skipped; native contracts 135/135, state 103/0,
  services 348/0; controller 329 with 2 failures (the clock fixtures Task C
  fixed). Local full pytest: collection interrupted, 12 errors (missing
  legacy `test_h1_m5_structure` / `test_h1_m5_account`), 2 Playwright skips.
- Base state confirmed: 71-char `v2-<SHA256>.bin` locator, 259-UTF16-unit path
  preflight, generic SHA256(empty) fixed in f1ddeac, empty204 artifact reading
  NOT fixed (left to Task 3), C1b NOT started.

### Task A — C1b sidecar codecs (reports/reviews: `round14-taskA-c1b-*.md`)

- Implemented: candidate request (`az03-clock-candidate-request-v1`, 787 bytes,
  SHA256 `fbd67e738aa81da9674c08e3d891b609e2402e3493a100a5532dfa8087c5ff93`),
  candidate result (`az03-clock-candidate-result-v1`, 1321 bytes,
  `65376130bac4d01683a8d297a7a622dfd5452c00ad6137759d7a66c93d4f030b`),
  policy authority (`az03-clock-policy-authority-v1`, 186 bytes,
  `b4feaef57e462665fd2998e0a9dbbe89ab1b18ae2e40882d643dad155ce2409a`),
  raw transition descriptor (2216 bytes,
  `d9d0fdf9bc16ccbc6b36df2d074c28a18f04e3e97a6f9f721af6558157dc62cc`),
  confirmed-policy payload pin (289 bytes,
  `7c899ffe0f208a30bbd3e4de92e56796b640258a1c2d8c8885a1cb5b2c03a323`).
  New files: `mt5/Include/AZ03/ClockProvisioning.mqh`,
  `mt5/Tests/AZ03/ClockProvisioningCases.mqh`; Python mirrors in
  `service_contracts.py` / `control_pack.py`. `clock-policy-v1` bytes unchanged.
- Python: `-k c1b` RED 6 failed / 1 passed (missing behavior) → GREEN 7 passed;
  focused files 87 passed / 4 failed (all environmental: missing contracts
  schema, `powershell`).
- Independent review verdict: FAIL (F1 Critical — harness called a `void`
  cases function in a string expression, so the suite could not compile when
  invoked; F2 absent-optional divergence, Important, pre-existing; F3–F5
  Minor). Fix: `string AZClockProvisioningCases()` returning a real JSON
  fragment + F3 digest pins; fix re-review: F1 + F3 ACCEPTED (static reading
  only). F2 left open deliberately.
- Registry: `clock_provisioning` 60 (file asserts), total 3413 → 3473.
  Native 60 NOT RUN.

### Task B — Tasks 2 + 3: acquisition + writer/replay (reports/reviews: `round14-taskB-*.md`)

- Implemented: per-request bound acquisition (fresh SymbolInfoTick quote before
  AND after EACH HTTP request, 4 reads/pair; `raw_body[]` incl. empty 204;
  exact normalization + candidate fit; provider-uptime scheduling; zero
  Telegram ops); continuous coverage (half-open second+1 rows, renewal split,
  coalescing ≤1024 raw refs, 256/512/768/1024 group thresholds, ≤255 tail
  rows); immutable global writer (flush artifacts→batch→head→pointer→frame,
  bounded `a.tmp`/`b.tmp`/`h.tmp`/`stg.tmp` staging, 259-unit preflight,
  present-empty artifact fix); bounded cursor replay (PENDING/ERROR/READY,
  exact accepted head, frozen-lineage comparison, `ProvesCoverageAdvance`,
  orphan transitions install nothing).
- Python: 34 passed (11 Task 2 + 19 Task 3 + 4 extra) → 36 passed after the
  fix round (2 new tests: native-style full-total head accepted by the Python
  cursor, 8054 bytes; acquisition quote digest uses broker seconds,
  `9ea6db2a914656496d6ef2a292680c68dcab2f7abd07df8c13cf5fc420cb8641`).
  Command: `PYTHONPATH=src:tests python3 -m pytest -q
  tests/test_az03_native_clock_producer.py
  tests/test_az03_native_clock_producer_extra.py`.
- Independent review verdict: FAIL (C1 Critical — native renewal-split
  prediction omitted the broker offset in both producer and cursor, so the
  native split case was expected to fail; I1 retained-byte semantics, I2
  capacity-768, I3 quote-digest units, I4 lineage-id form, I5 pointer
  atomicity, all Important). Fix: C1 fixed at both sites, I1 Python aligned
  to native full-total, I3 Python to seconds, I4 native lineage to
  `lineage-<generation>-<policy_digest>`, I5 pointer publish via
  `FILE_REWRITE`; fix re-review: C1/I1/I3/I4/I5 ACCEPTED in code, I2 open.
- Registry: `clock_producer` 56 → 57 (new `clockprod_lineage_digest_bound`
  case), total 3473 → 3530. Native 57 NOT RUN. Windows must confirm the
  C1 gating cases (`clockprod_renewal_split_shared_quote`,
  `clockprod_renewal_split_replay_ready`), the `FILE_REWRITE` pointer
  replace behavior, and what the frozen-step case actually returns.

### Task C — Tasks 4 + 5: adoption + certification (reports/reviews: `round14-taskC-*.md`)

- Implemented (native): Controller Timer adoption (marker-before, pre-adoption
  `Now`, file-store cursor replay to READY, coverage equality,
  `ProvesCoverageAdvance` before any mutation, byte-for-byte checkpoint,
  single trailer commit, post-commit `MarkAccepted` + exact-C check + fresh
  `Now` + marker-after, poison on failure); runtime gap/source fix (same-pair
  preservation, fresh-pair reset, max-uptime watermark, source-bound quote
  match); `AZServiceClock` equality path (coverage + head + structural lease +
  freshness — WITHOUT lease-id equality, see §2); `MappedNow` operating-aware;
  lineage-id fix for the three Task B generation-only sites (Loop records,
  recovery old/new lineages); the 2 Controller clock failures fixed for the
  right reasons (advancing-quote fixture; gap-preserving old-pair behavior;
  controller 329 → 332, +3 asserts).
- Implemented (Python): `clock_adoption.py` (`OperatingJournal`,
  `stage_candidate`, `confirm_policy`, `export_authorized_policy`,
  `repair_export`, `adopt_frame`, `fresh_pair_frame`, `bar_boundary`);
  `ClockRuntime` gap/source mirror; Task 5 `validate_operating_coverage_shape`
  + replaced store-backed `certify_operating_coverage` (missing store/lineages
  = failure, never a summary pass; forged summaries ignored) + 3 adapters
  forwarding store/lineages or failing closed.
- Python (Task C review re-run, exact): first command 196 passed; second
  command 98 passed / 24 failed (all environmental/pre-existing, zero on Task C
  paths); touched-file total 294 passed / 24 failed. Task D re-ran the same
  touched files and reproduced 294/24 exactly.
- Independent review verdict: PASS WITH LIMITATIONS (no Critical finding).
  Limitations I-1–I-4 are carried in §2 — they are the reason this return's
  status is CODE_INCOMPLETE, not IMPLEMENTATION_REVIEWED.
- Registry: `clock_integration` 48 (new), controller 332, total 3530 → 3581.
  Native 51 new asserts (48 + 3) NOT RUN.

### Task D — whole-return review (this round)

- Review: `continuation/round14-taskD-return-review.md` (repair-plan checkbox
  table: 37 checkboxes — 14 implemented+reviewed, 17 implemented-with-
  limitations, 6 open; status call; corrected ceremony status; carried-forward
  items with owners; verification runs; tree SHA-256 NOT-FINAL; Windows
  acceptance run).
- Return status: `continuation/round14-return-status.json`.
- Verification (Task D's own runs, Linux partial tree): full pytest
  collection-interrupted (2 skipped, 12 errors); scoped run (12 files
  ignored) 258 failed / 703 passed / 34 skipped / 22 errors; touched files
  294/24 (matches Task C review); scoped Ruff (16 changed Python files) 83
  default-rule errors; full Ruff 518 default-rule errors (no project config
  in tree; no `--fix`); `git diff --check` impossible (no `.git` metadata);
  secret scan clean.

## 2. What remains (honest status + exact remaining operator actions with owners)

**Honest status: CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING.**
ROUND13's `CODE_COMPLETE_EXTERNAL_GATES_PENDING` is superseded and must not be
inherited. `IMPLEMENTATION_REVIEWED_WINDOWS_ACCEPTANCE_PENDING` is NOT used:
the handoff permits it only after ALL remaining implementation and source
reviews are genuinely complete, and the native Task 4 ceremony/export below is
still open. This is NOT release certification, NOT native acceptance, NOT real
Observe evidence.

### Remaining implementation (next implementation lane, Windows lane first for the run)

1. **Native Task 4 ceremony/export implementation + ValidateCandidate**
   (Owner: next implementation lane; Windows lane runs it.) Implement: Panel
   candidate-request publication; Confirm-time candidate replay +
   `ValidateCandidate` + current-quote recheck + unique-offset/expiry/
   full-flat/resolved/consumed-mapping-content checks; native authorized-policy
   export writer + authority descriptor (export only after a committed
   journal); `Loop` journal-verified policy loading (stop trusting the
   operator file's `confirmed` flag alone). Then: ceremony tests driven by real
   Task 2/3 producer/store in both languages (the current 8 Python tests pass
   on hand-built `_policy_map`/`_candidate` dicts — that claim in the Task C
   report is corrected in the Task D review §4 and must not be quoted).
   Python `confirm_policy` must gain the quote/`ValidateCandidate`/replay
   checks it currently omits.
2. **Lease-id decision (I-2).** (Owner: Windows lane / design owner.)
   Approve the `AZServiceClock` lease-id removal naming the Observe/Driver
   same-sequence case PLUS a new same-coverage/different-lease native test —
   OR restore lease-id equality in that path only. Decision must be explicit
   and written; Task D recommends but does not approve. Timer's post-commit
   check already includes lease-id equality.
3. **I2 capacity-768 decision.** (Owner: design owner.) Restate 768 as the
   unwrapped-payload bound with the total re-derived for wrapped heads
   (983184128, reserve 90557696), or raise the stored-head bound to ≥817 with
   the total recomputed; then enforce the decided bound on the wrapped head
   in the capacity test. Current state: unwrapped 350 ≤768 ✓, wrapped 817
   >768 ✗, plan total 974716928 vs wrapped total 983184128.
4. **F2 absent-optional decision.** (Owner: design owner.) Decide which
   encoder changes (Python always emit the Text, or native omit it — both
   alter frozen bytes/digests) and add cross-language absent-optional
   round-trip tests. Present-optional paths only until then.
5. **Producer view restoration after service restart.** (Owner: next
   implementation lane.) Restore the producer view from the writer head
   (replay head → view rows) or an equivalent recovery step, in both
   languages; add a restart→publish→Timer-adopts test (Python + Windows).
   Fail-closed today (refused by coverage mismatch), unavailable until fixed.
6. **Task C minors / mirror gaps.** (Owner: next implementation lane.)
   I-3 `service_clock_operating` equality mirror + same-coverage test;
   `adopt_frame` quote-required + post-commit re-check + unused `clock_now` +
   discarded poison flag; `max_uptime` divergence on gap refusal; `certify`
   explicit generation/`historical_digest` comparison (M-3); same-sequence
   renewal semantics confirmation (M-5). None blocks the Windows lane.
7. **Marker-after race review-only sign-off; unavailable-decision records.**
   (Owner: Windows lane / next implementation lane.) Marker-after path stays
   review-only until a deterministic trigger exists. For unavailable decisions:
   confirm BE/management-path windows match the 15 s entry window, or
   implement the durable record the plan asks for.
8. **Frozen-step case + adopted-checkpoint lineage provenance.**
   (Owner: Windows lane.) Confirm what
   `clockprod_unaccepted_old_suffix_never_expands_frozen_lineage` actually
   returns (code-reading suggests the step-row check, not
   `operating_frozen_lineage`). Decide whether the writer's producer lineage
   belongs in the adopted checkpoint (today: policy-authorization lineages
   only; replay uses the learn path when checkpoint lineages are empty).

### Remaining Windows / operator actions (owner: Windows lane / operator)

9. **Windows MT5 re-run of the fixed closure with the I-4 registry correction.**
   Compile with all three new defines; run affected suites serially via
   `scripts/test_az03_mql5.ps1` starting with contracts/state/services/
   controller, then clock_provisioning / clock_producer / clock_integration,
   then feed/replay/risk/management/execution/observe/broker_sessions as
   dependency changes require. Read the OBSERVED runtime `case_count` for
   `clock_integration` (expected 49, registry now 48) and `clock_producer`
   (expected 58, registry now 57) and correct `suites.json` to the observed
   counts before claiming either suite passes. Confirm the C1 gating cases,
   the `FILE_REWRITE` pointer replace, the frozen-step return code, and the
   Timer block inside the 3000 ms window. Full pytest on the frozen source
   (full tree, incl. contracts/ and `.tmp` inputs) with per-node results.
10. **Provisioning.** Fresh bound config with valid historical warmup and
    successors, fresh economics, reconciled ledger. Missing real input is a
    specific blocker — no guessed DST/UTC mapping, no silent empty startup,
    no renewal of an expired proposal by editing a timestamp.
11. **Installer / monitor.** Real PowerShell installer run; real monitor run
    (read-only checks); record actual outputs.
12. **Operator Confirm + migration Import/Commit.** Operator native Confirm
    (rechecking actual current quote/pair/account) under separately confirmed
    authority, then migration Import/Commit producing a real
    `committed_native` receipt read from MT5, never fabricated. Until then
    Task 14 is not complete and migration stays Observe-only.
13. **Real Observe on the FINAL closure/config identity.** ≥2 complete broker
    trading days + 1 rollover + 1 real accepted setup. Any post-start change
    to final source/config requires affected-evidence assessment and
    recollection.
14. **Trust ceremony C1–C8.** Real independent reviewer/key owner/channel;
    production trust pin is EMPTY today; no fixture key may be created or
    pinned. Certify only genuine final evidence.
15. **Final freeze + independent final review + signed review/trust/certificate.**
    Freeze the final source; independently review the actual Windows evidence
    (retained preimages, incremental work counts, immutable ordering, all new
    negative assertions, candidate/export authority); sign the review, trust,
    and certificate records.
16. **User Live decision.** Separate user decision in MT5. Live stays disabled
    until then, regardless of all prior steps.
17. **Telegram only with separate permission.** No real send is authorized by
    this return; Telegram stays disabled otherwise.
18. **Push (if sought).** Separate user go-ahead + real git diff vs `1fee133`
    (blob-SHA comparison is not a diff). Nothing in ROUND14 was pushed.

### Still open from earlier rounds (unchanged)

- Task 13 observation O1 (informational, still open); Task 13 native acceptance
  on the post-Task 14 hash table; dated broker operating intervals (FAQ gives
  only GMT+2/+3, no dated transition); user MT5 `committed_native` (see 12);
  release certification (pending until 9–16 complete).

## 3. Windows acceptance run (summary — full ordered run in the Task D review §8)

Serially, via `scripts/test_az03_mql5.ps1`: compile with all new defines →
contracts, state, services, controller → clock_provisioning, clock_producer,
clock_integration (with the I-4 registry correction from observed counts) →
feed, replay, risk, management, execution, observe, broker_sessions as
dependencies require → proof revalidation + frozen-byte checks → full pytest
on frozen source → installer/monitor → operator Confirm → migration
Import/Commit (real `committed_native` receipt) → real Observe ≥2 days +
rollover + accepted setup → C1–C8 → signed review/trust/certificate → user
Live decision → Telegram only with separate permission. Any fresh runtime
defect: fix, independently review, retest — never weaken a test or relax a
guard to make a fixture pass.

## 4. Constraints carried forward (do not change without separate approval)

- Risk USD1000 = 1% of original USD100000 (this plan's confirmed budget;
  costs separate); TP 2.25R, structural SL, observed liquidity sweep/rejection
  BE, regional locks, multiple positions, daily 3%, floor 90000, buffer 200,
  aggregate risk/margin unchanged.
- Limits: leases 600 s half-open, renew 300 s, retry 60 s, request ≤3000 ms,
  agreement ≤2000 ms, observation/check gap ≤3000 ms; full-flat recovery after
  gaps; no old-pair revival.
- Never select `gpt-6-astra`/Astra. No financial optimization/research reruns,
  no Pine edits. No guessed DST, inferred coverage, outage backfill, or late
  entry replay. Historical map, raw bars/flags, generated legacy StateCodec/
  reference, consumed regions, attempts, watermark, migration, and private
  ledger stay exact.
- New raw-v2 names are exact `v2-<SHA256(complete wrapped batch)>.bin`;
  linked SHA, name, and actual bytes must all agree. Prototype hex-v1 never
  becomes authority. Do not self-confirm policy from a file, trust
  summary-only heads, fake receipts, restore process authority from a cursor,
  delete halts/locks, or reset proof streams.
- No real Telegram send without separate permission. No test trades on
  evaluation. Live stays off throughout.
- If a particular Python test genuinely requires Windows, record its exact
  node, reason, and intended Windows command. Do not weaken/delete it or
  silently replace its execution with source-text assertions.
