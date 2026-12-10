# Pivot Wick Rejection Implementation Plan

**Goal:** Test earlier completed wick rejection at known M5 pivot with fixed2.25R.
**Architecture:** New isolated source with unchanged fixed account and manager.
**Tech Stack:** Python, pytest, frozenrecentSQLite, existing HTML reports.
**Spec:** ../specs/2026-10-12-pivot-wick-rejection-design.md

## Global Constraints

TP2.25, structuralSL+.25priorATR/tick, earnedliquidityBE only, fullregionlocks,
monthly10000/floor9000/risk1%/max6/margin4%, basecosts/recentcheckedDB only.

## Review Focus

Confirmed pivot cannot be swept on confirmation candle. First penetration always
consumes, even losing shape/context. Equality wick/body/quarter/tick must be exact.
Actualforming tokens cannot refresh at sweep. Postgap real H1 observation needed.
Sourcecash and nextopencash separate. Futurecontext/prefix cannot alter sources.

### Task1: Source

Create src/indicators/pivot_wick_rejection.py, tests/test_pivot_wick_rejection.py.
WickRule(context='none',cash_only=False), scan(bars,contexts,spec,rule) returns
setups/decisions. No edits to previous sources/accounts.

- [x] RED mirrored immediate rejection without priorhighbreak, protective SL,
      firstconsumption/ambiguity/warmup/expiry/gap, exactgeometry/equality,
      future/stale/opposite/postgap/warmupH1/cash and fullfutureprefix tests.
- [x] Implement causal source/real tokens/physicalpriority/fixed target.
- [x] GREEN tests/Ruff, independent pre-run review, RED/GREEN any defects.

### Task2: Actual research

Create scripts/run_pivot_wick_rejection.py, reports/nas100/pivot-wick-rejection-20261012.
Regenerate contexts via original S04 and reviewed trend_timeline. Persist each
profile's contexts, source decisions, exact S04 journals and all implementations.

- [x] Freshdiagnostic/nativehashes; freeze declaration and implementation.
- [x] Sources/prefix and actual S04/H01–H04 accounts, fixed account unchanged.
- [x] Independent reconstruct decisions, sources, fills/SL/TP/BE/locks/costs/
      floor/margin/quality/export; primary rerun and fullsuite.
- [x] Publish honest outcomes and verify browser/hash evidence; retain Pine.
