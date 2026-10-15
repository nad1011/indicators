"""Direct first M5 retest of a completed known M15 pivot displacement."""

from bisect import bisect_left, bisect_right
from collections import deque
from copy import deepcopy
from dataclasses import dataclass
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_m5_management import rounded, target
from indicators.h1_session_continuity import _validate
from indicators.m15_fvg_context import aggregate
from indicators.m15_structure_context import StructureRule, bounded_bridge, timeline
from indicators.recent_input_quality import physical_priority
from indicators.value_reversion import cash_clock


@dataclass(frozen=True)
class RetestRule(StructureRule):
    pass


def scan(bars, h1_contexts, spec, rule, *, m15=None):
    _validate(bars, "M5", spec.symbol)
    higher = timeline(aggregate(bars, spec), spec, rule) if m15 is None else m15
    supplied = bounded_bridge(bars, higher["context_events"])
    mclocks = [c["observed_at"] for c in supplied]
    hclocks = [c["observed_at"] for c in h1_contexts]
    if hclocks != sorted(set(hclocks)):
        raise ValueError("ordered unique completed H1 contexts required")
    opens = [b.open_time for b in bars]
    ranges = deque(maxlen=14)
    setups, decisions, seen = [], [], set()
    pending, segment, gap_open = None, 0, None
    tick = Decimal(str(spec.tick_size))

    def exact(value):
        return Decimal(str(value))

    def record(bar, reason, **fields):
        decisions.append(dict(known_at=bar.close_time, reason=reason, **deepcopy(fields)))

    def h1_fail(direction, h, clock, gap_open):
        return rule.h1_slope and not (
            h
            and h.get("slope_direction") == direction
            and h.get("observed_hours", 0) >= 100
            and h["observed_at"] >= clock.replace(minute=0, second=0, microsecond=0)
            and (gap_open is None or h["observed_at"] >= gap_open)
        )

    for i, bar in enumerate(bars):
        clock = bar.close_time
        if i and bars[i - 1].close_time != bar.open_time:
            record(bar, "m5_gap_cancel", bos_id=pending["bos"]["id"] if pending else None)
            pending, segment, gap_open = None, i, bar.open_time
            ranges.clear()
        atr = sum(ranges) / 14 if len(ranges) == 14 else None
        mi = bisect_right(mclocks, clock) - 1
        state = supplied[mi] if mi >= 0 else None
        bos = state.get("m15_bos") if state and state["direction"] else None
        hi = bisect_right(hclocks, clock) - 1
        h = h1_contexts[hi] if hi >= 0 else None
        cash_fail = rule.cash_only and not cash_clock(bar.open_time)

        if pending:
            frozen = pending["bos"]
            sign = 1 if frozen["direction"] == "long" else -1
            reason = (
                "context_lost_or_replaced"
                if not bos or bos["id"] != frozen["id"]
                else (
                    "protective_m5_close_broken"
                    if sign * (exact(bar.close) - exact(frozen["protected"]["price"])) < 0
                    else (
                        "outside_cash_pending_window"
                        if cash_fail
                        else (
                            "missing_completed_h1_pending"
                            if h1_fail(frozen["direction"], h, clock, gap_open)
                            else None
                        )
                    )
                )
            )
            if reason:
                record(bar, reason, bos_id=frozen["id"])
                pending = None
            elif (
                sign
                * (exact(bar.low if sign == 1 else bar.high) - exact(frozen["broken"]["price"]))
                <= 0
            ):
                original_atr = pending["atr"]
                body = sign * (exact(bar.close) - exact(bar.open))
                location = (
                    exact(bar.close) - exact(bar.low)
                    if sign == 1
                    else exact(bar.high) - exact(bar.close)
                )
                qualifies = (
                    sign * (exact(bar.close) - exact(frozen["broken"]["price"])) >= tick
                    and body > 0
                    and body >= Decimal(".25") * original_atr
                    and location >= (exact(bar.high) - exact(bar.low)) / 2
                )
                if not qualifies:
                    record(bar, "weak_first_retest", bos_id=frozen["id"])
                else:
                    left = bisect_left(opens, frozen["protected"]["center_open"])
                    leg = bars[left : i + 1]
                    if (
                        left < segment
                        or not leg
                        or leg[0].open_time != frozen["protected"]["center_open"]
                    ):
                        raise ValueError(
                            "actual contiguous protective center-to-source leg required"
                        )
                    identity = stable_id(
                        "m15-break-retest-source-v1",
                        rule,
                        frozen["broken"]["id"],
                        frozen["protected"]["id"],
                        clock,
                    )
                    rl = min(
                        *(b.low for b in leg),
                        frozen["protected"]["price"],
                        frozen["broken"]["price"],
                    )
                    rh = max(
                        *(b.high for b in leg),
                        frozen["protected"]["price"],
                        frozen["broken"]["price"],
                    )
                    region = dict(
                        id=stable_id("m15-break-retest-region-v1", identity),
                        low=rl,
                        high=rh,
                        first_open=leg[0].open_time,
                        known_at=clock,
                    )
                    event = dict(
                        id=stable_id(
                            "m15-break-retest-structure-v1",
                            frozen["broken"]["id"],
                            frozen["protected"]["id"],
                        ),
                        timeframe="M15",
                        kind="confirmed_m15_pivot_displacement_retest",
                        known_at=frozen["known_at"],
                        broken=deepcopy(frozen["broken"])
                        | dict(formed_at=frozen["broken"]["pivot_time"]),
                        protected=deepcopy(frozen["protected"]),
                    )
                    stop = rounded(
                        (rl if sign == 1 else rh)
                        - sign * max(spec.tick_size, 0.25 * float(original_atr)),
                        spec.tick_size,
                        sign == -1,
                    )
                    source = Setup(
                        identity,
                        spec.symbol,
                        frozen["direction"],
                        clock,
                        bar.close,
                        stop,
                        target(bar.close, stop, 2.25, spec.tick_size, sign),
                        2.25,
                        mss_time=frozen["known_at"],
                        zone_low=min(frozen["broken"]["price"], frozen["protected"]["price"]),
                        zone_high=max(frozen["broken"]["price"], frozen["protected"]["price"]),
                        h1_status="m15_structure_aligned",
                        version="m15-break-retest-source-v1",
                        details=dict(
                            source_kind="m15_break_retest",
                            execution_rule=rule,
                            target_r=2.25,
                            atr_inversion=float(original_atr),
                            region_buffer_atr=0.25,
                            m15_structure=deepcopy(frozen),
                            m5_structure=event,
                            h1_structure=deepcopy(h) if rule.h1_slope else {},
                            seed_h1_context=pending["h1"],
                            atr_known_at=frozen["known_at"],
                            campaign_evidence=dict(id=event["id"], known_at=frozen["known_at"]),
                            campaign_region=region.copy(),
                            stop_regions=dict(regional=region),
                            regional_evidence=dict(
                                components=[dict(name="full_m15_protective_retest_leg", **region)],
                                original_atr=float(original_atr),
                                buffer_atr=0.25,
                            ),
                        ),
                    )
                    source.details["execution_priority"] = physical_priority(
                        source, "m15_break_retest"
                    )
                    setups.append(source)
                    record(bar, "completed_first_m5_retest", setup_id=identity, bos_id=frozen["id"])
                pending = None
        if bos and bos["known_at"] == clock:
            pair = (bos["broken"]["id"], bos["protected"]["id"])
            if pair not in seen:
                seen.add(pair)
                reason = (
                    "missing_prior_m5_atr"
                    if atr is None
                    else (
                        "outside_cash_bos_window"
                        if cash_fail
                        else (
                            "missing_completed_h1_bos"
                            if h1_fail(bos["direction"], h, clock, gap_open)
                            else None
                        )
                    )
                )
                if reason:
                    record(bar, reason, bos_id=bos["id"])
                else:
                    pending = dict(
                        bos=deepcopy(bos), atr=atr, h1=deepcopy(h) if rule.h1_slope else {}
                    )
                    record(bar, "armed_first_m5_retest", bos_id=bos["id"], atr=float(atr))
        previous = exact(bars[i - 1].close if i > segment else bar.open)
        high, low = exact(bar.high), exact(bar.low)
        ranges.append(max(high - low, abs(high - previous), abs(low - previous)))
    return dict(setups=setups, decisions=decisions, m15_context=higher)
