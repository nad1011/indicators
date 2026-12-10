# AZ03 ROUND13 — Task 4 independent review: dormant activation, independent trust, final freeze

- Repo: `nad1011/indicators`, branch `feature/az03-native-mql5`, base
  `eac8318d39cae8e48db615b713a469f94d6caa31`, local tree
  `~/workspace/az03/eac8318/` (no `.git` metadata).
- Reviewed document: `docs/handoffs/2026-10-28-az03-native/continuation/round13-task4-activation-report.md`
  (the implementer report). Its claims were treated as claims, not evidence:
  every item below was re-derived from code, from `suites.json`, or from
  test runs performed by this reviewer on Linux.
- Reviewer only: no source, test, or suites file was edited; no subagent
  spawned; no push, PR, or merge; no `gpt-6-astra` model used. The only
  file written by this review is this report.
- Status, stated plainly: **Task 4 code/design work passes review WITH
  LIMITATIONS (see verdicts). The native cases are UNCOMPILED on Linux
  and are never native PASS. Production stays in Observe; Live stays
  disabled; the trust ceremony C1–C8 is PENDING; the final freeze is
  PENDING. Task 15 / release certification is NOT complete, and no
  Windows gate is satisfied by this review.**

## Overall verdict: PASS WITH LIMITATIONS (not a release verdict)

No blocker was found: no guard was weakened, the reader is not wired
into production, no refusal code is missing or mismatched, the counts
reconcile exactly, no fixture key is pinned, no private value appears
in a new file, and no C1–C8 step is claimed done. The limitations are
real and are conditions on the Windows lane, not footnotes:

1. All 40 native asserts are uncompiled on Linux; the Windows lane
   must still run them (controller 329) and confirm them.
2. C1–C8 were not performed and the freeze is pending; Task 4 as a
   whole is therefore not complete, only its code/design portion.
3. Sub-case parity is incomplete (item 4): four Python-only sub-cases
   need either native asserts or an explicit branch-level acceptance.
4. The future native-signature mechanism is only sketched, and the
   reader binds `evidence_id` / `review_key_id` by presence only
   (item 5) — both must be closed by the separately-reviewed wiring
   step, never by describing the dormant reader as trust.

## Verdicts per item

| Item | Verdict | One-line basis |
|---|---|---|
| 1. Reader + Python mirror parity | PASS | 17 fields, same order; 23 refusal codes, same order and semantics; all 23 asserted in both languages |
| 2. Dormancy | PASS | Controller untouched; refusal + Tester-only guard intact; reader not included by Controller; production EA never references it |
| 3. Tests first (RED → GREEN) + native 40 | PASS | RED 25/25 plausible from test structure; GREEN 25/25 re-run by reviewer; native 40 recounted directly, single call site, no loop asserts, honestly UNCOMPILED |
| 4. Every refusal branch, both languages | PASS WITH LIMITATIONS | All 23 codes in both languages with matching production codes; 4 sub-cases Python-only; whitespace-only input diverges (see F2, F3) |
| 5. Unsigned-capability design honesty | PASS WITH LIMITATIONS | Description accurate: no signature check in reader, pin EMPTY, no fixture key pinned, no authentication implied; boundary design passes, native-signature mechanism + id/key equality deferred (see F4, F5) |
| 6. Controls preserved; clock not re-opened | PASS | Reader code lines contain no economics/SLTP/BEPolicy/risk/TP/stop identifier; markers only in intended files; clock files untouched |
| 7. Counts | PASS | `suites.json` recomputed: controller 329 (+40), total 3354; all other suites match Task 2 re-review + Task 3 review tables |
| 8. Tests re-run by reviewer | PASS | Activation 25 passed; six-file 206/1/21; wide 396/2/27 over 425; all 27 classified environmental; Ruff 0.17.3 clean; `.tmp/` manifest deliberately absent |
| 9. Self-found guard-test fix not weakened | PASS | Code-lines filter is sound for the stated scenario; inclusion is caught by a separate unfiltered assert |
| 10. C1–C8 + final freeze | PASS | Every C-step PENDING with owner + required evidence, no invented identity/key; freeze PENDING with ROUND11 hashes correctly labelled non-certifying |
| 11. Guards and prohibitions | PASS | All prohibitions observed; Task 1/2/3 files marker-free; report never claims native PASS |
| 12. Re-opened evidence | PASS WITH LIMITATIONS | List verified complete in substance; one mechanism correction: the harness, not just the two named case files, compiles the new definitions into every suite binary (see F6) |

## 1. Reader + Python mirror parity — PASS

- Native: `mt5/Include/AZ03/Activation.mqh:101`
  `AZActivationValidateCapability`, format `az03-activation-v1`.
  Field order (native `AZActivationFieldName`, Python `_FIELDS`) is
  identical, all 17: `id`, `evidence_id`, `binding_server`,
  `binding_login`, `binding_symbol`, `binding_magic`, `config_id`,
  `config_version`, `build_hash`, `reference_hash`,
  `owner_generation`, `expires_server`, `certificate_status`,
  `live_activation_allowed`, `review_max_age_days`, `review_key_id`,
  `verifier_source_sha256`.
- Refusal codes, in check order, identical in both implementations
  (native header list, native code order, Python docstring, Python
  code order — all four checked): `activation_capability_missing`,
  `activation_capability_version`, `activation_capability_malformed`,
  `activation_capability_missing_field`, `activation_revoked_type`,
  `activation_binding_invalid`, `activation_binding_mismatch`,
  `activation_config_mismatch`, `activation_build_invalid`,
  `activation_build_mismatch`, `activation_reference_invalid`,
  `activation_reference_mismatch`, `activation_generation_invalid`,
  `activation_generation_mismatch`, `activation_expires_invalid`,
  `activation_capability_expired`, `activation_certificate_not_passed`,
  `activation_not_allowed`, `activation_review_age_invalid`,
  `activation_review_key_revoked`, `activation_trust_missing`,
  `activation_verifier_invalid`, `activation_verifier_mismatch`
  (23 codes).
- Semantics cross-checked where the native reader delegates:
  `AZBindingValid` (`mt5/Include/AZ03/Ownership.mqh:9-10`: non-empty
  server/symbol + decimal login/magic) matches the Python
  binding-invalid check exactly; `AZDecimalID` (all digits, non-empty)
  matches the Python digit checks for login, magic, generation,
  expiry, and review age.
- The Python mirror imports only stdlib `re`; it never reads
  `TRUSTED_REVIEW_KEYS` (asserted by test, confirmed by grep — the
  string does not occur in `src/az03_native/activation.py`).
- `AZActivationCapability` is a pre-existing struct in
  `mt5/Include/AZ03/Types.mqh:480`; this task did not change `Types.mqh`.

## 2. Dormancy — PASS, with the reviewer's own judgement

Verified from code, not from the report's framing:

- `mt5/Include/AZ03/Controller.mqh` carries only the two pre-existing
  `AZActivation` matches: the `m_activation` field (`:20`) and the
  `InstallActivationEvidence` parameter (`:426`). No
  `Activation.mqh` include, no reader call, no Task 4 marker.
- `InstallActivationEvidence` (`Controller.mqh:426-431`) still refuses
  non-Tester / non-`AZ03-Test/` production with
  `release_producer_unavailable`; nothing loosens, wraps, or bypasses it.
- `EffectiveLive` (`Controller.mqh:152-163`) still requires
  `MQLInfoInteger(MQL_TESTER)`, an `AZ03-Test/` root, a verified
  activation, binding/config/build/reference/generation match,
  unexpired capability, requested Live, confirmed config, runtime
  ready, and not poisoned. No condition was removed.
- The reader is included only by the test file
  (`mt5/Tests/AZ03/ControllerCases.mqh:6`). The production EA
  (`mt5/Experts/AZ03.mq5`) includes only `AZ03Build.mqh` and
  `AZ03/Controller.mqh`; no production service references `Activation`.
- The test asserting non-inclusion
  (`tests/test_az03_native_activation.py:277`,
  `test_production_pin_stays_empty_and_guards_untouched`) reads the
  live `Controller.mqh` text — it is not a stale fixture — and
  asserts `"Activation.mqh" not in controller`, the refusal string
  present, and the Tester check present.

**Design judgement (reviewer's own, not the implementer's framing).**
The reader existing in the tree and in the test include graph while
not being wired into production is the **correct** "dormant reader in
the final source before final Observe" per the plan — it is not an
integration gap for this task. The cross-device plan (Task 4) and the
rollout plan (Task 6) both order it this way — dormant reader lands
before final Observe, capability is issued afterwards, outside source
— and the EA guide's DESIGN-ONLY section states the production
refusal "must NOT be replaced in this round" and the Tester-only
guard "must NOT be replaced, qualified, deleted, or loosened in this
round". Wiring it now, on Linux, without the ceremony, the bundle,
and Windows verification would itself be the violation. It becomes
an integration gap only if anyone later claims activation complete
without the separately-reviewed wiring step (item 5 / F4 / F5).
The single production-tree addition is the dormant include file
itself, referenced by no production path; the only modified
production-adjacent file is the test include graph
(`ControllerCases.mqh` + `suites.json`).

## 3. Tests first — PASS

- RED plausibility (history cannot be re-run, structure was checked):
  every one of the 25 tests fails before implementation — the
  `validate()` helper imports `az03_native.activation` (absent);
  the guard test reads the absent mirror file; the count test calls
  `.index("void AZActivationDormantCases()")` on text that did not
  contain it. The RED 25/25 claim is structurally sound, including
  for the guard test, whose pin/guard asserts alone would pass but
  whose mirror read fails the test as a whole.
- GREEN re-run by this reviewer: **25 passed** (see item 8).
- Native recount, by direct brace scan of
  `AZActivationDormantCases()` (`ControllerCases.mqh:850`):
  **40 `AZAssert(` occurrences, 0 in comment lines, 0 inside any
  `for`/`while` loop, braces 1/1, parens 136/136, all 40 assert names
  distinct** (5 valid + age-0 pass + 31 refusal asserts + 4 replay
  asserts). Helpers `AZActivationFixtureText` (`:810`),
  `AZActivationFixtureValidateExpected`, `AZActivationFixtureValidate`
  are each defined exactly once, contain no `AZAssert`, and the
  dormant function is called exactly once, inside the
  `AZControllerCases()` body (verified by brace scan, not just by
  the Python test's looser after-definition check — see F7).
  `Activation.mqh` balances braces 12/12, parens 159/159. This is a
  mechanical balance check, not a compile.
- Native cases are labelled UNCOMPILED in their own header comment
  and throughout the report; no native PASS is claimed anywhere
  (grep for PASS claims in the report returns only the "no native
  PASS is claimed" line and the Task 3 "reviewed PASS WITH
  LIMITATIONS" cross-reference).

## 4. Refusal branches — PASS WITH LIMITATIONS

- Code-level parity is complete: all 23 refusal codes are asserted
  in both test sets, and each asserted code matches the production
  refusal code emitted by the reader on that branch (checked
  branch-by-branch against `Activation.mqh` and `activation.py`).
  Replay is covered in both languages against different binding,
  build, config, and generation. Tampered build hash, stale verifier
  (hash mismatch) vs verifier non-hex, revoked key, and the
  revoked-type analogue (Python: bare string refuses on type;
  native: empty array element refuses as `activation_revoked_type`,
  a bare string being unpassable as a native array) are all present.
- Boundaries verified as genuine: Python
  `test_review_age_boundary_90_and_0_pass` tests both 90 and 0;
  native tests 90 via the valid fixture (age 90, all 5 valid asserts)
  and 0 via `activation_review_age_zero_passes` (StringReplace
  90 → 0). Semantics match the production rule in
  `trust_record.py:639` (`type(stamp) is not int or not 0 <= stamp
  <= REVIEW_MAX_AGE_DAYS`, max 90): 90 is the max-age boundary,
  0 is fresh, 91 refuses, non-numeric refuses — in both languages.
- Limitations (F2, F3 below): four sub-cases are Python-only, and
  one whitespace edge diverges between languages. These do not
  break the dormant reader (it grants nothing, and the code paths
  are exercised), so this is not a FAIL — but the report's §3 table
  implies broader native sub-case coverage than exists, and the
  Windows lane must either add the native asserts or explicitly
  accept branch-level coverage.

## 5. The central design honesty question — PASS WITH LIMITATIONS

Verified claims:

- (a) The reader verifies **no** Ed25519 signature anywhere: its
  code lines (comments excluded) contain no `Ed25519`, `signature`,
  or `verify` token. Signature verification lives where the report
  says it does — the existing Python verifier
  (`observe.evaluate_review` / `trust_record.check_activation_inputs`,
  `trust_record.py:587`), which the task did not change.
- (b) The production trust pin is still EMPTY:
  `src/az03_native/observe.py:155`,
  `TRUSTED_REVIEW_KEYS = MappingProxyType({})`, with an explicit
  "never pin fixture-key-1" comment.
- (c) No fixture key is pinned anywhere in production code:
  `fixture-key-1` occurs in production only inside "never pin"
  comments in `observe.py` and `trust_record.py`; all other
  occurrences are tests. The new files pin nothing.
- (d) The report does not elsewhere imply the reader authenticates
  anything: §1.2 states the forged-file limitation in terms ("a
  forged file whose fields happen to match … would pass the
  reader"), calls the guarantees "binding-integrity guarantees, not
  authorship authentication", and §12 forbids describing the reader
  "as activation, as trust, or as a Live grant".

**Judgement.** This satisfies Task 4's design portion, and the plan
does **not** require native signature verification inside this task:
rollout Task 6 orders the dormant reader before Observe and keeps
guards "until replacement is proven", and the EA guide states the
replacement native change "does not exist in this round". The
signature/transport boundary **is** adequately designed and honestly
bounded as a two-layer boundary — Layer 1: signed Ed25519 final
review + current approved trust record + passed certificate, all
before issuance; Layer 2: issuance-only-after-Layer-1 plus
private-channel transport plus native binding re-checks — with the
unsigned-capability limitation stated, not hidden, and with
dormancy as the control that makes the limitation safe today.

**Why only PASS WITH LIMITATIONS, not PASS.** Two things are
deferred, and the deferral must stay visible:

- The future native-signature mechanism itself is only sketched in
  the report ("add native signature verification (or a verified
  trusted local channel)") — no signed capability format, no MQL5
  verification design, no key-handling design exists yet (F4).
- The reader binds `evidence_id` and `review_key_id` by
  presence/non-empty (plus revocation for the key id) only: it
  takes no expected id/evidence/key parameter and compares them to
  nothing (F5). "Binds the final certificate" is therefore partial
  at reader level, and the report's field table, while accurate
  ("Non-empty"), could be misread as equality binding.

**What the future wiring step must contain** (all of it, before any
production path reads a capability file):

1. A native signature verification design (or a verified trusted
   local channel design with its own threat analysis), including a
   signed capability format — the unsigned `az03-activation-v1`
   text format must not simply be wired as-is.
2. Equality of `evidence_id` and `review_key_id` (and
   binding/build/config/reference/generation/expiry) against the
   certified values, per the guide's replacement condition step 2.
3. Wiring into `InstallActivationEvidence` / `EffectiveLive` only
   after, in order: complete evidence bundle on the final frozen
   source + verify-script exit 0, release-reviewer out-of-band
   checks, and a passing pure `request_activation()` check
   (guide replacement condition steps 1–3); the Tester-only guard
   is replaced or qualified deliberately, never silently deleted.
4. Demonstrations: a valid capability still does not open Live
   before wiring lands; a forged file refuses after wiring lands.
5. Windows/MT5 verification (compile, native suites on the changed
   closure, activation path itself).
6. Its own independent design/security review, by a real reviewer —
   not an invented identity, not the implementer self-approving —
   with the ceremony (C1–C8) complete before any activation claim.

## 6. Controls preserved; clock not re-opened — PASS

- Reader code lines (comments excluded) contain none of
  `economics`, `SLTP`, `BEPolicy`, `risk`, `TP`, `stop`, `USD`,
  `1000`, `90000`, `200`. Header prose mentions risk/BE/USD1000
  only in comments — which is exactly why the code-lines-only
  check matters, and it holds.
- No production file changed except the test include graph:
  Task 4 markers (`AZActivationDormantCases`, `ROUND13 Task 4`,
  `az03-activation-v1`) occur, outside `__pycache__`, only in the
  five intended files (report, `Activation.mqh`,
  `ControllerCases.mqh`, `activation.py`, activation test file);
  `suites.json` changes only the controller count value.
  `Controller.mqh`'s two `AZActivation` matches are pre-existing
  (lines 20, 426). Clock files (`OperatingClock.mqh`, `Clock.mqh`,
  `ClockMaintenance.mqh`) carry no Task 4 marker and predate the
  Task 4 window by file time; no clock behaviour was changed.
  Risk USD1000/order, TP 2.25R, structural SL, BE, regional locks,
  daily 3%, floor 90000, buffer 200, aggregate risk/margin are
  untouched — no file holding them was modified by this task.

## 7. Counts — PASS (recomputed)

From `mt5/Tests/AZ03/suites.json`, summed by this reviewer:

| Suite | Before | After |
|---|---|---|
| controller | 289 | **329 (+40)** |
| execution | 234 | 234 |
| broker_sessions | 133 | 133 |
| management | 403 | 403 |
| state | 86 | 86 |
| services | 348 | 348 |
| contracts / feed / h1 / ifvg / strategy / order_block / risk / replay / execution_tester / migration / observe / smoke / smoke-red | 93 / 72 / 118 / 253 / 578 / 431 / 112 / 13 / 64 / 33 / 52 / 1 / 1 | unchanged |
| **Total** | **3314** | **3354** |

- 289 + 40 = 329, and the 19-entry sum is exactly 3354; the
  pre-task sum is exactly 3314. The table matches the Task 2
  re-review (controller 289, state 86, services 348) and the Task 3
  review (execution 234, broker_sessions 133, management 403)
  on every entry, not just the named ones.
- Every added assert is a real new case: the 40 native asserts have
  40 distinct names (item 3), and the Python count-pin test
  (`test_native_activation_case_count_matches_suites_json`) asserts
  `suites.json` controller == 289 + counted asserts.

## 8. Tests re-run by this reviewer — PASS

Environment: ephemeral venv `/tmp/az03venv` (pytest 9.2.0, ruff
0.17.3), `PYTHONPATH=src:tests:scripts`, `/tmp/pytest-of-root`
cleaned between runs, same command pattern as the report
(`-q -p no:cacheprovider`).

| Run | Reviewer's result | Report's claim |
|---|---|---|
| New activation file | **25 passed** | 25 passed |
| Six-file Task 2/3 baseline (observe, broker_sessions, broker_driver, service_contracts, state, control_pack) | **206 passed, 1 skipped, 21 failed** | identical |
| Wide affected scope (activation + controller + trust_record + certificate + stage2_followups + stage4_signed_review + stage4_hardening + stage3_identity + six files) | **396 passed, 2 skipped, 27 failed over 425** (396+2+27 = 425) | identical |

Failure classification, by this reviewer (not copied from the report):

- **24 missing reference manifest**: 17 in `test_az03_native_observe.py`,
  1 in `test_az03_native_broker_sessions.py`, 4 in
  `test_az03_native_stage4_signed_review.py`, 2 in
  `test_az03_native_stage3_identity.py` — each failing with
  `FileNotFoundError` for, or an assertion naming,
  `.tmp/az03-native-reference-final/manifest.json`, at fixture
  setup before any Task 4 code runs. Two observe failures have
  "activation" in their test names
  (`test_certificate_pending_bundle_still_refuses_activation`,
  `test_clock_gate_and_activation_require_now_server`); both fail
  on the manifest fixture, not on a Task 4 line.
- **3 missing `powershell` on Linux**: Windows-only provisioner
  tests in `test_az03_native_service_contracts.py`.
- **Zero failures** in activation, controller, trust_record,
  certificate, stage2_followups, or stage4_hardening files. No
  failure names a Task 4 line. The six-file subset inside the wide
  run is unchanged from its baseline, so there is no regression
  from Task 4 in the scopes run.
- Scoped Ruff, verbatim (ruff 0.17.3):
  `ruff check src/az03_native/activation.py tests/test_az03_native_activation.py`
  → `All checks passed!` (exit 0).
- The `.tmp/` manifest was deliberately NOT regenerated: `.tmp/`
  does not exist in this tree. Regenerating it on the changed
  closure would have been wrong; the Task 2/3 baselines stand for
  their own files, and the wide figure supersedes them only for
  joint-run purposes, as the report states.

## 9. Self-found guard-test fix — PASS (not weakened)

- The original failure cause is confirmed: `Activation.mqh` header
  prose mentions `m_activation` (line 8) and `EffectiveLive`
  (line 9), so a full-text check would fail on the reader's own
  documentation. The corrected test excludes only lines whose
  stripped form starts with `//`; the header prose lines all do.
- The correction does not weaken the stated scenario. If the reader
  were actually included by `Controller.mqh` in code, the test
  still fails — via the **separate, unfiltered** assert
  `"Activation.mqh" not in controller`, which catches any include
  spelling containing that string, code or comment. If the reader's
  code itself stored into `m_activation` or called `EffectiveLive`,
  the code-lines check fails (no trailing-comment code lines exist
  in `Activation.mqh` to smuggle such a reference past the filter,
  and there are no block comments in the file).
- Residual note, safe direction: a comment-only mention of
  `Activation.mqh` in `Controller.mqh` would false-fail the test.
  That is over-strictness, not weakening, and it is acceptable.

## 10. C1–C8 and final freeze — PASS

- C1–C8 table in the report (§6): every step has an owner
  (C1 operator + reviewer; C2 reviewer + operator; C3 operator;
  C4 operator + reviewer; C5 second party / operator via second
  independent channel; C6 Windows lane / operator; C7 reviewer +
  operator; C8 operator + reviewer), status PENDING, and the exact
  evidence it must return. No identity, reviewer name, fingerprint,
  or key was invented (grep finds none); `fixture-key-1` appears in
  the C3 row only as the forbidden example (a stop condition), matching
  the guide. C5 explicitly requires a fresh trust record over the
  final frozen tree including the new `activation.py`; C7 states
  exit 0 proves neither installer nor Telegram dispositions; C8
  requires the demonstrated stale-copy refusal.
- Final freeze (§7): recorded PENDING, not complete. Tree stated as
  base `eac8318` + Task 2 + Task 3 + Task 4, and no other source
  change is claimed. ROUND11 build
  `4fe32cc47b54211c1337dd8d4b7f3dc46c60e2f69ed82bff475055621a5cc0ec`
  and reference
  `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`
  are present and explicitly labelled ROUND11-closure evidence that
  does **not** certify the new closure; no new build/reference hash
  is claimed (none exists — no Windows compile ran on Linux); the
  rule that any later change triggers revalidation / re-sign /
  recollection assessment is stated, and the C5/C7 frozen tree is
  required to include `activation.py`, `Activation.mqh`, the new
  controller cases, and the updated `suites.json`.

## 11. Guards and prohibitions — PASS

- `EffectiveLive` still Tester-only; `release_producer_unavailable`
  refusal intact (item 2). No Live, no AlgoTrading change, no
  production install/attach, no MT5 migration commit, no cutover,
  no real Telegram send, no evaluation test trades, no halt/ledger
  deletion, no history reset, no guard weakened, no fake/synthetic
  Observe evidence, no fabricated identity/key, no proof/hash/nonce
  changed to legitimise a new source (no manifest regenerated; the
  only registry change is the controller count value), no private
  data in new files (fixture values only: `fixture-server`,
  `123456`, `NAS100`, `9713`, `a`/`b`/`c`×64 hashes,
  `fixture-key-1` test-only), no optimisation/financial rerun/Pine/
  frozen-data edits, no native approval inferred from Python/static
  tests.
- Task 1 files and Task 2 / Task 3 reports and reviews are untouched:
  marker search returns nothing in them.
- The report never claims native PASS (item 3).

## 12. Re-opened evidence — PASS WITH LIMITATIONS

Verified against the report §8 list:

- Registry controller 289 → 329: re-opened, correct.
- Task 2 controller suite recount + fresh recompile owed: correct;
  Task 2 controller *code* and residuals R1–R8 neither closed nor
  re-opened: correct (no clock file touched, item 6).
- State 86 / services 348 unchanged and still Windows-pending: correct.
- Task 3 content (execution 234, broker_sessions 133, management 403)
  not re-opened in content: correct; no Task 3 case, fixture, or
  count test was modified.
- Broker/management suites compile the new definitions via the
  shared include graph but do not execute the dormant cases, counts
  unchanged: correct in consequence, imprecise in mechanism — see F6.
- Joint Python figure superseded for joint purposes only
  (396/2/27 over 425): correct; the six-file baseline stands for its
  own files (item 8).
- Nothing material is missing from the re-opened list: the
  ROUND11-build non-certification, the C5-tree inclusion of
  `activation.py`, and the Windows recount obligations are all
  recorded. One addition for the Windows lane: if it adopts the
  item-4 sub-case asserts, the registry re-opens again (329 → 333)
  and must be re-pinned.

## Findings table

| # | Severity | File:line / location | Evidence | Effect / required action |
|---|---|---|---|---|
| F1 | Low (limitation, not blocker) | `mt5/Tests/AZ03/ControllerCases.mqh` (native missing-field / config cases) + report §3 table | Native missing-field asserts remove only `expires_server` and `review_max_age_days`; native config mismatch replaces only `config_id`. Python tests additionally cover missing `id`, `evidence_id`, empty `review_key_id`, and `config_version` mismatch. Same code paths (missing-field loop; config OR-check) are exercised natively, but those sub-cases have no native assert. | Windows lane: either add the native sub-case asserts (registry 329 → 333, re-pin the count test) or record an explicit branch-level acceptance. Do not claim native sub-case parity until one of those happens. Report §3 table wording should be corrected to match whichever is chosen. |
| F2 | Low (parity note) | `src/az03_native/activation.py` (whitespace check) vs `mt5/Include/AZ03/Activation.mqh` (first-line check) | Python whitespace-only text refuses as `activation_capability_missing` (`text.strip()`); native whitespace-only text reaches the first-line check and refuses as `activation_capability_version`. The "same refusal codes" claim therefore has one edge exception. | Note only: both refuse (fail-closed), and the edge is a malformed-input case, not a security boundary. Optionally align the Python check to first-line semantics or document the exception. No action required before the Windows lane. |
| F3 | Low (runner risk, already disclosed) | `mt5/Include/AZ03/Activation.mqh` (line parsing) | Trailing-newline / blank-line handling depends on MetaEditor `StringSplit` behaviour (e.g. a double trailing newline is malformed in Python but may pass natively if trailing empties are dropped). The report's L1 already flags this as false-fail risk, not false-pass risk, for strict-equality checks. | Windows 40-case run must confirm; if it fails on trailing-newline handling, fix the reader (not the cases) and re-run. This is part of the owed controller-329 run, not a separate gate. |
| F4 | Medium (limitation, future step) | Report §6 item 2 / §10 item 2; no code location (design gap) | The future native-signature mechanism is named only ("native signature verification (or a verified trusted local channel)"); no signed capability format, MQL5 verification design, or key-handling design exists. The unsigned `az03-activation-v1` text format must never be wired as-is. | The separately-reviewed wiring step (item 5, points 1–6) must design this first. Until then the reader stays dormant and no capability file may be placed where a production EA could read it as authority. |
| F5 | Medium (limitation, future step) | `mt5/Include/AZ03/Activation.mqh:101` (parameter list) | The reader takes no expected `id` / `evidence_id` / `review_key_id` parameter: those fields are checked for non-empty (and revocation for the key id) only, never for equality to a certified value. A forged file with arbitrary ids but matching binding/build/config/generation/verifier hash passes the reader — consistent with the report's stated threat model, but "binds the final certificate" is partial at reader level. | The wiring step must add equality against certified values (guide replacement step 2) and demonstrate forged-file refusal. The dormant reader must not be described as certificate binding beyond presence + revocation until then. |
| F6 | Low (documentation correction) | Report §8 (compile-graph note) | The report attributes broker/management recompilation to `BrokerSessionsDriverCases` / `ObserveCases` including `ControllerCases.mqh`. In fact `mt5/Experts/AZ03Harness.mq5` is a single compilation unit including all case files, so **every** suite binary compiles the new definitions, and every suite is rebuilt fresh per run anyway. Management's link is via the harness, not via the two named files. | Correct §8's mechanism sentence to name the harness. No gate is missed: §10 item 1 already requires all suites recompiled fresh on the new closure with unchanged counts (except controller). |
| F7 | Informational | `tests/test_az03_native_activation.py:305` (count-pin test) | The call-site assert checks `"AZActivationDormantCases()" in text.split("string AZControllerCases()")[1]` — existence after the definition point, not strictly inside the body. This reviewer verified by brace scan that the call is in fact inside the body, exactly once, so the property holds; the test is only slightly looser than the property. | No action required. If the test is ever touched, tighten it to a body scan. |
| — | No finding | All other checked items | Guards intact, codes matched, counts reconciled, pin empty, no fixture key pinned, no private data, C1–C8 pending with owners, freeze pending, prohibitions observed. | None. |

## Complete Windows-pending list (owed, never reported as passed)

Exact commands are owed; none was run from Linux, and none may be
borrowed from an earlier closure. ROUND7/ROUND11 evidence does not
carry over to this closure.

1. **Native lane on the new closure** — fresh unique run roots,
   genuine 0 errors / 0 warnings, exact counts, via
   `scripts/test_az03_mql5.ps1` from the Windows workspace root
   with its approved terminal/MetaEditor:
   - controller — **329** assertions, 0 failures (the gate for all
     40 dormant activation asserts, including the StringSplit
     trailing behaviour, F3). If the item-4 sub-case asserts (F1)
     are added first, this becomes 333 with a re-pinned registry.
   - execution — 234 (Task 3 count, recompiled fresh).
   - broker_sessions — 133 (Task 3 count, recompiled fresh;
     includes G3 boundary confirmation).
   - management — 403 (unchanged count, recompiled fresh via the
     harness include graph).
   - Remaining suites at their §7 counts (state 86, services 348,
     and all others), plus replay, on the same closure.
   - Task 2 controller recount + recompile is part of the
     controller-329 run above, not a separate old-log reuse.
2. **Separately-reviewed future wiring step (NOT done here, NOT
   authorised by this review)** — item 5, points 1–6: native
   signature (or verified trusted local channel) design; wiring
   into `InstallActivationEvidence` / `EffectiveLive` only after
   bundle + verify exit 0 + out-of-band checks +
   `request_activation()`; `evidence_id` / `review_key_id` equality
   to certified values; forged-refuses / valid-does-not-open-Live
   demonstrations; Windows/MT5 verification; independent
   design/security review by a real reviewer.
3. **Proof revalidation on the changed closure:**
   `scripts/export_az03_native_reference.py verify` against the
   actual checkout.
4. **Full Windows lane on the new Python closure:** full
   `python -m pytest -q` on the frozen source (the 27 Linux
   environmental failures must resolve on Windows — reference
   manifest present, PowerShell present — or be explicitly
   dispositioned); scoped Ruff; `git diff --check`.
5. **Trust ceremony C1–C8** with a real operator, reviewer, and key
   owner and an independent fingerprint channel; fresh trust record
   over the final frozen tree (including `activation.py`,
   `Activation.mqh`, the new controller cases, and `suites.json`);
   fresh certificate with the current approved record. Exit 0 with
   `activation_trust: passed` and `live_activation_allowed: true`
   is required for any later activation claim; exit 2 remains
   pending, exit 1 is failed. Out-of-band installer/Telegram
   dispositions are checked separately.
6. **Real Observe-first driver run, real monitor run, real
   PowerShell installer run** on the final build; user MT5
   `committed_native` via operator native Import/Commit (not by any
   agent). Real Observe ≥ 2 full server trading days + 1 rollover +
   1 accepted setup on the FINAL build, a real monitor run, a real
   PowerShell installer run, and a real Telegram send only with
   separate permission — otherwise Telegram stays disabled with an
   explicit disabled/not-tested disposition.
7. **Real Observe-window signal diagnosis** (Task 3 plan Done item,
   still owed after Task 5 provisions Observe): pre-declared intact
   window, every setup inspected, zero unexplained discrepancy on
   any common-input differential.
8. **Carried over, NOT closed by this task:** Task 2 residuals
   (production tick plumbing R4/R5, pair-level vs per-request
   bracketing, cross-language preserved-digest byte equality R3,
   coordinator acceptances R1/R2/R6, dated-evidence coverage
   blocked); Task 3 Windows items (O1 GREEN on the runner, G3
   boundary confirmation as part of the 133 run); ROUND12 blockers
   (expired ROUND11 proposal, private state not provided, no
   Windows runner from this machine).

## Honest closing statement

Task 4's code/design portion passes independent review with the
limitations above. **Task 4 as a whole is NOT complete** (Windows
behavioral tests, C1–C8, and the freeze are all pending),
**Task 15 / release is NOT complete, Live stays disabled, and
production stays in Observe** until a real Windows runner / operator
execution provides the §Windows-pending list. The dormant reader must
never be described as activation, as trust, or as a Live grant: it is
a binding re-check that is currently unreachable from production, its
signature layer is the Python verifier with an empty production pin,
and its production wiring — with native signature verification — is
a separately-reviewed future step.
