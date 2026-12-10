"""Known-pivot sweep, later opposing-pivot break and first retest; fixed2.25R."""

from collections import deque
from dataclasses import dataclass
from decimal import Decimal

from indicators.domain import Setup, stable_id
from indicators.h1_m5_management import rounded, target
from indicators.h1_session_continuity import _pivots, _validate
from indicators.recent_input_quality import physical_priority
from indicators.value_reversion import cash_clock


@dataclass(frozen=True)
class RetestRule:
    entry: str = "retest"
    h1_slope: bool = False
    cash_only: bool = False

    def __post_init__(self):
        if self.entry not in ("break", "retest") or any(
            type(v) is not bool for v in (self.h1_slope, self.cash_only)
        ):
            raise ValueError("declared entry and boolean context/cash required")

    @property
    def target_r(self):
        return 2.25


def scan(bars, contexts, spec, rule):
    _validate(bars, "M5", spec.symbol)
    clocks = [c["observed_at"] for c in contexts]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique completed H1 observations required")
    ranges, levels = deque(maxlen=14), []
    segment, pointer, context, gap_open, pending = 0, 0, None, None, None
    setups, decisions = [], []
    tick = Decimal(str(spec.tick_size))

    def exact(v):
        return Decimal(str(v))

    def record(bar, reason, **fields):
        decisions.append(dict(known_at=bar.close_time, reason=reason, **fields))

    def context_reason(sign, bar):
        if rule.cash_only and not cash_clock(bar.open_time):
            return "outside_cash_source_window"
        if rule.h1_slope and not (
            context
            and context["observed_at"] >= bar.close_time.replace(minute=0, second=0, microsecond=0)
            and (gap_open is None or context["observed_at"] >= gap_open)
            and context.get("observed_hours", 0) >= 100
            and context.get("slope_direction") == ("long" if sign == 1 else "short")
        ):
            return "missing_completed_h1_context"
        return None

    def signal(e, index):
        bar = bars[index]
        sign = e["sign"]
        leg = bars[e["sweep_index"] : index + 1]
        low = min(*(b.low for b in leg), e["swept"]["price"], e["opposite"]["price"])
        high = max(*(b.high for b in leg), e["swept"]["price"], e["opposite"]["price"])
        identity = stable_id("sweep-break-retest-v1", rule, e["id"], bar.close_time)
        region = dict(
            id=stable_id("sweep-break-retest-region-v1", identity),
            low=low,
            high=high,
            first_open=leg[0].open_time,
            known_at=bar.close_time,
        )
        stop = rounded(
            (low if sign == 1 else high) - sign * max(spec.tick_size, 0.25 * e["atr"]),
            spec.tick_size,
            sign == -1,
        )
        structure = dict(
            id=e["id"],
            kind="known_sweep_then_opposing_pivot_displacement",
            known_at=e["break_known"],
            broken=e["opposite"].copy(),
            protected=e["swept"].copy(),
        )
        setup = Setup(
            identity,
            spec.symbol,
            "long" if sign == 1 else "short",
            bar.close_time,
            bar.close,
            stop,
            target(bar.close, stop, 2.25, spec.tick_size, sign),
            2.25,
            sweep_time=leg[0].close_time,
            mss_time=e["break_known"],
            zone_low=low,
            zone_high=high,
            h1_status="aligned" if rule.h1_slope else "not_required",
            version="sweep-break-retest-v1",
            details=dict(
                source_kind="sweep_break_retest",
                execution_rule=rule,
                target_r=2.25,
                atr_inversion=e["atr"],
                region_buffer_atr=0.25,
                sweep=dict(
                    id=e["swept"]["id"],
                    known_at=leg[0].close_time,
                    low=leg[0].low,
                    high=leg[0].high,
                    level=e["swept"]["price"],
                    pivot=e["swept"].copy(),
                ),
                h1_structure=context.copy() if rule.h1_slope else {},
                m5_structure=structure,
                campaign_evidence=dict(id=e["id"], known_at=e["break_known"]),
                campaign_region=region.copy(),
                stop_regions=dict(regional=region),
                regional_evidence=dict(
                    components=[dict(name="full_sweep_to_confirmation_and_known_pivots", **region)],
                    original_atr=e["atr"],
                    buffer_atr=0.25,
                ),
                retest_evidence=dict(
                    sweep_index=e["sweep_index"],
                    break_index=e["break_index"],
                    confirmation_index=index,
                    entry_stage=rule.entry,
                ),
            ),
        )
        setup.details["execution_priority"] = physical_priority(setup, "sweep_break_retest")
        setups.append(setup)
        record(bar, "completed_" + rule.entry + "_entry", setup_id=identity, campaign_id=e["id"])

    for i, bar in enumerate(bars):
        busy = pending is not None
        if i and bars[i - 1].close_time != bar.open_time:
            record(bar, "m5_gap_reset")
            levels.clear()
            ranges.clear()
            segment, gap_open, pending = i, bar.open_time, None
        while pointer < len(contexts) and clocks[pointer] <= bar.close_time:
            context = contexts[pointer]
            pointer += 1
        atr = sum(ranges) / 14 if len(ranges) == 14 else None
        opened, high, low, close = map(exact, (bar.open, bar.high, bar.low, bar.close))
        previous = exact(bars[i - 1].close if i > segment else bar.open)
        ranges.append(max(high - low, abs(high - previous), abs(low - previous)))
        hits, retained = [], []
        for p in levels:
            if i - p["index"] > 72:
                record(bar, "pivot_expired", pivot_id=p["id"])
                continue
            sign = 1 if p["side"] == "low" else -1
            adverse = low if sign == 1 else high
            if p["known_at"] <= bar.open_time and sign * (exact(p["price"]) - adverse) >= tick:
                hits.append((p, sign))
            else:
                retained.append(p)
        levels = retained
        if pending:
            e = pending
            sign = e["sign"]
            phase = "break" if "break_index" not in e else "retest"
            elapsed = i - e["sweep_index" if phase == "break" else "break_index"]
            adverse = low if sign == 1 else high
            reason = context_reason(sign, bar)
            if sign * (exact(e["extreme"]) - adverse) >= tick:
                reason = "sweep_extreme_penetrated"
            elif elapsed > 6:
                reason = phase + "_expired"
            if reason:
                record(bar, reason, campaign_id=e["id"])
                pending = None
            else:
                level = exact(e["opposite"]["price"])
                body = sign * (close - opened)
                if phase == "break" and sign * (close - level) >= tick:
                    if body < Decimal(".5") * e["atr_exact"]:
                        record(bar, "weak_first_closing_break", campaign_id=e["id"])
                        pending = None
                    else:
                        e.update(break_index=i, break_known=bar.close_time)
                        record(bar, "opposing_pivot_displacement", campaign_id=e["id"])
                        if rule.entry == "break":
                            signal(e, i)
                            pending = None
                elif phase == "retest" and sign * (adverse - level) <= 0:
                    if sign * (close - level) < tick or body < Decimal(".25") * e["atr_exact"]:
                        record(bar, "failed_first_retest", campaign_id=e["id"])
                    else:
                        signal(e, i)
                    pending = None
        if hits:
            pivot, sign = max(hits, key=lambda p: (p[0]["index"], p[0]["id"]))
            ambiguous = len({s for _, s in hits}) > 1
            for other, _ in hits:
                if other["id"] != pivot["id"]:
                    record(
                        bar,
                        "two_sided_penetration" if ambiguous else "later_pivot_priority",
                        pivot_id=other["id"],
                    )
            opposite = [
                p for p in retained if p["side"] != pivot["side"] and p["known_at"] <= bar.open_time
            ]
            opposite = max(opposite, key=lambda p: (p["index"], p["id"])) if opposite else None
            reason = (
                "two_sided_penetration"
                if ambiguous
                else "pending_campaign_busy"
                if busy
                else "atr_not_warmed"
                if atr is None
                else "failed_tick_reclaim"
                if sign * (close - exact(pivot["price"])) < tick
                else "missing_known_opposing_pivot"
                if opposite is None
                else "invalid_opposing_pivot_order"
                if sign * (exact(opposite["price"]) - exact(pivot["price"])) <= 0
                else context_reason(sign, bar)
            )
            if reason:
                record(bar, reason, pivot_id=pivot["id"])
            else:
                identity = stable_id(
                    "sweep-break-campaign-v1", pivot["id"], opposite["id"], bar.close_time
                )
                pending = dict(
                    id=identity,
                    swept=pivot.copy(),
                    opposite=opposite.copy(),
                    sign=sign,
                    sweep_index=i,
                    atr=float(atr),
                    atr_exact=atr,
                    extreme=bar.low if sign == 1 else bar.high,
                )
                record(bar, "known_pivot_sweep_reclaim", campaign_id=identity, pivot_id=pivot["id"])
        levels.extend(_pivots(bars, i, segment))
    return dict(setups=setups, decisions=decisions)
