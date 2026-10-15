# Order Block Monthly Implementation Plan

Execution: inline under existing research authorization. Never Astra.
Spec: docs/superpowers/2026-10-08-order-block-research.md.
Architecture: independent closed-bar M5 source; existing audited account
engine, isolated explanatory journal and existing monthly report template.

- [x] TDD source `order_block.py`: `BlockRule(entry='near')`,
  `scan(bars,contexts,spec,rule)` returns setups/decisions/context_events.
  Mirrored displacement/last opposing block/retest/range/body threshold,
  prefix/future/gap/H1/age/expiry/sweep/used-block and known SL tests.
  `regionalize(setup,bars,spec,mode)` block/origin, exact outward rounding;
  `entry_reason(setup,actual_entry)` explicit evidence, no fabricated FVG.
- [x] TDD isolated journal and runner8new+2exactP01/P02controls; real account
  next-open,1%risk,fullTP,BE/monthly/P&L/exporttext regression. Scoped Ruff,
  full suite and independent preflight before retained single primary run.
- [x] Independent source/H1 first eligible decision reconstruction, four
  new geometry policies plus control; author account/admission and reviewer
  account including exact raw/public controls. Keep all violations.
- [x] Browser and monthly/year exports, average/reset/hash/HTTP checks;
  readable results and ledger. Objective remains unmet unless all goals
  have actual current evidence.

Review focus: no future block selection or ATR; duplicate displacement
cannot recreate same block; both-sided sweep; expiry first confirmation;
gap or stale H1; optional fvg_time must not fabricate a FVG; SL buffer uses
displacement ATR; control path remapping must be exact.
