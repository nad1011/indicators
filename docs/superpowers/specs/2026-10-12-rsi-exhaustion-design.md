# RSI2 exhaustion recovery: fixed2.25R research

Hypothesis: recovery of very short-term momentum after an observed extreme
identifies a reversal earlier than price breaking a long reference range.
RSI is a trigger; structural prices determine stop distance and 1% determines lots.

Compute Wilder RSI2 from contiguous M5 close differences: seed mean positive and
negative changes from the first two differences, then alpha1/2 updates. Both
zero means RSI50; zero losses means100; zero gains means0. Require fourteen prior
simple true ranges before an exhaustion observation. Current completed RSI<=10
arms long, RSI>=90 arms short. Freeze prior14ATR and three immediately prior bars.
No entry on the trigger candle. Next1–3bars first RSI>=30(long)/<=70(short)
consumes opportunity. Require matching price body>=0.25 frozen ATR and close in
outer half of own range; no requirement to break a prior high/low. Bar4expires.
Reject a confirmation bar sweeping BOTH frozen prior3 extrema by at least a tick.
Pending attempts outside cash/filter window still consume when recovery occurs.

SL covers all three pretrigger bars plus trigger and full recovery interval,
outward max(tick,.25 original ATR). Broken token is directional extreme of the
observed pretrigger3 (not a claim recovery broke it); protected token is actual
adverse extreme candle in the full interval. Earliest ties remain conservative.
After ANY terminal observation a new trigger requires prior3 bars opening
strictly after terminal and a later observed RSI>=50 after long or<=50 after
short. No recycling of ongoing exhaustion. Gap resets RSI, ATR, pending and reset;
fourteen prior true ranges again required. Source prefix output must be exact.

J01 both sides; J02 completed fresh H1EMA20 slope agrees; J03 cash source/actual
entry; J04 longonly. All TP2.25; no TP experiments/extensions/partials/trailing.
Reviewed fixed account and liquidityBE reused byte unchanged: earlier completed
executable close>1R, knownprior6 liquidity sweep and rejection with opposite body
>=.25 original ATR, effective nextbar. Live overlap either direction blocked;
consumed overlap requires BOTH structural extrema formed after prior actualentry.
Monthly10000reset,9000admissionfloor,risk1%,max6,margin4%,basehistoricalspread
floor1.52 plus financing. Realized gap/financing overruns remain disclosed.

Input recent checked DB only; Jan2025–Sep2026full21months; partialOctober separate.
Fresh diagnostic/native hashes before run, preserve40M5/958H1qualityflags. Existing
history reused, no untouchedholdout or independentmarkettruth. S04/Pine/cache and
old account engines unchanged. Compare all profiles to exact S04 control against
profit, netwins, consistency, near50actualentries/month and reducedemptydays.
