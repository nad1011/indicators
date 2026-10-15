"""Completed intact M15 swing protection; original M5 formation locks remain fixed."""

from bisect import bisect_left, bisect_right
from copy import deepcopy
from dataclasses import dataclass, replace
from datetime import timedelta
from decimal import Decimal

from indicators.domain import stable_id
from indicators.h1_session_continuity import _pivots, _validate
from indicators.m15_fvg_context import aggregate


@dataclass(frozen=True)
class ProtectionRule:
    control: bool = False
    required: bool = False
    cash_only: bool = False

    def __post_init__(self):
        if any(type(v) is not bool for v in (self.control, self.required, self.cash_only)):
            raise ValueError("declared boolean protection policy required")
        if self.cash_only or self.control and self.required:
            raise ValueError("undeclared protection policy")

    @property
    def target_r(self):
        return 2.25


def timeline(quarters, spec):
    _validate(quarters, "M15", spec.symbol)
    active, events, decisions = [], [], []
    segment = 0

    def record(bar, reason, **fields):
        decisions.append(dict(known_at=bar.close_time, reason=reason, **deepcopy(fields)))

    for i, bar in enumerate(quarters):
        if i and quarters[i - 1].close_time != bar.open_time:
            record(
                bar,
                "missing_m15_slot_reset",
                missing_from=quarters[i - 1].close_time,
                consumed=active,
            )
            active, segment = [], i
        retained = []
        for p in active:
            sign = 1 if p["side"] == "low" else -1
            reason = None
            if bar.close_time - p["formed_at"] > timedelta(hours=3):
                reason = "protective_center_age_expired"
            elif sign * (Decimal(str(bar.close)) - Decimal(str(p["price"]))) < 0:
                reason = "protective_close_broken"
            if reason:
                record(bar, reason, pivot=p)
            else:
                retained.append(p)
        active = retained
        for p in _pivots(quarters, i, segment):
            center = quarters[p["index"]]
            pivot = p | dict(
                formed_at=center.close_time,
                center_open=center.open_time,
                center_low=center.low,
                center_high=center.high,
                source_opens=center.source_opens,
                timeframe="M15",
            )
            active.append(pivot)
            record(bar, "completed_protective_pivot", pivot=pivot)
        events.append(dict(observed_at=bar.close_time, pivots=deepcopy(active)))
    return dict(context_events=events, decisions=decisions)


def protect_source(parents, bars, spec, rule, contexts=None):
    _validate(bars, "M5", spec.symbol)
    if contexts is None:
        contexts = timeline(aggregate(bars, spec), spec)["context_events"]
    clocks = [e["observed_at"] for e in contexts]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique completed M15 observations required")
    closes = [b.close_time for b in bars]
    opens = [b.open_time for b in bars]
    gaps = [b.open_time for i, b in enumerate(bars) if i and bars[i - 1].close_time != b.open_time]
    setups, decisions = [], []
    tick = Decimal(str(spec.tick_size))
    for parent in parents:
        clock = parent.inversion_time
        end = bisect_left(closes, clock)
        if end == len(bars) or closes[end] != clock:
            raise ValueError("observed completed source close required")
        if rule.control:
            setups.append(parent)
            decisions.append(
                dict(known_at=clock, reason="unchanged_control", setup_id=parent.setup_id)
            )
            continue
        cindex = bisect_right(clocks, clock) - 1
        gindex = bisect_right(gaps, clock) - 1
        gap = gaps[gindex] if gindex >= 0 else None
        quarter_close = clock.replace(
            minute=clock.minute - clock.minute % 15, second=0, microsecond=0
        )
        context = contexts[cindex] if cindex >= 0 else None
        sign = 1 if parent.direction == "long" else -1
        candidates = []
        if (
            context
            and context["observed_at"] == quarter_close
            and (gap is None or context["observed_at"] >= gap)
        ):
            for p in context["pivots"]:
                if (
                    p["side"] == ("low" if sign == 1 else "high")
                    and p["known_at"] <= context["observed_at"] <= clock
                    and timedelta(0) <= clock - p["formed_at"] <= timedelta(hours=3)
                    and (gap is None or p["center_open"] >= gap)
                    and sign * (Decimal(str(bars[end].close)) - Decimal(str(p["price"]))) >= tick
                ):
                    candidates.append(p)
        pivot = (
            min(
                candidates,
                key=lambda p: (-p["formed_at"].timestamp(), -p["known_at"].timestamp(), p["id"]),
            )
            if candidates
            else None
        )
        if pivot is None:
            decisions.append(
                dict(
                    known_at=clock,
                    reason="no_eligible_m15_protection",
                    parent_setup_id=parent.setup_id,
                    allowed=not rule.required,
                )
            )
            if rule.required:
                continue
            region = parent.details["stop_regions"]["regional"]
            evidence = None
        else:
            left = bisect_left(opens, pivot["center_open"])
            leg = bars[left : end + 1]
            center = leg[:3]
            if (
                len(center) != 3
                or tuple(b.open_time for b in center) != pivot["source_opens"]
                or center[0].open_time != pivot["center_open"]
                or center[-1].close_time != pivot["formed_at"]
                or min(b.low for b in center) != pivot["center_low"]
                or max(b.high for b in center) != pivot["center_high"]
                or pivot["price"] != (pivot["center_low"] if sign == 1 else pivot["center_high"])
            ):
                raise ValueError("observed M15 center geometry required")
            if any(a.close_time != b.open_time for a, b in zip(leg, leg[1:], strict=False)):
                raise ValueError("contiguous completed M15 center to source leg required")
            old = parent.details["stop_regions"]["regional"]
            region = dict(
                id=stable_id("m15-protective-union", parent.setup_id, pivot["id"]),
                low=min(old["low"], *(b.low for b in leg)),
                high=max(old["high"], *(b.high for b in leg)),
                known_at=clock,
            )
            evidence = dict(
                name="m15_center_to_source",
                low=min(b.low for b in leg),
                high=max(b.high for b in leg),
                first_open=leg[0].open_time,
                known_at=clock,
                pivot=deepcopy(pivot),
            )
        identity = stable_id(
            "m15-protective-source-v1", parent.setup_id, rule, pivot["id"] if pivot else None
        )
        components = list(parent.details["regional_evidence"]["components"])
        if evidence:
            components.append(evidence)
        stop = (region["low"] if sign == 1 else region["high"]) - sign * max(
            spec.tick_size, 0.25 * parent.details["atr_inversion"]
        )
        child = replace(
            parent,
            setup_id=identity,
            stop_loss=stop,
            take_profit=parent.entry + 2.25 * (parent.entry - stop),
            details=parent.details
            | dict(
                execution_rule=rule,
                target_r=2.25,
                region_buffer_atr=0.25,
                campaign_region=region.copy(),
                stop_regions=parent.details["stop_regions"] | dict(regional=region),
                regional_evidence=parent.details["regional_evidence"]
                | dict(components=components, mode="m15_protective_full_leg"),
                m15_protection=evidence,
            ),
        )
        setups.append(child)
        if evidence:
            decisions.append(
                dict(
                    known_at=clock,
                    reason="m15_protective_leg_applied",
                    parent_setup_id=parent.setup_id,
                    setup_id=identity,
                    evidence=evidence,
                    region=region,
                )
            )
    return dict(setups=setups, decisions=decisions)
