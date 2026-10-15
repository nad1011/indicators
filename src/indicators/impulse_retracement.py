"""Frozen observed impulse retracement, separate from original IFVG lifecycle."""

from bisect import bisect_right
from dataclasses import dataclass, replace
from datetime import timedelta
from decimal import Decimal

from indicators.domain import stable_id
from indicators.h1_m5_management import rounded
from indicators.h1_session_continuity import _validate
from indicators.ict_sweep_fvg import beyond


@dataclass(frozen=True)
class ImpulseRule:
    depth: float = 0.5
    sweep_required: bool = False

    def __post_init__(self):
        if (
            type(self.depth) not in (float, int)
            or self.depth not in (0.5, 0.618)
            or type(self.sweep_required) is not bool
        ):
            raise ValueError("declared impulse retracement rule required")


def scan(parents, series, contexts, spec, rule):
    bars = series.bars
    _validate(bars, "M5", spec.symbol)
    clocks = [c["observed_at"] for c in contexts]
    if clocks != sorted(set(clocks)) or len({p.setup_id for p in parents}) != len(parents):
        raise ValueError("ordered unique contexts and unique parents required")
    indices = {b.close_time: i for i, b in enumerate(bars)}
    setups, decisions = [], []

    def aligned(direction, clock):
        pointer = bisect_right(clocks, clock) - 1
        c = contexts[pointer] if pointer >= 0 else None
        return (
            c
            if c
            and c["direction"] == direction
            and c["structure_known_at"] is not None
            and c["observed_at"] >= clock.replace(minute=0, second=0, microsecond=0)
            and timedelta(0) <= clock - c["structure_known_at"] <= timedelta(hours=24)
            else None
        )

    def record(parent, clock, stage, allowed, reason, **evidence):
        decisions.append(
            dict(
                parent_setup_id=parent.setup_id,
                known_at=clock,
                stage=stage,
                allowed=allowed,
                reason=reason,
                **evidence,
            )
        )

    for parent in sorted(parents, key=lambda p: (p.inversion_time, p.setup_id)):
        if not bars or parent.inversion_time > bars[-1].close_time:
            continue
        clock = parent.inversion_time
        i = indices.get(clock)
        if i is None:
            record(parent, clock, "parent", False, "missing_parent_signal_bar")
            continue
        sign = 1 if parent.direction == "long" else -1
        bar = bars[i]
        context = aligned(parent.direction, clock)
        if not context or context != parent.details.get("h1_structure"):
            record(parent, clock, "parent", False, "missing_aligned_parent_h1")
            continue
        atr = parent.details["atr_inversion"]
        if sign * (Decimal(str(bar.close)) - Decimal(str(bar.open))) < Decimal(".5") * Decimal(
            str(atr)
        ):
            record(parent, clock, "parent", False, "weak_parent_inversion")
            continue
        prior = bars[max(0, i - 5) : i + 1]
        if len(prior) != 6 or any(
            a.close_time != b.open_time for a, b in zip(prior, prior[1:], strict=False)
        ):
            record(parent, clock, "parent", False, "noncontiguous_impulse_anchors")
            continue
        low, high = min(b.low for b in prior), max(b.high for b in prior)
        span = Decimal(str(high)) - Decimal(str(low))
        if (
            span <= 0
            or sign * (Decimal(str(bar.close)) - (Decimal(str(low)) + Decimal(str(high))) / 2) < 0
        ):
            record(parent, clock, "parent", False, "weak_impulse_close_location")
            continue
        level = Decimal(str(high if sign == 1 else low)) - sign * Decimal(str(rule.depth)) * span
        anchor = dict(
            frozen_low=low,
            frozen_high=high,
            entry_level=float(level),
            entry_level_exact=str(level),
            known_at=clock,
            first_open=prior[0].open_time,
            original_signal_price=parent.entry,
            rule=rule,
        )
        record(parent, clock, "parent", True, "impulse_anchors_frozen", evidence=anchor)
        recent = []
        original = parent.details.get("sweep")
        if original and original["known_at"] <= clock and original["known_at"] in indices:
            k = indices[original["known_at"]]
            sb = bars[k]
            lv = original["level"]
            side = "low" if sign == 1 else "high"
            if (
                lv.get("side") == side
                and lv["known_at"] <= sb.open_time
                and original["low"] == sb.low
                and original["high"] == sb.high
                and beyond(sb.low if sign == 1 else sb.high, lv["price"], spec.tick_size, -sign)
                and sign * (Decimal(str(sb.close)) - Decimal(str(lv["price"]))) > 0
            ):
                recent.append(original | dict(index=k, source="original_parent_sweep"))
        touched = None
        for j in range(i + 1, min(len(bars), i + 13)):
            current = bars[j]
            clock = current.close_time
            if bars[j - 1].close_time != current.open_time:
                record(parent, current.open_time, "cancelled", False, "m5_gap")
                break
            context = aligned(parent.direction, clock)
            if not context:
                record(parent, clock, "cancelled", False, "h1_context_cancelled")
                break
            adverse = current.low if sign == 1 else current.high
            origin = low if sign == 1 else high
            if sign * (Decimal(str(current.close)) - Decimal(str(origin))) < 0:
                record(parent, clock, "cancelled", False, "impulse_origin_close_broken")
                break
            known = bars[max(0, j - 6) : j]
            if len(known) == 6 and all(
                a.close_time == b.open_time
                for a, b in zip(known, known[1:] + [current], strict=True)
            ):
                hits = []
                for direction, s, side, price in [
                    ("long", 1, "low", min(b.low for b in known)),
                    ("short", -1, "high", max(b.high for b in known)),
                ]:
                    extreme = current.low if s == 1 else current.high
                    if (
                        beyond(extreme, price, spec.tick_size, -s)
                        and s * (Decimal(str(current.close)) - Decimal(str(price))) > 0
                    ):
                        hits.append(
                            dict(
                                direction=direction,
                                known_at=clock,
                                index=j,
                                low=current.low,
                                high=current.high,
                                source="new_range6_sweep",
                                level=dict(
                                    price=price,
                                    side=side,
                                    known_at=current.open_time,
                                    range_first_open=known[0].open_time,
                                ),
                            )
                        )
                if len(hits) == 2:
                    record(parent, clock, "sweep", False, "ambiguous_two_sided_sweep")
                elif hits and hits[0]["direction"] == parent.direction:
                    recent.append(hits[0])
                    record(parent, clock, "sweep", True, "completed_range_sweep", evidence=hits[0])
            recent = [
                s
                for s in recent
                if 0 <= j - s["index"] <= 12
                and all(bars[k].close_time == bars[k + 1].open_time for k in range(s["index"], j))
            ]
            if touched is None and sign * (Decimal(str(adverse)) - level) <= 0:
                touched = clock
            qualifies = (
                touched is not None
                and beyond(current.close, level, spec.tick_size, sign)
                and sign * (Decimal(str(current.close)) - Decimal(str(current.open))) > 0
                and sign * (Decimal(str(current.close)) - Decimal(str(parent.entry))) < 0
            )
            if qualifies and (not rule.sweep_required or recent):
                sweep = max(recent, key=lambda s: s["known_at"]) if recent else None
                evidence = anchor | dict(
                    confirmation_known_at=clock,
                    touch_known_at=touched,
                    sweep=sweep,
                    h1_structure=context.copy(),
                    original_inversion_time=parent.inversion_time,
                )
                ident = stable_id("impulse-retracement-v1", parent.setup_id, rule, clock)
                region = dict(
                    id=stable_id("frozen-impulse-region", ident),
                    low=low,
                    high=high,
                    known_at=parent.inversion_time,
                    first_open=prior[0].open_time,
                )
                setup = replace(
                    parent,
                    setup_id=ident,
                    inversion_time=clock,
                    entry=current.close,
                    version="impulse-retracement-v1",
                    details=parent.details
                    | dict(
                        parent_setup_id=parent.setup_id,
                        original_parent_setup_id=parent.setup_id,
                        parent_inversion_time=parent.inversion_time,
                        impulse_retracement=evidence,
                        h1_structure=context.copy(),
                        stop_regions=parent.details["stop_regions"] | dict(impulse=region),
                    ),
                )
                setups.append(setup)
                record(
                    parent,
                    clock,
                    "entry",
                    True,
                    "impulse_retracement_confirmed",
                    setup_id=ident,
                    evidence=evidence,
                )
                break
            record(
                parent,
                clock,
                "confirmation",
                False,
                "missing_recent_sweep"
                if qualifies and rule.sweep_required
                else "waiting_impulse_reclaim",
            )
            if j - i == 12:
                record(parent, clock, "cancelled", False, "retest_expired")
    setups.sort(key=lambda s: (s.inversion_time, s.details["original_parent_setup_id"]))
    decisions.sort(key=lambda d: (d["known_at"], d["parent_setup_id"]))
    return dict(setups=setups, decisions=decisions, context_events=contexts)


def regionalize(setup, bars, spec):
    region = setup.details["stop_regions"]["impulse"]
    sign = 1 if setup.direction == "long" else -1
    edge = region["low"] if sign == 1 else region["high"]
    buffer = max(spec.tick_size, 0.05 * setup.details["atr_inversion"])
    stop = rounded(edge - sign * buffer, spec.tick_size, sign == -1)
    i = bisect_right(bars, setup.inversion_time, key=lambda b: b.close_time) - 1
    if (
        i < 0
        or bars[i].close_time != setup.inversion_time
        or region["known_at"] > setup.inversion_time
    ):
        raise ValueError("completed known impulse region required")
    if sign * (bars[i].close - stop) <= 0:
        raise ValueError("invalidation already breached at signal close")
    evidence = dict(
        mode="impulse",
        lookback=None,
        buffer_atr=0.05,
        original_atr=setup.details["atr_inversion"],
        tick_size=spec.tick_size,
        components=[dict(name="frozen_impulse_6", **region)],
    )
    return replace(
        setup,
        setup_id=stable_id("impulse-stop-setup-v1", setup.setup_id),
        stop_loss=stop,
        details=setup.details
        | dict(
            parent_setup_id=setup.setup_id,
            regional_evidence=evidence,
            region_buffer_atr=0.05,
            stop_regions=setup.details["stop_regions"] | dict(regional=region),
        ),
    )


def entry_reason(setup, actual_entry):
    ev = setup.details["impulse_retracement"]
    sweep = ev["sweep"]
    policy = "bắt buộc" if ev["rule"].sweep_required else "tham khảo"
    liquidity = (
        f" Sweep {sweep['source']}, vùng {sweep['level']['side']} "
        f"{sweep['level']['price']:g} đã biết lúc {sweep['level']['known_at'].isoformat()}, "
        f"xác nhận lúc {sweep['known_at'].isoformat()}."
        if sweep
        else " Không có sweep đủ gần trong 12 nến tại xác nhận."
    )
    return (
        f"H1 cùng hướng {setup.direction}; nhịp giá đóng IFVG gốc lúc "
        f"{ev['original_inversion_time'].isoformat()}, "
        f"frozen range {ev['frozen_low']:g}–{ev['frozen_high']:g}. "
        f"Giá hồi {ev['rule'].depth:.1%} tới {ev['entry_level']:g} rồi nến đóng phục hồi lúc "
        f"{setup.inversion_time.isoformat()}. Entry ở open M5 kế tiếp; "
        f"giá khớp thực tế {actual_entry:g}. "
        "Đây là entry hồi theo nhịp đã biết; không giả định vùng IFVG gốc còn nguyên. "
        f"Sweep là {policy}." + liquidity
    )
