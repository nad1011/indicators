import pytest

from indicators import r_stability


def test_stability_counts_closed_trade_r_once_and_keeps_empty_calendar_quarters():
    trades = [
        {"entry_time": "2024-01-02T10:00:00+00:00", "net_r": 2.0},
        {"entry_time": "2024-01-03T10:00:00+00:00", "net_r": -1.0},
        {"entry_time": "2024-07-02T10:00:00+00:00", "net_r": 2.0},
    ]
    result = r_stability.measure(
        trades, "2024-01-01T00:00:00+00:00", "2025-01-01T00:00:00+00:00", window=2
    )
    assert result["mean_r"] == pytest.approx(1)
    assert result["total_r"] == 3
    assert result["max_losing_streak"] == 1
    assert result["active_quarters"] == 2
    assert len(result["quarters"]) == 4
    assert result["positive_quarter_fraction_all"] == 0.5
    assert result["median_rolling_r"] == 1
    assert result["yearly_r"] == {"2024": 3}


def test_rolling_r_and_losing_streak_are_chronological_and_zero_breaks_streak():
    values = [-1, -1, 0, -1, 3, -1]
    trades = [
        {"entry_time": f"2024-01-{i + 1:02d}T10:00:00+00:00", "net_r": value}
        for i, value in enumerate(values)
    ]
    result = r_stability.measure(
        trades, "2024-01-01T00:00:00+00:00", "2025-01-01T00:00:00+00:00", window=3
    )
    assert result["max_losing_streak"] == 2
    assert result["median_rolling_r"] == -0.5
    assert result["worst_rolling_r"] == -2
    assert result["bootstrap_mean_r_95"] is None


def test_small_samples_do_not_claim_rolling_stability_or_confident_win_rate():
    rows = [{"entry_time": "2024-01-01T10:00:00+00:00", "net_r": 1}]
    result = r_stability.measure(rows, "2024-01-01T00:00:00+00:00", "2025-01-01T00:00:00+00:00")
    assert result["median_rolling_r"] is None
    assert result["win_rate_95"][0] < 0.5
    assert result["bootstrap_mean_r_95"] is None


def test_block_bootstrap_reports_loss_uncertainty_even_with_positive_total():
    values = [-1] * 30 + [1.1] * 30
    rows = [{"entry_time": "2024-01-01T10:00:00+00:00", "net_r": v} for v in values]
    result = r_stability.measure(rows, "2024-01-01T00:00:00+00:00", "2025-01-01T00:00:00+00:00")
    assert result["mean_r"] > 0
    assert result["bootstrap_mean_r_95"][0] < 0
    assert result["bootstrap_mean_r_95"][1] > 0


@pytest.mark.parametrize("stamp", ["2024-01-01T10:00:00+00:00", "2024-02-01T00:00:00+00:00"])
def test_range_is_exact_not_just_same_calendar_quarter(stamp):
    with pytest.raises(ValueError, match="range"):
        r_stability.measure(
            [dict(entry_time=stamp, net_r=1)],
            "2024-01-15T00:00:00+00:00",
            "2024-02-01T00:00:00+00:00",
        )
