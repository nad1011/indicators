# ROUND25 Item 3 — Controller management callback latency disposition (implementer report)

- Base: remote head `f7b0490`, branch `feature/az03-native-mql5`, local tree
  `~/workspace/az03/f7b0490/` only. Older trees untouched. Items 1–2 files and
  reports untouched: no change to `ClockIntegrationCases.mqh`,
  `ControllerCases.mqh` recovery asserts, `suites.json`, or the Item 1/Item 2
  reports.
- Status: **CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING. Live and real Telegram
  remain disabled.** All native cases are **NOT RUN on this machine** (no MT5 /
  MetaEditor / PowerShell / Wine / runner / private state); nothing below is
  native proof, release certification, or a latency acceptance.
- **Disposition: UNDETERMINED — the design owner must decide.** No genuine
  defect is proven (§5), and the latency is not proven to be expected work
  either (§3.4): the operation counts are fully traced, but the per-operation
  wall cost that converts those counts into ~26 s is inferred, not measured
  per operation. The exact decision question is in §6, quotable verbatim.
  **No code was changed by this item** (analysis only, §8). No guard, bound,
  timeout, registry, or policy was loosened, selected, or changed. No fixture
  key was created or pinned; the trust pin stays EMPTY.
- **Correction (independent-review fix, report only):** this report was
  corrected after a FAIL review on one Important finding (the §3.2
  count undercount) plus eight Minor findings. Corrected counts:
  14 Prepares / 45 digests / 54 operations / 95 including Load scans
  on the management-only floor; 17 / 53 / 62 / 103 with the inferred
  Step branch; the `EnterBatch` open item is 4-or-9 digests per setup
  (§3.2). The qualitative disposition — **UNDETERMINED, no acceptance
  claimed** — is unchanged, as are all product conclusions; only
  counts, citations, wording qualifications, the §6 question/criterion,
  and the §7 instrumentation request were corrected. No other file
  was touched.

## 1. Measured data (Windows-reported, MetaEditor 6230)

Source: `continuation/round24-windows-results.json` (`controller_metrics`)
and `continuation/round24-windows-diagnostics.json` (P4 phase prints with
journal wall times). The measurements are `CAZController::Tick` callback
durations: `Controller.mqh:846-852` measures `Drive()` with
`GetMicrosecondCount()` and stores it as `m_health.callback_ms`; the fixture
prints that health value after each Tick. They are therefore Drive-internal
durations, not wall gaps between fixture steps — confirmed by the journal
wall times: the tick-1 → tick-2 wall gap equals the tick-2 `callback_ms` to
within ~2 ms in every invocation (the only work between those two prints is
`monotonic_ms += 2000`, `remaining_history_advances = 2`, `TradeChanged()`,
and the Tick itself).

| Invocation | first-drive (ms) | tick 1 (ms) | tick 2 (ms) | tick 2 − tick 1 (ms) |
| --- | ---: | ---: | ---: | ---: |
| round24-affected-controller01, order 0 | 4980.471 | 5031.589 | 25889.899 | 20858.310 |
| round24-affected-controller01, order 1 | 4883.495 | 5046.447 | 26248.593 | 21202.146 |
| round24-matrix-controller01, order 0 | 4914.634 | 4924.475 | 25522.420 | 20597.945 |
| round24-matrix-controller01, order 1 | 4793.289 | 4892.818 | 25432.206 | 20539.388 |

So the decomposition is stable across all four invocations:

- **Baseline Drive: ~4,793–5,046 ms** on every P4 Tick, management or not.
- **Management increment on tick 2 only: ~20,539–21,202 ms.**
- Tick 2 total: **25,432–26,249 ms**.

Companion state progression (identical in all four invocations):

| Tick | journal_seq | phase_sends | server_epoch (health) | bot_be / manual_be components | feed_last_close |
| --- | ---: | ---: | ---: | --- | ---: |
| first-drive | 12 | 0 | 1767666899 (= close − 1) | absent | 1767666600 (= close − 300) |
| tick 1 | 15 | 0 | 1767666900 (= close) | absent | 1767666600 |
| tick 2 | 24 | 2 | 1767666904 | both `ready` | 1767666900 (= close) |

`close` here is the fixture close, 1767666900 (the P4 case sets
`broker.account.server_epoch = close` before tick 1, and the seed sets
`close = opened + 2100`). The tick-2 server-epoch walk 6900 → 6904 is itself
a cross-check on the traced path: +2 from the two consumed history advances
(`CAZControllerPhaseBroker::History`, `ControllerCases.mqh:637-642`) and +2
from the two SLTP sends (`Send`, `:644-647`, each calling `Advance()`).
The final stops confirm both phases sent: bot position 1001 and manual
consent 3000 each record exactly one protection send
(`ProtectionSends("1001") == 1`, `ProtectionSends("3000") == 1`,
`ProtectionSends("3002") == 0`); the released 3002 consent sends nothing.

The between-tick wall gap first-drive → tick 1 is a separate, also
unexplained, ~10.7 s bundle (affected order 0: 09:33:56.344 → 09:34:12.137 =
15,793 ms wall vs 5,032 ms callback): Stage/Confirm adoption of consent
3002, a stale-consent refusal, a changed-consent refusal, and Stage/Confirm
release of 3002. Its operation content (§3.3) is the same family of
full-state digests and commits as the Tick itself, and it is included in
the per-operation-cost discussion, not hidden inside the Tick numbers.

## 2. Traced management path

### 2.1 Fixture shape (the counts that drive everything)

From `AZControllerManagementFixCases` (`ControllerCases.mqh:689-812`) and
the seed code preceding it:

- Account positions at Tick time: **3** (bot-owned 1001, manual targets 3000
  and 3002). State positions: **1** (1001). Manual records: **2** (3000
  `watching`, 3002 `released`).
- Feed checkpoint caps (`Feed.mqh`, `Restore` bounds): **200 M5 / 100 H1**
  bars. The seed feed (`AZFixtureReady`) reaches those caps, so
  `m_state.value.feed.m5` has 200 bars on every P4 Tick.
- Strategy history: the seed `strategy.Step` loop runs over the 200
  emitted M5 bars, so the strategy checkpoint history is also ~200 bars.
- History orders/deals: the seed entry only (1 order, 1 deal) plus the
  risk-fixture anchor — a handful of records, not a long ledger.
- No operating clock: the P4 service sets `clock_proof_id` /
  `calendar_status` via `AZControllerClockProof` but leaves
  `service_instance` and `lease.id` empty, so `AZServiceHasOperating`
  (`ServiceInputs.mqh:56-57`) is false, `m_operating_present` is false,
  and **no `TimerOperatingReplay`, no replay cursor, and no `WalkBack`
  runs anywhere on this path**. The ROUND20 Item 7 WalkBack caveat
  (`OperatingClock.mqh:1739`, a `while(true)` loop with no numeric batch
  cap — "formally unbounded" only in that no-cap sense, since it breaks
  at the first batch with an empty `prev_name`, `:1764`) does **not** apply
  here, and neither does the Item 2 `Advance` PENDING defect (already fixed
  and not on this path).
- No `Sleep` on the Drive path. The only `Sleep` reachable is
  `CAZExecutionBroker::Snapshot` (`ExecutionCases.mqh:14`): `Sleep(2)` per
  Snapshot when `refresh_uptime` is true (it is, in P4). Tick 2 performs
  ~15 broker Snapshots (counted in §3.2), so the Sleep bound is ~30 ms
  total — three orders of magnitude below the 25,890 ms, and not the
  mechanism. The fixture's 1000 ms `Sleep` at `ControllerCases.mqh:547`
  is in the main-flow lifecycle case, not in P4, and the P4 busy-wait
  (`AZControllerRefreshService`, `:420`, 1001 ms `GetTickCount64` spin) is
  in a different case, not in the P4 Tick measurements.

### 2.2 Why management runs only on tick 2: the Drive gate, conjunct by conjunct

`Drive` (`Controller.mqh:349-406`) runs, in order: `Bootstrap`, broker
`Snapshot`, `ConfigureRuntime` (already ready), `MappedNow`, clock status,
`CaptureFeed`, up to 8 `Step` calls, `Reconcile` (phase receipt), 
`RefreshReadiness`, and then the management block only if all of:

```
phase_receipt && ready && EffectiveLive() && m_feed_ready
  && pending_m5 == 0 && feed.m5[last].server_close > startup_server
```

(`Controller.mqh:387-388`.) `startup_server` is 1767666899 (the account
epoch at `Init`). The three P4 Ticks differ on exactly these conjuncts:

| Conjunct | first-drive | tick 1 | tick 2 |
| --- | --- | --- | --- |
| phase_receipt (initial `Reconcile` succeeds, sequence advances) | **false** — `ReconcileOne` fails at `Rebind` → `AZPrepareReadiness`, because the executor readiness still carries the Timer-Tick Refresh whose inputs were empty (that Tick's `Poll` returned `stabilizing`, so `RefreshReadiness` never populated `r.inputs`) | **true** — first-drive's own Refresh populated inputs (feed ready, last bar 6600, observed age ~11–12 s < 15,000 ms, snapshot − completed = 299 ≤ 315 — corrected from 300, which used
  the tick-1 close 6900 instead of the first-drive snapshot 6899;
  immaterial to the ≤ 315 check), so `Rebind` passes | **true** — see note below |
| ready (`RefreshReadiness` after `Reconcile`) | true (health `ready=true`, `components_ready`) | **false** — `Poll` returns `stabilizing` (see §2.3), so `m_feed_ready` is false, `r.inputs` is empty, `AZPrepareReadiness` fails with `input_evidence_missing_or_stale` (health `ready=false`, same reason) | true (health `ready=true`) |
| `EffectiveLive()` | true (Tester-only activation, requested `Live`, expiry close+60) | true | true |
| `m_feed_ready`, `pending_m5 == 0` | true, true | false (stabilizing Wait), true | true, true |
| feed last close > startup_server (6899) | **false** (6600) | **false** (6600) | **true** (6900) |
| Management runs? | No | No | **Yes** |

Tick-2 note (an inference, flagged as such): tick 1's Refresh failed, so
it overwrote `m_ready.inputs` with empty — the initial `Reconcile` at
tick 2 could not have passed on tick-1 readiness alone. The only
readiness refresh that runs before the initial `Reconcile` in `Drive`
order is the one inside `Step`, and it runs only on the `setups > 0`
branch (`Controller.mqh:321-336`: `Reconcile` + `RefreshReadiness` before
the entry decision). Management did run at tick 2, so the tick-2 `Step`
must have produced at least one setup, whose in-`Step` `RefreshReadiness`
(populated inputs: feed ready, pending consumed, last bar 6900) enabled
the initial `Reconcile`. That entry attempt then produced no new
position (final `ArraySize(result.positions) == 1` passes): with the
daily baseline still missing (health `baseline=waiting` throughout),
entry is denied before any send, and the `allowed` branch takes no
blocked-commit. The P4 diagnostics do not print a Step setups count, so
this link is inferred from the gate logic, not directly printed — it is
listed as the first item to confirm with the §7 instrumentation. It
changes no *commit* count below: the in-`Step` `Reconcile` fails (no
commit) and its `RefreshReadiness` commits nothing (baseline still
missing) — but its Prepares/digests *are* now counted, in the §3.2
Step row (see the count resolution below), correcting the original
draft, which counted zero Step-branch work.
**Count resolution (corrected):** the internal inconsistency in the
original draft — §2.2 inferring a setup-bearing Step while §3.2 counted
zero Step-branch work — is resolved by counting the Step branch
explicitly in §3.2 (Step row), not by omitting it. Under the inference,
the Step Prepares run by code construction: `Step`
(`Controller.mqh:336`) calls `Reconcile` (itself a terminal `Rebind`
plus a trailing `RefreshReadiness`, `:256-269`) and then an explicit
`RefreshReadiness`, unconditionally once `setups > 0`. The counted
Step scenario is the allowed-true / `EnterBatch`-denied one, not the
blocked-commit one: a blocked commit (`Controller.mqh:344`) would make
10 tick-2 commits against the measured 9 (§3.1), so it is excluded by
the printed sequence delta, while an `EnterBatch` denial before any
send commits nothing and is consistent with it. The Step setups count
and the `EnterBatch` entry outcome remain unprinted, so they are
returned as the §7 instrumentation items — the Step row is an
inferred-branch count, labelled as such, and the `EnterBatch` digests
are carried as a separate open item in §3.2, not folded into the
Step row.

### 2.3 Feed stabilization: the 2000 ms rule that schedules tick 2

`Feed.Poll` (`Feed.mqh:383-470`) requires a stable sample and
`observed.monotonic_ms - m_sample_ms >= 2000` before it appends. The
fixture advances `rates.observation.monotonic_ms` by exactly 2000 before
each P4 Tick, so the sequence is deterministic:

- Timer's Tick Poll: sample set, `stabilizing` Wait (no append).
- First-drive Poll: duplicate bars, no new bar, ready, no append
  (last close stays 6600).
- Tick-1 Poll: the 6600–6900 bar becomes closed, but the closed set
  differs from the previous sample → `stabilizing` Wait, sample reset
  (no append, last close stays 6600).
- Tick-2 Poll: closed set now matches the previous sample and the
  2000 ms gap is met → appends the single 6600–6900 bar (the rejection
  bar: `rates.five[194..200]` are shifted +90), pending_m5 = 1 bar,
  last close becomes 6900, and `Drive`'s `Step` loop consumes exactly
  that one bar.

So tick 2 is the first tick where the feed, the gate, and a fresh receipt
align — management is not "warming up"; it is gated, and the fixture's
own 2000 ms advances schedule it.

### 2.4 What the management block actually does on tick 2

`Drive` lines 390–403, in order:

1. **Bot phase** — `m_bot.ProcessReconciled(feed.m5, m_account, events)`:
   `AZManagementPhaseSnapshot` (receipt/digest check), `AZBEInputsMatch`
   (200 bars, each encoded twice), then `ProcessOne` for the single
   position 1001: `AZBEWalk` over the 200 bars, validating each and
   processing only closes after `managed_close` (the seed fill at
   `opened`): **~8 bars** (the bars from `opened = close − 2100` to
   `close`), each building a ≤7-bar window and one `AZBEProposal`
   (decimal conversions, trivial). `managed_close` advances and the
   final rejection bar arms BE, so `ProcessOne` commits the walk and
   then `m_executor.Amend` sends one SLTP (1001).
2. `PersistManagementBlocks` (bot events): only `be_amendment_pending`
   — no `blocked_` event, **no commit**.
3. **Between Reconcile** — proves the bot SLTP against the live stop
   (auto-fill), fills the bot intent, commits.
4. **Manual phase** — `m_manual.ProcessReconciled(...)`:
   `AZManagementPhaseSnapshot`, `AZBEInputsMatch` again (200 bars × 2),
   `Ready()` (a further `AZPrepareReadiness`), then per record: 3002
   `released` returns immediately; 3000 `watching` runs `AZBEWalk` with
   `manual_whole_bar=true` over the 200 bars, processing only bars with
   `server_open >= adopted_server` (**~8 bars**, same window), arms BE,
   commits the walk, and `AmendManual` sends one SLTP (3000).
5. `PersistManagementBlocks` (manual events): only
   `manual_be_amendment_pending` — **no commit**.
6. **Final Reconcile** — proves the manual SLTP, sets 3000 to `be_set`,
   fills the manual intent, commits.
7. `FlushStatus` — `bot_be`/`manual_be` components are new, so it commits.

Management logic proper (walks, proposals, cost points via `CalcProfit`,
send checks) is therefore: **2 phases, 1 bot position, 1 live manual
record, ~16 processed bars, 2 SLTP sends, 0 entry sends, 0 setups
retained as positions.** Nothing in that logic is quadratic in any
fixture count: `AZBEWalk` is O(200) validations + O(processed) proposals;
`AZFindBar` is linear over ≤200 bars but is called a bounded number of
times per `Poll`/`Append`; `PruneFingerprints` (validated up to
768 fingerprints, `Feed.mqh:334`, with the scan width 200 + 100 + 200
+ 100 = 600 bar ids unchanged) runs on every Poll including baseline
Ticks, so it cannot explain the tick-2 increment. The uncapped per-`Step` string
cost noted in ROUND20 Item 7 does not apply here either: `Step` runs
once, over one bar, and `DecisionDetail` is built only for that bar's
decisions.

## 3. Cost decomposition

### 3.1 Commit count: the one exactly measured quantity

Journal sequence is printed in the P4 state lines, so the tick-2 commit
count is measured, not inferred: **15 → 24 = 9 commits**, against
**1 commit inside the tick-1 callback** (FlushStatus only; CaptureFeed
Wait, no Step, Reconcile with no state change, Refresh with no baseline
commit). That "1 commit" is callback-scoped only: the journal delta
first-drive → tick 1 is 12 → 15 = 3, because between-tick
adoption/release work commits outside the tick-1 callback. The same
scoping applies implicitly to tick 2's 15 → 24, which is the
callback-scoped delta printed for that Tick.
Traced in `Drive` order, the 9 are (assignment by code order; no
per-commit print exists, so the assignment is consistent-with, not
independently printed):

| # | Commit | Why it commits |
| ---: | --- | --- |
| 1 | `CaptureFeed` (`Controller.mqh:272-295`) | New bar appended to the feed checkpoint (digest comparison differs) |
| 2 | `Step` (`Controller.mqh:296-348`) | Strategy `Save` after consuming the new bar |
| 3 | Bot walk (`Management.mqh:173-186`) | `managed_close` advanced; digest before ≠ after |
| 4 | Bot Amend intent (`Execution.mqh:300-360`, `SubmitAmend`) | New `sltp` intent in `unknown` state, before the send |
| 5 | Between Reconcile (`Execution.mqh:396-540`, `ReconcileOne`) | Bot intent `unknown → filled` + `BE_confirmed`/`SLTP_changed` events |
| 6 | Manual walk (`ManualBE.mqh:143-165`) | Manual 3000 `managed_close` advanced |
| 7 | Manual Amend intent (`Execution.mqh:571-613`, `SubmitManual`) | New manual amendment in `unknown` state, before the send |
| 8 | Final Reconcile (`ReconcileOne`) | Manual intent `unknown → filled`, record `watching → be_set` |
| 9 | `FlushStatus` (`Controller.mqh:114-121`) | New `bot_be`/`manual_be` component states |

Each `CAZJournal::Commit` (`Journal.mqh:214-258`) does: `TipMatches`
(cheap, cached tip), `AZJournalStateValid` (loops positions, manual,
intents, attempts, and — per pending event — `AZEncodeEvent` string
builds), a full-state binary encode (`AZStateCodeAZState`,
`StateCodec.mqh:955-1001`: feed 200+100 bars, strategy history ~200
bars, H1/liquidity/IFVG/order-block checkpoints, controls, components,
pending events), a SHA256 over the payload (`CryptEncode`), and **two**
`FileFlush` calls (header+payload, then commit marker). A commit is
therefore a full-state operation, not a delta write — and tick 2 does
nine of them.

### 3.2 Full-state digest / decode counts on tick 2 (counted from code)

`AZExecutionStateDigest` (`Readiness.mqh:22-23`) is a full-state binary
encode + SHA256, identical in cost class to a commit's encode. Counted
from the call graph on the tick-2 path (each `AZPrepareReadiness` costs
**two** on the success path: one in `AZPrepareReadiness` itself,
`Readiness.mqh:121`, and one inside `AZReadinessComponents`,
`Readiness.mqh:38`).

**Correction note (review finding, verified against the cited code
lines, not copied blindly):** the original draft of this section
undercounted. It counted only the `Refresh` part of each
`Controller::Reconcile` and only one `Rebind` per Amend, and it omitted
the single digests that `AZReadinessComponents` performs outside any
`Prepare`. The corrected count below re-traces every call site. The
key structural facts, each re-verified:

- Each `Controller::Reconcile` (`Controller.mqh:256-269`) runs **two**
  Prepares: the executor `ReconcileOne` terminal `Rebind`
  (`Execution.mqh:538` → `Rebind:127-135` → `AZPrepareReadiness`) **plus**
  the trailing `RefreshReadiness` (`Controller.mqh:269` →
  `RefreshReadiness:200-251` → `AZPrepareReadiness`).
- Bot `Amend` (`Execution.mqh:560`) runs `ReconcileOne` (its own
  terminal `Rebind`) **and** `SubmitAmend`'s `Rebind`
  (`Execution.mqh:305`): 2 Prepares, not 1.
- Manual `SubmitManual` runs **three** `Rebind`s
  (`Execution.mqh:574, 587, 597`), not 1.
- `AZReadinessComponents` single digests (`Readiness.mqh:38`) outside
  any `Prepare` were entirely omitted before: bot `SubmitAmend` →
  `AZStopImprovementReady` → `AZManagementReady` → `Components` (1);
  manual `Ready()` → `AZManagementReady` (1); manual `SubmitManual` →
  `AZManualStopImprovementReady` × 3 (3) = 5.

| Operation | Count on tick 2 | Notes |
| --- | --- | --- |
| `AZPrepareReadiness` calls, management-only floor | 14 | Initial Reconcile `Rebind` + trailing Refresh (2); Drive Refresh (1); bot-Amend `ReconcileOne` `Rebind` + `SubmitAmend` `Rebind` (2); between-Reconcile `Rebind` + trailing Refresh (2); manual-ready Drive Refresh (1); manual `Ready()` (1, `ManualBE.mqh:21`); manual `SubmitManual` `Rebind`s (3); final-Reconcile `Rebind` + trailing Refresh (2) |
| → state digests from Prepares | 28 | 14 × 2 |
| `AZStateEqualInternal` (2 digests each) | 4 calls → 8 digests | Initial, between, and final `ReconcileOne`s (`Execution.mqh:531`) plus bot-Amend's internal `ReconcileOne` |
| `CaptureFeed` before/after digests | 2 | `Controller.mqh:283` |
| Bot walk before/after digests | 2 | `Management.mqh:176` (the manual walk has no such pair: `ManualBE.mqh` commits directly) |
| `AZReadinessComponents` digests outside any `Prepare` | 5 | Bot `SubmitAmend` 1 (`Readiness.mqh:149` → `:140` → `:38`); manual `Ready()` 1 (`ManualBE.mqh:22`); manual `SubmitManual` 3 (`Execution.mqh:576, 587-588, 597-598`) |
| **State digests, management-only floor** | **45** | 28 + 8 + 2 + 2 + 5 |
| Journal commits (each: encode + SHA + Valid) | 9 | §3.1, sequence-verified |
| **Subtotal, full-state operations, management-only floor** | **54** | 45 digests + 9 commits; excludes the next row |
| Full-journal Load/scan record decodes | ~19 + ~22 | Bot `Send` → `DurableIntent` (`ExecutionCases.mqh:22-37`: opens `journal.bin` and decodes **every** record from sequence 1 to the then-current tip, ~19 records at bot-send time — sequence 19, verified against the commit order — each a full-state decode); manual `SendManual` → `journal.Load` (`Journal.mqh:156-204`: SHA + full-state decode + `AZJournalStateValid` per record, ~22 records at manual-send time — sequence 22, likewise verified; the manual `journal.Load` call site is the fixture `SendManual` at `ManagementCases.mqh:50`, not `Journal.mqh` itself; line 229 cited before is inside `Commit`) |
| **Total including Load scans, management-only floor** | **95** | 54 + 41 |
| Broker Snapshots (SnapshotValid digest each, small snapshot) | ~15 | §2.1 Sleep bound ~30 ms |
| Broker History calls (history digest each, few records) | ~11 | Reconciles, Refreshes, Step branch |

**Inferred Step-branch row (resolves the §2.2 / §3.2 inconsistency):**
a setup-bearing Step (`Controller.mqh:336`) adds 3 more Prepares — the
Step `Reconcile`'s terminal `Rebind`, its trailing `RefreshReadiness`,
and the explicit `RefreshReadiness` after it — = 6 digests, plus 1 more
equal-check (the Step `ReconcileOne`, `Execution.mqh:531`) = 2 digests,
for **+8 digests**. The Step strategy-`Save` commit is already counted
in §3.1 (#2), so no further commit is added for Step pre-entry work,
and the blocked-commit case is excluded by the measured 9 (§2.2 note).
Step-inclusive totals are therefore **17 Prepares / 53 digests /
62 operations / 103 including Load scans**.

**`EnterBatch` open item (per setup, not folded into the rows above):**
inside `EnterOne`, the figure is 0 or 5 digests — 0 if entry is denied
before `ReconcileOne` (`Execution.mqh:149`, early deny), 5 on completion
if it reaches `ReconcileOne` and that `ReconcileOne` runs to completion
(equal-check 2 + terminal `Rebind` Prepare 2)
plus `AZAdmission` (`Risk.mqh:67`, via `AZReadinessComponents`, 1)
before denying on the missing daily baseline. The review's 0-or-5 is
that `EnterOne`-internal figure. This worker's own trace adds one
further per-setup source the review did not count: `EnterBatch`
(`Execution.mqh:387`) calls `Reconcile` after **every** `Enter`,
ignoring `Enter`'s return value, adding 4 digests per setup
(equal-check 2 + terminal `Rebind` Prepare 2) on completion of the
post-`Enter` `ReconcileOne`. The full `EnterBatch` open item is therefore **4-or-9
digests per setup** (4 + the 0-or-5) on completion. A `ReconcileOne`-failure
branch falls outside {4, 9} and must be bracketed as such: an early
Snapshot/History failure yields fewer than 4, and an `Unresolved()` failure
after the sequence advance yields exactly 2 — equal-check only, no `Rebind`.
In the consistent P4 scenario both `ReconcileOne`s complete, so 4-or-9 stands
as the bracket for the two denial branches; with exactly 1 setup, the
totals would become 57-or-62 digests / 66-or-71 operations /
107-or-112 including scans; the figure scales per setup, which is why
§7 must return the Step setups count **and** the Step entry outcome.
Printed diagnostics cannot resolve which branch was taken, so no
`EnterBatch` digests are included in the 53 / 62 / 103 Step-inclusive
totals above. An `EnterOne` commit after a passed `Admission` would
likewise break the measured 9, so the consistent case is denial
before any entry commit — but that, too, is for §7 to confirm, not
assumed as proof.

Tick 1, for comparison, has: 1 commit inside the callback,
`CaptureFeed` 2 digests, `ReconcileOne` equal-check 2 digests,
3 Prepares (initial-Reconcile `Rebind` + trailing Refresh + Drive
Refresh) = 6 digests, no Amend, no Load scan — **11 full-state
operations** (10 digests + 1 commit) against tick 2's management-only
**54 + 41 record decodes** (Step-inclusive 62 + 41). The
management increment is therefore dominated, in count terms, by
**repeated full-state work**: 8 extra commits, 35 extra digests
(45 − 10), and two O(sequence) journal scans — not by bar walks,
proposal geometry, or send counts, which are all tiny (§2.4).

### 3.3 Per-operation wall cost: inferred, not measured — the gap in the case

No per-operation timing exists for this path, so the conversion from
counts to seconds rests on two aggregate anchors from the same Tester
runs, both stated with their limits:

- **Seed commit anchor:** in the P4 seed, the `strategy_save → commit`
  wall gap is 09:33:44.806 → 09:33:45.237 = **431 ms**, and that interval
  is dominated by one `AZManagementCommit` (full-state journal commit on
  a comparable state: 200/100 feed, ~200-bar strategy history). A single
  full-state commit is therefore **≤ ~0.43 s** in this environment, not
  ~2.6 s. (Dividing the tick-2 increment by the 8 extra commits gives
  20.86 / 8 ≈ 2.61 s per commit, but that attribution is circular: it
  assumes commits are the only increment, which §3.2 refutes.)
- **Adoption-bundle anchor:** the first-drive → tick-1 wall gap
  (15,793 ms) minus the tick-1 callback (5,032 ms) leaves **~10.76 s**
  for adoption + stale refusal + changed refusal + release. That bundle
  contains 2 commits and ~6 Prepares (~12 digests) plus 2 Reconcile
  equal-checks (~4 digests) and several Snapshot/History digests —
  roughly 18 full-state operations — i.e. **~0.6 s per full-state
  operation** if the bundle is dominated by those operations.

Together the anchors suggest a per-full-state-operation cost of roughly
**0.3–0.6 s in this Tester environment**. Verified arithmetic on the
corrected denominators (§3.2), where a "full-state operation" is a
state digest or a journal commit (Load record decodes are counted
separately, below, because a per-record decode is not the same cost
unit as a full-state digest): management-only floor, tick 2
25.89 / 54 ≈ **0.48 s** per operation and tick-2 increment
20.86 / (54 − 11 tick-1 operations) = 20.86 / 43 ≈ **0.49 s**; with the
inferred Step branch, 25.89 / 62 ≈ 0.42 s and 20.86 / (62 − 11) =
20.86 / 51 ≈ 0.41 s; with one setup's `EnterBatch` open item included,
25.89 / 66 ≈ 0.39 s to 25.89 / 71 ≈ 0.36 s. Every variant lands in the
0.3–0.6 s range, so the corrected counts do not break the cost fit —
they re-base it. Applied to tick 1's 11 operations, the range predicts
~3.3–6.6 s against the observed 5.0 s (the remainder being Poll,
History, Snapshot, and component work). If the 41 Load record decodes
are instead folded into the denominator, the tick-2 average falls to
25.89 / 95 ≈ 0.27 s per encode/digest/decode, just below the range —
which is why the denominators above are stated explicitly rather than
blended. The fit is coherent, but it is **not a proof**:
the anchors are aggregates that also contain Panel, Snapshot, History,
and string work, and the per-operation cost could equally be Tester
file/agent overhead (Common-Files flushes, journal handling) rather
than code cost. One code mechanism is a genuine candidate for the
per-encode cost and must be named, not assumed: `CAZBinaryIO::Transfer`
(`BinaryIO.mqh:12-26`) calls `ArrayResize(m_bytes, m_at + n)` for
**every field** of every encoded struct, with no growth reserve — a
full-state encode performs thousands of such resizes over a buffer of
tens of kilobytes, so if the MQL runtime reallocates-and-copies on each
resize, encode cost is quadratic in state size. Whether it does so is a
runtime property that cannot be observed from Linux, and no measurement
in this report distinguishes it from Tester I/O overhead. That
distinction is exactly what the §7 instrumentation is for.

### 3.4 What the trace does and does not establish

Established (code + printed counts):

- The tick-2 increment is management-block work, not a hang: the
  callback returns, all 14 formerly skipped assertions pass, sends are
  exactly 2, sequence advances exactly 9, and the run repeats within
  ~700 ms across 4 invocations.
- No unbounded loop, no retry loop, no repeated phase, and no
  uncapped walk exists on this path (§2.4). The only repetitions are
  the designed serialized-reconciliation sequence: Reconcile →
  phase → Reconcile → phase → Reconcile, each required because a
  phase may only run on an independently reconciled receipt and each
  Amend must be proven before the next phase runs
  (`AZManagementExecutionResolved`, `Management.mqh:91-105`;
  `Unresolved()` gates in `Execution.mqh`).
- The counts that scale the cost are state size (200/100 feed,
  ~200-bar strategy history, pending events) and journal sequence
  (~19–22 records at scan time), not order/position counts (1/2/3).

Not established (would require per-phase measurement):

- Which of the 54 full-state operations (62 with the inferred Step
  branch; 95 / 103 including Load record decodes) dominates (commits vs
  digests vs Load scans vs `AZJournalStateValid` event encodes).
- Whether the ~0.3–0.6 s per-operation cost is BinaryIO resize cost,
  Tester Common-Files flush cost, or a mix — and therefore whether
  the same 26 s would occur in a live terminal at all.
- Whether the baseline ~5 s Drive (1 commit inside the callback,
  10 digests, 11 operations) is itself
  "expected": it is far above what the counted small operations
  suggest, which means the same unmeasured per-operation cost is
  already present without management. A disposition that calls
  tick 2 "explained" while leaving the 5 s baseline unexplained
  would be incomplete.

## 4. Comparison with the other ROUND24 controller measurements

None of these bounds the P4 tick-2 path, for a distinct reason each:

| Measurement (ROUND24) | Value | Why it does not bound P4 tick 2 |
| --- | --- | --- |
| Startup summary `max_callback_ms` | 10,893.44 ms (affected) / 9,695.297 ms (matrix) | Different controller instance and different scope. It is `controller.MaxCallbackMs()` captured at `ControllerCases.mqh:574` from the **main-flow** lifecycle instance only. The P4 instance's `MaxCallbackMs` is never copied into `az_controller_latency` — the same category error ROUND20 Item 7 §6 identified for the older 906 ms figure, with new numbers. A main-flow maximum cannot bound a P4 callback. |
| Startup summary `max_timer_ms` | 8,603.467 ms / 8,725.191 ms | Different callback and different instance. It measures main-flow `Timer()` (which itself calls `Tick`, then Observe Pump, broker-sessions driver, telemetry Pump, `FlushStatus`, and Panel `Render`). A Timer maximum is not a Tick maximum, and P4 Timers do not run management at all (their internal Ticks fail the gate, §2.2). The P4 Timer wall itself is 5,688 ms (affected order 0: init print 09:33:45.675 → timer print 09:33:51.363), consistent with (not measured as) a ~5 s baseline Tick plus ~0.7 s of Timer-only work — the ~0.7 s is inference, not a measurement. |
| Startup `tick_calls` / `timer_calls` | 14 / 13 | Counts of explicit main-flow calls in the lifecycle case (Timer-internal Ticks are not counted). Counts are not work caps. |
| `max_feed_work` = 8, `max_publication_work` = 16 | 8 / 16 | Feed work caps `Step` bars per `Drive` (`work < 8`, `Controller.mqh:380`); tick 2 Steps exactly 1 bar, so the feed cap is satisfied and irrelevant to the increment. Publication work caps the telemetry `Pump` batch in `Timer`, which does not run inside `Tick` at all. Neither cap covers journal commits (9, uncapped in `Drive`), readiness preparations (14; 17 with the inferred Step branch), state digests (45; 53 with the Step branch), or journal Load scans (O(sequence) per send) — the operations that dominate tick 2. |
| Controller suite wrapper | 547.848 s (affected) / 516.474 s (matrix) vs 600 s runner timeout | The 600 s figure is a **runner timeout**, not a performance bound, and must not be described as one. The P4 cases consume ~53 s per order (~106 s per suite run, ~20% of the wrapper) — tick 2 alone is ~52 s of that. At 547.8 s the affected run used 91% of its runner window: the latency does not fail ROUND24, but it leaves thin margin on a slower machine, which is a suite-budget fact, not an acceptance. |
| Management suite wrapper | 36.596 s for 403 cases (~91 ms/case) | Standalone management cases run bot/manual phases on small states (15-bar feed, minimal strategy state) and are fast. The contrast supports state-size dependence (§3.2) rather than management-logic cost, but it does not bound the controller path: the controller state is an order of magnitude larger, and the controller path adds Reconcile/Refresh/Prepare repetitions and journal Load scans that standalone cases do not perform. |
| Strategy suite wrapper | 36–37 s for 588 cases | Same point: per-case speed elsewhere does not bound a full-state controller callback. |

In short: every smaller number in the return measures something else —
another instance, another callback, a capped sub-operation, or a
different state size. None of them is a global latency bound, and none
of them contradicts the 25–26 s P4 measurement.

## 5. Defect check: what was looked for and not found

- **No guard loosened, removed, or bypassed** on this path. The 2000 ms
  clock-agreement bound, the 600/300/3000 clock limits, the 15,000 ms
  snapshot-observed window (`Broker.mqh:118`), the 15 s BE-signal window
  in `SubmitAmend`/`SubmitManual`, the serialized-reconciliation gates,
  and the feed stabilization rule are all intact and all actually
  exercised (tick 1 fails on them; tick 2 passes on them).
- **No spurious repetition.** Each phase runs once per Drive; each
  Amend sends once; each Reconcile proves a distinct transition
  (initial receipt → bot proof → manual proof). The repetitions that
  exist (3 Reconciles on the management path, 14 Prepares on the
  management-only floor — 17 with the inferred Step branch, §3.2) are
  the designed proof chain, and
  removing any of them would weaken the receipt discipline, not fix a
  defect.
- **No uncapped or quadratic management loop.** Walks are O(200)
  validations with ~8 processed bars; `AZBEInputsMatch` is O(200) small
  bar encodes per phase; `AZBECostPoints` is a handful of `CalcProfit`
  calls; sends are 2.
- **One fragility, not a defect, flagged for the owner:** a 25.9 s
  callback exceeds the 15,000 ms snapshot-observed window in
  `AZSnapshotValid` (`Broker.mqh:110-118`), and tick 2 passes only
  because samples refresh mid-Drive. Corrected from the original
  draft's overstatement ("at each Reconcile/Amend boundary"): the
  phase sample itself is refreshed by each `Reconcile` updating
  `m_account` (`Controller.mqh:267-268`) before the bot/manual
  `PhaseSnapshot` (`Management.mqh:107`); Amend boundary snapshots
  feed `SameMaterial` (observed_msc excluded, `Execution.mqh:92-97`),
  not the phase sample. The sharper risk, which the original draft
  did not distinguish, is a **Rebind input-age crossing**: inputs are
  stamped at the previous `Refresh` (`Controller.mqh:200-251`), so a
  `Rebind` whose inputs age past the window before it runs would
  fail — a management failure caused by callback duration, not by
  market or consent state. This stays a fragility, not a defect:
  all four ROUND24 invocations passed, and no sample in them crossed
  the window at a check point.

## 6. Disposition and decision question

**Disposition: UNDETERMINED — design owner must decide.** The trace
rules out a hang, an unbounded loop, a spurious repeat, and a
management-logic blow-up, but it does not rule in "expected work":
the per-operation wall cost that turns 54 full-state operations
(62 with the inferred Step branch; 95 / 103 including Load record
decodes) into
~26 s is inferred from aggregates (§3.3), and the 5 s baseline Drive
shows the same unmeasured cost without management. Calling this
(i) EXPLAINED would assert a cost model that has not been measured;
calling it (ii) a GENUINE DEFECT would assert a defect (e.g. BinaryIO
quadratic resize) that has not been discriminated from Tester
environment cost. No code change is justified on this evidence, and
none is made — a speculative optimization (caching digests, capping
Load scans, batching commits) would weaken receipt discipline without
proof of where the time goes.

### Decision question (quotable verbatim in the ROUND26 handoff)

> Design owner decision required on AZ03 ROUND25 Item 3 (controller
> management callback latency, ROUND24 P4 tick 2, 25,432–26,249 ms across
> 4 invocations): do you (A) accept the traced operation counts in
> round25-item3-report.md §3 as expected work on this fixture — 9 journal
> commits, 14 readiness preparations (17 with the inferred Step branch) on the management-only floor
> (28 full-state digests from Prepares), 45 full-state digests in
> total on that floor (53 with the inferred Step branch, §3.2),
> 54 full-state operations in total on that floor (62 with the Step
> branch), and 2 full-journal Load/scan passes over ~19–22 records
> (95 / 103 including those scans), plus the `EnterBatch` open item
> of 4-or-9 digests per setup (§3.2, unprinted and therefore not
> included in the 53 / 62 / 103 Step-inclusive totals), on top of a
> ~4,793–5,046 ms baseline Drive — with the ratified bound that a
> P4 tick 2 on this fixture shape must not exceed 30,000 ms and the
> controller suite must remain inside its 600 s runner window, or
> (B) direct a diagnostic instrumentation item first
> (per-phase Drive elapsed prints, journal byte size per sequence,
> Step setups count, and Step entry outcome, as specified in §7)
> before any acceptance, on the grounds that the per-operation wall
> cost (~0.3–0.6 s per full-state operation — 25.89 / 54 ≈ 0.48 s on
> the management-only floor, 25.89 / 62 ≈ 0.42 s with the Step branch,
> inferred not measured) is not yet proven to be code cost rather
> than Tester environment cost? No latency acceptance is claimed by
> this report, no guard or timeout is changed, and a live-production
> callback bound is NOT set by this decision — it covers only this
> Tester fixture measurement. If neither option fits, state the bound
> you will accept and the evidence you require.

### Proposed acceptance criterion (for the owner to ratify or reject, not claimed here)

If the owner chooses (A), the criterion they would be ratifying is:

- **Scope:** P4 fixture shape only (200/100 feed, ~200-bar strategy
  history, 1 bot position, 2 manual records, journal sequence ≤ 30 at
  tick 2), Tester environment only.
- **Bound:** tick-2 callback ≤ 30,000 ms (ROUND24 range 25,432–26,249 ms
  plus ~15% headroom); baseline Drive (first-drive/tick-1) ≤ 6,000 ms;
  controller suite wrapper inside the existing 600 s runner window.
- **Violation conditions (any one reopens the item as a defect
  investigation, not an acceptance):** tick 2 exceeds 30,000 ms on the
  same fixture shape; the traced operation counts grow **beyond the
  corrected floor** (more than 9 commits, more than 14 management-only
  Prepares / 17 with the Step branch, more than 45 / 53 digests,
  more than 54 / 62 operations, or more than the 2 Load scans, or
  state growth beyond the §2.1 shape) without a matching code change
  — the old "extra Prepare" trigger is re-based here because it would
  otherwise fire immediately on a correct recount, not on a code
  change; a phase sample crosses the
  15,000 ms `AZSnapshotValid` window at a check point, or a `Rebind`
  input-age crossing (§5) occurs; or the suite
  wrapper reaches the 600 s window.
- **Explicitly not covered:** any live-production callback bound, any
  bound for larger states (more positions, longer histories, longer
  journals — Load scans grow with sequence), and any operating-clock
  path (not exercised here).

## 7. Exact Windows-owed follow-up

If the owner chooses (B) — or if the owner chooses (A) but wants the
production question answered later — the following diagnostic item is
owed. It is **specified here, not implemented here** (this item is
analysis-only; a diagnostic build is a separate item with its own
review, and any permanent production print would need separate
approval):

1. **Diagnostic build (temporary, not for release):** per-phase
   `GetMicrosecondCount` elapsed prints inside `Drive`, bracketing
   `CaptureFeed`, the `Step` loop, the initial `Reconcile`, the Drive
   `RefreshReadiness`, the bot phase, the between `Reconcile`, the
   manual phase, the final `Reconcile`, and `FlushStatus`; plus, per
   phase, the journal byte size (`AZControllerJournalBytes`-equivalent)
   and sequence at entry. Prints carry stage names and elapsed
   milliseconds only — no payloads, digests, bindings, paths, or prices
   (same hygiene as the ROUND20 Item 7 prints).
2. **Fixture print (in the P4 case only):** the tick-2 `Step` setups
   count **and** the Step entry outcome — allowed vs denied, and at
   which check (Step `allowed` gate, `EnterOne` early deny,
   `ReconcileOne`, or `AZAdmission` denial on the missing daily
   baseline) — plus the in-`Step` `RefreshReadiness` result, to
   confirm or refute the §2.2 inference that a setup-bearing Step is
   what enables the initial `Reconcile` at tick 2 **and** to close
   the §3.2 `EnterBatch` open item (4-or-9 digests per setup, and
   whether any entry commit occurred).
3. **Rerun:** affected controller suite only (the P4 cases live there),
   on the diagnostic build, under the existing 600 s runner window
   (no timeout change). Return: the per-phase elapsed table for all
   four P4 tick-2 invocations, the journal byte size at sequences
   15 and 24, the Step setups count, the Step entry outcome, and the
   suite wrapper time.
4. **Decision the rerun enables:** if one phase (e.g. a single commit,
   a single Load scan, or `AZJournalStateValid` event encoding)
   dominates, that phase is the defect/optimization target and a fix
   item can be scoped to it; if the cost spreads evenly over the
   54 full-state operations (62 with the Step branch) at ~0.3–0.6 s
   each, the owner can ratify
   the §6 criterion (or revise its bound) knowing the cost model is
   measured, and can separately decide whether a live-terminal
   measurement is needed before any production inference.

No other Windows rerun is required by this disposition. In
particular: no native rerun is needed to confirm the counts in §3
(they are code counts plus printed sequence/send/server values), and
no rerun of Items 1–2 is implied by this item.

## 8. Files changed and count reconciliation

- **Files changed: none — analysis only.** The only file written by
  this item is this report itself
  (`docs/handoffs/2026-10-28-az03-native/continuation/round25-item3-report.md`).
- **Native asserts changed: none. `suites.json`: untouched** (read
  total 3726, controller 344, in this tree; that total differs from
  the ROUND24 report's 3720/338 because this tree already contains
  later changes, not because this item changed anything).
- **Python files changed: none.** No guard changed (verified by
  reading the gate, bound, and window code cited above; no
  `grep`-able guard edit exists because no file was edited), no
  `Sleep` added, no policy selected on the still-open design
  questions (operating-home policy-2, latch Q1–Q3/L6–L7,
  768/stored-head/48 h budget — none are dispositioned here).

## 9. Test results (sanity set for the files studied)

System `python3` + `pytest`, `PYTHONPATH=src`, this tree, no native
execution (these tests check fixture/selector contracts in Python only):

- `tests/test_az03_native_controller.py`
  `tests/test_az03_native_controller_p4_diag.py`
  `tests/test_az03_native_controller_recovery_p2p4.py`:
  **16 passed, 1 skipped, 0 failed** (0.28–0.31 s).
- The 1 skip is the pre-existing guarded native fixture lane
  (`test_az03_native_controller.py:386`), an opt-in gate, not a pass
  and not a failure.
- Ruff on the same three files: **All checks passed**.
- `data/processed/nas100.sqlite` SHA-256 verified after the runs:
  `89660043f2082f7c917bf3acbd245cc1bc69f049d28b603533922510c5a096b2`
  — identical to the task baseline; no restore needed, no `-wal` /
  `-shm` sidecars created by these runs.

## 10. Explicit limitations

- **Native NOT RUN here; compilation unproven here.** Every MQL
  citation is code-reading; a misread line number or call-graph edge
  would surface only at Windows compile/run time, which is why §7
  asks Windows to return measured per-phase data rather than trusting
  this trace's cost allocation.
- The tick-2 `Step` setups link (§2.2) is an inference from gate
  logic, not a printed value; the journal-commit assignment in §3.1
  is an ordering-consistent assignment, not per-commit timing.
- Per-operation costs (§3.3) are inferred from two aggregate wall
  intervals, not measured; the BinaryIO resize mechanism is a
  candidate, not a finding.
- The 15,000 ms snapshot-window fragility (§5) is a risk analysis,
  not an observed failure: all four ROUND24 invocations passed.
- This item does not disposition Items 1–2, the operating-home
  policy-2 decision, latch ratification, the 768/stored-head/48 h
  budget, or any production latency question. Status remains
  `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.
