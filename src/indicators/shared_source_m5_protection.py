"""Completed native M5 swing protection without refreshing original region locks."""

from bisect import bisect_left, bisect_right
from copy import deepcopy
from dataclasses import dataclass, replace
from datetime import timedelta
from decimal import Decimal

from indicators.domain import stable_id
from indicators.h1_m5_management import rounded
from indicators.h1_session_continuity import _pivots, _validate
from indicators.shared_source_book import merge_sources


@dataclass(frozen=True)
class M5ProtectionRule:
    mode: str = "none"

    def __post_init__(self):
        if self.mode not in ("none", "s04_optional", "s04_required", "both_optional"):
            raise ValueError("declared M5 protection policy required")

    @property
    def target_r(self):
        return 2.25

    @property
    def cash_only(self):
        return False


def timeline(bars, spec):
    _validate(bars, "M5", spec.symbol)
    active, events, decisions = [], [], []
    segment = 0

    def record(bar, reason, **fields):
        decisions.append(dict(known_at=bar.close_time, reason=reason, **deepcopy(fields)))

    for i, bar in enumerate(bars):
        if i and bars[i - 1].close_time != bar.open_time:
            record(
                bar, "m5_protection_gap_reset", missing_from=bars[i - 1].close_time, consumed=active
            )
            active, segment = [], i
        retained = []
        for pivot in active:
            sign = 1 if pivot["side"] == "low" else -1
            reason = None
            if bar.close_time - pivot["formed_at"] > timedelta(minutes=60):
                reason = "m5_protective_age_expired"
            elif sign * (Decimal(str(bar.close)) - Decimal(str(pivot["price"]))) < 0:
                reason = "m5_protective_close_broken"
            if reason:
                record(bar, reason, pivot=pivot)
            else:
                retained.append(pivot)
        active = retained
        for pivot in _pivots(bars, i, segment):
            center = bars[pivot["index"]]
            p = pivot | dict(
                formed_at=center.close_time,
                center_open=center.open_time,
                center_low=center.low,
                center_high=center.high,
                timeframe="M5",
            )
            active.append(p)
            record(bar, "completed_m5_protective_pivot", pivot=p)
        events.append(dict(observed_at=bar.close_time, pivots=deepcopy(active)))
    return dict(context_events=events, decisions=decisions)


def protect_sources(candidates, bars, spec, rule, contexts=None):
    _validate(bars, "M5", spec.symbol)
    merge_sources(candidates)
    if contexts is None:
        contexts = timeline(bars, spec)["context_events"]
    stamps = [c["observed_at"] for c in contexts]
    if stamps != sorted(set(stamps)):
        raise ValueError("ordered unique completed M5 observations required")
    closes = [b.close_time for b in bars]
    gaps = [b.open_time for i, b in enumerate(bars) if i and bars[i - 1].close_time != b.open_time]
    accepted, decisions = [], []
    for parent in sorted(
        candidates, key=lambda s: (s.inversion_time, s.details["execution_priority"])
    ):
        family = parent.details.get("source_family")
        if (
            family not in ("s04", "opening")
            or parent.symbol != spec.symbol
            or parent.direction not in ("long", "short")
        ):
            raise ValueError("matching prepared source family, symbol and direction required")
        clock = parent.inversion_time
        end = bisect_left(closes, clock)
        if end == len(bars) or closes[end] != clock:
            raise ValueError("exact observed M5 source confirmation required")
        enabled = rule.mode == "both_optional" or rule.mode.startswith("s04_") and family == "s04"
        pivot, child, evidence = None, parent, None
        if enabled:
            cindex = bisect_right(stamps, clock) - 1
            context = contexts[cindex] if cindex >= 0 else None
            gindex = bisect_right(gaps, clock) - 1
            gap = gaps[gindex] if gindex >= 0 else None
            sign = 1 if parent.direction == "long" else -1
            eligible = []
            if context and context["observed_at"] == clock:
                for p in context["pivots"]:
                    if (
                        p["side"] == ("low" if sign == 1 else "high")
                        and p["known_at"] <= clock
                        and timedelta(0) <= clock - p["formed_at"] <= timedelta(minutes=60)
                        and (gap is None or p["center_open"] >= gap)
                        and sign * (Decimal(str(bars[end].close)) - Decimal(str(p["price"])))
                        >= Decimal(str(spec.tick_size))
                    ):
                        eligible.append(p)
            pivot = (
                min(
                    eligible,
                    key=lambda p: (
                        -p["formed_at"].timestamp(),
                        -p["known_at"].timestamp(),
                        p["id"],
                    ),
                )
                if eligible
                else None
            )
            if pivot is not None:
                left = bisect_left(closes, pivot["formed_at"])
                known = bisect_left(closes, pivot["known_at"])
                if left >= len(bars) or known >= len(bars) or known != left + 2 or left < 2:
                    raise ValueError("observed strict two-wing M5 pivot required")
                center = bars[left]
                window = bars[left - 2 : known + 1]
                if (
                    center.open_time != pivot["center_open"]
                    or center.close_time != pivot["formed_at"]
                    or (center.low, center.high) != (pivot["center_low"], pivot["center_high"])
                    or pivot["price"] != (center.low if sign == 1 else center.high)
                    or any(
                        a.close_time != b.open_time
                        for a, b in zip(window, window[1:], strict=False)
                    )
                    or not any(
                        p["id"] == pivot["id"] and p["price"] == pivot["price"]
                        for p in _pivots(bars, known, left - 2)
                    )
                ):
                    raise ValueError("actual confirmed M5 pivot geometry required")
                leg = bars[left : end + 1]
                if any(a.close_time != b.open_time for a, b in zip(leg, leg[1:], strict=False)):
                    raise ValueError("contiguous M5 center-to-source leg required")
                if any(
                    sign * (Decimal(str(b.close)) - Decimal(str(pivot["price"]))) < 0
                    for b in bars[known + 1 : end + 1]
                ):
                    raise ValueError("invalidated M5 protection cannot survive in context")
                old = parent.details["stop_regions"]["regional"]
                identity = stable_id(
                    "shared-source-m5-protection-v1", parent.setup_id, rule, pivot["id"]
                )
                region = dict(
                    id=stable_id("m5-protective-union", identity),
                    low=min(old["low"], *(b.low for b in leg)),
                    high=max(old["high"], *(b.high for b in leg)),
                    first_open=center.open_time,
                    known_at=clock,
                )
                evidence = dict(
                    name="m5_center_to_source",
                    low=min(b.low for b in leg),
                    high=max(b.high for b in leg),
                    first_open=center.open_time,
                    known_at=clock,
                    pivot=deepcopy(pivot),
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
                    stop_loss=stop,
                    take_profit=parent.entry + 2.25 * (parent.entry - stop),
                    details=parent.details
                    | dict(
                        campaign_region=region.copy(),
                        region_buffer_atr=0.25,
                        stop_regions=parent.details["stop_regions"] | dict(regional=region),
                        regional_evidence=parent.details["regional_evidence"]
                        | dict(
                            components=parent.details["regional_evidence"]["components"]
                            + [evidence],
                            mode="m5_protective_full_leg",
                        ),
                        m5_protection=evidence,
                    ),
                )
        allowed = not (rule.mode == "s04_required" and family == "s04" and pivot is None)
        decisions.append(
            dict(
                known_at=clock,
                parent_setup_id=parent.setup_id,
                setup_id=child.setup_id if allowed else None,
                source_family=family,
                allowed=allowed,
                reason="m5_protection_disabled"
                if not enabled
                else "m5_protective_leg_applied"
                if pivot
                else "no_eligible_m5_protection",
                protection_evidence=evidence,
            )
        )
        if allowed:
            accepted.append(child)
    merged = merge_sources(accepted)
    return dict(
        setups=merged["setups"], protection_decisions=decisions, merge_decisions=merged["decisions"]
    )
