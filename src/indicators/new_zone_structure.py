"""Explicit new IFVG/OB formation tokens for unchanged strict region ledger."""

from bisect import bisect_left
from dataclasses import replace

from indicators.domain import stable_id
from indicators.h1_session_continuity import _validate


def annotate(setup, bars, spec):
    def at(clock):
        index = bisect_left(bars, clock, key=lambda b: b.close_time)
        if index == len(bars) or bars[index].close_time != clock:
            raise ValueError("observed completed evidence candle required")
        return index

    entry_index = at(setup.inversion_time)
    detail = setup.details
    if detail.get("source_kind") == "order_block":
        evidence = detail["order_block"]
        block = evidence["block"]
        origin, formation = at(block["candle_time"]), at(evidence["formation_known_at"])
        if not origin < formation <= entry_index or block["known_at"] != bars[formation].close_time:
            raise ValueError("completed opposing candle before block displacement required")
        source = bars[origin]
        if (block["low"], block["high"]) != (source.low, source.high):
            raise ValueError("actual order block candle geometry required")
        low_clock = high_clock = source.close_time
        low, high, known = source.low, source.high, bars[formation].close_time
        evidence_id = block["id"]
        kind = "new_displaced_order_block"
    else:
        formation = at(setup.fvg_time)
        origin = formation - 2
        if origin < 0 or formation >= entry_index:
            raise ValueError("completed three-candle FVG before inversion required")
        older, third = bars[origin], bars[formation]
        if setup.direction == "long":
            low, high = third.high, older.low
            low_clock, high_clock = third.close_time, older.close_time
        else:
            low, high = older.high, third.low
            low_clock, high_clock = older.close_time, third.close_time
        known = third.close_time
        zone = detail["stop_regions"]["ifvg"]
        if zone["known_at"] != known or (zone["low"], zone["high"]) != (low, high):
            raise ValueError("actual opposing FVG gap geometry required")
        evidence_id = zone["id"]
        kind = "new_formed_then_inverted_fvg"
    leg = bars[origin : entry_index + 1]
    _validate(leg, "M5", spec.symbol)
    if any(a.close_time != b.open_time for a, b in zip(leg, leg[1:], strict=False)):
        raise ValueError("contiguous source formation and confirmation required")
    if low >= high or (setup.zone_low, setup.zone_high) != (low, high):
        raise ValueError("source zone bounds must match actual candles")
    event = dict(
        id=stable_id("new-source-structure-v1", evidence_id),
        kind=kind,
        known_at=setup.inversion_time if setup.direction and kind.endswith("fvg") else known,
        broken=dict(price=high, formed_at=high_clock),
        protected=dict(price=low, formed_at=low_clock),
    )
    # Bound names encode two actual forming extrema, not direction-specific pivot claims.
    if setup.direction == "short":
        event["broken"], event["protected"] = event["protected"], event["broken"]
    region = detail["stop_regions"]["regional"]
    return replace(
        setup,
        details=detail
        | dict(
            m5_structure=event,
            campaign_region=region.copy(),
            campaign_evidence=dict(id=evidence_id, known_at=known),
            campaign_policy="new_source_formation_full_risk_region",
        ),
    )
