# Quarterly causal expected-R tiers

Hypothesis: expected netR learned from prior completed Sweep→MSS→IFVG opportunities
can rank future opportunities more usefully than fixed heuristic tiers.

Three fixed management policies: TP3R/BE0.5, TP4R/BE0.5/bar5/buffer0.1 and
TP5R/BE0.5/bar7/buffer0.05; all trailing activates on best completed close>=1R,
flat16NY, original structure stop, next-open entry. Original scores remain intact.

Evaluation starts2023-04-06T17:20UTC after18months initial training and ends at
the cached cutoff2026-10-06T17:20UTC. Models refit every3calendar months. Fit only
certain independent opportunities whose entry is inside the declared training
window and whose predeclared deadline AND realized exit precede decisionTime−24h.
Training windows:12months,24months,expanding; ridge penalties10/100/1000.
Minimum100 reliable labels; model-unavailable signals remain in the ledger.

Training-only mean/scaling/coefficients and50/80/95% prediction quantiles. Features
are the current entry_features contract, which uses opening bid and only lagged
completed-bar spread. Forecast each signal once per policy/window/penalty before
selecting evaluation trades. No evaluation outcome informs fit or tier cuts.

Selection rules:all,B-or-higher,A-or-higher,S-only,predictedR>=0/0.1/0.2;
entry universes:all,all+H1aligned,NYcash+H1aligned.567 configurations in total.
Nine fixed heuristic controls:score0/55/65 × three management policies, NY/H1aligned.

Both costs evaluated separately with original1% account risk, rounded broker lots,
one position, current margin/swap proxies, conservative floating DD. >=160trades,
positive totalR/return, DD<=10%, no uncertainty/reserve failures required for
historical acceptance. Export all configurations, forecasts, training IDs/models,
rejection ledger and every scenario trade for accepted shortlist and controls.

Report original versus forecast tiers independently on uncensored opportunities;
do not sum independent opportunity equity or combine sample sizes across models.
All source history has previously been inspected: this is retrospective causal
replay, not untouched validation. No terminal orders or production Pine tier change.
