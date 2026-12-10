# Early sweep reversal without an H1 admission requirement

Continues the explicitly reopened research objective. V04 raises observed net
win rate but is too sparse; other H1 trend sweep/hold sources have low edge.
Hypothesis: confirmed M5 liquidity false-break and same-bar displacement reclaim
of the previous candle extreme captures earlier local reversal, while a modest
target may increase net wins enough to retain account profit after base costs.
This is a new falsifiable source/exit combination, not a performance promise.

Keep all prior selected files/engines/cache unchanged, risk1%, monthly10000reset,
9000floor admission, base spread/financing only, next contiguous open entry.
Use recent checked data and all quality flags, no independent-price or untouched
holdout claims. Fresh read-only integrity and native artifact hash checks.

Prior confirmed strict two-wing M5 pivot levels expire72bars after their forming
candle; a first tick penetration consumes each pivot even if entry fails.
Two-sided penetration consumes both directions and rejects the candle.
Long: sweep below low, close above level, body>=0.5 prior14ATR, close beyond
prior M5 candle high by>=tick; mirror short. Entry only at next open. Original
SL full previous-candle plus sweep-candle interval, buffer0.25 frozen ATR.
New structure records prior candle high/low broken and sweep extreme protected,
with real observed formation clocks. It does not claim confirmed sweep pivots.
Strict existing ledger prohibits live overlap; after exit overlapping reuse needs
both extrema formed after the prior fill and a new consumed pivot evidence ID.

E04 uses the previously declared V sweep/hold source, with H1 admission removed:
sweep reclaim directional0.25ATR;1–3 later bars hold sweep extreme by wick and
close beyond its opposite edge with body0.25 frozenATR; SL full sweep/hold leg.

Predeclared profiles:

- E01: early reversal both sides, TP1.5R.
- E02: early reversal long only, TP1.5R.
- E03: early reversal long only, TP2.25R.
- E04: sweep/hold both sides without H1, TP1.5R.

All retain BE rules, modeled spread, fees, financing, lot rounding and floor.
Changing target must recalculate actual accounts; never multiply old PnL.
Generic research runner receives explicit profile targets; existing callers
retain original2.25R defaults and exact S04 baseline comparison.

Tests: mirrored early break, weak-body/prior-extreme rejection, first penetration
consumption, gap reset, two-sided rejection, no developing pivot use, prefix
stability, protected stop geometry and source reference target geometry.
Audit actual fills, independent code review, full tests, report selectors and
hash manifests. Qualification retains baseline profit and net wins, positive
months, improves empty days and volatility; no observed floor/risk/lock failures.
