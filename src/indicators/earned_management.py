"""Supported full targets require a favorable completed executable quote."""

from decimal import Decimal

from indicators.h1_m5_management import manage as frozen_manage
from indicators.h1_m5_management import observe, rounded, spread_at, target


def exact_spread(bar, spec, costs):
    spread = Decimal(str(costs.spread_points))
    if costs.use_historical_spread:
        if bar.spread is None or spec.point is None:
            raise ValueError("historical spread unavailable")
        spread += Decimal(str(bar.spread)) * Decimal(str(spec.point))
    return spread


def exact_entry(state, series, spec):
    first = series.bars[state["entry_index"]]
    price = Decimal(str(first.open))
    if state["sign"] == 1:
        price += exact_spread(first, spec, state["costs"])
    return price + state["sign"] * Decimal(str(state["costs"].slippage_points))


def manage(state, series, index, spec, support_mode, trailing, minimum_extension_r=None):
    if minimum_extension_r is None:
        return frozen_manage(state, series, index, spec, support_mode, trailing)
    if type(minimum_extension_r) is not int or minimum_extension_r not in (1, 2):
        raise ValueError("declared earned extension threshold required")
    event = observe(state, series, index, spec, support_mode, trailing)
    bar, sign = series.bars[index], state["sign"]
    closing_quote = bar.close + (spread_at(bar, spec, state["costs"]) if sign == -1 else 0)
    entry = state["entry_price"]
    quote_decimal = Decimal(str(bar.close)) + (
        exact_spread(bar, spec, state["costs"]) if sign == -1 else Decimal(0)
    )
    entry_decimal = exact_entry(state, series, spec)
    exact_risk = abs(entry_decimal - Decimal(str(state["initial_stop"])))
    close_r_decimal = sign * (quote_decimal - entry_decimal) / exact_risk
    if event["supported"] and close_r_decimal > minimum_extension_r:
        extended = target(entry, state["initial_stop"], 4, spec.tick_size, sign)
        if sign * (extended - state["active_target"]) > 0:
            state["active_target"] = extended
            state["management_updates"].append(
                dict(
                    armed_at=bar.close_time,
                    kind="supported_target_extension",
                    target=extended,
                    evidence=event
                    | dict(
                        minimum_extension_r=minimum_extension_r,
                        extension_close_r=float(close_r_decimal),
                        extension_close_quote=closing_quote,
                    ),
                )
            )
    proposals = []
    if event["be_allowed"]:
        fee = (
            state["costs"].slippage_points
            + state["commission_points"]
            + max(state["financing_points"], state["financing_reserve_points"])
        )
        proposals.append((rounded(entry + sign * fee, spec.tick_size, sign == 1), "breakeven_stop"))
    if trailing and event["supported"] and event["new_zone"]:
        zone = event["new_zone"]
        stop = rounded(
            (zone["low"] if sign == 1 else zone["high"]) - sign * state["buffer"],
            spec.tick_size,
            sign == -1,
        )
        if sign * (Decimal(str(stop)) - entry_decimal) / exact_risk > 2:
            proposals.append((stop, "trailing_stop"))
    for stop, kind in proposals:
        if (
            sign * (stop - state["active_stop"]) > 0
            and sign * (closing_quote - stop) > spec.tick_size
        ):
            state["active_stop"], state["stop_kind"] = stop, kind
            state["management_updates"].append(
                dict(armed_at=bar.close_time, kind=kind, stop=stop, evidence=event.copy())
            )
    if event["new_zone"]:
        state["continuation_zones"].append(event["new_zone"])
    state["continuation_zones"] = [
        z for z in state["continuation_zones"] if index - z["index"] <= 30
    ]
    # Preserve the prior-close BE rule while enforcing its strict quoted boundary.
    state["prior_closed_above_one_r"] |= close_r_decimal > 1
