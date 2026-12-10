"""Causal entry-quality hypotheses; declared policies, no fitted outcomes."""

from dataclasses import dataclass

from indicators.h1_m5_management import initialize, spread_at


@dataclass(frozen=True)
class EntryQuality:
    mode: str = "none"

    def __post_init__(self):
        if self.mode not in ("none", "cost0.1", "cost0.2", "body0.25", "body0.5", "sweep_close"):
            raise ValueError("declared entry policy required")


def decision(setup, series, spec, costs, stop_mode, rule):
    result = dict(
        setup_id=setup.setup_id,
        decision_time=setup.inversion_time,
        allowed=False,
        reason=None,
        features={},
    )
    index = series.by_close.get(setup.inversion_time)
    if index is None or index + 1 >= len(series.bars):
        return result | dict(reason="no_observed_next_open")
    current, first = series.bars[index : index + 2]
    if first.open_time != setup.inversion_time:
        return result | dict(reason="no_contiguous_next_open")
    try:
        state = initialize(setup, first, spec, costs, None, stop_mode=stop_mode)
    except ValueError as exc:
        return result | dict(reason=str(exc))
    sign = state["sign"]
    atr = setup.details["atr_inversion"]
    body = sign * (current.close - current.open) / atr
    width = current.high - current.low
    location = (
        (current.close - current.low if sign == 1 else current.high - current.close) / width
        if width
        else 0.5
    )
    friction = (
        spread_at(first, spec, costs) + 2 * costs.slippage_points + state["commission_points"]
    )
    features = dict(
        body_atr=body,
        close_location=location,
        friction_points_estimate=friction,
        gross_risk_points=state["gross_risk_points"],
        friction_to_stop=friction / state["gross_risk_points"],
        has_known_sweep=setup.sweep_time is not None and setup.sweep_time <= setup.inversion_time,
        known_at=first.open_time,
        stop_region_id=state["stop_region"]["id"],
        estimate_uses_entry_spread_for_future_exit=True,
    )
    passed = (
        rule.mode == "none"
        or rule.mode.startswith("cost")
        and features["friction_to_stop"] <= float(rule.mode[4:])
        or rule.mode.startswith("body")
        and body >= float(rule.mode[4:])
        or rule.mode == "sweep_close"
        and features["has_known_sweep"]
        and location >= 0.75
        and body > 0
    )
    return result | dict(
        allowed=bool(passed), reason=None if passed else "entry_quality_policy", features=features
    )
