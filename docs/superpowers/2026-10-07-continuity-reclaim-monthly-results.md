# Continuity H1 reclaim: independent monthly results

Goal remains active and unmet. Previous goal turn made progress by verifying
monthly resets and exposing H06's negative median. This turn completed 16
methods / 32 cost paths / 1,952 monthly cycles / 95,927 entered trade records.

Each NY month independently starts with $10,000 and a $9,000 equity floor.
Risk at entry is 1% current equity for regional SL plus modeled fill costs.
The 59 complete months determine means and medians; two partial endpoint
months remain in journals. Open positions are marked separately, not given
invented closing fills or carried into the next independent account.

The four entry modes are direct IFVG inversion, reclaim, strong reclaim,
and sweep reclaim. Confirmations use the latest completed H1 continuity
context; pending expiry is 12 M5 bars and does not impose a holding deadline.
SL compares completed contiguous 6/12 M5 extrema with 0.05 original ATR buffer.
Full TP starts at 2.25R gross. Management compares fixed TP and supported 4R
extension on a strong directional breakout. Conditional BE remains earlier
completed >1R, then liquidity rejection OR strong continuation-FVG pullback.
No partial TP, time exits, fitted Tier A labels or reduced risk.

Costs use historical recorded spread with a declared 1.52-point minimum
sensitivity assumption. Stress adds 2 spread points and 1 adverse point per
fill. Financing and margin remain proxies; live historical accuracy has not
been independently validated. Actual gap and financing losses are retained.

## Results

| Method | Mean R/month, base | Mean R/month, stress | Median R/month, stress | Stress entries/month | Positive stress months |
| --- | ---: | ---: | ---: | ---: | ---: |
| C02 direct / 6 M5 / supported TP4R | +11.5262 | -3.4396 | -9.5867 | 67.69 | 8/59 |
| C04 direct / 12 M5 / supported TP4R | +9.6248 | -0.9127 | -9.5723 | 66.58 | 12/59 |
| C11 strong reclaim / 12 M5 / fixed TP | +2.0385 | -2.5039 | -9.1678 | 50.29 | 18/59 |
| C16 sweep reclaim / 12 M5 / supported TP4R | -0.0011 | -2.0490 | -1.8960 | 14.32 | 19/59 |

All 16 stress means and all 32 account medians are negative. C04 has the
least-negative stress mean but breaches the modeled floor in three months;
only 37.97% of observed weekdays have >=3 actual entries. C11 avoids modeled
floor breaches in both cost profiles, but loses under stress and has >=3
entries on only 44.20% of observed weekdays. A low-frequency sweep strategy
cannot meet the user's daytrade requirement. No method is viable.

Across scenarios: 23 floor-breach cycles and 5,000 losses exceeding entry
budgets. These are repeated scenario records, not one account's live trades.
Do not clip them to 1% or hide them when resetting capital.

C04 stress year-specific mean monthly R: 2022 +21.9086; 2023 -9.6973;
2024 -8.0714; 2025 -6.4385; nine complete 2026 months -2.3765.
Rare earlier profitable months do not establish stable current performance.

## Independent evidence

Author audit reconciles every 95,927 raw trade, all 1,952 month cycles,
30,976 BE updates and 25,654 supported extensions. It reconciles all
55,425 confirmation decisions / 14,424 selected confirmations. Four direct/6
controls exactly match prior H05/H06 journals and month rows. Source hashes
remain unchanged. Evidence: final_audit.json in the report directory.

Fresh Sol review independently checks all 32 paths, 95,927 trades, 56,630
management updates, source chronology and actual completed M5 stop extrema.
No unresolved Critical/Important findings. Important rendering defect was
fixed: the dashboard denies external .js files, so the supplemental cards
are embedded in HTML. Fresh regression test failed before the renderer
existed, then passed through actual dashboard routes. Full suite 375 passed;
changed Python Ruff passed. Browser checks cover 16 selectors, 61 months,
four sampled accounts, median/positive/>6R cards, reclaim details, 2026/open
filters and desktop/mobile without JavaScript errors.

The exact executed runner is archived as run_continuity_reclaim_monthly.frozen.py.
Its digest matches the original declaration. runner_note.json records the
render-only post-run fix and current digest; no simulations were rerun or
altered. Audit compares the archive for that one declared code path and current
bytes for the unchanged helpers. The original shared HTML is unchanged.

Deferred Minor: year means are available in JSON but not rendered as year
cards; monthly rows and the requested monthly distribution cards are present.
Reviewer limitations retained: live costs remain unverified proxies,
OHLC cannot prove tick order, and reused history is not unused holdout evidence.
These limit research conclusions; no viability promotion is made.

## Data and extension diagnostics

Read-only data-profile.json verifies 27,862 complete H1 hours against the
corresponding 12 M5 candles: zero OHLC mismatches over a tick. Acquisition
labels the entire source MT5. Price granularity and recorded spreads vary
substantially across years, but an upstream feed switch is not verified.
No data was rewritten or retrospectively excluded.

extension-timing-diagnostic.json examines the first target extension on C02
and C04. For C04 stress, 1,932/2,151 extensions (89.82%) occur before a
completed favorable close exceeds 1R; 226 occur at <=0R. This is descriptive
timing evidence, not a counterfactual management result or fitted tier.
Next hypothesis: retain full TP2.25 until price earns a completed >1R or >2R
close and support exists, then compare a full-position 4R target. Keep original
entry risk, regional geometry, conditional BE, floor and daily deficits.

Artifacts: reports/nas100/continuity-reclaim-monthly/report.html, per-account
months/trades CSV and JSON, compressed raw cycles, scoreboard.json,
final_audit.json, browser_check.json, data-profile.json and extension diagnostics.
