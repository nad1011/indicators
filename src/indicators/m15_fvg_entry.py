"""Direct completed first M15 FVG respect with physical gap-extremum tokens."""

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
class FVGRule:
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
    quarter_by_close = {q.close_time: q for q in quarters}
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
    frozen, seen, setups, decisions = {}, set(), [], []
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
            "outside_cash_respect_window"
            if rule.cash_only and not cash_clock(respect["open_time"])
            else ("missing_completed_h1_respect" if rule.h1_slope and not aligned else None)
        )
        if reason:
            record(bar, reason, formation_id=formation["id"])
            return
        older, _, newest = formation["formation_bars"]
        left = bisect_left(opens, older["open_time"])
        leg = bars[left : i + 1]
        if left < segment or not leg or leg[0].open_time != older["open_time"]:
            raise ValueError("actual contiguous full formation-to-respect leg required")
        sign = 1 if direction == "long" else -1
        old_side, new_side = ("high", "low") if sign == 1 else ("low", "high")
        old_token = token(formation, older, old_side, older[old_side])
        new_token = token(formation, newest, new_side, newest[new_side])
        event = dict(
            id=stable_id("m15-fvg-entry-structure-v1", formation["id"]),
            timeframe="M15",
            kind="first_respected_m15_fvg",
            known_at=formation["formation_known_at"],
            broken=old_token,
            protected=new_token,
        )
        identity = stable_id("m15-fvg-entry-source-v1", rule, formation["id"], clock)
        rl = min(*(b.low for b in leg), formation["low"])
        rh = max(*(b.high for b in leg), formation["high"])
        region = dict(
            id=stable_id("m15-fvg-entry-region-v1", identity),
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
            h1_status="direct_first_m15_fvg_respect",
            version="m15-fvg-entry-source-v1",
            details=dict(
                source_kind="m15_fvg_entry",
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
                    components=[dict(name="full_m15_fvg_formation_respect_leg", **region)],
                    original_atr=float(atr),
                    buffer_atr=0.25,
                ),
            ),
        )
        source.details["execution_priority"] = physical_priority(source, "m15_fvg_entry")
        setups.append(source)
        record(
            bar, "completed_direct_m15_fvg_entry", setup_id=identity, formation_id=formation["id"]
        )

    for i, bar in enumerate(bars):
        if i and bars[i - 1].close_time != bar.open_time:
            record(
                bar, "m5_gap_cancel", formation_id=pending["formation"]["id"] if pending else None
            )
            pending, segment, gap_open = None, i, bar.open_time
            frozen.clear()
            ranges.clear()
        atr = sum(ranges) / 14 if len(ranges) == 14 else None
        if pending:
            sign = 1 if pending["formation"]["direction"] == "long" else -1
            adverse = exact(bar.low if sign == 1 else bar.high)
            extreme = exact(pending["respect"]["low" if sign == 1 else "high"])
            penetrated = sign * (adverse - extreme) <= -tick
            held = (
                sign * (exact(bar.close) - exact(pending["formation"]["near_edge"])) >= tick
                and sign * (exact(bar.close) - exact(bar.open)) > 0
            )
            if penetrated:
                record(
                    bar, "hold_respect_extreme_penetrated", formation_id=pending["formation"]["id"]
                )
            elif held:
                emit(pending, bar, i)
            else:
                record(bar, "failed_exact_next_hold", formation_id=pending["formation"]["id"])
            pending = None
        for d in by_close.get(bar.close_time, []):
            if d["reason"] == "completed_m15_fvg_qualified":
                formation = d["formation"]
                frozen[formation["id"]] = dict(formation=deepcopy(formation), atr=atr)
                record(
                    bar,
                    "frozen_original_m5_atr",
                    formation_id=formation["id"],
                    atr=float(atr) if atr is not None else None,
                )
            elif d["reason"] == "first_touch_respected":
                formation = d["pending"]
                if formation["id"] in seen:
                    continue
                seen.add(formation["id"])
                episode = frozen.get(formation["id"])
                if episode is None or episode["atr"] is None:
                    record(bar, "missing_original_m5_atr", formation_id=formation["id"])
                    continue
                # First respect may precede an opposite formation at the same close;
                # use actual aggregated prices, not the post-formation active state.
                quarter = quarter_by_close[bar.close_time]
                respect = dict(
                    open_time=quarter.open_time,
                    close_time=bar.close_time,
                    open=quarter.open,
                    high=quarter.high,
                    low=quarter.low,
                    close=quarter.close,
                    source_opens=quarter.source_opens,
                )
                episode = episode | dict(respect=respect)
                if rule.hold:
                    pending = episode
                    record(bar, "armed_exact_next_hold", formation_id=formation["id"])
                else:
                    emit(episode, bar, i)
        previous = bars[i - 1].close if i > segment else bar.open
        high, low, prior = (exact(v) for v in (bar.high, bar.low, previous))
        ranges.append(max(high - low, abs(high - prior), abs(low - prior)))
    return dict(setups=setups, decisions=decisions, m15_context=higher)
