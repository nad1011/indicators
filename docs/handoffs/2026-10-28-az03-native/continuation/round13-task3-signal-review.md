# AZ03 Task 3 — Signal/BE/session follow-ups — INDEPENDENT REVIEW

- Repo: `nad1011/indicators`, branch `feature/az03-native-mql5`, base
  `eac8318d39cae8e48db615b713a469f94d6caa31`, local tree
  `~/workspace/az03/eac8318/` (no `.git` metadata).
- Report reviewed: `continuation/round13-task3-signal-report.md`
  (implementer — its claims are what this review verifies from code,
  not what it trusts). Also read: cross-device plan Task 3, rollout
  Task 5, `CONTINUE-HERE-ROUND12.md`, and
  `round13-task2-clock-rereview.md` (Task 2 registry counts and the
  shared-file re-open warning).
- This reviewer made **no** source, test, or suite edit, spawned no
  agent, pushed nothing, used no `gpt-6-astra` model, and touched no
  Task 1 / Task 2 report or review. The only file written is this
  review.
- Status, stated plainly: **native Windows evidence is still pending;
  production stays in Observe; Live disabled; migration Observe-only.
  Task 3 code work passes this review with limitations, but Task 3 is
  NOT DONE in plan terms** — the plan Done criterion requires real
  missed-entry diagnosis on a real Observe window, and that part is
  document-only (§4 of the implementer report), pending Task 5
  Observe provisioning. Nothing here is release certification.

## Verdicts

| Item | Verdict | One-line basis |
|---|---|---|
| 1. O1 direct manager assertion | **PASS WITH LIMITATIONS** | Function exists, is called, 14 straight-line asserts, guard is the operative refusal; but the would-send counterfactual is not established (see L1) and runner geometry is unproven. |
| 2. O1 RED demonstration | **PASS WITH LIMITATIONS** | Sole-producer claim verified repo-wide; removal of the target term must fail the exact-code assert. RED is logical/mutation analysis, not an executed native run. |
| 3. Refused- vs torn-write disposition | **PASS** | Exact disposition wording in report and test comment; no torn-write claim anywhere in new tests/report. |
| 4. G3 native boundaries | **PASS WITH LIMITATIONS** | H 12 + I 9 asserts verified, exact 15 s vs 16 s, exact day start, pre-day exclusion, `quote_ready=false` zero-tick rollover; no production code changed. Individual Pump asserts do not isolate counting (see L2). |
| 5. Python pins | **PASS** | All three misstatement pins re-derived from source slices; count tests pin the new totals; all pass in this reviewer's runs. |
| 6. Counts + baseline reconciliation | **PASS** | Fully reconciled, including the 214→220 and 110→112 baselines, proven against ROUND7 files fetched via GitHub MCP and the ROUND11 record (see §Counts). |
| 7. No scope creep | **PASS** | Task 3 markers only in the 5 claimed files (+ reports); no production, clock, parameter, or risk change; Task 1/Task 2 reports marker-free. |
| 8. Tests re-run | **PASS** | This reviewer's runs reproduce every claimed figure exactly; all 21 six-file failures classified environmental, none naming a Task 3 line. |
| 9. Task 2 evidence re-opened | **PASS** | Each implementer statement verified; the re-opened set is exactly registry + execution/management recompile + broker recount + touched-file Python baseline. |
| 10. Guards and prohibitions | **PASS** | EffectiveLive Tester-only, `release_producer_unavailable` intact, no guard weakened, no Live/Telegram/commit/cutover/private data, no native PASS claimed. |
| **Overall (code review scope)** | **PASS WITH LIMITATIONS** | No blocker found. Code/test preparation is accepted; Windows native run and real Observe diagnosis remain owed before Task 3 can be called done. |

No FAIL blocker was found: no guard weakened, no assert that cannot
fail, no count that does not reconcile, no RED argument that does not
hold, no scope creep into clock files. The limitations below are
precision limits on what the evidence shows, not hidden failures.

## 1. O1 direct manager assertion — PASS WITH LIMITATIONS

- Function `AZExecutionO1ManagerGuardCases()` exists at
  `mt5/Tests/AZ03/ExecutionCases.mqh:396`, is called from
  `AZExecutionCases()` at `:499` immediately after
  `AZExecutionTPCorrectionJournalFailureCases()`, and contains
  exactly 14 `AZAssert(` calls (recounted by function slice), all
  named `o1_manager_guard_*`: owner, journal, entry,
  entry_send_only, correction_refused, receipt_advanced_once,
  no_correction_send, state_ahead_of_live, receipt_identifies_sample,
  direct_refusal, refusal_sends_nothing, blocked_event_recorded,
  targets_unchanged_after_refusal, no_duplicate_intent.
- Straight-line: the only loops in the function copy
  `position_tickets` and `bars`; neither loop body contains an
  `AZAssert`, so static count equals runtime count for this function.
- Fixture: rebuilds the ROUND6 O1 geometry with magic `9701`
  (distinct from the `9700` TP-correction fixture), entry sends once,
  `Reconcile` with `fail_write_index=4` fails `journal_write`, the
  receipt advances exactly once, no correction is sent — identical
  setup to the TP-correction fixture it follows.
- Operative-refusal path, re-derived from production code, in order:
  (a) phase check `AZManagementPhaseSnapshot`
  (`Management.mqh:105-113`) requires binding, non-empty id,
  matching digest, `state_sequence == journal.sequence`, and
  `owner_generation` — the test refreshes the phase receipt from the
  durable receipt itself (`LastReconciled` sample, `snapshot_digest`,
  current `journal.sequence`, current `journal.owner_generation`,
  position tickets), so the phase check is satisfied by construction
  and a `management_phase_unreconciled` outcome would fail the case
  rather than mask it; (b) `AZBEInputsMatch` (`:86-99`) passes because
  `bars` is an exact copy of the full shared `feed.m5`;
  (c) `AZManagementExecutionResolved` (`:64-75`) passes because the
  single intent is `filled` and there are no unknown manual records;
  (d) the guard at `:168-169` (`live.target!=p.target` inside the
  exact-position check) is therefore the first failing check, with
  magic/entry/stop/lots/ticket/identifier all reconciled from the
  same fill. The asserted event name is exactly what production
  emits on this path: `ProcessSample` (`:151-155`) records
  `"be_blocked_"+target_error.code`, i.e.
  `be_blocked_be_position_changed`, exactly one event for one
  position. Targets-unchanged follows because the guard returns
  before `AZBEWalk`, `AZManagementCommit`, and `Amend`.
- Mechanism re-verified: reconciliation commit at
  `Execution.mqh:531`, single increment at `:536`, before the
  post-commit returns and the TP-correction loop (`:542`
  `SubmitAmend`); publication was NOT moved. Protection is
  commit-before-amend + journal poison + exact-target guard, NOT
  "manual_receipt is false".
- Line correction verified: the manual gate is at
  `Controller.mqh:361`
  (`bool manual_ready=RefreshReadiness(fresh) && manual_receipt;`),
  and the bot gate at `:351-352`
  (`if(phase_receipt && ready && EffectiveLive() ...`). The older
  brief's `:330-334` does not match this tree (those lines are now
  Status/clock lines); the implementer's corrected lines are right.
- "Manual gate has no settled token" and "RefreshReadiness has no
  poison/settled check" both still hold: the full `RefreshReadiness`
  body (`Controller.mqh:164` up to `Reconcile`) contains no
  `poison`, no `m_poisoned`, and no `settled`, and does contain the
  `r.reconciliation.snapshot_digest` anchor line.

### Limitation L1 — the would-send counterfactual is not established

The coordinator task asked whether `ProcessReconciled` is driven in a
way that would send if the guard were absent. Strictly, it is not:
in this fixture the journal is poisoned by design, and the TP
fixture itself proves `Amend` cannot send through poison
(`ExecutionCases.mqh` TP function: `!executor.Amend(...) &&
broker.sends==1`). If the guard were removed, the downstream outcome
is either a BE walk yielding `sl==0` (no `Amend` call, no send) or a
BE walk yielding `sl>0` followed by a poison-blocked `Amend` (no
send, a journal error instead). The implementer report does NOT
claim a would-be send — it correctly states the RED as a code
mismatch — so this is a limit on the coordinator's paraphrase, not a
misstatement in the report, and it does not weaken the RED (see §2).
What the case proves is refusal with the exact code, not a
would-be send.

### Limitation L1b — runner geometry is unproven (false-fail risk, not false-pass risk)

`AZManagementPhaseSnapshot` also requires `AZMapTime` success on the
fixture clock map, and the BE-walk outcome depends on the fixture
feed. If either differs on the Windows runner, the case fails with a
phase/clock error rather than passing spuriously — so the risk is a
false failure on the runner, not a false pass. The implementer report
already flags this ("depends on the reconciled-fill geometry matching
on the runner"). Windows confirmation is owed (§Windows-pending 2).

## 2. O1 RED demonstration — PASS WITH LIMITATIONS

- "Exactly one production producer" verified beyond the
  implementer's grep scope: repo-wide grep for `be_position_changed`
  finds exactly one production producer,
  `mt5/Include/AZ03/Management.mqh:169`
  (`return AZFail(error,"be_position_changed",...)`). The only other
  matches in `mt5/` are the new case's own comment (`:385`) and
  assert/event strings (`:434`, `:436`), which produce nothing. No
  `src/`, `scripts/`, or `tests/` producer exists (older matches in
  `docs/` are handoff prose, not code).
- The mutation argument is sound for the asserted condition: removing
  exactly the `live.target!=p.target` term leaves every other guard
  term matching for the O1 state (same fill, same magic/entry/stop/
  lots/ticket/identifier), so `ProcessOne` proceeds past the guard.
  Whatever happens downstream — BE-walk pass, or a different error
  code (e.g. a journal error from the poisoned `Amend` path) —
  `managed_error.code` cannot be `be_position_changed`, because no
  other producer exists. Hence `o1_manager_guard_direct_refusal`
  FAILS. There is no masking path: a different refusal reason fails
  the assert, which IS the RED; only the same code could mask it,
  and no path emits it.
- GREEN is not over-claimed: the report states GREEN is "the designed
  outcome with the guard present" and "pending the Windows native
  run", and states "No native PASS is claimed from this analysis".
  Confirmed: no native PASS wording for the O1 case appears in the
  report or the new tests.
- Limitation: the mutation itself was performed on a scratch copy in
  `/tmp` (deleted; the real tree was never mutated) and was not
  executed by this reviewer either — it cannot be re-run from the
  current tree. The RED here is a logical demonstration from
  sole-producer + exact-code reasoning, not an executed native RED
  run. That is acceptable for the plan's RED criterion ("Test must be
  RED if guard removed"), which is met, but it must not be cited as
  an executed RED run.

## 3. Disposition — PASS

- The report (§1, "Refused-write vs torn-write disposition — exact")
  and the test comment (`ExecutionCases.mqh:381-395`) state the
  disposition identically: the case proves REFUSED-write handling
  only (reconciliation commit Writes 1–3 durable, correction header
  Write 4 refused with `journal_write`, journal poisoned, retry
  refused `journal_unavailable`, recovery only via a fresh Load
  session); it is NOT torn-write recovery evidence; no torn record
  is constructed; torn records are Load-rejected separately; the O1
  case must never be cited as torn-write recovery evidence.
- No torn-write claim exists anywhere in the new tests or the report
  wording: grep for `torn` over the two changed Python files returns
  nothing, and over the two changed `.mqh` files returns only the
  disposition negation itself. (Whether Load actually rejects torn
  records is a pre-existing claim outside this task's scope; this
  review verifies the disposition statement is exact, not that
  separate Load behaviour.)

## 4. G3 native boundaries — PASS WITH LIMITATIONS

- Fixtures verified in `mt5/Tests/AZ03/BrokerSessionsDriverCases.mqh`:
  Fixture H (comment `:248`, magic `9787`) contains exactly 12
  `AZAssert(` calls, Fixture I (comment `:296`, magic `9788`)
  exactly 9; neither fixture block contains a loop, so all 21 asserts
  are straight-line. All names are `g3_*`, unique in the tree.
- Fixture H boundaries, each re-derived:
  - Pre-day fresh quote: server `tuesday+5`, quote `monday+86399`
    (age 6 s, `AZQuoteValid`-passing bid/ask/spread) — excluded by
    the day-membership check in `SampleQuote`
    (`BrokerSessionsDriver.mqh:286-288`:
    `q.server_epoch < m_active_day` ignored), isolating membership
    from freshness as claimed. Tuesday begins with zero ticks.
  - Exact day start: server `tuesday+10`, quote exactly `tuesday` —
    counted (final Tuesday `tick_first==tuesday`).
  - Exact 15 s: server `tuesday+3615`, quote `tuesday+3600`, age
    exactly 15 — counted. `AZQuoteValid` (`Broker.mqh:61-63`)
    requires `server - q.server_epoch <= 15` and
    `q.server_epoch <= server` (not future), so exactly 15 passes.
  - 16 s: server `tuesday+3631`, quote `tuesday+3615`, age exactly
    16 — ignored (final Tuesday `tick_last==tuesday+3600`,
    `tick_count==2`; a counted 16 s quote would have made count 3
    and last `tuesday+3615`).
  - Rollover: server `wednesday+5`, quote exactly `wednesday` —
    `Pump` finalizes Tuesday BEFORE beginning Wednesday and sampling
    (`BrokerSessionsDriver.mqh:361-366`: `FinalizeActive`, then
    `BeginActive`, then `SampleQuote`), so the Wednesday quote is
    counted for Wednesday, not Tuesday. Final records: Tuesday
    `tick_count==2`, Wednesday `tick_count==1`,
    `tick_first==wednesday`.
  - Distinct quote IDs are used at every step
    (`g3-pre-day-fresh`, `g3-day-start`, `g3-fifteen-second-quote`,
    `g3-sixteen-second-quote`, `g3-next-day-start`), so the
    distinct-ID rule cannot mask a freshness/day verdict. Quote
    epochs strictly increase, so no writer backward-tick refusal can
    mask a counting verdict, as the fixture comment states.
- Fixture I rollover with `quote_ready=false`, re-derived:
  Monday begins with one counted quote (Monday Pump samples the
  `AZBrokerDriverAt` quote at `monday+3600`); Tuesday Pump with
  `quote_ready=false` (set after `AZBrokerDriverAt`, which resets
  `quote_ready=true`) finalizes Monday with `tick_count==1`
  preserved; Wednesday Pump with `quote_ready=false` finalizes
  Tuesday with `tick_count==0`, `tick_first_server==null`,
  `tick_last_server==null`, read from the Tuesday record's own
  substring (`day_start_server==tuesday` onward) so Monday's tick
  cannot be mistaken for Tuesday's. This proves the no-carry-over
  direction Fixture G does not (a day that DID count a tick does not
  leak it into the next unquoted day). `SampleQuote` returns true
  without counting when `!account.quote_ready`, so the Pumps succeed
  while counting nothing — correct semantics for this fixture.
- No production code changed: no Task 3 marker (`ROUND13 Task 3`,
  `o1_manager`, `g3_`) and no Task 3 magic (`9701`, `9787`, `9788`)
  appears in any `mt5/Include/` file, including
  `BrokerSessionsDriver.mqh`, `Broker.mqh`, and the clock files. The
  ROUND6 real-quote-only counting rules re-read unchanged:
  `quote_ready`, exact binding, `AZQuoteValid`, ≤15 s fresh, not
  future, active-day membership, distinct ID, quote time recorded
  (`SampleQuote` `:280-291`, `AZQuoteValid` `:61-63`). The new
  fixtures exercise those rules; they do not alter them.

### Limitation L2 — Pump asserts do not isolate counting

Individual asserts such as
`g3_exact_fifteen_second_quote_counted` and
`g3_sixteen_second_quote_ignored` assert only that `Pump` returns
true; `Pump` returns true whether the quote was counted or ignored
(`SampleQuote` returns true on ignore). The counting proof lives in
the final-record asserts, which do pin the outcome (see above) — so
each fixture AS A WHOLE proves its boundary, but the individual
assert names overstate isolation. The same applies to
`g3_pre_day_fresh_quote_uncounted` (Pump + `ActiveDay()==tuesday`
passes regardless of tick counting; the final records prove the
exclusion). Minor wording precision issue, not a correctness
blocker: a miscounted quote would fail the final-record asserts.

### Minor note L3 — Fixture H Wednesday assert is not substring-isolated

Fixture H's Wednesday assert searches the whole `records.jsonl` for
`tick_count==1` and `tick_first==wednesday`, unlike Fixture I's
Tuesday check, which is isolated to the Tuesday substring. No
spurious pass is possible in this geometry (Tuesday's record is
count 2, Thursday is never finalized so it has no record, and a
wrong Wednesday count would remove the `tick_count==1` match), but
the inconsistency is worth noting for future fixtures. Not a
blocker.

## 5. Python pins — PASS

- New `test_o1_round6_misstatement_pins`
  (`tests/test_az03_native_execution.py:354`): all three pins
  re-derived from source slices in this review (§1): (1) bot-gate
  slice (from `if(phase_receipt && ready && EffectiveLive()` through
  `startup_server)`) contains `phase_receipt` and no `settled`,
  while `settled` appears only on the Status line above it;
  (2) `fresh_receipt` assignment in `Controller.Reconcile`
  (`:220-234`) is guarded only by
  `ReconciliationSequence()>prior && LastReconciled(...)`, never by
  `ok`, and precedes `return ok;` (verified: no `if(ok`/`if (ok` in
  the slice); (3) the `RefreshReadiness` slice contains
  `r.reconciliation.snapshot_digest` (a real body line, not an empty
  slice) and no `poison`, `m_poisoned`, or `settled`.
- Updated `test_o1_native_case_count_matches_suites_json` (`:448`):
  the TP slice now ends at the new function (the old end anchor
  would have swallowed both functions and counted 31, not 17 — the
  re-anchoring is correct and necessary), the guard slice counts 14,
  and the suite total is asserted as 197 + 17 + 6 + 14 = 234.
- New `test_g3_native_case_count_matches_suites_json`
  (`tests/test_az03_native_broker_driver.py:1155`): computes
  writer + driver + 1 harness from the files and asserts 133 against
  `suites.json`. The test computes dynamically rather than
  hardcoding 34/98; this reviewer's independent recount confirms the
  components are 34 and 98 (§Counts).
- All three tests pass in this reviewer's runs (§Tests).

## 6. Counts — PASS, fully reconciled

### Recomputed from the local tree

| Suite | Method | Result |
|---|---|---|
| execution, new O1 guard function | Function-slice `AZAssert(` count | 14 |
| execution, TP-correction function | Function-slice `AZAssert(` count | 17 (straight-line; runtime = static) |
| execution, total | 197 + 17 + 6 + 14 | **234** = local `suites.json` |
| broker_sessions, writer file | Whole-file `AZAssert(` count, no comment mentions found | 34 |
| broker_sessions, driver file | Whole-file `AZAssert(` count, no comment mentions found | 98 = 77 + 21 |
| broker_sessions, Fixture H / Fixture I | Block-slice counts | 12 / 9 = 21 |
| broker_sessions, total | 34 + 98 + 1 harness | **133** = local `suites.json` |

The harness +1 is the `actual_native_version` field emitted once per
suite binary (cf. `ExecutionCases.mqh:534` for the same pattern in
the execution summary writer; the broker count test documents the
same convention, and the static-to-runtime agreement at ROUND11
below confirms it for broker_sessions).

Every added assert is a real new case: 14 + 12 + 9 = 35 total new
asserts; execution +14 and broker_sessions +21 match exactly. No
other suite changed versus the Task 2 re-review's local-now table
(controller 289, state 86, services 348, management 403, and all
others identical — verified against local `suites.json` in full).

### Baseline reconciliation: 214→220 and 110→112 explained, not assumed

The ROUND7 figures (execution 214, broker_sessions 110) and the
pre-Task-3 figures (220, 112) differ because of ROUND11, not because
of a recount error. Proven in three steps:

1. **Remote `eac8318` `suites.json` (GitHub MCP, fetched by this
   reviewer)** confirms the pre-Task-3 baseline exactly: execution
   220, broker_sessions 112 — and shows the remote is pre-Task-2
   (controller 209, state 75, services 324). Local-vs-remote
   differences are therefore Task 2 + Task 3 combined; the Task 3
   delta against the pre-Task-3 local baseline is exactly +14/+21.
2. **ROUND7 files (GitHub MCP, commit `448dcb2`)**: driver file
   naive count 75, writer file naive count 34 → 75 + 34 + 1 = 110;
   execution file loop bound `mode<13` with no `mode==13`. This
   reproduces the ROUND7 runtime counts (214/110, per
   `round7-windows-results.json`) from source.
3. **ROUND11 record** (`round11-risk-clock-provisioning.md`, fresh
   exact-runtime table): execution 220/0, broker_sessions 112/0.
   The +6 execution is the new mode-13 sell-reconciliation iteration
   in `AZExecutionReconciliationCases` (loop now `mode<14`;
   `mode==13` sets a short direction and stop 1049): its runtime
   asserts are exactly owner, journal, entry, ticket-distinct,
   fill-consumes-region, and `sell_fill_valuation_uses_executable_ask`
   = 6, and no mode-13-specific block follows, so the iteration adds
   exactly 6. The +2 broker_sessions is the two Fixture A
   clock-append asserts,
   `broker_driver_existing_collection_survives_clock_append` and
   `broker_driver_append_preserves_committed_manifest_and_day`
   (ROUND11's "collection-continuity" addition): both are absent
   from the ROUND7 driver file (0 occurrences of either name and of
   `AZConfigurationClockAppend`) and present now. 75 + 2 = 77
   pre-Task-3 driver cases; 77 + 21 = 98 now.

Full chain, no unexplained jump:

- execution: 197 (pre-TP base) + 17 (ROUND6 TP) = 214 (ROUND7/ROUND9
  runtime) + 6 (ROUND11 mode 13) = 220 (ROUND11 runtime, remote
  `eac8318`) + 14 (Task 3 guard) = **234**.
- broker_sessions: 34 writer + 75 driver + 1 harness = 110 (ROUND7)
  + 2 (ROUND11 clock-append) = 112 (ROUND11 runtime, remote
  `eac8318`) + 21 (Task 3 H/I) = **133**.

Note on the implementer report's phrasing: "197 original" means the
pre-TP base, not the ROUND7 total — 197 + 17 = 214 is the ROUND7
total, so there is no double count. The execution static naive total
(132) does not equal the runtime total (234) because the
reconciliation/execution/review case loops multiply asserts at
runtime; the count test's decomposition (not a whole-file grep) is
therefore the correct pin for execution, while whole-file grep is
correct for broker_sessions (straight-line fixtures; static 112
pre-Task-3 agreed with ROUND11 runtime 112).

## 7. No scope creep — PASS

- Task 3 markers (`ROUND13 Task 3`, `o1_manager_guard_*`,
  `g3_boundary_*`, `g3_unready_*`) appear only in the five claimed
  files — `mt5/Tests/AZ03/ExecutionCases.mqh`,
  `mt5/Tests/AZ03/BrokerSessionsDriverCases.mqh`,
  `mt5/Tests/AZ03/suites.json`,
  `tests/test_az03_native_execution.py`,
  `tests/test_az03_native_broker_driver.py` — plus the implementer
  report itself (and now this review). No marker appears in any
  production file, in `OperatingClock.mqh`, in `Services/Loop.mqh`
  clock branches, or in Controller clock branches.
- No production source changed: the only `.mqh` include change is a
  test-file include (`ExecutionCases.mqh:5` now includes
  `Management.mqh`); `Management.mqh` itself is untouched by this
  task (no marker, guard still `AZ03_MANAGEMENT_MQH`, guard code at
  `:168-169` byte-identical to the ROUND6/ROUND8 record).
- No parameter or risk change: TP 2.25R, structural SL,
  sweep/rejection BE, regional locks, multiple positions, daily 3%,
  floor 90000, buffer 200, aggregate risk/margin, and the USD 100000
  × 1% = USD 1000/order budget are untouched in this task (no
  constant touched; the mode-13 sell case is ROUND11's, not Task 3's).
- Task 1 files and Task 2 reports/reviews contain no Task 3 marker.
- Caveat (same as the Task 2 re-review): with no `.git` metadata in
  this tree, "untouched" is established by marker evidence plus the
  unchanged suite counts, not by a git diff. The pushing agent must
  still run its own `git diff` against `eac8318` before any push —
  and must separate the Task 2 delta from the Task 3 delta, since the
  local tree now contains both. No push is authorised by this review.
- Hygiene: no `.tmp/` directory was created in the tree (verified
  absent); `__pycache__` under `src/` and `tests/` is regenerated by
  test runs and covered by `.gitignore`, per the implementer note —
  the pusher's diff must still confirm exclusion.

## 8. Tests — re-run by this reviewer (Linux, 2026-10-30)

Environment: the existing ephemeral venv `/tmp/az03venv` (pytest
9.2.0, ruff 0.17.3); command per run, `/tmp/pytest-of-root` cleaned
between runs:

```
PYTHONPATH=src:tests:scripts /tmp/az03venv/bin/python -m pytest <files> -q -p no:cacheprovider
```

### Touched files — **71 passed, 1 skipped, 1 failed — confirms the implementer report exactly**

`test_az03_native_execution.py` +
`test_az03_native_broker_driver.py`. The single failure is the
pre-existing environmental
`test_execution_tester_requires_explicit_capability_before_launch`
(`FileNotFoundError: 'powershell'`, Linux has no PowerShell).
Arithmetic consistency check: the two files hold 73 tests total
(execution file 12, broker_driver file 61); the implementer's
pre-edit execution-only baseline (9 passed / 1 skipped / 1 failed =
11 tests) plus the 1 new misstatement test = 12, consistent with the
current execution-file total. The pre-edit baseline itself cannot be
re-derived from the current tree (pre-edit code is gone, no `.git`),
but nothing in the current run contradicts it.

### Six-file Task 2 set — **206 passed, 1 skipped, 21 failed — confirms the implementer report exactly**

Files: observe, broker_sessions, broker_driver, service_contracts,
state, control_pack. Total 228 tests (206 + 1 + 21). Task 2
re-review baseline was 205 / 1 / 21 (227 tests); the +1 pass is
exactly the new G3 count test; no regression.

Failure classification (verified with `--tb=line`, not just by
name) — all 21 environmental, none naming a Task 3 line, no failed
test is a new or modified Task 3 test:

- **17 manifest-rooted** `FileNotFoundError:
  .tmp/az03-native-reference-final/manifest.json` (all in
  `test_az03_native_observe.py`, fixture setup before any Task 3 code
  runs).
- **1 broker_sessions assertion** naming the same missing manifest
  (`test_certify_observe_passed_broker_absent_is_pending_with_valid_manifest`:
  "checkout files missing: contracts schema and frozen reference are
  required for the valid-manifest pending branch").
- **3 missing `powershell`** on Linux (Windows-only provisioner tests
  in `test_az03_native_service_contracts.py`).
- Deliberately not regenerating the manifest on the changed closure
  remains correct.

### New tests alone — **4 passed (O1/misstatement selection), 1 passed (G3) — confirmed, with a precision note**

- `-k "o1 or misstatement"` over the execution file: 4 passed,
  8 deselected. Precision note: only 2 of the 4 are Task 3
  additions/changes (the new misstatement pins test and the updated
  O1 count test); the other 2 are pre-existing O1 tests
  (source-ordering pins, TP-correction model test). The
  implementer's "4 passed" is the `-k` selection count, not a count
  of 4 new tests — the genuinely new Python tests in this task are
  the misstatement pins test and the G3 count test, plus the updated
  O1 count test.
- `-k "g3"` over the broker_driver file: 1 passed, 60 deselected
  (the new G3 count test).

### Scoped Ruff — verbatim

Command: `/tmp/az03venv/bin/ruff check
tests/test_az03_native_execution.py
tests/test_az03_native_broker_driver.py` (ruff 0.17.3) →
**`All checks passed!`** (exit 0).

## 9. Task 2 evidence re-opened — PASS, each statement verified

- **Task 2 clock code NOT re-opened: confirmed.** No clock file,
  Controller clock branch, or Task 2 source file carries a Task 3
  marker, and the Task 2 code counts stand unchanged in
  `suites.json`: controller 289, state 86, services 348 — identical
  to the Task 2 re-review's local-now table. They remain
  Windows-pending exactly as the re-review recorded; nothing here
  invalidates their code content.
- **`suites.json` registry re-opened: confirmed.** The registry
  changed (execution 220→234, broker_sessions 112→133); any Windows
  run citing 220/112 does not cover the new closure.
- **Execution suite recompile owed: confirmed.** New include graph:
  `ExecutionCases.mqh:5` includes `Management.mqh` (guard
  `AZ03_MANAGEMENT_MQH`, itself including `Execution.mqh` — guard
  safe). Harness order confirms the report's claim:
  `AZ03Harness.mq5:143` includes `ExecutionCases.mqh` before `:144`
  `ManagementCases.mqh`, and `ManagementCases.mqh:3-4` includes
  `ManualBE.mqh` and `ExecutionCases.mqh`. The management suite
  (count unchanged, 403) shares the header through ManagementCases,
  so it must also be recompiled fresh. Native compilation is
  unproven on Linux for both suites — this is a Windows gate, not a
  Linux pass.
- **Broker_sessions recount owed: confirmed.** 133 recomputed
  statically (§Counts); a fresh Windows recount is owed, not
  borrowed — the ROUND11 runtime 112 does not describe the new
  closure.
- **Python six-file baseline superseded for the two touched files:
  confirmed.** 206/1/21 (§Tests) replaces the Task 2 baseline
  205/1/21 for joint-run purposes; the other four files' results are
  unchanged in content (same 21 environmental failures, same
  per-file split: observe 17, broker_sessions 1, service_contracts
  3).
- Helper assert-freedom (supporting the static-count claim):
  `AZRiskFixture`, `AZControllerOpen`, `AZBrokerDriverFixture`,
  `AZBrokerDriverService`, `AZBrokerDriverAt` contain no `AZAssert`
  (verified by function-body count); `AZWriteMigrationReceipt` and
  the Observe/driver `Pump` paths are production code, and production
  `mt5/Include/` contains no `AZAssert` at all. Brace/paren counts
  balance across the O1 slice (1/1 braces, 66/66 parens) and both G3
  fixture blocks (H 1/1, 59/59; I 1/1, 48/48).

## 10. Guards and prohibitions — PASS

- `EffectiveLive` still Tester-only: `Controller.mqh:152-162`
  requires `MQLInfoInteger(MQL_TESTER)`, an `AZ03-Test/` root, a
  verified activation with matching binding/config/build/reference/
  generation, unexpired, requested Live, confirmed config, runtime
  ready, and not poisoned. Nothing in this task touches it.
- `release_producer_unavailable` refusal intact:
  `Controller.mqh:429` ("Task14/15 local release validation is not
  implemented; effective Observe retained").
- No Live, no AlgoTrading, no production install/attach, no MT5
  migration commit, no cutover, no real Telegram send, no evaluation
  test trades, no halt/ledger deletion, no history reset, no guard
  weakened (the management guard is untouched; Task 3 adds a test
  and a test-file include only), no fake/synthetic Observe evidence,
  no fabricated identity/key, no proof/hash/nonce changed to
  legitimise a new source, no private data in new files (synthetic
  magics 9701/9787/9788 only; no credentials, bindings, ledger, or
  binary material), no optimisation/financial rerun/Pine/frozen-data
  edits.
- Native cases are written but UNCOMPILED on Linux: the report never
  claims native PASS — it says "DONE in code, UNCOMPILED on Linux",
  "never claimed as native PASS", and "pending the Windows native
  run" throughout. Confirmed by wording search; no native PASS claim
  exists in the report or the new tests.

## Findings table

Severity: **Blocker** = must be fixed before acceptance.
**Limitation** = bounds what the evidence shows; does not block code
acceptance but must be carried into the Windows lane.
**Minor** = wording/style, no behaviour change.

| # | Sev. | File:line | Evidence / finding |
|---|---|---|---|
| L1 | Limitation | `mt5/Tests/AZ03/ExecutionCases.mqh:396-439` | Would-send counterfactual not established: with the journal poisoned, a guard-free downstream path cannot send (BE walk `sl==0` → no `Amend`; `sl>0` → poison-blocked `Amend`). RED rests on the exact-code assert + sole producer, which is sound, but the case must not be cited as "would otherwise have sent". |
| L1b | Limitation | `mt5/Tests/AZ03/ExecutionCases.mqh:424-433` | Runner geometry unproven: phase `AZMapTime` and BE-walk outcomes depend on fixture clock/feed matching on the runner. Failure mode is false-fail, not false-pass. Windows confirmation owed. |
| L2 | Limitation | `mt5/Tests/AZ03/BrokerSessionsDriverCases.mqh:270-293` | Individual G3 Pump asserts do not isolate counting (`Pump` returns true on ignore); the boundary proof is in the final-record asserts. Fixture-as-a-whole is sound; assert names overstate isolation. |
| L3 | Minor | `mt5/Tests/AZ03/BrokerSessionsDriverCases.mqh:293` | Fixture H Wednesday assert searches whole `records.jsonl`, unlike Fixture I's substring-isolated Tuesday check. No spurious pass possible in this geometry. |
| L4 | Minor (reporting) | `tests/test_az03_native_execution.py:448` etc. | "-k o1" 4-passed figure is a selection count (2 pre-existing + 2 Task 3 tests), not 4 new tests. Genuinely new Python tests: misstatement pins + G3 count; O1 count test is updated, not new. |
| — | — | `mt5/Tests/AZ03/suites.json` | No finding: execution 234, broker_sessions 133, all other suites unchanged vs Task 2 local-now. Remote `eac8318` (220/112) is pre-Task-2; do not compare local-vs-remote as if it were the Task 3 delta. |

No guard weakening, no assert that cannot fail, no unreconciled
count, no failed RED argument, and no clock-file scope creep was
found. There is therefore no FAIL item in this review.

## Complete Windows-pending list (owed, never reported as passed)

Task 3 items (this review's scope):

1. **Native lane on the new closure**, fresh unique run roots,
   genuine 0 errors / 0 warnings, exact counts: execution **234**,
   broker_sessions **133**, management recompiled fresh (403,
   shares the new include graph), plus controller 289, state 86,
   services 348 and all other suites unchanged, via
   `scripts/test_az03_mql5.ps1 -Suite execution`,
   `-Suite broker_sessions`, and `-Suite management`. This is the
   gate for every native case in this round.
2. **O1 GREEN confirmation on the runner:**
   `o1_manager_guard_direct_refusal` passing with the guard present
   (RED was demonstrated by sole-producer/mutation logic only, §2).
3. **G3 boundary confirmation on the runner** as part of the
   broker_sessions 133 run (real `AZQuoteValid` freshness, writer
   tick validation, and the exact 15 s / 16 s / day-start /
   rollover geometry).
4. **Full Windows lane on the new Python closure:** full pytest on
   the frozen source (the 21 environmental failures above must
   resolve on Windows — reference manifest present, PowerShell
   present — or be explicitly dispositioned); Windows fence demo;
   real Observe-first driver run; trust ceremony + activation
   reader; user MT5 `committed_native`.
5. **Real Observe ≥ 2 full server trading days + 1 rollover + 1
   accepted setup on the FINAL build**, a real monitor run, a real
   PowerShell installer run, and a real Telegram send only with
   separate permission — otherwise Telegram stays disabled with an
   explicit disabled/not-tested disposition.
6. **Real Observe-window signal diagnosis** (implementer report §4,
   document-only until Task 5 provisions Observe): pre-declare one
   intact real Observe window (final build, final config identity);
   inspect EVERY setup in that window against H1/sweep/protection/
   source/merge/SL/TP and record the admission reason for every
   setup (Observe, clock/calendar, risk/margin, region lock, or
   startup cutoff). If port doubt exists, run the common-input
   differential from rollout Task 5 exactly
   (`python scripts/compare_az03_native.py --pack <pack> --native
   <native> --report <report>`, hashed common-input packs, quality
   flags); gate: ZERO unexplained discrepancy — NOT equal
   TradingView entry count. Gaps, partial days, and missing
   `accepted_setup` stay pending and extend the window;
   weekend/machine-calendar days do not count; nothing is
   backfilled. Until this is done, Task 3's plan Done criterion is
   unmet even though its code preparation passes review.
7. **Release certification still pending; Task 15 still NOT complete
   in full; production stays in Observe. No push is authorised by
   this review** (the pushing agent must run its own `git diff`
   against `eac8318` and separate Task 2 from Task 3 deltas).

Carried over, NOT closed by this review (Task 2 re-review residuals,
still Windows/operator-pending): production tick plumbing decision
and implementation (R4/R5: `AZ03Network.mq5` never calls
`SetBoundQuote`; pair-level vs per-request bracketing decision),
cross-language preserved-digest byte equality (R3), proof
revalidation on the changed closure, coordinator acceptances for
R1/R2/R3/R6, and dated-evidence coverage (blocked). See
`round13-task2-clock-rereview.md` for the full list; Task 3 neither
closes nor re-opens those items beyond the shared-file set in §9.
