# ROUND8 Stage 2 — Independent review of the ROUND6 follow-ups triage

- **Reviewed report:** `docs/handoffs/2026-10-28-az03-native/continuation/round8-stage2-followups-report.md`
- **Tree:** `~/workspace/az03/448dcb2/` (repo `nad1011/indicators`,
  branch `feature/az03-native-mql5`, base `448dcb2`).
- **Reviewer method:** every claim below was checked against the code itself
  (file:line evidence), plus independent re-runs. The implementer's report
  was treated as a claim, not as evidence.
- **Reviewer constraints honoured:** no push/PR/merge, no Live, no production
  change, no guard weakening, no source edit (review only), no subagents,
  no `gpt-6-astra`. No native suite was run on Linux and no native PASS
  is claimed here.
- **Scope-verification caveat:** this working tree contains no `.git`
  directory, so the reviewer could NOT diff against `448dcb2` to prove
  "no other file changed". The "unchanged" claims below were instead
  verified at the relevant lines of each named file (certificate default
  and stamp, verify-script `certify()` call, migrate-script startup load,
  lock content, empty pin, Controller guard). A later stage with git
  access should re-confirm the changed-file list by diff.

## Verdict summary

| Item | Verdict |
| --- | --- |
| (a) Activation reader review-age policy | PASS |
| (b) Bare-string revoked IDs | PASS |
| (c) Pin parser `AnnAssign` coverage | PASS |
| (d) Lock-vs-import audit | PASS (with a stated residual limitation — see §(d) judgement) |
| (e) Startup-kind vs fenced-state cross-check | PASS (asymmetry justified — see §(e) judgement) |
| (f) Non-dict startup wording | Documented limitation (CLI wiring outstanding; NOT a blocker) |
| Guards / strategy parameters / ROUND7 evidence | PASS — no weakening, no parameter change, no ROUND7 evidence attached to the changed closure |

**Overall: PASS with one documented limitation (f, CLI wiring) and minor
nits listed in §7. No blockers.** The changed closure still requires the
Windows re-runs the implementer's report already demands (§0/§10 of that
report, endorsed here): full Python suite on the frozen source, the
trust/review/startup test files, and the verify-CLI trust path. ROUND7
figures prove the `448dcb2` closure only and do not carry over.

## (a) Activation reader — PASS

- `src/az03_native/trust_record.py:638-643`: the reader takes
  `certificate.get("review_max_age_days")` and refuses unless
  `type(stamp) is int and 0 <= stamp <= observe_module.REVIEW_MAX_AGE_DAYS`.
  `type(...) is int` excludes booleans (`True` has type `bool`), so
  `None` (missing stamp, since `.get` returns `None`), `True`, `"90"`,
  `90.0`, `91`, `365`, and negatives all refuse; `90`, `30`, and `0`
  pass. This matches the report exactly, including the stricter-stamp
  passes rule (a fresher review is at least as good as the policy).
- `src/az03_native/observe.py:161`: `REVIEW_MAX_AGE_DAYS = 90` — the
  production policy the reader enforces against.
- `certify()` None affordance preserved: `src/az03_native/certificate.py:553`
  still defaults `review_max_age_days=REVIEW_MAX_AGE_DAYS`, `:812-828`
  still passes an explicit `None` through to `evaluate_review()` (age
  rule disabled for test/deterministic callers), and `:1066` still stamps
  whatever policy was applied into the certificate output. The reader
  refusal is therefore downstream of, and does not remove, the
  test-caller affordance — a `None`-stamped certificate is auditable
  but can no longer pass the activation gate.
- Production CLI still stamps 90: `scripts/verify_az03_native_release.py:105`
  calls `certify(*inputs, revoked_review_key_ids=tuple(...))` with no
  `review_max_age_days` argument, so the default 90 applies. The
  `check_activation_inputs()` call at `:132-137` then applies the new
  reader policy to that 90-stamped certificate, which passes.
- Test helper change is not a weakening:
  `tests/test_az03_native_trust_record.py:368-374` (`_passed_certificate()`)
  now carries `"review_max_age_days": 90` with a comment explaining the
  new reader requirement. A fixture that the reader would now refuse is
  not a passing fixture; carrying the production stamp is the correct
  update, and no assertion logic was loosened.
- Nit (not a blocker): a negative stamp is refused by the `0 <=` bound
  but no test covers `-1`. The predicate covers it; a one-case addition
  would close the gap.

## (b) Bare-string revoked IDs — PASS

- `src/az03_native/observe.py:921-928`: `evaluate_review()` checks
  `isinstance(revoked_key_ids, (list, tuple, set, frozenset))` and that
  every element is a non-empty string, BEFORE any other review check
  except the review-object check (`:919-920`). A bare string therefore
  raises `ValueError` with a "bare string" message instead of reaching
  any membership test.
- `src/az03_native/observe.py:928,993-994`: only after validation is
  `revoked_set = set(revoked_key_ids)` built and `key_id in revoked_set`
  tested. The old substring accident is gone in both directions: a bare
  string equal to the key id no longer "revokes by accident", and a bare
  string merely containing the key id (e.g. `"xx-stage2-key-1-yy"`) no
  longer falsely revokes — both refuse on type, with a type reason, not
  a revocation reason. The new tests assert exactly this distinction
  (`tests/test_az03_native_stage2_followups.py:167-181`).
- Collection behaviour preserved: list/tuple/set containing the key id
  still revoke (`:183-190`), a list naming another key and an empty
  tuple still pass, and `bytes`, integer, dict, non-string element,
  and empty-string element all refuse (`:192-200`).
- `certify()` path: `src/az03_native/certificate.py:826-833` passes its
  `revoked_review_key_ids` argument through to `evaluate_review()`, so a
  bare string supplied to `certify()` now fails the final-review gate
  (fail, not pending) instead of substring-matching, as reported. The
  production CLI is unaffected: it builds a tuple from
  `--revoked-review-key-id` (`scripts/verify_az03_native_release.py:105-108`
  region — `revoked_review_key_ids=tuple(args.revoked_review_key_id)`).
- Nit (not a blocker): `frozenset` is accepted by the code but the
  tests exercise list/tuple/set only. The code path is identical
  (`set(...)` of any accepted collection); a frozenset case would close
  the coverage gap.

## (c) Pin parser `AnnAssign` coverage — PASS

- `src/az03_native/trust_record.py:176-189`: the module-level loop now
  collects both plain `Assign` (single `Name` target
  `TRUSTED_REVIEW_KEYS`) and `AnnAssign` (single `Name` target, value
  not `None`) on identical terms. An annotation-only declaration
  (`TRUSTED_REVIEW_KEYS: dict` with no value) has `node.value is None`,
  is skipped, and — with no other assignment — returns `None` (`:190-191`).
  That is correct: it assigns nothing and invents no pin, and the
  imported-pin check still applies to such a tree.
- Fail-closed rules apply identically to annotated forms (`:192-214`):
  multiple assignments (plain+annotated or annotated+plain) raise;
  a non-dict value raises; `MappingProxyType({...})` requires exactly
  one dict argument and no keywords; dict unpacking (`key is None`)
  raises as a non-string key; non-string and empty keys raise;
  duplicate keys raise. Only keys are read, as before.
- Edge checked by the reviewer: `TRUSTED_REVIEW_KEYS: dict = None`
  (a `Constant None` value, distinct from annotation-only) is collected
  and then refused as a non-dict value — fail-closed, correct.
  Function-level assignments are ignored for both `Assign` and
  `AnnAssign` (loop is over `tree.body` only), which is consistent
  pre-existing behaviour, not a Stage 2 regression.
- Production tree unchanged in effect: `src/az03_native/observe.py:154`
  still uses a plain `MappingProxyType({})` assignment, which parses to
  `[]` as before; the new coverage only matters if a future reviewed
  pin is written in annotated form.
- Tests (`tests/test_az03_native_stage2_followups.py:203-249`) cover
  annotated dict and annotated `MappingProxyType` parsing with sorting,
  annotation-only returning `None`, all six bad annotated forms, and
  the tree/import cross-check for an annotated pin. All verified in
  the reviewer's own run (§8).

## (d) Lock-vs-import audit — PASS, with a stated residual limitation

**Verified facts:**

- `src/az03_native/trust_record.py:459-517`
  (`verifier_third_party_imports`): AST-only scan of every `.py` under
  `root/src/az03_native/` plus `root/scripts/verify_az03_native_release.py`
  when present. It collects `Import` top-level modules, absolute
  `ImportFrom` modules, and string first arguments to any call named
  `import_module` (bare or attribute form); it excludes
  `sys.stdlib_module_names` and the verifier-local roots `az03_native`
  and `az03_mt5`. It raises naming the file on an unparseable verifier
  file. Comments, docstrings, and plain string literals are not imports
  and do not count — confirmed by the test at
  `tests/test_az03_native_stage2_followups.py:293-310` and by the
  reviewer's reading (a `TEXT = "import requests"` assignment is an
  `Assign`, not a `Call`, so it is ignored).
- Real-tree result reproduced independently by the reviewer:
  `verifier_third_party_imports(".") == ["cryptography"]`, and
  `audit_verifier_dependencies(lock, ".")` passes with
  `third_party_imports == ["cryptography"]`. The lock
  (`contracts/az03-verifier-dependencies.json`) names exactly
  `cryptography` pinned `==50.0.2` with
  `declared_in` matching `pyproject.toml` (`cryptography>=43`).
  No lock change was needed, and the lock file is indeed unchanged in
  content. The other `pyproject.toml` dependencies (research/runtime
  packages) are correctly absent from the verifier lock, since no
  verifier-scope file imports them.
- `src/az03_native/trust_record.py:519-585`
  (`audit_verifier_dependencies`): never raises on malformed input;
  fails naming the package on an imported-but-unlocked package and on
  a locked-but-unimported (stale) package. Drift tests cover unlisted
  `requests` import, stale `requests` lock entry, comment/docstring
  mentions, and unparseable files (`tests/...:252-310`).
- One AST subtlety that works in the audit's favour:
  `src/az03_native/reference.py:60` calls
  `importlib.import_module('az03_mt5.strategy')`; the collected root
  `az03_mt5` is excluded as verifier-local, so the real-tree audit is
  not falsely tripped by it — consistent with the reproduced
  `["cryptography"]` result.

**Judgement — "reviewed-change-time check, not runtime activation gate":
SOUND as designed, with one residual gap the reviewer states explicitly.**

The reasoning in the report is valid: wiring the audit into
`check_activation_inputs()` would refuse fixture activation tests whose
fixture verifier trees deliberately contain no real imports, for a
reason unrelated to trust. The audit's tripwire is the real-tree test
(`test_real_tree_lock_matches_ast_imports`): any future verifier change
that adds a third-party import fails that test until the lock is updated
in the same reviewed change. Combined with the trust-record file-hash
check (an unlisted new import changes a verifier file hash, so it cannot
silently ride an old record), the control is real — provided the
review/freeze process actually runs the audit test on the frozen source
before a new trust record is approved.

The residual gap is that this is a *process* control, not a *runtime*
control: if a new trust record were built over a modified verifier tree
and approved without running the audit test, the activation gate itself
(`check_verifier_dependencies`, which only checks that locked packages
are installed at pinned versions) would not detect an unpinned import.
That is a limitation of scope, not an error in the audit code, and it
does not block this stage. Recommended (not required) strengthening for
a later stage: run the audit in the production verify-CLI trust path
(`scripts/verify_az03_native_release.py`, which only ever sees the real
executing checkout) rather than in `check_activation_inputs()`, so
fixture unit tests stay unaffected while the production path gains a
runtime tripwire. Two further minor audit limitations, neither a
blocker: a dynamic `import_module(variable)` (non-constant argument)
and `__import__("pkg")` are not counted — only constant-string
`import_module(...)` arguments are; and relative imports (`level > 0`)
are excluded, which is fine for this scope since relative imports
cannot name a third-party top-level package.

## (e) Startup-kind vs fenced-state cross-check — PASS; asymmetry JUSTIFIED

**Verified facts:**

- Fenced definition, `src/az03_native/migration.py:725-763`
  (`_is_fenced_legacy_home`): a home is fenced when any of
  `migration-handoff.json`, `migration-transaction.json`, or a
  `migration-backups/` directory exists, or when `config.json` has
  `execution_owner` of `handoff_pending` or `native`. A `config.json`
  that exists but cannot be parsed (including a non-dict document,
  since `_document` raises "migration object required") counts as
  fenced. A missing home, or a home with none of these markers, is
  unfenced. The function observes files only and proves nothing about
  MT5 liveness, as its docstring states. `migration-backups` is tested
  with `exists()` (a file of that name would also count) — conservative
  in the fail-closed direction for the fresh kind.
- Cross-check, `src/az03_native/migration.py:765-805`: exactly one
  provable mismatch refuses — `fresh_install_self_attach` on a fenced
  home — with a message naming the resume kind
  (`running_ea_migration`) and forbidding deletion of handoff/halt/
  ledger files. `running_ea_migration` passes on both states.
- Enforcement point: `apply_observe()` (`:947-958`) calls
  `_validate_observe_startup(..., home=home)` first, before
  `verify_migration()` and before any fencing, staging, or
  `az03_mt5` import; inside `_validate_observe_startup` the
  cross-check runs last (`:939-940`), after schema/binding/freshness.
  A refusal therefore leaves the home unchanged — the new test
  asserts the handoff file is byte-identical afterwards
  (`tests/test_az03_native_stage2_followups.py:387-412`). Direct
  attestation-only calls without `home` skip the cross-check, as
  documented; `apply_observe` is the enforcing caller and always
  passes `home`.
- Guide consistency: the EA guide already defines both sides of the
  asymmetry — step 1 stop point ("confirm the legacy home is NOT yet
  fenced", resume only with `running_ea_migration`,
  `docs/az03-mql5-ea.md:461-471`) and step 4 ("for an already-running
  EA migration (no fresh install, no re-attach)",
  `docs/az03-mql5-ea.md:512`). The code enforces the guide's
  definition rather than inventing a new one.

**Judgement — the asymmetry is JUSTIFIED, not a hole, for this reason:**
fence state alone cannot distinguish the two legitimate
`running_ea_migration` cases (resume of an interrupted fence on a
fenced home vs first fence of an already-running EA on an unfenced
home), while both cases still pass the same binding, freshness,
artifact, and broker gates, and both still require an attestation
stating `observe_running is True`. Refusing the running kind on an
unfenced home would break the legitimate first-fence case with no
security gain: a dishonest operator who wanted to fence an unfenced
home could simply claim the fresh kind instead, since the kind label
itself carries no proof beyond the attestation. The dangerous direction
is the one that is refused: claiming a fresh install for an
already-fenced home, which would obscure or collide with durable fence
state. The §8 doc proposal (stating the asymmetry in one sentence in
the guide) remains unapplied, but the guide already states both legs
of the definition, so this is a wording polish, not a contradiction or
a blocker.

## (f) Non-dict startup wording — DOCUMENTED LIMITATION (not a blocker)

**Verified fixes (owned code):**

- `src/az03_native/migration.py:874-882` (`_validate_observe_startup`):
  a missing attestation refuses with the full procedure prefix plus
  "no attestation supplied"; a non-dict attestation refuses with the
  prefix plus "attestation must be an object, got `<type>`" and a
  pointer to write the attestation exactly as the procedure specifies.
  The prefix names the procedure
  (`OBSERVE_STARTUP_PROCEDURE_REF = "docs/az03-mql5-ea.md: Observe
  startup self-attach procedure"`, `:34-36`). Verified for list,
  string, int, float, and bool direct values by the new tests
  (`tests/test_az03_native_stage2_followups.py:415-427`).
- `src/az03_native/migration.py:807-844` (`parse_observe_startup`):
  parses startup-file bytes/text strictly with duplicate-key refusal
  (`_pairs`, `:63-69`), and raises procedure-named refusals for
  malformed JSON, duplicate keys, and any non-object JSON value
  (list, string, number, null), naming the actual type found.
  Returns the parsed object only; validation stays in
  `_validate_observe_startup`. Tests at
  `tests/test_az03_native_stage2_followups.py:429-440` cover all of
  these plus the valid-object round-trip.

**Caveat confirmed real (empirically, not just by reading):**

- `scripts/migrate_az03_native.py:90` still loads `--observe-startup`
  with `_document(_bytes(args.observe_startup))`, and
  `src/az03_native/migration.py:72-85` (`_document`) refuses a non-dict
  with the generic "migration object required". The reviewer ran the
  CLI with a `[1, 2]` startup file: output was
  `refused: migration object required`, exit 1, and no home directory
  was created. So a non-dict startup *file* via the CLI still refuses
  — never proceeds — but with the generic loader message, not the
  procedure message.
- **Blocker or minor gap? MINOR GAP, documented, not a blocker.**
  The failure mode is a refusal with a less helpful message, not a
  proceed path, not a silent acceptance, and not a state change. The
  direct-API path (which `apply_observe` itself enforces) and the
  parser helper are fixed now; only the one-call CLI wiring
  (`parse_observe_startup` for `--observe-startup` only; artifact/broker
  loads must stay on `_document`) remains, and it belongs to the
  migrate-script owner as the report states. A later stage should
  verify the CLI message after wiring and then close (f) fully.
- Nit: for a JSON `null` startup file, `parse_observe_startup` reports
  "got NoneType" (the Python type name) rather than "null". Cosmetic;
  the refusal and procedure naming are correct.

## Guards, strategy parameters, and ROUND7 evidence — PASS

- **Tester-only EffectiveLive intact:**
  `mt5/Include/AZ03/Controller.mqh:127-141` — `EffectiveLive()` requires
  `MQL_TESTER`, an `AZ03-Test/` root, a verified activation, and the
  remaining binding/confirmation conditions. No change claimed or found.
- **Release producer refusal intact:**
  `mt5/Include/AZ03/Controller.mqh:391` still returns
  `release_producer_unavailable` ("Task14/15 local release validation
  is not implemented; effective Observe retained").
- **Activation semantics intact:**
  `src/az03_native/certificate.py:1073` still sets
  `"live_activation_allowed": status == "passed"`, and
  `src/az03_native/trust_record.py:634-636` still requires
  `status == "passed"` and `live_activation_allowed is True` (exact
  `True`, not truthy).
- **Production pin still EMPTY:**
  `src/az03_native/observe.py:154` —
  `TRUSTED_REVIEW_KEYS = MappingProxyType({})`. No fixture/test key was
  pinned. (The Stage 2 tests inject fixture keys only via `monkeypatch`
  on the imported module, never into production source.)
- **No strategy parameter changed:** the changed functions are the
  activation reader, the review revocation check, the pin parser, the
  dependency audit, and the startup/fence checks. None touches TP,
  structural SL, sweep/rejection BE, one-fill regions, or risk sizing;
  a grep of `trust_record.py` and `migration.py` finds no `2.25`/TP
  constant, and the `observe.py` change is confined to the
  `revoked_key_ids` validation block (`:921-928`) and its membership
  test (`:993-994`).
- **No ROUND7 evidence attached to the changed closure:** the
  implementer's report §0 explicitly invalidates ROUND7 evidence for
  the changed closure, and §9 labels every ROUND7 figure as a ROUND7
  figure for the `448dcb2` closure only. The reviewer confirms that
  framing is correct and finds no sentence in the report that presents
  a ROUND7 figure as proof of Stage 2 code.

## 8. Reviewer's own test and lint runs (Linux scope only)

Environment: the pre-provisioned virtualenv `/tmp/az03-venv`
(pytest 9.2.0, `cryptography 50.0.2` — the pinned version, ruff 0.17.3),
run from the tree root with `PYTHONPATH=src:tests:scripts`.
**No native suite was run on Linux, and no skipped native test is
marked PASS.**

- **Owned scope, reviewer's run: 104 passed, 0 failed, 0 skipped** —
  exactly reproducing the implementer's claimed total:
  - `tests/test_az03_native_stage2_followups.py`: 40 passed (new file)
  - `tests/test_az03_native_trust_record.py`: 23 passed
  - `tests/test_az03_native_stage4_hardening.py`: 16 passed
  - `tests/test_az03_native_observe_startup.py`: 25 passed
  - (40 + 23 + 16 + 25 = 104; the three pre-existing files total 64,
    matching the report's stated pre-change baseline.)
- **Ruff (lint only, project selection E/F/I/UP/B per `pyproject.toml`):**
  all checks passed on the five changed files
  (`src/az03_native/trust_record.py`, `src/az03_native/observe.py`,
  `src/az03_native/migration.py`,
  `tests/test_az03_native_stage2_followups.py`,
  `tests/test_az03_native_trust_record.py`).
  `ruff format --check` would reformat 3 of these files, but the project
  does not enforce format (lint selection only), so this is not a
  failure and no reformatting was applied — agreeing with the report.
- **Independent spot checks run by the reviewer (not part of the 104):**
  real-tree AST imports `["cryptography"]` with a passing lock audit;
  CLI run with a `[1, 2]` startup file giving
  `refused: migration object required`, exit 1, no home created (the
  (f) caveat, confirmed empirically); direct `parse_observe_startup`
  refusals for list/string/number/null and direct
  `_validate_observe_startup` refusals for list/bool, all naming the
  procedure and the actual type.
- The implementer's wider-set figure (576 passed / 91 failed / 30
  skipped / 17 errors, attributed to pre-existing environmental causes)
  was NOT re-run by this reviewer and is neither confirmed nor disputed
  here; it is out of the owned scope for this review. The full Python
  figure must still be re-proved on Windows on the frozen source.

## 9. Findings for the implementer (all non-blocking)

1. (a) Add a negative-stamp case (`-1` refused) to the Stage 2 (a) tests.
2. (b) Add a `frozenset` revocation case to the Stage 2 (b) tests.
3. (d) Consider, in a later stage, running `audit_verifier_dependencies`
   in the production verify-CLI trust path (real checkout only) so the
   lock-vs-import tripwire is not solely a test-suite control; note the
   dynamic-import limitation (`import_module(variable)`,
   `__import__`) in the audit docstring if that path is ever relied on
   as a security boundary.
4. (e) Apply the §8 guide wording proposal (one sentence stating the
   running-kind asymmetry) when the guide is next edited; the code and
   the guide's existing steps already agree.
5. (f) Migrate-script owner: wire `--observe-startup` through
   `migration.parse_observe_startup()` (that option only); a later
   stage then verifies the CLI non-dict message and closes (f). Cosmetic:
   map `NoneType` to `null` in the parser's non-object message.
6. Later stage with git access: re-confirm the Stage 2 changed-file list
   by diff against `448dcb2` (this tree has no `.git`; see the caveat
   at the top of this report).

## 10. What remains (unchanged from the implementer's report, endorsed)

1. Windows re-runs for every item on the changed closure: full Python
   suite on the frozen source, trust/review/startup test files, and the
   verify-CLI trust path (including a `None`-stamped certificate through
   `--trust-record` exiting 1 with the review-age reason).
2. CLI wiring for (f), then a CLI non-dict startup-file check.
3. Doc edits from the implementer's report §8.
4. Unchanged from ROUND7 (still open, not this stage's scope): real
   same-broker Observe (2 complete trading days + rollover + accepted
   setup); operator-reviewed startup/import and `committed_native` in
   MT5; real account monitor and production installation acceptance;
   production reviewer key ceremony and independently approved verifier
   trust record (pin still EMPTY); separately approved native activation
   integration and explicit user Live action; actual endpoint evidence
   and independent signed final review on frozen release; real Telegram
   only with separate permission. Release certification still pending;
   Live stays disabled. O1 remains informational.
