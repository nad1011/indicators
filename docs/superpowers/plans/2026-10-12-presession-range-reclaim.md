# Pre-session Range Reclaim Implementation Plan

> Required workflow: executing-plans; requesting-code-review before account run
> and after actual audit. No new implementer agents. No commits requested.

**Goal:** Evaluate a known pre-session range sweep with protective leg SL.
**Architecture:** Isolated source FSM plus runner; unchanged fixed account and
liquidity BE. Reuse completed H1 timeline only for F03.
**Tech Stack:** Python/dataclasses/Decimal, pytest, CSV/GZ, existing HTML renderer.
**Spec:** ../specs/2026-10-12-presession-range-reclaim-design.md

## Global constraints

TP2.25R immutable; structural SL+.25originalATR/tick; risk1%/reset10000/floor9000/
max6/margin4%; fullregion locks; base costs only; allqualityflags retained.

## Tasks and verification

- [x] RED tests tests/test_presession_range_reclaim.py: mirrored reclaim and
  exacttick/subtick/body/quarter; complete12barreference/firsttie/DST; firstweak
  touch consumes; twosided consumes; F02 exactnext/nointrabar/failedhold/gap;
  latestH1/cash actualgate; SLleg/reference token immutability; futureprefix.
- [x] Implement src/indicators/presession_range_reclaim.py RangeReclaimRule/scan;
  GREEN/Ruff; independent pre-run review incl not-yet-known reference/holdtokens.
- [x] Fresh inputintegrity; scripts/run_presession_range_reclaim.py frozen
  F01..F04 source/context/journals/implementation evidence; actual S04control
  and88newcycles once. Do not overwrite finished outputs.
- [x] Independent rawsource and allactualaccount audit; primary rerun, fullsuite/
  scopedRuff; distinguish truefloor/margin from simultaneousOHLCbounds.
- [x] Publish audited monthly/trades/overview; browser/hashcheck, record actual
  counts/goalfailure honestly. No change to original Pine unless jointgoals met.

## Review focus

Reference must end by sessionstart;12 exact bars across DST. First penetrated
boundary consumes opportunity even on failure. F02 pending-at-barstart prevents
terminalbar retry. SL may include laterwick but originalinitialsweeptoken cannot
be freshened. FuturecompletedH1 must not license a pastsource. Original S04control
exact and same-provider/reusedhistory limitations explicit.

Completed:23supplied+17independenttests;88cycles/215closedfills/3274paths/25BE independentrawsource andaccount audit/primaryrerun passed. Allfailjointgoals; originalPine unchanged.
