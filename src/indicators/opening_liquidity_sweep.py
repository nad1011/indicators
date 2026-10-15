"""Existing S04-style liquidity prerequisite for direct opening breakouts."""

from dataclasses import replace
from decimal import Decimal
from math import isfinite

from indicators.domain import stable_id
from indicators.h1_m5_management import rounded
from indicators.h1_session_continuity import _pivots, _validate
from indicators.ob_pdh_ifvg import previous_day_levels, sweep_events
from indicators.shared_source_book import merge_sources


def sweep_timeline(bars, spec):
    _validate(bars, "M5", spec.symbol)
    daily = previous_day_levels(bars)
    return dict(
        levels=daily["levels"],
        daily_decisions=daily["decisions"],
        events=sweep_events(bars, daily["levels"], spec),
    )


def sweep_sources(candidates, bars, spec, *, enabled, events=None, daily_levels=None):
    if type(enabled) is not bool:
        raise ValueError("declared boolean opening liquidity policy required")
    _validate(bars, "M5", spec.symbol)
    merge_sources(candidates)  # Validate originals before any refusal hides them.
    if events is None:
        state = sweep_timeline(bars, spec)
        events, daily_levels = state["events"], state["levels"]
    clocks = [e["known_at"] for e in events]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique closed sweep snapshots required")
    observed = {e["known_at"]: e for e in events}
    byclose = {b.close_time: i for i, b in enumerate(bars)}
    accepted, decisions = [], []
    for parent in sorted(
        candidates, key=lambda s: (s.inversion_time, s.details["execution_priority"])
    ):
        clock, family = parent.inversion_time, parent.details.get("source_family")
        if (
            family not in ("s04", "opening")
            or parent.symbol != spec.symbol
            or parent.direction not in ("long", "short")
        ):
            raise ValueError("matching prepared source family/symbol/direction required")
        atr = parent.details["atr_inversion"]
        if not isfinite(atr) or atr <= 0:
            raise ValueError("positive finite original ATR required")
        if any(
            parent.details["m5_structure"][k]["formed_at"] > clock for k in ("broken", "protected")
        ):
            raise ValueError("original forming extrema must be known before source")
        end = byclose.get(clock)
        if end is None:
            raise ValueError("exact observed source close required")
        gate = enabled and family == "opening"
        event = observed.get(clock) if gate else None
        sweep = event["sweeps"].get(parent.direction) if event is not None else None
        child, evidence = parent, None
        reason = "opening_sweep_disabled"
        allowed = True
        if gate:
            reason = "missing_unambiguous_opening_sweep"
            allowed = event is not None and not event["ambiguous"] and sweep is not None
            if allowed:
                left = byclose.get(sweep["known_at"])
                if left is None or not 0 <= end - left <= 12:
                    allowed, reason = False, "opening_sweep_expired_or_unobserved"
                else:
                    bar, level = bars[left], sweep["level"]
                    sign = 1 if parent.direction == "long" else -1
                    side = "low" if sign == 1 else "high"
                    price = Decimal(str(level["price"]))
                    adverse = Decimal(str(bar.low if sign == 1 else bar.high))
                    if (
                        sweep["index"] != left
                        or sweep["low"] != bar.low
                        or sweep["high"] != bar.high
                        or level["side"] != side
                        or level["known_at"] > bar.open_time
                        or sign * (price - adverse) < Decimal(str(spec.tick_size))
                        or sign * (Decimal(str(bar.close)) - price) <= 0
                    ):
                        raise ValueError("actual known liquidity sweep geometry required")
                    if "valid_until" in level:
                        if (
                            daily_levels is None
                            or level not in daily_levels
                            or bar.open_time >= level["valid_until"]
                        ):
                            raise ValueError(
                                "actual observed unexpired previous day level required"
                            )
                    else:
                        p = byclose.get(level["pivot_time"])
                        if (
                            p is None
                            or p < 2
                            or p + 2 >= left
                            or left - p > 72
                            or level not in _pivots(bars, p + 2, p - 2)
                            or any(
                                a.close_time != b.open_time
                                for a, b in zip(
                                    bars[p - 2 : left], bars[p - 1 : left + 1], strict=True
                                )
                            )
                        ):
                            raise ValueError(
                                "actual two-wing confirmed pivot before sweep open required"
                            )
                    leg = bars[left : end + 1]
                    if any(a.close_time != b.open_time for a, b in zip(leg, leg[1:], strict=False)):
                        allowed, reason = False, "opening_sweep_leg_gap"
                    else:
                        identity = stable_id(
                            "opening-liquidity-sweep-v1",
                            parent.setup_id,
                            sweep["known_at"],
                            level["id"],
                        )
                        old = parent.details["stop_regions"]["regional"]
                        region = old | dict(
                            id=stable_id("opening-sweep-union-v1", identity),
                            low=min(old["low"], level["price"], *(b.low for b in leg)),
                            high=max(old["high"], level["price"], *(b.high for b in leg)),
                            known_at=clock,
                        )
                        evidence = dict(
                            name="sweep_to_opening_source",
                            low=min(level["price"], *(b.low for b in leg)),
                            high=max(level["price"], *(b.high for b in leg)),
                            first_open=bar.open_time,
                            known_at=clock,
                            sweep=sweep,
                        )
                        stop = rounded(
                            (region["low"] if sign == 1 else region["high"])
                            - sign * max(spec.tick_size, 0.25 * atr),
                            spec.tick_size,
                            sign == -1,
                        )
                        child = replace(
                            parent,
                            setup_id=identity,
                            stop_loss=stop,
                            take_profit=parent.entry + 2.25 * (parent.entry - stop),
                            actual_rr=2.25,
                            details=parent.details
                            | dict(
                                campaign_region=region.copy(),
                                stop_regions=parent.details["stop_regions"] | dict(regional=region),
                                regional_evidence=parent.details["regional_evidence"]
                                | dict(
                                    components=parent.details["regional_evidence"]["components"]
                                    + [evidence]
                                ),
                                opening_liquidity_sweep=evidence,
                            ),
                        )
                        reason = "opening_liquidity_sweep_union"
        if allowed:
            accepted.append(child)
        decisions.append(
            dict(
                known_at=clock,
                parent_setup_id=parent.setup_id,
                setup_id=child.setup_id if allowed else None,
                source_family=family,
                gate_enabled=gate,
                allowed=allowed,
                reason=reason,
                sweep_evidence=evidence,
            )
        )
    return dict(setups=accepted, sweep_decisions=decisions)
