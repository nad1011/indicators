"""Explainable v1 score and tick-safe research plans."""

import math
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal


def mss_score(body_atr, body_range, break_atr):
    return dict(
        body=15 if body_atr >= 1 else 10 if body_atr >= 0.6 else 5 if body_atr >= 0.3 else 0,
        body_range=5 if body_range >= 0.7 else 3 if body_range >= 0.5 else 0,
        break_distance=5 if break_atr >= 0.1 else 2,
    )


def sweep_score(sources, penetration_atr, close_location):
    return dict(
        source=15 if any(s != "M5" for s in sources) else 8,
        penetration=5 if 0.05 <= penetration_atr <= 0.5 else 2,
        reclaim=5 if close_location >= 2 / 3 else 2,
    )


def plan_score(rr, risk_atr):
    if rr < 1.2:
        raise ValueError("RR below 1.2")
    return dict(
        rr=10 if rr >= 2 else 7 if rr >= 1.5 else 4, distance=5 if 0.5 <= risk_atr <= 2.5 else 0
    )


def score_setup(*, sweep, mss, smt, h1, rr, risk_atr):
    plan = plan_score(rr, risk_atr)
    result = dict(
        sweep=sweep,
        mss=mss,
        smt=20 if smt else 0,
        h1=15 if h1 == "aligned" else 5 if h1 == "neutral" else 0,
        plan=plan,
    )
    total = (
        sum(sweep.values()) + sum(mss.values()) + result["smt"] + result["h1"] + sum(plan.values())
    )
    result.update(
        total=total,
        tier="S" if total >= 85 else "A" if total >= 70 else "B" if total >= 55 else "C",
    )
    return result


def tick_round(price, tick, upward):
    d = Decimal(str(price)) / Decimal(str(tick))
    return float(
        d.to_integral_value(rounding=ROUND_CEILING if upward else ROUND_FLOOR) * Decimal(str(tick))
    )


def price_plan(direction, entry, zone_low, zone_high, sweep_extreme, support, targets, atr, tick):
    long = direction == "long"
    if not math.isfinite(atr) or atr <= 0:
        return None
    buffer = max(0.1 * atr, 0.05 * (zone_high - zone_low), tick)
    levels = [zone_low if long else zone_high, sweep_extreme]
    if support is not None:
        levels.append(support)
    stop = tick_round(min(levels) - buffer if long else max(levels) + buffer, tick, not long)
    risk = float(abs(Decimal(str(entry)) - Decimal(str(stop))))
    if risk <= 0 or stop <= 0:
        return None
    targets = (
        sorted((p for p in targets if p > entry if long), reverse=False)
        if long
        else (sorted((p for p in targets if p < entry), reverse=True))
    )
    nearest = targets[0] if targets else None
    target = (
        nearest
        if nearest is not None and abs(nearest - entry) / risk >= 1.2
        else (
            float(
                Decimal(str(entry))
                + (Decimal(2) * Decimal(str(risk)) if long else -Decimal(2) * Decimal(str(risk)))
            )
        )
    )
    warnings = []
    if target != nearest:
        warnings.append("near_obstacle_fallback" if nearest is not None else "fixed_2R_fallback")
    target = tick_round(target, tick, not long)
    rr = float(abs(Decimal(str(target)) - Decimal(str(entry))) / Decimal(str(risk)))
    if target <= 0 or rr < 1.2 - 1e-10:
        return None
    return dict(
        stop_loss=stop,
        take_profit=target,
        actual_rr=rr,
        risk=risk,
        risk_atr=risk / atr,
        target_source="liquidity" if not warnings else "fixed_2R",
        nearest_obstacle=nearest,
        warnings=tuple(warnings),
    )
