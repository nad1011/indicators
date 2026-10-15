# M15 protective swing independent pre-run review

No Critical or Important findings. Source, frozen spec/plan, tests and completed
runner are ready for the declared run after input checks. No monetary account
simulation was launched or production/source/account engine changed by reviewer.

Verification: initial 13 supplied plus five independent cases passed, 18 total;
primary subsequently added two supplied cases and confirmed all 20 pass. Scoped
source/tests/runner and scratch Ruff passed. Scratch:
`reports/nas100/m15-protective-swing-review/test_independent_review.py`.

Independent nonuniform three-bar OHLC reconstruction verifies first open,
observed maximum/minimum and terminal close, exact source clocks, and removal
of an incomplete quarter without inference. Aggregation does not supply volume;
this experiment uses price/clock evidence only. Mirrored independent full-leg
cases prove intermediate adverse wicks widen union and stop, buffer stays .25
original M5 ATR/tick, stop cannot tighten, and original M5 structure, campaign
evidence, execution priority and ATR stay unchanged. Independent ID ties choose
ascending physical ID; future context cannot change the completed source. A
same-quarter M5 gap rejects protection from the prior quarter observation.

Supplied tests cover strict two-wing confirmation, equal-neighbor rejection,
wick/equality versus strict M15 close failure, center-age exactly three hours
and following-quarter expiry, missing-quarter reset, source/reference prefix
equality, optional structural fallback/required rejection/control identity,
future known-at and nonadverse pivot exclusion, and center geometry mismatch.
Context decisions use completed-quarter clocks, so close/invalidation does not
read developing M15 prices. Selection requires the exact latest completed
quarter and observation after M5 gap; center itself must start after that gap.
Age is rechecked at source close, including sources between quarter boundaries.

Selected center's original three M5 bars must match clocks and aggregate extrema.
Every OHLC through source close enters a contiguous protective leg; union retains
original full M5 protection. Entire union becomes campaign risk region. A new
protective pivot does not refresh original forming clocks or campaign evidence.
Missing optional protection keeps existing buffered structure; required policy
rejects once. Physical source priority stays unchanged. Target remains fixed
2.25R and unchanged account computes executable rounded stop/target from fill.

Runner declares AD01 exact D02, AD02 optional M15, AD03 required M15 and AD04
S04-context/full-original-M5-leg plus optional M15. Parent geometry preparation
uses reviewed shared source APIs; coupling must remain disclosed. It freezes
quarters, contexts, all lifecycle/parent/source journals, spec and implementation
snapshots. M15/source prefixes, exact D02/S04 controls, preserved originals,
69 native hashes, quality binding and completed-output overwrite guard are
present. Fixed evaluator retains monthly10000/9000 admission, plannedrisk1%,
max6, margin4%, base historical spreadfloor1.52/financing, full risk locks and
original earned-plus-known-liquidity BE. No stress run or automatic promotion.

Fresh input supplied by primary binds expected recent hash; absence of repeated
signature is not a clean-data certificate. Preserve 40 M5/958 H1 quality flags
and recursive lineage. Same-provider consistency is not independent market
truth; reused history is not an untouched holdout. Actual audit must independently
reconstruct raw M15 aggregation/pivots/geometry and every account path/BE/risk/
quality/export/hash before publication. Retain exploratory S04 unless all joint
objectives pass.

## Completed actual-run review

Independent raw aggregation/pivot lifecycle and source geometry passed:
42,548 M15 quarters/contexts, 20,887 lifecycle journals, sources
5,869/5,869/4,083/1,219 and journals 6,091/6,091/6,091/1,228. Shared D02 and
AD04 S04 parent preparation are disclosed. All 88 cycles, 243,994 paths and
1,191 BE updates passed; entries/closed 1,623/1,618, 1,299/1,287, 1,065/1,054,
422/419. Planned sizing violations zero; full-month realized budget overruns
96/94/101/30, all-cycle 97/95/102/30.

AD01 has one and AD02 two proven gap-price equity floor breaches. Two are flat
realized losses; AD02 April 2026 is marked equity 8,904.44 with balance 9,208.96
and one surviving position. AD03/AD04 no floor breaches. AD01 seven conservative
margin counters, others zero; no surviving-position close-price margin breaches.
Exact AD01/D02/S04, all frozen manifest hashes, native 69 hashes, 171 snapshots,
protected originals, quality lineage and exports pass. Separate weekly export
check matched all 520 rows. No monetary rerun or frozen-stream change. All fail
joint goals; retain exploratory S04. Results/detail:
`reports/nas100/m15-protective-swing-20261012/independent-audit.json`, `review.md`;
audit scripts stay in `reports/nas100/m15-protective-swing-review/`.
