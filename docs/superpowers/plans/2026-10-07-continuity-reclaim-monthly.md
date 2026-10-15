# Continuity H1 with confirmed reclaim and regional stops

Previous continuation made progress: monthly reset and average arithmetic
verified across 976 cycles; H06 median profit is negative despite a high mean.

Execution ruling: autonomous method research and continuation are already
authorized by the user. Implement inline in the existing research branch;
do not request another design approval, commit unrelated work or modify frozen
engines. This is a bounded composition of reviewed signal and account helpers.

## Hypothesis and fixed requirements

H1 continuity increased opportunity count but broad immediate entries remain
fragile after costs. Requiring a completed IFVG pullback/reclaim may improve
entry geometry under the revised H1 context. Compare direct entry, reclaim,
strong reclaim and sweep reclaim; expiry fixed at 12 bars. This expiry concerns
pending setup evidence only, never holding time after an entry.

Initial capital $10,000 resets each NY calendar month, floor $9,000 including
floating P&L. Risk 1% equity at entry, SL plus modeled fill costs; future financing
is charged when incurred, not reserved in sizing. No partial TP or time exits.
Full TP starts 2.25R gross; compare fixed TP with breakout-supported extension
to 4R. BE only after an earlier completed candle >1R followed by liquidity
rejection OR strong continuation-FVG pullback. No unsolicited early stops.
Preserve all observed weekdays and deficits against near-daily >=3 actual entries.
Net >6 initial-account R/month and consistent results remain the objective;
median/positive-month count are evidence, not replacement acceptance thresholds.
No fitted tiers or outcome-driven reassignment to Tier A.

16 methods: 4 entry modes x 2 regional lookbacks (6/12 completed M5 candles)
x 2 management modes (fixed / breakout-supported full TP extension).
32 account paths with recorded spread floored at 1.52 points and stress costs
(extra 2 spread points, adverse 1 point per fill). Floor is a sensitivity
assumption; financing/margin proxies retain existing limitations.

Use immutable SQLite and frozen continuity signals. Reclaim confirmation uses
latest completed H1, one tick beyond near edge, positive directional body;
strong requires >=0.5 original ATR body, sweep requires prior six contiguous
M5 extremes crossed >=one tick and recovered. Far-edge invalidation, missing
bars or stale/opposite H1 cancel pending context. Same-clock confirmation
selection uses earliest original inversion then stable ID, never future results.
Regional extrema stop is known at confirmation. Signals and original ATR remain
untouched; no fitted stop or spread rule. Terminal opens marked separately,
not closed or carried into the next independent account.

## Tasks

- [x] TDD: causal composition, cancellation reporting, same-clock selection
      by original signal time, future perturbation and no missing-next-open entry.
- [x] Implement adapter; targeted and full tests; changed-files Ruff.
- [x] Predeclare all code/source hashes and 32 paths, then run all monthly cycles.
- [x] Export each method's monthly/trade journals and simple shared HTML report.
      Add median monthly R and year means to summaries; retain mean realized
      and floating profit independently.
- [x] Audit all monthly balances, per-trade P&L, entry/stop/TP geometry and
      source hashes; verify report in browser. Fresh Sol review, never Astra.
- [x] Record objective failures honestly; keep goal active unless all original
      requirements are proved. Research uses reused history, no unused holdout.

## Review focus

No confirmation from future H1. No losing-parent removal before dedup. Missing
next opens remain audited and never filled. Swing stops use only completed
contiguous M5 candles. Original ATR drives management. BE chronology and full
TP >2R stay intact. Monthly risk/floor restart independently; floating losses,
gap fills, swaps, deficient days and breaches cannot be erased by reset or clipping.
