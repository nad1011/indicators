# Entry-context tiers, research only

Intent: improve the base's weak A/S discrimination toward steady, substantial
net R with full1% risk and floating account drawdown≤10%. Prior temporal ridge
models on14original features did not outperform the frozen heuristic comparator;
period/streak guards did not establish robust protection.

Hypothesis: geometry and volatility/session context distinguish whether a
Sweep→MSS→IFVG signal offers positive net R after stress costs. Test explanatory
ablations, not additional fitted historical calendar identities.

Feature schemas: base14; geometry adds continuous sweep penetration, MSSbody
and frozen-structure break, IFVGwidth, inversion body/close location, opening
distance from IFVG and elapsed sequence/zone age; regime adds NYclock sine/cosine,
cash-session flag, last12/72closed-bar true-range ratio, signed12/72bar momentum,
12bar efficiency. Combined adds both groups and predeclared interactions of
geometry/risk with trend alignment, NYcash and volatility. Every market input
is known at next opening bid; opening high/low/close/spread and all later bars
are excluded. Lagged spread is a cost covariate, not verified opening ask.

Data: original previously viewed five-year cache only; no new tuning on the
unused2021period. Evaluate2023-04-06→2026-10-06. Training24months/expanding,
quarterly refit, penalties30/100/300, training-only normalization/tier quantiles,
≥100certain labels and24h deadline+realized-exit embargo. Expected netR models,
not win probabilities. Forecast API accepts no outcome/episode ledger.

4schemas ×3exit policies ×2windows ×3penalties ×4selection rules ×3universes
=864configurations. Rules predictedR≥0/0.1/0.2/A+; universes all/H1aligned/NYcash
and H1aligned. Policies unchanged TP3BE/TP4bar5/TP5bar7.9score0/55/65 heuristic
controls, plus direct comparisons to original temporal artifacts in their same
period. Declare grid before evaluations and retain all forecasts/model IDs,
rejections, configurations, selected account trades and blocked/overlap limits.

Historical gates unchanged≥160trades, positive cash/R, floatingDD≤10%, initial
loss≤10%, no uncertain outcomes or financing-reserve breaches. Analyze rolling
20trade and quarterly R, bootstrap mean intervals, parameter neighborhoods and
execution friction. Any candidate remains retrospective until independent
forward observations. No production Pine changes and no MT5 orders.
