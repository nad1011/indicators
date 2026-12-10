# H1 Trend Zone Implementation Plan

**Goal:** Test completed H1 trend context while retaining S04 M5 entry quality.
**Architecture:** Isolated context/source adapter and runner; shared reviewed
M5 APIs and fixed account unchanged. Primary implementation, independent review.
**Tech Stack:** Python, pytest, frozen SQLite, existing HTML research renderer.
**Spec:** ../specs/2026-10-12-h1-trend-zone-design.md

## Global Constraints

TP2.25R, structuralSL+.25ATR/tick, earnedliquidityBE only, onefill per region,
monthly10000/floor9000/risk1%/max6/margin4%,basecosts,recentcheckedDB only.

## Review Focus

Future/stale hours cannot classify present M5; same-hour gap needs new H1.
Dual disallows slope-only source; context labels cannot claim FVG respect.
Fullsweep must bind actual campaign risk region; cash source/open both checked.
No alternative TP or manager choices; prefix result is exact with future H1 supplied.

### Task1: Context and source adapter

Create src/indicators/h1_trend_zone.py and tests/test_h1_trend_zone.py.
Interfaces: TrendZoneRule(trend='slope',full_sweep=False,cash_only=False),
bridge(bars,contexts,rule),scan(bars,contexts,spec,rule) returns setups/decisions.

- [x] RED realM5fixture sources, explicit clocks, future/stale/gap rejection,
      dual/cash filter, fullsweep risk region, prefix and immutable target.
- [x] Implement using originalIFVG/OB APIs, new_zone_structure.annotate and
      s04_refinement.protect_setup; preserve physical priority.
- [x] GREEN scopedtests/Ruff; independent pre-run review and findings regression.

### Task2: Actual research evidence

Create scripts/run_h1_trend_zone.py, reports/nas100/h1-trend-zone-20261012/.

- [x] Fresh input diagnostic/nativehashes; freeze declaration/implementation.
- [x] Run regeneratedS04+D01–D04 actual monthly fixedaccount simulations.
- [x] Independent fullsource/account/BE/locks/cost/quality/floor/margin audit.
- [x] Primaryaudit rerun, immutable hashes, fulltests, publish all outcomes.
