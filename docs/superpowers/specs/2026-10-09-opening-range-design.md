# Fixed session opening-range research

Prior N/T/P batches failed. This changes structure architecture from recurring
M5 swing/FVG signals to one fixed first-session range and one source opportunity.
Hypothesis: directional order flow around a fresh session range may favor either
first confirmed expansion or failed expansion; retest may improve entry price.

Declare before outcomes:
- Three New York clock windows per observed weekday:03:00,09:30,14:00.03:00
  and14:00 are research proxies, not claims of actual exchange opening times.
  NY09:30 is cash-open clock. Use zoneinfo for DST, no inferred calendars/bars.
- Fixed range first three complete contiguous M5 bars (15minutes). Require all
  exact opens; incomplete range is rejected and recorded, never patched.
- Only act during90minutes from window start; take first qualifying source
  opportunity per window. An account denial cannot create retries.
- O01: close>=tick beyond fixed range; directional body>=0.5 prior14ATR.
  Next contiguous M5 open. No H1 filter.
- O02: O01 plus completed H1 slope-trend direction (existing100hour EMA warmup).
- O03: O01 first break, then first same-direction retest/reclaim within6M5bars;
  wick touches broken edge, close>=tick beyond edge, directional body>0. A close
  through the edge cancels, gap cancels; no later new break retry.
- O04: first failed break: wick>=tick beyond range extreme and close>=tick
  back inside it with opposite body>=0.25 priorATR. Fade, next open. Simultaneous
  two-sided range sweep rejected and consumed. No H1 filter.
- SL outside union of fixed range and all observed bars from range start to
  confirmation,buffer0.25ATR frozen at source break/rejection. One fill/range.
- Regional lock survives exit; overlapping region can be reused only if a new
  fully completed range has both extrema formed after previous fill and source
  confirmation is fresh. Never allow live overlapping regions in either direction.
  Range extrema are not pivots; ledger records their actual formation clocks.
- Same base costs,financing,monthly10000reset,1%entryequity,floor9000,max6,
  TP2.25R and earned liquidityBE. No target/stop tuning, stress or time exits.

Compare21fullmonths plus partialOctober, fresh S04 control, all source/account
denials and quality flags. Retain profit/win>=S04,positive>=14/21,median>=0,
lower dispersion,fewer empty days,zero observed floor/risk/campaign violations;
about50entries/month remains reference. No untouched holdout or certified feed.
