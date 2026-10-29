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

Task15 remains incomplete: native broker/symbol trading-day/session evidence
and its verifier are absent, so `broker_trading_days` stays pending even when
raw calendar-day coverage passes. Genuine same-broker observation must cover
at least two complete trading days, a rollover and an accepted setup. A trusted
independent final-review signature, current migration/monitor evidence and
production activation integration remain prerequisites. Real Telegram testing
requires separate permission. Credentials stay local.
