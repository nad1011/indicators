# ROUND6 Stage 4 — Observe startup completion (IMPLEMENTER report)

- **Tree:** `~/workspace/az03/d226a27/` (ROUND5 head `d226a27e1a5978f381e1af2803358462c8fe24cc`,
  branch `feature/az03-native-mql5`, repo `nad1011/indicators`). Local work only.
- **No push, no PR, no merge. No Live, no AlgoTrading change by any script, no production EA
  install/attach by any script (documenting the operator's manual self-attach steps is not
  auto-attach), no MT5 migration commit by script, no cutover, no real Telegram send, no
  evaluation orders, no demo/evaluation ownership mixing, no halt/ledger deletion, no
  strategy parameter change, no redoing Tasks 1–12, no financial research.** No private
  binding, credential, account journal, terminal, or `.superpowers` content was copied.
  No `gpt-6-astra` was used.
- **This is NOT a release certificate and NOT Task 15 complete.** `release_certified` stays
  false, Live stays disabled, EffectiveLive stays Tester-only, `InstallActivationEvidence`
  still refuses production with `release_producer_unavailable`, and the production trust
  pin stays EMPTY. Native code in this stage is unchanged; the new fence is Python, and
  **no native suite was run on Linux** (no PowerShell, no MT5/MetaEditor on this VM).
  No skipped native test is marked PASS anywhere in this report. All test evidence below
  is labelled TEST FIXTURE where it uses fixtures; no fake/synthetic Observe evidence is
  presented as real.

## 1. Fence audit — a fence did NOT exist; one was implemented

### What the code actually did before this stage

- `scripts/migrate_az03_native.py` (before): `apply-observe` took only `--home`, `--artifact`,
  and `--broker`. There was no startup parameter, no startup check, and no message pointing
  at a startup procedure.
- `src/az03_native/migration.py::apply_observe` (before, at the old line ~707): the only
  gates before fencing were `verify_migration(artifact, broker)` (artifact hash/projection/
  broker envelope: flat, connected, complete history, no positions/orders/amendments, no
  halt, fresh broker snapshot), `home == artifact["source_home"]`, the bound staged root,
  and the legacy owner being `python` or `handoff_pending`. Nothing checked whether an
  Observe EA was running, whether a startup had been separately authorized, or whether
  this was a fresh install versus a running-EA migration.
- `scripts/install_az03_native.ps1:5,150,188-189`: the installer only copies validated
  bytes. It states "No chart/service attachment, AlgoTrading change, process control or
  Live authorization" and "Production files installed and hashes verified. Observe; no
  chart/service attachment or AlgoTrading change." It therefore cannot be the fence: it
  never runs `apply-observe` and never attaches anything.
- Native side, audited and unchanged: `mt5/Include/AZ03/Observe.mqh:142` `Gate()` requires,
  among other things, `state.migration.phase == "committed_native"` (`:156`), so an EA
  attached before import is *running but waiting* (Timer alive, Panel Observe, no records
  yet) — that is the correct pre-import state, not a failure. `Observe.mqh:113`
  `Identity()` and `:232` `Open()` likewise require the committed receipt pair, so
  collection cannot start before import + user commit. `mt5/Include/AZ03/Migration.mqh:210`
  requires Observe mode for import and `:294` for Panel commit. None of these native gates
  is reachable from the offline Python script, and none of them stops `apply-observe`
  itself from fencing a fresh-install legacy home.
- `docs/az03-mql5-ea.md` Step 6 prerequisite (before) told the operator to "stop before
  Step 5" on a fresh install and said "This document does not authorize attachment or
  AlgoTrading" — a prose instruction only, with no code behind it. An operator who ran
  `apply-observe` first (the order Step 5's command block literally listed) would fence
  the legacy owner and then wait for an undocumented startup step — exactly the gap this
  stage was asked to close.

**Conclusion: a code fence was NEEDED, and it was implemented in the migrate script /
migration library (which owns `apply-observe`), not in the installer (which owns only
file copying and would duplicate the fence in PowerShell, untestable on Linux).**

### The fence as implemented (new code)

- `src/az03_native/migration.py:33-44`: `OBSERVE_STARTUP_SCHEMA = "az03-observe-startup-v1"`,
  `OBSERVE_STARTUP_PROCEDURE_REF = "docs/az03-mql5-ea.md: Observe startup self-attach procedure"`,
  `OBSERVE_STARTUP_KINDS = ("fresh_install_self_attach", "running_ea_migration")`,
  `OBSERVE_STARTUP_MAX_AGE = timedelta(hours=1)`.
- `src/az03_native/migration.py:725` `_validate_observe_startup()`: strict, fail-closed,
  checked **before** any fencing, staging, config change, broker re-verification, or the
  `az03_mt5` ownership/state imports (so a startup refusal never depends on that import
  chain — this ordering also makes the fence tests runnable on Linux without numpy, see §5).
  It refuses on: no attestation; a non-object; any missing/unknown field (exact field set
  `{schema, binding, mode, observe_running, startup_kind, confirmed_utc, procedure_ref}`);
  wrong schema; a `procedure_ref` that does not name the reviewed procedure; mode other
  than exactly `Observe`; `observe_running` that is not exactly `True` (a truthy `1` or
  `"yes"` refuses); a `startup_kind` other than the two named kinds (anything else,
  including a missing kind, is ambiguous and refuses); a binding differing from the
  artifact binding; or a `confirmed_utc` that is future or older than 1 hour (boundary:
  exactly 1 hour old passes, 1 hour + 1 second refuses). Every refusal message starts
  `observe startup refused: no running Observe EA is established; stop before
  apply-observe, complete the Observe startup self-attach procedure in
  docs/az03-mql5-ea.md, and supply a fresh --observe-startup attestation...`.
- `src/az03_native/migration.py:809` `apply_observe(..., observe_startup=None)`: the
  attestation is required on **every** call, including an idempotent resume after an
  interrupted fence. A call without a fresh attestation refuses before anything changes.
- `scripts/migrate_az03_native.py`: new `--observe-startup` option. It is deliberately
  NOT an argparse-required option, so a missing attestation refuses with the full
  procedure message (exit 1, `refused: ...`), not a terse argparse usage error. The
  script loads the attestation file with the same strict `_document` reader as the
  artifact/broker inputs and passes it to `apply_observe`.
- Honest limitation, stated in the code docstring and in the EA guide, not hidden:
  an offline script cannot query MT5, so this fence proves a fresh, binding-bound
  attestation naming the reviewed procedure was supplied — it does **not** by itself
  prove MT5 liveness. A fabricated attestation is possible for a dishonest operator,
  exactly as a fabricated broker envelope is; the broker-envelope, native import, and
  user-only Panel commit gates still apply, and the attestation file must be retained
  with the migration evidence for review. What the fence does enforce, and what was
  missing before, is ordering and explicitness: the script can no longer fence a legacy
  home by accident or by following Step 5's command order without the startup step.

## 2. Operator self-attach procedure (new docs)

- Location: `docs/az03-mql5-ea.md`, new section "Observe startup self-attach procedure
  (fresh install)" (inserted between Step 5 and Step 6), plus cross-references from the
  Step 5 `apply-observe` command (now shows `--observe-startup '<startup attestation JSON>'`
  and the fence-refusal note), the Step 6 prerequisite (rewritten to point at the new
  section instead of saying the document does not authorize attachment), and the Task 14
  Migration section (now notes the Stage 4 fence).
- Prerequisites (verified before the attach, in order): Steps 0–1 done (verified terminal/
  data, validated EA files installed with hashes re-checked — installing is not attaching);
  Step 5 `inspect` + `prepare` done but **not** `apply-observe` (the artifact is the
  reviewed Observe import package); confirmed config/build/reference/migration identity
  agreeing in every leg (binding as decimal-string login/magic, build hash, frozen
  reference hash `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`,
  prepared artifact hash); operator logged in to the exact account/server on a NAS100
  chart (the EA itself `INIT_FAILED`s on any other chart/binding, per
  `mt5/Experts/AZ03.mq5` inputs `BoundServer`/`BoundLogin`/`AZ03Magic`).
- Exact operator steps, in order: (1) **Stop point** — confirm the legacy home is NOT
  yet fenced (`config.json` does not name `handoff_pending`, no `migration-handoff.json`
  for this artifact); if it is already fenced, resume only with a fresh
  `running_ea_migration` attestation, never by deleting handoff/halt/ledger files.
  (2) **Self-attach Observe, in MT5 only** — attach the installed AZ03 EA to the bound
  NAS100 chart, setting `BoundServer`/`BoundLogin`/`AZ03Magic` exactly to the binding
  (do not leave magic at its default unless that default is the binding's magic), no
  other chart/symbol/account/EA/service. (3) **Verification checks after attach, all
  must pass** — Experts/Journal show startup success, no `INIT_FAILED`; Panel/health
  shows effective Observe (never Live, never an entry request); owner held for the
  bound directory; account snapshot connected/complete with binding equal to the
  artifact binding; no open position/pending order/amendment, no halt/unclear execution;
  and the explicit "running, not collecting" distinction: the Observe writer stays
  `waiting` until Step 6 import + `committed_native`, so no records are expected yet and
  their absence must never be backfilled. (4) **Write the attestation, only now** —
  a local JSON file kept with the migration evidence (never inside a bundle) with
  exactly the seven fence fields, `startup_kind` `fresh_install_self_attach` (or
  `running_ea_migration` for an already-running EA, with the same step-3 checks
  re-run and re-confirmed, and no re-attach performed to satisfy the fence), and a
  `confirmed_utc` no older than 1 hour at `apply-observe` time. (5) **Then import,
  then user-only commit** — run Step 5 `apply-observe` with `--observe-startup`, then
  Step 6: the user, in MT5 only, imports in Observe mode and explicitly confirms
  `committed_native`; no script performs that commit, and `finalize-observe` only
  mirrors it afterwards.
- Stop conditions (refuse, keep everything, stay in Observe): halt, unclear or
  unreconciled execution, any open position/pending order/amendment, wrong
  account/server/symbol/magic, expired evidence (clock proof, daily evidence, or a
  startup attestation older than 1 hour), a changed artifact or installed-file hash,
  any binding/build/config/reference/migration identity mismatch, an `INIT_FAILED` or
  non-Observe Panel state, anything needing a chart attach beyond this one approved
  Observe attach, anything needing an AlgoTrading or Live change, anything needing a
  Telegram send, any evaluation or demo order, or any demo/evaluation ownership mixing.
  When a stop condition fires, preserve all evidence and halt/ledger files, leave the
  EA in effective Observe (or, if never attached, leave the legacy home unfenced), and
  resolve before retrying — never delete, close, or relabel anything to pass.
- Scope boundary, stated explicitly in the section: no script in this repository
  attaches the EA, changes AlgoTrading, commits a migration, or sends anything; the
  only attach this document authorizes is the manual Observe attach in that procedure.
  If the EA does not run, the operator stops; any AlgoTrading change is a separate
  operator authorization outside this section, not a step of it. (This keeps the
  whole-sequence stop condition "enabling AlgoTrading/Live" intact while giving the
  fresh-install operator the separately reviewed procedure Step 6 previously only
  pointed at.)

## 3. Files changed

| File | Change |
| --- | --- |
| `src/az03_native/migration.py` | Startup attestation constants, `_validate_observe_startup()`, `apply_observe(..., observe_startup=None)` with the fence first (before verification, fencing, and the `az03_mt5` imports; the in-guard re-verification now uses the same effective time). No existing gate, broker check, or fencing behaviour was loosened; the only behaviour change is the new required attestation. |
| `scripts/migrate_az03_native.py` | `--observe-startup` option for `apply-observe`, loaded with `_document`, passed to `apply_observe`; docstring notes the fence. |
| `docs/az03-mql5-ea.md` | New Observe startup self-attach procedure (§2); Step 5 command + fence note; Step 6 prerequisite rewritten to cross-reference it; Task 14 section notes the Stage 4 fence. No other section rewritten (Step 8's pre-Stage-2 broker-driver wording is left as-is; see §7). |
| `tests/test_az03_native_observe_startup.py` | **New.** 25 fence cases (§5). |
| `tests/test_az03_native_stage4_hardening.py` | **New.** 16 H1/H2 cases (§4). |
| `tests/test_az03_native_migration_strict.py` | New `startup()` TEST FIXTURE helper; all 8 existing `apply_observe` calls now pass `observe_startup=startup()`. No assertion logic changed. |
| `tests/test_az03_native_migration_native.py` | Imports `startup`; all 3 existing `apply_observe` calls pass it. |
| `tests/test_az03_native_migration_receipt.py` | Imports `startup`; the committed-fixture `apply_observe` call passes it. |
| `src/az03_native/certificate.py` | H1 stamp (§4). No gate, default, or schema change. |
| `src/az03_native/trust_record.py` | H2 tree-pin cross-check (§4). No gate loosened. |

Files deliberately **not** changed: every guard in §6, `contracts/az03-native-v1.schema.json`
(no new strict-schema field), `scripts/install_az03_native.ps1` (it owns file copying only;
the fence belongs to the migrate script — see §1), every strategy/execution/management
file, and every native `.mqh` file (no native behaviour change was needed: the native
import/commit gates already require Observe mode and `committed_native`).

## 4. Stage 3 review hardening — H1 and H2, both implemented and tested

### H1: `certify()` max-age None affordance — STAMPED, default unchanged

- Choice made: **stamp, not drop.** Dropping `None` from `certify()` would break the
  pre-existing `evaluate_review(max_age_days=None)` affordance that older tests rely on,
  and the task allowed either option. Stamping makes a `None` certificate auditable
  without silently changing the 90-day default.
- `src/az03_native/certificate.py:1066`: the certificate output now carries
  `"review_max_age_days": review_max_age_days` (with a comment explaining that `None`
  means the age rule was disabled for this certificate and must never be presented as a
  90-day certificate). `certify()`'s default is still `REVIEW_MAX_AGE_DAYS = 90`
  (`certificate.py:553`), and the production verify script passes no
  `review_max_age_days`, so a production certificate stamps 90. No field was added to
  the strict release schema: the stamp is a certificate-output audit field, not a
  bundle field, and `check_activation_inputs` reads only `status`/`live_activation_allowed`
  from the certificate (its contract is unchanged). A follow-up reviewer may choose to
  make the activation reader refuse a stamped `None`; this stage deliberately did not,
  to stay within the task's "either ... or" and to avoid breaking the existing
  activation-reader tests that use minimal certificate dicts.
- Tests (in `test_az03_native_stage4_hardening.py`): default stamps 90; explicit `None`
  stamps `None`; explicit 30 stamps 30.

### H2: trust-record key ids from the imported module — HARDENED in code

- `src/az03_native/trust_record.py:141` `parse_review_key_ids_from_source(text)`: AST
  parse of `observe.py` source text, module-level `TRUSTED_REVIEW_KEYS` only, accepting
  a plain dict literal or `MappingProxyType({...})` (the production form), returning
  sorted string keys, `None` when no such assignment exists, and raising `ValueError`
  (fail closed) on multiple assignments, a non-dict value, dict unpacking, or a
  non-string/empty/duplicate key. Only keys are read; reviewer identities and public
  keys in the source are never used.
- `src/az03_native/trust_record.py:200` `tree_review_key_ids(root)`: parses the
  verifier-root tree's `src/az03_native/observe.py` (returns `None` when absent or
  assignment-free).
- `build_trust_record()` (`:221`) now refuses when a parseable tree pin disagrees with
  the imported pin, and records the tree pin when present; `verify_trust_record()`
  (`:250`) now refuses when the record or the imported pin disagrees with a parseable
  tree pin, in addition to all previous checks. This closes the Stage 3 review §1c
  divergence cleanly: in the normal production layout the imported module IS the
  tree's `observe.py`, so the two must agree, and a mismatched import/tree pair can no
  longer silently bind the imported key list to the tree's file hashes.
- Fixture compatibility, preserved deliberately and tested: existing fixture verifier
  trees use dummy `observe.py` text with no pin assignment, so `tree_review_key_ids`
  returns `None` and the imported-pin check still applies exactly as before — no
  existing trust-record test was changed, and all 22 pass (§5). The remaining
  mitigation for an assignment-free tree is unchanged: ceremony step 5 recomputes the
  pinned fingerprint from the landed source text (documented in the new function's
  docstring and in §7). The real production tree parses to `[]`, agreeing with the
  empty imported production pin (tested in `test_real_tree_pin_parses_and_matches_empty_production_pin`).
- Tests (in `test_az03_native_stage4_hardening.py`): empty/dict/MappingProxyType
  parsing and sorting; no-assignment `None`; six unparseable forms failing closed;
  build refusal on tree/import mismatch and build success on agreement; verify
  failure on import change after build and, decisively, verify failure when the
  record is tampered to match the changed imported pin but not the tree pin (only
  the tree cross-check catches that case); dummy-tree imported-pin behaviour unchanged.

### Not done (carried, not dropped)

- `revoked_key_ids` type tightening (Stage 3 review §3 minor note: a bare string would
  substring-match): NOT changed in this stage. The task's secondary list named only H1
  and H2, and the production caller passes a tuple built from `--revoked-review-key-id`,
  so this is not reachable from the CLI. It remains a small, safe follow-up for a later
  stage, not a blocker.
- Lock-vs-imports audit for future verifier imports (Stage 3 review §2): NOT added;
  an unlisted new import is still hashed as a verifier file, so it cannot silently ride
  an old trust record. Carried as a process rule, as before.

## 5. Tests actually run (Linux, Python only)

Environment: the existing `/tmp/az03-venv` (pytest 9.2.0, `cryptography 50.0.2` — the
pinned version); `/tmp/pytest-of-root` cleaned before each run because `/tmp` is a
512 MiB tmpfs; command from the tree root with `PYTHONPATH=src:tests:scripts`. No
native suite was run.

- **New startup fence file: 25 passed, 0 failed.**
  (`tests/test_az03_native_observe_startup.py`: both kinds pass; 18 ambiguous/mismatched
  attestation mutations refuse with the procedure message; missing/non-object refusal
  naming the procedure; future/stale refusal and the exact-1-hour boundary passing;
  apply-level refusal before fencing (guard monkeypatched to fail if entered, no
  handoff/config written); apply with a valid startup refusing on the later artifact
  gate (startup message absent, nothing fenced); CLI refusal without `--observe-startup`,
  CLI refusal on a malformed startup file, and CLI passage past the startup gate with
  a valid file.)
- **New hardening file: 16 passed, 0 failed.**
  (`tests/test_az03_native_stage4_hardening.py`: H1 stamps 90 / None / 30; H2 parsing
  empty/dict/MappingProxyType/sorted, no-assignment `None`, 6 unparseable forms,
  build tree/import mismatch refusal + agreement success, verify import-change and
  record-vs-tree failure, dummy-tree behaviour unchanged, real-tree `[]` agreement.)
- **Touched scopes together (startup, hardening, trust_record, broker_driver,
  observe_writer, broker_sessions, migration CLI): 127 passed, 1 skipped, 3 failed.**
  The 3 failures are pre-existing and environmental, not caused by this stage, each
  sampled and traced:
  1. `test_certify_observe_passed_broker_absent_is_pending_with_valid_manifest` — asserts
     the provisioned frozen reference at `.tmp/az03-native-reference-final/manifest.json`,
     absent locally (Stage 1 §3/§7: `.tmp/` is provisioned per machine, never committed).
  2. `test_cli_prepare_requires_real_reference_and_preserves_config` — same missing
     `.tmp/` reference, in `build_migration` before any Stage 4 code is reached.
  3. `test_finalize_cannot_create_or_authorize_commit_receipt` — the `az03_mt5` import
     chain requires `numpy`, which is not installed in `/tmp/az03-venv`
     (`src/indicators/research_search.py:16: ModuleNotFoundError: No module named 'numpy'`);
     this predates Stage 4 (finalize imports the same chain) and is unrelated to the
     startup fence — notably, the new fence tests were designed so startup refusals
     fire before that import chain, and they pass in this same venv.
- **Migration strict/native/receipt scopes (with the Stage 4 `startup()` updates):
  45 failed, 9 passed, 8 errors.** Every sampled failure/error traces to the same
  pre-existing `.tmp/` gap: the `book`/`build` fixture fails reading the provisioned
  reference before any `apply_observe` call is reached (receipt errors are fixture-setup
  errors in `build()`). No failure in these scopes names the startup fence, and the
  strict file's own baseline before this stage was already 37 failed / 7 passed on the
  same gap. On a Windows lane with the reference provisioned, these scopes must be
  re-run with the new `startup()` calls and must pass before any release claim; see §7.
- **Lint:** `ruff check` passes on all changed Python files (migration, certificate,
  trust_record, migrate script, both new test files, and the three updated migration
  test files); `ruff format --check` passes on the two new test files. Whole-file
  `ruff format` was deliberately NOT applied to pre-existing files (they already
  differ from the current formatter in untouched regions); only the lines this stage
  lengthened were wrapped by hand, and the import-merge fixes in the two updated test
  files are the only import changes.
- **MQL syntax sanity:** no native file was changed in this stage, so no new MQL
  balance check was needed. The EA guide's EA-input claims (NAS100 chart, `BoundServer`/
  `BoundLogin`/`AZ03Magic`) were checked against `mt5/Experts/AZ03.mq5` source, not
  against a running terminal.

## 6. Guards verified untouched (grep)

- Controller `EffectiveLive` Tester-only: `mt5/Include/AZ03/Controller.mqh:133`
  `MQLInfoInteger(MQL_TESTER) && StringFind(m_root,"AZ03-Test/")==0` plus verified
  activation, binding, build/reference, owner generation, expiry,
  `requested_mode=="Live"`, confirmed, runtime-ready, connected, not poisoned.
- `InstallActivationEvidence` production refusal: `Controller.mqh:390-391` Tester +
  `AZ03-Test/` required, else `release_producer_unavailable`.
- Certificate `live_activation_allowed`: `src/az03_native/certificate.py:1073` exactly
  `status == "passed"`, with the comment that it is still not an activation and the
  native Controller Tester-only guard still refuses production Live on its own.
- Production trust pin empty: `src/az03_native/observe.py:154`
  `TRUSTED_REVIEW_KEYS = MappingProxyType({})`; no fixture/test key is pinned in any
  `src/az03_native/*.py`.
- No Telegram/installer gate in `certificate.py`: grep for `telegram` returns only the
  docstring/comment correction lines (`certificate.py:12-13,819`); there is no Telegram
  code path, and `certify()` exit 0 does NOT verify Telegram or installer runs.
- No schema field added: `contracts/az03-native-v1.schema.json` untouched; the startup
  attestation is a local operator file, not a bundle/manifest field, and the H1 stamp
  is a certificate-output audit field, not a strict-schema field.
- No strategy parameter changed: no strategy, execution, or management file is in the
  §3 changed list. `suites.json` unchanged: `broker_sessions` 92, total 3021 across
  19 suites (34 writer + 57 driver + 1 harness version assert, per the Stage 3 review
  §7 correction).

## 7. Exact Windows / user steps still owed

Run on the Windows lane with the provisioned frozen reference
(`.tmp/az03-native-reference-final/`) and the full checkout
(including `scripts/StateLockHelper.ps1` and a venv with the project
dependencies, including `numpy` for the `az03_mt5` import chain):

1. Re-run the migration scopes with the provisioned reference
   (`test_az03_native_migration_strict.py`, `test_az03_native_migration_native.py`,
   `test_az03_native_migration_receipt.py`, `test_az03_native_migration.py`) and record
   exact pass/fail/skip/error counts; the Linux environmental failures in §5 must be
   resolved by provisioning, not by editing tests to skip them. In particular, the
   crash-after-fence resume test and the every-owner-interruption test must now pass
   with a fresh attestation on every resumed `apply_observe` call.
2. Windows end-to-end fence demonstration (operator + Windows lane): on a fresh
   install, run `apply-observe` WITHOUT `--observe-startup` and confirm it refuses
   before fencing (legacy `config.json` unchanged, no `migration-handoff.json`) with
   the startup-procedure message; then complete the EA guide's self-attach procedure
   (manual MT5 attach, step-3 checks), write the attestation, and re-run with
   `--observe-startup` and confirm it stages; then confirm Step 6 import +
   user-only `committed_native` still work unchanged, and that a stale (>1 hour)
   attestation refuses on re-run.
3. `scripts/test_az03_mql5.ps1 -Suite broker_sessions` — must still compile 0 errors /
   0 warnings and report **92 cases, 0 failed** (no native change in this stage, so
   this is a no-regression check, not a new native claim).
4. `scripts/test_az03_mql5.ps1 -Suite controller` — must still pass.
5. Re-run the full Python suite on the final frozen source (including the two new
   Stage 4 files, trust-record, driver, broker_sessions, observe_writer, certificate,
   runner, stage3_identity, stage4_signed_review) and record exact counts; resolve
   any 90-day review-age failure with a fresh signed review, never by disabling the
   rule or back-dating a review, and confirm production certificates stamp
   `review_max_age_days: 90`.
6. **Real Observe-first run, overnight check, gap/restart check, and Timer-cadence
   tick check** — carried unchanged from Stage 2 report §8 steps 4–7 and Stage 3
   report §7 step 6 (at least 2 full server trading days + 1 rollover + 1 accepted
   setup on the real broker; overnight-session finalization vs the adapter's 1800 s
   edge, reported not worked around; unclosed restart behaviour; Timer-cadence
   tick-span edges, with any future OnTick wiring to include the Stage 3 F2
   server-epoch bound). The new startup procedure is the precondition for the
   real-Observe run on a fresh install: it must be followed, and its attestation
   retained with the migration evidence, before that run's `apply-observe`.
7. Windows activation trust run and user ceremony — carried unchanged from Stage 3
   report §7 steps 4–5 (trust record over the final frozen verifier tree, verified
   independently by a second channel, `cryptography==50.0.2`, `--trust-record` +
   `--approved-verifier-source-sha256` run confirming exit 0 with
   `activation_trust: passed`, stale-copy refusal, and `not_checked` labelling for
   certificate-only runs; ceremony steps 1–7 by the user/reviewer before any pin
   exists in production). The H2 tree cross-check must be confirmed on that lane
   with a real pinned tree (not only the fixture trees used here).
8. After 1–7, a separate reviewer re-reviews this report, the fence, the H1/H2
   changes, and the Windows evidence before any handoff claims Task 15 progress
   beyond "Observe startup fence + procedure + H1/H2 code and fixture tests complete,
   Windows evidence and user ceremony pending". `release_certified` stays false and
   Live stays disabled throughout. Carried items not changed here: Stage 2 F5
   (manifest-only Recover freeze, fail-closed) and F6 (overnight next-day tick loss,
   adapter-failed, not worked around); Stage 3 review follow-ups (c) revoked-key
   type tightening, (d) lock-vs-imports audit, (e) already corrected in the Stage 3
   review, (f) never present a pairwise-only trust pass as current approval; and
   the EA guide Step 8 broker-driver wording, which predates the Stage 2 production
   driver and was left untouched as out of scope for this stage.
