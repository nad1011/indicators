# Pre-session range reclaim, immutable 2.25R

Continuous user research authorization; exploratory next structural hypothesis.
Z activity filtering failed joint profit/win/frequency goals. Generic pivots and
opening15minute fades have been tested. This experiment instead uses a frozen
one-hour range BEFORE each declared liquidity window, and protects the actual
sweep leg rather than the opposite edge of the entire reference box.
Hypothesis: failed penetration of an already-known pre-session range can mark
liquidity rejection at session transition, with enough room for fixed 2.25R.
No claim that CFD extrema represent observed orders or exchange liquidity.

Frozen rules before monetary outcomes:
- Windows start03:00,09:30,14:00 America/New_York on weekdays; each lasts90minutes.
  03:00/14:00 are research clock proxies, not claims about exchange opening.
  Range is exactly12 contiguous M5 bars in the60minutes BEFORE window start;
  all must end by start. No inferred slots; missing reference disables window.
  Extrema use first tied observation, with actual bar close as formation clock.
- First penetration of either frozen boundary by >=one tick consumes the whole
  window's opportunity, even if confirmation/context is weak. Two-sided
  penetration rejects. A first outward move can therefore consume a window
  without a trade. No upgrading later or account-denial retries.
- F01: samebar close reclaims boundary by >=tick and stays inside full reference
  range, body toward recovery >=.25 ATR of14 completed bars BEFORE sweep,
  close in favorable outer quarter of sweep candle. No fitted wick ratio.
- F02: same initial F01 reclaim must qualify, then EXACT next contiguous candle
  holds sweep extreme and reclaimed boundary at close, closes >=tick through
  prior sweep candle's favorable extreme, body>=.25 frozen ATR, close in
  favorable outer quarter. Failed hold consumes; no samebar transition.
- F03 F01 plus latest completed H1 EMA20 slope same direction, >=100 observed
  hours, current completed hour and completed observation after latest M5 gap.
- F04 F01 only09:30/14:00 windows and actual next entry withinNYcash09:30..16:00.
  Source window permits partial cash end? Both declared windows end before16:00.
  Fixed account separately checks actualcash. No session-close artificial exit.
- At sourcebar start, being pending forbids reseeding on that terminal bar.
  Intrawindow M5 gap cancels/disables window. Expiration is sourcebar close<=end;
  nextopen may equal end except cash check. Future bars/context cannot change
  earlier completed sources/journals. Every range/firsttouch/holdfailure journaled.
- SL beyond union of swept boundary and every OHLC from sweep through entry
  confirmation, with max(tick,.25 frozen priorATR), tick rounded away. Do not
  add unrelated opposite boundary. Sweep extreme may extend at F02hold and is
  included in SL, but initial sweep formation token stays original. Actual
  riskregion is widened by executable entry/SL in unchanged fixed account.
- Original boundary formation token and initial sweep extreme token must both
  be after prior actual entry to reuse overlapping riskregion; known-at is
  sourceconfirmation, not a fabricated new pivot. Live overlap blocked both
  directions. Evidence identity is physical window; one actualfill/window.
- Entry ONLY next contiguous M5 open after confirmation; TP ALWAYS2.25R after
  actualfill. Fixed BE requires separate earlier executable close strictly>1R
  and known sixbar liquidity sweep/rejection indicating return risk; nextbar
  effect. No target extension/partials/trailing/timeexits. Risk1% sizes lots.
- Base historical spread/fillcost/financing. Monthly10000reset/floor9000/max6/
  margin4%; no stress profit runs. Preserve originalS04/Pine/engines/database.

Recent-only DB hash5852c208c23200f7351c5926bae682348307c65046eaac1fc2ff58561cd823e9;
fresh read-only integrity and69nativefilehash checks. Keep40M5/958H1 flags and
recursive lineage. FullJan2025..Sep2026; partialOctseparate. All reused history,
same-provider resolution checks not independent venue truth; no newholdout.
Actualaccount/export/source independentaudit before publication.

Goals unchanged: preserveS04profit8.389R/wins37.561%, >4R/month, median>=0,
>=14/21positive, lowerdispersion/feweremptydays/about50 actualentries/month.
Do not lower criteria to choose a failed strategy. No Pine promotion otherwise.

Alternatives considered: another activity threshold would be outcome tuning;
fullbox SL repeats opening-range fade's large geometry. Selected causal
presessionboundary/sweepleg contrast isolates a new observed reference.
