"""New M5 structure research, separate from selected S04."""

from bisect import bisect_left, bisect_right
from collections import deque
from dataclasses import replace
from decimal import Decimal

from indicators.domain import stable_id
from indicators.h1_session_continuity import _pivots, _validate
from indicators.recent_input_quality import physical_priority
from indicators.s04_refinement import merge_extra


def structure_events(bars, spec):
    """Active completed displacement episodes; no pivot from the current close."""
    _validate(bars, "M5", spec.symbol)
    ranges = deque(maxlen=14)
    levels, used, active = {}, set(), None
    segment = 0
    result = []
    for i, bar in enumerate(bars):
        if i and bars[i - 1].close_time != bar.open_time:
            levels, used, active = {}, set(), None
            ranges.clear()
            segment = i
        atr = sum(ranges) / 14 if len(ranges) == 14 else None
        previous = bars[i - 1].close if i > segment else bar.open
        ranges.append(max(bar.high - bar.low, abs(bar.high - previous), abs(bar.low - previous)))
        if active is not None:
            sign = 1 if active["direction"] == "long" else -1
            if i - active["index"] > 12 or sign * (bar.close - active["protected"]["price"]) < 0:
                active = None
        if atr is not None and "high" in levels and "low" in levels:
            for direction, sign, side, opposite in (
                ("long", 1, "high", "low"),
                ("short", -1, "low", "high"),
            ):
                broken, protected = levels[side], levels[opposite]
                crossed = sign * (
                    Decimal(str(bar.close)) - Decimal(str(broken["price"]))
                ) >= Decimal(str(spec.tick_size))
                if not crossed or broken["id"] in used:
                    continue
                # A weak first cross is consumed, never upgraded after seeing its outcome.
                used.add(broken["id"])
                if (
                    i - protected["index"] > 12
                    or sign * (bar.close - bar.open) <= 0
                    or sign * (bar.close - bar.open) < 0.5 * atr
                    or sign * (bar.close - protected["price"]) <= 0
                ):
                    continue
                active = dict(
                    id=stable_id(
                        "m5-structure-campaign-v1", broken["id"], protected["id"], bar.close_time
                    ),
                    direction=direction,
                    index=i,
                    known_at=bar.close_time,
                    broken=broken.copy(),
                    protected=protected.copy(),
                    atr=atr,
                )
                break
        result.append(active)
        # Right-wing confirmation becomes usable only by a later candle.
        for pivot in _pivots(bars, i, segment):
            levels[pivot["side"]] = pivot
    return result


def _region(setup):
    return setup.details.get("campaign_region") or setup.details["stop_regions"]["regional"]


def _overlap(a, b):
    return a["low"] <= b["high"] and b["low"] <= a["high"]


def _formed_at(level):
    # Fixed observed session extrema are not claimed to be confirmed pivots.
    return level["pivot_time"] if "pivot_time" in level else level["formed_at"]


class StructureCampaignLedger:
    """Consumed intervals persist after exit; fresh confirmed structure unlocks."""

    def __init__(self):
        self.consumed = []

    def check_live(self, setup, live):
        return (
            "live_region_overlap"
            if any(_overlap(_region(setup), _region(state["setup"])) for state in live)
            else None
        )

    def check(self, setup):
        region = _region(setup)
        evidence = setup.details["campaign_evidence"]
        event = setup.details.get("m5_structure")
        for previous in self.consumed:
            if evidence["id"] == previous["evidence"]:
                return "consumed_evidence"
            if not _overlap(region, previous):
                continue
            fresh = bool(
                event
                and event["id"] != previous["structure"]
                and event["known_at"] > previous["entered"]
                and event["known_at"] <= setup.inversion_time
                and _formed_at(event["broken"]) > previous["entered"]
                and _formed_at(event["protected"]) > previous["entered"]
                and evidence["known_at"] > previous["entered"]
            )
            if not fresh:
                return "consumed_region"
        return None

    def consume(self, setup, *, entered_at=None):
        entered = setup.inversion_time if entered_at is None else entered_at
        if entered < setup.inversion_time:
            raise ValueError("fill cannot precede source confirmation")
        reason = self.check(setup)
        if reason:
            raise ValueError(reason)
        event = setup.details.get("m5_structure")
        self.consumed.append(
            _region(setup)
            | dict(
                setup_id=setup.setup_id,
                entered=entered,
                evidence=setup.details["campaign_evidence"]["id"],
                structure=event["id"] if event else None,
            )
        )


def prepare_retest(setup, bars, spec):
    evidence = setup.details["breakout_retest"]
    left = bisect_left(bars, evidence["level"]["range_first_open"], key=lambda b: b.open_time)
    right = bisect_right(bars, setup.inversion_time, key=lambda b: b.close_time)
    leg = bars[left:right]
    if (
        not leg
        or leg[0].open_time != evidence["level"]["range_first_open"]
        or leg[-1].close_time != setup.inversion_time
        or any(a.close_time != b.open_time for a, b in zip(leg, leg[1:], strict=False))
    ):
        raise ValueError("contiguous completed breakout leg required")
    region = dict(
        id=stable_id("protected-retest-v1", setup.setup_id),
        low=min(b.low for b in leg),
        high=max(b.high for b in leg),
        known_at=setup.inversion_time,
        first_open=leg[0].open_time,
    )
    return replace(
        setup,
        details=setup.details
        | dict(
            source_kind="breakout_retest",
            campaign_region=region.copy(),
            campaign_evidence=dict(id=evidence["id"], known_at=evidence["formation_known_at"]),
            region_buffer_atr=0.25,
            execution_priority=physical_priority(setup, "breakout_retest"),
            stop_regions=setup.details["stop_regions"] | dict(regional=region),
            regional_evidence=dict(
                components=[dict(name="full_breakout_retest_leg", **region)],
                original_atr=setup.details["atr_inversion"],
                buffer_atr=0.25,
            ),
        ),
    )


def annotate(setups, bars, events):
    result = []
    for setup in setups:
        index = bisect_right(bars, setup.inversion_time, key=lambda b: b.close_time) - 1
        if index < 0 or bars[index].close_time != setup.inversion_time:
            raise ValueError("completed setup candle required")
        event = events[index]
        if event and event["direction"] != setup.direction:
            event = None
        details = setup.details.copy()
        if "campaign_evidence" not in details:
            sweep = details["sweep"]
            details["campaign_evidence"] = dict(
                id=stable_id("consumed-sweep-v1", setup.direction, sweep["known_at"]),
                known_at=sweep["known_at"],
            )
        details["m5_structure"] = event
        if event:
            old = details["stop_regions"]["regional"]
            pivot = event["protected"]
            region = old | dict(
                low=min(old["low"], pivot["price"]), high=max(old["high"], pivot["price"])
            )
            details["stop_regions"] = details["stop_regions"] | dict(regional=region)
            ev = details["regional_evidence"]
            component = dict(
                name="new_structure_protected_pivot",
                low=pivot["price"],
                high=pivot["price"],
                known_at=pivot["known_at"],
                pivot_time=pivot["pivot_time"],
            )
            details["regional_evidence"] = ev | dict(components=ev["components"] + [component])
        result.append(replace(setup, details=details))
    return result


def merge_dispositions(original, extra, profile):
    occupied = {(s.direction, s.inversion_time) for s in original}
    excluded = [
        dict(
            profile=profile,
            setup_id=s.setup_id,
            decision_time=s.inversion_time,
            allowed=False,
            reason="existing_source_priority",
        )
        for s in extra
        if (s.direction, s.inversion_time) in occupied
    ]
    return merge_extra(original, extra), excluded
