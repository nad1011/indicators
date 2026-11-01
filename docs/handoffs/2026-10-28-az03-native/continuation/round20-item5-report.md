# ROUND20 Item 5 report — broker trading days (Wednesday failures)

Status: **FIXED (fixture defect, not a product defect).**
No product code changed. No guard loosened. No DST/calendar conversion
guessed or introduced. All native cases remain **NOT RUN** on this Linux
machine (no MT5 / MetaEditor / PowerShell / Wine / runner / private state);
compilation is unproven here. This report is code review plus Python
mirror evidence only — it is not Windows/MT5 proof and not release
certification. Windows must rerun the `broker_sessions` suite on the
changed closure before this item can be called accepted there.

## 1. Diagnosis — why Wednesday only (with file:line evidence)

The two ROUND19 Windows failures, quoted from
`continuation/round19-windows-results.json` (`broker_sessions` entry,
133 cases, 2 failed), are `g3_wednesday_finalized` and
`g3_wednesday_quote_counted_for_wednesday_only`, both in Fixture H of
`mt5/Tests/AZ03/BrokerSessionsDriverCases.mqh` (originally lines
290 and 293). They share a single root cause, and it is not a
Wednesday/weekday, DST, or calendar defect:

1. **The fixture lane provisions nine Wednesday sessions of each kind.**
   `BrokerSessionsDriverCases.mqh:9-13` (header comment): "Monday one
   trade + one quote session, Wednesday nine of each (the 9th session
   refusal), other weekdays one trade session." The writer-side suite
   proves the same provisioning directly:
   `BrokerSessionsCases.mqh:37-39` — "Bootstrap provisions these
   custom-symbol API windows in the private demo", Monday
   (`weekday 1`) collects 1 trade + 1 quote, Wednesday (`weekday 3`)
   refuses (`broker_session_ninth_window_refused`).
2. **The product bound refuses any day with a 9th session, never
   truncating.** `mt5/Include/AZ03/BrokerSessions.mqh:97-119`
   (`AZBrokerSessionQuery`, loop `i<=8`, `i==8` present →
   `broker_session_bound`) and `:129-156` (`AZBrokerSessionQueryDiag`,
   same bound, diagnostic `"trade index=8 present"`). The writer
   repeats the bound at `:309-313` (at most 8 sessions per kind).
3. **Finalization therefore cannot succeed for Wednesday in this
   lane.** `mt5/Include/AZ03/BrokerSessionsDriver.mqh:296-306`
   (`FinalizeActive`) collects the active day's sessions with
   `AZBrokerSessionCollectDiag` before any record is written; a bound
   failure returns false, the driver suspends, `Sequence()` is
   unchanged, the active day is retained, and no record is written.
4. **Fixture A already asserts exactly that refusal — and it passed
   on Windows.** `BrokerSessionsDriverCases.mqh:95-99` (original
   numbering): the Thursday Pump attempting Wednesday finalization
   is expected to fail with `Sequence()==2` and `ActiveDay()==
   wednesday`, plus the `"trade index=8 present"` diagnostic. That
   assert is absent from the ROUND19 failed list, so on Windows the
   Wednesday finalization refusal is observed behaviour, not a
   hypothesis.
5. **Fixture H demanded the opposite outcome on the same Wednesday
   data — and that is the whole defect.** Original Fixture H
   (`:286-293`): the Wednesday+5 Pump finalizes Tuesday
   (`Sequence()==1`, passes — Tuesday carries one session), then the
   Thursday+3600 Pump is expected to finalize Wednesday
   (`Sequence()==2`, `g3_wednesday_finalized`), and the records are
   expected to contain a Wednesday record (`tick_count:1`,
   `tick_first_server == wednesday`,
   `g3_wednesday_quote_counted_for_wednesday_only`). Step 3 makes
   the Thursday Pump refuse instead, so `Sequence()` stays 1 and no
   Wednesday record is ever written: the first assert fails on the
   refusal, and the second fails as its direct consequence (there
   is no Wednesday record to match). One cause, two failed asserts
   — not two independent bugs.

**Ruled out, with evidence:**

- *Weekday mapping:* `AZBrokerServerDay`
  (`BrokerSessions.mqh:87-96`) uses broker-local `TimeToStruct`
  `day_of_week`; Monday `weekday==1` is asserted at
  `BrokerSessionsDriverCases.mqh:49` and Tuesday `weekday==2` at
  `BrokerSessionsCases.mqh:36`. 2026-02-16 is a Monday, 2026-02-17
  a Tuesday, 2026-02-18 a Wednesday (calendar check). Nothing in
  the failing path mislabels Wednesday.
- *Finalization timing:* the bound refusal in `CollectDiag` fires
  before the writer's timing checks (`BrokerSessions.mqh:318-322`:
  captured ≥ day+82800 and ≥ session ends), so the Thursday+3600
  capture (`wednesday+90000`) is irrelevant to the failure.
- *Quote-to-day attribution:* the Wednesday+5 rollover assert
  (`g3_rollover_excludes_next_day_quote_from_prior_day`) passed,
  proving the next-day quote was excluded from Tuesday and sampled
  for Wednesday; the Wednesday tick accumulated in memory but could
  never be persisted because finalization refused. Attribution
  worked; persistence was correctly blocked.
- *DST / historical calendar:* no DST or GMT conversion runs on
  this path at all — days are broker-local server midnights
  (`AZBrokerServerDay`), and the February 2026 fixture dates sit
  nowhere near a transition. The standing ROUND12 blocker (official
  The5ers FAQ: only GMT+2 winter / GMT+3 summer, no dated
  transition) is therefore untouched and unneeded here. Guessing an
  EU/NY DST rule, or pulling a +3h offset from profit/correlation,
  would not and could not fix a session-count bound refusal.
- *Bootstrap change or bound loosening as alternatives:* changing
  the private-demo bootstrap to give Wednesday ≤ 8 sessions is not
  available from this tree and would break the deliberate bound
  tests (`broker_session_ninth_window_refused`,
  `broker_driver_ninth_session_finalize_refused`); raising the
  8-session bound would loosen a production guard and is forbidden.
  Both were rejected.

## 2. Outcome: FIXED — fixture defect

No product file was touched. The fix moves Fixture H's
counted/next-day pair one day earlier — Monday/Tuesday instead of
Tuesday/Wednesday — so both days it finalizes carry one session
each and both finalizations can succeed under the unchanged bound,
while Wednesday's refusal is retained explicitly in the same
fixture instead of being deleted:

- Counted day Monday (2026-02-16): pre-day fresh quote
  (server `monday+5`, quote `monday-1`, Sunday 23:59:59, 6 s old,
  `AZQuoteValid`-passing — `Broker.mqh:61-64`, age ≤ 15 s — but
  before the active day, so uncounted), exact day-start quote
  (`monday+10` / `monday`), exact-15 s quote (`monday+3615` /
  `monday+3600`), 16 s quote ignored (`monday+3631` /
  `monday+3615`). All quote epochs still strictly increase, so no
  writer backward-tick refusal can mask a counting verdict.
- Next-day quote Tuesday (2026-02-17): the `tuesday+5` Pump
  finalizes Monday without the Tuesday quote (`Sequence()==1`,
  `ActiveDay()==tuesday`) and counts it for Tuesday instead —
  the same `g3_rollover_excludes_next_day_quote_from_prior_day`
  property, unchanged in name and meaning.
- The `wednesday+3600` Pump finalizes Tuesday (`Sequence()==2`,
  new `g3_tuesday_finalized`). Tuesday's capture
  (`wednesday+3600 == tuesday+90000`) clears the day+82800 floor
  and any session end ≤ `tuesday+90000`, mirroring the original
  Thursday offset exactly.
- Records asserts (renamed, same structure): Monday record
  `tick_count:2`, first `monday`, last `monday+3600`
  (`g3_monday_ticks_exact_boundaries_only`); Tuesday record
  `tick_count:1`, first and last `tuesday`
  (`g3_tuesday_quote_counted_for_tuesday_only` — the last-epoch
  check is a strengthening inside the same single assert, not an
  extra assert).
- Retained Wednesday bound (new assert, see §3): the Wednesday
  Pump above begins Wednesday and samples a Wednesday quote, but
  the following `thursday+3600` Pump must still refuse Wednesday
  finalization, retain Wednesday, and keep `Sequence()==2`
  (`g3_wednesday_finalize_still_bound_refused`). The Wednesday
  case was not deleted to make the suite green; its correct
  verdict in this lane (refusal) is now asserted in Fixture H as
  well as in Fixture A.

Precedent for the shifted shape already passes in-tree: Fixture G
begins Monday and finalizes Monday on the Tuesday Pump, and
Fixture I finalizes Monday on Tuesday and Tuesday on Wednesday
without ever finalizing Wednesday (`g3_unready_day_finalizes_zero_ticks`
only *begins* Wednesday). The shifted Fixture H follows exactly
that proven pattern. The observe archive still starts at Monday
(same `AZBrokerDriverAt(monday)` call as before); Fixtures G and I
already start Observe and the driver on the same day.

## 3. Files changed (3 files; no product code; no Items 1–4 files)

| File | Before | After |
|---|---|---|
| `mt5/Tests/AZ03/BrokerSessionsDriverCases.mqh` (Fixture H only) | Counted Tuesday, next-day Wednesday, expected Wednesday finalization + Wednesday record (12 asserts in Fixture H) | Counted Monday, next-day Tuesday, Tuesday finalization + Tuesday record, plus retained Wednesday-bound refusal (13 asserts in Fixture H). Renamed: `g3_wednesday_finalized` → `g3_tuesday_finalized`; `g3_tuesday_ticks_exact_boundaries_only` → `g3_monday_ticks_exact_boundaries_only`; `g3_wednesday_quote_counted_for_wednesday_only` → `g3_tuesday_quote_counted_for_tuesday_only`. New: `g3_wednesday_finalize_still_bound_refused`. All other Fixture H assert names unchanged. Explanatory comment added at the head of Fixture H stating why Wednesday is never the recorded day in this lane. |
| `mt5/Tests/AZ03/suites.json` | `broker_sessions case_count 133`, total 3718 | `broker_sessions case_count 134`, total 3719 (the single new refusal assert; see §4) |
| `tests/test_az03_native_broker_driver.py` (count pin only) | `test_g3_native_case_count_matches_suites_json` asserted 133 (writer 34 + driver 98 + harness 1; docstring: 77 pre-Task 3 + 21 G3) | Asserts 134 (writer 34 + driver 99 + harness 1; docstring updated: 77 pre-Task 3 + 22 G3 including the ROUND20 retained Wednesday-bound refusal). No mirrored decision logic changed, because no product behaviour changed. |

Explicitly untouched: `mt5/Include/AZ03/BrokerSessions.mqh`,
`mt5/Include/AZ03/BrokerSessionsDriver.mqh`,
`src/az03_native/broker_driver.py`,
`src/az03_native/broker_sessions.py`, all Items 1–4 files, and all
previous reports/evidence (including `round19-windows-results.json`
and the ROUND13 Task 3 signal report, which describe the old
assert names and are preserved as history, not rewritten).

## 4. New / changed native asserts (suite: broker_sessions)

- Changed (same assert, shifted dates): `g3_pre_day_fresh_quote_uncounted`,
  `g3_exact_day_start_quote_counted`,
  `g3_exact_fifteen_second_quote_counted`,
  `g3_sixteen_second_quote_ignored`,
  `g3_rollover_excludes_next_day_quote_from_prior_day` (name
  unchanged; dates Monday/Tuesday instead of Tuesday/Wednesday).
- Renamed: `g3_tuesday_finalized` (was `g3_wednesday_finalized`),
  `g3_monday_ticks_exact_boundaries_only` (was
  `g3_tuesday_ticks_exact_boundaries_only`),
  `g3_tuesday_quote_counted_for_tuesday_only` (was
  `g3_wednesday_quote_counted_for_wednesday_only`).
- New: `g3_wednesday_finalize_still_bound_refused`
  (Thursday Pump refuses Wednesday finalization, `Sequence()==2`,
  `ActiveDay()==wednesday`).
- Unchanged: every other assert in the suite, including Fixture A
  (`broker_driver_ninth_session_finalize_refused` and its
  `trade index=8 present` diagnostic check) and Fixture I.

suites.json before/after: **broker_sessions 133 → 134; total
3718 → 3719** (strategy 588, controller 338, clock_integration 96,
services 372, clock_producer 85, broker_sessions 134, all others
unchanged). Literal count verified by grep: writer
`AZAssert(` occurrences 34 (unchanged), driver 98 → 99,
34 + 99 + 1 harness = 134, matching both the registry and the
updated Python count-pin test.

## 5. Focused Python + Ruff results

- `tests/test_az03_native_broker_driver.py` (every file touched
  on the Python side plus its count pin): **61 passed, 0 failed**.
- `tests/test_az03_native_broker_sessions.py` (run alongside as
  the adjacent broker suite): in the combined two-file run,
  **83 passed, 1 failed** — i.e. the driver file's 61 passed plus
  22 passed from the sessions file, with **1 failure unrelated to
  this item**:
  `test_certify_observe_passed_broker_absent_is_pending_with_valid_manifest`
  asserts that `.tmp/az03-native-reference-final/manifest.json`
  exists; that `.tmp` path does not exist in this tree at all
  (`.tmp` was excluded when the tree was constructed, per
  `round20-baseline-note.md`), and neither this item's changed
  files nor any broker-session production code is on that test's
  path. Classified as a pre-existing environmental gap, not a
  regression: no file this item touched creates, deletes, or
  reads that path.
- Scoped Ruff on the touched Python file
  (`tests/test_az03_native_broker_driver.py`): **all checks
  passed**.
- Secret scan of all three changed files (key/token/password/
  secret/private-key patterns): **no hits**; no private bindings,
  journal/ledger/account/credential/key/binary/`.tmp` content
  added. No fixture key created or pinned; trust pin untouched.

## 6. Limitations (explicit)

- All native cases are **NOT RUN** here: no MT5/MetaEditor/
  PowerShell/Wine/runner/private state on this machine, so native
  compilation of the edited `BrokerSessionsDriverCases.mqh` is
  unproven here and the shifted Fixture H plus the new refusal
  assert are predictions until Windows reruns `broker_sessions`.
  In particular, the Tuesday session shape is taken from the
  header comment ("other weekdays one trade session") and was not
  re-proven by an API call here; if Windows shows Tuesday
  collecting anything other than ≤ 8 sessions of each kind, the
  Tuesday finalization assert would need re-examination — but
  that would be new evidence, not a reason to restore the
  Wednesday-finalization expectation, which Fixture A already
  disproves in this lane.
- Python mirror tests validate mirrored decision logic and the
  registry count only; they do not execute MQL5, do not call the
  broker session API, and are not Windows/MT5 proof or release
  certification.
- The pre-existing `.tmp` reference-manifest gap in §5 is carried
  as environmental, not fixed here: it belongs to tree
  construction / Windows evidence handling, not to Item 5, and
  fixing it by fabricating a reference manifest would violate the
  no-manufactured-receipts rule.
- Guards preserved unchanged: 8-session bound, 258 path bound,
  600/300/3000 clock limits, 2000 ms agreement,
  `release_producer_unavailable` refusal, Tester-only
  EffectiveLive, 1 GiB/record/batch limits, USD1000/order risk
  budget, TP 2.25R, structural SL, liquidity BE, regional locks,
  daily 3%, floor 90000, buffer 200. No push, no Live enablement,
  no production EA attach or AlgoTrading change, no migration
  commit (Observe-only), no real Telegram send, no real
  trade/SLTP, no trust-key action.

## 7. What Windows must do next for this item

Rerun `broker_sessions` on the changed closure and confirm:
(a) the shifted Fixture H asserts pass, including
`g3_tuesday_finalized`,
`g3_tuesday_quote_counted_for_tuesday_only`, and the new
`g3_wednesday_finalize_still_bound_refused`;
(b) the suite total is 134 with 0 unexpected failures;
(c) Fixture A and Fixture I remain green. If (a)–(c) hold, Item 5
is closed by Windows evidence; if Tuesday's live session shape
differs from §6, report the actual `CollectDiag` output rather
than adjusting the bound or inventing a calendar rule.
