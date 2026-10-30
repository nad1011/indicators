# ROUND8 Stage 2 — ROUND6 follow-ups triage and implementation

- **Tree:** `~/workspace/az03/448dcb2/` (repo `nad1011/indicators`,
  branch `feature/az03-native-mql5`, base `448dcb2c3352ffcc5b78669ec408926ad37cf142`).
- **Scope of this stage:** the six ROUND6 follow-ups listed in
  `CONTINUE-HERE-ROUND7.md` and in the ROUND6 Stage 6 final review
  §H item 23, triaged one by one below. No push/PR/merge, no Live,
  no AlgoTrading change, no production EA install/attach, no MT5
  commit, no real Telegram send, no evaluation orders, no guard
  weakening, no fake Observe evidence, no private binding/
  credential/journal content, no strategy optimisation, no
  strategy-parameter change (TP 2.25R, structural SL, sweep/
  rejection BE, one-fill regions, price risk near-not-over
  USD 100, fees/swap/slippage separate — all untouched).
- **Production trust pin:** still EMPTY
  (`src/az03_native/observe.py: TRUSTED_REVIEW_KEYS = MappingProxyType({})`).
  No fixture/test key was created or pinned to pass any gate.
- **File ownership respected:** only the Stage 2 owned files were
  changed (see §7). `mt5/` files, `suites.json`,
  `src/az03_native/broker_sessions.py`,
  `src/az03_native/broker_driver.py`,
  `scripts/test_az03_mql5.ps1`, and `docs/az03-mql5-ea.md` were
  NOT touched. Doc wording proposals are in §8 for a later stage
  to apply; the CLI wiring note for item (f) is in §6.

## 0. Evidence invalidation — read first

**ROUND7 proofs prove the `448dcb2` closure only and do NOT prove
this stage's changed closure.** This stage changed
`src/az03_native/trust_record.py`, `src/az03_native/observe.py`,
and `src/az03_native/migration.py` (plus tests). Any source
change invalidates ROUND7 evidence for the changed closure, so
the affected lanes must run again on Windows before any claim
is made from this stage's code:

- **Changed closure (this stage):** `src/az03_native/trust_record.py`,
  `src/az03_native/observe.py`, `src/az03_native/migration.py`,
  plus the new/changed tests. `src/az03_native/certificate.py`
  and `scripts/verify_az03_native_release.py` are UNCHANGED by
  this stage (the production CLI already stamps 90 days; see (a)).
- **Windows re-run needed (per item, §1–§6):** full Python suite
  on the frozen source (the ROUND7 figure 2611 passed / 22 skipped
  / 0 failed does not carry over), the trust-record / review /
  startup test files on Windows, and the verify-CLI trust path.
  Native MT5 suites are unaffected in logic (no `mt5/` change),
  but the frozen-source hash for any Windows lane that hashes
  the Python verifier scope changes with this stage's edits, so
  a Windows lane that re-verifies the verifier scope must use
  the new hashes, not the ROUND7 ones.
- **No ROUND7 evidence is attached to this stage's changed
  closure anywhere in this report.** Figures quoted from ROUND7
  are labelled as ROUND7 figures for the `448dcb2` closure only.

## 1. Item (a) — Activation reader with `review_max_age_days=None`

**Decision: REFUSE (fail closed). Implemented in code.**

- **Policy:** `trust_record.check_activation_inputs()` now
  requires the certificate's `review_max_age_days` stamp to be
  an integer (booleans refused via `type(stamp) is not int`)
  no looser than the production policy of 90 days
  (`observe.REVIEW_MAX_AGE_DAYS`). A stamp of `None` — the age
  rule disabled for test/deterministic `certify()` callers —
  refuses, as does a missing stamp, a non-integer stamp, or a
  stamp looser than 90 days (91, 365). A stricter stamp
  (fewer than 90 days, including 0) passes: its review is at
  least as fresh as the production policy requires, so refusing
  it would add no safety.
- **Rationale:** a `None` certificate may rest on an arbitrarily
  stale review; silently accepting it at the activation reader
  would let a test-only certificate reach the activation gate.
  Stamping alone (ROUND6 Stage 4 H1) made `None` auditable but
  did not stop it from being used; the reader is the place to
  stop it, because the reader is the last check before
  activation-adjacent trust is claimed.
- **Production path unchanged:** `certify()` still defaults to
  90 days and still accepts an explicit `None` for
  test/deterministic callers (that affordance is preserved, and
  its stamp still reads `None`); `scripts/verify_az03_native_release.py`
  still passes no `review_max_age_days`, so production
  certificates still stamp exactly 90 and pass the reader.
  No field was added to the strict release schema; the stamp
  remains a certificate-output audit field.
- **Existing tests updated (owned file):** the
  `_passed_certificate()` helper in
  `tests/test_az03_native_trust_record.py` now carries
  `"review_max_age_days": 90`, because a minimal certificate
  without the stamp is now (correctly) refused by the reader.
  No test logic was weakened; the helper previously described
  a certificate the reader would have accepted silently.
- **New tests** (`test_az03_native_stage2_followups.py` §(a)):
  `None` refused with a reason naming `review_max_age_days`
  and the disabled rule; missing / 91 / 365 / `True` /
  `"90"` / `90.0` refused; 90 / 30 / 0 passed.
- **Windows re-run evidence needed:** the verify-CLI trust
  path on Windows (a passed certificate through
  `--trust-record` still exits as before, and a `None`-stamped
  certificate through the same path exits 1 with the
  review-age reason), plus the trust-record test file on the
  frozen source. The full Python suite on Windows re-proves
  the changed `trust_record.py` closure.

## 2. Item (b) — Bare-string revoked IDs

**Decision: FIX safely in code (fail closed on type).**

- **Change:** `observe.evaluate_review()` now requires
  `revoked_key_ids` to be a list, tuple, set, or frozenset of
  non-empty strings, validated before any other review check
  except the review-object check. A bare string (including
  `bytes`, an integer, a dict, or a list containing a
  non-string/empty element) fails the review with a
  type reason, not a revocation reason.
- **Rationale:** the old test `key_id in revoked_key_ids`
  treated a string as a substring container. A bare string
  equal to the key id revoked only by accident of substring
  semantics, and a bare string naming a longer string that
  merely contains the key id would falsely revoke. Refusing
  the wrong type is safer than either accident: the caller
  must resubmit a proper collection, and the failure reason
  says so.
- **Production path unchanged:** the verify CLI passes a
  tuple built from `--revoked-review-key-id`, so CLI
  behaviour is unchanged. `certify()` passes its
  `revoked_review_key_ids` argument through to
  `evaluate_review()`, so a bare string passed to `certify()`
  now fails the final-review gate (fail, not pending) instead
  of substring-matching.
- **New tests** (§(b)): bare string equal to the key id
  refused with a "bare string" reason; bare string containing
  the key id as a substring refused with a type reason (not
  a revocation reason); list/tuple/set containing the key id
  still revoke; a list naming another key and an empty tuple
  still pass; `bytes`, integer, dict, non-string element,
  and empty-string element all refuse.
- **Windows re-run evidence needed:** the review test files
  (`test_az03_native_trust_record.py`,
  `test_az03_native_stage4_signed_review.py`,
  `test_az03_native_stage2_followups.py`) on the frozen
  source on Windows. No native lane is affected (no `mt5/`
  change).

## 3. Item (c) — Pin parser `AnnAssign` coverage

**Decision: FIX safely in code (parse annotated assignments).**

- **Change:** `trust_record.parse_review_key_ids_from_source()`
  now collects module-level `AnnAssign` nodes with a `Name`
  target `TRUSTED_REVIEW_KEYS` and a non-`None` value, on the
  same terms as plain `Assign` nodes: a plain dict literal or
  `MappingProxyType({...})` parses, and multiple assignments
  (including one plain + one annotated), a non-dict value, a
  dict unpacking, or a non-string/empty/duplicate key raises
  `ValueError` (fail closed). Only the assignment's keys are
  read, as before.
- **Design note (explicit refusal shape):** an
  annotation-only declaration (`TRUSTED_REVIEW_KEYS: dict`
  with no value) assigns nothing, so it returns `None`
  (no parseable pin) rather than inventing a pin or
  refusing. That is the correct treatment: the declaration
  does not carry key ids, and the imported-pin check still
  applies to that tree, exactly as for an assignment-free
  fixture tree.
- **Production tree unchanged:** production `observe.py`
  still uses a plain assignment (`MappingProxyType({})`),
  which parses to `[]` as before; the new coverage only
  matters if a future reviewed pin is written in annotated
  form, in which case the H2 tree/import cross-check now
  sees it instead of silently falling back to the
  assignment-free path.
- **New tests** (§(c)): annotated dict and annotated
  `MappingProxyType` pins parse and sort; annotation-only
  returns `None`; plain+annotated and annotated+plain
  duplicates, annotated non-dict value, annotated unpacking,
  annotated non-string key, and annotated empty key all
  fail closed; a tree with an annotated pin cross-checks
  against the imported pin on build.
- **Windows re-run evidence needed:** the trust-record and
  hardening test files on the frozen source on Windows.
  No native lane is affected.

## 4. Item (d) — Lock-vs-import audit

**Decision: AUDIT DONE, no lock change needed; drift test added.
The audit is a reviewed-change-time check, not a new runtime
gate (reason stated below).**

- **Audit method (AST-verified, not grep):** new
  `trust_record.verifier_third_party_imports(root)` scans
  every `.py` file under `root/src/az03_native/` (the
  trust-record scope) plus
  `root/scripts/verify_az03_native_release.py`, parses each
  with `ast`, collects `Import` / absolute `ImportFrom`
  top-level modules and string arguments to
  `import_module(...)` calls, and excludes the standard
  library (`sys.stdlib_module_names`) and verifier-local
  roots (`az03_native`, `az03_mt5`). A comment, docstring,
  or string literal mentioning a module is not an import
  and does not count; an unparseable verifier file fails
  the audit naming the file.
- **Audit result for the real `448dcb2` tree:**
  third-party imports = `["cryptography"]` only, and the
  lock (`contracts/az03-verifier-dependencies.json`) names
  exactly `cryptography` pinned `==50.0.2` with
  `declared_in` matching `pyproject.toml`
  (`cryptography>=43`). **No lock/import mismatch exists,
  so the lock file is unchanged by this stage.** The other
  `pyproject.toml` dependencies (backtesting, matplotlib,
  numpy, pandas, plotly, python-dotenv, quantstats, ta,
  yfinance) are research/runtime packages, not imported by
  any verifier-scope file, and correctly stay out of the
  verifier lock — the same conclusion as the ROUND6 Stage 3
  review, now verified by AST rather than asserted.
- **New function:** `trust_record.audit_verifier_dependencies(lock, root)`
  returns a passed/failed result dict: it fails on an
  imported third-party package missing from the lock
  (unpinned dependency) or a locked package no verifier
  file imports (stale pin), and never raises on malformed
  input.
- **Why not wired into `check_activation_inputs()`:** fixture
  verifier trees deliberately contain no real verifier
  imports, so wiring the audit into the activation gate
  would refuse fixture activation tests for a reason
  unrelated to trust. The audit belongs at reviewed-change
  time (and in this stage's test suite, including against
  the real tree), where a drift failure blocks the change
  before it ships. This is a deliberate scoping decision,
  not an omission: the trust record's file-hash check still
  means an unlisted new import cannot silently ride an old
  record (its file hash changes the verifier source hash).
- **New tests** (§(d)): real-tree imports exactly
  `["cryptography"]` and the real lock audit passes; a
  tree importing `requests` fails naming `requests`; a
  lock with a stale `requests` entry fails naming it; a
  comment/docstring/string mention of `requests` does not
  count (audit still passes); an unparseable verifier file
  fails naming parseability.
- **Windows re-run evidence needed:** the new audit test
  against the real tree on Windows (it reads the landed
  source, so it must run on the frozen Windows checkout,
  not on a fixture tree), plus the full Python suite.
  If a future verifier change adds an import, the audit
  test on the real tree fails until the lock is updated
  in the same reviewed change — that is the drift tripwire.

## 5. Item (e) — Startup kind vs actual fenced state

**Decision: FIX safely in code, with the asymmetry defined
explicitly (see below). This is the item whose definition
ROUND6 left open ("enforce kind-vs-fenced-state only after
defining resume state"); the definition is now in code.**

- **Resume state, defined:** a legacy home is *fenced* when
  any of these filesystem markers is present:
  `migration-handoff.json`, `migration-transaction.json`,
  a `migration-backups/` directory (created only by
  `apply_observe`), or a `config.json` whose
  `execution_owner` is `handoff_pending` or `native`.
  A `config.json` that exists but cannot be parsed counts
  as fenced (unknown state must not be claimed as
  unfenced). A missing home, or a home with none of these
  markers, is unfenced. Implemented as
  `migration._is_fenced_legacy_home(home)`; it observes
  files only and proves nothing about MT5 liveness.
- **Cross-check, and why it is asymmetric:**
  `migration._check_startup_kind_against_fenced_state(home, kind)`
  refuses exactly one provable mismatch:
  `fresh_install_self_attach` on a fenced home (the EA
  guide's stop point is "confirm the legacy home is NOT yet
  fenced" before the self-attach; a fresh-install claim for
  an already-fenced home is a contradiction, and the refusal
  names the resume kind and forbids deleting handoff/halt/
  ledger files to "fix" it).
  `running_ea_migration` is allowed in BOTH states, by
  design: it is the resume kind for an interrupted fence on
  a fenced home, AND the first-fence kind for an
  already-running EA whose home has not been fenced yet
  (EA guide step 4: "for an already-running EA migration
  (no fresh install, no re-attach)"). Fence state alone
  cannot distinguish those two running-EA cases, so
  refusing `running_ea_migration` on an unfenced home
  would break the legitimate first-fence case. The
  artifact/broker gates still apply to both kinds after
  this check. Any reviewer who wants a symmetric rule
  must first change the EA guide's step-4 definition of
  the running kind; the code deliberately does not invent
  one.
- **Enforcement point:** `apply_observe()` now passes
  `home` into `_validate_observe_startup()`, which runs
  the cross-check last (after schema/binding/freshness),
  before `verify_migration()` and before any fencing,
  staging, or `az03_mt5` import. A refusal therefore leaves
  the home unfenced and unchanged. Direct attestation-only
  calls to `_validate_observe_startup()` without `home`
  skip the cross-check (there is no home state to check);
  `apply_observe` is the enforcing caller.
- **New tests** (§(e)): each fence marker (handoff,
  transaction, backups, `handoff_pending` config, unreadable
  config) counts as fenced; a `python`-owned config counts
  as unfenced; fresh passes unfenced and refuses fenced
  with a message naming "already fenced" and
  `running_ea_migration`; running passes unfenced (first
  fence) and fenced (resume); `apply_observe` with a
  fenced home and a fresh attestation refuses before
  fencing (handoff file byte-identical afterwards) while
  the same fenced home with a running attestation passes
  the startup gate and refuses only on the later dummy-
  artifact gate.
- **Windows re-run evidence needed:** the startup test
  files on Windows, including an `apply_observe` resume
  case on a real (Windows) legacy home layout, and the
  fence-demo lane re-run if it exercises the startup
  gate. No native lane logic changed, but the migration
  Python closure changed, so the Windows Python suite
  must re-prove it. Doc wording proposal for the guide
  (to state the asymmetry in words) is in §8.

## 6. Item (f) — Non-dict startup wording

**Decision: FIX at the attestation-handling layer in
`migration.py` (owned); CLI file-loading wiring is flagged
for the migrate-script owner, not silently claimed.**

- **What was wrong:** a non-dict startup JSON *file* loaded
  by the apply-observe CLI went through the shared migration
  JSON loader and refused with the generic "migration object
  required" message, which names neither the startup
  procedure nor the actual value type (ROUND6 Stage 4
  review §10.3). A non-dict attestation passed *directly*
  to `_validate_observe_startup()` already got the
  procedure prefix, but without the actual type.
- **Fix in owned code:**
  - `_validate_observe_startup()` now refuses a non-dict
    attestation with the full procedure prefix plus
    "attestation must be an object, got `<type>`" and a
    pointer to write the attestation exactly as the
    procedure specifies; a missing attestation now says
    "no attestation supplied" after the same prefix.
  - New `migration.parse_observe_startup(raw)` parses a
    startup file's bytes/text strictly (duplicate keys
    refused) and raises a procedure-named refusal for
    malformed JSON, duplicate keys, or any non-object JSON
    value (list, string, number, null), naming the actual
    JSON type found. It returns the parsed object only;
    validation still belongs to
    `_validate_observe_startup()`.
- **What remains (explicit, not hidden):** the apply-observe
  CLI script (`scripts/migrate_az03_native.py`) is owned by
  another worker in this round, so this stage did NOT edit
  it. Until that owner wires the CLI's `--observe-startup`
  load through `parse_observe_startup()` (a one-call
  replacement for the `_document(_bytes(...))` load of
  that one option; artifact/broker loads must stay on
  `_document`), a non-dict startup *file* given to the CLI
  still refuses with the generic loader message — still a
  refusal, never a proceed path, but not yet the procedure
  message. The helper, its tests, and this paragraph are
  the handoff for that wiring; a later stage should verify
  the CLI message after wiring and then close this item
  fully. The direct-API path (which `apply_observe` itself
  enforces) is fixed now.
- **New tests** (§(f)): direct non-dict values (list,
  string, int, float, bool) refuse naming the procedure,
  the guide path, and the actual type; the file parser
  refuses JSON list/string/number/null, malformed JSON,
  and duplicate keys with the procedure message, and
  returns a valid object that then passes validation.
- **Windows re-run evidence needed:** the startup test
  files on Windows, plus (after CLI wiring) a CLI run
  with a non-dict startup file asserting the procedure
  message in stdout and no handoff created.

## 7. Files changed (Stage 2 only)

| File | Change |
| --- | --- |
| `src/az03_native/trust_record.py` | (a) activation-reader review-age policy; (c) `AnnAssign` pin parsing; (d) `verifier_third_party_imports()` + `audit_verifier_dependencies()` |
| `src/az03_native/observe.py` | (b) `revoked_key_ids` collection-type tightening (review parts only) |
| `src/az03_native/migration.py` | (e) `_is_fenced_legacy_home()`, `_check_startup_kind_against_fenced_state()`, `home=` cross-check in `apply_observe` via `_validate_observe_startup()`; (f) procedure-named non-dict refusal + `parse_observe_startup()` (startup parts only) |
| `tests/test_az03_native_stage2_followups.py` | NEW: 40 tests covering (a)–(f) |
| `tests/test_az03_native_trust_record.py` | `_passed_certificate()` helper now carries the 90-day stamp (consequence of (a); no test logic weakened) |
| `contracts/az03-verifier-dependencies.json` | UNCHANGED (audit in (d) found no mismatch) |
| `src/az03_native/certificate.py` | UNCHANGED (default 90-day stamp already correct) |
| `scripts/verify_az03_native_release.py` | UNCHANGED (already passes no `review_max_age_days`, so production certificates stamp 90) |
| `scripts/migrate_az03_native.py` | UNCHANGED by this stage (other worker's file; CLI wiring for (f) is outstanding — see §6) |
| `docs/az03-mql5-ea.md` | UNCHANGED by this stage (wording proposals in §8 for a later stage) |

No other files were modified by this stage. (During this
stage's run, a parallel worker's files — e.g.
`round8-stage3-quote-activity-report.md` and
`broker_driver.py` — were observed changing; they were not
touched here and are not claimed by this report.)

## 8. Doc wording proposals (for a later stage; not applied here)

1. **EA guide, Observe startup procedure step 1 / step 4:**
   state the (e) asymmetry in words: "A
   `fresh_install_self_attach` attestation is valid only
   for a home that is not yet fenced; an already-fenced
   home resumes only with `running_ea_migration`.
   `running_ea_migration` is also the kind for a first
   fence of an already-running EA whose home is not yet
   fenced. `apply_observe` enforces the fresh-on-fenced
   refusal before fencing; it does not refuse a running
   attestation on an unfenced home, because fence state
   alone cannot distinguish a first fence from a resume
   for a running EA."
2. **EA guide, Step 6 / apply-observe:** note that a
   non-dict startup file refuses naming the procedure
   (once the CLI wiring in §6 lands), and that a
   `review_max_age_days=None` certificate is refused by
   the activation reader even though `certify()` can
   stamp `None` for test callers.
3. **EA guide, trust ceremony / verifier section:** note
   the lock-vs-import audit (`audit_verifier_dependencies`)
   as a reviewed-change-time check: any verifier change
   that adds a third-party import must update the lock in
   the same reviewed change, or the audit test on the real
   tree fails.

## 9. Tests actually run (Linux scope only)

Environment: a fresh virtualenv at `/tmp/az03-venv`
(pytest 9.2.0, `cryptography 50.0.2` — the pinned version);
command from the tree root with
`PYTHONPATH=src:tests:scripts`. **No native suite was run
on Linux, and no skipped native test is marked PASS.**

- **Owned scope, final run: 104 passed, 0 failed, 0 skipped.**
  `tests/test_az03_native_stage2_followups.py` (40 new),
  `tests/test_az03_native_trust_record.py`,
  `tests/test_az03_native_stage4_hardening.py`,
  `tests/test_az03_native_observe_startup.py`.
  Baseline before changes for the three pre-existing files
  was 64 passed; the new file adds 40, total 104.
- **Ruff (lint only, project selection E/F/I/UP/B):**
  all checks passed on the five changed files. Ruff
  *format* was not applied: the project does not enforce
  it, and reformatting would create unrelated diffs.
- **Wider native Python set (informational, not claimed
  as a pass):** all `test_az03_native_*.py` files except
  the two browser/send-exclusion files (which fail to
  *collect* on Linux for a missing research module):
  576 passed, 91 failed, 30 skipped, 17 errors. Every
  sampled failure is pre-existing and environmental, not
  caused by this stage: the provisioned frozen reference
  `.tmp/az03-native-reference-final/manifest.json` is
  absent from this Linux tree (the Stage 1 §7 gap —
  e.g. all `migration_strict`, `stage3_identity`,
  `stage4_signed_review`, and broker-session certify
  failures), missing `powershell` on Linux (runner
  tests), missing `numpy` in the test venv (one
  migration CLI subprocess test), and a missing
  `az03_native_state_vectors` module (h1 tests). No
  failure in the owned scope (trust, hardening, startup,
  follow-ups) and no failure whose traceback reaches
  this stage's changed lines was found; the certificate
  and broker-session/driver/compare files pass except
  for the single frozen-reference certify case noted
  above. The full Python figure (ROUND7: 2611 passed /
  22 skipped / 0 failed on Windows) is NOT re-proved
  here and must be re-run on Windows on the frozen
  source.

## 10. What remains

1. **Windows re-runs** for every item (§1–§6): full Python
   suite on the frozen source, trust/review/startup test
   files, and the verify-CLI trust path, on the changed
   closure. ROUND7 figures do not carry over.
2. **CLI wiring for (f):** the migrate-script owner
   replaces the `--observe-startup` file load with
   `migration.parse_observe_startup()`; a later stage
   verifies the CLI's non-dict message and closes (f).
3. **Doc edits** from §8, applied by a later stage (this
   stage did not touch `docs/az03-mql5-ea.md`).
4. **Unchanged from ROUND7 (still open, not this stage's
   scope):** real same-broker Observe (2 complete trading
   days + rollover + accepted setup); operator-reviewed
   startup/import and `committed_native` in MT5; real
   account monitor and production installation acceptance;
   production reviewer key ceremony and independently
   approved verifier trust record (pin still EMPTY);
   separately approved native activation integration and
   explicit user Live action; actual endpoint evidence and
   independent signed final review on frozen release; real
   Telegram only with separate permission. Release
   certification still pending; Live stays disabled.
5. **O1 remains informational** (commit-before-amend +
   journal poison + exact-target guard; `fresh_receipt`
   means sample receipted, not reconciliation succeeded).
