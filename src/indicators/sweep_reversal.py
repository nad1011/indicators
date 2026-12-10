"""Completed pivot false-break and sweep/hold reversal research source."""

from collections import deque
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_session_continuity import _pivots, _validate
from indicators.recent_input_quality import physical_priority


@dataclass(frozen=True)
class ReversalRule:
    context: str = "slope"
    ema_touch: bool = False

    def __post_init__(self):
        if self.context not in ("slope", "dual", "fvg", "none") or type(self.ema_touch) is not bool:
            raise ValueError("declared context and boolean location rule required")
        if self.ema_touch and self.context != "slope":
            raise ValueError("EMA touch belongs to slope profile")


def scan(bars, contexts, spec, rule):
    _validate(bars, "M5", spec.symbol)
    clocks = [c["observed_at"] for c in contexts]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique completed contexts required")
    ranges = deque(maxlen=14)
    levels, pending = [], None
    pointer, context, segment = 0, None, 0
    setups, decisions = [], []

    def record(clock, reason, *, allowed=False, **fields):
        decisions.append(dict(known_at=clock, reason=reason, allowed=allowed, **fields))

    def aligned(direction, clock):
        if rule.context == "none":
            return True
        if not context or context["observed_at"] < clock.replace(minute=0, second=0, microsecond=0):
            return False
        if rule.context != "fvg":
            return context[rule.context + "_direction"] == direction
        known = context.get("structure_known_at")
        return bool(
            context["direction"] == direction
            and known
            and timedelta(0) <= clock - known <= timedelta(hours=24)
        )

    def beyond(price, level, sign):
        return sign * (Decimal(str(price)) - Decimal(str(level))) >= Decimal(str(spec.tick_size))

    def emit(episode, index):
        bar, formation = bars[index], bars[episode["index"]]
        sign, direction = episode["sign"], episode["direction"]
        leg = bars[episode["index"] : index + 1]
        low, high = min(b.low for b in leg), max(b.high for b in leg)
        identity = stable_id("sweep-reversal-signal-v1", rule, episode["id"], bar.close_time)
        region = dict(
            id=stable_id("sweep-reversal-region-v1", identity),
            low=low,
            high=high,
            first_open=formation.open_time,
            known_at=bar.close_time,
        )
        event = dict(
            id=stable_id("sweep-hold-structure-v1", episode["id"], bar.close_time),
            kind="completed_sweep_hold_reversal",
            known_at=bar.close_time,
            broken=dict(
                price=formation.high if sign == 1 else formation.low, formed_at=formation.close_time
            ),
            protected=dict(
                price=formation.low if sign == 1 else formation.high, formed_at=formation.close_time
            ),
        )
        sweep = dict(
            id=episode["id"],
            known_at=formation.close_time,
            low=formation.low,
            high=formation.high,
            level=episode["pivot"]["price"],
            pivot=episode["pivot"].copy(),
        )
        stop = (low if sign == 1 else high) - sign * max(spec.tick_size, 0.25 * episode["atr"])
        setup = Setup(
            identity,
            spec.symbol,
            direction,
            bar.close_time,
            bar.close,
            stop,
            bar.close + sign * 2.25 * abs(bar.close - stop),
            2.25,
            sweep_time=formation.close_time,
            mss_time=bar.close_time,
            zone_low=low,
            zone_high=high,
            h1_status="aligned",
            version="sweep-reversal-v1",
            details=dict(
                source_kind="sweep_hold_reversal",
                atr_inversion=episode["atr"],
                region_buffer_atr=0.25,
                h1_structure=context.copy() if context else {},
                sweep=sweep,
                m5_structure=event,
                campaign_region=region.copy(),
                campaign_evidence=dict(id=episode["pivot"]["id"], known_at=formation.close_time),
                stop_regions=dict(regional=region),
                reversal_rule=rule,
                regional_evidence=dict(
                    components=[dict(name="full_sweep_hold_leg", **region)],
                    original_atr=episode["atr"],
                    buffer_atr=0.25,
                ),
            ),
        )
        setup.details["execution_priority"] = physical_priority(setup, "sweep_hold_reversal")
        setups.append(setup)
        record(
            bar.close_time,
            "completed_sweep_hold_reversal",
            allowed=True,
            setup_id=identity,
            episode_id=episode["id"],
        )

    for i, bar in enumerate(bars):
        clock = bar.close_time
        if i and bars[i - 1].close_time != bar.open_time:
            if pending:
                record(clock, "m5_gap", episode_id=pending["id"])
            levels, pending = [], None
            ranges.clear()
            segment = i
        while pointer < len(contexts) and contexts[pointer]["observed_at"] <= clock:
            context = contexts[pointer]
            pointer += 1
        atr = sum(ranges) / 14 if len(ranges) == 14 else None
        previous = bars[i - 1].close if i > segment else bar.open
        ranges.append(max(bar.high - bar.low, abs(bar.high - previous), abs(bar.low - previous)))
        penetrated, retained = [], []
        for pivot in levels:
            if i - pivot["index"] > 72:
                record(clock, "pivot_expired", pivot_id=pivot["id"])
                continue
            sign = 1 if pivot["side"] == "low" else -1
            price = bar.low if sign == 1 else bar.high
            if pivot["known_at"] <= bar.open_time and beyond(pivot["price"], price, sign):
                penetrated.append((pivot, sign))
            else:
                retained.append(pivot)
        levels = retained
        ambiguous = len({sign for _, sign in penetrated}) > 1
        if pending:
            sign = pending["sign"]
            formation = bars[pending["index"]]
            extreme = bar.low if sign == 1 else bar.high
            protected = formation.low if sign == 1 else formation.high
            reason = (
                "two_sided_penetration"
                if ambiguous
                else "protected_extreme_breached"
                if sign * (extreme - protected) < 0
                else "confirmation_expired"
                if i - pending["index"] > 3
                else "h1_context_changed"
                if not aligned(pending["direction"], clock)
                else None
            )
            if reason:
                record(clock, reason, episode_id=pending["id"])
                pending = None
            elif (
                beyond(bar.close, formation.high if sign == 1 else formation.low, sign)
                and sign * (bar.close - bar.open) >= 0.25 * pending["atr"]
            ):
                emit(pending, i)
                pending = None
            else:
                record(clock, "waiting_hold_break", episode_id=pending["id"])
        qualifying = None
        for pivot, sign in penetrated:
            direction = "long" if sign == 1 else "short"
            reason = (
                "two_sided_penetration"
                if ambiguous
                else "atr_not_warmed"
                if atr is None
                else "failed_reclaim"
                if sign * (bar.close - pivot["price"]) <= 0
                else "weak_reclaim_body"
                if sign * (bar.close - bar.open) < 0.25 * atr
                else "missing_completed_h1_context"
                if not aligned(direction, clock)
                else "outside_ema20"
                if rule.ema_touch and not bar.low <= context["ema20"] <= bar.high
                else None
            )
            if reason:
                record(clock, reason, pivot_id=pivot["id"])
                continue
            if qualifying:
                record(clock, "later_pivot_priority", pivot_id=qualifying["pivot"]["id"])
            qualifying = dict(
                id=stable_id("sweep-reversal-episode-v1", pivot["id"], clock),
                index=i,
                pivot=pivot.copy(),
                direction=direction,
                sign=sign,
                atr=atr,
            )
        if qualifying:
            if pending:
                record(clock, "new_sweep_replaced_pending", episode_id=pending["id"])
            pending = qualifying
            record(
                clock, "sweep_formation", episode_id=pending["id"], pivot_id=pending["pivot"]["id"]
            )
        # A pivot confirmed by this close cannot be swept on this candle.
        levels.extend(_pivots(bars, i, segment))
    return dict(setups=setups, decisions=decisions)
