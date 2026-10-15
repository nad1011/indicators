"""New opening retest continuation with observed local wick/origin protection."""

from bisect import bisect_right
from dataclasses import dataclass, replace
from datetime import timedelta
from decimal import Decimal

from indicators.domain import stable_id
from indicators.h1_m5_management import rounded
from indicators.h1_session_continuity import _validate
from indicators.opening_retest_context import RetestRule, select_retests
from indicators.recent_input_quality import physical_priority


@dataclass(frozen=True)
class LocalRule:
    hold: bool = False
    h1: bool = False

    def __post_init__(self):
        if type(self.hold) is not bool or type(self.h1) is not bool or self.h1 and not self.hold:
            raise ValueError("declared local retest policy required")

    @property
    def target_r(self):
        return 2.25

    @property
    def cash_only(self):
        return False


def scan(parents, journals, bars, contexts, spec, rule):
    _validate(bars, "M5", spec.symbol)
    pairing = select_retests(parents, journals, contexts, RetestRule())
    paired = {d["setup_id"]: d for d in pairing["decisions"]}
    by_close = {b.close_time: i for i, b in enumerate(bars)}
    stamps = [c["observed_at"] for c in contexts]
    chosen, decisions = [], []

    def record(clock, parent, reason, allowed=False, **fields):
        decisions.append(
            dict(
                known_at=clock,
                parent_setup_id=parent.setup_id,
                reason=reason,
                allowed=allowed,
                **fields,
            )
        )

    for parent in pairing["setups"]:
        i = by_close.get(parent.inversion_time)
        break_clock = paired[parent.setup_id]["break_known_at"]
        first_break = by_close.get(break_clock)
        if i is None or first_break is None or first_break >= i:
            raise ValueError("exact observed original break/retest bars required")
        if parent.symbol != spec.symbol:
            raise ValueError("original retest source symbol required")
        if any(
            a.close_time != b.open_time
            for a, b in zip(bars[first_break:i], bars[first_break + 1 : i + 1], strict=True)
        ):
            raise ValueError("contiguous original break-to-retest segment required")
        sign = 1 if parent.direction == "long" else -1
        original = bars[i]
        origin = None
        left = i
        for k in range(1, 4):
            index = i - k
            if index < first_break:
                break
            b = bars[index]
            if sign * (b.close - b.open) < 0:
                left = index
                origin = dict(low=b.low, high=b.high, known_at=b.close_time, first_open=b.open_time)
                break
        final = i
        if rule.hold:
            record(original.close_time, parent, "waiting_exact_local_hold")
            if i + 1 >= len(bars):
                continue
            held = bars[i + 1]
            if held.open_time != original.close_time:
                record(held.open_time, parent, "local_hold_gap")
                continue
            if held.close_time >= parent.details["opening_range"]["start"] + timedelta(minutes=90):
                record(held.close_time, parent, "local_hold_window_expired")
                continue
            original_wick = original.low if sign == 1 else original.high
            held_wick = held.low if sign == 1 else held.high
            respects = sign * (Decimal(str(held_wick)) - Decimal(str(original_wick))) >= 0
            advances = sign * (Decimal(str(held.close)) - Decimal(str(original.close))) >= Decimal(
                str(spec.tick_size)
            )
            if not respects or not advances or sign * (held.close - held.open) <= 0:
                record(held.close_time, parent, "local_hold_refused")
                continue
            final = i + 1
        bar = bars[final]
        context_index = bisect_right(stamps, bar.close_time) - 1
        context = contexts[context_index] if context_index >= 0 else None
        if rule.h1 and not (
            context
            and context["slope_direction"] == parent.direction
            and context["observed_at"] >= bar.close_time.replace(minute=0, second=0, microsecond=0)
        ):
            record(bar.close_time, parent, "local_hold_h1_refused")
            continue
        edge = parent.details["opening_range"]["high" if sign == 1 else "low"]
        leg = bars[left : final + 1]
        identity = stable_id("opening-local-protection-v1", parent.setup_id, rule, bar.close_time)
        region = dict(
            id=stable_id("opening-local-risk-v1", identity),
            low=min(edge, *(b.low for b in leg)),
            high=max(edge, *(b.high for b in leg)),
            first_open=leg[0].open_time,
            known_at=bar.close_time,
        )
        atr = parent.details["atr_inversion"]
        stop = rounded(
            (region["low"] if sign == 1 else region["high"])
            - sign * max(spec.tick_size, 0.25 * atr),
            spec.tick_size,
            sign == -1,
        )
        protection = dict(
            original_retest=original.close_time,
            break_known_at=break_clock,
            broken_edge=edge,
            origin=origin,
            hold=rule.hold,
            original_range_extrema_role="structure lock tokens, not local SL protection",
        )
        child = replace(
            parent,
            setup_id=identity,
            inversion_time=bar.close_time,
            entry=bar.close,
            stop_loss=stop,
            take_profit=bar.close + 2.25 * (bar.close - stop),
            actual_rr=2.25,
            version="opening-local-protection-v1",
            h1_status="trend_aligned" if rule.h1 else "not_used",
            details=parent.details
            | dict(
                source_kind="opening_local_retest",
                local_protection=protection,
                local_rule=rule,
                h1_structure=context.copy() if rule.h1 else {},
                campaign_region=region.copy(),
                region_buffer_atr=0.25,
                stop_regions=dict(regional=region),
                regional_evidence=dict(
                    components=[dict(name="edge_retest_origin_leg", **region)],
                    original_atr=atr,
                    buffer_atr=0.25,
                ),
            ),
        )
        child.details["execution_priority"] = physical_priority(child, "opening_local_protection")
        chosen.append(child)
        record(
            bar.close_time,
            parent,
            "local_retest_qualified",
            True,
            setup_id=identity,
            local_region=region,
            local_protection=protection,
            h1_context=context.copy() if rule.h1 else {},
        )
    decisions.sort(key=lambda d: (d["known_at"], d["parent_setup_id"]))
    return dict(setups=chosen, decisions=decisions)
