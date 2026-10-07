from datetime import timedelta

import pytest
from test_temporal_tiers import DECISION, row

from indicators.direct_ifvg_temporal import (
    account_goals,
    forecast_available,
    label_rejection,
    quarterly_boundaries,
)
from indicators.temporal_tiers import fit_temporal_ridge


def test_reserve_breaches_never_become_training_labels_and_tolerance_matches_account():
    base = dict(uncertain=False, financing_points=0, financing_reserve_points=0)
    assert label_rejection(base) is None
    assert label_rejection(base | dict(uncertain=True)) == "uncertain_opportunity"
    assert label_rejection(base | dict(financing_points=2e-9)) == "financing_reserve_exceeded"
    assert label_rejection(base | dict(financing_points=0.5e-9)) is None


def test_forecasts_exist_without_future_labels_and_model_time_cannot_be_backdated():
    model = fit_temporal_ridge([row(1), row(2)], DECISION, minimum_training=2)
    records = [
        dict(
            setup_id="unlabeled",
            signal_time=DECISION + timedelta(hours=1),
            features=dict(x=3),
            unavailable_reason=None,
        ),
        dict(
            setup_id="missing",
            signal_time=DECISION + timedelta(hours=2),
            features=None,
            unavailable_reason="gap",
        ),
    ]
    rejected = []
    got = forecast_available(model, records, DECISION, DECISION + timedelta(days=1), rejected)
    assert set(got) == {"unlabeled"}
    assert got["unlabeled"]["model_decision_time"] == DECISION.isoformat()
    assert rejected == [
        dict(setup_id="missing", signal_time=records[1]["signal_time"], reason="gap")
    ]
    with pytest.raises(ValueError, match="decision"):
        forecast_available(model, records, DECISION - timedelta(days=1), DECISION)


def test_first_fit_is_at_evaluation_then_calendar_quarters_and_exact_end():
    from datetime import UTC, datetime

    start = datetime(2022, 10, 6, 17, 20, tzinfo=UTC)
    end = datetime(2026, 10, 6, 17, 20, tzinfo=UTC)
    boundaries = quarterly_boundaries(start, end)
    assert boundaries[0] == start and boundaries[-1] == end
    assert len(boundaries) == 18
    assert boundaries[1] == datetime(2023, 1, 1, tzinfo=UTC)
    assert all(d.day == 1 and d.hour == 0 and d.month in (1, 4, 7, 10) for d in boundaries[1:-1])


def test_four_year_net_r_and_zero_day_denominator_are_used_in_full_account_gate():
    base = dict(
        trade_count=1034,
        total_r=144,
        max_equity_drawdown_pct_upper=9,
        max_loss_from_initial_pct=3,
        return_pct=20,
        uncertain_trades=0,
        risk_reserve_breaches=0,
    )
    got = account_goals(base, 1034, 48)
    assert got["monthly_goal"]["passed"]
    assert got["frequency_gate"]["average_trades_per_market_day"] == 1
    assert got["combined_historical_gate"]["passed"]
    assert not account_goals(base | dict(trade_count=1033), 1034, 48)["combined_historical_gate"][
        "passed"
    ]
    assert not account_goals(base | dict(total_r=143), 1034, 48)["combined_historical_gate"][
        "passed"
    ]
    assert not account_goals(base | dict(uncertain_trades=1), 1034, 48)["combined_historical_gate"][
        "passed"
    ]
