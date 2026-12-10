"""Direct completed M15 displacement-FVG formation source; permanent 2.25R."""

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
class FormationRule:
    h1: str = "none"
    cash_only: bool = False

    def __post_init__(self):
        if (
            self.h1 not in ("none", "slope", "dual")
            or type(self.cash_only) is not bool
            or self.cash_only
            and self.h1 != "none"
        ):
            raise ValueError("declared exclusive M15 FVG formation policy required")

    @property
    def target_r(self):
        return 2.25


def scan(bars, h1_contexts, spec, rule, *, m15=None):
    _validate(bars, "M5", spec.symbol)
    higher = timeline(aggregate(bars, spec), spec) if m15 is None else m15
    hclocks = [h["observed_at"] for h in h1_contexts]
    mclocks = [m["observed_at"] for m in higher["context_events"]]
    if hclocks != sorted(set(hclocks)) or mclocks != sorted(set(mclocks)):
        raise ValueError("ordered unique completed context observations required")
    by_close = defaultdict(list)
    for d in higher["decisions"]:
        if d["reason"] == "completed_m15_fvg_qualified":
            by_close[d["known_at"]].append(d["formation"])
    opens = [b.open_time for b in bars]
    ranges = deque(maxlen=14)
    seen, setups, decisions = set(), [], []
    segment, gap_open = 0, None

    def exact(value):
        return Decimal(str(value))

    def record(bar, reason, **fields):
        decisions.append(dict(known_at=bar.close_time, reason=reason, **deepcopy(fields)))

    def token(formation, quarter, side):
        left = bisect_left(opens, quarter["open_time"])
        triple = bars[left : left + 3]
        if tuple(b.open_time for b in triple) != tuple(quarter["source_opens"]):
            raise ValueError("actual original M15 gap source triple required")
        physical = next(b for b in triple if getattr(b, side) == quarter[side])
        return dict(
            id=stable_id(
                "m15-fvg-formation-extremum-v1", formation["id"], side, physical.close_time
            ),
            side=side,
            price=quarter[side],
            formed_at=physical.close_time,
            known_at=quarter["close_time"],
            source_open=physical.open_time,
            source_kind="observed_gap_extremum",
        )

    for i, bar in enumerate(bars):
        if i and bars[i - 1].close_time != bar.open_time:
            segment, gap_open = i, bar.open_time
            ranges.clear()
            record(bar, "m5_gap_reset")
        atr = sum(ranges) / 14 if len(ranges) == 14 else None
        clock = bar.close_time
        for formation in by_close.get(clock, []):
            if formation["id"] in seen:
                continue
            seen.add(formation["id"])
            hi = bisect_right(hclocks, clock) - 1
            h = h1_contexts[hi] if hi >= 0 else None
            older, _, newest = formation["formation_bars"]
            aligned = bool(
                h
                and h.get(rule.h1 + "_direction") == formation["direction"]
                and h.get("observed_hours", 0) >= 100
                and h["observed_at"] >= clock.replace(minute=0, second=0, microsecond=0)
                and (gap_open is None or h["observed_at"] >= gap_open)
            )
            reason = (
                "missing_original_m5_atr"
                if atr is None
                else (
                    "outside_cash_formation_window"
                    if rule.cash_only and not cash_clock(newest["open_time"])
                    else (
                        "missing_completed_h1_formation"
                        if rule.h1 != "none" and not aligned
                        else None
                    )
                )
            )
            if reason:
                record(bar, reason, formation_id=formation["id"])
                continue
            left = bisect_left(opens, older["open_time"])
            leg = bars[left : i + 1]
            if left < segment or len(leg) != 9 or leg[0].open_time != older["open_time"]:
                raise ValueError("actual contiguous three-M15 nine-M5 formation leg required")
            sign = 1 if formation["direction"] == "long" else -1
            old_side, new_side = ("high", "low") if sign == 1 else ("low", "high")
            event = dict(
                id=stable_id("m15-fvg-formation-structure-v1", formation["id"]),
                timeframe="M15",
                kind="completed_m15_displacement_fvg",
                known_at=clock,
                broken=token(formation, older, old_side),
                protected=token(formation, newest, new_side),
            )
            identity = stable_id("m15-fvg-formation-entry-source-v1", rule, formation["id"], clock)
            rl = min(*(b.low for b in leg), formation["low"])
            rh = max(*(b.high for b in leg), formation["high"])
            region = dict(
                id=stable_id("m15-fvg-formation-entry-region-v1", identity),
                low=rl,
                high=rh,
                first_open=leg[0].open_time,
                known_at=clock,
            )
            stop = rounded(
                (rl if sign == 1 else rh) - sign * max(spec.tick_size, 0.25 * float(atr)),
                spec.tick_size,
                sign == -1,
            )
            source = Setup(
                identity,
                spec.symbol,
                formation["direction"],
                clock,
                bar.close,
                stop,
                target(bar.close, stop, 2.25, spec.tick_size, sign),
                2.25,
                zone_low=formation["low"],
                zone_high=formation["high"],
                h1_status="direct_completed_m15_fvg_formation",
                version="m15-fvg-formation-entry-source-v1",
                details=dict(
                    source_kind="m15_fvg_formation_entry",
                    execution_rule=rule,
                    target_r=2.25,
                    atr_inversion=float(atr),
                    atr_known_at=clock,
                    region_buffer_atr=0.25,
                    m15_fvg=deepcopy(formation),
                    m5_structure=event,
                    h1_structure=deepcopy(h) if rule.h1 != "none" else {},
                    campaign_evidence=dict(id=formation["id"], known_at=clock),
                    campaign_region=region.copy(),
                    stop_regions=dict(regional=region),
                    regional_evidence=dict(
                        components=[dict(name="full_m15_fvg_formation_leg", **region)],
                        original_atr=float(atr),
                        buffer_atr=0.25,
                    ),
                ),
            )
            source.details["execution_priority"] = physical_priority(
                source, "m15_fvg_formation_entry"
            )
            setups.append(source)
            record(
                bar,
                "completed_direct_m15_fvg_formation",
                setup_id=identity,
                formation_id=formation["id"],
            )
        previous = bars[i - 1].close if i > segment else bar.open
        high, low, prior = (exact(v) for v in (bar.high, bar.low, previous))
        ranges.append(max(high - low, abs(high - prior), abs(low - prior)))
    return dict(setups=setups, decisions=decisions, m15_context=higher)
