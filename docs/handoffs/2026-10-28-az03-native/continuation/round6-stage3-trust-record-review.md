# ROUND6 Stage 3 — Verifier-source trust record (REVIEWER report)

- **Reviewer:** Stage 3 reviewer, a different agent from the Stage 3 implementer. No subagents were spawned.
- **Tree:** `~/workspace/az03/d226a27/` (ROUND5 head `d226a27e1a5978f381e1af2803358462c8fe24cc`,
  branch `feature/az03-native-mql5`, repo `nad1011/indicators`). Local work only.
- **Review target (read in full):**
  `docs/handoffs/2026-10-28-az03-native/continuation/round6-stage3-trust-record-report.md`,
  plus `src/az03_native/trust_record.py` (new), `contracts/az03-verifier-dependencies.json` (new),
  `tests/test_az03_native_trust_record.py` (new), and the edits to `src/az03_native/observe.py`,
  `src/az03_native/certificate.py`, `scripts/verify_az03_native_release.py`,
  `src/az03_native/broker_driver.py` + tests, `mt5/Include/AZ03/BrokerSessionsDriver.mqh`,
  `mt5/Include/AZ03/Controller.mqh` comments, `mt5/Tests/AZ03/BrokerSessionsDriverCases.mqh`,
  `mt5/Tests/AZ03/suites.json`, and `docs/az03-mql5-ea.md`.
- **No push, no PR, no merge. No Live, no production EA install/attach, no MT5 migration commit,
  no cutover, no real Telegram send, no strategy parameter change.** No private binding, credential,
  account journal, terminal, or `.superpowers` content was copied. No `gpt-6-astra` was used.
- **This Linux VM has no PowerShell and no MT5/MetaEditor: no native suite was rerun here, and no
  skipped native test is marked PASS anywhere in this review.**
- **This is NOT a release certificate and NOT Task 15 complete.** `release_certified` stays false,
  Live stays disabled, EffectiveLive stays Tester-only, `InstallActivationEvidence` still refuses
  production, and the production trust pin stays EMPTY.

## Verdict: PASS (Stage 3 code review only)

Stage 3 may proceed to Stage 4 on the strength of the Python trust-record code and fixture tests
below. PASS means: no item in the blocker set (trust bypass, bundle-supplied trust, silent max-age
disable in a production path, strict-schema field added, guard loosened, fixture key pinned) was
found in code, and every implementer claim I could check on Linux checked out except one
documentation decomposition error (§7, corrected here, not a code blocker) and two contract
limitations (§1c, §4c) that are honestly disclosed in the implementer report/docs and must be
carried as Stage 4 hardening items, not silently dropped. PASS does **not** mean Windows evidence,
the user ceremony, or activation readiness: all of §9 is still owed, and no native case in this
stage is verified by this review beyond static reading and brace/paren balance (§7).

No blocker was found, so no code was fixed by this reviewer. The only file written by this review
is this report. No prior-round report was edited.

## 1. Trust-record soundness — VERIFIED, with two stated limitations

### 1a. Scope, canonical hash, refusals — verified from code and by re-running adversarial checks

- `trust_record.compute_verifier_files()` (`src/az03_native/trust_record.py`) collects every `.py`
  under `src/az03_native/` (recursing, `__pycache__` excluded) plus exactly the four files in
  `VERIFIER_SCOPE_FILES`: `scripts/verify_az03_native_release.py`,
  `contracts/az03-native-v1.schema.json`, `contracts/az03-verifier-dependencies.json`,
  `pyproject.toml`. That matches the claimed scope. A missing scope file is absent from the map,
  so it fails against any record that names it (missing-file refusal, not silent omission).
- `compute_verifier_source_sha256()` hashes UTF-8 `path=sha256` rows sorted by relative POSIX
  path, joined with LF, no trailing LF. Source bytes are hashed raw (`read_bytes()` + SHA-256);
  nothing is normalised. The record itself is never in scope (the aggregate is over the file map,
  not over a record file), so a record cannot self-certify.
- `verify_trust_record()` refuses, returning `failed` (never raising on malformed input), on:
  non-object record; any top-level field outside exactly
  `{schema, verifier_source_sha256, verifier_files, review_key_ids}` (so an injected `public_key`,
  `trusted_key`, or any flag field fails); wrong schema; non-64-lowercase-hex aggregate; empty or
  malformed `verifier_files`; any per-file entry outside exactly `{sha256, size}`, with bad hex,
  non-int size, or negative size; unsorted/empty/non-string `review_key_ids`; any recorded file
  missing from the recomputed tree; any recomputed file absent from the record (extra-file refusal);
  any per-file hash or size mismatch (entry equality checks both); any aggregate mismatch; any
  `review_key_ids` mismatch against the imported verifier source's pin; and, when an approved hash
  is supplied, any recorded or recomputed hash differing from it. All of these were confirmed by
  reading the function and by my own checks (§8): tampered aggregate → failed; tampered size →
  failed; nested unknown field inside a file entry → failed; added `src/az03_native/evil.py` in a
  scratch copy → failed with "verifier file not in trust record"; real-tree record verifies
  (27 files, empty key list, aggregate `75958574f44665c0…`).
- No bundle, environment, flag, or caller-supplied key can supply trust through this module:
  `trust_record.py` imports no `os` and reads no environment variable, no bundle field, and no
  caller flag for trust (the only `environ` mentions are docstring prose). `build_trust_record()`
  takes no key argument; key ids come only from the imported `observe.TRUSTED_REVIEW_KEYS`.
  `verify_trust_record()`'s `approved_verifier_source_sha256` is an operator CLI argument, not a
  bundle field — a bundle cannot set it, and a hash that arrives only via the bundle is not an
  anchor (the EA guide says this explicitly, §6).

### 1b. Old record + old verifier pair — honestly stated, accepted ceremony limitation (NOT a blocker)

The implementer report (§1.1, §1 table) and `trust_record.py` module docstring state plainly
that a record merely agreeing with a stale verifier copy is NOT current approval, and that only
the ceremony's independent second channel (current record obtained independently, superseded
records retired) makes it current approval. That limitation is real and is **not** a code defect
this stage could remove without a registry/distribution channel, which does not exist and would
itself be a new reviewed design decision. Reasoning for "accepted, not blocker":

- The fail-closed direction is enforced by code: a current record against a stale tree fails
  (the stale tree's `observe.py` hash differs), and a stale record against a current tree fails
  the same way — verified by the stale-copy test and by my lock-change check.
- The pairwise-passing direction (old record + old verifier together) can only pass if the
  operator runs the old verifier and accepts the old record as current. That failure mode is
  exactly what the ceremony's independent-channel + approved-hash steps exist to prevent, and the
  approved-hash parameter breaks it whenever it is used (recorded = recomputed = approved required).
- What would make this a blocker is if pairwise pass were presented as current approval. It is
  not: the report, the module docstring, and the EA guide all say the opposite, and the verify
  script labels a no-record run `not_checked` rather than passing trust (§4).
- Residual risk carried to Stage 4: a pairwise-only run (trust record supplied, no approved hash,
  record obtained through a compromised channel) is not distinguishable by the script from a
  ceremony-approved run. Stage 4 / the Windows activation run (§9 step 4) must therefore always
  pass `--approved-verifier-source-sha256` obtained independently, and must never present a
  pairwise-only pass as current approval.

### 1c. Imported-pin vs tree-pin divergence — limitation, NOT a blocker (Stage 4 hardening item)

`build_trust_record()` and `verify_trust_record()` read key ids from the **imported**
`observe` module, not by parsing the `observe.py` text inside the `--verifier-root` tree. In the
normal production layout these coincide (the verify script inserts the checkout's `src` on
`sys.path`, and `--verifier-root` defaults to that checkout), and the stale-direction checks
still hold. But a record built with a mismatched import/tree pair (imported pin ≠ tree's
`observe.py` pin) would bind the imported key list to the tree's file hashes. No bundle can
exploit this — it requires operator-side import/tree mismatch, not bundle input — and ceremony
step 5 (recompute the pinned fingerprint from the landed source text, compare with step 2)
mitigates it operationally. It is therefore not a Stage 3 blocker, but Stage 4 should harden it:
either require the imported `observe` module file to resolve inside the verifier root when a
non-default root is used, or parse the pin from the root tree's `observe.py` for the key-id
cross-check. I did not implement this here: the existing fixture trees use dummy `observe.py`
text while the imported module is the real tree, so a naive import-path check would break the
current test design and is not a small, safe, test-preserving fix.

## 2. Dependency pinning — VERIFIED

- Static AST scan of every `.py` under `src/az03_native/` (including `ui/`): the only
  non-stdlib, non-first-party (`az03_*`, `indicators`) import in the whole verifier scope is
  `cryptography` in `src/az03_native/observe.py` (lines 130–131, Ed25519). `scripts/verify_az03_native_release.py`
  imports only stdlib plus `az03_native`. The claim "cryptography is the verifier's only
  third-party import" holds for the scope as written. Caveat recorded honestly: this is a static
  scan, and the code does not enforce that a future verifier import appears in the lock — the
  report and EA guide state the process rule ("if verifier code ever imports a new package, the
  lock must be updated in a reviewed change"), and the lock is in scope so such a change alters
  the verifier hash. Stage 4 should consider a lock-vs-imports audit step, but its absence is
  not a Stage 3 bypass: an unlisted new import would still be hashed as a verifier file, so it
  could not silently ride an old trust record.
- `contracts/az03-verifier-dependencies.json` pins exactly one package:
  `cryptography ==50.0.2` (schema `az03-verifier-dependencies-v1`). `load_dependency_lock()`
  is strict: exact top-level field set, exact per-package field set, unique names, `==` pins
  only, duplicate JSON keys rejected.
- `check_verifier_dependencies()` **refuses, never warns**: missing package → failed; version
  differing from the exact pin → failed; unknown package on the metadata path → failed (an
  uninstalled name yields `None` via `PackageNotFoundError` and fails). Verified live: real
  environment (venv `cryptography 50.0.2`) → passed; pin `==44.0.0` → failed; added unknown
  package → failed. One precision note: the function has no allowlist of package names — a
  caller-supplied `installed` dict naming an unknown package with a matching version would pass
  that leg. In production the `installed=None` path reads real package metadata, and the lock
  file itself is in scope, so a lock naming a new package changes the verifier hash and needs a
  new approved record. Not a bypass; the "unknown" refusal holds on the production path.
- Lock in scope, verified empirically: changing `50.0.2` → `50.0.3` in a scratch copy of the
  tree makes `verify_trust_record()` fail and changes the aggregate hash. Changing the pin is
  therefore a verifier-source change requiring a new approved record, as claimed.

## 3. Max-age / revocation — VERIFIED; no production path can silently disable the rule

- Boundary, `src/az03_native/observe.py` lines 941–945: `(today - day.date()).days > max_age_days`
  fails. Exactly 90 days passes, 91 fails — confirmed by the passing boundary test
  (review `2026-07-30` vs certification `2026-10-28` passes; `2026-07-29` fails) and by reading
  the comparison (`>` not `>=`). Future-dated reviews fail earlier; non-int (including `bool`,
  via `type(...) is not int`) or negative `max_age_days` fails. The failure is FAIL, not pending,
  as claimed.
- Revocation, lines 971–975: pin check first, then `revoked_key_ids` check **before** signature
  verification, so a revoked key fails even when its signature verifies and the key is still
  pinned. Confirmed by the passing revocation test. Pin removal is durable: an unpinned key fails
  at the pin check regardless of any revocation list (confirmed by the pin-removal test).
- `max_age_days=None` is test-only in practice, and no production path silently disables the rule:
  the only production caller of `certify()` is `scripts/verify_az03_native_release.py` line 91,
  which does **not** pass `review_max_age_days` (default `REVIEW_MAX_AGE_DAYS = 90` applies) and
  exposes **no** CLI flag, bundle field, or environment variable mapping to it; `certify()` reads
  no max-age value from the bundle (it passes only `bundle.get("review")` plus its own parameters
  to `evaluate_review`). No non-test caller passes `None`: all other `certify()`/`evaluate_review()`
  callers found by grep are tests. The remaining `None` surface is the library API itself — any
  direct Python caller could call `certify(..., review_max_age_days=None)` — and
  `check_activation_inputs()` cannot tell a `None`-produced certificate from a 90-day-produced
  one (the certificate dict records no policy). That is a documented test/deterministic-caller
  affordance, not a production-path bypass, so it is **not** a blocker under the task's criterion.
  Stage 4 hardening (recommended, not required for this PASS): either drop `None` from
  `certify()`'s signature or stamp the applied max-age policy into the certificate output so the
  activation reader can check it. I did not change the API here: `evaluate_review()`'s `None`
  default is pre-existing behaviour relied on by older tests, and changing it without a runnable
  full suite (blocked environmentally on Linux, §8) would not be small and safe.
- Minor type note (not a blocker): `evaluate_review()` does not validate the type of
  `revoked_key_ids`; a caller passing a bare string instead of a tuple/list would get substring
  matching (`key_id in "string"`). The production caller passes a tuple built from
  `--revoked-review-key-id` (append action), so this is not reachable from the CLI. Stage 4 may
  tighten it with an `isinstance(..., (list, tuple))` check.
- No field was added to the strict review schema: `evaluate_review()`'s required set is unchanged
  (`schema, reviewer, date, scope, verdict, source_hashes, signature_algorithm, key_id, signature`,
  plus `observation_identity_sha256` only when a target hash is supplied — pre-existing Stage 4
  behaviour). Max-age and revocation are verifier-side parameters, not signed fields, so
  unknown-field rejection is unchanged. The Stage 3 changed-file list does not include
  `contracts/az03-native-v1.schema.json`; the `telegram_message_id` string in that schema sits in
  a pre-existing notification/monitor record definition, is not a review or certificate field, and
  no Stage 3 code reads it as a gate. (Precision: this tree is a plain copy, not a git checkout,
  so "schema untouched" rests on the implementer file list plus the absence of any Stage 3 code
  path touching it, not on a diff against the ROUND5 commit.)

## 4. Activation reader — VERIFIED, with one contract precision

- `check_activation_inputs()` (`trust_record.py` lines ~330–375) requires: certificate dict with
  `status == "passed"` **and** `live_activation_allowed is True` (identity check, so truthy `1`
  is refused — confirmed by the passing bundle-flag test); a trust record passing
  `verify_trust_record()` against the verifier root (and the approved hash when supplied); and a
  dependency lock (omitted lock → refused, confirmed by test; mismatched lock → refused).
  It reads no environment variable, bundle field, caller flag, or bundle-supplied key as trust.
- Verify script (`scripts/verify_az03_native_release.py`): with `--trust-record`, any trust /
  dependency / approved-hash failure returns exit 1 **before** the certificate-status mapping, so
  a passed certificate plus a failed trust check exits 1 and the printed JSON carries the check
  under `activation_trust`. Without `--trust-record`, the script sets
  `activation_trust: not_checked` with an explicit reason stating certificate-only checking and
  that installer/Telegram records are NOT verified. Both behaviours were confirmed by code
  reading, by the passing script test, and by my own CLI runs: a no-record run printed
  `activation_trust.status == "not_checked"`; a bad-record run exited 1 with
  `activation_trust.status == "failed"`. Precision: a genuinely passed certificate plus a failed
  trust check at CLI level was verified by code path + the unit test
  (`test_activation_reader_refuses_trust_mismatch`, passed), not by an end-to-end passed bundle,
  because no full passed bundle is constructible on this Linux environment (certificate fixtures
  fail environmentally before the review gate, §8).
- Passing this gate still does NOT activate Live anywhere: `observe.request_activation()` is
  unchanged (still a separate explicit operator action + confirmation + capability binding, and
  its docstring still states the native guard refuses production Live on its own), and no native
  guard was changed (§8). The native activation reader remains DESIGN-ONLY, as the implementer
  report states.
- Contract precision (limitation, not a blocker): `check_activation_inputs()` authenticates the
  trust record and the lock, but the certificate argument itself is an unauthenticated dict — a
  direct library caller could hand it `{"status": "passed", "live_activation_allowed": True}`
  without ever running `certify()`, and the cert leg would pass (confirmed by my own check).
  The report's "accepts ONLY the output of certify()" is therefore a caller contract, not a
  cryptographic property of the dict. Production safety comes from the verify script, which
  generates the certificate internally via `certify()` and never accepts a certificate dict from
  outside. Bundle fields cannot forge a passed certificate through `certify()` itself (it
  validates manifest/results/observation, never operator summary flags). Stage 4 should keep this
  distinction in the docs and should not expose a CLI/server path that accepts an external
  certificate dict into this gate.

## 5. Telegram-gate doc fix — VERIFIED

- `docs/az03-mql5-ea.md` evidence step 7 carries an explicit "Correction (ROUND6 Stage 3,
  explicit)" paragraph: no Telegram gate and no installer gate in `certificate.py`, no
  Telegram/installer field added to the strict schema, `certify()` exit 0 must never be presented
  as proving a Telegram send or an installer run, with those records checked separately by the
  release reviewer (replacement-condition step 2, which also states they are not inferred from
  certificate exit 0).
- `src/az03_native/certificate.py` module docstring carries the same correction, and the comment
  at the `evaluate_review` call repeats that no Telegram/installer gate is added. A grep for
  `telegram` in `certificate.py` returns only those doc/comment lines; there is no Telegram code
  path, and `certify()` reads no Telegram field as a gate. The trust-record section of the EA
  guide repeats the out-of-band framing. Fix is complete as documentation; no gate was added and
  none was needed.

## 6. Ceremony — VERIFIED complete and safe; production pin still EMPTY

- `docs/az03-mql5-ea.md`, "Trusted review-key provisioning ceremony" steps 1–7, each with stop
  conditions: (1) reviewer identity via a bundle-independent channel; (2) public-key fingerprint
  via a channel independent of the bundle and, where possible, of step 1's channel, never trusting
  a fingerprint inside a review/bundle/certificate, stop on mismatch / bundle-only channel /
  any private key offered or received; (3) recorded decision outside the bundle, stop if unwritten
  or naming a fixture key (in particular `fixture-key-1`), a non-reviewer-held private half, or a
  reused key id; (4) pin into reviewed verifier source only, stop if any guard is touched, if
  anything other than the step-2 key is pinned, or if the pinned key mismatches the step-2
  fingerprint; (5) second-channel independent verification — recompute the fingerprint from the
  landed source, compare with step 2, build a fresh trust record over the final frozen tree, stop
  if fingerprint differs, if the record came from a different tree, or if it was taken from a
  bundle; (6) fresh certification only, within 90 days, with the current approved record, no
  retroactive validity; (7) revocation — immediate caller-supplied refusal, then pin removal +
  new approved record + re-certification, with an explicit demonstration that the old verifier
  copy fails against the new record before relying on revocation. This matches the implementer
  report §5 and is complete for a ceremony of this form. Minor wording softness noted, not a
  blocker: step 2 says "where possible" for channel independence from step 1, but its stop
  condition (bundle-only channel stops the ceremony) keeps the hard requirement where it matters.
- Production pin is EMPTY in code: `src/az03_native/observe.py` line 154,
  `TRUSTED_REVIEW_KEYS = MappingProxyType({})`, with comments forbidding any fixture/test key.
  Grep over `src/az03_native/*.py`: the string `fixture-key-1` appears only in comments warning
  against pinning it (in `observe.py` and `trust_record.py`), never as a pin value; no other
  `TRUSTED_REVIEW_KEYS =` assignment exists in source. No fixture/test key is pinned into
  production anywhere found.

## 7. Stage 2 follow-ups — VERIFIED, with one decomposition correction

- **F1 (Shutdown wording): FIXED in wording, code order left alone — verified.** `Controller.mqh`
  `Shutdown()` comment now states Observe `Stop()` first, its Pump converting a trailing gap to
  gap + heartbeat + stop, so the driver's `FinalizeActive` trailing-kind check sees `stop` and
  CAN finalize; a stale clock still leaves the day unclosed; the gap stays in the Observe chain
  and the adapter fails any overlapped day. Shutdown is NOT reordered, and the comment says
  reordering needs Windows evidence. The Stage 2 report's §2 Controller row now carries a dated
  "Stage 3 correction 2026-10-30, original wording kept for audit" note: the original wording
  ("a stale clock or Observe gap at shutdown leaves the day unclosed, as documented") is still
  present in the row, with the correction appended in brackets. That is an appendix-style
  correction, not a silent rewrite. No prior-round report was edited by this reviewer; the note
  was already present and is verified as presented.
- **F2 (NoteTick server-epoch bound, no OnTick wiring): FIXED — verified.** Native `NoteTick`
  (`BrokerSessionsDriver.mqh` lines 337–346) refuses `tick_epoch > account.server_epoch` with
  `broker_driver_tick_future` and sets `m_suspended`, before the tick-day check; Timer-cadence
  Pump ticks (`tick == server_epoch`) are unaffected. `Controller.Tick()` still does not call
  driver `NoteTick()` (verified: `Tick()` contains no driver call; the header comment states
  NoteTick is still NOT wired). Python `note_tick(..., server_epoch=None)` refuses the same way
  when a server epoch is supplied (`broker_driver.py` lines 373–375) and `pump()` passes
  `server_epoch=epoch` for its Timer-cadence ticks. Note: a bare Python `note_tick()` without
  `server_epoch` remains unbounded (legacy test calls); the docstring says production callers
  must always supply it and `gated_pump` does. That matches the native behaviour only where the
  epoch is supplied — acceptable for a mirror, and the native path always has the account epoch.
- **F3 (mirror fixes): ALL VERIFIED in code and tests.** (a) `diagnose_sessions` mirrors native
  `QueryDiag`/`CollectDiag`: per kind, indices 0–7 `ok`, present index 8 `present` with immediate
  return (matching native `&&` short-circuit on the first bound kind), first absent index
  `absent` and stop; index 8 is never also `ok`. (b) `check_migration_identity` requires
  `current_raw` (fails closed without it) and requires the current marker to equal the native
  current-pair format with `sha256 == digest(current_raw)`; the old docstring overstatement is
  removed. (c) `gate_driver` enforces `< 1 << 53` for `commit_sequence`/`commit_generation`
  (bound is `<`, not `<=`, and the test asserts `2^53` refused and `2^53 - 1` passes the gate).
  (d) `tracker.pump()` still does not run gates — now documented as an explicit lifecycle-mirror
  limitation — and `gated_pump()` runs `gate_driver()` first, refuses without writing on gate
  failure, and requires `account["server_epoch"] == epoch`. No check was weakened.
- **F4 (Timer coupling): DOCUMENTED, logic unchanged — verified.** `Controller.mqh` Timer comment
  (ROUND6 Stage 3 F4) states the driver Pump runs even when the same-tick Observe Pump returned
  false (only waiting/poisoned suppresses it), the driver gate checks only the Observe archive
  pair and, at finalize, the trailing kind — not Observe writer health — and driver records
  written while Observe is failing are not evidence on their own (adapter chain + gap-overlap
  checks still apply). No Timer behaviour change was made.
- **F7: (a) FIXED + native case added; (b) FIXED — verified.** (a) Python cross-day backward Pump
  test exists (pump Tuesday, then pump Monday → `broker_driver_day`, Tuesday retained, sequence
  unchanged) and the native Fixture A case exists (`BrokerSessionsDriverCases.mqh` lines 89–93:
  Monday Pump after Wednesday active → `broker_driver_day`, sequence 2 retained, active Wednesday
  retained). The old same-day backward-tick test/case is unchanged and still correctly described
  as a backward tick, not a day move. (b) Native `NoteTick` no-active-day (line 336) and
  tick-day-mismatch (line 349) branches now set `m_suspended`, matching the writer-failure
  branches; Python `note_tick` sets `suspended` on no-active-day too.
- **F5, F6: CARRIED, not fixed — confirmed.** No change to the manifest-only Recover freeze (F5)
  or the overnight next-day tick-loss behaviour (F6) was made in this stage; both remain
  fail-closed and disclosed, with the Windows checks still owed (§9).
- **suites.json arithmetic — VERIFIED, with a decomposition correction.** `suites.json` sums to
  **3021** across 19 suites (recomputed by script), and `broker_sessions` is **92**. The registry
  number 92 is correct for the harness, but the implementer report's decomposition
  ("35 writer + 57 driver") is off by one and should be corrected in a future report note:
  counted directly from source, `BrokerSessionsCases.mqh` has **34** `AZAssert` calls,
  `BrokerSessionsDriverCases.mqh` has **57** (including the 2 new Stage 3 cases:
  `broker_driver_future_tick_refused` and `broker_driver_cross_day_backward_pump_refused`, both
  present and uniquely named), and the harness itself contributes **1** unconditional
  `actual_native_version` assert (`AZ03Harness.mq5` line 168, `az_assertions++` per `Assert.mqh`)
  that runs for every suite — 34 + 57 + 1 = 92. The same +1 explains Stage 2's 90 (34 + 55 + 1).
  Because `fixtures.validate_native_summary()` compares the harness-reported `case_count`
  (`az_assertions`) to the registry value, 92 will match at runtime; the error is documentary
  only and is **not** a code blocker. No other suite changed in `suites.json`.
- **Native cases NOT RUN on Linux.** The 2 new native cases and the whole broker_sessions suite
  were verified here only by static reading (assert names, codes, suspension/retention assertions,
  and brace/paren balance — see §8). No native PASS is claimed by this review.

## 8. Guards / parameters untouched — VERIFIED by grep and reading

- `Controller.mqh` `EffectiveLive()` (lines 127–140): still Tester-only —
  `MQLInfoInteger(MQL_TESTER) && StringFind(m_root,"AZ03-Test/")==0` plus verified activation,
  binding, build/reference, owner generation, expiry, `requested_mode=="Live"`, confirmed,
  runtime-ready, connected, not poisoned. Unchanged in substance.
- `InstallActivationEvidence` (lines 388–393): still Tester + `AZ03-Test/` required, else
  `release_producer_unavailable`. Unchanged.
- `certificate.py` line 1059: `live_activation_allowed` is exactly `status == "passed"`, with the
  comment that it is still not an activation and the native guard still refuses production Live.
  Unchanged.
- Production trust pin empty (§6). No Telegram/installer gate in `certificate.py` (§5). No
  strict-schema field added (§3). No strategy, execution, or management file is in the Stage 3
  changed-file list, and no strategy parameter change was found in the reviewed edits.

## 9. Tests actually run by this reviewer (Linux, Python only)

Environment: the existing `/tmp/az03-venv` (pytest 9.2.0, ruff 0.17.3,
`cryptography 50.0.2` — the pinned version); `/tmp/pytest-of-root` cleaned before the run;
command from the tree root with `PYTHONPATH=src:tests:scripts`. (System python3 has no
`cryptography`/pytest, so the venv is the correct runner; the implementer's "fresh /tmp venv"
claim is consistent with this venv's pinned version.)

- **New trust-record file + updated driver file, together: 63 passed, 0 failed, 0 skipped.**
  That is 22 trust-record tests (`tests/test_az03_native_trust_record.py`, 22 test functions
  counted) + 41 driver cases (`tests/test_az03_native_broker_driver.py`: 36 test functions, of
  which 2 are parametrized into 3 + 4 cases, i.e. 36 − 2 + 7 = 41). Both match the implementer
  report's counts exactly. The 7 new Stage 3 driver tests are present and passing
  (current-marker digest mismatch, missing current raw, 2^53 bound, future tick + recovery,
  no-active-day suspension, cross-day backward Pump, gated Pump pass/fail).
- **Adversarial checks run by this reviewer beyond the test files** (all in `/tmp` scratch, tree
  untouched except this report): real-tree trust record builds and verifies (27 files, empty key
  list); tampered aggregate → failed; tampered size → failed; nested unknown field → failed;
  extra `.py` in a scratch tree copy → failed; lock pin `50.0.2` → `50.0.3` in a scratch copy →
  failed with changed aggregate; dependency check on the real environment → passed, mismatched
  pin → failed, unknown package → failed; verify-script no-record run → `activation_trust:
  not_checked` in output; bad-record run → exit 1 with `activation_trust: failed`.
- **Lint:** `ruff check` passes and `ruff format --check` passes on all 7 changed Python files
  (`trust_record.py`, `observe.py`, `certificate.py`, `broker_driver.py`,
  `verify_az03_native_release.py`, both test files). Output: "All checks passed!" /
  "7 files already formatted".
- **MQL syntax sanity (no compiler available):** after stripping `//` comments and quoted strings,
  braces and parentheses balance exactly, reproducing the implementer figures:
  `BrokerSessionsDriver.mqh` 57/57, 232/232; `Controller.mqh` 105/105, 646/646;
  `BrokerSessionsDriverCases.mqh` 10/10, 261/261. This is NOT a compile check: 0 errors /
  0 warnings is NOT established.
- **Not re-run here (environmental, unchanged from the implementer report):** the wider Python
  scopes that fail on the missing `.tmp/az03-native-reference-final/` frozen reference and the
  locally missing `scripts/StateLockHelper.ps1` (Stage 1 Finding F1; exists remotely at `d226a27`,
  not invented here). Those gaps are Windows-lane provisioning items (§10), not Stage 3 regressions,
  and this reviewer did not edit tests to skip them. No native suite was run.

## 10. Windows / user steps still owed (unchanged in substance from the implementer report §7)

1. `scripts/test_az03_mql5.ps1 -Suite broker_sessions` on the Windows lane with the provisioned
   frozen reference and full checkout (including `scripts/StateLockHelper.ps1`): must compile
   0 errors / 0 warnings and report **92 cases, 0 failed** (34 writer + 57 driver + 1 harness
   version assert — see the §7 correction), with `broker_sessions_writer.passed == true` and
   `broker_sessions_driver.passed == true`, retained fixtures byte-valid, including the 2 new
   Stage 3 cases (future-tick refusal, cross-day backward Pump refusal).
2. `scripts/test_az03_mql5.ps1 -Suite controller` must still pass (Shutdown/Timer changes are
   comment-only; no behaviour change in either).
3. Re-run the full Python suite on the final frozen source (trust-record, driver,
   broker_sessions, observe_writer, certificate, runner, stage3_identity, stage4_signed_review)
   and record exact pass/fail/skip/error counts; resolve the Linux environmental failures by
   provisioning, not by editing tests to skip them; resolve any 90-day review-age failure with a
   fresh signed review, never by disabling the rule or back-dating a review.
4. Windows activation trust run (operator + Windows lane): build a trust record over the final
   frozen verifier tree, verify it independently by a second channel, install exactly
   `cryptography==50.0.2`, then run `verify_az03_native_release.py --trust-record <record>
   --approved-verifier-source-sha256 <hash>` against a passed certificate and confirm exit 0
   with `activation_trust: passed` — with the approved hash always supplied independently (see
   §1b); then confirm a stale verifier copy against the same record exits 1, and that a
   certificate-only run reports `activation_trust: not_checked` and is not presented as trust
   evidence. An end-to-end passed-certificate + failed-trust CLI demonstration is still owed
   (§4 precision note).
5. User ceremony (§6, EA guide steps 1–7) must be completed by the user/reviewer before any pin
   exists in production; until then the pin stays EMPTY and no activation certificate can pass
   `final_review`. No step may be performed by an agent on the user's behalf beyond preparing
   documents.
6. Real Observe-first driver run, overnight check, gap/restart check, and Timer-cadence tick
   check — carried unchanged from Stage 2 report §8 steps 4–7 and Stage 2 review §9 steps 4–7
   (at least 2 full server trading days + 1 rollover + 1 accepted setup on the real broker;
   overnight-session finalization vs the adapter's 1800 s edge, reported not worked around;
   unclosed restart behaviour; Timer-cadence tick-span edges, with any future OnTick wiring to
   include the F2 server-epoch bound). F5/F6 carried items (§7) are covered by these checks.
7. Stage 4 hardening items from this review (do not drop silently): (a) imported-pin vs
   tree-pin divergence (§1c); (b) `certify()` `None` max-age affordance / certificate policy
   stamping (§3); (c) `revoked_key_ids` type tightening (§3); (d) lock-vs-imports audit for
   future verifier imports (§2); (e) correction of the "35 writer" decomposition to
   34 + 57 + 1 (§7); (f) never present a pairwise-only trust pass or a `check_activation_inputs`
   dict result as current approval without the ceremony's independent channel (§1b, §4).
   After 1–6, a separate reviewer re-reviews the Windows evidence before any handoff claims
   Task 15 progress beyond "trust-record code + fixture tests complete, Windows evidence and
   user ceremony pending". `release_certified` stays false and Live stays disabled throughout.
