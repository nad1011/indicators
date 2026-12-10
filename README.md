# NAS100 Strategy Research and Account Dashboard

Local Python research for **NAS100 Sweep → MSS → IFVG**, M5 signals, separate closed H1 context and SP500 SMT comparison. All sessions are allowed; only A/S (score >=70) are entry-eligible by default. Tier is a rule-based score, not a win probability.

The research dashboard uses read-only MT5 access. The separate **AZ03 MT5 bot** supports authorized live NAS100 orders, a local control dashboard, selected manual-position BE management and Telegram notifications. See [AZ03 setup and operations](docs/az03-mt5-bot.md) for installation, controls and account safeguards. Its fixed TP is 2.25R; the local account configuration sets the cash risk per entry. Credentials and live account state stay outside Git in `%LOCALAPPDATA%\AZ03-MT5`.

## Setup

Python 3.12 or 3.13:

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe" -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[bot]" pytest ruff
```

Open and sign into the local MT5 terminal. Optional `.env` settings are in `.env.example`; never put passwords in source, cache or reports.

## Acquire MT5 History

```powershell
.\.venv\Scripts\python.exe scripts\download_mt5.py --mt5-path "C:\Program Files\Five Percent Online MetaTrader 5\terminal64.exe"
```

Downloads separate NAS100/SP500 M5/H1 streams over six calendar months plus ten days of warmup. Each acquisition refreshes broker bars with overlapping chunks and upserts SQLite. It preserves actual coverage and irregular gaps; incomplete history is reported, never replaced with another feed. MT5 terminal Max bars is never changed automatically.

## Research

```powershell
.\.venv\Scripts\python.exe scripts\run_research.py --source cache --output reports\nas100\latest
```

Add explicitly declared stress costs (spread and per-fill slippage in **price points**, round-trip commission in **account currency per lot**):

```powershell
.\.venv\Scripts\python.exe scripts\run_research.py --source cache --stress-spread 2 --stress-slippage 0.5 --stress-commission 0 --output reports\nas100\stress
```

The values above are examples, not broker-verified costs. `--historical-spread` adds each MT5 bar's recorded spread × symbol point to the declared stress spread. This is an OHLC proxy, not historical ask candles. Monetary P/L requires verified tick economics and volume specifications; otherwise the output is R-only.

For this machine's The5ers NAS100 account, use the researched profile:

```powershell
.\.venv\Scripts\python.exe scripts\run_research.py --source cache --cost-config config\the5ers-nas100-costs.json --output reports\nas100\the5ers-six-month
```

The official Indices specification lists NAS100 commission $0. The profile compares zero costs, historical bar spread, and historical spread plus 2 price points and 1 point adverse slippage per fill. Spread/slippage remain execution assumptions. Returns exclude overnight swap/financing. Repeated broker breaks are learned causally; irregular unverified gaps reset strategy context. A trade spanning an unresolved gap is retained and flagged, but excluded from performance statistics. Downloaded warmup counts do not guarantee available H1 context after such resets.

CSV replay uses `--source csv --nas100-m5 file.csv --nas100-h1 file.csv --sp500-m5 file.csv --sp500-h1 file.csv`; candles must have opening timestamps plus OHLC(V), in chronological order. `--metadata contract.json` supplies a `SymbolSpec` export. `--start` and `--end` accept timezone-aware timestamps. Cache replay uses persisted metadata/acquisition provenance.

Five variants are reported separately: legacy IFVG original restrictions, all-session IFVG control, new ungated, new A/S, and SMT score ablation. Every variant uses reference-close and next-open fills under zero costs and any supplied stress scenario. The default split is four calendar months development and two months holdout; parameter sensitivity runs only on development. Never add returns from overlapping variants/scenarios together.

Outputs include `manifest.json`, `data_quality.json`, setups, trades, statistics, skipped-setup ledgers, sensitivity results, exhaustive trade-analysis CSV/JSON, `trade_journal.md` in Vietnamese, `summary.md`, and a standalone searchable `report.html` with charts. Exit-bar MFE/MAE are bounds where OHLC cannot prove the intrabar path; same-bar SL/TP takes SL first. Trade reviews join exact IDs, never nearby timestamps.

Lifecycle rejection events are exported as CSV/JSON. Development-only sensitivity trades also appear in the exhaustive trade ledger; they are separate comparisons.

For an explicitly synthetic end-to-end smoke test:

```powershell
.\.venv\Scripts\python.exe scripts\run_research.py --source fixture --output reports\nas100\fixture-smoke --stress-spread 0.1 --stress-slippage 0.1 --stress-commission 0
```

Fixture results are prominently labeled `fixture_only` and provide no market-performance evidence.

## Local Dashboard

```powershell
.\.venv\Scripts\python.exe scripts\run_dashboard.py --mt5-path "C:\Program Files\Five Percent Online MetaTrader 5\terminal64.exe"
```

Open **http://127.0.0.1:8765**. Research runs include every scenario and trade review. Account monitoring reads account balances, positions, pending orders and all deals (manual and all magic values) over the last 180 days. Reconciliation groups by position ID, allocates reversal costs by volume, handles partial closes, fees/swap/currency, and marks missing-entry history incomplete. No inferred setup links are created. Requests are read-only and the server binds localhost.

## Signal monitor

```powershell
.\.venv\Scripts\python.exe scripts\run_signal_monitor.py --once --mt5-path "C:\Program Files\Five Percent Online MetaTrader 5\terminal64.exe"
```

This uses the same closed-candle core and a durable notification outbox. Default delivery is disabled. Stale signals are skipped, duplicate IDs survive restart, retries are bounded, and interrupted sends become delivery-uncertain. Real Telegram testing remains deferred; `--send` requires a supplied token and confirmed destination in the environment.

## Constrained method search

The active user requirement is **minimum average 3R net/month after costs,
desired 5R/month, at 1% risk per accepted trade and floating DD ≤10%**.
Daytrade frequency must average **1–2 accepted trades per market day**, including
zero-trade sessions (which are allowed). Current166tradecandidate averages only
0.1284/day over1,293observedsessions;all2,478componentconfigs failthiscriterion.
The best current retrospective methods around0.6R/month fail this requirement.
Earlier historical/stability pass labels describe narrower screening gates.

`scripts/run_constrained_search.py` compares IFVG observation control and Sweep–MSS–IFVG filters/targets/time exits on the separately acquired five-year MT5 cache. Risk budget is fixed at 1% of current account equity, with broker lot rounding and declared execution/financing reserves. The 10% gate uses conservative floating-equity drawdown, not just closed-trade balance drawdown. A verified-current 4% notional margin proxy rejects unfinanceable full-risk entries. Gap/deadline/financing-reserve failures reject reliable acceptance.

```powershell
.\.venv\Scripts\python.exe scripts\run_constrained_search.py
.\.venv\Scripts\python.exe scripts\run_constrained_search.py --breakeven --output reports\nas100\constrained-search-breakeven
.\.venv\Scripts\python.exe scripts\run_constrained_search.py --exploratory-full --output reports\nas100\constrained-exploratory-five-year
```

The first search selects from three development years, freezes a winner, and audits later years without switching to a hindsight winner. `--breakeven` tests cost-covered stop movement after a candle closes at +0.5/+1/+1.5R, affecting subsequent candles only. `--exploratory-full` explicitly fits all five years and is a retrospective candidate generator, not independent validation. Every phase reports both historical-spread and stress costs, sample counts, rejection reasons, exact shortlist trades and Vietnamese commentary. Current swap/margin values are historical proxies. No terminal orders are placed; forward demo requires new observations after the search cutoff.

Completed results and acceptance evidence are in [the Vietnamese method comparison](docs/superpowers/2026-10-07-nas100-constrained-results.md). The best retrospective candidate among configurations with at least 160 trades in both cost scenarios has 166 trades, +19.28% stress return and 7.41% conservative floating drawdown over five years. Its frozen configuration is [config/nas100-forward-demo-candidate.json](config/nas100-forward-demo-candidate.json); this is a research artifact and does not enable order execution. The development-only searches failed overall acceptance; the recommended candidate still needs new forward observations. The local dashboard includes `method-search-summary` for a plain report and charts.

The tier/steady-R investigation adds structure-based breakeven, closed-candle R/ATR/bar trailing and next-open stalled-trade exits. Run `.venv/Scripts/python.exe scripts/run_adaptive_exit_search.py --output reports/nas100/adaptive-exits-reviewed` against the verified local cache. It declares its grid before simulation and exports all 80,784 configurations, an independent-opportunity tier audit, rolling 20-trade/quarter/year R and block-bootstrap uncertainty. These five years have already been inspected, so all new findings remain retrospective. Provisional stability thresholds are disclosed in [the research scope](docs/superpowers/specs/2026-10-07-adaptive-exits.md); they do not establish independent validation or finish the active research goal.

The next experiments are reproducible with `scripts/run_adaptive_extended.py` (1,296 trailing combinations), `scripts/run_scale_out_search.py` (720 partial-exit combinations), `scripts/run_adaptive_validation.py` (cost/delay scenarios and block-resampled account paths), and `scripts/build_adaptive_summary.py` (Vietnamese report). Run them in that order after the reviewed adaptive search. Partial exits use actual allocated broker lots, close only at the next open after a confirmed closing-price threshold, and preserve the original cost-reserved 1% risk denominator; floating equity includes realized partial proceeds plus remaining position value.

The frozen retrospective comparator has 165 stress trades, +33.35R / +37.50% over five years and 6.28% floating DD. Its 0.128 trades/day and 0.556R/month fail the user's daytrade frequency and monthly-return requirements; it is retained only as a research comparator. It uses the previous score65/NY/H1 entry filter, TP5R, cost-covered BE after +0.5R and a seven-bar trailing stop after +1R with a 0.05R buffer. The frozen configuration is [config/nas100-adaptive-forward-candidate.json](config/nas100-adaptive-forward-candidate.json). It does not enable terminal orders. Double added spread/slippage plus one M5 entry delay still produces +11.94R with 9.31% DD in this history. However, 19.55% of 2,000 retrospective block-resampled sequences exceed 10% DD; the live account ceiling is unproven. See [the research acceptance record](docs/superpowers/2026-10-07-nas100-adaptive-results.md) and local dashboard run `adaptive-summary`. Production tier changes and new forward observations remain outstanding.

Follow-up research adds 567 temporally calibrated tier combinations and 9 controls, 3,240 full-risk account cooldown combinations, and a frozen-candidate check on previously unused July–September 2021 M5 history. Neither calibration nor cooldowns improves the leading candidate meaningfully; the new opportunity-block bootstrap has 19.45% of baseline paths above 10% DD. The unused earlier period yields only four stress trades (+0.24R), insufficient validation. See [the follow-up acceptance record](docs/superpowers/2026-10-07-nas100-tiers-and-guards-results.md). Reproduce with `scripts/run_temporal_tier_search.py`, `scripts/run_account_guard_search.py`, `scripts/run_guard_bootstrap.py`, `scripts/run_unused_history_check.py`, then `scripts/build_followup_reports.py`. Dashboard runs `temporal-tiers`, `account-guards`, and `unused-history-check` provide plain Vietnamese reports. The trading research goal remains open.

Entry-context ablations add 864 combinations, 9 controls, and 1,008 purged quarterly fits. The leading regime/TP3BE method yields 163 stress trades, +19.35R and 6.10% floating DD over the same 3.5-year evaluation period; it improves the TP3BE control, but does not outperform the frozen TP5R control's return/stability. Double added stress leaves only +1.61R; 9.05% of retrospective opportunity-block paths exceed 10% DD (DD95=11.08%). Original Pine tiers and frozen comparator remain unchanged. See [context-tier acceptance](docs/superpowers/2026-10-07-nas100-context-tier-results.md); reproduce with `scripts/run_context_tier_search.py`, `scripts/run_context_validation.py`, and `scripts/build_context_tier_report.py`. Dashboard run `context-tiers` includes all comparisons and limitations. Goal remains open.

Intraday windows/lifespans add 2,800 combinations using fixed source forecasts and heuristic controls. The only provisional stability passer (score65/H1, NY06:00–16:00, max6h) has 192 stress trades/+31.76R/DD7.95% in 3.5 years, but fails full five-year replay with DD12.67% and extra-friction tests. The best fitted model cash/max4h has +20.27R/DD6.13%, DD95=10.59%, and a thin +2.40R under double added stress. No new strategy is promoted. See [intraday acceptance](docs/superpowers/2026-10-07-nas100-intraday-results.md); reproduce with `scripts/run_intraday_context_search.py`, `scripts/run_intraday_validation.py`, and `scripts/build_intraday_context_report.py`. Dashboard run `intraday-context` shows the failed five-year comparison and all ledgers. Goal remains open.

Entry-known economics/volatility research adds 2,592 combinations and six unfiltered controls: 36 historical passers, ten provisional stability passers representing six distinct paired-cost paths. The leading filter (closed-bar TR12/TR72 ≥0.75, original score65/cash/H1/TP5 management) produces 161 stress trades, +34.77R and floating DD6.03%; double added friction plus one-bar delay gives +13.61R/DD9.20%. Its gain over the incumbent is explained by four omitted trades, and opportunity-block DD95 remains 12.05% with 14.65% of 2,000 paths above10%. No promotion or live DD guarantee. See [economics results](docs/superpowers/2026-10-07-nas100-entry-economics-results.md) and dashboard run `entry-economics`. Reproduce sequentially with `scripts/run_entry_economics_search.py`, `scripts/run_entry_economics_validation.py`, `scripts/build_entry_economics_report.py`.

Initial-stop architecture compares 28 causal definitions in 672 combinations, yielding17historical/5provisionalstable configurations. The original stop wins the original grid; sweep alternatives have higher bootstrapDD. A post-neighborhood diagnostic at sweepbuffer0.20ATR gives165stress trades/+35.85R/DD7.69%, double added friction+delay +15.09R/DD8.14%, butDD95=12.04% and15.40% of paths above10%; selection uses already viewed outcomes. No promotion. See [stop results](docs/superpowers/2026-10-07-nas100-stop-architecture-results.md), dashboard `stop-architecture`. Reproduce sequentially with `scripts/run_stop_architecture_search.py`, `scripts/run_stop_architecture_validation.py`, `scripts/run_stop_neighbor_followup.py`, `scripts/build_stop_architecture_report.py`.

Entry confirmation compares1,920 combinations (40closed-bar triggers×2stops×scores/windows/management). All5historical passers are immediate controls; waiting methods produce no newpasser. The best3waiting diagnostics have103–124stress trades/+23.16–23.67R, lowerwinrates and DD95=11.16–13.34%;sample/quarter stability remains weak.30cost/delay scenarios and6,000newbootstrap paths are retained;2controls explicitly reuse4,000previously reviewedpaths after exactfullsourceepisode fingerprint agreement. No promotion. See [confirmation results](docs/superpowers/2026-10-07-nas100-entry-confirmation-results.md), dashboard `entry-confirmation`; reproduce sequentially with `scripts/run_entry_confirmation_search.py`, `scripts/run_entry_confirmation_validation.py`, `scripts/build_entry_confirmation_report.py`.

Conditional exit management evaluates1,800 routes+24fixedcontrols using completed-bar momentum/volatility/inversion-body context.714conditional/9control historicalpassers receive stability;235conditional/4control stableconfigs represent198distinctpaired paths. Topvolatility≥1.25 TP2/elseTP5sweep method gives165stress trades/+38.46R/DD7.68%,butdelayedcostscenarios lose160samplegate andDD95=12.16%. Highvolatilitybar3/elsebar7sweep keepssamplegate with+37.67R/DD7.69%,doublefriction+delay+15.86R/DD7.80%,butDD95=11.79%. No promotion.42execution scenarios,24neighbors,10,000newsequencepaths and4,000explicitlyreusedcontrolpaths reviewed. See [regime results](docs/superpowers/2026-10-07-nas100-regime-management-results.md), dashboard `regime-management`; reproduce `scripts/run_regime_management_search.py`, `scripts/run_regime_management_validation.py`, `scripts/build_regime_management_report.py`. Source manifests now include per-file hashes.

`scripts/run_tier_calibration.py` separately tests567 expected-R filter configurations. It trains on independent opportunities with labels closed before the development cutoff and freezes model scaling, coefficients, score quantiles and the development-selected method before evaluating later outcomes. It exports models, exact training IDs, tier rankings, account statistics and trades under `reports/nas100/tier-calibration`. This is experimental prediction at executable entry, not a production tier replacement or win probability; the source history remains reused.

Regime paired diagnostics are reproducible with `scripts/run_regime_paired_diagnostic.py`
before `scripts/build_regime_management_report.py`. They compare shared entry IDs;
their resampled R differences are not account drawdown simulations.

Direct component selection compares2,310 component-gate configurations and168
summed-score controls. The best eligible stress method uses MSSbody≥1ATR,
sweeppenetration0.05–0.50ATR and H1aligned/neutral during NYcash;166trades produce
+47.91R/0.80R permonth/DD5.79%. Double added friction+delay gives162trades,
+27.50R/DD5.88%;DD95=10.25% in2,000opportunity-block paths,6.2%above10.
No method reaches minimum3R/month. Reproduce sequentially with
`scripts/run_component_selection_search.py`, `scripts/run_component_selection_validation.py`,
`scripts/build_component_selection_report.py`; dashboard `component-selection`.
See [component results](docs/superpowers/2026-10-07-nas100-component-selection-results.md).
No promotion; source grids/stability/uncertainty and20shortlist paths retained.

Seven signal-architecture configurations compare560 methods; best eligible
190stress trades/+50.12R/DD6.82% yields0.835R/month and0.147trades/observedday.
All560fail1–2trades/day and3R/month. Reproduce `scripts/run_signal_architecture_search.py`,
then `scripts/run_daytrade_frequency.py`, then `scripts/build_signal_architecture_report.py`.
See [signal architecture results](docs/superpowers/2026-10-07-nas100-signal-architecture-results.md)
and dashboard `signal-architecture`. No production signal changes or promotion.

Broader NY00/02–16 sessions compare504 configurations,126meeting frequency in
both costs. None passes account/combined goals; best frequency-qualified
diagnostic1.009trades/day gives0.424R/month/DD51.12% with six uncertain outcomes
and four financing-reserve breaches. No promotion. Reproduce
`scripts/run_daytrade_session_search.py`, `scripts/build_daytrade_session_report.py`;
see [daytrade session results](docs/superpowers/2026-10-07-nas100-daytrade-session-results.md)
and dashboard `daytrade-sessions`.

Direct IFVG daytrade research returns to the user's FVG inversion opportunity
branch without mandatory Sweep/MSS. It compares 360 configurations and three
controls on 12,253 original observations. 120 configurations meet average
1–2 trades/day in both costs; none passes the full account requirements.
The best reported stress-R method has 1,432 trades, 1.108/day and 3.096R/month,
but floating DD is 24.446% with three uncertain outcomes and three reserve breaches.
It is rejected. Reproduce `scripts/run_direct_ifvg_daytrade_search.py`, then
`scripts/build_direct_ifvg_report.py`; dashboard `direct-ifvg-daytrade`.
See [direct IFVG results](docs/superpowers/2026-10-07-nas100-direct-ifvg-results.md).
This is a research adaptation, not proven Pine position-lifecycle/feed parity.
All history remains retrospective; no candidate is promoted.

Direct IFVG stop/exit architecture adds 420 unique configurations and two prior
fingerprint reference controls. 207 configurations meet average 1–2 trades/day
in both costs; all fail the 10% stress floating-DD gate. Widening the original
stop to 1.5 times gives 1,299 stress trades, 1.005/day, 2.865R/month and 13.792% DD
with five uncertain outcomes/reserve breaches; no promotion. Reproduce
`scripts/run_direct_ifvg_risk_search.py`, `scripts/build_direct_ifvg_risk_report.py`;
dashboard `direct-ifvg-risk-architecture`,
[risk architecture results](docs/superpowers/2026-10-07-nas100-direct-ifvg-risk-results.md).

Direct IFVG economics compares864 friction/closed-volatility configurations,
with36 reference controls.490 meet frequency in both costs; all fail stress DD.
Best reported stress R is3.251R/month/1.083trades perday/DD24.613%; minimumDD11.393%
has0.488trades/day/0.887Rmonth. No promotion. Reproduce
`scripts/run_direct_ifvg_economics_search.py`, `scripts/audit_direct_ifvg_sessions.py`,
`scripts/build_direct_ifvg_economics_report.py`; dashboard `direct-ifvg-economics`.
See [economics results](docs/superpowers/2026-10-07-nas100-direct-ifvg-economics-results.md).
Five earlier reserve breaches cross synchronized holiday-like NAS100/SP500closures;
exact historical broker sessions remain unverified, and no trades are erased.

## Verify

User clarification changes the risk gate to a fixed90% initial-capital equity floor
(100k must remain≥90k including realized+floatingP&L); peak DD is diagnostic.
Reclassified2,184dense configs still have no full daytrade passer. New management
uses defaultexecuted-entryTP2, conditionalbreakout/FVG support for extension/trailing,
and onlysweep/rejectionBE. Independent causal/numerical checks pass;1,332configuration
simulation completed with zero full passers. User permits average1–6trades/day;
separate reclassification preserves all original fills/gates:1,286 of the1,332
supportedTP2 configs meet frequency, none meets all requirements. Highest stress
3.129R/month has three uncertain outcomes/reserve breaches and is not selected.
See [fixed-floor and TP2 evidence](docs/superpowers/2026-10-07-nas100-fixed-floor-and-supported-tp2.md)
and dashboards `funded-floor-audit`, `supported-tp2-fixed-floor`. Old tables retain
their previously declared gates. ConfirmedTP2 completed3,240configs and a single
Sol causal/numericalaudit of6,480costaccounts,367,590confirmationdecisions,
5,671,704executiondecisions and5,670,036managementledgers.14basicpassers,0full;
higheststress2.964R/month. Dashboard `confirmed-tp2-daytrade`; this is reused
history, not fresh independent validation. No candidate selected.

Latest user objectives supersede those old thresholds: fixed90%initialequityfloor,
1%currentequity risk, >6R/month, at least3trades/day and full-positionTP>=2R without
partialTP. RecentH1structure, M5IFVG/sweeps and zone-basedM5stops replace the old
entry/stop architecture. Extra meanR/quarter/year/statistical thresholds become
diagnostics. User clarified daily3 nearlymandatory, TP>2R beforefees and either
BEpattern. Native implementation plan prepared; the new method hasnotrun. See
[revised design](docs/superpowers/specs/2026-10-07-h1-structure-m5-zone-risk-design.md).
Both reports now explicitly labeloldgoals. The directIFVG research source has
empty scores and nulltiers, so its zeroA/S rows do not measure the original tier classifier.

Direct IFVG temporal quality ranking adds540configurations (442distinct paired-cost
paths),12all-raw controls and918purged quarterly models. Over48evaluationmonths,
51configs reach1–2acceptedtrades/day but zero pass all constraints; highestmodel
stressR0.521/month has only116trades, while the lowestDD among frequency-qualified
paths is46.20%. No promotion. See [temporal results](docs/superpowers/2026-10-07-nas100-direct-ifvg-temporal-results.md).
Reproduce `scripts/run_direct_ifvg_temporal_search.py`, then
`scripts/build_direct_ifvg_temporal_report.py`; dashboard `direct-ifvg-temporal-quality`.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
```

Legacy `fvg.py`, `FvgPullbackIfvgStrategy`, TradingView Pine and the original `run_backtest.py` remain available as research references. The new Python model does not promise cross-feed Pine parity. The strategy design and implementation plan are under `docs/superpowers/`.
