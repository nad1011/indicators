"""Opportunity cohorts for comparing tier labels without overlap censorship."""

import numpy as np

from indicators.domain import utc
from indicators.research_search import simulate_episodes


def opportunity_rows(episodes, spec, start, end, margin_rate=0.04, *, return_skipped=False):
    """Each opportunity gets its own10000-unit account; do not sum account equity.

    Lot/margin/entry-RR rejection and unresolved outcomes are retained as limitations.
    This is a diagnostic cohort, not a concurrently executable portfolio.
    """
    rows, seen, skipped = [], set(), []
    for episode in episodes:
        identity = episode["setup"].setup_id
        if identity in seen:
            raise ValueError("duplicate setup opportunity")
        seen.add(identity)
        result = simulate_episodes([episode], spec, start=start, end=end, margin_rate=margin_rate)
        rows.extend(result["trades"])
        if not result["trades"]:
            skipped.append(
                dict(
                    setup_id=identity,
                    cost_scenario=episode["cost_scenario"],
                    reason="margin_insufficient"
                    if result["skipped_margin"]
                    else "declared_boundary_or_lot_rule",
                    boundary_unresolved=result["boundary_unresolved"],
                )
            )
    ordered = sorted(rows, key=lambda row: (row["exit_time"], row["setup_id"]))
    return (ordered, skipped) if return_skipped else ordered


def fit_ridge(rows, cutoff, penalty=100):
    """Fit expected netR using only labels from exits strictly before the cutoff.

    Standardization is learned from training data. Caller supplies only features
    that were available at each historical entry. This is a research model, not
    a production tier replacement or a probability-of-win model.
    """
    boundary = utc(cutoff)
    if any(utc(r["entry_time"]) > utc(r["exit_time"]) for r in rows):
        raise ValueError("exit precedes entry")
    train = [r for r in rows if utc(r["exit_time"]) < boundary]
    ids = [r["setup_id"] for r in train]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate training setup IDs")
    if not train or not np.isfinite(penalty) or penalty <= 0:
        raise ValueError("closed training samples and positive penalty required")
    keys = sorted(train[0]["features"])
    if any(sorted(r["features"]) != keys for r in train):
        raise ValueError("consistent feature schema required")
    x = np.asarray([[r["features"][k] for k in keys] for r in train], dtype=float)
    y = np.asarray([r["net_r"] for r in train], dtype=float)
    if not np.all(np.isfinite(x)) or not np.all(np.isfinite(y)):
        raise ValueError("finite features and outcomes required")
    means = x.mean(axis=0)
    scales = x.std(axis=0)
    scales[scales < 1e-12] = 1
    z = (x - means) / scales
    intercept = float(y.mean())
    weights = np.linalg.solve(z.T @ z + penalty * np.eye(len(keys)), z.T @ (y - intercept))
    return dict(
        cutoff=boundary.isoformat(),
        penalty=penalty,
        features=keys,
        means=means.tolist(),
        scales=scales.tolist(),
        weights=weights.tolist(),
        intercept=intercept,
        training_count=len(train),
        training_setup_ids=ids,
    )


def predict_r(model, features):
    if sorted(features) != model["features"]:
        raise ValueError("prediction feature schema mismatch")
    values = np.asarray([features[k] for k in model["features"]], dtype=float)
    if not np.all(np.isfinite(values)):
        raise ValueError("finite features required")
    z = (values - np.asarray(model["means"])) / np.asarray(model["scales"])
    return float(model["intercept"] + z @ np.asarray(model["weights"]))


def entry_features(setup, series, spec):
    """Features known when the next M5 opening bid arrives.

    The opening bar's spread/high/low/close must never enter selection.
    Prior completed-bar spread is a lagged covariate, not a verified opening ask.
    """
    i = series.by_close[setup.inversion_time]
    prior, opening = series.bars[i], series.bars[i + 1]
    if opening.open_time != setup.inversion_time or prior.spread is None or spec.point is None:
        raise ValueError("contiguous entry and lagged spread metadata required")
    score, atr = setup.score, setup.details.get("atr_inversion")
    if not atr or atr <= 0:
        raise ValueError("entry ATR missing")
    initial_risk = abs(setup.entry - setup.stop_loss)
    return dict(
        sweep_source=score["sweep"]["source"] / 15,
        sweep_penetration=score["sweep"]["penetration"] / 5,
        sweep_reclaim=score["sweep"]["reclaim"] / 5,
        mss_body=score["mss"]["body"] / 15,
        mss_body_range=score["mss"]["body_range"] / 5,
        mss_break_distance=score["mss"]["break_distance"] / 5,
        smt_divergent=int(setup.smt_status == "divergent"),
        h1_aligned=int(setup.h1_status == "aligned"),
        h1_neutral=int(setup.h1_status == "neutral"),
        higher_liquidity=int(any(source != "M5" for source in setup.level_sources)),
        long=int(setup.direction == "long"),
        risk_atr=abs(opening.open - setup.stop_loss) / atr,
        opening_gap_r=abs(opening.open - setup.entry) / initial_risk,
        lagged_spread_r=prior.spread * spec.point / initial_risk,
    )
