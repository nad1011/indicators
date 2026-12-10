"""New daily-frequency contract; prior declared acceptance gates stay intact."""

import math
from collections import Counter
from copy import deepcopy


def evaluate(result, daily_counts, months, target_r):
    def number(value):
        return type(value) in (int, float) and math.isfinite(value)

    if not number(months) or months <= 0 or not number(target_r) or target_r <= 0:
        raise ValueError("finite positive duration and target required")
    if not daily_counts or any(
        not isinstance(day, str) or type(count) is not int or count < 0
        for day, count in daily_counts.items()
    ):
        raise ValueError("nonempty dated integer daily counts required")
    counters = (
        "trade_count",
        "risk_budget_violations",
        "partial_profit_exits",
        "gross_profit_exit_violations",
        "management_violations",
        "unresolved_open_positions",
        "uncertain_trades",
        "risk_reserve_breaches",
    )
    if any(type(result[k]) is not int or result[k] < 0 for k in counters):
        raise ValueError("nonnegative integer execution counters required")
    if sum(daily_counts.values()) != result["trade_count"]:
        raise ValueError("daily entries must match accepted trade count")
    if any(
        not number(result[k])
        for k in ("total_r", "return_pct", "max_loss_from_initial_pct")
    ) or result["max_loss_from_initial_pct"] < 0:
        raise ValueError("finite account metrics and nonnegative initial loss required")

    counts = [daily_counts[day] for day in sorted(daily_counts)]
    deficient = {day: daily_counts[day] for day in sorted(daily_counts) if daily_counts[day] < 3}
    streak = longest = 0
    for count in counts:
        streak = streak + 1 if count < 3 else 0
        longest = max(longest, streak)
    frequency = dict(
        passed=not deficient,
        observed_days=len(counts),
        average=sum(counts) / len(counts),
        fraction_at_least_three=sum(count >= 3 for count in counts) / len(counts),
        deficient_days=deficient,
        zero_trade_days=sum(count == 0 for count in counts),
        histogram=dict(sorted(Counter(counts).items())),
        maximum_deficient_day_streak=longest,
        near_miss_tolerance_threshold=None,
    )
    reasons = []
    if result["max_loss_from_initial_pct"] > 10:
        reasons.append("initial_equity_floor_breached")
    if result["total_r"] / months <= 6:
        reasons.append("average_net_r_not_above_six")
    if target_r <= 2:
        reasons.append("gross_target_not_above_two")
    if result["risk_budget_violations"]:
        reasons.append("entry_risk_budget_violated")
    if result["partial_profit_exits"]:
        reasons.append("partial_profit_exit")
    if result["gross_profit_exit_violations"]:
        reasons.append("gross_profit_exit_not_above_two")
    if result["management_violations"]:
        reasons.append("unauthorized_management_action")
    if deficient:
        reasons.append("days_with_fewer_than_three_entries")
    confidence_reasons = []
    if result.get("margin_breach_bars", 0):
        confidence_reasons.append("margin_liquidation_unverified")
    if result["uncertain_trades"]:
        confidence_reasons.append("unresolved_data_exposure")
    if result["risk_reserve_breaches"]:
        confidence_reasons.append("financing_reserve_exceeded")
    if result["unresolved_open_positions"]:
        confidence_reasons.append("positions_still_open_at_data_end")
    return dict(
        numerical_goals=dict(
            passed=not reasons,
            reasons=reasons,
            average_net_r_per_month=result["total_r"] / months,
            account_return_pct=result["return_pct"],
            gross_target_r=target_r,
            initial_equity_floor_fraction=0.9,
            peak_drawdown_diagnostic_only=True,
        ),
        frequency=frequency,
        data_confidence=dict(passed=not confidence_reasons, reasons=confidence_reasons),
        advisory=deepcopy(result.get("advisory", {})),
    )
