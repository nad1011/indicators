# Cash-session observed mean pullback; fixed2.25R

New bounded hypothesis under ongoing research authorization: following a
directional first30minutes of NYcash, recovery from the observed session mean
may offer continuation entry with actual swing protection. Session mean is the
unweighted mean of completed M5 closes since09:30, not exchange VWAP; CFD tick
volume is not centralized market volume. Unlike U rolling EMA pullback, this
reference starts at a fixed cash anchor with frozen opening-auction direction;
unlike O openingrange break, entry requires a later pullback to observed value.

Rules frozen before results:
- NYweekday09:30..16:00 source and actualentry only. Require all six opening M5
  bars09:30..10:00 present/continuous; partial/missing opening denies session.
  Any intradayM5gap disables that cash session and cancels pending. ATR14 uses
  prior continuous M5 ranges, excluding currentbar; gap resets ATR/pivot state.
- At10:00, opening direction is sixthclose-firstopen>=.5 priorATR (long) or
  <=-.5 priorATR (short). Otherwise session neutral. Freeze direction; no
  reclassification after later outcomes. Mean includes only completed cash closes.
- After10:00, arm at a completed bar whose close is >=.5 priorATR beyond current
  session mean in opening direction AND mean moved strictly in that direction
  versus previous completed mean. Freeze this mean and priorATR for next attempt.
- Both last width2 high/low pivots must already be confirmed within cash session;
  protective pivot age<=12bars, opposite age<=72. Original forming indices/clocks
  never refresh through touch/hold. A pending attempt cannot be replaced.
  Pivots must be confirmed before the arm bar opens, with their full width2 wing
  within this cash session. Current confirmation cannot protect its own arm.
  Protective price must be strictly behind arm close; high must exceed low.
- First touch adverseprice<=frozenmean for long/>=for short in next1..6 bars
  consumes attempt. Close must be>=tick beyond frozenmean and directional
  body>=.25 frozenATR; no samebar arm/touch. Failed first touch, phase expiry,
  cashend/gap/contextloss cancels. Require a later completed awaybar to rearm.
  Terminal bars cannot rearm. Protective pivot wick penetration does not cancel;
  every such observed price belongs to the full SL union. No hidden retry rule.
- Y01 completed firsttouch recovery; Y02 Y01 matching completedH1EMA20 slope
  at arm and throughout pending (>=100observedhours/currentUTC-hour/latestgap);
  Y03 Y01longonly; Y04 firsttouch recovery then exactnextbar directionalbody>0
  and close>=tick beyond recoverybar favorableextreme. Failedhold consumes.
- Source occurs at completed recovery/hold; actualnextcontinuousM5open with
  basehistoricalspread/fillcost/financing. Actualentry must still be cash.
- SL full OHLC union from protective pivot's firstleftwing(index-2) through
  finalconfirmation plus both knownpivotprices, outward max(tick,.25 frozenATR).
  It is observed structure, neverrisk%. Fullunion is regional lock. Eventtokens
  are originalconfirmed high/low pivot formationclocks, not arm/touch/hold.
  Mean recovery is not an opposing pivot break; label it accurately.
- Oneactualfill perregion; overlap requires both originalpivots formedafter
  prioractualentry; liveoverlap blockedbothdirections. Fixed2.25R/account/BE
  unchanged: separatepriorclose>1R plus knownliquiditysweep/rejection, nextbarBE.
  Monthly10000/floor9000/risk1%/max6/margin4%, nootherexit/target/stressruns.

Freshread-only recentDBdiagnostic/69nativehashes, keep40M5/958H1flags/lineage.
Freeze source/decisions/contexts/implementations/accounts. ActualJan2025..Sep2026
21months plus separatepartialOctober; exactS04control. Prefix/mirrored/equality/
cashDST/gap/firstfailure/originaltokens tests, independent rawsource/account/
exportaudit + primaryrerun, browser/hashvalidation before publication.
Jointgoals unchanged: preserve S04profit/wins, >4accountR/month, median>=0,
>=14positivemonths, lowerdispersion/feweremptydays/about50actualentries/month.
Reused sameprovider history is exploratory, not untouchedholdout or venue truth.
OriginalPine/S04/databases/previousengines unchanged.
