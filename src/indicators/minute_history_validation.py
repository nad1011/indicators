"""Compare completed bars with separately requested native minute observations."""

from decimal import Decimal, InvalidOperation


def prices(row):
    values = {k: Decimal(str(row[k])) for k in ("open", "high", "low", "close")}
    if any(not v.is_finite() or v <= 0 for v in values.values()):
        raise ValueError("invalid price")
    if values["high"] < max(values.values()) or values["low"] > min(values.values()):
        raise ValueError("invalid OHLC geometry")
    return values


def compare_minutes(minutes, bar, duration):
    if duration not in (5, 60):
        raise ValueError("duration must be 5 or 60 minutes")
    clock = bar["time"]
    if not isinstance(clock, int) or clock % (60 * duration):
        return dict(status="invalid_bar_data", reason="bar clock alignment")
    try:
        target = prices(bar)
    except (KeyError, ValueError, InvalidOperation):
        return dict(status="invalid_bar_data", reason="bar price geometry")
    indexed = {}
    for row in minutes:
        time = row["time"]
        if not isinstance(time, int) or time % 60 or time in indexed:
            return dict(status="invalid_minute_data", reason="duplicate or misaligned clock")
        try:
            indexed[time] = prices(row)
        except (KeyError, ValueError, InvalidOperation):
            return dict(status="invalid_minute_data", reason="minute price geometry")
    expected = [clock + 60 * i for i in range(duration)]
    missing = [t for t in expected if t not in indexed]
    evidence = dict(minutes_present=duration - len(missing), missing_times=missing)
    if missing:
        return dict(status="missing_minutes", **evidence)
    selected = [indexed[t] for t in expected]
    aggregate = dict(
        open=selected[0]["open"],
        high=max(p["high"] for p in selected),
        low=min(p["low"] for p in selected),
        close=selected[-1]["close"],
    )
    different = [k for k in target if target[k] != aggregate[k]]
    return dict(
        status="ohlc_mismatch" if different else "matched",
        **evidence,
        different_fields=different,
        reconstructed={k: str(v) for k, v in aggregate.items()},
    )
