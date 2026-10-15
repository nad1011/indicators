# Known pivot sweep, displacement break and first retest; fixed 2.25R

Bounded research extension under continuous user authorization. H wick rejection
improved day coverage but not net edge; many stops occurred early. Hypothesis:
after a known pivot is swept/reclaimed, displacement through the opposing known
pivot followed by its first successful retest may distinguish actual structural
recovery from a temporary rejection. Test a paired break-entry control to measure
whether the extra retest helps. This is not a claim about institutional orders.

Earlier V/E used sweep candle/prior candle extremes, T/P used trend/swing
sequences, N used six-bar ranges. Here the opposing pivot must be confirmed before
the sweep open; its identity is frozen through displacement and first retest.
No parameter fitting to H losing trades. History is reused; no untouched holdout.

Frozen rules:
- Width2 M5 pivots, known before sweep open, age<=72 bars from actual formation.
  Prior14 mean true range excludes current bar; original ATR is frozen at sweep.
  Any M5 gap clears pivot/ATR/pending state. All comparisons use Decimal.
- First >=tick penetration consumes every touched physical liquidity pivot,
  even when reclaim/context/warmup/selection fails or another campaign is busy.
  Two-sided penetration rejects. Latest same-side hit wins by index/ID.
- Sweep closes >=tick back inside its level; no wick/body shape requirement.
  Latest opposite unpenetrated confirmed pivot (age<=72, known before sweepopen)
  must exist, and its price must be above swept low for long/below high for short.
  Freeze both original pivot identities and formation clocks. One pending
  campaign; hits while it was pending at bar start cannot seed a new campaign.
- Within the next1..6 continuous bars, first close >=tick beyond frozen opposite
  pivot must have directional body>=.5 originalATR. A weak first closing break
  consumes the campaign. No samebar sweep/break/entry. Penetrating sweep adverse
  extreme by>=tick, context loss or expiry cancels. Exact extreme touch is allowed.
- Break entry profile emits at that completed displacement close. Retest profiles
  wait next1..6 bars. First adverse touch of broken pivot consumes the attempt;
  require close>=tick beyond it and directional body>=.25 originalATR. Failed
  touch cannot retry. Wick can cross broken pivot but cannot penetrate original
  sweep adverse extreme by>=tick. No samebar break/retest/entry.
- Entry at actual next continuous M5 open with base historical spread/fill costs
  and financing. Source is causal even without a next bar; account denies missing
  continuous entry. Cash source filters all active phases; actualentry checked too.
- SL full sweep-to-confirmation OHLC union plus both known pivot prices, outward
  max(tick,.25 originalATR), rounded outward. Full union is the regional lock.
  Structure tokens are ORIGINAL opposing and swept pivot formation clocks,
  never updated at sweep/break/retest. One actualfill per region; overlapping
  reentry needs both originals after prior actualentry; live overlap blocked
  either direction. SL is not derived from risk%; risk1% determines lot size.
- X01 sweep/displacement break entry; X02 X01 first retest entry; X03 X02 with
  completed H1EMA20 slope; X04 X02 cash NY09:30<=source/entry<16:00. X03 requires
  current completed observation>=current UTC-hourstart and latestM5gap,
  observed_hours>=100, matching slope throughout active sequence.
- Fixed TP2.25R and byte-identical fixed liquidity BE manager: separate prior
  executable close>1R, known6-bar liquidity sweep plus opposite rejection
  body>=.25 sourceATR and proposedBE behind current quote; effective nextbar.
  No other targets, extensions, partials, trailing or time exits.
- Monthly10000 reset, floor9000 admission, plannedrisk1%, max6, margin4%.
  No new stress-profit runs or account-rule changes. S04/Pine/databases unchanged.

Use recent checked DB only, fresh read-only integrity scan and hash checks for
69 native files; preserve40M5/958H1 missing-minute flags and lineage. Freeze
implementation/contexts/decisions/sources/accounts. Jan2025..Sep2026 full21months,
partialOctober separate. Independently reconstruct newsource and audit actual
fills, SL/TP/BE, locks, costs, arithmetic, floor/margin, exports and S04control.

Goals unchanged: profit>=S04 and>4accountR/month, netwins>=S04, median>=0,
positive months>=14/21, lower monthly dispersion, fewer emptydays and about50
actualentries/month. 40..60 reference is descriptive, not a new hard gate.
Any apparent success remains exploratory on reused same-provider data.
