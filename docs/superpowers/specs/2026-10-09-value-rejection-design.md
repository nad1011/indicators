# Early value-boundary rejection research

Previous turn was progress: Q source/account batch completed and independently
audited;36new profiles still fail. Q01 has44.68%netwins but only4.52entries/month
and0.584R/month.932timeouts/561source-room failures show that waiting for a later
prior-candle extreme break often loses available room. Original S04 remains exact.

Hypothesis: an observed rejection wick that sweeps a known volatility boundary
and closes back inside it can confirm reversal earlier, preserving room towards
recent value. This is a separate structure hypothesis, not a promise of edge.
Price value = mean20previous contiguous M5closes. Volatility = prior14simpleATR.
Boundary = value plus/minus2ATR, rounded longdown/shortup to tick. Mean/ATR
references use decimal input prices. Freeze all three before the first sweep bar opens;
no current bar enters the reference. Std/band parameters are not optimized.

First low below the long boundary or high above short boundary by>=tick opens
one episode. Two-sided penetration is ambiguous and consumes the opportunity.
Within that bar or the next two completed contiguous bars, require:
- long: bullishbody>=max(tick,0.1frozenATR), lowerwick>=2body, close in upper
  quarter of complete candle range, close>=frozenboundary+tick and close<mean;
- short: exact mirror (bearishbody,upperwick,lowerquarter,close<=boundary−tick).
Initial sweep extreme remains in complete sweep-to-confirmation SL interval;
buffer=max(tick,0.25frozenATR). Source close and actual nextopen executable quote
must each leave room for the full rounded fixed TP before frozen mean. A known
high/low reaching mean on a later confirmation candle consumes the opportunity;
on the initial sweep candle reject such a touch too (conservative chronology).
First completed rejection consumes the source attempt even if room or account
admission fails. No later upgrade/retry on the same episode.

An episode can reset by a later completed close reaching frozen mean. Otherwise
require at least20new completed bars after episode start and close crossing that
bar's prior20close mean in reversal direction, with the20bar reference beginning
strictly after the last confirmation/attempt clock. This creates a new observable
value regime; it does not discard the persistent filled-region ledger. A reset
bar itself cannot start a new episode. Missing nativeM5 intervals clear source
state and warmup; no prices inferred. Cash close alone never resets an episode.

Only first actual new rejection structure in a region may fill. Both actual
forming extreme-candle tokens must follow earlier actual entry to unlock a
consumed overlapping full risk interval; live overlap either direction blocked.
Reference regime refresh alone cannot evade this ledger. Monthly research ledger
resets as in prior studies; do not claim a single continuous multi-month account.

Four profiles declared before results:
- W01: both directions, all observed weekdays,TP1.5R.
- W02: W01 TP2.25R.
- W03: W01 source/entry during actual09:30–16:00America/New_York cash clock.
  No artificial session-end exit; continuing episode locks observed outside cash.
- W04: W01 long only.

Reuse reviewed isolated value_reversion_account without mutation: actualopen
mean-room gate,1%entryequity risk,10000monthlyreset,9000flooradmission,max6positions,
4%margin,lotsteps,basehistoricalspreadfloor1.52 and original liquidityBE. No target
extensions/trailing/partials, no stressprofit or terminal/order operation. New
fixed source fields satisfy its contract. Original S04 control reproduced exactly.

Fresh read-only recent-cache integrity and69nativehashchecks; all40M5/958H1flags
and quality exposure retained. Same-provider resolution consistency, not external
market truth. History repeatedly reused; no untouched holdout and no2021–2022data.

RED/GREEN tests: mirrored rejection/prior-reference/wholeSL, samebarandlater
confirmation, wick/body/closelocation/knownmean touch, room consumption/no retry,
episode20barrefresh/strictpostattemptclocks/gap/cash/DST, prefix and actualquote
account. All sources/dispositions/monthlyaccounts/snapshots retained. Independent
review of actual outputs before qualification. Full user criteria unchanged.
