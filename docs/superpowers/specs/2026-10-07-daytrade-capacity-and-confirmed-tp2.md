# More daytrade capacity with confirmed TP2 entries

## Authorization and intent

The user permits raising daily capacity to 5–6 accepted trades, with roughly
1–2 per session and zero-trade days allowed. Preserve the prior minimum average
1/day; use average 1–6/day as the new acceptance range. Session counts are
diagnostic, not forced quotas. Preserve 1% current-account risk including costs,
net average >=3R/month (desired5), steady returns, fixed90%initial-equity floor
including realized and floating P&L, and defaultTP2. Support permits extension;
liquidity sweep/rejection permits BE. No automatic earlyBE, Astra, or orders.

The 1,332config supportedTP2 grid already runs under its immutable1–2/day
declaration. Finish and audit it unchanged. Reclassify all five dense studies
in separate artifacts at1–6/day; never rewrite original declarations or fills.

## Bounded next experiment

Hypothesis: waiting for a closed IFVG continuation/reclaim can reduce adverse
entries; broader hours and shorter declared holding times can retain enough
daytrade opportunities without arbitrary large targets or outcome-based exclusions.

Reuse verified original-context confirmation and supportedTP2 engines. Entry rules:
immediate control; progress0/0.25/0.5ATR within2bars; breakout0/0.1ATR within2bars;
pullback0/0.1ATR within3bars; IFVG-zone0/0.1ATR within3bars. Ten rules total.
Three structuralstop multipliers1/1.5/2, bodyfilters none/0.5/1ATR, and windows:
NYcash09:30–16, broad00–16, morning00–12. Both original and confirmed clocks
must be inside the declared window; weekday and observed-day membership are
known at decision time. Use all observed weekday dates with bars00–16 as the
common denominator, including dates with no accepted entries. Cash denominator
and endpoint exclusion remain diagnostics; do not delete holiday-like outcomes.

Hold maximum1/2/24hours, with fixed cutoff16NY for cash/broad or12NY for morning.
These are timing hypotheses declared before new outcomes, not inferred market
closure schedules. Gaps and financing reserve breaches still disqualify paths.

Four management routes: fixedTP2/noBE, plus breakout, continuationFVG, either.
Each conditional route uses lookback6, extendedTP4, lease12bars, trailing7bars
only afterclosedprofit>=2R, and defensive sweep/rejectionBE. Bothsupport types
remain separately comparable; do not choose management by future outcome.
Grid10entry×3stop×3body×3window×3hold×4routes=3,240configs.
Original score/tier/body/ATR frozen before confirmation. Stable sorting by actual
entry time before overlap; tie order is originalsource order. One funded position.

All paths evaluated at historicalspread and stress+2spread/+1slippagefill, initial10k,
margin4% and current swap proxies. Source immutable five-year cache and12,253
directIFVG annotations. Preserve existing hash chains; write source/current code
hashes and full grid before simulation. Initialtarget2R uses actual executed entry.

Every basic both-cost passer and every fullcombined passer gets stability.
Only fullcombined and stable paths receive realistic extrafriction/delay/block/
neighbor checks. Retrospective history is not fresh independent validation.

## Data identity and review

Do not deduplicate candidate risks using only old fill signatures. Nextstudy keeps
all proposed candidate accounts/trades; report pairedfillcount as such, not as
proof of identical floating paths. Supportedgrid reviewer checks metric invariance
within signature groups and flags collisions before claims. Separate Sol review
covers newfrequency bounds, confirmation permissions, holding/cutoffclock, actual
entry ordering, actioncausality, floor arithmetic and report interpretation.

No production Pine/tier changes, external actions, push or merge. Execute inline
under existing autonomous research authorization; review through existing Sol.
