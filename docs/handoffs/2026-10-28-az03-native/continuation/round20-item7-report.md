# ROUND20 Item 7 — Runtime completion and performance (implementer report)

- Base: `d4f497c` (`feature/az03-native-mql5`), local tree
  `~/workspace/az03/d4f497c/` only. Older trees untouched.
- Starting point (per task, verified from `suites.json`): total **3719**
  (contracts 135, broker_sessions 134, strategy 588, controller 338,
  clock_integration 96, services 372, clock_producer 85).
- Status: instrumentation added in code; **all native cases NOT RUN on
  this machine** (no MT5 / MetaEditor / PowerShell / Wine / runner /
  private state) and **compilation is unproven here**. Nothing below is
  Windows/MT5 proof, release certification, or native acceptance.
- Hard rules kept: no push, no Live enablement, no production EA attach
  or AlgoTrading change, no migration commit (Observe-only), no real
  Telegram send, no real trade/SLTP, no trust-key action. No guard or
  production bound loosened (258 bound, 600/300/3000 clock limits,
  2000 ms agreement, `release_producer_unavailable` refusal,
  Tester-only EffectiveLive, 1 GiB/record/batch limits, USD1000/order
  risk budget, TP 2.25R, structural SL, liquidity BE, regional locks,
  daily 3%, floor 90000, buffer 200). No tracked runner script timeout
  changed. No private bindings/journal/ledger/account/credential/key/
  binary/`.tmp` content in any file written. All previous reports and
  old evidence preserved.
- Touch disclosure (task requirement): this item **does** touch Item 4's
  file, `mt5/Tests/AZ03/StrategyCases.mqh`, because the strategy
  timeout window is the corrupt-restore loop inside that file and the
  section prints must live there. The change is additive Prints plus
  one statement split with preserved JSON order (§6); no Item 4
  assert, formula, diagnostic, or count was changed. It does **not**
  touch Item 2's production file `mt5/Include/AZ03/OperatingClock.mqh`
  — Item 2's `Advance` fix stands untouched, and no production file
  at all was changed by this item (see §6 for the justification).
  `ClockProducerCases.mqh` / `ClockIntegrationCases.mqh` changes are
  likewise additive Prints only.

## 0. Counting reconciliation (read this before the traces)

The harness (`mt5/Experts/AZ03Harness.mq5:169-172`) asserts
`actual_native_version` first, then runs one suite; the summary
`case_count` is `az_assertions`, which **includes** that version
assert. Registry totals equal summary counts for completed suites,
and the review states extracted journal assertions start at the
version assert. Journal counts below are therefore read as
**version-inclusive**:

| Suite | Journal | = version + file asserts | Last logged file assert |
|---|---|---|---|
| clock_producer | 33 | 1 + 32 | `clockprod_proves_coverage_advance` (`ClockProducerCases.mqh:259`) |
| clock_integration | 72 | 1 + 71 | `clockint_bar_developing_h1_exemption` (`ClockIntegrationCases.mqh:1039`) |
| strategy | 486 | 1 + 464 + 21 | `strategy_bad_step_valid_retry_6` (`StrategyCases.mqh:311`, variant 6) |

Consequences, stated plainly:

- Producer: the task's framing is exact under this reading — the next
  source block is the second writer's Configure/Begin.
- Integration: the next file assert after the last logged one is
  `clockint_bar_no_late_signal` (`:1041`), then the orphan section.
  The 9 integration failures (asserts 17–48) all precede the bar
  section, so the timeout is **not** in the Section B Timer block
  itself — that block already finished (failing, under ROUND19 code).
- Strategy: this **corrects** Item 4's report §5 arithmetic, which
  read 486 as 464 + 21 + 1 further assert into the corrupt loop.
  Under version-inclusive counting, 486 = 1 + 464 + 21 exactly, so
  the timeout window is the corrupt-restore loop's variant 0 work
  (Seed, Restores, Steps) **before its first assert**, not one
  assert into it. If Windows extraction in fact excludes the version
  assert, the last logged asserts would instead be
  `clockprod_global_stream_restart_sequence_not_reset`,
  `clockint_bar_no_late_signal`, and
  `strategy_corrupt_restore_rejected_0` respectively. The new
  diagnostics bracket **both** readings: the producer restart prints
  bracket Begin, the integration bar print sits after the latebar
  assert, and the strategy corrupt-start print precedes corrupt
  variant 0 — so either reading is located by the same rerun.

No deadlock is inferred from any last print. Each trace below walks
forward from the last print through the code that actually runs
next, with loop bounds.

## 1. Per-suite trace from the last print forward

### 1.1 clock_producer — verdict: FINITE (with one formal caveat, §2)

Last print: `clockprod_proves_coverage_advance` (file assert 32).
Next code (`ClockProducerCases.mqh:264-272`): a second writer on the
**same** home — `store2.Configure(home)` →
`writer2.Configure(store2, home, binding)` → `writer2.Begin(lineages)`
→ `writer2.NextSequence()`, then a restart commit, then the
remaining 52 file asserts (wrapped preflight, empty/absent
artifacts, exact-head replay, wrong-symbol, narrow/wide, renewal,
retry, coalesce, orphan, frozen, pending, corrupt, big-1024,
path-bound, coalesce256, restart-restore).

`Begin` (`OperatingClock.mqh:2255-2270`, `BeginStep` just above it)
loops `BeginStep` while status is PENDING with a **1,000,000 guard**.
Each `BeginStep` runs exactly one cursor `Advance`
(`OperatingClock.mqh:1860-1990`). After Item 2's fix, `Advance`
no longer resets the walk on every unverified call (the ROUND19
PENDING-forever defect: pre-fix `Advance` called `BeginScratch` on
every call while unverified, so a multi-batch scratch replay read
only its last batch forever — that defect, not a deadlock
inference, was the ROUND19 producer timeout mechanism, and it is
already fixed in this tree; this item does not re-fix it):

- Walk phase: one batch per `Advance` call, frontier advancing one
  link per call, until genesis (or the verified prefix) is reached
  and the pending queue anchors forward. Terminates in ≤ B calls,
  B = batches in the head's stream.
- Fold phase: one pending batch (≤ 256 records) per call, until the
  last batch, where the chain-end check returns READY or
  `operating_head_digest` ERROR. Terminates in ≤ B calls.
- The main stream at this point has 14 retained records
  (`clockprod_retained_record_count`, `:250`), so B ≤ 14 (each batch
  holds ≥ 1 record), hence `Begin` terminates in ≤ 2·B + 1 ≤ 29
  `BeginStep` calls — four orders of magnitude inside its guard.
  Each call is bounded: one batch read (≤ 1 MiB), one batch decode
  (≤ 256 records), one fold batch (SHA256 per record, artifact reads
  ≤ 1 MiB each for HTTP records).
- `Begin` on an empty home (the later wrong-symbol / narrow / big
  homes) returns READY immediately (`LatestHeadPresent` false) with
  no walk at all.

Remaining heavy work after the restart block, all bounded:

- Exact-head replay: `ResetAndVerify` on the 15-record stream
  (walk ≤ B batches + fold 15 records).
- Coalesce256 (`ClockProducerCases.mqh:625-694`): a 521-record
  stream (pair 7 + seed 1 + 255 steps + 3-record seal batch).
  `ResetAndVerify` walks ≤ ~260 batches and folds 521 records;
  the sliced cursor loop (`:692`) and writer `BeginStep` loop
  (`:693`) each carry a 100,000 guard and advance one batch per
  call, so each terminates in ≤ ~520 calls. The existing asserts
  require `rb_calls > 10`, consistent with a multi-batch walk.
- Big-1024: one quote commit, one coalesce commit refused by the
  1024-ref count before replay, then `ResetAndVerify` of a
  2-record stream returning ERROR. No large replay.
- Path-bound section: file operations only; the one loop,
  `AZPathPadRelative` (`:145-153`), carries a 10,000 guard.

**Finite, with the §2 WalkBack caveat applying to every
`ResetAndVerify` in this suite.** No unbounded wait was found in
the producer path as it now stands; the only way the restart
`Begin` could still spin is if `Advance` returned PENDING without
progress, which the new begin/begin_done prints discriminate
(no done-print = Begin never returned; done-print with large
elapsed = Begin returned slowly).

### 1.2 clock_integration — verdict: FINITE (with the same caveat)

Last print (version-inclusive): `clockint_bar_developing_h1_exemption`
(file assert 71, `:1039`). Next code in order:

1. `clockint_bar_no_late_signal` (`:1041`): one
   `AZOperatingBarReady` call. Its `AZOperatingSpanCovered`
   (`OperatingClock.mqh:771-781`) loops `while(cursor<server_until)`
   but each iteration sets `cursor=best_until` with
   `best_until>cursor` (a row covering the cursor), over a finite
   row set, or returns false when no row covers the cursor.
   Bounded; the map here carries 1–2 rows.
2. Orphan section (`:1042-1081`): journal Configure/Acquire/Create,
   trailer encode, one ordinary commit, `AZCIFrame` (`:190-208`:
   writer `Begin` on a **fresh** home → READY immediately, producer
   PairStep × 2, Poll × 2, Coverage/Head/Lease), journal Close/Load/
   trailer read, orphan assert 73; then `AZCIReplay` (`:210-217`:
   single-shot `ResetAndVerify` of a 10-record / 3-batch stream)
   and orphan assert 74. `AZCIReplay`'s own 100,000-guarded Advance
   loop never iterates for a `ResetAndVerify` result, which is
   READY or ERROR, never PENDING.
3. Candidate section (`:1111-1180`): pair-only producer on a fresh
   home, publish/read, torn-artifact refusal, four candidate
   validations, two cursor restores — each validation replays a
   small stream (≤ ~10 records) via `ResetAndVerify` or `Advance`
   slices, all batch-bounded as in §1.1.
4. Panel + production-startup restore (`:1183-1222`): panel publish/
   read/flag, then `r18_writer.Begin` on the **retained** Section C
   head (multi-batch) followed by `AZCIReplay`. Under ROUND19 code
   this `Begin` was a second PENDING-forever site (same Item 2
   defect); under current code it terminates in ≤ 2·B + 1 steps
   for a ≤ 3-batch stream.
5. Item 3 sections (`:1224-1401`): three further `AZCIFrame`
   streams (fresh homes) plus candidate validations and panel
   latch attempts — same bounds as (3).
6. ROUND20 candidate loop (`:1403-1464`): controller Init/Stage/
   Publish, three `Loop.Step` calls, one Confirm. Each `Step`'s
   restore path loops `Advance` with a 1,000,000 guard
   (`Services/Loop.mqh:926`); each call advances one batch, so
   termination is ≤ batches + folds for the retained stream.
7. Harness final summary (`AZ03Harness.mq5:228-244`): after
   `AZClockIntegrationCases()` returns, the harness writes
   `native_summary.json` (FILE_COMMON) and returns INIT_SUCCEEDED.
   No loop is involved in the write itself.

Remaining file asserts after the last print: 24 (asserts 72–95).
Every remaining loop is either guard-capped (Timer drive loops in
earlier sections were capped at 50 and already completed; the
integration busy-wait at `:334` is a real-time spin bounded by a
4500 ms `GetTickCount64` deadline plus `IsStopped`, and it sits in
the already-completed Timer block, not after the last print) or
batch/record-capped as above. **Finite, subject to the §2 WalkBack
caveat** (every `ResetAndVerify` here goes through it).

### 1.3 strategy — verdict: FINITE, wall time unpredictable from code

Last print (version-inclusive): `strategy_bad_step_valid_retry_6`
(file assert 485 = 464 fixture asserts + 21 bad-step guard
asserts). Next code (`StrategyCases.mqh:318-356`): the
corrupt-restore loop, 17 variants, then (current tree only) the
10 Item 4 isolated asserts, then the lifecycle cases
(`:378-431`). No `Advance`, no `Begin`, no replay cursor, no
file-proof loop exists anywhere on this path — the Item 2 defect
cannot explain this timeout.

Per-variant corrupt work, all bounded:

- `AZStrategySeed(8, 16 or 17, ...)` (`:159-172`): ≤ 18 `Step`
  calls; the H1-supply pointer loop inside it advances a pointer
  over a finite H1 array (108 bars for fixture 8) and terminates.
- Two `Restore` calls on the saved state, one `Restore` of the
  corrupted state, two `Step` calls, two `Save` calls, and
  `AZStrategyStateText` builds over ≤ 18 history bars, ≤ 108 H1
  bars, and finite zone/pivot/selected arrays. `Step` itself
  (`Strategy.mqh`) advances finite module arrays; its only
  `while`-style constructs are the H1 pointer (bounded by H1
  count) and an insertion sort over one bar's decisions (bounded
  by that bar's decision count). No external wait, no retry loop,
  no Sleep.
- Lifecycle forged cases: `AZLifecycleContinue` runs at most
  `(boundary-cutoff)/300 + 1` steps for variant 1 (bounded by the
  fixture's bar count), 3 steps for variant 3, 1 step otherwise.
  Lifecycle valid controls: seeds up to 230 steps (fixture 28,
  stop 229) plus one continuation step each.

Total remaining work (ROUND19 tree): 51 corrupt + 41 lifecycle =
92 file asserts; (current tree): + 10 isolated = 102 file asserts.
Total remaining `Step` calls are under ~900 by direct count
(17 × ≤ 22 + forged ≤ ~140 + valid 354 + isolated ≤ ~44). Every
individual call is finite, so the suite is **provably finite** —
but its wall time is **not** computable from the code: each
`Step`/`Save`/`StateText` builds large strings (full stage JSON
per bar in `AZRunStrategy`, full checkpoint text per comparison),
and MQL string concatenation cost grows with state size (history
up to 230 bars). A slow section here is a performance question
(cumulative string/CPU cost in the Tester), not a hang question,
and only the new per-section elapsed prints can size it. The
corrupt loop is the first unmeasured section after the last
print, which is why it gets per-variant prints (§3).

### 1.4 Final-summary path (all three suites)

For every suite, the "final summary" is produced **after** the
cases function returns, by the harness (`AZ03Harness.mq5:228-244`):
one `FileOpen`/`FileWriteString`/`FileFlush`/`FileClose` of
`native_summary.json`, then `INIT_SUCCEEDED`. There is no loop,
no retry, and no second computation in that path. Therefore a
timeout with cases actually finished would present as:
`cases_complete` print present in the journal, summary file
absent, tester process already exited or exiting — a
summary-write/shutdown stall, not a cases stall. A timeout with
the `cases_complete` print absent is a cases stall, located by
the section prints. This distinction is the reason every suite
gets a `cases_complete` print (§3). The runner's post-run
metatester check (`test_az03_mql5.ps1`, §5) separately reports
whether tester agents were still alive after the run.

## 2. Loop-bound audit (the one formal exception)

Every `while` loop on the three timeout paths was checked in
`mt5/Include/AZ03/OperatingClock.mqh` (the replay core) and in
the fixture/Loop/Controller code those suites exercise:

| Loop | Bound | Verdict |
|---|---|---|
| Header trim, `:104`, `:984-1010` | Index moves monotonically to a string end | Bounded |
| `AZOperatingSpanCovered`, `:771` | Cursor strictly increases per iteration over finite rows, else false | Bounded |
| `AZOperatingReplayHeaderValue`, `:964` | `line_start = line_end + 1` per iteration | Bounded |
| Legacy full replay, `:1057` | `batch_count > 4096` returns ERROR | Bounded (≤ 4097 iterations) |
| Writer `Begin`, `:2263` | Guard 1,000,000; each `BeginStep` advances walk/fold one batch or returns READY/ERROR | Bounded; actual ≤ 2·B + 1 |
| Fixture sliced loops (`ClockProducerCases.mqh:692-693`, `ClockIntegrationCases.mqh:210-217` guard) | Guard 100,000; one batch per call | Bounded; actual ≤ ~520 calls for the 521-record stream |
| Integration Timer drive loops | 50 calls, no assert inside | Bounded (already completed in ROUND19) |
| Integration observation wait (`ClockIntegrationCases.mqh:334`) | 4500 ms `GetTickCount64` deadline + `IsStopped` | Bounded real-time spin (already completed in ROUND19) |
| Loop restore (`Services/Loop.mqh:926`) | Guard 1,000,000; one `Advance` per call | Bounded; actual ≤ batches + folds |
| **`WalkBack`, `OperatingClock.mqh:1743`** | **None in the walk itself** | **Formally UNBOUNDED** — see below |

`WalkBack` is the single formally unbounded loop on these paths.
It terminates only when the batch chain reaches genesis
(`prev_name` empty) or when a name/SHA/decode/read step fails.
Its comment states the design intent: record (≤ 1,048,576) and
byte (≤ 1 GiB) bounds are checked in `VerifyHeadBasics` **before**
the walk, but no walked-record/batch count is enforced
**during** the walk. A cyclic batch chain (a batch whose
predecessor link loops back to itself or an earlier batch) would
therefore walk forever, accumulating `m_walk_records` without
limit. For writer-produced fixture streams this cannot occur by
construction — each batch's predecessor is the previously
committed batch, the chain is linear, and batch names are
content addresses (a cycle would require a SHA256 preimage
cycle) — so every fixture `ResetAndVerify` is expected to
terminate in ≤ its batch count. But "expected" is not a proof:
**no timeout recommendation below relies on WalkBack being
capped, and no cap is added here.** Adding an in-walk cap is a
production behavior change (it would newly refuse streams the
current code accepts or loops on), so it belongs to a later
item with its own review, not to this instrumentation item. The
diagnostic consequence is narrow: if an instrumented rerun stalls
inside a `ResetAndVerify` (orphan replay print present, next
section print absent, with no progress), WalkBack is the first
suspect to investigate, ahead of any timeout increase.

## 3. Instrumentation added (diagnostics only, no asserts)

All diagnostics are `Print` statements in test/fixture files
only. **No production file was changed**, so no production-file
diagnostic justification is needed: there is no print-only
production path to justify line by line, and no production
semantics changed. Every diagnostic field is a stage name, a
`GetTickCount64` elapsed-ms value, a sequence/record/byte count,
a call count, a variant number, or a boolean-as-0/1. No payload,
digest, binding, path, price, setup id, nonce, ticket, or file
content is printed. `GetTickCount64` is real monotonic time; no
`Sleep` is used and no elapsed figure comes from Tester virtual
time (`TimeCurrent`/server epoch), per the standing rule and the
P4 diagnostics file's own timing note.

### 3.1 `mt5/Tests/AZ03/ClockProducerCases.mqh` (5 prints)

| Print (stage) | Line | Fields | Why |
|---|---|---|---|
| `producer_restart_begin` | ~275 | head_seq, retained_records, retained_bytes, elapsed_ms | Prefix size at the exact ROUND19 stall boundary; a missing done-print below means Begin never returned |
| `producer_restart_begin_done` | ~279 | begin (0/1), next_seq, elapsed_ms | Begin result + next sequence; done-print with large elapsed means Begin returned slowly, not stuck |
| `producer_restart_commit_done` | ~286 | elapsed_ms | Separates Begin cost from restart-commit cost |
| `producer_beginstep_calls` | ~711 | cursor_calls, writer_calls, elapsed_ms | Sizes the heaviest replay in the suite (521-record coalesce stream, sliced loops) |
| `producer_cases_complete` | ~767 | elapsed_ms | Final-summary boundary (§1.4) |

Suite-start clock `item7_t0` at function start. No other change
to this file.

### 3.2 `mt5/Tests/AZ03/ClockIntegrationCases.mqh` (5 prints)

| Print (stage) | Line | Fields | Why |
|---|---|---|---|
| `clockint_bar_done` | ~1053 | elapsed_ms | Bar-section boundary; absence means the stall is in latebar computation itself |
| `clockint_orphan_start` | ~1055 | elapsed_ms | Orphan-section entry; separates bar cost from orphan cost |
| `clockint_orphan_replay` | ~1085 | status (READY=1/PENDING=0/ERROR=-1), head_seq, retained_records, elapsed_ms | The orphan `ResetAndVerify` result + prefix size; the WalkBack suspect (§2) lives here |
| `clockint_candidate_start` | ~1114 | elapsed_ms | Candidate-section entry; separates orphan cost from candidate cost |
| `clockint_cases_complete` | ~1486 | elapsed_ms | Final-summary boundary (§1.4) |

Suite-start clock `item7_t0` at function start. No other change
to this file.

### 3.3 `mt5/Tests/AZ03/StrategyCases.mqh` (5 prints + 1 split)

| Print (stage) | Line | Fields | Why |
|---|---|---|---|
| `strategy_corrupt_start` | ~327 | elapsed_ms (guards clock) | Marks entry to the exact ROUND19 stall window (corrupt variant 0); absence means the stall is between the bad-step loop and this loop |
| `strategy_corrupt_variant` (×17, one per variant) | ~356 | variant, rejected/unchanged/continued (0/1), elapsed_ms | Locates the stall to a single corrupt variant and shows its guard booleans without new asserts |
| `strategy_fixtures_done` | ~452 | elapsed_ms | Fixture-loop boundary |
| `strategy_guards_done` | ~454 | elapsed_ms | Guards boundary (bad-step + corrupt + isolated) |
| `strategy_cases_complete` | ~457 | elapsed_ms | Final-summary boundary (§1.4) |

Guards-section clock `item7_guard_t0` at `AZStrategyGuards`
start; suite clock `item7_t0` at `AZStrategyCases` start. The
final statement was split into separate appends so the prints
could sit between the Guards and Lifecycle calls; the appended
JSON order (restart, guards, lifecycle) and every assert,
formula, and diagnostic from Item 4 are unchanged. This is the
only structural edit in the item, and it changes no computed
value — the two intermediate strings are appended in the same
order the direct calls were.

### 3.4 What was deliberately NOT instrumented

- No production diagnostic: fixture-side timing around `Begin` /
  `ResetAndVerify` / `Step` already discriminates stuck vs slow
  for every stall window, so no production path needed a print.
- No per-batch prints inside `Advance`/`WalkBack`: unbounded
  print volume inside a replay loop would itself perturb timing
  and journal size; batch counts are reported once, after the
  sliced loops, instead.
- No new asserts: every new print is a `Print`, so the registry
  is untouched (§7). Python mirrors are untouched because no
  mirrored behavior changed — diagnostics do not alter any value
  a mirror reads.

## 4. Computed completion bounds (after each last print)

Bounds are stated under the **existing** caps only. No cap is
loosened, and no bound below assumes a timeout increase.

- **clock_producer** (52 file asserts remain): restart `Begin`
  ≤ 29 `BeginStep` calls (14-record stream); restart commit 1
  record (≤ 64 KiB); exact-head replay ≤ 15 records; all later
  streams ≤ ~20 records except coalesce256 (521 records, ≤ ~260
  batches, ≤ ~520 sliced calls per loop). Total fixture records
  across the suite are under ~2,000 by construction; the formal
  per-stream caps (1,048,576 records, 1 GiB, 256 records/batch,
  1 MiB/batch) are never approached. **Provably finite** apart
  from the §2 WalkBack caveat, which does not apply to the
  restart `Begin` path (that path uses `Advance`, not `WalkBack`).
- **clock_integration** (24 file asserts remain): latebar 1
  bounded bar check; orphan frame + replay ≤ 10 records / 3
  batches; candidate/restore/item-3 streams ≤ ~10 records each;
  production-startup `Begin` ≤ 2·B + 1 for a ≤ 3-batch stream;
  ROUND20 loop 3 `Step` calls. Total remaining replay work is
  under ~100 records across ~10 small streams. **Provably
  finite** apart from the §2 WalkBack caveat, which applies to
  each `ResetAndVerify` here (orphan, restores, validations).
- **strategy** (92 file asserts remain in the ROUND19 tree; 102
  in the current tree with Item 4's isolated asserts): under
  ~900 remaining `Step` calls, each over finite arrays (§1.3).
  **Provably finite** in step count; wall time is **not**
  bounded by this analysis because per-`Step` string-building
  cost is not capped by any existing bound. This is the one
  suite where "finite" must not be read as "fast": the rerun's
  elapsed prints are the missing measurement.

## 5. Timeout recommendation and who decides it

### 5.1 Timeout-config source (Item 4 carry, answered)

The tracked runner is `scripts/test_az03_mql5.ps1`. Its
`Run-Terminal` function (line ~75) waits for the summary file
until a deadline, then stops the terminal:

- Default (most suites, including strategy, clock_producer,
  clock_integration): **55 seconds** (`TimeoutSeconds = 55`).
- Controller: **600 seconds** (line ~431).
- Replay: **1800 seconds** via the `ReplayTimeoutSeconds`
  parameter (line ~11, validated range 60–3600).

The timeout value therefore lives in the **tracked runner
script**, not in `suites.json` (which carries only
`case_count`/`expected_failures`), and not in a Tester default
(the Tester ini sets `ShutdownTerminal=1`, which ends the
terminal after a test finishes — it is not a wall-clock
budget). **Caveat that must travel with this answer:** the
ROUND19 results JSON and review record no runner timeout value
at all, and the ROUND19 matrix may not have used this tracked
script (the review notes ignored local scripts do not replace
the tracked guarded runner). So "ROUND19 used 55 s" is **not**
established — Windows must confirm which runner and timeout
actually applied in ROUND19 before any claim of the form "55 s
was too small" is made. If ROUND19 did use the tracked script,
55 s is the applicable budget for all three suites, and the
controller's 600 s shows the script already treats
long-running suites differently.

### 5.2 Recommendation: NO permanent timeout change is justified yet

Code analysis alone justifies **no** permanent change to any
tracked timeout, for three reasons: (1) the producer stall
mechanism (Item 2 PENDING-forever) is already fixed in code, so
the producer suite should now complete far inside any plausible
budget and needs no increase at all on current evidence;
(2) integration and strategy remaining work is provably finite
but its Windows wall time is unmeasured, so any permanent
number would be invented; (3) a permanent increase granted
without section timings could mask a genuine stuck run
(§2 WalkBack) as "slow".

What **is** justified is a **one-off diagnostic rerun** of the
three instrumented suites at **600 seconds** — the tracked
controller value, chosen because it is an existing precedent in
the same script rather than a new invented number, and because
it is ~11× the 55 s default while still bounded. Conditions
that make it a measurement rather than a mask:

1. It runs the instrumented build in §3, not the ROUND19 build.
2. Windows returns, per suite: every new `AZ03 item7` print with
   its elapsed value, the last logged assert name, the runner
   wall time at completion or timeout, and the tester-process
   state at that moment (terminal already exited vs still
   running; metatester agents remaining per the script's own
   post-run check).
3. If a suite completes at T seconds, a permanent timeout may
   then be proposed at T plus a margin — by the decider in §5.3,
   with the section timings as evidence, not before.
4. If a suite still times out at 600 s with no section progress
   past the new prints, the verdict is **stuck, not slow**:
   investigate the stalled section (§2 WalkBack first for
   replay stalls; the corrupt variant print for strategy) and
   do **not** raise the timeout further.

### 5.3 Decider

The **user**, on Windows-lane evidence. Changing a tracked
runner timeout edits a tracked script and is a persistent
change, so it requires the user's go-ahead for that step (the
same standing rule as pushes and other external steps); this
Linux implementer is additionally forbidden by its task from
changing any tracked runner timeout itself, and has not done
so. The Windows lane owns the rerun and the evidence return;
Item 7 owns only this recommendation. A one-off diagnostic
invocation at a non-default timeout, if the Windows lane's
runner accepts it as a parameter without editing the tracked
script, is a Windows-lane operational choice — but any
permanent script edit still needs the user's go-ahead.

## 6. Availability-measurement reconciliation (22 s Tick2 vs 906 ms)

The two figures measure different things in different
invocations and must never be combined into one maximum. The
906.571 ms figure is `processing_latency.max_callback_ms` from
the ControllerCases summary (`ControllerCases.mqh:1073`), which
is `controller.MaxCallbackMs()` captured at `:574` from the
**main-flow** controller instance. `MaxCallbackMs` is the
maximum over `CAZController::Tick` calls of `m_health.callback_ms`
(`Controller.mqh:848-852`), i.e. the `GetMicrosecondCount`
duration of `Drive()` inside `Tick()` for that one instance's
main flow. The ~22.025 s / ~21.870 s figures are the phase
Tick2 callbacks of the **separate P4 standalone run**
(`AZControllerManagementFixCases`, `ControllerCases.mqh:770-773`):
a different controller instance, a different code path
(management phases over a fixture with 201 M5 bars and 101 H1
bars, strategy seeding, History advances, and two fixture
SLTP sends), measured outside the main-flow summary's scope —
the P4 instance's `MaxCallbackMs` is never copied into
`az_controller_latency`. So the 906 ms figure **does not bound**
the Tick2 paths, and the 22 s figures **are not** Controller
summary latency; quoting either as the other's maximum is a
category error. What the 22 s figures do establish is narrower:
a single Tester callback in this environment can consume
~22 s of wall time. Whether that wall time is compute inside
`Drive()` or a Tester/agent stall cannot be determined from
the sanitized record — the P4 diagnostics file itself warns
that log-flush delays must be discriminated from process
stalls using its mono start/end values, and the sanitized
record carries no such discrimination for Tick2.

Relation to the three timeouts: **unproven, but plausible as a
cumulative contributor, not as a common root cause.** A 22 s
callback consumes ~40% of a 55 s budget in one call; if similar
wall stalls hit the long OnInit executions of the three
timeout suites (heavy file-proof I/O in Common Files, large
string building, Tester scheduling), cumulative wall time can
exceed the runner budget with no unbounded loop anywhere —
which is exactly what §1 finds (finite work, unmeasured wall
time). But no evidence ties a specific stall to any of the
three timeout windows, and the suites differ in mechanism:
producer and integration had a proven suite-specific cause
(Item 2 PENDING-forever, now fixed), while strategy has no such
path and is purely cumulative cost. The three timeouts are
therefore **not** one common cause: they share a plausible
cumulative/environmental factor, plus a fixed defect in the
two clock suites, plus strategy-specific string/CPU cost. The
new mono-elapsed section prints discriminate compute from
stall on the rerun (elapsed growing inside a section = compute
in that section; a gap before the next section's print with no
in-section growth = stall/scheduling between sections).

Tester-time note: no `Sleep` sits on any of the three timeout
paths (the only `Sleep` calls found are `ControllerCases.mqh:547`
`Sleep(1000)` in the main flow and `ExecutionCases.mqh:14`
`Sleep(2)` in the execution suite — neither is in these three
suites), and the integration observation wait uses bounded
`GetTickCount64` polling (4500 ms deadline), not `Sleep`. So
Tester-virtual-time distortion is not the mechanism for these
timeouts, and the new `GetTickCount64` elapsed prints are valid
real-monotonic measurements in the Tester.

## 7. Item 4 timeout carry — complete answers

- **(a) Timeout-config source / permission:** §5.1–5.3. Source:
  tracked `scripts/test_az03_mql5.ps1` (`Run-Terminal`, 55 s
  default / 600 s controller / 1800 s replay parameter), not
  suite config or Tester default. Owner of a change: the user
  (tracked-script edit needs user go-ahead); Windows lane owns
  the rerun and evidence. Item 7 is not permitted to change it
  and did not. ROUND19's actual applied timeout is unrecorded
  and must be confirmed by Windows.
- **(b) Cross-suite timeout correlation:** read together, the
  three timeouts are **not** one cause (§6): producer =
  Item 2 PENDING-forever in the restart `Begin` (fixed);
  integration = same Item 2 defect in Timer-block adoption
  (failures) plus a timeout after the bar section whose
  mechanism is unproven but whose remaining paths are finite
  (candidate/restore/loop sections, §1.2); strategy = no
  replay defect at all, cumulative finite cost with unmeasured
  wall time (§1.3). A strategy-only explanation must not be
  accepted without this comparison, and a single global
  explanation ("the runner is too small" or "there is a
  deadlock") must not be accepted either — the evidence
  supports neither blanket claim.
- **(c) Longer-timeout rerun decision question:** a longer
  timeout is justified **only** as the diagnostic rerun in
  §5.2 (600 s, instrumented build, section timings + last
  assert + tester state returned). It would prove: whether
  each suite completes at all, how long each section takes,
  and whether any section makes no progress (stuck). It must
  not be used merely to make a suite pass: a pass at 600 s
  without section timings proves nothing about stuck-ness and
  justifies no permanent change.
- **(d) No-timestamp fallback:** if the journal carries no
  per-assert timestamps, Windows records instead: (1) runner-log
  timestamps around the timeout (run start, deadline, stop);
  (2) the last logged assertion name plus the suite wall time
  at timeout; (3) tester-process state at timeout (terminal
  `HasExited` at deadline; metatester agents remaining per
  the script's post-run check — still-running vs already-exited
  distinguishes a slow suite from a run the runner killed
  mid-flight vs a tester that died without a summary);
  (4) the new `AZ03 item7` prints, whose elapsed-ms values are
  carried **inside** the print text and therefore survive even
  a completely untimestamped journal; (5) whether the
  `cases_complete` print is present (summary-write stall) or
  absent (cases stall), per §1.4; plus, for strategy, the Item 4
  `strategy_guard_diag` / `strategy_item4_isolated` prints and
  `item4_isolated` JSON (unchanged owed items).

## 8. Files changed — before / after behavior

| File | Before | After | Behavior change |
|---|---|---|---|
| `mt5/Tests/AZ03/ClockProducerCases.mqh` | No Item 7 prints | 5 `Print` statements + suite-start clock (§3.1) | **None.** Prints only; no assert, formula, value, or control flow changed. |
| `mt5/Tests/AZ03/ClockIntegrationCases.mqh` | No Item 7 prints | 5 `Print` statements + suite-start clock (§3.2) | **None.** Prints only. |
| `mt5/Tests/AZ03/StrategyCases.mqh` | No Item 7 prints; final statement appended restart + guards + lifecycle in one line | 5 `Print` statements + guards clock + suite clock + final statement split into ordered appends (§3.3) | **None computed.** Appended JSON order identical; Item 4 asserts, formulas, diagnostics, and `passed` conjunction unchanged. |
| `mt5/Tests/AZ03/suites.json` | Total 3719 | **Unchanged** (see §9) | None. |
| Any production file (`mt5/Include/AZ03/*`, `mt5/Services/*`) | — | **Untouched** | None. |
| Any tracked runner script | — | **Untouched** | None; timeout recommendation only (§5). |
| Any Python file | — | **Untouched** | None; no mirrored behavior changed, so no mirror alignment was required. |
| This report (new file) | — | Documentation only | None. |

## 9. New / changed native asserts and suites.json totals

- **New asserts: none. Changed asserts: none. Removed/renamed
  asserts: none.** All added lines are `Print` statements.
- `AZAssert` literal occurrences verified unchanged by count:
  `ClockProducerCases.mqh` 84, `ClockIntegrationCases.mqh` 95,
  `StrategyCases.mqh` 27 (literals; executed counts differ
  where asserts sit in loops, as before).
- `suites.json` before / after (recomputed from the file, sum
  of all 22 `case_count` values):

| | Before | After |
|---|---|---|
| strategy | 588 | 588 (unchanged) |
| clock_producer | 85 | 85 (unchanged) |
| clock_integration | 96 | 96 (unchanged) |
| controller | 338 | 338 (unchanged) |
| services | 372 | 372 (unchanged) |
| broker_sessions | 134 | 134 (unchanged) |
| **Total (22 suites)** | **3719** | **3719 (unchanged)** |

No registry change was needed or made, because diagnostics
only (no new asserts) leave `suites.json` unchanged, as the
task requires.

## 10. Focused Python + Ruff results

No Python file was touched, so the runs below are the focused
checks for the files this item touches (native fixtures +
registry) and their nearest Python mirrors/consumers.
Command (this tree, `PYTHONPATH=src`):

- `tests/test_az03_native_certificate.py`
  `tests/test_az03_native_clock_producer.py`
  `tests/test_az03_native_clock_producer_extra.py`:
  **97 passed, 0 failed, 0 skipped** (6.44 s).
- `tests/test_az03_native_strategy.py`: **1 skipped, 2 errors,
  0 passed, 0 failed** (0.23 s). The skip is the expected
  opt-in private DEMO native gate
  (`AZ03_NATIVE_INTEGRATION != 1`). Both errors are
  environmental and pre-existing, unchanged in kind from the
  Item 4 report: fixture-setup `FileNotFoundError` for
  `.tmp/az03-native-reference-final/manifest.json`, which does
  not exist in this tree (`.tmp/` excluded by design); they
  occur before any changed code runs. This item touches neither
  the reference manifest nor `StrategyExpectedVectors.mqh`.
- Combined focused run: **97 passed, 1 skipped, 2 errors**
  (6.62 s).
- Ruff on the same four test files:
  `python3 -m ruff check …` → **All checks passed**.
  (No Python files touched, so this is a sanity check, not a
  touched-file scope.)
- Secret scan of the three changed fixture files: no
  credentials, keys, bindings, journal/ledger, account, path,
  or payload content. The only values printed are stage names,
  counts, sequence numbers, call counts, variant numbers,
  booleans-as-0/1, status codes, and elapsed milliseconds.
  (Pre-existing fixture literals in these files — e.g. test
  digests and binding names in comments — are unchanged and
  are not printed by the new diagnostics.)

## 11. Explicit limitations

- **All native cases are NOT RUN on this machine; compilation
  is unproven here** (no MT5/MetaEditor). The diagnostics are
  code-reviewed MQL only; a syntax slip in a `Print` line
  would surface only at Windows compile time, and the Windows
  lane must compile before running.
- The three timeout verdicts are **code-analysis verdicts**,
  not measurements: finite step counts are proven, wall times
  are not. In particular, strategy wall time cannot be derived
  from the code, and the 55 s figure for ROUND19 is
  **unconfirmed** (§5.1) — if Windows used a different runner
  or timeout, the budget analysis must be redone against the
  confirmed value.
- The WalkBack caveat (§2) is a formal gap, not a found bug:
  no cyclic chain exists in any fixture stream, and no cap was
  added here. If the instrumented rerun stalls inside a
  `ResetAndVerify`, WalkBack becomes the prime suspect and a
  cap belongs to a follow-up item with review.
- The P4 Tick2 22 s mechanism (compute vs Tester/agent stall)
  is **undetermined** from the sanitized record (§6); the
  reconciliation states only what each figure measures and
  what it cannot bound.
- The four strategy guard failures, the nine integration
  failures, and all other ROUND20 items are **not** dispositioned
  here; this item owns only runtime completion/performance and
  the Item 4 timeout carry. Status remains
  `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.
- Follow-up ownership: Windows lane compiles the instrumented
  build, runs the §5.2 diagnostic rerun (600 s, one-off), and
  returns the §5.2/§7(d) evidence; the user decides any
  permanent timeout change on that evidence; any WalkBack cap
  or strategy performance work is a separate item, not
  authorized by this report.
