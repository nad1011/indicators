# Cash Session Value Implementation Plan

**Goal:** Test cash anchored mean continuation with actual swing protection.
**Architecture:** isolated scanner/runner, unchanged fixed account/manager.
**Tech:** Python/pytest/frozenrecentSQLite/HTML.
**Spec:** ../specs/2026-10-12-cash-session-value-design.md

- [x] RED tests: originalpivot/fulllegSL, noarmtouchsamebar, firsttouchfailure,
  exact1..6expiry, neutral/partialopening/gapcashsession, frozenmeanATR,
  mirroredopeningdirection, completedH1cash/DST, exactnextheldconfirmation,
  originalformingclocks, prefixfuturecontext.
- [x] Implement src/indicators/cash_session_value.py SessionRule/scan;
  tests/test_cash_session_value.py GREEN/Ruff, independentpre-runreview.
- [x] Freshdiagnostic/nativehashes; scripts/run_cash_session_value.py freezes
  Y01..Y04declaration/snapshots/journals/sources; actualaccounts/S04control once.
- [x] Independentreconstruction/accounts/exports/qualityaudit, primaryrerun/fullsuite.
- [x] Honestresults/browser/hashpublication, noautomaticPinepromotion.

Review focus: meanexcludesfuture/pricesothercashsessions; firstsixbarscomplete,
openingdirectionimmutable, pivotsconfirmbeforearming andgenuineformingtokens,
sessiongapdisabledwithoutpatching, cashsourcevsactualentry, fullSL/locks/TP/BE.
