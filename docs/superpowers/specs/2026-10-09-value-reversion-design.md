# Completed stretch and value reversion research

The user explicitly continued the active research goal. Last turn was progress:
four observed-minute pullback profiles and two controls were simulated,132monthly
cycles/6759entries, none qualified. Actual account review is being finished.
Do not relabel these failures or lower the joint qualification criteria.

Hypothesis: a confirmed reversal after an unusually distant close from recent
value can offer a different edge from trend-gap continuation. Value is the
arithmetic mean of20contiguous previous M5closes, not volume or an estimated VWAP.
The stretch is a completed close at least two population standard deviations
away from that known mean. Both value and14bar priorATR freeze at stretch close.
No current/future close enters its reference distribution.

One opportunity per stretch episode. Over the next one to three contiguous bars,
require a reversal body>=0.25frozenATR and close beyond the previous bar's extreme
by at least one tick. Complete stretch-through-confirmation low/high interval is
the stop structure; buffer=max(tick,0.25frozenATR). Evidence tokens are actual
forming candles of the protected extreme and the previous broken candle extreme,
not claimed pivots. If any subsequent confirmation-window bar's high/low reaches
frozen value before its close, no setup; the attempt is consumed until close reset.
After signal or timeout, that episode stays locked until a completed close reaches
frozen value. A new stretch must begin on a later bar; no same-bar reset/reentry.
Native M5 gaps clear source state and require contiguous20bar reference warmup.

Predeclared four profiles, both directions unless stated:

- Q01: all observed weekdays, TP1.5R.
- Q02: all observed weekdays, TP2.25R.
- Q03: Q01 source/entry restricted to actual09:30–16:00America/New_York cash
  clock; no synthetic session-end exit. Prices preceding cash open may establish
  the known20bar reference. New entry must be strictly before16:00. Cash close
  does not erase an unresolved episode; value reset/expiry still observe later bars.
- Q04: Q01 long only.

Actual next contiguous M5open entry must have enough space to frozen value for
the entire rounded gross TP. Evaluate this using executable entry quote and
protected SL before admission, not hindsight. First failed attempt is terminal.
Source close may also reject inadequate reference room, but no source is silently
removed by looking at the nextopen. Fixed TP; no moving mean target or time exits.
Original prior-close>1R+liquidity rejection BE retained, based on actual M5fill.

Actual consumed full structural risk intervals remain locked after exit. Require
new stretch evidence and new actual forming structure tokens after prior fill
to unlock overlap; live overlap either direction always rejected. Source episode
reset alone is not sufficient to evade ledger. Monthly ledger/reset consistent
with previous studies; planned1%entryequity risk,10000monthlyreset,9000floor
admission,max6positions,4%margin,lotsteps preserved. No new stressprofit study.

Use frozenrecentcache with fresh readonly integrity check and69nativehashchecks.
Keep40M5/958H1flags and conservative quality exposure. Same-provider minute
reconciliation is not independent market validation. History reused repeatedly;
no untouched holdout and no2021–2022optimization. OriginalS04/Pine unchanged.

Tests first: mirrored stretch distribution/body/break/completeSL, prefixcausality,
episode lock after signal/expiry, missing-bar reset, cash/DSTclock, actualopen
room gate and targetrounding. Isolated account fork from reviewed modest-target
engine, no mutation of old engines. Exact S04 control reproduced. All source
dispositions and actualmonthlyaccounts retained; independent audit before any
promotion. Compare profit/netwins/consistency/frequency with originalS04.
