"""First completed M5 touch rejection of a known displacement-created M15 FVG."""

from bisect import bisect_left, bisect_right
from collections import defaultdict, deque
from copy import deepcopy
from dataclasses import dataclass
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_m5_management import rounded, target
from indicators.h1_session_continuity import _validate
from indicators.m15_fvg_context import aggregate, timeline
from indicators.recent_input_quality import physical_priority
from indicators.value_reversion import cash_clock


@dataclass(frozen=True)
class TouchRule:
    hold: bool = False
    h1_slope: bool = False
    cash_only: bool = False

    def __post_init__(self):
        values = (self.hold, self.h1_slope, self.cash_only)
        if any(type(v) is not bool for v in values) or sum(values) > 1:
            raise ValueError("declared exclusive boolean FVG entry policy required")

    @property
    def target_r(self):
        return 2.25


def scan(bars, h1_contexts, spec, rule, *, m15=None):
    _validate(bars, "M5", spec.symbol)
    quarters = aggregate(bars, spec)
    higher = timeline(quarters, spec) if m15 is None else m15
    hclocks = [h["observed_at"] for h in h1_contexts]
    mclocks = [m["observed_at"] for m in higher["context_events"]]
    if hclocks != sorted(set(hclocks)) or mclocks != sorted(set(mclocks)):
        raise ValueError("ordered unique completed context observations required")
    by_close = defaultdict(list)
    for decision in higher["decisions"]:
        by_close[decision["known_at"]].append(decision)
    opens = [b.open_time for b in bars]
    ranges = deque(maxlen=14)
    seen, setups, decisions = set(), [], []
    pending, segment, gap_open = None, 0, None
    tick = Decimal(str(spec.tick_size))

    def exact(value):
        return Decimal(str(value))

    def record(bar, reason, **fields):
        decisions.append(dict(known_at=bar.close_time, reason=reason, **deepcopy(fields)))

    def token(formation, quarter, side, price):
        left = bisect_left(opens, quarter["open_time"])
        triple = bars[left : left + 3]
        if not triple or tuple(b.open_time for b in triple) != tuple(quarter["source_opens"]):
            raise ValueError("actual original M15 gap source triple required")
        physical = next(b for b in triple if getattr(b, side) == price)
        return dict(
            id=stable_id(
                "m15-fvg-physical-extremum-v1", formation["id"], side, physical.close_time
            ),
            side=side,
            price=price,
            formed_at=physical.close_time,
            known_at=quarter["close_time"],
            source_open=physical.open_time,
            source_kind="observed_gap_extremum",
        )

    def emit(episode, bar, i):
        formation, respect = episode["formation"], episode["respect"]
        clock, direction = bar.close_time, formation["direction"]
        hi = bisect_right(hclocks, clock) - 1
        h = h1_contexts[hi] if hi >= 0 else None
        aligned = bool(
            h
            and h.get("slope_direction") == direction
            and h.get("observed_hours", 0) >= 100
            and h["observed_at"] >= clock.replace(minute=0, second=0, microsecond=0)
            and (gap_open is None or h["observed_at"] >= gap_open)
        )
        reason = (
            "outside_cash_touch_window"
            if rule.cash_only and not cash_clock(respect["open_time"])
            else ("missing_completed_h1_touch" if rule.h1_slope and not aligned else None)
        )
        if reason:
            record(bar, reason, formation_id=formation["id"])
            return
        older, _, newest = formation["formation_bars"]
        left = bisect_left(opens, older["open_time"])
        leg = bars[left : i + 1]
        if left < segment or not leg or leg[0].open_time != older["open_time"]:
            raise ValueError("actual contiguous full formation-to-M5-touch leg required")
        sign = 1 if direction == "long" else -1
        old_side, new_side = ("high", "low") if sign == 1 else ("low", "high")
        old_token = token(formation, older, old_side, older[old_side])
        new_token = token(formation, newest, new_side, newest[new_side])
        event = dict(
            id=stable_id("m15-fvg-m5-touch-structure-v1", formation["id"]),
            timeframe="M15",
            kind="first_m5_retest_of_m15_fvg",
            known_at=formation["formation_known_at"],
            broken=old_token,
            protected=new_token,
        )
        identity = stable_id("m15-fvg-m5-touch-source-v1", rule, formation["id"], clock)
        rl = min(*(b.low for b in leg), formation["low"])
        rh = max(*(b.high for b in leg), formation["high"])
        region = dict(
            id=stable_id("m15-fvg-m5-touch-region-v1", identity),
            low=rl,
            high=rh,
            first_open=leg[0].open_time,
            known_at=clock,
        )
        atr = episode["atr"]
        stop = rounded(
            (rl if sign == 1 else rh) - sign * max(spec.tick_size, 0.25 * float(atr)),
            spec.tick_size,
            sign == -1,
        )
        source = Setup(
            identity,
            spec.symbol,
            direction,
            clock,
            bar.close,
            stop,
            target(bar.close, stop, 2.25, spec.tick_size, sign),
            2.25,
            zone_low=formation["low"],
            zone_high=formation["high"],
            h1_status="first_m5_retest_of_m15_fvg",
            version="m15-fvg-m5-touch-source-v1",
            details=dict(
                source_kind="m15_fvg_m5_touch",
                execution_rule=rule,
                target_r=2.25,
                atr_inversion=float(atr),
                atr_known_at=formation["formation_known_at"],
                region_buffer_atr=0.25,
                m15_fvg=deepcopy(formation),
                respect_bar=deepcopy(respect),
                hold_required=rule.hold,
                m5_structure=event,
                h1_structure=deepcopy(h) if rule.h1_slope else {},
                campaign_evidence=dict(
                    id=formation["id"], known_at=formation["formation_known_at"]
                ),
                campaign_region=region.copy(),
                stop_regions=dict(regional=region),
                regional_evidence=dict(
                    components=[dict(name="full_m15_fvg_formation_m5_touch_leg", **region)],
                    original_atr=float(atr),
                    buffer_atr=0.25,
                ),
            ),
        )
        source.details["execution_priority"] = physical_priority(source, "m15_fvg_m5_touch")
        setups.append(source)
        record(
            bar,
            "completed_direct_m15_fvg_m5_touch",
            setup_id=identity,
            formation_id=formation["id"],
        )

    for i, bar in enumerate(bars):
        if i and bars[i - 1].close_time != bar.open_time:
            record(
                bar, "m5_gap_cancel", formation_id=pending["formation"]["id"] if pending else None
            )
            pending, segment, gap_open = None, i, bar.open_time
            ranges.clear()
        atr = sum(ranges) / 14 if len(ranges) == 14 else None
        if pending:
            formation = pending["formation"]
            sign = 1 if formation["direction"] == "long" else -1
            far_broken = sign * (exact(bar.close) - exact(formation["far_edge"])) < 0
            if far_broken:
                record(bar, "m5_far_close_broken", formation_id=formation["id"])
                pending = None
            elif "respect" in pending:
                extreme = exact(pending["respect"]["low" if sign == 1 else "high"])
                adverse = exact(bar.low if sign == 1 else bar.high)
                held = (
                    sign * (exact(bar.close) - exact(formation["near_edge"])) >= tick
                    and sign * (exact(bar.close) - exact(bar.open)) > 0
                )
                if sign * (adverse - extreme) <= -tick:
                    record(bar, "hold_touch_extreme_penetrated", formation_id=formation["id"])
                elif held:
                    emit(pending, bar, i)
                else:
                    record(bar, "failed_exact_next_hold", formation_id=formation["id"])
                pending = None
            elif (bar.close_time - formation["formation_known_at"]).total_seconds() > 10800:
                record(bar, "first_touch_deadline_expired", formation_id=formation["id"])
                pending = None
            else:
                adverse = exact(bar.low if sign == 1 else bar.high)
                near = exact(formation["near_edge"])
                if sign * (adverse - near) <= 0:
                    body = sign * (exact(bar.close) - exact(bar.open))
                    midpoint = (exact(bar.high) + exact(bar.low)) / 2
                    qualifies = (
                        body > 0
                        and body >= Decimal(".25") * pending["atr"]
                        and sign * (exact(bar.close) - near) >= tick
                        and sign * (exact(bar.close) - midpoint) >= 0
                    )
                    if not qualifies:
                        record(bar, "weak_first_m5_touch", formation_id=formation["id"])
                        pending = None
                    else:
                        respect = dict(
                            open_time=bar.open_time,
                            close_time=bar.close_time,
                            open=bar.open,
                            high=bar.high,
                            low=bar.low,
                            close=bar.close,
                            source_opens=(bar.open_time,),
                        )
                        episode = pending | dict(respect=respect)
                        pending = None
                        if rule.hold:
                            pending = episode
                            record(bar, "armed_exact_next_hold", formation_id=formation["id"])
                        else:
                            emit(episode, bar, i)
        for d in by_close.get(bar.close_time, []):
            if d["reason"] != "completed_m15_fvg_qualified":
                continue
            formation = d["formation"]
            if formation["id"] in seen:
                continue
            seen.add(formation["id"])
            if pending:
                record(
                    bar,
                    "new_fvg_replaces_attempt",
                    formation_id=pending["formation"]["id"],
                    newest_id=formation["id"],
                )
            pending = None
            if atr is None:
                record(bar, "missing_original_m5_atr", formation_id=formation["id"])
            else:
                pending = dict(formation=deepcopy(formation), atr=atr)
                record(bar, "armed_completed_m15_fvg", formation_id=formation["id"], atr=float(atr))
        previous = bars[i - 1].close if i > segment else bar.open
        high, low, prior = (exact(v) for v in (bar.high, bar.low, previous))
        ranges.append(max(high - low, abs(high - prior), abs(low - prior)))
    return dict(setups=setups, decisions=decisions, m15_context=higher)
