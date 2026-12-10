# Local structural stop monthly results

Previous goal turn was progress: earned-target paths completed, all stress
means and all medians negative. This turn completed five stop selection
choices x two management choices x two costs =20paths/1,220monthlycycles.
The strategy goal remains active and unmet. No method is promoted to live use.

Every NY month independently starts$10,000/floor$9,000 including floating.
Entry risk1%currentequity includes regional SL and modeled fill costs; no future
financing reserve. Full TP2.25R gross, no partialTP/holdingdeadline. Conditional
BE requires an earlier completed>1R quote, then liquidity sweep/rejection OR
strong continuation-FVG pullback. Optional same-close>1R breakout extends full
TP4R. Risk/floor/net>6Rmonthly/nearlydaily>=3actualentry requirements unchanged.
59complete months determine means/medians;61windows retain partial endpoints,
terminal opens, zero and deficient weekdays. No invented close or position carry.

Hypothesis compared outer6M5candle extrema with nearest real known IFVG/sweep/
origin region. Local choices: unrestricted nearest; estimated modeled friction
<=.2initialR; same plus region entry-to-stop distance<=1.5/2originalATR. Buffers
are max(tick,.05originalATR). A farther actual region may be chosen if the closer
region fails eligibility. No arbitrary ATR stop or stretch to force a fill.
Every source region, rejected candidate, eligible candidate and selection is
retained. Entrybar OPEN/spread are quote inputs; its later OHLC is not used.

"Valid" means the known region's buffered stop is currently unbreached at the
executable entry liquidation quote. The rule does not permanently invalidate
a zone after every historical touch/breach. IFVG formation predates inversion;
swept wick regions may later be reclaimed. No historical lifecycle claim made.

The prior accepted-trade compact-stop cohort was descriptive, not a filtered
account counterfactual. These exploratory outcome-informed hypotheses now have
an actual account comparison; they fail. No fitted TierA labels or unused
holdout claims are introduced. Immutable MT5 data and H1continuitysource stay
unchanged. Existing studies and source code hashes remain intact.

## Results

| Method | Stop/management | Historical mean R/month | Stress mean R/month | Stress median R/month | Stress entries/month | Stress positive months | Stress days>=3entries | Stress floor cycles |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| L01 control | outer6M5/fixedTP | +9.1086 | -4.1293 | -9.4582 | 67.37 | 7/59 | 33.44% | 2 |
| L02 control | outer6M5/earned4R | +10.5886 | -3.3460 | -9.5867 | 67.31 | 8/59 | 35.28% | 2 |
| L03 | nearest local/fixedTP | -5.0592 | -9.0151 | -9.5457 | 35.05 | 1/59 | 18.68% | 0 |
| L06 | economic local/earned4R | -4.2094 | -3.2395 | -9.3056 | 57.85 | 16/59 | 39.97% | 0 |
| L08 | economic compact1.5ATR/earned4R | -4.3679 | -1.4604 | -4.6696 | 28.93 | 21/59 | 19.22% | 0 |
| L10 | economic compact2ATR/earned4R | -4.2051 | -2.6110 | -7.1311 | 45.49 | 18/59 | 31.05% | 0 |

Every new local account mean and median is negative under both costs. Beststress
L08 averages-$146.04/month, endingequity$9,853.96,21/59positive,14/59above6R;
2026ninecomplete months average-8.5091R. Its28.93entries/month and19.22%days>=3
fail the daytrade requirement. The previous E09 stress mean-.8957R remains
less negative; this pivot did not improve original viability.

Across all20scenarios:73,440entered trade records,14floor-breach cycles and
2,091losses exceeding entrybudget. These are repeated scenario records, not
one live account. Overshoots from gaps/financing stay visible; no loss clipping.

Cost-dependent eligibility changes selected regions and admitted opportunities,
so historical/stress columns compare complete strategy paths, not extra fees
on identical trade trajectories. Floor1.52point spread is a sensitivity assumption;
stress adds2spreadpoints+1adversepoint/fill. Commission0/swap/margin proxies
remain unvalidated live; OHLC cannot establish actual tick order.

## Verification

Author full audit reconciles all73,440trades/1,220cycles/14,426BE/8,460earned
extensions. Selection audit reconstructs338,932candidate features and93,247
canonical selection winners from frozenparents/immutablebars;147,400contiguous
decisions plus400missing-next-open rejections. Four controls match E01/E03
monthly and per-trade economics; L02 report extension-note wording is shortened,
and normalized notes/timestamps match exactly.

Sol independently reconciles147,800decisions/353,984actualsource regiongeometries,
all20paths/1,220cycles/73,440trades/73,337closedP&Ls/53,163executedlocal geometries;
entry-risk, floatingfloor bounds, actualweekdayfill counts, deficientdayrecords,
CSV/monthly statistics and all management/decision chronology pass. No Critical
or Important findings. Liveeconomics/deployment/unusedholdout/futureprofitability
declined; browser/fullsuite remain author verification.

Inherited Minor precision limitation: legacy float buffer/tick rounding differs
from a fully Decimal alternative by one.01tick for475historicalcost and467stress
candidate stops per geometry. One parent bc2977ee0d1ab3efd701236d, origin known
2025-07-04T19:20Z, changes eligibility in three historicalcost policies: recorded
quotedrisk7.59rejects friction1.52; the alternative exactstop gives7.60accepts.
Current predicates correctly compare against the actually executed stop. This
alternative geometry was not executed and is not silently substituted for the
archived run. No exactDecimal-buffer claim is made; executedsourcehashes match.

408fullsuite tests pass; changedPythonRuff passes. Browser10methods/61months,
distributioncards,2026/openfilters,entrywhy/SL/TP/profit details,CSVlinks and
desktop/mobile pass withoutJavaScripterrors.

Artifacts: reports/nas100/local-structure-monthly/{index.json,scoreboard.json,
report.html,declaration.json,manifest.json,final_audit.json,browser_check.json,
reviewer_selector_audit.json,reviewer_geometry_audit.json,reviewer_monthly_audit.json,
reviewer_management_audit.json,reviewer_buffer_precision.json},selectiondecision
gzipfiles and peraccount monthly/tradeCSV/rawcyclefiles. Web report:
http://127.0.0.1:8765/runs/local-structure-monthly/report.html

Next research question: strengthen the completed H1/M5 entry thesis itself,
particularly the relation between prior sweep, displacement and fresh inversion,
instead of treating a profitable admitted stop-width cohort as an edge. This
is a direction for further investigation, not an untested viability result.
No orders, productionPine changes, pushes, merges or unrelatedcommits.
