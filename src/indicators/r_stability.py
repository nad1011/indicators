"""Descriptive R stability and uncertainty; never independent validation."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd


def measure(trades, start, end, window=20, seed=71026):
    """Measure one chronological account/scenario; caller must not combine splits."""
    values = np.asarray([t["net_r"] for t in trades], dtype=float)
    if not np.all(np.isfinite(values)) or window < 1:
        raise ValueError("finite R and a positive rolling window required")
    times = [pd.Timestamp(t.get("exit_time", t["entry_time"])) for t in trades]
    if times != sorted(times):
        raise ValueError("trades must be chronologically ordered")
    left = pd.Timestamp(start).tz_convert("UTC").tz_localize(None)
    right = (pd.Timestamp(end) - pd.Timedelta(nanoseconds=1)).tz_convert("UTC").tz_localize(None)
    quarters = {str(p): 0.0 for p in pd.period_range(left, right, freq="Q")}
    yearly = {str(y): 0.0 for y in range(left.year, right.year + 1)}
    active = set()
    for stamp, value in zip(times, values, strict=True):
        stamp = stamp.tz_convert("UTC").tz_localize(None)
        quarter = str(stamp.to_period("Q"))
        if stamp < left or stamp > right or quarter not in quarters:
            raise ValueError("trade outside measurement range")
        quarters[quarter] += float(value)
        yearly[str(stamp.year)] += float(value)
        active.add(quarter)
    cumulative = np.concatenate(([0], np.cumsum(values)))
    rolling = cumulative[window:] - cumulative[:-window] if len(values) >= window else []
    streak = longest = 0
    for value in values:
        streak = streak + 1 if value < 0 else 0
        longest = max(longest, streak)
    n = len(values)
    win_interval = None
    if n:
        p, z = float(np.mean(values > 0)), 1.9599639845
        denominator = 1 + z * z / n
        center = (p + z * z / (2 * n)) / denominator
        radius = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denominator
        win_interval = [max(0, center - radius), min(1, center + radius)]
    bootstrap = None
    if n >= 30:
        rng = np.random.default_rng(seed)
        block = min(20, max(2, int(math.sqrt(n))))
        starts = rng.integers(0, n, size=(2000, math.ceil(n / block)))
        indices = (starts[..., None] + np.arange(block)) % n
        samples = values[indices.reshape(2000, -1)[:, :n]].mean(axis=1)
        bootstrap = np.quantile(samples, [0.025, 0.975]).tolist()
    return dict(
        trades=n,
        total_r=float(values.sum()),
        mean_r=float(values.mean()) if n else None,
        win_rate=float(np.mean(values > 0)) if n else None,
        win_rate_95=win_interval,
        max_losing_streak=longest,
        rolling_window=window,
        median_rolling_r=float(np.median(rolling)) if len(rolling) else None,
        worst_rolling_r=float(np.min(rolling)) if len(rolling) else None,
        positive_rolling_fraction=float(np.mean(np.asarray(rolling) > 0)) if len(rolling) else None,
        active_quarters=len(active),
        positive_quarter_fraction_all=sum(v > 0 for v in quarters.values()) / len(quarters),
        positive_quarter_fraction_active=(
            sum(quarters[q] > 0 for q in active) / len(active) if active else None
        ),
        quarters=quarters,
        yearly_r=yearly,
        bootstrap_mean_r_95=bootstrap,
        limitation="retrospective descriptive intervals; no multiple-search correction",
    )
