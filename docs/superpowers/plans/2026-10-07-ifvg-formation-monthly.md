# IFVG formation strength monthly plan

> Implement inline with executing-plans; final independent requesting-code-review.
> User already authorized autonomous method experiments. Never Astra.

**Goal:** Test whether inverting a genuinely displaced opposing FVG improves
steady monthly profit without reducing 1% risk or the daily-entry objective.
**Architecture:** Add a pure frozen-parent formation selector; reuse the
verified selective-BE monthly account engine and journal. Archive prior runs.
**Spec:** Bounded in-chat design: compare opposing formation body/gap quality,
holding all H1, inversion, SL, account and management rules fixed.

Previous goal turn = verified progress: selective-BE study terminal exit 0,
36 paths / 2196 cycles / 148434 entries and six audits PASS. Best stress C05
mean +1.950934R, median -9.588773R, 13/59 positive, three floor cycles.
No live job inherited. Original goal active and unmet.

## Fixed requirements

NY monthly reset $10000, floating floor $9000; entry risk 1% current equity
including SL and modeled fill fees; no future financing reserve. Regional
SL behind six completed M5 extremes + .05 original inversion ATR. Full TP
2.25R gross, optional supported full TP4R after completed breakout close >1R.
BE only selected liquidity rejection, with a separate earlier completed
executable close >1R. No partial TP, holding deadline, reduced risk, outcome
tiers, removed zero days or discarded losing months. Nearly daily >=3 actual
entries and steady net >6R/month remain requirements. Max three positions.
Costs/database/frozen parents unchanged; retain financing/gap overshoots.
59 complete months determine means, all 61 windows/2026/terminal opens exported.

## Hypothesis and predeclared comparisons

Every policy retains directional inversion body >= .5 original inversion ATR.
Six entry policies: unchanged body control; opposing formation middle body
>= .5 or 1 pre-middle ATR; gap width >= .1 pre-middle ATR without requiring
body; combined body .5/gap .1; combined body 1/gap .2. Body is in the ORIGINAL
FVG direction, opposite the IFVG trade. Thresholds inclusive with Decimal.
Pre-middle ATR is mean of 14 true ranges with each preceding close, ending
before the middle candle. Formation through inversion must be contiguous;
FVG geometry/time must match the frozen parent exactly. No future bars,
current entry spread or outcomes enter selection. Same-clock IDs/order retained.
Six policies x fixed/supported management x two costs = 24 paths /1464 cycles.
Two control methods match C04/C05 public and raw at both costs (4 paths).

## Tasks

- [x] Write meaningful failing long/short formation tests: exact thresholds,
      wrong direction, geometry, 14 completed TR and previous close, gap,
      missing history, future perturbations and unchanged control.
- [x] Implement `FormationRule`, `evaluate` and `filter_source` in
      `src/indicators/ifvg_formation.py`; preserve input parents/order.
- [x] Add `scripts/run_ifvg_formation_monthly.py`, all parent decisions,
      hashes/run guard, raw monthly accounts, readable formation reasons,
      monthly/trade CSV and report. Full tests and scoped Ruff before run.
- [x] Declare once and run once; track exact live handle to terminal exit.
- [x] Audit all entry decisions/formation against SQLite, every raw trade,
      risk/SL/TP/management/P&L/reset/daily/CSV, exact controls and hashes.
- [x] Fresh Sol review and independent account/formation checks; desktop/mobile
      report with 2026/open filters and formation reasons. Document scope.
- [x] Results and averages; leave original goal active unless full requirements
      are actually proven. No orders/Pine/push/merge/unrelated commits.

## Review focus

Original FVG sign must oppose entry sign. ATR cannot include middle or third
candle. Geometry recorded in the parent must match the exact formation bars.
One-tick and ratio boundaries are inclusive; missing context rejects openly.
Control keeps prior evidence and raw economics unchanged. Positive means alone
cannot prove consistent profit or floor safety. Skill objective-reframe options
are deliberately unused because user requirements cannot be redefined.
