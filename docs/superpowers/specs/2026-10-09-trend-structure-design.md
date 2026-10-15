# H1 trend and protected M5 structure research

The structure/retest batch N01–N04 failed. Original H1 FVG context rejected
25,683 first six-bar range crosses; retest-only produced 4.24 entries/month.
This batch tests a structurally different H1 context rather than another FVG
parameter grid. It is explicitly new exploratory research, not S04 parity.

## Pre-outcome hypotheses and fixed rules

Persistent H1 trend may make fresh M5 swing breaks/pullbacks useful even without
an H1 FVG respect event. Pullback confirmation may improve price and avoid
chasing the displacement. No edge is assumed before account results.

H1 EMA20/EMA50 use only observed completed H1 closes, seeded with the first
observed close and warmed for100 observed hours. No bars are filled across
closures; EMA carries across actual gaps and remains a statistic of observed
bars, not a claim of continuity. Dual trend: long close>EMA20>EMA50 and EMA20
rising from its previous observed value; short mirrors. Slope trend omits only
the EMA20/EMA50 ordering condition. Require latest completed H1 at the M5
confirmation boundary, never developing H1. Retain all quality flags.

M5 structure reuses the predeclared two-wing pivot displacement events in the
structure campaign design. Both pivots already confirmed before break candle,
body>=0.5 prior14 ATR, close breaks pivot>=tick, support age<=12 M5 bars,
invalidates at adverse close and expires after12bars. No sweep/FVG requirement.

- T01: dual H1 trend, entry immediately after new M5 structure break close.
- T02: dual H1 trend, first later pullback/reclaim within12 bars. Wick retraces
  at least0.25 formation ATR from displacement close; same-direction candle
  body>=0.25 formation ATR and close>=tick beyond prior candle directional
  extreme. This is a completed close, followed by next continuous M5 open.
- T03: T02 with slope H1 trend.
- T04: T02 long only, declared in advance to test long equity-index drift.

Each structure event supplies at most one candidate. Confirmation is consumed
even if the account denies the trade; no repeated opportunistic retries.
Protected SL covers every completed bar from the protected pivot bar through
entry confirmation, plus both structural prices; buffer max(tick,0.25 break
ATR). Fixed campaign anchor is that whole original leg. Ledger from N-batch:
after exit, overlapping prices require both pivots formed after previous entry;
live overlaps across either direction always blocked, identical event consumed.

Execution/assessment unchanged: historical spread floor1.52, financing,
monthly10000 reset,1%equity risk,floor9000,max6,TP2.25R,earned liquidity BE,
no stress runs. Regenerate S04 as control; compare21 full months and partial
October separate. Retain profit>=8.389R/month, win>=37.561%, positive>=14/21,
median>=0, lower monthlyStd, fewer empty days, and violation-free regions/risk/
floor as comparison criteria. Around50entries/month remains a reference.
Report all sources/denials, actual accounts and quality exposures. History has
been reused, no untouched holdout or independent-price certification.
