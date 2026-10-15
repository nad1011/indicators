# Target Liquidity Room Implementation Plan

> Workflow: executing-plans inline, independent requesting-code-review before
> actual run and after actual audit. No commits or implementer agents.

**Goal:** Test known structural room without moving TP, SL or risk fraction.
**Architecture:** new obstacle FSM and open-only parent source gate; unchanged
reviewed D02 scanner, account/BE/evaluator; standalone immutable runner/report.
**Tech Stack:** Python/Decimal/dataclasses/pytest/GZ/CSV/HTML.
**Spec:** ../specs/2026-10-12-target-liquidity-room-design.md

Globalconstraints: fixed2.25R/structuralSL/originalBE/risk1%/monthly10000floor9000/
max6/4%margin/fullriskregionalconsumption;recentqualityflags andbasecostsonly.

- [x] Write mirrored room/boundary/noobstacle/shortask/gap/missingopen/prefix and
  nextbarHLinvariance tests in tests/test_target_liquidity_room.py; confirm RED.
- [x] Implement src/indicators/target_liquidity_room.py RoomRule/obstacles/filter_source;
  GREEN/scopedRuff; independent pre-runreview of causality/dailypublication/expiry.
- [x] Freshinputintegrity/nativehashes; scripts/run_target_liquidity_room.py frozen
  declarations/parentjournals/referenceroomjournal/snapshots; actual88cycles once,
  exactAC01D02control andS04control; never overwrite completed study.
- [x] Independent rawobstacles/arithmetic/allactualaccount/BE/quality/export/hash
  audit andprimaryrerun/fullsuite; allissues resolved beforepromotion/publication.
- [x] Audited finalizer/browserverification/results/manifest update; retainS04
  unless combineduserobjectives met. No criterion relaxation ornewstressruns.

Reviewfocus: oppositeprice liesahead of executablequote; selltarget/obstacleask;
H1 completedonly andM5gap; confirmationusableatopen; dailyknownclock beforehit;
exactnextopenpreprocessing cannot read its futureOHLC; sourcegeometrytokensfixed.
