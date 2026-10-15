# AE03 Opposing Liquidity Room Implementation Plan

> Inline executing-plans/TDD; independent requesting-code-review before accounts
> and actual artifact audit. Continuous research authorization, no commits.

**Goal:** Test whether refusing obstructed fixed targets improves AE03 wins.
**Architecture:** unchanged S04/O02 preparation -> existing observed M5/daily
obstacles and open-only room journal -> per-family refusal before unchanged merge
-> unchanged single global account/union ledger.
**Tech Stack:** Python/pytest/Decimal/GZ/CSV/HTML.
**Spec:** ../specs/2026-10-12-shared-source-room-design.md

## Global constraints

TP2.25/liquidityBE/originalstructuralSL/risk1%/monthly10000/floor9000/max6/margin4%/
basecosts/globalonefillunion/40M5+958H1flags/originals frozen/no stress/no ANgate.

- [x] Tests absentmodule RED: mirrored target equality/beyond, originalobjects,
  executable shortask, per-family gating beforecollision, nextopen futureHLC
  invariance, missingopen, strictprefix and policy validation.
- [x] src/indicators/shared_source_room.py SharedRoomRule(s04=False,opening=False),
  target_r2.25/cash_onlyFalse; filter_sources(candidates,bars,spec,costs,rule,
  contexts)->setups,room_decisions,merge_decisions; reuse RoomRule/filter_source
  decisions but never cloned children. GREEN/scopedRuff/fullsuite.
- [x] scripts/run_shared_source_room.py AO01..04; regenerate original parents,
  raw observed-day/M5 obstacle contexts and alljournals/tworealstrictprefixes,
  fixed BookRule/sharedaccount, snapshot/spec/native69/freshinput/actual88cycles
  once/exactS04/AO01AE03 source/accountparity/overwriteguard. Pre-run review.
- [x] Independent rawobstacle/gate/fullsource/merge/allaccounts/path/BE/risk/lock/
  floor/actualmargin/quality/exports/hash audit; primaryrerun.
- [x] Finalizer/browser/hash/results/verification/plan/ledger publication; honest
  comparison with AE03, no automatic promotion/Pine changes.

Review focus: nextopen HLC never read; last closed source context; shortbidtoask
obstacle conversion; original BookRule/IDs despite reused helper cloning; missing
nextopen disabled family preserves normal account disposition; no gap source retry.
