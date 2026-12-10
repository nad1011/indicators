"""Fixed initial-capital floor, separate from the diagnostic peak drawdown."""

import math

from indicators.component_selection import monthly_goal


def acceptance(result, min_trades=160, *, require_positive_r=True):
    reasons = []
    loss = result["max_loss_from_initial_pct"]
    if not math.isfinite(loss) or loss > 10:
        reasons.append("initial_account_floor_breached")
    if result["return_pct"] <= 0:
        reasons.append("nonpositive_return")
    if require_positive_r and result["total_r"] <= 0:
        reasons.append("nonpositive_total_r")
    if result["trade_count"] < min_trades:
        reasons.append("insufficient_trades")
    if result["uncertain_trades"]:
        reasons.append("unresolved_data_exposure")
    if result.get("risk_reserve_breaches"):
        reasons.append("financing_reserve_exceeded")
    return dict(
        passed=not reasons,
        reasons=reasons,
        risk_measure="fixed_initial_equity_floor",
        minimum_equity_fraction=0.9,
    )


def account_goals(result, observed_days, months):
    if observed_days <= 0 or months <= 0:
        raise ValueError("positive days and months required")
    average = result["trade_count"] / observed_days
    gates = dict(
        acceptance=acceptance(result),
        monthly_goal=monthly_goal(result["total_r"], months),
        frequency_gate=dict(average_trades_per_market_day=average, passed=1 <= average <= 2),
    )
    gates["combined_historical_gate"] = dict(passed=all(g["passed"] for g in gates.values()))
    return gates
