# Target liquidity room independent pre-run review

No outstanding Critical or Important findings after the executable-spread fix.
Source/spec/plan/tests/runner are ready for the declared run after input checks.
No monetary simulation was launched or original account/source engine changed.

Important finding resolved before outcomes: room gate originally initialized
raw historical-spread bars while the account evaluator floors spread at 1.52.
That could give gate and actual account different executable entries/targets
and short obstacle quotes. Primary fixed the gate opening in historical mode to
max(raw spread, ceil(1.52/point)); raw obstacle geometry remains untouched.
Primary also replaced context-object identity comparison with stream index,
so passing identical M5/H1 context list objects cannot disable optional logic.

Verification: 14 supplied plus seven independent cases passed, 21 total. Scoped
source/tests/runner Ruff passed; scratch imports fixed and Ruff passed. Scratch:
`reports/nas100/target-liquidity-room-review/test_independent_review.py`.

Independent raw fixtures check pivot center age exactly 72 bars remains valid
and 73 expires; formation requires two completed right-wing bars. Daily reference
at open may be swept by that candle, but publication at close survives that
candle and is consumed on the next observed penetration. Exact 96-hour expiry
at close across a gap removes the day reference. Mirrored floor-spread target
tests prove equality admitted and one tick closer rejected with executable short
ask conversion; fixture prices use Decimal to avoid constructing a float-noisy
boundary. Nearest equal-price obstacle uses ID ascending and future context
cannot change a completed decision. Supplied tests cover first consumption,
daily replacement, gaps, missing next opens, future next-bar OHLC, source token/
stop preservation, explicit no-obstacle pass, and unchanged control objects.

Pivots are consumed using completed timeframe OHLC before current confirmation
is added. Gap clears pivot state but retains published daily references. Latest
day replaces previous daily levels; known-at/valid-until stay physical. H1
obstacles are consumed only on completed H1 observations. Gate uses signal-close
references and exact next contiguous opening price/spread; it never uses next-
bar high/low/close/volume. Opposing references strictly ahead of executable entry
are compared with fixed outward-rounded 2.25R; no target changes or room retries.
Child identity/rule/evidence preserve full stop regions, ATR, forming clocks and
physical execution priority. Shared D02 source and initializer are dependencies.

Runner freezes AC01 exact D02, AC02 M5/daily, AC03 adds H1 pivots, AC04 IFVG-only.
Raw obstacles and journal prefixes are recomputed independently at two cuts;
source prefixes compare confirmations strictly before cutoff where next open
exists. Parent source/decision/bridge and reference evidence are frozen alongside
implementation/spec hashes. Unchanged evaluator retains monthly 10000 reset,
9000 floor admission, 1% planned risk, max six, margin 4%, base costs/financing,
regional locks and original earned-plus-liquidity BE. No stress run. Exact D02
and S04 account controls, original preservation, native 69 hashes and completed
overwrite guard remain required.

Fresh integrity supplied by primary binds the expected recent DB hash; signature
absence is not a clean-data certificate. Retain all 40 M5/958 H1 flags and
recursive lineage. Same-provider consistency is not independent venue truth;
reused history is not an untouched holdout. Actual audit must reconstruct raw
obstacles/daily publication/room arithmetic independently, disclose shared parent
scanner, and verify every actual account/path/BE/risk/export/hash before publishing.
Retain exploratory S04 unless combined goals pass.

## Journal boundary convention and prepared actual audit

An additional independent characterization case confirms a pivot expiring at
the following bar open can have the identical timestamp as prior bar close.
Completed context prefixes remain exact; inclusive known-at journal filtering
is not universally prefix-exact across that two-phase boundary. Strict
known-at < cutoff journal comparison is phase-aware. Lifetime is deliberately
the completed snapshot convention: center age 72 at signal close remains an
obstacle for next-open admission. This reporting convention preserves frozen
outcomes; finite inclusive runner cuts do not prove universal equality.
All 22 supplied/independent cases pass after adding this characterization.

Prepared raw audit outside runner output independently reconstructs daily
publication, strict pivots, consumption, expiration and room arithmetic. Raw DB
comparison passed 956 daily references, 129,092 M5 events/67,610 journals and
10,887 H1 events/4,715 journals. Shared parent API remains disclosed. No account
simulation ran; actual audit waits for completed summary/manifest.

## Completed actual-run review

Independent raw obstacles and room arithmetic passed: 956 daily references,
129,092 M5 events/67,610 journals, 10,887 H1 events/4,715 journals, all 6,091
parent gate journals/profile and sources 5,869/447/413/364. Actual gate/account
entry/SL/target parity passed for all 1,046 AC02..AC04 entries. Shared D02 parent
replay is disclosed. All 88 cycles, 88,870 paths and 567 BE updates passed;
entries/closed 1,623/1,618, 375/372, 352/349, 319/316. Planned sizing violations
zero; full-month realized risk-budget overruns 96/23/22/19, all-cycle 97/23/22/19.

All seven floor months are proven realized flat gap exits: AC01 one, AC02..AC04
two each. AC01 has seven conservative margin counters, others zero; no
surviving-position close-price margin breaches. Exact AC01/D02 and S04 controls,
all frozen manifest artifacts, native 69 hashes, 170 snapshots, protected originals,
quality lineage and exports pass. No monetary rerun or frozen-stream change.
All fail joint goals; retain exploratory S04. Detailed results are in
`reports/nas100/target-liquidity-room-20261012/independent-audit.json` and
`review.md`; scripts stay in `reports/nas100/target-liquidity-room-review/`.
