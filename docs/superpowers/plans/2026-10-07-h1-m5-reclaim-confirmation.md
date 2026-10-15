# H1/M5 reclaim confirmation implementation plan

Execution ruling on 2026-10-07: the user subsequently requested actual per-method
monthly account journals and fresh capital every month. The shadow-only stage
below was superseded by plans/2026-10-07-stop-risk-reclaim.md: 36 reclaim and
18 direct monthly account paths with separately versioned stop-risk sizing.
The causal generator was completed and reviewed; no method passed the objective.

> Use executing-plans inline, TDD and a fresh Sol review. User authorized autonomous
> method research. Do not request another approval for this bounded hypothesis.

**Goal:** Test whether observed IFVG rejection improves net expectancy and then
measure promising policies jointly against the funded account goals.

**Architecture:** Derive confirmed setups from the frozen H1/M5 source, retaining
parent IDs and original regions. Wait for completed M5 reclaim evidence; entry
is at the contiguous next open and uses the validated account engine with the
exit-bar margin overlay. Prior studies and helpers remain immutable.

**Constraints:** Initial equity floor90%; entry risk1% current equity including
costs; average net>6R/month; near-daily>=3 actual entries, all observed days kept.
Full-position grossTP2.25; no partialTP/timeexit; BE priorcompleted>1R then sweep
rejection OR strong continuation-FVG pullback. R/trade/year/quarter/confidence
thresholds advisory. No orders/Pine edits/push/merge. Never Astra.

## Declared hypothesis and rules

Immediate or market-on-touch entries may catch continuing adverse movement.
Require a completed rejection candle before entry:

- Follow original H1 direction, latest completed H1 at confirmation close and
  at next entry open; BOS age<=24h. Missing M5/H1 gaps cancel pending context.
- Retest uses bid bars (signal evidence, not an executable touch). Long low
  <=original zone_high; short high>=zone_low. This is structural confirmation,
  not an order or claim about ask touching a trigger.
- Reclaim close at least one tick above zone_high long / below zone_low short,
  plus a positive directional body. Touch/reclaim may occur same completed bar.
- Modes: reclaim; strong_reclaim (directional body>=0.5originalATR);
  sweep_reclaim (reclaim plus actual liquidity sweep/recovery in same candle
  of previous6 contiguous M5 candle extremes, price crossing>=one tick).
- Expiry6/12 M5 bars after original inversion. A prior touched bar can license
  a later reclaim before expiry, but a close >=one tick through the far edge
  in the wrong direction cancels; no arbitrary holding-time exit after entry.
- New pullback region accumulates adverse extremes from first retest through
  confirmation, known_at confirmationclose. Stops compare originalIFVG,
  originalorigin and pullback region, outward buffer max(tick,.05originalATR).
- Each confirmed Setup uses confirmationclose as inversion_time solely for
  executable next-open scheduling; original inversion remains parent metadata.
  No later-bar prices choose the region, stop, confirmation or Setup ID.
- One confirmed opportunity per clock, earliest parent inversion then stableID;
  no selection by future outcome. Invalid/missing next-open fills stay audited.
- Reclaim mode3 ×expiry2 ×stop3 ×cost2 =36 shadow paths. Only positive stress
  expectancy policies justify initial funded2/3position controls; negative
  diagnostics do not support account/monthly claims.
- H1/M5 evidence is not renamed TierA until actual chronological account
  outcomes verify that label's claimed meaning. No fitted win-label classification.

## Tasks

### 1. Causal confirmed setup generator

- [ ] Tests first: next-open chronology, long/short reflection, stale/opposite
  H1, no futureH1 licensing, exact tick/expiry, closedfar-edge failure, gaps,
  samebar versus later reclaim, actualsweep, cumulative regionalstop and
  future-price perturbation.
- [ ] Run tests expecting missingmodule RED; implement smallest causal scanner.
- [ ] Interface: ReclaimRule(mode,expiry_bars), confirmation(parent,series,
  ContextTimeline,spec,rule)->dict(status,setup,evidence).
- [ ] Preserve source helper hashes; targetedtests GREEN.

### 2. Declared36-path shadow run

- [ ] Predeclare SQLite/source/helper hashes, exact rules/window/dates/costs.
- [ ] Store every pending decision and confirmed Setup; next-open episodes
  use validated fullposition engine. Zero dates/endopens stay present.
- [ ] Aggregate expectancy and opportunity counts only; no accountR/month.
- [ ] Run all36 and independently audit arithmetic and chronology.

### 3. Funded measurement for promising hypotheses

- [ ] If stressedge positive, use confirmedsetups with margin-audited account
  engine, maximumpositions2/3. Compare TP2.25 fixed first; supportedextension/
  trailing only if account evidence warrants it. Same initialcapital/risk costs.
- [ ] Report averageR/month, accountfloorminimum, accepted dailycoverage and
  deficits, peakdrawdown diagnostic, realized/floating P&L and gate/advisory.
- [ ] If no positiveedge, preserve failedhypothesis evidence and choose a
  structurally different next question; do not manufacture a pass.

### 4. Verify and record

- [ ] Fresh gpt-6.1-sol review; reproduce material findings RED→GREEN.
- [ ] Fullsuite/changedRuff, sourcehashes, reportnumbers/links/mobile checks.
- [ ] Commit code/evidence on current research branch; objective stays active
  until actual full requirements have been proved.

## Review focus

Confirmations from stale or future H1 must not license earlier entries. Price
touch is bid-based observed evidence, not pending-order fill. Sweeps must use
prior contiguous candles. Cumulative pullback extrema must stop updating at
confirmation. Confirmation dedup cannot use eventual episode R. Same-clock
parent priority and missing final next-open must remain visible. Fixed equity
floor must include floating P&L when funded tests are eventually performed.
