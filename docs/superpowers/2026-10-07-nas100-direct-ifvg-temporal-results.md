# IFVG daytrade: temporal quality ranking

No method meets the user's combined constraints. The declared 540 model configurations
produce 442 distinct paired-cost account paths. Twelve all-raw controls bring the total
to 454 paths. Fifty-one configurations satisfy average 1–2 accepted trades per observed
market day at both costs. Zero pass the basic account or combined daytrade gates
at both costs. Historical-spread alone has two basic account passers; stress has none.

Requirements remain: 1% cost-budgeted risk per trade, lots rounded down, floating account
drawdown ≤10%, average 1–2 accepted trades/day including zero days, minimum 3R net/month,
desired 5R and steady returns. No forced daily entries or chosen trading method.

| Diagnostic | Stress trades | Trades/day | Net R/month | Floating DD |
| --- | ---: | ---: | ---: | ---: |
| Highest model R | 116 | 0.112186 | +0.520598 | 7.925357% |
| Lowest model DD | 7 | 0.006770 | +0.098745 | 2.286020% |
| Highest R while frequency-qualified | 1,045 | 1.010638 | −0.603288 | 51.248596% |
| Lowest DD while frequency-qualified | 1,075 | 1.039652 | −0.627572 | 46.198593% |
| Highest R all-raw control | 1,575 | 1.523211 | −1.074429 | 49.944166% |

Highest model R `93682347767eb25a2ff8cb43`: structural stop×1.5, TP3/BE0.5,
NY cash 09:30–16, training 12 months, penalty10, predictedR≥0.2. Stress +24.988722R,
no uncertain outcomes/reserve breaches, but fewer than160 trades, too sparse and below
monthly requirement. Calendar-year R: partial2022 +8.737644, 2023 +9.579888,
2024 +1.140914, 2025 +10.226673, partial2026 −4.696397. Retrospective diagnostic only.

Highest frequency-qualified R `cae75a7d798437052449dba6`: same architecture/model,
extended06–16, predictedR≥0. Stress −28.957814R, five uncertain outcomes/three breaches.
Lowest frequency-qualified DD `4bf762932ef319c061d92bfe`: stop×2, same TP3/model,
extended, predictedR≥0; stress −30.123451R, nine uncertain/six breaches. High frequency
has not preserved an edge. Low drawdown mostly reflects few entries.

## Declaration and causal replay

Five-year NAS100 source SHA256 remains
`f828075dbb66584aa793c00d805988ddef4fbb0c44e43c58182745f202ade484`.
All12,253 direct IFVG annotations/cache key/canonical snapshots match prior manifests.
Both prior implementation hash chains match;43 current per-file hashes saved before
fitting/outcomes. Historical implementation files and source annotations unchanged.

One source year starts2021-10-06T17:20Z. Account evaluation is exactly
2022-10-06T17:20Z–2026-10-06T17:20Z:48 months,1,034 observed cash dates, including
zero-entry days and two partial endpoints. Minimum144R/desired240R and1,034–2,068
accepted trades. Endpoint-exclusion frequency retained separately. Four-year results
are divided by48 months, never60.

540=3 structural stops×2 exits×3 training windows×3 penalties×5 expectedR thresholds
×2 entry windows. Twelve separate all-raw controls cover stops/exits/windows. Model
no-threshold controls still require valid model/features. They lose7–14 accepted
stress trades versus raw controls per architecture/window due feature availability;
all918 scheduled models fit, with no initial-quarter model loss.

Eighteen entry features use closed M5/H1, lagged spread and next opening bid, excluding
opening high/low/close/current spread and future outcomes. Stress labels are independent
10,000-unit opportunity accounts with executable lots/margin, not simultaneous portfolios.
Uncertain labels and `financing_points > financing_reserve_points + 1e-9` are excluded.
Both realized exit and original planned deadline must be strictly before decision−24h.
Standardization/weights/tier quantiles use training only. First fit at evaluation start,
then Jan/Apr/Jul/Oct01 00UTC. Entry forecasts do not depend on later label availability.

918 models/54 profiles,52,621 reliable stress opportunity labels,550,368 forecasts,
including150,435 without reliable future labels. Original tier/score and research
predictedR/calibratedtier retained separately.432 tier statistic rows use certain,
reserve-compliant opportunities before window/threshold/overlap selection. Overlapping
samples are correlated/descriptive, not independent confidence intervals, probabilities
or production tier replacements.

Both costs: historical spread; stress adds2 pricepoints spread/+1 slippage each fill,
commission0. One position, next open, flat16NY when quote available,1% cost budget,
margin4%/current swap proxies.474 model stress configs contain uncertain exposure,
426 contain financing breaches; all12 raw controls have uncertain stress exposure.
Historical CFD holiday hours remain unverified. Trades are never deleted after outcomes
or closed retroactively; these paths do not prove flat16 or actual loss capped at1%.

## Verification and artifacts

TDD missing-helper/account-gate RED→GREEN: reserve tolerance, unlabeled forecast
invariance, backdated model rejection, exact calendar quarters,48-month/zero-day gates.
Full suite216 passed and Ruff clean. Edge1440 desktop/390 mobile:5 tables, interactive
frequency/DD chart, valid served links/dashboard, no overflow or JavaScript errors.
JSONL artifacts are labeled local because the existing dashboard serves html/json/csv/md;
the server and its historical hashes remain unchanged.

Independent GPT-6.1 Sol audit PASS, no Important/Critical findings. Matched all918 fits,
eligible training IDs/standardization/quantiles,52,621 labels/completeness/lots/budgets,
550,368 forecasts,432 tier rows,552 memberships,147,036 execution decisions, all1,104
account simulations/gates and12,825 full shortlist trades/frequency/stability. Duplicate
signatures have identical invariant risk/return/DD/uncertainty metrics.454 paired paths
including raw controls correspond to908 cost-specific paths. No fresh validation claim.

```powershell
.venv\Scripts\python.exe scripts/run_direct_ifvg_temporal_search.py
.venv\Scripts\python.exe scripts/build_direct_ifvg_temporal_report.py
```

Artifacts under `reports/nas100/direct-ifvg-temporal-quality/`: declaration, features,
models, forecastsJSONL, opportunities, rejections, tier audit, signal permissions,
executionJSONL, scoreboard, controls, empty eligible stability,10 unique shortlist paths,
12,825 trades, separately joined trade forecasts and `independent_audit.json`/audit script.

No combined passer warrants extra-cost/delay/bootstrap promotion work. All prices were
viewed previously; causal replay is not fresh independent validation. Goal stays active.
Next research question: change entry timing on the dense direct IFVG stream while
preserving risk1% and frequency/monthly/drawdown gates.
