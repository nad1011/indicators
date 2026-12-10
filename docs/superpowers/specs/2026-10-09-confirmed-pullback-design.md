# Confirmed trend-swing pullback research

T01–T04 reached useful frequency but not required profit/win/floor stability.
T03:51.76entries/month,32.44%net wins,1.31R/month,one observed floor breach.
This batch changes entry structure rather than optimizing EMA periods/TP.

Hypothesis: enter after a confirmed higher low following an already confirmed
higher high in a rising H1 trend (mirror lower high/lower low in falling trend).
Confirmation can give an earlier entry than waiting to break the latest swing.

Fixed rules before results:
- Same completed H1 EMA20/50 trend and100hour warmup as T-family.
- All M5 pivots have two wings. Need two confirmed support pivots with latest
  support>=tick higher for long (lower for short). The latest intervening opposing
  impulse pivot must form between the support pivots and its candle close must
  be>=tick beyond the previous opposing pivot's price in trend direction.
- Previous opposing/support pivots must have been confirmed before the impulse
  candle opens; impulse pivot must be confirmed before current support candle
  opens. This sequence proves an actual known swing break followed by a new
  protected pullback, without buying only after breaking its latest high.
- On the support pivot's two-wing confirmation candle, same-direction body
  >=0.25 prior14ATR and close>=tick beyond prior candle directional extreme.
  Each new support pivot gets one candidate attempt, not repeated retries.
- P01: dual H1 trend; pullback pivot wick touches observed M5 EMA20. M5 EMA
  carries across observed gaps with100observedbar warmup; pivots/ATR reset gaps.
- P02: dual H1 trend; omit only EMA20 touch.
- P03: slope H1 trend; require EMA20 touch.
- P04: P02 but require one additional next contiguous candle to hold support
  and close>=tick beyond original confirmation candle extreme with body>=0.25
  original ATR. No later retry if this exact next candle fails.
- SL covers complete pivot formation window (two bars before support center)
  through entry confirmation plus support pivot. Buffer0.25 original ATR.
  Fixed campaign region is that full leg. New structure token uses confirmed
  impulse and new support pivots, both formed after prior fill for overlap reuse.
  Both-direction live overlaps blocked; locks persist after exit. One fill/event.

Costs/risk/account identical to prior batch: base historical spread1.52floor,
financing,monthly10000reset,1%entryequity,floor9000,max6,TP2.25R,earned liquidity
BE. No stress, no period/stop/target search. Compare fresh original S04 and all
21fullmonths plus partialOctober, all denials/quality flags retained.
Required assessment retains profit and win>=S04,>=14positive months,median>=0,
lower monthly dispersion,fewer empty days and no observed floor/risk/campaign
violations. Approx50entry/month remains reference. No untouched holdout.
