"""Outcome-independent direct IFVG forecasts and reliable-label admission."""

from datetime import datetime

from indicators.component_selection import monthly_goal
from indicators.domain import utc
from indicators.research_search import acceptance
from indicators.temporal_tiers import forecast_tier


def quarterly_boundaries(start, end):
    left, right = utc(start), utc(end)
    if right <= left:
        raise ValueError("positive evaluation window required")
    boundaries = [left]
    year, month = left.year, ((left.month - 1) // 3 + 1) * 3 + 1
    while True:
        if month > 12:
            month, year = 1, year + 1
        stamp = datetime(year, month, 1, tzinfo=left.tzinfo)
        if stamp >= right:
            break
        boundaries.append(stamp)
        month += 3
    return [*boundaries, right]


def account_goals(result, observed_days, months):
    if observed_days <= 0 or months <= 0:
        raise ValueError("positive days and months required")
    average = result["trade_count"] / observed_days
    gates = dict(
        acceptance=acceptance(result, 160, require_positive_r=True),
        monthly_goal=monthly_goal(result["total_r"], months),
        frequency_gate=dict(average_trades_per_market_day=average, passed=1 <= average <= 2),
    )
    gates["combined_historical_gate"] = dict(passed=all(g["passed"] for g in gates.values()))
    return gates


def label_rejection(episode):
    if episode["uncertain"]:
        return "uncertain_opportunity"
    if episode["financing_points"] > episode["financing_reserve_points"] + 1e-9:
        return "financing_reserve_exceeded"
    return None


def forecast_available(model, records, start, end, rejected=None):
    """Forecast entry records without accepting future outcomes or execution labels."""
    left, right = utc(start), utc(end)
    if utc(model["decision_time"]) > left:
        raise ValueError("model decision must precede forecast window")
    if right <= left:
        raise ValueError("positive forecast window required")
    forecasts = {}
    for record in records:
        if not left <= utc(record["signal_time"]) < right:
            continue
        if record["features"] is None:
            if rejected is not None:
                rejected.append(
                    dict(
                        setup_id=record["setup_id"],
                        signal_time=record["signal_time"],
                        reason=record["unavailable_reason"] or "features_unavailable",
                    )
                )
            continue
        forecasts[record["setup_id"]] = forecast_tier(model, record["features"])
    return forecasts
