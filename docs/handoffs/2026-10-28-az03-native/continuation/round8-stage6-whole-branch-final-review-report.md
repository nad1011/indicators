# ROUND8 Stage 6 — Independent whole-branch final review report

- **Tree:** `~/workspace/az03/448dcb2/` (repo `nad1011/indicators`,
  branch `feature/az03-native-mql5`, base `448dcb2c3352ffcc5b78669ec408926ad37cf142`).
- **Reviewer constraints honoured:** review only. No source file was edited
  (only this report and `CONTINUE-HERE-ROUND8.md` were written), no push/PR/merge,
  no Live, no production change, no guard weakening, no subagent spawned,
  no `gpt-6-astra`. No native suite was run on Linux and no native PASS is
  claimed anywhere in this report.
- **Method:** every stage report was read first, then each claim was re-checked
  against the code itself (file:line evidence below). Reports were treated as
  claims, not evidence. Remote blob comparison was done with the GitHub MCP
  (`get_file_contents` at ref `448dcb2`, `list_commits` on the branch); the
  local tree has no `.git`, so this is a blob comparison, not a `git diff`
  (see the limitation in §3).
- **Remote head re-confirmed:** `list_commits` on `feature/az03-native-mql5`
  returns tip `448dcb2c3352ffcc5b78669ec408926ad37cf142`
  ("fix: validate native quote activity and Windows rollout evidence",
  2026-10-30T01:28:56Z), parent `a4ec73e7e83b172a68e53aaea8ba5dc15d13e005`.

## Verdict: PASS at code-review level only

ROUND8's code changes are sound, fail-closed, and confined to the claimed
footprint. The one known stale caveat — Stage 5's "non-dict startup CLI
wording deferred" — is **closed, not deferred** (see §1): the fix worker wired
it, and this reviewer verified the wiring in code, in tests, and by direct
CLI runs. Nothing in this verdict is release certification, native acceptance,
or real Observe evidence. Task 15 is NOT complete in full, release
certification is still pending, and Live stays disabled.

## 1. Reconciliation of the known stale caveat: item (f) is CLOSED

**Stage 5's deferred wording is stale and must not propagate.** Three Stage 5
passages state (f) as still open:

- `docs/az03-mql5-ea.md:1418-1428` (P6 bullet: "CLI wording caveat (left to
  the migrate-script owner, NOT claimed here) … do not present the CLI
  message as already fixed");
- `round8-stage5-ceremony-observe-checklists.md`, P6 row ("CLI caveat: until
  the migrate-script owner wires `--observe-startup` … (deferred, see Stage 5
  report)");
- `round8-stage5-ceremony-observe-report.md` §3 (same deferral).

**Those passages are superseded by the fix stage.** Stage 6 did NOT edit the
guide or the checklist (review-only rule), so the stale wording still sits in
those two files. The ROUND8 handoff (`CONTINUE-HERE-ROUND8.md`) states (f) as
CLOSED and explicitly supersedes those passages; a future docs-only change
(no source change) should correct the two passages to match. Until that
docs-only correction lands, the handoff and the fix report govern, not the
Stage 5 P6 wording.

**Fix verified from code, not from the fix report:**

- `scripts/migrate_az03_native.py:28` imports `parse_observe_startup` from
  `az03_native.migration`; `:95-99` loads `--observe-startup` only through
  `parse_observe_startup(_bytes(args.observe_startup))`, with a comment
  stating artifact/broker loads stay on `_document` (`:90-91` confirm they do).
- `src/az03_native/migration.py:807-844` (`parse_observe_startup`) raises a
  procedure-named refusal for malformed JSON, duplicate keys, or any
  non-object JSON value, naming the actual type; `migration.py` itself was
  NOT changed by the fix stage (its blob differs from `448dcb2` only because
  of Stage 2, and the fix report's claim of "no migration.py line edited" is
  consistent with the Stage 2 + fix file sets).
- `_validate_observe_startup` (`migration.py:874-882`) already refuses a
  non-dict attestation with the procedure prefix plus the actual type, so the
  CLI and direct-API paths now agree.

**Fix verified empirically (Stage 6's own CLI runs, dummy artifact/broker
files, fresh home):** list `[1, 2]`, string `"not an object"`, and number `42`
startup files each gave exit 1, stdout containing
`refused: observe startup refused: … Observe startup self-attach procedure in
docs/az03-mql5-ea.md … startup attestation must be a JSON object, got list /
str / int`, stdout NOT containing `migration object required`, and an empty
home (0 files created, no handoff). The new CLI tests lock this in
(`tests/test_az03_native_observe_startup.py:269,305`; see §4).

**Residual (f) notes, neither a blocker:** the JSON-`null` parser message
still says `got NoneType` rather than `null` (cosmetic, carried over
deliberately because fixing it would require a `migration.py` change the fix
stage was told not to make); and the full valid-attestation staging claim
still needs a Windows run with the provisioned frozen reference, because on
Linux the dummy-artifact gate refuses after the startup gate passes (the fix
report says this honestly in its §3 scope note, and Stage 6 agrees).

## 2. Per-stage verdicts

| Stage | Verdict |
| --- | --- |
| Stage 1 — pull / verify | AGREE (see caveats) |
| Stage 2 — six ROUND6 follow-ups | AGREE, all six closed in code |
| Stage 2 review | AGREE |
| Stage 3 — P1 quote activity | AGREE |
| Stage 3 review | AGREE |
| Stage 4 — O1 | AGREE (INFORMATIONAL, no code change) |
| Stage 5 — ceremony / Observe preparation | AGREE as preparation only, EXCEPT the (f) deferral, which is superseded (see §1) |
| Fix stage — (f) CLI wiring + validator symmetry | AGREE |

### Stage 1 — AGREE

- 82-file closure: Stage 6 did not re-hash all 82, but re-verified the
  load-bearing counts independently: `suites.json` totals 3056;
  broker_sessions 110 = 34 + 75 + 1 (direct `AZAssert` counts, plus
  `AZ03Harness.mq5:168`); execution 214 = 197 + 17 (O1 range 315–359,
  counted by Stage 6: exactly 17). The 4 oversize vector files and 3 large
  summaries absent locally are consistent with the fetcher's 300 KB skip
  and were verified remotely in Stage 1; no local file contradicts them.
- Guard locations cited by Stage 1 re-checked in §5 below.
- Caveats carried forward, agreed: compile 0/0 cannot be re-proved from this
  tree (all 40 compile logs here are 127-byte fetcher placeholders, not
  logs); the frozen manifest constant
  `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a` is
  recorded-only (no `.tmp/` directory exists here); ZIP hashes are
  recorded-only. None of these is a Stage 1 error.

### Stage 2 — AGREE, all six items closed in code

- **(a) Activation reader, REFUSE — AGREE.**
  `src/az03_native/trust_record.py:638-643`: `type(stamp) is int and
  0 <= stamp <= observe_module.REVIEW_MAX_AGE_DAYS` (90, `observe.py:161`).
  `None`, missing, `True`, `"90"`, `90.0`, 91, 365, and negatives refuse;
  90/30/0 pass. Production CLI still stamps 90
  (`scripts/verify_az03_native_release.py:105`, no `review_max_age_days`
  argument — blob MATCH to `448dcb2`, so unchanged). `certify()` still
  stamps `None` for test callers (`certificate.py:553,812-828,1066` — blob
  MATCH, unchanged). Nit carried from the Stage 2 review, still open:
  no test covers stamp `-1` (the predicate covers it; a one-case addition
  would close it).
- **(b) Bare-string revoked IDs — AGREE.**
  `src/az03_native/observe.py:921-928`: collection-type check before any
  other review check except the review-object check; `key_id in revoked_set`
  only after validation (`:993-994`). Nit carried: `frozenset` is accepted
  by code but untested (code path identical via `set(...)`).
- **(c) Pin parser `AnnAssign` — AGREE.**
  `trust_record.py:176-189`: module-level `Assign` and `AnnAssign`
  (value not `None`) collected on identical terms; annotation-only returns
  `None` (`:190-191`); duplicate/non-dict/unpacking/non-string/empty-key
  forms fail closed (`:192-214`). Production pin still parses to `[]`.
- **(d) Lock-vs-import audit — AGREE, with the stated residual limitation.**
  Stage 6 reproduced it on the real tree:
  `verifier_third_party_imports(".") == ["cryptography"]` and
  `audit_verifier_dependencies(lock, ".")` passes. Lock file blob MATCH to
  `448dcb2` (unchanged, correctly). The audit is a reviewed-change-time
  process control, not a runtime gate — the Stage 2 review's residual gap
  stands: a trust record approved without running the audit test would not
  be caught by `check_activation_inputs()` itself. Recommendation (not a
  blocker, repeated): consider running the audit in the production
  verify-CLI trust path (real checkout only). Dynamic-import limitation
  (`import_module(variable)`, `__import__`) also stands, as documented.
- **(e) Startup-kind vs fenced state — AGREE, asymmetry justified.**
  `migration.py:725-763` (`_is_fenced_legacy_home`), `:765-805`
  (cross-check: exactly one refusal, fresh kind on a fenced home, naming
  the resume kind and forbidding deletion of handoff/halt/ledger files);
  `apply_observe` passes `home=` and runs the check last in validation,
  before fencing. `running_ea_migration` passing on both states is the
  guide's own definition (guide step 1 stop point and step 4), not a hole:
  fence state alone cannot distinguish first fence from resume for a
  running EA, and both cases still pass binding/freshness/artifact/broker
  gates. The guide wording for the asymmetry was applied by Stage 5.
- **(f) Non-dict startup wording — AGREE, now CLOSED via the fix stage.**
  Stage 2's owned-code fix (`migration.py:807-844,874-882`) verified as
  above; the CLI limitation documented by Stage 2 and its review is closed
  by the fix stage (see §1). Stage 2's report §6 and review §(f) were
  accurate at the time they were written; they are now historical, and the
  handoff must not quote them as current.

### Stage 2 review — AGREE

Line citations re-checked and correct (reader `:638-643`, policy
`observe.py:161`, certify default/stamp, verify-CLI call, revoked
`:921-928/:993-994`, AnnAssign `:176-189`, audit `:459-585`, fence
`:725-805`, parser/validator `:807-882`, migrate-script load at the time
`:90` with `_document`). Its "PASS with one documented limitation (f)" was
correct when written; that limitation is now closed by the fix stage, which
is exactly the closure path the review prescribed.

### Stage 3 — AGREE

- Native `SampleQuote` (`BrokerSessionsDriver.mqh:260-271`, blob MATCH to
  `448dcb2` — unchanged in ROUND8) jointly requires `quote_ready`, exact
  binding, `AZQuoteValid` (≤15 s, not future), active-day membership, and a
  distinct quote ID; records the quote epoch (`:269-270`); missing quotes
  close the day at 0 ticks; previous-day quotes cannot fill a new day.
  No native file was touched in ROUND8, so these are ROUND7 facts, still
  true of the current native closure.
- Gap G1 fix verified: `broker_driver.py:484-522` (`sample_quote` checks
  `quote_ready is not True` at `:495` and dict-level `False` at `:499`,
  then the joint gate, `note_tick` + `last_quote_id` only on success);
  `pump` passes `quote_ready` on all four paths (begin, same-day,
  stale-discard, rollover-finalize — Stage 6 read the full `pump` at
  `:524-582`, including the finalize-before-sample rollover path);
  `gated_pump` (`:584-625`) passes quote + flag instead of pre-filtering.
  The one behavioural delta vs pre-filtering is strictly stricter
  (account flag True but dict flag False now refuses). No gate order,
  bound, or tick rule changed.
- Both-bundle verification: runner `:517-527` (blob MATCH — unchanged) and
  validator `fixtures.py:232-260,398-405` (blob MATCH — unchanged) verified
  as described; the new owned test plus the fix stage's symmetry test close
  the remaining cells (see below).
- Registry unchanged: broker_sessions 110 re-counted by Stage 6; `suites.json`
  blob MATCH. **G3 limitation remains open and is NOT closed by this round:**
  the exact-15 s freshness boundary, a quote at exactly `active_day`, and a
  rollover Pump with `quote_ready=false` are covered by Python mirror tests
  only and are still labelled NOT RUN natively. The Windows lane must adopt
  the Stage 3 §8 proposals (and recount, 110 + added asserts) before any
  release claim repeats the ROUND7 native numbers for those branches.
  Stage 3's decision not to add un-run native asserts on Linux was correct.

### Stage 3 review — AGREE

Its discriminator reproduction, CR-stripped diff claims, OnTick/NoTick
analysis, and G3 judgement are all consistent with Stage 6's own reads.
Citation nits it recorded (single-line `AZQuoteValid`, `sample_quote`
`:484-522`, fixtures branch `:398/400-405`) are correct and do not affect
any verdict. Its §10 item 4 (the two symmetry cells) is now closed by the
fix stage's runner test, not by Stage 3 itself — the handoff states this
precisely.

### Stage 4 (O1) — AGREE, INFORMATIONAL, no code change

- Publication NOT moved: `Execution.mqh` single increment at `:536`
  (Stage 6 grep count: 1 occurrence of `m_reconciliation_sequence++`),
  after the conditional durable commit (`:531`), before post-commit
  returns (`:537-538`) and the TP-correction loop (`:539-542`).
  `Execution.mqh`, `Journal.mqh`, `Management.mqh`, `Readiness.mqh`,
  `ExecutionCases.mqh` are all blob MATCH to `448dcb2`, and Stage 1's
  ROUND7 change list does not include them — ROUND7 did not move
  publication either.
- 17 O1 asserts intact in `ExecutionCases.mqh:315-359` (Stage 6 count: 17),
  execution 214 = 197 + 17, total 3056 (recomputed from `suites.json`).
- Corrected mechanism confirmed: commit-before-amend
  (`Execution.mqh:331-336` append+commit before `:359` send), journal
  poison (`Journal.mqh:183-185,202-206`), management exact-target guard
  (`Management.mqh:168-169`, `be_position_changed`). NOT `manual_receipt`
  false, NOT the bot gate alone, NOT "settled" (absent from the Drive gate
  as Stage 4 states); `fresh_receipt` means sample receipted, not
  reconciliation succeeded. The O1 fault model is a refused write, not a
  torn partial write (separate `journal_corrupt` Load path) — Stage 4's
  warning against citing O1 as torn-write evidence is endorsed.
- Proposed hardenings P1 (Python pin looseness: `settled` absence,
  `fresh_receipt` set-on-failure, RefreshReadiness no-poison check) and P2
  (no native assert literally checks `be_position_changed` after O1
  failure) were NOT implemented in ROUND8. Both remain open, neither
  blocks the INFORMATIONAL verdict, and neither may be smuggled into a
  verification round without its own Windows re-evidence (P1: Python
  execution file; P2: execution suite + recount).
- Early-return caveat stands: `ExecutionCases.mqh:352` (`if(!loaded) return;`)
  means the Windows lane must confirm `case_count` 214, not merely the
  absence of failures — and must watch asserts 16–17 (recovered-session
  boundary re-samples).

### Stage 5 — AGREE as preparation only, with the (f) correction

- No ceremony performed, no EA attached, no migration committed, no key
  created or pinned, no guard changed: verified by the footprint (§3) —
  Stage 5 touched only `docs/az03-mql5-ea.md` (blob DIFFER, docs only) and
  two new docs. No `.py`/`.mqh`/`.mq5`/`.ps1`/`suites.json` blob differs
  on Stage 5's account.
- The three Stage 2 §8 doc proposals were applied as claimed (guide
  insertions at `:535` (a-note), `:870` (d-note), and the new Stage 5
  sections at `:1033,1244,1516`); the Stage 3 G3 native asserts were
  correctly NOT added (native blobs MATCH).
- DESIGN-ONLY activation status is stated correctly and completely: the
  production refusal and Tester-only `EffectiveLive` remain in force
  (§5), no activation evidence is installed in this round.
- **Exception:** the (f) deferral passages (§1) are stale. Stage 5's report
  §3 and checklist P6 were accurate when written (before the fix worker
  landed); they are not accurate now. The handoff supersedes them.
- Stage 5's evidence lists (§5a–5d of its report) are adopted into the
  ROUND8 handoff's outstanding list, with the (f) items removed from the
  "still owed" set and replaced by the Windows CLI re-run item in §6.

### Fix stage — AGREE, (f) CLOSED and symmetry cells CLOSED

- (f) wiring: verified in code and empirically (§1). Only
  `--observe-startup` changed; artifact/broker/clock loads stay on
  `_document`. `migration.py` untouched by this stage. New tests: 4 CLI
  tests in `test_az03_native_observe_startup.py` (3 parametrized non-dict
  + 1 valid gate-pass) and 1 runner symmetry test
  (`test_az03_native_runner.py:320`, both bundles × commit-tamper-with-
  updated-hash and manifest-deletion, with restore-and-revalidate).
  Stage 6 ran all of them PASS (§4).
- The fix report's honest scope note is endorsed: the valid-attestation
  CLI test proves gate-pass + later artifact-gate refusal on Linux, NOT a
  staged handoff (frozen reference absent). A Windows full staging check
  is still owed before any stronger claim.
- No validator change was needed or made (`fixtures.py` blob MATCH).

## 3. Changed-file footprint vs 448dcb2 (local blob SHA-1 vs remote blob SHA)

Local blob = SHA-1 over `blob <len>\0` + file bytes (the git blob hash the
MCP `get_file_contents` SHA field reports). Remote = MCP at ref `448dcb2`.

**Claimed-changed files — all differ from 448dcb2, none identical:**

| File | Local blob | Remote blob (`448dcb2`) | Result |
| --- | --- | --- | --- |
| `src/az03_native/trust_record.py` | `b68128ff…` | `c5d00994…` | DIFFER (Stage 2: a, c, d) |
| `src/az03_native/observe.py` | `51256762…` | `ba8d5640…` | DIFFER (Stage 2: b) |
| `src/az03_native/migration.py` | `f4e10602…` | `072c3a7a…` | DIFFER (Stage 2: e, f) |
| `tests/test_az03_native_stage2_followups.py` | `7690e8fb…` | (absent) | NEW (Stage 2, 40 tests) |
| `tests/test_az03_native_trust_record.py` | `9646a15f…` | `41d0ab11…` | DIFFER (Stage 2 helper stamp) |
| `src/az03_native/broker_driver.py` | `c78302e7…` | `2cf90146…` | DIFFER (Stage 3 G1) |
| `tests/test_az03_native_broker_driver.py` | `baff5c4a…` | `4358438d…` | DIFFER (Stage 3, 7 tests) |
| `scripts/migrate_az03_native.py` | `4cd4d9bc…` | `a55274cd…` | DIFFER (fix stage, (f) wiring) |
| `tests/test_az03_native_observe_startup.py` | `71a23b80…` | `3ea7a23d…` | DIFFER (fix stage, 4 tests) |
| `tests/test_az03_native_runner.py` | `ac51b418…` | `d56c4c8d…` | DIFFER (fix stage, 1 test) |
| `docs/az03-mql5-ea.md` | `7fd24c45…` | `ec788721…` | DIFFER (Stage 5 docs only) |

Full local blobs (first 8 hex shown above; complete values):
trust_record `b68128ff5c1002d14ac46c644257fc6a86a57868`,
observe `5125676244317f59e5bbc3a22695b29a3c005f19`,
migration `f4e10602f12d6f6d0be8fd8cc5b91b775a0ca727`,
stage2_followups `7690e8fb2adf8f2519f21598c137b9005b888560`,
trust_record test `9646a15fe8437e3cc2d713aad079eac97e41f403`,
broker_driver `c78302e70981535f00822e7a810c98148bc9c283`,
broker_driver test `baff5c4ae72211edb44cec499fcae117480b7d8a`,
migrate script `4cd4d9bc7ef2e53a190362c284c7b5e0ffdb8ff5`,
observe_startup test `71a23b8004f231883f4acefc06351f2b84b4cdb9`,
runner test `ac51b418b4707c23aad11a7783e9efa3f3df5aa9`,
EA guide `7fd24c45845f4c4a123d8aa33190942149f88fc9`.

**Claimed-unchanged files sampled — all MATCH exactly (no difference):**
`certificate.py` `cf25153a…`, `broker_sessions.py` `c83cbf8d…`,
`fixtures.py` `4ceb05ff…`, `verify_az03_native_release.py` `2344fc28…`,
`test_az03_mql5.ps1` `fdaa5ddab…` (SHA-256 `b7e9edc8…`, the ROUND7 CRLF
value), `compare_az03_native.py` `4130061d…`,
`BrokerSessionsDriver.mqh` `ab07681b…`, `BrokerSessions.mqh` `12c470a9…`
(SHA-256 `2c0f95fc…`, the ROUND6 writer value),
`Controller.mqh` `1603e107…`, `Execution.mqh` `5ff6f3c3…`,
`ExecutionCases.mqh` `f73a36f0…`, `BrokerSessionsDriverCases.mqh`
`14838722…`, `BrokerSessionsCases.mqh` `f0b6175a…`,
`suites.json` `989c473f…` (SHA-256 `3d9a90b2…`, the ROUND7 closure hash),
`AZ03Harness.mq5` `382e381b…`, `az03-verifier-dependencies.json`
`e8fc29df…` (lock unchanged, correctly).

**No claimed-changed file is identical to `448dcb2`, and no sampled
claimed-unchanged file differs.** New files in this tree (absent at
`448dcb2`, confirmed for the sampled ones by MCP "does not exist"):
all `round8-stage*.md` reports/reviews/checklists, and (by this stage)
`CONTINUE-HERE-ROUND8.md` + this report.

**Limitation (stated, not hidden):** without a `.git` directory, Stage 6
cannot prove by diff that NO other file changed. The evidence for
confinement is: (1) all 11 claimed-changed files differ and all 16 sampled
claimed-unchanged files match, including every native, runner, validator,
certificate, and lock file the stages claimed to leave alone; (2) a
repo-wide grep for `ROUND8` markers in `src/`, `mt5/`, `scripts/`,
`contracts/` hits only the claimed Python files
(`broker_driver.py:489`, `migration.py:766`, `observe.py:906`,
`trust_record.py:157,520,616`, plus the test files). The pushing agent
MUST still run a real `git diff` against `448dcb2` on a proper checkout
before any push — that is the final footprint confirmation, and this
report does not substitute for it.

## 4. Stage 6's own test lanes (Linux)

Venvs: shared `~/workspace/az03/.venv` (pytest 9.1.1, `cryptography
50.0.2`, numpy 2.5.4, pandas 3.1.0) and `/tmp/az03-venv` (pytest 9.2.0,
`cryptography 50.0.2`, NO numpy/pandas). `PYTHONDONTWRITEBYTECODE=1`,
`-p no:cacheprovider`; `/tmp/pytest-of-root` was removed before and
between runs (`/tmp` is a 512 MiB tmpfs; it ended at 72 MiB used / 441 MiB
free after cleanup). No test was edited to skip around a gap.

### (a) Full Python WITHOUT extra PYTHONPATH (ROUND7-style invocation)

Both venvs fail at **collection**, before any test runs — an import-path
gap, not a code failure:

- With `/tmp/az03-venv`: **interrupted: 16 errors, 2 skipped, 0 passed.**
- With the shared venv: **interrupted: 12 errors, 2 skipped, 0 passed**
  (fewer, because the shared venv supplies numpy/pandas for some
  collectors; the remaining 12 are the same research-module chain).

Cause (both): `ModuleNotFoundError: No module named
'test_h1_m5_structure'` (11 files) and `'test_h1_m5_account'` (1 file).
`tests/test_h1_m5_structure.py` is a research test module that exists in
the full repo but was NOT fetched into this tree (fetcher allowlist:
native/mt5 patterns only). `pyproject.toml` sets pytest
`pythonpath = ["src"]`, which does not put `tests/` on the import path
for these cross-test imports, and ROUND7's Windows run had the full
checkout. **The (a) result therefore does not disprove anything about
ROUND8 code; it proves this Linux tree cannot run the full suite
without the missing research modules.** It must not be quoted as a
Python failure of ROUND8.

### (b) Full Python WITH the project's normal PYTHONPATH (`src:tests:scripts`)

Strict (b) — no ignores — also interrupts at collection for the same
missing-module reason (16 errors with `/tmp/az03-venv`). To obtain a
meaningful count, Stage 6 ran (b) again excluding exactly those 16
uncollectable files (listed in §4's note below). Results:

- **Shared venv, 16 uncollectable files ignored:
  98 failed, 635 passed, 33 skipped, 17 errors** (783 collected).
- `/tmp/az03-venv`, same ignores:
  **145 failed, 581 passed, 33 skipped, 24 errors** — the delta vs the
  shared venv is numpy/pandas missing in `/tmp/az03-venv` (e.g. all
  `test_az03_mt5_feed_stability.py` failures trace to
  `src/indicators/domain.py` importing pandas, and daily-evidence
  failures to `research_search.py` importing numpy). Use the shared-venv
  figure as the Linux figure; the `/tmp/az03-venv` figure is shown only
  to explain the venv difference.

**Failure-cause audit for the shared-venv (b) run (98 failed / 17 errors,
by file):** migration_strict 37, observe 17, migration_native 8,
mt5_readiness 7, stage4_signed_review 4, runner 4, service_contracts 3,
h1 3, state 2, stage3_identity 2, order_block 2, ifvg 2, timepack 1,
migration 1, management 1, execution 1, contracts 1, broker_sessions 1,
daily_evidence 1; errors: installer 7, migration_receipt 8, strategy 2.
Every sampled traceback falls in one of four pre-existing environmental
categories, and **no failure's traceback reaches a ROUND8-changed line**
(the only `migration.py` lines appearing are `:99` `_bytes` and `:362`
`build_migration` reference loading — pre-existing code, not Stage 2's
`:725+` additions):

1. **Missing provisioned frozen reference** (dominant):
   `.tmp/az03-native-reference-final/manifest.json` absent — `ValueError:
   missing or oversized migration input` / `FileNotFoundError` on that
   path. Covers migration_strict/observe/migration_native/receipt/
   strategy/stage4_signed_review/stage3_identity/broker_sessions-certify/
   migration-CLI cases. Never to be "fixed" by faking a reference.
2. **Missing `powershell` on Linux** (runner 4, execution 1,
   service_contracts 3 — the provisioner/invoker tests shell out to
   PowerShell).
3. **Missing unfetched research/state-vector modules**:
   `test_h1_m5_structure` (readiness 7, daily_evidence 1, via the
   `test_az03_mt5_execution` import chain),
   `az03_native_state_vectors` (h1/ifvg/order_block/state/timepack),
   `az03_native_management_vectors` (management 1),
   `az03_native_contract_vectors` (contracts 1).
4. **Fetch-scope / tree gaps, same family as (3).**

**Zero failures in any ROUND8-owned test file in the full (b) run**
(no FAILED line names `stage2_followups`, `trust_record`,
`stage4_hardening`, `observe_startup`, or `broker_driver`).

Excluded-as-uncollectable files (16, both (a) and strict (b)):
`test_az03_mt5_account_reconnect`, `clock_recovery`, `closed_trade`,
`execution`, `manual_be`, `price_risk`, `risk`, `runtime`, `safety`,
`state`, `strategy`, `telegram`, `telegram_browser`, `volume_recovery`,
`web_service`, and `test_az03_native_send_exclusion` (all under `tests/`).

### ROUND8-owned scopes (shared venv, `PYTHONPATH=src:tests:scripts`)

| Scope | Result |
| --- | --- |
| `test_az03_native_stage2_followups.py` | 40 passed |
| `test_az03_native_trust_record.py` | 23 passed |
| `test_az03_native_stage4_hardening.py` | 16 passed |
| `test_az03_native_observe_startup.py` | 29 passed (25 pre-existing + 4 fix-stage) |
| `test_az03_native_broker_driver.py` | 58 passed |
| `test_az03_native_broker_sessions.py` | 20 passed, 1 failed (pre-existing frozen-reference certify case, Stage 3's known failure) |
| `test_az03_native_execution.py` | 9 passed, 1 failed (pre-existing `powershell` absence), 1 skipped (all 3 O1 tests pass) |
| Runner: symmetry test + pre-existing both-bundle test | 2 passed |
| **Combined owned run** | **197 passed, 2 failed (both pre-existing environmental), 1 skipped** |

These reproduce every stage's claimed owned-scope total, with the
composition change the fix stage implies (observe_startup 25 → 29, so
the Stage 2 scope is now 108, not 104: 40 + 23 + 16 + 29).

### Ruff (scoped, project selection E/F/I/UP/B, ruff 0.17.3)

`ruff check` on all 10 ROUND8-changed Python files
(`trust_record.py`, `observe.py`, `migration.py`, `broker_driver.py`,
`migrate_az03_native.py`, `stage2_followups`, `trust_record` test,
`broker_driver` test, `observe_startup` test, `runner` test):
**all checks passed.** `ruff format` was not applied (project does not
enforce it).

### Whitespace / line-ending check

- No trailing-whitespace line in any ROUND8-changed file; every changed
  file ends with a newline.
- `.mqh`/`.ps1`/`suites.json` cannot have a whitespace-only ROUND8 diff:
  their blobs MATCH `448dcb2` exactly, so their ROUND7 CRLF state is
  preserved (Driver 380 CRLF, Controller 606 CRLF, runner PS1 582 CRLF,
  `suites.json` 78 CRLF).
- `broker_driver.py` is all-CRLF locally (625 CRLF, 0 LF), but the remote
  `448dcb2` text fetched via MCP is already CRLF — the LF→CRLF flip for
  this file predates ROUND8 (a ROUND7 flip, consistent with Stage 1
  Finding F7 for the other flipped files). It is NOT a Stage 3
  whitespace change. All other ROUND8-changed Python files and the EA
  guide are LF.
- Consequence: raw bytes must still be used for every hash check;
  normalising line endings would break closure hashes, as Stage 1 warned.

## 5. Guard / parameter audit (file:line evidence)

| Guard / parameter | Evidence | Result |
| --- | --- | --- |
| Tester-only `EffectiveLive` | `Controller.mqh:127-141`: `MQL_TESTER && AZ03-Test/ root && verified activation && …` (blob MATCH) | INTACT |
| `InstallActivationEvidence` production refusal | `Controller.mqh:388-391`: `release_producer_unavailable`, "effective Observe retained" (blob MATCH) | INTACT |
| `live_activation_allowed` exactly `status == "passed"` | `certificate.py:1073` (blob MATCH) | INTACT |
| Activation reader also requires `live_activation_allowed is True` (exact) | `trust_record.py:634-636` | INTACT, plus new age policy (a) |
| Production trust pin EMPTY | `observe.py:154`: `TRUSTED_REVIEW_KEYS = MappingProxyType({})`; no other production pin definition in `src/az03_native/*.py`; no fixture key created or pinned in ROUND8 (test keys only via `monkeypatch` in Stage 2 tests, and `fixture-key-1` appears in Stage 5 docs only as a key that must never be used) | EMPTY |
| No Telegram/installer gate in `certificate.py` | `certificate.py:12-13,819`: both state installer/Telegram are out-of-band release-record checks, not `certify()` gates (blob MATCH) | NO GATE |
| No strict-schema field added | Stage 2's `review_max_age_days` is a certificate-*output* audit field (`certificate.py:1066`); strict schema paths (`certificate.py:220,282,289,311`) untouched (blob MATCH) | NO FIELD ADDED |
| TP 2.25R | `Risk.mqh:50`: `target=entry+(buy ? 1 : -1)*2.25*…` (unchanged file family; Stage 2/3/fix touch no `mt5/` file) | UNCHANGED |
| Price risk near-not-over USD 100 | `Risk.mqh:38,43,80`: `MathMin(100.0/per_lot,…)`, refuse over `100.00000001` | UNCHANGED |
| Sweep-rejection BE | `Management.mqh:28`: rejection test with `-0.25*position.original_atr` | UNCHANGED |
| Management exact-target guard | `Management.mqh:168-169`: `be_position_changed`, "exact original owned position required" | UNCHANGED |
| One-fill regions / structural SL | No ROUND8-changed file touches strategy, sizing, or region logic (footprint §3); Stage 2/3/fix reports' parameter statements verified by file scope | UNCHANGED |
| Frozen reference constant | `certificate.py:49`, `migration.py:44`, `test_az03_mql5.ps1:321-322`: `84796537…d328330a` (all three blob MATCH except `migration.py`, whose Stage 2 change does not touch `:44`) | UNCHANGED VALUE, not recomputable here (no `.tmp/`) |
| Private binding / credential / journal content in ROUND8-changed files | Grep of the 11 changed files for password/secret/token material and for the ROUND7 fixture nonce: only hits are (i) `migration.py:337`, a pre-existing validator regex naming `token|password|secret` field names (it *refuses* such fields, it does not contain a value), and (ii) Stage 2 test fixture keys generated in-test via `cryptography` (`stage2-key-1`, labelled TEST FIXTURE). No real binding JSON, credential, or journal content was added. | CLEAN |
| TEST FIXTURE labelling | Stage 2 test file header (labelled, all keys/records/attestations/trees), broker_driver test header (`:3`, bundles labelled TEST FIXTURE), observe_startup test header (`:12`, attestations labelled TEST FIXTURE). Nit: the runner symmetry test's docstring does not literally say TEST FIXTURE (it builds synthetic bundles via the `write_sessions` helper and never claims real evidence) — wording nit, not a blocker. | LABELLED (1 nit) |

## 6. What ROUND7 evidence is invalidated, and what remains valid (precise)

- **Invalidated for the changed closure — full Python on Windows must
  re-run on the frozen source before any release claim repeats a Python
  figure.** ROUND7's 2611 passed / 22 skipped / 0 failed was run on the
  `448dcb2` closure. ROUND8 changed `trust_record.py`, `observe.py`,
  `migration.py`, `broker_driver.py`, `migrate_az03_native.py`, and five
  test files, so that figure proves nothing about the ROUND8 closure.
  Stage 6's Linux figures (§4) are environmental-scope figures, not a
  substitute.
- **Native evidence NOT invalidated by ROUND8's changes, on the evidence
  available here:** no `.mqh`, `.mq5`, `suites.json`, or runner file
  changed (all sampled blobs MATCH `448dcb2`), so the ROUND7 native
  evidence — 19 suites, 3056 assertions, broker_sessions 110, execution
  214, compile 0/0, build 6283, replay 129092/0 — still describes the
  current native closure. Two qualifications, both stated plainly:
  (a) this is blob-match + marker evidence from a `.git`-less tree; the
  pushing agent's `git diff` is the final confirmation (§3 limitation);
  (b) any Windows lane that hashes the *verifier* scope or the frozen
  source as a whole must use the NEW hashes (§3), not the ROUND7 ones —
  the native closure is unchanged, the overall source tree is not.
- **Stage 3 changed no native files; Stages 2/4/5 and the fix stage
  changed Python/docs/scripts only.** Stage 4 changed nothing at all.
  That is why the native-evidence statement above holds, and why no
  native re-run is owed *because of ROUND8's changes* (as opposed to the
  pre-existing Windows-lane items in §7, which are owed for other
  reasons: G3 boundary asserts, execution 214 confirmation, and the
  changed-closure Python re-run).
- **Stage 5's fence demo, replay, and fixture bundles remain what they
  were:** synthetic/Tester evidence, not real Observe, not MT5 liveness,
  not `committed_native`. Nothing in ROUND8 upgrades them.

## 7. Complete outstanding list (nothing below is claimed done)

1. **Windows lane on the NEW (ROUND8) closure:** full Python suite on the
   frozen source (ROUND7's 2611/22/0 does not carry over); trust/review/
   startup test files; verify-CLI trust path including a `None`-stamped
   certificate through `--trust-record` exiting 1 with the review-age
   reason; a CLI run with a non-dict startup file asserting the §1
   procedure message and no handoff created; and, with the reference
   provisioned, a full valid apply-observe CLI staging check (the
   stronger claim behind the fix stage's gate-pass test).
2. **Windows fence demo with valid staging** on the new closure (the
   ROUND7 demo proves the old closure only).
3. **Broker_sessions 110 recount IF native asserts are ever added:**
   if the Windows lane adopts the Stage 3 G3 boundary asserts (exact-15 s
   counting quote; rollover Pump with `quote_ready=false` finalizing a
   0-tick day), recount `BrokerSessionsDriverCases.mqh`, update
   `suites.json` `broker_sessions` `case_count` by exactly the added
   count (110 + added), and re-run the broker_sessions suite on Windows.
   Until then those branches are Python-mirror-only, NOT RUN natively.
4. **Execution 214 confirmation on Windows:** compile + Tester run,
   `case_count` 214 with 0 failed (count, not just absence of failures,
   because of the `:352` early-return caveat); watch asserts 16–17
   (recovered-session boundary re-samples).
5. **Real Observe-first driver run:** at least 2 full server trading days
   plus 1 rollover plus 1 accepted setup, same broker, production driver,
   evaluated against the same Observe identity/server epoch. Fixture
   ticks/heartbeats do not count; gaps and missing-tick edges keep their
   refusals (no adapter 1800 s loosening, no backfill).
6. **Trust ceremony + activation reader:** reviewer identity via an
   independent channel, second-channel fingerprint, out-of-bundle
   decision, pin landed in reviewed source, fresh trust record over the
   FINAL FROZEN tree only, `cryptography ==50.0.2` + lock-vs-import audit
   run on that tree before approval, stale-copy refusal demonstrated on
   revocation. Pin is still EMPTY. The native activation reader/integration
   remains DESIGN-ONLY; replacing `release_producer_unavailable` or
   qualifying Tester-only `EffectiveLive` is a separately reviewed and
   approved change, not part of this round.
7. **User MT5 `committed_native`:** operator-reviewed startup/import and
   the user's own explicit commit in MT5. Attestation is an operator
   declaration, not MT5 liveness proof; import/commit/Panel gates apply.
8. **Real monitor, real installer (preview/apply on the bound home), and
   real Telegram — only with separate permission for Telegram.** None is
   proved by `certify()` exit 0, and none is claimed here.
9. **Signed final review** on the frozen release by a trusted reviewer,
   and a **separate Live decision** by the user only after all gates above.
10. **Docs-only corrections (no source change):** fix the two stale (f)
    passages (§1: EA guide `:1418-1428`, checklist P6 row) to state (f)
    CLOSED; optionally add the Stage 2 review nits (negative-stamp `-1`
    case, `frozenset` revocation case), the Stage 4 P1 Python pin
    hardenings (Python-only), and the runner symmetry test's TEST FIXTURE
    wording. Stage 4 P2 (a native `be_position_changed` assert) only in a
    round that regenerates Windows execution evidence anyway.
11. **Pushing agent's `git diff` against `448dcb2`** on a proper checkout
    before any push, confirming the §3 footprint (this tree has no `.git`).

**Stated plainly, as required: Task 15 is NOT complete in full. Release
certification is still pending. Live is disabled. O1 remains INFORMATIONAL.**

## 8. Files written by this stage

| File | Change |
| --- | --- |
| `docs/handoffs/2026-10-28-az03-native/continuation/round8-stage6-whole-branch-final-review-report.md` | This report. |
| `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND8.md` | ROUND8 handoff for the next machine. |

No other file was written or modified by Stage 6. Test-run caches
(`__pycache__`, `.pytest_cache`) were suppressed
(`PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider`); `/tmp/pytest-of-root`
was removed between runs.
