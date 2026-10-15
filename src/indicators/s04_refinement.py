"""Causal, finite S04 refinement hypotheses; frozen S04 remains unchanged."""

from bisect import bisect_left, bisect_right
from collections import deque
from dataclasses import replace
from datetime import timedelta

from indicators.domain import Setup, stable_id
from indicators.h1_session_continuity import _pivots, structure_timeline
from indicators.ob_pdh_ifvg import sweep_events


def context_id(setup):
    context = setup.details["h1_structure"]
    return context.get("h1_fvg", {}).get("id") or stable_id(
        "h1-pivot-context", context.get("broken_level_id"), context["structure_known_at"]
    )


class CampaignLedger:
    """Fixed consumed intervals; only successful fills consume a campaign."""

    def __init__(self):
        self.consumed = []

    def check(self, setup):
        region = setup.details.get("campaign_region") or setup.details["stop_regions"]["regional"]
        sweep = setup.details["sweep"]["known_at"]
        context = context_id(setup)
        for previous in self.consumed:
            if previous["direction"] != setup.direction:
                continue
            if sweep == previous["sweep"]:
                return "consumed_sweep"
            overlap = region["low"] <= previous["high"] and previous["low"] <= region["high"]
            if overlap and (context == previous["context"] or sweep <= previous["entered"]):
                return "consumed_region"
        return None

    def consume(self, setup):
        reason = self.check(setup)
        if reason:
            raise ValueError(reason)
        region = setup.details.get("campaign_region") or setup.details["stop_regions"]["regional"]
        self.consumed.append(
            dict(
                direction=setup.direction,
                context=context_id(setup),
                sweep=setup.details["sweep"]["known_at"],
                entered=setup.inversion_time,
                low=region["low"],
                high=region["high"],
                setup_id=setup.setup_id,
            )
        )


def protect_setup(setup, bars, spec, *, include_pivot=True):
    right = bisect_right(bars, setup.inversion_time, key=lambda b: b.close_time)
    left = bisect_left(bars, setup.details["sweep"]["known_at"], key=lambda b: b.close_time)
    leg = bars[left:right]
    if (
        not leg
        or leg[-1].close_time != setup.inversion_time
        or any(a.close_time != b.open_time for a, b in zip(leg, leg[1:], strict=False))
    ):
        raise ValueError("contiguous completed sweep leg required")
    if leg[0].close_time != setup.details["sweep"]["known_at"]:
        raise ValueError("observed sweep bar required")
    old = setup.details["stop_regions"]["regional"]
    if old["known_at"] > setup.inversion_time:
        raise ValueError("future original region")
    components = list(setup.details["regional_evidence"]["components"])
    components.append(
        dict(
            name="sweep_to_confirmation",
            low=min(b.low for b in leg),
            high=max(b.high for b in leg),
            first_open=leg[0].open_time,
            known_at=setup.inversion_time,
        )
    )
    if include_pivot:
        final = right - 1
        start = max(0, final - 16)
        segment = start
        candidates = []
        side = "low" if setup.direction == "long" else "high"
        sign = 1 if setup.direction == "long" else -1
        for index in range(start, right):
            if index > start and bars[index - 1].close_time != bars[index].open_time:
                segment = index
                candidates.clear()
            candidates.extend(
                p
                for p in _pivots(bars, index, segment)
                if p["side"] == side
                and final - p["index"] <= 12
                and sign * (leg[-1].close - p["price"]) >= spec.tick_size
            )
        if candidates:
            pivot = candidates[-1]
            components.append(
                dict(
                    name="confirmed_m5_pivot",
                    low=pivot["price"],
                    high=pivot["price"],
                    known_at=pivot["known_at"],
                    pivot_time=pivot["pivot_time"],
                    id=pivot["id"],
                )
            )
    low = min(old["low"], *(c["low"] for c in components))
    high = max(old["high"], *(c["high"] for c in components))
    identity = stable_id("s04-protected-leg-v1", setup.setup_id, include_pivot)
    region = dict(id=identity, low=low, high=high, known_at=setup.inversion_time)
    return replace(
        setup,
        setup_id=identity,
        details=setup.details
        | dict(
            campaign_region=setup.details.get("campaign_region", old),
            stop_regions=setup.details["stop_regions"] | dict(regional=region),
            regional_evidence=setup.details["regional_evidence"]
            | dict(
                components=components,
                mode="sweep_leg_pivot" if include_pivot else "sweep_leg",
            ),
        ),
    )


def broader_context(h1, original, spec):
    pivots = {c["observed_at"]: c for c in structure_timeline(h1, spec, pivot_width=1)}
    result = []
    for context in original:
        fallback = pivots.get(context["observed_at"])
        if context["direction"] is None and fallback and fallback["direction"]:
            result.append(fallback | dict(context_kind="confirmed_h1_pivot_break"))
        else:
            result.append(context)
    return result


def range_break_sources(bars, contexts, spec, daily_levels):
    """Fresh sweep/reclaim plus displacement through completed six-bar range."""
    sweeps = sweep_events(bars, daily_levels, spec)
    ranges = deque(maxlen=14)
    pointer, context, segment = 0, None, 0
    setups = []
    for index, bar in enumerate(bars):
        if index and bars[index - 1].close_time != bar.open_time:
            segment = index
            ranges.clear()
        while pointer < len(contexts) and contexts[pointer]["observed_at"] <= bar.close_time:
            context = contexts[pointer]
            pointer += 1
        atr = sum(ranges) / 14 if len(ranges) == 14 else None
        prior_close = bars[index - 1].close if index > segment else bar.open
        ranges.append(
            max(bar.high - bar.low, abs(bar.high - prior_close), abs(bar.low - prior_close))
        )
        if index - segment < 14 or atr is None or not context or not context["direction"]:
            continue
        if context["observed_at"] < bar.open_time.replace(minute=0, second=0, microsecond=0):
            continue
        known = context["structure_known_at"]
        if known is None or not timedelta(0) <= bar.close_time - known <= timedelta(hours=24):
            continue
        direction = context["direction"]
        sign = 1 if direction == "long" else -1
        sweep = sweeps[index]["sweeps"].get(direction)
        if sweep is None or sweeps[index]["ambiguous"]:
            continue
        previous = bars[index - 6 : index]
        level = max(b.high for b in previous) if sign == 1 else min(b.low for b in previous)
        if (
            sign * (bar.close - bar.open) < 0.5 * atr
            or sign * (bar.close - level) < spec.tick_size
            or sign * (previous[-1].close - level) > 0
        ):
            continue
        low, high = min(sweep["low"], bar.low), max(sweep["high"], bar.high)
        region = dict(
            id=stable_id("s04-sweep-range", sweep["known_at"], bar.close_time),
            low=low,
            high=high,
            known_at=bar.close_time,
        )
        identity = stable_id("s04-sweep-break-v1", direction, bar.close_time, sweep["known_at"])
        stop = (low if sign == 1 else high) - sign * max(spec.tick_size, 0.25 * atr)
        setups.append(
            Setup(
                identity,
                bar.symbol,
                direction,
                bar.close_time,
                bar.close,
                stop,
                bar.close + sign * 2.25 * abs(bar.close - stop),
                2.25,
                sweep_time=sweep["known_at"],
                fvg_time=bar.close_time,
                zone_low=bar.low,
                zone_high=bar.high,
                version="s04-refinement-v1",
                h1_status="aligned",
                details=dict(
                    source_kind="sweep_range_break",
                    atr_inversion=atr,
                    h1_structure=context.copy(),
                    sweep=sweep,
                    region_buffer_atr=0.25,
                    execution_priority=stable_id("s04-range-physical", direction, bar.close_time),
                    broken_range=dict(
                        level=level,
                        first_open=previous[0].open_time,
                        known_at=previous[-1].close_time,
                    ),
                    stop_regions=dict(regional=region),
                    regional_evidence=dict(
                        components=[dict(name="sweep_signal", **region)],
                        original_atr=atr,
                        buffer_atr=0.25,
                        mode="union",
                    ),
                ),
            )
        )
    return setups


def merge_extra(original, extra):
    occupied = {(s.direction, s.inversion_time) for s in original}
    return sorted(
        original + [s for s in extra if (s.direction, s.inversion_time) not in occupied],
        key=lambda s: (s.inversion_time, s.details["execution_priority"]),
    )
