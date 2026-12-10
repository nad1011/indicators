# Regional stop and supported management comparison

Previous goal turn: progress. 54 independent monthly direct/reclaim paths were
completed and audited; no stress edge was found. Goal remains active.

Use backtest-expert and executing-plans inline; TDD, final Sol review, no Astra.
Keep user constraints: risk1%, 90% initial floor each fresh month, >6R/month,
near-daily >=3 fills, full TP>2R gross, no partial TP, defensive BE only after
earlier completed >1R plus sweep rejection OR strong FVG pullback.

Ruling: only114/11301 broad-source signals are beyond protected H1 at signal;
this diagnosis does not justify assuming a high-frequency gain from that filter.
Instead test structural stop geometry while keeping exactly the frozen entries.
Existing origin/sweep stops are absent on many otherwise valid entries. A known
regional union and a completed M5 swing region provide a structural SL to every
candidate without inventing future zones or loosening accountrisk/floor rules.

Hypothesis: original tiny FVG stops are vulnerable to normal pullbacks and
execution costs. Use the outermost known IFVG/sweep/origin price region or the
last6/12 contiguous completed M5 extremes; buffer .05/.25/.5 ATR known at entry.
Each stop stays behind an observed region, not at an arbitrary fixed tick loss.
Wider stops reduce lots with the same1%stop+fillcost sizing, while actual swap,
margin, gaps and costs remain fully counted. No TP partials or holding deadline.

- [x] Tests first: long/short union geometry, causal closed-bar lookbacks,
  missing-bar rejection, no future-region leakage, configurable buffer through
  the frozen initializer, and unchanged entry times/price signals.
- [x] Implement regional Setup transformation without modifying old sources or
  execution engines. Store selected components and actual original ATR/buffer.
- [x] Declare54 monthlyaccount paths:3sources ×3regional choices ×3buffers ×2costs,
  max3positions, TP2.25gross and existing conditionalBE.
- [x] Run all, export actualtrade journals and monthly statements; preserve zeros,
  deficits, margin/floor breaches, swap/gap riskovershoots and end-open marks.
- [x] If full comparison indicates useful edge, test supported extension/trailing
  on that structural family; do not choose a method solely from small-sampleR.
- [x] Audit rawfills/marks/regions, source/code hashes, review, tests/Ruff/browser.

Historical reuse remains exploratory. No TierA reassignment, orders/Pine/push/merge.

Completed 54 paths / 3,294 cycles / 194,643 trade records. Conditional extension
experiment not triggered: all stress means negative and no account >6R/month.
Results: ../2026-10-07-regional-stop-monthly-results.md. Goal remains active.
