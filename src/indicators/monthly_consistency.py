"""Equal-weight complete-month dispersion and actual net/full-TP win rates."""

from collections import defaultdict
from statistics import mean, median, pstdev


def _quantile(values, fraction):
    ordered = sorted(values)
    location = (len(ordered) - 1) * fraction
    left = int(location)
    right = min(left + 1, len(ordered) - 1)
    return ordered[left] + (location - left) * (ordered[right] - ordered[left])


def consistency(months, trades):
    full = [m for m in months if not m["partial_month"]]
    if not full:
        raise ValueError("at least one full month required")
    names = {m["month"] for m in full}
    values = [m["equity_profit_r"] for m in full]
    closed = [t for t in trades if t["cycle_month"] in names and t["profit_money"] is not None]
    grouped = defaultdict(list)
    for t in closed:
        grouped[t["cycle_month"]].append(t)
    rates = [
        sum(t["profit_money"] > 1e-8 for t in items) / len(items) for items in grouped.values()
    ]
    positives = [v for v in values if v > 0]
    middle = median(values)
    return dict(
        monthly_consistency_full_months=len(full),
        monthly_r_minimum=min(values),
        monthly_r_maximum=max(values),
        monthly_r_q25=_quantile(values, 0.25),
        monthly_r_q75=_quantile(values, 0.75),
        monthly_r_iqr=_quantile(values, 0.75) - _quantile(values, 0.25),
        monthly_r_p10=_quantile(values, 0.1),
        monthly_r_p90=_quantile(values, 0.9),
        monthly_r_std=pstdev(values),
        monthly_r_mad=median(abs(v - middle) for v in values),
        monthly_positive_fraction=len(positives) / len(full),
        monthly_zero_count=sum(abs(v) <= 1e-8 for v in values),
        monthly_best_positive_share=max(positives) / sum(positives) if positives else None,
        full_month_closed_trades=len(closed),
        full_month_net_win_rate=(
            sum(t["profit_money"] > 1e-8 for t in closed) / len(closed) if closed else None
        ),
        full_month_tp_rate=(
            sum(t["exit_reason"] == "take_profit" for t in closed) / len(closed) if closed else None
        ),
        monthly_win_rate_observed_months=len(rates),
        monthly_win_rate_mean=mean(rates) if rates else None,
        monthly_win_rate_minimum=min(rates) if rates else None,
    )
