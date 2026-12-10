"""Fixed observed NY-clock session range research."""

from collections import deque
from dataclasses import dataclass
from datetime import UTC, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from indicators.domain import Setup, stable_id
from indicators.h1_session_continuity import _validate
from indicators.recent_input_quality import physical_priority

NY = ZoneInfo("America/New_York")
WINDOWS = (180, 570, 840)


@dataclass(frozen=True)
class RangeRule:
    entry: str = "break"
    trend_filter: bool = False

    def __post_init__(self):
        if self.entry not in ("break", "retest", "fade") or type(self.trend_filter) is not bool:
            raise ValueError("declared range rule required")
        if self.trend_filter and self.entry != "break":
            raise ValueError("only declared break trend filter")


def scan(bars, contexts, spec, rule):
    _validate(bars, "M5", spec.symbol)
    clocks = [c["observed_at"] for c in contexts]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique completed H1 context required")
    ranges = deque(maxlen=14)
    pointer, context = 0, None
    states, observed_days = {}, set()
    setups, decisions = [], []

    def record(clock, stage, reason, allowed=False, **evidence):
        decisions.append(
            dict(known_at=clock, stage=stage, reason=reason, allowed=allowed, **evidence)
        )

    def beyond(value, level, sign):
        return sign * (Decimal(str(value)) - Decimal(str(level))) >= Decimal(str(spec.tick_size))

    def signal(state, direction, index, atr):
        bar = bars[index]
        sign = 1 if direction == "long" else -1
        evidence = state["range"]
        leg = bars[state["first"] : index + 1]
        low, high = min(b.low for b in leg), max(b.high for b in leg)
        event = dict(
            id=stable_id("completed-session-range-structure-v1", evidence["id"], direction),
            kind="completed_session_range_break_or_rejection",
            direction=direction,
            known_at=bar.close_time,
            broken=evidence["high_level" if sign == 1 else "low_level"].copy(),
            protected=evidence["low_level" if sign == 1 else "high_level"].copy(),
            atr=atr,
        )
        identity = stable_id(
            "opening-range-signal-v1", rule, evidence["id"], direction, bar.close_time
        )
        region = dict(
            id=stable_id("opening-range-region-v1", identity),
            low=low,
            high=high,
            first_open=evidence["start"],
            known_at=bar.close_time,
        )
        stop = (low if sign == 1 else high) - sign * max(spec.tick_size, 0.25 * atr)
        setup = Setup(
            identity,
            spec.symbol,
            direction,
            bar.close_time,
            bar.close,
            stop,
            bar.close + sign * 2.25 * abs(bar.close - stop),
            2.25,
            mss_time=bar.close_time,
            h1_status="trend_aligned" if rule.trend_filter else "not_used",
            version="opening-range-v1",
            details=dict(
                source_kind="opening_range",
                opening_range=evidence.copy(),
                range_rule=rule,
                atr_inversion=atr,
                region_buffer_atr=0.25,
                sweep=None,
                h1_structure=context.copy() if rule.trend_filter else {},
                m5_structure=event,
                campaign_evidence=dict(id=evidence["id"], known_at=bar.close_time),
                campaign_region=region.copy(),
                stop_regions=dict(regional=region),
                regional_evidence=dict(
                    components=[dict(name="whole_session_range_leg", **region)],
                    original_atr=atr,
                    buffer_atr=0.25,
                ),
            ),
        )
        setup.details["execution_priority"] = physical_priority(setup, "opening_range")
        setups.append(setup)
        state["phase"] = "consumed"
        record(
            bar.close_time,
            "entry",
            "completed_session_range_confirmation",
            True,
            setup_id=identity,
            range_id=evidence["id"],
        )

    for i, bar in enumerate(bars):
        gap = bool(i and bars[i - 1].close_time != bar.open_time)
        if gap:
            ranges.clear()
        atr = sum(ranges) / 14 if len(ranges) == 14 else None
        previous = bars[i - 1].close if i and not gap else bar.open
        ranges.append(max(bar.high - bar.low, abs(bar.high - previous), abs(bar.low - previous)))
        while pointer < len(contexts) and contexts[pointer]["observed_at"] <= bar.close_time:
            context = contexts[pointer]
            pointer += 1
        local = bar.open_time.astimezone(NY)
        if local.weekday() >= 5:
            continue
        observed_days.add(local.date())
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
            state = dict(phase="collecting", start=start, first=i, indices=[])
            states[key] = state
            if bar.open_time != start:
                state["phase"] = "consumed"
                record(
                    bar.close_time, "range", "incomplete_or_gapped_session_range", range_start=start
                )
        if state["phase"] == "consumed":
            continue
        if gap and i != state["first"]:
            state["phase"] = "consumed"
            record(
                bar.close_time, "cancelled", "incomplete_or_gapped_session_range", range_start=start
            )
            continue
        if state["phase"] == "collecting":
            state["indices"].append(i)
            if bar.close_time == start + timedelta(minutes=15) and len(state["indices"]) == 3:
                opening = [bars[n] for n in state["indices"]]
                high_bar = max(opening, key=lambda b: b.high)
                low_bar = min(opening, key=lambda b: b.low)
                evidence = dict(
                    id=stable_id("fixed-session-range-v1", start),
                    start=start,
                    known_at=bar.close_time,
                    low=low_bar.low,
                    high=high_bar.high,
                    low_level=dict(
                        price=low_bar.low, formed_at=low_bar.close_time, known_at=bar.close_time
                    ),
                    high_level=dict(
                        price=high_bar.high, formed_at=high_bar.close_time, known_at=bar.close_time
                    ),
                )
                state.update(phase="ready", range=evidence)
                record(
                    bar.close_time,
                    "range",
                    "observed_complete_session_range",
                    True,
                    range=evidence.copy(),
                )
            elif bar.close_time >= start + timedelta(minutes=15):
                state["phase"] = "consumed"
                record(
                    bar.close_time, "range", "incomplete_or_gapped_session_range", range_start=start
                )
            continue
        if bar.close_time >= start + timedelta(minutes=90):
            state["phase"] = "consumed"
            record(bar.close_time, "cancelled", "session_entry_window_expired", range_start=start)
            continue
        evidence = state["range"]
        if state["phase"] == "pending":
            sign = state["sign"]
            level = evidence["high" if sign == 1 else "low"]
            if sign * (bar.close - level) < 0 or i - state["break_index"] > 6:
                state["phase"] = "consumed"
                record(
                    bar.close_time,
                    "cancelled",
                    "retest_invalidated_or_expired",
                    range_id=evidence["id"],
                )
                continue
            adverse = bar.low if sign == 1 else bar.high
            if (
                sign * (adverse - level) <= 0
                and beyond(bar.close, level, sign)
                and sign * (bar.close - bar.open) > 0
            ):
                signal(state, "long" if sign == 1 else "short", i, state["break_atr"])
            else:
                record(
                    bar.close_time,
                    "confirmation",
                    "waiting_fixed_range_retest",
                    range_id=evidence["id"],
                )
                if i - state["break_index"] == 6:
                    state["phase"] = "consumed"
            continue
        if atr is None:
            record(bar.close_time, "formation", "atr_warmup", range_id=evidence["id"])
            continue
        if rule.entry == "fade":
            swept_high = beyond(bar.high, evidence["high"], 1)
            swept_low = beyond(bar.low, evidence["low"], -1)
            if swept_high and swept_low:
                state["phase"] = "consumed"
                record(
                    bar.close_time,
                    "formation",
                    "ambiguous_two_sided_sweep",
                    range_id=evidence["id"],
                )
                continue
            sign = -1 if swept_high else 1 if swept_low else 0
            edge = evidence["high" if sign == -1 else "low"]
            if (
                sign
                and evidence["low"] <= bar.close <= evidence["high"]
                and beyond(bar.close, edge, sign)
                and sign * (bar.close - bar.open) >= 0.25 * atr
            ):
                signal(state, "long" if sign == 1 else "short", i, atr)
            continue
        sign = (
            1
            if beyond(bar.close, evidence["high"], 1)
            else -1
            if beyond(bar.close, evidence["low"], -1)
            else 0
        )
        if (
            not sign
            or sign * (bar.close - bar.open) < 0.5 * atr
            or sign * (bar.close - bar.open) <= 0
        ):
            continue
        direction = "long" if sign == 1 else "short"
        if rule.trend_filter and not (
            context
            and context["slope_direction"] == direction
            and context["observed_at"] >= bar.close_time.replace(minute=0, second=0, microsecond=0)
        ):
            state["phase"] = "consumed"
            record(
                bar.close_time,
                "formation",
                "first_break_missing_completed_h1_trend",
                range_id=evidence["id"],
            )
        elif rule.entry == "retest":
            state.update(phase="pending", sign=sign, break_index=i, break_atr=atr)
            record(
                bar.close_time,
                "formation",
                "first_break_waiting_retest",
                True,
                range_id=evidence["id"],
            )
        else:
            signal(state, direction, i, atr)
    # Absent windows on observed weekdays are explicit capacity/quality evidence.
    for day in sorted(observed_days):
        for window in WINDOWS:
            if (day, window) not in states:
                from datetime import datetime

                anchor = datetime(
                    day.year, day.month, day.day, window // 60, window % 60, tzinfo=NY
                ).astimezone(UTC)
                # Never append future decisions beyond this source prefix.
                if bars and anchor + timedelta(minutes=90) <= bars[-1].close_time:
                    record(
                        anchor + timedelta(minutes=90),
                        "range",
                        "no_observed_session_window",
                        range_start=anchor,
                    )
    decisions.sort(key=lambda d: d["known_at"])
    return dict(setups=setups, decisions=decisions)
