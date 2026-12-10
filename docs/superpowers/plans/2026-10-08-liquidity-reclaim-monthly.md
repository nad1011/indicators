# Liquidity reclaim monthly study

Implement inline under continuing user authorization. Spec:
`docs/superpowers/2026-10-08-liquidity-reclaim-research.md`. Never Astra;
preserve archived sources/engines/reports and all uncommitted work.

- [x] TDD `src/indicators/liquidity_reclaim.py`: frozen `ReclaimRule`,
  `scan(bars, context_events, spec, rule)` and `entry_reason(setup, fill)`.
  Test both signs/sources/confirmations, exact thresholds, unique clocks,
  prior ATR, warmup consumption, prefix/future, gap/context expiry,
  pending cancellation, one signal per sweep, supersession, 6/7 bars.
- [x] TDD `scripts/run_liquidity_reclaim_monthly.py`:8new+2exactK03/K04
  controls,20paths1220cycles; plain journal does not fabricate FVG/MSS;
  use unchanged account and regional SL engines. Tests assert fixed grid,
  same controls, real next-open fills/fullSL/fullTP/BE separate >1R.
- [x] Scoped tests/Ruff/full suite and independent preflight reviewer.
  Freeze code, source, DB and source URLs before one retained primary run.
- [x] Historical source/geometry/account/admission/arithmetic/CSV review
  including all called predicates and exact raw+public controls. Browser
  checks10methods/61months/2025+26/trade details/open positions/mobile.
- [x] Export monthly/year CSV and results; independently verify resets,
  averages, years, audit digests and HTTP bytes. Preserve unmet objective
  if frequency, consistent profit or floor requirements fail.

Review focus: no future pivot/body/ATR; no same-bar breakout; no favorable
intrabar assumptions; pending cancellation before entry; no fabricated FVG
in reasons; controls remain byte-equivalent raw/public economics.
