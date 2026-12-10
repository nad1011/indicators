# Direct M15 FVG Formation Entry Implementation Plan

> Inline executing-plans/TDD; requesting-code-review pre-run and actual audit.
> Continuous authorization; existing feature branch/no commits.

**Goal:** Missing direct formation control to completed firstrespect AJ.
**Architecture:** frozen M15FVG qualification journal to isolated direct source,
original actualM5tokens/full9M5protection, unchanged fixedaccount/evaluator.
**Tech Stack:** Python/Decimal/pytest/GZ/CSV/HTML.
**Spec:** ../specs/2026-10-12-m15-fvg-formation-entry-design.md

## Global constraints

TP2.25 fixed/liquidityBE/structuralSL+.25originalM5ATR/risk1%lot/monthly10000/
floor9000/max6/margin4%/basecosts/onefillunion/no stress/originals/flags frozen.

- [x] tests/test_m15_fvg_formation_entry.py absentmodule RED: mirroredformation/
  priorATR/full9M5/tokens/outwardSL; repeatjournal no source repeats; weakmiddle/
  missingquarter/no precompletion; H1none/slope/dual/currenthour/gap/future/cash;
  prefix fullobjects+journals and rule validation.
- [x] src/indicators/m15_fvg_formation_entry.py FormationRule(h1='none',cash_only=False),
  target_r2.25/scan(bars,h1_contexts,spec,rule,*,m15=None)->setups,decisions,
  m15_context. GREEN/scopedRuff/fullsuite; independent source/runnerpre-runreview.
- [x] scripts/run_m15_fvg_formation_entry.py AK01..04 rawquarters/FVGFSM/source/
  twoalljournalprefixes/spec/snapshots/native69/freshinput/88actualcyclesonce/
  exactS04/overwriteguard. No monetaryresimulation.
- [x] Independent rawFVG/sourceobject/tokens/ATR/leg/allactualaccount/path/BE/
  risk/lock/floor/margin/quality/export/hash audit; primaryauditrerun.
- [x] Finalizer/browser/hash/results/verification/ledger afteraudit; no promotion
  unless all unchangedjointgoals pass.

Review focus: qualification journal vs activecontext repeats; exact original
extrema M5 times/ties; formationpriorATR excludes closingM5; first cashM15open
vsactualnextopen; no postgap staleH1; entire origin/displacement/newest included.
