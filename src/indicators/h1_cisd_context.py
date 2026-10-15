"""Completed H1 delivery-open context research."""

from collections import deque
from decimal import Decimal

from indicators.calendar import ObservedCalendar
from indicators.domain import stable_id
from indicators.h1_session_continuity import _validate
from indicators.ict_sweep_fvg import beyond


def timeline(bars, spec):
    _validate(bars, "H1", spec.symbol)
    calendar, ranges = ObservedCalendar(), deque(maxlen=14)
    used, events, decisions = set(), [], []
    segment = 0

    def empty():
        return dict(direction=None, structure_known_at=None, protected_level=None)

    state = empty()

    def record(bar, stage, allowed, reason, **evidence):
        decisions.append(
            dict(stage=stage, known_at=bar.close_time, allowed=allowed, reason=reason, **evidence)
        )

    for i, bar in enumerate(bars):
        closure = None
        previous = bars[i - 1].close if i else bar.open
        if i and bars[i - 1].close_time != bar.open_time:
            recognized = calendar.observe(bars[i - 1].close_time, bar.open_time)
            closure = dict(
                start=bars[i - 1].close_time,
                end=bar.open_time,
                recognized=recognized,
                known_at=bar.close_time,
            )
            segment = i
            used.clear()
            if not recognized:
                state = empty()
                ranges.clear()
                previous = bar.open
            record(
                bar,
                "closure",
                recognized,
                "recognized_recurring_closure" if recognized else "unknown_closure_reset",
                evidence=closure,
            )
        atr = sum(ranges) / Decimal(14) if len(ranges) == 14 else None
        high, low, prior = (Decimal(str(v)) for v in (bar.high, bar.low, previous))
        ranges.append(max(high - low, abs(high - prior), abs(low - prior)))
        candidates = []
        for direction, sign in [("long", 1), ("short", -1)]:
            last = next(
                (
                    k
                    for k in range(i - 1, max(segment - 1, i - 7), -1)
                    if sign * (Decimal(str(bars[k].close)) - Decimal(str(bars[k].open))) < 0
                ),
                None,
            )
            if last is None:
                continue
            first = last
            while (
                first > segment
                and sign
                * (Decimal(str(bars[first - 1].close)) - Decimal(str(bars[first - 1].open)))
                < 0
            ):
                first -= 1
            if last - first + 1 > 12:
                record(
                    bar,
                    "run_filter",
                    False,
                    "opposing_run_too_long",
                    run_first_open=bars[first].open_time,
                )
                continue
            level = bars[first].open
            ident = stable_id(
                "h1-cisd-run-v1", direction, bars[first].open_time, bars[last].close_time
            )
            if (
                ident in used
                or not beyond(bar.close, level, spec.tick_size, sign)
                or sign * (Decimal(str(previous)) - Decimal(str(level))) > 0
            ):
                continue
            used.add(ident)
            evidence = dict(
                id=ident,
                direction=direction,
                run_first_open=bars[first].open_time,
                run_last_close=bars[last].close_time,
                run_length=last - first + 1,
                level=level,
                level_known_at=bars[last].close_time,
                confirmation_known_at=bar.close_time,
                prior_atr_exact=str(atr) if atr is not None else None,
                confirmation_body=sign * (bar.close - bar.open),
                region=dict(
                    low=min(b.low for b in bars[first : i + 1]),
                    high=max(b.high for b in bars[first : i + 1]),
                    first_open=bars[first].open_time,
                    known_at=bar.close_time,
                ),
            )
            record(
                bar,
                "cross_consumed",
                False,
                "first_delivery_open_cross",
                run_first_open=bars[first].open_time,
                evidence=evidence,
            )
            body = sign * (Decimal(str(bar.close)) - Decimal(str(bar.open)))
            reason = (
                "atr_warmup_first_cross"
                if atr is None
                else "weak_first_delivery_cross"
                if body <= 0 or body < Decimal(".5") * atr
                else None
            )
            record(
                bar,
                "confirmation",
                reason is None,
                reason or "completed_h1_delivery_cross",
                run_first_open=bars[first].open_time,
                evidence=evidence,
            )
            if reason is None:
                candidates.append(evidence)
        if len(candidates) > 1:
            state = empty()
            record(bar, "context", False, "ambiguous_delivery_cross")
        elif candidates:
            delivery = candidates[0]
            direction = delivery["direction"]
            state = dict(
                direction=direction,
                structure_known_at=bar.close_time,
                protected_level=delivery["region"]["low" if direction == "long" else "high"],
                protected_level_id=stable_id(
                    "h1-cisd-protection-v1", delivery["id"], bar.close_time
                ),
                broken_level_id=delivery["id"],
                h1_delivery=delivery,
            )
        elif state["direction"] and (
            bar.close < state["protected_level"]
            if state["direction"] == "long"
            else bar.close > state["protected_level"]
        ):
            record(bar, "context", False, "protected_delivery_region_broken", evidence=state.copy())
            state = empty()
        events.append(state | dict(observed_at=bar.close_time, h1_closure=closure))
    return dict(context_events=events, decisions=decisions)
