"""Early completed pivot false-break with explicit modest target profiles."""

from collections import deque
from dataclasses import dataclass, replace
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_session_continuity import _pivots, _validate
from indicators.recent_input_quality import physical_priority
from indicators.sweep_reversal import ReversalRule
from indicators.sweep_reversal import scan as hold_scan


@dataclass(frozen=True)
class EarlyRule:
    entry: str = "early"
    long_only: bool = False
    target_r: float = 1.5

    def __post_init__(self):
        if self.entry not in ("early", "hold") or type(self.long_only) is not bool:
            raise ValueError("declared entry and boolean side required")
        if self.target_r not in (1.5, 2.25):
            raise ValueError("declared target required")


def scan(bars, spec, rule):
    _validate(bars, "M5", spec.symbol)
    if rule.entry == "hold":
        result = hold_scan(bars, [], spec, ReversalRule("none"))
        selected = []
        for s in result["setups"]:
            selected.append(
                replace(
                    s,
                    take_profit=s.entry + rule.target_r * (s.entry - s.stop_loss),
                    actual_rr=rule.target_r,
                    details=s.details | dict(target_r=rule.target_r, early_rule=rule),
                )
            )
        return result | dict(setups=selected)
    ranges, levels = deque(maxlen=14), []
    setups, decisions, segment = [], [], 0

    def record(clock, reason, **fields):
        decisions.append(dict(known_at=clock, reason=reason, **fields))

    def beyond(price, level, sign):
        return sign * (Decimal(str(price)) - Decimal(str(level))) >= Decimal(str(spec.tick_size))

    for i, bar in enumerate(bars):
        if i and bars[i - 1].close_time != bar.open_time:
            levels, segment = [], i
            ranges.clear()
        atr = sum(ranges) / 14 if len(ranges) == 14 else None
        previous = bars[i - 1].close if i > segment else bar.open
        ranges.append(max(bar.high - bar.low, abs(bar.high - previous), abs(bar.low - previous)))
        penetrated, retained = [], []
        for pivot in levels:
            if i - pivot["index"] > 72:
                record(bar.close_time, "pivot_expired", pivot_id=pivot["id"])
                continue
            sign = 1 if pivot["side"] == "low" else -1
            price = bar.low if sign == 1 else bar.high
            if pivot["known_at"] <= bar.open_time and beyond(pivot["price"], price, sign):
                penetrated.append((pivot, sign))
            else:
                retained.append(pivot)
        levels = retained
        ambiguous = len({sign for _, sign in penetrated}) > 1
        selected = None
        for pivot, sign in penetrated:
            reason = (
                "two_sided_penetration"
                if ambiguous
                else "long_only"
                if rule.long_only and sign == -1
                else "atr_not_warmed"
                if atr is None
                else "failed_reclaim"
                if sign * (bar.close - pivot["price"]) <= 0
                else "weak_displacement"
                if sign * (bar.close - bar.open) < 0.5 * atr
                else "no_prior_extreme_break"
                if not beyond(bar.close, bars[i - 1].high if sign == 1 else bars[i - 1].low, sign)
                else None
            )
            if reason:
                record(bar.close_time, reason, pivot_id=pivot["id"])
            else:
                if selected:
                    record(bar.close_time, "later_pivot_priority", pivot_id=selected[0]["id"])
                selected = (pivot, sign)
        if selected:
            pivot, sign = selected
            prior = bars[i - 1]
            direction = "long" if sign == 1 else "short"
            low, high = min(prior.low, bar.low), max(prior.high, bar.high)
            identity = stable_id("early-sweep-v1", rule, pivot["id"], bar.close_time)
            region = dict(
                id=stable_id("early-sweep-region-v1", identity),
                low=low,
                high=high,
                first_open=prior.open_time,
                known_at=bar.close_time,
            )
            event = dict(
                id=stable_id("early-sweep-structure-v1", pivot["id"], bar.close_time),
                kind="completed_pivot_sweep_prior_candle_break",
                known_at=bar.close_time,
                broken=dict(
                    price=prior.high if sign == 1 else prior.low, formed_at=prior.close_time
                ),
                protected=dict(price=bar.low if sign == 1 else bar.high, formed_at=bar.close_time),
            )
            stop = (low if sign == 1 else high) - sign * max(spec.tick_size, 0.25 * atr)
            sweep = dict(
                id=stable_id("early-sweep-evidence-v1", pivot["id"], bar.close_time),
                known_at=bar.close_time,
                low=bar.low,
                high=bar.high,
                level=pivot["price"],
                pivot=pivot.copy(),
            )
            s = Setup(
                identity,
                spec.symbol,
                direction,
                bar.close_time,
                bar.close,
                stop,
                bar.close + sign * rule.target_r * abs(bar.close - stop),
                rule.target_r,
                sweep_time=bar.close_time,
                mss_time=bar.close_time,
                zone_low=low,
                zone_high=high,
                h1_status="not_required",
                version="early-sweep-v1",
                details=dict(
                    source_kind="early_sweep_reversal",
                    atr_inversion=atr,
                    region_buffer_atr=0.25,
                    target_r=rule.target_r,
                    early_rule=rule,
                    sweep=sweep,
                    h1_structure={},
                    m5_structure=event,
                    campaign_region=region.copy(),
                    campaign_evidence=dict(id=pivot["id"], known_at=bar.close_time),
                    stop_regions=dict(regional=region),
                    regional_evidence=dict(
                        components=[dict(name="prior_candle_sweep_leg", **region)],
                        original_atr=atr,
                        buffer_atr=0.25,
                    ),
                ),
            )
            s.details["execution_priority"] = physical_priority(s, "early_sweep_reversal")
            setups.append(s)
            record(bar.close_time, "completed_early_sweep", setup_id=identity, pivot_id=pivot["id"])
        levels.extend(_pivots(bars, i, segment))
    return dict(setups=setups, decisions=decisions)
