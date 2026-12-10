# NAS100 Research and Dashboard Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans to implement this plan task by task. The user has requested continuous execution; no intermediate approval is required.

**Goal:** Deliver the versioned Sweep–MSS–IFVG core, read-only MT5 data and account adapters, reproducible comparative backtests, exhaustive Vietnamese trade reports, and a localhost dashboard. Defer real Telegram testing until credentials are supplied.

**Architecture:** Keep the legacy primitives and tests. A pure incremental engine consumes closed candles; adapters persist data and orchestrators run simulations and export artifacts. A local dashboard reads research runs and account snapshots without trading endpoints.

**Tech Stack:** Python 3.12–3.13, pandas/numpy, SQLite, standard-library HTTP, existing Plotly, optional MetaTrader5, pytest and Ruff.

**Spec:** docs/superpowers/specs/2026-10-06-nas100-strategy-core-design.md

## Global Constraints

- NAS100 M5 entries, separate NAS100 H1 context, SP500 comparison only; UTC storage.
- Closed-candle causality, confirmed pivots, no future H1/SP500, replay/event parity and prefix invariance.
- Required sweep → MSS → IFVG; strict FVG, 12-bar MSS and 30-bar sequence/zone lifetimes.
- Score 25 sweep + 25 MSS + 20 SMT + 15 H1 + 15 plan; S >=85, A >=70, B >=55. No rescaling unavailable data.
- Six calendar months plus >=100 H1 warmup bars; four-month development/two-month holdout. No substitute market source or unlabeled synthetic performance.
- Reference close and next-open execution; zero costs and explicitly configured stress. Conservative dual touches, gap stops, no pre-entry intrabar outcomes.
- Exact setup IDs, all simulated trades in every scenario analyzed, bounded exit-bar excursions, skip ledgers, finite JSON, hashes/manifests.
- Account economics only from verified metadata; round lots down; unknown economics means R-only.
- No MT5 order placement/modification/closing. Disable legacy bot entrypoint. No secrets in reports or SQLite.
- Dashboard includes manual account trades, partial closes, fees/swap and multiple magic values. Bind localhost; no trading controls.
- Preserve existing IFVG functions and tests. Telegram real send deferred by user.

## Review Focus

1. Data holes and irregular broker holidays must not masquerade as continuous reliable history.
2. Terminal absent, stale data and incomplete coverage must produce actionable status, not a fabricated backtest.
3. Mutated broker bars must refresh the cache, and an interrupted write must not produce duplicate setups.
4. Reordered partial-close deals and account currencies must reconcile without invented setup links.
5. Empty runs, nonfinite metrics, unsafe HTML content and malformed requests must remain usable and safe locally.

### Task 1: Domain, market data and durable storage

**Files:** Create src/indicators/domain.py, market_data.py, storage.py; tests/test_market_data.py, test_storage.py. Disable scripts/run_mt5_bot.py.

**Interfaces:** Produces Candle, SymbolSpec, StrategyConfig; normalize_bars(frame, symbol, timeframe, observed_at), quality_report(candles), MT5Reader.history/metadata/account_snapshot, Store.upsert_candles/load_candles/save_setup/save_run. Canonical candle times are timezone-aware UTC datetimes.

- [ ] Write tests for open/close semantics, malformed OHLC, future candle exclusion, calendar month arithmetic, overlap refresh and missing coverage, fake terminal failure, SQLite updates/restart uniqueness, and retired bot behavior.
- [ ] Run `.venv/Scripts/python -m pytest tests/test_market_data.py tests/test_storage.py -q`; Expected: new behavior fails before implementation.
- [ ] Implement validated immutable models, versioned SQLite transactions, chunked overlap refresh and read-only adapter. Keep credentials out of persisted data. Expose terminal absence as an explicit error.
- [ ] Run targeted tests and full pytest; Expected: all pass. Commit task changes and ledger evidence.

### Task 2: Causal strategy reducer and scoring

**Files:** Create src/indicators/strategy_core.py, scoring.py, sessions.py; tests/test_strategy_core.py, test_scoring.py, test_sessions.py.

**Interfaces:** Consumes Task 1 models. Produces StrategyEngine.on_bar(candle, sp500=None, h1=()) -> list[Setup], replay(nas_m5, nas_h1, sp_m5, sp_h1, config, spec) -> list[Setup]. Setup has exact identity, lifecycle times, price plan, score breakdown, SMT/H1 reasons and quality status.

- [ ] Write hand-checked fixtures for both directions, pivot availability, sweep ambiguity/reclaim, MSS close/expiry, FVG chronology, invalidation/supersession/consumption, tie-breaks, boundary scores, tick rounding, H1 close-time, corresponding SMT anchors, DST/buckets and prefix/event parity.
- [ ] Run targeted pytest; Expected: missing engine/scoring/session behavior fails.
- [ ] Implement incremental levels, complete bucket anchors, causal snapshots, per-direction state and deterministic scoring/plans per spec. Record rejected sequence reasons.
- [ ] Run targeted tests and full pytest; Expected: all pass. Commit and ledger.

### Task 3: Simulation and research comparisons

**Files:** Create src/indicators/research.py; tests/test_research.py.

**Interfaces:** Consumes setups/candles/spec. Produces simulate(setups, candles, execution, costs, spec, start, end) -> SimulationResult; run_research(...) -> ResearchResult. Trade IDs are unique across variant/execution/cost and refer to exact setup_id.

- [ ] Write tests for reference-close timing, next-open rejection, costs, same-bar stop-first, adverse gaps, lots below minimum, R-only, forced exits, concurrency/skips, partial ranges/holdout, bounded MFE/MAE and fair control economics.
- [ ] Run targeted pytest; Expected: simulation behavior fails.
- [ ] Implement five variants (legacy original, all-session IFVG control, new ungated, new A/S, SMT ablation), both fills and configured costs. Apply legacy NY/daily/Friday behavior only to legacy. Compute grouped metrics and development-only sensitivity at 65/70/75.
- [ ] Run targeted/full pytest; Expected: all pass. Commit and ledger.

### Task 4: Reproducible CLI and exhaustive reports

**Files:** Create src/indicators/research_reporting.py, cli.py; scripts/run_research.py, download_mt5.py; tests/test_research_reporting.py, test_cli.py.

**Interfaces:** Consumes ResearchResult and quality/metadata. Produces manifest.json, data_quality.json, setups.csv, trades.csv/json, stats.json/csv, skipped.csv/json, trade_analysis.csv/json, Vietnamese trade_journal.md, summary.md and searchable/filterable report.html. CLI supports MT5/cache/explicit CSV inputs, offline replay and declared fixture smoke mode.

- [ ] Write tests for exact analysis ID-set equality, finite JSON/reasons, hashes, legacy N/A fields, HTML escaping/filtering, every scenario, no-data status, reproducibility and a subprocess CLI run.
- [ ] Run targeted pytest; Expected: report/CLI contracts fail.
- [ ] Export all artifacts and rule-based Vietnamese per-trade observations with excursion uncertainty. Record source/coverage/warmup/cost provenance. Never label fixture output as real six-month performance.
- [ ] Run targeted/full pytest and CLI smoke replay; Expected: valid artifact set and exact trade coverage. Commit and ledger.

### Task 5: Local dashboard and read-only account reconciliation

**Files:** Create src/indicators/dashboard.py, account.py; scripts/run_dashboard.py; tests/test_dashboard.py, test_account.py. Update README.md and .env.example.

**Interfaces:** Consumes research folders and MT5Reader.account_snapshot. Produces localhost dashboard with research statistics/trade drill-down and account/positions/pending orders/deals/reconciled trades. Setup links require explicit stable IDs, never nearby timestamps.

- [ ] Write tests for manual/multiple-magic deals, partial closes, fees/swap/currency, reversals, ambiguous/incomplete deal history, absent terminal, HTTP GET dashboard/API and denied write/path traversal.
- [ ] Run targeted pytest; Expected: account/dashboard behavior fails.
- [ ] Implement local read-only HTTP server and responsive dashboard with filtering, run/scenario selection and account status. Document startup/replay and deferred Telegram credentials.
- [ ] Run targeted/full pytest and actual localhost HTTP smoke; Expected: dashboard works and emits no trading calls. Commit and ledger.

### Task 6: Whole-system audit and actual-data attempt

**Files:** Add acceptance evidence under docs/superpowers; regression fixes as needed.

**Interfaces:** Uses all preceding deliverables. Produces verified acceptance matrix, fresh review package and documented real MT5 coverage result.

- [ ] Run pytest and Ruff, end-to-end replay, dashboard requests and static/runtime trading prohibition checks; Expected: no failures.
- [ ] Attempt local MT5 read-only six-month acquisition. Expected: actual broker data and truthful coverage, or explicit unavailable status and actionable instructions. Missing terminal/account cannot be substituted with synthetic market results.
- [ ] Dispatch one fresh final reviewer per executing-plans. Fix important findings with failing regression tests then a green full suite.
- [ ] Audit every spec requirement against evidence. Keep the goal active if real-data requirements are blocked; never claim complete from fixture tests alone.
