# M15 Failed Break Implementation Plan

> Workflow: executing-plans inline; requesting-code-review pre-run/actual audit.
> Continuous research authorization, feature branch, no commits.

**Goal:** Test confirmed failure of completed M15 pivot displacement.
**Architecture:** isolated M5 failure/onehold FSM using frozen simple AF context;
full protectiveleg/originalM15tokens; unchanged fixedaccount/BE/evaluator.
**Tech Stack:** Python/Decimal/dataclasses/pytest/GZ/CSV/HTML.
**Spec:** ../specs/2026-10-12-m15-failed-break-design.md

## Global constraints

TP2.25R immutable/BEliquidityrejection/structuralSL+.25originalM5ATR/risk1%lot;
monthly10000/9000/max6/margin4%/basecosts. Preserveoriginals/flags and no newstress.

- [x] tests/test_m15_failed_break.py RED absentmodule; mirrored firstreclaim/
  body/subtick/weakfirstconsumption/sixbarTTL/gap/BOSreplacement+samesourceclose/
  exactonehold/adversewick/H1cash/frozenpriorATR/originaltokens/fullleg/prefix.
- [x] src/indicators/m15_failed_break.py FailureRule(hold=False,h1_slope=False,
  cash_only=False)/scan returns setups,decisions,m15_context; only four declared
  combinations; simple AF context for all, no parentdirection H1 gates. GREEN/
  scopedRuff/fullsuite and independent adversarial source+runner pre-runreview.
- [x] scripts/run_m15_failed_break.py profilesAI01..04; source/rawquarter/BOS/
  alljournals/prefix/spec/implementation snapshots/native69/freshintegrity;
  actual88cyclesonce/exactS04/completedoutputoverwriteguard.
- [x] Independent rawfailureFSM/wholeleg/token/clock/allaccount/path/BE/risk/lock/
  floor/margin/quality/export/hash audit; primaryauditrerun/no monetaryrerun.
- [x] Audited finalizer/browser/frozenhash/verification/results/plan updates.
  Retain S04 unless all jointgoals pass; do not lowercriteria or changeTP.

Reviewfocus: sameclose pending failure before newBOS; activecontextfailure need
not erase frozenattempt; onlyfirstcompletedtickreclaim consumes; exactsixbarTTL;
holdexactnextbar neverretries; wickthroughBOSextreme cancelsbeforehold; missing
M5gap cancels; originalcentertokens never replacedbyreclaim; H1atfadeclose only.
