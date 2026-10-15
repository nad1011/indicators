"""Actual complete M5 triples and causal respected M15 FVG context."""

import math
from collections import deque
from copy import deepcopy
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from indicators.domain import stable_id, utc
from indicators.h1_session_continuity import _validate


@dataclass(frozen=True)
class QuarterBar:
    symbol: str
    open_time: object
    open: float
    high: float
    low: float
    close: float
    source_opens: tuple
    timeframe: str = "M15"

    def __post_init__(self):
        object.__setattr__(self, "open_time", utc(self.open_time))
        if self.timeframe != "M15" or self.open_time.minute % 15 or self.open_time.second:
            raise ValueError("actual quarter-hour M15 open required")
        prices = (self.open, self.high, self.low, self.close)
        if not all(math.isfinite(p) and p > 0 for p in prices):
            raise ValueError("positive finite OHLC required")
        if self.high < max(prices) or self.low > min(prices):
            raise ValueError("valid observed OHLC geometry required")
        if self.source_opens != tuple(self.open_time + timedelta(minutes=5 * k) for k in range(3)):
            raise ValueError("exact three M5 source clocks required")

    @property
    def close_time(self):
        return self.open_time + timedelta(minutes=15)


def aggregate(bars, spec):
    _validate(bars, "M5", spec.symbol)
    result = []
    for i, first in enumerate(bars):
        if first.open_time.minute % 15 or first.open_time.second or i + 2 >= len(bars):
            continue
        triple = bars[i : i + 3]
        if any(
            b.open_time != first.open_time + timedelta(minutes=5 * k) for k, b in enumerate(triple)
        ):
            continue
        result.append(
            QuarterBar(
                spec.symbol,
                first.open_time,
                first.open,
                max(b.high for b in triple),
                min(b.low for b in triple),
                triple[-1].close,
                tuple(b.open_time for b in triple),
            )
        )
    return result


def timeline(bars, spec):
    _validate(bars, "M15", spec.symbol)
    ranges = deque(maxlen=14)
    atrs, events, decisions = [], [], []
    active, pending, segment = None, None, 0
    tick = Decimal(str(spec.tick_size))

    def record(bar, reason, **fields):
        decisions.append(dict(known_at=bar.close_time, reason=reason, **deepcopy(fields)))

    def invalid(zone, bar, awaiting=False):
        sign = 1 if zone["direction"] == "long" else -1
        age = bar.close_time - zone["formation_known_at"]
        if age > timedelta(hours=6):
            return "formation_age_expired"
        if sign * (Decimal(str(bar.close)) - Decimal(str(zone["far_edge"]))) < 0:
            return "protected_fvg_far_close_broken"
        if awaiting and age > timedelta(hours=3):
            return "first_respect_deadline_expired"
        return None

    for i, bar in enumerate(bars):
        previous = bars[i - 1].close if i else bar.open
        if i and bars[i - 1].close_time != bar.open_time:
            active, pending, segment = None, None, i
            ranges.clear()
            previous = bar.open
            record(bar, "missing_m15_slot_reset", missing_from=bars[i - 1].close_time)
        atr = sum(ranges) / 14 if len(ranges) == 14 else None
        atrs.append(atr)
        hi, lo, prior = (Decimal(str(v)) for v in (bar.high, bar.low, previous))
        ranges.append(max(hi - lo, abs(hi - prior), abs(lo - prior)))
        if active:
            reason = invalid(active, bar)
            if reason:
                record(bar, reason, active=active)
                active, pending = None, None
        if pending:
            reason = invalid(pending, bar, True)
            if reason:
                record(bar, reason, pending=pending)
                pending = None
            else:
                sign = 1 if pending["direction"] == "long" else -1
                near = Decimal(str(pending["near_edge"]))
                adverse = lo if sign == 1 else hi
                if sign * (adverse - near) <= 0:
                    allowed = (
                        sign * (Decimal(str(bar.close)) - Decimal(str(bar.open))) > 0
                        and sign * (Decimal(str(bar.close)) - near) >= tick
                    )
                    record(
                        bar,
                        "first_touch_respected" if allowed else "first_touch_failed_respect",
                        pending=pending,
                    )
                    if allowed:
                        active = pending | dict(
                            respect_known_at=bar.close_time,
                            respect_bar=dict(
                                open_time=bar.open_time,
                                close_time=bar.close_time,
                                open=bar.open,
                                high=bar.high,
                                low=bar.low,
                                close=bar.close,
                                source_opens=bar.source_opens,
                            ),
                        )
                    pending = None
        if i - segment >= 2:
            older, middle = bars[i - 2 : i]
            for direction, sign, gap in (
                ("long", 1, (older.high, bar.low)),
                ("short", -1, (bar.high, older.low)),
            ):
                if Decimal(str(gap[1])) - Decimal(str(gap[0])) < tick:
                    continue
                prior_atr = atrs[i - 1]
                body = sign * (Decimal(str(middle.close)) - Decimal(str(middle.open)))
                allowed = prior_atr is not None and body > 0 and body >= Decimal(".5") * prior_atr
                if not allowed:
                    record(
                        bar,
                        "atr_warmup" if prior_atr is None else "weak_fvg_middle_body",
                        direction=direction,
                    )
                    continue
                newest = dict(
                    id=stable_id("m15-respected-fvg-v1", direction, bar.close_time),
                    direction=direction,
                    low=gap[0],
                    high=gap[1],
                    far_edge=gap[0] if sign == 1 else gap[1],
                    near_edge=gap[1] if sign == 1 else gap[0],
                    formation_known_at=bar.close_time,
                    respect_known_at=None,
                    middle_prior_atr_exact=str(prior_atr),
                    formation_bars=[
                        dict(
                            open_time=b.open_time,
                            close_time=b.close_time,
                            open=b.open,
                            high=b.high,
                            low=b.low,
                            close=b.close,
                            source_opens=b.source_opens,
                        )
                        for b in (older, middle, bar)
                    ],
                )
                record(bar, "completed_m15_fvg_qualified", formation=newest)
                if active and newest["direction"] != active["direction"]:
                    record(bar, "opposite_qualified_fvg", active=active)
                    active = None
                elif active:
                    record(
                        bar,
                        "keep_respected_protection_pending_same_direction",
                        active=active,
                        newest=newest,
                    )
                if pending:
                    record(bar, "newest_pending_fvg_supersedes", pending=pending)
                pending = newest
        state = dict(
            direction=active["direction"] if active else None,
            structure_known_at=active["respect_known_at"] if active else None,
            protected_level=active["far_edge"] if active else None,
            observed_at=bar.close_time,
            timeframe="M15",
            context_kind="observed_m15_respected_fvg",
        )
        if active or pending:
            state["m15_fvg"] = deepcopy(active or pending)
        if pending:
            state["m15_pending_fvg"] = deepcopy(pending)
        events.append(state)
    return dict(context_events=events, decisions=decisions)
