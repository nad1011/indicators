"""First rejection of an already-complete pre-session range; fixed2.25R."""

from collections import deque
from dataclasses import dataclass
from datetime import UTC, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from indicators.domain import Setup, stable_id
from indicators.h1_m5_management import rounded, target
from indicators.h1_session_continuity import _validate
from indicators.recent_input_quality import physical_priority

NY = ZoneInfo("America/New_York")
WINDOWS = (180, 570, 840)


@dataclass(frozen=True)
class RangeReclaimRule:
    hold: bool = False
    h1_slope: bool = False
    cash_only: bool = False

    def __post_init__(self):
        if any(type(v) is not bool for v in (self.hold, self.h1_slope, self.cash_only)):
            raise ValueError("declared boolean range reclaim filters required")

    @property
    def target_r(self):
        return 2.25


def scan(bars, contexts, spec, rule):
    _validate(bars, "M5", spec.symbol)
    clocks = [c["observed_at"] for c in contexts]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique completed H1 observations required")
    states, ranges = {}, deque(maxlen=14)
    setups, decisions = [], []
    pointer, context, gap_open = 0, None, None
    tick = Decimal(str(spec.tick_size))

    def exact(value):
        return Decimal(str(value))

    def record(bar, reason, **fields):
        decisions.append(dict(known_at=bar.close_time, reason=reason, **fields))

    def source_reason(bar, sign):
        if rule.h1_slope and not (
            context
            and context["observed_at"] >= bar.close_time.replace(minute=0, second=0, microsecond=0)
            and (gap_open is None or context["observed_at"] >= gap_open)
            and context.get("observed_hours", 0) >= 100
            and context.get("slope_direction") == ("long" if sign == 1 else "short")
        ):
            return "missing_completed_h1_slope"
        return None

    def shape_reason(bar, sign, atr):
        body = sign * (exact(bar.close) - exact(bar.open))
        location = (
            exact(bar.close) - exact(bar.low) if sign == 1 else exact(bar.high) - exact(bar.close)
        )
        width = exact(bar.high) - exact(bar.low)
        if body <= 0 or body < Decimal(".25") * exact(atr):
            return "weak_recovery_body"
        if width <= 0 or location < Decimal(".75") * width:
            return "poor_recovery_close_location"
        return None

    def signal(state, i):
        bar, sweep = bars[i], state["pending"]
        sign, atr, evidence = sweep["sign"], sweep["atr"], state["range"]
        leg = bars[sweep["index"] : i + 1]
        level = evidence["low_level" if sign == 1 else "high_level"]
        low = min(level["price"], *(b.low for b in leg))
        high = max(level["price"], *(b.high for b in leg))
        identity = stable_id("presession-range-reclaim-v1", rule, evidence["id"], bar.close_time)
        region = dict(
            id=stable_id("presession-reclaim-region-v1", identity),
            low=low,
            high=high,
            first_open=leg[0].open_time,
            known_at=bar.close_time,
        )
        event = dict(
            id=stable_id("presession-reclaim-structure-v1", evidence["id"], sign),
            kind="known_session_boundary_reclaim_and_observed_sweep_extreme",
            known_at=bar.close_time,
            broken=level.copy(),
            protected=dict(
                price=leg[0].low if sign == 1 else leg[0].high, formed_at=leg[0].close_time
            ),
        )
        stop = rounded(
            (low if sign == 1 else high) - sign * max(spec.tick_size, 0.25 * atr),
            spec.tick_size,
            sign == -1,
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
            sweep_time=leg[0].close_time,
            zone_low=low,
            zone_high=high,
            h1_status="aligned" if rule.h1_slope else "not_required",
            version="presession-range-reclaim-v1",
            details=dict(
                source_kind="presession_range_reclaim",
                execution_rule=rule,
                target_r=2.25,
                atr_inversion=atr,
                region_buffer_atr=0.25,
                presession_range=evidence.copy(),
                sweep=dict(
                    known_at=leg[0].close_time,
                    low=leg[0].low,
                    high=leg[0].high,
                    level=level["price"],
                    boundary=level.copy(),
                ),
                h1_structure=context.copy() if rule.h1_slope else {},
                m5_structure=event,
                campaign_evidence=dict(id=evidence["id"], known_at=bar.close_time),
                campaign_region=region.copy(),
                stop_regions=dict(regional=region),
                regional_evidence=dict(
                    components=[dict(name="full_sweep_confirmation_leg", **region)],
                    original_atr=atr,
                    buffer_atr=0.25,
                ),
                confirmation_evidence=dict(
                    sweep_index=sweep["index"], confirmation_index=i, held=rule.hold
                ),
            ),
        )
        s.details["execution_priority"] = physical_priority(s, "presession_range_reclaim")
        setups.append(s)
        state.update(phase="consumed", pending=None)
        record(bar, "completed_presession_reclaim", setup_id=identity, range_id=evidence["id"])

    for i, bar in enumerate(bars):
        gap = bool(i and bars[i - 1].close_time != bar.open_time)
        if gap:
            ranges.clear()
            gap_open = bar.open_time
        while pointer < len(contexts) and clocks[pointer] <= bar.close_time:
            context = contexts[pointer]
            pointer += 1
        atr = float(sum(ranges) / 14) if len(ranges) == 14 else None
        previous = bars[i - 1].close if i and not gap else bar.open
        high, low, close = map(exact, (bar.high, bar.low, bar.close))
        ranges.append(max(high - low, abs(high - exact(previous)), abs(low - exact(previous))))
        for old in states.values():
            if old["phase"] == "pending" and bar.open_time >= old["range"]["window_end"]:
                record(bar, "presession_window_expired", window_start=old["range"]["window_start"])
                old.update(phase="consumed", pending=None)
        local = bar.open_time.astimezone(NY)
        if local.weekday() >= 5:
            continue
        minute = local.hour * 60 + local.minute
        window = next((w for w in WINDOWS if w <= minute < w + 90), None)
        if window is None:
            continue
        start = local.replace(
            hour=window // 60, minute=window % 60, second=0, microsecond=0
        ).astimezone(UTC)
        key = (local.date(), window)
        state = states.get(key)
        if state is None:
            state = dict(phase="consumed", pending=None, range=None)
            # Only the latest chronological window can remain actionable.
            states.clear()
            states[key] = state
            prior = bars[max(0, i - 12) : i]
            complete = (
                len(prior) == 12
                and bar.open_time == start
                and prior[0].open_time == start - timedelta(hours=1)
                and prior[-1].close_time == start
                and all(a.close_time == b.open_time for a, b in zip(prior, prior[1:], strict=False))
            )
            if not complete:
                record(bar, "incomplete_presession_reference", window_start=start)
                continue
            if rule.cash_only and window == 180:
                record(bar, "excluded_non_cash_window", window_start=start)
                continue
            lo, hi = min(prior, key=lambda b: b.low), max(prior, key=lambda b: b.high)
            evidence = dict(
                id=stable_id("presession-observed-range-v1", start),
                first_open=prior[0].open_time,
                known_at=start,
                window_start=start,
                window_end=start + timedelta(minutes=90),
                low=lo.low,
                high=hi.high,
                low_level=dict(price=lo.low, formed_at=lo.close_time, known_at=start),
                high_level=dict(price=hi.high, formed_at=hi.close_time, known_at=start),
            )
            state.update(phase="ready", range=evidence)
            record(bar, "known_presession_reference", reference=evidence.copy())
        if state["phase"] == "consumed":
            continue
        if gap or bar.close_time > state["range"]["window_end"]:
            state.update(phase="consumed", pending=None)
            record(bar, "intrawindow_gap_or_expired", window_start=start)
            continue
        if state["phase"] == "pending":
            e = state["pending"]
            sign = e["sign"]
            level = state["range"]["low" if sign == 1 else "high"]
            first = bars[e["index"]]
            reason = (
                "failed_exact_next_hold"
                if i != e["index"] + 1
                or sign * (close - exact(level)) < tick
                or sign * (close - exact(first.low if sign == 1 else first.high)) < 0
                or sign * (close - exact(first.high if sign == 1 else first.low)) < tick
                else shape_reason(bar, sign, e["atr"]) or source_reason(bar, sign)
            )
            if reason:
                state.update(phase="consumed", pending=None)
                record(bar, reason, window_start=start)
            else:
                signal(state, i)
            continue
        evidence = state["range"]
        hit_low = exact(evidence["low"]) - low >= tick
        hit_high = high - exact(evidence["high"]) >= tick
        if not hit_low and not hit_high:
            continue
        state["phase"] = "consumed"
        sign = 1 if hit_low else -1
        level = evidence["low" if sign == 1 else "high"]
        reason = (
            "two_sided_range_penetration"
            if hit_low and hit_high
            else "atr_not_warmed"
            if atr is None
            else "failed_boundary_reclaim"
            if sign * (close - exact(level)) < tick
            else "close_outside_reference"
            if not exact(evidence["low"]) <= close <= exact(evidence["high"])
            else shape_reason(bar, sign, atr) or source_reason(bar, sign)
        )
        if reason:
            record(bar, reason, window_start=start)
            continue
        state["pending"] = dict(sign=sign, atr=atr, index=i)
        if rule.hold:
            state["phase"] = "pending"
            record(bar, "first_reclaim_wait_exact_hold", window_start=start)
        else:
            signal(state, i)
    return dict(setups=setups, decisions=decisions)
