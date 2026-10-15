# Completed sweep-and-hold reversal research

User reopened research until a qualifying strategy is found. Each region gets
one fill; reentry needs actual new structure even after exit. Preserve monthly
$10,000 reset, entry-equity risk 1%, $9,000 floor admission, base modeled costs
and financing. No automatic promotion, terminal activity or change to S04/Pine.

Hypothesis: a failed break of confirmed M5 liquidity followed by a completed
hold and close beyond the sweep candle extreme, aligned with completed H1,
captures reversal early enough to retain reward relative to a protected stop.
This differs from trend break/pullback and fixed opening-range breakout/fade.

Use strict two-wing confirmed M5 pivots, known before sweep bar opens. Pivot
expires after 72 observed contiguous bars and is consumed on first penetration
of at least one tick, including failed reclaims. Long sweeps below pivot low and
closes above it, bullish body >=0.25 prior14-bar ATR; mirror short. Simultaneous
high/low penetration consumes levels and rejects all new reversals that candle.
Last qualifying pivot per side wins if several levels are hit; all dispositions
are recorded. Candidate formation requires H1 context aligned at sweep close.

The next one to three exact contiguous M5 bars must hold sweep low (long) or
high (short) by wick and eventually close beyond sweep high/low by at least
one tick, with body >=0.25 frozen sweep ATR. Breach of protected extreme,
gap, context change or expiry cancels, with no retry for that pivot. A new
sweep replaces pending evidence and records the replaced episode. Confirmation
must occur after formation; no same-bar fill. Entry at next contiguous open.

Stop protects union of the sweep candle and every bar through confirmation,
buffer max(tick,0.25 frozen sweep ATR). Target 2.25R; retain original BE manager,
spread, financing, sizing, max6, floor and margin chronology.

Region lock uses the fixed full reversal interval. Successful fill consumes
pivot evidence permanently for that monthly cycle; no duplicate attempt.
Reentry into overlap needs a newly completed reversal whose sweep high and
low both formed after the previous fill, plus fresh evidence and confirmation.
Those extrema are actual observed candle extrema, not claimed confirmed pivots.
Live overlap either direction remains forbidden. Existing campaign ledger
supports these real formation clocks; no account-engine change is required.

Four profiles, declared before research:

- V01: completed H1 EMA20 slope/close direction, both sides.
- V02: completed H1 EMA20/50 dual trend direction, both sides.
- V03: V01 plus sweep candle contains the latest completed H1 EMA20 price.
- V04: original respected H1 FVG context direction with its existing expiry.

Use recent checked cache with all 40 M5/958 H1 quality flags, fresh read-only
integrity diagnostic, hash-check 69 native files, reuse disclosed same-provider
M1 reconciliation. No untouched holdout or independent-market-price claim.
Compare all full 21 months Jan2025–Sep2026, partial October separate. Baseline
regenerated and required byte-exact account equality against original study.
Qualification retains baseline profit, net wins, positive months; reduces empty
days and monthly volatility, no observed floor/risk/region violations. Frequency
around50 remains research reference. Preserve all rejected sources and losses.

Tests before source code: mirrored confirmation/SL, future prefix stability,
known pivot timing, weak first penetration consumption, gap and invalidation,
expiry, EMA location and context modes, true formation clocks in region locks.
Actual account audits, code review and report verification precede any promotion.
