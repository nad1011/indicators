# ROUND23 Item 2 — Legacy restart combined assertion: diagnosis + fixture fix

Date: 2026-11-01. Tree: `~/workspace/az03/1e3f488/` (base remote head
`1e3f488cc2b3c7a165dab8d3dce80baffd56d52e`, branch `feature/az03-native-mql5`).
No push. Live disabled. **Native is NOT RUN on this Linux machine
(no Windows/MT5/MetaEditor/PowerShell/Wine/runner/private state); nothing
below is a native PASS claim. Windows must rerun the services suite to
prove closure (see §7).**

## 1. The assertion and its four conjuncts

`mt5/Tests/AZ03/ServiceRuntimeCases.mqh:498` (after this change; was :463
at the ROUND22 head, :476 in this tree before the edit):

```cpp
AZAssert(r20leg_step && !r20leg_loop.ProducerConfigured()
         && r20leg_loop.LastError()=="operating_http_proof" && !r20leg_cov_ok,
         "round20_legacy_restart_producer_not_restored");
```

| Conjunct | What it reads | Traced to |
| --- | --- | --- |
| (a) Step success | `r20leg_step`, return of `CAZServiceLoop::Step` | `mt5/Include/AZ03/Services/Loop.mqh:1580` — `Step` ends `snapshot=m_snapshot; return true;` unconditionally (early returns at :1320/:1322 also return true). Structurally cannot be false short of a fatal. |
| (b) Producer not configured | `r20leg_loop.ProducerConfigured()` = `m_producer_configured` | `Loop.mqh:1249`; set true only at the end of `ConfigureProducer` (`Loop.mqh:851`, success tail). |
| (c) Last error code | `r20leg_loop.LastError()` = `m_last_error` | `Loop.mqh:1313`; set by the clock branch (`:1454` producer path, `:1515` legacy path), the calendar branch, or the publish tail (`:1579`, only on publish failure). |
| (d) Coverage lookup fails | `r20leg_cov_ok` from `ProducerCoverage` | `Loop.mqh:1252-1255`: if `!m_producer_configured` it fails at once with `operating_producer_config`. So (d) is entailed by (b); (d) can only fail independently if the producer were configured. |

## 2. What the Windows diagnostics JSON already showed — and did not show

`round22-windows-diagnostics.json` / `round22-windows-results.json` record
only the bare outcome for this assertion:

- `round20_legacy_restart_producer_not_restored` → **FAILED**
  (journal wall time 19:39:14.084 in the services run).
- The three immediately preceding asserts in the same block all **PASSED**:
  `round20_legacy_restart_home_provisioned`,
  `round20_legacy_restart_journal_absent_home`,
  `round20_legacy_restart_loop_configured`.

There is **no per-conjunct evidence** in either JSON: no logged Step
boolean, no `ProducerConfigured()` value, no `LastError()` string, no
coverage error code. The setup therefore demonstrably reaches the
restart Step (home minted, journal deleted, loop configured), and the
failure is inside that Step's outcome — but which conjunct was unknown
until the code trace in §3. The ROUND23 brief's warning was honoured:
the expected code was **not** taken from the assertion name; it was
derived from the code path, and §3 shows the old Step never reached the
path that could produce it at all.

## 3. Finding: the failing conjunct is (c), caused by a setup defect

### 3.1 The old Step at t0 never ran the producer path

The legacy home is minted through a real `CAZServiceLoop`, so unlike the
ROUND18 restart home (minted through a bare `CAZClockProducer`, no
service publication), it carries `service-state.json` and `service.bin`.
The minting loop's Step 2 (pair at `t0+1`, `renew_seconds=300` from the
provisioned policy at `ServiceRuntimeCases.mqh:247`) sets
`m_next_clock = t0+1+300 = t0+301` (`Loop.mqh:1514`) and its publish tail
saves a checkpoint with `m_next_clock=t0+301`, `m_next_calendar=0`
(calendar never ran), `m_next_config=t0+300`.

On the restart loop, `Configure` calls `LoadCheckpoint`
(`Loop.mqh:646`), which restores exactly those values:

```cpp
m_next_calendar=next_cal; m_next_clock=next_clock; m_next_config=next_cfg;
```

and Configure's matching-recovery branch (checkpoint sequence == published
sequence) does **not** reset them — only the adopt branches zero them.
So the fresh restart loop enters its Step with
`m_next_clock=t0+301`, `m_next_calendar=0`, `m_next_config=t0+300`,
`m_last_served=""`.

The old restart Step at `t0` then:

1. **Skips the config block** (`t0 < t0+300`), so `ReloadOperatingPolicy`
   never runs and `m_operating_policy_loaded` stays false. The producer
   clock gate (`m_observation_source!=NULL && m_operating_policy_loaded`,
   `Loop.mqh:1440`) can therefore never open.
2. **Selects the calendar action, not clock**: `clock_due` is false
   (`t0 < t0+301`) while `calendar_due` is true (`t0 >= 0`), and the
   cycle order (delivery, clock, calendar) picks calendar.
3. Runs the calendar branch: map loads, `AZMapTime` maps `t0`, the
   shared fake transport (status 200, body `"{}"`, headers from the
   first block) replies, and `AZParseCalendar` refuses a non-array body
   (`mt5/Include/AZ03/Services/Calendar.mqh:133`) with
   **`service_calendar_malformed`**. Hence `m_last_error =
   "service_calendar_malformed"`.

Predicted old-Step conjunct values:

| Conjunct | Value | Why |
| --- | --- | --- |
| (a) Step | true | `Step` always returns true (`Loop.mqh:1580`). |
| (b) not configured | true | `ConfigureProducer` is never called by the calendar action. |
| (c) `LastError()=="operating_http_proof"` | **FALSE** | Actual value is the calendar code, predicted `service_calendar_malformed`. This is the single failing conjunct. |
| (d) coverage fails | true | Follows from (b) via `Loop.mqh:1252`. |

Note the trap this exposes: (b) and (d) held *trivially* — the producer
was unconfigured because nothing ever tried to configure it, not because
a restore was refused. The old assertion therefore did not test what its
name claims, in either direction.

### 3.2 The expectation itself is NOT wrong — no design-owner finding

Once the Step actually takes the producer path, the expected code is
exactly what production code produces, by this path
(`Loop.mqh:1453-1454` → `OperatingProducerStep` `:1273` →
`ConfigureProducer` `:851` → proof-writer `Begin` →
replay-cursor `Advance` → `FoldOne` http branch):

- Stored http proofs carry the shared fake transport's hardcoded windows
  `start_msc=0, end_msc=1` (`mt5/Tests/AZ03/FakeTransport.mqh:28`).
- Their bracketing quotes carry real `GetTickCount64()` uptimes from the
  minting Steps (large, positive).
- `FoldOne` refuses at `mt5/Include/AZ03/OperatingClock.mqh:1534-1535`
  (`before.observed_uptime_msc > request_start_uptime_msc`) with
  `operating_http_proof`.
- `Begin` preserves a non-empty error code, `ConfigureProducer` returns
  false, `m_producer_configured` stays false, and the clock branch sets
  `m_last_error = "operating_http_proof"`. The publish tail (`:1579`)
  only overwrites on publish failure; a successful publish leaves it
  untouched.

So this is a **setup defect, fixed in the fixture** — not an expectation
change, not a guard weakening, and not a production change. No
DIAGNOSTIC-CARRY/OPEN item arises for a design owner from this item.
(Residual honesty note: the traced old-Step code is
`service_calendar_malformed` only if `AZMapTime` succeeds for `t0` in the
calendar branch; if it did not, the code would be a clock code instead.
Either way it is not `operating_http_proof`, so the failing conjunct is
(c) regardless, and the new diagnostic print in §4 settles the exact
string on the Windows rerun.)

### 3.3 Why the ROUND18 restart block passed while this one failed

The ROUND18 block's home was minted without a service loop, so it has no
checkpoint: its restart loop starts with `m_next_* = 0`, its Step at `t0`
runs the config block, loads the policy, finds clock due, and restores
via the producer path. The legacy block differs precisely in carrying a
minting-loop checkpoint — the scheduling state, not the proof stream,
is what diverted its Step.

## 4. Diagnostics added (nonsecret)

`ServiceRuntimeCases.mqh:497`, immediately before the combined assert,
in the existing `Print("AZ03 ... stage=...")` style used by
`ClockIntegrationCases.mqh` / `ClockProducerCases.mqh`. It logs every
conjunct separately plus the action actually selected — no binding,
server, login, or other secret material:

```cpp
Print("AZ03 round23_item2 stage=legacy_restart_conjuncts step=",(r20leg_step ? 1 : 0),
      " configured=",(r20leg_loop.ProducerConfigured() ? 1 : 0),
      " action=",r20leg_loop.LastAction(),
      " last_error=",r20leg_loop.LastError(),
      " coverage_ok=",(r20leg_cov_ok ? 1 : 0),
      " coverage_error=",r20leg_cov_error.code);
```

Expected output on the fixed Step (§5): `step=1 configured=0
action=clock last_error=operating_http_proof coverage_ok=0
coverage_error=operating_producer_config`. If Windows instead shows
`action=calendar` or any other `last_error`, the §5 fix is disproven and
must be reported back as still-open — the print exists so that verdict
is checkable rather than asserted.

## 5. Fix applied (fixture only)

File: `mt5/Tests/AZ03/ServiceRuntimeCases.mqh` only. Production files
untouched; no guard, gate, or error expectation changed.

- The restart Step now runs at **`t0+301`** with a bound quote at
  `t0+301` (was `t0`), and a `ROUND23 Item 2 FIX` comment block above it
  records why the time matters so it is not "simplified" back to `t0`.
- Why `t0+301` works: the config block runs (`t0+301 >= t0+300`), so the
  policy loads (descriptor verification; journal absent, so
  journal-verified stays false, as before); clock is due
  (`t0+301 >= t0+301`) and wins the cycle before calendar; the producer
  path runs and `ConfigureProducer`'s writer-Begin fold refusal is what
  the assertion now genuinely exercises.
- Side-effect check: the restart Step takes the producer path and fails
  inside `ConfigureProducer` before any HTTP request, so the shared fake
  transport's request count and scripted state are untouched for the
  following blocks; the later calendar block still sets its own
  scripted body/headers explicitly. The `r18d` blocks use the 9817 home,
  not the legacy home, and are unaffected.

## 6. Verification on Linux

- **Assert counts (comment-stripped, `AZAssert\(` occurrences):**
  `ServiceRuntimeCases.mqh` **175 before → 175 after**. The change adds
  a `Print` and a comment and alters a Step time; no assert was added,
  removed, or renamed.
- **`suites.json` disposition:** untouched and byte-identical; git blob
  still **`4db82da2c87bcf54e2e8472278fb2513f17a1281`** (services
  registry still 372). No count pin was moved to meet any result.
- **Python tests:** `tests/test_az03_native_service_s2.py` +
  `tests/test_az03_native_service_s3.py` → **19 passed**. Combined run
  with `tests/test_az03_native_service_contracts.py` → 64 passed,
  3 failed; the 3 failures are pre-existing Linux-environmental
  PowerShell/Windows-ACL provisioner tests (they shell out to
  `powershell`, absent on Linux) and are unrelated to this change —
  no Python file was touched, so no Python mirror was updated and no
  scoped Ruff run was required (nothing to lint).
- **Research DB side effect:** `data/processed/nas100.sqlite` SHA-256
  unchanged (`89660043f2082f7c917bf3acbd245cc1bc69f049d28b603533922510c5a096b2`
  before and after); no `-wal`/`-shm` sidecars present.
- **Native: NOT RUN.** This machine cannot compile or run the MQL5
  harness. The diagnosis in §3 is a code trace, not observed native
  output; the predicted old-Step values and the predicted fixed-Step
  print line both await Windows confirmation.

## 7. What Windows verification is still owed

1. Recompile (EA, service, harness) at 0 errors / 0 warnings, then run
   the **services suite** and confirm
   `round20_legacy_restart_producer_not_restored` **passes**.
2. Capture the new `stage=legacy_restart_conjuncts` print for that run
   and confirm it reads `step=1 configured=0 action=clock
   last_error=operating_http_proof coverage_ok=0
   coverage_error=operating_producer_config`. Any deviation (in
   particular `action=calendar`, or a different `last_error`) reopens
   this item with the print as evidence.
3. Confirm the neighbouring asserts still pass
   (`round20_legacy_restart_home_provisioned`,
   `round20_legacy_restart_journal_absent_home`,
   `round20_legacy_restart_loop_configured`, both ROUND18 restart
   asserts, and the `round18_item3` asserts) and that the services
   registry count stays 372.
