# Known pivot wick rejection, fixed 2.25R

Bounded extension within the existing research source/account workflow, under
the user's continuous research authorization. G confirmed midpoint retest failed
frequency and wins. V04 later sweep/hold had 40.789% net wins but only 3.62 entries
per month; E03 immediate entry needed a prior candle extreme break. This study
tests an earlier close-confirmed wick rejection of a known pivot, without that
extra breakout or delayed retest. These previous results motivate a hypothesis,
not a fitted filter or an untouched validation sample.

Hypothesis: a substantial rejection wick at a previously confirmed M5 pivot can
identify a failed auction early enough to improve entry relative to protective
SL and fixed 2.25R. OHLC cannot prove institutional liquidity or stop clustering.

Freeze before outcomes:
- M5 pivot width2, confirmed before sweep open, maximum age72 bars. Gap clears
  pivot/ATR source state. Prior14 true-range mean excludes current candle.
- First penetration by at least one tick consumes every touched physical pivot,
  even if reclaim, shape, ATR, cash or H1 later reject. No retries. Select latest
  same-side pivot by formation index/ID; penetrating both sides rejects ambiguity.
- Sweep candle closes at least one tick back inside the selected level. Body is
  strictly in entry direction. Close in favorable outer quarter of candle range.
  Adverse wick is at least two times body AND at least .25 priorATR; equality
  accepted using Decimal. Do not require close through previous candle extreme.
- Entry only at the next continuous M5 open, modeled bid/ask, base spread/fill
  costs and financing. No samebar, intrabar wick or synthetic limit fills.
- SL union is the entire prior candle and sweep candle plus the known swept
  pivot price, then outward max(tick,.25 priorATR). These bars are actual
  structural protection, never a percentage stop. Risk1% only sizes lots.
- Structure evidence uses swept pivot's actual formation clock and sweep
  adverse extreme formation clock. Reclaim is not a new confirmed pivot or
  an opposing swing breakout. Campaign region equals full regional risk union.
  One actual fill per region; consumed overlaps require both forming extrema
  after prior actual entry. Live overlap blocked either direction.
- H01 no H1 filter; H02 completed H1 EMA20 slope; H03 original respected H1
  FVG; H04 H01 cash NY09:30–16 source and actual entry. H1 requires actual
  completed observation at least current UTC hourstart and latest M5 gapopen;
  slope100-hourwarmup, FVG known age<=24h. Context loss consumes the source.
- TP permanently2.25R; existing fixed liquidity manager unchanged. Separate
  earlier executable close>1R plus known6-bar liquidity sweep/rejection,
  oppositebody>=.25 sourceATR, BE from nextbar. No alternate target, extensions,
  partials, trailing or time exits. Monthly10000reset/floor9000/risk1%/max6/
  margin4%. Base historical spread only; no new stress-profit runs.

New isolated source, unchanged fixed account. Four predeclared profiles; S04
control exact. Fresh read-only recentDB diagnostic/native69 hashes; preserve
40M5/958H1 minute flags and H1 lineage. Jan2025–Sep2026 full21months, partial
October separate. Freeze implementation, source decisions and account streams.
Prefix tests with full future context, independent source/account/export audits.
Same-provider consistency and reused research history remain limitations.

Assess unchanged joint goals: meanmonthlyprofit>=S04 and>4accountR, netwins>=S04,
median>=0, positive months>=14/21, lower monthly standard deviation, fewer empty
days and roughly50actualentries/month. No observedfloor/plannedrisk/lock
violations. Frequency reference40–60 is descriptive, not a revised hard gate.
Original Pine/S04/databases and previous engines remain untouched.
