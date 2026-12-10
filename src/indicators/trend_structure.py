"""Predeclared trend/structure research, independent of selected S04."""

from dataclasses import dataclass
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_session_continuity import _validate
from indicators.recent_input_quality import physical_priority
from indicators.structure_campaign import structure_events


@dataclass(frozen=True)
class TrendRule:
    trend: str = "dual"
    entry: str = "break"
    long_only: bool = False

    def __post_init__(self):
        if self.trend not in ("dual", "slope") or self.entry not in ("break", "pullback"):
            raise ValueError("declared trend/entry rule required")
        if type(self.long_only) is not bool:
            raise ValueError("boolean long-only flag required")


def trend_timeline(h1, spec):
    _validate(h1, "H1", spec.symbol)
    fast, slow = None, None
    result = []
    for i, bar in enumerate(h1):
        previous = fast
        fast = bar.close if fast is None else fast + 2 / 21 * (bar.close - fast)
        slow = bar.close if slow is None else slow + 2 / 51 * (bar.close - slow)
        slope = dual = None
        if i >= 99:
            if bar.close > fast and fast > previous:
                slope = "long"
                if fast > slow:
                    dual = "long"
            elif bar.close < fast and fast < previous:
                slope = "short"
                if fast < slow:
                    dual = "short"
        result.append(
            dict(
                observed_at=bar.close_time,
                structure_known_at=bar.close_time,
                dual_direction=dual,
                slope_direction=slope,
                ema20=fast,
                ema50=slow,
                observed_hours=i + 1,
                context_kind="observed_h1_ema_trend",
            )
        )
    return result


def scan(bars, contexts, spec, rule, *, events=None):
    _validate(bars, "M5", spec.symbol)
    clocks = [c["observed_at"] for c in contexts]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique trend contexts required")
    events = structure_events(bars, spec) if events is None else events
    if len(events) != len(bars):
        raise ValueError("one structure observation per bar required")
    pointer, context, pending = 0, None, None
    setups, decisions = [], []

    def record(stage, clock, reason, allowed=False, **evidence):
        decisions.append(
            dict(stage=stage, known_at=clock, reason=reason, allowed=allowed, **evidence)
        )

    def aligned(direction, clock):
        return bool(
            context
            and context[rule.trend + "_direction"] == direction
            and context["observed_at"] >= clock.replace(minute=0, second=0, microsecond=0)
        )

    def signal(event, index):
        bar = bars[index]
        sign = 1 if event["direction"] == "long" else -1
        leg = bars[event["protected"]["index"] : index + 1]
        low = min(*(b.low for b in leg), event["protected"]["price"], event["broken"]["price"])
        high = max(*(b.high for b in leg), event["protected"]["price"], event["broken"]["price"])
        identity = stable_id("trend-structure-signal-v1", rule, event["id"], bar.close_time)
        region = dict(
            id=stable_id("trend-structure-region-v1", identity),
            low=low,
            high=high,
            first_open=leg[0].open_time,
            known_at=bar.close_time,
        )
        stop = (low if sign == 1 else high) - sign * max(spec.tick_size, 0.25 * event["atr"])
        setup = Setup(
            identity,
            spec.symbol,
            event["direction"],
            bar.close_time,
            bar.close,
            stop,
            bar.close + sign * 2.25 * abs(bar.close - stop),
            2.25,
            mss_time=event["known_at"],
            h1_status="trend_aligned",
            version="trend-structure-v1",
            details=dict(
                source_kind="trend_structure",
                atr_inversion=event["atr"],
                region_buffer_atr=0.25,
                sweep=None,
                h1_structure=context.copy(),
                m5_structure=event,
                campaign_evidence=dict(id=event["id"], known_at=event["known_at"]),
                campaign_region=region.copy(),
                stop_regions=dict(regional=region),
                regional_evidence=dict(
                    components=[dict(name="protected_structure_leg", **region)],
                    original_atr=event["atr"],
                    buffer_atr=0.25,
                ),
                trend_rule=rule,
            ),
        )
        setup.details["execution_priority"] = physical_priority(setup, "trend_structure")
        setups.append(setup)
        record(
            "entry",
            bar.close_time,
            "completed_trend_structure_confirmation",
            True,
            setup_id=identity,
            event_id=event["id"],
        )

    for i, bar in enumerate(bars):
        clock = bar.close_time
        if i and bars[i - 1].close_time != bar.open_time:
            if pending:
                record("cancelled", clock, "m5_gap", event_id=pending["event"]["id"])
            pending = None
        while pointer < len(contexts) and contexts[pointer]["observed_at"] <= clock:
            context = contexts[pointer]
            pointer += 1
        event = events[i]
        if pending:
            earlier = pending["event"]
            if (
                event is None
                or event["id"] != earlier["id"]
                or not aligned(earlier["direction"], clock)
            ):
                record(
                    "cancelled",
                    clock,
                    "structure_expired_invalidated_or_trend_changed",
                    event_id=earlier["id"],
                )
                pending = None
            else:
                sign = 1 if earlier["direction"] == "long" else -1
                adverse = bar.low if sign == 1 else bar.high
                if sign * (adverse - pending["formation_close"]) <= -0.25 * earlier["atr"]:
                    pending["touched"] = True
                prior_extreme = bars[i - 1].high if sign == 1 else bars[i - 1].low
                reclaim = sign * (Decimal(str(bar.close)) - Decimal(str(prior_extreme))) >= Decimal(
                    str(spec.tick_size)
                )
                if (
                    pending["touched"]
                    and reclaim
                    and sign * (bar.close - bar.open) >= 0.25 * earlier["atr"]
                ):
                    signal(earlier, i)
                    pending = None
                else:
                    record(
                        "confirmation", clock, "waiting_pullback_reclaim", event_id=earlier["id"]
                    )
        if event is None or event["known_at"] != clock:
            continue
        reason = (
            "long_only"
            if rule.long_only and event["direction"] != "long"
            else "missing_completed_h1_trend"
            if not aligned(event["direction"], clock)
            else None
        )
        if reason:
            record("formation", clock, reason, event_id=event["id"])
            continue
        if rule.entry == "break":
            signal(event, i)
        else:
            pending = dict(event=event, formation_close=bar.close, touched=False)
            record("formation", clock, "waiting_later_pullback", True, event_id=event["id"])
    return dict(setups=setups, decisions=decisions)
