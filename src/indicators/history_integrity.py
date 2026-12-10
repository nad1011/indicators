"""Inspect suspicious hour-aggregate signatures in lower-timeframe history."""

from collections import defaultdict
from datetime import timedelta


def inspect_hour_starts(m5, h1):
    """Detect dense repetition; isolated/flat coincidences are not proof of corruption.

    The threshold (24 variable hours and >=50% of complete hours within a
    calendar month) is a diagnostic alarm, not a trading or performance filter.
    No flagged bar is removed or repaired. Absence of this signature does not
    establish that the feed is historically correct.
    """
    lower = {(b.symbol, b.open_time): b for b in m5 if b.timeframe == "M5"}
    months = defaultdict(
        lambda: dict(
            complete_hours=0, suspect_hours=0, suspect_close_hours=0, suspect_extreme_hours=0
        )
    )
    evidence = []
    for hour in h1:
        if hour.timeframe != "H1":
            continue
        bars = [
            lower.get((hour.symbol, hour.open_time + timedelta(minutes=5 * i))) for i in range(12)
        ]
        if any(b is None for b in bars):
            continue
        month = hour.open_time.strftime("%Y-%m")
        stats = months[month]
        stats["complete_hours"] += 1
        first, last = bars[0], bars[-1]
        close_signature = (
            all(getattr(first, k) == getattr(hour, k) for k in ("open", "high", "low", "close"))
            and last.close == first.close
            and any(b.close != first.close for b in bars[1:])
        )
        extreme_signature = (
            first.high == hour.high
            and first.low == hour.low
            and first.high > first.low
            and any(b.close != first.close for b in bars[1:])
        )
        stats["suspect_close_hours"] += int(close_signature)
        stats["suspect_extreme_hours"] += int(extreme_signature)
        if close_signature or extreme_signature:
            stats["suspect_hours"] += 1
            evidence.append(
                dict(
                    symbol=hour.symbol,
                    hour=hour.open_time.isoformat(),
                    first_m5_close=first.close,
                    last_m5_close=last.close,
                    next_m5_open=bars[1].open,
                    close_signature=close_signature,
                    extreme_signature=extreme_signature,
                )
            )
    repeated = sorted(
        k
        for k, v in months.items()
        if v["suspect_hours"] >= 24 and v["suspect_hours"] / v["complete_hours"] >= 0.5
    )
    return dict(
        status="suspected_aggregate_contamination" if repeated else "no_repeated_signature",
        months=dict(sorted(months.items())),
        repeated_months=repeated,
        suspect_hours=evidence,
        limitation="Signature alarm only; no clean-data certification or inferred bar repair.",
    )
