# AE03 Opening Retest Replacement Implementation Plan

> Inline executing-plans/TDD; independent requesting-code-review before accounts
> and actual artifact audit. Active research goal, no commits.

**Goal:** Test whether replacing AE03 opening breaks with retests improves wins
while preserving profit/frequency/consistency and fixed risk invariants.
**Architecture:** immutable S04/O02 exact control; original O03 retest scanner ->
new closed H1 gate at source/break -> immutable shared preparation/merge ->
unchanged singleaccount/globalregional ledger.
**Tech Stack:** Python/pytest/bisect/GZ/CSV/HTML.
**Spec:** ../specs/2026-10-12-shared-source-retest-design.md

## Global constraints

TP2.25/liquidityBE/originalstructuralSL/risk1%lot/monthly10000/floor9000/max6/
margin4%/basecosts/globalonefillunion/40M5+958H1flags/originalsfrozen/no stress.

- [x] Tests absentmoduleRED: mirroredsource/breakcontext gating/freshness,
  originalATR/IDs/tokens/objects, sourceafterbreak, malformedduplicates/missing
  matchingentry, prefix and declaredpolicy validation.
- [x] src/indicators/opening_retest_context.py RetestRule(mode='none') with
  none/source/break_and_source, target2.25/cashFalse; select_retests(parents,
  journals,contexts,rule)->setups,decisions. GREEN/scopedRuff/fullsuite.
- [x] scripts/run_shared_source_retest.py AP01..04; originalS04/O02/O03 parents/
  allscanner+gate+mergejournals/tworealprefix/spec/snap/native69/freshinput/
  actual88cyclesonce/exactS04/AP01AE03sourceaccount/O03sourceparity/overwriteguard.
  Independentpre-run review.
- [x] Independent source/gate/merge/fullactualaccount/path/BE/risk/lock/floor/
  TRUEclosemargin/quality/hash/exports audit and primaryrerun.
- [x] Finalizer/browser/hash/results/verification/plan/ledger; goal remains
  active unless actual joint requirements verified. No Pine promotion by default.

Reviewfocus: source at currenthourboundary needs completedH1, break/source separate
context lineage, original ATR/tokens never refreshed, sameclose retest impossible,
existing scanner weakfirsttouch retries explicitly disclosed, parentprefix uses
alljournalknownclocks <= cutoff; merge/admission using unchanged physicalpriority.
