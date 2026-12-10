"""Causal account admission policies for additional IFVG positions."""

from decimal import Decimal

from indicators.research_search import financing_points

POLICIES = ("control", "single", "protected_same_direction", "fresh_zone")


def addition_admission(live, setup, bar, spec, policy):
    if policy not in POLICIES:
        raise ValueError("declared addition policy required")
    out = dict(
        policy=policy,
        known_at=bar.open_time,
        allowed=True,
        reason="addition_qualified",
        live_evidence=[],
    )
    if policy == "control":
        return out
    same = [state for state in live if state["setup"].direction == setup.direction]
    considered = live if policy == "single" else same
    for state in considered:
        financing = financing_points(
            state["entry_time"], bar.open_time, state["setup"].direction, state["swap"]
        )
        fee = (
            Decimal(str(state["costs"].slippage_points))
            + Decimal(str(state["commission_points"]))
            + Decimal(str(financing))
        )
        net = (
            state["sign"]
            * (Decimal(str(state["active_stop"])) - Decimal(str(state["entry_price"])))
            - fee
        )
        out["live_evidence"].append(
            dict(
                setup_id=state["setup"].setup_id,
                direction=state["setup"].direction,
                entry_time=state["entry_time"],
                entry_price=state["entry_price"],
                active_stop=state["active_stop"],
                financing_points=financing,
                exit_fee_points=float(fee),
                net_stop_points=float(net),
                net_stop_money=float(net) * state["lots"] * spec.money_per_point,
            )
        )
        if policy == "single":
            out.update(allowed=False, reason="single_position_policy")
        elif policy == "protected_same_direction" and net < 0:
            out.update(allowed=False, reason="unprotected_same_direction")
        elif policy == "fresh_zone" and (
            setup.fvg_time is None or not state["entry_time"] < setup.fvg_time <= bar.open_time
        ):
            out.update(allowed=False, reason="formation_predates_live_entry")
    return out
