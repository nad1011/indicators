# ROUND18 Item 4 — P4 diagnostics fixture (IMPLEMENTER report)

> CORRECTION NOTE (2026-10-31, report-only; no fixture code changed):
> Two Important interpretation errors found by the independent review
> (round18-item4-review.md, F1/F2) are corrected in this report below.
> F1: §2.2's History-delta claim is corrected — Tick 1/first-drive
> History deltas are vacuous (0→0 by construction) and must not be
> interpreted; only Tick 2's delta discriminates. F2: §5 H2's claim
> that later Ticks repeat the original code is corrected — after
> poisoning, later Ticks return generic `controller_storage_or_startup`
> with stale health, not the original code; H2/H7 evidence is the
> first-drive line's original code alone. The optional Tick 1 counter
> reset was NOT implemented (see the F1 note in §2.2): no assert reads
> the counter directly, but resetting it would also enable the
> `Advance()` side effect on any successful Tick 1 `History()` call,
> so a no-effect proof is inconclusive; the reset remains an open
> option for the Windows lane, with the exact lines in §2.2.
> `suites.json` is unchanged (controller 334, total 3677); all native
> cases remain NOT RUN.

Base: local tree `~/workspace/az03/5e67416/` (base `5e67416250fd8e42281a8410da4912f6b2930775`).
No older tree was touched. No push, no Live, no production EA attach or
AlgoTrading change, no migration commit (Observe-only), no real Telegram
send, no real trade/SLTP, no trust-key action, no guard loosened.

## Status (read first)

- The old six controller phase failures and the roughly 299-second
  local-input delay are **UNRETESTED on this closure, not fixed and not
  reproduced**. Nothing in this item claims otherwise.
- Native cases added/changed here are **NOT RUN** on this machine (no
  Windows/MT5/MetaEditor here) and compilation is **unproven** here.
  Nothing here is Windows/MT5 proof, native acceptance, or release
  certification.
- The fixture is **diagnostic-only**: it adds `Print` lines and one
  compile-time selector. It adds **zero native asserts**, so
  `suites.json` is unchanged (see §6).
- No infinite loop is inferred. The `Load` algorithm is **not** replaced
  or modified: `mt5/Include/AZ03/ServiceInputs.mqh` contains zero
  P4 references (verified by grep). Instrumentation is at the call
  site, wrapping the real calls.

## 1. What was already established (not re-litigated)

From `round15-controller-latency-review.md` and the P4 sections of
`round16-taskP2P4-coalesce-controller-report.md`:

- **Ruled out** (phase failures): activation expiry (final Ticks run
  inside the `close+60` window); pending drain (drained before the
  final Ticks, on the fixture's own terms); developing-bar decoy
  (`Feed.Closed()` excludes it; the rejection last bar is the final
  feed bar); BE arithmetic (reserve 10 gives the expected stop 1010);
  selection order-dependence (both variants fail the same three
  asserts; the variant swap does not by itself explain a cause).
- **Refuted, do not reuse**: the earlier "second Tick gets no fresh
  receipt" claim. `ReconcileOne` increments the reconciliation
  sequence unconditionally after the state-equality commit check, and
  Controller `Reconcile` sets `fresh_receipt` when the executor
  sequence exceeds the prior sequence and `LastReconciled` succeeds.
- **Deterministic from code**: at the first final Tick, feed `Poll`
  sees the bar set grow, so `Stable()` returns false, Poll returns
  Wait ("stabilizing"), `m_feed_ready` is false, and the management
  gate fails at the first final Tick. The second Tick's feed path
  holds on paper (stable, successor rule, `H1AvailableThrough`,
  cutoff/observation checks, `AZBEWalk`/`AZBEProposal` satisfied by
  the rejection bars).
- **Open, unproven suspect** (not a finding): a
  `ConfigureRuntime`/`Restore` bounds failure at the first Drive
  (e.g. strategy `Restore` pivot/count bounds against the 200-bar
  history, which `Step` itself never checks). Pivot counts cannot be
  computed without running the strategy; no code was changed on its
  basis.
- **Latency**: the gap sits between two consecutive printed asserts
  (`local_input_bound_directory`, `ControllerCases.mqh:340` in the
  old numbering) with exactly one call between them:
  `service.Load(output, error)` for an expected-absent service.
  On the expected absent path `Load` constructs an empty snapshot,
  assigns it, then `AZReadCommittedBinary` returns
  `AZFail(local_input_absent)` immediately if `FileOpen` returns
  `INVALID_HANDLE`. There is no loop, Sleep, network, clock replay,
  or callback on that path. `Load`, `AZReadCommittedBinary`, and
  `Types.mqh` were byte-for-byte unchanged across 1fee133 / dcab4df /
  current at review time. An unexpectedly present `service.bin`
  could reach the 1 MiB bounded payload loop, so absence is a
  fixture expectation, not runtime evidence — but even that loop is
  bounded and cannot explain 299 s. The 1001 ms busy-wait spin in
  `AZControllerRefreshService` lives in the later Clock/Recovery
  cases, not in this gap. The gap is consistent with an
  environmental/scheduling stall inside the single `Load` call or
  with delayed log flushing between the two prints — a hypothesis,
  not a finding.
- **Dispatch order** (full order, `AZControllerCases()`):
  ConfigurationFix, IdleFix, ReceiptStageFix, ManagementFix,
  Publication, HistoryOnly, ManualConfirmation, NoClock, then
  Baseline, Receipt, Deadline, Bootstrap, LocalInput, Clock,
  Lifecycle, ClockExtension, ClockRecovery, ActivationDormant.
  LocalInput therefore runs after Bootstrap and all earlier Fix
  cases, so an earlier lifetime/memory interaction remains possible
  but unproven. This is exactly what the standalone-vs-full-order
  comparison discriminates.

## 2. Fixture design

### 2.1 Selector: one suite, two modes

There is no per-case selector in the existing runner, and inventing a
second registry suite would double-count the same asserts. The
selector is therefore a compile-time define on the existing
`controller` suite:

- **Full preceding-case order (default):**
  `AZControllerCases()` runs exactly as before, in the dispatch order
  above, with P4 prints embedded in `AZControllerLocalInputCases`
  and `AZControllerManagementFixCases`. The original line-709
  `phase diagnostic` print is **retained unchanged**; the P4 lines
  supplement it, they do not replace it.
- **Standalone local-input only (`AZ03_P4_DIAG_STANDALONE` defined):**
  `AZControllerCases()` returns after calling only
  `AZControllerLocalInputCases()`, with the summary fragment
  `"p4_standalone":{"local_input_only":true}`. No other case runs,
  so no preceding-case state exists. The standalone case is a true
  isolation test by construction: it uses only fresh locals (fresh
  `CAZServiceInputs`, fresh owner/journal, test-only magic `9732`)
  under the run's own nonce root, so it cannot inherit state from
  any earlier case.

The define is supplied by a new runner switch (see §4), never by
editing a fixture file on Windows. The guarded runner still compiles
the actual production EA for the `controller` suite and still runs
the 600-second controller terminal timeout in both modes (the
timeout is deliberately **not** shortened: the original stall was
~299 s, and a shorter timeout would mask a reproduction).

### 2.2 What is recorded, and where

New helper file `mt5/Tests/AZ03/ControllerP4Diagnostics.mqh`
(Print-only, zero `AZAssert`):

- `AZP4DiagServiceBin(tag, dir)` — `service.bin` presence
  (`FileIsExist`) and byte size (`FileSize` only; the payload is
  never read and never logged) immediately before and after each
  `Load`. It prints the relative directory **length only**, never
  the directory string.
- `AZP4DiagElapsed(tag, mono0, mono1, micro0, micro1)` — real
  elapsed time from `GetTickCount64` (monotonic milliseconds) and
  `GetMicrosecondCount`, with start/end values printed so a gap can
  be placed against agent/terminal log timestamps even if the log
  itself is flushed late. **No `Sleep` is used anywhere in the
  fixture, and no elapsed figure is taken from `TimeCurrent` or
  `server_epoch`**: Strategy Tester Sleep advances virtual time
  (the ROUND16 lesson), so Tester virtual time cannot measure a
  real stall. `GetTickCount64` is real monotonic wall time.
- `AZP4DiagHealthLine(health)` — `controller.Health()` rendered as
  one line: `ready`, `reason`, `callback_ms`, `effective_mode`,
  `server_epoch`, and every component as `name=status/reason`.
  This is the Drive `Status()` record, so it carries the management
  gate inputs: `account`, `clock`, `reconciliation`, `calendar`,
  `baseline` (daily), `release`, `inputs` (feed), `bot_be`,
  `manual_be`, `telemetry`.
- `AZP4DiagStateLine(state)` — `controller.State()` rendered as one
  line: journal sequence, `strategy.configured`,
  `last_strategy_close`, `service_sequence`, `pending_m5` count,
  feed last close, positions (`ticket:stop/init/atr`), manual
  records (`status:target/atr`).

Local-input instrumentation (`AZControllerLocalInputCases`, real
`CAZServiceInputs`, real `CAZServiceInputs::Load` — no stub, no
mock):

- Case begin/end markers with `GetTickCount64`.
- `Configure` return + elapsed.
- For **each** of the six `Load` calls (absent, roundtrip, partial,
  checksum, wrong-binding, trailing): service.bin probe before,
  timed real `Load`, service.bin probe after, and a print with the
  call's return value and `error.code`. The absent call — the one
  behind the 299 s gap — additionally gets explicit
  `p4 localinput absent-load begin mono=...` /
  `p4 localinput absent-load end ok=... code=...` brackets, so a
  stall inside `Load` shows as `begin` with no matching `end`,
  while a log-flush delay shows as `begin`/`end` close together in
  monotonic time but far apart in journal wall timestamps.
- The assert conditions themselves are unchanged in meaning: each
  `Load` result is captured into a `bool` first and the same
  condition is asserted (e.g. absent still requires
  `!Load && error.code=="local_input_absent"`). No assert was added,
  removed, or reworded.

Management instrumentation (`AZControllerManagementFixCases`, per
`order` 0 and 1 separately — the variants must still be recorded
separately even though they share a gate set):

- Setup: if the fixture seed fails, a `p4 phase seed` line with
  `seeded` and `error.code` is printed next to the existing
  `phase seed` print. This is the setup-loop strategy `Step` error
  evidence (the last failing call's code at that point; if
  `feed.Configure` failed instead of a `Step`, the code reflects
  that call — see §7).
- `Init` return + `error.code` + elapsed + owner directory length.
  (`Init` itself does not call `ConfigureRuntime`; that runs on the
  first confirmed Drive, so the next line is the one that brackets
  it.)
- Activation-evidence install return + `error.code`.
- `Timer` return + `error.code` + `service.loads`.
- **First Drive** (the ConfigureRuntime/Restore drive): return +
  `error.code` + health line + state line + History-advance
  counter + phase sends + `service.loads`. A `ConfigureRuntime` or
  `Restore` failure poisons the controller and makes this Tick
  return false with that error code, so this line is the
  ConfigureRuntime/Restore evidence. (`Tick` never loads the
  service; `service.loads` is printed to prove that.) The
  History value on this line is always 0 by construction (see the
  History bullet below) and must not be interpreted.
- **Final Tick 1** (previously its return value was discarded by the
  fixture — capturing it changes no control flow): return +
  `error.code` (saved before Tick 2 overwrites it) + History
  advances before/after + phase sends before/after + per-ticket
  SLTP counts (`ProtectionSends("1001")`, `("3000")`, `("3002")`)
  + `service.loads` + health line + state line. The History
  before/after on this line is always 0→0 by construction (see
  the History bullet below) and must not be interpreted.
- **Final Tick 2**: the same fields, with `driven` (the original
  variable) as the return value. The original three asserts and the
  line-709 diagnostic print are untouched.

What each recorded field is, precisely:

- Per-ticket SLTP counts: `CAZControllerPhaseBroker.phase_sends`
  counts every `TRADE_ACTION_SLTP` send through the fake broker, and
  `ProtectionSends(ticket)` counts fake-broker SLTP sends keyed by
  `request.position` as a string. These are counts of attempted
  sends **inside the test harness**, recorded only. No production
  API request, no live trade, no SLTP send to a real account.
- History-advance consumption: `broker.remaining_history_advances`
  before/after each Tick — with a structural limit that governs
  every reading of these fields. The fake broker consumes one
  advance on each successful `History()` call (and one on each SLTP
  `Send` via `Advance()`), BUT only Tick 2's delta discriminates.
  The phase broker counter starts at 0
  (`ControllerCases.mqh:629`), `History()` only decrements when
  >0 (:636–640), and the only reset to 2 is before Tick 2 (:767).
  So the first-drive History value and Tick 1's before/after are
  always 0→0 by construction, regardless of whether reconciliation
  consumed History during those Ticks. Tick 1/first-drive History
  deltas are vacuous and must not be interpreted — in particular,
  Tick 1's 0→0 must never be read as "History unconsumed" evidence
  for H6. Only Tick 2's delta (2→1/0/…) shows whether
  reconciliation consumed History during that Tick.
  [F1 correction. Open option, NOT implemented here: resetting
  `remaining_history_advances` to 2 before Tick 1 as well as Tick 2
  (`ControllerCases.mqh:767` is the existing Tick 2 reset; a Tick 1
  reset would be an analogous line before :763) was considered and
  rejected as unproven on this machine. No assert in the management
  case reads the counter directly (the post-Tick 2 asserts at
  :774–779 read `phase_sends`, `ProtectionSends`, positions and
  manual records, not the counter; the only pre-Tick 2 reads are
  the first-drive print at :742 and the Tick 1 prints at :763/:766),
  but `History()` couples the counter to `Advance()` (:639), which
  increments `server_epoch`, reseals history/account, and updates
  position quote epochs — so a Tick 1 reset would enable that side
  effect on any successful Tick 1 `History()` call and could change
  state before Tick 2. That effect cannot be proven nil from code
  alone, so the fixture is left unchanged and Windows must use the
  corrected reading above.]
- Feed Poll outcome: there is no separate Poll return field, because
  `Poll` runs inside `CaptureFeed`, not at the fixture call site.
  Its observable record is the `inputs` health component
  (`status`/`reason`: `ready` vs `waiting` with the feed reason,
  e.g. stabilizing) plus feed last close and `pending_m5` count in
  the state line. That pair is what distinguishes "feed not ready"
  from "feed ready but gate still closed" — but only when the
  first drive was unpoisoned: after poisoning, a Tick 1 `inputs`
  component is stale first-drive state, not current feed state
  (see §5 H2).
- `phase_receipt` / `ReconcileOne` success: there is no public
  accessor for the internal `phase_receipt` flag, and none was
  invented. Its observable proxies are recorded instead:
  the `reconciliation` health component, the journal-sequence delta
  across the Tick (a successful reconcile commits), Tick 2 History
  consumption only (Tick 1/first-drive History fields are vacuous,
  see above), and whether the `bot_be`/`manual_be` gate opened.
  If those proxies stay ambiguous, the follow-up hook in §7 (a
  Drive/Reconcile probe, coordinator-approved) is the next step —
  not a guess.
- Strategy `Step` errors at the final Ticks: a `Step` failure on
  the drive where it occurs poisons the Drive and surfaces as that
  Tick `false` + that `error.code`, plus `pending_m5` not shrinking
  and `last_strategy_close` not advancing in the state line. After
  poisoning, later Ticks instead return generic
  `controller_storage_or_startup` with stale health (see §5 H2),
  not the original `Step` code — so a later Tick's code must not
  be read as the `Step` code. The
  setup-loop `Step` errors are covered by the seed line above.

### 2.3 Fences (unchanged, restated for the Windows lane)

- Tester-only: the harness `OnInit` already requires
  `MQL_TESTER` and the `AZ03-FIXTURE` custom symbol; the standalone
  mode rides that same gate. `EffectiveLive` additionally requires
  the Tester + `AZ03-Test/` root + verified activation; neither
  mode installs activation for Live (the phase fixture installs a
  fixture-only capability with `evidence_id="runner-fixture-only"`).
- Nonce isolation: test-only magics only (`9732` local-input,
  `9744+order` phase). The standalone run uses its own run nonce
  root, so it cannot collide with full-order artifacts even though
  the magic is the same.
- No production API requests, no guard changes: 258 bound,
  600/300/3000 limits, 2000 ms agreement, `release_producer_unavailable`,
  Tester-only EffectiveLive, 1 GiB/record/batch limits, USD1000/order,
  TP 2.25R, structural SL, liquidity BE, regional locks, daily 3%,
  floor 90000, buffer 200 — all untouched. No production file was
  modified at all (see §3).

## 3. Files changed

| File | Change |
|---|---|
| `mt5/Tests/AZ03/ControllerP4Diagnostics.mqh` | NEW. Print-only helpers (§2.2). Zero `AZAssert` calls. |
| `mt5/Tests/AZ03/ControllerCases.mqh` | Include the helper; standalone `#ifdef` branch in `AZControllerCases()`; P4 prints in `AZControllerLocalInputCases` and `AZControllerManagementFixCases` (§2.2). Assert conditions unchanged in meaning; no assert added/removed/reworded. |
| `scripts/test_az03_mql5.ps1` | NEW switch `-P4Standalone` (controller-only guard, header define, evidence flag). Suite list, timeout (600 s for `controller`), EA-compile block, and evidence retention otherwise unchanged. |
| `src/az03_native/fixtures.py` | `validate_native_evidence`: standalone mode binds the header define to the evidence flag (controller-only) and expects 14 cases instead of the registry 334. Flag absent → old behavior exactly. |
| `tests/test_az03_native_controller_p4_diag.py` | NEW. 6 Python tests (§6). |

Files explicitly **not** changed: `mt5/Include/AZ03/ServiceInputs.mqh`
(no P4 reference at all), `mt5/Include/AZ03/Controller.mqh`,
`mt5/Include/AZ03/Types.mqh`, `mt5/Tests/AZ03/suites.json`,
`mt5/Experts/AZ03Harness.mq5`, any production EA/service file, any
guard/limit constant.

## 4. Exact Windows invocation + log capture

Prerequisite (separate ROUND18 items, not this one): the whole
harness must compile first, including the Item 1 repairs
(`ClockProducerCases.mqh:586`, `ClockIntegrationCases.mqh:909`).
The common harness includes all case files for every suite, so
running the controller suite on a tree where those are unfixed
cannot produce any P4 result. Do not strip includes or loosen
compile acceptance to work around that.

Run the standalone run **first** (cleanest signal), then the
full-order run, each into its **own** `-RunRoot` (the runner writes
`latest-controller.json` per run root, so distinct roots prevent
one run's evidence from overwriting the other's):

```powershell
# Run A — standalone local-input only. Tag names are evidence tags
# in the Windows wrapper pattern (run-native.ps1 -Suite/-Tag).
& <runner> -Suite controller -P4Standalone -RunRoot .tmp\round18-p4-standalone -Tag round18-p4-standalone
# Run B — full preceding-case order (default, no switch).
& <runner> -Suite controller -RunRoot .tmp\round18-p4-fullorder -Tag round18-p4-fullorder
```

where `<runner>` is the Windows `run-native.ps1` wrapper (which
forwards `-Suite` to `scripts/test_az03_mql5.ps1`; if the wrapper
does not yet forward `-P4Standalone`, forward it there — do not
edit the fixture to work around the wrapper). Both runs keep the
guarded 600-second controller terminal timeout; do not shorten it.

Expected validator outcomes (the runner's own `verify` step):

- Run A: summary `case_count` **14** (13 local-input literals + 1
  harness assert), `failed` 0 if no stall and no assertion failure,
  summary fragment `"p4_standalone":{"local_input_only":true}`.
  Any other count is a closure/registry mismatch to report, not to
  "fix" by editing counts.
- Run B: summary `case_count` **334** (registry, unchanged),
  fragment `startup_schedule` etc. as before. The six phase asserts
  and the local-input asserts are the old ones; their pass/fail on
  this closure is the new evidence, whatever it is.

Log lines to capture, from the retained Tester journal
(`native-journal.log` in each run root) **and** the agent/terminal
log around the same wall-clock window:

1. Every line starting `p4 ` (grep `p4 ` — note the trailing
   space, to avoid unrelated matches). In Run A this is the whole
   diagnostic; in Run B, the `p4 localinput` lines and the
   `p4 phase tick` lines for `order=0` and `order=1` separately.
2. Every `AZ03 ASSERT PASSED/FAILED` line (to anchor the P4 lines
   between the same two asserts as the original report).
3. `AZ03 NATIVE COMPLETE nonce=...` (present = the run finished;
   absent in Run A with a `p4 localinput absent-load begin` and no
   matching `end` = a reproduction of the stall inside `Load`).
4. The original `phase diagnostic order=...` lines (Run B) for
   cross-check against the new `p4 phase tick` lines.
5. `native_summary.json` from each run root, plus the journal's
   wall-clock timestamps bracketing the `p4 localinput absent-load
   begin` line (stall-vs-flush discrimination, §5 row H5).

Do **not** publish or paste: absolute paths, account numbers, the
private demo binding, journal/ledger content, or any binary. The
P4 lines themselves contain none of these (see §8); the retained
run roots stay local, as with all prior rounds.

## 5. Hypothesis-discrimination table

Read Run A (standalone) against Run B (full order) row by row.
"Rules in" means the field pattern is consistent with that
hypothesis; it is never, by itself, proof of a root cause.

| # | Hypothesis | Discriminating fields | Pattern that rules it in | Pattern that rules it out |
|---|---|---|---|---|
| H1 | Feed-stabilizing gate (first final Tick) | Tick 1 `inputs` component + feed last close + `pending_m5`; Tick 2 same fields | Tick 1 `inputs=waiting` (stabilizing reason), Tick 2 `inputs=ready`, feed last close advances to `close` — valid only if the first drive was unpoisoned; if the first drive poisoned, Tick 1 `inputs` is stale first-drive state, not current feed state, and must not be read as Tick 1 feed state | Tick 1 already `inputs=ready` (gate was open at Tick 1) or Tick 2 still `waiting` (feed never stabilizes — a different feed problem) |
| H2 | ConfigureRuntime/Restore bounds at first Drive | First-drive tick `ok`/`code` + health `reason` + `strategy_configured` + `last_strategy_close` | First-drive `ok=false` with its original code, `strategy_configured` false/stale, `last_strategy_close` not advancing. [F2 correction: the first-drive line's original code alone is the H2 evidence. Once poisoned, `Drive` returns generic `controller_storage_or_startup` (`Controller.mqh:351`) with stale health — later Ticks do NOT repeat the original code, and their health lines must not be used to confirm or refute H2.] | First-drive `ok=true`, `strategy_configured=true`, `last_strategy_close` set, and final Ticks still fail (bounds at first Drive are not the blocker) |
| H3 | Direct `Load` behavior (incl. environment inside the call) | Standalone absent-load `mono_ms` + begin/end + service.bin before/after | Standalone absent-load `mono_ms` large (order ~299 s, or any value dwarfing the other five Loads) with service.bin absent before and after, begin present, end late/absent | Standalone absent-load `mono_ms` small (milliseconds) with all six Loads fast |
| H4 | Preceding-case state (lifetime/memory interaction) | Standalone absent-load `mono_ms` vs full-order absent-load `mono_ms`, same call, same fixture | Standalone fast, full-order slow at the identical absent `Load`, with service.bin absent in both | Both fast (no latency to explain on this closure) or both slow (H3, not preceding state) |
| H5 | Process stall vs delayed log flushing | `p4 elapsed mono_start/mono_end` vs journal wall timestamps around the begin line | Begin/end monotonic gap large = time really spent inside `Load`; begin/end monotonic gap small but journal timestamps far apart = log-flush delay, not a `Load` stall | N/A (this row classifies the observation; it does not pick a code cause) |
| H6 | Receipt/Reconcile path (`phase_receipt`, `ReconcileOne`) | Tick 2 `reconciliation` component + journal-seq delta + History before/after + `bot_be`/`manual_be` components | Tick 2 `ok=true` but `manual_be=waiting` with a reconciliation reason, journal sequence unchanged, History unconsumed | Tick 2 `reconciliation=ready`, journal sequence advanced, History consumed, and both `bot_be`/`manual_be` reached (receipt path delivered) |
| H7 | Strategy `Step` error at final Ticks (or setup `Step`) | Tick `ok`/`code` + `pending_m5` shrink + `last_strategy_close` advance; setup `p4 phase seed` line | Tick `false` with a strategy code on the Tick where the `Step` failed, `pending_m5` not shrinking, `last_strategy_close` stuck; or seed line shows `seeded=false` with a `Step` code. Same F2 correction as H2: if the `Step` failure occurred at the first drive, later Ticks show generic `controller_storage_or_startup` with stale health, not the strategy code, and must not be used to confirm or refute H7. | Ticks `true`, `pending_m5` drains, `last_strategy_close` reaches `close`, seed `seeded=true` (Steps ran) |
| H8 | Amend/Submit path (SLTP sends) | Phase sends + per-ticket sends before/after each Tick + state stops after Tick 2 | Gate components ready (`bot_be`/`manual_be` ready) but sends < 2, or sends == 2 with stops unchanged in the state line (send recorded, state not persisted) | Sends == 2 (`1001` 1, `3000` 1) and state line shows stop 1010 / `be_set` / `released` as asserted (management path delivered) |
| H9 | Unexpectedly present `service.bin` (fixture expectation violated) | service.bin probe before the absent `Load` in each run | `exists=true` before the absent `Load` (the bounded payload path was taken, not the absent path) — then the size + which later Load behaves differently localizes it | `exists=false` before the absent `Load` in both runs (the absent path was taken as designed) |

Comparison rules:

- Compare **per variant**: `order=0` and `order=1` lines are
  separate evidence. A cause must explain both variants' identical
  three-assert failure pattern, or explain why it differs.
- Compare **per Tick**: Tick 1 vs Tick 2 vs first-drive lines are
  different gates. Do not average them and do not report only the
  last line.
- **How to interpret a failed Tick's fields after poisoning
  (F2):** the first-drive line's original code is the evidence
  for H2/H7. A failed Tick after poisoning will show
  `controller_storage_or_startup` with stale health; its
  `inputs`/`bot_be`/`manual_be` components and its History fields
  must not be read as current feed/gate state for that Tick. In
  particular, post-poisoning Tick 1 inputs must not be read as
  current feed state.
- The aggregate `phase diagnostic` line alone is **not** an
  acceptable report for this item anymore: a Windows report that
  omits the `p4 phase tick` lines (both Ticks, both orders) or the
  `p4 localinput` begin/end lines has not run the fixture.
- If Run A reproduces a large absent-load gap, stop there and
  report it with the H3/H5 fields before attempting any repair:
  the next step is the inner-`Load` probe spec in §7, not a `Load`
  rewrite.

## 6. Test evidence (this machine)

Native: **NOT RUN**. No MT5/MetaEditor/PowerShell on this Linux
machine; compilation is unproven here. Python tests below are
Linux-runnable checks of the fixture contract and the validator
wiring — they are not native execution evidence.

New tests, `tests/test_az03_native_controller_p4_diag.py` (6 tests):

- LocalInput literal count is 13; helper has 0 `AZAssert` calls.
- Real entry points are referenced (`service.Configure/Load`,
  `controller.Init/Timer/Tick/Health/State`), the local-input
  service is the real `CAZServiceInputs`, timing comes from
  `GetTickCount64` at the call sites, no `Sleep`, no `OrderSend`,
  no `FileWrite` in the helper.
- Production `ServiceInputs.mqh` contains no P4 reference.
- Runner + validator wiring (switch, guard, define, evidence flag,
  expected 14) and the `#ifdef` in `ControllerCases.mqh`.
- `suites.json` unchanged (controller 334, no P4 suite, total 3677).
- Printed-field secret scan (§8).

Run:

```text
python3 -m pytest tests/test_az03_native_controller_p4_diag.py -q
→ 6 passed, 0 failed
python3 -m pytest tests/test_az03_native_runner.py::test_clock_evidence_requires_its_exact_compile_selector \
    tests/test_az03_native_runner.py::test_clock_registry_includes_common_runtime_assertion \
    tests/test_az03_native_runner.py::test_evidence_rejects_self_consistent_stale_and_changed_source -q
→ 11 passed, 0 failed
python3 -m ruff check tests/test_az03_native_controller_p4_diag.py src/az03_native/fixtures.py
→ all checks passed
```

Total touched-Python evidence: **17 passed, 0 failed**. No other
Python file was touched, so no wider pytest run is claimed here;
the coordinator's full-Python gate (Task D style) remains the
coordinator's, not this item's. Two initial test failures during
development were test bugs, not fixture bugs (the helper receives
monotonic values as parameters rather than calling
`GetTickCount64` itself, and its header comment mentions the
hygiene words that the secret scan must therefore check on printed
lines only); both were fixed in the test, and the fixture is
unchanged by those fixes.

PowerShell-dependent runner tests were **not** run here:
`powershell` does not exist on this Linux machine. That is
environmental, not a pass and not a failure. The Windows lane must
run the guarded runner itself (see §4); its `verify` step is the
only execution of the validator change.

Grep evidence (this tree, after the edits):

```text
LocalInput AZAssert literals: 13 (slice LocalInputCases → ClockProof)
Helper AZAssert calls: 0
ServiceInputs.mqh P4 references: 0
suites.json total: 3677 (before and after); controller: 334
p4 Print lines in ControllerCases.mqh: 16
No Sleep in P4 instrumentation
```

## 7. Suites before/after

Diagnostic-only (prints, no asserts) — `suites.json` is unchanged,
as the task's diagnostic-only branch requires:

| Suite | Before | After |
|---|---|---|
| `controller` | 334 | 334 |
| all other suites | unchanged | unchanged |
| **Total** | **3677** | **3677** |

The standalone run's expected summary count (14) is **not** a
registry entry: it is 13 local-input literals + 1 harness assert
(`actual_native_version`, asserted once by `OnInit` in every run),
and it is enforced only when the runner evidence carries
`p4_standalone=true` (validator change, §3). Do not add a
`controller_p4` suite to the registry: that would double-count
asserts already counted under `controller`.

## 8. Secret scan of the fixture output format

Every field any `p4 ` line can print, and why none of them can
carry a secret:

| Printed field | Example shape | Secret risk |
|---|---|---|
| `tag` literals | `localinput-absent-before`, `phase tick` | Fixed strings only. |
| `exists` (bool), `size` (long, -1 if absent) | `exists=true size=1234` | Presence/size only; payload never read, never logged. |
| `dir_len` (int) | `dir_len=105` | Length of the relative owner directory; the directory string itself (nonce, binding hash) is never printed. |
| `mono_start/mono_end/mono_ms`, `micro_ms` | Monotonic counters | Machine uptime counters, not identities. |
| `ok` (bool), `code` (string) | `local_input_absent`, `controller_busy` | Error-code vocabulary only; `error.message` is never printed by a `p4` line (the pre-existing `phase seed` print keeps its own message; the adjacent `p4 phase seed` line prints the code only). |
| `file` (bool), `id` | `local-given` | Fixture literal from the case itself. |
| `order` (int), `tick` labels | `order=0 tick=2` | Fixture variant/tick indices. |
| `hist_before/hist_after`, `phase_sends_*`, `sends1001/sends3000/sends3002`, `service_loads` | Small ints | Fake-broker counters. |
| Health line | `ready=... reason=... callback_ms=... mode=Observe server_epoch=<fixture epoch> components=[name=status/reason;...]` | Component reasons are gate codes or fixture identifiers (e.g. fixture clock/proof ids). No account, server, login, path, nonce, binding value, or credential appears: the controller's `Status()` reasons never contain those, and the fixture's bindings are synthetic (`AZRiskBinding` + test magic). |
| State line | `journal_seq=... strategy_configured=... last_strategy_close=<fixture epoch> service_seq=... pending_m5=... feed_last_close=<fixture epoch> positions=[3000:stop=...] manual=[be_set:target=...]` | Fixture tickets (3000/3002), fixture economics, fixture epochs. No real position, account, or order identifiers exist in this harness. |

Scan method: grep over all `Print("p4 ` lines in
`ControllerCases.mqh` and all `Print(` lines in
`ControllerP4Diagnostics.mqh` for `accountinfo`, `password`,
`secret`, `credential`, `terminal_data_path` (and, for the helper,
`token`, `login`) — clean. The helper's header comment describes
the hygiene rule in words; comments are not printed fields.
Absolute paths are never constructed for printing: the only path
built is `dir+"service.bin"` for the `FileIsExist`/`FileSize`
probe itself, and only its existence/size/length are logged.

## 9. Limitations, with owners

1. **Native NOT RUN; compilation unproven here.** The fixture
   compiles only as part of the whole harness (all case files are
   included for every suite). Owner: Windows lane (§4). If the
   harness fails to compile, the P4 result is "no result", not a
   diagnosis — report the compile log, do not work around it.
2. **Inner-`Load` probes are not implemented.** The call-site
   bracket (begin/end + service.bin before/after + elapsed) is
   sufficient to discriminate direct-`Load` vs preceding-state vs
   log-flush (§5), but if Run A reproduces the stall it cannot say
   *where inside* `Load` time goes (empty-snapshot construction,
   assignment, `FileOpen`, `AZReadCommittedBinary`). The owed
   follow-up, only if Run A reproduces, is a test-gated probe
   inside `CAZServiceInputs::Load` (e.g. `#ifdef
   AZ03_P4_DIAG_LOAD_PROBES` prints after empty construction, after
   assignment, and before/after the committed-binary read) that
   must be proven to leave the production EA compile byte-identical
   without the define. Owner: coordinator approval, then a future
   implementer; this item deliberately did not touch
   `ServiceInputs.mqh` to avoid paying that proof cost before the
   reproduction question is answered.
3. **`phase_receipt` has no direct print.** Only its observable
   proxies (§2.2) are recorded. If they stay ambiguous after both
   runs, the follow-up is a coordinator-approved Drive/Reconcile
   probe, not an inferred flag value. Owner: coordinator.
4. **Feed Poll Wait reason has no separate field.** It is captured
   as the `inputs` health component reason plus feed last close
   and `pending_m5` (§2.2). If Windows needs the raw Poll return
   separately, that is a `CaptureFeed` probe, coordinator-approved.
   Owner: coordinator.
5. **Setup-loop `Step` attribution is last-call only.** The
   `p4 phase seed` code is the last failing call's code at seed
   failure (a `Step` in the normal path, `feed.Configure` if that
   failed first). It does not identify which of the 200+ setup
   Steps failed. Owner: future implementer, only if seed fails.
6. **Validator positive test for standalone mode is not runnable
   on Linux.** A full `validate_native_evidence` pass for the
   `controller` suite requires the frozen reference manifest
   (`.tmp/az03-native-reference-final/manifest.json`, hash
   `84796537...`), which is Windows-local and absent from this
   tree; its content cannot be synthesized to a given SHA-256.
   The Linux tests therefore cover the count and the wiring
   statically (§6). The Windows runner's own `verify` step on Run
   A is the positive test. Owner: Windows lane — report its
   ACCEPTED/REJECTED outcome explicitly; a REJECTED standalone run
   is a wiring defect in this item, not a diagnostic result.
7. **Standalone summary fragment differs from full-order.**
   Windows must not diff Run A's `cases` object against Run B's
   (`p4_standalone` vs `startup_schedule` etc.); compare counts,
   `failed`, and the `p4 ` journal lines, not the fragment keys.
   Owner: Windows lane.
8. **Prior reports preserved.** This item does not supersede the
   ROUND15 latency review or the ROUND16 P2/P4 report; it
   implements the diagnostics those reports specified as owed.
   The six phase failures and the 299 s delay stay OPEN until
   §4's runs produce the §5 fields. Any diagnosis-driven repair
   is later work, not this item.

## 10. Handoff checklist for the coordinator

- [ ] Independent review of this item (fixture + runner + validator
  changes, all Print-only except the selector/validator wiring).
- [ ] Windows: Run A then Run B per §4, on a tree where the Item 1
  compile repairs are in.
- [ ] Windows: return the `p4 ` lines (both runs, both orders, both
  final Ticks), the absent-load begin/end lines, both
  `native_summary.json` files, the validator ACCEPTED/REJECTED
  outcome for Run A, and the journal wall timestamps around any
  gap — or an explicit "no gap on this closure" with the
  absent-load `mono_ms` values from both runs.
- [ ] Coordinator: apply §5 to the returned fields; do not authorize
  a `Load` rewrite, a bound loosening, or a phase-gate change on
  the basis of this fixture alone.
