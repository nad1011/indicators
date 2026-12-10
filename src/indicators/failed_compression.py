"""Causal first failed outside close of a frozen compression box; TP always2.25R."""

from collections import deque
from dataclasses import dataclass
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_m5_management import rounded, target
from indicators.h1_session_continuity import _validate
from indicators.recent_input_quality import physical_priority
from indicators.value_reversion import cash_clock


@dataclass(frozen=True)
class FailureRule:
    cash_only: bool = False
    long_only: bool = False
    h1_slope: bool = False

    def __post_init__(self):
        if any(type(v) is not bool for v in (self.cash_only, self.long_only, self.h1_slope)):
            raise ValueError("boolean source filters required")

    @property
    def target_r(self):
        return 2.25


def scan(bars, contexts, spec, rule):
    _validate(bars, "M5", spec.symbol)
    clocks = [c["observed_at"] for c in contexts]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique completed H1 contexts required")
    ranges = deque(maxlen=14)
    box, after, segment, pointer, context = None, None, 0, 0, None
    setups, decisions = [], []
    tick = Decimal(str(spec.tick_size))

    def record(bar, reason, **fields):
        decisions.append(dict(known_at=bar.close_time, reason=reason, **fields))

    for i, bar in enumerate(bars):
        if i and bars[i - 1].close_time != bar.open_time:
            if box:
                record(bar, "gap_cleared_box", box_id=box["id"])
            box, after, segment = None, None, i
            ranges.clear()
        while pointer < len(contexts) and contexts[pointer]["observed_at"] <= bar.close_time:
            context = contexts[pointer]
            pointer += 1
        atr = sum(ranges) / 14 if len(ranges) == 14 else None
        opened, high, low, close = (
            Decimal(str(p)) for p in (bar.open, bar.high, bar.low, bar.close)
        )
        prior = Decimal(str(bars[i - 1].close if i > segment else bar.open))
        ranges.append(max(high - low, abs(high - prior), abs(low - prior)))
        in_cash = not rule.cash_only or cash_clock(bar.open_time)
        if box:
            expired = i - box["break_index"] > 3 if "break_index" in box else i - box["index"] >= 6
            if expired:
                record(
                    bar,
                    "failure_confirmation_expired" if "break_index" in box else "box_expired",
                    box_id=box["id"],
                )
                box, after = None, bar.close_time
                continue
        if box is None:
            if atr is None or atr <= 0 or not in_cash or i - segment < 14:
                continue
            refs = bars[i - 6 : i]
            if after and refs[0].open_time <= after:
                continue
            if any(b.high <= b.low for b in refs):
                continue
            lo, hi = min(refs, key=lambda b: b.low), max(refs, key=lambda b: b.high)
            if Decimal(str(hi.high)) - Decimal(str(lo.low)) > 2 * atr:
                continue
            box = dict(
                id=stable_id("failed-compression-box-v1", refs[0].open_time, bar.open_time),
                index=i,
                first_open=refs[0].open_time,
                known_at=bar.open_time,
                low=lo.low,
                high=hi.high,
                low_formed=lo.close_time,
                high_formed=hi.close_time,
                atr=float(atr),
            )
            record(bar, "box_observed", box_id=box["id"])
        e = box
        lower, upper = Decimal(str(e["low"])), Decimal(str(e["high"]))
        if "break_index" not in e:
            if upper + tick <= high and low <= lower - tick:
                record(bar, "two_sided_box_penetration", box_id=e["id"])
                box, after = None, bar.close_time
                continue
            sign = 1 if lower - close >= tick else -1 if close - upper >= tick else 0
            if not sign:
                continue
            reason = (
                "break_open_outside_box"
                if not lower <= opened <= upper
                else None
            )
            if reason:
                record(bar, reason, box_id=e["id"])
                box, after = None, bar.close_time
                continue
            e.update(break_index=i, break_known=bar.close_time, sign=sign)
            record(bar, "first_outside_close", box_id=e["id"], reversal_sign=sign)
            continue
        sign = e["sign"]
        boundary = lower if sign == 1 else upper
        if sign * (close - boundary) < tick:
            continue
        # First completed reclaim is terminal, including weak or filtered reclaims.
        box, after = None, bar.close_time
        body = sign * (close - opened)
        candle_range = high - low
        location = close - low if sign == 1 else high - close
        direction = "long" if sign == 1 else "short"
        aligned = bool(
            context
            and context["slope_direction"] == direction
            and context["observed_at"] >= bar.close_time.replace(minute=0, second=0, microsecond=0)
        )
        reason = (
            "reclaim_beyond_opposite_box_boundary"
            if not lower <= close <= upper
            else "outside_cash_source_window"
            if not in_cash
            else "long_only"
            if rule.long_only and sign == -1
            else "missing_completed_h1_slope"
            if rule.h1_slope and not aligned
            else "weak_reclaim_body"
            if body < max(tick, Decimal("0.5") * Decimal(str(e["atr"])))
            else "poor_reclaim_close_location"
            if candle_range <= 0 or location < Decimal("0.75") * candle_range
            else None
        )
        if reason:
            record(bar, reason, box_id=e["id"])
            continue
        leg = bars[e["index"] - 6 : i + 1]
        lo, hi = min(leg, key=lambda b: b.low), max(leg, key=lambda b: b.high)
        identity = stable_id("failed-compression-v1", rule, e["id"], bar.close_time)
        region = dict(
            id=stable_id("failed-compression-region-v1", identity),
            low=lo.low,
            high=hi.high,
            first_open=leg[0].open_time,
            known_at=bar.close_time,
        )
        stop = rounded(
            (lo.low if sign == 1 else hi.high) - sign * max(spec.tick_size, 0.25 * e["atr"]),
            spec.tick_size,
            sign == -1,
        )
        event = dict(
            id=stable_id("failed-compression-structure-v1", e["id"], bar.close_time),
            kind="completed_failed_box_break_reclaim",
            known_at=bar.close_time,
            broken=dict(
                price=e["low"] if sign == 1 else e["high"],
                formed_at=e["low_formed"] if sign == 1 else e["high_formed"],
            ),
            protected=dict(
                price=lo.low if sign == 1 else hi.high,
                formed_at=lo.close_time if sign == 1 else hi.close_time,
            ),
        )
        setup = Setup(
            identity,
            spec.symbol,
            direction,
            bar.close_time,
            bar.close,
            stop,
            target(bar.close, stop, 2.25, spec.tick_size, sign),
            2.25,
            mss_time=bar.close_time,
            zone_low=lo.low,
            zone_high=hi.high,
            h1_status="trend_aligned" if rule.h1_slope else "not_required",
            version="failed-compression-v1",
            details=dict(
                source_kind="failed_compression",
                failed_box={
                    k: v for k, v in e.items() if k not in ("index", "break_index", "sign")
                },
                execution_rule=rule,
                atr_inversion=e["atr"],
                region_buffer_atr=0.25,
                target_r=2.25,
                sweep=None,
                h1_structure=context.copy() if rule.h1_slope else {},
                campaign_evidence=dict(id=e["id"], known_at=e["break_known"]),
                campaign_region=region.copy(),
                m5_structure=event,
                stop_regions=dict(regional=region),
                regional_evidence=dict(
                    components=[dict(name="complete_failed_box_leg", **region)],
                    original_atr=e["atr"],
                    buffer_atr=0.25,
                ),
            ),
        )
        setup.details["execution_priority"] = physical_priority(setup, "failed_compression")
        setups.append(setup)
        record(bar, "completed_failed_compression", box_id=e["id"], setup_id=identity)
    return dict(setups=setups, decisions=decisions)
