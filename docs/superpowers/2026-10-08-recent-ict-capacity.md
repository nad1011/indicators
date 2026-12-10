# Recent ICT source and account-capacity study

Previous goal turn: progress; whole recent native minute comparison/cache/source
rebuild now available and independently reviewed. Goal remains active/unmet.

User objective: improved actual net wins and stable positive monthly profits,
>6 account R/month, nearly daily at least3 actual entries; risk1% equity,
90% floating floor and independent monthly reset. Full target must exceed2R
before fees, no partial/time exit/artificial month-end exit, BE only after a
separate earlier quoted close>1R plus liquidity rejection. No2022 benchmark.

Hypothesis: source quality and restrictions on overlapping positions may explain
frequency/consistency tradeoffs. Compare physical setups and account admission
explicitly rather than repeatedly tuning outcome-dependent filters.

Inputs: new recent-only database5852c208c23200f7351c5926bae682348307c65046eaac1fc2ff58561cd823e9,
rebuilt source ff302083c76663a682f267587933f075f86ada6ef790982c1fb92001dbc47493.
Warmup December2024; account start2025-01-01 midnight NY (05UTC), end2026-10-06
17:20UTC.22 cycles/21 full months,2025has12/2026has9. Observed NY weekdays,
including zero and deficient days, always retained.

Three source rules, all declared before results:
1. Recent baseIFVG, no extra candle-strength filter. Regional SL=swing6.
2. Existing H1-body-aligned filter (also requires M5 body>=.5priorATR), same SL.
3. Existing ordinary FVG continuation: liquidity sweep on pullback, near-edge
touch followed by directional M5 reclaim; SL beyond whole pullback region.
This is a fresh recent-source/account reproduction, not a new untested scanner.

Four admission/capacity choices:
single maximum1; unrestricted maximum3; protected_same_direction maximum3;
unrestricted maximum6. Capacity is concurrent positions, not a daily trade quota.
Do not force a signal or change regional SL to manufacture required frequency.
Every candidate still passes current-equity1% sizing, minimumlot/margin and
account-floor admission. Six positions do not authorize risking>1%perposition.

Two target behaviors: full2.25R; full2.25R with earned full4R extension after
quoted close>1R and completed supporting breakout. Liquidity-only BE, no partial,
time exit, trailing. Costs unchanged: historical spread with1.52point sensitivity
floor; stress adds2spreadpoints/1adversepointperfill, commission0, swap proxies,
margin4%. Proxies unverifiedlive. Preserve financing/gap overshoots, floor breaches,
openpositions, zeroentrymonths and all2026. MonthlyequityR=(endingequity-10000)/100.

24profiles/48costpaths/1056monthlycycles. New isolated account fork changes only
control-policy dispatch (allpolicies use physicalpriority) and allowedposition
capacities (adds6); accountingchronology/management/risk/margin/floor unchanged.
Shared physicalsetuppriority computed fromfamily/direction/FVG/sweep/confirmation
clocks without rule/admission IDs. Preserve original parent/setup IDs as evidence.

40M5/958H1minutequality flags accompany inputs and every report. Pertrade report
must show missing-minute exposure in causalsetup reference window and holding
window; flagged trades remain in account math, cannotbe silently dropped. These
are uncertainty annotations, not invented forced closes. Matched minuteaggregation
doesnotprove missingclocks had noquotes; sameprovider feed, reusedhistory/noholdout.

Implementation plan: RED→GREEN isolatedcapacity/priority tests and qualityexposure
boundaries; loadboundrecentinputs, generate/freeze allsource+geometry decisions;
review preflight; one retained declared run; independently verify source/filter,
geometry/allaccount money/BE/earnedTP/admission/priority/quality andcapfloor cases.
Report alltrades with entry/SL/TP/reason/P&L/outcome, allmonths counts/profit/
balance/equity pluswinrate/dispersion/positivefraction/yearlycounts/daily>=3.
Fullsuite/scopedlint/format andCSV/HTTP/browserverification before conclusions.
No liveorders/Pinechanges/push/merge/unrelatedcommits. NeverAstra; reuse existing
independentreviewer. Do not replace objective with leastlosing or sparse profile.
