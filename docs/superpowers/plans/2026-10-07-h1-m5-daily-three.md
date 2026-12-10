# H1 structure, M5 IFVG and daily three-trade research

> Execution: native, continuing the user's existing research authorization.
> Required execution skill: executing-plans. Independent review: existing Sol;
> no GPT-6 Astra. No MT5 orders, production Pine/tier changes, push or merge.

**Goal:** Find a method keeping equity >=90% initial, 1% risk per entry, net
average >6R/month, >=3 entries on nearly every observed market day, full-position
gross TP>2R and defensive BE triggered by either of the two specified patterns.

**Architecture:** New versioned signal annotations use completed H1 structure and
multiple live M5 FVG zones. Separate opportunity-capacity measurement precedes
trade simulations. A new portfolio book handles aggregate floating risk, financing
and concurrent positions; the old one-position helpers and hash chains remain intact.

**Tech stack:** Python, pytest, existing Candle/SymbolSpec/Costs, SQLite read-only
input, JSON/JSONL, Plotly reports and existing dashboard.

**Spec:** `../specs/2026-10-07-h1-structure-m5-zone-risk-design.md`.

## Global constraints

- Fixed90%initial equity floor, including realized/floating P&L after costs.
- Accepted-entry planned risk <=1%current equity, costs included, lots rounded down.
- Strict net average R/month>6; gross full-position target>2, baseline2.25.
- BE only after a closed candle previously reached >1R and a liquidity rejection
  OR strong pullback into a known continuation FVG. No automatic threshold BE.
- No partialTP or automatic support-expiry/time cutoff exits. Trailing must have
  support and a valid region stop locking >2R gross; no stop widening.
- Six old stability thresholds advisory. Numerical goals and data confidence separate.
- Daily>=3 is the conservative full-pass definition. Also report exact fraction
  of days>=3, all deficient days, histogram, mean, longest deficient-day streak.
  Never invent a tolerance threshold for “nearly”; present near misses for review.
- Data2021-10-06T17:20Z to2026-10-06T17:20Z; immutable SQLite SHA256
  f828075dbb66584aa793c00d805988ddef4fbb0c44e43c58182745f202ade484.
- Historical spread and stress+2pricepoints spread/+1slippage each fill; commission0.
  Current swap/margin4% are disclosed historical proxies, research capital10k.
- Declare each study/configuration before outcomes. Reused history is retrospective.
- Existing `feature/nas100-research-core` checkout remains in place by prior ruling.

## Review focus

1. Right-side H1 pivot bars unavailable at early M5 decisions: no premature bias.
2. Multiple FVG zones invert together: preserve distinct zones but do not count
   same-time duplicates as three independent executable trades.
3. Market gaps and partial first/last days: preserve missing/partial flags and
   distinguish broker closures from verified continuous observations.
4. Multiple positions and same-bar exits: aggregate equity/fees/margin without
   double-counting floating losses; never use unclosed future profits for sizing.
5. Unbounded holding: financing reserve chosen at entry; actual charges and open
   positions remain in ledger, including beyond the reserve horizon.

## Stage 1: Contract, causal signals and opportunity capacity

### Task 1: Versioned daily goals

Files: create `src/indicators/daily_three_goals.py`, `tests/test_daily_three_goals.py`.
Interface: `evaluate(result: dict, daily_counts: dict[str,int], months: float,
target_r: float) -> dict`. Returns `numerical_goals`, `frequency`, `data_confidence`,
`advisory`; old acceptance/module unchanged.

- [ ] RED: [6,0,3] entries on three days averages3 but fails each-day minimum;
  fraction>=3 equals2/3 and zero-day remains. Exactly6R/month fails;6.0001 passes.

  Test `test_average_three_does_not_hide_empty_day`:
  `out = evaluate(account(total_r=360), {'a':6,'b':0,'c':3}, 60, 2.25)`;
  assert `out['frequency']['average']==3`, `out['frequency']['fraction_at_least_three']==2/3`,
  `out['frequency']['passed'] is False`. Fixture account has trade_count9,
  floorloss0, risk_budget_violations0, partial_profit_exits0, uncertainty0.
  `test_monthly_target_is_strict`: total_r360 fails,360.006 passes for60months.
- [ ] RED: floorloss10 passes,10.0001 fails; peakDD40 is diagnostic. Target2 fails,
  target2.25 passes. Uncertainty affects confidence, not numerical target arithmetic.
- [ ] RED: nonfinite months/R/floor, negative/noninteger counts, empty denominator,
  inconsistent trade count and risk/partial ledger violations reject input/pass.
- [ ] Implement interface; run `.venv/Scripts/python.exe -m pytest tests/test_daily_three_goals.py -q`.
- [ ] Commit tested module/tests without touching old declared gates.

### Task 2: H1 structure and multi-zone M5 annotations

Files: create `src/indicators/h1_m5_structure.py`, `tests/test_h1_m5_structure.py`.
Interface: frozen `SignalRule(h1_hours=8, zone_bars=30, sweep_bars=12,
sweep_required=False, entry_mode='inversion')`;
`scan(m5: list[Candle], h1: list[Candle], spec: SymbolSpec,
rule: SignalRule) -> dict` returning `setups`, `decisions`, `context_events`.
Each Setup carries `h1_structure`, `sweep`, `stop_regions` and their known_at/ID.

- [ ] RED: H1 pivot requires2rightclosedbars; BOS one tick beyond known level;
  protected opposite swing invalidation; TTL in elapsedUTC; futureH1 ignored.

  `test_h1_future_right_bars_cannot_license_m5_entry` builds a swing high at100
  whose second right bar closes12:00UTC. M5 inversion11:55 cannot use it; adding
  futureH1 leaves `scan(prefix_m5, extended_h1, spec, rule)` equal to prefix result.
  `test_multi_zone_inversions_keep_distinct_region_identity` asserts two independently
  created inverted zones keep two IDs and original known_at values.
- [ ] RED: multiple FVG zones retained; strict inverted-edge close; expiry6/12/30;
  two-sided sweep ambiguous; sweep level predates sweep open; gaps reset context.
- [ ] RED: no future displacement-origin candle; SL regions use farIFVGedge,
  actual swept wick and opposite origin candle within3bars with inversionbody>=.5ATR.
- [ ] RED: retest within3bars changes actual decision time and rechecks H1/sweep;
  no duplicate zone reuse and no counting simultaneous inversions as filled entries.
- [ ] Implement deterministic closed-bar reducer; test prefix equality on synthetic
  both-direction fixtures, future-price perturbation and expiry boundaries.
- [ ] Run target tests, commit and request existing Sol review.

### Task 3: Declared opportunity-capacity measurement

Files: create `scripts/run_h1_m5_capacity.py`; output
`reports/nas100/h1-m5-daily-three-capacity/`.
Interface: CLI reads frozen SQLite using read-only sqlite connection; writes
declaration/sourcehashes, annotations/events, perday capacity and `goal_review.json`.

- [ ] Declare3H1ages(4/8/24h)×3zoneages(6/12/30)×2sweeppolicies(required/record-only)
  ×2entrymodes(inversion/retest)=36configs. SweepTTL12bars; no body filter in
  broad baseline. M5 all observed weekday hours; compare00–16 diagnostics separately.
- [ ] Save expected calendar dates from coverage before scanning; retain zero days.
  Report both partial endpoints and complete interior dates, with holiday uncertainty.
- [ ] Save raw zone count, unique decision timestamps, unique executable-next-open
  opportunities, known-region counts by SL type and deficient days. Do not call
  any opportunity count executed funded frequency or infer profitability.
- [ ] Verify declaration hashes and synthetic CLI fixture, then run once on history.
  `test_capacity_includes_zero_days_and_same_time_duplicates` uses two inversions
  at one timestamp and a second observed day with no signals: rawcount2,
  uniqueexecutabledecisioncount1, dailycounts[1,0], no claim of two funded entries.
- [ ] Review capacity evidence before expanding into full accounts; if daily goal
  impossible under every current detector, redesign structure/entry explicitly,
  not an arbitrary oversized parameter grid or deletion of unfavorable days.

## Stage 2: New management and aggregate account book

### Task 4: Full-position episodes without arbitrary closing deadlines

Files: create `src/indicators/h1_m5_management.py`, `tests/test_h1_m5_management.py`.
Interface: `episode(setup, series, spec, costs, swap, *, target_r=2.25,
support_mode='none', trailing=False) -> dict`; returns open/closed path, costs,
management ledger, planned risk budget and reserve computed from7calendar days at
entry. No financing value based on future actual exit enters entry sizing.

- [ ] RED: target2 rejected,2.25 rounded outwards from actual entry; entire position
  exits, no partials. Old stop/TP processed before current-bar management.

  `test_actual_fill_target_and_full_position_exit`: longentry100.3,stop98,
  tick0.1,targetratio2.25 yields target105.5; `initial_gross_rr>2`, partial_fills[].
  `test_or_defense_requires_prior_closed_one_r` verifies liquidity-only and
  FVG-pullback-only each armBE; neither pattern alone before prior>1R does.
- [ ] RED: >1R by closed candle alone never BE; liquidity rejection OR strong
  opposing>=.5ATR return into already-known post-entry FVG arms next-barBE.
- [ ] RED: supported extension4R; no support-expiry/time exit. Trailing only known
  region locking>2R gross. Gapstop adverse fill and SL-first ambiguousOHLC remain.
- [ ] RED: position remains open at data end, swap continues after7-day reserve;
  missing-data confidence preserved, no disappearance or forced profitable close.
- [ ] Implement and commit after target tests.

### Task 5: Aggregate floating risk and funded floor

Files: create `src/indicators/h1_m5_account.py`, `tests/test_h1_m5_account.py`.
Interface: `simulate(setups, series, spec, costs, swap, *, target_r=2.25,
stop_mode='ifvg', maximum_positions=1, support_mode='none', trailing=False,
initial_equity=10000, margin_rate=.04) -> dict`.
Owns chronological bar book, full position ledgers, simultaneous equity extrema,
entry/rejection decisions, open positions and realized/unrealized result totals.

- [ ] RED: realized and floatingP&L sum to equity; current mark-to-stop additional
  loss not counted twice. Expectedstop risk + new1%budget respects fixedfloor;
  skip if unaffordable, never reduce accepted risk to manufacture daily frequency.

  `test_floor_admission_uses_remaining_loss_without_double_count`: initial10000,
  balance9400,floating-100 gives currentequity9300; remainingstoploss100 plus
  newrisk93 gives projected9107, not9007. After equity9100 with remainingloss100,
  additionalrisk91 would project8909 and must reject. `test_two_positions_share_floor`
  has individual safe-looking paths whose combined trough is8900: floorloss11%,
  numericalfloorfails. `test_future_close_never_funds_earlier_entry` perturbs a
  later TP and asserts earlier sizing/rejection decisions unchanged.
- [ ] RED: two overlapping positions' aggregate trough/margin, lot rounding/minimum,
  same-time duplicate-zone opportunities, causal event ordering, no futureclose sizing.
- [ ] RED: mixedlong/short conservativeOHLC bounds separately disclosed; costs at
  actual spread/slippage and rollover; openposition mark and uncertainty at end.
- [ ] Implement account book, run target+integration tests, existingSol review.
- [ ] Compare maximumpositions1/2/3 only using correct aggregate book; log total
  planned open risk (up to3%) and margin instead of summing independent accounts.

## Stage 3: Bounded experiments and report

### Task 6: Declared funded comparison and reporting

Files: create `scripts/run_h1_m5_daily_three_search.py`,
`scripts/build_h1_m5_daily_three_report.py`; output
`reports/nas100/h1-m5-daily-three/`. Capacity stage determines feasible source
families before account grid declaration; exact set/count frozen before fills.

- [ ] Begin full-positionTP2.25 controls, all three actual SL region anchors and
  concurrency1/2/3; skip unavailable anchors with recorded reason.
- [ ] Compare2.5/3grossTP, supported4R extension and regionaltrailing only after
  control results establish a promising signal/risk architecture. Preserve
  deterministic IDs and every candidate/cost path; no dedup by incompletefills.
- [ ] Report numericalfloor/risk/netmonthlygoal plus dailycoverage separately from
  data confidence/advisory meanR/quarters/years/bootstrap. Report everymonth,
  partial endpoints, annualR, deficitdays, zero days and outstanding positions.
- [ ] Evaluate both cost scenarios; no candidate promotion on retrospective rank
  alone. Whole-account causal audit and neighboring policy robustness required
  for a genuinely promising method; never claim unused holdout on viewed history.
- [ ] Verify report numeric/chart/link equality and desktop1440/mobile390 on dashboard.
  `test_report_uses_daily_histogram_and_strict_net_monthly_goal` checks summary
  rows against saved candidate/account/daily/monthly artifacts; shortfalldays
  remain visible even when average>=3 and advisory statistics are favorable.
- [ ] Update evidence/plan and commit; goal remains open until actual user criteria
  are met and verified. No orders or production Pine/tier changes.

## Plan review checkpoint

The user resolved frequency/grossTP/BE on07/10/2026. The plan applies these choices
with strict daily-pass reporting and continuous near-miss coverage. Native execution
is preserved. Research proposals include the causal H1 definition,
seven-day fee reserve and aggregate maximumpositions1/2/3; the plan does not
claim these implementation proposals were separately supplied by the user.

## Execution ledger

Ruling: the user's latest answers resolve the three explicitly blocking definitions
and authorize continuing the previously requested autonomous research. Execute
native without another permission loop; research proposals remain labeled as such
and no external orders/production changes occur. Cost if wrong: revise the research
definitions before accepting a candidate; preserve all old evidence.

Ruling: “nearlymandatory” is measured as daily coverage plus exact deficient-day
list; fullpass remains every eligible day>=3 until the user sets a tolerance.
Do not classify near misses as fail-only or hide them behind a hardpass label.

Ruling: use2.25gross baseline to satisfy the user's strict>2 clarification; retain
monthly strict>6net and fixed90%floor. BE OR follows the proposed priorclosed>1R
activation. Additional maximumpositions/7day reserve are research assumptions.

Pre-flight: Task2 annotations/known_at/regions feed Task3capacity and Task4management;
Task5 owns lots/aggregateequity; Task1 counters derive from Task5, not supplied by
an independent favorable-outcome filter. Stage1 does not claim funded entries.

Task1: complete;17new tests REDmissingmodule/stub thenGREEN; exit/openposition
regressions observed RED→GREEN. Targetedsuite21passed/Ruffclean.
New `daily_three_goals` preserves old hashed gates. Tests cover strictmonthly/gross
boundaries, zero-day counts, execution violations and separate confidence/advisory.
Tasks2–6 remain pending; no new-strategy backtest or candidate promotion yet.

Task1 review: existingSol checked1,000random arithmeticcases andold49hashes.
Importantfinding: mandatorypositivecashreturn was not among user numericalgoals.
Removedthatgate with observedRED→GREENregression; account_return_pct remains
visible. Negativecashreturn still prevents claiming an economicallyfeasible
method; numericalgoalpass is not promotion. Now18newtests/22targetedpassed.
