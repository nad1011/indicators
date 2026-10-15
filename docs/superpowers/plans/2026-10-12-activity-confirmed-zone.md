# Activity Confirmed Zone Implementation Plan

**Goal:** Test an independently checked tickactivity input on broad H1zones.
**Architecture:** isolated causal filter/runner; reviewedparents and fixedaccount.
**Spec:** ../specs/2026-10-12-activity-confirmed-zone-design.md

- [x] RED tests for prior20/currentexclusion, inclusive1.5equality, continuity/
  zerocounts/cashsource, IFVGonly, originalregion/ATR/tokens/priority, futureprefix.
- [x] Implement src/indicators/activity_confirmed_zone.py ActivityRule/filter_source;
  tests/test_activity_confirmed_zone.py GREEN/Ruff and independentpre-runreview.
- [x] Freshdiagnostic/native/volumehashes; scripts/run_activity_confirmed_zone.py
  freezes Z01..Z04 declaration/parents/gatejournals/contexts/snapshots; actualaccounts.
- [x] Independentsourcefactor/account/exportaudit + primaryrerun/fullsuite.
- [x] Honestpublication/browser/hashverification; retain originalPine.

Review focus: signalclockmustmapcompletedbar; priorwindow20beforecurrent and
continuous21barsegment; nonpositivecountsreject; childcannotinventfreshforming
clocks; controlmustreproduceD02; sourcecashandactualcashremainseparate.

Completed:10supplied+2independentpretests; Z01allD02rawcycles exact;
88cycles/2953entries/2943closed/10unresolved/97702paths/716BE audited and primary
rerun passed. All profiles fail combined goals; publication complete with333
browserselections/22filters, primary artifacts hash-exact. OriginalPine unchanged.
