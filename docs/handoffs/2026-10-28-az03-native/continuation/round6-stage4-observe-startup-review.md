# ROUND6 Stage 4 — Observe startup fence REVIEW (independent reviewer)

- **Reviewer role:** Stage 4 REVIEWER, a different agent from the Stage 4
  implementer. This review verifies from code; it does not trust the
  implementer report.
- **Tree reviewed:** `~/workspace/az03/d226a27/` (ROUND5 head `d226a27`,
  branch `feature/az03-native-mql5`, repo `nad1011/indicators`). Local
  work only.
- **Reviewer constraints honoured:** no push, no PR, no merge, no Live,
  no MT5/MetaEditor/PowerShell use on this Linux VM, no native suite
  rerun, no skipped native test marked PASS, no private binding,
  credential, account journal, terminal, or `.superpowers` content
  copied or included, no `gpt-6-astra` used.
- **Verdict: PASS.** No blocker was found. No code was fixed by the
  reviewer because no fix was required; the observations in §10 are
  non-blocking follow-ups, not blockers.
- **What PASS means here:** the fence, the H1/H2 hardening, the
  procedure doc, and the untouched guards were verified in code and
  by the tests the reviewer ran (§9). It is NOT a release
  certificate, NOT Task 15 complete, and NOT Windows/MT5 evidence.
  `release_certified` stays false and Live stays disabled. Stage 4
  may proceed to Stage 5/6 subject to the Windows/user steps still
  owed in §11 — those steps are unchanged from the implementer
  report §7 and are not waived by this PASS.

## Scope and method

Read in full before judging: the implementer report
`docs/handoffs/2026-10-28-az03-native/continuation/round6-stage4-observe-startup-report.md`,
plus `src/az03_native/migration.py` (fence), `scripts/migrate_az03_native.py`
(CLI), `docs/az03-mql5-ea.md` (procedure, Steps 5/6, Task 14),
`src/az03_native/certificate.py` (H1), `src/az03_native/trust_record.py`
(H2), `tests/test_az03_native_observe_startup.py`,
`tests/test_az03_native_stage4_hardening.py`, and the updated
migration strict/native/receipt tests. Native gate claims were
checked against `mt5/Include/AZ03/Observe.mqh`,
`mt5/Include/AZ03/Migration.mqh`, `mt5/Include/AZ03/Controller.mqh`,
and `mt5/Experts/AZ03.mq5`.

Limitation of this review: this extracted tree contains no `.git`
directory, so the pre-stage code could not be diffed against a
parent commit. The "no fence existed before" claim (§1) was
therefore verified structurally — single production caller,
fence as the first statement of `apply_observe`, installer text,
native gates — rather than by a diff. That structural check is
conclusive about the current code paths, but a diff-based
confirmation remains a Windows-lane/normal-checkout courtesy check,
not a blocker.

## 1. Fence audit — CONFIRMED: no fence existed; the new fence is first

- **Pre-existing structure (verified in current code, consistent
  with the report):** the only production caller of `apply_observe`
  is `scripts/migrate_az03_native.py:94`; no `.ps1` installer and no
  native file calls `apply-observe` (only a comment in
  `mt5/Include/AZ03/Migration.mqh` mentions it). The installer
  (`scripts/install_az03_native.ps1`) states only "No chart/service
  attachment, AlgoTrading change, process control or Live
  authorization" and "Production files installed and hashes
  verified. Observe; no chart/service attachment or AlgoTrading
  change" — file copying only, so it cannot have been the fence.
- **Native gates are real but unreachable from the offline script
  (verified):** `mt5/Include/AZ03/Observe.mqh:156` `Gate()` requires
  `state.migration.phase == "committed_native"` with positive
  commit sequence/generation, so a pre-import attached EA is
  running-but-waiting, not collecting; `Migration.mqh` import
  requires Observe mode and a flat fresh native state, and Panel
  commit requires a prior Observe import plus flat inventory. None
  of these gates executes inside the offline Python script, so none
  could stop `apply-observe` itself from fencing a fresh-install
  legacy home. The report's characterisation is accurate.
- **New fence ordering (verified, `migration.py:809-834`):**
  `apply_observe` computes `effective_now`, extracts the artifact
  binding, and calls `_validate_observe_startup` at line 823
  BEFORE `verify_migration`, BEFORE the `home == source_home`
  check, BEFORE the `az03_mt5.ownership` / `az03_mt5.state`
  imports (lines 831-832), and BEFORE `ProcessLock` /
  `native_cutover_guard` / `ownership_guard` (line 834). A refusal
  therefore cannot fence, stage, change config, or depend on the
  `az03_mt5` import chain (which needs `numpy`, absent here).
  The startup test that monkeypatches `native_cutover_guard` to
  raise if entered confirms the guard is never reached on refusal.
- **Every call, including resumes:** `observe_startup` defaults to
  `None` and is validated unconditionally at the top of every
  `apply_observe` call; there is no resume/crash path that skips
  it, and no other production function fences (the only other
  fencing-adjacent entry, `native_cutover_guard` used directly in
  tests, stages bytes but is not the `apply-observe` fence path
  and is not exposed by any production script). The updated
  strict/native/receipt tests all pass `observe_startup=startup()`
  on every `apply_observe` call (grep-verified).

## 2. Attestation strictness — CONFIRMED, every rule in code and tests

`_validate_observe_startup` (`migration.py:725-807`) and the
constants at lines 33-44:

| Rule | Code | Test |
| --- | --- | --- |
| Exact 7-field set `{schema, binding, mode, observe_running, startup_kind, confirmed_utc, procedure_ref}`; any missing/unknown field refuses | `set(startup) != {...}` (line ~760) | 18-case parametrised test incl. `extra="undeclared"`, popped `mode`/`startup_kind`/`confirmed_utc` |
| Schema exactly `az03-observe-startup-v1` | line 770 | wrong-schema case |
| Mode exactly `Observe` (case-sensitive) | line ~774 | `Live` and `observe` cases |
| `observe_running` exactly `True` (`is not True` refuses) | line ~776 | truthy `1`, `False`, `"yes"` cases |
| `startup_kind` only `fresh_install_self_attach` or `running_ea_migration` | `OBSERVE_STARTUP_KINDS`, line 778 | `fresh_install`, `""`, `running`, `ambiguous` cases |
| Binding equal to artifact binding, canonically (`_binding` normalises int login/magic to decimal strings, rejects non-decimal/empty fields) | lines 785-795 | login-change and server-change cases |
| `procedure_ref` exactly `docs/az03-mql5-ea.md: Observe startup self-attach procedure` | line 772 | `some other procedure` case |
| `confirmed_utc` tz-aware ISO 8601, not future, not older than 1 hour; exactly 1 hour passes (`>` not `>=`), +1s refuses | lines 797-805, `OBSERVE_STARTUP_MAX_AGE = timedelta(hours=1)` | future, stale +1s, exact-boundary-pass cases |
| Every refusal names the startup procedure | prefix at lines 749-755, prepended to every branch message | missing/non-object test asserts both `Observe startup self-attach procedure` and `docs/az03-mql5-ea.md` in the message |
| Missing attestation refuses with the full procedure message, exit 1 (CLI) | CLI `--observe-startup` deliberately NOT argparse-required (`migrate_az03_native.py:42-50`); `None` passed through to the validator; `except (ValueError, OSError, RuntimeError)` prints `refused: ...` and returns 1 | CLI test: no-startup run returns nonzero, stdout contains `observe startup refused` + procedure name, no `migration-handoff.json` created; malformed (mode `Live`) file likewise refuses; valid file passes the startup gate and refuses only on the later dummy-artifact gate |

**Bypass hunt — none found:**

- Unknown fields: refused by the exact set check. Extra modes:
  refused. Stale reuse across bindings: refused by the canonical
  binding comparison. Missing-attestation proceed path: none —
  the only production caller passes `None` when the option is
  absent, and `None` refuses first. A non-dict startup JSON
  (e.g. a list) refuses via the shared `_document` reader
  ("migration object required") with exit 1 — the message is
  generic rather than the procedure message in that one malformed
  shape, but it is still a refusal, never a proceed path
  (non-blocking note, §10).
- Same-binding reuse within the 1-hour window (including across
  different artifacts of the same binding) is possible by design:
  the attestation attests that the bound EA is running, not a
  particular artifact, and the artifact gate still verifies each
  artifact independently. A resume legitimately needs a fresh
  attestation per call, and the code cannot distinguish a
  re-written file from a reused file inside the window except by
  timestamp — the same epistemic limit as the broker envelope.
  This is documented behaviour, not a bypass.

## 3. Honest limitation — CONFIRMED, and it is an ACCEPTED DESIGN LIMIT, not a blocker

- Stated in code: `migration.py` module header (lines 33-44) and
  the `_validate_observe_startup` docstring both state the fence
  proves only that a fresh, binding-bound attestation naming the
  reviewed procedure was supplied, that an offline script cannot
  query MT5, and that a fabricated attestation is possible for a
  dishonest operator "exactly as a fabricated broker envelope is".
- Stated in docs: the EA guide procedure step 4 repeats the same
  limitation verbatim in substance, and the test file header
  repeats it for fixtures.
- Downstream gates still apply after the fence (verified, §1):
  broker-envelope verification, native Observe-mode import, and
  the user-only Panel `committed_native` commit, plus the native
  `Gate()` committed-state requirement before any collection.
- **Judgement — accepted design limit:** an offline script cannot
  obtain MT5 liveness without becoming an MT5-connected tool,
  which would be a larger, separately authorised change. What the
  fence enforces — ordering (no fencing before an explicit,
  fresh, binding-bound startup statement) and explicitness (the
  operator must name the reviewed procedure) — is exactly the gap
  that existed, and it is the same trust model the migration
  already uses for broker envelopes. A dishonest operator was
  already able to fabricate an envelope; the fence does not
  worsen that, and it removes the accidental-ordering failure
  mode. Not a blocker.

## 4. Procedure doc — CONFIRMED, complete and consistent, no auto-attach

New section "Observe startup self-attach procedure (fresh install)"
(`docs/az03-mql5-ea.md`, between Step 5 and Step 6), verified
against the task checklist:

- **Prerequisites, in order:** Steps 0-1 done (verified terminal/
  data, installed EA files with hashes re-checked, installing ≠
  attaching); Step 5 `inspect` + `prepare` done, explicitly NOT
  `apply-observe`; config/build/reference/migration identity
  agreeing in every leg, including the frozen reference hash
  `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`
  (matches `migration.py: REFERENCE_SHA256`); operator logged in
  to the exact account/server on a NAS100 chart.
- **Stop point:** legacy home must NOT yet be fenced
  (`config.json` not naming `handoff_pending`, no
  `migration-handoff.json` for the artifact); an already-fenced
  home resumes only with a fresh `running_ea_migration`
  attestation, never by deleting handoff/halt/ledger files.
- **Manual MT5 self-attach only:** Navigator attach of the
  installed AZ03 EA to the bound NAS100 chart, `BoundServer` /
  `BoundLogin` / `AZ03Magic` exactly per binding, with the
  explicit warning not to leave magic at its default unless it
  is the binding's magic. Cross-checked against
  `mt5/Experts/AZ03.mq5:6-17`: inputs are exactly those three,
  symbol is hardcoded `NAS100`, and `INIT_FAILED` fires on a
  non-NAS100 chart, empty server, non-decimal login, or
  server/login mismatch. No step instructs a script attach;
  the section states "No script in this repository attaches the
  EA, changes AlgoTrading, commits a migration, or sends
  anything".
- **Post-attach verification (all must pass):** Experts/Journal
  startup success, no `INIT_FAILED`; Panel/health effective
  Observe (never Live, never an entry request); owner held for
  the bound directory; account snapshot connected/complete with
  binding equal to the artifact binding; no open position /
  pending order / amendment, no halt or unclear execution; and
  the explicit "running, not collecting" distinction (Timer
  alive, writer `waiting` until Step 6 import +
  `committed_native`; absence of records is not a failure and
  must never be backfilled).
- **Attestation only after those checks:** step 4 is headed
  "only now", gives the exact 7-field JSON (verified identical
  to the fence's field set and procedure_ref constant), keeps
  the file with the migration evidence and never inside a
  bundle, and covers the already-running-EA variant (same
  step-3 checks re-run/re-confirmed, no re-attach to satisfy
  the fence).
- **Then apply, then MT5-only import and user-only commit:**
  step 5 runs Step 5 `apply-observe` with `--observe-startup`,
  then Step 6: user in MT5 only imports in Observe mode and
  explicitly confirms `committed_native`; no script performs
  the commit and `finalize-observe` only mirrors it.
- **Stop conditions (all present):** halt; unclear/unreconciled
  execution; any open position/pending order/amendment; wrong
  account/server/symbol/magic; expired evidence (clock proof,
  daily evidence, or attestation >1 hour); changed artifact or
  installed-file hash; any binding/build/config/reference/
  migration identity mismatch; `INIT_FAILED` or non-Observe
  Panel state; any attach beyond the one approved Observe
  attach; any AlgoTrading/Live change; any Telegram send; any
  evaluation or demo order; any demo/evaluation ownership
  mixing. On a stop: preserve all evidence and halt/ledger
  files, leave the EA in effective Observe (or the legacy home
  unfenced), resolve before retrying, never delete/close/relabel
  to pass.
- **Consistency with Steps 0-9:** Step 5's command block now
  shows `--observe-startup` and the fence-refusal note; the
  Step 6 prerequisite is rewritten to point at the new section
  instead of the old "does not authorize attachment" wording;
  the Task 14 Migration section notes the Stage 4 fence. The
  provisioning header's "never attaches a chart" rule is
  preserved as the general rule with the procedure as the
  single reviewed exception — see the minor wording note in
  §10 about the whole-sequence stop-condition sentence, which
  still reads literally as "any step that would require
  attaching a chart" and should gain the same "beyond the one
  approved Observe attach" qualifier in a later doc touch-up.
  That qualifier already exists inside the procedure's own stop
  list, so this is a consistency nit, not a contradiction that
  creates an unsafe step.

## 5. H1 — CONFIRMED: stamped, default unchanged, no schema field

- `certificate.py:1066` outputs `"review_max_age_days":
  review_max_age_days`, with a comment that `None` means the age
  rule was disabled for this certificate and must never be
  presented as a 90-day certificate.
- Default unchanged: `certify(..., review_max_age_days=
  REVIEW_MAX_AGE_DAYS)` (`certificate.py:553`), and
  `REVIEW_MAX_AGE_DAYS = 90` (`observe.py:161`).
- Production path: `scripts/verify_az03_native_release.py:91-94`
  calls `certify(*inputs, revoked_review_key_ids=tuple(...))`
  and passes no `review_max_age_days`, so a production
  certificate stamps 90.
- `None` stamps `None` (cannot be mistaken for 90 because the
  value itself is `None`, and the comment says so explicitly);
  explicit 30 stamps 30. All three are covered by hardening
  tests, which the reviewer ran and which passed (§9).
- No strict-schema field added: grep for `review_max_age_days`
  in `contracts/az03-native-v1.schema.json` returns nothing;
  the stamp is a certificate-output audit field, and
  `check_activation_inputs` still reads only `status` /
  `live_activation_allowed` from the certificate. (The schema
  does contain a pre-existing, unrelated `startup_server`
  field — that is not the attestation and was not added by
  this stage.)
- Deliberate non-change noted and accepted: the activation
  reader was NOT made to refuse a stamped `None`. That stays
  within the task's "stamp or drop" choice and avoids breaking
  activation-reader tests that use minimal certificate dicts;
  a `None` certificate can only arise from a non-production
  caller, since the production script never passes `None`.

## 6. H2 — CONFIRMED: AST parsing, cross-checks, fixture compatibility

- `trust_record.py: parse_review_key_ids_from_source` (line
  ~141): `ast.parse` of module-level `TRUSTED_REVIEW_KEYS`
  only; accepts a plain dict literal or
  `MappingProxyType({...})` (the production form); returns
  sorted string keys, `None` when no such assignment exists,
  and raises `ValueError` (fail-closed) on multiple
  assignments, a non-dict value, dict unpacking, a non-string
  key, an empty key, or a duplicate key. Only keys are read;
  reviewer identities and public keys are never used.
- `tree_review_key_ids` (line ~200) parses the verifier-root
  tree's `src/az03_native/observe.py`, returning `None` when
  absent or assignment-free. `build_trust_record` (line ~221)
  refuses when a parseable tree pin disagrees with the
  imported pin and records the tree pin when present.
  `verify_trust_record` (line ~250) refuses when the record
  or the imported pin disagrees with a parseable tree pin,
  in addition to all previous file-hash, aggregate, and
  imported-pin checks.
- **Real tree check (verified by the reviewer-run test):** the
  real tree parses to `[]`, matching the empty production pin
  (`observe.py:154` `TRUSTED_REVIEW_KEYS =
  MappingProxyType({})`), and `current_review_key_ids()` is
  `[]`. No fixture/test key is pinned in any
  `src/az03_native/*.py`.
- **Dummy-tree fixture behaviour preserved:** fixture trees
  with dummy `observe.py` text (no assignment) return `None`
  and fall back to the imported-pin check exactly as before;
  no existing trust-record test was changed, and all 22
  trust-record tests passed in the reviewer's run (§9).
  The decisive tamper test passes: a record edited to match
  a changed imported pin but not the tree pin fails verify,
  with a reason naming `observe.py`.
- **Carried items — genuinely out of scope, not CLI bypasses:**
  - `revoked_key_ids` string-type tightening: the production
    caller passes `tuple(args.revoked_review_key_id)` — a
    tuple of strings from argparse — so the bare-string
    substring risk (`key_id in revoked_key_ids`,
    `observe.py:973`) is not reachable from the CLI/production
    path; only a direct API caller passing a bare string
    could hit it. Small, safe follow-up, not a blocker.
  - Lock-vs-imports audit: `compute_verifier_files` hashes
    every `.py` under `src/az03_native/`, so an unlisted new
    verifier import is still hashed as a verifier file and
    cannot silently ride an old trust record. A process rule,
    not a bypass.
  - Parser scope note (§10): an `AnnAssign` form
    (`TRUSTED_REVIEW_KEYS: dict = {...}`) is not an `Assign`
    node and would parse as `None` (assignment-free fallback).
    The production form is a plain `Assign` and is covered,
    and the file-hash check still binds a tree to its record
    on verify; only building a record from a mismatched
    import/tree pair where the tree pin uses that exotic form
    would slip the cross-check. Minor hardening follow-up,
    not a blocker.

## 7. Guards / parameters untouched — CONFIRMED by grep and reading

- `EffectiveLive` Tester-only: `Controller.mqh` requires
  `MQLInfoInteger(MQL_TESTER) && StringFind(m_root,
  "AZ03-Test/")==0` plus verified activation, binding,
  build/reference, owner generation, expiry, `requested_mode
  == "Live"`, confirmed, runtime-ready, connected, not
  poisoned.
- `InstallActivationEvidence` production refusal:
  `Controller.mqh` Tester + `AZ03-Test/` required, else
  `release_producer_unavailable`.
- `live_activation_allowed` exactly `status == "passed"`:
  `certificate.py:1073`, with the comment that it is still
  not an activation and the native Tester-only guard still
  refuses production Live on its own.
- Production trust pin EMPTY: `observe.py:154`
  `MappingProxyType({})`.
- No Telegram/installer gate in `certificate.py`: grep finds
  only docstring/comment lines (header lines 12-13, comment
  line 819); there is no Telegram code path, and `certify()`
  exit 0 does NOT verify Telegram or installer runs.
- No schema field added (§5); no strategy change: no strategy,
  execution, or management file is in the stage's changed
  list, and the fence/H1/H2 changes touch only migration,
  certificate, trust_record, the migrate script, the EA guide,
  and tests.
- `suites.json` unchanged: reviewer recomputed the total from
  `mt5/Tests/AZ03/suites.json` — 19 suites, `broker_sessions`
  92, total 3021, matching the report (services 272,
  migration 33, per the ROUND5 correction).

## 8. Tests actually run by the reviewer (Linux, Python only)

Environment: `/tmp/az03-venv` (pytest 9.2.0), `/tmp/pytest-of-root`
cleaned before each run, `PYTHONPATH=src:tests:scripts`, tree
root as working directory. No native suite was run (no
PowerShell, no MT5/MetaEditor on this VM); no skipped native
test is marked PASS anywhere in this review.

- **Two new files, run by the reviewer: 41 passed, 0 failed.**
  `tests/test_az03_native_observe_startup.py` (25: both kinds
  pass; 18 parametrised refusal cases; missing/non-object
  refusal naming the procedure; future/stale refusal and the
  exact-1-hour boundary passing; apply-level refusal before
  fencing with a guard monkeypatched to fail if entered;
  valid-startup refusal on the later artifact gate with the
  startup message absent; CLI refusal without the option;
  CLI malformed-file refusal and valid-file gate passage)
  + `tests/test_az03_native_stage4_hardening.py` (16: H1
  stamps 90 / None / 30; H2 parsing empty/dict/MappingProxyType/
  sorted, no-assignment `None`, 6 unparseable forms,
  build mismatch refusal + agreement success, verify
  import-change and record-vs-tree failure, dummy-tree
  behaviour unchanged, real-tree `[]` agreement).
  The implementer's claimed 25 + 16 counts are exactly
  reproduced.
- **Trust-record + migration scopes, run by the reviewer:
  45 failed, 31 passed, 8 errors.** The 31 passed decompose
  as 22 trust-record tests + 9 migration-scope tests, so the
  migration strict/native/receipt scopes alone are
  **45 failed / 9 passed / 8 errors — exactly matching the
  implementer's claim**. Every sampled failure traces to the
  pre-existing environmental gap, not the fence: the
  `book`/`build` fixture fails reading the provisioned
  reference at `.tmp/az03-native-reference-final/manifest.json`
  ("missing or oversized migration input") before any
  `apply_observe` call is reached; receipt errors are
  fixture-setup errors in `build()`; one strict test fails
  only because its expected `bounds` error is pre-empted by
  the same missing-reference error. A grep over the
  migration-scope run output finds zero occurrences of
  "observe startup refused" — no failure names the fence.
- **Three named environmental failures, spot-checked by the
  reviewer and reproduced:** `test_certify_observe_passed_
  broker_absent_is_pending_with_valid_manifest` and
  `test_cli_prepare_requires_real_reference_and_preserves_
  config` fail on the missing `.tmp/` reference, and
  `test_finalize_cannot_create_or_authorize_commit_receipt`
  fails on the `az03_mt5` import chain requiring `numpy`
  (`ModuleNotFoundError`, `src/indicators/research_search.py:
  16`), which is not installed in `/tmp/az03-venv`. All three
  are environmental and pre-existing, not caused by Stage 4.
  (A whole-`tests/` sweep was not used for this spot check:
  it hits unrelated collection errors in other files; the
  three tests were run by naming their two containing files.)
- **Implementer's touched-scope claim (127 passed / 1 skipped /
  3 failed) — plausible but NOT fully re-run by the reviewer.**
  The reviewer re-ran the two new files, the trust-record
  file, the three migration scope files, and the three named
  environmental failures, and every count that overlaps the
  implementer's claim matches exactly. The full 127-test
  touched set (which also includes broker_driver,
  observe_writer, broker_sessions, and migration CLI scopes)
  was not re-run in full; the Windows lane must still re-run
  the full suite on the final frozen source (§11 step 5)
  before any release claim.
- **Lint, run by the reviewer:** `ruff check` passes on all
  nine changed Python files (migration, certificate,
  trust_record, migrate script, both new test files, and the
  three updated migration test files); `ruff format --check`
  passes on the two new test files.

## 9. Blockers — NONE (nothing fixed by the reviewer)

No fence bypass, no attestation reuse across bindings, no
missing-attestation proceed path, no auto-attach instruction,
no loosened guard, and no added schema field was found, so
there was nothing small-and-safe to fix and no open blocker
to report with a file:line. The reviewer made no code changes;
the only file written by this review is this review document
itself.

## 10. Non-blocking observations (follow-ups, not conditions of PASS)

1. **Kind vs. fenced state is not cross-checked in code.**
   Either kind passes regardless of whether the legacy home is
   already fenced: a `fresh_install_self_attach` attestation is
   accepted on a resume, and a `running_ea_migration`
   attestation on a fresh install. The doc prescribes the
   correct kind for each case, and the substantive conditions
   (EA-running statement, binding, freshness, procedure) are
   still enforced, so this does not create a proceed path for
   a non-running EA beyond the already-accepted fabrication
   limit (§3). A later stage could enforce kind-vs-state, but
   it would need to define the resume state precisely first.
2. **Whole-sequence stop-condition wording.** The EA guide's
   whole-sequence stop list still says, literally, "any step
   that would require attaching a chart" stops the sequence,
   while the new procedure authorises exactly one Observe
   attach. The procedure's own stop list already carries the
   correct qualifier ("beyond this one approved Observe
   attach"); the whole-sequence sentence should gain the same
   qualifier in a later doc touch-up so a literal reader is
   not confused. No unsafe step results from the current
   wording, because the specific procedure governs its scope.
3. **CLI non-dict startup JSON message.** A startup file
   containing a JSON list (not an object) refuses with the
   generic `_document` message ("migration object required")
   rather than the full procedure message. It still refuses
   with exit 1; only the message differs. A later stage could
   route non-object startup files through the procedure
   prefix for consistency.
4. **H2 parser form coverage.** `parse_review_key_ids_from_
   source` covers `Assign` forms only; an `AnnAssign` pin in
   a tree would fall back to the assignment-free path (§6).
   Production uses the plain `Assign` form, so this is a
   hardening note, not a gap in the production check.
5. **Carried items (unchanged, still owed as follow-ups, not
   blockers):** `revoked_key_ids` bare-string tightening and
   the lock-vs-imports process audit (§6); Stage 2 F5/F6;
   the EA guide Step 8 broker-driver wording, which predates
   the Stage 2 production driver.

## 11. Windows / user steps still owed (unchanged — PASS does not waive these)

1. Re-run the migration scopes with the provisioned reference
   (`.tmp/az03-native-reference-final/`) and a venv including
   `numpy`: `test_az03_native_migration_strict.py`,
   `test_az03_native_migration_native.py`,
   `test_az03_native_migration_receipt.py`,
   `test_az03_native_migration.py`. The Linux environmental
   failures in §8 must be resolved by provisioning, not by
   editing tests. In particular, the crash-after-fence resume
   test and the every-owner-interruption test must pass with
   a fresh attestation on every resumed `apply_observe` call.
2. Windows end-to-end fence demonstration: on a fresh install,
   run `apply-observe` WITHOUT `--observe-startup` and confirm
   it refuses before fencing (legacy `config.json` unchanged,
   no `migration-handoff.json`) with the startup-procedure
   message; then complete the EA guide self-attach procedure
   (manual MT5 attach, step-3 checks), write the attestation,
   and re-run with `--observe-startup` and confirm it stages;
   then confirm Step 6 import + user-only `committed_native`
   still work unchanged, and that a stale (>1 hour)
   attestation refuses on re-run.
3. `scripts/test_az03_mql5.ps1 -Suite broker_sessions` — must
   still compile 0 errors / 0 warnings and report **92 cases,
   0 failed** (no-regression check; no native change in this
   stage).
4. `scripts/test_az03_mql5.ps1 -Suite controller` — must still
   pass.
5. Full Python suite on the final frozen source (including the
   two new Stage 4 files, trust-record, driver,
   broker_sessions, observe_writer, certificate, runner,
   stage3_identity, stage4_signed_review); resolve any
   90-day review-age failure with a fresh signed review, never
   by disabling the rule or back-dating a review; confirm
   production certificates stamp `review_max_age_days: 90`.
6. Real Observe-first run, overnight check, gap/restart check,
   and Timer-cadence tick check (at least 2 full server
   trading days + 1 rollover + 1 accepted setup on the real
   broker), with the new startup procedure followed and its
   attestation retained with the migration evidence before
   that run's `apply-observe`.
7. Windows activation trust run and user ceremony (trust record
   over the final frozen verifier tree, verified independently
   by a second channel, `cryptography==50.0.2`,
   `--trust-record` + `--approved-verifier-source-sha256` run
   confirming exit 0 with `activation_trust: passed`,
   stale-copy refusal, `not_checked` labelling for
   certificate-only runs; ceremony steps 1-7 by the
   user/reviewer before any pin exists in production). The H2
   tree cross-check must be confirmed on that lane with a
   real pinned tree, not only fixture trees.
8. After 1-7, a separate reviewer re-reviews this review, the
   fence, the H1/H2 changes, and the Windows evidence before
   any handoff claims Task 15 progress beyond "Observe startup
   fence + procedure + H1/H2 code and fixture tests complete,
   Windows evidence and user ceremony pending".
   `release_certified` stays false and Live stays disabled
   throughout.

## Reviewer conclusion

Stage 4 is **PASS**. The fence closes the exact gap it was asked
to close, with strict, fail-closed, first-in-order enforcement
and no bypass found; H1 and H2 are implemented and tested as
claimed; the procedure doc is complete, manual-only, and
consistent with Steps 0-9; and every guard, parameter, and
schema boundary checked is untouched. Stage 4 may proceed to
Stage 5/6, with the Windows/user evidence in §11 still owed
before any release or Task 15 progress claim.
