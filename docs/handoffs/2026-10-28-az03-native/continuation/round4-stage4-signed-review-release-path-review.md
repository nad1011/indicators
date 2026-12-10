# ROUND4 Stage 4 — INDEPENDENT REVIEW of trusted signed final-review workflow + production release-evidence path

Date: 2026-10-29. Reviewer role: independent review only. No source
file was edited by this review (the only file it adds is this review
itself; a temporary negative-control edit to `certificate.py` during
review was restored and verified byte-identical against its backup
before this review was written, and test-run `__pycache__`
directories were removed). No push, PR, merge, Live enablement,
AlgoTrading, production EA install/attach, MT5 migration commit,
cutover, Telegram send, evaluation order, demo/evaluation ownership
mixing, or deletion of halt/ledger records was performed. No native
suite was run and no skipped native test is marked PASS. The
implementer report, the Stage 2 and Stage 3 reports and reviews, and
`docs/az03-mql5-ea.md` were read, but none of their claims were
trusted; every check below was re-derived from the code, from tests
and probes run by this reviewer, or both.

Report under review:
`docs/handoffs/2026-10-28-az03-native/continuation/round4-stage4-signed-review-release-path-report.md`
Base: `bd34aee8c06365e4c935d9dfe1a02cb148f9efbc`, working tree
`~/workspace/az03/bd34aee/`. The other trees
(`~/workspace/az03/d769dc3/`, `~/workspace/az03/HEAD/`) were not
modified (the HEAD snapshot was only read by the Stage 4 certify
tests, as in Stages 2–3). The implementer report and earlier reports
were not edited.

## Verdict: PASS — code-review scope only

F1 and F2 are both real gaps and both fixes are correct. Ed25519
verification is real cryptographic verification against a pinned key
only, the production pin is empty and fails closed, target-hash
binding on the certification path uses the retained manifest target
(not a review-supplied value), certification time comes from
`certify(now=...)` or system UTC and is now auditable via
`certification_utc`, and the release-evidence design in the report
(§4) and in the EA doc is a future replacement condition only — it
adds no activation, auto-commit, cutover, or order path. The
documented open gaps (no review max-age, no revocation list,
verifier source outside the native closure, unverified per-record
proof/map ids, the `certify(now=X)` seam, standalone
`evaluate_review` target binding) are accurately stated and are
acceptable as documented open gaps for Stage 4, because the pin is
empty today and no activation path exists yet. Two of them compound
into a hard requirement for any future activation (see I1), and one
design-precision point about out-of-band bundle items needs
clarifying before activation (see I2) — neither blocks this Stage 4
PASS, because Stage 4 itself activates nothing.

**Scope of this PASS, stated plainly:** this is a code-review PASS,
not Stage 4 acceptance end-to-end and not release certification.
No native code was compiled or run on this VM (no PowerShell, MT5,
or MetaEditor), no key provisioning ceremony was performed, and no
real Observe, monitor, installer, or Telegram evidence exists yet.
The Windows/production steps in §7 still gate any release claim.

Release certification is still pending. Live stays disabled.

## 1. Ed25519 verification — REAL, not presence-only: confirmed

- `src/az03_native/observe.py:903-905`:
  `Ed25519PublicKey.from_public_bytes(public_key).verify(signature,
  b"az03-final-review-v1\n" + _canonical(signed))`, where `signed`
  is the whole review except `signature` (`:902`). `InvalidSignature`
  is converted to a failure (`:905-906`). The implementer's cited
  line numbers check out exactly (verify at :903, pin at :886-892,
  pin default at :151).
- The signed payload covers every review field except the signature
  itself — reviewer, date, scope, verdict, `source_hashes`,
  `signature_algorithm`, `key_id`, and (on the certification path)
  `observation_identity_sha256` — because `signed` is built from
  all review items except `signature`, and `_canonical` is sorted
  keys with `,`/`:` separators and ASCII escaping (`:153-154`).
- Shape is enforced before verification (`:895-900`): base64 with
  `validate=True`, exactly 64 bytes, re-encode equality — so
  non-canonical or truncated encodings fail before the
  cryptographic check.
- Schema is strict (`:837-840`): exactly the nine required fields,
  plus `observation_identity_sha256` only when a target hash is
  supplied. My probes confirm the claimed consequences: a review
  carrying an extra `public_key` field fails, and a review carrying
  an extra `signature_valid` Boolean fails — both on field shape
  alone, before any key is consulted. There is no code path that
  reads a key from the review, a Boolean from the review, or a key
  from anywhere other than `TRUSTED_REVIEW_KEYS`.
- My probe set (7 ephemeral pytest probes, run alongside the Stage 4
  file, all passing) plus the shipped tests cover the required
  matrix: valid signature passes; wrong-key signature fails with
  "verification failed"; signature over target hash A verified
  against retained hash B fails; tampered identity field fails
  even when the tampered value matches the expected hash (the
  signature, not the equality check, does the work there);
  tampering each of scope, verdict, date, `source_hashes`, and
  reviewer fails; tampered signature bytes (re-encoded
  canonically) fail. No self-supplied-key, Boolean, or unpinned
  path passes in any probe.

## 2. Trust pin — required, pinned identity, empty by default, fail-closed: confirmed

- `src/az03_native/observe.py:886-892`: `key_id` must be a string
  present in `TRUSTED_REVIEW_KEYS`; the pinned entry supplies both
  the reviewer identity and the raw 32-byte public key, and the
  review's `reviewer` must equal the pinned identity (`:889-890`).
  My probe confirms the cross-key case: a document validly signed
  under key B, with `key_id` "key-b", but a `reviewer` string
  belonging to key A, fails on the pinned-identity check.
  A pinned public key of the wrong length also fails (`:891-892`).
- `src/az03_native/observe.py:147-151`:
  `TRUSTED_REVIEW_KEYS = MappingProxyType({})`, with the comment
  that provisioning happens "ONLY through independently reviewed
  verifier code/configuration, never from the observation bundle,
  review, caller flag, or environment". Grep over `src/`,
  `scripts/`, and `mt5/` finds no `environ`/`getenv` trust loading
  and no key parsing from review JSON anywhere in the verifier
  (the only `environ` mention is that comment itself). The only
  assignment to `TRUSTED_REVIEW_KEYS` in `src/`/`tests/`/`scripts/`
  is the module-level empty definition plus test `monkeypatch`
  injection — never shipped trust.
- Private-key hygiene: no PEM block, no `PRIVATE KEY` string, and
  no `Ed25519PrivateKey` outside test files in `src/`, `scripts/`,
  `mt5/`, or `docs/az03-mql5-ea.md`. Test keys are only in test
  files and are clearly labelled: the Stage 4 adapter tests
  generate fresh keys in-test (`Ed25519PrivateKey.generate()`),
  the Stage 4 file header and the EA doc design section both warn
  that `fixture-key-1` (whose private bytes are literally in
  `tests/test_az03_native_observe.py:46`,
  `Ed25519PrivateKey.from_private_bytes(bytes(range(32)))`) must
  NEVER be provisioned, and the certify-level tests pin only the
  public half of that fixture key via `monkeypatch`.
- Empty-pin behaviour is fail-closed with no fallback branch: with
  the pin empty, every review fails at `:886-887` ("not
  independently pinned"), including a cryptographically genuine
  signature (shipped test + my probe logic agree). Production
  therefore still refuses every final review today, by design.

## 3. Target-hash binding and F1 — REAL gap, CORRECT fix

- Certification path: `src/az03_native/certificate.py:770-772`
  passes the retained target hash into the review check:
  `evaluate_review(bundle.get("review"), expected_files,
  now=cert_now, expected_identity_sha256=identity_hash)`, where
  `identity_hash` is `manifest["observation_identity"]["sha256"]`
  — the release manifest's descriptor, NOT the bundle's `expected`
  and NOT any value from the review itself.
  `observe.py:843-848` then requires the review's signed
  `observation_identity_sha256` to equal that retained hash exactly
  (and to be 64 lowercase hex). Source-closure binding alongside:
  `observe.py:871-875` requires `source_hashes` to equal
  `expected_files` exactly, and `certificate.py:760-762` supplies
  `expected_files = manifest["files"]` only when the sources gate
  passed; otherwise `expected_files` is `None` and the review
  fails for lack of an independently checked closure.
- F1 was a real gap: before this stage, a review that passed
  against a descriptor hash kept its `final_review` gate passing
  even when the descriptor did not name a valid retained target
  artifact, because `evaluate_review` compares against the
  descriptor's stated hash, never re-validating the artifact the
  descriptor points at. The overall certificate already failed via
  the common-identity block, but the gate's own status was
  misleading — the same family as Stage 3 F2 (broker gate). The
  fix (`certificate.py:795-814`) is correct and narrow: only when
  the review still passes, `_observation_identity(manifest)` is
  re-run; on `MALFORMED` the review result fails with "review
  target artifact invalid: …". `_observation_identity`
  (`:266-285`) re-hashes target file bytes and checks size via
  `_artifact` (`:186-196`), and checks target binding/build/
  reference against the release — so corrupted bytes, hash/size
  mismatch, and unparsable targets are all caught.
- Verification by this reviewer, beyond the shipped test:
  (a) the shipped F1 test (corrupted target bytes) passes with
  F1 and, in my own negative control, FAILS when the F1 block is
  temporarily disabled and passes again after the file is
  restored byte-identical; (b) my additional probe corrupts the
  descriptor differently — descriptor `size` incremented with
  file bytes untouched, so the review still matches the descriptor
  hash — and the `final_review` gate still fails with the
  "target artifact invalid" reason. F1 is therefore not tied to
  the one corruption shape in the shipped test.
- F1 scope note (not a bypass, see minor finding M3): F1 only
  fires when the review otherwise passes. Other invalid-target
  shapes fail earlier with different reasons (e.g. a non-hex
  descriptor hash makes `evaluate_review` fail on the target-hash
  check, and the "review requires retained release target identity
  hash" guard at `certificate.py:787-789` covers a missing
  descriptor hash). In every shape the gate fails; only the
  reason string differs.

## 4. Certification time and F2 — rule confirmed, seam assessed as acceptable with the documented production rule

- `src/az03_native/certificate.py:522`:
  `certify(manifest, results, observation, *, now=None)`.
  `:727-729`: inside the observation branch only,
  `cert_now = now or datetime.now(UTC)`,
  `cert_utc = int(cert_now.timestamp())`, and the new
  `certification_utc` is set from `cert_utc`. Certification time
  comes from the verifier's own `now` argument or system UTC —
  never from the bundle.
- `:742-749`: clock and calendar adapters get `now_utc=cert_utc`,
  and then, if the bundle carries `now_utc` at all, it must be an
  integer exactly equal to `cert_utc` — otherwise the calendar
  result is forced to failed with "caller now_utc differs from
  actual certification UTC", which fails the
  `current_time_calendar` gate and therefore the whole
  certificate. A missing bundle `now_utc` is ignored, not used:
  calendar/clock are still evaluated against `cert_utc` (shipped
  test confirms). A non-integer bundle value (including a bool,
  since the check uses `type(...) is not int`) also fails.
- F2 is a real auditability gap and the fix is correct and
  additive: `certificate.py:707` initialises
  `certification_utc = None`, `:729` sets it in the observation
  branch, `:991` emits it in the returned certificate. It is
  `None` when no observation bundle was supplied at all, and it
  is set from `cert_utc` (not from any bundle value) in the
  control, conflict, and missing-value cases alike — all three
  shipped certify tests assert exactly that. No gate semantics
  changed, and no existing test asserts an exact certificate key
  set (confirmed by the regression run in §6).
- The residual seam is real and the implementer's claim about it
  is correct: my probe confirms that `certify(now=X)` together
  with a bundle `now_utc` equal to `int(X.timestamp())` produces
  NO "caller now_utc differs" reason and records
  `certification_utc == int(X.timestamp())`. Whoever can invoke
  `certify` with an explicit `now` can choose certification time,
  and a matching bundle value passes the conflict check. This is
  NOT a blocking defect for Stage 4, for three reasons:
  (1) the bundle alone cannot move certification time — the seam
  requires control of the verifier invocation itself, which is
  already the trust root for the whole certificate;
  (2) production is defined as `scripts/verify_az03_native_release.py`,
  which calls `certify(*inputs)` with NO `now` (verified at
  `scripts/verify_az03_native_release.py:45` — the script
  passes only the three parsed inputs), so production time is
  system UTC; (3) F2 makes a `now`-supplied run auditable from
  its output, which is the correct mitigation short of trusted
  timestamping. The production rule that must be carried forward
  is: only script invocations count as production certification,
  and `certification_utc` must be audited against wall clock.
  F2 is auditability, not prevention — the implementer states
  this plainly, and this review agrees.

## 5. Release-evidence-path design — complete, safe, purely a future replacement condition

Checked against both the Stage 4 report (§4) and the EA doc
section `docs/az03-mql5-ea.md:491-674` ("Production
release-evidence path (DESIGN ONLY — not an activation
instruction)"):

- 9-piece bundle: full pytest on the final frozen source; native
  suites on the exact post-Task-14 hashes with retained provenance
  checked by `certificate.py` `_native()` against the release
  closure; real Observe ≥2 full same-broker trading days + 1
  rollover + 1 accepted setup with `broker_trading_days` verified
  (calendar heartbeats alone never count); real broker
  trading-day/session evidence from a production driver wired with
  Observe-writer Gate discipline (still owed, honestly marked);
  real monitor run (fresh snapshot + service status, not
  last-good); real PowerShell installer run (preview then apply,
  hashes re-checked, originals kept); real Telegram only with
  separate permission; user-only MT5 `committed_native` (no
  script commits it; `finalize-observe` only mirrors); trusted
  signed final review over the exact frozen closure and retained
  target hash. All nine are present in both documents.
- Per-piece verification is specified at the adapter/gate/hash/
  identity level (sources/reference re-hashing, native provenance
  binding, Observe chain/session/clock/duplicate-setup checks,
  broker session manifest/marker/chain + canonical epochs + Stage 3
  F2 target anchoring, clock 600 s TTL with server-epoch-to-
  certification-UTC within 2 s, calendar reparse with week
  containment, migration/monitor identity, common identity across
  all legs, final review, certification time per §4 above).
- Who signs what: the reviewer signs the strict
  `az03-final-review-v1` document; trust is pinned in reviewed
  verifier source only (`TRUSTED_REVIEW_KEYS` maps `key_id` to
  reviewer identity + raw public key); provisioning ceremony is
  specified (independent authentication of identity + public-key
  fingerprint, recorded trust decision, pin in reviewed verifier
  source, never a private key, never `fixture-key-1`); rotation/
  revocation is specified as pin removal + re-certification, with
  its open limits stated (see §6).
- Exact ordered replacement condition for
  `InstallActivationEvidence`: (1) the §4.1 bundle complete on
  the final frozen source AND `verify_az03_native_release.py`
  exits 0 (`status == "passed"`, hence `live_activation_allowed`
  true; exit 2 pending or 1 failed stops the sequence) → (2) pure
  `request_activation()` (`observe.py:1164`, verified: exact
  `activate_live` action, explicit operator confirmation,
  capability binding/build/config/reference equal to certified
  values, positive generation, expiry after current server epoch
  with integer `now_server` required) passes → (3) only then a
  separately reviewed, Windows/MT5-verified native change may
  replace the refusal with a path installing ONLY evidence
  satisfying (1) and (2), and must also replace or qualify the
  Tester-only `EffectiveLive` guard deliberately rather than
  deleting it. Failure at any step = Observe retained, no order,
  no cutover, no migration commit, no deletion of halt/ledger.
- No activation path is added here: I found no step in the design
  that would activate Live, auto-commit, cut over, or order.
  `request_activation()` is pure (returns a capability dict, does
  not mutate or install), the design states explicitly that a
  passed certificate alone never activates Live, and the design
  section header forbids following it as steps to enable Live.
  One design-precision caveat is I2 below (out-of-band bundle
  items), but it does not create an activation path.

## 6. Open gaps documented by the implementer — assessed

- No review max-age window (only future-date refusal,
  `observe.py:850-860`): ACCEPTABLE as a documented open gap for
  Stage 4. My probe confirms an ancient review date (2020-01-01)
  passes when closure and target are unchanged — the behaviour
  the implementer discloses. Inventing a window here would be
  arbitrary policy, and the strict schema leaves no field to carry
  a validity window. It becomes a decision for the future
  activation design, not a Stage 4 blocker, because no review can
  activate anything today (pin empty, no activation path).
- No generation/revocation list (revocation = pin removal +
  re-certification): ACCEPTABLE as documented for Stage 4, with
  the compounding caveat in I1. A repeated presentation of the
  same review for the same closure/target is correct for a
  non-one-time attestation; revocation-by-pin-removal is sound
  only if the re-certification actually runs under the new
  verifier — which is exactly the G-V1 point.
- Verifier source NOT in the native closure
  (`fixtures.py:91-97` covers `mt5/**` + installer scripts only,
  confirmed: `native_sources()` enumerates `mt5/Include/AZ03` and
  `mt5/Tests/AZ03` `.mqh` files plus the two harness/installer
  scripts, not `src/az03_native/*.py`): ACCEPTABLE as a documented
  open gap for Stage 4, BLOCKING for any future activation. Today
  the pin is empty in every copy, so a stale verifier copy can
  accept nothing. The design correctly requires the future
  activation record to carry the verifier source hash, verified
  by the Windows lane before trusting a certificate. See I1 for
  what is still unspecified about that requirement.
- Per-record clock proof/map ids remain unverified references
  (Stage 3 G3, unchanged): ACCEPTABLE as a carried disclosed
  limitation. Expiry windows and non-empty ids are checked, but a
  forged proof id with a conforming window passes byte checks on
  both sides. Closing it needs a per-record proof-binding design,
  not a Stage 4 patch. It does not block Stage 4, which changes
  nothing in that area.
- Standalone `evaluate_review` without `expected_identity_sha256`
  skips target binding (G-S1): CONFIRMED and correctly handled
  for Stage 4. My probe confirms a standalone call with no target
  parameter passes a signature over a review carrying no target
  field at all. The new docstring warning (`observe.py:807-830`)
  states this plainly, and the production path (`certify()`)
  always supplies the retained hash. The implementer's claim of
  "docstring warning only, no behaviour change" is consistent
  with the evidence: the only "Stage 4" marker in `observe.py`
  is that docstring, and no other Stage 4 logic marker appears
  in the file. No behaviour change was needed, because changing
  the default would break the round 3 adapter tests that call
  the function without a target hash — and the safe default for
  the certification path is already enforced by `certify()`.
- `certify(now=X)` seam (G-C1): assessed in §4 — acceptable with
  the documented production rule, not blocking.

## 7. Important findings (not blocking this PASS, must be closed before any activation)

- I1 — Revocation + stale verifier compound: the two open gaps
  (no revocation list, verifier outside the closure) are each
  acceptable alone, but together they mean pin-removal revocation
  is ineffective against a stale verifier copy: a stale copy with
  the old pin still accepts old reviews, and an old review over an
  unchanged closure/target still passes (no max-age). The design
  requires the future activation record to carry the verifier
  source hash, but neither the report nor the EA doc specifies
  the mechanism: which hash (file, directory, or whole-verifier
  digest), which field of the activation record carries it, and
  which lane checks it against what. Before any activation, that
  mechanism must be specified in a reviewed design and the check
  must itself be verified — otherwise "pin removal + re-
  certification" is a revocation story that a stale copy defeats.
  This does not block Stage 4: the pin is empty, so there is
  nothing to revoke and no stale copy can accept anything.
- I2 — Two bundle items are not `certify()` gates: Telegram and
  the PowerShell installer run appear in the 9-piece bundle, but
  there is no Telegram or installer gate in `certificate.py`
  (grep finds no `telegram`/`Telegram` in `certificate.py`,
  `observe.py`, or `verify_az03_native_release.py`), and the
  report's item-7 wording ("absence keeps the certificate pending
  on that leg only if the release record requires it") is
  imprecise — absence of a Telegram send cannot pend a
  certificate that has no Telegram leg. The correct reading, and
  the one the design's step (1) implies, is that these two items
  are out-of-band release-record checks, enforced by the future
  activation procedure, not by `verify_az03_native_release.py`
  exit 0 alone. Before any activation, the design should say so
  explicitly (which record, checked by whom), so that "exit 0"
  is never quoted as covering Telegram or installer evidence.
  This is a design-precision point, not a code defect and not a
  Stage 4 blocker: the design also states Telegram is never a
  substitute for any other leg, and nothing here activates Live.

## 8. Minor findings

- M1 — No signing tooling is shipped: a real reviewer must
  reproduce the exact canonical form (`b"az03-final-review-v1\n"`
  + sorted-keys, `,`/`:` separators, ASCII-escaped JSON) by hand
  or with their own tooling. A wrong canonical form fails closed
  (signature verification fails), so this is an operational
  inconvenience, not a bypass — but the provisioning ceremony
  should eventually name a reviewed signing helper, or the first
  real signed review will be produced by ad-hoc code.
- M2 — `certify(now=...)` with a non-datetime `now` raises
  (`AttributeError` on `.timestamp()`) instead of failing the
  certificate closed. This is verifier-caller misuse only (the
  bundle cannot set `now`), and the production script never
  passes `now`, so it is not a bundle-controlled bypass. A
  future hardening pass could coerce this to a failed gate, but
  it is not required for Stage 4.
- M3 — F1 reason-string scope (see §3): when the target artifact
  is invalid in a way that already fails the review before F1
  runs (e.g. non-hex descriptor hash), the gate fails with the
  earlier reason, not "target artifact invalid". Gate outcome is
  identical (failed); only the diagnostic differs. No action
  required.
- M4 — Stage 4 certify tests depend on the HEAD snapshot for the
  contracts schema and frozen reference (explicit `assert ...
  .is_file()` with a fetch-scope message), the same workaround
  Stages 2–3 used. This is a test-environment limitation, not a
  production issue, and it is stated in the test file's helper
  docstring. It does not affect the 16-test result in this tree,
  where the snapshot exists.

## 9. Guards and fixed parameters — re-verified unchanged

- Controller Tester-only `EffectiveLive` guard:
  `mt5/Include/AZ03/Controller.mqh:126` still requires
  `MQLInfoInteger(MQL_TESTER)`, `AZ03-Test/` root, verified
  activation, and the other conditions. Untouched in this stage
  (no Stage 4 marker or edit in the file's guard region; the
  production refusal at `:386-389` in `InstallActivationEvidence`
  still returns `release_producer_unavailable` for non-Tester /
  non-test-root, exactly as in the Stage 3 report).
- `live_activation_allowed` is still exactly
  `status == "passed"` (`certificate.py:998`, line shifted only
  by the F1/F2 additions above it). No auto-commit, cutover, or
  order path was added.
- `request_activation()` (`observe.py:1164`) is unchanged in
  behaviour: pure check, activates nothing by itself, still
  refuses without a passed certificate with
  `live_activation_allowed` true.
- Fixed parameters: no strategy/risk file was changed in this
  stage (Stage 4 changed only `certificate.py`, `observe.py`
  docstring, the new Stage 4 test, the EA doc design section, and
  the report). The recorded fixed parameters stand: TP 2.25R;
  structural SL buffer `max(tick, 0.25 original ATR)`; price risk
  near/not over planned 100 USD at entry quote with fees/swap/
  slippage separate; regional one-fill/new-structure locks;
  liquidity BE only after a separate earlier close >1R then
  sweep/rejection over 6 contiguous candles with body
  >= 0.25 original ATR; manual orders explicit consent and SLTP
  only preserving TP/volume.
- No private binding, credential, account journal, terminal file,
  or `.superpowers` content in any file changed in this stage
  (grep over the changed files and the EA doc design section
  returns nothing of that kind; the EA doc's provisioning
  placeholders remain clearly marked).

## 10. Tests actually run by this reviewer (Linux; exact counts)

Environment: `~/workspace/az03/.venv/bin/python` (Python 3.12.3),
`PYTHONPATH=src:tests:scripts`, `/tmp/pytest-of-root` cleaned
between runs (512 MiB tmpfs). `cryptography` 50.0.2 was already
present in this venv — verified by import, no install was made by
this review, nothing was vendored into the tree. No PowerShell,
MT5, or MetaEditor exists on this VM, so no native suite was run
and no native result is claimed.

- New Stage 4 file alone
  (`tests/test_az03_native_stage4_signed_review.py`):
  **16 passed, 0 failed** — matches the implementer's claim.
  Count breakdown confirmed by the test file: 12 adapter tests
  (1 valid + 1 wrong-key + 1 different-target + 1 tampered-
  identity + 5 tampered-field parametrisations + 1 tampered-
  signature + 1 empty-pin + 1 unpinned-key-id) + 4 certify tests
  (control with `certification_utc`, F1 corrupted-target,
  caller-`now_utc` conflict, missing caller `now_utc`).
- Reviewer probes (ephemeral, in `/tmp`, not shipped):
  **7 passed, 0 failed** — extra `public_key` field rejected,
  extra Boolean field rejected, standalone no-target call passes
  signature-only (G-S1 confirmed), cross-key reviewer mismatch
  fails, ancient review date passes (no max-age confirmed),
  F1 descriptor-size-mismatch variant fails with the F1 reason,
  `certify(now=X)` + matching bundle `now_utc` produces no
  conflict reason (seam confirmed).
- Regression — observe + certificate + broker_sessions + stage3
  + stage4 (the implementer's scope, without observe_writer):
  **131 passed, 19 failed, 0 skipped** — matches the
  implementer's claim exactly.
- Regression with observe_writer added:
  **133 passed, 19 failed, 1 skipped** — the +2 passes / +1 skip
  are the observe_writer file, so the implementer's 131 figure
  is the without-observe_writer scope, not a discrepancy.
- Failure causes verified by this reviewer, not assumed: 17 fail
  with `FileNotFoundError` for
  `.tmp/az03-native-reference-final/manifest.json` (missing from
  this tree's fetch scope), and the remaining 2 (migration and
  monitor adapter tests) fail with the adapter reason
  `[Errno 2] No such file or directory:
  '.../contracts/az03-native-v1.schema.json'` — I reproduced
  both reasons directly (the 2 via a probe calling the adapters
  and printing their `reasons`), not just by counting. No
  failure mentions `stage4`, `certificate.py` F1/F2 code, review
  signing, or `certification_utc`, and no failure is in the new
  test file. These 19 are pre-existing environmental/fetch-scope
  failures, not Stage 4 regressions.
- Narrow scope — broker_sessions + certificate + stage3 +
  stage4 (the files that do not depend on the missing tree
  reference): **102 passed, 0 failed** — matches the
  implementer's claim.
- F1 negative control (reviewer-performed): with the F1 block
  temporarily disabled, the shipped F1 test **fails**; with the
  file restored byte-identical (verified by diff against the
  backup), the full Stage 4 file passes again (**16 passed**).
- Scoped Ruff on every Python file changed in Stage 4:
  `ruff check src/az03_native/certificate.py
  src/az03_native/observe.py
  tests/test_az03_native_stage4_signed_review.py` —
  **all checks passed**.

## 11. Windows / production steps still owed (nothing here substitutes for it)

- Key provisioning ceremony (report §4.3): independent
  authentication of a real reviewer identity + public-key
  fingerprint, recorded trust decision, pin in reviewed verifier
  source. Production `TRUSTED_REVIEW_KEYS` is still empty, so
  every production review still refuses by design.
- Verifier-source-hash mechanism for any future activation
  record (I1): specify the hash scope, the record field, and the
  checking lane — and verify that check — before any activation
  relies on pin-removal revocation.
- Explicit out-of-band enforcement for the Telegram and installer
  bundle items (I2), so exit 0 is never quoted as covering them.
- A reviewed decision on a review validity window / revocation
  list if the operator wants one (open design points, not code
  in this stage; any such design must be a reviewed schema
  decision, since the review schema is strict).
- The separately reviewed native change that would replace
  `InstallActivationEvidence`'s refusal and qualify
  `EffectiveLive` (design step 3), verified on Windows/MT5. It
  does not exist yet and must not be improvised from this design
  alone.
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

- This review wrote only this review file. No push, PR, merge,
  Live enablement, MT5 migration commit, cutover, Telegram send,
  or evaluation order was performed or authorized by this review.
- Blocking findings: none.
- Release certification is still pending.
- Live stays disabled.
