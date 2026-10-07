# Component Selection Implementation Plan

> **For agentic workers:** Use executing-plans inline, preserving the user's
> authorization for autonomous experimentation and continuous execution.

**Goal:** Test whether causal component gates increase R/month at1%risk/DD≤10%.
**Architecture:** Pure closed-signal flags and conjunction gates feed the existing
episode/account simulator. Separate the3R/month goal from previous screening.
**Tech Stack:** Python, pytest, existing MT5cache and HTML/Plotly reporting.
**Spec:** `docs/superpowers/specs/2026-10-07-component-selection.md`.

## Global Constraints

- Minimum3R average/month after costs, desired5R;1%risk;floatingDD≤10%.
- Original core/source unchanged;1position,nextopen;current margin4%proxy.
- 55gates×7universes×2stops×3policies=2,310,plus168controls;bothcosts.
- Already viewed history;no live-DD guarantee or tier probability claims.

## Review Focus

- Missing/nonfinite/out-of-domain score component fails required predicates.
- SMT/total/tier/futurefields do not alter component flags.
- Conjunction requires every selected predicate; contradictory source pair omitted.
- 180R/60months passes average gate;179.99R fails;partial bins not denominator.
- Invalid duration/nonfiniteR rejects goal evaluation instead of silently passing.

## Tasks

- [x] Write `tests/test_component_selection.py`: original component arithmetic,
      conjunction/missing/invalid domains, unknown/duplicate rules, score/SMT
      invariance; monthly180/179.99 thresholds and invalid duration/R. Observe RED.
- [x] Implement `src/indicators/component_selection.py`: `snapshot(setup)->dict`,
      immutable `ComponentGate(atoms:tuple)` with `allows(features)->bool`,
      `monthly_goal(total_r:float, months:float)->dict`; observe GREEN.
- [x] `scripts/run_component_selection_search.py`: declare before simulating,
      persist flags/membership/execution ledgers,2,478results; verify prior controls;
      stability on all historical passers; freeze unique shortlist and trade logs.
- [x] Independently review, punish frozen challengers where warranted; report
      Vietnamese counts/monthlyshortfall/risk and all limitations. Verify suite,
      Ruff, browser/links and localcommit; activegoal remains open unless achieved.

Ledger: four behavioral tests observed RED→GREEN; fullsuite203passed. Search
2,478accounts/42stability/8,154trades independently audited exact. Five frozen
validation designs:30scenarios/5,350trades/6,000newsequencepaths/4,000controls
reused after full episodeandpathhashes. Final independent review PASS. HTML6tables/8traces/
21links at1440/390px passes. Top47.914481R/0.798575monthly/DD5.786025%;DD95
10.245525%;minimum3R/month not achieved. Goalactive.

Ruling: preserve the existing feature branch/workspace and implement inline under
the user's authorization for autonomous experiments;no repeated designapproval.
Cost if wrong: additional localresearch artifacts need revision. Ruling: finish
frozen3challenger stress despite failure of3R/month to measure whether this new
entryarchitecture materially improves DD;do not keep expanding exit tuning on
the same universe. Cost if wrong: extra retrospective simulations without a
deployable method. Validation rerun after one lint-only declarationwording fix;
final artifacts/hashrefer to finalscript, notadditional independentpaths.
