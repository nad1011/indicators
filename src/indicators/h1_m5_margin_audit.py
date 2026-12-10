"""Versioned confidence correction: intrabar-exited positions still use margin."""

from collections import defaultdict

from indicators.h1_m5_account import simulate as original_simulate


def correct(result, series, spec, *, margin_rate=0.04):
    lots_by_close = defaultdict(float)
    for trade in result["trades"]:
        for event_number, event in enumerate(trade["path"]):
            if event["exit"] and (
                trade["exit_reason"].startswith("gap_")
                or event["mark_time"] == trade["entry_time"]
                or (
                    event_number
                    and event["mark_time"] == trade["path"][event_number - 1]["mark_time"]
                )
            ):
                continue
            index = series.by_close.get(event["mark_time"])
            if index is not None and series.bars[index].open_time >= trade["entry_time"]:
                # Gap fills use mark_time at open, and are excluded from that later bar's high.
                if trade["exit_time"] == series.bars[index].open_time:
                    continue
                lots_by_close[event["mark_time"]] += trade["lots"]
    book = {r["time"]: r for r in result["equity_book"] if r.get("kind") != "open_gap_exit"}
    maximum = result["maximum_margin_money"]
    exposures = []
    for stamp, lots in sorted(lots_by_close.items()):
        bar = series.bars[series.by_close[stamp]]
        margin = lots * bar.high * spec.money_per_point * margin_rate
        maximum = max(maximum, margin)
        bounds = book[stamp]
        lower = min(bounds["lower_equity_bound"], bounds["equity"])
        if margin > lower:
            exposures.append(
                dict(
                    time=stamp,
                    margin_upper_bound=margin,
                    equity_lower_bound=lower,
                    lots_including_intrabar_exits=lots,
                )
            )
    return result | dict(
        margin_breach_bars=len(exposures),
        maximum_margin_money=maximum,
        margin_audit=dict(
            version="exit-bar-margin-v2",
            exposures=exposures,
            original_margin_breach_bars=result["margin_breach_bars"],
            original_maximum_margin_money=result["maximum_margin_money"],
            conservative_bound_only=True,
            trade_paths_unchanged=True,
        ),
    )


def simulate(setups, series, spec, costs, swap, **kwargs):
    result = original_simulate(setups, series, spec, costs, swap, **kwargs)
    return correct(result, series, spec, margin_rate=kwargs.get("margin_rate", 0.04))
