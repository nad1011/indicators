# AE03 replacement opening retest source — research only

Active user goal: continue until a new strategy fulfills profit/win/frequency/
consistency requirements, including new strategy research. Previous turn made
progress: AN/AO completed actual studies and independent audits; none meets joint
requirements. Goal remains active. Latest selected base is AE03, not S048.389R.

Hypothesis: waiting for an opening-range breakout to retest and hold its boundary
can reduce chasing extended breaks. Completed H1 trend at retest and original
break are alternative context gates. This changes opening source timing and
candidate population, rather than adding more body/room parameters. Retain S04
original source plus one alternative opening source in a SINGLE shared account.
No summing standalone source profits. Compare against exactAE03control.

Reuse immutable opening_range.scan RangeRule(entry='retest',trend_filter=False)
and its full journals. Three initial M5 bars in fixed03:00/09:30/14:00NY windows;
03/14 are clock proxies. Earliest qualifying .5priorM5ATR directional break
freezes original breakATR; then at most six later M5bars to retest edge and
close >=tick beyond it in direction with positivebody. Close back inside cancels;
gap/windowexpiry cancels. Same breakout candle cannot retest. Existing scanner
waits through touches that do not qualify; this study deliberately preserves
that immutable original behavior, not claiming every firstweak touch consumes.
At most one retest source per window; no retry after source/account refusal.

AP01 EXACT AE03: S04 + original O02 directbreak/H1 source. AP02 S04+original O03
retest withoutH1. AP03 AP02 with completed freshH1EMA20slope at retest source.
AP04 AP03 with completed freshH1EMA20slope at original break also. Four profiles
predeclared before AP outcomes; no ANquality/AOroom/target/grid/cash filter.

Retest adapter matches unique formation journal first_break_waiting_retest by
original rangeID; source clock must be after break and match an entry journal
completed_session_range_confirmation. Original break ATR in source unchanged.
Use bisect last observed_at <= decisionclock, freshness at least clock's completed
hour boundary, exactly as original O02. AP03/04 reject stale/missing/wrongcontext;
do not rescan or refresh source after rejection. Invalid family/mode/context
order/duplicate/missingbreak/entryjournal rejects malformed input.

Disabled AP02 retains same original retest source objects. Filtered accepted
sources retain original IDs, formation extremes, ATR, stopregions, priority and
execution ordering; only attach explicit source/break known H1 context fields
and h1_status to these new retest parents. Original immutable opening scanner and
S04/fixedaccount/management/DB/Pine unchanged. Prepare with exact BookRule() via
prepare_source family opening; physical same-direction/close merge before global
account. Original range forming times cannot be refreshed to unlock overlap.

SL outside original full observed openingrange formation-through-retest leg plus
max(tick,.25 frozen breakATR), outward ticks; S04 original IFVG/OB/sweep/originunion.
Actual nextopen fixes TP permanently2.25R. Risk1% sizes lots only, monthly10000reset,
9000admissionfloor/max6/margin4%. BE unchanged separate earlier executableclose>1R
then knownprior-six liquidity sweep/rejection/oppositebody>=.25originalATR,
nextopen effect. Global fullriskunion oneactualfill; overlap reuse requires both
original extrema after actualfill, liveoverlap blocked eitherdirection. No
stress/partials/timeexits/trailing/targetextensions/engine mutations.

Goals meanmonthlynet>4accountR,median>=0, roughly50actualentries (40–60 reference),
wins>AE0333.7968%, positive>=14/21 preferably improved, fewer emptydays/stabler
monthlyprofits. Any floor/actualmargin/risk/region failures prevent promotion.
AP01 provenAE03gapfloor8985.34372/4actualclosemarginbars disclosed; correct1% planned
admission cannot guarantee realizedgaploss. Do not claim bestwins alone achievesgoal.

Fresh exactrecentdiagnostic/native69hash before88newactualcycles once; originalS04
andAP01AE03source+22cycleparity; originalO03sourceparity. Frozen originalparents,
allbreak/retest/contextgate/mergejournals/tworealprefixes/spec/snapshot. Preserve
40M5/958H1flags/recursive lineage/Dec2024warmup/Jan2025–Sep2026full21months and
partialOct separate. Sameprovider M1 consistency is not independenttruth; reused
history has no untouchedholdout. Independentpre-run and fullsource/account/path/
BE/risks/floor/actualmargin/quality/export/hash audit plus primaryrerun before
publication. TDD mirroredcausalbreak/sourcecontexts,freshness,equality,prefix,
originalobjects/ATR/tokens/malformedjournals; no monetaryresimulation.
