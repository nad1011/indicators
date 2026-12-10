"""Fixed, selected S04 rules; no tuning and no terminal adapter."""

import math
from dataclasses import replace

from indicators.domain import stable_id
from indicators.h1_fvg_continuity import timeline
from indicators.h1_session_continuity import SignalRule
from indicators.ob_pdh_ifvg import (
    merge_sources,
    order_block_source,
    previous_day_levels,
    regionalize,
)
from indicators.ob_pdh_ifvg_scan import scan

VERSION = "s04-v1"


def be_proposal(bars, sign, entry, stop, atr, prior_above_one, tick, fee):
    """Small mirrored Pine fixture; production account uses original manager."""
    if len(bars) != 7 or not prior_above_one:
        return None
    current, prior = bars[-1], bars[:-1]
    level = max(b["high"] for b in prior) if sign == 1 else min(b["low"] for b in prior)
    extreme = current["high"] if sign == 1 else current["low"]
    body = sign * (current["close"] - current["open"])
    reject = (
        sign * (extreme - level) >= tick - 1e-10
        and sign * (current["close"] - level) < 0
        and body <= -0.25 * atr
    )
    proposed = (math.ceil if sign == 1 else math.floor)((entry + sign * fee) / tick) * tick
    if reject and sign * (proposed - stop) > 0 and sign * (current["close"] - proposed) > tick:
        return proposed
    return None


def configuration():
    return dict(
        source="continuity_combined",
        context_model="continuity",
        entry_policy="combined",
        entry_depth="combined",
        sweep_policy="required",
        entry_mode="direct",
        addition_policy="control",
        maximum_positions=6,
        regional_mode="union",
        geometry_key="union_0.25",
        stop_mode="regional",
        lookback=6,
        buffer_atr=0.25,
        target_r=2.25,
        support_mode="none",
        trailing=False,
        minimum_extension_r=1,
        be_mode="liquidity",
        spread_floor_points=1.52,
    )


def widen(setup):
    """Same original-child transform/IDs as S04; double transforms are rejected."""
    detail = setup.details
    if detail.get("region_buffer_atr") != 0.05:
        raise ValueError("original .05 regional child required")
    region = detail["stop_regions"]["regional"]
    components = list(detail["regional_evidence"]["components"])
    if region["known_at"] > setup.inversion_time or any(
        c["known_at"] > setup.inversion_time for c in components
    ):
        raise ValueError("future original component")
    identity = stable_id("h1-continuity-wider-stop-v1", setup.setup_id, "union", 0.25)
    return replace(
        setup,
        setup_id=identity,
        details=detail
        | dict(
            region_buffer_atr=0.25,
            regional_evidence=detail["regional_evidence"]
            | dict(
                mode="union",
                lookback=6,
                buffer_atr=0.25,
                components=components,
                original_regional_setup_id=setup.setup_id,
            ),
            stop_regions=detail["stop_regions"]
            | dict(
                regional=dict(
                    id=stable_id("h1-continuity-wider-region-v1", identity),
                    low=region["low"],
                    high=region["high"],
                    known_at=setup.inversion_time,
                )
            ),
        ),
    )


def sources(bars, h1, spec):
    context = timeline(h1, spec)
    daily = previous_day_levels(bars)
    rule = SignalRule(h1_hours=24, zone_bars=30, sweep_required=True, entry_mode="inversion")
    ifvg = scan(bars, context["context_events"], spec, rule, daily["levels"])
    blocks = order_block_source(bars, context["context_events"], spec, daily["levels"])
    children = []
    for parent in merge_sources(ifvg["setups"], blocks["setups"]):
        if parent.details.get("source_kind") != "order_block":
            parent = replace(parent, details=parent.details | dict(ifvg_signal_rule=rule))
        children.append(widen(regionalize(parent, bars, spec)))
    return dict(
        setups=children,
        contexts=context["context_events"],
        context_decisions=context["decisions"],
        daily=daily,
        ifvg_decisions=ifvg["decisions"],
        block_decisions=blocks["decisions"],
    )
