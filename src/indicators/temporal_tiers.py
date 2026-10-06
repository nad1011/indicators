"""Purged quarterly research forecasts; source history may still be reused."""

from datetime import timedelta

import numpy as np
import pandas as pd

from indicators.domain import utc
from indicators.tier_calibration import entry_features, fit_ridge, predict_r


def fit_temporal_ridge(
    rows,
    decision_time,
    penalty=100,
    training_months=None,
    minimum_training=100,
    embargo_hours=24,
):
    """Only labels and predeclared deadlines strictly before the embargo can train."""
    decision = utc(decision_time)
    if embargo_hours < 0 or not np.isfinite(embargo_hours):
        raise ValueError("finite nonnegative embargo required")
    if minimum_training < 1 or not isinstance(minimum_training, int):
        raise ValueError("positive minimum training count required")
    if training_months is not None and (
        not isinstance(training_months, int) or training_months < 1
    ):
        raise ValueError("positive training months required")
    cutoff = decision - timedelta(hours=embargo_hours)
    left = (
        (pd.Timestamp(decision) - pd.DateOffset(months=training_months)).to_pydatetime()
        if training_months is not None
        else None
    )
    if any("deadline" not in r for r in rows):
        raise ValueError("predeclared deadline required")
    train = [
        r
        for r in rows
        if not r.get("outcome_uncertain")
        and utc(r["entry_time"]) <= utc(r["exit_time"]) < cutoff
        and utc(r["deadline"]) < cutoff
        and (left is None or utc(r["entry_time"]) >= left)
    ]
    if len(train) < minimum_training:
        raise ValueError("insufficient reliable training labels")
    model = fit_ridge(train, cutoff, penalty)
    predictions = [predict_r(model, r["features"]) for r in train]
    model.update(
        decision_time=decision.isoformat(),
        training_months=training_months,
        training_start=left.isoformat() if left else None,
        embargo_hours=embargo_hours,
        tier_cutpoints=np.quantile(predictions, [0.5, 0.8, 0.95]).tolist(),
    )
    return model


def forecast_tier(model, features):
    value = predict_r(model, features)
    cuts = model["tier_cutpoints"]
    label = (
        "S" if value >= cuts[2] else "A" if value >= cuts[1] else "B" if value >= cuts[0] else "C"
    )
    return dict(
        predicted_r=value,
        calibrated_tier=label,
        model_cutoff=model["cutoff"],
        model_decision_time=model["decision_time"],
    )


def forecast_window(model, setups, series, spec, start, end, *, rejected=None):
    """Entry forecasts do not accept an outcome/episode ledger as input."""
    result = {}
    for s in setups:
        if not utc(start) <= s.inversion_time < utc(end):
            continue
        try:
            features = entry_features(s, series, spec)
        except ValueError as error:
            if rejected is not None:
                rejected.append(
                    dict(
                        setup_id=s.setup_id,
                        signal_time=s.inversion_time,
                        reason="entry_features_unavailable:" + str(error),
                    )
                )
            continue
        result[s.setup_id] = forecast_tier(model, features) | dict(features=features)
    return result
