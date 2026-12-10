# ROUND20 Item 5 independent review — broker trading days (Wednesday failures)

**Verdict: PASS WITH LIMITATIONS**

Code-level review only. All native cases are **NOT RUN** here (no
MT5 / MetaEditor / PowerShell / Wine / runner / private state on
this Linux machine) and compilation of the edited
`BrokerSessionsDriverCases.mqh` is **unproven**. This review accepts
the fix at code level; Windows must still rerun `broker_sessions`
on the changed closure (as the implementer report §7 requires)
before Item 5 can be called accepted there. That outstanding
Windows proof is the reason for PASS WITH LIMITATIONS rather than
a bare PASS — it is not a defect in the fix itself.

Scope of this review: I did not implement this work. I re-read the
implementer report
(`continuation/round20-item5-report.md`), re-read the changed
files, recomputed every count, re-ran the focused Python tests
and Ruff, and checked the ROUND19 Windows evidence and the
ROUND13 Fixture H description against the current code. Where the
report's word and the code disagreed, the code wins below; in
every material respect they agree.

Findings: **0 Critical, 0 Important, 2 Minor** (both non-blocking,
neither a condition for acceptance).

## 1. Diagnosis — CONFIRMED, link by link

The two ROUND19 Windows failures are exactly
`g3_wednesday_finalized` and
`g3_wednesday_quote_counted_for_wednesday_only`, the only two
entries in the `broker_sessions` failed list
(`continuation/round19-windows-results.json:563-564` and again
`:704-705`; registry and attempt both: 133 cases, 2 failed).
Every link in the claimed causal chain checks out:

(a) **Nine Wednesday sessions of each kind are the lane's
provisioning.** `mt5/Tests/AZ03/BrokerSessionsDriverCases.mqh:9-12`
(header comment): "Monday one trade + one quote session,
Wednesday nine of each (the 9th session refusal), other weekdays
one trade session." The writer suite proves the same provisioning
by live API probe: `mt5/Tests/AZ03/BrokerSessionsCases.mqh:38`
(Monday, `weekday 1`: 1 trade + 1 quote) and `:39` (Wednesday,
`weekday 3`: `broker_session_ninth_window_refused`).

(b) **The product bound refuses a 9th session and never
truncates.** `mt5/Include/AZ03/BrokerSessions.mqh:97-119`
(`AZBrokerSessionQuery`, loop `i<=8`, `i==8` present at `:107` →
`broker_session_bound`, "more than 8 broker sessions; never
truncate") and `:129-156` (`AZBrokerSessionQueryDiag`, same
bound at `:140`, diagnostic `"trade index=8 present"`). The
writer repeats the bound at `:312` (at most 8 sessions per kind
in `AppendDay`).

(c) **Finalization therefore cannot succeed for Wednesday.**
`mt5/Include/AZ03/BrokerSessionsDriver.mqh:292` (`FinalizeActive`)
collects the active day's sessions with
`AZBrokerSessionCollectDiag` at `:300-302` *before* any record
is written; a bound failure returns false there. In `Pump`
(`:363`), that failure suspends the driver and returns false.
`Sequence()` (`:401`) delegates to the writer, whose sequence
advances only on a successful `AppendDay` — so on refusal the
sequence is unchanged, the active day is retained (it is cleared
only on the success path), and no record is written. The
report's "Sequence stayed 1, no Wednesday record written" follows
directly.

(d) **Fixture A already asserts exactly that refusal — and it
passed on Windows.** `BrokerSessionsDriverCases.mqh:96` (Tuesday
finalized on the Wednesday Pump, `Sequence()==2`), `:98`
(`broker_driver_ninth_session_finalize_refused`: Thursday Pump
refuses, `Sequence()==2`, `ActiveDay()==wednesday`), `:99`
(diagnostic `"trade index=8 present"`). None of these names is
in the ROUND19 failed list, so the Wednesday refusal is observed
Windows behaviour, not a hypothesis.

(e) **Original Fixture H demanded the opposite on the same data.**
Corroborated independently of the implementer report: the
ROUND13 Task 3 report describes Fixture H as 12 asserts, magic
`9787`, with a Wednesday record expected
(`tick_count==1`, `tick_first==Wednesday`) after a Wednesday
finalization — the two ROUND19 failed names. Step (c) makes the
Thursday Pump refuse instead, so the first assert fails on the
refusal and the second fails as its direct consequence (there is
no Wednesday record to match). One cause, two failed asserts —
not two independent bugs, and not a weekday, DST, or calendar
defect: `AZBrokerServerDay` (`BrokerSessions.mqh:87-96`) uses
broker-local `TimeToStruct` `day_of_week` with no DST/GMT
conversion on this path; Tuesday `weekday==2` is asserted at
`BrokerSessionsCases.mqh:36`; and the calendar check confirms
2026-02-16 is a Monday, 2026-02-17 a Tuesday, 2026-02-18 a
Wednesday, 2026-02-19 a Thursday. The timing floors in
`AppendDay` (`BrokerSessions.mqh:309-322`: captured ≥
day+82800, ≥ session ends) are never reached, because
`CollectDiag` fails first — so the Thursday+3600 capture offset
is irrelevant to the failure, as the report states.

## 2. The key judgment — SHIFT vs REDUCE: shifting is correct

**Adjudication: the implementer's shift (Fixture H counted /
next-day pair moved one day earlier, to Monday/Tuesday, with the
Wednesday refusal retained as a new assert) is the correct fix.
Reducing the Wednesday bootstrap count would be the wrong fix
in this lane. No meaningful mechanism coverage is lost by
shifting.**

Why the 9-session Wednesday bootstrap is intent, not accident:

- The header comment frames Wednesday-nine explicitly as "the
  9th session refusal" (`BrokerSessionsDriverCases.mqh:9-12`).
- Two deliberate, passing bound tests depend on it: the writer
  probe `broker_session_ninth_window_refused`
  (`BrokerSessionsCases.mqh:39`) and Fixture A's
  `broker_driver_ninth_session_finalize_refused`
  (`BrokerSessionsDriverCases.mqh:98`). Reducing Wednesday to
  ≤ 8 sessions would break both.
- The bootstrap itself is not code in this tree: no file here
  provisions custom-symbol sessions (the tests read them through
  the MT5 `SymbolInfoSessionTrade/Quote` API); the sessions are
  configured in the private demo. There is nothing in-tree to
  "reduce" without destroying the bound coverage the lane exists
  to exercise.

Why shifting loses no mechanism coverage:

- The product has no weekday-specific branch. The weekday only
  selects which session table `AZBrokerSessionQuery` reads and
  identifies the record day; `FinalizeActive`, `CollectDiag`,
  `AppendDay`, `SampleQuote`, and the writer's timing/quote-age
  checks are weekday-agnostic. Tuesday finalization therefore
  exercises the *identical* code path Wednesday finalization
  would have.
- The renamed asserts exercise the *same* mechanisms with the
  *same* shapes, not easier substitutes, verified assert by
  assert in the new Fixture H (`BrokerSessionsDriverCases.mqh:269-311`):
  pre-day fresh quote excluded by day membership (server
  `monday+5`, quote `monday-1`, 6 s old, `AZQuoteValid`-passing
  per `Broker.mqh:61-64`, age ≤ 15 s — exactly the ROUND13
  shape, which used a 6 s-old pre-day quote); exact day-start
  quote (`monday+10` / `monday`); exact-15 s quote (`monday+3615`
  / `monday+3600`, age 15); 16 s quote ignored (`monday+3631` /
  `monday+3615`, age 16); rollover excluding the next-day quote
  from the prior day (`tuesday+5` / `tuesday`, `Sequence()==1`,
  `ActiveDay()==tuesday`); Tuesday finalization at
  `wednesday+3600 == tuesday+90000`, clearing the day+82800
  floor and any canonical session end (≤ day+90000) exactly as
  the original Thursday offset did; Monday record `tick_count:2`,
  first `monday`, last `monday+3600` (`:303`); Tuesday record
  `tick_count:1`, first and last `tuesday` (`:304`). All quote
  epochs strictly increase (`monday-1`, `monday`,
  `monday+3600`, `monday+3615`, `tuesday`), so no writer
  backward-tick refusal can mask a counting verdict. The
  Tuesday-record assert additionally checks `tick_last_server`
  (a strengthening inside the same single assert, not an extra
  assert — consistent with the ROUND13 description, which lists
  only `tick_first` for the old Wednesday record).
- The only combination shifting "loses" is "a Wednesday record
  successfully persisted" — which was never attainable in this
  lane (the original asserts failed precisely because of it) and
  is not a distinct mechanism. The Wednesday quote is still
  sampled in the new fixture: the `wednesday+3600` Pump begins
  Wednesday and samples a Wednesday quote in memory; it is then
  correctly never persisted because the `thursday+3600` Pump
  refuses. The genuinely new coverage a reduce-based fix would
  have needed — a second lane/symbol with ≤ 8 Wednesday
  sessions — is not available in this tree and would test no new
  product logic.
- The report's §6 limitation understates its own evidence in
  the conservative direction: Tuesday's session shape is not
  merely inferred from the header comment. Tuesday
  finalization *already passed on Windows* twice — in original
  Fixture H (its Tuesday-finalization step is absent from the
  ROUND19 failed list) and in Fixture I
  (`BrokerSessionsDriverCases.mqh:330-334`: Monday finalized on
  the Tuesday Pump, Tuesday finalized on the Wednesday Pump,
  Wednesday begun but never finalized). Tuesday carrying ≤ 8
  sessions of each kind is therefore observed behaviour, not an
  assumption. This strengthens, not weakens, the shifted
  fixture's prospects on Windows rerun.

## 3. Refusal retention — VERIFIED, no assert hidden

Old vs new Fixture H assert names, one by one (old list from
the ROUND13 report's 12-assert description plus the ROUND19
failed names; new list from `BrokerSessionsDriverCases.mqh:269-311`):

- Unchanged (9): `g3_boundary_fixture_owned`,
  `g3_boundary_fixture_receipt`, `g3_boundary_observe_started`,
  `g3_boundary_configured`, `g3_pre_day_fresh_quote_uncounted`,
  `g3_exact_day_start_quote_counted`,
  `g3_exact_fifteen_second_quote_counted`,
  `g3_sixteen_second_quote_ignored`,
  `g3_rollover_excludes_next_day_quote_from_prior_day`
  (dates shifted Monday/Tuesday, names and mechanisms unchanged).
- Renamed (3): `g3_wednesday_finalized` →
  `g3_tuesday_finalized`; `g3_tuesday_ticks_exact_boundaries_only`
  → `g3_monday_ticks_exact_boundaries_only`;
  `g3_wednesday_quote_counted_for_wednesday_only` →
  `g3_tuesday_quote_counted_for_tuesday_only`.
- New (1): `g3_wednesday_finalize_still_bound_refused`
  (`:311`).

9 + 3 + 1 = 13, matching the literal count in §4. No assert was
deleted or renamed to hide a failure: the two failed names are
gone because their demand contradicted Fixture A, and they are
replaced by passing equivalents *plus* an explicit refusal
assert, with the reason stated in the new Fixture H head comment
(`:248-266`).

The new refusal assert genuinely asserts the bound refusal on
the same path and is not vacuous: `!driver.Pump(...) &&
driver.Sequence()==2 && driver.ActiveDay()==wednesday` at
`:311`, reached after the `wednesday+3600` Pump began Wednesday
and the `thursday+3600` Pump takes the day-advance branch into
`FinalizeActive` → `CollectDiag` → 9th-session bound failure.
It cannot pass via a clock failure (the `AZBrokerDriverAt`
clock proof is fresh, expires = epoch+600, as in Fixture A) or
an Observe gap (the fixture's Observe chain is continuous), and
`AppendDay` timing is never reached because `CollectDiag`
fails first. See Minor M1 for one optional strengthening.

## 4. Suites arithmetic — RECOMPUTED, CORRECT

Literal `AZAssert(` counts recomputed by grep in this tree:

- Writer `mt5/Tests/AZ03/BrokerSessionsCases.mqh`: **34**
  (unchanged).
- Driver `mt5/Tests/AZ03/BrokerSessionsDriverCases.mqh`: **99**
  (was 98; +1 is exactly the new refusal assert).
- Fixture H alone (lines 248-314): **13** asserts (was 12).
- 34 + 99 + 1 harness = **134**, matching
  `mt5/Tests/AZ03/suites.json` `broker_sessions` = **134**.
- Sum of all 22 suites in `suites.json` recomputed: **3719**
  (was 3718). Cross-checked against the ROUND20 Item 4 reviewed
  end state (total 3718, strategy 588, controller 338,
  clock_integration 96, services 372, clock_producer 85 — all
  unchanged in the current file); the *only* delta from that
  end state is broker_sessions 133 → 134 and total 3718 → 3719.
- Python count-pin test
  (`tests/test_az03_native_broker_driver.py:1159-1178`):
  asserts 134 (writer 34 + driver 99 + 1 harness) and asserts
  `suites.json` matches; docstring updated (77 pre-Task 3 + 22
  G3, including the ROUND20 retained refusal). No `133`
  remnant remains in that file.

One transparency note on the "+1 harness": no literal
`actual_native_version` assert exists in the broker files
themselves; the +1 is the pin test's long-standing counting
convention ("runs once per suite binary"). It is *not* new to
Item 5, and it is empirically consistent: the same convention
produced 133, which is exactly the case count Windows observed
in ROUND19. The Item 5 delta (+1 literal new assert) is exact
regardless of that convention.

## 5. Scope — CLEAN (within the limits of a git-less tree)

- No product file modified: `mt5/Include/AZ03/BrokerSessions.mqh`
  and `mt5/Include/AZ03/BrokerSessionsDriver.mqh` retain
  tree-construction timestamps (2026-10-31 07:40 UTC), while the
  three Item 5 files form a tight 20:40:50-59 edit cluster; the
  8-session bound text is intact at `BrokerSessions.mqh:107`,
  `:140`, and `:312`. No guard loosened.
- No DST/calendar conversion introduced or guessed anywhere in
  the diff: the only DST/GMT mention in the changed driver file
  is the Fixture H comment at `:264` stating no weekday/DST/
  calendar rule is involved; no conversion code was added.
- No Items 1–4 file touched by this item: `StrategyCases.mqh`
  (Item 4) carries a separate 20:36 edit timestamp, and
  `tests/test_az03_native_broker_sessions.py` retains its
  construction timestamp. The shared `suites.json` delta is
  accounted for in §4 above.
- Caveat (method, not suspicion): this tree has no `.git`
  metadata, so "untouched" rests on timestamps plus content
  checks, not on a diff. Nothing in the content checks
  contradicts the implementer's 3-file claim.

## 6. Focused re-run — VERIFIED

Run with `PYTHONPATH=src` in `~/workspace/az03/d4f497c/`:

- `tests/test_az03_native_broker_driver.py` alone: **61 passed,
  0 failed** — matches the claimed 61.
- Combined driver + adjacent broker_sessions run:
  **83 passed, 1 failed, 0 skipped, 0 errors** — matches the
  claimed 83 + 1 (61 driver + 22 sessions passed).
- The single failure is
  `tests/test_az03_native_broker_sessions.py::test_certify_observe_passed_broker_absent_is_pending_with_valid_manifest`
  (at `:602`), which asserts that
  `.tmp/az03-native-reference-final/manifest.json` exists.
  That `.tmp` path does not exist in this tree because `.tmp/`
  was excluded when the tree was constructed (per
  `continuation/round20-baseline-note.md` §2). It is genuinely
  pre-existing environmental: the failing test lives in the
  untouched sessions file, it reads only the contracts schema
  and the `.tmp` manifest, and none of this item's three changed
  files is on its path. Not a regression, and not fixed here
  (fabricating a reference manifest would violate the
  no-manufactured-receipts rule, as the implementer notes).
- Scoped Ruff on `tests/test_az03_native_broker_driver.py`:
  **all checks passed**.

## Findings

### Minor

- **M1 — New refusal assert omits the diagnostic conjunct
  (optional strengthening, not required).**
  Evidence: `BrokerSessionsDriverCases.mqh:311` checks Pump
  failure + `Sequence()==2` + `ActiveDay()==wednesday` but, unlike
  Fixture A's `:99`, does not check
  `StringFind(driver.Diagnostics(), "trade index=8 present")`.
  The assert is still non-vacuous (§3), and Fixture A covers the
  diagnostic, so this is not a gap in suite coverage.
  Required action: none for acceptance; optionally add the
  diagnostic conjunct to `:311` if a future edit touches
  Fixture H, to make it self-contained proof of the bound path.

- **M2 — Report §2 Fixture G precedent sentence is a partial
  description (report wording only, no code effect).**
  Evidence: the report says "Fixture G begins Monday and
  finalizes Monday on the Tuesday Pump." Fixture G
  (`BrokerSessionsDriverCases.mqh:204-247`) does finalize Monday
  on the Tuesday Pump (`broker_driver_no_quote_rollover`,
  `Sequence()==1`), but it *also* finalizes Tuesday on the
  Wednesday Pump (`broker_driver_quotes_finalized`,
  `Sequence()==2`). The sentence is true as far as it goes and
  the "proven pattern" conclusion stands — Fixture I
  (`:330-334`) matches the shifted Fixture H shape exactly.
  Required action: none for acceptance; optionally complete the
  sentence if the report is ever revised.

## What Windows must still do (unchanged from report §7)

Rerun `broker_sessions` on the changed closure and confirm:
(a) the shifted Fixture H asserts pass, including
`g3_tuesday_finalized`,
`g3_tuesday_quote_counted_for_tuesday_only`, and the new
`g3_wednesday_finalize_still_bound_refused`; (b) the suite
total is 134 with 0 unexpected failures; (c) Fixtures A and I
remain green. Until then, Item 5 is code-reviewed, not
Windows-accepted. No push, no Live, no EA attach, no migration
commit, and no Telegram send are authorized by this review.
