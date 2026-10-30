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

## Companion delivery mode (2026-10-30)

`AZ03Network` defaults to `InpDeliveryMode=AZ_DELIVERY_DISABLED`.
When separately authorized to start the companion for clock/calendar, keep
that input disabled and supply the exact binding plus the existing bound
`az03-services.config` and committed `clockmap.bin`. No Telegram provisioning
is required. The three clock/calendar HTTPS hosts remain required:
`https://www.cloudflare.com`, `https://www.google.com` and
`https://nfs.faireconomy.media`.

Disabled startup does not configure `api.telegram.org`, configure a Telegram
session, read/reload credentials or initialize a delivery baseline. Disabled
steps do not claim, deliver or acknowledge events. Local telemetry/outbox
creation continues; retained outbox and delivery files remain untouched.
A credentials-file change or restart cannot enable delivery. Committed
`service.status.json` keeps schema1 and adds `delivery_mode="disabled"` with
`outbox="disabled"`; this is display status, never an event acknowledgment.
The `az03-service-v1` wire and service checkpoint schema remain unchanged.

Telegram requires separate permission, operator provisioning and an explicit
service restart with `InpDeliveryMode=AZ_DELIVERY_TELEGRAM`. Binding/credentials,
durable baseline, retries and uncertain-attempt recovery retain their guards.
Existing baseline rules still govern old events; enabling delivery does not
promise replay of notifications accumulated while disabled. Each service step
performs at most one bounded HTTP request. This delivery change does not certify
the broker clock, renew an expired map or authorize service attachment/Live.
Changed source/binaries require fresh provenance; retained baseline proofs
remain historical evidence, not verification of this change.

## Initial-capital risk policy (2026-10-30)

Current implementation/verification and the explicitly expired bound proposal:
[ROUND11 checkpoint](handoffs/2026-10-28-az03-native/continuation/round11-risk-clock-provisioning.md).

The user's corrected native policy is **1% of original USD100,000 = USD1,000
planned entry-to-SL price loss per new position**, independent of current
equity. Native conversion and lot-step flooring determine volume; broker volume
limits can reduce achievable risk. Commission, future financing and deviation
reserves are additional. Daily3%, total floor90,000, buffer200, aggregate
exposure and margin checks still refuse an unaffordable entry. Original risk,
SL and TP of existing positions are retained. Archived USD100 evidence and the
legacy Python bot are not rewritten by this native policy change.

This policy is source configuration, not permission to activate Live. Changed
native bytes require fresh accepted compilation/runtime evidence before update.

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

### Explicit clock extension

Use action `clock_extension` for a reviewed forward extension of an already
confirmed clock map. It requires requested Observe, a complete flat account,
no pending orders, no state-owned positions and no unresolved entry or manual
amendment. Prepare the proposal with `confirmed: false`; select its filename
in the MT5 local evidence field, Review, inspect the evidence, then Confirm
within60seconds. Encoding a file does not apply it.

Keep configuration ID/version, build/reference, economics, anchor and BE policy
identical. Keep the original map envelope, ID/version and every historical row
byte-identical. Append explicit, independently evidenced broker intervals and,
when needed, dated New York intervals; change the evidence ID. Both server and
UTC ranges must advance without overlap or backtracking. An unverified gap,
including a repeated broker wall-clock interval at fall-back, stays uncovered.
Never extend a broker offset using the New York DST calendar alone.

The transaction validates the retained feed/strategy checkpoints before commit.
Consumed regions, attempts, source cursor and collection identity survive.
The service sequence floor remains in force; the companion must publish newer
evidence bound to the complete new map before clock readiness returns. An old
service publication does not renew the clock. A rejected proposal leaves the
previous checkpoint intact.

Clock-only maintenance may retain an expired, unchanged economics policy so
simultaneous clock/cost expiry does not deadlock recovery. This does not renew
costs or permit entry. After restoring mapping, refresh costs separately with
an ordinary configuration proposal; that proposal must preserve the full map.
Historical correction of a consumed interval requires separate reconciliation,
not this action.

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
`handoff_pending`, write staged handoff). Since ROUND6 Stage 4,
`apply-observe` additionally requires a fresh `--observe-startup`
attestation that the bound EA is already running in Observe under
the "Observe startup self-attach procedure" below, and refuses
before fencing anything without one. There is no apply-live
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
`docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND7.md` and its linked
results. Successful native suites, actual PowerShell scripts in temporary
targets and Edge over actual native fixture telemetry are not real-account
installation, forward observation or a release certificate.

The native EA now records `observe/manifest.json`, `manifest.commit.json`,
`records.jsonl` and an immutable original migration receipt/marker. Collection
requires confirmed exact Observe configuration, owned committed state, actual
`committed_native` migration and current native clock evidence. Missing evidence
reports `observe_collection` waiting; it does not grant Live. Retain original
files across restart; gaps cannot be relabeled continuous coverage.

Task15 remains incomplete. The native broker/symbol session writer,
Controller-driven `BrokerSessionsDriver.mqh`, and Python verifier are
implemented. The permanent Windows `broker_sessions` suite checks the writer
and driver using synthetic fixtures; those tests do not establish real
broker trading-day coverage. The driver samples distinct valid symbol quotes
from broker snapshots; Timer/server-clock progress alone is never activity.
The `broker_trading_days` gate still requires genuine same-broker observation covering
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

For a verified portable terminal whose actual MT5 data directory equals the
directory containing the explicit `terminal64.exe`, add `-PortableData`.
Portable installations normally have no `origin.txt`; this flag permits that
absence only at the exact terminal directory. A separate data directory or a
contradicting existing `origin.txt` is still refused. Without the flag, the
normal origin check remains mandatory. Never create a substitute origin file.

Refuse (stop, do not force) if any planned hash differs from the
retained manifest, if the terminal/data origin check fails, or if
the service and EA source closures differ.

Step 1 — Apply the installation (copies validated bytes only).
Same command with `-Apply`. Verification: every installed file's
hash is re-checked after replacement, replaced originals are kept
under `<data>\.az03-native-backups\`, and the output states no
chart/service attachment and no AlgoTrading change. Installing
files is not attaching the EA: do not attach it to a chart here.

Step 2 — Optional Telegram provisioning, only with separate permission
(operator-typed, never CLI). Skip this step for clock/calendar with
`InpDeliveryMode=AZ_DELIVERY_DISABLED`; no token or Telegram URL is needed.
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
  --broker '<broker envelope>' `
  --observe-startup '<startup attestation JSON>'
```

`apply-observe` verifies the broker envelope, fences Python with
`handoff_pending`, and writes the staged handoff only. Stop
conditions for this step (refuse, do not force through): halted or
unknown execution, any open position, pending order or amendment,
wrong account, expired daily evidence, or a changed artifact hash.
No halt/ledger file is deleted and no order is closed to force
migration. On a fresh install, do not run `apply-observe` until the
Observe startup self-attach procedure below has been completed and
its attestation file exists: since ROUND6 Stage 4, `apply-observe`
refuses before fencing anything when that attestation is missing,
stale (older than 1 hour), ambiguous, or bound to a different
binding. A refusal that names the startup procedure is the fence
working, not an error to work around.

## Observe startup self-attach procedure (fresh install)

This section is the separately reviewed Observe startup procedure
referenced by Step 6. It covers ONLY the operator manually attaching
the already-installed Observe EA to its bound chart, verifying it is
running in Observe, and only then running `apply-observe`. No script
in this repository attaches the EA, changes AlgoTrading, commits a
migration, or sends anything: every attach step below is a manual
MT5 action by the operator, and every later step (import,
`committed_native`) remains a manual MT5 action by the user, as in
Step 6. If any verification check below fails, stop and resolve it
before writing the attestation; never write an attestation for an
EA that is not verified running.

Prerequisites, verified before the attach (in this order):

- Steps 0–1 are done: the exact terminal binary and data directory
  are verified, and the validated EA files are installed
  (`MQL5\Experts\AZ03.ex5`, `AZ03.mq5`, `AZ03Build.mqh`, and the
  `AZ03\` includes) with hashes re-checked after installation.
  Installing files is not attaching the EA.
- Step 5 `inspect` and `prepare` are done (not `apply-observe`):
  the migration artifact exists, its hash is the printed hash, and
  its binding is the exact binding below. The artifact is the
  reviewed Observe import package for this attach.
- The confirmed configuration, build, reference, and migration
  identity are known and agree in every leg: binding
  (server/login/symbol/magic, login/magic as decimal strings),
  build hash, frozen reference hash
  (`84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`),
  and the prepared artifact hash. Any mismatch between legs stops
  the procedure before the attach.
- The operator is logged in to the exact account/server named by
  the binding, on a NAS100 chart. The EA itself refuses any other
  chart or binding at startup (`INIT_FAILED` when the chart is
  not NAS100, when the bound server/login do not match the logged
  account, or when the login is not a decimal string).

Exact operator steps, in order:

1. **Stop point.** Confirm the legacy home is NOT yet fenced:
   its `config.json` does not name `handoff_pending` and no
   `migration-handoff.json` exists for this artifact. If it is
   already fenced, do not re-run this procedure to "fix" it: the
   fence is a durable state, and an interrupted fence is resumed
   only by re-running `apply-observe` with a fresh attestation
   for the already-running EA (kind `running_ea_migration`
   below), never by deleting the handoff or the halt/ledger files.
   ROUND8 Stage 2 (e) asymmetry, stated in words: a
   `fresh_install_self_attach` attestation is valid only for a
   home that is not yet fenced; an already-fenced home resumes
   only with `running_ea_migration`. `running_ea_migration`
   is also the kind for a first fence of an already-running EA
   whose home is not yet fenced. `apply_observe` enforces the
   fresh-on-fenced refusal before fencing; it does not refuse a
   running attestation on an unfenced home, because fence state
   alone cannot distinguish a first fence from a resume for a
   running EA.
2. **Self-attach Observe.** In MT5 only, attach the installed
   AZ03 EA to the bound NAS100 chart (Navigator > Expert Advisors
   > AZ03, onto the chart). Set the EA inputs exactly to the
   binding: `BoundServer` to the exact server, `BoundLogin` to
   the exact login string, and `AZ03Magic` to the exact magic
   string -- do not leave the magic input at its default unless
   that default is the binding's magic. Do not attach the EA to
   any other chart, symbol, or account, and do not attach any
   other EA or service in this step.
3. **Verification checks after attach (all must pass).** The
   Experts/Journal logs show EA startup success and no
   `INIT_FAILED`; the EA Panel/health shows effective Observe
   (never Live, never an entry request); the EA's owner is held
   for the bound directory; the account snapshot is connected and
   complete and its binding equals the artifact binding; there
   is no open position, pending order, or amendment, and no halt
   or unclear execution. Note what "running" means here and what
   it does not: the EA is attached, its Timer is alive, and it
   reports Observe -- but the native Observe writer stays
   `waiting` until Step 6 import and `committed_native`, because
   collection requires `committed_native` migration. No Observe
   records are expected yet, and their absence at this point is
   not a failure and must never be backfilled.
4. **Write the startup attestation, only now.** After step 3
   passes, write a local JSON file (kept with the migration
   evidence, never inside a bundle) with exactly these fields,
   no others, for the bound EA:

   ```json
   {
     "schema": "az03-observe-startup-v1",
     "binding": {"server": "<SERVER>", "login": "<LOGIN>", "symbol": "NAS100", "magic": "<MAGIC>"},
     "mode": "Observe",
     "observe_running": true,
     "startup_kind": "fresh_install_self_attach",
     "confirmed_utc": "<UTC time the step-3 checks passed, ISO 8601 with timezone>",
     "procedure_ref": "docs/az03-mql5-ea.md: Observe startup self-attach procedure"
   }
   ```

   For an already-running EA migration (no fresh install, no
   re-attach), the same file is used with
   `"startup_kind": "running_ea_migration"` and the same step-3
   checks re-run and re-confirmed at the time written in
   `confirmed_utc`; a re-attach is not performed to satisfy the
   fence. The attestation is an operator statement, in the same
   sense as the broker envelope: an offline script cannot query
   MT5, so the fence proves a fresh, binding-bound attestation
   naming this procedure was supplied -- it does not by itself
   prove MT5 liveness, and the native import/commit gates in
   Step 6 still apply. A stale attestation (older than 1 hour at
   `apply-observe` time) refuses: re-run the step-3 checks and
   write a fresh attestation instead of reusing the old file.
   ROUND8 Stage 2 (a) activation-reader note (not a CLI-wiring
   note): a certificate stamped `review_max_age_days=None` is
   refused by the activation reader (`check_activation_inputs`)
   even though `certify()` can stamp `None` for test/
   deterministic callers. The production verify CLI passes no
   `review_max_age_days`, so production certificates stamp
   exactly 90 days and pass that reader check. A `None`-stamped
   certificate is auditable but must never be presented as
   activation evidence.
5. **Then import, then user-only commit.** Only with the
   attestation file in hand, run Step 5 `apply-observe` with
   `--observe-startup '<startup attestation JSON>'`. Then
   proceed to Step 6: the user, in MT5 only, imports the staged
   handoff in Observe mode and then explicitly confirms
   `committed_native`. No script performs that commit, and
   `finalize-observe` only mirrors it afterwards.

Stop conditions for this procedure (refuse, keep everything, stay
in Observe): halt, unclear or unreconciled execution, any open
position/pending order/amendment, wrong account/server/symbol/
magic, expired evidence (clock proof, daily evidence, or a
startup attestation older than 1 hour), a changed artifact or
installed-file hash, any binding/build/config/reference/
migration identity mismatch, an `INIT_FAILED` or non-Observe
Panel state, anything needing a chart attach beyond this one
approved Observe attach, anything needing an AlgoTrading or Live
change, anything needing a Telegram send, any evaluation or demo
order, or any demo/evaluation ownership mixing. When a stop
condition fires, preserve all evidence and halt/ledger files,
leave the EA in effective Observe (or, if it was never attached,
leave the legacy home unfenced), and resolve the condition before
retrying -- never delete, close, or relabel anything to make the
sequence pass, and never enable AlgoTrading or Live as part of
this procedure to force a running EA: if the EA does not run,
stop; any AlgoTrading change is a separate operator authorization
outside this section, not a step of it.

Step 6 prerequisite — the bound EA must already be running in Observe
under the procedure above. Step 1 only copies files; it does not
provide that running instance. For a fresh installation without one,
stop before Step 5 `apply-observe` (the fence refuses without a
fresh attestation, and the legacy owner stays unfenced) and complete
the Observe startup self-attach procedure above. Do not leave the
legacy owner fenced while waiting for an undocumented EA startup
step. The installer and the migration script never attach the EA
and never change AlgoTrading; the only attach this document
authorizes is the manual Observe attach in that procedure.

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

Step 8 — Collect real broker session evidence (forward coverage still owed).
The Controller Timer invokes `BrokerSessionsDriver.mqh` after the Observe
writer under ownership, exact configuration/build/reference, committed migration
identity and current clock gates. It queries the bound symbol's sessions and
records only fresh, bound, distinct quotes at their actual quote timestamps.
Missing quotes permit rollover with zero activity; they never become synthetic
Timer ticks. A quote from the previous server day cannot populate the next day.
The explicit `NoteTick` seam is not wired in Controller.Tick.

Retain the original `broker_sessions/` manifest, commit marker and records.
Run `az03_native.broker_sessions.evaluate_broker_sessions` against that directory
and the same Observe identity/server epoch. Collect at least two full broker
trading days plus a rollover and an accepted setup. Native fixture success
cannot substitute for this evidence. Overnight finalization, restart gaps and
missing session-edge activity may refuse coverage; preserve the refusal and
extend observation rather than relaxing the adapter's bounds.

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
any leg, or any step beyond the one approved Observe attach that would require attaching a chart, enabling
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
   discipline as the Observe writer (implemented; real collection still owed: Step 8 above), run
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
   Correction (ROUND6 Stage 3, explicit): any older description
   calling Telegram a certificate gate was a documentation error.
   It is corrected here and in the `certificate.py` module docstring:
   there is no Telegram gate and no installer gate in
   `certificate.py`, no Telegram/installer field was added to the
   strict current schema, and `certify()` exit 0 must never be
   presented as proving a Telegram send or an installer run. Those
   records are checked separately by the release reviewer (see the
   replacement condition, step 2).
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
- Provisioning ceremony (USER ceremony, not code — exact steps and
  stop conditions are in the next section). Until that ceremony is
  completed, the production pin stays EMPTY and every review fails
  closed. Never commit a private key, and never provision a
  test-fixture key (in particular never `fixture-key-1`, whose
  private bytes are literally in
  `tests/test_az03_native_observe.py`). The private key stays with
  the reviewer and is never placed in the repo or any bundle.
- Review max-age and revocation (ROUND6 Stage 3, implemented in
  code, not design-only): `observe.py` `evaluate_review()` now
  FAILS (not merely flags pending) a review older than
  `REVIEW_MAX_AGE_DAYS` = 90 days at certification date, and FAILS
  a review whose `key_id` is in the caller-supplied
  `revoked_key_ids`, even if the signature verifies and the key is
  still pinned in that verifier copy. `certify()` supplies the
  90-day default, so the production certification path enforces
  it; passing `max_age_days=None` disables the age rule only for
  test/deterministic callers. Pin removal remains the durable
  revocation: a key absent from `TRUSTED_REVIEW_KEYS` fails at the
  pin check regardless of any revocation list. A stale verifier
  copy that still contains a removed pin is detectable only by
  the trust-record hash check below — `evaluate_review()` alone
  cannot know that its own source copy is stale. No field is added
  to the strict review schema by this policy (unknown fields are
  still rejected); the policy is a verifier-side parameter, not a
  signed review field.

### Verifier-source trust record (ROUND6 Stage 3: implemented in code)

The native build hash does not cover Python verification, so the
verifier source itself is now checked by
`src/az03_native/trust_record.py`, without adding any field to the
strict current release schema and without adding a Telegram or
installer gate to `certificate.py`:

- Record format (`az03-verifier-trust-record-v1`, strict field set
  only): `verifier_files` (relative POSIX path, exact byte SHA256
  and size for every file in scope) and `verifier_source_sha256`.
  Scope: every `.py` under `src/az03_native/`,
  `scripts/verify_az03_native_release.py`,
  `contracts/az03-native-v1.schema.json`,
  `contracts/az03-verifier-dependencies.json`, and `pyproject.toml`.
  The aggregate uses the existing native-closure convention: SHA256
  of UTF-8 `path=sha256` rows sorted by relative POSIX path and
  joined with LF, without a trailing LF. Do not normalize source
  bytes. Reviewer key pins are included through `observe.py`
  itself, so a pin change changes that file's hash and therefore
  the aggregate; the record also carries the sorted
  `review_key_ids` pinned by that source, as a cross-check, never
  as a source of trust (the record contains no key, private key,
  or signature).
- Checking lane: `verify_trust_record()` recomputes the complete
  file map from a verifier tree supplied by the operator and
  refuses on any missing, extra, hash-mismatched, or
  size-mismatched file, on any aggregate mismatch, on any
  `review_key_ids` mismatch with the imported verifier source's
  pin, and on any unknown record field (including any key/flag
  field a bundle might try to inject). When an approved hash is
  supplied, recorded, recomputed, and approved hashes must all be
  identical. A hash supplied only by the same untrusted bundle is
  not a trust anchor: the record must be obtained through an
  independent channel (see ceremony below), and a record that
  merely agrees with a stale verifier copy is not current
  approval — the current approved record retires superseded ones.
- Dependency pinning (fail-closed refusal, not a warning):
  `contracts/az03-verifier-dependencies.json` pins the verifier's
  only third-party import, `cryptography`, to an exact version
  (`==50.0.2`, the version installed in the reviewed Linux venv;
  declared as `cryptography>=43` in `pyproject.toml`). The lock
  file is itself inside the verifier scope, so changing the pin
  changes the verifier source hash and requires a new approved
  trust record. `check_verifier_dependencies()` refuses on a
  missing, unknown, or version-mismatched package, because a
  different cryptography build could change Ed25519 verification
  behaviour. The Windows lane must install exactly the pinned
  version before an activation trust check, or the check refuses.
  Other `pyproject.toml` dependencies are not imported by the
  verifier path; if verifier code ever imports a new package, the
  lock must be updated in a reviewed change.
  ROUND8 Stage 2 (d) lock-vs-import audit note: the audit
  (`trust_record.audit_verifier_dependencies`, AST scan of the
  verifier scope against `contracts/az03-verifier-dependencies.json`)
  is a reviewed-change-time check, not a runtime activation gate:
  any verifier change that adds a third-party import must update
  the lock in the same reviewed change, or the audit test on the
  real tree fails. The trust record must only be approved after
  running that audit on the final frozen tree. This is a process
  control, not a runtime gate — it is deliberately not wired into
  `check_activation_inputs()`, so a trust record approved without
  running the audit would not be caught by the activation gate
  itself (see the ROUND8 Stage 5 ceremony checklist for the
  required evidence). A future runtime tripwire in the production
  verify-CLI trust path is a recommendation only, not present
  code.
- Activation reader: `check_activation_inputs()` accepts ONLY the
  output of `certify()` (status `passed` with
  `live_activation_allowed` exactly True — a truthy bundle flag
  is not accepted) plus a trust record that passes the check
  above plus the dependency lock check (a missing lock refuses).
  It reads no environment variable, bundle field, caller flag, or
  bundle-supplied key as trust. `scripts/verify_az03_native_release.py`
  exposes this as `--trust-record` / `--verifier-root` /
  `--approved-verifier-source-sha256` / `--dependency-lock` /
  `--revoked-review-key-id`: with a trust record supplied, a
  trust/dependency/approved-hash failure turns an otherwise
  passed certificate into exit 1 and the printed JSON carries
  the trust check under `activation_trust`; without a trust
  record, the script checks the certificate ONLY and says so
  explicitly (`activation_trust: not_checked`) — exit 0 then does
  NOT establish verifier-source trust. Passing this gate still
  does NOT activate Live: `request_activation()` (explicit
  operator action + confirmation + capability binding) and the
  native Controller guard change are still required, and the
  native guard still refuses production Live on its own.
  In trust mode, `--verifier-root` must resolve to the checkout executing
  this CLI. A separate approved tree cannot attest stale executing code;
  a different root refuses before certificate or trust evaluation.
- The Windows release lane must recompute the complete file map
  and aggregate before certification and again before consuming
  its result, compare them with the independently approved
  current verifier-source pin, and bind the certificate bytes/hash
  to that record. Removal of a reviewer pin requires an updated
  approved verifier pin (new trust record) and a fresh
  certification; an old verifier must refuse at that independent
  comparison even if its own review passes. Do not add trust
  fields to a strict current manifest and assume they are checked
  — the trust record is a separate out-of-band record, by design.

### Trusted review-key provisioning ceremony (USER ceremony, not code)

This ceremony is performed by the user/operator and the reviewer,
not by any script. No step may be skipped, and any stop condition
stops the ceremony: do not pin, do not certify for activation, and
do not proceed to the replacement condition until it is resolved
and re-verified from the failing step.

1. Reviewer identity, independently: the operator confirms the
   reviewer's real identity through a channel independent of the
   evidence bundle (for example, a previously established contact
   channel, not a file inside the bundle and not a message that
   arrived with the bundle). Stop if the identity cannot be
   confirmed independently, or if the only identity evidence is
   bundle-supplied.
2. Public-key fingerprint, independently: the reviewer provides
   their Ed25519 public key (raw 32 bytes, encoded as agreed) and
   its fingerprint through a channel independent of step 1's
   bundle and, where possible, independent of the channel used in
   step 1 (a second channel). The operator records the fingerprint
   exactly as received, without trusting any fingerprint that
   appears inside a review, bundle, or certificate. Stop if the
   fingerprint differs between channels, if only one channel
   can be used and it is the bundle channel, or if a private key
   is offered or received at any point (a private key must never
   be committed, emailed as trust, or placed in the repo).
3. Recorded trust decision: the operator writes down, outside the
   bundle, the decision being made — reviewer identity, key id to
   be used, fingerprint, date, and the exact verifier source the
   pin will go into — and gets it reviewed as a separate change.
   Stop if the decision is not written down, or if it names a
   test-fixture key (in particular `fixture-key-1`), a key whose
   private half is known to anyone other than the reviewer, or a
   key id already used for a different reviewer.
4. Pin into reviewed verifier source: the key id, reviewer
   identity, and raw public key are added to
   `observe.py` `TRUSTED_REVIEW_KEYS` in a reviewed source change
   (no other guard, schema, or strategy change in the same change
   if it can be avoided). The production pin stays EMPTY until
   this reviewed change lands. Stop if the change touches any
   guard, if it pins anything other than the step-2 key, or if
   the pinned public key does not match the step-2 fingerprint.
5. Independent verification of the pin by a second channel: a
   second party (or the operator via a second independent channel)
   recomputes the pinned key's fingerprint from the landed
   verifier source, compares it with the step-2 fingerprint, and
   builds a fresh trust record with `build_trust_record()` over
   the final frozen verifier tree, obtaining
   `verifier_source_sha256`. That record becomes the current
   approved record only after this second-channel comparison
   passes. Stop if the fingerprint differs, if the trust record
   was built from a different tree than the landed source, or if
   the record is taken from a bundle instead of being built and
   verified independently.
6. Fresh certification only: only after steps 1–5 pass may a
   certificate be produced for activation purposes, with the
   review signed by the newly pinned key, dated within 90 days
   of certification, and checked with the current approved trust
   record (`verify_az03_native_release.py --trust-record ...`).
   A certificate produced before the ceremony, or with an older
   trust record, does not become valid retroactively.
7. Revocation procedure: to revoke, either (a) supply the key id
   to the certification caller as a revoked key
   (`--revoked-review-key-id`, or `revoked_key_ids` to
   `evaluate_review`/`certify`) for immediate refusal even if the
   key is still pinned, and then (b) remove the pin from reviewed
   verifier source, issue a new approved trust record for the
   new source, and re-certify. After (b), the old verifier copy
   (still containing the removed pin) must fail the trust-record
   check against the new record — verify this explicitly by
   running the old verifier tree against the new record and
   confirming refusal, before relying on revocation. Stop if
   that stale-copy refusal cannot be demonstrated, or if any
   activation step proceeds on a certificate produced by the
   revoked key after revocation was decided.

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

## ROUND8 Stage 5 — Trust ceremony checklist (PREPARE, do NOT perform)

This section is a preparation checklist only. It does not perform
the ceremony, does not pin any key, and does not change any guard.
The production trust pin stays EMPTY (`observe.py`
`TRUSTED_REVIEW_KEYS = MappingProxyType({})`) until the real
ceremony below is completed, reviewed, and landed as a reviewed
source change. No fixture/test key — in particular never
`fixture-key-1`, whose private bytes are in test files — may be
created, pinned, or used to pass any gate. If any stop condition
below fires, stop, do not pin, do not certify for activation, and
do not proceed to the replacement condition until the condition
is resolved and re-verified from the failing step.

### C1. Reviewer identity, verified via an independent channel

- Step: the operator confirms the reviewer's real identity
  through a channel independent of the evidence bundle — for
  example a previously established contact channel, not a file
  inside the bundle and not a message that arrived with the
  bundle.
- Stop if: the identity cannot be confirmed independently, or
  the only identity evidence is bundle-supplied.
- Evidence the Windows lane / operator must return: the
  independent channel used, the date/time of confirmation, and
  the reviewer identity exactly as confirmed — recorded outside
  the bundle. No bundle-supplied identity statement counts.

### C2. Second-channel fingerprint verification

- Step: the reviewer provides their Ed25519 public key (raw
  32 bytes, encoded as agreed) and its fingerprint through a
  channel independent of the bundle and, where possible,
  independent of the channel used in C1 (a second channel).
  The operator records the fingerprint exactly as received,
  without trusting any fingerprint that appears inside a
  review, bundle, or certificate.
- Stop if: the fingerprint differs between channels, only one
  channel can be used and it is the bundle channel, or a
  private key is offered or received at any point. A private
  key must never be committed, emailed as trust, or placed in
  the repo. The private key stays with the reviewer only.
- Evidence to return: both channels used, the fingerprint as
  received on each channel, and confirmation that no private
  key was transmitted. A mismatch is a stop, not a
  "use the newer one" decision.

### C3. Recorded trust decision OUTSIDE the bundle

- Step: the operator writes down, outside the bundle, the
  decision being made — reviewer identity, key id to be used,
  fingerprint, date, and the exact verifier source the pin
  will go into — and gets it reviewed as a separate change.
- Stop if: the decision is not written down, it names a
  test-fixture key (in particular `fixture-key-1`), a key
  whose private half is known to anyone other than the
  reviewer, or a key id already used for a different
  reviewer.
- Evidence to return: the out-of-bundle decision record
  (location/reference, date, reviewer, key id, fingerprint,
  verifier source) and its separate review record.

### C4. Pin into reviewed verifier source

- Step: the key id, reviewer identity, and raw public key
  are added to `observe.py` `TRUSTED_REVIEW_KEYS` in a reviewed
  source change (no other guard, schema, or strategy change
  in the same change if it can be avoided). The production
  pin stays EMPTY until this reviewed change lands.
- Stop if: the change touches any guard, it pins anything
  other than the C2 key, or the pinned public key does not
  match the C2 fingerprint.
- Evidence to return: the reviewed change reference, the
  diff confined to the pin, and the fingerprint recomputed
  from the landed source matching C2.

### C5. Second-channel pin verification + fresh trust record over the FINAL FROZEN tree only

- Step: a second party (or the operator via a second
  independent channel) recomputes the pinned key's
  fingerprint from the landed verifier source, compares it
  with the C2 fingerprint, and builds a fresh trust record
  with `build_trust_record()` over the final frozen verifier
  tree, obtaining `verifier_source_sha256`. That record
  becomes the current approved record only after this
  second-channel comparison passes. The record's scope is
  every `.py` under `src/az03_native/`,
  `scripts/verify_az03_native_release.py`,
  `contracts/az03-native-v1.schema.json`,
  `contracts/az03-verifier-dependencies.json`, and
  `pyproject.toml`; it carries file SHA256/size per file,
  the aggregate, and the sorted `review_key_ids` as a
  cross-check only — never as a source of trust, and it
  contains no key, private key, or signature.
- Never over a development tree: a trust record built over
  any tree other than the final frozen tree that will ship
  is not the approved record. Any source change after the
  record is built — including a pin change, a lock change,
  or any verifier file change — invalidates it and requires
  a new record over the new frozen tree. A record taken
  from a bundle instead of being built and verified
  independently is not approval.
- Stop if: the fingerprint differs, the trust record was
  built from a different tree than the landed source, the
  record is bundle-supplied, or the tree changed after the
  record was built.
- Evidence to return: the frozen-tree identifier/hash, the
  second-channel fingerprint comparison result, the fresh
  `verifier_source_sha256`, the full file map, and the
  independent channel by which the approved record was
  obtained. An approved verifier-source hash obtained
  independently (not from the bundle alone) must be recorded,
  recomputed, and approved as identical — all three, per
  `verify_trust_record()`.

### C6. Dependency pin and lock-vs-import audit before approval

- Dependency: the verifier's only third-party import is
  `cryptography`, pinned `==50.0.2` in
  `contracts/az03-verifier-dependencies.json` (declared as
  `cryptography>=43` in `pyproject.toml`). The Windows lane
  must install exactly the pinned version before an
  activation trust check, or the check refuses. The lock
  file is inside the verifier scope, so changing the pin
  changes the verifier source hash and requires a new
  approved trust record.
- Audit (ROUND8 Stage 2 (d), reviewed-change-time check):
  run `trust_record.audit_verifier_dependencies()` /
  the audit test on the real (final frozen) tree, not on a
  fixture tree, and confirm the AST scan finds exactly
  `["cryptography"]` and the lock audit passes. The trust
  record must only be approved after running this audit.
  This is a process control, not a runtime gate: it is
  deliberately not wired into `check_activation_inputs()`,
  so approving a record without running the audit would
  not be caught by the activation gate itself. The
  `check_verifier_dependencies()` runtime check only
  verifies that locked packages are installed at pinned
  versions; it does not detect an unpinned new import.
  A recommended future runtime tripwire in the production
  verify-CLI trust path is not present code and must not
  be claimed.
- Stop if: the installed cryptography version differs from
  `==50.0.2`, the audit finds an imported-but-unlocked
  package or a locked-but-unimported (stale) package, or
  the audit was not run on the final frozen tree.
- Evidence to return: installed cryptography version,
  audit result (imports list, lock result), and the tree
  the audit ran against.

### C7. Fresh certification only, with the current approved record

- Step: only after C1–C6 pass may a certificate be produced
  for activation purposes, with the review signed by the
  newly pinned key (Ed25519, `az03-final-review-v1`), dated
  within 90 days of certification
  (`REVIEW_MAX_AGE_DAYS = 90`), and checked with the current
  approved trust record
  (`verify_az03_native_release.py --trust-record ...`,
  with `--verifier-root` resolving to the executing
  checkout, `--approved-verifier-source-sha256` matching
  the C5 record, and `--revoked-review-key-id` as
  applicable). The activation reader additionally requires
  `review_max_age_days` to be an integer between 0 and 90
  inclusive: a `None`-stamped certificate refuses even
  though `certify()` can stamp `None` for test callers,
  and the production CLI stamps exactly 90.
- A certificate produced before the ceremony, or with an
  older trust record, does not become valid retroactively.
  Without a trust record, the verify script checks the
  certificate ONLY and says `activation_trust: not_checked`
  — exit 0 then does NOT establish verifier-source trust.
  Passing this gate still does NOT activate Live (see the
  DESIGN-ONLY activation section below).
- Evidence to return: the fresh certificate (status,
  `live_activation_allowed`, certification UTC actually
  used), the trust-check result under `activation_trust`,
  the review date/key id, and the trust record reference
  used. Out-of-band installer and Telegram
  result/permission dispositions are checked separately
  by the release reviewer; neither is a `certify()` gate
  and certificate exit 0 proves neither.

### C8. Revocation procedure, including demonstrated stale-copy refusal

- Immediate refusal: supply the key id as a revoked key
  (`--revoked-review-key-id`, or `revoked_key_ids` to
  `evaluate_review()`/`certify()`) for immediate refusal
  even if the key is still pinned. Revoked ids must be a
  collection (list/tuple/set/frozenset) of non-empty
  strings: a bare string refuses on type, never by
  substring matching (ROUND8 Stage 2 (b)).
- Durable revocation: remove the pin from reviewed verifier
  source, issue a new approved trust record for the new
  source, and re-certify. The current approved record
  retires superseded ones.
- Demonstrated stale-copy refusal (mandatory, not assumed):
  run the OLD verifier tree (still containing the removed
  pin) against the NEW record and confirm refusal, before
  relying on revocation. A stale verifier copy that still
  contains a removed pin is detectable only by the
  trust-record hash check — `evaluate_review()` alone
  cannot know that its own source copy is stale.
- Stop if: the stale-copy refusal cannot be demonstrated,
  or any activation step proceeds on a certificate produced
  by the revoked key after revocation was decided.
- Evidence to return: the revocation decision record, the
  new approved record, the stale-copy refusal run (old
  tree vs new record, exit/refusal text), and the fresh
  re-certification result.

## ROUND8 Stage 5 — Observe startup / binding / provisioning checklist (PREPARE, do NOT perform)

This checklist prepares — it does not perform — the
operator/reviewer steps in "Operator provisioning
(Observe-only)" Steps 0–9 and the "Observe startup self-attach
procedure (fresh install)". No script in this repository
attaches the EA, changes AlgoTrading, commits a migration, or
sends anything. Every attach, import, and `committed_native`
step below is a manual MT5 action by the operator/user, in
MT5 only. The installer only copies files; it never attaches.

### P0. Before anything: confirm the prerequisites, in order

- Exact terminal binary and data directory verified
  (`<terminal>\terminal64.exe` exists,
  `<data>\origin.txt` names the terminal directory, terminal
  binary hash matches the validated controller build
  provenance).
- Exact binding JSON (server, login, symbol, magic;
  login/magic as decimal strings) — operator's own verified
  values only; placeholder example values in the guide are
  not a real account, and no token or password goes in this
  file or on any command line.
- Retained, validated controller build manifest (and, if the
  service is also installed, a services build manifest from
  the same terminal runtime and source closure).
- Stop if any planned hash differs from the retained
  manifest, the terminal/data origin check fails, or the
  service and EA source closures differ.

### P1. Steps 0–1: installer preview, then apply (copies only)

- Step 0 preview changes nothing: output lists one `Planned:`
  line per file with its SHA256 and ends
  `Preview only: no files changed. Observe; ownership and
  AlgoTrading unchanged.`
- Step 1 apply, same command with `-Apply`: every installed
  file's hash is re-checked after replacement, replaced
  originals are kept under `<data>\.az03-native-backups\`,
  and the output states no chart/service attachment and no
  AlgoTrading change. Installing files is NOT attaching the
  EA: do not attach it to a chart here.
- Evidence to return: Step 0 preview output, Step 1 apply
  output with post-replacement hashes, and the backup
  location.

### P2. Steps 2–4: credentials, monitor, input proposal (no activation)

- Step 2 is skipped for clock/calendar with
  `InpDeliveryMode=AZ_DELIVERY_DISABLED`. Verify committed status reports
  `delivery_mode="disabled"` and `outbox="disabled"` after publication;
  do not provision a token or add the Telegram URL for this mode.
  Separately authorized Telegram provisioning uses operator-typed credentials only
  (`Read-Host -AsSecureString`); the token is never passed
  as an argument, printed, or stored elsewhere by the
  script. The credentials file exists only under the exact
  bound home
  `%APPDATA%\MetaQuotes\Terminal\Common\Files\AZ03-Native\<binding SHA256>\`
  with an owner-only ACL. The operator separately confirms
  MT5 Tools > Options > Expert Advisors > Allow WebRequest
  lists exactly the required URLs, and adds no others.
  This step provisions credentials only; it does not
  activate the service or send anything.
  Enabling delivery additionally requires separate permission and an explicit
  operator service restart selecting `InpDeliveryMode=AZ_DELIVERY_TELEGRAM`.
  Credential reload alone cannot enable it. Preserve all outbox, receipts,
  baseline, attempts and uncertain-delivery records across either mode.
- Step 3 monitor is optional and presentation-only; apply
  additionally requires `-OwnershipHome` and matching
  committed-native Observe migration evidence, and never
  attaches the EA or changes AlgoTrading.
- Step 4 input proposal: preview is the default and writes
  nothing; only an explicit `--write` writes the proposal,
  and only after MT5 review/confirmation can it be applied
  elsewhere. A `refused: ...` line with a nonzero exit
  means the proposal was not written — stop and fix the
  input, do not work around the refusal.

### P3. Step 5 inspect/prepare, then STOP before apply-observe on a fresh install

- Run Step 5 `inspect` and `prepare` (not `apply-observe`):
  the migration artifact exists, its hash is the printed
  hash, and its binding is the exact binding below.
- On a fresh install, STOP before Step 5 `apply-observe`
  (the legacy fence): `apply-observe` refuses before
  fencing anything when the startup attestation is missing,
  stale (older than 1 hour), ambiguous, or bound to a
  different binding. A refusal that names the startup
  procedure is the fence working, not an error to work
  around. Do not leave the legacy owner fenced while
  waiting for an undocumented EA startup step.
- Confirmed identity must agree in every leg before the
  attach: binding (server/login/symbol/magic, login/magic
  as decimal strings), build hash, frozen reference hash
  (`84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`),
  and the prepared artifact hash. Any mismatch between
  legs stops the procedure before the attach.

### P4. Self-attach: manual MT5 attach only, exact inputs

- Step 1 stop point: confirm the legacy home is NOT yet
  fenced — its `config.json` does not name
  `handoff_pending` and no `migration-handoff.json` exists
  for this artifact. If it is already fenced, do not re-run
  this procedure to "fix" it: an interrupted fence is
  resumed only by re-running `apply-observe` with a fresh
  attestation for the already-running EA (kind
  `running_ea_migration`), never by deleting the handoff
  or the halt/ledger files. (Asymmetry, ROUND8 Stage 2 (e):
  `fresh_install_self_attach` is valid only for an
  unfenced home; `running_ea_migration` is also the kind
  for a first fence of an already-running EA whose home
  is not yet fenced; `apply_observe` enforces the
  fresh-on-fenced refusal before fencing and does not
  refuse a running attestation on an unfenced home,
  because fence state alone cannot distinguish a first
  fence from a resume for a running EA.)
- Step 2 self-attach, in MT5 only: attach the installed
  AZ03 EA to the bound NAS100 chart (Navigator > Expert
  Advisors > AZ03, onto the chart). Set the EA inputs
  exactly to the binding: `BoundServer` to the exact
  server, `BoundLogin` to the exact login string, and
  `AZ03Magic` to the exact magic string — do not leave
  the magic input at its default unless that default is
  the binding's magic. Do not attach the EA to any other
  chart, symbol, or account, and do not attach any other
  EA or service in this step. The operator is logged in
  to the exact account/server named by the binding, on a
  NAS100 chart. The EA itself refuses any other chart or
  binding at startup (`INIT_FAILED` when the chart is
  not NAS100, when the bound server/login do not match
  the logged account, or when the login is not a decimal
  string).

### P5. Post-attach checks — ALL must pass before any attestation

- Experts/Journal logs show EA startup success and no
  `INIT_FAILED`.
- The EA Panel/health shows effective Observe (never Live,
  never an entry request).
- The EA's owner is held for the bound directory.
- The account snapshot is connected and complete and its
  binding equals the artifact binding.
- There is no open position, pending order, or amendment,
  and no halt or unclear execution.
- "Running, not collecting" distinction: the EA is
  attached, its Timer is alive, and it reports Observe —
  but the native Observe writer stays `waiting` until
  Step 6 import and `committed_native`, because collection
  requires `committed_native` migration. No Observe records
  are expected yet, and their absence at this point is
  not a failure and must never be backfilled.
- If any check fails, stop and resolve it before writing
  the attestation; never write an attestation for an EA
  that is not verified running.

### P6. Attestation — only after P5, strict, fresh, binding-bound

- Write a local JSON file (kept with the migration
  evidence, never inside a bundle) with exactly these
  fields, no others, for the bound EA:
  `schema` = `az03-observe-startup-v1`,
  `binding` = `{server, login, symbol: NAS100, magic}`,
  `mode` = `Observe`, `observe_running` = `true`,
  `startup_kind` = `fresh_install_self_attach` (fresh
  install) or `running_ea_migration` (already-running EA
  migration, no fresh install, no re-attach — with the
  same P5 checks re-run and re-confirmed at the time
  written in `confirmed_utc`; a re-attach is not
  performed to satisfy the fence),
  `confirmed_utc` = UTC time the P5 checks passed (ISO
  8601 with timezone),
  `procedure_ref` =
  `docs/az03-mql5-ea.md: Observe startup self-attach procedure`.
- Attestation rules enforced by the fence (ROUND6 Stage 4,
  ROUND8 Stage 2 (e)/(f) in owned code): strict schema,
  Observe mode, binding equal to the artifact binding,
  confirmed within 1 hour at `apply-observe` time, and
  the fresh-on-fenced cross-check (P4). A stale
  attestation (older than 1 hour) refuses: re-run the P5
  checks and write a fresh attestation instead of reusing
  the old file.
- CLI wording item (f) is CLOSED: ROUND8 wired
  `--observe-startup` through `migration.parse_observe_startup()`.
  Non-object, malformed and duplicate-key startup JSON refuses with
  the startup procedure message before fencing. ROUND9 also restores
  strict rejection of nonfinite JSON constants (`NaN`/`Infinity`).
  This corrects the deferred wording in the historical Stage 5 report;
  parser or fence success does not prove MT5 liveness.
- Evidence to return: the attestation file itself (exact
  fields, no others), the P5 check log excerpts showing
  each check passing, and the `confirmed_utc` timestamp.
  Attestation is an operator declaration, not MT5 liveness
  proof (see P8).

### P7. Then apply-observe, MT5-only import, user-only committed_native

- Only with the attestation file in hand, run Step 5
  `apply-observe` with `--observe-startup '<startup
  attestation JSON>'`. It verifies the broker envelope,
  fences Python with `handoff_pending`, and writes the
  staged handoff only. No halt/ledger file is deleted and
  no order is closed to force migration.
- Then Step 6, in MT5 only: the user imports the staged
  handoff in Observe mode and then explicitly confirms
  `committed_native`. No script performs this commit.
  Verification: the EA's own `migration.commit.json` pair
  exists with the expected commit sequence/generation,
  and the native Observe writer's Gate accepts the state
  (its `observe_collection` telemetry component leaves
  `waiting` otherwise). If the writer reports waiting,
  restore the confirmed clock/config/migration evidence;
  never backfill coverage. After the user confirms the
  commit, Python may mirror it — and only mirror it —
  with `finalize-observe`, which stays fail-closed without
  journal-bound native proof.
- Then Step 7 Observe collection (Controller Timer
  60-second heartbeats while the snapshot is connected and
  complete; shutdown without a fresh snapshot/clock proof
  leaves an unclosed session whose restart interval is an
  explicit `gap`, never a filled interval) and Step 8 real
  broker session evidence (at least two full broker trading
  days plus a rollover and an accepted setup, via the
  production driver; native fixture success cannot
  substitute). Step 9 release-evidence verification is
  read-only and never activating.

### P8. Honest cross-reference: the ROUND7 fence demo is NOT real Observe proof

- The ROUND7 fence demo
  (`continuation/round7-windows-fence-demo.json`) is a
  synthetic CLI demo on an isolated synthetic home:
  `synthetic_fixture: true`,
  `real_mt5_liveness_proven: false`,
  `committed_native: false`, `live_enabled: false`,
  `production_root_touched: false`. Its steps
  (`prepare` 0, `missing_attestation_refused` 1,
  `stale_attestation_refused` 1, `fresh_attestation_staged`
  0, `cannot_finalize_without_MT5_commit` 1) prove CLI
  fence behaviour on synthetic data, NOT that a real
  Observe EA is running.
- The same honesty applies to the attestation itself: an
  offline script cannot query MT5, so the fence proves a
  fresh, binding-bound attestation naming this procedure
  was supplied — it does not by itself prove MT5 liveness,
  and the native import/commit gates in Step 6 still apply.
  No ROUND7 figure, fence-demo outcome, or attestation
  file may be presented as real Observe, real MT5 liveness,
  or `committed_native` evidence.

### P9. Full stop conditions — refuse, keep everything, stay in Observe

Refuse, keep everything, and stay in Observe if any of these
fires at any point: halt; unclear or unreconciled execution;
any open position, pending order, or amendment; wrong
account/server/symbol/magic; expired evidence (clock proof,
daily evidence, certification evidence older than its window,
or a startup attestation older than 1 hour); a changed
artifact or installed-file hash; any binding/build/config/
reference/migration identity mismatch; an `INIT_FAILED` or
non-Observe Panel state; anything needing a chart attach
beyond the one approved Observe attach in P4; anything
needing an AlgoTrading or Live change; anything needing a
Telegram send; any evaluation or demo order; or any
demo/evaluation ownership mixing. When a stop condition
fires, preserve all evidence and halt/ledger files, leave
the EA in effective Observe (or, if it was never attached,
leave the legacy home unfenced), and resolve the condition
before retrying — never delete, close, or relabel anything
to make the sequence pass, and never enable AlgoTrading or
Live as part of this procedure to force a running EA: if
the EA does not run, stop; any AlgoTrading change is a
separate operator authorization outside this procedure,
not a step of it.

## ROUND8 Stage 5 — Native activation reader/integration: DESIGN-ONLY status

This section states the exact remaining status. Nothing in it
activates anything, and nothing in this round replaces the
production refusal or the Tester-only guard.

### What design exists

- The production release-evidence path is a DESIGN-ONLY
  document (written in ROUND4 Stage 4): the evidence bundle
  it requires (full pytest on the final frozen source, native
  suites on post-Task-14 hashes, real same-broker Observe of
  at least 2 full server trading days + 1 rollover + 1 accepted
  setup, real broker trading-day/session evidence from a
  production driver, a real monitor run, a real PowerShell
  installer run, a real Telegram send only with separate
  permission, user-only MT5 `committed_native`, and a trusted
  signed final review over the exact frozen closure and the
  exact retained target artifact hash), how each piece is
  verified (adapter/gate/hash/identity legs), who signs what
  with which key, the verifier-source trust record, the
  ceremony above, and the exact replacement condition for
  `InstallActivationEvidence` (in order: complete bundle +
  verify-script exit 0; release-reviewer out-of-band checks
  + a passing pure `request_activation()` check; only then a
  separately reviewed and approved native change; fail-closed
  at every step).
- The activation reader is implemented in code, not design:
  `check_activation_inputs()` accepts ONLY the output of
  `certify()` (status `passed` with `live_activation_allowed`
  exactly True) plus a trust record that passes
  `verify_trust_record()` plus the dependency lock check,
  and — since ROUND8 Stage 2 (a) — only a certificate whose
  `review_max_age_days` stamp is an integer between 0 and 90
  inclusive. It reads no environment variable, bundle field,
  caller flag, or bundle-supplied key as trust. The verify
  CLI exposes this as `--trust-record` / `--verifier-root` /
  `--approved-verifier-source-sha256` / `--dependency-lock` /
  `--revoked-review-key-id`, with `--verifier-root` required
  to resolve to the executing checkout.
- The native activation seam exists but refuses: the
  Controller's `InstallActivationEvidence` returns
  `release_producer_unavailable` ("Task14/15 local release
  validation is not implemented; effective Observe retained"),
  and `EffectiveLive` requires Tester mode, an `AZ03-Test/`
  root, a verified activation, and the remaining
  binding/confirmation conditions.

### What review is still needed

- A separately reviewed and approved native change that
  replaces the `release_producer_unavailable` refusal with a
  path installing ONLY evidence satisfying the replacement
  condition, and that replaces or qualifies the Tester-only
  `EffectiveLive` guard deliberately, with its own review,
  rather than deleting it. That change does not exist in
  this round and is not drafted here.
- Independent signed final review on the frozen release
  (Ed25519, `az03-final-review-v1`, over the exact frozen
  closure and the exact retained target artifact hash),
  after the C1–C8 ceremony above, with the current approved
  trust record — not before, and not over a development tree.
- The ROUND6 deferred items that remain open for that
  future change: the trust ceremony itself (pin still
  EMPTY), the native activation integration, real Observe,
  and user MT5 `committed_native` (see the Stage 5 report).

### What Windows verification is required

- The replacement native change, when it exists, must be
  verified on Windows/MT5 — compile, native suites on the
  changed closure, and the activation path itself — before
  any activation claim. No Linux code review, no synthetic
  fence demo, and no certificate exit 0 substitutes for that.
- The Windows lane must also re-run, on the final frozen
  source, the full Python suite, the trust/review/startup
  test files, and the verify-CLI trust path (including a
  `None`-stamped certificate through `--trust-record`
  exiting 1 with the review-age reason), plus the Stage 3
  native boundary asserts if adopted (see the Stage 5
  report, §5). ROUND7 figures prove the `448dcb2` closure
  only and do not carry over to any changed closure.

### What must NOT be replaced in this round — stated plainly

- The production refusal
  (`release_producer_unavailable`) must NOT be replaced in
  this round.
- The Tester-only `EffectiveLive` guard must NOT be replaced,
  qualified, deleted, or loosened in this round.
- No activation evidence is installed by anything in this
  round. Effective mode stays Observe. Live stays disabled.
  Release certification is still pending.

