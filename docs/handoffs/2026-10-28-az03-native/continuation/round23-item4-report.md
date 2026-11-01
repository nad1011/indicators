# ROUND23 Item 4 — Controller management seed fails in both orders (14 cases skipped)

## Status

- **Base:** remote head `1e3f488cc2b3c7a165dab8d3dce80baffd56d52e`, branch
  `feature/az03-native-mql5`, repo `nad1011/indicators`, local tree
  `~/workspace/az03/1e3f488/`.
- **Scope:** fixture diagnosis + repair only, in
  `mt5/Tests/AZ03/ControllerCases.mqh`, function
  `AZControllerManagementFixCases` (seed block, now lines 698–762).
- **Native: NOT RUN on this Linux machine.** This machine has no Windows,
  MT5, MetaEditor, PowerShell, Wine, runner, or private state. Nothing in
  this report is a native PASS. Windows must rerun the controller suite in
  **both** orders to prove closure (see "Windows verification still owed").
- **No push, no Live, no EA attach, no migration commit, no real Telegram
  send.** No production file was touched, no guard or seed requirement was
  weakened, and no downstream assertion was changed.
- **Disposition: DIAGNOSTIC-CARRY.** The diagnostic wipe described below
  is fixed in the fixture code; the seed failure itself is **OPEN** pending
  Windows stage prints. This report must not be read as FIXED for the seed
  failure (see the conclusion at the end of this report).

## Review-fix note (report text only; no code changed by this pass)

This pass corrects the report text only, as specified by the independent
review, and changes no code, assertion, guard, production file, registry
value, or Python file. Corrections applied: (a) Item 3 triage direction
inverted back — a persistent step-0/`strategy_h1` refutes, not confirms,
the stale-flag explanation; (b) floor headroom corrected to 98160 ≥ 97200
(headroom 960, not 120); (c) adoption last-bar close corrected to `opened`
(open `opened−300`, close `opened`), diff 0, not 300; (d) the order-1
position swap at `ControllerCases.mqh:723` is now noted explicitly;
(e) Release citation corrected to signature 187 / clearing 193, with the
empty-code claim conditioned on successful open and successful Release;
(f) disposition stated explicitly as DIAGNOSTIC-CARRY, and the
"genuinely repairs" paragraph scoped to the code-recording wipe only.

## What ROUND22 showed

- Tested head `53cc7d7b16dea3e9dcfcf209c58fb20656994326`, MetaEditor 6230,
  Windows Python 3010 passed / 22 skipped / 0 failed.
- Controller suite: registry **338**, summary **324**, 3 failed. Two of the
  failures are the phase-fixture seed asserts
  `phase_fixture_has_real_feed_strategy_bot_and_manual_evidence_0` and `_1`.
- Diagnostics for both orders: `seeded=false code=` — empty, no error code
  recorded. The source then continues past seven assertions per order,
  exactly 338 − 324 = **14** missing cases.
- Phase diagnostics timestamps: order 0 at 19:45:29.457, order 1 at
  19:45:29.477 (20 ms apart). That timing is used below only as an inference
  that the seed fails early, not as proof of which stage.
- The separate management suite passing 403 cases is **not** used as evidence
  for these phase tests. It is used only as a constraint in one place below
  (the Enter/Adopt pattern is exercised elsewhere), and the report does not
  claim it validates the skipped controller phase tests or the former ~22 s
  Tick2 paths.

## Finding 1 (proven): the empty error code is an error-wipe ordering defect

The old seed block ended, in order:

```mql5
seeded=seeded && AZManagementCommit(GetPointer(journal),GetPointer(shared),next,error);
journal.Close(); owner.Release(error);
AZAssert(seeded,"phase_fixture_has_real_feed_strategy_bot_and_manual_evidence_"+IntegerToString(order));
if(!seeded) { Print("phase seed: ",error.code," ",error.message); ... }
```

`CAZOwnership::Release` — signature at `mt5/Include/AZ03/Ownership.mqh:187`,
clearing at line 193 (`CloseHandle(); error.code=""; error.message="";
return true;`) — on success clears the error. `Journal::Close`
(`Journal.mqh:44`) takes no error argument and cannot clear it. So
whenever `AZControllerOpen` succeeded (the owner was held) and a later seed
stage failed, the successful `Release` **erased that stage's code before it
was printed**. The ROUND22 `code=` (empty) is explained by this ordering
defect **only on that condition**: the old print showed empty only
provided `Release` succeeded after a successful open. If
`AZControllerOpen` itself had failed, `Release` returns `owner_not_held`
(`Ownership.mqh:189`), so the old print would not have been empty; if
`Release` itself had failed, it returns a failure code, not empty. The
empty code therefore does not, by itself, name the failing stage — it is
consistent with a successful open plus a successful (wiping) `Release`,
regardless of which later stage failed. This is a fixture diagnostic
defect, not a production defect, and it is the reason the old diagnostic
could never have named the failing stage.

A second silent-false path exists in principle and is why feed is split into
two stages below: `AZFixtureReady` (`mt5/Tests/AZ03/FeedCases.mqh`, line 69)
returns `first && feed.Poll(...) && health.ready`, and `CAZFeed::Poll`'s
`Wait` path (`mt5/Include/AZ03/Feed.mqh`, lines 132–134) returns true with
`health.ready=false` and `error.code=""`. A feed `Wait` on the second poll
would also print an empty code. The trace below argues this path does not
trigger for the phase bars, but the split stages make it visible if it does.

## Seed-stage trace (both orders; loop `order=0..1`, magic `9744+order`)

Seed order in the fixture, with the call site, what it checks, and the
Linux paper-trace verdict. "Passes on paper" means the prerequisites were
checked against the code and the fixture numbers; it is **not** a run result.

| Stage | Call (file:line) | What it checks | Paper-trace verdict |
|---|---|---|---|
| open | `AZControllerOpen` (`ControllerCases.mqh:100` → `owner.Configure` + `owner.Acquire` + `journal.Configure` + `journal.Create`) | Fresh nonce directory per run, distinct magics 9744/9745, `shared.value.journal.sequence=0` (required by `Journal::Create`, `Journal.mqh:205`); `Journal::Stamp` (`Journal.mqh:154`) sets schema 2, sequence, owner generation | Passes on paper; no journal/owner collision within the run |
| enter | `executor.Enter(setup, opened, decision, error)` (`Execution.mqh:374`, `EnterOne:141`) | RiskFixture setup (entry 1000, stop 950, ATR 4, target 1112.5, direction long, campaign 950/951); entry window `now − source = 0`; size ask 1000, per-lot loss 50 USD, lots 20, planned loss exactly 1000, margin 2000, cost reserve 840; admission floor: conservative−required = 100000 − (1000 + 840) = 98160 ≥
floor 97200 (passes by 960, not 120); threshold 97200 =
max(total_floor 90000, loss_floor 97000) + operational_buffer 200
(`Risk.mqh:116`); `AZRegionCheck` with no live positions/consumed regions at admission; executor ctor (`Execution.mqh:363–364`) `m_busy=false`, `m_from=0`, `m_reconciliation_sequence=0` | Passes on paper |
| reconcile | `executor.Reconcile(opened, events, error)` (`Execution.mqh:548`, `ReconcileOne:393`) | History checks (`OwnHistory`, `Execution.mqh:224`) with `from_server` Jan 5 00:00, `until_server = opened`, re-sealed digest; auto-fill Send creates order 701 / deal 801 / position ticket 1001 / identifier 901; intent loop, unexplained-owned check, final `Rebind` | Passes on paper |
| adopt | `manual.Adopt(consent, error)` (`ManualBE.mqh:29`, `AdoptSample:42`), preceded by `AZManagementReady` (`ManagementCases.mqh:70`) | Consent ticket 3000, identifier 4000, magic `0` (not the binding magic), symbol NAS100, lots 2, entry 1000, current stop 995, target 1234, initial stop 990, original ATR 4, tick 0.01, confirmed at `opened`, expires `opened+60`, `AZManagementPolicy(b)`; `AZManagementReady` re-seals the account, sets reconciliation digest/tickets, state sequence, and inputs from the 15 adoption bars (`AZManagementBars(adoption,15,opened,false)`:
last bar open `opened−300`, close `opened`, diff 0 ≤ 315); ATR over the 15 flat adoption bars (1000/1002/998/1000) is exactly 56/14 = **4.0**, matching consent; position tuple, quote validity, `JournalStateValid` manual checks | Passes on paper |
| feed_configure | `feed.Configure("NAS100", ready.clock, rates, error)` (`Feed.mqh:290`) | Clears error, resets its own `m_use_effective=false` on success | Passes on paper |
| feed_ready | `AZFixtureReady(feed, rates, five, hours, health, error)` (`FeedCases.mqh:69`: two `Poll` calls with `monotonic_ms += 2000` between) | Phase rates: `observation.server_epoch = close−1` where `close = opened+2100`; 201 five bars and 101 hour bars around `close`; rejection bars overwrite `five[194..200]` with prices +90 (ids `be-*`, spread 1, volume 0) at unchanged server times; closed-bar counts 200 five / 100 hour (last raw bars excluded for lack of a successor). First poll returns `Wait("stabilizing")` (ready false, code empty, but `Poll` returns true); second poll is stable (identical bars), monotonic diff exactly 2000 (not `< 2000`), H1 available, append retains 200/100 | Passes on paper; the `Wait`-with-empty-code path is the reason feed is split into `feed_configure` and `feed_ready` |
| strategy_init | `strategy.Init(broker.account.economics[0].spec, ready.clock, error)` (`Strategy.mqh:221`) | Spec tick 0.01, symbol NAS100, map = fixture clock offset 0 | Passes on paper; shares Item 3's fixed Init path (see below) |
| strategy_step | `strategy.Step(five[i], known, decisions, setups, error)` over all `five[]`, with `known` hours where `hours[used].server_close <= five[i].server_close` (`Strategy.mqh:247`) | Step 0 supplies 83 hours. `AZM5BarValid` / `AZH1BarValid` require UTC fields, which `Feed::Closed` (`Feed.mqh:154–172`) sets from the same fixture map, so mapped UTC equals server epoch. Flat bars plus the late +90 jump bars were checked against opening-entry logic (body 0.5 vs ATR 2, then body 1 vs ATR ~74 after the jump) — no opening setup is expected, and no S04/ifvg/order-block failure mode was found on paper | Passes on paper, **but this is the least-proven stage**: it is the only stage whose phase inputs (close-anchored + rejection bars, pre-existing bot/manual/journal state) are not exercised by any other passing suite |
| strategy_save | `strategy.Save(shared.value, error)` (`Strategy.mqh:266`), after unconditional `feed.Checkpoint(shared.value)` | Saves strategy state into the shared state | Passes on paper |
| commit | `AZManagementCommit(journal, shared, next, error)` (`Management.mqh:76`), after account epoch moved to `close−1` | `JournalStateValid` (`Journal.mqh:46`) sections (positions, manual, consumed regions, intents, attempts, feed revision sequence defaults next=1/last_ack=0, events) | Passes on paper |

Note — order-1 position swap (previously unmentioned in this report):
order 1 swaps `broker.account.positions[0]` ↔ `[1]` (tickets 3000 ↔ 3002)
at `ControllerCases.mqh:723`, after adopt and before feed/commit.
`Journal.mqh:53-59` validation is order-insensitive except for duplicates
(each position is checked individually, and only a repeated ticket fails),
and both orders failed in ROUND22, so the swap cannot be the shared cause
of the seed failure — but the trace's "both orders" claim is incomplete
without it, and commit for order 1 is not fully paper-proven on that point.

Verified fixture numbers (Python, UTC-consistent datetime roundtripping):
`now` = 2026-01-06 04:00, `opened` = 2026-01-06 02:00 (Tuesday),
`close` = 2026-01-06 02:35, hour bucket 2026-01-06 02:00, five[0] open
2026-01-05 09:50 / close 09:55, five[199] close 2026-01-06 02:30, hour[0]
open 2026-01-01 22:00, hour[99] close 2026-01-06 02:00, observation epoch
2026-01-06 02:34:59, inputs diffs 0 at Ready and 0 at Adopt, ATR 4.0, plan
lots 20, floor pass 98160 ≥ 97200 (headroom 960), history `from_server` Jan 5 00:00 <
boundary Jan 6 00:00, 83 hours supplied at step 0, M5 NY times Monday
04:50–21:30.

Cross-check that constrains where the failure can be:
`AZClockPopulatedControllerCases` (`ClockMaintenanceCases.mqh:43`, called via
`AZControllerCases` lines 1071–1072) does the same feed + strategy pattern
(`feed.Configure` with a fixture-clock configuration, `AZFixtureReady`,
`strategy.Init` with the economics spec, 200-step loop, `Checkpoint`,
`Save`) with standard `AZFixtureSource` bars, and its asserts passed in
ROUND22 (the controller's only ROUND22 failures were the two phase seeds and
the clock-recovery item). So the generic feed/strategy pattern is not the
defect; the phase-specific parts are Enter/Reconcile/Adopt, the custom
close-anchored + rejection bars, the pre-existing bot/manual/journal state,
and the final commit after `Checkpoint`.

`AZControllerReady` (`ControllerCases.mqh:92`) and `AZManagementReady`
(`ManagementCases.mqh:70`) are void helpers, so they get no stage of their
own; their preparation failures surface inside the enter/adopt stages (via
`Rebind`/`AZPrepareReadiness`), which the prints capture.

## Finding 2 (honest limit): the first failing stage is NOT isolated on Linux

The paper trace passes every stage, and no Python mirror of the full
executor/readiness/strategy exists in the repo (`src/az03_native/` holds
vectors, contracts, and helpers only), so no runnable replication of the seed
was possible on Linux. **No second code change beyond the diagnostic capture
below is justified on Linux evidence alone.** The per-stage prints are the
designated mechanism for Windows to name the failing stage. The shortlist,
in order of suspicion, is:

1. `strategy_step` — the only stage with phase-unique inputs and no passing
   analogue; a step-0 failure is also consistent with the 20 ms order gap.
2. `feed_ready` — the only stage with a proven silent-false path (Wait
   returns true with ready=false and cleared code).
3. `enter` / `reconcile` / `adopt` / `commit` — traced as passing, and the
   serialized management cases pass EnterBatch + Adopt with the RiskFixture
   clock, unmoved account epoch, and `AZManagementReady` before Enter; the
   phase fixture's differences (fixture clock offset 0, account epoch/history
   moved to `opened`, `feed.m5[0]` hacked to close at `opened`,
   `AZControllerReady` before Enter) were each checked and none was found to
   break a check on paper (mapped UTC still equals Jan 6 02:00, calendar
   window Jan 5 04:00–Jan 7 04:00 contains it, live-clock expiry Jan 7 04:00
   is after it, daily boundary is Jan 6 00:00, snapshot day is 2026-01-06,
   economics window contains it, NY row 0 contains it).

This report does not invent a seed repair, does not weaken a requirement,
and does not change production logic. If the Windows rerun names a stage,
that stage's code determines the follow-up fix.

## Diagnostics added (all in `ControllerCases.mqh`, seed block lines 698–762)

One line per stage per order, never per tick. Prints carry only the stage
name, the order, a ran/ok flag, and the error code (or, for
`strategy_step`, the failing bar index) — no binding/server/login/account/
key material, no prices, no paths beyond the stage names already in the
fixture. New variables, declared once at the top of the seed block (line
698): `seed_first_stage`, `seed_first_code`, `seed_first_message` (the first
failure's stage/code/message, captured at the stage, before any later wipe),
and `p4_ran`/`p4_ok` (per-stage ran/ok).

| Print (prefix `p4 phase seed stage=`) | What it captures |
|---|---|
| `open` (line 700) | `AZControllerOpen` result; `ran=1` always; code read immediately, before any later call can overwrite it |
| `enter` (705), `reconcile` (708), `adopt` (719), `feed_configure` (730), `feed_ready` (733), `strategy_init` (737), `strategy_save` (751), `commit` (759) | Per-stage `ran` (1 if all earlier stages passed, else 0 — the stage was skipped) and `ok`; `code` is `error.code` when the stage ran, else the first failure's captured code, so a skipped stage points at its cause instead of printing a stale/empty code |
| `strategy_step` (748) | Same ran/ok convention over the whole loop, plus `fail_i` (the first failing bar index, −1 if none) and the failing step's code; the loop breaks on the first failed `Step` instead of overwriting `error` on later bars |
| Legacy prints (line 762) | `Print("phase seed: ", seed_first_code, " ", seed_first_message)` and `Print("p4 phase seed order=", order, " seeded=", seeded, " code=", seed_first_code)` — same messages as before, but now reading the **captured** values instead of the post-`Release` (erased) `error` |

Gating is preserved exactly: every non-seed statement keeps its original
order and its unconditional/guarded behavior (`feed.Checkpoint` stays
unconditional; `AZControllerReady`, wiring, seals, position quotes,
`AZControllerConfiguration`, `service_config_id`/`version`,
`last_strategy_close=close−300`, and `next=shared.value` are unchanged).
The seed assert itself (line 762) is unchanged in name and position — it
still fires once per order inside the order loop, and the seven downstream
assertions per order are untouched.

## Repair (fixture only; before/after)

Before (old seed block, abridged): the seed was one chained boolean, and
the error was read only after `journal.Close(); owner.Release(error);`:

```mql5
bool seeded=AZControllerOpen(owner,journal,shared,error);
...
seeded=seeded && executor.Enter(setup,(datetime)opened,decision,error);
seeded=seeded && executor.Reconcile((datetime)opened,events,error);
...
seeded=seeded && manual.Adopt(consent,error);
...
seeded=seeded && feed.Configure("NAS100",ready.clock,GetPointer(rates),error) && AZFixtureReady(feed,rates,five,hours,health,error);
seeded=seeded && strategy.Init(broker.account.economics[0].spec,ready.clock,error);
for(int i=0;seeded && i<ArraySize(five);i++) { ...; seeded=strategy.Step(five[i],known,decisions,setups,error); }
feed.Checkpoint(shared.value); seeded=seeded && strategy.Save(shared.value,error);
...
seeded=seeded && AZManagementCommit(GetPointer(journal),GetPointer(shared),next,error);
journal.Close(); owner.Release(error);
AZAssert(seeded,"phase_fixture_has_real_feed_strategy_bot_and_manual_evidence_"+IntegerToString(order));
if(!seeded) { Print("phase seed: ",error.code," ",error.message); ... }
```

After (lines 698–762): each stage runs under its own `p4_ran`/`p4_ok` pair
with an immediately following print and first-failure capture; the step loop
breaks on the first failed `Step` with `p4_step_fail`/`p4_step_code`; the
commit stage is staged the same way; `journal.Close(); owner.Release(error);`
are unchanged, but the failure prints now read `seed_first_code` /
`seed_first_message`, captured **before** `Close`/`Release`.

Why this genuinely repairs the reported symptom: the reported symptom was
twofold — the seed fails, and no code is recorded. **This paragraph refers
ONLY to the second half, the code-recording wipe — not to the seed failure
itself.** The code-recording failure is proven to be the `Release` wipe,
and the capture-before-`Release` change removes it at its root: any stage
failure now survives to the print with its original code and message, and
the per-stage prints name the first failing stage instead of only the
final boolean. The seed-success question is deliberately not claimed here:
every stage's prerequisites verify on paper, so there is no Linux-visible
setup defect left to repair, and the Windows rerun (below) is the step that
either confirms the seed now passes or names the stage whose code drives
the follow-up fix. No requirement was weakened to get there: the seed
assert, the seven downstream assertions, and every stage's underlying
check are exactly as before.

## Assert counts and `suites.json` disposition (338 kept)

- File touched: `mt5/Tests/AZ03/ControllerCases.mqh` only.
- Comment-stripped literal `AZAssert(` count in that file: **188 before,
  188 after**. Derivation: the four replacements add no `AZAssert` and
  remove none — edits A, B, C contain zero `AZAssert` in both old and new
  text, and edit D's old and new text each contain exactly one (the same
  unchanged seed-assert call, still once per order inside the order loop).
  No assert was moved across a loop boundary, so the executed controller
  total is unchanged.
- Controller registry count: **338 before, 338 after**. `suites.json` was
  not modified: it is byte-identical, git blob SHA-1
  `4db82da2c87bcf54e2e8472278fb2513f17a1281`, SHA-256
  `ed4ab26c5a4f445162c59492c90da14e89f5084d7a68066b1529314ff6b25d9c`,
  controller `case_count` 338, management 403, registry total 3720 across
  22 suites.
- No `suites.json` update was made, and none is needed: the count did not
  change, so no derivation-to-a-pin was performed.

## Python verification (Linux)

- `tests/test_az03_native_controller.py`,
  `tests/test_az03_native_controller_p4_diag.py`,
  `tests/test_az03_native_controller_recovery_p2p4.py`,
  `tests/test_az03_native_management.py`: **20 passed, 2 skipped**.
- `tests/test_az03_native_activation.py` (pins controller 338 in
  `suites.json`): **25 passed**.
- No Python file was touched, so no Python mirror was updated and no Ruff
  run was required (scoped Ruff applies to touched Python files only).
- `data/processed/nas100.sqlite` SHA-256 before and after the test runs:
  `89660043f2082f7c917bf3acbd245cc1bc69f049d28b603533922510c5a096b2`
  — unchanged, and no `-wal`/`-shm` sidecars were created, so no restore
  was needed.

## Relationship to Item 3's fix

Item 3 repaired a strategy-seed flag defect: `m_use_effective` reset in
`Strategy.mqh` Init (line 245) and Restore (line 358), with seed-stage
prints in `StrategyCases.mqh` lines 169–186. That fix is **already present
in this tree** and is **not** re-applied or duplicated here.

The phase fixture's strategy seeding shares that path: it calls the same
`CAZStrategy::Init` on a fresh stack object, then `Step` in a loop, then
`Save` — it does not call Item 3's `AZStrategySeed` helper, so Item 3's
prints are not duplicated (the new prints here are fixture-stage prints
named `p4 phase seed stage=*`, distinct from Item 3's `strategy_seed_stage`
prints, and no Item 3 file was modified). Triage direction, corrected: the
phase strategy is a fresh stack object (`ControllerCases.mqh:736`) with no
`SetOperatingView` or `Restore` call in the fixture, and Item 3's
`m_use_effective=false` reset is already present in this tree
(`Strategy.mqh:245` in Init, `Strategy.mqh:358` in Restore). So a Windows
PASS is consistent with (not proof of) Item 3 having helped, but a
persistent step-0/`strategy_h1` on this tree would **refute** the stale-flag
explanation — it would exclude that sub-cause and point instead to the
other `strategy_h1` conditions at `Strategy.mqh:187-193` (invalid H1 bar,
H1 close after the M5 cutoff, mapped-UTC mismatch, or `observed_at` >
cutoff), needing a new H1-validation fix. Any other stage/code likewise
points at its own cause. Either way, the prints added here are what make
the distinction observable.

## Windows verification still owed (closure criteria)

Native was **NOT RUN** on Linux. Windows (MetaEditor 6230 or current) must:

1. Recompile the native harness and confirm 0 errors / 0 warnings for this
   change (the change is test-fixture-only, but only a Windows recompile
   proves it).
2. Rerun the controller suite in **both** orders and confirm both phase
   fixtures seed (`phase_fixture_has_real_feed_strategy_bot_and_manual_evidence_0`
   and `_1` pass).
3. Confirm the 14 previously skipped cases now execute (seven downstream
   assertions per order) and the controller summary count returns to **338**.
4. If any stage still fails, report the `p4 phase seed stage=*` line for
   that order (stage name, ran/ok, code, and for `strategy_step` the
   `fail_i`) — that line, not the old empty `code=`, is the input to the
   follow-up fix. In particular: a Windows PASS is consistent with (not
   proof of) Item 3 having helped, but a persistent `strategy_step` with
   `fail_i=0` / `strategy_h1` **refutes** the stale-flag explanation (fresh
   stack object, Item 3 reset already in-tree) and points to the other
   `strategy_h1` conditions at `Strategy.mqh:187-193`, needing a new
   H1-validation fix; `feed_ready` with an empty code implicates the `Wait`
   path; any other stage/code names its own follow-up.

## Files changed

- `mt5/Tests/AZ03/ControllerCases.mqh` — seed block of
  `AZControllerManagementFixCases` only (lines 698–762): per-stage
  instrumentation (`open`, `enter`, `reconcile`, `adopt`,
  `feed_configure`, `feed_ready`, `strategy_init`, `strategy_step`,
  `strategy_save`, `commit`), first-failure capture before
  `Close`/`Release`, and failure prints reading the captured values. No
  other function in the file was touched.
- `docs/handoffs/2026-10-28-az03-native/continuation/round23-item4-report.md`
  — this report.
- Nothing else. No production file, no Item 3 file, no Python file, and no
  `suites.json` change.

## Conclusion — disposition DIAGNOSTIC-CARRY

The honest disposition of this item is **DIAGNOSTIC-CARRY**: the diagnostic
wipe is fixed (failure codes now survive to the print, with the first
failing stage named), and the seed failure itself is **OPEN** pending
Windows stage prints. The "genuinely repairs" paragraph above refers only
to the code-recording wipe, not to the seed failure. This report must not
be misread as FIXED: closure requires the Windows rerun in both orders,
with both phase fixtures seeding and the 14 skipped cases executing, or
with a named failing stage driving a follow-up fix.
