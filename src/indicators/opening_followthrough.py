"""Exact next completed M5 held breakout; immutable original formation tokens."""

from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
from math import isfinite

from indicators.domain import stable_id
from indicators.h1_m5_management import rounded
from indicators.h1_session_continuity import _validate
from indicators.shared_source_book import merge_sources


def follow_sources(candidates, bars, spec, *, enabled):
    if type(enabled) is not bool:
        raise ValueError("declared boolean opening follow-through policy required")
    _validate(bars, "M5", spec.symbol)
    merge_sources(candidates)  # Validate all originals before any refusal.
    byclose = {b.close_time: i for i, b in enumerate(bars)}
    accepted, decisions = [], []
    for parent in sorted(
        candidates, key=lambda s: (s.inversion_time, s.details["execution_priority"])
    ):
        clock = parent.inversion_time
        family = parent.details.get("source_family")
        if (
            family not in ("s04", "opening")
            or parent.symbol != spec.symbol
            or parent.direction not in ("long", "short")
        ):
            raise ValueError("declared original source family/symbol required")
        atr = parent.details["atr_inversion"]
        if not isfinite(atr) or atr <= 0:
            raise ValueError("positive finite original source ATR required")
        structure = parent.details["m5_structure"]
        if any(structure[k]["formed_at"] > clock for k in ("broken", "protected")):
            raise ValueError("original forming extrema must be observed before source")
        index = byclose.get(clock)
        if index is None:
            raise ValueError("exact observed source close required")

        def record(
            known, reason, allowed=False, child=None, *, parent=parent, family=family, **fields
        ):
            decisions.append(
                dict(
                    known_at=known,
                    parent_setup_id=parent.setup_id,
                    setup_id=child.setup_id if child is not None else None,
                    source_family=family,
                    gate_enabled=enabled and family == "opening",
                    allowed=allowed,
                    reason=reason,
                    **fields,
                )
            )

        if not enabled or family != "opening":
            accepted.append(parent)
            record(clock, "opening_followthrough_disabled", True, parent)
            continue
        record(clock, "awaiting_exact_follow_bar")
        if index + 1 >= len(bars):
            continue
        follow = bars[index + 1]
        if follow.open_time != clock or follow.close_time != clock + timedelta(minutes=5):
            record(follow.open_time, "opening_followthrough_gap")
            continue
        sign = 1 if parent.direction == "long" else -1
        edge = parent.details["m5_structure"]["broken"]["price"]
        old = parent.details["stop_regions"]["regional"]
        distal = old["low" if sign == 1 else "high"]
        body = sign * (Decimal(str(follow.close)) - Decimal(str(follow.open)))
        distance = sign * (Decimal(str(follow.close)) - Decimal(str(edge)))
        invalid = sign * (Decimal(str(follow.close)) - Decimal(str(distal))) < 0
        if body <= 0 or distance < Decimal(str(spec.tick_size)) or invalid:
            record(
                follow.close_time,
                "opening_followthrough_refused",
                body=float(body),
                boundary_distance=float(distance),
                original_boundary=edge,
                source_known_at=clock,
            )
            continue
        identity = stable_id("opening-followthrough-v1", parent.setup_id)
        region = old | dict(
            id=stable_id("opening-followthrough-union-v1", identity),
            low=min(old["low"], follow.low),
            high=max(old["high"], follow.high),
            known_at=follow.close_time,
        )
        component = dict(
            name="opening_followthrough_whole_bar",
            low=follow.low,
            high=follow.high,
            first_open=follow.open_time,
            known_at=follow.close_time,
        )
        atr = parent.details["atr_inversion"]
        stop = rounded(
            (region["low"] if sign == 1 else region["high"])
            - sign * max(spec.tick_size, 0.25 * atr),
            spec.tick_size,
            sign == -1,
        )
        child = replace(
            parent,
            setup_id=identity,
            inversion_time=follow.close_time,
            entry=follow.close,
            stop_loss=stop,
            take_profit=follow.close + 2.25 * (follow.close - stop),
            actual_rr=2.25,
            details=parent.details
            | dict(
                campaign_region=region.copy(),
                stop_regions=parent.details["stop_regions"] | dict(regional=region),
                regional_evidence=parent.details["regional_evidence"]
                | dict(components=parent.details["regional_evidence"]["components"] + [component]),
                opening_followthrough=dict(
                    parent_setup_id=parent.setup_id,
                    source_known_at=clock,
                    known_at=follow.close_time,
                    original_boundary=edge,
                    follow_bar=component,
                ),
            ),
        )
        accepted.append(child)
        record(
            follow.close_time,
            "opening_followthrough_confirmed",
            True,
            child,
            body=float(body),
            boundary_distance=float(distance),
            original_boundary=edge,
            source_known_at=clock,
        )
    decisions.sort(key=lambda d: (d["known_at"], d["parent_setup_id"], d["reason"]))
    return dict(setups=accepted, follow_decisions=decisions)
