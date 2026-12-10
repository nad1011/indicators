# H1 liquidity reclaim independent pre-run review

No outstanding Critical or Important findings after the pre-run physical-token
fix. Source, frozen spec/plan, tests and runner are ready for the declared run
after input checks. No account simulation was launched by reviewer; original
M5/source/account engines and input remain unchanged.

Important finding resolved before outcomes: initial rolling six-bar extrema
selected the earliest tie only inside the current window, refreshing physical
formation when an earlier equal-price bar rolled out. Frozen intent requires
retaining the original physical token throughout an unchanged-price plateau.
Primary fixed this with per-side cached price/formation, reset on every closure
and changed reference price; current six-bar known-at/reference window evidence
still advances. Independent fourteen-bar plateau regression now proves original
first observation is retained while the current completed window advances.

Verification: 14 supplied plus six independent adversarial cases passed, 20
total. Scoped source/tests/runner and scratch Ruff passed. Scratch:
`reports/nas100/h1-liquidity-reclaim-review/test_independent_review.py`.

Independent checks prove a newer weak pivot does not erase an older same-bar
qualified candidate, center age exactly 72 bars is usable and 73 expires,
consumed pivot cannot retry after weak failure, extreme future suffix cannot
change a prefix, and weak single opposite penetration retains valid protection.
Injected pivot fixtures isolate priority/expiry/consumption; supplied actual
two-wing pivot cases establish formation integration and following-bar timing.

References are known by sweep open; range requires six completed contiguous
bars after closure. Pivots are appended after current-bar context evaluation,
strictly exceed their four neighbors and retain original center/confirmation
clocks. Every penetrated reference is consumed, including weak/warmup failures;
all candidate pivots are examined, newest qualified per side wins. Penetrating
both sides cancels active context even if only one rejection qualifies. Active
age is measured from reclaim close, not reference age; 24 hours inclusive and
strict distal close rule are preserved. Unknown closure clears context/ATR;
third causal recurring signature may retain them, but every closure clears
references and rolling physical caches. Completed slope gate preserves active
evidence while neutralizing direction until aligned and 100 observations exist.

M5 bridge is the reviewed AA bridge, including same-hour gap freshness and no
future observations. Source adapter reuses reviewed IFVG/OB confirmations and
full union/sweep-leg regionalization, original forming tokens and .25 prior ATR
buffer. New context clocks/source identity do not refresh M5 structure. Cash
source and actual account admission filters remain distinct. Fixed 2.25R,
earned-plus-known-liquidity BE, full risk region locks and sizing remain unchanged.

Runner freezes AB01 range, AB02 pivot, AB03 pivot+slope, AB04 pivot+cash before
outcomes. H1/M5 context/source prefixes run at two cuts; contexts, decisions,
bridges, implementation snapshots and spec hash are exported. Base costs,
monthly 10000 reset, 9000 admission floor, risk 1%, max six, margin 4%, spread
floor 1.52 and financing remain in shared evaluator. Exact S04 comparison,
69 native hashes, quality binding, protected-file preservation and completed
output overwrite guard remain present. No stress run.

Fresh input diagnostic supplied by primary reports the expected recent hash;
signature absence is not a clean-data certificate. Preserve all 40 M5/958 H1
flags and recursive lineage. Same-provider resolution consistency is not
independent venue truth; reused history is not an untouched holdout. Before
publication, independently reconstruct raw H1 references/TR/closures/lifecycle,
disclose shared M5 scanner coupling and verify all actual accounts, paths, BE,
quality, exports, exact S04 and floor/margin behavior. Retain exploratory S04
unless combined objectives pass.

## Completed actual-run review

Independent raw H1 context reconstruction, bridges and source replay passed:
10,887 contexts/profile, lifecycle journals 5,004/1,808/2,199/1,808, source
counts 2,735/772/454/257 and journals 2,849/772/454/772. Shared M5 scanner
coupling is disclosed. All 88 cycles, 60,743 paths and 342 BE updates passed;
entries/closed 937/929, 350/346, 215/213, 141/140. Planned sizing violations
are zero; full-month realized risk-budget overruns 56/28/20/12, all-cycle
57/28/20/12. AB01 has two and AB02 one proven realized flat gap-exit floor
breaches. AB01/AB02/AB03 each have one conservative margin counter, with no
surviving-position close-price margin breaches. No AB03/AB04 floor breaches.

Exact S04, all frozen manifest artifacts without exclusions, native 69 hashes,
169 snapshots, protected originals, quality lineage and exports pass. No
monetary run was rerun or frozen stream changed. All profiles fail joint goals;
retain exploratory S04. Evidence: audit scripts in
`reports/nas100/h1-liquidity-reclaim-review/`; results and detailed review in
`reports/nas100/h1-liquidity-reclaim-20261012/independent-audit.json` and
`review.md`.
