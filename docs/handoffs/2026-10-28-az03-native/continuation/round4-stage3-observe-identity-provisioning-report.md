# ROUND4 Stage 3 — native Observe integration + common-identity certificate review + operator provisioning

Date: 2026-10-29. Base: `bd34aee8c06365e4c935d9dfe1a02cb148f9efbc` on
branch `feature/az03-native-mql5`, working tree `~/workspace/az03/bd34aee/`.
Work is local only: no push, PR, merge, Live enablement, AlgoTrading,
production EA install/attach, MT5 migration commit, cutover, Telegram
send, evaluation order, or deletion of halt/ledger records. No
`.superpowers/` content, private binding, credential, account journal,
or terminal file was copied into the tree, tests, or docs; all example
bindings in the new documentation are placeholders clearly marked as
examples. All test evidence in this stage is explicitly labelled TEST
FIXTURE, never real Observe.

## Status (plain statements)

- Observe integration: **reviewed in code, two Python-side fixes made,
  no native test marked PASS from Linux**. The native writer matches
  the Python producer contract on every checked point except the
  items listed as gaps below; one genuine cross-language mismatch
  (duplicate accepted-setup identity) was fixed on the Python side.
  No native suite was run (no PowerShell/MT5/MetaEditor on this VM).
- Common identity: **reviewed, one reporting gap fixed**. A mismatch
  in any leg already failed the overall certificate; the broker leg
  could still report "passed" on its own gate while the common
  identity refusal failed the certificate through the other legs.
  That gate now fails too when a release target is available. The
  broker leg is still not anchored to the release target when no
  valid release manifest exists at all — that case keeps the Stage 2
  independent-adapter semantics and the overall certificate still
  fails/pends on the missing release evidence.
- Operator provisioning: **documentation completed** in
  `docs/az03-mql5-ea.md` ("Operator provisioning (Observe-only)"),
  Observe-only, with exact Windows commands, the verification check
  after each step, and stop conditions. No PowerShell installer logic
  was edited (documented, not changed blindly on Linux).
- Release certification is **still pending**. Live stays **disabled**.
- Guards untouched: the Controller Tester-only `EffectiveLive` guard
  (`mt5/Include/AZ03/Controller.mqh:126`, requires `MQL_TESTER`,
  `AZ03-Test/` root, verified activation, and the other conditions),
  the production `release_producer_unavailable` refusal
  (`Controller.mqh:389`, in `InstallActivationEvidence`), and
  `live_activation_allowed` exactly `status == "passed"`
  (`src/az03_native/certificate.py:971`) were not loosened, removed,
  or edited in this stage.

## 1. Native Observe writer vs Python producer contract

Compared line by line: `mt5/Include/AZ03/Observe.mqh` (native) against
`src/az03_native/observe.py` (Python contract/verifier). "Match" means
the native bytes satisfy the Python verifier as written; the Windows
lane must still prove it by running the writer (see §5).

| Contract point | Verdict | Evidence (native / Python) |
|---|---|---|
| Canonical JSON: sorted keys, `,`/`:` separators, ASCII escaping incl. short control escapes, UTF-16 escapes and surrogate pairs | MATCH | `Observe.mqh:7` `AZObserveString`; `Manifest()` at `:78`, `Record()` at `:84`, binding at `:74`, migration at `:77` — field order is alphabetical on every object, verified by the round 3 literal-byte cross-language check / `observe.py:154` `_canonical` |
| Manifest/marker SHA chain: `manifest.json` + `manifest.commit.json` = `{"schema":1,"sha256":sha256(manifest)}`, published before the first record | MATCH | `Observe.mqh:232` `Open()` writes manifest, then marker, then appends `start`; marker builder `:75` / `observe.py:314` `_verify_chain` marker check |
| Record SHA chain: `sha256` over canonical record without `sha256`, `prev_sha256` chained, `"0"*64` genesis, contiguous sequence from 1 | MATCH | `Observe.mqh:174` `Append()` digests the body then appends the record carrying the digest; `m_sequence`/`m_previous` advance only on durable append / `observe.py:314` chain loop |
| Generation restart: unclosed restart appends `gap` (`restart_unclosed`, anchored to last epoch) then `start` with `restarted:true`; clean restart appends only restarted `start` | MATCH | `Observe.mqh:232` `Open()`: gap appended unless last kind is `stop` or `gap`, then restarted `start` / `observe.py:1141` `resume()` (same rule) |
| Trailing-gap recovery: a chain ending in a `gap` reopens only via a resumed `start`; coverage treats the whole outage through the first following coverage record as unavailable | MATCH (native side via `Open`) | `Observe.mqh:232` `Open()` appends the restarted `start` directly after a trailing gap; `observe.py:1001` `_requires_resume` + `_complete_days` gap extension to the first following coverage record. Note: the native instance has no separate `Resume` entry point — restart goes through `Open()` after `Configure()`, which is the Controller's restart path |
| Gap record shape: `gap_from_server` == previous record epoch, `gap_to_server` == record epoch, non-empty `reason`, gap never follows a gap, gap does not close the session | MATCH on the audited call paths (see gap G1) | `Observe.mqh:185` `Recover()` enforces anchoring, `gap_to == epoch`, non-empty reason, and the session machine; `Pump()` at `:262` appends a gap only from an open session / `observe.py:314` session machine |
| Rollover: only a continuously observed adjacent server-day boundary emits one; an outage/late callback cannot manufacture one | MATCH (native stricter, fail-closed) | `Observe.mqh:262` `Pump()`: `rollover = !gap && now/86400 == prior/86400+1` — a gap-crossed boundary yields no rollover, so that window must wait for a later clean boundary / `observe.py` counts any `rollover` record; the verifier does not require it to sit inside a covered day |
| Heartbeat cadence vs coverage tolerance: 60 s interval, gap after >180 s silence | MATCH | `Observe.mqh:81` manifest hardcodes `heartbeat_interval_seconds: 60`; `Pump()` gaps when `now - m_last > 180` / `observe.py:359` interval range 60..3600 and max-gap `2*interval + 60 = 180` — a 180 s spacing passes on both sides, 181 s gaps on both sides |
| Accepted setup: only from the Controller after a committed `setup_selected` event, within the fresh-close window, after the startup cutoff; idempotent per setup id | MATCH native-side, FIXED Python-side (see F1) | `Observe.mqh:282` `AcceptedSetup()` requires the committed event with `server_msc == account.server_epoch*1000` and returns the existing annotation for a seen id (`Seen()`); `Controller.mqh:266` is the only caller. Python had no duplicate rule — fixed in F1 |
| Stop: shutdown attempts `stop` with a fresh broker snapshot and current clock proof; absence leaves an unclosed session | MATCH | `Observe.mqh:291` `Stop()` via `Pump()`; `Controller.mqh` `Shutdown()` calls `Stop()` only when a fresh snapshot succeeds, otherwise the session stays unclosed for restart-gap handling / `observe.py:1115` `stop()` |
| Archived migration receipt: first verified native receipt bytes preserved immutably; its SHA256 is the manifest's permanent migration identity; republishing on a new generation does not change it | MATCH | `Observe.mqh:113` `Identity()`: archive created once from the current receipt, then required to match (marker + reconstructed receipt JSON from owned state) on every later run; archived/current must share static binding/build/checkpoint/original-commit identity; a changed archive refuses / `observe.py` `evaluate_migration()` archived/current static-identity and retained-journal checks |
| Configuration/build/reference/provenance match BEFORE file creation | MATCH | `Observe.mqh:142` `Gate()` runs before `Open()` creates anything: owned committed current-generation state, requested `Observe` mode, confirmed bound configuration with `build_hash`/`reference_hash` equal to the `Configure()` values, `committed_native` phase with positive commit sequence/generation, complete migration source/artifact/reference provenance, and current bound service clock (`AZServiceClock`: exact confirmed map bytes, trusted source `cloudflare_trace+google_generate_204`/`az03-clock-v1`, 600 s TTL). `Gate()` then calls `Identity()` (archive) before `Open()` writes the manifest. Existing-collection identity is immutable (`observe_configuration_changed`) |
| Immutable receipt identity on restart | MATCH | `Observe.mqh:113` `Identity()`: `identity != m_identity` refuses once set; `Recover()` at `:185` requires the manifest bytes to equal `Manifest(m_started)` built from the current Gate identity, so a changed config/build/reference/migration archive refuses recovery |
| Clock evidence per record: proof/map ids, expiry unexpired at the record epoch and within 600 s after it | MATCH with shared limitation (see G3) | `Observe.mqh:185` `Recover()` refuses `expires <= epoch` or `expires > epoch + 600`; `Gate()` requires a current `AZServiceClock` proof / `observe.py:314` `_check_clock` (same window) |
| No machine UTC inference | MATCH | `Observe.mqh:142` `Gate()` fails without a bound service clock and broker snapshot; all epochs are server epochs / `observe.py` uses server epochs throughout |
| Uncertain append freezes the writer until full recovery; never repair | MATCH | `Observe.mqh:174` `Append()` sets `m_failed` on any uncertain write; `Pump()` refuses while failed; `Recover()` refuses any canonical/chain mismatch without repair / `observe.py:314` verifier refuses tampered chains |

### Fix F1 — duplicate accepted-setup identity (FIXED, Python side)

Before this stage the Python verifier and producer accepted a chain
carrying the same `setup_id` twice, while the native writer is
idempotent for it (`Observe.mqh` `AcceptedSetup()` returns the single
annotation for a seen id) and native `Recover()` refuses a duplicate
(`observe_session: accepted setup identity missing or duplicate`).
A Python-built chain could therefore pass Python verification and
then be refused by the native lane — a real cross-language mismatch.

- `src/az03_native/observe.py:410`: `_verify_chain()` now tracks
  setup ids and refuses a duplicated `accepted_setup` identity, even
  in a hand-built chain with a recomputed hash chain.
- `src/az03_native/observe.py:922,994,1069,1095`: `ObserveProducer`
  tracks setup ids from creation and from `open()`, and
  `record_accepted_setup()` refuses a duplicate (including a setup
  recorded before a restart) before writing.
- Tests: `tests/test_az03_native_stage3_identity.py` — direct
  duplicate refused, reopened-producer duplicate refused, hostile
  hand-built duplicate chain fails verification. No existing test
  relied on duplicates (checked: every existing Python builder uses
  one setup per chain; the native suite case
  `mt5/Tests/AZ03/ObserveCases.mqh` already asserts one annotation
  for a repeated native setup call).

### Gaps found and NOT fixed in code (documented, with rationale)

- **G1 — native `Append()` itself enforces no session state machine**
  (`Observe.mqh:174`: it checks only backwards epochs, empty gaps,
  and the failed flag). The Python `_append()` enforces the machine.
  Audited result: no reachable violation through the current
  callers — `Open()` gaps only from a non-`stop`/non-`gap` last kind,
  `Pump()` refuses once stopped and sets `m_failed` if a gap's
  following heartbeat fails, `Stop()` goes through `Pump()`, and
  `AcceptedSetup()` goes through `Pump()`. This is defence-in-depth
  debt, not a live mismatch: fixing it means editing uncompiled
  native code to add a session check that cannot be compile-checked
  on Linux, so it is left as a documented discipline constraint for
  the Windows lane (any future caller of `Append()` must preserve
  the call-site session discipline) rather than changed blindly.
- **G2 — native `BrokerSessions` writer trusts caller identity
  strings.** `CAZBrokerSessionsWriter::Configure()`
  (`mt5/Include/AZ03/BrokerSessions.mqh`) length-checks the binding
  and migration JSON strings but does not validate their shape,
  unlike the Observe writer whose binding comes from validated owned
  state. The Python adapter (`broker_sessions.py`) refuses malformed
  binding/migration, so certification stays fail-closed; the gap is
  at the native layer only and is fixed properly together with the
  production driver (see §5), not by an uncompiled validation patch.
- **G3 — clock proof/map ids are unverified references on both
  sides** (already documented in `observe.py`'s module docstring).
  The native `Gate()` binds the *live* snapshot strongly
  (`AZServiceClock`: exact map bytes, trusted source, 600 s TTL),
  but `Recover()` checks only the expiry window and non-empty ids,
  exactly like Python's `_check_clock()`. A forged proof id with a
  conforming window passes byte checks on both sides. This is a
  shared, disclosed limitation of the wire format, not a
  native/Python mismatch; closing it needs a per-record proof
  binding design (Stage 4 scope), not a unilateral patch here.
- **G4 — Stage 2 I2 carried over unchanged.** The equal-endpoint
  promotion (`end <= start ⇒ end += 86400`) still applies on both
  sides (`BrokerSessions.mqh` `AZBrokerSessionCanonical` and
  `broker_sessions.py` `_canonical_session`), so a zero-length
  session window is promoted to 24 h rather than rejected. No code
  change was made on a guess; the Windows lane must still confirm
  whether the broker ever returns equal endpoints for a genuine
  24 h session, and only then tighten both sides together.
- **G5 — Observe has no direct age/staleness gate.** `evaluate_observe`
  takes no `now_server`; an old but valid chain passes its own
  adapter. It can never pass certification alone: without broker
  evidence the observation gate stays pending, and with broker
  evidence the broker adapter's 90-day capture window plus the
  requirement that Observe points overlap the session windows bounds
  the Observe points to roughly the same window. Clock and calendar
  freshness are separately gated at certification time. No new
  staleness rule was invented here.
- **G6 — native `Stop()` on an unstarted writer is a silent no-op**
  (`Observe.mqh:291`: `if (!m_ready) return true;`) while the Python
  producer refuses a stop before start. Reviewed and left alone: the
  Controller calls `Stop()` only on shutdown, where "no collection
  ever started, nothing to close" is the correct outcome; changing
  it would risk breaking the shutdown path for no safety gain.

## 2. Common-identity certificate review

Reviewed: `src/az03_native/certificate.py` `certify()` (common-identity
block, broker wiring, and gate assignment), `observe.py` adapters,
`broker_sessions.py` adapter, and the round 3 P1 fixes.

### What already held (verified in code, not re-claimed from tests)

- Release/sources leg: `_sources()` binds `build_hash` to the complete
  current native closure (every file hash) and the typed account
  binding (server/login/symbol/currency); `_reference()` pins the
  frozen reference hash `84796537...` (constant `REFERENCE_HASH`).
- Declared target leg: `_observation_identity()` requires the strict
  `az03-certification-identity-v1` artifact, checks its binding
  (server/login/symbol) against the release binding and its
  build/reference against the release manifest, and requires
  non-empty config id/version. The target is a declared target, not
  runtime evidence — the actuals below must corroborate it.
- Observe leg: `evaluate_observe()` checks the whole chain against
  caller `expected` (binding, build, config, reference, migration);
  the common-identity block then requires the actual Observe identity
  to equal the retained target on all target fields.
- Migration leg: `evaluate_migration()` verifies the current commit
  (`verify_native_commit`), requires the archived receipt digest to
  equal the expected migration receipt hash, requires archived/current
  static identity equality (schema/state/mode/binding/build/reference/
  artifact/source/archive/projection/checkpoint/original commit), and
  requires the archive's original publication to match a retained
  journal row; the common-identity block then requires the current
  receipt's binding/build/reference to equal the target. Current
  owner generation/journal sequence may advance; the archived digest
  does not.
- Monitor leg: `evaluate_monitor()` requires a fresh valid snapshot
  and service status (stale, invalid, or error-tailed evidence
  refuses — last-good data is never presented as fresh); the
  common-identity block then requires the monitor identity to equal
  the target, the monitor binding to equal the target binding, the
  monitor root to equal the migration root, the monitor owner
  generation to equal the current receipt's, the monitor sequence to
  be at or after the receipt's journal sequence, and the monitor
  currency to equal the release currency.
- Review leg: `evaluate_review()` requires Ed25519 over the full
  strict review envelope, a key pinned in verifier source
  (`TRUSTED_REVIEW_KEYS`, still empty in production — every
  production review still refuses, and no test key or caller key is
  accepted), source hashes equal to the current closure established
  by the sources gate, and `observation_identity_sha256` equal to the
  retained target artifact hash.
- Clock/calendar legs: `certify()` refuses a non-integer bundle
  `now_server` for the clock gate and for the broker gate; a caller
  `now_utc` differing from actual certification UTC fails the
  calendar gate (round 3 P1 fix); `evaluate_clock()` with
  `now_server=None` still skips expiry by signature design and must
  never be relied on standalone — only the two gated call sites
  enforce it.
- No leg is satisfiable by a caller Boolean or caller-supplied list:
  the old caller-flag key `broker_trading_days` is ignored and leaves
  the gate pending; every adapter re-reads files/values and
  recomputes its checks; `certify()` copies (not references) the
  bundle's `expected` into the bindings.

### Fix F2 — broker leg anchored to the release target (FIXED)

Gap found: the broker adapter verifies sessions against caller
`expected` identity only. A bundle whose Observe and session evidence
agree with each other and with `expected`, but differ from the
retained release target, failed the overall certificate through the
common-identity refusal of the Observe/migration/monitor legs — but
the `broker_trading_days` gate itself still reported "passed", because
the common-identity refusal never touched `broker_result`. The
overall outcome was already safe (`live_activation_allowed` false),
but the gate's own status was misleading, and the task requires a
mismatch in any leg to fail that leg.

- `src/az03_native/certificate.py:795,852-860`: `target` is now
  initialized to `None` before the common-identity block; after that
  block, a passing `broker_result` whose binding/build/config/
  reference differs from an available target is failed with
  "common identity refused: broker session identity differs from
  retained release target". The check is a no-op when
  observe/migration/monitor all pass (then `expected == target` is
  already forced, so a passing broker result matches by
  construction); it bites only in the refusal path, where the target
  was assigned before the raise.
- Deliberately preserved: when no release target is available at all
  (sources/reference failed, or the target artifact itself is
  invalid), the broker adapter result stands on its own — this is
  the Stage 2 independent-adapter semantics, and the Stage 2 test
  `test_certify_broker_gate_passes_independently_but_overall_still_fails`
  still passes. In that case the overall certificate still fails or
  pends on the missing/invalid release evidence; the broker gate
  passing alone never activates anything.
- Tests: `tests/test_az03_native_stage3_identity.py` —
  `test_certify_broker_gate_passes_when_identity_matches_target`
  (control: matching cfg-1 bundle still passes broker and
  observation gates) and
  `test_certify_broker_gate_fails_when_identity_differs_from_target`
  (cfg-2 bundle matching caller expected but not the cfg-1 target:
  broker adapter passes internally, broker gate fails with the
  common-identity reason, overall status failed, Live not allowed).

### Broker_sessions identity leg: direct answer

Does it bind the same identity? Yes, inside its adapter: the session
manifest, every session record, and the Observe manifest are all
checked against the same `expected` (binding, build, config,
reference, migration), with manifest/marker/chain hashes and
canonical session epochs recomputed, not trusted. Does a broker
identity mismatch fail the certificate? Yes at the adapter level
(any mismatch against `expected` fails `evaluate_broker_sessions`,
and a missing root leaves the gate pending, never passing) and,
after F2, also at the release-target level whenever a target is
available. The remaining disclosed limit is authenticity, unchanged
from Stage 2: a fully consistent re-write (raw and canonical values
moved together, chain recomputed, within coverage tolerances) is
indistinguishable from genuine evidence without an independent broker
feed; the shipped tamper test covers only the canonical-inconsistent
case.

## 3. Operator provisioning

Completed in `docs/az03-mql5-ea.md` under "Operator provisioning
(Observe-only)" (the full sequence with exact commands lives there;
this report summarizes it and does not duplicate it). No PowerShell
installer logic was edited — installer steps are documented, not
changed blindly on Linux.

Sequence (Windows, in order; each step has its verification check in
the doc): Step 0 preview the EA/service installation
(`install_az03_native.ps1` without `-Apply`: `Planned:` lines with
SHA256, ends "Preview only"); Step 1 apply it (same command with
`-Apply`: installed hashes re-checked, originals kept under
`.az03-native-backups\`, no chart attached, no AlgoTrading change);
Step 2 provision service credentials
(`configure_az03_native_services.ps1`: token prompted securely, never
on a CLI; owner-only ACL under the exact bound Common Files home;
terminal WebRequest allow-list confirmed separately by the operator);
Step 3 preview/install the read-only monitor
(`install_az03_native_monitor.ps1`: preview default; `-Apply` needs
`-OwnershipHome` and matching committed-native evidence; shortcut
opens `http://127.0.0.1:8780` read-only); Step 4 prepare a versioned
input proposal (`prepare_az03_native_input.py`: preview default,
`--write` only after review; `refused:` stops the sequence); Step 5
migrate Observe-only (`migrate_az03_native.py inspect` → `prepare` →
`apply-observe`: staged handoff only, Python fenced with
`handoff_pending`; there is no apply-live command); Step 6 the user,
in MT5 only, imports the staged handoff in Observe mode and
explicitly confirms `committed_native` (no script commits it;
`finalize-observe` afterwards only mirrors an existing MT5 commit
and stays fail-closed without journal-bound native proof); Step 7
run Observe collection (Controller Timer, 60 s heartbeats; shutdown
`stop` needs a fresh snapshot and clock proof or the session stays
unclosed; verify manifest/marker SHA, chained newline-terminated
records, and the unchanged archived receipt digest); Step 8 broker
session evidence (Windows lane only, still owed — see §5); Step 9
verify the release evidence read-only
(`verify_az03_native_release.py`: exit 0 passed, 2 pending, 1
failed; a failed gate or identity mismatch means not passed).

Stop conditions (refuse, do not force through — full list in the
doc): halt; unclear/unreconciled execution; any open position,
pending order, or amendment at migration time; wrong account; expired
evidence (clock proof, daily evidence, or certification evidence
past its window); any changed artifact hash; any
binding/build/config/reference/migration identity mismatch in any
leg; anything requiring a chart attach, AlgoTrading/Live enablement,
a real Telegram send, an evaluation/demo order, or demo/evaluation
ownership mixing. On a stop condition: preserve all evidence and
halt/ledger files, leave the EA in effective Observe, resolve the
condition before retrying — never delete, close, or relabel anything
to make the sequence pass.

### Round 2 file-existence correction (no history rewritten)

A round 2 report claimed `docs/az03-mql5-ea.md` does not exist. That
claim was wrong: the file exists in the `bd34aee` tree (259 lines
before this stage, 477 after the provisioning section was added) and
has existed through the round 3/round 4 work. The old round 2 reports
were not edited, deleted, or falsified; the correction is stated
plainly in the EA doc's provisioning section and here. The Task 15
paragraph of the EA doc was also corrected in this stage: it
previously said broker/session evidence and its verifier "are
absent"; they now exist in code (Stage 2) and are pending Windows
verification instead (see §5) — that paragraph now says so.

## 4. Tests actually run (Linux; exact counts)

Environment: `~/workspace/az03/.venv/bin/python` (Python 3.12.3),
`PYTHONPATH=src:tests:scripts`, `/tmp/pytest-of-root` cleaned between
runs (512 MiB tmpfs). `cryptography` was already present in this
venv from Stage 2's install (outside the tree). No PowerShell, MT5,
or MetaEditor exists on this VM, so no native suite was run and no
native result is claimed.

- New Stage 3 file alone
  (`tests/test_az03_native_stage3_identity.py`):
  **5 passed, 0 failed** (3 duplicate-setup tests + 2 broker-target
  certify tests), including after the Ruff auto-fix below.
- Regression — observe + certificate + observe_writer + broker +
  stage3:
  **117 passed, 19 failed, 1 skipped.** Stage 2's fix-round baseline
  for the same scope minus the new file was 112 passed / 19 failed /
  1 skipped; the +5 passes are exactly the new tests, and the 19
  failures are the byte-identical pre-existing environmental set:
  17 fail with `FileNotFoundError` for
  `.tmp/az03-native-reference-final/manifest.json` (missing from
  this tree's fetch scope) and 2 (migration/monitor adapter tests)
  fail on the missing `contracts/az03-native-v1.schema.json`
  (migration adapter reason verified directly: "No such file or
  directory: '.../contracts/az03-native-v1.schema.json'"). No
  failure mentions `BrokerSessions`, `broker_sessions`, `duplicated`,
  or any Stage 3 change, and no failure is in the new test file.
  These 19 were NOT re-run against a pristine tree (no pristine copy
  exists in this workspace), so the attribution rests on cause
  sampling plus the exact count match with the Stage 2 baseline,
  stated here honestly.
- Broader scope — monitor/service/migration-strict files
  (`test_az03_native_monitor_{service,web,install,cli,integrity}.py`,
  `test_az03_native_service_{contracts,s2,s3}.py`,
  `test_az03_native_migration_strict.py`):
  **53 passed, 54 failed.** Triage by cause: "missing or oversized
  migration input" (33, missing out-of-scope sibling modules),
  `contracts/az03-native-v1.schema.json` FileNotFound (12+),
  PowerShell-missing (3), and other fetch-scope gaps. No failure
  mentions `observe`, `certificate`, `broker_sessions`, or Stage 3
  code; this scope does not import the changed modules' new
  behaviour, so these are pre-existing fetch-scope gaps, not
  regressions — again by cause sampling, not by a pristine-tree
  rerun.
- Scoped Ruff on every Python file changed:
  `ruff check src/az03_native/observe.py
  src/az03_native/certificate.py
  tests/test_az03_native_stage3_identity.py` — **all checks passed**
  after one auto-fix (`ruff check --fix` resolved a single I001
  import-sorting finding in the new test file; no logic changed).

## Files changed (4 code/doc files, plus this report)

- `docs/handoffs/2026-10-28-az03-native/continuation/round4-stage3-observe-identity-provisioning-report.md`
  (new) — this report.

- `src/az03_native/observe.py` — F1 duplicate-setup refusal in
  `_verify_chain()` and `ObserveProducer` (create/open/append
  tracking). No other logic changed.
- `src/az03_native/certificate.py` — F2 broker-target anchoring
  (target initialization + post-block broker check). No gate
  semantics, guard, or adapter changed otherwise.
- `tests/test_az03_native_stage3_identity.py` (new) — 5 tests for F1
  and F2, all explicitly labelled TEST FIXTURE.
- `docs/az03-mql5-ea.md` — Task 15 paragraph corrected (broker
  evidence exists in code, pending Windows verification) and the new
  "Operator provisioning (Observe-only)" section with the round 2
  file-existence correction note.
- NOT changed: `mt5/Include/AZ03/Observe.mqh`,
  `mt5/Include/AZ03/BrokerSessions.mqh`, `Controller.mqh`, any
  PowerShell installer, any strategy/risk file, any round 2/round 3
  report, `~/workspace/az03/d769dc3/`, or `~/workspace/az03/HEAD/`.
  Fixed parameters unchanged (TP 2.25R, structural SL buffer
  max(tick, 0.25 original ATR), price risk near/not over planned
  100 USD at entry quote with fees/swap/slippage separate, regional
  one-fill/new-structure locks, liquidity BE only after a separate
  earlier close >1R then sweep/rejection over 6 contiguous candles
  with body >= 0.25 original ATR, manual orders explicit consent and
  SLTP only preserving TP/volume).

## 5. Windows verification still owed (nothing here substitutes for it)

- Compile and run the native Observe writer in the real MT5 lane
  and confirm its bytes pass the Python `_verify_chain` verifier
  (literal-byte cross-language proof for the current closure, not
  the round 3 closure — the closure changed with Stage 2's new
  `.mqh` and this stage's Python changes do not affect native
  bytes, but the frozen closure must still be re-verified as a
  whole before any release claim).
- From Stage 2, still owed: the B1 Recover check over a session-less
  day (offset fix is code-reading + simulation only); confirmation
  of the `SymbolInfoSession*` end-of-list convention used by
  `Collect` (first false return ends the list); a permanent
  committed native suite case for the broker writer; closure
  re-freeze (the new `.mqh` changed the native closure, so round 3
  `source_hashes`/build hash no longer describe it).
- Production driver for the broker writer: either wire
  `CAZBrokerSessionsWriter` into the Controller/service with the
  same Gate/ownership discipline as the Observe writer, or document
  a harness-only production path and its authenticity limit. Until
  one of these exists, broker session output from the temporary
  harness must not be presented as production-lane evidence.
- I2 decision: confirm whether the broker ever returns equal session
  endpoints for a genuine 24 h session; if it never does, reject
  `raw_from == raw_to` outright on both sides instead of promoting
  it to 24 h.
- G1/G2 native hardening (session enforcement inside `Append()`,
  identity-shape validation in broker `Configure()`), if the Windows
  lane chooses to make them — with a compile check, which Linux
  cannot provide.
- Genuine same-broker evidence still missing entirely: at least 2
  full server trading days, 1 rollover, 1 accepted setup, real
  monitor run, real PowerShell installer run, and a real Telegram
  send only with separate permission; the user-only MT5
  `committed_native` confirmation after Observe import.
- Independent whole-branch final review after ROUND3 + Stage 2 +
  Stage 3, and the trusted final-review key provisioning through
  independently reviewed verifier source (production
  `TRUSTED_REVIEW_KEYS` is still empty, so every production review
  still refuses by design).
- The fetch-scope gap in this tree (`contracts/` schema and
  `.tmp/` frozen reference) still needs closing for a full local
  run; it is not a code defect, but it blocks 19 regression tests
  here.

## Stage status (plain statements)

- This stage wrote code, tests, and documentation locally only. No
  push, PR, merge, Live enablement, MT5 migration commit, cutover,
  Telegram send, or evaluation order was performed or authorized by
  this stage.
- Release certification is still pending.
- Live stays disabled.

## Correction to §1 contract table — documentation-only follow-up (2026-10-29)

This section is a documentation-precision correction arising from
the independent review
(`round4-stage3-observe-identity-provisioning-review.md`, verdict
PASS, code-review scope only, blocking findings: none), findings
I1–I4. It supersedes only the four §1 table rows named below.
The original §1 rows are left untouched above, so the review trail
stays auditable; where this section and §1 differ, this section
governs. No code was changed by this correction, no native suite
was run, and no native result is claimed. Finding I6 (provisioning
Step 3 `-Apply` command block and Step 0 preview quote) is fixed
in place in `docs/az03-mql5-ea.md`, not in this table.

### I1 — Heartbeat: "MATCH" holds only at interval 60

Original §1 row ("Heartbeat cadence vs coverage tolerance: 60 s
interval, gap after >180 s silence — MATCH") overstated native/Python
parity. Corrected statement: **real native chains (always interval
60) satisfy both sides; Python accepts a wider interval family
(60..3600) that native `Recover()` would refuse. The 180 s gap
tolerance is the interval-60 value, not a general native/Python
parity.**

Evidence: native `Manifest()` hardcodes
`heartbeat_interval_seconds: 60` (`mt5/Include/AZ03/Observe.mqh`,
`Manifest()`), and native `Recover()` requires the manifest bytes
to equal `Manifest(m_started)` reconstructed from current Gate
identity, so a non-60 manifest is refused. Python
`_verify_chain()` accepts 60..3600 (`src/az03_native/observe.py:359-361`)
and `ObserveProducer.create()` defaults to 300 (`observe.py:939`),
with max-gap tolerance `2*interval + 60` — 180 s only at interval
60. The reviewer's probe confirms the direction: a Python chain
built with interval 900 verifies in Python, yet native `Recover()`
would refuse its manifest. Pinning the Python verifier to 60 was
not done here: it would be a contract change with test fallout
(existing broker fixtures deliberately use 900), not a Stage 3 fix.
No real native chain is misjudged by the original wording, because
every real native chain carries interval 60.

### I2 — Rollover: "native stricter" is emission-only; the gate is count-only on both sides

Original §1 row ("Rollover: only a continuously observed adjacent
server-day boundary emits one; an outage/late callback cannot
manufacture one — MATCH (native stricter, fail-closed)") must not
be read as verifier strictness. Corrected statement: **native
emission is stricter; both verifiers' rollover gate is
count-only (at least 1 `rollover` record).**

Evidence: native emission, `Pump()` (`Observe.mqh:262`):
`rollover = !gap && now/86400 == prior/86400+1` — a gap-crossed
boundary yields no rollover. Native `Recover()` (`Observe.mqh:185`)
checks session, clock window, and canonical bytes only; it does
not check that a `rollover` record sits on a day boundary or
follows an adjacent day. Python `evaluate_observe()` likewise
only counts rollovers (`observe.py:541` `rollover_count`; `:552`
fails only on "no rollover record") and does not require one at a
day boundary, inside a covered day, or adjacent to the previous
day. The reviewer's probe confirms it: a rollover at an
off-boundary epoch verifies in Python. A spurious rollover in a
fully recomputed chain therefore satisfies the "at least 1
rollover" gate on both verifier sides — within the
already-disclosed fully-consistent-rewrite authenticity limit, not
a new bypass.

### I3 — Accepted setup: separate what the Python producer enforces from what the Controller gates enforce

Original §1 row ("Accepted setup: only from the Controller after a
committed `setup_selected` event, within the fresh-close window,
after the startup cutoff; idempotent per setup id — MATCH
native-side, FIXED Python-side") bundled Controller gates into a
producer "MATCH". Corrected attribution:

- **Python producer/verifier enforces:** chain, session, and clock
  checks plus accepted-setup idempotency per setup id (F1:
  `_verify_chain()` setup-id tracking and `ObserveProducer`
  duplicate refusal). It enforces **neither** the committed event,
  **nor** the 15 s fresh-close window, **nor** the startup cutoff.
- **Native `AcceptedSetup()` enforces** (`Observe.mqh:282`): the
  committed `setup_selected` event, with
  `server_msc == account.server_epoch*1000`, plus idempotency via
  `Seen(id)` (a seen id returns the existing annotation).
- **Controller caller enforces** (`mt5/Include/AZ03/Controller.mqh:258-259`
  eligibility, `:262` mode check, `:266` sole caller): the startup
  cutoff (`bar.server_close > startup_server`) and the 15 s
  fresh-close window (`utc - close <= 15`, where `close` is the
  H1 source-close epoch), and only when
  `requested_mode == "Observe"`.

No chain byte can prove the Controller's window/cutoff conditions;
they are Controller-lane gates, not Python-producer rules. The row
remains correct about idempotency (F1) and about the chain checks.

### I4 — Uncertain-append freeze: native freeze + verifier refusal (no Python-producer freeze equivalent)

Original §1 row ("Uncertain append freezes the writer until full
recovery; never repair — MATCH") implied the Python producer
freezes too. Corrected statement: **native freeze + Python
verifier refusal; the Python producer has no `m_failed`
equivalent.**

Evidence: native `Append()` (`Observe.mqh:174-181`) sets
`m_failed` on any uncertain write, `Pump()` (`:264`) refuses
while failed, and `Recover()` refuses any canonical/chain mismatch
without repair. The Python producer's `_append()`
(`observe.py`) propagates a write exception but latches no
persistent failed flag, so it has no freeze equivalent; it is the
Python **verifier** (`_verify_chain()`), not the producer, that
refuses a tampered chain. The producer is fixture-only, so this is
wording, not a safety defect, and no real native chain is affected.

### Correction status (plain statements)

- This correction changed documentation only: this appendix in
  this report, and the Step 0 full preview quote plus the Step 3
  `-Apply` command block in `docs/az03-mql5-ea.md`. No source file
  (`.py`, `.mqh`, `.mq5`, `.ps1`), no other report, and no
  earlier-round report was edited.
- Release certification is still pending.
- Live stays disabled.
