# Pullback entry: 24 shadow diagnostics

User goals remain unchanged: risk 1% current equity per entry; a fixed floor of
90% initial capital including floating P&L; net average strictly above 6R/month;
at least three filled trades on nearly every observed market day. Full-position
TP is above 2R before fees. BE needs a prior completed candle above 1R plus
liquidity rejection OR a strong continuation-FVG pullback. No partial TP or
holding deadline.

## Declared experiment

Twenty-four paths compare near-edge/midpoint entry, expiry after 6/12 M5 bars,
IFVG/sweep/displacement-origin stop regions, and historical/stress costs.
Same frozen H1/M5 source `e46be8e94644d9ecb4d803ab`; same five-year SQLite source.
All 1,301 observed NY weekday dates remain in the counts, including zero days
and partial endpoints. Gross full-position TP is 2.25R. This experiment tests
entry timing, with the previously validated BE rules and no target extension.

Trigger levels and stop regions are known at inversion. Execution is
market-on-touch with adverse slippage, not a strict broker limit order.
Latest completed H1 observations available at bar open license entry.
Unfilled orders cancel for gaps, stale/opposite H1, broken stops or expiry.
An order expiring on the final eligible data candle is recorded as expired.

## Results

Every path has negative mean net R; all 12 stress paths are negative.

| Stress comparison | SL | Entry | Wait | Mean net R/closed episode | Opportunities/day | Days ≥3 |
| --- | --- | --- | --- | --- | --- | --- |
| Least negative | Origin | Near edge | 6 bars | −0.09518 | 3.746 | 65.10% |
| Highest daily coverage | IFVG | Near edge | 12 bars | −0.16101 | 4.190 | 72.33% |

Least-negative stress path: `a8fbda28d31fa9cc0df79790`, 4,874 selected shadow
entries, 4,873 closed, one retained end-open, 39 uncertain. Highest-coverage
path: `db0f8f9f41793b9650176a94`.

These are overlapping independent episodes, not an account. Their summed R
cannot be presented as account R/month or cash return. Filled M5 interval
counts cannot establish that a funded account accepts three trades daily.
No funded expansion is justified by the negative edge in this timing study.

## Verification

Author audit checks all 24 summaries, 126,484 filled episodes across repeated
paths, and 6,455 BE updates. It independently reconstructs selection, daily
counts, budget/P&L arithmetic, H1/region chronology, bid/ask entry, fees, and
management evidence. Source and declared implementation hashes match.

Fresh reviewer explicitly selected `gpt-6.1-sol`, never Astra. Independent
artifact audit recomputed all 24 summary/selection results, all filled-episode
budget/P&L/financing arithmetic, and four full long/short episode replays.
No remaining material findings. The reviewer's expiry bookkeeping finding
was reproduced RED and fixed GREEN before source declaration and historical run.

Independent sensitivity gives first-bar TP to ambiguous closed episodes and
also tests favorable ordering when entry-bar SL and TP both touch. All paths
remain negative. Stress means with favorable ambiguous TP range from
−0.14425 to −0.09270R; doubletouch treatment changes no sign. Closed denominators
and end-open episodes remain fixed. This is descriptive sensitivity on reused
history, not fresh holdout evidence.

Browser verification passes desktop 1440 and mobile 390 widths, 24 rows,
29 links, dashboard selection, and no page errors.

Fourteen targeted tests pass, including causal fixed levels, ask/bid touches,
short slippage, open fills, both expiry boundaries, stale/opposite H1,
future-region rejection, entry-bar stop/TP ordering, and outcome-independent
deduplication. Full-suite verification is recorded in the progress ledger.
Final full suite: **326 passed in 11.35 seconds**. Ruff passes all seven changed
Python files. Browser verification was rerun after adding independent sensitivity.

Repository-wide Ruff reports eight pre-existing E501 errors in frozen study
scripts. Changed files are checked separately; frozen source files are left
untouched to preserve declarations.

## Explicit rulings and limits

- Market-on-touch preserves declared adverse slippage. These results do not
  describe true limit-order fills; those require separate execution testing.
- Intrabar fill time is an interval. A chronological order-aware book or ticks
  are necessary before account claims; passing these fills into an open-only
  book would misstate equity available at entry.
- One pending order per signal clock is selected by stable ID before outcomes.
  Filled intervals use open fills first, then earlier placement/ID. Unknown
  intrabar priority is a declared proxy, not broker scheduling. Wrong priority
  would change opportunity statistics; it cannot be promoted as funded frequency.
- Funded floor/monthly/frequency goals remain untested by these shadow paths.
  They must be measured jointly by an account simulation before selecting a method.
- Data were already used for research. Ranking cannot establish future profitability.

Deferred minor: the diagnostic console formatter does not handle a path with
zero closed episodes (`mean_net_r=None`). Every path in this declaration has
closed episodes; this does not affect the saved evidence or results.

## Artifacts

- `reports/nas100/h1-m5-pullback-entry/report.html`
- `declaration.json`, `scoreboard.json`, `arithmetic_audit.json`, `independent_audit.json`
- Per-path compressed full episodes and dashboard-readable JSON decisions.
- `browser_check.json`, desktop/mobile screenshots.

The strategy objective remains unachieved. No method is selected for funded trading.
