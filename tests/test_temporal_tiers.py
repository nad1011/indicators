from dataclasses import replace
from datetime import UTC, datetime, timedelta

import numpy as np
import pytest

from indicators.temporal_tiers import fit_temporal_ridge, forecast_tier, forecast_window
from indicators.tier_calibration import predict_r

DECISION = datetime(2024, 1, 10, tzinfo=UTC)


def row(i, *, days=10, deadline_days=None, value=None, uncertain=False):
    exit_time = DECISION - timedelta(days=days)
    return dict(
        setup_id=str(i),
        entry_time=exit_time - timedelta(hours=1),
        exit_time=exit_time,
        deadline=DECISION - timedelta(days=deadline_days or days),
        net_r=float(i if value is None else value),
        features=dict(x=float(i)),
        outcome_uncertain=uncertain,
    )


def test_deadline_embargo_excludes_early_exit_from_late_planned_exposure():
    rows = [row(1), row(2), row(3, days=2, deadline_days=0.5)]
    model = fit_temporal_ridge(rows, DECISION, minimum_training=2)
    assert model["training_setup_ids"] == ["1", "2"]
    assert model["cutoff"] == (DECISION - timedelta(days=1)).isoformat()


def test_future_outcomes_cannot_change_model_or_tier_cuts():
    rows = [row(1), row(2), row(3, days=-10, value=10000)]
    base = fit_temporal_ridge(rows, DECISION, minimum_training=2)
    changed = fit_temporal_ridge(
        [*rows[:2], row(3, days=-10, value=-10000)], DECISION, minimum_training=2
    )
    assert base == changed
    assert forecast_tier(base, dict(x=4)) == forecast_tier(changed, dict(x=4))


def test_window_and_uncertainty_exclude_unavailable_training_labels():
    rows = [row(1), row(2), row(3, days=400), row(4, uncertain=True)]
    model = fit_temporal_ridge(rows, DECISION, training_months=12, minimum_training=2)
    assert model["training_setup_ids"] == ["1", "2"]
    assert model["training_start"] == "2023-01-10T00:00:00+00:00"


def test_tier_cuts_come_from_training_predictions_only():
    rows = [row(i) for i in range(1, 6)] + [row(10000, days=-3)]
    model = fit_temporal_ridge(rows, DECISION, minimum_training=2)
    predictions = [predict_r(model, r["features"]) for r in rows[:5]]
    assert model["tier_cutpoints"] == pytest.approx(np.quantile(predictions, [0.5, 0.8, 0.95]))
    assert forecast_tier(model, dict(x=100))["calibrated_tier"] == "S"
    assert forecast_tier(model, dict(x=-100))["calibrated_tier"] == "C"
    assert forecast_tier(model, dict(x=100))["model_decision_time"] == DECISION.isoformat()


def test_no_model_when_reliable_training_sample_is_insufficient():
    with pytest.raises(ValueError, match="insufficient"):
        fit_temporal_ridge([row(1), row(2, uncertain=True)], DECISION, minimum_training=2)


def test_missing_predeclared_deadline_is_rejected():
    r = row(1)
    r.pop("deadline")
    with pytest.raises(ValueError, match="deadline"):
        fit_temporal_ridge([r], DECISION, minimum_training=1)


def test_future_label_availability_cannot_remove_an_entry_forecast():
    from test_research import bars, setup
    from test_research_search import SPEC

    from indicators.research_search import CandleSeries
    from indicators.tier_calibration import entry_features

    data = bars([(100, 101, 99, 100), (100, 103, 99, 102), (102, 103, 101, 102)])
    data = [replace(b, open_time=b.open_time + timedelta(days=8), spread=5) for b in data]
    s = setup(
        data,
        score=dict(
            sweep=dict(source=8, penetration=5, reclaim=5),
            mss=dict(body=15, body_range=5, break_distance=5),
        ),
        details=dict(atr_inversion=2),
    )
    features = entry_features(s, CandleSeries(data), SPEC)
    training = [row(1) | dict(features=features), row(2) | dict(features=features)]
    future = row(3, days=-1) | dict(setup_id=s.setup_id, features=features)
    first_model = fit_temporal_ridge(training + [future], DECISION, minimum_training=2)
    no_label_model = fit_temporal_ridge(training, DECISION, minimum_training=2)
    first = forecast_window(
        first_model, [s], CandleSeries(data), SPEC, DECISION, DECISION + timedelta(days=1)
    )
    missing = forecast_window(
        no_label_model, [s], CandleSeries(data), SPEC, DECISION, DECISION + timedelta(days=1)
    )
    assert first == missing and set(first) == {s.setup_id}
