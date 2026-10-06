# Intraday lifespan with frozen context forecasts

Intent: find a feasible base-derived strategy at1%accepted risk, steady/high netR,
floatingDD≤10%. The previous full-session A+ model had attractiveR but failed
uncertain-gap/financing gates. Avoid that exposure through **pre-entry** clock
and maximum lifespan decisions, never deleting an already-observed losing trade.

Hypothesis: bounded intraday liquidity windows and shorter exposure can retain
the sweep/reclaim move while limiting later-session/changing-liquidity exposure.
This is a separate retrospective experiment, not a repair of prior validation.

Use reviewed source context forecasts as fixed rankers. Source policiesTP3BE or
TP5bar7; schemasbase/geometry/regime/combined; training24months/expanding;
penalty100/300:32cohorts. SelectionpredR≥0 or A+; H1any/aligned. NYclock windows
London02:00–09:30,premarket06:00–09:30,extended06:00–16:00,cash09:30–16:00,
morning09:30–12:00. Entry window uses opening time (signal close), start inclusive,
end exclusive, DST-aware. Actual exposure maximum1/2/4/6elapsed hours; flat16NY,
sourceTP/BE/trailing fixed. Models forecast original source-policy netR, not
recalibrated shorter-horizon R; label this limitation explicitly.

32cohorts ×2rules ×2H1 ×5windows ×4lifespans=2,560configs. Heuristic controls:
2policies ×scores55/60/65(noSMTbonus) ×2H1 ×5windows ×4lifespans=240configs.
The original full-period TP5score65 control also remains visible for comparison.
Total2,800new configs; original previously viewed five-year cache and3.5year
evaluation2023-04-06→2026-10-06. No new data or production tier changes.

Before computing outcomes declare universe and full configuration grid. Export
all window/filter rejections (per selection, not repeated per lifespan), model
lineage hashes, all configurations with failure reasons, all entry-executable
opportunity IDs/rejections per target/lifespan/cost, shortlist actual accounts.
Uncertain outcomes remain failures. For shorter exposure uses original frozen
forecasts even under cost/delay stress. No future-prediction reselection.

Acceptance≥160trades,positive netR/cash,floatingDD≤10%,initial loss≤10%,zero
uncertainty/financing reserve breach. Stability provisional≥0.15meanR,positive
median20,≥60%positive rolling20/activequarters,bootstrap meanCI lower>0,≥75%positive
observed calendar-year bins (partial years disclosed). Requires stress in both
spread scenarios, cost/delay neighborhoods and opportunity block drawdown stress.
These are research thresholds, not user redefinition or guarantee of liveDD.
Original goal remains open until complete evidence; no orders.
