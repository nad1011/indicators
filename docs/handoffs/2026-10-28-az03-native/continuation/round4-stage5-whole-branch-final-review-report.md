# ROUND4 Stage 5 — INDEPENDENT WHOLE-BRANCH FINAL REVIEW (after ROUND4 Stages 1–4)

Date: 2026-10-29. Reviewer role: independent whole-branch final reviewer only.
No source file, implementer report, prior review, or doc was edited by this
review; the only file added is this review itself. No push, PR, merge, Live
enablement, AlgoTrading, production EA install/attach, MT5 migration commit,
cutover, Telegram send, evaluation order, demo/evaluation ownership mixing,
or deletion of halt/ledger records was performed. No native suite was run and
no skipped native test is marked PASS.

Base: repo `nad1011/indicators`, branch `feature/az03-native-mql5`, base commit
`bd34aee8c06365e4c935d9dfe1a02cb148f9efbc`. Working tree
`~/workspace/az03/bd34aee/`. The other trees (`~/workspace/az03/d769dc3/`,
`~/workspace/az03/HEAD/`) were not modified (the `HEAD` snapshot was only read
by the Stage 2/3/4 certify tests, as those stages document; this review did
not modify it either).

Read first, in order, as tasked: `CONTINUE-HERE-ROUND3.md`, every ROUND4
report and review in this `continuation/` directory (Stage 1 pull-verify;
Stage 2 broker-trading-days report, review, and re-review including the
appended fix round; Stage 3 observe-identity-provisioning report and review
including the appended I1–I4/I6 doc corrections; Stage 4 signed-review-
release-path report and review), `docs/az03-mql5-ea.md` (provisioning
Steps 0–9 and the DESIGN-ONLY release-evidence-path section), and
`round3-windows-results.json` (source hashes authoritative for the ROUND3
closure). No stage claim below was trusted; headline claims were re-derived
from the code, from hashes recomputed here, or from test runs performed here,
as stated per item.

## Verdict: PASS — at code-review level only

There is **no blocking finding in the code or tests reviewed here**. The
Python broker gate, the Stage 3 duplicate-setup and broker-target fixes, and
the Stage 4 Ed25519/target/certification-time fixes are all real, correctly
implemented, and covered by passing tests on Linux. Guards and fixed
parameters are untouched. Scoped Ruff is clean.

**Scope of this PASS, stated plainly — this is NOT release certification,
NOT Stage 2/3/4 end-to-end acceptance, and NOT a Live readiness claim:**
no native code was compiled or run on this VM (no PowerShell, MT5, or
MetaEditor — verified: `which powershell pwsh metaeditor` found none, and
`contracts/` and `.tmp/` do not exist in this tree), the 4 oversize vector
files are still unverified, the native closure has changed and has not been
re-frozen, there is no production driver for the broker writer, no trusted
review key has been provisioned, and no genuine same-broker Observe evidence
exists. Every item in §6 gates a release claim. Until those items are closed
on a Windows/MT5 lane, the honest status remains: code-review PASS only,
release certification still pending, Live stays disabled.

## 1. Tests run by this reviewer (Linux only)

Environment: `~/workspace/az03/.venv/bin/python` (Python 3.12.3),
`PYTHONPATH=src:tests:scripts`, `/tmp/pytest-of-root` cleaned between runs
(`/tmp` is a 512 MiB tmpfs; it was 1% used at run time, so no false failure
from a full tmpfs occurred in these runs). `cryptography` 50.0.2 was already
present in the venv from an earlier round; no install was made by this review.

The whole tree was **not** run: it contains unrelated research/browser suites.
Browser test files (`*_browser.py`), the `test_az03_mt5_*` files, and
`test_az03_native_send_exclusion.py` were excluded. The send-exclusion file
cannot even be collected here (`ModuleNotFoundError: No module named
'test_h1_m5_structure'`, verified by a collect-only run) — an out-of-scope
sibling-module gap, not a ROUND4 regression. The 38 `test_az03_native_*.py`
files below were each run exactly once, so the union is the plain sum.

| Scope (files) | Passed | Failed | Skipped | Errors |
|---|---|---|---|---|
| Core ROUND4: observe, observe_writer, certificate, broker_sessions, stage3_identity, stage4_signed_review (6 files) | 133 | 19 | 1 | 0 |
| Service + migration: service_contracts, service_s2, service_s3, migration, migration_native, migration_receipt, migration_strict (7 files) | 38 | 51 | 0 | 8 |
| Controller/execution/management/contracts/compare/telemetry (6 files) | 22 | 68 | 4 | 0 |
| Monitor: monitor_cli, monitor_install, monitor_install_windows, monitor_service, monitor_web, monitor_integrity (6 files) | 18 | 13 | 11 | 0 |
| Remaining native: control_pack, reference, replay, risk, strategy, ifvg, order_block, h1, timepack, state, legacy_ownership, installer, runner (13 files) | 63 | 73 | 13 | 9 |
| **Deduplicated union (38 files)** | **274** | **224** | **29** | **17** |

Core-scope per-file breakdown (reproduces the stage reports exactly):
observe 29 passed / 19 failed; observe_writer 2 passed / 1 skipped;
certificate 61 passed; broker_sessions 20 passed; stage3_identity 5 passed;
stage4_signed_review 16 passed. Total 133 / 19 / 1. This matches the Stage 4
review's with-observe_writer figure (133/19/1) and the Stage 4 report's
without-observe_writer figure (131/19/0) — the 2-pass / 1-skip difference is
exactly the observe_writer file, not a discrepancy. The Stage 3 figure
(117/19/1) plus the 16 Stage 4 tests is likewise exactly this core total.

### Failure triage (causes verified by sampling, not assumed)

- **Core 19 failures: all pre-existing environmental/fetch-scope.** Every
  one is in `test_az03_native_observe.py` and raises `FileNotFoundError`
  for `.tmp/az03-native-reference-final/manifest.json`, which is outside
  Stage 1's fetch scope and absent from this tree. No core failure mentions
  `broker_sessions`, `stage3`, `stage4`, or any ROUND4 change, and no
  failure is in a ROUND4 test file (broker 20/20, stage3 5/5, stage4 16/16
  all pass).
- **Other scopes: the same fetch-scope/environmental families, sampled:**
  missing `contracts/az03-native-v1.schema.json` (dominant cause: 64
  mentions in the remaining-native chunk, 13 in controller/execution/
  management/contracts, 11 in monitor); missing `.tmp/` frozen reference
  (14 in remaining-native); missing out-of-scope sibling modules
  (`az03_native_management_vectors`, `az03_native_contract_vectors`,
  `indicators`, `test_h1_m5_structure`); PowerShell-missing
  (`FileNotFoundError: 'powershell'`, installer/runner/monitor-install
  paths); and "missing or oversized migration input" (41 mentions in the
  migration-strict/native chunk, i.e. legacy-home inputs outside the fetch
  scope). Two monitor failures surface as assertions in a combined run but
  are `FileNotFoundError` for the schema file in isolation, so their root
  cause is the same schema gap.
- **Attribution caveat, stated honestly:** as in Stages 2–4, these failures
  were not re-run against a pristine tree (none exists in this workspace),
  so "pre-existing, not a ROUND4 regression" rests on cause sampling plus
  the facts that ROUND4 touched no migration/contracts/telemetry/monitor
  source and that no failure message implicates ROUND4 code. The failure
  counts themselves are not hidden: 224 failed + 17 errors is the Linux
  result on this fetched tree, and it is **not** a full-pytest pass.
- **No native result is claimed from Linux.** Native suites (controller 165,
  execution 197, management 403, services 264, migration 28, state 75 in
  ROUND3 counts, plus observe/execution_tester) were not run and no skipped
  native test is marked PASS anywhere in this review.

### Ruff (scoped, all Python files changed in ROUND4)

`ruff check` (ruff 0.17.3) on `src/az03_native/broker_sessions.py`,
`src/az03_native/certificate.py`, `src/az03_native/observe.py`,
`tests/test_az03_native_broker_sessions.py`,
`tests/test_az03_native_stage3_identity.py`,
`tests/test_az03_native_stage4_signed_review.py` — **all checks passed**.
No `.ps1`/script file was changed in ROUND4 (script mtimes cluster at
2026-10-29 14:14–14:16, before all ROUND4 stage files at 14:41–15:17), so no
script belongs in the ROUND4 Ruff scope; this is supporting evidence, not
a blob diff, because this tree is not a git checkout (same limitation the
Stage 3/4 reviews state).

## 2. Hash / closure review

Recomputed SHA-256 over this tree against
`round3-windows-results.json` `source_hashes` (78 files) by script, here:

- **74 MATCH, 0 MISMATCH, 4 MISSING.** The 4 missing are exactly the Stage 1
  oversize files, still absent from this tree (not in the repo's absence —
  Stage 1 reported their repo sizes): `mt5/Tests/AZ03/H1ExpectedVectors.mqh`
  (764,543 bytes, expected `7a489e11…`), `IfvgExpectedVectors.mqh`
  (691,877 bytes, `e635722b…`), `OrderBlockExpectedVectors.mqh`
  (380,961 bytes, `bc10791f…`), `StrategyExpectedVectors.mqh`
  (484,588 bytes, `3211cd76…`). **No later ROUND4 stage verified them by
  another method** — Stage 2 explicitly left them unverified-by-size-rule,
  and Stages 3–4 do not mention them. They remain unverified in this review.
- The 8 native-suite summary files in the JSON were verified MATCH by Stage 1;
  the 18 compile logs could not be reproduced through the MCP fetch (dangling
  symlinks, Stage 1 F2) and were not re-checked here — that limitation is
  carried, not resolved. The remote branch head itself was not re-verified
  from GitHub by this review; the local closure evidence is the 74/78 hash
  match above.
- **Files CHANGED in ROUND4 — the ROUND3 proofs no longer prove the new
  source, stated plainly:**
  - `mt5/Include/AZ03/BrokerSessions.mqh` (NEW, including the B1 `+4` fix;
    SHA-256 in this tree `725bbf77…`). It joins the native closure via the
    existing `mt5/Include/AZ03/*.mqh` enumeration, so the closure build hash
    changes. Windows owed: MetaEditor compile (0 errors / 0 warnings),
    a permanent committed native suite case for this writer, and a full
    closure re-freeze (new `source_hashes` entry + recomputed build hash +
    re-verification of all 78 + 1 files).
  - `src/az03_native/broker_sessions.py` (NEW), `src/az03_native/observe.py`
    (F1 duplicate-setup + Stage 4 docstring), `src/az03_native/certificate.py`
    (Stage 2 wiring, Stage 3 F2 broker-target anchoring, Stage 4 F1/F2).
    The ROUND3 `source_hashes` never covered `src/*.py` (closure scope is
    `mt5/**` + installer scripts, `fixtures.py:91-97`), so these were never
    closure-proven; they are proven here only by Linux code review + the
    passing Python tests above. Windows owed for them is indirect but real:
    the Python verifier must be re-run over Windows-produced native evidence
    (literal-byte `_verify_chain` proof for the current closure), and full
    pytest must be re-run on the final frozen source (§6).
  - Tests: `tests/test_az03_native_broker_sessions.py` (NEW, 20 tests),
    `tests/test_az03_native_stage3_identity.py` (NEW, 5 tests),
    `tests/test_az03_native_stage4_signed_review.py` (NEW, 16 tests).
    Windows owed: none directly (Python tests), but the Stage 2/3/4 tests'
    HEAD-snapshot read workaround (see §6) must be replaced before these
    tests can be relied on in a clean checkout.
  - Docs: `docs/az03-mql5-ea.md` (provisioning Steps 0–9 + DESIGN-ONLY
    release path) and the ROUND4 reports/reviews themselves. Docs are not
    closure source, but the DESIGN section's I1/I2 gaps (§5) must be closed
    before activation.
- **Files NOT changed in ROUND4:** all 74 hash-matched native closure files
  still match the ROUND3 hashes (0 mismatches), consistent with the stage
  reports' "no existing native file edited" claims. This is hash evidence
  for those files, not a git diff (this tree is not a checkout).

## 3. Stage-by-stage verification (headline claims checked against code)

### Stage 1 — pull/verify: VERIFIED (74/78, 0 mismatches)

My recomputation reproduces 74 MATCH / 0 MISMATCH / 4 MISSING exactly, with
the same 4 oversize files missing. The Stage 1 corrections C1 (EA doc exists),
C2 (StateVectors generator exists), C3 (O1 informational, increment not moved
— `Execution.mqh` sequence advance still sits after durable `Commit`),
C4 (native Observe writer exists), C5 (manual-BE wrapper exactly one import
+ one guard) were not re-derived line-by-line here except where they recur
in later stages, but the hash match for `Observe.mqh` (`ab9b9732…`),
`Controller.mqh` (`03559781…`), `Types.mqh` (`fd5d6a13…`) and
`StateVectors.mqh` (`e0031894…`) corroborates the underlying files. The
Stage 1 environment note (no `cryptography` in the then-venv) is superseded:
the venv now has 50.0.2, installed in Stage 2 outside the tree.

### Stage 2 — broker_trading_days: VERIFIED at code-review level (B1 fixed, Windows owed)

- **Real gate, not a flag:** `certificate.py:780` runs the broker adapter
  only when `"broker_sessions_root" in bundle`; no caller Boolean or day
  list is read anywhere in `certificate.py`/`broker_sessions.py`. Observation
  semantics (passed+absent → pending, passed+passed → passed,
  passed+failed → failed, observe-failed → failed) are in the code as
  reported. Broker tests 20/20 pass here.
- **Bounds:** ≤31 records, ≤8 sessions/kind/day, ≤32-day span, ≤256 KiB
  records, ≤64 KiB manifest, sessions ≤86400 s, finalize after
  `day_start + 82800` s, clock expiry within 600 s, no capture after
  `now_server`, 90-day certification window — present in
  `broker_sessions.py` as reported (module docstring bounds paragraph and
  the checks they describe). Tamper behaviour is now stated in the narrowed
  I1 form (canonical-inconsistent tamper fails even with a recomputed chain;
  a fully consistent re-write within tolerances is indistinguishable from
  genuine evidence) — verified present in the adapter docstring.
- **B1 fix:** `BrokerSessions.mqh:144` now reads
  `int pos=at+StringLen(key)+4;` with a comment stating the character
  positions (`"` at `at`, key, `"` at `at+L+1`, `:` at `at+L+2`, `[` at
  `at+L+3`, first content at `at+L+4`). The arithmetic is correct, and
  `AZBrokerSessionsParse` is the only array parser in the file, called from
  `Recover` for both session arrays. **Windows B1 Recover run over a
  session-less day is still owed** — the fix is code-reading + simulation
  only, as the Stage 2 re-review correctly ruled.
- **I1 narrowing, I3 tests, I2 unchanged:** I1 wording narrowed in report
  appendix and adapter docstring; both I3 tests present and passing (the
  valid-manifest pending test and the setup-outside-both-sessions test);
  I2 equal-endpoint promotion still present on both sides
  (`BrokerSessions.mqh:104` `if(end<=start) end+=86400;`,
  `broker_sessions.py:161-162`) with no guessed change — acceptable pending
  Windows confirmation, as the re-review ruled.
- **Not verified here:** compile, `SymbolInfoSession*` end-of-list
  confirmation, permanent native suite case, closure re-freeze, production
  broker-writer driver. All remain owed (§6).

### Stage 3 — Observe identity + provisioning: VERIFIED at code-review level

- **F1 duplicate-setup fix:** `observe.py:409-411` (`_verify_chain` tracks
  setup ids, duplicate raises), `:1004` (open reloads ids from the preserved
  chain), `:1079-1080` (producer refuses before write), `:1105` (append
  records the id). The 3 F1 tests pass here. Native side (`Observe.mqh:282`
  idempotent `AcceptedSetup`, `Recover` duplicate refusal) was checked by
  the Stage 3 review by reading; this review did not re-derive it
  line-by-line but the Python side of the mismatch is closed.
- **F2 broker-target anchoring:** `certificate.py:886` fails a passing
  broker result whose binding/build/config/reference differs from an
  available target with "common identity refused: broker session identity
  differs from retained release target"; the `target = None` initialisation
  and the no-target fallback (Stage 2 independent-adapter semantics, overall
  certificate still fails/pends) are in the code as reported. Both F2 tests
  pass here.
- **Provisioning Steps 0–9 safety:** checked against the EA doc text:
  Step 0 preview quote now matches the script exactly
  (`install_az03_native.ps1:150`: "Preview only: no files changed. Observe;
  ownership and AlgoTrading unchanged."); Step 3 now carries its own
  `-Apply` command block with `-TelemetryRoot`, `-BindingConfig`,
  `-OwnershipHome` (Stage 3 review I6, fixed in place); Step 5 has no
  apply-live command; Step 6 reserves `committed_native` to the user in
  MT5; whole-sequence stop conditions include halt, open position/order/
  amendment, wrong account, expired evidence, changed hash, any identity
  mismatch, and anything requiring chart attach, AlgoTrading/Live, real
  Telegram, or evaluation/demo orders. No step in the doc instructs
  auto-commit, cutover, halt/ledger deletion, or order closure.
- **Round 2 file-existence correction:** correct and non-revisionist —
  `docs/az03-mql5-ea.md` exists (674 lines in this tree) and the correction
  note is in the doc and the Stage 3 report, with old reports untouched.
- **I1–I4/I6 doc corrections actually present:** the Stage 3 report appendix
  carries I1 (heartbeat MATCH only at interval 60), I2 (rollover gate is
  count-only on both sides; native strictness is emission-only), I3
  (accepted-setup Controller gates attributed to the Controller, not the
  Python producer), I4 (native freeze + verifier refusal; no Python-producer
  freeze equivalent), and the EA doc carries the I6 fixes above. The
  original §1 table rows were left untouched with the appendix governing
  where they differ — auditable, as intended.
- **Carried, not fixed (assessed, acceptable for Stage 3):** G1
  (`Append()` has no session-state check; callers audited, private method),
  G2 (broker `Configure()` trusts caller identity strings; adapter refuses
  malformed binding at certification), G3 (proof/map ids unverified
  references on both sides), G4 (= Stage 2 I2), G5 (no direct Observe age
  gate — the "broker 90-day window bounds Observe" rationale is approximate,
  not proven, per the Stage 3 review; do not quote it as a freshness proof),
  G6 (native `Stop()` on an unstarted writer is a silent no-op; only caller
  is Controller shutdown). I5 (target schema carries no migration field, so
  broker migration identity is adapter-bound to caller `expected`, not to
  the target) is disclosed and carried.

### Stage 4 — signed review + release path: VERIFIED at code-review level

- **Ed25519 real verification:** `observe.py:903-905`
  (`Ed25519PublicKey.from_public_bytes(public_key).verify(signature,
  b"az03-final-review-v1\n" + _canonical(signed))`), with canonical-base64
  64-byte shape enforcement before it and a strict schema (exactly the nine
  required fields, plus `observation_identity_sha256` only when a target
  hash is supplied). No key, Boolean, or trust value is read from the review.
  Stage 4 adapter tests 12/12 (within the 16) pass here.
- **Trust pin default empty:** `observe.py:151`
  `TRUSTED_REVIEW_KEYS = MappingProxyType({})`; empty pin fails every review
  at `:886-887` ("not independently pinned"). No `environ`/`getenv` trust
  loading in the verifier; no PEM/private key outside test files in the
  changed files or EA doc design section. Production reviews still refuse
  by design.
- **Target-hash binding:** `certificate.py:770-772` passes the retained
  manifest descriptor hash (not the bundle's `expected`, not a review value)
  into `evaluate_review`, which requires the signed
  `observation_identity_sha256` to equal it exactly (`observe.py:843-848`).
  Source hashes must equal the independently checked closure
  (`:871-875`), supplied only when the sources gate passed.
- **F1:** `certificate.py:795-814` re-runs `_observation_identity(manifest)`
  when the review otherwise passes and fails the `final_review` gate with
  "review target artifact invalid: …" on `MALFORMED` — verified in the code
  as reported; the Stage 4 F1 certify test passes here.
- **F2:** `certificate.py:707` initialises `certification_utc = None`,
  `:729` sets it from `cert_utc` (verifier `now` or system UTC, never the
  bundle), `:991` emits it. The caller-`now_utc` conflict rule
  (non-integer or unequal → calendar failed) and the missing-value case
  (ignored, calendar still evaluated against `cert_utc`) are as reported;
  the 4 Stage 4 certify tests pass here.
- **Certification-time rule, exact:** production is
  `scripts/verify_az03_native_release.py:45` calling `certify(*inputs)`
  with no `now`, so production time is system UTC. The `certify(now=X)`
  seam is real (a verifier-invocation holder can choose time; a matching
  bundle `now_utc` then passes the conflict check) — it is a procedural
  control (only script invocations count; audit `certification_utc`
  against wall clock), not prevention, and F2 is auditability, not a fix
  for the seam. Stated plainly so it is not over-claimed.
- **DESIGN-ONLY release path:** the EA doc section (lines 491–674) is headed
  DESIGN ONLY, forbids following it as activation steps, states the ordered
  replacement condition (1. bundle complete + verify script exit 0, 2. pure
  `request_activation()` passes — verified pure, `observe.py:1164`, activates
  nothing by itself — 3. only then a separately reviewed, Windows/MT5-verified
  native change may replace the refusal and must deliberately replace or
  qualify `EffectiveLive` rather than deleting it, 4. failure at any step
  retains Observe). **No activation path was added:** no step in the design
  activates Live, auto-commits, cuts over, or orders. The 9-piece bundle is
  present in both the report and the doc.
- **Stage 4 review Important items — checked against the design, see §5:**
  I1 (revocation × stale verifier compound) and I2 (Telegram/installer are
  not `certify()` gates) are **not yet closed in the design text** (details
  in §5). Neither blocks this code-review PASS, because Stage 4 activates
  nothing and the pin is empty; both block any future activation.

## 4. Guards / parameters / prohibitions audit — PASS (unchanged)

Verified by reading the current files (line numbers are post-Stage-4):

- Controller Tester-only `EffectiveLive` guard untouched:
  `mt5/Include/AZ03/Controller.mqh:126` still requires `MQL_TESTER`,
  `AZ03-Test/` root, verified activation, and the other conditions
  (`:132`). Production `release_producer_unavailable` refusal untouched:
  `Controller.mqh:389` in `InstallActivationEvidence` (refuses outside
  Tester/`AZ03-Test/`). `live_activation_allowed` exactly
  `status == "passed"` (`certificate.py:998`). No Live/AlgoTrading/
  install/attach/MT5-commit/cutover/Telegram/evaluation-order path was
  added in any ROUND4 file (the single `evaluation_data_roots` mention in
  `certificate.py:681` is a manifest field name, not an order path).
- Fixed parameters, spot-verified present and untouched by ROUND4 (ROUND4
  changed no strategy/risk/management/manual-BE file):
  TP `2.25` × risk distance (`Risk.mqh:50`, `Strategy.mqh:16`); structural
  SL buffer `max(tick, 0.25 original ATR)` (`Strategy.mqh:13,16`);
  price risk capped at 100 USD (`Risk.mqh:38,43,80`) with fees/swap/slippage
  handled separately from price risk; liquidity BE shape in
  `Management.mqh` (6-candle window, rejection body `>= 0.25 original ATR`
  at `:25,28` — the full "separate earlier close >1R then sweep/rejection"
  sequence and the regional one-fill/new-structure locks were not re-audited
  here, per scope: ROUND4 touched none of those files, and the stage
  reviews record them as standing); manual orders require explicit bound
  consent (`ManualBE.mqh` `Adopt`/`AZManualConsent`), SLTP-only preserving
  TP/volume per the standing record. No numeric quantity cap was added and
  no guard was weakened.
- No private binding, credential, account journal, terminal file, or
  `.superpowers` content in any ROUND4-changed file or doc section: grep
  over the changed files returns only (a) a pre-existing `.superpowers`
  citation path in the EA doc's Task 13 paragraph, (b) "No token or
  password goes in this file or on any command line" in provisioning, and
  (c) the fixture binding (fixture-broker / login 123 / NAS100 / magic
  9713). All ROUND4 test evidence is explicitly labelled TEST FIXTURE
  (32 occurrences across the three ROUND4 test files). No
  `gpt-6-astra` model selection, strategy optimisation, or new financial
  research appears in ROUND4 work. Tasks 1–12 implementation was not redone.

## 5. Contradictions, unverifiable claims, and findings of this review

No blocking contradiction was found. The following are recorded so the next
agent does not quote a superseded or imprecise statement:

1. **Core-19 attribution (minor, record correction).** The Stage 3 report
   attributes the 19 core failures as 17 × missing `.tmp/` manifest + 2 ×
   missing `contracts/` schema. My re-derivation finds all 19 failures in
   `test_az03_native_observe.py` raising `FileNotFoundError` for the
   `.tmp/` manifest (34 mentions across tracebacks); schema-rooted failures
   occur in other scopes (contracts/telemetry/monitor), not inside the core
   19. The Stage 4 review's version (17 direct + 2 via a shared fixture
   builder, all `.tmp/`-rooted) matches my derivation. Root-cause class is
   the same (fetch-scope gap), so this changes attribution, not the verdict.
2. **Stage 4 I1 — still open (doc gap, not a Stage 4 blocker).** The design
   requires the future activation record to "also record the verifier source
   hash" and the Windows lane to verify it, but — as the Stage 4 review
   states — it does **not** specify which hash (file, directory, or
   whole-verifier digest), which field of the activation record carries it,
   or which lane checks it against what. Until that mechanism is specified
   in a reviewed design and the check itself is verified, pin-removal
   revocation is ineffective against a stale verifier copy (which would
   still accept old reviews, and old reviews over an unchanged closure/
   target still pass — no max-age window). This compounds with the absence
   of a revocation list and must be specified and verified **before any
   activation**. It does not block this PASS: the pin is empty, so there is
   nothing to revoke and no stale copy can accept anything.
3. **Stage 4 I2 — still open (doc gap, not a Stage 4 blocker).** The design
   does **not** say explicitly that Telegram and the PowerShell installer
   run are out-of-band release-record checks and that verify-script exit 0
   alone never covers them. Item 7 still carries the imprecise wording
   "absence keeps the certificate pending on that leg only if the release
   record requires it", although there is no Telegram or installer gate in
   `certificate.py` (no `telegram`/`Telegram` in `certificate.py`,
   `observe.py`, or `verify_az03_native_release.py` — confirmed by the
   Stage 4 review and consistent with the code read here). Before any
   activation, the design must say explicitly: which record, checked by
   whom, enforces the Telegram and installer items, so exit 0 is never
   quoted as covering them. This is a design-precision gap to close before
   activation, not a Stage 4 blocker: the design also states Telegram is
   never a substitute for any other leg, and nothing here activates Live.
4. **Stage 2 broader-sweep counts are not comparable to this review's
   union** (Stage 2: 252/223/29/17 over 36 files with a different file set,
   including `send_exclusion` handling differences). Different scope, not a
   contradiction. This review's union (274/224/29/17 over 38 files) is the
   figure to quote for the scopes listed in §1.
5. **Unverifiable from Linux (carried, not assumed):** native compile/run
   results for any ROUND4 file; the 4 oversize vector hashes; the 18
   compile-log hashes (dangling symlinks); any claim that depends on a real
   broker API (`SymbolInfoSession*` end-of-list, equal-endpoint sessions,
   genuine session/tick evidence); the Stage 3 report's "259 lines before
   this stage" figure for the EA doc (no pristine pre-Stage-3 copy exists
   here — immaterial, as the Stage 3 review notes); and byte-level
   non-edit proofs for files outside the hash closure (no git checkout).
6. **No new regression found by this review.** No ROUND4 test file fails;
   no failure in any scope mentions ROUND4 code; the only new Python
   behaviour since ROUND3 is the broker gate, the Stage 3 fixes, and the
   Stage 4 fixes, all covered by passing tests.

## 6. COMPLETE outstanding list for the next machine

In order of gating strength. Nothing in this list is optional for a release
claim; items marked "before activation" are additionally hard gates for Live.

### Windows / native lane (must be done on Windows/MT5; Linux cannot substitute)

1. **Stage 2 B1 Recover run:** compile the temporary harness
   (`AZ03BrokerSessionsCheck.mq5` sketch in the `.mqh` header, 0 errors /
   0 warnings) and drive `AppendDay` for a session-less day, restart, and
   call `Recover` over the collection containing it; confirm chain position
   is restored and appending can continue.
2. **`SymbolInfoSession*` end-of-list confirmation** against the real broker
   API (`Collect` treats the first `false` return as end-of-list; if a later
   index can exist after an early `false`, sessions would be silently
   truncated and the Python adapter could not detect it).
3. **I2 equal-endpoint decision:** confirm whether the broker ever returns
   equal endpoints for a genuine 24 h session; if never, reject
   `raw_from == raw_to` outright on **both** sides (native + Python) instead
   of promoting to 24 h.
4. **Permanent committed native suite case** for the broker writer (the
   temporary harness is uncommitted by design and must not be presented as
   suite evidence).
5. **Native Observe writer compile/run with literal-byte `_verify_chain`
   proof** for the **current** closure (not the ROUND3 closure): run the
   writer in the real MT5 lane, confirm its bytes pass the Python verifier,
   at interval 60 (the native value — Python accepts 60..3600, native
   `Recover()` refuses non-60 manifests), exercising the F1-equivalent
   native behaviour (repeated setup call yields one annotation; a hand-built
   duplicate chain is refused by `Recover()`).
6. **G1/G2 native hardening, if the Windows lane chooses it, with a compile
   check:** session-state enforcement inside `Observe.mqh Append()`, and
   identity-shape validation in broker `Configure()` (currently
   length-checks only; certification stays fail-closed via the Python
   adapter, but the native layer gap remains).
7. **Closure re-freeze:** add `BrokerSessions.mqh` to `source_hashes`,
   recompute the closure build hash, and re-verify all 79 files; then re-run
   the native suites on the exact post-Task-14 + BrokerSessions hashes
   (controller, execution, management, services, migration, state, observe,
   execution_tester) with retained provenance (nonce, accepted run,
   isolation/protected-root proof) checked by `certificate.py _native()`.
8. **4 oversize vector files:** verify `H1ExpectedVectors.mqh`,
   `IfvgExpectedVectors.mqh`, `OrderBlockExpectedVectors.mqh`,
   `StrategyExpectedVectors.mqh` against the ROUND3 expected hashes by a
   method outside the size cap (git checkout or raw blob read) — or, after
   the re-freeze, against the new closure hashes. Until then the closure is
   74/78 verified, 0 mismatched, 4 unverified — never "fully verified".
9. **Production broker-writer driver:** wire `CAZBrokerSessionsWriter` into
   the Controller/service with the same Gate/ownership discipline as the
   Observe writer, or document a harness-only production path and its
   authenticity limit. Until one exists, broker session output from the
   temporary harness must not be presented as production-lane evidence,
   and `broker_trading_days` stays pending for production purposes.

### Evidence (genuine, same broker — fixtures never count)

10. **Real Observe, same broker:** at least 2 full server trading days,
    1 rollover, 1 accepted setup, from the native writer, with
    `broker_trading_days` verified (calendar-day heartbeats alone never
    count). No setup → extend the window; gaps, odd days, and synthetic
    data do not substitute.
11. **Real monitor run** on the correct account (fresh valid snapshot +
    service status, not last-good data) and **real PowerShell installer run**
    (preview, then apply, hashes re-checked, originals kept).
12. **Real Telegram send only with separate permission** (never part of the
    default path; see I2 in §5 — its enforcement must be specified as an
    out-of-band release-record check before activation).
13. **User-only MT5 `committed_native` confirmation** after Observe import
    (no script commits it; `finalize-observe` only mirrors an existing MT5
    commit and stays fail-closed without journal-bound native proof).

### Trust / activation (before any activation — hard gates)

14. **Trusted review-key provisioning ceremony:** independent authentication
    of a real reviewer identity + public-key fingerprint through a channel
    independent of the evidence bundle; recorded trust decision; pin in
    reviewed verifier source. Production `TRUSTED_REVIEW_KEYS` is still
    empty, so every production review still refuses by design. Never
    provision a test-fixture key, in particular never `fixture-key-1`
    (private bytes literally in `tests/test_az03_native_observe.py:46`).
    Eventually name a reviewed signing helper (Stage 4 M1: currently no
    signing tooling is shipped; a wrong canonical form fails closed, so this
    is operational, not a bypass).
15. **Stage 4 I1 — verifier-source-hash mechanism:** specify the hash scope
    (file / directory / whole-verifier digest), the activation-record field
    that carries it, and the checking lane, and verify that check — before
    any activation relies on pin-removal revocation. (See §5 item 2.)
16. **Stage 4 I2 — out-of-band enforcement:** state explicitly in the design
    that Telegram and installer items are out-of-band release-record checks
    (which record, checked by whom), so verify-script exit 0 is never quoted
    as covering them. (See §5 item 3.)
17. **Reviewed decision on review validity window / revocation list** if the
    operator wants one (currently: no max-age — only future-date refusal;
    no generation/sequence/revocation list; revocation = pin removal +
    re-certification with the new verifier). Any such design must be a
    reviewed schema decision, because the review schema is strict (unknown
    fields rejected).
18. **The separately reviewed native change replacing the
    `release_producer_unavailable` refusal and qualifying `EffectiveLive`**
    (design step 3, ordered after a passed certificate + a passed pure
    `request_activation()` check). **It does not exist yet** and must not be
    improvised from the design alone; it must be verified on Windows/MT5,
    and it must replace or qualify the Tester-only guard deliberately rather
    than deleting it.

### Test / tree hygiene (before relying on the suite in a clean checkout)

19. **Fetch-scope gap:** bring `contracts/az03-native-v1.schema.json` and
    the `.tmp/az03-native-reference-final/` frozen reference into this
    tree's proper fetch scope, or replace the Stage 2/3/4 tests'
    HEAD-snapshot read workaround with a committed fixture. As it stands,
    the I3(a) / Stage 3 / Stage 4 certify tests fail with an explicit
    fetch-scope message in a clean checkout (or after push, where no
    sibling `HEAD` tree exists) even though the code is correct, and 19
    core + many other tests fail on this tree for the same gap.
20. **Full pytest on the final frozen source** (the exact tree that ships;
    a re-freeze after any source change invalidates earlier runs) — not just
    the task scopes in §1. The Linux result on this fetched tree
    (274/224/29/17 over 38 native files, with the fetch-scope failures in §1)
    is not that run.
21. **Task 13 O1 disposition (informational, not a guarantee):** the receipt
    proves durable reconciliation, not that every post-commit action
    succeeded; consumers still check readiness/exact sample/pending
    intent/commit-before-send; the increment was not moved, and moving it
    would break late-readiness recovery. Carry as informational only.

## Plain statements (as tasked)

- **Task 15 is NOT complete in full.** In code at Linux code-review level,
  the broker/session producer (`BrokerSessions.mqh`), its Python verifier
  (`broker_sessions.py`), and the certificate wiring exist and pass their
  tests — and the EA doc itself says "Task15 remains incomplete" on exactly
  the grounds in §6 items 1–9 (not compiled or run on Windows, no production
  driver, no permanent native suite case, no genuine evidence). Task 15
  becomes complete only when the Windows lane, the production driver, the
  closure re-freeze, and the genuine same-broker evidence in §6 are done.
- **Release certification is still pending.** `round3-windows-results.json`
  records `release_certified: false, live_enabled: false`, and nothing in
  ROUND4 changes that: no certificate has passed on real evidence, the pin
  is empty, and the activation change does not exist.
- **Live stays disabled.** Production still refuses with
  `release_producer_unavailable`, `EffectiveLive` is still Tester-only, and
  `live_activation_allowed` is still exactly `status == "passed"`.

## Stage status (plain statements)

- This review wrote only this review file, pushed nothing, and changed no
  guard, parameter, gate, or source file.
- Blocking findings: none in code or tests reviewed here. Outstanding gates
  in §6 are acceptance/evidence gates, not new code defects — but they block
  any release or Live claim exactly as stated.
- Release certification is still pending.
- Live stays disabled.
