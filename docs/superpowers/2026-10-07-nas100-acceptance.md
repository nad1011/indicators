# NAS100 implementation acceptance

## Active research requirements — user clarification

The user now requires **at least 3R net average per month after modeled costs**,
with **5R/month desired**, **1% account risk per accepted trade**, and
**floating account drawdown no greater than 10%**. Over the five-year research
window this means at least 180R, with 300R desired. An average is not a promise
that every month reaches that amount. The earlier software acceptance and
historical screening gates below do not establish achievement of this goal.
Research remains active; approximately 0.6R/month is inadequate.

The user additionally clarified that the strategy is for **day trading, aiming
for 1–2 trades per market day**. Frequency must be measured over all observed
open market sessions, including zero-trade days, rather than only days with
accepted trades. Report average/day and percentage of zero-trade sessions.
The user confirmed **average 1–2 trades/day, with zero-trade days acceptable**.
Sparse 165–166-trade five-year candidates
do not satisfy the day-trading requirement. Future review agents must not use
GPT-6 Astra, per the user's explicit instruction.

Final: Ruling: Keep this plan's temporary `.superpowers/sdd/2026-10-07-nas100-implementation` workspace after automatic approval rejected its verified-path recursive cleanup as `blocked by policy` — no bypass attempted; acceptance record is already committed — cost if wrong: extra ignored scratch files remain on disk.

The core, actual MT5 research, exhaustive report and localhost dashboard are implemented on `feature/nas100-research-core` in `C:/Dev/indicators`. Research implementation revision: `c8458c6169b48835104f9024f88891bb0217454b`. This is software acceptance with explicitly qualified data/performance evidence, not a profitability certification. Real Telegram testing remains deferred at the user's request.

## Actual data and reproducible run

Read-only terminal: `C:/Program Files/Five Percent Online MetaTrader 5/terminal64.exe`; server `FivePercentOnline-Real`, account currency USD. Existing terminal session was used; no password was acquired or stored. The user authorized local acquisition and independent The5ers cost research.

Requested research UTC bounds: **2026-04-06 17:20 → 2026-10-06 17:20**. Warmup starts March 27 at 17:20. Holdout starts August 6 at 17:20. The system clock was October 6 UTC, October 7 Asia/Bangkok. Downloads preserve the requested bounds independently of available bars.

| Stream | Downloaded bars including warmup | Pre-start H1 bars | Endpoint coverage |
|---|---:|---:|---|
| NAS100 M5 | 37,128 | — | Complete |
| NAS100 H1 | 3,129 | 130 | Complete |
| SP500 M5 | 37,127 | — | Complete |
| SP500 H1 | 3,128 | 130 | Complete |

Every stream retains five unverified intervals: two unresolved irregular gaps and three possible holiday weekend extensions. Early closes on May 25/September 7 and extended holiday weekends are not represented as a verified broker calendar. Repeated identical closure patterns are learned only after three observations. Unresolved breaks reset strategy structure/H1 warmup; downloaded counts do not guarantee valid context at every setup. Quality status remains **`partial_or_unverified_data`**. Endpoint coverage is not a claim that every interval is reliable.

The cache and acquisition provenance are `data/processed/nas100.sqlite` and `nas100.acquisition.json` (ignored by Git). Actual report: `reports/nas100/the5ers-six-month/`, run ID `3932820a8f435ffe4f625612`. Manifest includes implementation/data/config hashes, requested bounds, symbol economics, costs, source and acquisition details.

```powershell
.venv\Scripts\python.exe scripts\run_research.py --source cache --cost-config config\the5ers-nas100-costs.json --output reports\nas100\the5ers-six-month
.venv\Scripts\python.exe scripts\run_dashboard.py --mt5-path "C:\Program Files\Five Percent Online MetaTrader 5\terminal64.exe"
.venv\Scripts\python.exe scripts\run_signal_monitor.py --once --mt5-path "C:\Program Files\Five Percent Online MetaTrader 5\terminal64.exe"
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m ruff check .
```

Official source: [The5ers asset specifications](https://the5ers.com/asset-specifications/), **Indices** tab: NAS100 contract size 1, commission $0. MT5 tick size .01, tick value .01 USD per lot imply $1 per price point per lot; min/step .01 lots. Historical M5 spread median 1.57, p95 2.0, p99 2.11 price points. The checked cost profile compares zero, historical spread, and historical spread +2 points with adverse 1 point slippage per fill. These are bid-OHLC execution proxies; slippage is assumed, not verified. Swap/overnight financing is not modeled, so monetary outputs are before financing and cannot be called broker-realistic net returns.

## Observed results and practical limits

**4,448 trades and 4,448 Vietnamese analyses**, unique and exactly matching trade-ID sets, across five main comparisons, two fills, three cost scenarios and development-only sensitivity. They are overlapping comparisons, not 4,448 independent signals. Persisted run/variant setup snapshots: 3,558. Every trade links to an exact setup snapshot; JSON is finite. Sensitivity thresholds 65/70/75 enter only before holdout. Lifecycle and skipped-event ledgers are exported.

| New A/S, reference-close | Trades | Total R | USD return | Maximum monetary DD |
|---|---:|---:|---:|---:|
| Zero costs | 19 | -1.000 | -1.092% | 5.781% |
| Historical spread | 19 | -1.516 | -1.593% | 5.904% |
| Stress | 19 | -2.577 | -2.644% | 6.197% |

This small negative sample does not establish an edge. A/S has no uncertain trade outcomes in this run. Across overlapping scenarios, 12 IFVG-control, 24 ungated and two sensitivity-65 trade records are uncertain. These records remain available, with explicit commentary, but are excluded from performance statistics. Monetary sizing after uncertain outcomes remains conditional on the simulation path; partial-data statistics must be interpreted accordingly. No funded-account rule compliance or future profitability is inferred from these figures.

## Requirement-to-evidence matrix

| Spec requirement | Implementation and acceptance evidence |
|---|---|
| §1–3: NAS100 signal core, SP500 comparison, separated I/O | Immutable domain and pure `strategy_core`; MT5 adapter/cache/report/notification/dashboard orchestration separate. No MT5 import in the reducer. |
| §4: four distinct streams, six calendar months, warmup, chunk refresh | Real acquisition above; `test_market_data`, `test_storage`; overlap upserts/restart refresh, explicit missing-tail CLI regression. H1 endpoint floors to latest closed H1. |
| §4: UTC, valid OHLC, closed-candle events, synchronized comparison | Data validation and future-candle exclusion tests; no SP500 forward fill; missing/stale data earns unavailable reasons. |
| §4: sessions/DST/rollover/completed buckets | `test_sessions`, daily-anchor and known-closure bucket tests; UTC default and configurable day boundary. |
| §5: confirmed pivots, clustered/consumed levels, Sweep→MSS→IFVG | Both-direction sequence fixtures, confirmed-right-bars, reclaim/ambiguity, frozen MSS, strict FVG, invalidation, supersession and deterministic tie-break tests. |
| §5: 12-bar MSS/30-bar lifecycle, no gap crossing | Inclusive-boundary tests, lifecycle exports, contiguous-history pivot/FVG regression, causal calendar. |
| §5–6: stable IDs and exact 100-point scoring | Boundary tests for score/tier, no missing-SMT rescaling, H1 freshness, corresponding completed anchors, run/variant snapshots. |
| §7: tick-rounded price plans, obstacles, sizing/economics | `test_scoring`, `test_research`: outward SL/reward TP, 2R fallback warning, lot rounding down, minimum rejection and R-only unknown economics. |
| §7–8: execution and controls | Five comparisons, execution-aware legacy lifecycle, reference close/next open, one simulated position, SL-first, adverse gaps, no pre-entry intrabar use, costs and forced-exit tests. |
| §8: development/holdout, sensitivity and grouping | Four calendar months/two months; split by entry; development-only sensitivity retained in exhaustive ledger; scenario totals explicitly named. No holdout parameter selection performed. |
| §9: reproducible exhaustive reports | Manifest hashes/version/commit/range/economics; all CSV/JSON/HTML/Markdown, exact 4,448 ID match, finite metrics/null reasons, Vietnamese commentary, legacy N/A, bounded excursions and uncertainty. |
| §10: causality and event parity | Synthetic regressions plus actual prefix checks at June 6 (157 setups), August 6 (301), September 6 (363), all exact equality; streaming/batch full parity, 428 warmup+research setups. `reports/nas100/causality-audit.json`. |
| §10: no terminal trading operations, legacy preserved | AST audit found no `order_send`/`order_check` calls in application/scripts. Retired bot exits 2 without MT5 import. Existing IFVG tests retained. Fake MT5 only exposes read operations. |
| Account dashboard requested by user | Live localhost account: 25 deals, 11 reconciled trades, zero positions/orders at final smoke. Manual/all-magic, partial close, reversal, fees/swap/currency, contradictory volume/direction tests; links explicit only. |
| Dashboard UI and local safety | HTTP API tests, denied writes/traversal/Host; headless Edge real-run/account tests, filters/search/details/paging, 390px mobile, no JS errors. Screenshots in `reports/nas100/dashboard-{account,research,mobile}.png`. |
| Deferred Telegram | Durable dedup/stale/bounded retry tests; current real MT5 monitor scan returned delivery disabled. Real sender requires token/destination and `--send`. No real messages sent. |

Final automated verification: **100 passed**, Ruff **all checks passed**. Artifact audit separately verified exact IDs, finite JSON, development-only sensitivity, uncertain-outcome exclusions, schema v2 run snapshots and retirement/no-trading assertions. The dashboard was restarted on the audited implementation and remains at **http://127.0.0.1:8765**.

## Independent review and resolution

One fresh read-only reviewer examined `5c0bb0e..9a72004`, found no Critical and ten Important issues, and correctly judged that earlier head not ready. The implementation author fixed all ten in one regression-test pass; this document does not imply reviewer approval of the later revision. Additional report/schema notes were also addressed; no deferred minors remain.

| Finding | Reproduction and resolution |
|---|---|
| Recurrence hides different holes | `test_recurrence_does_not_hide_different_duration_hole`; start/end/duration signatures, causal learning, uncertain weekend extensions. |
| H1 reset/stale score | Causal closure calendar and freshness; `test_stale_h1_cannot_contribute_points`. |
| Cross-gap pivots/FVG | Contiguous history boundary; `test_gap_does_not_recreate_cross_gap_pivot_or_fvg`. |
| Certain outcome over unknown history | `test_unresolved_gap_exposure_is_not_a_certain_target_win`; quarantine outcomes/exclude metrics. |
| Legacy position-dependent zone lifecycle | Execution-aware scanner; legacy held-zone reproduction and scanner clearing tests. |
| Cache shifts requested interval | Acquisition bounds preserved; `test_cached_acquisition_range_is_preserved_when_tail_is_missing`. |
| Colliding run IDs | Include range, contract and implementation; `test_run_identity_includes_range_and_contract_metadata`. |
| Overwritten variant scores | Schema v2 run/variant/setup snapshots; isolation test plus future-version guard. |
| Contradictory account history | Preserve volume/profit, mark incomplete; excess-volume and same-direction exit tests. |
| Missing sensitivity trade reviews | All sensitivity trades/setups/skips retained; exhaustive sensitivity test. |

Each principal reproduction was observed failing before its correction and passing afterward; final suite 100/100. Explicit visible financing/outcome warnings and the unverified-weekend quality counter were also tested RED→GREEN. No second reviewer was dispatched.

## Rulings and deferred work

The full execution ledger is preserved below before cleaning its temporary plan workspace. Initial terminal absence was an intermediate observation, subsequently resolved. Keep the feature branch and existing workspace; no merge or push was requested. Real Telegram delivery and cross-feed Pine parity remain deferred scope, not claims of completion.
# SDD ledger — plan: docs/superpowers/plans/2026-10-07-nas100-implementation.md

Base: 5c0bb0e. User explicitly requested executing-plans and uninterrupted implementation including dashboard; Telegram account test deferred.

Ruling: The referenced file is a specification, not an implementation plan; create the implementation plan and execute it under the user's explicit request without another approval — avoids an unnecessary handoff — cost if wrong: task breakdown choices need revision.
Ruling: Use feature/nas100-research-core in the shared checkout rather than move the user's working path to another worktree — preserves the untracked approved spec and executable paths while keeping main unchanged — cost if wrong: less filesystem isolation from concurrent edits.
Ruling: Dashboard is in scope despite the spec's phased roadmap because the current user explicitly requires it — implement the documented read-only account capabilities and research views — cost if wrong: UI choices may require a follow-up design.
Ruling: No local terminal64 process or market data files currently exist; real six-month research requires broker history, so build and verify offline capabilities and separately attempt acquisition without claiming synthetic data as market evidence — cost if wrong: actual broker naming/coverage integration may need adjustment.

Pre-flight: Task 1 Candle/SymbolSpec -> Task 2 reducer -> Task 3 simulator -> Task 4 reports -> Task 5 dashboard: exact setup_id maintained, UTC aware times, dataclass JSON serialization centralized; no shared-interface conflicts.
Pre-flight: Task 1 MT5Reader.account_snapshot -> Task 5 reconciliation: raw position/deal IDs retained, currency attached, explicit links only; no conflicts.
Pre-flight: Task 3 per-scenario Trade ID -> Task 4 exact analysis ID-set: unique variant/execution/cost identity required; no conflicts.
Task 1: complete (commits 5c0bb0e..26d3faa, tests: .venv/Scripts/python.exe -m pytest -q → 20 passed in 0.86s)
Task 2: complete (commits aaf8442..5477989, tests: .venv/Scripts/python.exe -m pytest -q → 47 passed in 0.92s)
Task 3: complete (commits 5477989..24697dc, tests: .venv/Scripts/python.exe -m pytest -q → 58 passed in 0.90s)
Task 4: complete (commits 24697dc..5da9992, tests: .venv/Scripts/python.exe -m pytest -q → 64 passed in 5.39s)
Task 5: complete (commits 5da9992..9a72004, tests: .venv/Scripts/python.exe -m pytest -q → 70 passed in 6.41s)

Final review: fresh read-only reviewer /root/final_review reviewed 5c0bb0e..9a72004. No Critical; ten Important findings. That head was not ready. Current fixes are verified by regression tests, not a second review.
Final: fixed recurring breaks hiding holes — test_recurrence_does_not_hide_different_duration_hole RED→GREEN, suite 99/99.
Final: fixed unavailable/stale H1 context — test_stale_h1_cannot_contribute_points and causal calendar tests RED→GREEN, suite 99/99.
Final: fixed cross-gap pivots/FVG — test_gap_does_not_recreate_cross_gap_pivot_or_fvg RED→GREEN, suite 99/99.
Final: fixed certain outcomes over unknown history — test_unresolved_gap_exposure_is_not_a_certain_target_win RED→GREEN, suite 99/99.
Final: fixed position-dependent legacy lifecycle — test_legacy_cannot_use_fvg_created_while_its_position_was_open and scanner reproduction RED→GREEN, suite 99/99.
Final: fixed moving cached requested bounds — test_cached_acquisition_range_is_preserved_when_tail_is_missing RED→GREEN, suite 99/99.
Final: fixed colliding run identity — test_run_identity_includes_range_and_contract_metadata RED→GREEN, suite 99/99.
Final: fixed overwritten setup scores — test_scoring_snapshots_are_isolated_by_run_and_variant RED→GREEN, suite 99/99.
Final: fixed contradictory account closing volume/direction — test_out_volume_exceeding_known_position_is_incomplete and test_exit_in_same_direction_is_incomplete_not_a_valid_closed_trade RED→GREEN, suite 99/99.
Final: fixed omitted sensitivity trades — test_sensitivity_preserves_every_simulated_trade_for_analysis RED→GREEN, suite 99/99.
Final: additional report/schema notes addressed: explicit scenario total names, schema v2 migration/version guard, exported lifecycle reasons and monetary return/drawdown. No deferred minors.
Final: fixed hidden uncertainty/financing limitations — test_uncertain_outcome_and_financing_limitations_are_visible RED→GREEN, suite 99/99.
Final: Ruling: Initial missing-terminal observation is resolved by discovering the saved The5ers session at C:/Program Files/Five Percent Online MetaTrader 5/terminal64.exe — use its NAS100/SP500 M5/H1 history with user authorization; no password is read or stored — cost if wrong: broker history/feed interpretation may need adjustment.
Final: Ruling: Treat previously repeated identical closures as observed calendar evidence, not a verified holiday schedule; reset on unexplained gaps and exclude uncertain trade outcomes — preserves causal scoring and truthful performance — cost if wrong: omitted signals or wrongly inferred closures.
Final: Ruling: Use The5ers official NAS100 zero commission and broker historical spread; stress adds 2 price points spread and 1 point slippage per fill — user requested independent cost research, actual slippage remains unknown and swap is excluded — cost if wrong: costs and returns differ from actual fills/financing.
Final: Ruling: Broker coverage/cost/account correctness set aside by reviewer is checked separately through local MT5, official Indices specifications and live dashboard; preserve partial_or_unverified_data for irregular gaps — cost if wrong: coverage and reconciliation require correction; no unqualified net-profit claim.
Final: Ruling: Profitability/edge set aside by reviewer is judged from real comparisons; 19 A/S trades and negative baseline/stress results do not establish an edge — cost if wrong: strategy decisions need more independent data.
Final: Ruling: Pine parity and Telegram delivery set aside by reviewer remain deferred; Pine is a reference, notification monitor is offline tested with real delivery disabled — follows user scope — cost if wrong: cross-feed alignment and Telegram integration need follow-up.
Final: Ruling: Keep the feature branch without merge/push because integration was not requested — avoids changing shared main — cost if wrong: user must integrate later.
Task 6: complete (commits 9a72004..2bafa6f, tests: .venv/Scripts/python.exe -m pytest -q → 99 passed in 9.21s)
Final: fixed possible-weekend breaks missing from uncertainty counter — test_unverified_weekend_extension_counts_as_unresolved_quality RED→GREEN, suite 100/100; final real report rerun at c8458c6, 4448 exact analyses.
Task 6: complete (commits 9a72004..094718f, tests: .venv/Scripts/python.exe -m pytest -q → 100 passed in 9.16s)
