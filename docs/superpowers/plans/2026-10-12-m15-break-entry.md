# Direct M15 Break Entry Implementation Plan

> Workflow: executing-plans inline; requesting-code-review pre-run/actual audit.
> Continuous user research authorization, existing featurebranch, no commits.

**Goal:** Test direct confirmed M15 break entry as a paired retest comparison.
**Architecture:** new isolated source using frozen AF timeline; full original
protective leg/M15 tokens; unchanged fixed account/BE/evaluator.
**Tech Stack:** Python/Decimal/dataclasses/pytest/GZ/CSV/HTML.
**Spec:** ../specs/2026-10-12-m15-break-entry-design.md

## Global constraints

TP2.25R fixed; BEliquidityrejection/priorclose>1R; SLwholeleg+.25originalM5ATR;
monthly10000/9000/risk1%/max6/margin4%/basecosts; preserve flags and originals.

- [x] tests/test_m15_break_entry.py RED absentmodule; mirrored causalBOS source/
  priorM5ATR/fullleg/originalM15tokens/pairconsumption/cash&H1/futureprefix/gap.
- [x] src/indicators/m15_break_entry.py BreakRule/scan returns setups,decisions,
  m15_context; strict newBOSclose only; fullregion/originaltokens; GREEN/Ruff/
  fullsuite; independent adversarial pre-run review of source+runner.
- [x] scripts/run_m15_break_entry.py declares AH01..04/snapshots/spec/source/
  allFSMjournals/two-cutprefix/overwriteguard; freshinput/native69; actual88cycles
  once+exactS04, frozen hashes. No monetary reruns.
- [x] Independent rawsource/currentclocks/ATR/wholeleg/tokens/allaccount/path/BE/
  risk/locks/floor/margin/quality/export/hash audit; primaryaudit rerun.
- [x] Audited finalizer/browser/results/verification/manifests/plan updates.
  Retain exploratory S04 if any jointgoal fails; no criteria relaxation.

Reviewfocus: no entry from old context or firstweakbreak; source clocks at actual
M15completion with nextM5openfill; H1currenthour/latestgap/100hourwarmup; actualcash
rule; originalM15center tokens retained; missing ATR cannot retry; fullleg includes
protective centerOPEN and bothlevels; campaign region equals entire SL union.
