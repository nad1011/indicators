"""Unswept opposing references and an open-only fixed-target room gate."""

import math
from bisect import bisect_right
from copy import deepcopy
from dataclasses import dataclass, replace
from decimal import Decimal

from indicators.domain import stable_id
from indicators.fixed_structure_account import initialize
from indicators.h1_m5_management import spread_at
from indicators.h1_session_continuity import _pivots, _validate


@dataclass(frozen=True)
class RoomRule:
    control: bool = False
    h1_pivots: bool = False
    ifvg_only: bool = False
    cash_only: bool = False

    def __post_init__(self):
        if any(
            type(v) is not bool
            for v in (self.control, self.h1_pivots, self.ifvg_only, self.cash_only)
        ):
            raise ValueError("declared boolean room filters required")
        if self.control and (self.h1_pivots or self.ifvg_only):
            raise ValueError("control must preserve original parents")
        if self.cash_only:
            raise ValueError("cash filter is not declared in this room experiment")

    @property
    def target_r(self):
        return 2.25


def obstacles(bars, spec, daily_levels=()):
    if not bars:
        return dict(context_events=[], decisions=[])
    _validate(bars, bars[0].timeframe, spec.symbol)
    external = sorted(daily_levels, key=lambda z: (z["known_at"], z["id"]))
    active, events, decisions = [], [], []
    pointer, segment = 0, 0
    tick = Decimal(str(spec.tick_size))

    def record(clock, reason, **fields):
        decisions.append(dict(known_at=clock, reason=reason, **deepcopy(fields)))

    def publish(clock):
        nonlocal pointer, active
        while pointer < len(external) and external[pointer]["known_at"] <= clock:
            z = external[pointer]
            pointer += 1
            active = [p for p in active if "valid_until" not in p or p["known_at"] == z["known_at"]]
            active.append(deepcopy(z) | dict(timeframe=bars[0].timeframe))
            record(z["known_at"], "published_observed_day_reference", level=z)

    def expire(index, clock):
        nonlocal active
        retained = []
        for z in active:
            expired = clock >= z["valid_until"] if "valid_until" in z else index - z["index"] > 72
            if expired:
                record(clock, "reference_expired", level=z)
            else:
                retained.append(z)
        active = retained

    for i, bar in enumerate(bars):
        if i and bars[i - 1].close_time != bar.open_time:
            for z in active:
                if "valid_until" not in z:
                    record(bar.open_time, "gap_clears_pivot", level=z)
            active = [z for z in active if "valid_until" in z]
            segment = i
        publish(bar.open_time)
        expire(i, bar.open_time)
        retained = []
        for z in active:
            sign = 1 if z["side"] == "high" else -1
            extreme = bar.high if sign == 1 else bar.low
            if sign * (Decimal(str(extreme)) - Decimal(str(z["price"]))) >= tick:
                record(bar.close_time, "first_reference_penetration", level=z)
            else:
                retained.append(z)
        active = retained
        for z in _pivots(bars, i, segment):
            z = z | dict(formed_at=z["pivot_time"], timeframe=bar.timeframe, kind="confirmed_pivot")
            active.append(z)
            record(bar.close_time, "confirmed_reference_pivot", level=z)
        publish(bar.close_time)
        expire(i, bar.close_time)
        events.append(dict(observed_at=bar.close_time, levels=deepcopy(active)))
    decisions.sort(key=lambda d: d["known_at"])
    return dict(context_events=events, decisions=decisions)


def filter_source(parents, bars, spec, costs, rule, m5_contexts, h1_contexts=()):
    _validate(bars, "M5", spec.symbol)
    clocks = []
    for contexts in (m5_contexts, h1_contexts):
        known = [c["observed_at"] for c in contexts]
        if known != sorted(set(known)):
            raise ValueError("ordered unique completed reference observations required")
        clocks.append(known)
    byclose = {b.close_time: i for i, b in enumerate(bars)}
    selected, decisions = [], []
    for parent in parents:
        clock, reason, evidence = parent.inversion_time, None, {}
        index = byclose.get(clock)
        if rule.control:
            selected.append(parent)
            reason = "control_qualified"
        elif rule.ifvg_only and parent.details.get("source_kind") == "order_block":
            reason = "excluded_order_block"
        elif index is None or index + 1 >= len(bars):
            reason = "missing_contiguous_next_open"
        elif bars[index + 1].open_time != clock:
            reason = "missing_contiguous_next_open"
        else:
            opening = bars[index + 1]
            if costs.use_historical_spread:
                if opening.spread is None or spec.point is None:
                    raise ValueError("historical spread unavailable")
                opening = replace(opening, spread=max(opening.spread, math.ceil(1.52 / spec.point)))
            try:
                state = initialize(
                    parent, opening, spec, costs, None, target_r=2.25, stop_mode="regional"
                )
            except ValueError as exc:
                reason = str(exc)
            else:
                sign, entry, target = state["sign"], state["entry_price"], state["initial_target"]
                adjustment = spread_at(opening, spec, costs) if sign == -1 else 0
                levels = []
                for stream_index, (contexts, stamps) in enumerate(
                    zip((m5_contexts, h1_contexts), clocks, strict=True)
                ):
                    if stream_index == 1 and not rule.h1_pivots:
                        continue
                    j = bisect_right(stamps, clock) - 1
                    if j >= 0:
                        levels.extend(contexts[j]["levels"])
                ahead = []
                for z in levels:
                    if z["side"] != ("high" if sign == 1 else "low") or z["known_at"] > clock:
                        continue
                    quote = float(Decimal(str(z["price"])) + Decimal(str(adjustment)))
                    if sign * (Decimal(str(quote)) - Decimal(str(entry))) > 0:
                        ahead.append((sign * (quote - entry), z["id"], quote, z))
                nearest = min(ahead, key=lambda x: (x[0], x[1])) if ahead else None
                evidence = dict(
                    known_at=clock,
                    executable_entry=entry,
                    initial_stop=state["initial_stop"],
                    fixed_target=target,
                    short_obstacle_ask_adjustment=adjustment,
                    nearest_reference=deepcopy(nearest[3]) if nearest else None,
                    obstacle_execution_quote=nearest[2] if nearest else None,
                    observed_ahead_references=len(ahead),
                )
                reason = (
                    "no_known_obstacle"
                    if nearest is None
                    else "fixed_target_beyond_known_liquidity"
                    if sign * (Decimal(str(target)) - Decimal(str(nearest[2]))) > 0
                    else "fixed_target_has_known_room"
                )
                if reason != "fixed_target_beyond_known_liquidity":
                    child = replace(
                        parent,
                        setup_id=stable_id("target-liquidity-room-v1", parent.setup_id, rule),
                        version="target-liquidity-room-v1",
                        details=parent.details
                        | dict(
                            parent_setup_id=parent.setup_id,
                            execution_rule=rule,
                            target_r=2.25,
                            liquidity_room_evidence=evidence.copy(),
                        ),
                    )
                    selected.append(child)
        decisions.append(
            dict(
                parent_setup_id=parent.setup_id,
                known_at=clock,
                reason=reason,
                allowed=reason
                in ("control_qualified", "no_known_obstacle", "fixed_target_has_known_room"),
                evidence=evidence,
            )
        )
    return dict(setups=selected, decisions=decisions)
