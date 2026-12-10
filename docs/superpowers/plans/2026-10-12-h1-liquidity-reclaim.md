# H1 Liquidity Reclaim Implementation Plan

> Workflow: executing-plans inline; requesting-code-review before run and after
> actual audit. Existing workspace retained; no commits or implementer agents.

**Goal:** Test a liquidity-derived H1 context with unchanged M5/account rules.
**Architecture:** isolated context FSM/source adapter/runner using reviewed
causal bridge, fixed structural account and fixed BE.
**Tech Stack:** Python/Decimal/dataclasses/pytest/GZ/CSV/HTML.
**Spec:** ../specs/2026-10-12-h1-liquidity-reclaim-design.md

Global constraints: fixed2.25R,1% planned risk,monthly10000/9000,max6,4%margin,
strict physical full-region lock,base costs only,all recent quality flags retained.

- [x] RED mirrored reclaim/weak-first-consumption/two-sided/candle-boundary/
  pivotknown/expiry/24h/unknowngap/recognizedgap/tie/prefix/bridge tests in
  tests/test_h1_liquidity_reclaim.py. Run and confirm missing module failure.
- [x] Implement src/indicators/h1_liquidity_reclaim.py LiquidityRule/timeline/scan.
  GREEN full meaningful fixtures/scopedRuff; independent pre-run review.
- [x] Fresh integrity/nativechecks; scripts/run_h1_liquidity_reclaim.py freezes
  AB01..AB04 rules/context/source evidence/implementation; run actual22cycles per
  profile and exactS04control once. Guard completed outputs from overwrite.
- [x] Independent raw H1 FSM/allactualaccount/export/quality/hash audits and
  primaryrerun; fullsuite/scopedRuff. Preserve immutable monetary streams.
- [x] Integrate only audited report into finalizer/browser verifier; log exact
  results/counts/updateverification/manifest. Retain S04 unless all goals pass.

Review focus: reference usable before open; consume failures and ambiguity;
earliest tied extreme physical token; activeage from rejection, gaps causal;
H1 context cannot refresh original M5 forming tokens; quality lineage recursive.
