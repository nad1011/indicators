"""Causal context for research on the original direct IFVG opportunity stream."""

import math
from dataclasses import replace

from indicators.domain import StrategyConfig
from indicators.strategy_core import StrategyEngine


def annotate(signals, bars, h1, spec):
    engine = StrategyEngine(StrategyConfig(threshold=0), spec)
    at_time = {}
    for signal in signals:
        at_time.setdefault(signal.inversion_time, []).append(signal)
    h1_iter = iter(h1)
    next_h1 = next(h1_iter, None)
    result = {}
    for bar in bars:
        closed = []
        while next_h1 is not None and next_h1.close_time <= bar.close_time:
            closed.append(next_h1)
            next_h1 = next(h1_iter, None)
        engine.on_bar(bar, h1=closed)
        for s in at_time.get(bar.close_time, ()):
            atr = engine.atr if len(engine.atr_values) == engine.config.atr_window else None
            result[s.setup_id] = replace(
                s,
                h1_status=engine._bias(s.direction),
                details=s.details
                | dict(
                    atr_inversion=atr,
                    direct_ifvg_context=dict(
                        version="closed-default-reducer-context-v1",
                        m5_close=bar.close_time,
                        h1_close=engine.h1[-1].close_time if engine.h1 else None,
                        atr_completed_ranges=len(engine.atr_values),
                    ),
                ),
            )
    return [
        result.get(
            s.setup_id,
            replace(
                s,
                h1_status="unavailable",
                details=s.details
                | dict(
                    atr_inversion=None,
                    direct_ifvg_context=dict(
                        version="closed-default-reducer-context-v1",
                        m5_close=None,
                        h1_close=None,
                        atr_completed_ranges=0,
                    ),
                ),
            ),
        )
        for s in signals
    ]


def features(setup, series):
    atr = setup.details.get("atr_inversion")
    i = series.by_close.get(setup.inversion_time)
    result = dict(inversion_body_atr=None, zone_width_atr=None)
    if type(atr) not in (int, float) or not math.isfinite(atr) or atr <= 0 or i is None:
        return result
    sign = 1 if setup.direction == "long" else -1
    bar = series.bars[i]
    result["inversion_body_atr"] = sign * (bar.close - bar.open) / atr
    low, high = setup.zone_low, setup.zone_high
    if (
        type(low) in (int, float)
        and type(high) in (int, float)
        and math.isfinite(low)
        and math.isfinite(high)
        and 0 < low < high
        and setup.fvg_time is not None
        and setup.fvg_time <= setup.inversion_time
    ):
        result["zone_width_atr"] = (high - low) / atr
    return result


def permits(rule, values):
    if rule == "none":
        return True
    definitions = dict(
        body0_5=("inversion_body_atr", 0.5),
        body1=("inversion_body_atr", 1),
        zone0_1=("zone_width_atr", 0.1),
        zone0_25=("zone_width_atr", 0.25),
    )
    rule = rule.replace(".", "_")
    if rule not in definitions:
        raise ValueError("unknown direct IFVG entry filter")
    name, threshold = definitions[rule]
    value = values.get(name)
    return type(value) in (int, float) and math.isfinite(value) and value >= threshold
