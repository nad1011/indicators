"""Compose causal reclaim evidence with deterministic same-clock selection."""

from collections import defaultdict
from statistics import mean, median

from indicators.h1_m5_limit_entry import ContextTimeline
from indicators.h1_m5_reclaim_confirmation import confirmation


def confirmed_source(parents, series, h1_events, spec, rule):
    timeline = ContextTimeline(h1_events)
    decisions, selected, used = [], [], set()
    for parent in sorted(parents, key=lambda s: (s.inversion_time, s.setup_id)):
        decision = confirmation(parent, series, timeline, spec, rule)
        setup = decision["setup"]
        allowed = (
            decision["status"] == "confirmed"
            and setup is not None
            and setup.inversion_time not in used
        )
        decisions.append(decision | dict(selected=allowed))
        if allowed:
            selected.append(setup)
            used.add(setup.inversion_time)
    selected.sort(key=lambda s: s.inversion_time)
    return dict(setups=selected, decisions=decisions)


def month_statistics(months):
    full = [m for m in months if not m["partial_month"]]
    years = defaultdict(list)
    for month in full:
        years[month["month"][:4]].append(month["equity_profit_r"])
    return dict(
        median_monthly_r=median(m["equity_profit_r"] for m in full),
        full_months_above_six_r=sum(m["equity_profit_r"] > 6 for m in full),
        yearly_average_monthly_r={year: mean(values) for year, values in sorted(years.items())},
    )
