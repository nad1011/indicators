"""First completed breakout from an inside-expansion cluster; immutable2.25R."""

from collections import deque
from dataclasses import dataclass
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_m5_management import rounded, target
from indicators.h1_session_continuity import _validate
from indicators.recent_input_quality import physical_priority
from indicators.value_reversion import cash_clock


@dataclass(frozen=True)
class InsideRule:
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
    pending, after, context, prior_atr = None, None, None, None
    segment, pointer = 0, 0
    setups, decisions = [], []
    tick = Decimal(str(spec.tick_size))

    def record(bar, reason, **fields):
        decisions.append(dict(known_at=bar.close_time, reason=reason, **fields))

    for i, bar in enumerate(bars):
        if i and bars[i - 1].close_time != bar.open_time:
            if pending:
                record(bar, "gap_cleared_cluster", episode_id=pending["id"])
            ranges.clear()
            pending, after, prior_atr, segment = None, None, None, i
        while pointer < len(contexts) and contexts[pointer]["observed_at"] <= bar.close_time:
            context = contexts[pointer]
            pointer += 1
        atr = sum(ranges) / 14 if len(ranges) == 14 else None
        mother_atr, prior_atr = prior_atr, atr
        opened, high, low, close = (
            Decimal(str(p)) for p in (bar.open, bar.high, bar.low, bar.close)
        )
        previous = Decimal(str(bars[i - 1].close if i > segment else bar.open))
        ranges.append(max(high - low, abs(high - previous), abs(low - previous)))
        in_cash = not rule.cash_only or cash_clock(bar.open_time)
        if pending:
            e = pending
            ml, mh = Decimal(str(e["low"])), Decimal(str(e["high"]))
            reason = (
                "cluster_expired"
                if i - e["inside_index"] > 3
                else "two_sided_cluster_sweep"
                if high - mh >= tick and ml - low >= tick
                else None
            )
            if reason:
                record(bar, reason, episode_id=e["id"])
                pending, after = None, bar.close_time
                continue
            sign = 1 if close - mh >= tick else -1 if ml - close >= tick else 0
            if not sign:
                continue
            pending, after = None, bar.close_time
            direction = "long" if sign == 1 else "short"
            aligned = bool(
                context
                and context["slope_direction"] == direction
                and context["observed_at"]
                >= bar.close_time.replace(minute=0, second=0, microsecond=0)
            )
            candle_range = high - low
            location = close - low if sign == 1 else high - close
            reason = (
                "outside_cash_source_window"
                if not in_cash
                else "long_only"
                if rule.long_only and sign == -1
                else "missing_completed_h1_slope"
                if rule.h1_slope and not aligned
                else "weak_break_body"
                if sign * (close - opened) < max(tick, Decimal(".25") * Decimal(str(e["atr"])))
                else "poor_break_location"
                if candle_range <= 0 or location < Decimal(".75") * candle_range
                else None
            )
            if reason:
                record(bar, reason, episode_id=e["id"])
                continue
            leg = bars[e["mother_index"] : i + 1]
            lo, hi = min(leg, key=lambda b: b.low), max(leg, key=lambda b: b.high)
            identity = stable_id("inside-expansion-v1", rule, e["id"], bar.close_time)
            region = dict(
                id=stable_id("inside-expansion-region-v1", identity),
                low=lo.low,
                high=hi.high,
                first_open=leg[0].open_time,
                known_at=bar.close_time,
            )
            event = dict(
                id=stable_id("inside-expansion-structure-v1", e["id"], bar.close_time),
                kind="completed_inside_expansion_break",
                known_at=bar.close_time,
                broken=dict(price=e["high"] if sign == 1 else e["low"], formed_at=e["formed"]),
                protected=dict(
                    price=lo.low if sign == 1 else hi.high,
                    formed_at=lo.close_time if sign == 1 else hi.close_time,
                ),
            )
            stop = rounded(
                (lo.low if sign == 1 else hi.high) - sign * max(spec.tick_size, 0.25 * e["atr"]),
                spec.tick_size,
                sign == -1,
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
                version="inside-expansion-v1",
                details=dict(
                    source_kind="inside_expansion",
                    inside_expansion={k: v for k, v in e.items() if not k.endswith("index")},
                    execution_rule=rule,
                    atr_inversion=e["atr"],
                    region_buffer_atr=0.25,
                    target_r=2.25,
                    sweep=None,
                    h1_structure=context.copy() if rule.h1_slope else {},
                    campaign_evidence=dict(id=e["id"], known_at=e["known_at"]),
                    campaign_region=region.copy(),
                    m5_structure=event,
                    stop_regions=dict(regional=region),
                    regional_evidence=dict(
                        components=[dict(name="whole_inside_expansion_cluster", **region)],
                        original_atr=e["atr"],
                        buffer_atr=0.25,
                    ),
                ),
            )
            setup.details["execution_priority"] = physical_priority(setup, "inside_expansion")
            setups.append(setup)
            record(bar, "completed_inside_expansion", episode_id=e["id"], setup_id=identity)
            continue
        if i <= segment or mother_atr is None or mother_atr <= 0:
            continue
        mother = bars[i - 1]
        if (
            (after and mother.open_time <= after)
            or not in_cash
            or mother.high - mother.low < float(mother_atr)
            or high >= Decimal(str(mother.high))
            or low <= Decimal(str(mother.low))
        ):
            continue
        pending = dict(
            id=stable_id("inside-expansion-cluster-v1", mother.close_time, bar.close_time),
            mother_index=i - 1,
            inside_index=i,
            known_at=bar.close_time,
            formed=mother.close_time,
            low=mother.low,
            high=mother.high,
            atr=float(mother_atr),
        )
        record(bar, "inside_expansion_observed", episode_id=pending["id"])
    return dict(setups=setups, decisions=decisions)
