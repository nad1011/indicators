# Sweep Break Retest Implementation Plan

**Goal:** Paired break/retest experiment with frozen2.25R, structuralSL and BE.
**Architecture:** isolated source + unchanged fixed account/manager.
**Spec:** ../specs/2026-10-12-sweep-break-retest-design.md

1. [x] RED mirrored sweep/break and first retest, real original pivot tokens,
   fulllegSL, tick equality, failedfirsttouch/weakbreak/ambiguity/busy/expiry/
   breach/gap/warmup/missingopposite, H1cashloss, prefix with futurecontexts.
2. [x] Implement src/indicators/sweep_break_retest.py; GREEN and scopedRuff.
3. [x] Independent pre-run review; resolve all material findings with regressions.
4. [x] Fresh input diagnostic/native hashes; freeze declaration/source snapshots;
   run scripts/run_sweep_break_retest.py X01..X04 and actual S04 control once.
5. [x] Independent source/account/export audit + primary rerun; fullsuite.
6. [x] Publish honest comparison/browser/hash evidence; no automatic Pine promotion.

Do not modify historical sources/accounts or retry thresholds after outcomes.
Review focus: both pivots known before sweepopen, consumed levels never retry,
break/retest cannot happen on samebar, exact1..6 clocks, immutable sourceATR,
originalforming tokens/fullregion equality, H1 freshness after gaps, actual costs.
