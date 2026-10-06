"""One causal partial exit with broker lot rounding and realized/floating equity."""

from dataclasses import dataclass
from math import isfinite

import numpy as np

from indicators.research_search import financing_points


@dataclass(frozen=True)
class ScaleOutRule:
    trigger_r: float
    fraction: float

    def __post_init__(self):
        if not isfinite(self.trigger_r) or self.trigger_r <= 0:
            raise ValueError("partial trigger must be finite and positive")
        if not isfinite(self.fraction) or not 0 < self.fraction < 1:
            raise ValueError("partial fraction must be strictly between zero and one")


def scale_out_episode(ep, series, spec, costs, rule, lots, swap=None):
    """Return per-original-lot P/L bounds; original budget/position lifetime stay fixed."""
    result = dict(ep, partial_fills=[])
    partial_lots = int((lots * rule.fraction + 1e-12) / spec.volume_step) * spec.volume_step
    if min(partial_lots, lots - partial_lots) < spec.volume_min - 1e-12:
        return result | dict(partial_skip_reason="minimum_partial_or_remainder")
    setup = ep["setup"]
    sign = 1 if setup.direction == "long" else -1
    entry = ep["entry_price"]
    risk = sign * (entry - setup.stop_loss)
    commission = costs.commission_per_lot / spec.money_per_point
    fraction = partial_lots / lots
    remaining, realized, pending = 1.0, 0.0, False
    partial_finance = 0.0
    highs, lows = [], []
    active_stop = setup.stop_loss
    updates = iter(ep.get("stop_updates", []))
    update = next(updates, None)
    start_index = series.by_close[setup.inversion_time] + 1
    open_exits = {
        "gap_stop",
        "gap_target",
        "stagnation_exit",
        "unresolved_gap_exit",
        "time_exit_after_reopening",
    }
    for index in range(start_index, len(series.bars)):
        bar = series.bars[index]
        if bar.open_time > ep["exit_time"]:
            break
        while update is not None and update["armed_at"] <= bar.open_time:
            active_stop = update["stop"]
            update = next(updates, None)
        final_open = ep["exit_reason"] in open_exits and bar.open_time == ep["exit_time"]
        final_bar = final_open or bar.close_time == ep["exit_time"]
        if pending and not final_open and not result["partial_fills"]:
            fill = bar.open - sign * costs.slippage_points
            partial_finance = financing_points(
                ep["entry_time"], bar.open_time, setup.direction, swap
            )
            leg_points = sign * (fill - entry) - commission - partial_finance
            realized = fraction * leg_points
            remaining = 1 - fraction
            result["partial_fills"].append(
                dict(
                    time=bar.open_time,
                    price=fill,
                    lots=partial_lots,
                    pnl_money=leg_points * partial_lots * spec.money_per_point,
                    financing_money=partial_finance * partial_lots * spec.money_per_point,
                )
            )
        if final_open:
            high = low = realized + remaining * ep["pnl_points"]
        else:
            before = financing_points(ep["entry_time"], bar.open_time, setup.direction, swap)
            after = financing_points(ep["entry_time"], bar.close_time, setup.direction, swap)
            high = realized + remaining * (
                min(
                    sign * ((bar.high if sign == 1 else bar.low) - entry),
                    sign * (setup.take_profit - entry),
                )
                - costs.slippage_points
                - commission
                - before
            )
            low = realized + remaining * (
                max(
                    sign * ((bar.low if sign == 1 else bar.high) - entry),
                    sign * (active_stop - entry),
                )
                - costs.slippage_points
                - commission
                - after
            )
        highs.append(high)
        lows.append(low)
        if final_bar:
            break
        if sign * (bar.close - entry) >= rule.trigger_r * risk:
            pending = True
    if not result["partial_fills"]:
        return result
    pnl = realized + remaining * ep["pnl_points"]
    highs.append(pnl)
    lows.append(pnl)
    peaks = np.maximum.accumulate(np.maximum(highs, 0))
    pairs, lowest = [], float("inf")
    for peak, low in zip(reversed(peaks), reversed(lows), strict=True):
        if low < lowest:
            pairs.append((float(peak), float(low)))
            lowest = low
    return result | dict(
        pnl_points=pnl,
        peak_points=float(max(peaks)),
        trough_points=min(lows),
        dd_pairs=pairs,
        financing_points=fraction * partial_finance + remaining * ep["financing_points"],
    )
