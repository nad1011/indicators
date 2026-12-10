# Scale-out research implementation plan

> **For agentic workers:** Use superpowers:executing-plans for inline implementation.

**Goal:** Test whether causal partial profit taking improves R and account drawdown.

**Architecture:** A separate `scale_out.py` transforms a whole-position episode
at its actual allocated lot size. `simulate_episodes` accepts an optional
transform after sizing; all account sequencing and initial risk remain centralized.

**Tech Stack:** Existing Python dataclasses, OHLC fixtures, pytest and research cache.

**Spec:** `docs/superpowers/specs/2026-10-07-scale-out-research.md`.

## Global constraints

Risk fraction 0.01; floating DD acceptance <=10%; next-open partial after closed
signal only; minimum/step broker lots; separate cost scenarios; retrospective only.

## Review focus

- A high touch without close confirmation must not arm a partial.
- A stop/target hit at next open must close the whole position first.
- Fractional lots must not create an unexecutable remainder.
- Realized partial P/L must appear in both final P/L and floating equity.
- Financing and adverse slippage must apply to each closed leg proportionally.

## Task 1: Partial execution and equity

- [x] Add failing behavioral fixtures in `tests/test_scale_out.py`: long/short
  next-open fills, high-only nontrigger, adverse gap priority, minimum lots,
  cost allocation and actual 1% risk/account results.
- [x] Run `.venv/Scripts/python.exe -m pytest tests/test_scale_out.py -q` and see RED.
- [x] Implement `ScaleOutRule` and `scale_out_episode(ep, series, spec, costs, rule, lots, swap=None)`
  in `src/indicators/scale_out.py`; add optional `episode_transform` in
  `research_search.simulate_episodes` after lot/margin checks.
- [x] Run targeted tests, full pytest and Ruff; obtain independent review.

## Task 2: Retrospective experiment and plain-language report

- [x] Run declared target/partial threshold/fraction combinations with both costs;
  export every configuration and exact selected fills.
- [x] Verify account and risk accounting against the artifacts. Compare current
  candidates using net R, drawdown, sample and stability, not win rate alone.
- [x] Publish a local Vietnamese HTML report, smoke-check desktop/mobile and links.
- [x] Record acceptance evidence and remaining forward-validation limitations.
