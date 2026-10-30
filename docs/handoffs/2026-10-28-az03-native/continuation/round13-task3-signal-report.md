# AZ03 Task 3 — Signal/BE/session follow-ups — IMPLEMENTER REPORT

- Repo: `nad1011/indicators`, branch `feature/az03-native-mql5`, base
  `eac8318d39cae8e48db615b713a469f94d6caa31`, local tree
  `~/workspace/az03/eac8318/` (no `.git` metadata).
- Plan: `docs/superpowers/plans/2026-10-30-az03-cross-device-completion.md`
  Task 3; original rollout Task 5
  (`docs/superpowers/plans/2026-10-30-az03-observe-to-live-rollout.md`);
  Task 2 re-review
  (`continuation/round13-task2-clock-rereview.md`); ROUND12 handoff
  (`CONTINUE-HERE-ROUND12.md`); `scripts/compare_az03_native.py` (read
  before planning the differential step — see §Observe-window plan).
- This implementer wrote no other agent's files, pushed nothing, used no
  `gpt-6-astra` model, and touched no Task 1 / Task 2 report or review.
- Status, stated plainly: **native Windows evidence is still pending;
  production stays in Observe; Live disabled; migration Observe-only.**

## 1. O1 direct manager assertion (Stage 4 P2 carried from ROUND8) — DONE in code, UNCOMPILED on Linux

New function `AZExecutionO1ManagerGuardCases()` in
`mt5/Tests/AZ03/ExecutionCases.mqh` (14 straight-line asserts, all
names `o1_manager_guard_*`, unique across the tree), called from
`AZExecutionCases()` after `AZExecutionTPCorrectionJournalFailureCases()`.
`ExecutionCases.mqh` now also `#include "Management.mqh"` (include-guard
safe: the harness includes ExecutionCases before ManagementCases, and
ManagementCases includes ManualBE/ExecutionCases).

What it does, step by step:

1. Rebuilds the ROUND6 O1 fixture exactly (magic `9701` to distinguish
   it from the `9700` TP-correction fixture): entry sends once
   (`broker.sends==1`), then `Reconcile` with `fail_write_index=4`
   fails with `journal_write`; the receipt advances exactly once and
   no correction is sent.
2. Asserts the divergence the guard must catch: durable state target
   `1112.60` vs live broker target `1112.5`, one position, one filled
   intent, journal sequence `prior+1`.
3. Refreshes the manager phase receipt **from the durable receipt
   itself** (`LastReconciled` sample, `snapshot_digest`, current
   `journal.sequence`, current `journal.owner_generation`, position
   tickets). This is deliberate: a `management_phase_unreconciled`
   error here fails the case, so the guard — not the phase check — is
   the operative refusal.
4. Calls the manager directly:
   `CAZManagement.ProcessReconciled(bars, sample, events, error)` with
   bars copied from the in-memory shared feed (so `AZBEInputsMatch`
   passes and the guard is reached; no journal commit is used for the
   bars because the journal is poisoned by design).
5. Asserts the direct refusal: `!managed`,
   `error.code=="be_position_changed"`, `broker.sends` still 1, exactly
   one event named `be_blocked_be_position_changed`, both targets
   unchanged afterwards, no duplicate intent.

Mechanism re-verified from code (not trusted from the handoff):

- Reconciliation commit at `mt5/Include/AZ03/Execution.mqh:531`, single
  increment at `:536`, after the commit and before the post-commit
  returns and the TP-correction loop. Receipt publication was NOT moved.
- The guard is `mt5/Include/AZ03/Management.mqh:168-169`
  (`live.target!=p.target` inside the exact-position check). It is NOT
  "manual_receipt is false" (that only gates the manual phase, at
  `Controller.mqh:361` in the current tree) and NOT the bot gate alone
  (bot gate at `Controller.mqh:351-352`, gated on `phase_receipt`).
  Note: the Task 3 brief's `Controller.mqh:330-334` reference for the
  manual phase does not match the current tree (Task 2 shifts moved
  those lines to Drive/bootstrap code); the verified current-tree
  lines above are what the pins assert.

### Refused-write vs torn-write disposition — exact

This case proves **refused-write handling only**: reconciliation commit
Writes 1–3 durable, correction header Write 4 refused
(`journal_write`), journal poisoned, retry refused
(`journal_unavailable`), recovery only via a fresh Load session. It is
**NOT torn-write recovery evidence**: no torn record is constructed
here, and torn records are Load-rejected separately. The O1 case must
never be cited as torn-write recovery evidence.

### RED → GREEN evidence (mutation, scratch copy only)

Native cannot compile or run on this Linux machine, so RED is
demonstrated by mutation analysis, not by a native run — stated
honestly, not over-claimed:

- Sole-producer proof: `grep -rn "be_position_changed" mt5/Include/
  mt5/Tests/` returns exactly one production producer,
  `Management.mqh:169`. (The only other mentions are this case's own
  comment and assert string, which produce nothing.)
- Scratch-copy mutation (in `/tmp/az03-task3-mutation`, deleted
  afterwards; the real tree was never mutated): removing exactly the
  term `live.target!=p.target` from the line-168 condition leaves every
  other check passing for the O1 state (magic, entry, stop, lots all
  match — they were reconciled from the same fill), so `ProcessOne`
  proceeds past the guard. Whatever happens downstream — a BE-walk
  pass or a different error code — `managed_error.code` cannot be
  `be_position_changed`, so `o1_manager_guard_direct_refusal` FAILS.
  That is the RED.
- GREEN is therefore the designed outcome with the guard present, and
  it is **pending the Windows native run** (§Windows-pending list). No
  native PASS is claimed from this analysis.

## 2. G3 native boundaries — DONE in code, UNCOMPILED on Linux

Two new fixtures in `mt5/Tests/AZ03/BrokerSessionsDriverCases.mqh`,
before the suite's return line. All asserts straight-line; all names
`g3_*`, unique across the tree. No production code changed, so the
ROUND6 Timer-counting fix is untouched: the driver still counts only
real quotes (quote_ready, exact binding, `AZQuoteValid`, fresh at most
15 s, not future, active-day membership, ID different from last counted
ID, quote time recorded — `BrokerSessionsDriver.mqh` `SampleQuote`,
`Broker.mqh` `AZQuoteValid`).

### Fixture H — exact boundaries (12 asserts, magic `9787`)

- Pre-day fresh quote: server Tuesday+5, quote Monday+86399 (6 s old,
  `AZQuoteValid`-passing) lies before the active day → Tuesday begins
  with zero ticks (`g3_pre_day_fresh_quote_uncounted`). This isolates
  the day-membership check from the freshness check, which a merely
  stale pre-day quote could not do.
- Exact active-day start: server Tuesday+10, quote exactly Tuesday →
  counted (`g3_exact_day_start_quote_counted`).
- Exact 15 s: server Tuesday+3615, quote Tuesday+3600 (age exactly 15)
  → counted (`g3_exact_fifteen_second_quote_counted`).
- 16 s: server Tuesday+3631, quote Tuesday+3615 (age 16) → ignored
  (`g3_sixteen_second_quote_ignored`).
- Next-day quote at rollover: server Wednesday+5, quote exactly
  Wednesday (5 s old) finalizes Tuesday WITHOUT it and counts it for
  Wednesday instead (`g3_rollover_excludes_next_day_quote_from_prior_day`).
- Final records assertions: Tuesday `tick_count==2`,
  `tick_first==Tuesday`, `tick_last==Tuesday+3600` (the day-start and
  15 s quotes only — the pre-day, 16 s, and Wednesday quotes are all
  absent); Wednesday `tick_count==1`, `tick_first==Wednesday`
  (`g3_tuesday_ticks_exact_boundaries_only`,
  `g3_wednesday_quote_counted_for_wednesday_only`).

### Fixture I — rollover with `quote_ready=false` (9 asserts, magic `9788`)

Monday begins with one counted quote; a Tuesday Pump with
`quote_ready=false` finalizes Monday (`tick_count==1` preserved); a
Wednesday Pump with `quote_ready=false` finalizes Tuesday with
`tick_count==0`, `tick_first_server==null`,
`tick_last_server==null`, read from the Tuesday record's own substring
so Monday's tick cannot be mistaken for Tuesday's
(`g3_unready_day_zero_ticks_no_carryover`). This proves the no-carry-over
direction that Fixture G (zero-tick rollover from an unquoted begin)
does not: a day that DID count a tick does not leak it into the next
unquoted day.

### Count reconciliation (derived, not assumed)

- Execution baseline in `suites.json` before this round: **220** =
  197 original + 17 O1 + 6 fixed-capital sell-reconciliation (matches
  the Python count test). Plus 14 new O1-manager asserts = **234**.
- Broker_sessions baseline before this round: **112** = 34 writer cases
  + 77 driver cases + 1 harness `actual_native_version` assert (the
  harness assert is what makes static grep total 111 while the registry
  says 112 — derived here by counting the harness, not by adjusting
  the registry to fit). Plus 21 new G3 asserts (12 + 9) = **133**.
- New totals are written in `suites.json` and pinned by Python tests
  (§Python pins). If the broker_sessions total moves again, the Windows
  lane must recount it — it does move here, so a fresh Windows recount
  is owed, not borrowed.

## 3. Python pins — DONE and passing

In `tests/test_az03_native_execution.py`:

- New `test_o1_round6_misstatement_pins` (source-slice asserts, single
  line substrings so CRLF in `Controller.mqh` cannot break them):
  - (1) Settled absent from the bot gate: the gate condition slice
    from `if(phase_receipt && ready && EffectiveLive()` through
    `startup_server)` contains `phase_receipt` and no `settled`,
    while `settled` does appear on the Status line above it
    (`Status("reconciliation","entry_and_management",settled …`) —
    proving the slice is correctly bounded and `settled` exists nearby
    but is not a gate input.
  - (2) `fresh_receipt` set-on-failure: in `Controller.Reconcile`
    (`Controller.mqh:220-234`), the assignment is guarded only by
    `ReconciliationSequence()>prior && LastReconciled(...)`, never by
    `ok`; `fresh_receipt=true` precedes `return ok;`. It means
    "sample receipted", not "reconciliation succeeded".
  - (3) `RefreshReadiness` has no poison check: the function-body
    slice (anchored on a real body line,
    `r.reconciliation.snapshot_digest`) contains no `poison`, no
    `m_poisoned`, and no `settled`. The poison lives in the
    executor/journal, not in readiness.
- `test_o1_native_case_count_matches_suites_json` updated: the TP
  slice now ends at the new function (its old end anchor,
  `string AZExecutionCases()`, would have swallowed both functions and
  counted 31, not 17 — caught by the test run, fixed by re-anchoring),
  the new function counts 14, and the suite total is asserted as
  197 + 17 + 6 + 14 = 234.
- New `test_g3_native_case_count_matches_suites_json` in
  `tests/test_az03_native_broker_driver.py`: writer 34 + driver 98
  (77 + 21) + 1 harness = 133, asserted against `suites.json`.

## 4. Observe-window plan — DOCUMENT ONLY, not executed

No Observe window exists yet on this machine, no window is declared
here, and no diagnosis was performed. After Task 5 provisions Observe,
the operator/coordinator run (do not run on Linux, do not synthesize):

1. Pre-declare one intact real Observe window (final build, final
   config identity). Inspect EVERY setup in that window against
   H1/sweep/protection/source/merge/SL/TP, and record the admission
   reason for every setup: Observe, clock/calendar, risk/margin,
   region lock, or startup cutoff. A missing entry needs an explanation
   from that inspection, not from a fixture.
2. If port doubt exists, run the common-input differential from
   rollout Task 5 exactly:
   `python scripts/compare_az03_native.py --pack <pack> --native <native> --report <report>`
   with hashed common-input packs and quality flags (the script's two
   paths: `replay`-parent native bundles via `bind_native` /
   `compare_bundle`, otherwise `compare_journals` over
   `reference.jsonl` + `manifest.json`). Gate: **ZERO unexplained
   discrepancy** — NOT equal TradingView entry count (feeds differ;
   equal counts prove nothing and unequal counts prove nothing by
   themselves).
3. Gaps, partial days, and missing `accepted_setup` stay pending and
   extend the window; weekend/machine-calendar days do not count and
   nothing is backfilled. Stated plainly: **real diagnosis cannot be
   replaced by fixtures and cannot be done on this Linux machine.**

## 5. Reproduced defects — NONE

While doing items 1–3, no defect in the touched code was reproduced, so
no production source file was changed and no fix is claimed. In
particular: no strategy parameter changed, no risk constant changed
(USD 100000 × 1% = USD 1000/order, fees/swap/slippage separate; TP
2.25R, structural SL, sweep/rejection BE, regional locks, multiple
positions, daily 3%, floor 90000, buffer 200, aggregate risk/margin
unchanged), and **no clock file was touched**
(`OperatingClock.mqh`, `Services/Loop.mqh` clock branches, Controller
clock branches) — so no clock change needs flagging to the coordinator.

## Evidence — Python tests actually run (Linux, 2026-10-30)

Environment: ephemeral venv `/tmp/az03venv` (pytest, ruff 0.17.3);
command per run, `/tmp/pytest-of-root` cleaned between runs:

```
PYTHONPATH=src:tests:scripts /tmp/az03venv/bin/python -m pytest <files> -q -p no:cacheprovider
```

- Baseline (before edits, execution file only): 9 passed, 1 skipped,
  1 failed — the failure is the pre-existing environmental
  `FileNotFoundError: 'powershell'` (test expects PowerShell to exist;
  on Linux it does not).
- Touched files after edits
  (`test_az03_native_execution.py`,
  `test_az03_native_broker_driver.py`): **71 passed, 1 skipped,
  1 failed** — the single failure is the same pre-existing
  powershell-environmental one, unchanged from baseline.
- New tests alone: `-k "o1 or misstatement"` → 4 passed;
  `-k "g3"` in the broker_driver file → 1 passed.
- Six-file Task 2 set (observe, broker_sessions, broker_driver,
  service_contracts, state, control_pack): **206 passed, 1 skipped,
  21 failed**. Baseline at Task 2 re-review was 205 / 1 / 21; the +1
  pass is exactly the new G3 count test. All 21 failures classified
  environmental, none naming a Task 3 line: 18 manifest-rooted (17
  `FileNotFoundError:
  .tmp/az03-native-reference-final/manifest.json` + 1 broker_sessions
  assertion naming the same missing manifest) + 3 missing `powershell`
  (Windows-only provisioner tests). Deliberately not regenerating the
  manifest on the changed closure.
- Scoped Ruff (ruff 0.17.3) on the two changed Python files:
  **`All checks passed!`** (exit 0).

## Native status — honestly labelled

- New native cases are written, brace/paren-balanced across both
  changed `.mqh` files, helper names unique, all new asserts
  straight-line (no assert inside a loop, so static count equals
  runtime count for the additions), and helpers called by the new
  fixtures assert-free (`AZRiskFixture`, `AZControllerOpen`,
  `AZWriteMigrationReceipt`, `AZBrokerDriverFixture`,
  `AZBrokerDriverService/At`, Observe/driver `Pump` — production code
  carries no `AZAssert`).
- They are **UNCOMPILED on Linux** — never claimed as native PASS.
  Native approval is never inferred from Python/static tests.

## Files changed (5; no Task 1 / Task 2 report or review touched)

- `mt5/Tests/AZ03/ExecutionCases.mqh` — `#include "Management.mqh"`,
  new `AZExecutionO1ManagerGuardCases()` (14 asserts), call from
  `AZExecutionCases()`.
- `mt5/Tests/AZ03/BrokerSessionsDriverCases.mqh` — Fixture H (12
  asserts) + Fixture I (9 asserts).
- `mt5/Tests/AZ03/suites.json` — execution 220 → **234**,
  broker_sessions 112 → **133**; all other suites unchanged.
- `tests/test_az03_native_execution.py` — new misstatement pins,
  updated O1 count test (197 + 17 + 6 + 14).
- `tests/test_az03_native_broker_driver.py` — new G3 count test
  (34 + 98 + 1 = 133).
- Hygiene note for the pusher (not a source change): `__pycache__`
  dirs under `src/` and `tests/` are regenerated by test runs;
  `.gitignore` covers them, but the pusher must still run its own
  `git diff` against `eac8318` before any push (this tree has no
  `.git` metadata, so exclusion could not be verified here). No
  `.tmp/` directory was created in the tree.

## Task 2 evidence re-opened by this round's shared-file changes

Task 2's clock code is NOT re-opened: no clock file, Controller clock
branch, or Task 2 source file was modified, so Task 2's
controller/state/services counts (289 / 86 / 348) stand as code counts
— they remain Windows-pending, as the re-review already recorded, but
nothing here invalidates their code content. What IS re-opened, because
the files are shared:

1. `suites.json` registry: the registry itself changed, so any Windows
   run must use the new registry; prior runs citing execution 220 or
   broker_sessions 112 do not cover the new closure.
2. Execution native suite: new include graph (`Management.mqh` via
   `ExecutionCases.mqh`) + 14 new asserts → the execution suite must
   be recompiled (0 errors / 0 warnings) and recounted (234) on
   Windows. The management suite shares the header through
   ManagementCases, so it must also be recompiled fresh.
3. Broker_sessions native suite: 21 new asserts → recompile and
   recount (133) on Windows.
4. Python six-file set: the Task 2 baseline (205 / 1 / 21) is
   superseded for the two touched test files by this round's run
   (206 / 1 / 21, same 21 environmental failures); the other four
   files' results are unchanged in content.

## Windows-pending list (owed, never reported as passed)

1. Native lane on the new closure, fresh unique run roots, genuine
   0 errors / 0 warnings, exact counts: execution **234**,
   broker_sessions **133** (plus controller 289, state 86, services
   348 and all other suites unchanged), via
   `scripts/test_az03_mql5.ps1 -Suite execution` and
   `-Suite broker_sessions` (and management, which shares the new
   include graph). This is the gate for every native case in this
   round — including the O1 manager refusal (which depends on the
   reconciled-fill geometry matching on the runner) and the G3
   boundary Pumps (which depend on real `AZQuoteValid` freshness and
   writer tick validation).
2. O1 GREEN confirmation on the runner: `o1_manager_guard_direct_refusal`
   passing with the guard present (RED was demonstrated by mutation
   analysis only, §1).
3. Full Windows lane on the new Python closure: full pytest on the
   frozen source (the 21 environmental failures above must resolve on
   Windows — reference manifest present, PowerShell present — or be
   explicitly dispositioned); Windows fence demo; real Observe-first
   driver run; trust ceremony + activation reader; user MT5
   `committed_native`.
4. Real Observe ≥ 2 full server trading days + 1 rollover + 1 accepted
   setup on the FINAL build, a real monitor run, a real PowerShell
   installer run, and a real Telegram send only with separate
   permission — otherwise Telegram stays disabled with an explicit
   disabled/not-tested disposition — followed by the §4 Observe-window
   diagnosis (zero unexplained discrepancy on the differential, if run).
5. Release certification still pending; Task 15 still NOT complete in
   full; production stays in Observe. No push is authorised by this
   report.

## Hard-prohibition compliance

No Live, no AlgoTrading, no production EA install/attach, no MT5
migration commit, no cutover, no real Telegram send, no evaluation
test trades, no demo/evaluation ownership mixing, no halt/ledger
deletion, no history/halt/lock reset, no guard weakened, no
fake/synthetic Observe evidence, no fabricated receipt/key/reviewer
identity, no self-approved trust, no proof/hash/nonce change, no
native approval inferred from Python/static tests, no optimisation, no
financial rerun, no Pine/frozen-data edit, no private
binding/credential/ledger/binary in Git or in this report.
