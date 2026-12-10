"""First completed rejection wick of known M5 pivot; immutable2.25R."""

from collections import deque
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_m5_management import rounded, target
from indicators.h1_session_continuity import _pivots, _validate
from indicators.recent_input_quality import physical_priority
from indicators.value_reversion import cash_clock


@dataclass(frozen=True)
class WickRule:
    context: str = "none"
    cash_only: bool = False

    def __post_init__(self):
        if self.context not in ("none", "slope", "fvg") or type(self.cash_only) is not bool:
            raise ValueError("declared context and boolean cash required")

    @property
    def target_r(self):
        return 2.25


def scan(bars, contexts, spec, rule):
    _validate(bars, "M5", spec.symbol)
    clocks = [c["observed_at"] for c in contexts]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique completed H1 observations required")
    ranges, levels = deque(maxlen=14), []
    segment, pointer, context, gap_open = 0, 0, None, None
    setups, decisions = [], []
    tick = Decimal(str(spec.tick_size))

    def exact(value):
        return Decimal(str(value))

    def record(bar, reason, **fields):
        decisions.append(dict(known_at=bar.close_time, reason=reason, **fields))

    for i, bar in enumerate(bars):
        clock = bar.close_time
        if i and bars[i - 1].close_time != bar.open_time:
            levels.clear()
            ranges.clear()
            segment, gap_open = i, bar.open_time
            record(bar, "m5_gap_reset")
        while pointer < len(contexts) and clocks[pointer] <= clock:
            context = contexts[pointer]
            pointer += 1
        atr = sum(ranges) / 14 if len(ranges) == 14 else None
        opened, high, low, close = map(exact, (bar.open, bar.high, bar.low, bar.close))
        previous = exact(bars[i - 1].close if i > segment else bar.open)
        ranges.append(max(high - low, abs(high - previous), abs(low - previous)))
        hits, retained = [], []
        for pivot in levels:
            if i - pivot["index"] > 72:
                record(bar, "pivot_expired", pivot_id=pivot["id"])
                continue
            sign = 1 if pivot["side"] == "low" else -1
            adverse = low if sign == 1 else high
            if (
                pivot["known_at"] <= bar.open_time
                and sign * (exact(pivot["price"]) - adverse) >= tick
            ):
                hits.append((pivot, sign))
            else:
                retained.append(pivot)
        levels = retained
        if hits:
            ambiguous = len({sign for _, sign in hits}) > 1
            pivot, sign = max(hits, key=lambda p: (p[0]["index"], p[0]["id"]))
            for other, _ in hits:
                if other["id"] != pivot["id"]:
                    record(
                        bar,
                        "two_sided_penetration" if ambiguous else "later_pivot_priority",
                        pivot_id=other["id"],
                    )
            direction = "long" if sign == 1 else "short"
            body = sign * (close - opened)
            wick = opened - low if sign == 1 else high - opened
            location = close - low if sign == 1 else high - close
            aligned = bool(
                context
                and context["observed_at"] >= clock.replace(minute=0, second=0, microsecond=0)
                and (gap_open is None or context["observed_at"] >= gap_open)
                and (
                    context.get("slope_direction") == direction
                    and context.get("observed_hours", 0) >= 100
                    if rule.context == "slope"
                    else context.get("direction") == direction
                    and context.get("structure_known_at") is not None
                    and timedelta(0) <= clock - context["structure_known_at"] <= timedelta(hours=24)
                )
            )
            reason = (
                "two_sided_penetration"
                if ambiguous
                else "atr_not_warmed"
                if atr is None
                else "outside_cash_source_window"
                if rule.cash_only and not cash_clock(bar.open_time)
                else "missing_completed_h1_context"
                if rule.context != "none" and not aligned
                else "failed_tick_reclaim"
                if sign * (close - exact(pivot["price"])) < tick
                else "wrong_or_doji_body"
                if body <= 0
                else "weak_adverse_wick"
                if wick < 2 * body or wick < Decimal(".25") * atr
                else "poor_rejection_close_location"
                if high <= low or location < Decimal(".75") * (high - low)
                else None
            )
            if reason:
                record(bar, reason, pivot_id=pivot["id"])
            else:
                prior = bars[i - 1]
                rl = min(prior.low, bar.low, pivot["price"])
                rh = max(prior.high, bar.high, pivot["price"])
                identity = stable_id("pivot-wick-rejection-v1", rule, pivot["id"], clock)
                region = dict(
                    id=stable_id("pivot-wick-region-v1", identity),
                    low=rl,
                    high=rh,
                    first_open=prior.open_time,
                    known_at=clock,
                )
                event = dict(
                    id=stable_id("pivot-wick-structure-v1", pivot["id"], clock),
                    kind="known_pivot_reclaim_and_observed_sweep_extreme",
                    known_at=clock,
                    broken=dict(price=pivot["price"], formed_at=pivot["pivot_time"]),
                    protected=dict(price=bar.low if sign == 1 else bar.high, formed_at=clock),
                )
                stop = rounded(
                    (rl if sign == 1 else rh) - sign * max(spec.tick_size, 0.25 * float(atr)),
                    spec.tick_size,
                    sign == -1,
                )
                s = Setup(
                    identity,
                    spec.symbol,
                    direction,
                    clock,
                    bar.close,
                    stop,
                    target(bar.close, stop, 2.25, spec.tick_size, sign),
                    2.25,
                    sweep_time=clock,
                    zone_low=rl,
                    zone_high=rh,
                    h1_status="aligned" if rule.context != "none" else "not_required",
                    version="pivot-wick-rejection-v1",
                    details=dict(
                        source_kind="pivot_wick_rejection",
                        execution_rule=rule,
                        target_r=2.25,
                        atr_inversion=float(atr),
                        region_buffer_atr=0.25,
                        sweep=dict(
                            id=stable_id("pivot-wick-sweep-v1", pivot["id"], clock),
                            known_at=clock,
                            low=bar.low,
                            high=bar.high,
                            level=pivot["price"],
                            pivot=pivot.copy(),
                        ),
                        h1_structure=context.copy() if rule.context != "none" else {},
                        m5_structure=event,
                        campaign_evidence=dict(id=pivot["id"], known_at=clock),
                        campaign_region=region.copy(),
                        stop_regions=dict(regional=region),
                        regional_evidence=dict(
                            components=[dict(name="prior_candle_pivot_sweep_union", **region)],
                            original_atr=float(atr),
                            buffer_atr=0.25,
                        ),
                        wick_evidence=dict(
                            body=float(body),
                            adverse_wick=float(wick),
                            favorable_location=float(location),
                            candle_range=float(high - low),
                        ),
                    ),
                )
                s.details["execution_priority"] = physical_priority(s, "pivot_wick_rejection")
                setups.append(s)
                record(
                    bar, "completed_pivot_wick_rejection", setup_id=identity, pivot_id=pivot["id"]
                )
        # Current confirmation cannot supply liquidity before its own close.
        levels.extend(_pivots(bars, i, segment))
    return dict(setups=setups, decisions=decisions)
