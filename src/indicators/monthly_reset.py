"""Independent New York monthly account cycles on frozen market context."""

from bisect import bisect_left
from datetime import UTC, datetime

from indicators.domain import utc
from indicators.h1_m5_capacity import NY
from indicators.h1_m5_margin_audit import simulate
from indicators.research_search import CandleSeries


def month_windows(start, end):
    start, end = utc(start), utc(end)
    if end <= start:
        raise ValueError("positive research window required")
    local = start.astimezone(NY)
    year, month = local.year, local.month
    result = []
    while True:
        boundary = datetime(year, month, 1, tzinfo=NY).astimezone(UTC)
        next_year, next_month = (year + 1, 1) if month == 12 else (year, month + 1)
        following = datetime(next_year, next_month, 1, tzinfo=NY).astimezone(UTC)
        if boundary >= end:
            break
        result.append(
            dict(
                month=f"{year:04d}-{month:02d}",
                start=max(start, boundary),
                end=min(end, following),
                partial_month=start > boundary or end < following,
            )
        )
        year, month = next_year, next_month
    return result


def simulate_month(setups, series, spec, costs, swap, window, config, initial_equity=10000):
    start, end = window["start"], window["end"]
    # Preserve observed gap classification and completed pre-entry context; never
    # rebuild the calendar from a single month's future observations.
    left = max(0, bisect_left(series.bars, start, key=lambda b: b.open_time) - 12)
    right = bisect_left(series.bars, end, key=lambda b: b.open_time)
    while right > left and series.bars[right - 1].close_time > end:
        right -= 1
    view = CandleSeries([])
    view.bars = series.bars[left:right]
    view.by_close = {b.close_time: i for i, b in enumerate(view.bars)}
    view.unresolved = series.unresolved[left:right]
    view.schedules = series.schedules[left:right]
    selected = [s for s in setups if start <= s.inversion_time < end]
    return simulate(
        selected,
        view,
        spec,
        costs,
        swap,
        start=start,
        end=end,
        initial_equity=initial_equity,
        **{
            k: config[k]
            for k in ("target_r", "stop_mode", "maximum_positions", "support_mode", "trailing")
        },
    )
