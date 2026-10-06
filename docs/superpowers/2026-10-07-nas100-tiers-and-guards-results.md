# NAS100 follow-up: temporal tiers, full-risk cooldowns, and unused history

The research goal remains **open**: steady substantial net R, 1% accepted-trade
risk, and account floating drawdown no greater than 10%. No terminal orders were
submitted. The frozen forward-observation candidate is unchanged.

## Temporal tiers

Output: `reports/nas100/temporal-tiers/report.html`.

567 model/filter/exit combinations, 9 heuristic controls, 378 quarterly fits,
68,634 forecasts. Fits use exclusively closed certain labels whose declared
maximum deadline and actual exit precede the decision by at least 24 hours.
Training-only standardization and quantiles; no later-label fitting for an
earlier decision. Forecasts without subsequently available labels remain saved.

Evaluation: 2023-04-06T17:20Z–2026-10-06T17:20Z. Two historical passers:

| Design | Stress trades | Net R | Floating DD | Positive rolling20 |
| --- | ---: | ---: | ---: | ---: |
| TP3BE,12months,penalty100,predictedR≥0,H1aligned | 263 | +13.4653 | 9.6803% | 57.38% |
| TP4bar5,expanding,penalty10,predictedR≥0,H1aligned | 168 | +9.2725 | 8.0303% | 53.69% |

Both bootstrap intervals for mean R contain zero. Neither establishes steady,
high R. In the **same evaluation period**, the original score65/NY/H1 control
with TP5bar7 yields146trades,+28.017R,DD6.286%; it is below the160-trade research
gate but beats the passing model returns. Do not compare that control's3.5years
directly with the incumbent's5-year totals.

TP5bar7/24months/penalty100 diagnostic tier audit: original A has85certain
outcomes/110forecasts,win38.82%,mean−0.17465R; calibrated A247/365,win41.30%,
mean+0.09779R; calibrated S68/108,win45.59%,mean+0.06054R. Calibrated S is not
better than A by mean R. Independent opportunity diagnostics are not portfolio
equity and cannot be summed into one executable account.

## Full-risk account pauses

Output: `reports/nas100/account-guards/report.html`.

648 guards ×5score filters=3,240combinations, both costs.1,605historical passers,
7distinct paired-cost shortlist paths.91,452blocked-entry rows are retained
across all6,480candidate-cost groups with unique rejection IDs.

Daily/weekly/monthly realized-period loss caps and streak cooldowns never lower
accepted1% risk. They pause subsequent entries after losses; they do not guarantee
a floating-loss ceiling and may overshoot their period thresholds. Global
floating equity peak/DD never reset when a calendar period changes.

Highest historical R is score64 without a guard:166trades,+33.350013R,
DD6.428902%. Score65 without a guard remains165trades,+33.349572R,DD6.280416%.
The0.000441R difference does not justify replacing the frozen incumbent.
Score65/streak2/24h removes a negligible result and does not materially change
R/DD. No leading guard improves the incumbent meaningfully.

New bootstrap:2,000paths/design,seed71026,10-opportunity circular blocks;
replay the account with all eligible opportunities, including those that could
be skipped by overlap or guards. Preserve within-block NY calendar-day gaps and
entry clock times, rebase exit/deadline by elapsed durations. Calendar weekdays,
block boundaries and arrival patterns remain hypothetical. Prices/costs retain
their source historical values. Comparisons are paired **within a threshold**;
score63 and65 have different opportunity universes.

| Design | DD95 | Paths above10% |
| --- | ---: | ---: |
| No guard,score65 | 12.759831% | 19.45% |
| Streak2/72h,score65 | 13.513201% | 23.25% |
| Streak2/336h,score65 | 15.780482% | 35.00% |
| Day1/week2/month3%,score65 | 12.833460% | 20.00% |
| Streak2/72h,score63 | 16.527751% | 48.25% |

These are retrospective stress diagnostics, not forecast probabilities. The
older incumbent bootstrap19.55% used a different method and is not overwritten.
Pausing can miss profitable recovery trades; these guards do not solve10% DD.

## Previously unused earlier history

Output: `reports/nas100/unused-history-check/report.html`.
Separate cache: `data/processed/nas100-unused-2021.sqlite`.

NAS100 May2021 returned under M5 has900-second cadence and is rejected. Genuine
M5 fromJune8 is checked separately for NAS100/SP500 each week: at least200bars
and at least98% of adjacent intervals no greater than one hour equal300seconds.
Every weekly slice passes; original interval holes remain disclosed. Both H1
streams have at least100warmup closed bars.

Freeze incumbent config bytes/hash before replay. WarmupJune8; evaluationJuly8
throughSeptember4,2021. RequestedSeptember6 weekend end is aligned to the common
final closed barSeptember4 **before replay**, using coverage only. No parameter
search or tier fitting. This is a previously unused out-of-period retrospective
check; the strategy was selected using years later than this period, so it is
neither historically causal deployment nor future validation.

Stress:4trades,+0.235468R,+0.199817% cash,DD2.830313%,win25%. Historical spread:
4trades,+0.622951R,+0.572602%,DD3.109209%. Both fail the minimum30-trade sample
gate. No uncertainty, financing, margin skip or reserve breach. Current symbol
economics are a historical proxy. Do not promote this tiny positive sample.

## Validation and remaining work

Independent reviewer recreated all378temporal fits and checked68,634forecasts,
5,917shortlist trade rows. All91,452guard rejections match grid counts;
7paired-signature shortlist paths and their blocked ledger match selection.
Selected artifact is always overwritten with null when no candidate passes.

Reviewer independently rebuilt all10,000bootstrap outcomes: all quantiles,
fractions and medians agree exactly, maximum numerical error0.15detailed paths
also match risk/equity/nonoverlap. No source opportunity was excluded as uncertain
or financing-bearing. No outstanding Critical/Important finding on these studies.

Reviewer also reproduced all4unused-history signals using only bars closed by
each signal time, all8cost-specific trade rows, coverage and26weekly cadence
checks. Frozen-config, cache and implementation hashes match. No material report
claim findings; all32local artifact links resolve.

Fresh full suite:173passed; Ruff and `git diff --check` pass. Browser smoke tests
pass for all3reports at1440px desktop and390px mobile widths, artifact links,
offline Plotly rendering, dashboard selection and zero JavaScript errors.

Do not replace production Pine tiers with these models. Keep the frozen candidate
as a provisional paper-observation comparator. Useful next research: causal
session/volatility/structure interactions with training-only calibration, and
genuinely new forward observations. Risk scaling below1%, resetting global DD or
halting forever would not meet the user's contract. The current results do not
justify marking the goal complete.
