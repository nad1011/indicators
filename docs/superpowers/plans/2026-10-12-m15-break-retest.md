# M15 Break Retest Implementation Plan

> Workflow: executing-plans inline; requesting-code-review pre-run and actual audit.
> User continuous research authorization; existing feature branch, no commits.

**Goal:** Test direct first M5 rejection of completed M15 broken pivot.
**Architecture:** reuse frozen AF context; isolated retest source and original
fixed account/BE/evaluator; full observed protected leg and original M15 tokens.
**Tech Stack:** Python/Decimal/dataclasses/pytest/GZ/CSV/HTML.
**Spec:** ../specs/2026-10-12-m15-break-retest-design.md

## Global constraints

TP2.25R immutable; liquidity-rejection BE only; full structural SL+.25original
M5ATR/tick. Monthly10000/9000/risk1%/max6/margin4%/base costs; no stress. Original
files/database and AF context untouched; fresh input evidence and all flags.

## Tasks

- [x] RED tests/test_m15_break_retest.py mirrored nextbarfirsttouch/rejectno
  retry/contextreplacement/gap/TTL/strictclosevswick/ATRpriorM5/originaltokens/
  wholeleg/prefix/H1andcashseed/pending/actualentryrule. Run absentmodule RED.
- [x] Implement src/indicators/m15_break_retest.py RetestRule/scan. Return
  setups,decisions,m15_context; known_at decisions and frozen physical tokens.
  GREEN/fullsuite/scopedRuff; independent adversarial pre-run reviewer.
- [x] scripts/run_m15_break_retest.py declares AG01..04, freezes originalS04,
  H1/M15/rawquarters/BOS/source journals/prefix/snapshots/spec. Fresh diagnostic,
  native69 hashes; actual88cycles once/exactS04/overwriteguard.
- [x] Independent rawFSM/source/leg/allaccount/BE/locks/risk/floor/margin/quality/
  export/hash audit and primaryrerun; no monetary resimulation.
- [x] Only audited finalizer/browser/frozenhash/verification/results updates;
  retain S04 if joint goals fail. Continue authorized structurally distinct
  research without changing criteria or promoting unverified output.

## Review focus

Developing quarter and future pivots cannot seed source; BOS candle cannot touch
itself. Weak first touch consumes forever. Source context/currenthour/gap/cash
failures cannot re-arm one physical pair. M5ATR excludes BOSclose bar and remains
frozen at retest. Leg starts protective center OPEN, no inferred gaps. Both
tokens are actual M15 centers; confirmed clocks/BOS/retest never freshen them.
Pending direct-retest source is separate from M5IFVG/OB sources, shared contexts
are disclosed. Cash actualopen checked independently by fixed account.
