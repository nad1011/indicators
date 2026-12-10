# S04 Offline Replay and TradingView Desktop Implementation Plan

> Use executing-plans inline as explicitly requested. Execute continuously.

**Goal:** Deliver a fixed S04 profile, offline chart replay reconciled to S04,
a clean separate Pine indicator and desktop alerts with honest latency records.

**Architecture:** Add independent modules and outputs; preserve frozen modules,
input database and research artifacts. Replay is read-only localhost, without
MT5 account providers. Pine ports source and simulated account rules; platform
compile/feed validation is explicitly separate from local checks.

**Tech Stack:** Python, SQLite read-only, standard-library HTTP, browser Canvas,
Pine v6, pytest, Ruff, Playwright/Edge for local UI.

**Spec:** docs/superpowers/specs/2026-10-08-s04-offline-replay-pine-telegram-design.md

## Global Constraints

- S04 fixed union .25ATR, TP2.25R, risk1%, max6, earned liquidity BE.
- Monthly10000 reset/floor9000; base costs only; no new optimization or MT5.
- Preserve cache40M5/958H1 flags and original report/hash-bound modules.
- Closed candles, known-at evidence, no repaint or future chart bars in replay.
- Desktop TradingView alerts; no Telegram, public service, secrets or broker orders.
- No commit/push; no Astra. Existing authorized feature workspace is retained.

## Review Focus

1. Replay at open vs close cannot show the next candle's high/low/close early.
2. Month reset must not fabricate an exit or carry capital from previous month.
3. Pine rollback and several same-tick events must not suppress entry/BE alerts.
4. H1/DST/closure and broker bid/ask differences must be disclosed, not hidden.
5. Local requests must not traverse files or connect MT5; original evidence preserved.

### Task 1: Fixed profile and source/account verification

Files: add `src/indicators/s04.py`, `scripts/build_s04_replay.py`,
`tests/test_s04.py`. Interfaces: `configuration()`, `sources(bars,h1,spec)`,
`verify_account(output_root)` regenerates one S04 account across22cycles.

- [x] Tests first: exact profile, causal source prefix, one-time geometry, rejected
  double transform; run pytest RED before implementation.
- [x] Reuse original source scan/merge/regionalize and monthly money wrapper;
  compare every raw cycle to archived S04 including quality; freeze manifest.
- [x] Read-only integrity diagnostic, source geometry comparison, all22 rawcycles
  equality. Expected exact equality; targeted tests GREEN.

### Task 2: Causal replay model and offline UI

Files: add `src/indicators/s04_replay.py`, `src/indicators/s04_server.py`,
`src/indicators/ui/s04_replay.html`, `scripts/run_s04_replay.py`, tests.
Interfaces: `ReplayStore(root).snapshot(month,clock,selected_id=None)` returns
closed bars/context/known events/open paper positions and balance/equity.

- [x] Tests RED: before/after signal and entry, BE armed vs effective, no future
  candles/outcomes, month reset, rejected entries and traversal/host/write checks.
- [x] Implement bounded snapshots/metadata endpoint and Canvas H1/M5 charts,
  month/trade selection, play/pause/step/speed; price/detail overlays optional.
- [x] Verify all month/trade filters and stepping with real S04 data in browser;
  mobile layout, no JS errors, offline operation. Expected tests/browser PASS.

### Task 3: Pine S04 and desktop event contract

Files: add `tradingview/s04_entry_planner.pine`,
`tests/test_s04_pine.py`, `src/indicators/s04_alert_latency.py`, tests.
Interfaces: closed-M5 source port and H1 state, paper book up to6,
JSON/text alerts with IDs, source timestamp, generated timestamp.

- [x] Define mirrored fixtures for source/region/earnedBE and alert timing;
  structural source checks are explicitly not Pine runtime validation.
- [x] Implement separate Pine, minimal drawings and optional H1/liquidity,
  setup/entry/BE alert batch, realtime-only desktop delivery instructions.
- [x] Add latency CSV parser with missing/invalid samples and true receive time;
  no fabricated latency results. Expected local tests PASS; external compile
  remains UNVERIFIED unless actually checked on TradingView.

### Task 4: User guide and final review

Files: `docs/s04-user-guide.md`, local verification manifest/ledger.

- [x] Guide: launch replay, load Pine, configure desktop alert/permissions,
  snapshots require recreate alert on script/settings changes, latency capture,
  broker/feed/account limitations, unknown intrabar sequence and manual fills.
- [x] Full suite, Ruff scoped newfiles, browser smoke and oldverifier hashes.
  Fresh non-Astra final reviewer; resolve important findings and final checks.
- [x] Report deliverables separately from TradingView compile/feed/demo tests
  that require platform access. Keep plan ledger and do not claim live readiness.


## Completion evidence

Local implementation completed 2026-10-08. Full pytest1067passed; new-file
RuffPASS; fresh rebuilt22cycles/823trades exact including qualityflags;
replay entry823/BE209/completedaccountmarks19526PASS; Edge22months/mobilePASS.
Three Important fresh-review findings fixed RED→GREEN; one malformed-API-query
Minor deferred. Report/database hashes preserved. Pine compile/runtime/feed
parity and actual desktop delivery remain UNVERIFIED as explicitly scoped.
Final evidence: reports/nas100/s04-offline-replay/verification.json.
Rulings/review: .superpowers/sdd/2026-10-08-s04-offline-replay-desktop/progress.md.
Existing feature checkout retained, no commit/push/merge/MT5/Telegram/stress.
