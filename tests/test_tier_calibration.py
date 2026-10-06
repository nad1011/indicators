from dataclasses import replace

import pytest
from test_research import bars, setup
from test_research_search import SPEC

from indicators import tier_calibration
from indicators.research import Costs
from indicators.research_search import ExitRule, build_episode


def test_lower_tier_open_position_cannot_hide_overlapping_high_tier_opportunity():
    data = bars([(100, 101, 99, 100), (100, 101, 99, 100), (100, 107, 99, 106)])
    first = setup(data, take_profit=106, tier="C")
    second = replace(first, setup_id="second", tier="S", inversion_time=data[1].close_time)
    episodes = [build_episode(s, data, SPEC, Costs(), ExitRule(hours=1)) for s in [first, second]]
    rows = tier_calibration.opportunity_rows(
        episodes, SPEC, data[0].open_time, data[-1].close_time.replace(hour=3)
    )
    assert len(rows) == 2
    assert {r["setup_id"] for r in rows} == {first.setup_id, second.setup_id}
    assert {r["tier"] for r in rows} == {"C", "S"}
    assert all(r["net_r"] == 3 for r in rows)


def test_future_closed_outcomes_cannot_change_frozen_tier_model():
    rows = [
        dict(
            setup_id=str(i),
            entry_time=f"2023-01-{i + 1:02d}T10:00:00+00:00",
            exit_time=f"2023-01-{i + 1:02d}T11:00:00+00:00",
            features={"strength": i},
            net_r=1 if i % 2 else -1,
        )
        for i in range(20)
    ]
    future = dict(
        setup_id="future",
        entry_time="2024-01-01T00:00:00+00:00",
        exit_time="2024-01-01T01:00:00+00:00",
        features={"strength": 1000},
        net_r=1000,
    )
    first = tier_calibration.fit_ridge(rows, "2024-01-01T00:00:00+00:00")
    second = tier_calibration.fit_ridge(rows + [future], "2024-01-01T00:00:00+00:00")
    assert first == second
    assert first["training_count"] == 20
    assert future["setup_id"] not in first["training_setup_ids"]


def test_open_training_position_does_not_supply_future_exit_label():
    closed = dict(
        setup_id="closed",
        entry_time="2023-01-01T00:00:00+00:00",
        exit_time="2023-01-01T01:00:00+00:00",
        features={"strength": 1},
        net_r=-1,
    )
    open_at_cutoff = dict(
        setup_id="open",
        entry_time="2023-12-31T23:00:00+00:00",
        exit_time="2024-01-01T01:00:00+00:00",
        features={"strength": 1},
        net_r=3,
    )
    model = tier_calibration.fit_ridge([closed, open_at_cutoff], "2024-01-01T00:00:00+00:00")
    assert model["training_setup_ids"] == ["closed"]
    assert tier_calibration.predict_r(model, {"strength": 1}) == -1


def test_duplicate_training_ids_and_nonfinite_features_are_rejected():
    row = dict(
        setup_id="same",
        entry_time="2023-01-01T00:00:00+00:00",
        exit_time="2023-01-01T01:00:00+00:00",
        features={"strength": 1},
        net_r=0,
    )
    with pytest.raises(ValueError, match="duplicate"):
        tier_calibration.fit_ridge([row, row], "2024-01-01T00:00:00+00:00")
    with pytest.raises(ValueError, match="finite"):
        tier_calibration.fit_ridge(
            [row | dict(features={"strength": float("nan")})], "2024-01-01T00:00:00+00:00"
        )


def test_model_rejects_exit_before_entry():
    row = dict(
        setup_id="bad",
        entry_time="2023-01-01T10:00:00+00:00",
        exit_time="2023-01-01T09:00:00+00:00",
        features={"strength": 1},
        net_r=3,
    )
    with pytest.raises(ValueError, match="exit"):
        tier_calibration.fit_ridge([row], "2024-01-01T00:00:00+00:00")


def test_entry_features_ignore_current_bar_spread_high_low_close():
    data = bars([(100, 101, 99, 100), (101, 102, 100, 101)])
    data = [replace(b, spread=5) for b in data]
    signal = setup(
        data,
        score=dict(
            sweep=dict(source=8, penetration=5, reclaim=5),
            mss=dict(body=15, body_range=5, break_distance=5),
        ),
        details={"atr_inversion": 2},
    )
    from indicators.research_search import CandleSeries

    first = tier_calibration.entry_features(signal, CandleSeries(data), SPEC)
    data[1] = replace(data[1], spread=1000, high=200, low=1, close=150)
    second = tier_calibration.entry_features(signal, CandleSeries(data), SPEC)
    assert first == second
    assert first["lagged_spread_r"] == 0.025
    assert first["opening_gap_r"] == 0.5
