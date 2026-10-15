"""First completed decisive break from a frozen, observed compact M5 box."""

from collections import deque
from dataclasses import dataclass
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_m5_management import rounded, target
from indicators.h1_session_continuity import _validate
from indicators.recent_input_quality import physical_priority
from indicators.value_reversion import cash_clock


@dataclass(frozen=True)
class CompressionRule:
    target_r: float = 2.25
    cash_only: bool = False
    long_only: bool = False

    def __post_init__(self):
        if (
            self.target_r not in (1.5, 2.25)
            or type(self.cash_only) is not bool
            or type(self.long_only) is not bool
        ):
            raise ValueError("declared target/session/side required")


def scan(bars, spec, rule):
    _validate(bars, "M5", spec.symbol)
    ranges = deque(maxlen=14)
    box, after, segment = None, None, 0
    setups, decisions = [], []
    tick = Decimal(str(spec.tick_size))

    def record(bar, reason, **details):
        decisions.append(dict(known_at=bar.close_time, reason=reason, **details))

    for i, bar in enumerate(bars):
        if i and bars[i - 1].close_time != bar.open_time:
            if box:
                record(bar, "gap_cleared_box", box_id=box["id"])
            box, after, segment = None, None, i
            ranges.clear()
        atr = sum(ranges) / 14 if len(ranges) == 14 else None
        opened, high, low, close = (
            Decimal(str(p)) for p in (bar.open, bar.high, bar.low, bar.close)
        )
        previous = Decimal(str(bars[i - 1].close if i > segment else bar.open))
        ranges.append(max(high - low, abs(high - previous), abs(low - previous)))
        in_cash = not rule.cash_only or cash_clock(bar.open_time)
        if box and i - box["index"] >= 6:
            record(bar, "box_expired", box_id=box["id"])
            box, after = None, bar.close_time
            continue
        if box is None:
            if atr is None or atr <= 0 or not in_cash or i - segment < 14:
                continue
            reference = bars[i - 6 : i]
            if after and reference[0].open_time <= after:
                continue
            if any(b.high <= b.low for b in reference):
                continue
            lo, hi = min(reference, key=lambda b: b.low), max(reference, key=lambda b: b.high)
            width = Decimal(str(hi.high)) - Decimal(str(lo.low))
            if width > 2 * atr:
                continue
            box = dict(
                id=stable_id("compression-box-v1", reference[0].open_time, bar.open_time),
                index=i,
                first_open=reference[0].open_time,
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
        sign = 1 if close - upper >= tick else -1 if lower - close >= tick else 0
        if not sign:
            continue
        # First outside close consumes this fixed box regardless of qualification.
        box, after = None, bar.close_time
        candle_range = high - low
        body = sign * (close - opened)
        location = close - low if sign == 1 else high - close
        reason = (
            "two_sided_box_penetration"
            if upper + tick <= high and low <= lower - tick
            else "outside_cash_source_window"
            if not in_cash
            else "long_only"
            if rule.long_only and sign == -1
            else "open_outside_frozen_box"
            if not lower <= opened <= upper
            else "weak_break_body"
            if body < max(tick, Decimal("0.5") * Decimal(str(e["atr"])))
            else "poor_break_close_location"
            if candle_range <= 0 or location < Decimal("0.75") * candle_range
            else None
        )
        if reason:
            record(bar, reason, box_id=e["id"])
            continue
        leg = bars[e["index"] - 6 : i + 1]
        lo, hi = min(leg, key=lambda b: b.low), max(leg, key=lambda b: b.high)
        identity = stable_id("compression-break-v1", rule, e["id"], bar.close_time, sign)
        region = dict(
            id=stable_id("compression-risk-region-v1", identity),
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
            id=stable_id("compression-break-structure-v1", e["id"], bar.close_time, sign),
            kind="completed_frozen_compression_box_break",
            known_at=bar.close_time,
            broken=dict(
                price=e["high"] if sign == 1 else e["low"],
                formed_at=e["high_formed"] if sign == 1 else e["low_formed"],
            ),
            protected=dict(
                price=lo.low if sign == 1 else hi.high,
                formed_at=lo.close_time if sign == 1 else hi.close_time,
            ),
        )
        s = Setup(
            identity,
            spec.symbol,
            "long" if sign == 1 else "short",
            bar.close_time,
            bar.close,
            stop,
            target(bar.close, stop, rule.target_r, spec.tick_size, sign),
            rule.target_r,
            mss_time=bar.close_time,
            zone_low=region["low"],
            zone_high=region["high"],
            h1_status="not_required",
            version="compression-break-v1",
            details=dict(
                source_kind="compression_break",
                compression_box={k: v for k, v in e.items() if k != "index"},
                compression_rule=rule,
                atr_inversion=e["atr"],
                region_buffer_atr=0.25,
                target_r=rule.target_r,
                sweep=None,
                h1_structure={},
                campaign_evidence=dict(id=e["id"], known_at=bar.close_time),
                campaign_region=region.copy(),
                m5_structure=event,
                stop_regions=dict(regional=region),
                regional_evidence=dict(
                    components=[dict(name="complete_frozen_box_break_leg", **region)],
                    original_atr=e["atr"],
                    buffer_atr=0.25,
                ),
            ),
        )
        s.details["execution_priority"] = physical_priority(s, "compression_break")
        setups.append(s)
        record(bar, "completed_compression_break", box_id=e["id"], setup_id=identity)
    return dict(setups=setups, decisions=decisions)
