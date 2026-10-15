# H1 continuity: structural stop width and account capacity, base only

Previous goal turn made progress: 12 base-only paths/264cycles verified with
9296 trade records. Combined max3/liquidity E07 mean5.752/median5.872R,36.43
entries,36.53%win,15/21positive,IQR13.19/std9.45. Max6/liquidity E10 mean6.843,
39.81entries,36.90%win,14/21positive,IQR17.70/std10.53. Goal remains unmet.

Hypothesis: structurally wider SL reduces lots/notional margin at unchanged
1% entry-equity risk and may tolerate local noise, admitting more legitimate
opportunities. It also pushes TP farther away and can increase holding/swap;
measure actual accounts rather than assume a benefit. Do not target2022.

Reuse only frozen continuity_combined regional children from
reports/nas100/h1-fvg-continuity-source. Preserve every signal's confirmation,
direction, physical priority, H1 context, sweep and parent lineage. Do not tune
signals, remove bad months or create a fill on a missing bar.

Predeclare18profiles: region(outer existing union / existing union plus completed
M5 extremes over6bars / existing union plus completed M5 extremes over12bars)
×buffer(.05/.25/.5 original ATR with tick minimum) ×capacity(3/6).
Each wider region includes all original IFVG-or-OB/sweep/displacement components;
it never moves SL inside the old structural invalidation region. Completed
extrema require full contiguous lookback at signal close; preserve any skipped
geometry and reason explicitly. Future bars cannot influence region geometry.
All shape/buffer variants use the unchanged recent_ict_capacity initializer and
money engine, with actual original ATR used by management. The source-only
geometry stage has no account P&L. Original-union/.05ATR controls must exactly
reproduce E07(max3) and E10(max6) base raw accounts, including annotations.

Only historical base cost: spread floor1.52points, zero commission, unchanged
swaplong3.575/short3.438/tripleFriday and margin4% proxies. No stress-profit run.
Plannedrisk1%currententryequity including modeled SLfillcosts, round lots down;
future financing not reserved. Preserve overshoots/gap fills/floor failures.
Full2.25R gross TP; no partials/trailing/timeexit/targetextension.
BE liquidity-only after a separate earlier executable close strictly>1R,
effective from next bar; no relaxed earlyBE or omission of costs.
Admission policycontrol reserves live stops and margin with static9000floor.

18basepaths×22NYmonthly resetcycles=396; initial10000monthly,1accountR=100USD.
2025Jan–2026Sep21full months; partialOct through06th17:20Z retains actual data,
zero months and openfloating marks, no fake month-end exit or month carry.
Source warmupDec2024, recentcache5852c208c23200f7351c5926bae682348307c65046eaac1fc2ff58561cd823e9;
fresh inputdiagnostic before study; all40M5/958H1qualityflags retained/exposed.
SameproviderM1consistency and absence of repeated signature are not independent
markettruth. Reused exploratory history has no untouchedholdout.

Evaluate meanmonthlynet>4R,median>=0,approximately50actualentries/month,
improvedwinrate and monthlyconsistency versusE07. Report IQR/std/positivecount,
min/max/yearly means and all losers. 40–60 is reference, not a new strict gate.
No profit from overlapping paths may be added together.

Use independent source-only geometry/runner review before sole financial run;
then alltradepaths/admission/books/management/quality/CSV/currentgoal/publication
checks and exact original controls. Tests cover causal widened regional SL,
short symmetry, gap lookback rejection, physical priority, original ATR and
exact control preservation. Keep previous bound files/proofs unchanged.
