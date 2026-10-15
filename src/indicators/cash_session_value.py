"""Observed cash-session mean recovery with fixed opening bias and structuralSL."""

from collections import deque
from dataclasses import dataclass
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_m5_capacity import NY
from indicators.h1_m5_management import rounded, target
from indicators.h1_session_continuity import _pivots, _validate
from indicators.recent_input_quality import physical_priority
from indicators.value_reversion import cash_clock


@dataclass(frozen=True)
class SessionRule:
    h1_slope: bool = False
    long_only: bool = False
    hold: bool = False
    cash_only: bool = True

    def __post_init__(self):
        if (
            any(type(v) is not bool for v in (self.h1_slope, self.long_only, self.hold))
            or self.cash_only is not True
        ):
            raise ValueError("boolean session filters and mandatory cash required")

    @property
    def target_r(self):
        return 2.25


def scan(bars, contexts, spec, rule):
    _validate(bars, "M5", spec.symbol)
    clocks = [c["observed_at"] for c in contexts]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique completed H1 observations required")
    ranges = deque(maxlen=14)
    setups, decisions = [], []
    segment, pointer, context, gap_open = 0, 0, None, None
    session = None
    tick = Decimal(str(spec.tick_size))

    def exact(v):
        return Decimal(str(v))

    def record(bar, reason, **fields):
        decisions.append(dict(known_at=bar.close_time, reason=reason, **fields))

    def aligned(sign, bar):
        return not rule.h1_slope or bool(
            context
            and context["observed_at"] >= bar.close_time.replace(minute=0, second=0, microsecond=0)
            and (gap_open is None or context["observed_at"] >= gap_open)
            and context.get("observed_hours", 0) >= 100
            and context.get("slope_direction") == ("long" if sign == 1 else "short")
        )

    def signal(e, i):
        bar = bars[i]
        sign = e["sign"]
        first = e["protected"]["index"] - 2
        leg = bars[first : i + 1]
        lo = min(*(b.low for b in leg), e["protected"]["price"], e["opposite"]["price"])
        hi = max(*(b.high for b in leg), e["protected"]["price"], e["opposite"]["price"])
        identity = stable_id("cash-session-value-v1", rule, e["id"], bar.close_time)
        region = dict(
            id=stable_id("cash-session-value-region-v1", identity),
            low=lo,
            high=hi,
            first_open=leg[0].open_time,
            known_at=bar.close_time,
        )
        atr = float(e["atr"])
        stop = rounded(
            (lo if sign == 1 else hi) - sign * max(spec.tick_size, 0.25 * atr),
            spec.tick_size,
            sign == -1,
        )
        event = dict(
            id=e["id"],
            kind="observed_session_value_recovery_with_known_pivots",
            known_at=e["recovery_known"],
            broken=e["opposite"].copy(),
            protected=e["protected"].copy(),
        )
        s = Setup(
            identity,
            spec.symbol,
            "long" if sign == 1 else "short",
            bar.close_time,
            bar.close,
            stop,
            target(bar.close, stop, 2.25, spec.tick_size, sign),
            2.25,
            zone_low=lo,
            zone_high=hi,
            h1_status="aligned" if rule.h1_slope else "not_required",
            version="cash-session-value-v1",
            details=dict(
                source_kind="cash_session_value",
                execution_rule=rule,
                target_r=2.25,
                atr_inversion=atr,
                region_buffer_atr=0.25,
                sweep=None,
                h1_structure=context.copy() if rule.h1_slope else {},
                m5_structure=event,
                campaign_evidence=dict(id=e["id"], known_at=e["recovery_known"]),
                campaign_region=region.copy(),
                stop_regions=dict(regional=region),
                regional_evidence=dict(
                    components=[dict(name="cash_confirmed_protective_pivot_full_leg", **region)],
                    original_atr=atr,
                    buffer_atr=0.25,
                ),
                session_value_evidence=dict(
                    opening_known=session["opening_known"],
                    opening_direction="long" if sign == 1 else "short",
                    cash_start=bars[session["start"]].open_time,
                    arm_known=bars[e["arm_index"]].close_time,
                    frozen_mean=float(e["mean"]),
                    frozen_atr=atr,
                    recovery_known=e["recovery_known"],
                    hold=rule.hold,
                ),
            ),
        )
        s.details["execution_priority"] = physical_priority(s, "cash_session_value")
        setups.append(s)
        record(bar, "completed_session_value_entry", setup_id=identity, attempt_id=e["id"])

    for i, bar in enumerate(bars):
        gap = i > 0 and bars[i - 1].close_time != bar.open_time
        local = bar.open_time.astimezone(NY)
        minute = local.hour * 60 + local.minute
        in_cash = cash_clock(bar.open_time)
        if gap:
            record(bar, "m5_gap_reset")
            ranges.clear()
            segment = i
            gap_open = bar.open_time
            if session:
                session["pending"] = None
                if in_cash and session["date"] == local.date():
                    session["disabled"] = True
                    record(bar, "cash_session_gap_disabled")
        while pointer < len(contexts) and clocks[pointer] <= bar.close_time:
            context = contexts[pointer]
            pointer += 1
        atr = sum(ranges) / 14 if len(ranges) == 14 else None
        opened, high, low, close = map(exact, (bar.open, bar.high, bar.low, bar.close))
        previous = exact(bars[i - 1].close if i > segment else bar.open)
        ranges.append(max(high - low, abs(high - previous), abs(low - previous)))
        if not in_cash:
            if session and session["pending"]:
                record(bar, "cash_end_cancelled", attempt_id=session["pending"]["id"])
                session["pending"] = None
            continue
        if session is None or session["date"] != local.date():
            session = dict(
                date=local.date(),
                start=i,
                disabled=minute != 570,
                pending=None,
                count=0,
                total=Decimal(0),
                mean=None,
                pivots={},
                sign=0,
                opening_known=None,
            )
            if session["disabled"]:
                record(bar, "partial_cash_opening_disabled")
        if session["disabled"]:
            continue
        count = session["count"]
        if count < 6 and minute != 570 + 5 * count:
            session["disabled"] = True
            record(bar, "incomplete_cash_opening_disabled")
            continue
        previous_mean = session["mean"]
        session["count"] += 1
        session["total"] += close
        session["mean"] = session["total"] / session["count"]
        if session["count"] == 6:
            change = close - exact(bars[session["start"]].open)
            sign = (
                (
                    1
                    if change >= Decimal(".5") * atr
                    else -1
                    if change <= -Decimal(".5") * atr
                    else 0
                )
                if atr is not None and atr > 0
                else 0
            )
            session["sign"] = sign
            session["opening_known"] = bar.close_time
            record(bar, "opening_direction_frozen", sign=sign)
        pending = session["pending"]
        busy = pending is not None
        sign = session["sign"]
        if pending:
            e = pending
            body = sign * (close - opened)
            reason = None
            if not aligned(sign, bar):
                reason = "missing_completed_h1_context"
            elif "recovery_known" in e:
                if (
                    i != e["recovery_index"] + 1
                    or body <= 0
                    or sign * (close - e["recovery_extreme"]) < tick
                ):
                    reason = "failed_exact_next_hold"
                else:
                    signal(e, i)
                session["pending"] = None
            elif i - e["arm_index"] > 6:
                reason = "first_mean_touch_expired"
            elif sign * ((low if sign == 1 else high) - e["mean"]) <= 0:
                if sign * (close - e["mean"]) < tick or body < Decimal(".25") * e["atr"]:
                    reason = "failed_first_mean_touch"
                    session["pending"] = None
                else:
                    e.update(
                        recovery_known=bar.close_time,
                        recovery_index=i,
                        recovery_extreme=high if sign == 1 else low,
                    )
                    record(bar, "first_mean_touch_recovery", attempt_id=e["id"])
                    if not rule.hold:
                        signal(e, i)
                        session["pending"] = None
            if reason:
                record(bar, reason, attempt_id=e["id"])
                session["pending"] = None
        if not busy and session["count"] > 6 and sign and atr is not None and atr > 0:
            mean = session["mean"]
            away = (
                sign * (close - mean) >= Decimal(".5") * atr and sign * (mean - previous_mean) > 0
            )
            if away:
                protected = session["pivots"].get("low" if sign == 1 else "high")
                opposite = session["pivots"].get("high" if sign == 1 else "low")
                reason = (
                    "long_only_source"
                    if rule.long_only and sign == -1
                    else "missing_completed_h1_context"
                    if not aligned(sign, bar)
                    else "missing_known_cash_pivots"
                    if not protected or not opposite
                    else "stale_cash_pivots"
                    if i - protected["index"] > 12 or i - opposite["index"] > 72
                    else "invalid_cash_pivot_geometry"
                    if sign * (close - exact(protected["price"])) <= 0
                    or sign * (exact(opposite["price"]) - exact(protected["price"])) <= 0
                    else None
                )
                if reason:
                    record(bar, reason)
                else:
                    identity = stable_id(
                        "cash-session-value-attempt-v1",
                        protected["id"],
                        opposite["id"],
                        bar.close_time,
                    )
                    session["pending"] = dict(
                        id=identity,
                        sign=sign,
                        arm_index=i,
                        mean=mean,
                        atr=atr,
                        protected=protected.copy(),
                        opposite=opposite.copy(),
                    )
                    record(bar, "session_value_armed", attempt_id=identity)
        # Confirmation is only available to later arm bars.
        for p in _pivots(bars, i, max(segment, session["start"])):
            session["pivots"][p["side"]] = p
    return dict(setups=setups, decisions=decisions)
