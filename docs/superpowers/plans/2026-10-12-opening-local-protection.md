# Opening Retest Local Protection Implementation Plan

> Inline executing-plans/TDD; independent pre-run and actual requesting-code-review.
> Active research goal; no commits or old engine changes.

**Goal:** Test local observed retest/origin protection and one-bar hold within AE03.
**Architecture:** original O03parents -> isolated localunion/onehold newsource ->
unchanged sharedBookRule/S04/merge/singleaccount/ledger.
**Tech Stack:** Python/Decimal/pytest/GZ/CSV/HTML.
**Spec:** ../specs/2026-10-12-opening-local-protection-design.md

## Global constraints

TP2.25/liquidityBE/structuralSL/risk1%lot/monthly10000/floor9000/max6/margin4%/
basecosts/globalonefillunion/originaltokens/40M5+958H1flags/originals frozen/no stress.

- [x] Tests absentmoduleRED: mirroredlocalunion/origin/fullleg/holdwick equality/
  close tick/originalATRtokens/prefix/gap/expiry/weakhold/H1/validation.
- [x] src/indicators/opening_local_protection.py LocalRule(hold=False,h1=False),
  scan(parents,journals,bars,contexts,spec,rule)->setups,decisions; originalbreak/
  entrymatching and parent identity, localregion/hold causal source. GREEN/Ruff.
- [x] scripts/run_opening_local_protection.py AQ01..04 parentparity/rawalljournals/
  tworealprefix/spec/snap/native69/freshinput/actual88newcyclesonce/exactS04/AQ01
  AE03source22accountparity/overwriteguard; fullsuite/independentpre-run.
- [x] Independent rawlocalgeometry/origin/hold/fullobjects/journals/merge/all
  actualaccounts/path/BE/risk/locks/floor/TRUEmargin/quality/export/hash audit;
  primaryrerun beforepublication.
- [x] Finalizer/browser/hash/results/verification/plan/ledger; goal stays active
  unless all requested joint requirements proven, no default Pine promotion.

Reviewfocus: originalrange oppositeedge tokens must not be falselyclaimed as
localstop protection; origin withinthreebars and notbeforebreak; originalretstwick
hold invalidation; nextbar missingprefix vs known gap; originalATR/statictokens/
range evidence consumesonlyactualfills; holdsource currentclosedH1 fresh.
