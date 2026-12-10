"""Choose an eligible real M5 region from information available at entry open."""

import math
from dataclasses import dataclass, replace
from decimal import Decimal

from indicators.domain import stable_id
from indicators.earned_management import exact_entry, exact_spread
from indicators.regional_account import initialize


@dataclass(frozen=True)
class LocalRule:
    maximum_friction_r: float | None = None
    maximum_risk_atr: float | None = None

    def __post_init__(self):
        for value in (self.maximum_friction_r, self.maximum_risk_atr):
            if value is not None and (
                isinstance(value, bool) or not math.isfinite(value) or value <= 0
            ):
                raise ValueError("positive finite local eligibility limits required")


def select(setup, series, spec, costs, rule):
    result = dict(
        parent_setup_id=setup.setup_id,
        decision_time=setup.inversion_time,
        allowed=False,
        reason=None,
        setup=None,
        selected_region=None,
        features=None,
        candidates=[],
    )
    index = series.by_close.get(setup.inversion_time)
    if index is None or index + 1 >= len(series.bars):
        return result | dict(reason="no_observed_next_open")
    first = series.bars[index + 1]
    if first.open_time != setup.inversion_time:
        return result | dict(reason="no_contiguous_next_open")
    atr = setup.details["atr_inversion"]
    if not math.isfinite(atr) or atr <= 0:
        raise ValueError("positive original ATR required")
    eligible = []
    regions = setup.details["stop_regions"]
    for name in sorted(set(regions) & {"ifvg", "sweep", "origin"}):
        region = regions[name]
        decision = dict(name=name, region=region.copy(), allowed=False, reason=None, features=None)
        result["candidates"].append(decision)
        if region["known_at"] > setup.inversion_time:
            decision["reason"] = "future_stop_region"
            continue
        if (
            not all(math.isfinite(region[k]) for k in ("low", "high"))
            or region["low"] >= region["high"]
        ):
            decision["reason"] = "invalid_stop_region"
            continue
        child = replace(
            setup,
            details=setup.details
            | dict(region_buffer_atr=0.05, stop_regions=regions | dict(regional=region.copy())),
        )
        try:
            state = initialize(child, first, spec, costs, None, stop_mode="regional")
        except ValueError as exc:
            decision["reason"] = str(exc)
            continue
        state["entry_index"] = index + 1
        entry = exact_entry(state, series, spec)
        risk = state["sign"] * (entry - Decimal(str(state["initial_stop"])))
        friction = (
            exact_spread(first, spec, costs)
            + 2 * Decimal(str(costs.slippage_points))
            + Decimal(str(costs.commission_per_lot)) / Decimal(str(spec.money_per_point))
        )
        features = dict(
            entry_price=state["entry_price"],
            initial_stop=state["initial_stop"],
            gross_risk_points=float(risk),
            risk_atr=float(risk / Decimal(str(atr))),
            friction_points=float(friction),
            friction_r=float(friction / risk),
            known_at=first.open_time,
            entry_spread_estimates_future_exit=True,
        )
        decision["features"] = features
        if (
            rule.maximum_friction_r is not None
            and friction > Decimal(str(rule.maximum_friction_r)) * risk
        ):
            decision["reason"] = "friction_exceeds_policy"
        elif rule.maximum_risk_atr is not None and risk > Decimal(
            str(rule.maximum_risk_atr)
        ) * Decimal(str(atr)):
            decision["reason"] = "region_too_far_from_entry"
        else:
            decision["allowed"] = True
            eligible.append((risk, name, region, features))
    if not eligible:
        return result | dict(reason="no_eligible_local_region")
    _, name, region, features = min(eligible, key=lambda item: (item[0], item[1]))
    regional_evidence = dict(
        mode="local",
        lookback=None,
        buffer_atr=0.05,
        original_atr=atr,
        components=[dict(name=name, **region)],
        tick_size=spec.tick_size,
    )
    evidence = dict(
        rule=rule,
        known_at=first.open_time,
        selected_region=name,
        features=features.copy(),
        candidates=result["candidates"],
    )
    child = replace(
        setup,
        setup_id=stable_id("local-structure-v1", setup.setup_id, rule, name),
        details=setup.details
        | dict(
            parent_setup_id=setup.setup_id,
            region_buffer_atr=0.05,
            regional_evidence=regional_evidence,
            local_evidence=evidence,
            stop_regions=regions | dict(regional=region.copy()),
        ),
    )
    return result | dict(allowed=True, setup=child, selected_region=name, features=features)
