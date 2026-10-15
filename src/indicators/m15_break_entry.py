"""Direct completed M15 break source with original protective center tokens."""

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
class BreakRule(StructureRule):
    pass


def scan(bars, h1_contexts, spec, rule, *, m15=None):
    _validate(bars, "M5", spec.symbol)
    higher = timeline(aggregate(bars, spec), spec, rule) if m15 is None else m15
    mclocks = [c["observed_at"] for c in higher["context_events"]]
    hclocks = [c["observed_at"] for c in h1_contexts]
    if hclocks != sorted(set(hclocks)) or mclocks != sorted(set(mclocks)):
        raise ValueError("ordered unique completed context observations required")
    opens = [b.open_time for b in bars]
    ranges = deque(maxlen=14)
    setups, decisions, seen = [], [], set()
    segment, gap_open = 0, None
    for i, bar in enumerate(bars):
        clock = bar.close_time
        if i and bars[i - 1].close_time != bar.open_time:
            segment, gap_open = i, bar.open_time
            ranges.clear()
            decisions.append(dict(known_at=clock, reason="m5_gap_reset"))
        atr = sum(ranges) / 14 if len(ranges) == 14 else None
        mi = bisect_right(mclocks, clock) - 1
        state = higher["context_events"][mi] if mi >= 0 else None
        bos = state.get("m15_bos") if state and state["direction"] else None
        if bos and state["observed_at"] == clock == bos["known_at"]:
            pair = (bos["broken"]["id"], bos["protected"]["id"])
            if pair not in seen:
                seen.add(pair)
                hi = bisect_right(hclocks, clock) - 1
                h = h1_contexts[hi] if hi >= 0 else None
                aligned = bool(
                    h
                    and h.get("slope_direction") == bos["direction"]
                    and h.get("observed_hours", 0) >= 100
                    and h["observed_at"] >= clock.replace(minute=0, second=0, microsecond=0)
                    and (gap_open is None or h["observed_at"] >= gap_open)
                )
                reason = (
                    "missing_prior_m5_atr"
                    if atr is None
                    else (
                        "outside_cash_bos_window"
                        if rule.cash_only and not cash_clock(bar.open_time)
                        else ("missing_completed_h1_bos" if rule.h1_slope and not aligned else None)
                    )
                )
                if reason:
                    decisions.append(dict(known_at=clock, reason=reason, bos_id=bos["id"]))
                else:
                    left = bisect_left(opens, bos["protected"]["center_open"])
                    leg = bars[left : i + 1]
                    if (
                        left < segment
                        or not leg
                        or leg[0].open_time != bos["protected"]["center_open"]
                    ):
                        raise ValueError("actual contiguous protective center-to-BOS leg required")
                    sign = 1 if bos["direction"] == "long" else -1
                    identity = stable_id("m15-break-entry-source-v1", rule, *pair, clock)
                    rl = min(
                        *(b.low for b in leg), bos["broken"]["price"], bos["protected"]["price"]
                    )
                    rh = max(
                        *(b.high for b in leg), bos["broken"]["price"], bos["protected"]["price"]
                    )
                    region = dict(
                        id=stable_id("m15-break-entry-region-v1", identity),
                        low=rl,
                        high=rh,
                        first_open=leg[0].open_time,
                        known_at=clock,
                    )
                    event = dict(
                        id=stable_id("m15-break-entry-structure-v1", *pair),
                        timeframe="M15",
                        kind="confirmed_m15_pivot_displacement",
                        known_at=clock,
                        broken=deepcopy(bos["broken"])
                        | dict(formed_at=bos["broken"]["pivot_time"]),
                        protected=deepcopy(bos["protected"]),
                    )
                    stop = rounded(
                        (rl if sign == 1 else rh) - sign * max(spec.tick_size, 0.25 * float(atr)),
                        spec.tick_size,
                        sign == -1,
                    )
                    source = Setup(
                        identity,
                        spec.symbol,
                        bos["direction"],
                        clock,
                        bar.close,
                        stop,
                        target(bar.close, stop, 2.25, spec.tick_size, sign),
                        2.25,
                        mss_time=clock,
                        zone_low=min(bos["broken"]["price"], bos["protected"]["price"]),
                        zone_high=max(bos["broken"]["price"], bos["protected"]["price"]),
                        h1_status="m15_structure_aligned",
                        version="m15-break-entry-source-v1",
                        details=dict(
                            source_kind="m15_break_entry",
                            execution_rule=rule,
                            target_r=2.25,
                            atr_inversion=float(atr),
                            region_buffer_atr=0.25,
                            atr_known_at=clock,
                            m15_structure=deepcopy(bos),
                            m5_structure=event,
                            h1_structure=deepcopy(h) if rule.h1_slope else {},
                            campaign_evidence=dict(id=event["id"], known_at=clock),
                            campaign_region=region.copy(),
                            stop_regions=dict(regional=region),
                            regional_evidence=dict(
                                components=[dict(name="full_m15_protective_break_leg", **region)],
                                original_atr=float(atr),
                                buffer_atr=0.25,
                            ),
                        ),
                    )
                    source.details["execution_priority"] = physical_priority(
                        source, "m15_break_entry"
                    )
                    setups.append(source)
                    decisions.append(
                        dict(
                            known_at=clock,
                            reason="completed_direct_m15_break",
                            setup_id=identity,
                            bos_id=bos["id"],
                        )
                    )
        op, high, low = (Decimal(str(v)) for v in (bar.open, bar.high, bar.low))
        previous = Decimal(str(bars[i - 1].close)) if i > segment else op
        ranges.append(max(high - low, abs(high - previous), abs(low - previous)))
    return dict(setups=setups, decisions=decisions, m15_context=higher)
