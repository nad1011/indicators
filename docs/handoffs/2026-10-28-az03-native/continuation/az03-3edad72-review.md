# AZ03 independent delta review — 3edad72

Reviewed `d3afe18..3edad72` in `C:/Dev/indicators/.worktrees/az03-native` against the approved 2026-10-24 design and main/services/monitoring plans. Core Tasks 1–12 were accepted before this delta and were not reopened beyond integration boundaries. The continuation reports are claims, not independent native evidence.

**Verdict: changes requested.** Task 13 still lacks the current execution-197 and management-403 native regressions. Later work contains some working offline components, but services, migration, launcher handoff and release certification have material implementation gaps. These gaps cannot be resolved merely by running the pending Windows tests. Keep Observe and the production adapter disarmed.

## Prioritized findings

### 1. P1 — The service cannot provide the native runtime's required inputs

`mt5/Include/AZ03/Services/Loop.mqh:12` defines `AZServiceSnapshot` again after including `Types.mqh`, which already defines that type at `mt5/Include/AZ03/Types.mqh:453`. The new definition has unrelated fields. This is a source-level type-definition collision, independently of the missing native compile evidence.

`mt5/Services/AZ03Network.mq5:15` uses EA-style `OnInit`/`OnTimer` callbacks, without `#property service` or a service `OnStart`. Even after correcting those compilation/program-type problems, `CAZServiceLoop::Step` at `Services/Loop.mqh:29` only copies in-memory queue counts and returns. It never calls transport, credentials, `Outbox.Next`, Telegram, calendar or clock acquisition; never checkpoints; and never publishes a committed snapshot.

The existing consumer requires an entirely different, bound binary contract: `mt5/Include/AZ03/ServiceInputs.mqh:67` reads `service.bin`, and lines 29–40 decode binding, sequence, clock map/proof, calendar intervals, configuration versions and expiry. No new producer writes that contract. Starting the current program cannot produce calendar/time readiness or deliver notifications. This fails S1–S3 integration and main Task 14's dependency gate; a provisioned credential file on Windows cannot supply the missing code.

The service include closure itself contains no Broker/Execution adapter. Keeping HTTP outside the EA is correct, but dependency separation is only one requirement.

### 2. P1 — Migration discards the state needed to preserve consumed regions and attempts

`src/az03_native/migration.py:67` reduces the legacy state to halt/intent/amendment, a **count** of consumed regions and binding. It drops the actual consumed rows, attempts, `last_close`, tracked position/manual evidence and source-file hashes. The reference is recorded as a string rather than verified source bytes. The staged handoff at line 133 contains only the artifact hash, binding and creation time, with no import payload or artifact path.

`mt5/Include/AZ03/Migration.mqh:25` checks substrings and then only increments owner generation and resets journal sequence. It does not import consumed regions, attempts, feed/last-close state, mode, or any other migration data; does not verify the artifact checksum/binding; does not persist a one-time import marker. `Controller.mqh:334` initializes or loads its own journal without calling this importer, and neither the EA nor panel includes/calls `AZImportMigration`.

Trigger: migrate a legacy book containing consumed regions or previous attempt IDs. The native book cannot receive those locks and can later reconsider already consumed structures. No actual cutover occurred, so this is an unmet cutover prerequisite rather than evidence of a current duplicate trade. It violates Task 14's explicit exact-preservation tests and the one-fill/new-structure contract.

Parent's focused synthetic reproduction confirms the prepared artifact keeps only `consumed_count`, not consumed rows/attempts/last close (`.tmp/az03-3edad72-migration-probe.json`). No account was contacted.

### 3. P1 — Ownership handoff has no atomic exclusion with legacy sends

`src/az03_native/migration.py:121` verifies caller-supplied data, then rewrites config and handoff directly at lines 132/140. It acquires no bot/process/ownership lock, checks no running trader, rechecks no current legacy state and creates no backup or atomic commit. It also does not compare the supplied `home`'s current binding with the artifact before fencing it.

`src/az03_mt5/ownership.py:51` introduces `python_write_guard`, but no production call site uses it. `execution.py:238` and `:505` only read ownership immediately before `order_send`; `runtime.py:429` checks before acquiring the bot lock. Manual BE still sends directly at `manual_be.py:339`, relying on preceding `enabled()` reads through its gates. None shares a lock with migration or the native owner.

Race: a Python send passes its final owner read; migration stages `handoff_pending` and returns while that send is still permitted to enter the broker. A flat envelope read earlier does not fence that send. Another home for the same bound account is also unaffected by this home-local owner marker. The adopted ruling expressly requires OS lock first, reread, action and send-boundary exclusion. Its state machine and atomic handoff are not implemented. Current native disarmament limits immediate consequences; it does not make the cutover safe.

`verify_migration` at lines 98–117 additionally treats missing `positions`/`orders`/`amendments` as empty and validates only a numeric age, not fresh complete broker/clock/daily evidence. Parent's synthetic envelope containing only schema, binding and age zero is accepted. Preparing a stale artifact and applying it later never detects intervening consumed-state changes.

### 4. P1 — The certificate can pass with no hashes or actual native results

`src/az03_native/certificate.py:31` treats any truthy `native_report` as evidence, and line 33 permits missing hashes because `None == None`. Missing parity/calendar proof flags are treated as clear. There is no source/binary verification, native acceptance/nonce/build validation, required suite/count coverage, parity report audit, services/browser evidence, migration audit, or spec coverage matrix. Observation consists of caller-supplied summary fields without continuous interval evidence.

Parent reproduced `certify({}, {"native_report": True}, {"complete_server_trading_days": 2, "rollover_observed": True, "accepted_setup_observed": True})` returning `status="passed"` and `live_activation_allowed=True`, with all artifact hashes null. No activation occurred. This violates Task 15's evidence aggregation and exact artifact gates.

The current EA still independently refuses a production activation producer: `Controller.mqh:364` accepts activation evidence only in the isolated Tester namespace. Do not infer that this false certificate currently activates a real EA. Both the certificate and its eventual production integration remain unfinished.

### 5. P1 — The served dashboard blocks its own JavaScript

`src/az03_native/monitor_web.py:29` sends `Content-Security-Policy: default-src 'self'`. `src/az03_native/ui/monitor.html:28` contains only an inline script, and line 7 an inline stylesheet, without an allowed hash/nonce or external asset. Browsers block both. The page remains at `Loading…`; it never fetches telemetry or handles Refresh.

Parent's real headless Edge reproduction confirmed zero `service.snapshot` calls and explicit CSP console rejections (`.tmp/az03-3edad72-browser-probe.json`). The two so-called browser tests inspect strings only and cannot catch this. M2 is not a functioning browser deliverable yet.

### 6. P1 — The advertised services/migration native gates are not executable

`scripts/test_az03_mql5.ps1:3` excludes `services` and `migration` from `ValidateSet`; `mt5/Tests/AZ03/suites.json:1` has neither suite; `mt5/Experts/AZ03Harness.mq5:125` includes only the prior core case files. Consequently the reported `-Suite services` command is rejected before running MT5. `MigrationCases.mqh:11` is a comment list, with no executable assertions or callable case function. `ServiceCases.mqh:12` has a handful of assertions but is never dispatched and does not exercise the production loop.

The runner's header enumeration at `scripts/test_az03_mql5.ps1:201` is nonrecursive, so the new `Services/*.mqh` directory is also absent from its copied/hashed native closure. These are missing suite/runner implementation, not merely unavailable environment evidence. Both companion native gates must exist before their Windows results can be requested.

### 7. P2 — Queue and readiness helpers do not implement their claimed contracts

These issues remain after the main loop is wired:

- `Services/Outbox.mqh:41` stores records only in an array. There is no file reader, durable ack/cursor, restart reconstruction, quarantine record or audit persistence. The test named restart dedupe enqueues twice into the same instance. `Next` at line 69 fills only `event.id`; `Telegram.Deliver` at line 40 rejects the resulting empty event name. It does not consume/decode the EA's actual committed wrapper records from `Telemetry.mqh:65`/`:181`.
- `Services/Telegram.mqh:55` accepts a substring `"ok":true` without parsing `result` or recording `message_id`; it can accept malformed/no-result JSON. The Python mirror at `service_contracts.py:128` requires a parsed `result`, so its passing test does not verify native behavior. HTTP 400/429/500 become uncertain rather than implementing the declared known-failure/retry handling; no retry-after parser is present.
- `Services/Calendar.mqh:23` checks only substrings, then hardcodes `thisweek` and one event. It never parses dates, verifies the current week, computes ±2-minute exclusion intervals, establishes 12-hour freshness, or constructs the shared `AZCalendarEvidence`. The existing provider's explicit-offset event dates are not the required invented top-level timezone/week markers. A string containing the expected words can be trusted without any valid event timestamps.
- `Services/ClockEvidence.mqh:37` accepts a single sample without checking local/reference skew. Multiple samples compare changes in the average of local and reference clocks, rather than their offset; consistently wrong clocks pass. Missing/future timestamps and unknown sources are not rejected. No Cloudflare/Google acquisition or independent dual-source proof exists.
- `Services/Credentials.mqh:56` concatenates text-file lines before splitting on newline, losing the delimiter needed by its parser. The provisioner writes `token=dpapi:...` at `scripts/configure_az03_native_services.ps1:31`, but the loader contains no decryption step and no path supplies a usable endpoint to Telegram. This contradicts the plan's explicit warning that existing DPAPI ciphertext is not assumed readable by native MQL5.

S1–S3 are partial primitives/placeholders, not complete services awaiting only native compilation. Do not use the Python mirror's tests as port verification.

### 8. P2 — Monitoring data and installer claims exceed the implementation

`telemetry.py:77` uses the correct native filenames and `read_committed_snapshot` checks the actual sequence/generation/hash marker contract. No filename incompatibility was found. The server is separate from trading, binds loopback and refuses its mutation methods.

However, `read_snapshot` at line 110 marks any first committed file fresh with age zero, irrespective of how long the EA has been stopped. There is no cold-start heartbeat-age evidence; root/file reparse checks and bounded snapshot reads required by M1 are absent. `read_events` at line 144 reads arbitrary `.jsonl` records without native wrapper checksum/event decoding, committed-prefix validation or binding checks, including archived uncertain tails. Above 1 MiB it skips the entire growing journal, losing the latest events instead of obtaining a bounded tail.

`monitor_service.py:51` substitutes open `account_positions` for deals, and `days` only echoes an argument; it filters no history. `monitor.html:33` displays summary flags and bot positions/events only. Native mode/readiness, floors/headroom, timing, full account/manual inventory, deal costs and notification status are not presented. The JS `positions || account_positions` always selects the published positions array, including when it is empty, so independent manual/account positions disappear from that section.

`scripts/install_az03_native_monitor.ps1:34` only prints a sentence in Apply mode. It creates no config, launcher, shortcut, backup or ownership/listener check. `scripts/install_az03_native.ps1:32` likewise only prints; it copies no EA files. `monitor_install.py:55` returns a hypothetical `applied=True` without invoking either installer. The tests exercise that return value/static strings, not installer operations. M3 and native installation are placeholders.

## Progress matrix

| Planned work | Actual status | Remaining gate |
| --- | --- | --- |
| Core Tasks 1–12 | Implemented + verified previously, accepted before this delta | Preserve accepted evidence; no fresh broad rerun claimed here |
| Task 13 | Partial verification | Current native execution 197 + management 403 regressions; retain withheld approval and default Observe |
| S1 transport/credentials | Partial primitives | Valid native service build/entrypoint, usable local provisioning, native integration/test isolation |
| S2 notifications | Placeholder integration; in-memory queue | Actual committed outbox consumption, durable acknowledgements/cursors, verified Telegram parsing, restart/fault native tests |
| S3 clock/calendar | Placeholder acquisition/loop; unsafe validation helpers | Shared typed contract and service.bin publisher, real bounded acquisition/scheduling, rejection/freshness tests |
| M1 telemetry adapter | Partial | Real committed events, heartbeat age, bounded/reparse-safe access, native schema integration |
| M2 monitor HTTP/UI | HTTP read-only routing implemented and offline-tested; UI broken | Fix CSP, required presentation, real browser/native producer exercise |
| M3 launcher | Placeholder | Implement actual validated reversible handoff and test operations |
| Task 14 migration | Partial owner checks + offline artifact skeleton | Exact lock/attempt import, atomic exclusion, full evidence validation, EA import wiring and real native suite; cutover remains pending |
| Task 15 certificate | Placeholder trust logic | Fail-closed artifact/evidence aggregator + spec matrix; all native/service/browser/migration gates |
| Forward Observe/rollover/accepted setup | Pending external | At least 2 complete same-broker server trading days, a real rollover and an accepted setup; continuous coverage evidence |
| Live activation | Pending external and implementation | Clear all Important/Critical findings and release prerequisites, then explicit user activation; no current authorization inferred |

## Evidence and report accuracy

No MT5/account/terminal/network actions, financial/research runs, source/index/HEAD changes, installer execution or agent delegation were performed by this review. The only written file is this report. Parent handled focused offline tests and PowerShell parsing: 129 passed/6 skipped, a separate legacy regression set 60 passed, and four PowerShell files parsed with zero errors. Parsing is not installer execution; skips are not native passes. Parent also supplied the isolated browser and synthetic migration/certificate reproductions cited above. No broad suite was rerun for this review.

The continuation correctly discloses no cutover, no real Telegram delivery, no real Observe coverage and missing current execution/management runs. Those limitations must remain. But statements such as services being implemented with only environment limitations, Windows installers implementing the tested mirror, the EA importing a staged handoff, monitoring showing the full required fields and a genuine certificate being pending overstate the current code. The native suites described as waiting to run are partly unregistered or comment-only. Correct the reports to distinguish missing production implementation from missing environment validation.

Declined/out of scope: implementing fixes, pulling additional branches, touching the evaluation terminal/account, running native tests, changing strategy parameters, enabling Live, applying a migration, provisioning credentials or sending Telegram. This review does not certify accepted core code, broker clock truth or strategy performance anew.
