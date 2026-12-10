"""Cash sizing from broker-native loss conversion, never percentage stops."""

import math
from decimal import ROUND_FLOOR, Decimal

from indicators.h1_m5_management import target


def finite_positive(value):
    return isinstance(value, (float, int)) and math.isfinite(value) and value > 0


def size_order(
    api, symbol, side, entry, sl, reserve_per_lot, *, risk_basis="total_including_costs"
):
    if risk_basis not in ("total_including_costs", "price_to_stop"):
        raise ValueError("invalid risk basis")
    info = api.symbol_info(symbol)
    sign = 1 if side == "long" else -1 if side == "short" else 0
    if (
        not info
        or not sign
        or not finite_positive(entry)
        or not finite_positive(sl)
        or sign * (entry - sl) <= 0
        or not math.isfinite(reserve_per_lot)
        or reserve_per_lot < 0
        or not all(
            finite_positive(getattr(info, k))
            for k in ("volume_min", "volume_step", "volume_max", "trade_tick_size")
        )
    ):
        raise ValueError("invalid sizing inputs")
    order_type = api.ORDER_TYPE_BUY if sign == 1 else api.ORDER_TYPE_SELL
    profit = api.order_calc_profit(order_type, symbol, 1.0, entry, sl)
    if profit is None or not math.isfinite(profit) or profit >= 0:
        raise ValueError("unverified native stop loss conversion")
    unit = Decimal(str(-profit))
    if risk_basis == "total_including_costs":
        unit += Decimal(str(reserve_per_lot))
    step = Decimal(str(info.volume_step))
    cap = min(Decimal("100") / unit, Decimal(str(info.volume_max)))
    volume = float((cap / step).to_integral_value(rounding=ROUND_FLOOR) * step)
    if volume < info.volume_min:
        raise ValueError("minimum lot exceeds 100 USD risk")
    actual = api.order_calc_profit(order_type, symbol, volume, entry, sl)
    if actual is None or not math.isfinite(actual) or actual >= 0:
        raise ValueError("invalid volume loss calculation")
    cost_reserve = volume * reserve_per_lot
    estimated_total = -actual + cost_reserve
    planned = -actual if risk_basis == "price_to_stop" else estimated_total
    if planned > 100 + 1e-8:
        raise ValueError("native loss exceeds cash budget")
    tp = target(entry, sl, 2.25, info.trade_tick_size, sign)
    if not finite_positive(tp):
        raise ValueError("invalid fixed target price")
    return dict(
        symbol=symbol,
        side=side,
        type=order_type,
        price=entry,
        sl=sl,
        tp=tp,
        volume=volume,
        planned_risk=planned,
        price_stop_risk=-actual,
        risk_basis=risk_basis,
        cost_reserve=cost_reserve,
        estimated_total_risk=estimated_total,
        account_risk_budget=100 + cost_reserve if risk_basis == "price_to_stop" else 100,
        reserve_per_lot=reserve_per_lot,
    )
