"""User's expanded daytrade capacity; preserves the fixed initial-equity floor."""

from indicators.component_selection import monthly_goal
from indicators.funded_account_floor import acceptance


def account_goals(result, observed_days, months):
    if observed_days <= 0 or months <= 0:
        raise ValueError("positive days and months required")
    average = result["trade_count"] / observed_days
    gates = dict(
        acceptance=acceptance(result),
        monthly_goal=monthly_goal(result["total_r"], months),
        frequency_gate=dict(
            average_trades_per_market_day=average,
            minimum_average_trades_per_day=1,
            maximum_average_trades_per_day=6,
            passed=1 <= average <= 6,
        ),
    )
    gates["combined_historical_gate"] = dict(passed=all(g["passed"] for g in gates.values()))
    return gates
