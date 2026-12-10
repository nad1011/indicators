"""Causal opposing-FVG intersection research."""

from collections import deque
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_session_continuity import _validate
from indicators.ict_sweep_fvg import beyond


@dataclass(frozen=True)
class BPRRule:
    depth: str
    require_sweep: bool

    def __post_init__(self):
        if self.depth not in ("near", "midpoint") or type(self.require_sweep) is not bool:
            raise ValueError("declared BPR depth and sweep policy required")


def scan(bars, contexts, spec, *, depth, require_sweep):
    rule = BPRRule(depth, require_sweep)
    _validate(bars, "M5", spec.symbol)
    times = [c["observed_at"] for c in contexts]
    if times != sorted(set(times)):
        raise ValueError("ordered unique H1 contexts required")
    ranges, atrs = deque(maxlen=14), []
    gaps, zones, sweeps, setups, decisions = [], [], [], [], []
    pointer, context, segment = 0, None, 0

    def aligned(direction, clock):
        return bool(
            context
            and context["direction"] == direction
            and context["structure_known_at"] is not None
            and context["observed_at"] >= clock.replace(minute=0, second=0, microsecond=0)
            and timedelta() <= clock - context["structure_known_at"] <= timedelta(hours=24)
        )

    def record(bar, stage, allowed, reason, **evidence):
        decisions.append(
            dict(stage=stage, known_at=bar.close_time, allowed=allowed, reason=reason, **evidence)
        )

    for i, bar in enumerate(bars):
        if i and bars[i - 1].close_time != bar.open_time:
            for zone in zones:
                record(bar, "cancelled", False, "m5_gap", zone_id=zone["id"])
            gaps, zones, sweeps = [], [], []
            ranges.clear()
            segment = i
        while pointer < len(contexts) and contexts[pointer]["observed_at"] <= bar.close_time:
            context = contexts[pointer]
            pointer += 1
        atr = sum(ranges) / Decimal(14) if len(ranges) == 14 else None
        atrs.append(atr)
        previous = bars[i - 1].close if i > segment else bar.open
        high, low, previous = (Decimal(str(x)) for x in (bar.high, bar.low, previous))
        ranges.append(max(high - low, abs(high - previous), abs(low - previous)))
        gaps = [g for g in gaps if i - g["index"] <= 12]
        sweeps = [s for s in sweeps if i - s["index"] <= 12]
        hits = []
        if i - segment >= 6:
            prior = bars[i - 6 : i]
            for direction, sign, price in [
                ("long", 1, min(b.low for b in prior)),
                ("short", -1, max(b.high for b in prior)),
            ]:
                adverse = bar.low if sign == 1 else bar.high
                if beyond(adverse, price, spec.tick_size, -sign) and beyond(
                    bar.close, price, spec.tick_size, sign
                ):
                    hits.append(
                        dict(
                            direction=direction,
                            index=i,
                            known_at=bar.close_time,
                            low=bar.low,
                            high=bar.high,
                            level=dict(
                                id=stable_id("bpr-range6", bar.open_time, direction),
                                kind="prior_six_bar_extreme",
                                price=price,
                                known_at=bar.open_time,
                                range_first_open=prior[0].open_time,
                            ),
                        )
                    )
        ambiguous = len(hits) == 2
        if ambiguous:
            for zone in zones:
                record(bar, "cancelled", False, "ambiguous_two_sided_sweep", zone_id=zone["id"])
            zones.clear()
            sweeps.clear()
            record(bar, "sweep", False, "ambiguous_two_sided_sweep")
        else:
            for sweep in hits:
                sweeps.append(sweep)
                record(bar, "sweep", True, "completed_range_rejection", evidence=sweep)

        for zone in list(zones):
            sign = 1 if zone["direction"] == "long" else -1
            far = zone["low"] if sign == 1 else zone["high"]
            reason = (
                "h1_context_cancelled"
                if not aligned(zone["direction"], bar.close_time)
                else "retest_expired"
                if i - zone["index"] > 12
                else "bpr_far_edge_close_broken"
                if sign * (Decimal(str(bar.close)) - Decimal(str(far))) < 0
                else None
            )
            if reason:
                zones.remove(zone)
                record(bar, "cancelled", False, reason, zone_id=zone["id"])
                continue
            zone["sequence_low"] = min(zone["sequence_low"], bar.low)
            zone["sequence_high"] = max(zone["sequence_high"], bar.high)
            touch = Decimal(str(bar.low)) <= zone["entry_level"] <= Decimal(str(bar.high))
            if zone["touch_index"] is None and touch:
                zone["touch_index"] = i
            if (
                zone["touch_index"] is None
                or atr is None
                or sign * (Decimal(str(bar.close)) - Decimal(str(bar.open))) <= 0
                or not beyond(bar.close, float(zone["entry_level"]), spec.tick_size, sign)
                or sign * (Decimal(str(bar.close)) - Decimal(str(zone["formation_close"]))) >= 0
            ):
                continue
            eligible = [s for s in sweeps if s["direction"] == zone["direction"]]
            sweep = max(eligible, key=lambda s: s["index"]) if eligible else None
            if require_sweep and sweep is None:
                record(bar, "entry_filter", False, "missing_nearby_sweep", zone_id=zone["id"])
                continue
            zones.remove(zone)
            ident = stable_id("bpr-signal-v1", zone["id"], bar.close_time, rule)
            region = dict(
                id=stable_id("bpr-sequence-region-v1", zone["id"], bar.close_time),
                low=zone["sequence_low"],
                high=zone["sequence_high"],
                first_open=zone["newer"]["first_open"],
                known_at=bar.close_time,
            )
            stop = float(
                Decimal(str(region["low"] if sign == 1 else region["high"]))
                - sign * max(Decimal(str(spec.tick_size)), Decimal(".05") * atr)
            )
            pattern = dict(
                family="balanced_price_range",
                rule=rule,
                older=zone["older"],
                newer=zone["newer"],
                overlap=dict(
                    id=zone["id"], low=zone["low"], high=zone["high"], known_at=zone["known_at"]
                ),
                sweep=sweep,
                touch_known_at=bars[zone["touch_index"]].close_time,
                confirmation_known_at=bar.close_time,
                confirmation_prior_atr_exact=str(atr),
                reclaim_level=float(zone["entry_level"]),
                reclaim_level_exact=str(zone["entry_level"]),
                entry_type="completed_retest_then_next_open",
            )
            setups.append(
                Setup(
                    ident,
                    spec.symbol,
                    zone["direction"],
                    bar.close_time,
                    bar.close,
                    stop,
                    bar.close + sign * abs(bar.close - stop) * 2.25,
                    2.25,
                    fvg_time=zone["known_at"],
                    sweep_time=sweep["known_at"] if sweep else None,
                    zone_low=zone["low"],
                    zone_high=zone["high"],
                    h1_status="aligned",
                    version="bpr-v1",
                    details=dict(
                        atr_inversion=float(atr),
                        h1_structure=context.copy(),
                        sweep=sweep,
                        stop_regions=dict(sequence=region),
                        ict_pattern=pattern,
                        execution_priority=stable_id(
                            "bpr-physical-v1",
                            zone["older"]["id"],
                            zone["newer"]["id"],
                            zone["direction"],
                            bar.close_time,
                        ),
                    ),
                )
            )
            record(bar, "entry", True, "completed_bpr_retest", setup_id=ident, evidence=pattern)

        if i - segment < 2 or atrs[i - 1] is None or ambiguous:
            continue
        older, middle = bars[i - 2 : i]
        for direction, sign, left, right in [
            ("long", 1, older.high, bar.low),
            ("short", -1, bar.high, older.low),
        ]:
            if (
                not beyond(right, left, spec.tick_size, 1)
                or sign * (Decimal(str(middle.close)) - Decimal(str(middle.open)))
                < Decimal(".5") * atrs[i - 1]
            ):
                continue
            gap = dict(
                id=stable_id("bpr-gap-v1", direction, older.open_time, bar.close_time),
                direction=direction,
                low=left,
                high=right,
                index=i,
                first_open=older.open_time,
                known_at=bar.close_time,
                middle_prior_atr_exact=str(atrs[i - 1]),
                middle_body=sign * (middle.close - middle.open),
            )
            record(bar, "fvg", True, "completed_displacement_gap", evidence=gap)
            candidates = [
                g
                for g in gaps
                if g["direction"] != direction
                and beyond(min(g["high"], right), max(g["low"], left), spec.tick_size, 1)
            ]
            gaps.append(gap)
            if not candidates:
                record(
                    bar, "pair_filter", False, "no_recent_opposing_intersection", gap_id=gap["id"]
                )
                continue
            old_gap = max(candidates, key=lambda g: (g["index"], g["id"]))
            if not aligned(direction, bar.close_time):
                record(
                    bar,
                    "pair_filter",
                    False,
                    "missing_aligned_h1",
                    gap_id=gap["id"],
                    older_id=old_gap["id"],
                )
                continue
            zone_low, zone_high = max(old_gap["low"], left), min(old_gap["high"], right)
            level = (
                Decimal(str(zone_high if sign == 1 else zone_low))
                if depth == "near"
                else (Decimal(str(zone_low)) + Decimal(str(zone_high))) / 2
            )
            zone = dict(
                id=stable_id("bpr-pair-v1", old_gap["id"], gap["id"]),
                older=old_gap,
                newer=gap,
                direction=direction,
                low=zone_low,
                high=zone_high,
                known_at=bar.close_time,
                index=i,
                entry_level=level,
                touch_index=None,
                formation_close=bar.close,
                sequence_low=min(b.low for b in bars[i - 2 : i + 1]),
                sequence_high=max(b.high for b in bars[i - 2 : i + 1]),
            )
            zones.append(zone)
            record(
                bar,
                "bpr",
                True,
                "completed_opposing_intersection",
                evidence=zone | dict(entry_level=float(level), entry_level_exact=str(level)),
            )
    return dict(setups=setups, decisions=decisions, context_events=contexts)


def entry_reason(setup, actual_entry):
    pattern = setup.details["ict_pattern"]
    sweep = pattern["sweep"]
    sweep_text = (
        f"Có quét/reject mức {sweep['level']['price']:g} của 6 nến trước. "
        if sweep
        else "Chưa có sweep gần đủ điều kiện; bộ này ghi sweep tham khảo. "
    )
    return (
        f"Theo cấu trúc H1 {setup.direction}; BPR là giao của FVG {pattern['older']['direction']} "
        f"và FVG {pattern['newer']['direction']}, vùng {setup.zone_low:g}–{setup.zone_high:g} "
        f"đã biết lúc {setup.fvg_time.isoformat()}. Retest {pattern['rule'].depth}, "
        f"nến đóng phục hồi qua {pattern['reclaim_level']:g} "
        f"lúc {setup.inversion_time.isoformat()}. "
        f"{sweep_text}Entry open M5 kế tiếp khớp {actual_entry:g}."
    )
