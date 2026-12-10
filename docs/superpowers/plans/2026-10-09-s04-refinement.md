# S04 refinement implementation plan

> Execute inline with executing-plans; preserve frozen originals. No subagents.

Goal: verify the user's region/SL/daily-coverage feedback and compare a finite
set of causal variants without silently replacing S04.

Spec: ../specs/2026-10-09-s04-refinement-design.md
Architecture: separate research source transforms and campaign account fork,
original management/cost accounting retained, one runner and standalone report.
Tech: Python, pytest, gzip JSON/CSV, existing account/replay components.

- [x] Confirm input signature/hash and M1 resolution reconciliation; retain flags.
- [x] Tests first: accepted-region lock survives exit, rejects repeat sweep and
  overlapping region, allows genuinely new context/sweep or separate region;
  financial denial does not consume a region; control reproduces original engine.
- [x] Implement src/indicators/s04_refinement.py and isolated account fork.
  Test sweep-leg/pivot protection, short symmetry, gap and prefix causality.
- [x] Implement scripts/run_s04_refinement.py: regenerate original source, assert
  frozen geometry equality, rebuild all original monthly accounts exactly, run
  five preregistered variants, preserve quality and export auditable journals.
- [x] Verify accounting/risk/floor/campaign chronology and summarize all profiles
  into report.html, summary.json, monthly.csv, trades.csv, declarations/hashes.
- [x] Run scoped tests, project tests and Ruff; record results and limits.
- [x] Retain S04 unless promotion criteria all pass. Port only an eligible
  explicitly reported successor; otherwise report unmet requirements clearly.

Review: avoid future swing confirmation, same-bar exit funding, treating a
rejected setup as region consumption, lifetime overlap chains, lookahead in
fallback H1, claiming reused history or same-provider M1 is fresh validation.

Execution ledger: baseline/source exact; all5profiles rejected by preregistered
promotion conditions; original S04 and Pine hashes unchanged. Finite study
finished without new grid or stress. Added saved-journal finalizer to satisfy
all-source-disposition and daily/weekly reporting requirements. Ruling: count
win only above1e-8 USD like original monthly_consistency; preserve primary
manifest and summaries, correct BE numerical dust in report only. No account
simulation changed. Independent review cleared after export fixes;13new tests
and30browser selection combinations passed. Full test result in verification.json.
