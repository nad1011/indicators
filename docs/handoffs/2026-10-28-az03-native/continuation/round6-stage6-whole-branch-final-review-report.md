# ROUND6 Stage 6 — INDEPENDENT WHOLE-BRANCH FINAL REVIEW (code-review level only)

- **Tree reviewed:** `~/workspace/az03/d226a27/` (claimed ROUND5 head
  `d226a27e1a5978f381e1af2803358462c8fe24cc`, branch
  `feature/az03-native-mql5`, repo `nad1011/indicators`). Local work only.
- **Reviewer role:** Stage 6 independent whole-branch final reviewer.
  No subagent was spawned. No source file was edited by this review.
  The only file written by this review is this report.
- **Constraints honoured:** no push, no PR, no merge, no Live, no
  production EA install/attach, no MT5 migration commit, no cutover,
  no real Telegram send, no strategy parameter change, no private
  binding, credential, account journal, terminal, or `.superpowers`
  content copied or included, no `gpt-6-astra` used.
- **Linux limits (read before trusting any count below):** this VM has
  no PowerShell and no MT5/MetaEditor. No native suite was rerun here
  and no skipped native test is marked PASS anywhere in this report.
  The tree contains no `.git` directory, so "unchanged" claims below
  were verified by inspection, grep, hash recomputation, and test
  runs — not by a git diff against `d226a27`. A diff-based
  confirmation in a real checkout remains a Windows-lane courtesy
  check, not a reason to withhold this PASS.

## Verdict: PASS — at code-review level ONLY

PASS means: no code-review blocker was found in the ROUND6 stages
(§2), no guard was loosened (§4), no ROUND6 failure in my own Python
union names ROUND6 code (§5), and the one wrong mechanism claim found
in a stage report (§3) does not change the safety conclusion because
the real guards were verified in code.

PASS does **not** mean any of the following, and must never be quoted
as meaning them:

- **Release certification is NOT granted.** It is still pending.
- **Task 15 is NOT complete in full.** Its code (producer, adapter,
  driver, fence — see §2) is complete at code-review level, but its
  acceptance evidence is not: Windows native runs on the new closure,
  a full Python run on the final frozen source, real Observe, real
  monitor/installer evidence, and the user ceremony/MT5 steps in §8
  are all still owed. Fixture PASS never completes Task 15.
- **Native acceptance is NOT established.** Every ROUND6 native case
  (broker_sessions driver cases, Stage 3 cases, Stage 5 O1 case) is
  NOT RUN on Linux.
- **Live stays disabled.** EffectiveLive stays Tester-only and
  `InstallActivationEvidence` still refuses production (§4).

There are **no open code-review blockers** (file:line list: none).
The release-evidence items in §8 are blockers for any release or
Task 15 completion claim, not code-review blockers for this PASS.
If any §8 Windows item fails, that failure — not this Linux review —
is authoritative, and the affected claim must return for a fix round.

## 1. Hash / closure: ROUND5 proofs no longer prove the ROUND6 source

### 1.1 Recomputation against `round5-windows-results.json`

Method: SHA-256 over local file bytes for every one of the 80
`source_hashes` entries in
`docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-results.json`.

| Result | Count |
| --- | --- |
| MATCH | 70 |
| MISMATCH | 5 |
| MISSING locally | 5 |
| Total entries | 80 |

The 5 MISMATCHes are exactly the ROUND6-changed native closure files
present in the ROUND5 table. Each mismatch is an expected consequence
of a ROUND6 stage edit, not a surprise corruption — but that is
precisely why the ROUND5 proofs below no longer cover them:

| File | ROUND5 expected | Local (ROUND6) SHA-256 |
| --- | --- | --- |
| `mt5/Include/AZ03/BrokerSessions.mqh` | `bc110d4ca92981c2ab7a29d6f9fdbbb8c12bb8bd7b781993d4b92d4c0c681a50` | `2c0f95fc6ef0d12446e996f2265a021c7d882b4fd25c176f5ff7874d26981ddb` |
| `mt5/Experts/AZ03Harness.mq5` | `43363ee8845d58c90a3373eeff7c065438cfb72867f3e939218da49164586b40` | `64cd6af3d17960876307d0431c691f7a244feded2942295c7728e10c3289fb2e` |
| `mt5/Include/AZ03/Controller.mqh` | `0355978156f0be07b9c2b9c500e7d7722a819a4d01636964aeaa42c4537005e0` | `c01a1f94478d93b21aed26de25c1bf28928f884325320f6482c8ba93ae6e7849` |
| `mt5/Tests/AZ03/ExecutionCases.mqh` | `3b72eb63775f79acbcc632aab6ee1fba797584bc1009f426aebf668ff7bb1efb` | `12a5bba9a372072f9f562a90713bf484da841f818f48d90159afc5ffd1e59a81` |
| `mt5/Tests/AZ03/suites.json` | `2c72192e64153d39109608752794d2ffd6c5bf695f4102caa420950013c64fd1` | `0966f83f1e1169f422eb664f77e33038edfe2dda32aeb8a63085658fe828dacd` |

The 5 MISSING files are exactly the 5 Stage 1 remote-verified files.
I did **not** re-verify them remotely in this stage, so their remote
verification rests on Stage 1, not on me. Locally they are still
absent, and that absence is a snapshot artifact, not a repo gap
(Stage 1 verified all 5 remotely at `d226a27` by SHA-256):

| File | ROUND5 expected SHA-256 | Stage 1 remote reason |
| --- | --- | --- |
| `mt5/Tests/AZ03/H1ExpectedVectors.mqh` | `7a489e11…c72a03` | Oversize (>300 KB fetch skip) |
| `mt5/Tests/AZ03/IfvgExpectedVectors.mqh` | `e635722b…a8671fb` | Oversize (>300 KB fetch skip) |
| `mt5/Tests/AZ03/OrderBlockExpectedVectors.mqh` | `bc10791f…e6ff0` | Oversize (>300 KB fetch skip) |
| `mt5/Tests/AZ03/StrategyExpectedVectors.mqh` | `3211cd76…a4088e18` | Oversize (>300 KB fetch skip) |
| `scripts/StateLockHelper.ps1` | `13dafc9a…59297c` | Small (3,792 bytes); fetch-snapshot incompleteness, not size |

Stage 1 reported 75 local MATCHes before ROUND6. This review finds
70 — exactly 75 minus the 5 ROUND6 mismatches above. No other local
file contradicts the ROUND5 hash table.

### 1.2 Every ROUND6-changed native closure file

Stated plainly: **the ROUND5 compile (0 errors / 0 warnings), suite
(2964 assertions), and replay (129,092 closes, 0 unexplained
mismatches) proofs no longer prove the new source for any file in
this list, and because the harness, Controller, and registry are
closure-wide, the whole native lane must be rerun on the new closure
— not just the three named suites.**

| Native closure file | ROUND5 table? | ROUND6 change |
| --- | --- | --- |
| `mt5/Include/AZ03/BrokerSessionsDriver.mqh` (new) | No — new file, SHA-256 `b408abb7b23ab71de252d22e106b0ec1867043789b9e9763db0d95cdaa5a4d42` | Stage 2 driver; Stage 3 F2 bound + F7b suspension |
| `mt5/Tests/AZ03/BrokerSessionsDriverCases.mqh` (new) | No — new file, SHA-256 `b12d7c39276f7a01c9f578a2b5e86f89fe95ff49d6a11c70e302ae046568b2de` | Stage 2: 55 asserts; Stage 3: +2 = 57 asserts |
| `mt5/Include/AZ03/BrokerSessions.mqh` | Yes — MISMATCH (§1.1) | Stage 2 additive diagnostics + `DiscardUncommittedDay` only |
| `mt5/Include/AZ03/Controller.mqh` | Yes — MISMATCH (§1.1) | Stage 2 driver wiring; Stage 3 F1/F4 comments only |
| `mt5/Experts/AZ03Harness.mq5` | Yes — MISMATCH (§1.1) | Stage 2 driver-case inclusion under the existing broker_sessions macro |
| `mt5/Tests/AZ03/ExecutionCases.mqh` | Yes — MISMATCH (§1.1) | Stage 5 test-only seam + O1 case (17 asserts); no production file touched |
| `mt5/Tests/AZ03/suites.json` | Yes — MISMATCH (§1.1) | Registry: broker_sessions 35 → 90 → 92; execution 197 → 214; total 2964 → 3019 → 3021 → 3038 |

ROUND6-changed Python files (not in the ROUND5 native hash table, but
they equally invalidate the ROUND5 full-Python result of 2493 passed /
22 skipped as proof for the new Python source):
`src/az03_native/broker_driver.py` (new),
`src/az03_native/trust_record.py` (new),
`contracts/az03-verifier-dependencies.json` (new),
`src/az03_native/observe.py`, `src/az03_native/certificate.py`,
`scripts/verify_az03_native_release.py`, `src/az03_native/migration.py`,
`scripts/migrate_az03_native.py`,
`tests/test_az03_native_broker_driver.py`,
`tests/test_az03_native_trust_record.py`,
`tests/test_az03_native_observe_startup.py`,
`tests/test_az03_native_stage4_hardening.py`,
`tests/test_az03_native_migration_strict.py`,
`tests/test_az03_native_migration_native.py`,
`tests/test_az03_native_migration_receipt.py`,
`tests/test_az03_native_execution.py`,
plus `docs/az03-mql5-ea.md` (procedure/ceremony docs, not code).

Frozen manifest note (carried from Stage 1, re-confirmed as
unrecomputable here): `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`
is a recorded constant (`src/az03_native/certificate.py:39`,
`src/az03_native/fixtures.py`, `src/az03_native/migration.py:26`),
the hash of the provisioned `.tmp/az03-native-reference-final/manifest.json`,
which is absent locally. It cannot be recomputed on this Linux tree.

### 1.3 Suites arithmetic (recomputed, not copied)

- `mt5/Tests/AZ03/suites.json`: 19 suites, total **3038**.
- broker_sessions **92** = 34 writer `AZAssert` + 57 driver `AZAssert`
  + 1 harness `actual_native_version` assert. The Stage 3
  implementer's "35 writer + 57 driver" decomposition is wrong by
  one; the Stage 3 reviewer's 34 + 57 + 1 correction is right, and
  my counts confirm it (`BrokerSessionsCases.mqh` = 34,
  `BrokerSessionsDriverCases.mqh` = 57, harness line 168 = 1).
  The same +1 explains Stage 2's 90 (34 + 55 + 1).
- execution **214** = 197 + 17 (Stage 5 O1 case, §2.5).
- All other suites unchanged from ROUND5 (services 272, migration
  33, controller 165, management 403, observe 50, state 75, etc.);
  `expected_failures` unchanged (only `smoke-red` = 1).
- Chain check: 2964 + 55 (Stage 2) + 2 (Stage 3) + 17 (Stage 5) = 3038.

## 2. Stage-by-stage re-derivation

### 2.1 Stage 1 (pull / verify) — AGREE, with one scope limit

AGREE on: 80-entry hash table structure, the 5 locally missing files
and their Stage 1 remote verification, the frozen-manifest
unrecomputability, the services/migration 272/33 correction, the
compile-log placeholder artifact, and the checkpoint-claim gap
(portable replay artifacts carry no checkpoint fields; the
200/64546/120000 claim rests on code constants and review prose).
NOT reproduced by me: remote GitHub verification (no remote probe
was run in this stage) and the exact git mode `100644` for ROUND3
logs (Stage 1 already flagged this as unverified). Neither gap
changes any ROUND6 conclusion.

### 2.2 Stage 2 (production BrokerSessions driver) — AGREE, PASS stands

Verified in code, not from the report:

- Gate order, `mt5/Include/AZ03/BrokerSessionsDriver.mqh:201`
  `Gate()`: ownership (held, journal sequence > 0, journal owner
  generation == owner generation) → account (fresh bound snapshot,
  binding identical to state, connected, complete, server epoch > 0)
  → configuration (mode exactly `Observe`, confirmed, binding/build/
  reference identical to the driver's, id/version non-empty;
  identity immutable once `m_ready`, code
  `broker_driver_configuration_changed`) → migration state
  (`committed_native`, positive sequence/generation below 2^53,
  artifact/projection/source-archive hashes valid, reference equal,
  source home non-empty) → fresh service clock (`AZServiceClock` +
  `AZMapTime`, produced <= now < expiry, never machine UTC) →
  committed migration identity (`MigrationIdentity()` via
  `ReceiptCheck()`, canonical receipt bytes, current + Observe
  archive markers, missing archive refuses with the exact code
  `broker_driver_observe_archive_missing`) → writer Configure /
  Recover (committed days only, freeze on failure via `m_failed`).
  Every public action (`Pump:292`, `NoteTick:332`, `Finalize:353`)
  re-runs `Gate()` first; a failed gate suspends with no write, no
  finalize, no backfill.
- Day lifecycle, `Pump:292-330`: no active day → `BeginDay` +
  Timer-cadence tick; same day → tick; next day → `FinalizeActive`
  with the **current** account server epoch, then `BeginDay`;
  current >= active + 172800 → `DiscardUncommittedDay` (writer
  `BrokerSessions.mqh:286`, touches only in-progress fields, never
  sequence/last-day/previous/count/ready) and begin the current day
  with no record for the discarded day; backwards day refuses with
  `broker_driver_day`, active day retained; off-midnight day
  (`day_start % 86400 != 0`) refuses with
  `broker_driver_off_midnight` before `BeginDay`.
- Finalize, `FinalizeActive:260-285`: refuses on missing/unreadable
  Observe chain (`broker_driver_observe_chain`), trailing kind
  `gap` (`broker_driver_observe_gap_pending`), session-collection
  failure, or a finalization clock proof outside the 600 s window;
  append/write failure freezes (`m_failed`).
- ROUND5 fixes preserved in `BrokerSessions.mqh`: midnight label
  (`day_start % 86400 == 0` in canonicalizer, `BeginDay`,
  `AppendDay`, `Recover`); 9th-session refusal, never truncation
  (original query line 107 and diagnostic query line 140, both
  `broker_session_bound` at index 8, arrays cleared); writer
  `AppendDay` bound 8 sessions per kind and 31 day records;
  empty-day publish/recovery/null-tick cases still present in
  `BrokerSessionsCases.mqh:64-68`.
- Session-less split SOUND: the harness bootstrap
  (`AZ03Harness.mq5:52`) provisions a trade session for every
  weekday (days 0–6), then overrides Monday (1 trade + 1 quote)
  and Wednesday (9 of each) under `AZ03_BROKER_SESSIONS_SUITE`,
  so no weekday can yield an empty trade array through the broker
  API in this fixture. A native driver session-less case would have
  to fabricate sessions and bypass the very API the driver
  observes. Writer-level native empty-day cases plus Python
  tracker/adapter coverage are the correct split; no
  session-injection backdoor was added, and none should be.
- Controller wiring, `Controller.mqh`: include line 9, member line
  18, `Configure` in `Init` after Observe (line 363), `Pump` +
  `broker_sessions` health in `Timer` after the Observe Pump
  (lines 536–548, driver failure reported as waiting, never a
  poison, and `Timer` still returns the `Tick()`/`Drive()` result),
  best-effort `Finalize` in `Shutdown` after Observe `Stop`
  (lines 573–574). `Controller.Tick()` does **not** call driver
  `NoteTick()`; ticks run at Timer cadence only in this stage.
- No machine time in driver/writer: grep for `TimeCurrent` /
  `TimeGMT` / `TimeLocal` / `GetTickCount` in both files returns
  nothing (the `GetTickCount64` in `Controller.mqh` feeds only
  `inputs.observed_msc`, not any driver epoch).
- Certificate lane unchanged: driver evidence is verified by the
  **existing** `broker_trading_days` adapter
  (`src/az03_native/broker_sessions.py:371`
  `evaluate_broker_sessions`), requiring at least 2 verified broker
  trading days plus 1 accepted setup inside a verified day, under
  one binding/build/config/reference/migration identity. No new
  lane, no new schema field, no Telegram/installer gate was added.

Carried non-blockers (Stage 2 review F1–F7, as fixed or carried in
Stage 3): F1 shutdown-gap wording (fixed in Stage 3, §2.3); F2
NoteTick bound (fixed in Stage 3); F3 mirror divergences (fixed in
Stage 3); F4 one-directional Timer coupling (documented in Stage 3,
Controller Timer comment); F5 manifest-only Recover freeze
(fail-closed, carried); F6 overnight next-day tick loss
(adapter-failed, carried); F7a true cross-day backward test (added
in Stage 3) and F7b suspension on NoteTick refusals (fixed in
Stage 3).

### 2.3 Stage 3 (verifier-source trust record) — AGREE, PASS stands

Verified in code:

- Trust record, `src/az03_native/trust_record.py`: scope is every
  `.py` under `src/az03_native/` (excluding `__pycache__`) plus
  `scripts/verify_az03_native_release.py`,
  `contracts/az03-native-v1.schema.json`,
  `contracts/az03-verifier-dependencies.json`, `pyproject.toml`;
  aggregate is SHA-256 of UTF-8 `path=sha256` rows sorted by path,
  LF-joined, no trailing LF, raw bytes never normalised;
  `verify_trust_record()` refuses on non-object, any unknown
  top-level field (including injected key/flag fields), wrong
  schema, bad aggregate hex, malformed file entries, missing/extra/
  hash- or size-mismatched files, aggregate mismatch, key-id
  mismatch against the imported pin, and — when supplied — any
  recorded/recomputed hash differing from the approved hash. No
  bundle, environment, flag, or caller key can supply trust: the
  module imports no `os` environment access for trust, and key ids
  come only from the imported `observe.TRUSTED_REVIEW_KEYS`.
- Dependency pinning: `contracts/az03-verifier-dependencies.json`
  pins exactly `cryptography ==50.0.2` (schema
  `az03-verifier-dependencies-v1`); the lock is itself in verifier
  scope, so changing it changes the verifier hash and requires a
  new approved record. `check_verifier_dependencies()` refuses,
  never warns, on missing/mismatched/unknown packages. The static
  claim that `cryptography` is the verifier's only third-party
  import was re-checked by the Stage 3 reviewer (AST scan); I did
  not re-run that scan, but no ROUND6 code path after Stage 3
  introduces a new third-party import in the verifier scope, and
  any such import would still be hashed as a verifier file.
- Max-age / revocation, `src/az03_native/observe.py:941-945,971-975`:
  `(today - day.date()).days > max_age_days` fails — exactly 90
  days passes, 91 fails; failure is FAIL, not pending; revocation
  is checked after the pin check and **before** signature
  verification, so a revoked key fails even while still pinned and
  even when its signature verifies; pin removal remains durable.
  `certify()` default is `REVIEW_MAX_AGE_DAYS = 90`
  (`observe.py:161`, `certificate.py:553`); the production verify
  script passes no `review_max_age_days`, so production
  certificates stamp 90 (§2.4 H1). No field was added to the strict
  review schema; max-age/revocation are verifier-side parameters.
- Activation reader, `trust_record.py:436` `check_activation_inputs`:
  requires certificate dict with `status == "passed"` **and**
  `live_activation_allowed is True` (identity check, so truthy `1`
  is refused), a passing trust record (and approved hash when
  supplied), and a dependency lock (omitted lock refuses). The
  verify script (`scripts/verify_az03_native_release.py:45-63,95,111-123`)
  turns any trust/dependency/approved-hash failure into exit 1
  with `activation_trust` in the printed JSON, and labels a
  no-record run `activation_trust: not_checked` — exit 0 then does
  NOT establish verifier-source trust. Passing this gate still does
  NOT activate Live: `observe.request_activation()` and the native
  guard change are still required, and the native guard still
  refuses production on its own.
- Ceremony, `docs/az03-mql5-ea.md` steps 1–7: independently
  confirmed reviewer identity; independently obtained public-key
  fingerprint (never trusting a fingerprint inside a
  review/bundle/certificate); recorded decision outside the bundle
  (stop if it names a fixture key, in particular `fixture-key-1`,
  a non-reviewer-held private half, or a reused key id); pin into
  reviewed verifier source only; second-channel independent
  verification plus a fresh trust record over the final frozen
  tree; fresh certification only (within 90 days, with the current
  approved record, no retroactive validity); revocation as
  immediate list refusal, then pin removal + new record +
  re-certification, with a demonstrated stale-copy refusal before
  relying on revocation. Production pin is EMPTY (§4).
- Stage 2 follow-ups: F1 wording fixed (Controller Shutdown comment
  now states Observe `Stop()` first, its Pump converting a trailing
  gap to gap + heartbeat + stop, so `FinalizeActive` sees `stop`
  and CAN finalize; a stale clock still leaves the day unclosed;
  the gap stays in the Observe chain and the adapter fails any
  overlapped day; Shutdown NOT reordered); F2 bound fixed (native
  `NoteTick` line 346 refuses `tick_epoch > account.server_epoch`
  with `broker_driver_tick_future` and sets `m_suspended`; Python
  `note_tick` refuses the same way when a server epoch is supplied,
  and `gated_pump` supplies it); F3 mirror fixes verified
  (diagnose per-index semantics, current-marker digest required,
  2^53 bound `< 1 << 53`, `gated_pump` gate-first); F4 coupling
  documented; F7a cross-day backward test added (Python + native
  Fixture A case line 93); F7b suspension fixed (native
  `NoteTick` lines 336, 349). F5/F6 carried, not worked around.

Disagreements / precisions (agree with the Stage 3 reviewer, not
with the implementer's literal wording where they differ):

- The implementer's "35 writer + 57 driver" decomposition is wrong;
  the correct decomposition is 34 + 57 + 1 (§1.3). Documentary
  only; the registry value 92 is correct for the harness.
- The implementer's "accepts ONLY the output of `certify()`" is a
  caller contract, not a cryptographic property of the certificate
  dict: a direct library caller could hand
  `check_activation_inputs` a hand-built
  `{"status": "passed", "live_activation_allowed": True}` dict and
  the cert leg would pass. Production safety comes from the verify
  script, which generates the certificate internally and never
  accepts an external certificate dict. No CLI/server path
  accepting an external certificate dict into this gate may be
  added without a new review.
- The pairwise trust limitation is honestly disclosed and accepted:
  an old record + old verifier pair passes a pairwise check; only
  the ceremony's independent channel + approved hash makes it
  current approval. A pairwise-only pass must never be presented
  as current approval. The Windows activation run must always pass
  `--approved-verifier-source-sha256` obtained independently (§8).

### 2.4 Stage 4 (Observe startup fence + H1/H2) — AGREE, PASS stands

Verified in code:

- Fence audit: before this stage `apply_observe` had no startup
  parameter or check, and the installer (`scripts/install_az03_native.ps1`)
  only copies validated bytes and never runs `apply-observe` or
  attaches anything, so it could not have been the fence. The
  native gates (`Observe.mqh:156` `Gate()` requiring
  `committed_native`; `Migration.mqh` import requiring Observe mode;
  Panel commit requiring a prior Observe import) are real but
  unreachable from the offline Python script, so none could stop
  `apply-observe` itself from fencing a fresh-install legacy home.
  A code fence was needed, and it was implemented in the migrate
  script / migration library (which owns `apply-observe`), not
  duplicated in PowerShell.
- Fence strictness, `src/az03_native/migration.py:725-807`
  `_validate_observe_startup()` and constants lines 33–44: exact
  7-field set `{schema, binding, mode, observe_running,
  startup_kind, confirmed_utc, procedure_ref}`; schema exactly
  `az03-observe-startup-v1`; `procedure_ref` exactly
  `docs/az03-mql5-ea.md: Observe startup self-attach procedure`;
  mode exactly `Observe`; `observe_running` exactly `True`
  (`is not True` refuses, so truthy `1` / `"yes"` refuse);
  `startup_kind` only `fresh_install_self_attach` or
  `running_ea_migration`; binding canonically equal to the
  artifact binding; `confirmed_utc` tz-aware ISO 8601, not future,
  not older than 1 hour (`>` not `>=`, so exactly 1 hour passes
  and 1 hour + 1 second refuses). Every refusal carries the
  procedure message. `apply_observe` (line 809) validates at line
  823 **before** `verify_migration`, before the source-home check,
  before the `az03_mt5` ownership/state imports, and before any
  fencing/staging — so a refusal leaves the legacy home unfenced
  and unchanged, and never depends on the `numpy`-requiring import
  chain. The attestation is required on **every** call, including
  an idempotent resume. The CLI (`scripts/migrate_az03_native.py:42-50`)
  deliberately does NOT make `--observe-startup` argparse-required,
  so a missing attestation refuses with the full procedure message
  (exit 1), not a terse usage error.
- Honest limitation, accepted (not a blocker): an offline script
  cannot query MT5, so the fence proves a fresh, binding-bound
  attestation naming the reviewed procedure was supplied — it does
  **not** by itself prove MT5 liveness. A fabricated attestation is
  possible for a dishonest operator, exactly as a fabricated broker
  envelope is; the broker-envelope, native import, and user-only
  Panel commit gates still apply, and the attestation file must be
  retained with the migration evidence. What the fence enforces —
  ordering and explicitness — is exactly the gap that existed.
- Procedure completeness, `docs/az03-mql5-ea.md:426-560` "Observe
  startup self-attach procedure (fresh install)": prerequisites in
  order (Steps 0–1 done, Step 5 `inspect` + `prepare` done but NOT
  `apply-observe`, config/build/reference/migration identity
  agreeing in every leg including frozen reference hash
  `84796537…`, operator logged in to the exact account/server on a
  NAS100 chart); stop point (legacy home NOT yet fenced; an
  already-fenced home resumes only with a fresh
  `running_ea_migration` attestation, never by deleting
  handoff/halt/ledger files); manual MT5 self-attach only
  (Navigator attach, `BoundServer` / `BoundLogin` / `AZ03Magic`
  exactly per binding, no other chart/symbol/account/EA/service);
  post-attach verification, all must pass (Experts/Journal startup
  success, no `INIT_FAILED`; Panel/health effective Observe, never
  Live, never an entry request; owner held; snapshot
  connected/complete with binding equal to the artifact binding;
  no position/order/amendment, no halt/unclear execution; explicit
  "running, not collecting" distinction — the Observe writer stays
  `waiting` until Step 6 import + `committed_native`, and absence
  of records must never be backfilled); attestation written only
  now (exact 7-field JSON, kept with migration evidence, never
  inside a bundle; already-running variant re-runs and re-confirms
  the step-3 checks, with no re-attach to satisfy the fence); then
  import, then user-only commit (no script commits; `finalize-observe`
  only mirrors). Stop conditions are complete (halt, unclear/
  unreconciled execution, any position/order/amendment, wrong
  account/server/symbol/magic, expired evidence including a
  >1-hour attestation, changed artifact/installed-file hash, any
  identity mismatch, `INIT_FAILED` or non-Observe Panel state, any
  attach beyond the one approved Observe attach, any AlgoTrading/
  Live change, any Telegram send, any evaluation/demo order, any
  demo/evaluation ownership mixing). No script in the repository
  attaches the EA, changes AlgoTrading, commits a migration, or
  sends anything. Cross-checked: `mt5/Experts/AZ03.mq5` inputs are
  exactly `BoundServer` / `BoundLogin` / `AZ03Magic`, symbol is
  hardcoded NAS100, and `INIT_FAILED` fires on a non-NAS100 chart,
  empty server, non-decimal login, or server/login mismatch.
- H1 stamp: `certificate.py:1066` outputs
  `"review_max_age_days": review_max_age_days` with a comment that
  `None` means the age rule was disabled for this certificate and
  must never be presented as a 90-day certificate. Default is
  unchanged (`certificate.py:553`, 90); the production verify
  script passes no `review_max_age_days`, so production
  certificates stamp 90. No strict-schema field was added: the
  stamp is a certificate-output audit field, and
  `check_activation_inputs` still reads only `status` /
  `live_activation_allowed`. Deliberate non-change, accepted: the
  activation reader was NOT made to refuse a stamped `None` (that
  stays within the "stamp or drop" choice and avoids breaking
  activation-reader tests using minimal dicts; a `None`
  certificate can only arise from a non-production caller, since
  the production script never passes `None`). A future reviewer
  may choose to make the reader refuse stamped `None`; that is a
  follow-up decision, not a Stage 4 blocker.
- H2 AST cross-check: `trust_record.py:141`
  `parse_review_key_ids_from_source()` parses only module-level
  `TRUSTED_REVIEW_KEYS` `Assign` nodes, accepting a plain dict
  literal or `MappingProxyType({...})`, returning sorted string
  keys, `None` when no assignment exists, and raising `ValueError`
  (fail closed) on multiple assignments, non-dict values, dict
  unpacking, or non-string/empty/duplicate keys. Only keys are
  read; reviewer identities and public keys are never used.
  `tree_review_key_ids()` (line 200) parses the verifier-root
  tree's `observe.py`; `build_trust_record()` (line 221) and
  `verify_trust_record()` (line 250) now refuse when a parseable
  tree pin disagrees with the imported pin or the record. Fixture
  compatibility is preserved: dummy-tree `observe.py` text with no
  assignment returns `None` and the imported-pin check still
  applies, and the real production tree parses to `[]`, agreeing
  with the empty imported pin. The remaining mitigation for an
  assignment-free tree (ceremony step 5 recomputing the fingerprint
  from landed source text) is unchanged and documented.

Carried non-blockers (Stage 4 reviewer §10, agreed): kind vs.
fenced state is not cross-checked in code (either kind passes
regardless of fenced state; the doc prescribes the correct kind,
and the substantive conditions are still enforced — a later stage
could enforce kind-vs-state only after defining resume state
precisely); the EA guide whole-sequence stop sentence still reads
literally as "any step that would require attaching a chart"
while the procedure authorises exactly one Observe attach (the
procedure's own stop list already carries the qualifier "beyond
this one approved Observe attach" — a doc touch-up, not an unsafe
step); a non-dict startup JSON file refuses with the generic
`_document` message rather than the full procedure message (still
exit 1, never a proceed path); H2 covers `Assign` forms only, so
an `AnnAssign` pin would fall back to the assignment-free path
(production uses plain `Assign`; hardening note, not a production
gap); `revoked_key_ids` bare-string tightening and the
lock-vs-imports process audit remain carried (production caller
passes a tuple; an unlisted new import is still hashed as a
verifier file).

### 2.5 Stage 5 (O1 TP-correction journal-failure regression) — AGREE, PASS stands, with the §3 correction

Verified in code:

- Receipt publication, `Execution.mqh:531-542`: the reconciliation
  commit happens first (`Commit` at 531; a failed reconciliation
  commit never reaches publication); line 536 is the single
  `m_reconciliation_sequence++` in the file, advancing exactly
  once for the validated, durably reconciled sample, **before**
  the TP-correction loop (lines 539–542, reached only when not in
  Observe mode). **The increment was NOT moved** — moving it to
  the end would break late-readiness recovery, and it was not
  moved. A no-change reconciliation legitimately produces a
  receipt with no journal append.
- Commit-before-send, `Execution.mqh:298` `SubmitAmend`: correction
  guard requires `AZManagementReady` and `sl == p.current_stop`
  (stop unchanged, TP only); the `tp_correction` intent
  (`status="unknown"`, `created_server` = observed broker epoch)
  is appended, then `if(!Commit(next,error)) return false;`
  (line 336) — the intent commit — and only then do fresh
  snapshot / check / boundary re-samples run (each able to cancel
  via a further durable commit), with `m_broker.Send` at line 359
  reached only after the commit succeeded. Executor `Commit`
  (lines 14–80) assigns shared state only after
  `m_journal.Commit` succeeds, so a failed commit leaves shared
  state without the intent.
- Journal semantics, `Journal.mqh:181-206` `CAZJournal::Commit`:
  one append is `Write(header) && Write(payload) && Flush() &&
  Write(commit) && Flush()` — exactly 3 writes; on any failure the
  journal is poisoned, the session closed, and `journal_write`
  returned; the cursor (`m_tail_start`, `m_size`, `m_generation`,
  `m_digest`, `m_sequence`) advances only after both flushes
  succeeded, so a failed append advances nothing durable; a
  poisoned journal refuses every later commit with
  `journal_unavailable` until a fresh journal object `Load`s the
  on-disk records. The modelled fault refuses a `Write` outright,
  so the disk still ends at the last complete record; a torn
  partial record is a different failure, rejected at `Load` by
  per-record digest/marker verification (`journal_corrupt`),
  covered by existing review cases — the new case does **not**
  prove torn-write recovery and must not be cited as doing so.
- Native case: counted myself — **17 `AZAssert(` calls** in
  `AZExecutionTPCorrectionJournalFailureCases()`
  (`ExecutionCases.mqh`), in the order listed in the Stage 5
  report (owner, journal, entry, entry-send-only, reported
  `journal_write`, receipt-advanced-once against a prior captured
  after `Enter` with no hardcoded receipt number,
  receipt-identifies-sample, no-correction-send, no-TP-intent-
  persisted, not-applied (durable 1112.60, live 1112.5),
  only-reconciliation-durable, retry-poisoned
  (`journal_unavailable`), retry-no-send-no-duplicate,
  amendment-cannot-send-through-poison, disk-is-reconciled-only
  (fresh `Load`), recovery-sends-correction-once (sends == 2,
  `TRADE_ACTION_SLTP`, TP 1112.60, SL 950),
  recovery-resolves-exactly-once (2 intents, second `tp_correction`
  `filled`, sends still 2, live and durable targets both 1112.60)).
  Seam: `CAZExecutionFile::Write` gains test-only `write_index` /
  `fail_write_index` (0 = disabled); when set, exactly that
  numbered `Write` fails without calling the base Write (a refused
  write, not a partial write); existing armed/change behaviour is
  unchanged and inert in the new case; the case sets
  `write_index=0; fail_write_index=4` immediately before the
  failing `Reconcile` (after `Enter`, so journal `Create` writes
  are not counted), and the recovered session uses a fresh default
  journal, so recovery writes cannot be failed by a stale seam
  value (the seam also self-resets on firing). Write counting:
  within the failing `Reconcile` there is exactly one commit before
  the TP loop (the reconciliation commit, 3 writes), so write 4 is
  the TP-correction intent commit header; assert 11 (journal ==
  prior+1) pins that one-commit assumption post-hoc, so a
  mis-targeted seam would fail rather than silently pass. Fixture:
  `AZRiskFixture` slippage setup, fresh binding magic `9700`
  (unused by the other execution fixtures: 9200+, 9300+, 9500+),
  `auto_fill=true`, `slippage=0.03`; plan TP 1112.5 / actual-fill TP
  1112.60 matches the existing mode-1 slippage case. Wiring:
  called from `AZExecutionCases()` after
  `AZExecutionReviewCases()`, so the suite count includes it.
  The early-return convention on recovery-load failure matches the
  existing review cases and is disclosed: on Windows a
  recovery-load failure would under-count rather than falsely
  pass, so the Windows checker must confirm the summary count
  (214), not just absence of failures.
- Python O1 tests: 3 new tests in
  `tests/test_az03_native_execution.py` (source-ordering pins
  reading the actual `.mqh` sources; abstract model labelled TEST
  FIXTURE running the full scenario; case-count pin against
  `suites.json`). All 3 pass in my run (§5). Pin gap noted by the
  Stage 5 reviewer and agreed: the controller pin asserts the gate
  string exists but does not pin that `settled` is *absent* from
  the gate, nor that `fresh_receipt` is set on failure. Accurate
  as far as it goes; a future hardening pass could pin
  `fresh_receipt == true` coexisting with a false `Reconcile`
  return, so the looseness in §3 is explicit rather than
  re-discovered.
- No production file was changed in Stage 5 (file list: only the
  test file's seam/case, `suites.json`, the Python test file, and
  the report). O1 status is unchanged: **INFORMATIONAL**. A receipt
  proves durable reconciliation, NOT that every post-receipt action
  succeeded.

Claims I could NOT reproduce (not disagreements, just limits):

- Stage 2 implementer's wider regression (37 failed / 85 passed /
  4 skipped / 43 errors) and Stage 4 implementer's touched-scope
  (127 passed / 1 skipped / 3 failed) were not re-run as those
  exact sets by their reviewers or by me. My union (§5) is a
  different, deduplicated set; every overlapping subset I did
  re-run matches exactly (see §5), but the two wider exact totals
  are neither confirmed nor disputed here.
- Stage 3's end-to-end passed-certificate + failed-trust CLI
  demonstration was verified by the Stage 3 reviewer by code path
  + unit test, not by an end-to-end passed bundle, because no full
  passed bundle is constructible on this Linux environment
  (certificate fixtures fail environmentally before the review
  gate). That CLI demonstration is still owed on the Windows lane
  (§8).
- Stage 5's Python RED mutation (model mutated to send-before-commit
  and swallow the failure, then reverted) was not re-run by me;
  the native RED could not be run on Linux and is not claimed by
  anyone.

## 3. CRITICAL CORRECTION — carry this forward verbatim in substance

**The Stage 5 implementer's claim that a poisoned-journal retry
keeps `manual_receipt` false is WRONG. Do not repeat it on the next
machine. I verified the correct trace myself in code:**

1. `Controller.mqh:193-208` `Reconcile()`: `fresh_receipt` is set
   whenever `ReconciliationSequence() > prior` **and**
   `LastReconciled` succeeds — even when `Reconcile` itself
   returned false. The `settled` return value is **not** consulted
   for `fresh_receipt` / `manual_receipt` at all.
2. Between bot and manual phases, `Controller.mqh:330-334`
   (`Drive`): a second `Reconcile` runs; with a poisoned journal,
   `ReconcileOne` builds the candidate from already-reconciled
   shared state, finds it equal (no new observation), so **no
   journal commit is attempted at the reconciliation stage**; the
   receipt still advances (`Execution.mqh:536`) **before** the TP
   loop; the TP loop calls `SubmitAmend`, whose `Commit` fails
   with `journal_unavailable` (poison guard), so `ReconcileOne`
   returns false — but `manual_receipt` is still set to `true`
   by step 1, because the sequence advanced and `LastReconciled`
   succeeds.
3. `manual_ready = RefreshReadiness(fresh) && manual_receipt`
   (`Controller.mqh:332`). `RefreshReadiness`
   (`Controller.mqh:139-192`) contains **no journal-poison check**;
   it rebuilds readiness from `LastReconciled` digest == account
   digest, which holds here. So `manual_ready` **can be true**
   and **the manual phase CAN be entered** after a poisoned TP
   failure. (The manual phase is inside the bot-gate block, so it
   additionally requires the bot gate to have passed in the first
   place — but that does not rescue the implementer's claim, which
   was about `manual_receipt` itself.)

**Why no manual send escapes anyway (verified, not assumed):**

- Manual records are separate positions (different magic from the
  bot binding); the bot divergent position is not a manual record,
  so the manual phase never sends for it.
- `ManualBE.mqh:133-160` `ProcessOne`: before any `AmendManual`,
  it performs `AZManagementCommit` — which fails with
  `journal_unavailable` on a poisoned journal — and returns false
  before reaching the send. If the BE signal is absent it returns
  true with no send at all.
- `Executor::Amend` / `AmendManual` themselves run an internal
  `ReconcileOne` first, which fails on the poisoned journal before
  any send.

**The correct mechanism, to be used in every future report:**

- Protection comes from **commit-before-amend + journal poison +
  the management exact-target guard**, never from
  "`manual_receipt` is false", and never from the bot gate.
- The bot gate (`Controller.mqh:322`) is
  `phase_receipt && ready && EffectiveLive() && m_feed_ready &&
  pending_m5 empty && last feed close > startup_server` —
  **`settled` (the `Reconcile` return value) is NOT part of it.**
  After a failed TP-correction commit, the bot phase *can* be
  entered on `fresh_receipt == true` + `ready == true`. Safety is
  provided downstream: `Management.mqh:168` `ProcessOne` requires
  `live.target == p.target` (with exact stop, entry, lots, ticket,
  identifier); after the failure the durable target is 1112.60
  while the live target is still 1112.5, so it fails with
  `be_position_changed` and no BE/amendment send occurs
  (`Management.mqh:180`: `Amend` is reached only after the exact
  guard passes; other, non-divergent positions sending is intended
  behaviour, not a leak). A new entry cannot slip past either:
  `EnterOne` (`Execution.mqh:149`) runs `ReconcileOne` first,
  which hits the same TP loop and fails, and with a poisoned
  journal the entry commit itself fails with `journal_unavailable`.
- **Semantics to use henceforth:** `fresh_receipt` /
  `manual_receipt` mean **"a reconciled sample was observed and
  receipted", NOT "reconciliation succeeded".** Any future consumer
  that treats a receipt as a success signal would be unsafe. In the
  current code every send path re-checks either the exact target
  (`Management.mqh:168`), a journal commit (`ManualBE.mqh`
  `ProcessOne`, `SubmitAmend`), or both, so no send can escape
  through the receipt alone. This is a genuine semantic looseness
  to document, not a code blocker for Stage 5 — but it is a
  documentation blocker for this final review, and this section
  is the correction.

Likewise verified: **"`fresh_receipt` means sample receipted, not
reconciliation succeeded"** is the correct reading of
`Controller.mqh:193-208` (sequence advanced + `LastReconciled`
succeeds ⇒ `fresh_receipt = true`, regardless of the `Reconcile`
return value), and of `Execution.mqh:536` (the receipt is volatile;
the observation it names is durable because the reconciliation
commit is on disk).

## 4. Guards / parameters audit (by grep and reading)

| Guard / parameter | Location | Evidence |
| --- | --- | --- |
| EffectiveLive Tester-only | `mt5/Include/AZ03/Controller.mqh:127-138` | `return MQLInfoInteger(MQL_TESTER) && StringFind(m_root,"AZ03-Test/")==0 && m_activation.verified && …` plus binding, build/reference, owner generation, expiry, `requested_mode=="Live"`, confirmed, runtime-ready, connected, not poisoned. Comment at :130-131: "There is no production release producer in Task13. This branch is only dependency injection under the runner's protected custom-symbol Tester." |
| `InstallActivationEvidence` production refusal | `mt5/Include/AZ03/Controller.mqh:388-391` | `if(!MQLInfoInteger(MQL_TESTER) \|\| StringFind(m_root,"AZ03-Test/")!=0) return AZFail(error,"release_producer_unavailable","Task14/15 local release validation is not implemented; effective Observe retained");` |
| `live_activation_allowed` exactly `status == "passed"` | `src/az03_native/certificate.py:1073` | Exactly `"live_activation_allowed": status == "passed",` with the comment that it is still not an activation and the native Controller Tester-only guard still refuses production Live on its own. |
| Production trust pin EMPTY | `src/az03_native/observe.py:154` | `TRUSTED_REVIEW_KEYS = MappingProxyType({})`, with comments forbidding any fixture/test key. No other production pin assignment exists in `src/az03_native/*.py`. |
| No Telegram/installer gate in `certificate.py` | `src/az03_native/certificate.py:12-13,819` | Grep for `telegram`/`installer` returns only docstring/comment correction lines: Telegram send and installer runs are OUT-OF-BAND release-record checks, not gates in `certify()`; `certify()` exit 0 must never be presented as proving either. No Telegram code path exists in the verifier. |
| No schema field added | `contracts/az03-native-v1.schema.json` | Grep for `broker_sessions` / `broker_trading_days` / `trust_record` / `review_max_age_days` / `observe_startup` returns nothing. The startup attestation is a local operator file, not a bundle/manifest field; the H1 stamp is a certificate-output audit field, not a strict-schema field; the trust record and dependency lock are separate out-of-band records. No ROUND6 changed-file list includes the schema file. |
| TP 2.25R (unchanged) | `mt5/Include/AZ03/Risk.mqh:50`, `mt5/Include/AZ03/Strategy.mqh:16`, `mt5/Include/AZ03/Execution.mqh:238`, `mt5/Include/AZ03/Opening.mqh:125`, `mt5/Include/AZ03/OrderBlock.mqh:151`, `mt5/Include/AZ03/Ifvg.mqh:81`, `mt5/Include/AZ03/M5Protection.mqh:128` | All `2.25 *` distance-to-target formulations; no ROUND6 stage touches any of these files for strategy. |
| Structural SL max(tick, 0.25 original ATR) (unchanged) | `mt5/Include/AZ03/Strategy.mqh:13`, `mt5/Include/AZ03/Opening.mqh:124`, `mt5/Include/AZ03/M5Protection.mqh:127` | All `MathMax(spec.tick_size, .25 * atr)` / `MathMax(spec.tick_size, .25 * p.atr)` structural-stop forms; no ROUND6 stage touches them. |
| Price risk near / not over planned 100 USD at entry quote, fees/swap/slippage separate (unchanged) | `mt5/Include/AZ03/Risk.mqh:38,43,80` | Sizing caps lots at `100.0 / per_lot`; recheck refuses `-profit > 100.00000001`; admission refuses `planned_price_loss > 100.00000001`. Costs are carried separately: `Risk.mqh:49` `cost_reserve = lots * AZFutureCosts(e)` and `Risk.mqh:81,85` cost-reserve checks, distinct from `planned_price_loss`. |
| Regional locks (unchanged) | `mt5/Include/AZ03/Regions.mqh`, `mt5/Include/AZ03/S04Regions.mqh:93` (`buffer_atr=0.25`, original regional id) | No ROUND6 stage touches a strategy, execution, or management file for regional logic; the only ROUND6 native production edits are the driver, writer diagnostics/discard, and Controller wiring/comments. |
| Liquidity BE rules (unchanged) | `mt5/Include/AZ03/Management.mqh:173` (`AZBECostPoints` + `AZBEWalk` with the position's `be_policy`), `mt5/Include/AZ03/ManualBE.mqh:133-160` | No ROUND6 stage changes BE policy, cost conversion, or walk logic. |
| Manual SLTP-only rules (unchanged) | `mt5/Include/AZ03/ManualBE.mqh:159` (`AmendManual` only, after `AZManagementCommit`), `mt5/Include/AZ03/Controller.mqh:475-477` (manual adopt/release only) | No ROUND6 stage adds a manual entry, close, or volume path. Manual phase protection is commit-before-amend + poison (§3), not receipt falsity. |

No ROUND6 changed-file list includes any strategy, execution
(except the Stage 5 test file), management, risk, region, or
opening file as production code. The Stage 5 seam lives entirely in
the test file's `CAZExecutionFile` class.

## 5. Tests — my own deduplicated union

Environment: existing `/tmp/az03-venv` (pytest 9.2.0, ruff,
`cryptography 50.0.2` — the pinned version); `/tmp/pytest-of-root`
cleaned before each run because `/tmp` is a 512 MiB tmpfs; command
from the tree root with `PYTHONPATH=src:tests:scripts`. Each file
appears exactly once in the union. No whole unrelated tree was run.

Union files (15): `broker_driver`, `broker_sessions`,
`trust_record`, `observe_startup`, `stage4_hardening`,
`stage3_identity`, `stage4_signed_review`, `observe`,
`observe_writer`, `certificate`, `execution`, `migration`,
`migration_strict`, `migration_native`, `migration_receipt`
(all under `tests/test_az03_native_*.py`).

### 5.1 Union result (mine, single run)

**207 passed, 74 failed, 2 skipped, 51 errors — 334 collected.**

Per-file breakdown (sums reconcile exactly to the union):

| File | Passed | Failed | Skipped | Errors |
| --- | --- | --- | --- | --- |
| `broker_driver` | 41 | 0 | 0 | 0 |
| `broker_sessions` | 20 | 1 | 0 | 0 |
| `trust_record` | 22 | 0 | 0 | 0 |
| `observe_startup` | 25 | 0 | 0 | 0 |
| `stage4_hardening` | 16 | 0 | 0 | 0 |
| `stage3_identity` | 3 | 2 | 0 | 0 |
| `stage4_signed_review` | 12 | 4 | 0 | 0 |
| `observe` | 29 | 19 | 0 | 0 |
| `observe_writer` | 2 | 0 | 1 | 0 |
| `certificate` | 18 | 0 | 0 | 43 |
| `execution` | 9 | 1 | 1 | 0 |
| `migration` | 1 | 2 | 0 | 0 |
| `migration_strict` | 7 | 37 | 0 | 0 |
| `migration_native` | 2 | 8 | 0 | 0 |
| `migration_receipt` | 0 | 0 | 0 | 8 |
| **Total** | **207** | **74** | **2** | **51** |

ROUND6-new files all pass in full: driver 41 (Stage 2's 34 + Stage
3's 7), trust_record 22, observe_startup 25, stage4_hardening 16.
O1 subset: `pytest tests/test_az03_native_execution.py -k o1` →
**3 passed, 8 deselected, 0 failed** (reproduces Stage 5 exactly).
Overlapping subsets reproduced exactly: Stage 4 new files 25 + 16
= 41; Stage 4 migration scopes 45 failed / 9 passed / 8 errors
(strict 37/7 + native 8/2 + receipt 0/8 errors); Stage 5 execution
file 1 failed / 9 passed / 1 skipped; Stage 3 trust + driver
22 + 41 = 63 passed; Stage 2 reviewer scope at Stage 2 counts
(driver 34 + broker_sessions 20 + observe_writer 2 = 56 passed,
1 skipped, 1 failed) now reads 63 passed with the Stage 3 driver
additions, same 1 skipped / 1 failed.

### 5.2 Failure triage — all pre-existing environmental, none names ROUND6 code

No FAILED or ERROR line in the union names a ROUND6-new file
(`trust_record`, `broker_driver`, `observe_startup`,
`stage4_hardening`): zero. Every failure/error traces, by sampled
traceback, to one of four pre-existing environmental gaps already
recorded in Stage 1, in fixture setup — before any ROUND6 code is
reached:

- **Missing `.tmp/` frozen reference** (`.tmp/az03-native-reference-final/manifest.json`
  absent locally; provisioned per machine, never committed):
  broker_sessions 1 failure (assertion "checkout files missing:
  contracts schema and frozen reference are required…",
  `broker_sessions.py:602`); stage3_identity 2 failures and
  stage4_signed_review 4 failures (same assertion at
  `stage3_identity.py:167` / `stage4_signed_review.py:236`);
  migration 1 failure (`test_cli_prepare_requires_real_reference…`,
  "refused: missing or oversized migration input" at
  `migration.py:99,362`); migration_strict 37 failures,
  migration_native 8 failures, migration_receipt 8 errors (all
  `book`/`build` fixture failing on the same missing reference
  before any `apply_observe` call; receipt errors are fixture-setup
  errors in `build()`). The strict 37/7 baseline matches Stage 4's
  pre-stage baseline exactly, so Stage 4's `startup()` updates
  introduced no new failure here. No failure in these scopes names
  the startup fence (grep over the migration-scope output finds
  zero occurrences of "observe startup refused").
- **Missing `scripts/StateLockHelper.ps1` locally** (Stage 1
  Finding F1; exists remotely at `d226a27`, deliberately not
  invented here): observe 19 failures (all 19 tracebacks end in
  `FileNotFoundError: …/scripts/StateLockHelper.ps1`, in the
  release-fixture setup) and certificate 43 errors (all fixture-
  setup errors on the same missing file, before any Stage 3/4
  certificate code is reached).
- **Missing PowerShell on Linux**: execution 1 failure
  (`test_execution_tester_requires_explicit_capability_before_launch`,
  `FileNotFoundError: 'powershell'`).
- **Missing `numpy` in `/tmp/az03-venv`**: migration 1 failure
  (`test_finalize_cannot_create_or_authorize_commit_receipt`: the
  subprocess fails with `ModuleNotFoundError: No module named
  'numpy'` from the `az03_mt5` import chain
  (`src/indicators/research_search.py:16`), so the expected
  "journal-bound receipt" output is empty). This predates Stage 4
  and is unrelated to the startup fence — notably, the fence tests
  were designed so startup refusals fire before that import chain,
  and they pass in this same venv.

No test was edited, skipped, or faked to pass around any of these
gaps. On a Windows lane with the reference provisioned, the full
checkout present (including `StateLockHelper.ps1`), and a venv
including `numpy`, these scopes must be re-run and must pass before
any release claim (§8); resolving them by provisioning, never by
editing tests to skip them.

### 5.3 Ruff (scoped to ROUND6-changed Python files)

- `ruff check` on all 15 ROUND6-changed Python files
  (`broker_driver`, `trust_record`, `observe`, `certificate`,
  `migration`, `verify_az03_native_release`,
  `migrate_az03_native`, `broker_driver` test, `trust_record`
  test, `observe_startup` test, `stage4_hardening` test,
  `migration_strict`/`migration_native`/`migration_receipt`
  tests, `execution` test) → **All checks passed!**
- `ruff format --check` on the same 15 files → **10 files already
  formatted, 5 files would be reformatted** (non-blocker style
  drift, not fixed here because this review edits no source file):
  `scripts/migrate_az03_native.py`,
  `src/az03_native/migration.py`, `src/az03_native/trust_record.py`,
  `tests/test_az03_native_migration_receipt.py`,
  `tests/test_az03_native_migration_strict.py`. This is consistent
  with Stage 4's stated choice not to apply whole-file formatting
  to pre-existing files; the drift includes Stage 4's own lengthened
  lines. A future formatting pass may normalise these files, but
  formatting drift is not a correctness blocker and must not be
  used to claim a test or gate failure.

### 5.4 MQL sanity only (NOT a compile check)

After stripping `//` comments and double-quoted strings, braces and
parentheses balance exactly in every ROUND6-touched native file,
reproducing the stage reviewers' figures:
`BrokerSessionsDriver.mqh` 57/57, 232/232;
`BrokerSessions.mqh` 42/42, 352/352; `Controller.mqh` 105/105,
646/646; `BrokerSessionsDriverCases.mqh` 10/10, 261/261;
`AZ03Harness.mq5` 11/11, 155/155; `ExecutionCases.mqh` 97/97,
927/927. **This is not a compile check: 0 errors / 0 warnings is
NOT established on Linux.**

### 5.5 What I did and did not run

Ran: the 15-file deduplicated union above, the O1 subset, per-file
breakdowns, sampled failure tracebacks, scoped Ruff check/format,
hash recomputation, and grep/reading verification for every gate in
§2–§4. Did NOT run: the whole unrelated tree; any native suite
(no compiler/terminal); any Windows PowerShell runner; any live
broker, MT5, monitor, installer, or Telegram step. The ROUND5 full
Python result (2493 passed / 22 skipped) was not re-run and is not
re-claimed for the ROUND6 source.

## 6. Private-content scan

Grep over all ROUND6-changed files (native, Python, contracts,
scripts, EA guide, and ROUND6 test files) for private binding,
credential, account journal, terminal, and `.superpowers` content,
and for any fixture/test key pinned into production:

- **No private binding, credential, account journal, or terminal
  content was found.** No server/login/magic values, passwords,
  secrets, keys, or journal contents appear in any ROUND6-changed
  file. The only `.superpowers` hit is a pre-existing document
  path reference in `docs/az03-mql5-ea.md:169`
  (`.superpowers/sdd/2026-10-24-az03-mql5-ea/task-13-report.md`)
  cited as where Task 13 evidence is recorded — a path citation,
  not copied private content.
- **No fixture/test key is pinned into production.** The string
  `fixture-key-1` appears only in comments warning against pinning
  it (`src/az03_native/observe.py:153`,
  `src/az03_native/trust_record.py:18`,
  `docs/az03-mql5-ea.md:776,913`,
  `tests/test_az03_native_trust_record.py:6-8`) and in test
  docstrings/fixtures — never as a pin value. The only production
  pin assignment is the empty one (§4). Test files monkeypatch
  `TRUSTED_REVIEW_KEYS` to `{}` (empty) in test scope only; no test
  fixture key is shipped as production trust, and no test file
  writes into `src/az03_native/observe.py`.
- The Stage 3 trust-record module reads no environment variable,
  bundle field, or caller flag as trust (§2.3); the Stage 4 fence
  attestation is an operator file kept with migration evidence,
  never inside a bundle.

## 7. Verdict detail

- **Code-review verdict: PASS.** No gate bypass, backfill/repair
  path, loosened check, truncated session, wrong clock, ownership
  mixing, trust bypass, bundle-supplied trust, silent max-age
  disable in a production path, strict-schema field addition, guard
  loosening, or fixture-key pinning was found in ROUND6 code.
- **Open code-review blockers: none** (no file:line to list).
- **Non-blockers carried (must not be dropped silently):** Ruff
  format drift in 5 files (§5.3); Stage 2 F5/F6; Stage 3 contract
  precisions (pairwise trust, unauthenticated certificate dict,
  `revoked_key_ids` bare-string tightening, lock-vs-imports audit);
  Stage 4 nits (kind-vs-fenced-state, whole-sequence stop wording,
  non-dict startup message, `AnnAssign` parser coverage, activation
  reader not refusing stamped `None`); Stage 5 pin gap (controller
  pin does not pin `settled` absence or `fresh_receipt`-on-failure).
- **Task 15: NOT complete in full.** Code-review-complete only:
  broker_trading_days producer (ROUND4) + Python adapter + certificate
  gate (unchanged lane) + production driver (Stage 2) + startup fence
  (Stage 4) are implemented and fixture-tested, but no real
  broker_trading_days evidence exists yet (see §8). Do not mark
  Task 15 complete from any fixture PASS.
- **Release certification: still pending. Live: stays disabled.**
  EffectiveLive stays Tester-only; production
  `InstallActivationEvidence` still refuses with
  `release_producer_unavailable`; the production trust pin stays
  EMPTY until the user ceremony (§8) completes.

## 8. Complete outstanding list — Windows / MT5 / Observe / user evidence before any release conclusion

Nothing in this list is waived by the Stage 6 PASS. Items are in
execution order where order matters; the coordinator's ROUND6 handoff
(not this report) owns sequencing and push decisions.

### A. Windows native lane (full checkout, provisioned frozen reference, `StateLockHelper.ps1` present)

1. Compile the new closure in MetaEditor: **0 errors / 0 warnings**
   for the broker_sessions, controller, and execution suites and for
   the EA/service companions. The ROUND5 0/0 result does not cover
   the 7 files in §1.2.
2. `scripts/test_az03_mql5.ps1 -Suite broker_sessions` → **92 cases,
   0 failed** (34 writer + 57 driver + 1 harness version assert),
   with `broker_sessions_writer.passed == true` and
   `broker_sessions_driver.passed == true`, and the retained
   `broker-sessions-fixture/` and `broker-sessions-driver-fixture/`
   artifacts byte-valid under `validate_broker_sessions_artifacts`
   (driver fixture: manifest, commit marker, records for the Monday
   finalize), including the 2 Stage 3 cases (future-tick refusal,
   cross-day backward Pump refusal).
3. `scripts/test_az03_mql5.ps1 -Suite controller` → must still pass
   (driver `Configure` in `Init` and driver `Pump`/status in `Timer`
   must not change any existing controller assertion; the
   `broker_sessions` health component must appear as waiting, not
   poison, when service/migration gates are absent; Shutdown/Timer
   Stage 3 changes are comment-only).
4. `scripts/test_az03_mql5.ps1 -Suite execution` → **214 cases,
   0 failed**, with all 17 Stage 5 O1 asserts passing; confirm the
   summary count, not just absence of failures (early-return on
   recovery-load failure would under-count). Watch asserts 16–17
   (recovery): they depend on the recovered session's `SubmitAmend`
   boundary re-samples passing against the fake broker, as the
   existing mode-1 correction does.
5. **All other 16 suites re-run on the new closure** (the harness,
   Controller, and registry changed, so no suite may be carried
   from ROUND5): total across 19 suites must be **3038 cases**
   (broker_sessions 92, execution 214, others at ROUND5 values),
   with `smoke-red` still the single deliberate failure (1 expected
   failure, nonzero runner exit) and every other suite 0 failed,
   compile 0/0, protected metadata equal, and source closure
   identical across suites under the current validator.
6. Fresh replay on the new closure: 129,092 closes, 0 unexplained
   mismatches, incremental and checkpoint 200/64546/120000 restore
   outcomes recorded as separate fields this time (the ROUND5
   portable artifacts lacked checkpoint fields — §2.1), with the
   same empty-queue / historical-replay limitation stated: replay
   is not live latency proof and not market-data truth.

### B. Full Python lane (final frozen source)

7. Re-run the **full** Python suite on the final frozen source
   (including all §5 files plus runner, stage3_identity,
   stage4_signed_review, and every other file the ROUND5 run
   covered) and record exact pass/fail/skip/error counts. The
   ROUND5 result (2493 passed / 22 skipped / 0 failed) does not
   cover the ROUND6 Python changes (§1.2). Resolve the §5
   environmental failures by provisioning (frozen reference,
   full checkout, `numpy` venv) — never by editing tests to skip
   them — and resolve any 90-day review-age failure with a fresh
   signed review, never by disabling the rule or back-dating a
   review. Confirm production certificates stamp
   `review_max_age_days: 90`.
8. Re-run the migration scopes with the provisioned reference
   (`migration_strict`, `migration_native`, `migration_receipt`,
   `migration`): the crash-after-fence resume test and the
   every-owner-interruption test must pass with a **fresh
   attestation on every resumed `apply_observe` call**.

### C. Observe startup fence demonstration (operator + Windows lane)

9. On a fresh install, run `apply-observe` WITHOUT
   `--observe-startup` and confirm it refuses **before fencing**
   (legacy `config.json` unchanged, no `migration-handoff.json`)
   with the startup-procedure message; then complete the EA guide
   self-attach procedure (manual MT5 attach, step-3 checks), write
   the attestation, and re-run with `--observe-startup` and confirm
   it stages; then confirm Step 6 import + user-only
   `committed_native` still work unchanged, and that a stale
   (>1 hour) attestation refuses on re-run.

### D. Real Observe-first driver run (operator + Windows lane, real broker)

10. Start the EA in Observe mode with a committed migration (after
    §C), let Observe create its archive, then confirm the driver
    begins days, finalizes the previous day on rollover, and
    produces a `broker_sessions/` bundle whose manifest migration
    identity equals the Observe manifest's. Coverage required:
    **at least 2 full server trading days + 1 rollover + 1 accepted
    setup, with real broker sessions and ticks** (not the Tester
    custom symbol). Fixture, calendar heartbeat, and odd-day data
    do not count.
11. Overnight-session check on the real broker: confirm a day with a
    session spanning server midnight finalizes only after that
    session ends, and confirm the next day's first-tick timing
    against the adapter's 1800 s edge. If the driver does not
    backfill early next-day ticks missed while the previous day was
    still unfinalized (Stage 2 F6), that next day may legitimately
    fail the adapter — report the failure, do not work around it
    and do not loosen any edge.
12. Gap/restart check on the real lane: stop the EA mid-day without
    a clean stop, restart it, and confirm the unclosed day has no
    `broker_sessions` record, the Observe chain carries the
    `restart_unclosed` gap, and the restarted driver resumes from
    the current day only. Confirm the Stage 2 F5 manifest-only
    Recover freeze behaviour if it ever occurs (fail-closed;
    operator procedure only, never silent deletion or rewrite).
13. Timer-cadence tick check: confirm Timer-cadence (1 s) first/last
    ticks satisfy the adapter's tick-span edges for real sessions.
    If they do not, wire `NoteTick` from OnTick as a **separate
    reviewed change including the Stage 3 F2 server-epoch bound**
    — do not loosen any edge to make Timer cadence pass. No OnTick
    wiring exists in this stage.

### E. Activation trust run + user ceremony (user / reviewer only)

14. Windows activation trust run (operator + Windows lane): build a
    trust record over the final frozen verifier tree
    (`build_trust_record`), verify it independently by a second
    channel, install exactly `cryptography==50.0.2`, then run
    `scripts/verify_az03_native_release.py --trust-record <record>
    --approved-verifier-source-sha256 <hash>` (approved hash always
    obtained independently, never from a bundle) against a passed
    certificate and confirm exit 0 with `activation_trust: passed`;
    confirm a stale verifier copy (one file changed, or an older
    `observe.py` with a removed pin) against the same record exits
    1; confirm a certificate-only run reports
    `activation_trust: not_checked` and is not presented as trust
    evidence; and complete the still-owed end-to-end
    passed-certificate + failed-trust CLI demonstration (§2.3).
    Confirm the H2 tree cross-check on that lane with a real pinned
    tree, not only fixture trees.
15. User ceremony (`docs/az03-mql5-ea.md` steps 1–7) by the
    user/reviewer before any pin exists in production; until then
    the pin stays EMPTY and no activation certificate can pass
    `final_review`. No ceremony step may be performed by an agent
    on the user's behalf beyond preparing documents. After pinning,
    fresh certification only (review signed by the newly pinned
    key, dated within 90 days, checked with the current approved
    trust record); earlier certificates do not become valid
    retroactively. Revocation, when needed: immediate
    caller-supplied refusal, then pin removal + new approved record
    + re-certification, with a demonstrated stale-copy refusal
    before relying on revocation.
16. A committed, current trust record file must be built **only at
    freeze time** (ceremony step 5). Shipping one now would risk it
    being mistaken for current approval after later edits. No
    central approved-hash registry and no distributed revocation
    list exist; building either is a new reviewed design decision,
    not a Stage 6 change.

### F. User MT5 steps (user only, no script)

17. User, in MT5 only, imports the reviewed Observe package in
    Observe mode and explicitly confirms `committed_native`
    (Task 14 committed_native). If there is any position, unknown,
    or halt state, keep it pending; do not delete halt/ledger
    records and do not close orders to force a migration pass. No
    script auto-commits, and `finalize-observe` only mirrors the
    user's commit afterwards.
18. Real same-broker Observe coverage (§D, item 10) is the user's
    broker/terminal evidence; the agent lane cannot manufacture it
    from fixtures.

### G. Remaining acceptance (separate, still owed)

19. Actual account monitor run, installer preview/apply against the
    correct binding, and actual clock/calendar endpoint checks as
    separate acceptance; temp targets, browser fixtures, and Tester
    runs are not production acceptance.
20. Real Telegram send only with separate, explicit permission.
    `certify()` exit 0 is never Telegram or installer evidence (§4).
21. Native activation reader that reads the trust record: still
    DESIGN-ONLY. No approved native replacement change exists for
    `InstallActivationEvidence` / `EffectiveLive`, and no
    Windows/MT5 verification of such a change exists. Until that
    separately reviewed native change exists and is verified, the
    native guard still refuses production Live on its own, by
    design — and no guard may be weakened to work around it.
22. After items 1–21, a separate reviewer re-reviews the Windows
    evidence before any handoff claims Task 15 progress beyond
    "driver + trust-record + fence + O1 regression code and fixture
    tests complete, Windows evidence and user ceremony pending",
    and before any release conclusion. Only then may release
    certification be considered, and Live only by a separate,
    explicit user decision after that certification.

### H. Carried hardening follow-ups (not release gates, do not drop silently)

23. Decide whether the activation reader should refuse a certificate
    stamped `review_max_age_days: None` (Stage 4 stamped but did
    not refuse); tighten `revoked_key_ids` to reject a bare string;
    add a lock-vs-imports audit step for future verifier imports;
    extend the H2 parser to `AnnAssign` pins; enforce kind-vs-fenced-
    state only after defining resume state; add the "beyond this
    one approved Observe attach" qualifier to the EA guide
    whole-sequence stop sentence; route non-dict startup JSON files
    through the procedure message; pin in a future test that
    `fresh_receipt` can be true while `Reconcile` returns false;
    correct the EA guide Step 8 broker-driver wording, which
    predates the Stage 2 production driver.
24. O1 remains INFORMATIONAL. The §3 correction (manual phase CAN be
    entered; protection is commit-before-amend + poison + exact-target
    guard; `fresh_receipt` means sample receipted, not reconciliation
    succeeded) must be carried into the ROUND6 handoff and every
    future report that describes O1. The Stage 5 implementer's
    "`manual_receipt` is false" wording must not be reused.

## 9. Limitations of this review

- No `.git` directory in this snapshot: no diff against `d226a27`
  was possible. "Unchanged" and "only additive" claims rest on
  inspection, grep, hash recomputation, and the stage reviewers'
  own inspections, not on a byte diff. A real-checkout diff before
  any push is a courtesy check for the coordinator.
- No native compilation or execution was possible on Linux; all
  native counts (92, 214, 3038) are registry + source-count
  arithmetic, not runtime results. The Windows lane (§8A) is the
  only place those counts become evidence.
- Remote verification of the 5 missing files was not re-run here;
  it rests on Stage 1. The 4 oversize vector files still need a
  full-checkout Windows verification as part of §8A (their hashes
  are unchanged from ROUND5, but they are absent from this snapshot).
- This review did not re-run the two wider exact regression totals
  named in §2.5, the Stage 5 model RED mutation, or the Stage 3
  end-to-end passed-certificate CLI demonstration; each is listed
  as not reproduced, not as disputed, and the last is carried as a
  Windows owed item.

---

*End of Stage 6 report. Verdict: PASS at code-review level only.
Release certification still pending. Task 15 not complete in full.
Live stays disabled.*
