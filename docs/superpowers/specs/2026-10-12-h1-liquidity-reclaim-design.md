# H1 Liquidity Reclaim Context — Research Only

Hypothesis: an observed H1 failed liquidity auction can supply directional
context earlier than an H1 FVG first respect, while retaining M5 sweep/IFVG/OB
confirmation. This is a new context architecture, not fitted session thresholds.
User's continuous research authorization covers this isolated experiment.

## Frozen profiles

- AB01: completed six-H1-bar extrema reference, H1 sweep/reclaim context.
- AB02: confirmed H1 two-left/two-right pivot reference, same reclaim.
- AB03: AB02 plus completed H1 EMA20 slope and at least100 observed H1 bars.
- AB04: AB02 plus NY cash source and actual executable entry windows.

H1 references must exist before the sweep candle opens. Six-bar extrema require
six contiguous completed H1 bars; earliest occurrence of an equal extremum owns
the physical ID, never an invented new token as the reference rolls. The earliest
token persists while that side's rolling extremum price stays equal, including
after its original candle leaves the six-bar window. A changed extremum price
starts a new physical token from the earliest current-window occurrence; every
gap clears the plateau cache. Pivots are
strict extrema confirmed after two right-hand bars; usable on the following H1
bar, expired when center age exceeds72 bars. Every first penetration of at least
one tick consumes that physical reference, including failed reclaim, weak body,
warmup and two-sided penetration. All penetrated pivots are consumed; newest
qualified pivot per side is chosen deterministically. A failed newer pivot does
not erase an older qualified same-bar candidate. Both sides penetrated in one
bar cancel context, whether or not either rejection is strong.

Qualified reclaim: close at least one tick inside swept reference; body in
reclaim direction at least .25 prior14 completed H1 TR mean; close in favorable
half of full candle range. Context protects adverse sweep candle extreme, has
24 elapsed hours inclusive from reclaim close; strict distal close break or
older age invalidates. A later qualified reclaim replaces it. A single weak
penetration does not replace still-valid context. Unknown observed gaps clear
context/ATR; third recurring gap signature may retain context/ATR, but every
gap clears references and six-bar readiness. No current-bar pivot usable by
itself. H1 EMA20 optional classification uses exactly reviewed original timeline.

Completed H1 context bridge is unchanged AA causal bridge: consume at H1/M5
close, require current completed hour and fresh H1 observation after M5 gap.
M5 source logic unchanged S04 IFVG/OB; annotation uses original physical zone
bound clocks. Regional SL union includes source/origin/sweep plus every observed
sweep-to-confirmation OHLC, buffer max(tick,.25 original M5 priorATR). Neither H1
context replacement nor new M5 rejection refreshes source-bound clocks.

## Fixed account and validation

TP always2.25R; no extension/partial/time/trailing exits. BE only original fixed
manager: separate earlier executable completed close strictly>1R plus known
six-bar liquidity sweep and confirmed rejection, applied from next open.
Monthly10000 reset,9000 admission floor,1% planned risk,max6 positions,4% margin,
base modeled spread/fill costs/financing. One actual fill per full risk region;
overlap unlock requires both original extrema formed after prior actual fill.
Live overlap blocked either direction. Original S04/Pine/account/database frozen.

Use only hash-bound recent Dec2024 warmup,Jan2025–Sep2026 full21 months and partial
Oct separately. Fresh read-only integrity diagnostic,69 native hash checks and
prior M1 consistency evidence; retain40M5/958H1 quality flags. No price patch,
stress runs, independent-market-truth or untouched-holdout claim. Predeclare
before account run. Independent raw H1 context reconstruction; disclosed shared
M5 scanner; exact sources/journals/accounts/BE/risk/exports and original control.
No rerunning completed accounts. Compare all joint goals without relaxing them.
