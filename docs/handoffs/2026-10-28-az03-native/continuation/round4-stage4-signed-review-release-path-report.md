# ROUND4 Stage 4 — trusted signed final-review workflow + production release-evidence path

Date: 2026-10-29. Base: `bd34aee8c06365e4c935d9dfe1a02cb148f9efbc` on
branch `feature/az03-native-mql5`, working tree `~/workspace/az03/bd34aee/`.
Work is local only: no push, PR, merge, Live enablement, AlgoTrading,
production EA install/attach, MT5 migration commit, cutover, Telegram
send, evaluation order, or deletion of halt/ledger records. No
`.superpowers/` content, private binding, credential, account journal,
or terminal file was copied into the tree, tests, or docs. All test
evidence in this stage is explicitly labelled TEST FIXTURE, never real
Observe. No production key was invented, no private key was committed,
and no guard was loosened to make a test pass.

## Status (plain statements)

- Signed final-review workflow: **verified in code, two small Python
  fixes made, 16 new tests pass**. The round 3 Ed25519 design holds
  up: signatures are really verified cryptographically, only against
  a pinned key, and the production pin is empty and fails closed.
  One reporting-precision gap was fixed (F1) and one auditability
  gap was fixed (F2); the remaining gaps are documented in §2 and
  are not bypasses — the overall certificate still fails without a
  valid signed review over the retained target.
- Release-evidence path: **designed and documented** (§4 below, and
  as a clearly-marked DESIGN section in `docs/az03-mql5-ea.md`). It
  is a design, not an activation: no Live path was added.
- Release certification is **still pending**. Live stays **disabled**.
- Guards verified untouched (§5): production
  `release_producer_unavailable` refusal, Controller Tester-only
  `EffectiveLive`, and `live_activation_allowed` exactly
  `status == "passed"`.

## 1. Current-state verification (each item with file/line)

All line numbers are post-Stage-4-edit (the certificate file grew by
the F1 block and the `certification_utc` field; see §3).

### 1.1 Ed25519 signatures are really verified, not presence-checked — PASS

- `src/az03_native/observe.py:806` `evaluate_review()`; the
  cryptographic check is at `:903`:
  `Ed25519PublicKey.from_public_bytes(public_key).verify(signature,
  b"az03-final-review-v1\n" + _canonical(signed))`, where `signed`
  is the whole review except `signature`. `InvalidSignature` is
  converted to a failure (`:905-906`). `cryptography` is a declared
  dependency (`pyproject.toml:13`, `cryptography>=43`); the venv
  already has 50.0.2 (installed in an earlier round, outside the
  tree — no install was needed or made in this stage, and no crypto
  library was vendored into the tree).
- The signed payload covers every review field except the signature
  itself, so reviewer, date, scope, verdict, `source_hashes`,
  `signature_algorithm`, `key_id`, and (on the certification path)
  `observation_identity_sha256` are all signature-bound. Changing
  any of them after signing breaks verification (covered by
  round 3 tests and by new Stage 4 tamper tests).
- Signature shape is also enforced (`:895-900`): canonical base64
  of exactly 64 bytes (re-encode comparison), so non-canonical or
  truncated encodings fail before verification.
- The schema is strict (`:837-840`): exactly the nine required
  fields (plus `observation_identity_sha256` when a target hash is
  supplied) — a review carrying a self-supplied `public_key` or a
  `signature_valid` Boolean is rejected on field shape alone, and
  the pinned key is never read from the review.

### 1.2 Verification is against a pinned reviewer key only — PASS

- `src/az03_native/observe.py:886-892`: `key_id` must be a string
  present in `TRUSTED_REVIEW_KEYS`; the pinned entry supplies both
  the reviewer identity and the raw 32-byte public key, and the
  review's `reviewer` must equal the pinned identity (`:889-890`).
  A signature valid under any other key fails (new Stage 4 test),
  as does a valid signature under an unpinned `key_id` (new test).
- No trust comes from the bundle, the caller, a flag, or the
  environment: the only trust read in `observe.py`/`certificate.py`
  is the module-level `TRUSTED_REVIEW_KEYS` (grep: no `environ` /
  `getenv` trust loading, no key parsing from review JSON anywhere
  in `src/` or `scripts/`).

### 1.3 Trust pin default EMPTY, fails closed, no private key material — PASS

- `src/az03_native/observe.py:147-151`: `TRUSTED_REVIEW_KEYS =
  MappingProxyType({})`, with the comment that provisioning happens
  "ONLY through independently reviewed verifier code/configuration,
  never from the observation bundle, review, caller flag, or
  environment". There is no fallback branch: an empty pin makes
  every review fail at `:886-887` ("not independently pinned").
  Production therefore refuses every final review today, by design.
- The registry is immutable (`MappingProxyType`); the only mutation
  in the tree is test `monkeypatch` injection, never shipped trust.
- Private-key grep over `src/`, `scripts/`, `mt5/`, and
  `docs/az03-mql5-ea.md`: no PEM, no `PRIVATE KEY` block, no
  `Ed25519PrivateKey` outside test files. Test files use either
  freshly generated keys (this stage, `Ed25519PrivateKey.generate()`)
  or the round 3 deterministic fixture key in
  `tests/test_az03_native_observe.py:46`
  (`Ed25519PrivateKey.from_private_bytes(bytes(range(32)))`).
  That fixture's private bytes are literally public in the test
  file — it must NEVER be provisioned as production trust (see
  the provisioning ceremony in §4). This is stated in the new test
  file's header and in the EA doc design section.

### 1.4 Signature binds the TARGET hash, not a caller-chosen hash — PASS on the certification path, with F1 + one documented standalone limit

- Certification path: `src/az03_native/certificate.py:770-772`
  passes the retained target hash into the review check:
  `evaluate_review(bundle.get("review"), expected_files,
  now=cert_now, expected_identity_sha256=identity_hash)`, where
  `identity_hash` is `manifest["observation_identity"]["sha256"]`
  — the release manifest's descriptor, NOT the bundle's `expected`
  and NOT any value from the review itself. `evaluate_review`
  (`observe.py:843-848`) then requires the review's signed
  `observation_identity_sha256` field to equal that retained hash
  exactly (and to be 64 lowercase hex).
- The descriptor hash is itself anchored: `_artifact()` (certificate
  `:186-196`) re-hashes the target file bytes and checks size, and
  `_observation_identity()` (`:266-285`) requires the target's
  binding to equal the release account binding and its build /
  reference hashes to equal the release closure. A review signed
  over a self-declared hash therefore fails on the certification
  path even though its signature is cryptographically valid (new
  Stage 4 adapter test: signed over hash A, verified against
  retained hash B → fails; tampered identity field → fails even
  when the tampered value matches the expected hash).
- Source-closure binding alongside: `evaluate_review` requires
  `source_hashes` to equal `expected_files` exactly
  (`observe.py:871-875`), and `certify()` supplies
  `expected_files = manifest["files"]` only when the sources gate
  passed (`certificate.py:760-762`); otherwise the review fails
  for lack of an independently checked closure. So a review cannot
  smuggle in a different file list.
- FIXED (F1, §3): before this stage, a review that passed against
  a descriptor hash kept its `final_review` gate passing even when
  the descriptor did not name a valid retained target artifact
  (corrupted target bytes, hash/size mismatch, unparsable target).
  The overall certificate already failed via the common-identity
  block, but the gate's own status was misleading — the same
  family of issue as Stage 3 F2 (broker gate). Now the gate fails
  too (see §3). Negative control performed: with F1 disabled, the
  new F1 test fails; with F1, it passes.
- DOCUMENTED LIMIT (G-S1, not a certification-path bypass):
  standalone `evaluate_review()` called WITHOUT
  `expected_identity_sha256` verifies signature + closure but
  performs NO target binding. This mirrors the already-documented
  `evaluate_clock(now_server=None)` pattern. A docstring warning
  was added (`observe.py:807-830`); no behaviour was changed,
  because round 3 adapter tests call the function without a target
  hash and the production path is always `certify()`, which
  supplies it. Standalone calls without the parameter must not be
  relied on as target evidence.

### 1.5 Certification time is NOT replaceable by caller now_utc — PASS, exact rule

Rule as found (and now tested at the certify level in this stage):

- `src/az03_native/certificate.py:522`: `certify(manifest, results,
  observation, *, now=None)`.
- `certificate.py:727-729`: inside the observation branch only,
  `cert_now = now or datetime.now(UTC)` and
  `cert_utc = int(cert_now.timestamp())`. Certification time comes
  from the verifier's own `now` argument or system UTC — never
  from the bundle.
- `certificate.py:742-749`: the clock adapter gets
  `now_utc=cert_utc`, the calendar adapter gets `now_utc=cert_utc`,
  and then, if the bundle carries `now_utc` at all, it must be an
  integer exactly equal to `cert_utc` — otherwise the calendar
  result is forced to failed with "caller now_utc differs from
  actual certification UTC", which fails the
  `current_time_calendar` gate and therefore the whole certificate
  (blockers → status failed → `live_activation_allowed` false).
  A missing bundle `now_utc` is ignored, not used: calendar/clock
  are still evaluated against `cert_utc` (new Stage 4 test).
- The production verify script
  (`scripts/verify_az03_native_release.py:45`) calls
  `certify(*inputs)` with NO `now`, so production certification
  time is system UTC. Residual, stated plainly: `certify(now=X)`
  is a verifier-controlled testability seam — whoever can invoke
  `certify` with an explicit `now` can choose certification time,
  and a bundle `now_utc` matching that chosen time would pass the
  conflict check. The protection is therefore procedural, not
  cryptographic: production runs must use the verify script (no
  `now`), and the certificate must be audited for its time.
- FIXED (F2, §3): before this stage the certificate output did not
  record which certification time was used, so a `now`-supplied
  run was not auditable from its output. The output now carries
  `certification_utc` (the `cert_utc` actually used, or `None`
  when no observation bundle was supplied). New tests assert it
  equals `int(NOW.timestamp())` in the control, conflict, and
  missing-value cases alike — proving the bundle value never
  moves it.

### 1.6 Expiry / generation / binding alongside the signature — mixed, documented

- Checked: review date must be `YYYY-MM-DD` and must not be in
  the future relative to certification time (`observe.py:850-860`,
  `now=cert_now` on the certification path). Source closure and
  target hash binding: see §1.4. Reviewer-identity binding to the
  pinned key: see §1.2. Clock-proof expiry (600 s TTL window,
  unexpired at certification server epoch, server epoch mapping
  to certification UTC within 2 s) and calendar-week freshness are
  enforced by the clock/calendar gates (`observe.py:565-660`),
  which bound how old the surrounding evidence may be — but they
  do not bound the review itself.
- NOT checked (open design points, not silently fixed here):
  - No review expiry / maximum-age window: a review dated long
    before certification still passes if closure and target are
    unchanged. Inventing a window (e.g. 30/90 days) in this stage
    would be arbitrary policy, and the strict review schema
    (unknown fields rejected) leaves no field to carry an explicit
    validity window — a window would have to be derived from the
    `date` field by a reviewed schema decision.
  - No review generation, sequence, or revocation list: the same
    review can be presented repeatedly for the same closure/target
    (correct for a non-one-time attestation), and revocation works
    only by removing the pin from reviewed verifier source and
    re-running certification with the new verifier.
  - Verifier-source provenance gap: the Python verifier source is
    NOT part of the native source closure — `native_sources()`
    (`src/az03_native/fixtures.py:91-97`) covers `mt5/**` and the
    installer scripts only, not `src/az03_native/*.py`. So
    changing/removing a pin does NOT change `build_hash`, and a
    stale verifier copy carrying an old pin would still accept old
    reviews. The design in §4 therefore requires the release record
    for any future activation to also record the verifier source
    hash, verified by the Windows lane before trusting a
    certificate. This is a process requirement on the future
    activation change, not a defect in today's fail-closed default
    (today the pin is empty in every copy).
  - Per-record clock proof/map ids remain unverified references on
    both sides (Stage 3 G3, unchanged): expiry windows and non-empty
    ids are checked, but a forged proof id with a conforming window
    passes byte checks. Closing it needs a per-record proof-binding
    design, not a unilateral patch here.

## 2. Gaps found — full list

| # | Gap | File/line | Fixed? |
|---|---|---|---|
| G-S1 | Standalone `evaluate_review` without `expected_identity_sha256` skips target binding | `observe.py:806` (param default `None`), `:843-848` (check only when supplied) | Documented (docstring warning); certification path unaffected, always supplies the retained hash |
| F1 | `final_review` gate stayed "passed" when the target artifact itself was invalid (descriptor hash not naming a valid retained target) | `certificate.py:795-814` (new block) | FIXED in code + test |
| F2 | Certificate output did not record the certification time used, so a `now`-supplied run was unauditable from its output | `certificate.py:707,727-729,991` | FIXED in code + tests |
| G-E1 | No review maximum-age / expiry window (only future-date refusal) | `observe.py:850-860` | Open design point (§4); no arbitrary window invented |
| G-E2 | No review generation / revocation list; revocation only via pin removal + re-certification | `observe.py:147-151` (pin is the only trust state) | Open design point (§4) |
| G-V1 | Verifier source not in the native closure, so pin changes don't change `build_hash`; a stale verifier copy with an old pin would still accept old reviews | `fixtures.py:91-97` (closure scope) | Open design point (§4): future activation record must carry the verifier source hash |
| G-C1 | `certify(now=X)` seam: a caller who invokes `certify` with an explicit `now` chooses certification time; bundle `now_utc` matching it passes the conflict check | `certificate.py:727` | Procedural control documented (§1.5, §4): production uses the verify script with no `now`; audit `certification_utc` |
| G3 (carried) | Per-record clock proof/map ids are unverified references (Stage 3 G3) | `observe.py` `_check_clock`, `Observe.mqh` `Recover()` | Not fixed here; needs a proof-binding design |

No gap found in: Ed25519 verification itself, pinned-key-only
verification, empty-pin fail-closed behaviour, target-hash binding
on the certification path, caller-`now_utc` conflict refusal, or
private-key hygiene. No key was committed, no test key was added to
production trust, and no check was weakened to make a test pass.

## 3. Fixes made

### F1 — final_review gate fails when the retained target artifact is invalid

`src/az03_native/certificate.py:795-814`: after the existing
"review requires retained release target identity hash" check, if
the review still passes, `_observation_identity(manifest)` is run;
on `MALFORMED` the review result is failed with "review target
artifact invalid: …". This re-validates descriptor hash/size
against file bytes plus target binding/build/reference against the
release. It is a no-op when the target validates, and it does not
change the outcome when the target is valid but the Observe /
migration / monitor adapters disagree (those legs fail on their
own). Negative control: disabling this block makes the new F1 test
fail; restoring it makes it pass.

### F2 — certificate records the certification UTC actually used

`src/az03_native/certificate.py:707` (`certification_utc = None`
initialisation), `:729` (set from `cert_utc` in the observation
branch), `:991` (emitted in the returned certificate). Additive
only: no gate semantics changed, and no existing test asserts an
exact certificate key set (verified by the regression run in §6).

### Documentation fix — standalone target-binding warning

`src/az03_native/observe.py:807-830` (`evaluate_review` docstring):
states that without `expected_identity_sha256` there is no target
check, that only `certify()` (or an explicit retained hash) gives
target binding, and that a standalone call must not be relied on
for target evidence. Behaviour unchanged.

### NOT changed (deliberately)

`mt5/Include/AZ03/Controller.mqh` (both guards), any native file,
any PowerShell installer, any strategy/risk file, any round 2/3/4
report, `~/workspace/az03/d769dc3/`, `~/workspace/az03/HEAD/`.
Fixed parameters unchanged (TP 2.25R, structural SL buffer
max(tick, 0.25 original ATR), price risk near/not over planned
100 USD at entry quote with fees/swap/slippage separate, regional
one-fill/new-structure locks, liquidity BE only after a separate
earlier close >1R then sweep/rejection over 6 contiguous candles
with body >= 0.25 original ATR, manual orders explicit consent and
SLTP only preserving TP/volume).

## 4. Production release-evidence path — DESIGN (full text)

This design is also published as a clearly-marked DESIGN section in
`docs/az03-mql5-ea.md` ("Production release-evidence path (DESIGN
ONLY — not an activation instruction)"). It is NOT an activation
instruction, and it does not satisfy itself: every item below is
still owed in evidence terms (see §7). The design states what a
future, separately approved change would have to satisfy before
`InstallActivationEvidence` could be replaced by a verified path.

### 4.1 Required evidence bundle (all of it, on the final frozen source)

1. Full pytest on the final frozen source (the exact tree that
   ships; a re-freeze after any source change invalidates earlier
   runs).
2. Native suites on the exact post-Task-14 hashes: controller,
   execution, management, services, migration, state, and the other
   suites in the release manifest registry, each with retained
   provenance (nonce, accepted run, isolation/protected-root proof)
   checked by `certificate.py` `_native()` against the release
   manifest's source closure (`build_hash` binds every file hash).
3. Real Observe, same broker, from the native writer: at least 2
   full server trading days, 1 rollover, 1 accepted setup, with
   `broker_trading_days` verified — calendar-day heartbeats alone
   never count.
4. Real broker trading-day/session evidence from a production
   driver for `BrokerSessions.mqh` wired with the same Gate
   discipline as the Observe writer (still owed), run through
   `broker_sessions.evaluate_broker_sessions` against the same
   expected identity and the same certification server epoch as
   the clock gate.
5. A real monitor run (fresh valid snapshot + service status on
   the current migration owner/root/sequence, not last-good data).
6. A real PowerShell installer run (preview, then apply, with
   installed hashes re-checked and originals kept).
7. A real Telegram send only with separate permission (never part
   of the default path; absence keeps the certificate pending on
   that leg only if the release record requires it — it is not a
   substitute for any other leg).
8. User-only MT5 `committed_native` confirmation after Observe
   import (no script commits it; `finalize-observe` only mirrors
   an existing MT5 commit and stays fail-closed without
   journal-bound native proof).
9. A trusted signed final review (§4.3), over the exact frozen
   closure and the exact retained target artifact hash.

### 4.2 How each piece is verified (adapter / gate / hash / identity leg)

- Sources/reference: `certificate.py` `_sources()` re-hashes every
  file in the native closure and compares the closure hash to
  `build_hash`; `_reference()` pins the frozen reference hash
  (`REFERENCE_HASH`) and re-verifies its file bytes.
- Native suites: one retained provenance record per suite, nonce
  unique, accepted run, isolation proof; binary provenance must
  match the accepted controller run's EA binary, closure, and
  reference.
- Observe: `observe.py` `_verify_chain()` recomputes the manifest /
  marker / record SHA chain, session machine, clock windows, and
  duplicate-setup refusal; `evaluate_observe()` counts complete
  server days, rollovers, and accepted setups.
- Broker trading days: `broker_sessions` adapter recomputes session
  manifest/marker/chain hashes and canonical session epochs, and
  requires Observe points to overlap the session windows; Stage 3
  F2 additionally anchors a passing broker result to the retained
  release target whenever a target is available.
- Clock/calendar: `evaluate_clock()` recomputes the clock proof
  against the raw map and requires it unexpired at the certification
  server epoch, with the server epoch mapping to certification UTC
  within 2 seconds; `evaluate_calendar()` reparses the raw feed and
  requires the certification week to contain certification UTC.
- Migration/monitor: `evaluate_migration()` verifies the native
  commit, archived-receipt digest, static archived/current identity,
  and retained journal publication; `evaluate_monitor()` requires a
  fresh snapshot and refuses stale or error-tailed evidence.
- Common identity: `certify()` requires the actual Observe,
  migration, and monitor identities to equal the retained target
  artifact on binding/build/config/reference, the monitor to share
  the migration root and current owner generation with a sequence
  at or after the receipt's, and the monitor currency to equal the
  release currency. A mismatch in any leg fails the certificate.
- Final review: `observe.py` `evaluate_review()` (§4.3).
- Certification time: §1.5. Production runs use
  `scripts/verify_az03_native_release.py` (no `now` → system UTC);
  the certificate's `certification_utc` must be audited against
  wall clock.

### 4.3 Who signs what, and with which key

- The final review is a strict `az03-final-review-v1` document:
  reviewer identity, date, scope, verdict `approved`, full
  `source_hashes` (must equal the current closure established by
  the sources gate), `signature_algorithm` `ed25519`, `key_id`,
  `signature`, and — on the certification path —
  `observation_identity_sha256` (must equal the retained target
  artifact hash). The signature is Ed25519 (via
  `cryptography>=43`) over `b"az03-final-review-v1\n"` + canonical
  JSON of the whole review except the signature, so algorithm,
  key, reviewer, date, scope, verdict, source hashes, and target
  hash are all signed fields: changing any of them breaks the
  signature.
- Trust is pinned in verifier source only:
  `observe.py` `TRUSTED_REVIEW_KEYS` maps `key_id` to (reviewer
  identity, raw 32-byte Ed25519 public key). The production pin is
  EMPTY by default and fails closed: an empty pin refuses every
  review, and there is no fallback to a caller-supplied key, an
  environment variable, a review-embedded key, or a Boolean. The
  verifier also requires the review's `reviewer` string to equal
  the pinned reviewer identity for that `key_id`.
- Provisioning ceremony (still owed, production step):
  authenticate the reviewer identity and the public-key fingerprint
  through a channel independent of the evidence bundle; record that
  trust decision in a separate reviewed change; pin key + identity
  in reviewed verifier source; never commit a private key, and
  never provision a test-fixture key (in particular never
  `fixture-key-1`, whose private bytes are literally in
  `tests/test_az03_native_observe.py`). The private key stays with
  the reviewer and is never placed in the repo or any bundle.
- Rotation / revocation (design, not yet exercised): removing a pin
  from reviewed verifier source makes reviews under that key fail
  on the next certification run with the new verifier, because the
  key is no longer pinned. Two limits are open design points, not
  solved by the current code: (a) the Python verifier source is NOT
  part of the native source closure (`build_hash` covers `mt5/**`
  + installer scripts only), so a stale verifier copy with an old
  pin would still accept old reviews — the release record for any
  future activation must therefore also record the verifier source
  hash and the Windows lane must verify it before trusting a
  certificate; (b) there is no review expiry window, generation, or
  revocation list — a review's date is only checked not to be in
  the future, so an old review over an unchanged closure and target
  still passes, and revocation works only by pin removal plus
  re-certification with the new verifier. If a future design adds a
  review validity window or a revocation list, it must be a reviewed
  schema decision, not a unilateral verifier change, because the
  review schema is strict (unknown fields are rejected).

### 4.4 Exact replacement condition for InstallActivationEvidence

In order, with failure at any step meaning Observe is retained and
no activation evidence is installed:

1. The evidence bundle in §4.1 is complete on the final frozen
   source, and `verify_az03_native_release.py` exits 0
   (`certificate["status"] == "passed"`, hence
   `live_activation_allowed` true). Exit 2 (pending) or 1 (failed)
   stops the sequence.
2. A separate explicit activation check
   (`observe.py` `request_activation()`, `:1164`) passes: exact
   `activate_live` operator action, explicit operator confirmation,
   capability binding/build/config/reference equal to the
   certified values, positive generation, and an expiry after the
   current server epoch (with `now_server` supplied and integer).
   This check is pure and activates nothing by itself.
3. Only then may a separately reviewed and approved native change
   replace the `release_producer_unavailable` refusal with a path
   that installs ONLY evidence satisfying (1) and (2), verified on
   Windows/MT5 — and that change must also replace or qualify the
   Tester-only `EffectiveLive` guard deliberately, with its own
   review, rather than deleting it. Until that change exists and
   is verified, any activation attempt in production still refuses
   with `release_producer_unavailable` and effective mode stays
   Observe.
4. Failure mode at every step is fail-closed: refusal, Observe
   retained, no order, no cutover, no migration commit, no deletion
   of halt/ledger records, no relabelling of evidence. A passed
   certificate alone never activates Live; the operator's explicit
   activation step and the native guard change are both still
   required.

## 5. Guards verified untouched (file/line, post-edit)

- `mt5/Include/AZ03/Controller.mqh:126` `bool EffectiveLive()` —
  Tester-only: requires `MQLInfoInteger(MQL_TESTER)`,
  `AZ03-Test/` root, verified activation, binding/config/build/
  reference/owner-generation match, unexpired activation, requested
  mode Live, confirmed configuration, runtime ready, connected
  account, not poisoned. Not edited, not loosened.
- `mt5/Include/AZ03/Controller.mqh:386-391`
  `InstallActivationEvidence()` — refuses in production with
  `release_producer_unavailable` ("Task14/15 local release
  validation is not implemented; effective Observe retained")
  unless Tester + `AZ03-Test/` root. Not edited, not loosened, and
  NO Live activation path was added anywhere in this stage.
- `src/az03_native/certificate.py:998`
  `"live_activation_allowed": status == "passed"` — exact
  equality, unchanged in semantics (line shifted only because of
  the F1/F2 additions above it). No auto-commit, cutover, or order
  path was added.
- `src/az03_native/observe.py:1164` `request_activation()` —
  unchanged; it remains a pure check that activates nothing by
  itself and still refuses without a passed certificate with
  `live_activation_allowed` true.

## 6. Tests actually run (Linux; exact counts)

Environment: `~/workspace/az03/.venv/bin/python` (Python 3.12.3,
`cryptography` 50.0.2 already present from an earlier round — no
install made in this stage), `PYTHONPATH=src:tests:scripts`,
`/tmp/pytest-of-root` cleaned between runs (512 MiB tmpfs).
No PowerShell, MT5, or MetaEditor exists on this VM, so no native
suite was run and no native result is claimed.

- New Stage 4 file alone
  (`tests/test_az03_native_stage4_signed_review.py`):
  **16 passed, 0 failed** — 12 adapter tests (valid signature,
  wrong key, different target hash, tampered identity field,
  5× tampered review fields, tampered signature bytes, empty pin,
  unpinned key id) + 4 certify tests (control with
  `certification_utc`, F1 corrupted-target, caller-`now_utc`
  conflict, missing caller `now_utc`).
- Negative control for F1: with the F1 block temporarily disabled,
  `test_certify_final_review_fails_when_target_artifact_corrupted`
  **fails** as expected; with F1 restored it passes. The
  certificate file was restored byte-identical from backup and
  the F1 block's presence re-verified by grep afterwards.
- Regression — observe + certificate + broker_sessions + stage3 +
  stage4: **131 passed, 19 failed, 0 skipped.** Every one of the
  19 failures was triaged by cause: all 19 raise
  `FileNotFoundError` for
  `.tmp/az03-native-reference-final/manifest.json` missing from
  this tree's fetch scope (17 directly, 2 via the same missing
  file inside a shared fixture builder) — the exact pre-existing
  environmental set Stage 3 reported for the same scope. No
  failure mentions `stage4`, `certificate.py` F1/F2 code, review
  signing, or `certification_utc`, and no failure is in the new
  test file.
- Narrow scope — broker_sessions + certificate + stage3 + stage4
  (the files that do not depend on the missing tree reference):
  **102 passed, 0 failed.**
- Scoped Ruff on every Python file changed:
  `ruff check src/az03_native/certificate.py
  src/az03_native/observe.py
  tests/test_az03_native_stage4_signed_review.py` — **all checks
  passed**.

## Files changed (4 code/doc files, plus this report)

- `docs/handoffs/2026-10-28-az03-native/continuation/round4-stage4-signed-review-release-path-report.md`
  (new) — this report.
- `src/az03_native/certificate.py` — F1 (final_review fails when
  the retained target artifact is invalid) and F2
  (`certification_utc` recorded in the certificate output). No
  gate semantics, guard, or adapter changed otherwise.
- `src/az03_native/observe.py` — docstring warning only, for the
  standalone-`evaluate_review` target-binding limit (G-S1). No
  behaviour changed.
- `tests/test_az03_native_stage4_signed_review.py` (new) — 16
  tests, all explicitly labelled TEST FIXTURE; adapter keys are
  freshly generated in-test; certify tests reuse the established
  test-observe review helper (whose fixture private key is public
  in the test file and must never be provisioned).
- `docs/az03-mql5-ea.md` — new clearly-marked DESIGN section
  ("Production release-evidence path (DESIGN ONLY — not an
  activation instruction)") carrying the §4 design.
- NOT changed: `mt5/Include/AZ03/Controller.mqh`, any other native
  file, any PowerShell installer, any strategy/risk file, any
  round 2/3/4 report, `~/workspace/az03/d769dc3/`, or
  `~/workspace/az03/HEAD/`.

## 7. Windows / production steps still owed (nothing here substitutes for it)

- Key provisioning ceremony (§4.3): independent authentication of
  a real reviewer identity + public-key fingerprint, recorded
  trust decision, pin in reviewed verifier source. Production
  `TRUSTED_REVIEW_KEYS` is still empty, so every production review
  still refuses by design.
- Verifier-source-hash recording for any future activation record
  (G-V1), and a reviewed decision on a review validity window /
  revocation list if the operator wants one (G-E1/G-E2) — both are
  open design points in §4, not code in this stage.
- The separately reviewed native change that would replace
  `InstallActivationEvidence`'s refusal and qualify
  `EffectiveLive` (§4.4 step 3), verified on Windows/MT5. It does
  not exist yet and must not be improvised from this design alone.
- From Stages 2–3, still owed: Windows B1 Recover run, the
  `SymbolInfoSession` end-of-list confirmation, the I2
  equal-endpoint decision, a permanent native suite case for the
  broker writer, closure re-freeze (the closure changed with
  Stage 2's new `.mqh`), a production driver for the broker writer
  with Observe-writer Gate discipline, and G1/G2 native hardening
  if the Windows lane chooses to make it (with a compile check,
  which Linux cannot provide).
- Genuine same-broker evidence still missing entirely: at least 2
  full server trading days, 1 rollover, 1 accepted setup, real
  monitor run, real PowerShell installer run, and a real Telegram
  send only with separate permission; the user-only MT5
  `committed_native` confirmation after Observe import.
- Independent whole-branch final review after ROUND3 + Stages 2 +
  3 + 4, over the final frozen source.
- The fetch-scope gap in this tree (`contracts/` schema and
  `.tmp/` frozen reference) still blocks 19 regression tests here;
  it is not a code defect, but it must be closed for a full local
  run.

## Stage status (plain statements)

- This stage wrote code, tests, and documentation locally only. No
  push, PR, merge, Live enablement, MT5 migration commit, cutover,
  Telegram send, or evaluation order was performed or authorized by
  this stage.
- Release certification is still pending.
- Live stays disabled.
