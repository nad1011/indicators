# AZ03 ROUND13 — Task 4 report: dormant activation, independent trust, final freeze (PENDING)

- Repo: `nad1011/indicators`, branch `feature/az03-native-mql5`, base
  `eac8318d39cae8e48db615b713a469f94d6caa31`, local tree
  `~/workspace/az03/eac8318/` (no `.git` metadata).
- Task: Task 4 of
  `docs/superpowers/plans/2026-10-30-az03-cross-device-completion.md`
  (cross-device completion plan), corresponding to Task 6 of
  `docs/superpowers/plans/2026-10-30-az03-observe-to-live-rollout.md`.
- Implementer only: no subagent spawned, no push, PR, or merge, no
  `gpt-6-astra` model used. Task 1 files and Task 2 / Task 3 reports
  and reviews were read only, not modified.
- Status, stated plainly: **Task 4 code work is done in code and
  Python-mirror tests pass on Linux; the native cases are UNCOMPILED
  on Linux and are never claimed as native PASS. Production stays in
  Observe; Live stays disabled; migration stays Observe-only; the
  trust ceremony C1–C8 is PENDING; the final freeze is PENDING.
  Task 15 / release certification is NOT complete.**

## 0. Approvals in force (user, chat, 2026-10-30; recorded in the Task 1 ledger)

| # | Approval (exact scope) | What it does NOT grant |
|---|---|---|
| A1 | Do everything possible on this receiving machine | No Windows runner, MT5 terminal, private state, reviewer identity, or key |
| A2 | Clock option2 / subplan approved for execution, including same-offset refresh WITH exposure and strict gap recovery | Nothing about activation; Task 2 clock code is not re-opened by this task |
| A3 | Dormant activation DESIGN/SECURITY approved — design/security only | No Live, key, Telegram, or account mutation authority; a plan document itself grants none of these |
| A4 | Risk budget confirmed: USD 100000 × 1% = USD 1000 per order, NOT 1% of equity; fees/swap/slippage separate | No change to any other fixed parameter |

Fixed parameters otherwise unchanged and verified untouched by this
task (see §5): TP 2.25R, structural SL, sweep/rejection BE, regional
locks, multiple positions, daily 3%, floor 90000, buffer 200,
aggregate risk/margin. A chat permission creates no Windows runner,
MT5 terminal, private state, reviewer identity, or key — none has
been provided, and that absence is a pending gate, never a pass.

## 1. Design: dormant native activation reader

### 1.1 The dormancy guarantee (what was deliberately NOT changed)

`mt5/Include/AZ03/Controller.mqh` is **untouched** by this task.
In particular:

- `InstallActivationEvidence` (`Controller.mqh:426-431`) still
  refuses production with `release_producer_unavailable` ("Task14/15
  local release validation is not implemented; effective Observe
  retained") unless running under the Tester with an `AZ03-Test/`
  root. It was not loosened, wrapped, or bypassed.
- `EffectiveLive` (`Controller.mqh:152-163`) is still Tester-only:
  it requires `MQLInfoInteger(MQL_TESTER)`, an `AZ03-Test/` root, a
  verified activation, matching binding/config/build/reference/
  generation, unexpired capability, requested Live, confirmed config,
  runtime ready, and not poisoned. No condition was removed.
- The new reader file `mt5/Include/AZ03/Activation.mqh` is **not
  included by `Controller.mqh`** (verified by test
  `test_production_pin_stays_empty_and_guards_untouched`, which
  asserts `"Activation.mqh" not in controller` text). It is included
  only by the test file `mt5/Tests/AZ03/ControllerCases.mqh`.
  Its output is therefore never stored into the Controller's
  `m_activation`: the reader's code lines contain no `m_activation`
  and no `EffectiveLive` reference (checked by the same test, over
  non-comment lines only, since the header prose names the guards
  it refuses to touch).

Consequence, stated without softening: **with no capability, with
a fixture capability, or with a genuinely issued capability,
behaviour today is exactly today's Observe-only behaviour.** No
Live path opens, no `EffectiveLive` value changes, no
`InstallActivationEvidence` bypass exists. A Python boolean grants
no native authority: the Python mirror (§1.4) is a test/issuance
pre-check only, never an input to the EA.

### 1.2 Signature / transport trust boundary — precisely

There are two layers, and they must not be conflated:

**Layer 1 — Python verifier (existing production authority, unchanged
by this task).** The bytes that are actually signed are the final
review, signed Ed25519 under scheme `az03-final-review-v1` and
verified by `observe.evaluate_review()` against the pinned public
key in `observe.TRUSTED_REVIEW_KEYS`. That pin is **EMPTY** in this
tree (`src/az03_native/observe.py:155`,
`TRUSTED_REVIEW_KEYS = MappingProxyType({})`), verified by test.
`trust_record.check_activation_inputs()` additionally requires a
passed certificate with `live_activation_allowed is True`, a
`review_max_age_days` stamp that is an integer between 0 and 90
inclusive (`None` refuses; looser than 90 refuses), a trust record
passing `verify_trust_record()` against the verifier root (and the
approved hash when supplied), and a dependency lock
(`cryptography ==50.0.2`). `certificate.py:certify()` stamps
`live_activation_allowed` exactly as `status == "passed"`. None of
this code was changed by this task, and no fixture/test key was
pinned into it.

**Layer 2 — native dormant reader (new, second layer only).** The
reader verifies **no Ed25519 signature**. MQL5 in this tree has no
Ed25519 verifier, and inventing one uncompiled on Linux would be a
false claim. The reader instead re-checks every binding field of an
already-issued capability record against live EA state (§1.3). Its
authority therefore derives from the issuance process, not from
cryptography it performs:

- A capability file may be issued **only after** Layer 1 passes
  (signed review + current approved trust record + passed
  certificate, §1.5 cycle).
- The file is transported over a **private, operator-controlled
  channel** to the operator's private setup area. It is never
  committed to Git, never emailed as trust, never contains a
  private key, and never contains account credentials — only the
  binding identifiers already present in the EA configuration,
  plus hashes and ids.

**Honest limitation (threat model).** Against an attacker who can
already write the operator's private setup file, the dormant reader
alone does not authenticate the file's author: a forged file whose
fields happen to match the expected binding/build/config/generation/
verifier hash would pass the reader. That is exactly why the reader
is dormant and unwired, and why the future wiring step (§6, item 2)
must add native signature verification (or a verified trusted local
channel) under separate review before any production path reads a
capability file. What the reader **does** resist, on its own, is
replay and substitution across state: a genuine capability issued
for one binding/build/config/generation/verifier tree refuses when
presented against any different one (§3, replay rows), a stale
verifier copy refuses on hash mismatch, a revoked key refuses, an
expired capability refuses, and a tampered field refuses on the
field it tampers. Those are binding-integrity guarantees, not
authorship authentication, and this report does not claim more.

### 1.3 Capability format and lifecycle

Format `az03-activation-v1`: plain `key=value` lines, first line
exactly the format string. All 17 fields are required; unknown or
duplicate fields refuse as malformed; an empty value refuses as a
missing field.

| Field | Bound to | Native check |
|---|---|---|
| `id`, `evidence_id` | Capability / certificate evidence identity | Non-empty; `evidence_id` is the Layer-1 certificate evidence id |
| `binding_server`, `binding_login`, `binding_symbol`, `binding_magic` | Account binding | Well-formed (`AZBindingValid`: non-empty server/symbol, decimal login/magic) and exactly equal to expected binding |
| `config_id`, `config_version` | EA configuration identity | Exactly equal to expected config |
| `build_hash`, `reference_hash` | Source closure (EA build / reference) | Lowercase hex64, exactly equal to the EA's build/reference — this is what stops an old-build certificate authorising a new build |
| `owner_generation` | Single execution owner generation | Decimal integer, exactly equal to expected generation |
| `expires_server` | Capability expiry (broker server epoch) | Decimal integer, strictly greater than `now_server` (expiry at or before now refuses) |
| `certificate_status` | Layer-1 certificate | Exactly `passed` |
| `live_activation_allowed` | Layer-1 certificate flag | Exactly `true` (capitalised `True` refuses; a truthy-looking value is not accepted) |
| `review_max_age_days` | Review-age policy stamp | Decimal integer, 0–90 inclusive; absent refuses as a missing field (the text-format analogue of a `None` stamp refusing in `check_activation_inputs`); 91+ refuses |
| `review_key_id` | Signed-review key identity | Non-empty; refused if present in the caller-supplied revoked list |
| `verifier_source_sha256` | C5 approved trust record (verifier tree hash) | Lowercase hex64, exactly equal to the caller-supplied approved hash; mismatch is the stale-copy / substituted-verifier refusal |

Lifecycle: (1) reader ships in the final source **before** final
Observe — this task; (2) final Observe and final review happen on
that exact source; (3) capability is issued **afterwards, outside
source**, only after the §1.5 cycle completes; (4) the capability
is valid only while unexpired, unrevoked, and still matching the
live binding/build/config/generation/verifier hash — any later
source change, owner-generation change, config change, verifier
tree change, or revocation decision invalidates it and requires
re-issuance after revalidation (see §7 freeze rule). Revocation has
two forms, mirroring C8: immediate refusal by supplying the key id
in the revoked list, and durable revocation by removing the pin
from reviewed verifier source, issuing a new approved trust record,
and re-certifying. In native code the revoked list is a string
array, so a bare string cannot be passed at all; an empty element
refuses as `activation_revoked_type` — the native analogue of the
ROUND8 bare-string rule, enforced by the type system rather than a
runtime check. In the Python mirror the bare-string case is checked
at runtime and refuses on type, never by substring matching.

### 1.4 Python mirror (not production authority)

`src/az03_native/activation.py` implements
`validate_activation_capability()` with the same format, field
order, and refusal codes as the native reader. It imports only
`re` (stdlib) — no third-party import, so the verifier
lock-vs-import audit content is unaffected (imports remain exactly
`["cryptography"]` for the verifier scope); but the file itself is
inside the trust-record scope (every `.py` under
`src/az03_native/`), so any future C5 record must be built over a
tree that includes it (§7). The mirror takes its trust input as a
caller-supplied approved hash; it never reads
`TRUSTED_REVIEW_KEYS` (asserted by test). Its return is a
validation result (`status`/`reasons`/`details["capability"]`),
never a Live grant. Refusal-code parity between the two languages
was checked mechanically: all 23 real refusal codes appear in both
implementations and are asserted in both test sets (the only
regex-level differences are prose mentions of
`check_activation_inputs` and code prefixes, not refusal codes).

### 1.5 Certificate / build cycle (the dependency cycle, resolved)

The cycle the rollout plan names — a certificate must describe the
final build, but the activation reader must already be in that
build — is resolved by ordering, not by weakening a gate:

1. This task lands the dormant reader in source **before** final
   Observe. The reader grants nothing, so landing it early is safe.
2. Final Observe, final review, and signing happen on that exact
   frozen source (pending — §7).
3. C1–C6 produce a pinned key and a fresh trust record over the
   frozen tree (pending — §6).
4. C7 produces a fresh certificate with the current approved record
   (pending — §6).
5. Only then may the operator issue a capability file binding that
   certificate's evidence id, review key id, verifier hash, and the
   frozen build/reference/config/binding/generation, with an expiry.
6. A separately-reviewed future step wires the reader into a
   production path with native signature verification (§6, item 2).
   Until step 6, the capability file is inert by construction.

A certificate produced before the ceremony, or for an older build,
does not become valid retroactively: its build/reference (or its
verifier hash) will mismatch the live EA state and the reader
refuses.

## 2. Tests first: RED, then GREEN

Tests were written before implementation. The first run of the new
Python test file failed on all 25 tests (module
`az03_native.activation` did not exist; native function
`AZActivationDormantCases` did not exist; `suites.json` still said
289) — a genuine RED, not a staged one. After the minimum
implementation, the same file passes 25/25 on Linux (§3).

Native RED is **logical, not executed**: each native assert checks
an exact `error.code`, and removing any single reader check changes
that branch's outcome to a different code (or to success), which
fails the assert. No mutation run was executed on a Windows runner
— one cannot be run from Linux — so native RED must not be cited
as an executed RED run. What the native cases do prove, once run on
Windows, is the exact-code behaviour of each branch; what they do
not prove until then is anything about the runner (see §4, L1).

## 3. Per-branch test evidence

Python mirror tests: `tests/test_az03_native_activation.py`
(25 tests). Native cases: `AZActivationDormantCases()` in
`mt5/Tests/AZ03/ControllerCases.mqh` (40 straight-line asserts, no
assert inside a loop; called exactly once from
`AZControllerCases()`; helper functions
`AZActivationFixtureText` / `AZActivationFixtureValidate` /
`AZActivationFixtureValidateExpected` contain no `AZAssert`).
Fixture binding throughout is synthetic only (server
`fixture-server`, login `123456`, symbol `NAS100`, magic `9713`);
fixture hashes are `a`*64 build, `b`*64 reference, `c`*64 verifier;
fixture review key id is `fixture-key-1`, TEST-ONLY, never pinned.
Native cases are labelled UNCOMPILED on Linux in their own header
comment and in this report; no native PASS is claimed.

| Branch | Python test | Native assert | Refusal code | Result |
|---|---|---|---|---|
| Valid fixture capability (fields exact, `verified` true, no risk/BE fields in record) | `test_valid_fixture_capability_passes_with_exact_capability_fields` | `activation_valid_passes`, `activation_valid_ids`, `activation_valid_binding`, `activation_valid_closure`, `activation_valid_evidence` | — (passes) | Python PASS; native UNCOMPILED |
| Review-age boundary 90 and 0 pass | `test_review_age_boundary_90_and_0_pass` | `activation_review_age_zero_passes` (90 is the valid fixture) | — (passes) | Python PASS; native UNCOMPILED |
| Missing / empty capability | `test_missing_capability_refuses` | `activation_missing_refused` | `activation_capability_missing` | Python PASS; native UNCOMPILED |
| Wrong format version | `test_wrong_format_version_refuses` | `activation_wrong_version_refused` | `activation_capability_version` | Python PASS; native UNCOMPILED |
| Malformed line (no `=`) | `test_malformed_line_refuses` | `activation_malformed_line_refused` | `activation_capability_malformed` | Python PASS; native UNCOMPILED |
| Duplicate field | `test_duplicate_field_refuses` | `activation_duplicate_field_refused` | `activation_capability_malformed` | Python PASS; native UNCOMPILED |
| Unknown field | `test_unknown_field_refuses` | `activation_unknown_field_refused` | `activation_capability_malformed` | Python PASS; native UNCOMPILED |
| Missing field (expires / id / evidence / review key) | `test_missing_field_refuses` | `activation_missing_field_refused` | `activation_capability_missing_field` | Python PASS; native UNCOMPILED |
| Missing review age (field absent) | `test_missing_review_age_refuses_as_missing_field` | `activation_missing_review_age_refused` | `activation_capability_missing_field` | Python PASS; native UNCOMPILED |
| Missing key / missing trust (empty review key; empty approved verifier hash) | `test_missing_key_and_missing_trust_refuse` | `activation_missing_trust_refused` (review-key empty is covered by the missing-field branch natively) | `activation_capability_missing_field` / `activation_trust_missing` | Python PASS; native UNCOMPILED |
| Binding mismatch | `test_binding_mismatch_and_invalid_binding_refuse` | `activation_binding_mismatch_refused` | `activation_binding_mismatch` | Python PASS; native UNCOMPILED |
| Binding invalid (non-decimal login) | same | `activation_binding_invalid_refused` | `activation_binding_invalid` | Python PASS; native UNCOMPILED |
| Config mismatch (id and version) | `test_config_mismatch_refuses` | `activation_config_mismatch_refused` | `activation_config_mismatch` | Python PASS; native UNCOMPILED |
| Build mismatch / build non-hex | `test_build_mismatch_and_invalid_refuse` | `activation_build_mismatch_refused` / `activation_build_invalid_refused` | `activation_build_mismatch` / `activation_build_invalid` | Python PASS; native UNCOMPILED |
| Reference mismatch / reference non-hex | `test_reference_mismatch_and_invalid_refuse` | `activation_reference_mismatch_refused` / `activation_reference_invalid_refused` | `activation_reference_mismatch` / `activation_reference_invalid` | Python PASS; native UNCOMPILED |
| Generation mismatch / generation non-numeric | `test_generation_mismatch_and_invalid_refuse` | `activation_generation_mismatch_refused` / `activation_generation_invalid_refused` | `activation_generation_mismatch` / `activation_generation_invalid` | Python PASS; native UNCOMPILED |
| Expired at now / before now; expires non-numeric | `test_expired_capability_refuses_at_and_before_now` | `activation_expired_at_now_refused` / `activation_expired_before_now_refused` / `activation_expires_invalid_refused` | `activation_capability_expired` / `activation_expires_invalid` | Python PASS; native UNCOMPILED |
| Certificate not passed | `test_certificate_not_passed_and_not_allowed_refuse` | `activation_certificate_not_passed_refused` | `activation_certificate_not_passed` | Python PASS; native UNCOMPILED |
| Not allowed (`false`, and capitalised `True`) | same | `activation_not_allowed_refused` / `activation_not_allowed_capital_refused` | `activation_not_allowed` | Python PASS; native UNCOMPILED |
| Review age too loose (91) / non-numeric | `test_review_age_too_loose_or_non_numeric_refuses` | `activation_review_age_loose_refused` / `activation_review_age_non_numeric_refused` | `activation_review_age_invalid` | Python PASS; native UNCOMPILED |
| Revoked key | `test_revoked_key_refuses` | `activation_revoked_key_refused` | `activation_review_key_revoked` | Python PASS; native UNCOMPILED |
| Bare-string revoked list refuses on type | `test_bare_string_revoked_list_refuses_on_type` | `activation_revoked_empty_element_refused` (native type analogue: an empty array element refuses as `activation_revoked_type`, since a bare string cannot be passed as a native array) | `activation_revoked_type` | Python PASS; native UNCOMPILED, and the native form is a type-system property, not a runtime test of the Python rule |
| Stale verifier copy (old hash vs approved hash) / verifier non-hex | `test_stale_verifier_copy_refuses_on_hash_mismatch` | `activation_stale_verifier_refused` / `activation_verifier_invalid_refused` | `activation_verifier_mismatch` / `activation_verifier_invalid` | Python PASS; native UNCOMPILED |
| Tampered payload (build hash last character changed) | `test_tampered_payload_refuses` | `activation_tampered_build_refused` | `activation_build_mismatch` | Python PASS; native UNCOMPILED |
| Replay against different binding / build / config / generation | `test_replayed_capability_against_different_binding_build_config_refuses` | `activation_replay_binding_refused` / `activation_replay_build_refused` / `activation_replay_config_refused` / `activation_replay_generation_refused` | Respective mismatch codes | Python PASS; native UNCOMPILED |
| Guards untouched + pin empty | `test_production_pin_stays_empty_and_guards_untouched` | (no native equivalent; the property is about source inclusion, checked from Python) | — | Python PASS |
| Native count pin | `test_native_activation_case_count_matches_suites_json` | (counts the 40 asserts and pins `suites.json`) | — | Python PASS |

Branches that are fixture-proven only, Windows-behavioural-test-
pending: **every native branch** (all 40 asserts use fixture
bindings/hashes/key and are uncompiled). No refusal branch is
claimed as proven on the runner. The Python mirror branches are
executed on Linux (25 tests), which proves the logic, not the
native build.

## 4. Test runs actually performed (Linux, 2026-10-30)

Environment: ephemeral venv `/tmp/az03venv` (pytest 9.2.0, ruff
0.17.3); system Python 3.12.3 has no pytest. `/tmp/pytest-of-root`
cleaned between runs. Command pattern:

```
PYTHONPATH=src:tests:scripts /tmp/az03venv/bin/python -m pytest <files> -q -p no:cacheprovider
```

| Run | Result |
|---|---|
| Pre-change six-file baseline (observe, broker_sessions, broker_driver, service_contracts, state, control_pack) | **206 passed, 1 skipped, 21 failed** — confirms the Task 3 baseline exactly (see classification below) |
| New activation file, RED (before implementation) | **25 failed** — module and native function absent |
| New activation file, GREEN (after implementation) | **25 passed** |
| Wide affected scope (activation + controller + trust_record + certificate + stage2_followups + stage4_signed_review + stage4_hardening + stage3_identity + the six files; 425 tests total) | **396 passed, 2 skipped, 27 failed** |
| Scoped Ruff (`ruff check src/az03_native/activation.py tests/test_az03_native_activation.py`, ruff 0.17.3) | **All checks passed!** (exit 0) |
| Native balance checks (mechanical, not a compile) | `Activation.mqh`: braces 12/12, parens 159/159. `AZActivationDormantCases` body: braces 1/1, parens 136/136. Helper names unique in the tree; dormant function called exactly once from `AZControllerCases()`. This is **not** a compile and not native evidence. |

Failure classification for the wide run (all 27 environmental, none
naming a Task 4 line, no failed test is a new or modified Task 4
test):

- **24 missing reference manifest** (`FileNotFoundError` /
  assertion naming `.tmp/az03-native-reference-final/manifest.json`,
  fixture setup before any Task 4 code runs): 17 in
  `test_az03_native_observe.py`, 1 in
  `test_az03_native_broker_sessions.py`, 4 in
  `test_az03_native_stage4_signed_review.py`, 2 in
  `test_az03_native_stage3_identity.py`. Deliberately NOT
  regenerating the manifest on the changed closure remains correct.
- **3 missing `powershell` on Linux** (Windows-only provisioner
  tests in `test_az03_native_service_contracts.py`).

The six-file subset inside the wide run is unchanged from its
baseline (206 passed / 1 skipped / 21 failed, same split: observe
17, broker_sessions 1, service_contracts 3), so there is **no
regression** from Task 4 in the Python scopes run. Scopes not run
and why: full-branch pytest (not required by this task's scope;
the affected scopes above are the activation/trust/certificate/
controller-adjacent files plus the Task 2/3 six-file baseline);
any native run (no MetaEditor/MT5/PowerShell on Linux — see §8).

### Limitation L1 — runner geometry unproven (false-fail risk, not false-pass risk)

The native cases use fixture server epochs (1700000000 /
1700003600), fixture bindings, and fixture hashes. If MetaEditor
string handling (`StringSplit` trailing-element behaviour,
`StringReplace` semantics) differs from the assumptions in
`Activation.mqh`, the cases fail on the runner rather than passing
spuriously — the reader's checks are strict-equality checks, so a
platform difference produces a refusal, not a false acceptance.
Windows confirmation is owed (§8, item 1). The reader code
deliberately tolerates both `StringSplit` trailing-empty behaviours
(last empty line skipped only when it is the final element).

## 5. Intended controls preserved

Verified by code inspection, not by assertion alone:

- No production file was changed except the test-file include graph
  (see §9): `Controller.mqh`, `OperatingClock.mqh`,
  `BrokerSessionsDriver.mqh`, `Management.mqh`, `Execution.mqh`,
  and every risk/BE/economics constant are untouched. The two
  `AZActivation` matches in `Controller.mqh` are the pre-existing
  `m_activation` field and `InstallActivationEvidence` parameter
  (lines 20 and 426), not Task 4 changes.
- The reader's code lines (comments excluded) contain no
  `economics`, `SLTP`, `BEPolicy`, `risk`, `TP`, or `stop`
  identifier: it reads no economics, no SL/TP, and no BE policy,
  and it cannot alter any trading parameter, risk computation
  (USD 1000/order per A4), or BE logic. The Python mirror's
  capability record likewise carries no risk/stop field (asserted
  in the valid-capability test).
- Account binding, SL/TP/BE, and risk behaviour are therefore
  exactly today's behaviour — the reader is additive and dormant,
  and its only production-adjacent file is a new include that no
  production path includes.

## 6. C1–C8: NOT performed — pending checklist with owners

No ceremony step was performed, no identity/reviewer name/
fingerprint/key was invented, no fixture key was pinned, and no
private key was created, received, or transmitted. The production
pin stays EMPTY. Each step below is PENDING with its owner; the
evidence each step must return is quoted from the guide
(`docs/az03-mql5-ea.md`, C1–C8) so the Windows lane can execute it
without re-deriving it.

| Step | Owner | Status | What must happen / evidence to return |
|---|---|---|---|
| C1. Reviewer identity, verified via an independent channel | Operator + reviewer | PENDING | Operator confirms the reviewer's real identity through a channel independent of the evidence bundle (e.g. a previously established contact channel, not a file inside the bundle). Stop if identity cannot be confirmed independently. Return: channel used, date/time, reviewer identity exactly as confirmed, recorded outside the bundle. |
| C2. Second-channel fingerprint verification | Reviewer + operator | PENDING | Reviewer provides their Ed25519 public key (raw 32 bytes, as agreed) and its fingerprint through a channel independent of the bundle and, where possible, independent of the C1 channel. Operator records the fingerprint exactly as received. Stop on any mismatch, single-bundle-channel-only, or any private key offered/received. Return: both channels, fingerprint as received on each, confirmation no private key was transmitted. |
| C3. Recorded trust decision OUTSIDE the bundle | Operator | PENDING | Operator writes down, outside the bundle, reviewer identity, key id, fingerprint, date, and the exact verifier source the pin will go into, and gets it reviewed as a separate change. Stop if the decision names a test-fixture key (in particular `fixture-key-1`), a key whose private half is known to anyone other than the reviewer, or a reused key id. Return: decision record location/reference, date, reviewer, key id, fingerprint, verifier source, and its separate review record. |
| C4. Pin into reviewed verifier source | Operator + reviewer (reviewed change) | PENDING | Key id, reviewer identity, and raw public key added to `observe.py` `TRUSTED_REVIEW_KEYS` in a reviewed source change (no other guard/schema/strategy change in the same change if avoidable). Stop if the change touches any guard, pins anything other than the C2 key, or the pinned key does not match the C2 fingerprint. Return: reviewed change reference, diff confined to the pin, fingerprint recomputed from landed source matching C2. |
| C5. Second-channel pin verification + fresh trust record over the FINAL FROZEN tree only | Second party / operator via second independent channel | PENDING | Recompute the pinned key's fingerprint from the landed verifier source, compare with C2, and build a fresh trust record with `build_trust_record()` over the final frozen verifier tree only (scope: every `.py` under `src/az03_native/`, `scripts/verify_az03_native_release.py`, `contracts/az03-native-v1.schema.json`, `contracts/az03-verifier-dependencies.json`, `pyproject.toml`). Any source change after the record — including this task's new `activation.py` — invalidates it and requires a new record. A bundle-supplied record is not approval. Return: frozen-tree identifier/hash, second-channel comparison result, fresh `verifier_source_sha256`, full file map, independent channel by which the approved record was obtained. |
| C6. Dependency pin and lock-vs-import audit before approval | Windows lane / operator | PENDING | Install exactly `cryptography ==50.0.2` before an activation trust check; run `trust_record.audit_verifier_dependencies()` / the audit test on the real final frozen tree and confirm the AST scan finds exactly `["cryptography"]` and the lock audit passes. This audit is a process control, deliberately not wired into `check_activation_inputs()` — approving a record without running it would not be caught by the gate. Stop on version mismatch, imported-but-unlocked or locked-but-unimported packages, or an audit not run on the final frozen tree. Return: installed version, audit result, tree audited. |
| C7. Fresh certification only, with the current approved record | Reviewer + operator | PENDING | Only after C1–C6 may a certificate be produced for activation, signed by the newly pinned key (`az03-final-review-v1`), dated within 90 days (`REVIEW_MAX_AGE_DAYS = 90`), checked with the current approved trust record (`verify_az03_native_release.py --trust-record ...`, `--verifier-root` resolving to the executing checkout, `--approved-verifier-source-sha256` matching C5, `--revoked-review-key-id` as applicable). A pre-ceremony certificate does not become valid retroactively. Without a trust record the verify script says `activation_trust: not_checked` — exit 0 then does NOT establish verifier-source trust. Passing this gate still does NOT activate Live. Return: fresh certificate (status, `live_activation_allowed`, certification UTC), trust-check result, review date/key id, trust record reference. Out-of-band installer/Telegram dispositions are checked separately; certificate exit 0 proves neither. |
| C8. Revocation procedure, including demonstrated stale-copy refusal | Operator + reviewer | PENDING | Immediate refusal via `--revoked-review-key-id` / `revoked_key_ids` (collection of non-empty strings; a bare string refuses on type). Durable revocation: remove the pin, issue a new approved trust record, re-certify; the current record retires superseded ones. Mandatory demonstrated stale-copy refusal: run the OLD verifier tree (still containing the removed pin) against the NEW record and confirm refusal, before relying on revocation — `evaluate_review()` alone cannot know its own copy is stale. Stop if stale-copy refusal cannot be demonstrated or any step proceeds on a revoked-key certificate. Return: revocation decision record, new approved record, stale-copy refusal run, fresh re-certification result. |

Private keys stay outside Git, always. No step above may be
performed by an agent in chat; each needs the named real party.

## 7. Final freeze: PENDING (not complete)

The freeze is recorded as **PENDING**, not complete, because the
Windows final closure has not run, no C5 record exists (pin empty),
and no final Observe has been collected on this closure.

**Source tree state as of this task:** base `eac8318` + Task 2
(operating clock, fixed and re-reviewed) + Task 3 (O1/G3
follow-ups, reviewed PASS WITH LIMITATIONS) + this Task 4
(dormant reader + Python mirror + tests + this report). No other
source change was made by this task.

**Build / reference / binaries recorded so far:** the ROUND11
installed source build
`4fe32cc47b54211c1337dd8d4b7f3dc46c60e2f69ed82bff475055621a5cc0ec`
and reference
`84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`
are **ROUND11-closure evidence only**. They do NOT certify the new
closure (base + Task 2 + Task 3 + Task 4), and no new build/
reference hash is claimed here: no Windows compile ran on Linux,
so no new build hash exists to record. No binary is recorded by
this task.

**Freeze rule (explicit):** any later change — source, test,
config, pin, lock, or verifier file — triggers a
revalidation / re-sign / recollection assessment before any
release claim. In particular: a change after a C5 record is built
invalidates that record (C5); a change after final Observe
invalidates the Observe collection's closure identity; a change
after certification requires fresh certification (C7). The frozen
tree for C5/C7 purposes must include `activation.py`,
`Activation.mqh`, the new controller cases, and the updated
`suites.json` — a record built over any earlier tree is not the
approved record for this closure.

**What would make the freeze real:** Windows final closure
(§8, item 1) + C1–C8 (§6) + final Observe (§8, item 4) + a fresh
trust record and certificate over the then-frozen tree. Until all
of those exist, the correct status word is PENDING, and no frozen
final source tree is claimed.

## 8. What is re-opened for the Windows lane

Shared-file changes in this task, and exactly what they invalidate:

- **`mt5/Tests/AZ03/suites.json` (registry) — RE-OPENED.** Only the
  controller entry changed (289 → 329). Every other suite count is
  unchanged (execution 234, broker_sessions 133, management 403,
  state 86, services 348, and all others as in §9). Any Windows run
  or report citing controller 289 does not cover the new closure;
  the registry must be read as 329 from here on.
- **Task 2 controller suite evidence — RE-OPENED for recount and
  recompile only.** Task 2's controller *code* (Controller.mqh,
  OperatingClock.mqh, clock branches) was not touched, and Task 2's
  clock findings/residuals (R1–R8 in the Task 2 re-review) are
  neither closed nor re-opened by this task. But the controller
  *suite binary* now compiles 40 additional cases plus the new
  `Activation.mqh` include, so the Task 2 controller count (289)
  and any Task 2 controller compile log do not describe the new
  binary. A fresh controller compile + recount to 329 is owed.
  Task 2's other suites (state 86, services 348) are unchanged in
  count and untouched in code; they are still Windows-pending
  exactly as the Task 2 re-review recorded, and this task adds no
  new Task 2 item beyond the shared-registry note above.
- **Task 2 clock code — NOT re-opened.** No clock file, Controller
  clock branch, or Task 2 source file carries a Task 4 marker, and
  no clock behaviour was changed. (If a reproduced defect in clock
  code had forced a change, it would have been documented and
  flagged explicitly; none did.)
- **Task 3 evidence — NOT re-opened in content; recompile context
  noted.** Execution 234, broker_sessions 133, and management 403
  are unchanged; no Task 3 case, fixture, or count test was
  modified, and no Task 3 marker appears in a Task 4 file. One
  compile-graph note for the Windows lane: `BrokerSessionsDriverCases`
  and `ObserveCases` include `ControllerCases.mqh`, which now also
  includes `Activation.mqh`, so the broker/management suite
  binaries compile the new definitions too (they do not execute
  the dormant cases — only `AZControllerCases()` calls them).
  Their counts are unchanged, but any Windows lane run on the new
  closure compiles them fresh anyway (see §8, item 1), so this is
  a compile note, not a separate invalidation.
- **Task 1 files and Task 2 / Task 3 reports and reviews —
  untouched.** Verified by marker search: Task 4 markers
  (`AZActivationDormantCases`, `ROUND13 Task 4`,
  `az03-activation-v1`) appear only in the §9 files (plus
  regenerated `__pycache__`, which is git-ignored).
- **Python baselines — superseded for joint-run purposes only.**
  The six-file baseline (206/1/21) stands for its own files, but
  the joint figure after this task is the wide run in §4
  (396/2/27 over 425 tests). The 21 six-file failures and the 6
  additional stage3/stage4 failures are all environmental (§4);
  none is a Task 4 regression.

## 9. Files changed

New files (this task only):

- `mt5/Include/AZ03/Activation.mqh` — dormant native activation
  reader (`AZActivationValidateCapability` + helpers +
  `AZActivationEvidence`); not included by any production path.
- `src/az03_native/activation.py` — Python mirror
  (`validate_activation_capability`); imports stdlib `re` only.
- `tests/test_az03_native_activation.py` — 25 Python tests
  (valid, every refusal branch, replay, guards/pin, count pin).
- `docs/handoffs/2026-10-28-az03-native/continuation/round13-task4-activation-report.md`
  — this report (the only report written by this task).

Modified files (this task only):

- `mt5/Tests/AZ03/ControllerCases.mqh` — added
  `#include "Activation.mqh"`, fixture builders
  (`AZActivationFixtureText`,
  `AZActivationFixtureValidateExpected`,
  `AZActivationFixtureValidate`), `AZActivationDormantCases()`
  (40 asserts), and its single call from `AZControllerCases()`.
  No other function in the file was modified.
- `mt5/Tests/AZ03/suites.json` — controller `case_count`
  289 → 329 only (key order preserved; single value changed).

Not changed by this task: `mt5/Include/AZ03/Controller.mqh`
(guards intact), all clock files, all Task 2 / Task 3 source and
test files, Task 1 files, Task 2 / Task 3 reports and reviews,
`observe.py`, `certificate.py`, `trust_record.py`, dependency
lock, and every trading/risk/BE constant. No push, PR, or merge
was performed by this task; the pushing agent must run its own
`git diff` against `eac8318` before any push and confirm
`__pycache__` exclusion (test runs regenerate `__pycache__`
under `src/` and `tests/`, covered by `.gitignore`).

### suites.json totals before / after

| Suite | Before (Task 2 + Task 3 local) | After (this task) |
|---|---|---|
| controller | 289 | **329** (+40) |
| execution | 234 | 234 |
| broker_sessions | 133 | 133 |
| management | 403 | 403 |
| state | 86 | 86 |
| services | 348 | 348 |
| contracts | 93 | 93 |
| feed | 72 | 72 |
| h1 | 118 | 118 |
| ifvg | 253 | 253 |
| strategy | 578 | 578 |
| order_block | 431 | 431 |
| risk | 112 | 112 |
| replay | 13 | 13 |
| execution_tester | 64 | 64 |
| migration | 33 | 33 |
| observe | 52 | 52 |
| smoke | 1 | 1 |
| smoke-red | 1 | 1 |
| **Total** | **3314** | **3354** |

## 10. Complete Windows-pending list (owed, never reported as passed)

Exact commands are owed; none was run from Linux, and none may be
borrowed from an earlier closure.

1. **Native lane on the new closure** — fresh unique run roots,
   genuine 0 errors / 0 warnings, exact counts, via the native
   runner (see `scripts/test_az03_mql5.ps1`; run from the Windows
   workspace root with its approved terminal/MetaEditor):
   - `scripts/test_az03_mql5.ps1 -Suite controller` — must report
     **329** assertions, 0 failures. This is the gate for every
     native case in this round, including the 40 dormant
     activation asserts.
   - `scripts/test_az03_mql5.ps1 -Suite execution` — 234 (Task 3
     count, recompiled fresh on the new closure).
   - `scripts/test_az03_mql5.ps1 -Suite broker_sessions` — 133
     (Task 3 count, recompiled fresh).
   - `scripts/test_az03_mql5.ps1 -Suite management` — 403
     (unchanged count, recompiled fresh via the shared include
     graph).
   - Remaining suites at their §9 counts (state 86, services 348,
     and all others), plus replay, on the same closure. No native
     approval is inferred from Python/static tests.
2. **Separately-reviewed future wiring step (NOT done here, NOT
   authorised by this report).** Before any production path reads
   a capability file: (a) add native signature verification (or a
   verified trusted local channel) for the capability file, with
   its own design/security review; (b) wire the dormant reader
   into `InstallActivationEvidence` / `EffectiveLive` only under
   that review, preserving the Tester-only and
   `release_producer_unavailable` behaviour until the replacement
   path is proven; (c) demonstrate a valid capability still does
   not open Live before that wiring lands, and a forged file
   refuses after it lands. Until (a)–(c) are done, a capability
   file must never be placed where a production EA could read it
   as authority.
3. **Proof revalidation on the changed closure:**
   `scripts/export_az03_native_reference.py verify` against the
   actual checkout. ROUND7/ROUND11 evidence does not carry over.
4. **Full Windows lane on the new Python closure:** full
   `python -m pytest -q` on the frozen source (the 27 Linux
   environmental failures in §4 must resolve on Windows —
   reference manifest present, PowerShell present — or be
   explicitly dispositioned); scoped Ruff; `git diff --check`.
5. **Trust ceremony C1–C8 (§6)** with a real operator, reviewer,
   and key owner and an independent fingerprint channel; fresh
   trust record over the final frozen tree (including
   `activation.py`); fresh certificate with the current approved
   record. Exit 0 with `activation_trust: passed` and
   `live_activation_allowed: true` is required for any later
   activation claim; exit 2 remains pending, exit 1 is failed.
   The verify command shape (from the guide, C7) is
   `verify_az03_native_release.py --trust-record ...` with
   `--verifier-root` resolving to the executing checkout,
   `--approved-verifier-source-sha256` matching the C5 record,
   and `--revoked-review-key-id` as applicable — exact record
   paths are supplied by the ceremony, not invented here.
6. **Real Observe-first driver run, real monitor run, real
   PowerShell installer run** on the final build; user MT5
   `committed_native` via operator native Import/Commit (not by
   any agent). Real Observe ≥ 2 full server trading days + 1
   rollover + 1 accepted setup on the FINAL build, a real monitor
   run, a real PowerShell installer run, and a real Telegram send
   only with separate permission — otherwise Telegram stays
   disabled with an explicit disabled/not-tested disposition.
7. **Real Observe-window signal diagnosis** (Task 3 plan Done item,
   still owed after Task 5 provisions Observe): pre-declared
   intact window, every setup inspected, zero unexplained
   discrepancy on any common-input differential. Until this is
   done, Task 3's plan Done criterion is unmet even though its
   code preparation passes review.
8. **Carried over, NOT closed by this task:** Task 2 residuals
   (production tick plumbing R4/R5: `AZ03Network.mq5` never calls
   `SetBoundQuote`; pair-level vs per-request bracketing decision;
   cross-language preserved-digest byte equality R3; coordinator
   acceptances R1/R2/R6; dated-evidence coverage blocked), Task 3
   Windows items (O1 GREEN on the runner, G3 boundary confirmation
   as part of the 133 run), and the ROUND12 blockers (expired
   ROUND11 proposal, private state not provided, no Windows runner
   from this machine). See the Task 2 re-review and Task 3 review
   for the full lists; this task neither closes nor re-opens those
   items beyond §8.

## 11. Hard prohibitions observed

No Live, no AlgoTrading change, no production EA install/attach,
no MT5 migration commit, no cutover, no real Telegram send, no
evaluation test trades, no demo/evaluation ownership mixing, no
halt/ledger deletion, no history/halt/lock reset, no guard
weakened (both production guards verified intact, §1.1), no
fake/synthetic Observe evidence, no fabricated receipt/key/
reviewer identity, no self-approved trust, no proof/hash/nonce
changed to legitimise a new source, no native approval inferred
from Python/static tests, no optimisation, no financial rerun, no
Pine/frozen-data edits, no private binding/credential/ledger/
binaries in Git or in this report, no `gpt-6-astra` model. No push,
PR, merge, or force-push by this task.

## 12. Honest closing statement

Task 4 code work (dormant reader + Python mirror + tests) is
complete in code on Linux. **Task 15 / release is NOT complete,
Live stays disabled, production stays in Observe, and Windows
gates remain pending** until a real Windows runner / operator
execution provides them (§10). The dormant reader must never be
described as activation, as trust, or as a Live grant: it is a
binding re-check that is currently unreachable from production,
its signature layer is the Python verifier with an empty
production pin, and its production wiring — with native signature
verification — is a separately-reviewed future step.
