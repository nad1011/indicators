# AZ03 native EA

The Task13 EA is an Observe runtime. A confirmed **Request Live** action is
persisted, but production stays in effective Observe: this task has no trusted
cutover/release producer and the production broker adapter remains disarmed.
Compilation and guarded Tester fixtures do not authorize installation,
attachment, account requests or live activation.

The EA owns the unchanged native AZ03 strategy, completed-bar feed, durable
execution state, bot BE and explicitly adopted manual BE. The frozen reference
manifest is `.tmp/az03-native-reference-final/manifest.json`, SHA256
`84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`.
No dashboard or Python process owns trading. Network/calendar acquisition and
notification delivery belong to the separate native `AZ03Network` companion
service. They never run in the EA Tick callback.

## Controls and evidence

Controls are local to the MT5 chart. Observe, Request Live, Pause entries and
Resume entries require a reviewed action followed by explicit confirmation
within60seconds. Pause preserves eligible management in effective Live.
Observe suppresses entry and SLTP requests. Removing the EA or disabling
algorithmic trading leaves existing server protection in place.

The local evidence filename field accepts a single filename below the bound
`inputs/` directory. Review displays the action, binding-specific evidence,
version/source and payload SHA256; Confirm applies that exact proposal after
checking a fresh account snapshot. A file cannot confirm itself. Supported
typed evidence covers versioned configuration, same-day official baseline,
per-ticket manual consent and consent release. There is no market-entry,
close or partial-close control. Manual release preserves server SL/TP.

Configuration identifies the exact account/server/NAS100/magic, build and
reference, historical clock map, native economics, complete cash/exposure
anchor and configured BE reserve policy. Missing policy remains explicit;
entry lots are not evidence of the configured reserve. Existing consumed
strategy lineage prevents a reused clock ID/version from hiding changed map
rows or tick size. No broker offset is inferred from `TimeGMT`.

Current clock readiness is a separate typed acquisition from
`cloudflare_trace+google_generate_204`/`az03-clock-v1`, bound to the exact
confirmed configuration and complete clock-map bytes. The acquisition expires
within600seconds; a calendar export cannot renew it. Missing, stale or
mismatched proof keeps effective Observe and blocks entry/BE. Historical map
rows remain available for read-only broker-event lineage. The native companion
implements acquisition; actual endpoints, broker clock and forward operation
still require on-terminal verification. Google `generate_204` requires HTTP204;
Cloudflare requires HTTP200. Unknown sources are refused.


The local input wrapper is binary: declared format, byte count, lowercase hex
payload, SHA256 and `COMMITTED`, with no trailing bytes. Control and service
formats are `az03-control-v1` and `az03-service-v1`. Payloads are limited
to1MiB. The native companion publishes this wrapper; partial, missing,
wrong-binding and checksum-invalid inputs never grant a new capability.
The last accepted service sequence, exact payload digest and configuration
scope commit before adoption and survive restart. Equal sequence requires
identical bytes; lower sequence is rejected. Invalid input cannot reset or
advance the accepted floor. Only a native-confirmed configuration ID/version
transition opens a new sequence scope. Replayed clock proof retains its
original acquisition timestamps and expiry.

## Readiness and recovery

Each component reports its capability, reason, first/last server observation,
last good observation and recovery condition. Missing baseline blocks entry;
it does not independently block eligible BE. Calendar coverage, original
position evidence, fresh quotes/input/time, ownership and reconciliation keep
their own guards.

A complete native cash/exposure ledger can reconstruct an equal starting
balance/equity only when it proves no midnight exposure. Exposure across
midnight requires official same-account/day `The5ers` evidence with method
`the5ers_official`, even when the EA was online. Nearby samples and current
equity cannot substitute for official midnight equity. Evidence is checked
against the current complete ledger before admission; expired evidence is
not renewed by a flag.

Empty/unsynchronized rates wait and recover without deleting previous
observations. A stale quote during a closed session and a disconnected
terminal are separate native readiness failures; neither establishes a new
clock offset. Unknown sends/amendments retain durable intents and consumed
tokens while complete native order/deal/position proof is reconciled. A
timeout response never proves rejection or a fill. Do not resend, erase
state, clear a ledger or restart a second sender to recover uncertainty.

Corrupt state, price revisions behind consumed decisions, unexplained
ownership/protection or a missing acknowledged outbox prefix require local
inspection of the retained evidence. They do not create a fresh empty
runtime. Restart validates the retained journal chain before capabilities
are available. Activation capability is never restored from ordinary state.

## Local publication

Production publication is scoped to
`FILE_COMMON/AZ03-Native/<binding-hash>/`. Tests use a distinct
`AZ03-Test/<run-nonce>/` namespace and custom symbol. Never copy fixture
capabilities or fixture journals into production.

- `journal.bin` is the checksummed transaction chain. Intent, reconciled
  position changes and pending events commit together before publication.
- `outbox/<20-digit-sequence>.json` and matching `.json.commit` are immutable
  local event records. Actual native deals retain their exact IDs, reason,
  cash and milliseconds. SLTP confirmation is explicitly a native protection
  observation and does not invent an execution deal.
- `events.jsonl` is a derived committed prefix. A torn final line is archived
  as `events.uncertain-*.jsonl`; only the proven immutable outbox prefix is
  rebuilt. Interior corruption fails closed. Publication before journal ack
  is checked by immutable identity and does not append a duplicate.
- `snapshot.json` is accepted only with matching `snapshot.commit.json`:
  schema1, the same execution `sequence`, `owner_generation`,
  `publication_sequence`, and SHA256 of exact UTF8 payload bytes. Each
  publication attempt increases `publication_sequence`; ownership restart
  increases `owner_generation` and may reset the publication counter. The
  body includes `published_uptime_msc`, a local monotonic observation, not
  certified UTC. Readers retain the last accepted pair and reject a half-write,
  mixed identity/checksum, publication replay/regression, journal rollback,
  binding change or same-generation uptime regression. More than 10 seconds
  without publication identity progress is stale, measured by the reader's
  monotonic receipt time; repeated reads do not refresh that deadline.

Timer keeps the owner heartbeat and fresh component observation times outside
the execution journal. Idle publication does not append complete execution
state. Actual control, feed/bar/revision, management, event and acknowledgement
transitions still commit before publication; no history is compacted or dropped.

Each bot/manual management phase and confirmed manual adoption consumes its
exact independently reconciled executor snapshot and derives processing time
from that receipt. A new observation uptime does not replace that receipt.
Reconciliation runs again between phases; executor amendment paths retain fresh
native samples, complete broker proof and the original 15-second rejection and
clock deadlines at the send boundary. Full consent, selection, policy and
60-second confirmation checks still apply.

Snapshots include string native IDs, binding/build/reference, requested and
effective mode, component readiness, source-close clocks, processing/startup
measurements, account inventory, native quotes, floors, aggregate price/cost
risk and daily/total/margin headroom, pending intents and
management state. Null UTC retains broker provenance. No ticket0 or verified
UTC is fabricated for initial operational events.

## Scheduling and measured limits

Tick uses a250ms retry throttle and processes at most8 queued M5 closes per
pass. Service input is a bounded local file read on Timer, never Tick. Timer
publishes at most16 pending outbox events per pass. No EA callback uses
`WebRequest`, Telegram, a network worker wait or a dashboard request.

These limits cap controller work units, not wall-clock latency. Existing
native inventory/history reconciliation, journal startup validation and
whole-state serialization have costs proportional to retained history,
positions and state. Startup/backfill updates strategy state without sending
entries; original entry and BE source-close windows remain15seconds. A late
callback cannot extend those windows. A fresh native boundary sample after
explicit profit/margin/BE conversions cancels definitively unsent requests
when their original source close or clock proof expires. Task13's report records actual fixture
measurements and storage sizes. Production release remains blocked pending a
separate scale/arrival-latency gate and the later cutover producer.

## Verification

The guarded runner compiles the actual EA and harness with MetaEditor and
records their complete source closure, generated build header, binaries,
compile logs and frozen reference hash. It does not install the EA into the
user terminal. Native execution stays in the existing private DEMO/custom-
symbol Tester lane; only `Broker.mqh` contains production `OrderSend` calls.

Task13 evidence and exact commands are recorded in
`.superpowers/sdd/2026-10-24-az03-mql5-ea/task-13-report.md`.
Tester success is simulation evidence, not connected-terminal forward-test,
broker-timezone certification, strategy promotion or live-release approval.

## Read-only dashboard and launcher

The native dashboard reads committed files only. It has no Verify, Live,
entry, manual-BE adoption, baseline or Telegram configuration controls.
Those operations belong to the MT5 controls and the separate native service.
Closing the browser or stopping the monitor does not stop the EA or service.
The monitor shows independent BE state for each position, account inventory,
deal history, readiness reasons, missed-entry stages and notification status.
Missing, corrupt or stale publication remains visible; it never grants trading
permission. Inspect the EA's Experts/Journal logs for native execution errors.

For a read-only preview, use explicit local paths:

```powershell
& .\scripts\install_az03_native_monitor.ps1 `
  -TelemetryRoot '<bound Common Files directory>' `
  -BindingConfig '<local monitor binding JSON>'
```

Preview changes no files. The binding JSON contains only `server`, `login`,
`symbol` and `magic`, with identifiers stored as strings. Do not place tokens
or account passwords in it. `-Apply` additionally requires `-OwnershipHome`
and matching committed-native Observe migration evidence. It creates the
monitor config, escaped PowerShell launcher and desktop shortcut, preserving
backups of replaced files. It refuses an occupied port and stops no process.
Task14 owns the prior dashboard handoff after verifying ownership and that
no old command is running. This installer never attaches the EA or changes
AlgoTrading. An existing shortcut remains unchanged until those gates pass.

The installed shortcut opens `http://127.0.0.1:8780`. To inspect fixtures or
an already provisioned native publication without installing a shortcut:

```powershell
$env:PYTHONPATH = 'src'
& .\.venv\Scripts\python.exe .\scripts\az03_native_monitor.py `
  --root '<bound Common Files directory>' --binding '<local monitor binding JSON>'
```

Rollback is an audited execution-owner migration, not simply restoring the old
shortcut. Preserve native fills, consumed regions and attempts before Python
can regain ownership; never start the legacy Python trader alongside the EA.
Shortcut/config backups provide presentation rollback evidence only.

## Migration (Task 14)

Migration is ownership-only and does not assume any account or
cutover is ready. Ruling:
`docs/handoffs/2026-10-28-az03-native/continuation/task-14-ruling.md`.
Commands: `inspect` (read-only), `prepare` (prepared artifact only),
`apply-observe` (verify broker envelope, fence Python with
`handoff_pending`, write staged handoff). There is no apply-live
command. The EA imports a staged handoff in Observe mode only
(`mt5/Include/AZ03/Migration.mqh`); `committed_native` requires an
explicit user action in MT5 after Observe import succeeds. Refusals:
halted/unknown execution, open positions, pending orders or
amendments, wrong account, expired daily evidence, changed artifact
hash. No halt/ledger file is deleted and no order is closed to force
migration. Live stays DISABLED.

## Release validation (Task 15)

Release certification is `src/az03_native/certificate.py` plus
`scripts/verify_az03_native_release.py` (exit 0 passed, 2 pending,
1 failed). It is read-only and never activates Live. Production activation
evidence installation is still unavailable; a JSON certificate cannot toggle
the current EA. Live stays DISABLED.

The latest Windows verification and remaining work are in
`docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND3.md` and its linked
results. Successful native suites, actual PowerShell scripts in temporary
targets and Edge over actual native fixture telemetry are not real-account
installation, forward observation or a release certificate.

The native EA now records `observe/manifest.json`, `manifest.commit.json`,
`records.jsonl` and an immutable original migration receipt/marker. Collection
requires confirmed exact Observe configuration, owned committed state, actual
`committed_native` migration and current native clock evidence. Missing evidence
reports `observe_collection` waiting; it does not grant Live. Retain original
files across restart; gaps cannot be relabeled continuous coverage.

Task15 remains incomplete: a native broker/symbol trading-day/session
evidence producer (`mt5/Include/AZ03/BrokerSessions.mqh`) and its Python
verifier (`src/az03_native/broker_sessions.py`) now exist in code and are
wired into `certificate.py` (Stage 2, code-review level only), but they
have not been compiled or run on Windows, have no production driver in
the Controller (the writer is driven only by a temporary Windows harness
sketch in the `.mqh` header), and have no permanent native suite case yet
-- so `broker_trading_days` stays pending until that Windows lane exists,
even when raw calendar-day coverage passes. Genuine same-broker observation must cover
at least two complete trading days, a rollover and an accepted setup. A trusted
independent final-review signature, current migration/monitor evidence and
production activation integration remain prerequisites. Real Telegram testing
requires separate permission. Credentials stay local.

## Operator provisioning (Observe-only)

This section is the actual provisioning sequence for an operator on
Windows. It installs validated bytes, provisions service credentials,
stages migration, and runs Observe collection. It never cuts over,
never attaches a chart, never enables AlgoTrading or Live, never
commits migration from a script, never closes an order, never deletes
a halt/ledger file, and never sends a real Telegram message. Every
placeholder below (`<...>`) must be replaced with the operator's own
verified values; the example binding JSON shows placeholder strings
only, clearly marked, and is not a real account.

Correction note (no history rewritten): a round 2 report claimed this
file, `docs/az03-mql5-ea.md`, does not exist. That claim was wrong:
the file exists in the `bd34aee` tree and has existed through the
round 3/round 4 work. The old round 2 reports are left untouched;
this note corrects the record here instead of falsifying them.

Prerequisites, verified before anything is applied:

- The exact terminal binary and data directory: the installer refuses
  unless `<terminal>\terminal64.exe` exists, `<data>\origin.txt`
  names the terminal directory, and the terminal binary hash matches
  the validated controller build provenance.
- The exact binding JSON (server, login, symbol, magic; login/magic
  decimal strings). Example shape only — replace every value:
  `{"server": "<EXAMPLE-SERVER>", "login": "<EXAMPLE-LOGIN>",
  "symbol": "<EXAMPLE-SYMBOL>", "magic": "<EXAMPLE-MAGIC>"}`.
  No token or password goes in this file or on any command line.
- A retained, validated controller build manifest (and, if the
  service is also installed, a services build manifest from the same
  terminal runtime and source closure).

Step 0 — Preview the EA/service installation (changes nothing).
Verification after the step: the output lists one `Planned:` line per
file with its SHA256, and ends `Preview only: no files changed.
Observe; ownership and AlgoTrading unchanged.`

```powershell
& .\scripts\install_az03_native.ps1 `
  -TerminalPath '<terminal>\terminal64.exe' `
  -DataPath '<terminal-data>' `
  -BindingConfig '<local binding JSON>' `
  -BuildManifest '<retained controller build manifest>' `
  -ServiceBuildManifest '<retained services build manifest>'
```

Refuse (stop, do not force) if any planned hash differs from the
retained manifest, if the terminal/data origin check fails, or if
the service and EA source closures differ.

Step 1 — Apply the installation (copies validated bytes only).
Same command with `-Apply`. Verification: every installed file's
hash is re-checked after replacement, replaced originals are kept
under `<data>\.az03-native-backups\`, and the output states no
chart/service attachment and no AlgoTrading change. Installing
files is not attaching the EA: do not attach it to a chart here.

Step 2 — Provision service credentials (operator-typed, never CLI).
Verification after the step: the credentials file exists only under
the exact bound home
`%APPDATA%\MetaQuotes\Terminal\Common\Files\AZ03-Native\<binding SHA256>\`
with an owner-only ACL, and the script printed no token.

```powershell
& .\scripts\configure_az03_native_services.ps1 `
  -ServiceHome '<bound Common Files home>' `
  -Server '<server>' -Login '<login>' -Symbol '<symbol>' -Magic '<magic>' `
  -BotUsername '<bot username>' -ChatRef '<chat reference>'
```

The bot token is prompted securely (`Read-Host -AsSecureString`)
and is never passed as an argument, printed, or stored elsewhere by
this script. The script edits no terminal settings: the operator
must separately confirm MT5 Tools > Options > Expert Advisors >
Allow WebRequest lists exactly the required URLs, and must not add
others. This step provisions credentials only; it does not activate
the service or send anything.

Step 3 — Preview, then install, the read-only monitor (optional,
presentation only). Preview changes nothing; `-Apply` additionally
requires `-OwnershipHome` and matching committed-native Observe
migration evidence, creates the monitor config, escaped launcher
and desktop shortcut, preserves backups, refuses an occupied port,
and stops no process. It never attaches the EA or changes
AlgoTrading. Preview is the same command without `-Apply` (and
without `-OwnershipHome`); apply only after the committed-native
evidence check below passes:

```powershell
& .\scripts\install_az03_native_monitor.ps1 `
  -TelemetryRoot '<bound Common Files directory>' `
  -BindingConfig '<local monitor binding JSON>' `
  -OwnershipHome '<Task14 ownership home>' `
  -Apply
```

Verification: the shortcut opens
`http://127.0.0.1:8780` read-only; closing the browser or stopping
the monitor does not stop the EA or service. Without installing,
a provisioned publication can be inspected with:

```powershell
$env:PYTHONPATH = 'src'
& .\.venv\Scripts\python.exe .\scripts\az03_native_monitor.py `
  --root '<bound Common Files directory>' --binding '<local monitor binding JSON>'
```

Step 4 — Prepare a versioned input proposal (preview first).
Preview is the default and writes nothing; only an explicit
`--write` writes the proposal, and only after MT5 review/confirmation
can it be applied elsewhere. Verification: the printed result shows
the proposal payload SHA256 and version; a `refused: ...` line with
a nonzero exit means the proposal was not written — stop and fix
the input, do not work around the refusal.

```powershell
& .\.venv\Scripts\python.exe .\scripts\prepare_az03_native_input.py `
  --input '<proposal JSON>' --output '<proposal output>'
# After reviewing the preview output, and only then:
& .\.venv\Scripts\python.exe .\scripts\prepare_az03_native_input.py `
  --input '<proposal JSON>' --output '<proposal output>' --write
```

Step 5 — Migrate, Observe-only: inspect, prepare, stage.
There is no apply-live command. Verification after each command is
the printed hash/identity; any `refused: ...` line stops the
sequence.

```powershell
& .\.venv\Scripts\python.exe .\scripts\migrate_az03_native.py inspect `
  --home '<legacy home>' --artifact '<migration artifact>'
& .\.venv\Scripts\python.exe .\scripts\migrate_az03_native.py prepare `
  --home '<legacy home>' --reference '<frozen reference manifest>' `
  --output '<migration artifact>'
& .\.venv\Scripts\python.exe .\scripts\migrate_az03_native.py apply-observe `
  --home '<legacy home>' --artifact '<migration artifact>' `
  --broker '<broker envelope>'
```

`apply-observe` verifies the broker envelope, fences Python with
`handoff_pending`, and writes the staged handoff only. Stop
conditions for this step (refuse, do not force through): halted or
unknown execution, any open position, pending order or amendment,
wrong account, expired daily evidence, or a changed artifact hash.
No halt/ledger file is deleted and no order is closed to force
migration.

Step 6 prerequisite — the bound EA must already be running in Observe
under a separately authorized, reviewed MT5 attachment procedure. Step 1
only copies files; it does not provide that running instance. For a fresh
installation without one, stop before Step 5 (`apply-observe` fences the
legacy owner) and hand off for the operator's explicit Observe attachment.
Do not leave the legacy owner fenced while waiting for an undocumented EA
startup step. This document does not authorize attachment or AlgoTrading.

Step 6 — The user, in MT5 only, imports the staged handoff in
Observe mode and then explicitly confirms `committed_native`.
No script performs this commit. Verification: the EA's own
`migration.commit.json` pair exists with the expected commit
sequence/generation, and the native Observe writer's Gate accepts
the state (its `observe_collection` telemetry component leaves
`waiting` otherwise). If the writer reports waiting, restore the
confirmed clock/config/migration evidence; never backfill coverage.
After the user confirms the commit, Python may mirror it — and
only mirror it — with `finalize-observe`, which stays fail-closed
without journal-bound native proof:

```powershell
& .\.venv\Scripts\python.exe .\scripts\migrate_az03_native.py finalize-observe `
  --home '<legacy home>' --receipt-root '<native root>'
```

Step 7 — Run Observe collection and retain the evidence.
Collection is driven by the Controller Timer (60-second heartbeats
while the account snapshot is connected and complete); shutdown
attempts a `stop` with a fresh broker snapshot and current clock
proof, and absence of either leaves an unclosed session whose
restart interval becomes an explicit `gap` — never a filled
interval. Verification after collection: under the owner's
`observe/` directory, `manifest.json` matches
`manifest.commit.json` (SHA256 of the exact manifest bytes),
`records.jsonl` is newline-terminated with a contiguous chained
sequence, and `migration.receipt.json` plus its marker still carry
the original archived receipt digest (the manifest's permanent
migration identity, unchanged across generations). Retain the
original files across restart; a trailing gap must be resumed,
never relabeled continuous.

Step 8 — Broker session evidence (Windows lane only, still owed).
The native broker/symbol session writer
(`mt5/Include/AZ03/BrokerSessions.mqh`) currently has no production
driver in the Controller: it is driven only by the temporary,
uncommitted harness sketch in its header (compile with
MetaEditor, drive `Configure`/`BeginDay`/`NoteTick`/`AppendDay`
against the bound symbol, then run
`az03_native.broker_sessions.evaluate_broker_sessions` over the
produced `broker_sessions/` directory together with the Observe
root). Until the Windows lane wires a production driver with the
same Gate discipline as the Observe writer — or documents a
harness-only path and its authenticity limit — do not present
broker session output as production-lane evidence, and expect the
certificate's `broker_trading_days` gate to stay pending.

Step 9 — Verify the release evidence (read-only, never activating).
Verification: the script prints the full certificate; exit 0 means
passed, 2 pending, 1 failed. Any failed gate, any identity
mismatch, or any stale evidence means the certificate is not
passed — Live stays DISABLED regardless of what any single adapter
says on its own.

```powershell
$env:PYTHONPATH = 'src;tests;scripts'
& .\.venv\Scripts\python.exe .\scripts\verify_az03_native_release.py `
  --manifest '<release manifest>' --results '<native results>' `
  --observation '<observation bundle>'
```

Stop conditions for the whole sequence (refuse, do not force
through): halt, unclear or unreconciled execution, any open
position/pending order/amendment at migration time, wrong account,
expired evidence (clock proof, daily evidence, or certification
evidence older than its window), a changed artifact hash, a
mismatched binding/build/config/reference/migration identity in
any leg, or any step that would require attaching a chart, enabling
AlgoTrading/Live, sending a real Telegram message, placing an
evaluation/demo order, or mixing demo and evaluation ownership.
When a stop condition fires, preserve all evidence and halt/ledger
files, leave the EA in effective Observe, and resolve the condition
before retrying — never delete, close, or relabel anything to make
the sequence pass.

## Production release-evidence path (DESIGN ONLY — not an activation instruction)

This section is a design document written in ROUND4 Stage 4. It
describes what a verified production release-evidence path would
have to look like WHEN all evidence is complete, so that
`InstallActivationEvidence` can one day be replaced by a verified
path. Nothing in this section activates anything: the production
refusal (`Controller.mqh` `InstallActivationEvidence`,
`release_producer_unavailable`) and the Controller Tester-only
`EffectiveLive` guard are still in force, `live_activation_allowed`
is still exactly `status == "passed"` in
`src/az03_native/certificate.py`, and missing evidence still means
Observe. Do not follow this section as steps to enable Live; it is
the checklist a future, separately approved change would have to
satisfy first, including its own Windows/MT5 verification.

### Required evidence bundle (all of it, on the final frozen source)

1. Full pytest on the final frozen source (the exact tree that ships;
   a re-freeze after any source change invalidates earlier runs).
2. Native suites on the exact post-Task-14 hashes: controller,
   execution, management, services, migration, state, and the other
   suites in the release manifest registry, each with retained
   provenance (nonce, accepted run, isolation/protected-root proof)
   checked by `certificate.py` `_native()` against the release
   manifest's source closure (`build_hash` binds every file hash).
3. Real Observe, same broker, from the native writer: at least 2 full
   server trading days, 1 rollover, 1 accepted setup, with
   `broker_trading_days` verified (see below) — calendar-day
   heartbeats alone never count.
4. Real broker trading-day/session evidence from a production
   driver for `BrokerSessions.mqh` wired with the same Gate
   discipline as the Observe writer (still owed: Step 8 above), run
   through `broker_sessions.evaluate_broker_sessions` against the
   same expected identity and the same certification server epoch
   as the clock gate.
5. A real monitor run (fresh valid snapshot + service status on the
   current migration owner/root/sequence, not last-good data).
6. A real PowerShell installer run (preview, then apply, with
   installed hashes re-checked and originals kept).
7. A real Telegram send only with separate permission. Telegram and
   installer runs are out-of-band release-record checks, not gates
   implemented by `certify()`. Certificate exit 0 does not prove either
   one. Retain actual results separately; without Telegram permission,
   mark NOT RUN and make no end-to-end notification claim.
8. User-only MT5 `committed_native` confirmation after Observe
   import (no script commits it; `finalize-observe` only mirrors an
   existing MT5 commit and stays fail-closed without journal-bound
   native proof).
9. A trusted signed final review (see below), over the exact frozen
   closure and the exact retained target artifact hash.

### How each piece is verified (adapter / gate / hash / identity leg)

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
- Final review: `observe.py` `evaluate_review()` (see below).
- Certification time: `certify()` derives certification UTC from
  its own `now` argument or system UTC — never from the bundle.
  A bundle `now_utc` that differs from certification UTC fails the
  calendar gate (`caller now_utc differs from actual certification
  UTC`), and the certificate now records the certification UTC
  actually used (`certification_utc`, Stage 4 F2). The production
  verify script (`scripts/verify_az03_native_release.py`) passes no
  `now`, so production certification time is system UTC; any
  invocation passing an explicit `now` must be treated as a
  test/deterministic run, and its `certification_utc` must be
  audited against wall clock.

### Who signs what, and with which key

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
- Provisioning ceremony (still owed, production step): authenticate
  the reviewer identity and the public-key fingerprint through a
  channel independent of the evidence bundle; record that trust
  decision in a separate reviewed change; pin key + identity in
  reviewed verifier source; never commit a private key, and never
  provision a test-fixture key (in particular never `fixture-key-1`,
  whose private bytes are literally in
  `tests/test_az03_native_observe.py`). The private key stays with
  the reviewer and is never placed in the repo or any bundle.
- Rotation / revocation (design, not yet exercised): removing a pin
  from reviewed verifier source makes reviews under that key fail
  on the next certification run with the new verifier, because the
  key is no longer pinned. Two limits are open design points, not
  solved by the current code: (a) the Python verifier source is NOT
  part of the native source closure (`build_hash` covers
  `mt5/**` + installer scripts only), so a stale verifier copy
  with an old pin would still accept old reviews — the release
  record for any future activation must therefore also record the
  verifier source hash and the Windows lane must verify it before
  trusting a certificate; (b) there is no review expiry window,
  generation, or revocation list — a review's date is only checked
  not to be in the future, so an old review over an unchanged
  closure and target still passes, and revocation works only by pin
  removal plus re-certification with the new verifier. If a future
  design adds a review validity window or a revocation list, it
  must be a reviewed schema decision, not a unilateral verifier
  change, because the review schema is strict (unknown fields are
  rejected).

### Verifier-source trust record (future activation design; not implemented)

The native build hash does not cover Python verification. The future,
separately reviewed activation design must retain an out-of-band record
with `verifier_files` (relative path, exact byte SHA256 and size) and
`verifier_source_sha256`. Scope: every `.py` under `src/az03_native/`,
`scripts/verify_az03_native_release.py`,
`contracts/az03-native-v1.schema.json`, and `pyproject.toml`.
The aggregate uses the existing native-closure convention: SHA256 of UTF-8
`path=sha256` rows sorted by relative POSIX path and joined with LF, without
a trailing LF. Do not normalize source bytes. Retain interpreter and
installed dependency versions separately; the source digest does not pin
runtime packages. Reviewer key pins are included through `observe.py`.

The Windows release lane must recompute the complete file map and aggregate
before certification and again before consuming its result, compare them
with an independently approved current verifier-source pin, and bind the
certificate bytes/hash to that record. A hash supplied only by the same
untrusted bundle is not a trust anchor. Removal of a reviewer pin requires
an updated approved verifier pin and a fresh certification; an old verifier
must refuse at that independent comparison even if its own review passes.

No current CLI, certificate schema or native activation reader implements
this record or the independent verifier pin. Do not add these fields to a
strict current manifest and assume they are checked. Review max-age and
revocation distribution remain an explicit activation-design blocker:
current review signatures have no expiry. A separately approved policy and
Windows tests must settle these before activation code is implemented.

### Exact replacement condition for InstallActivationEvidence

In order, with failure at any step meaning Observe is retained and
no activation evidence is installed:

1. The evidence bundle above is complete on the final frozen
   source, and `verify_az03_native_release.py` exits 0
   (`certificate["status"] == "passed"`, hence
   `live_activation_allowed` true). Exit 2 (pending) or 1 (failed)
   stops the sequence.
2. The release reviewer also checks the out-of-band installer record,
   the Telegram result/permission disposition, and the verifier-source
   trust record in the preceding section. These are not inferred from certificate exit 0.
   A separate explicit activation check
   (`observe.py` `request_activation()`) passes: exact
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
   is verified, any activation attempt in production still
   refuses with `release_producer_unavailable` and effective mode
   stays Observe.
4. Failure mode at every step is fail-closed: refusal, Observe
   retained, no order, no cutover, no migration commit, no deletion
   of halt/ledger records, no relabelling of evidence. A passed
   certificate alone never activates Live; the operator's explicit
   activation step and the native guard change are both still
   required.

Release certification is still pending. Live stays disabled.

