# ROUND6 Stage 3 — Verifier-source trust record (IMPLEMENTER report)

- **Tree:** `~/workspace/az03/d226a27/` (ROUND5 head `d226a27e1a5978f381e1af2803358462c8fe24cc`,
  branch `feature/az03-native-mql5`, repo `nad1011/indicators`). Local work only.
- **No push, no PR, no merge. No Live, no AlgoTrading, no production EA
  install/attach, no MT5 migration commit, no cutover, no real Telegram
  send, no evaluation orders, no demo/evaluation ownership mixing, no
  halt/ledger deletion, no strategy parameter change, no redoing Tasks
  1–12, no financial research, no pinning a fixture/test key into
  production.** No private binding, credential, account journal,
  terminal, or `.superpowers` content was copied. No `gpt-6-astra` was used.
- **This is NOT a release certificate and NOT Task 15 complete.**
  `release_certified` stays false, Live stays disabled, EffectiveLive
  stays Tester-only, `InstallActivationEvidence` still refuses
  production with `release_producer_unavailable`, and the production
  trust pin stays EMPTY. Native code in this stage is written but
  **NOT compiled and NOT run** here (no PowerShell, no MT5/MetaEditor
  on this VM). No skipped native test is marked PASS anywhere in
  this report. All test evidence below is labelled TEST FIXTURE
  where it uses fixtures; no fake/synthetic Observe evidence is
  presented as real.

## 1. What is now implemented in code vs what remains DESIGN-ONLY

### Implemented in code

1. **Independent pin handling — `src/az03_native/trust_record.py`.**
   `build_trust_record(root)` hashes every verifier file in scope
   (every `.py` under `src/az03_native/`, `scripts/verify_az03_native_release.py`,
   `contracts/az03-native-v1.schema.json`,
   `contracts/az03-verifier-dependencies.json`, `pyproject.toml`) and
   produces a strict `az03-verifier-trust-record-v1` record:
   `verifier_files` (relative POSIX path, exact byte SHA-256, size),
   `verifier_source_sha256` (SHA-256 of UTF-8 `path=sha256` rows sorted
   by path, joined with LF, no trailing LF, bytes never normalised),
   and the sorted `review_key_ids` pinned by the imported verifier
   source. Key ids are read from `observe.TRUSTED_REVIEW_KEYS` at
   build time, never from a caller argument, bundle, or environment
   value. The record contains no key, private key, or signature.
   `verify_trust_record(record, root, approved_verifier_source_sha256=None)`
   recomputes the map and refuses on any missing, extra,
   hash-mismatched, or size-mismatched file, any aggregate mismatch,
   any key-id mismatch with the current pin, and any unknown record
   field (including any key/flag field a bundle might inject). With
   an approved hash supplied, recorded, recomputed, and approved
   hashes must all be identical. A stale verifier copy that still
   contains a removed pin therefore fails against a current record,
   because `observe.py` itself — the file carrying the pin — hashes
   differently; the reverse (current verifier vs superseded record)
   fails the same way. The record is kept separate from bundle /
   evidence data by construction: no bundle input is ever read by
   this module, and no bundle can supply its own trust.
   No committed trust-record file is shipped in this stage, on
   purpose: a record is only meaningful over a final frozen tree,
   and any later source edit (including a reviewer's) would
   invalidate it. The operator builds it at freeze time in ceremony
   step 5 (see §5), not from a stale committed copy.
2. **Dependency pinning — `contracts/az03-verifier-dependencies.json`
   + `check_verifier_dependencies()` / `load_dependency_lock()`.**
   Choice: **refusal, not warning**, for the verifier path, because
   the verifier's behaviour elsewhere is fail-closed and a different
   cryptography build could change Ed25519 verification. The lock
   pins the verifier's only third-party import, `cryptography`, to
   `==50.0.2` (the version installed in the reviewed Linux venv;
   declared as `cryptography>=43` in `pyproject.toml`). The lock file
   is itself inside the verifier scope, so changing the pin changes
   the verifier source hash and requires a new approved trust
   record. Missing, unknown, or version-mismatched packages fail.
   Other `pyproject.toml` packages are not imported by the verifier
   path and are not pinned here; if verifier code ever imports a
   new package, the lock must be updated in a reviewed change.
3. **Review max-age and revocation — `observe.evaluate_review()` /
   `certificate.certify()`.** Choice: **FAIL, not pending**, for an
   over-age review. `evaluate_review(..., max_age_days=None,
   revoked_key_ids=())` fails a review whose date is more than
   `max_age_days` before the certification date (boundary: exactly
   `max_age_days` passes, one day over fails), and fails a review
   whose `key_id` is in `revoked_key_ids` even when the signature
   verifies and the key is still pinned in that verifier copy.
   `certify()` supplies the default `REVIEW_MAX_AGE_DAYS = 90` and a
   caller-supplied revocation list (`review_max_age_days`,
   `revoked_review_key_ids`); passing `max_age_days=None` disables
   the age rule only for test/deterministic callers. Pin removal
   remains the durable revocation (an unpinned key fails at the pin
   check regardless of any list). No field is added to the strict
   review schema: the policy is a verifier-side parameter, not a
   signed field, so unknown-field rejection is unchanged.
4. **Activation reader — `trust_record.check_activation_inputs()`
   + `scripts/verify_az03_native_release.py` options.** The reader
   accepts ONLY the output of `certify()` (status `passed` with
   `live_activation_allowed` exactly `True`; a truthy bundle flag
   such as `1` is refused) plus a trust record passing §1 and a
   dependency lock passing §2 (a missing lock refuses). It reads no
   environment variable, bundle field, caller flag, or
   bundle-supplied key as trust (the module imports no `os`
   environment access for trust; the strict record field set refuses
   injected key fields). The CLI exposes `--trust-record`,
   `--verifier-root`, `--approved-verifier-source-sha256`,
   `--dependency-lock`, and `--revoked-review-key-id`; with a trust
   record supplied, a trust/dependency/approved-hash failure turns
   an otherwise passed certificate into exit 1 and the printed JSON
   carries the check under `activation_trust`. Without a trust
   record, the script checks the certificate ONLY and reports
   `activation_trust: not_checked` explicitly — exit 0 then does
   NOT establish verifier-source trust. Passing this gate still
   does NOT activate Live: `observe.request_activation()` and the
   native Controller guard change are still required.
5. **Stage 2 follow-ups F1–F4, F7 (see §4).** All safe fixes are in
   code and tested in Python; native cases for F2/F7a are added but
   NOT RUN on Linux (see §7).

### Remains DESIGN-ONLY (with exact blocker per item)

| Item | Blocker (exact) |
| --- | --- |
| Native (MQL) activation reader that reads the trust record | No approved native replacement change exists for `InstallActivationEvidence` / `EffectiveLive`, and no Windows/MT5 verification of such a change exists. The Python reader above is implemented; the native guard still refuses production Live on its own, by design. Until that separately reviewed native change exists and is verified, this item cannot be implemented without weakening a guard — which is prohibited. |
| A central registry of the "current approved" verifier hash | No approved registry or distribution channel exists. The approved hash is therefore an operator input obtained via the ceremony's independent channel, not a stored anchor. Consequence, stated honestly: an old record + old verifier pair passes a pairwise check; only the ceremony's second-channel step (current record obtained independently, superseded records retired) makes it current approval. Building a registry would be a new reviewed design decision, not a Stage 3 code change. |
| A distributed revocation list / review generation | No approved revocation distribution channel exists, and adding a revocation field to the review would be a strict-schema change (unknown fields are rejected). The implemented path is: caller-supplied revocation list for immediate refusal, then pin removal + new trust record + re-certification as the durable path. |
| A committed, current trust record file | The tree is not frozen: any further source edit invalidates a record. The record must be built at freeze time (ceremony step 5). Shipping one now would risk it being mistaken for current approval after later edits. |
| Windows compile/run of the new native cases, and a real Windows activation trust run | No PowerShell / MT5 / MetaEditor on this VM (see §7). The Python trust checks run here; the native and Windows-lane checks do not. |
| Any change to the 90-day max-age value | It is a policy constant (`REVIEW_MAX_AGE_DAYS` in `observe.py`), not a schema field. Changing it requires a reviewed source change (which changes the verifier hash and therefore requires a new approved trust record). That is intentional, not a gap to work around by parameterising it from a bundle. |

## 2. Files changed

| File | Change |
| --- | --- |
| `src/az03_native/trust_record.py` | **New.** Trust-record build/verify, dependency-lock load/check, activation-input gate (§1). |
| `contracts/az03-verifier-dependencies.json` | **New.** Pinned verifier dependencies: `cryptography ==50.0.2` only. |
| `src/az03_native/observe.py` | `REVIEW_MAX_AGE_DAYS = 90`; `evaluate_review` gains `max_age_days` / `revoked_key_ids` (fail-closed, §1.3); production-pin comment strengthened (pin stays EMPTY, never `fixture-key-1`). |
| `src/az03_native/certificate.py` | `certify` gains `review_max_age_days` (default 90) / `revoked_review_key_ids` and passes them to `evaluate_review`; module docstring carries the Telegram/installer correction (§3). Import block merged by `ruff check --fix` (no logic change). |
| `scripts/verify_az03_native_release.py` | Trust-record CLI options + `activation_trust` output (§1.4); `main(argv=None)` for testability; certificate-only run explicitly reports `not_checked`. |
| `src/az03_native/broker_driver.py` | Stage 2 F3 fixes + F2 bound (§4). |
| `tests/test_az03_native_trust_record.py` | **New.** 22 tests (§6). |
| `tests/test_az03_native_broker_driver.py` | Current-marker format updated, diagnose expectations updated to native semantics, +7 Stage 3 tests (§4, §6). |
| `mt5/Include/AZ03/BrokerSessionsDriver.mqh` | F2 `NoteTick` server-epoch bound (`broker_driver_tick_future`), `m_suspended` set on no-active-day / tick-day-mismatch refusals (F7b), header note. |
| `mt5/Include/AZ03/Controller.mqh` | F1 Shutdown comment corrected (order documented, NOT reordered); F4 Timer one-directional-coupling comment. No behaviour change. |
| `mt5/Tests/AZ03/BrokerSessionsDriverCases.mqh` | +2 native cases: future-tick refusal (F2), true cross-day backward Pump refusal (F7a). **NOT RUN on Linux.** |
| `mt5/Tests/AZ03/suites.json` | `broker_sessions` 90 → **92** (35 writer + 57 driver); total across 19 suites 3019 → **3021**. No other suite changed. |
| `docs/az03-mql5-ea.md` | Trust-record section rewritten as implemented (was "future design; not implemented"); provisioning ceremony expanded to exact steps + stop conditions (§5); Telegram-gate correction made explicit (§3). |
| `docs/handoffs/2026-10-28-az03-native/continuation/round6-stage2-broker-driver-report.md` | F1 correction note appended inside the §2 Controller row, original wording kept for audit (see §4 F1). No other Stage 2 figure was rewritten: its 55/90 counts were correct at Stage 2 time and are superseded by the Stage 3 57/92 counts above. |
| `docs/handoffs/2026-10-28-az03-native/continuation/round6-stage3-trust-record-report.md` | This report. |

Files deliberately **not** changed: `contracts/az03-native-v1.schema.json`
(no new strict-schema field), `certificate.py` gates other than the
review-policy parameters above (no Telegram/installer gate, no new
lane), every guard in §8, and every strategy/execution/management file.

## 3. Telegram-gate doc fix — locations (explicit)

Old description calling Telegram a certificate gate was a
documentation error (ROUND5 ruling). It is fixed explicitly, with
NO gate added and NO schema field added, at:

- `docs/az03-mql5-ea.md`, evidence list step 7: a "Correction
  (ROUND6 Stage 3, explicit)" paragraph stating there is no
  Telegram gate and no installer gate in `certificate.py`, that
  `certify()` exit 0 must never be presented as proving a Telegram
  send or an installer run, and that those records are checked
  separately by the release reviewer (replacement-condition step 2).
- `src/az03_native/certificate.py`, module docstring: the same
  correction, plus a comment at the `evaluate_review` call stating
  no Telegram/installer gate is added.
- `docs/az03-mql5-ea.md`, trust-record section and replacement
  condition step 2 (unchanged in substance, now cross-referenced):
  installer/Telegram/verifier-trust records are out-of-band checks,
  not inferred from certificate exit 0.

A grep for `Telegram`/`telegram` in `certificate.py` now returns
only those doc/comment lines — there is still no Telegram code path
in the verifier.

## 4. Stage 2 review follow-ups — status

- **F1 (Shutdown-gap wording) — FIXED in wording, code order left
  alone.** `Controller.mqh` Shutdown comment now states the correct
  order: Observe `Stop()` is called first and its Pump converts a
  trailing gap to gap + heartbeat + stop, so the driver's
  `FinalizeActive` trailing-kind check sees `stop` and CAN
  finalize; a stale clock still leaves the day unclosed, but a gap
  does not reliably do so; the gap stays in the Observe chain and
  the adapter fails any day whose trade session it overlaps, so no
  false verified trading day results. Shutdown is **NOT reordered**:
  reordering is a behaviour change needing Windows evidence, and
  the comment says so explicitly. The Stage 2 report's §2 row now
  carries a dated Stage 3 correction note with the original wording
  preserved. Python scope: no code change needed (this was a
  wording/order question, not a Python bug).
- **F2 (NoteTick tick-epoch bound) — FIXED, OnTick NOT wired.**
  Native `NoteTick` now refuses `tick_epoch > account.server_epoch`
  with `broker_driver_tick_future` and sets `m_suspended`. Python
  `BrokerDriverTracker.note_tick(..., server_epoch=None)` refuses
  the same way when a server epoch is supplied, and `pump()` now
  passes `server_epoch=epoch` for its Timer-cadence ticks (which
  are unaffected, since tick == server epoch). `Controller.Tick()`
  still does not call driver `NoteTick()`; any future OnTick wiring
  must be a separate reviewed change and now has the bound in place.
  Native case added (future tick, Fixture A) — NOT RUN on Linux.
- **F3 (Python mirror divergences) — ALL FIXED, tested.**
  (a) `diagnose_sessions` now mirrors native `QueryDiag` per kind:
  ok indices 0–7, then `present` at index 8, otherwise `absent` at
  the termination index, stopping at the first bound kind exactly
  as native `CollectDiag` short-circuits; index 8 is never also
  `ok`. (b) `check_migration_identity` now verifies the CURRENT
  receipt marker digest: it requires `current_raw` (failing closed
  without it) and requires the current marker to equal
  `{"schema": 1, "sha256": digest(current_raw), "sequence": ...,
  "owner_generation": ...}`, the native current-pair marker format;
  the previous docstring overstatement ("marker digests" for the
  current pair, when no digest was checked) is removed. Existing
  test calls were updated to the new marker format.
  (c) `gate_driver` now enforces the native 2^53 upper bound
  (`commit_sequence`/`commit_generation` < `1 << 53`).
  (d) `tracker.pump()` still does not run gates — that is now
  documented as an explicit lifecycle-mirror limitation — but
  `gated_pump(state, account, service, epoch, ...)` runs
  `gate_driver()` first and refuses without writing on any gate
  failure, mirroring native Pump's gate-first behaviour. No check
  was weakened to close any of these.
- **F4 (Timer coupling) — DOCUMENTED, logic unchanged.** The
  `Controller.Timer` comment now states explicitly that the driver
  Pump runs even when the Observe Pump in the same tick returned
  false (only waiting/poisoned suppresses it), that the driver gate
  checks only the Observe archive pair and, at finalize, the
  trailing kind — not Observe writer health — and that driver
  records written while Observe is failing are not evidence on
  their own (adapter chain + gap-overlap checks still apply).
  Changing Timer to suppress the driver on Observe failure would
  be a behaviour change needing Windows evidence; it was not made.
- **F7 (coverage gaps) — (a) FIXED in Python + native case added;
  (b) FIXED.** (a) A true cross-day backward Pump test now exists
  in Python (`pump` Tuesday, then `pump` Monday → `broker_driver_day`,
  active Tuesday retained, sequence unchanged) and as a native
  Fixture A case (Monday Pump after Wednesday active → same code
  and retention) — the native case is NOT RUN on Linux. The old
  same-day backward-tick test is unchanged and still correctly
  described as a backward tick, not a day move. (b) Native
  `NoteTick` no-active-day and tick-day-mismatch branches now set
  `m_suspended` (matching the writer-failure branches), and the
  Python tracker sets `suspended` on no-active-day too; no existing
  test asserted the old unset behaviour.
- **F5 (pre-existing manifest-only Recover freeze) — CARRIED, not
  fixed.** Still fail-closed (no record, no repair), still a writer
  behaviour from before Stage 2, still needs only an operator
  procedure if it ever occurs — never a silent deletion or rewrite.
  No change was made to it in this stage.
- **F6 (overnight next-day tick loss) — CARRIED, not worked around.**
  Still fails closed via the adapter, still disclosed in the Stage 2
  report §8 step 5 and the Stage 2 review §7 F6. The Windows
  real-broker overnight check (§7 step 5) must still confirm it.

## 5. Trusted review-key provisioning ceremony (USER ceremony, not code)

Full text is in `docs/az03-mql5-ea.md`, "Trusted review-key
provisioning ceremony" section. Summary — every step must pass, and
any stop condition stops the ceremony (do not pin, do not certify
for activation, do not proceed to the replacement condition until
resolved and re-verified from the failing step):

1. **Reviewer identity, independently** — confirm the real identity
   through a channel independent of the evidence bundle. Stop if
   it cannot be confirmed independently, or if the only identity
   evidence is bundle-supplied.
2. **Public-key fingerprint, independently** — reviewer provides
   the Ed25519 public key and its fingerprint through a channel
   independent of the bundle and, where possible, of step 1's
   channel; record it exactly, never trusting a fingerprint inside
   a review/bundle/certificate. Stop if fingerprints differ
   between channels, if only the bundle channel is available, or
   if a private key is offered or received at any point.
3. **Recorded trust decision** — write down, outside the bundle,
   identity, key id, fingerprint, date, and the exact verifier
   source the pin will go into, as a separately reviewed change.
   Stop if it is not written down, or if it names a test-fixture
   key (in particular `fixture-key-1`), a key whose private half
   is known to anyone other than the reviewer, or a reused key id.
4. **Pin into reviewed verifier source** — add key id, reviewer
   identity, and raw public key to `observe.py`
   `TRUSTED_REVIEW_KEYS` in a reviewed change. The production pin
   stays EMPTY until this change lands. Stop if the change touches
   any guard, pins anything other than the step-2 key, or the
   pinned key does not match the step-2 fingerprint.
5. **Independent verification of the pin by a second channel** —
   a second party (or the operator via a second independent
   channel) recomputes the pinned key's fingerprint from the
   landed source, compares it with step 2, and builds a fresh
   trust record (`build_trust_record()`) over the final frozen
   verifier tree. That record becomes the current approved record
   only after this comparison passes. Stop if the fingerprint
   differs, if the record was built from a different tree, or if
   the record was taken from a bundle.
6. **Fresh certification only** — only after steps 1–5 may a
   certificate be produced for activation, with a review signed
   by the newly pinned key, dated within 90 days of certification,
   and checked with the current approved trust record. Earlier
   certificates do not become valid retroactively.
7. **Revocation procedure** — (a) supply the key id as revoked
   (`--revoked-review-key-id` / `revoked_key_ids`) for immediate
   refusal even while still pinned, then (b) remove the pin from
   reviewed verifier source, issue a new approved trust record,
   and re-certify. After (b), explicitly demonstrate that the old
   verifier copy (still containing the removed pin) fails the
   trust-record check against the new record, before relying on
   revocation. Stop if that stale-copy refusal cannot be
   demonstrated, or if any activation step proceeds on a
   certificate produced by the revoked key after revocation was
   decided.

State, in code and in the ceremony doc, until the ceremony is done:
**the production pin is EMPTY** (`observe.py`
`TRUSTED_REVIEW_KEYS = MappingProxyType({})`, plus comments in
`observe.py` and `trust_record.py` stating the pin stays empty and
no fixture/test key may be pinned).

## 6. Tests actually run (Linux, Python only)

Environment: fresh `/tmp` venv (`pytest`, `ruff`, `cryptography`
50.0.2 — the pinned version); `/tmp/pytest-of-root` cleaned before
each run because `/tmp` is a 512 MiB tmpfs; command from the tree
root with `PYTHONPATH=src:tests:scripts`. No native suite was run.

- **New trust-record file: 22 passed, 0 failed, 0 skipped.**
  (`tests/test_az03_native_trust_record.py`: max-age pass / fail /
  exact-boundary / no-policy behaviour, revocation pass / fail /
  pin-removal, trust-record build+verify, unknown-field key
  injection, stale-copy detection, changed/missing file, key-id
  mismatch, approved-hash both-directions, environment
  non-influence, dependency mismatch/missing/lock-strictness,
  activation-reader pass / trust-mismatch / bundle-key+flag /
  missing-lock / dependency-mismatch, verify-script trust option.)
- **Updated driver file: 41 passed, 0 failed, 0 skipped.**
  (`tests/test_az03_native_broker_driver.py`: the Stage 2 34 cases
  plus 7 new Stage 3 cases — current-marker digest mismatch,
  missing current raw, 2^53 bound, future tick + recovery,
  no-active-day suspension, cross-day backward Pump, gated Pump
  pass/fail. The diagnose test was updated to native semantics.)
- **Stage 2 reviewer scope + trust file (driver, broker_sessions,
  observe_writer, trust_record): 85 passed, 1 skipped, 1 failed.**
  The single failure is pre-existing and environmental, not caused
  by this stage: `test_certify_observe_passed_broker_absent_is_pending_with_valid_manifest`
  asserts the provisioned frozen reference at
  `.tmp/az03-native-reference-final/manifest.json`, which is absent
  locally (Stage 1 §3/§7: `.tmp/` is provisioned per machine, never
  committed).
- **Wider regression (trust, driver, broker_sessions,
  observe_writer, stage4_signed_review, certificate): 115 passed,
  1 skipped, 5 failed, 43 errors.** Every sampled failure/error
  traces to the two pre-existing environmental gaps already
  recorded in Stage 1, not to this stage's code: (a) the missing
  `.tmp/` frozen reference (the 1 broker_sessions failure + 4
  stage4 certify failures, all failing in fixture setup on that
  assertion); (b) `FileNotFoundError: scripts/StateLockHelper.ps1`
  — the file is missing locally only (Stage 1 Finding F1; it
  exists remotely at `d226a27`, and this stage deliberately did
  not invent its contents) — which errors all 43 certificate-file
  cases in fixture setup, before any Stage 3 code is reached.
  A second sampled scope (observe, observe_writer, broker_sessions,
  stage3_identity: 54 passed, 1 skipped, 22 failed) fails the same
  way in fixture setup on the same two gaps. No test was faked to
  pass around either gap.
- **Lint:** `ruff check` and `ruff format --check` pass on all
  changed Python files (trust_record, broker_driver, observe,
  certificate, both test files, verify script). `ruff format` was
  applied to those files only.
- **MQL syntax sanity (no compiler available):** after stripping
  `//` comments and double-quoted strings, braces and parentheses
  balance exactly in `BrokerSessionsDriver.mqh` (57/57, 232/232),
  `Controller.mqh` (105/105, 646/646), and
  `BrokerSessionsDriverCases.mqh` (10/10, 261/261). This is not a
  compile check: 0 errors / 0 warnings is NOT established.
- **Caution for the Windows full-suite re-run:** `certify()` now
  enforces the 90-day review age by default. Any Windows test whose
  fixture review is more than 90 days old at certification time
  will now fail BY DESIGN; the correct response is a fresh signed
  review over the same closure, never disabling the rule or
  back-dating a review. This was not observable on Linux because
  the certify-level fixtures fail environmentally before reaching
  the review gate here.

## 7. Exact Windows / user steps still owed

Run on the Windows lane with the provisioned frozen reference
(`.tmp/az03-native-reference-final/`) and the full checkout
(including `scripts/StateLockHelper.ps1`):

1. `scripts/test_az03_mql5.ps1 -Suite broker_sessions` — must
   compile 0 errors / 0 warnings and report **92 cases, 0 failed**
   (35 writer + 57 driver, including the 2 new Stage 3 cases:
   future-tick refusal and cross-day backward Pump refusal), with
   summary keys `broker_sessions_writer.passed == true` and
   `broker_sessions_driver.passed == true`, and the retained
   fixtures byte-valid.
2. `scripts/test_az03_mql5.ps1 -Suite controller` — must still pass
   (Shutdown comment change is comment-only; Timer comment change
   is comment-only; no behaviour change in either).
3. Re-run the full Python suite on the final frozen source
   (including the new trust-record file, the updated driver file,
   observe, observe_writer, broker_sessions, certificate, runner,
   stage3_identity, stage4_signed_review) and record exact
   pass/fail/skip/error counts; the Linux environmental failures
   in §6 must be resolved by provisioning, not by editing tests to
   skip them; and any 90-day review-age failure must be resolved
   by a fresh signed review, not by disabling the rule.
4. **Windows activation trust run (operator + Windows lane):**
   build a trust record over the final frozen verifier tree
   (`build_trust_record`), verify it independently by a second
   channel, install exactly `cryptography==50.0.2`, then run
   `scripts/verify_az03_native_release.py --trust-record <record>
   --approved-verifier-source-sha256 <hash>` against a passed
   certificate and confirm exit 0 with `activation_trust: passed`;
   then confirm that a stale verifier copy (one file changed, or
   an older `observe.py` with a removed pin) against the same
   record exits 1, and that a certificate-only run (no
   `--trust-record`) reports `activation_trust: not_checked` and
   is not presented as trust evidence.
5. **User ceremony (see §5):** steps 1–7 must be completed by the
   user/reviewer before any pin exists in production; until then
   the pin stays EMPTY and no activation certificate can pass
   `final_review`. No step may be performed by an agent on the
   user's behalf beyond preparing the documents.
6. **Real Observe-first driver run, overnight check, gap/restart
   check, and Timer-cadence tick check** — carried unchanged from
   Stage 2 report §8 steps 4–7 and Stage 2 review §9 steps 4–7
   (at least 2 full server trading days + 1 rollover + 1 accepted
   setup on the real broker; overnight-session finalization vs
   the adapter's 1800 s edge, reported not worked around; unclosed
   restart behaviour; Timer-cadence tick-span edges, with any
   future OnTick wiring to include the F2 server-epoch bound).
7. After 1–6, the separate reviewer (Stage 3 review) re-reviews
   this report, the trust-record code, the driver changes, and the
   Windows evidence before any handoff claims Task 15 progress
   beyond "trust-record code + fixture tests complete, Windows
   evidence and user ceremony pending". `release_certified` stays
   false and Live stays disabled throughout.

## 8. Guards verified untouched (grep)

- Controller `EffectiveLive` Tester-only: `Controller.mqh`
  `MQLInfoInteger(MQL_TESTER) && StringFind(m_root,"AZ03-Test/")==0`
  plus verified activation, binding, build/reference, owner
  generation, expiry, `requested_mode=="Live"`, confirmed,
  runtime-ready, connected, not poisoned.
- `InstallActivationEvidence` production refusal: `Controller.mqh`
  Tester + `AZ03-Test/` required, else
  `release_producer_unavailable`.
- Certificate `live_activation_allowed`: `certificate.py` exactly
  `status == "passed"`, with the comment that it is still not an
  activation and the native Controller Tester-only guard still
  refuses production Live on its own.
- Production trust pin empty: `observe.py`
  `TRUSTED_REVIEW_KEYS = MappingProxyType({})`; no fixture/test key
  is pinned in any `src/az03_native/*.py` (the string
  `fixture-key-1` in source appears only in comments warning
  against pinning it, never as a pin value).
- No Telegram/installer gate in `certificate.py`: grep returns
  only the docstring/comment correction lines in §3.
- No schema field added: `contracts/az03-native-v1.schema.json`
  untouched; the trust record and dependency lock are separate
  out-of-band records, not manifest fields.
- No strategy parameter changed: no strategy, execution, or
  management file is in the §2 changed list.
