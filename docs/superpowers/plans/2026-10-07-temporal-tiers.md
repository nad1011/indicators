# Temporal tier research plan

**Goal:** Test tier discrimination using models fitted exclusively before decisions.
**Spec:** `docs/superpowers/specs/2026-10-07-temporal-tiers.md`.

- [x] Add failing tests for deadline embargo, training window, exclusion of uncertain
  labels, future-outcome invariance and training-only quantiles.
- [x] Implement `fit_temporal_ridge` and `forecast_tier` in `temporal_tiers.py`;
  preserve original scoring and use existing ridge/entry features.
- [x] Run targeted tests, full suite and Ruff; obtain independent review.
- [x] Declare567configuration grid and controls before account evaluations. Export
  every model/forecast/configuration, shortlisted trades and rejection reasons.
- [x] Verify time cutoffs, IDs, risk, account P/L and tier samples directly from artifacts.
- [x] Build Vietnamese report showing accepted or failed results and reused-data limits.

Account protection remains a separate following experiment; these models cannot
guarantee the live10% ceiling or complete the original trading goal by themselves.
