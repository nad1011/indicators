"""First completed M5 recovery through a known completed M15 displacement."""

from bisect import bisect_left, bisect_right
from collections import deque
from copy import deepcopy
from dataclasses import dataclass
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_m5_management import rounded, target
from indicators.h1_session_continuity import _validate
from indicators.m15_fvg_context import aggregate
from indicators.m15_structure_context import StructureRule, timeline
from indicators.recent_input_quality import physical_priority
from indicators.value_reversion import cash_clock


@dataclass(frozen=True)
class FailureRule:
    hold: bool = False
    h1_slope: bool = False
    cash_only: bool = False

    def __post_init__(self):
        if (
            any(type(v) is not bool for v in (self.hold, self.h1_slope, self.cash_only))
            or sum((self.hold, self.h1_slope, self.cash_only)) > 1
        ):
            raise ValueError("declared boolean failed-break policy required")

    @property
    def target_r(self):
        return 2.25


def scan(bars, h1_contexts, spec, rule, *, m15=None):
    _validate(bars, "M5", spec.symbol)
    quarters = aggregate(bars, spec)
    quarter_by_close = {q.close_time: q for q in quarters}
    higher = timeline(quarters, spec, StructureRule()) if m15 is None else m15
    mclocks = [c["observed_at"] for c in higher["context_events"]]
    hclocks = [c["observed_at"] for c in h1_contexts]
    if mclocks != sorted(set(mclocks)) or hclocks != sorted(set(hclocks)):
        raise ValueError("ordered unique completed context observations required")
    opens = [b.open_time for b in bars]
    ranges = deque(maxlen=14)
    pending, segment, gap_open = None, 0, None
    setups, decisions, seen = [], [], set()
    tick = Decimal(str(spec.tick_size))

    def exact(value):
        return Decimal(str(value))

    def record(bar, reason, **fields):
        decisions.append(dict(known_at=bar.close_time, reason=reason, **deepcopy(fields)))

    def emit(episode, bar, i, h):
        bos = episode["bos"]
        sign = -1 if bos["direction"] == "long" else 1
        direction = "long" if sign == 1 else "short"
        clock = bar.close_time
        aligned = bool(
            h
            and h.get("slope_direction") == direction
            and h.get("observed_hours", 0) >= 100
            and h["observed_at"] >= clock.replace(minute=0, second=0, microsecond=0)
            and (gap_open is None or h["observed_at"] >= gap_open)
        )
        reason = (
            "outside_cash_source_window"
            if rule.cash_only and not cash_clock(bar.open_time)
            else ("missing_completed_h1_fade" if rule.h1_slope and not aligned else None)
        )
        if reason:
            record(bar, reason, bos_id=bos["id"])
            return
        left = bisect_left(opens, bos["protected"]["center_open"])
        leg = bars[left : i + 1]
        if left < segment or not leg or leg[0].open_time != bos["protected"]["center_open"]:
            raise ValueError("actual contiguous original protective center-to-failure leg required")
        pair = (bos["broken"]["id"], bos["protected"]["id"])
        identity = stable_id("m15-failed-break-source-v1", rule, *pair, clock)
        rl = min(*(b.low for b in leg), bos["broken"]["price"], bos["protected"]["price"])
        rh = max(*(b.high for b in leg), bos["broken"]["price"], bos["protected"]["price"])
        region = dict(
            id=stable_id("m15-failed-break-region-v1", identity),
            low=rl,
            high=rh,
            first_open=leg[0].open_time,
            known_at=clock,
        )
        event = dict(
            id=stable_id("m15-failed-break-structure-v1", *pair),
            timeframe="M15",
            kind="failed_confirmed_m15_displacement",
            known_at=bos["known_at"],
            broken=deepcopy(bos["broken"]) | dict(formed_at=bos["broken"]["pivot_time"]),
            protected=deepcopy(bos["protected"]),
        )
        atr = episode["atr"]
        stop = rounded(
            (rl if sign == 1 else rh) - sign * max(spec.tick_size, 0.25 * float(atr)),
            spec.tick_size,
            sign == -1,
        )
        source = Setup(
            identity,
            spec.symbol,
            direction,
            clock,
            bar.close,
            stop,
            target(bar.close, stop, 2.25, spec.tick_size, sign),
            2.25,
            mss_time=bos["known_at"],
            zone_low=min(bos["broken"]["price"], bos["protected"]["price"]),
            zone_high=max(bos["broken"]["price"], bos["protected"]["price"]),
            h1_status="failed_m15_structure",
            version="m15-failed-break-source-v1",
            details=dict(
                source_kind="m15_failed_break",
                execution_rule=rule,
                target_r=2.25,
                atr_inversion=float(atr),
                region_buffer_atr=0.25,
                atr_known_at=bos["known_at"],
                m15_structure=deepcopy(bos),
                m5_structure=event,
                failed_break=dict(
                    bos_extreme=episode["extreme"],
                    reclaimed_at=episode["reclaimed"],
                    hold_required=rule.hold,
                ),
                h1_structure=deepcopy(h) if rule.h1_slope else {},
                campaign_evidence=dict(id=event["id"], known_at=bos["known_at"]),
                campaign_region=region.copy(),
                stop_regions=dict(regional=region),
                regional_evidence=dict(
                    components=[dict(name="full_m15_protective_failure_leg", **region)],
                    original_atr=float(atr),
                    buffer_atr=0.25,
                ),
            ),
        )
        source.details["execution_priority"] = physical_priority(source, "m15_failed_break")
        setups.append(source)
        record(bar, "completed_m15_failed_break", setup_id=identity, bos_id=bos["id"])

    for i, bar in enumerate(bars):
        clock = bar.close_time
        if i and bars[i - 1].close_time != bar.open_time:
            record(bar, "m5_gap_cancel", bos_id=pending["bos"]["id"] if pending else None)
            pending, segment, gap_open = None, i, bar.open_time
            ranges.clear()
        atr = sum(ranges) / 14 if len(ranges) == 14 else None
        mi = bisect_right(mclocks, clock) - 1
        state = higher["context_events"][mi] if mi >= 0 else None
        bos = state.get("m15_bos") if state and state["direction"] else None
        new = bos if bos and bos["known_at"] == clock == state["observed_at"] else None
        hi = bisect_right(hclocks, clock) - 1
        h = h1_contexts[hi] if hi >= 0 else None
        if pending:
            e = pending
            sign = -1 if e["bos"]["direction"] == "long" else 1
            recovered = sign * (exact(bar.close) - exact(e["bos"]["broken"]["price"])) >= tick
            body = sign * (exact(bar.close) - exact(bar.open))
            if e["reclaimed"] is not None:
                extreme = bar.high if sign == -1 else bar.low
                reason = (
                    "hold_bos_extreme_penetrated"
                    if -sign * (exact(extreme) - exact(e["extreme"])) >= tick
                    else ("failed_exact_next_hold" if not recovered or body <= 0 else None)
                )
                if reason:
                    record(bar, reason, bos_id=e["bos"]["id"])
                else:
                    emit(e, bar, i, h)
                pending = None
            elif i - e["index"] > 6:
                record(bar, "failure_confirmation_expired", bos_id=e["bos"]["id"])
                pending = None
            elif recovered:
                location = (
                    exact(bar.close) - exact(bar.low)
                    if sign == 1
                    else exact(bar.high) - exact(bar.close)
                )
                if (
                    body <= 0
                    or body < Decimal(".25") * e["atr"]
                    or location < (exact(bar.high) - exact(bar.low)) / 2
                ):
                    record(bar, "weak_first_reclaim", bos_id=e["bos"]["id"])
                    pending = None
                else:
                    e["reclaimed"] = clock
                    if rule.hold:
                        record(bar, "armed_exact_next_hold", bos_id=e["bos"]["id"])
                    else:
                        emit(e, bar, i, h)
                        pending = None
            elif new and new["id"] != e["bos"]["id"]:
                record(bar, "new_bos_replaces_attempt", bos_id=e["bos"]["id"])
                pending = None
        if new:
            pair = (new["broken"]["id"], new["protected"]["id"])
            if pair not in seen:
                seen.add(pair)
                if atr is None:
                    record(bar, "missing_prior_m5_atr", bos_id=new["id"])
                else:
                    # A hold pending at a new BOS close is replaced after its
                    # same-close pending evaluation, exactly as declared.
                    if pending:
                        record(bar, "new_bos_replaces_attempt", bos_id=pending["bos"]["id"])
                    pending = dict(
                        bos=deepcopy(new),
                        atr=atr,
                        index=i,
                        reclaimed=None,
                        extreme=quarter_by_close[clock].high
                        if new["direction"] == "long"
                        else quarter_by_close[clock].low,
                    )
                    record(bar, "armed_m15_failure", bos_id=new["id"], atr=float(atr))
        op, high, low = map(exact, (bar.open, bar.high, bar.low))
        previous = exact(bars[i - 1].close) if i > segment else op
        ranges.append(max(high - low, abs(high - previous), abs(low - previous)))
    return dict(setups=setups, decisions=decisions, m15_context=higher)
