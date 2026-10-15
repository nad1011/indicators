# Pre-session range reclaim independent pre-run review

No Critical or Important findings. Source, frozen spec/plan, supplied tests and
runner are ready for the declared monetary run after input checks. No account
simulation was launched by reviewer; no source, engine or input was changed.

Verification: 23 supplied plus 17 independent cases passed, 40 total. Scoped
Ruff passed for source, supplied tests and runner. Independent scratch tests:
`reports/nas100/presession-range-reclaim-review/test_independent_review.py`.

Independent cases check all three windows on weekdays immediately before and
after both 2026 DST transitions. Each reference comprises the exact preceding
60 minutes, is known at window start and expires after 90 minutes. Independent
nonuniform ATR arithmetic proves the sweep is excluded from the frozen prior
14 TR values. A below-threshold first body consumes the opportunity permanently;
a later completed H1 observation cannot rescue a failed first touch.

Mirrored F02 tests verify no same-bar confirmation, exact next-bar hold, extended
wick inclusion in the stop, preservation of initial sweep time/price/formation
token, and prefix equality after extreme future prices. A final source close at
window end is permitted for F01; an F02 hold opening at end expires explicitly.
Supplied cases cover missing/gapped reference, intrawindow gaps, two-sided first
penetration, exact tick/subtick comparison, weak/failed holds, stale/future H1,
cash windows, first tied boundary formation and zero-ATR doji rejection.

SL uses the swept boundary plus full observed sweep-to-confirmation OHLC leg,
with max(tick, .25 frozen ATR) rounded outward. The unrelated opposite reference
edge is excluded. Initial protected formation token remains unchanged even if
the hold extends its wick. Existing campaign ledger requires both original
boundary and protected formation clocks after prior actual entry for overlapping
region reuse; physical window identity consumes one opportunity. Unchanged
account expands the regional risk interval for executable fill and stop.

Runner freezes exactly F01..F04, implementation snapshots, decisions, contexts,
source evidence and spec hash, checks two prefix cuts/profile, retains original
S04 comparison and passes the unchanged fixed account to the base-cost evaluator.
Actual cash entry is separately checked by that account. The evaluator keeps
monthly resets, risk 1%, floor 90%, max six, margin 4%, historical spread floor
1.52 and financing. TP remains 2.25R and structural liquidity-rejection BE is
unchanged. No stress run is declared. Native raw files are hash checked and
completed outputs cannot be overwritten.

Fresh input diagnostic supplied by primary reports the expected recent DB hash
and no repeated signature. This is not a clean-data certificate; native M1/H1
consistency is same-provider evidence and reused history is not an untouched
holdout. All 40 M5/958 H1 flags must remain exposed. Before publication, actual
audit must independently reconstruct references/TR/decisions and every account
path, BE, fills, floor/margin, quality exposure and exports, prove exact S04
control, and distinguish realized breaches from conservative OHLC bounds.

## Completed actual-run review

Independent raw-row reconstruction and actual account audit passed. Source
scanner was not imported by reconstruction. Every source object and all
2,747/2,851/2,747/2,294 journals matched exactly; 10,887 H1 contexts matched
independent EMA20/50 calculations. All 88 new cycles, 3,274 paths and 25 BE
updates passed account/exposure/export checks. Source counts 100/20/40/66;
actual/closed trades 92/20/38/65. No floor breaches, planned-risk sizing
violations or realized loss-budget overruns. F01/F03 each have one conservative
margin-bound bar, both flat after exit; no surviving-position close-price
margin breaches. Exact S04 control, 69 native hashes, 167 implementation
snapshots and original-file preservation passed. All profiles fail goals;
F02 has only 20 actual trades. Retain exploratory S04.

Evidence: `reports/nas100/presession-range-reclaim-20261012/independent_audit.py`,
`reconstruct_source.py`, `independent-audit.json` and `review.md`. No account
simulation was rerun or immutable output changed by reviewer.
