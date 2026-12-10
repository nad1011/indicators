from indicators.h1_m5_reporting import rows_for_report, summary


def test_report_uses_daily_histogram_and_strict_net_monthly_goal():
    row = dict(
        id="one",
        config=dict(source_id="source", stop_mode="ifvg", maximum_positions=2),
        cost="the5ers_stress",
        result=dict(
            trade_count=9,
            total_r=360,
            return_pct=20,
            max_loss_from_initial_pct=5,
            unresolved_open_positions=0,
            monthly_r={"2026-01": 360},
        ),
        goal=dict(
            numerical_goals=dict(passed=False, average_net_r_per_month=6),
            frequency=dict(
                average=3,
                fraction_at_least_three=2 / 3,
                histogram={"0": 1, "3": 1, "6": 1},
                deficient_days={"b": 0},
            ),
            data_confidence=dict(passed=True, reasons=[]),
        ),
    )
    board = dict(rows=[row], numerical_passes=0)
    out = summary(board)
    assert out["numerical_passes"] == 0
    assert out["best_stress_r_per_month"] == 6
    assert out["best_stress_deficient_days"] == {"b": 0}
    assert out["best_stress_histogram"] == {"0": 1, "3": 1, "6": 1}
    assert rows_for_report(board)[0]["daily_fraction"] == 2 / 3
    assert rows_for_report(board)[0]["net_monthly_r"] == 6
