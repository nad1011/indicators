# AZ03 native — S3 runtime report (continuation stage)

Date: 2026-10-28. Working tree: `~/workspace/az03/d769dc3/`
(repo `nad1011/indicators`, branch `feature/az03-native-mql5`, base
`d769dc3`). No push, no PR, no merge, no Live, no real Telegram send,
no orders, no evaluation/demo orders. All HTTP in tests used the fake
transport only. This report is the S3 stage deliverable; the final message
to the coordinator restates it in full and does not rely on this file
alone.

## Status summary

S3 is implemented as a complete native runtime. The former scaffolds
(`Calendar.mqh`, `ClockEvidence.mqh`, `Loop.mqh`, `AZ03Network.mq5`
printing "inactive: S3 runtime integration pending") are replaced.
Python tests for the new scope pass; the native services suite grows
141 -> 200 assertions, but native compilation and the native suite
**cannot run on this Linux VM** (no PowerShell, no MT5/MetaEditor) and
are outstanding Windows evidence — Python mirrors are source-consistency
checks only, never native proof. Prior stages were not redone and not
regressed (counts below). Observation O1 (reconciliation-sequence
increment after durable commit, Task 13) stays OPEN and untouched;
`Execution.mqh` guards were not changed.

## S3 plan criteria — implementation (file:line)

Plan source: `docs/superpowers/plans/2026-10-24-az03-mql5-services.md`,
Task S3, plus the design spec
`docs/superpowers/specs/2026-10-24-az03-mql5-ea-design.md` §7/§10.

1. **Calendar, observed broker calendar / trading-day logic as
   specified, not invented.**
   `mt5/Include/AZ03/Services/Calendar.mqh:124` (`AZParseCalendar`):
   parses the existing explicit-timezone JSON from
   `https://nfs.faireconomy.media/ff_calendar_thisweek.json` (array of
   `{title,country,date,impact,forecast,previous}`), refresh hourly and
   maximum age 12 hours (loop timers, `Loop.mqh` Step: success
   `now+3600`, failure retry `now+60`; freshness check
   `Calendar.mqh:119` `AZCalendarFresh`, age <= 43200 s), current UTC
   week coverage (`Calendar.mqh:55` Monday computation, week
   `[Monday 00:00 UTC, +7d)`), USD High-impact exclusion +/-2 minutes
   clamped to the week bounds (so native Readiness, which blocks on USD
   event windows, never sees an out-of-week window). Timezone-less
   dates (`Calendar.mqh:65` `AZParseISOOffset` requires `Z` or
   `+/-HH:MM`, max 14 h), wrong week, malformed impact
   (`High|Medium|Low|Holiday` only) and malformed currency (exactly 3
   uppercase letters) all refuse freshness renewal. An empty array is
   unverified with status `"empty"`, distinguishable from a failed
   export (`"failed"`); a verified week with zero USD High rows is a
   valid empty exclusion list (only USD High rows are published in
   `service.bin` calendar events, because the frozen snapshot event
   type carries no impact field). Legacy Python semantics reused:
   `src/az03_mt5/runtime.py` `parse_calendar` (current-week evidence)
   and `guards.py` `news_guard` (12 h age, +/-2 min USD High window).
2. **Dual-source clock; NEVER infer the broker offset from machine UTC.**
   `mt5/Include/AZ03/Services/ClockEvidence.mqh:125`
   (`AZValidateClock`) and `:157` (`AZValidateClockAgainstMap`):
   Cloudflare trace + Google generate_204, each reply's `Date` header
   (`:79` `AZParseHttpDate`, RFC 1123 GMT only) is the reference and
   the broker server epoch at the request is the local value. Cached
   (`Age` present and not `"0"`, or `CF-Cache-Status: HIT`), slow
   (measured duration > 3000 ms, `:110` `AZClockSampleFromReply`),
   single-source, and midpoint-difference > 2000 ms samples are
   refused. Against the provisioned broker clock map, mapped broker
   time must agree with each reference within 2 s; a mismatch refuses
   readiness only — the map is never rewritten and no offset is
   derived from machine UTC or from `TimeGMT`. Refresh every 300 s,
   expiry 600 s after observation (`expires_server = observed+600`,
   matching the `AZServiceClock` span limit in `ServiceInputs.mqh`).
   Last-good proof is retained only until its deadline; after expiry
   the snapshot clock status becomes `"stale"`, never `"ready"`.
3. **Fair, one bounded request per iteration; no starvation, no
   re-entrancy blocking the EA tick loop.**
   `mt5/Include/AZ03/Services/Loop.mqh:447` (`CAZServiceLoop::Step`,
   plan signature `Step(datetime now, AZServiceSnapshot&, AZError&)`):
   at most one HTTP request per call (clock sample, calendar fetch, or
   one delivery attempt), each bounded to 3000 ms and 1 MiB by the S1
   transport. A clock pair in collection completes first (at most two
   requests); otherwise due actions rotate in the fixed cycle
   delivery -> clock -> calendar, so a failing calendar (retry +60 s)
   cannot starve delivery and vice versa. The delivery probe follows
   the S2 rotating outbox scan and never claims an event (claim only
   inside `Telegram.DeliverAt`/`Outbox.Begin`); a due delivery deferred
   by rotation is revisited after the scan wraps (native case proves
   this takes exactly one extra iteration, never an unbounded wait).
   The service runs its own loop (`AZ03Network.mq5`, `Sleep(1000)`
   between iterations); no WebRequest exists in the EA, and the loop
   has no trading API. `RequestStop` (`Loop.mqh:439`) is honoured at
   the next Step boundary with no further HTTP.
4. **Durable scheduling; schedule state survives restart.**
   `Loop.mqh:251-252` checkpoint (`service-state.json`, Outbox-style
   `schema/sha256/state_json` envelope via `AZServiceWrite`): published
   sequence/digest, produced/expires, verified calendar including USD
   High windows, clock summary and map digest, config id/version, and
   next-attempt hints. `Configure` (`Loop.mqh:332`) restores from the
   checkpoint and from `service.bin`; a missing/corrupt `service.bin`
   is rebuilt byte-exactly from the checkpoint (same sequence,
   produced, digest — a clock-ready rebuild additionally requires the
   exact provisioned map digest, never a substitute map); a checkpoint
   without a usable publication, or a digest mismatch that cannot be
   reproduced, fails closed with `service_state_recovery` instead of
   resetting the sequence. The checkpoint is written on publication,
   config change and restore/repair; schedule hints are best-effort —
   after a restart, anything past its hint is simply due at once
   (safe re-fetch, no invented freshness).
5. **Config reload.**
   `Loop.mqh` `ReloadConfig` (called from `Step` when due, every
   300 s, retry +60 s on failure): strict key=value file
   `az03-services.config` in the bound home with exactly
   `server,login,symbol,magic,config_id,config_version`, binding must
   equal the loop binding, duplicates/empty/unknown/control-character
   fields refused, last-good config kept on any failure. A changed
   config republishes `service.bin` with an incremented sequence
   (publish-on-change, `Loop.mqh:309`).
6. **Credentials reload via the existing Credentials service.**
   Unchanged `Credentials.mqh` semantics: `Load`/`Reload` parse into
   locals and assign only on success (malformed reload keeps last
   good, wrong binding refused, delivery cursor untouched — S2
   behaviour preserved). The loop never logs secrets: status JSON and
   errors carry codes only, and no new file stores credentials (the
   config file above carries no secrets; `clockmap.bin` carries no
   secrets either).
7. **Status publication.**
   `Loop.mqh` `WriteStatus` writes `service-status.json` (envelope
   JSON, schema `az03.service.status.v1`: binding, sequence,
   clock/calendar status, outbox summary, config, proof/calendar ids,
   produced/expires, last error, stopping, last action) on publication
   and on every delivery attempt. The outbox summary is refreshed at
   those points only, not scanned every iteration.
8. **service.bin output exactly per ServiceInputs.mqh.**
   `Loop.mqh:67` `AZPublishServiceSnapshot` encodes with the single
   source of truth, `AZServiceCode` in `ServiceInputs.mqh`, and wraps
   with the `AZReadCommittedBinary` format (`az03-service-v1`, Int
   length, lowercase hex payload, SHA-256, `COMMITTED`), written via
   tmp file + `FileMove` replace. No correction to `ServiceInputs.mqh`
   was needed, so no wire-contract change was made in this stage: the
   frozen format is exactly the pre-existing one (see freeze below).
   Publication is publish-on-change only (same semantic content does
   not bump the sequence), plus a re-publication window when expiry is
   within 3600 s so the EA's 12 h calendar window never lapses
   silently. Snapshot `expires_server = produced_server + 43200`.
9. **S2 behaviour intact.**
   No change to `Outbox.mqh`, `Telegram.mqh`, `Credentials.mqh`,
   `Transport.mqh` (except a test-double header field, see below) or
   `Execution.mqh`: audited rejection of undated requests, `server_msc`
   guards, UTF-8 labels, 15-minute expiry, capped backoff and
   `retry_after` handling are untouched and re-verified by the S2
   Python scope (counts below) and by the unchanged native delivery
   cases (still in the 200-count suite).

## FROZEN wire contracts (effective end of S3; Task 14 must use these)

All hashes are SHA-256 of the current working-tree file bytes.

### 1. service.bin — EA service inputs

- File: `mt5/Include/AZ03/ServiceInputs.mqh`
  (codec `AZServiceCode`, wrapper `AZReadCommittedBinary`).
  SHA-256: `eda6b6b3145eab0c36b9a4be580afb7fa671c3f5a6a640554e86cfab1e4fb6c6`
- Wrapper version string: `az03-service-v1` (format tag), payload
  wrapper fields in order: Text format, Int payload length,
  Text lowercase-hex payload, Text SHA-256 of payload,
  Text `COMMITTED`. File name in the bound Common Files home:
  `service.bin`. Snapshot `expires_server = produced_server + 43200`.
- Snapshot field order (exactly `AZServiceCode`, no change in S3):
  binding (`server,login,symbol,magic`), `id`, `sequence` (Long),
  `produced_server` (Long), `expires_server` (Long),
  `clock_status` (Text), `calendar_status` (Text), `clock`
  (`AZClockMap`: envelope[`version,kind,time_basis`,binding,
  optional utc], `id`, `server_from`, `server_until`,
  `offset_seconds`, `verified`, optional `evidence_id`,
  `map_version`, rows[] [`server_from,server_until,utc_from,
  utc_until,offset_seconds,provenance,version`], ny_rows[]
  [`utc_from,utc_until,offset_seconds,provenance,version`]),
  calendar binding, calendar `id`, calendar `source_id`,
  calendar `from_utc`, calendar `until_utc`, calendar events[]
  [`id,currency,from_utc,until_utc`], `clock_proof_id`,
  `clock_source_id`, `clock_source_version`, `config_id`,
  `config_version`, `clock_observed_server`, `clock_expires_server`.
- Fixed values: `id = "az03-service-v1"`;
  `clock_source_id = "cloudflare_trace+google_generate_204"`,
  `clock_source_version = "az03-clock-v1"`; live-clock acceptance
  (`AZServiceClock`) additionally requires `clock_status == "ready"`,
  non-empty proof id, `clock_observed_server <= now <
  clock_expires_server`, span <= 600 s, and clock-map bytes exactly
  equal to the EA's confirmed configuration map. Calendar acceptance
  by the controller requires `calendar_status == "ready"` and
  `produced_server <= now < expires_server`.
- Calendar source id: `https://nfs.faireconomy.media/ff_calendar_thisweek.json`.

### 2. Outbox receipt format (S2, frozen unchanged)

- File: `mt5/Include/AZ03/Services/Outbox.mqh`.
  SHA-256: `ec9653c80beeacfa0da105e031cbc7fe0e8af50b8de081933ae65085e4e7fbca`
- Receipt envelope: `{"schema":1,"sha256":<sha256 of body>,"state_json":<body>}`.
  Receipt body fields in order: binding
  (`server,login,symbol,magic`), `event_id`, `digest`, `status`,
  `message_id`, `sequence`, `created`, `next`, `attempts`,
  `attempted_server`. Statuses: `pending|sent|rejected|uncertain|
  expired|baseline`. Outbox source files: `outbox/<20-digit
  sequence>.json` + `.commit` marker `{"schema":1,"sequence":N,
  "sha256":<sha256 of body>}`; audit records under `delivery/a/`,
  quarantine under `delivery/q/`. Expiry: 15 minutes (900 s) after
  `created`, plus future tolerance 30 s; backoff 1 s doubling to a
  60 s cap, `retry_after` honoured as a minimum, never capped down.

### 3. Telegram renderer contract (S2, frozen unchanged)

- File: `mt5/Include/AZ03/Services/Telegram.mqh`.
  SHA-256: `895dc963d73427160517ac3c472a265f604a97d5de69cfcfe5e8efd3422cf344`
- Renderer `AZTelegramText`: proof-gated labels — confirmed fills/BE/
  SLTP only for `native_deal` / `native_sltp_observed` proof with
  digit ids; request events render only as
  `Yêu cầu chưa xác nhận khớp lệnh` and never as a fill/BE
  confirmation; rejected intents render no entry notification.
  Rendered text capped at 4096 characters (surrogate-safe, `…`
  suffix); the full local event is retained. Delivery is proven only
  by HTTP 200 + JSON `ok:true` + `result.message_id` a positive
  signed-64 integer; 400 -> `rejected`; 429/5xx with matching
  `error_code` -> retryable; anything else (including timeout after
  possible acceptance) -> `uncertain`, persisted before transport.

### 4. Service snapshot status format (new in S3, frozen)

- File: `mt5/Include/AZ03/Services/Loop.mqh`
  (producer of the file; the file itself is not the wire format).
  SHA-256: `22197adcd8fa48dcde67565a3959a2922f715bf0bac206102194b9012c938358`
- File: `<bound home>/service-status.json`, envelope JSON
  `{"schema":1,"sha256":...,"state_json":<body>}` (same envelope as
  outbox receipts). Body schema string: `az03.service.status.v1`.
  Body fields in order: `schema`, `binding`, `sequence`,
  `clock_status`, `calendar_status`, `outbox` (S2 summary string
  `pending=,sent=,failed=,uncertain=,expired=`), `config_id`,
  `config_version`, `clock_proof_id`, `calendar_id`,
  `produced_server`, `expires_server`, `last_error`, `stopping`,
  `action`. No secrets appear in any field.

### 5. Service provisioning files (frozen input formats)

- `az03-services.config`: strict key=value, exactly
  `server,login,symbol,magic,config_id,config_version`; no secrets.
- `clockmap.bin`: `AZReadCommittedBinary` wrapper, format
  `az03-clockmap-v1`, payload = `AZClockMap` codec bytes; the map
  must be `verified` with non-empty `id`/`map_version` and a present
  evidence id, otherwise clock readiness is refused.
- `service-state.json`: checkpoint envelope, body fields in order:
  `binding,sequence,digest,produced_server,expires_server,config_id,
  config_version,next_calendar_server,next_clock_server,
  next_config_server,calendar_id,calendar_source_id,calendar_from_utc,
  calendar_until_utc,calendar_verified_utc,calendar_server_at_fetch,
  calendar_status,clock_status,clock_proof_id,clock_observed_server,
  clock_expires_server,clock_map_digest,calendar_events[]`
  (`id,currency,from_utc,until_utc`).
- `az03-services.credentials`: unchanged S1/S2 format (owner-only ACL
  plaintext provisioned locally; never in Git, logs or snapshots).

### Contract-file hashes (current tree)

| File | SHA-256 |
| --- | --- |
| `mt5/Include/AZ03/ServiceInputs.mqh` | `eda6b6b3145eab0c36b9a4be580afb7fa671c3f5a6a640554e86cfab1e4fb6c6` |
| `mt5/Include/AZ03/Services/Outbox.mqh` | `ec9653c80beeacfa0da105e031cbc7fe0e8af50b8de081933ae65085e4e7fbca` |
| `mt5/Include/AZ03/Services/Telegram.mqh` | `895dc963d73427160517ac3c472a265f604a97d5de69cfcfe5e8efd3422cf344` |
| `mt5/Include/AZ03/Services/Loop.mqh` | `22197adcd8fa48dcde67565a3959a2922f715bf0bac206102194b9012c938358` |
| `mt5/Include/AZ03/Services/Calendar.mqh` | `411a68084bdb0c3db633341496619fb4052525f789dc874eb8adb405f0b12e77` |
| `mt5/Include/AZ03/Services/ClockEvidence.mqh` | `6b86dee771157f1ece4e721dcd7a07ba4fbecfbccb74106e7e9138d2c95beee9` |
| `mt5/Include/AZ03/Services/Credentials.mqh` | `c64c3f41bf92001b31b38a2277d46e08654f64356ea8ce045fcc36318d6472f7` |
| `mt5/Include/AZ03/Services/Transport.mqh` | `c4c30a0f9644fce8a575b7e0d81c3c5d835bf479a0db7d53ac9b30d650ee771e` |
| `mt5/Include/AZ03/Services/Json.mqh` | `72930a51e844fc16cc5ce9b118ef785f0886b73b51edbcf4734efcaa7d863ebb` |
| `mt5/Services/AZ03Network.mq5` | `696f586eface0dce3380dca629b048e491b941ea429afb6f7a93748f1cf13637` |
| `mt5/Tests/AZ03/ServiceRuntimeCases.mqh` | `789ecb20061b651447c67c8b47853297c57ea2f3ac046bc407c3c525e2d6b79a` |
| `src/az03_native/service_contracts.py` | `09ee6c9eb130544500b382fca851a2946283a42d833121068e54647b70aed6af` |

No wire-contract change was made to `ServiceInputs.mqh` in this stage;
Task 14 must consume the contracts above as-is. Any later change to a
frozen field, version string or file hash must be recorded as a new
wire-contract change with all consumers updated in the same stage.

## Python prototypes: aligned vs retired (no silent divergence)

`src/az03_native/service_contracts.py` (SHA-256 above) now states at
the top, in its module docstring, that native is authoritative:

- **ALIGNED mirrors** (proved by `tests/test_az03_native_service_s3.py`,
  including a field-order check read from `ServiceInputs.mqh` itself):
  `parse_calendar`, `validate_clock`, `validate_clock_against_map`,
  `encode_service_snapshot` / `decode_service_snapshot`,
  `encode_service_bin` / `decode_service_bin`,
  `checkpoint_save` / `checkpoint_load`, `select_action`, plus the
  unchanged S1 helpers `redact_endpoint`, `backoff_seconds`,
  `parse_credentials`, `binding_matches`, `telegram_delivery_ok`
  (S2 wire check, unchanged in S3).
- **RETIRED prototype-only** (kept only so pre-S3 S1 tests still
  import; must not be cited as contract evidence): `Outbox` and
  `telegram_text`. They are in-memory stubs that predate the native
  disk outbox and native Telegram renderer and differ from them by
  design. Native `Outbox.mqh` / `Telegram.mqh` are authoritative.
- The old S1 placeholder semantics in this file (substring calendar
  checks, single-sample clock acceptance) were replaced with the
  aligned semantics above; two old contract tests were updated to
  match (calendar call now passes a real verified UTC epoch; clock
  test now supplies the required two independent references). No
  Python code is a runtime for trading, calendar or notification.

## Tests — commands, counts before/after

Test prefix (all runs):

```
cd ~/workspace/az03/d769dc3
PYTHONPATH=src:tests:scripts ~/workspace/az03/.venv/bin/python -m pytest -q <files>
```

### New S3 Python tests

- Before: file did not exist (0 tests).
- After: `tests/test_az03_native_service_s3.py` — **8 passed**.
  Covers calendar/clock mirrors, service.bin field order + round-trip
  + tamper rejection, checkpoint round-trip + tamper rejection, fair
  selection cycle, native source/arithmetic checks (59 runtime asserts,
  suite 200), and the aligned/retired declaration.

### Service contracts + S2 scopes

- Before: contracts + S2 files — 20 passed, 3 failed (all 3 are
  PowerShell-missing provisioner tests, pre-existing on this VM).
- After: same 3 pre-existing PowerShell failures, **28 passed**
  (the +8 are the new S3 file, run together; per-file: S3 8 passed,
  contracts/S2 otherwise unchanged in outcome).

### RED + S2 + Task 13 Python scopes (regression check, combined run)

Files: `test_az03_native_service_s2.py`,
`test_az03_native_control_pack.py`, `test_az03_native_migration.py`,
`test_az03_native_migration_strict.py`,
`test_az03_native_migration_receipt.py`,
`test_az03_native_legacy_ownership.py`,
`test_az03_native_send_exclusion.py`,
`test_az03_native_installer.py`,
`test_az03_native_controller.py`, `test_az03_native_execution.py`.

- Before S3 changes: 127 passed, 1 failed (PowerShell-missing
  execution-tester capability test), 10 skipped.
- After S3 changes: **127 passed, 1 failed (same pre-existing
  PowerShell test), 10 skipped. No regression.**

### Full combined run at the end of this stage

`test_az03_native_service_s3.py` + contracts + S2 + RED + Task 13
files above: **148 passed, 4 failed, 10 skipped**. The 4 failures are
exactly the pre-existing PowerShell-missing tests (3 provisioner tests
in `test_az03_native_service_contracts.py`, 1 execution-tester test in
`test_az03_native_execution.py`); owner for those is the Windows
environment (PowerShell is absent on this Linux VM), not this stage.
They failed identically before S3 work, so they are not regressions
introduced here and are not hidden behind each other.

### Scoped Ruff (changed Python files only)

```
~/workspace/az03/.venv/bin/python -m ruff check \
  src/az03_native/service_contracts.py \
  tests/test_az03_native_service_s3.py \
  tests/test_az03_native_service_contracts.py \
  tests/test_az03_native_service_s2.py
```

Result: **All checks passed** (after fixing 8 findings introduced
during this stage: `datetime.UTC` alias, two long lines, a lambda
assignment, import sorting, an unused import).

### Native suites (NOT runnable here — outstanding Windows evidence)

Command (Windows, per `scripts/test_az03_mql5.ps1`):

```
& .\scripts\test_az03_mql5.ps1 -Suite services -RunRoot .tmp\az03-native-tests
```

Expected: **services suite, case_count 200, expected_failures 0**
(141 at S2 + 59 new S3 assertions in
`mt5/Tests/AZ03/ServiceRuntimeCases.mqh`, all straight-line — no
assertion inside a loop, so the arithmetic is exact). The same run
compiles `mt5/Services/AZ03Network.mq5` as a standalone service with
0 errors / 0 warnings and checks the service include closure contains
no trading API (`OrderSend`, `CAZBroker`, `CAZExecution`). The loop
includes `ServiceInputs.mqh` (hence `Journal.mqh`); the transitive
closure was checked by grep to contain none of those tokens except
`Broker.mqh`, which is not in the service's include chain. Native
proof is pending until this run is executed on Windows; nothing in
this report claims it.

## Files changed (working tree only)

New:

- `mt5/Tests/AZ03/ServiceRuntimeCases.mqh` — 59 native S3 assertions
  (14 calendar, 12 clock, 33 loop integration incl. restart + stop).
- `tests/test_az03_native_service_s3.py` — 8 Python mirror tests.
- `docs/handoffs/2026-10-28-az03-native/continuation/s3-runtime-report.md`
  (this file).

Rewritten (scaffold -> full runtime):

- `mt5/Include/AZ03/Services/Calendar.mqh` (171 lines) — real
  Faireconomy parser, ISO offset parser, week coverage, USD High
  windows.
- `mt5/Include/AZ03/Services/ClockEvidence.mqh` (177 lines) —
  dual-source Date-header evidence, cached/slow/skew refusal, map
  agreement, 600 s expiry.
- `mt5/Include/AZ03/Services/Loop.mqh` (581 lines) — fair loop,
  durable checkpoint + service.bin publication + status publication,
  config/clockmap reload, restart recovery, stop handling.
- `mt5/Services/AZ03Network.mq5` (69 lines) — real service entrypoint:
  binding inputs, four per-host transports (Telegram, Cloudflare,
  Google, ForexFactory), credentials/outbox/telegram/loop wiring,
  1 s iteration cadence, stop handling. No trading API.

Edited, minimal:

- `mt5/Include/AZ03/Services/Json.mqh` — added `ChildCount`/`Child`
  accessors for JSON arrays (needed by the calendar parser and the
  checkpoint event array); no existing behaviour changed.
- `mt5/Tests/AZ03/FakeTransport.mqh` — added `scripted_headers`
  (default `""`, so all pre-existing fake behaviour is unchanged);
  needed so clock tests can supply `Date` headers.
- `mt5/Tests/AZ03/ServiceCases.mqh` — includes the runtime cases and
  appends their JSON fragment; no existing assertion changed.
- `mt5/Tests/AZ03/suites.json` — services `case_count` 141 -> 200.
- `src/az03_native/service_contracts.py` — aligned calendar/clock/
  service.bin/checkpoint/fair-cycle mirrors; `Outbox`/`telegram_text`
  explicitly retired (see above).
- `tests/test_az03_native_service_contracts.py` — calendar/clock
  tests updated to the aligned S3 semantics (see above).
- `tests/test_az03_native_service_s2.py` — suite-count expectation
  141 -> 200 with the arithmetic comment; no S2 behaviour assertion
  changed.

Not changed: `Execution.mqh` (O1 untouched), `Outbox.mqh`,
`Telegram.mqh`, `Credentials.mqh`, `Transport.mqh`,
`ServiceInputs.mqh`, `Telemetry.mqh`, `HEAD/` snapshot tree, and no
file outside the working tree.

## Findings fixed during this stage

1. The S3 calendar scaffold hardcoded `event_count = 1` and accepted
   any payload containing the substrings `"timezone"`, `"USD"` and
   `"High"`. Replaced with a strict row parser (see criterion 1).
2. The clock scaffold accepted a single sample and compared only
   consecutive midpoints. Now requires two distinct sources, checks
   cache/duration per sample, midpoint spread across all samples, and
   agreement with the provisioned map.
3. The loop scaffold published nothing and performed no HTTP. Now a
   full fair loop with durable checkpointing and publication.
4. `AZ03Network.mq5` printed "inactive" and did nothing. Now a real
   service entrypoint (still non-trading; status/telemetry only).
5. Python `service_contracts.py` previously carried S3 placeholder
   semantics alongside native code with no statement of authority.
   Now aligned-or-retired explicitly (see above).
6. MQL review findings fixed before delivery: adjacent string
   literals in the calendar JSON fixture (now `+`-joined), a struct
   ternary in `BuildSnapshot` (now `if`), a checkpoint snapshot
   restore that dropped produced/expires (now restored), and an
   `else`-branch declaration-scope risk in `Configure` (now braced).
   These were caught by manual review, not by a compiler, because no
   MetaEditor exists on this VM — see outstanding Windows gates.

## Still failing / outstanding (owner + next step)

- 4 Python tests fail for one reason only: `powershell` is not
  installed on this Linux VM (3 provisioner tests, 1
  execution-tester capability test). Owner: Windows environment.
  They are pre-existing, identical before/after, and unrelated to S3.
- Native services suite (200 assertions) + standalone service compile
  (0 errors / 0 warnings): outstanding Windows gate. Owner: whoever
  runs `scripts/test_az03_mql5.ps1 -Suite services` on Windows with
  the guarded MT5 runner. Do not treat the Python mirrors as a
  substitute.
- Native S3 suites beyond `services` are unaffected; controller
  (165) and execution (197) counts are unchanged, and their native
  gates remain as stated by prior stages.
- Real Observe (at least 2 full server trading days + 1 rollover +
  1 accepted setup), a real PowerShell installer run, and a real
  Telegram send (only with separate permission) are still outstanding
  and are not claimed here; no synthetic data was presented as
  Observe evidence.
- Task 14 native migration integration must use the frozen contracts
  above as-is. It must additionally provide/operate the provisioning
  of `az03-services.config` and `clockmap.bin` (formats frozen above)
  and the operator step that binds the EA's confirmed configuration
  id/version and clock map to the service home; S3 defines and reads
  those files but does not invent their contents.
- Task 13 observation O1 (reconciliation-sequence increment after
  durable commit) remains OPEN, exactly as handed over.
- Fixed parameters were not changed: NAS100 AZ03, TP 2.25R,
  structural SL buffer `max(tick, 0.25 original ATR)`, price risk near
  / not over planned 100 USD at entry quote (fees/swap/slippage
  separate), no numeric position cap, regional one-fill/new-structure
  locks, BE only after a separate earlier close > 1R then
  sweep/rejection 6 contiguous candles body >= 0.25 original ATR,
  manual orders explicit consent and SLTP only preserving TP/volume.

---

## S3 FIX ROUND — independent-review findings (2026-10-28, appended; the original S3 report and its review FAIL record above are not erased)

Working tree only (`~/workspace/az03/d769dc3/`, branch
`feature/az03-native-mql5`, base `d769dc3`). No push, no PR, no merge,
no Live, no real Telegram send, no orders, no evaluation/demo orders.
All HTTP in tests used the fake transport only. Prior stages were not
redone; RED + S2 + Task 13 + S3 Python scopes were re-run at the end
(counts below) with no regression. Task 13 observation O1 stays OPEN
and untouched; `Execution.mqh` guards were not changed. The reviewer
verified test counts 148/4/10 and all 12 frozen-contract hashes before
this round; the parts of that verification that are not listed as
changed below are preserved unchanged.

### Dispositions

- **B1 — FIXED by correcting the test, not the loop (no semantics
  change).** Adjudicated trace, verified independently against
  `Loop.mqh` `PublishIfChanged` (called unconditionally at the end of
  every `Step`) and `Step` at `Loop.mqh:447+`, on the test's own
  scenario (fixture `t0=1767672000`):
  - Step `t0`: config block reloads, action `clock` (first sample),
    `PublishIfChanged` publishes sequence **1** (first publication).
  - Step `t0+1`: collecting pair forces `clock`, validation succeeds,
    snapshot clock changes `waiting -> ready`, publishes sequence
    **2**.
  - Step `t0+2`: rotation serves `calendar`, snapshot calendar changes
    to `ready` with one event, publishes sequence **3** — the old test
    asserted `Sequence()==2` and `loaded.sequence==2`, which
    contradicted publish-on-change.
  - Manual `ReloadConfig` to `cfg-v2` publishes nothing by itself.
  - Step `t0+3`: action `idle` (no HTTP request), but
    `PublishIfChanged` still runs and the `cfg-v1 -> cfg-v2` config
    change alters snapshot content, so it publishes sequence **4** —
    the old test asserted `Sequence()==3`.
  The reviewer's trace is confirmed exactly. The loop semantics
  (publish-on-change plus re-publication within 3600 s of expiry) are
  deliberate and documented, so no semantics change was smuggled in:
  `ServiceRuntimeCases.mqh` expectations were corrected to
  `(3, 3, 4)` with comments stating the trace. No assert was
  added or removed by B1 itself.
- **B2 — FIXED, preferred route, no checkpoint format change.** Both
  rebuild paths in `Loop.mqh` `Configure` (corrupt-`service.bin` and
  missing-`service.bin`) now attach the loadable `clockmap.bin`
  whenever `ReloadClockMap` succeeds and let the full-snapshot digest
  check arbitrate. Rationale: `BuildSnapshot` attaches the map
  whenever it is loaded, regardless of validation, while the
  checkpoint records only the validated-evidence map digest (empty
  until the first successful validation), so the old gate
  (`evidence_map_digest` non-empty and equal) made rebuild
  unreproducible after the first clock/calendar Step and before the
  first validation. A substituted map cannot reproduce `m_digest`, and
  a publication whose snapshot carried a map cannot reproduce its
  digest without one, so the genuinely unreproducible case still
  fails closed with `service_state_recovery` (no sequence reset, no
  wrong publication). The checkpoint field list is unchanged, so the
  freeze doc needs no field-list update for B2. New native cases:
  validated-clock missing-bin and corrupt-bin restart on the main
  home (14 asserts including per-loop setup), unvalidated-clock
  missing-bin and corrupt-bin restart on a fresh home (sequence 1
  after a single clock sample, snapshot clock id
  `fixture-clock-map` reloaded in both cases), and a substituted-map
  (offset 7200, id `substituted-clock-map`) restart that must fail
  with `service_state_recovery` (29 asserts including per-loop setup).
- **I1 — FIXED by adding the reload to the loop.** `Step`'s config
  block now also calls `m_credentials.Reload()` (file I/O only, no
  HTTP, so the one-request-per-Step rule is unaffected). Config and
  credential reload share the block timer: 300 s on success, +60 s
  retry if either fails; a failed credential reload keeps the
  last-good credentials (`Credentials.mqh` parses into locals and
  assigns only on success) and records its error code for status
  visibility. Credential rotation therefore takes effect at the next
  config-block reload, not only at service restart. New native case
  (17 asserts): a fresh home validates clock and calendar, the
  credentials file is rotated on disk to token `456:ROTATED`, the
  Step at `t0+301` reloads it with no republication, the clock pair
  revalidates at `t0+302`, the `t0+303` Step is the documented
  one-iteration outbox scan wrap (idle), and the delivery at `t0+304`
  uses the rotated token in its Telegram endpoint (receipt `sent`,
  message id `57`). The original S3 report §6 claim is now true of
  the code; it is not left as a restart-only scope note.
- **I2 — FIXED in native and in the Python mirror.** `Calendar.mqh`
  now skips USD High rows with `event_utc < monday ||
  event_utc >= week_end` before clamping, so a row up to 120 s
  outside the week can no longer become a truncated in-week window;
  out-of-week rows also no longer consume the 256-event cap, and
  week coverage still requires an in-week row of any
  currency/impact. New native case (1 assert) and matching Python
  mirror asserts: an in-week EUR Medium row (coverage) plus a USD
  High row 60 s before Monday (`2026-01-05T06:59:00+07:00`) and one
  60 s after the week end (`2026-01-12T07:01:00+07:00`) verify with
  zero published events.
- **I3 — FIXED by annotation/rename, nothing deleted silently.** In
  `tests/test_az03_native_service_contracts.py`, the four retired-stub
  tests are now `test_legacy_stub_rejected_intent_cannot_render_entry_notification`
  (`telegram_text`), `test_legacy_stub_restart_after_ack_sends_once_and_timeout_is_uncertain`
  (`Outbox`), `test_legacy_stub_expired_pending_marked_and_summary_kept`
  (`Outbox`), and `test_legacy_stub_outage_does_not_block_queue`
  (`Outbox`), each carrying a `LEGACY STUB-COMPATIBILITY ONLY` note
  stating it uses the retired stub, not native `Outbox.mqh` /
  `Telegram.mqh`, and is not contract evidence. The calendar part of
  the former combined outage test was split out, unchanged in
  meaning, as the aligned `test_timezone_less_calendar_refused`, so
  the aligned assertions are not mislabelled legacy. The two updated
  old tests (real verified epoch calendar, genuine two-source clock
  pair) are kept as legitimate strengthenings. This split adds one
  Python test to the combined scope (see counts below).
- **M1 — FIXED by tightening (not merely documented).**
  `checkpoint_load` in `service_contracts.py` now enforces the exact
  envelope keys (`schema|sha256|state_json`), schema 1, SHA-256 of
  the body, the exact 23-field checkpoint body, per-field types
  (integers vs strings, booleans excluded by exact-type checks), a
  non-negative sequence, and at most 256 calendar events with exact
  event keys/types, matching native `LoadCheckpoint`. The one native
  check with no mirror context is documented in the mirror docstring:
  native also requires the checkpoint binding to match the loop
  binding, while the mirror only shape-checks the binding object
  (exactly `server|login|symbol|magic`, all strings). The S3
  checkpoint test now uses a full 23-field state and adds
  extra-field, missing-field, wrong-type, and extra-envelope-key
  tamper rejections (asserts inside the existing test; no new test).
- **M2 — FIXED by tightening.** `validate_clock_against_map` now
  runs a `_map_time` mirror of native `AZMapTime` (Clock.mqh): map
  verified with non-empty id/map_version/evidence id (string or
  present-value pair), non-empty rows, every row epoch-bounded with
  `server_from < server_until`, `utc_from < utc_until`, offset in
  `[-86400, 86400]`, non-empty provenance/version, and
  `server - offset == utc` interval consistency, exactly one
  covering row per sample (ambiguity refused), and the mapped result
  inside that row's UTC interval, before the within-2 s agreement
  check. The module docstring no longer says the calendar/clock
  mirrors match native "exactly"; it lists the checks and the
  binding-shape residual from M1. New mirror refusal asserts
  (unverified map, empty evidence id, ambiguous rows, inconsistent
  row interval) sit inside the existing clock test.
- **M3 — FIXED by tightening.** Currency now requires exactly `A-Z`
  per character (no more `isupper`/`isalpha`, which accept non-ASCII
  uppercase), and ISO digit checks now require ASCII `0-9` only
  (`_is_ascii_digits`; Python `isdigit`/`int` accept Unicode digits).
  New mirror asserts inside the existing calendar test: currency
  `USÉ` refused as `service_calendar_currency`, and a date with
  full-width digits refused as `service_calendar_timezone`.
- **M4 — FIXED (cheap, line-anchored).** `AZHttpHeaderValue` in
  `ClockEvidence.mqh` now only matches a header name at the start of
  a header line (start of block or immediately after `\n`), skipping
  later substring occurrences, so `Date:` inside `X-Date:` or inside
  a header value is refused. Any failure here refuses the evidence,
  so the change stays fail-closed (it also corrects `Age` /
  `CF-Cache-Status` cache detection the same way). New native case
  (1 assert): `X-Date:` with a valid-looking date is refused with
  `service_clock_date`.
- **M5 — FIXED (cheap).** `Loop.mqh` `ParseConfig` now rejects DEL
  (127) in every field (previously only `< 32` was rejected) and
  rejects stray spaces (32) in `config_id`/`config_version`
  (tabs were already rejected as control characters). New native
  cases (2 asserts, after the stop test so they cannot disturb the
  loop trace): a space in `config_id` and a DEL in
  `config_version` are both refused by `ReloadConfig` with the
  last-good config (`cfg-v2` / `2`) kept.

### Updated frozen-contract hashes (supersedes the table above for changed files)

SHA-256 of current working-tree file bytes. Unchanged files keep
their original hashes from the table above; changed files are listed
here with the reason. No wire format, field order, version string,
or checkpoint field list changed in this round — only code and test
expectations — so Task 14 still consumes the same frozen contracts.

| File | SHA-256 | Change reason |
| --- | --- | --- |
| `mt5/Include/AZ03/ServiceInputs.mqh` | `eda6b6b3145eab0c36b9a4be580afb7fa671c3f5a6a640554e86cfab1e4fb6c6` | unchanged |
| `mt5/Include/AZ03/Services/Outbox.mqh` | `ec9653c80beeacfa0da105e031cbc7fe0e8af50b8de081933ae65085e4e7fbca` | unchanged |
| `mt5/Include/AZ03/Services/Telegram.mqh` | `895dc963d73427160517ac3c472a265f604a97d5de69cfcfe5e8efd3422cf344` | unchanged |
| `mt5/Include/AZ03/Services/Loop.mqh` | `bf0c22a01436561c86f750168d9e435faa6ab4d92465019b1767cd52d5b55b9d` | B2 rebuild attach-and-arbitrate, I1 credential reload in Step config block, M5 DEL/space rejection |
| `mt5/Include/AZ03/Services/Calendar.mqh` | `1d70b7e8a4eea6e4550904cd41b601ac7142503448b1c8cb63d0452fdb8f017c` | I2 out-of-week USD High skip before clamping |
| `mt5/Include/AZ03/Services/ClockEvidence.mqh` | `01d9f1cf7b04bbe37c4a446f463c2b505b664d5acf20b7d6f724bc10a9e3580e` | M4 line-anchored header lookup |
| `mt5/Include/AZ03/Services/Credentials.mqh` | `c64c3f41bf92001b31b38a2277d46e08654f64356ea8ce045fcc36318d6472f7` | unchanged |
| `mt5/Include/AZ03/Services/Transport.mqh` | `c4c30a0f9644fce8a575b7e0d81c3c5d835bf479a0db7d53ac9b30d650ee771e` | unchanged |
| `mt5/Include/AZ03/Services/Json.mqh` | `72930a51e844fc16cc5ce9b118ef785f0886b73b51edbcf4734efcaa7d863ebb` | unchanged |
| `mt5/Services/AZ03Network.mq5` | `696f586eface0dce3380dca629b048e491b941ea429afb6f7a93748f1cf13637` | unchanged |
| `mt5/Tests/AZ03/ServiceRuntimeCases.mqh` | `c56a8cef22ddefb2f4a253c25b421ac52539e44869a33cbfc028ef4d6e48db21` | B1 sequence corrections (3,3,4), B2/I1/I2/M4/M5 new cases, clock-map variant helper |
| `src/az03_native/service_contracts.py` | `3fa9693b8495beeb32b87c70af7cea0d8607bc04c536a3f88b9f4399655cec2c` | I2 mirror filter, M1 checkpoint exactness, M2 AZMapTime checks, M3 ASCII checks |

### Updated native suite count (exact arithmetic)

`mt5/Tests/AZ03/ServiceRuntimeCases.mqh` now contains **123**
`AZAssert(` occurrences (counted by grep; all straight-line, none
inside a loop): 59 original S3 + 64 fix-round. Fix-round breakdown:
B2 rebuild 43 (validated missing/corrupt 14 including per-loop
setup, unvalidated missing/corrupt/substituted 29 including
per-loop setup), I1 credential reload 17, I2 boundary calendar 1,
M4 line-anchored header 1, M5 config id/version 2. Total:
**141 (S2) + 123 = 264**, `expected_failures` 0.
`mt5/Tests/AZ03/suites.json` services `case_count` updated
200 -> 264; the S3 and S2 Python suite-arithmetic tests assert
123 and 264 respectively. B1 changed values only, not the count.

### Tests — commands, counts before/after (same test prefix as above)

```
cd ~/workspace/az03/d769dc3
PYTHONPATH=src:tests:scripts ~/workspace/az03/.venv/bin/python -m pytest -q \
  tests/test_az03_native_service_s3.py \
  tests/test_az03_native_service_contracts.py \
  tests/test_az03_native_service_s2.py \
  tests/test_az03_native_control_pack.py \
  tests/test_az03_native_migration.py \
  tests/test_az03_native_migration_strict.py \
  tests/test_az03_native_migration_receipt.py \
  tests/test_az03_native_legacy_ownership.py \
  tests/test_az03_native_send_exclusion.py \
  tests/test_az03_native_installer.py \
  tests/test_az03_native_controller.py \
  tests/test_az03_native_execution.py
```

- Before this round: **148 passed, 4 failed, 10 skipped**.
- After this round: **149 passed, 4 failed, 10 skipped**. The +1
  pass is exactly the I3 split (one combined contracts test became
  one aligned calendar test plus one legacy stub test); the 4
  failures are the same pre-existing PowerShell-missing tests (3
  provisioner, 1 execution-tester capability) as before, unchanged
  in cause. No regression in RED + S2 + Task 13 + S3 scopes.
- Scoped Ruff (changed Python files only, same command as above
  with `ruff check`): **all checks passed** after fixing 3 long
  lines introduced in this round.

### Files changed (working tree only, this round)

- `mt5/Include/AZ03/Services/Loop.mqh` — B2, I1, M5.
- `mt5/Include/AZ03/Services/Calendar.mqh` — I2.
- `mt5/Include/AZ03/Services/ClockEvidence.mqh` — M4.
- `mt5/Tests/AZ03/ServiceRuntimeCases.mqh` — B1 corrections + all
  new native cases (123 asserts total).
- `mt5/Tests/AZ03/suites.json` — services 200 -> 264.
- `src/az03_native/service_contracts.py` — I2, M1, M2, M3 mirrors.
- `tests/test_az03_native_service_s3.py` — mirror updates, suite
  arithmetic 264, native-source checks for the fix-round behaviours.
- `tests/test_az03_native_service_contracts.py` — I3 renames/split.
- `tests/test_az03_native_service_s2.py` — suite arithmetic 264.
- This report (this appended section only; original sections above
  untouched).

Not changed: `Execution.mqh` (O1 untouched), `Outbox.mqh`,
`Telegram.mqh`, `Credentials.mqh`, `Transport.mqh`,
`ServiceInputs.mqh`, `HEAD/` snapshot tree, and no file outside the
working tree. No push, no PR, no merge.

### Still outstanding (unchanged by this round, owner + next step)

- Native services suite (**264** assertions, re-derived above) +
  standalone service compile (0 errors / 0 warnings): outstanding
  Windows gate, via `scripts/test_az03_mql5.ps1 -Suite services`.
  Python mirrors are source-consistency checks only, never native
  proof. The new native cases in this round (especially the B2
  rebuild, I1 rotation-delivery, and M5 DEL cases) are therefore
  unproven until that Windows run; nothing here claims otherwise.
- Real Observe (at least 2 full server trading days + 1 rollover +
  1 accepted setup), a real PowerShell installer run, and a real
  Telegram send (only with separate permission) are still
  outstanding and are not claimed here; no synthetic data was
  presented as Observe evidence.
- Task 13 observation O1 (reconciliation-sequence increment after
  durable commit) remains OPEN, exactly as handed over.
- Fixed parameters were not changed: NAS100 AZ03, TP 2.25R,
  structural SL buffer `max(tick, 0.25 original ATR)`, price risk
  near / not over planned 100 USD at entry quote (fees/swap/slippage
  separate), no numeric position cap, regional one-fill/new-structure
  locks, BE only after a separate earlier close > 1R then
  sweep/rejection 6 contiguous candles body >= 0.25 original ATR,
  manual orders explicit consent and SLTP only preserving TP/volume.
