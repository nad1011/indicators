"""Report projection keeps funded frequency and raw capacity separate."""


def rows_for_report(board):
    return [
        dict(
            id=r["id"],
            source_id=r["config"]["source_id"],
            stop_mode=r["config"]["stop_mode"],
            maximum_positions=r["config"]["maximum_positions"],
            target_r=r["config"].get("target_r", 2.25),
            support_mode=r["config"].get("support_mode", "none"),
            trailing=r["config"].get("trailing", False),
            cost=r["cost"],
            trades=r["result"]["trade_count"],
            net_monthly_r=r["goal"]["numerical_goals"]["average_net_r_per_month"],
            daily_average=r["goal"]["frequency"]["average"],
            daily_fraction=r["goal"]["frequency"]["fraction_at_least_three"],
            floor_loss=r["result"]["max_loss_from_initial_pct"],
            return_pct=r["result"]["return_pct"],
            numerical_passed=r["goal"]["numerical_goals"]["passed"],
            confidence_passed=r["goal"]["data_confidence"]["passed"],
        )
        for r in board["rows"]
    ]


def summary(board):
    stress = [r for r in board["rows"] if r["cost"] == "the5ers_stress"]
    best = max(stress, key=lambda r: r["result"]["total_r"])
    frequency = max(stress, key=lambda r: r["goal"]["frequency"]["fraction_at_least_three"])
    return dict(
        numerical_passes=sum(r["goal"]["numerical_goals"]["passed"] for r in board["rows"]),
        best_stress_id=best["id"],
        best_stress_r_per_month=best["result"]["total_r"] / 60,
        best_stress_deficient_days=best["goal"]["frequency"]["deficient_days"],
        best_stress_histogram=best["goal"]["frequency"]["histogram"],
        highest_stress_daily_coverage=frequency["goal"]["frequency"]["fraction_at_least_three"],
        highest_stress_daily_coverage_id=frequency["id"],
    )
