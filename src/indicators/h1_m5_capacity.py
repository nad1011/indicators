"""Observed opportunity counts, distinct from accepted funded account entries."""

from collections import Counter
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")


def summarize(result, bars, start, end, dates):
    following = {
        a.close_time: b for a, b in zip(bars, bars[1:], strict=False) if a.close_time == b.open_time
    }
    signals = [
        s
        for s in result["setups"]
        if start <= s.inversion_time < end
        and s.inversion_time.astimezone(NY).date().isoformat() in dates
    ]
    executable = [
        s
        for s in signals
        if s.inversion_time in following and following[s.inversion_time].open_time < end
    ]
    times = sorted({s.inversion_time for s in executable})
    daily = dict.fromkeys(dates, 0)
    broad = dict.fromkeys(dates, 0)
    for stamp in times:
        local = stamp.astimezone(NY)
        daily[local.date().isoformat()] += 1
        if local.hour < 16:
            broad[local.date().isoformat()] += 1
    return dict(
        raw_annotations=len(signals),
        unique_decision_timestamps=len({s.inversion_time for s in signals}),
        unique_executable_next_open_opportunities=len(times),
        daily_counts=daily,
        ny_00_16_daily_counts=broad,
        histogram=dict(sorted(Counter(daily.values()).items())),
        average_opportunities_per_day=len(times) / len(dates),
        fraction_days_at_least_three=sum(v >= 3 for v in daily.values()) / len(dates),
        deficient_days={k: v for k, v in daily.items() if v < 3},
        zero_days=sum(v == 0 for v in daily.values()),
        executable_region_counts={
            mode: len({s.inversion_time for s in executable if mode in s.details["stop_regions"]})
            for mode in ("ifvg", "sweep", "origin")
        },
        funded_frequency_claim=False,
    )
