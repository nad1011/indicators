# Failed order block / breaker M5 research

Continuing authorized ICT research inline. Previous goal turn is progress:
completed audited CISD study, 75,937 entries, 762 tests; all 8 new stress
2025/2026 means negative. Goal remains actual net wins and reasonably
consistent positive monthly profits; no Astra, live orders, Pine, push/merge.

## Architecture and hypothesis

Compare failed-block reversal with successful-block continuation. A real
opposing candle before M5 displacement creates a candidate; a later close
through its far side changes polarity. A confirmed retest in the new
direction, supported by current completed H1, may avoid continuation entries
that repeatedly fail in 2025/2026. This is an explicit OHLC research proxy,
not a claim that institutional orders or every discretionary ICT rule are known.
Alternative session-liquidity reversal requires a separate session source;
additional CISD threshold tuning leaves the failing architecture intact.

Educational source already archived and SHA verified:
https://atas.net/blog/what-are-ict-order-blocks-and-breaker-blocks-in-trading/
HTML SHA 94614ad58b03b963a2b0ba1b36d65c3c09e65a2e7adc002ce7d99b9b70a90129.
Explains failed OB becoming opposite support/resistance and subsequent retest;
not profitability evidence. Reuse original archived body text, no refetch needed.

## Declared source before outcomes

- Completed M5 ATR14 uses 14 prior contiguous true ranges, Decimal. Gaps
  cancel both unbroken candidates and pending retests, clear ATR/sweeps/used.
- Candidate formation in either direction independently of H1: directional
  body >=.5 prior ATR; close >=1 tick beyond preceding 6 highs/lows with
  previous close at/adverse to level. Last strictly opposing candle in prior
  6 becomes block, full high/low frozen; doji is not opposing. One candidate
  per candle/direction per segment; used remains even after cancellation.
- Candidate lives through 24 later contiguous M5. First strict close through
  adverse block edge consumes candidate even if body/H1 rejects; no delayed
  retry of already failed OB. A crossing on bar24 allowed, bar25 rejected.
  Qualifying failure requires >=1 tick beyond edge, new directional body
  >=.5 prior ATR, and current-hour H1 snapshot aligned in reversed direction,
  with structure known 0–24h ago. Wick alone cannot flip.
- Failure freezes origin min/max from original block candle through failure,
  failure ATR, time, original formation evidence and new direction. No entry
  on failure bar. Retest on 1–12 later bars; near edge or midpoint. Adverse
  wick touches level, favorable directional close >=1tick past level, close
  better than failure close. Touch remembered. Cancel gap/stale/opposed H1,
  strict close through adverse full block edge, or expiry; bar12 valid.
- Recent sweep from prior6 known low/high; wick>=1tick then closes back,
  same-direction age<=12 at actual signal, advisory with absence recorded.
  Fresh two-sided sweep ambiguous; retain older legitimate sweep. No fake
  FVG/MSS: fvg_time=None, mss_time=None. Evidence specifies actual failed OB.
- SL outside block or full formation-through-failure origin +.05 failure
  ATR/min1tick, rounded outward. 2 retest levels x2 stops x2 TP =8new;
  2 exact J03/J04 controls,20paths/1220monthly cycles. Codes Q01..Q10.
- Unchanged audited account: NY monthly10000USD reset, floating floor9000;
  entry risk1%equity includes SL+fillfees, lots rounddown, no future swap
  reserve. Full TP2.25R gross; earned full4 only breakout+close>1R. BE only
  separate earlier close>1R then liquidity rejection. No partial/trailing/
  time exits. Max3 positions/protected same-direction additions unchanged.
- Same immutable database, spreadfloor1.52 assumption/base+stress,
  swap/margin proxies; 59fullmonths,2022/25=12,2026=9. Retain gaps/loss
  overshoots/floorbreaches/partialmonths/monthendopens/zero-deficientdays.
- Every trade entry/SL/TP/reasons/P&L/outcome and monthly money/2022/25/26.
  Net win, positive months, mean/median/dispersion. No fitted selectors;
  reused history is exploratory, not holdout. Goal >6R/month, near-daily
  >=3 actual entries, floor90% and monthly profit consistency stays unmet
  until proved. Audit correctness alone never establishes viability.

Self-review complete: source changes only; original account/H1/controls
immutable; exact thresholds/clock/lifetimes explicit. Continuing research
authorization permits inline execution without repeated approval requests.
