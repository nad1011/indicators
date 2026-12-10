"""Keep respected H1 protection while a same-direction FVG awaits confirmation."""

from collections import deque
from copy import deepcopy
from datetime import timedelta
from decimal import Decimal

from indicators.calendar import ObservedCalendar
from indicators.domain import stable_id
from indicators.h1_fvg_delivery import DeliveryRule
from indicators.h1_session_continuity import _validate
from indicators.ict_sweep_fvg import beyond


def timeline(bars, spec):
    _validate(bars, "H1", spec.symbol)
    rule = DeliveryRule("respected")
    calendar, ranges = ObservedCalendar(), deque(maxlen=14)
    atrs, events, decisions = [], [], []
    active, pending, segment = None, None, 0

    def record(bar, stage, allowed, reason, **evidence):
        decisions.append(
            dict(
                stage=stage,
                known_at=bar.close_time,
                allowed=allowed,
                reason=reason,
                evidence=deepcopy(evidence),
            )
        )

    def invalid(zone, bar, awaiting=False):
        age = bar.close_time - zone["formation_known_at"]
        sign = 1 if zone["direction"] == "long" else -1
        if age > timedelta(hours=24):
            return "formation_age_expired"
        if sign * (Decimal(str(bar.close)) - Decimal(str(zone["far_edge"]))) < 0:
            return "protected_fvg_far_close_broken"
        if awaiting and age > timedelta(hours=12):
            return "first_respect_deadline_expired"
        return None

    for i, bar in enumerate(bars):
        previous = bars[i - 1].close if i else bar.open
        closure = None
        if i and bars[i - 1].close_time != bar.open_time:
            recognized = calendar.observe(bars[i - 1].close_time, bar.open_time)
            closure = dict(
                start=bars[i - 1].close_time,
                end=bar.open_time,
                recognized=recognized,
                known_at=bar.close_time,
            )
            pending, segment = None, i
            if not recognized:
                active = None
                ranges.clear()
                previous = bar.open
            record(
                bar,
                "closure",
                recognized,
                "recognized_recurring_closure" if recognized else "unknown_closure_reset",
                closure=closure,
            )
        atr = sum(ranges) / Decimal(14) if len(ranges) == 14 else None
        atrs.append(atr)
        hi, lo, prior = (Decimal(str(x)) for x in (bar.high, bar.low, previous))
        ranges.append(max(hi - lo, abs(hi - prior), abs(lo - prior)))
        if active is not None:
            reason = invalid(active, bar)
            if reason:
                record(bar, "invalidation", False, reason, active=active, pending=pending)
                active, pending = None, None
        if pending is not None:
            reason = invalid(pending, bar, awaiting=True)
            if reason:
                record(bar, "pending_invalidation", False, reason, pending=pending)
                pending = None
            else:
                sign = 1 if pending["direction"] == "long" else -1
                adverse = bar.low if sign == 1 else bar.high
                touched = sign * (Decimal(str(adverse)) - Decimal(str(pending["near_edge"]))) <= 0
                if touched:
                    allowed = sign * (
                        Decimal(str(bar.close)) - Decimal(str(bar.open))
                    ) > 0 and beyond(bar.close, pending["near_edge"], spec.tick_size, sign)
                    record(
                        bar,
                        "first_touch",
                        allowed,
                        "first_touch_respected" if allowed else "first_touch_failed_respect",
                        pending=pending,
                        previous_active=active,
                        touch_open=bar.open,
                        touch_high=bar.high,
                        touch_low=bar.low,
                        touch_close=bar.close,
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
                            ),
                        )
                    pending = None
        candidates = []
        if i - segment >= 2:
            older, middle = bars[i - 2 : i]
            for direction, sign, gap in (
                ("long", 1, (older.high, bar.low)),
                ("short", -1, (bar.high, older.low)),
            ):
                if not beyond(gap[1], gap[0], spec.tick_size, 1):
                    continue
                body = sign * (Decimal(str(middle.close)) - Decimal(str(middle.open)))
                prior_atr = atrs[i - 1]
                allowed = prior_atr is not None and body > 0 and body >= Decimal(".5") * prior_atr
                formation = dict(
                    id=stable_id("h1-fvg-delivery-zone-v1", direction, bar.close_time, rule),
                    rule=rule,
                    direction=direction,
                    low=gap[0],
                    high=gap[1],
                    far_edge=gap[0] if sign == 1 else gap[1],
                    near_edge=gap[1] if sign == 1 else gap[0],
                    formation_known_at=bar.close_time,
                    respect_known_at=None,
                    middle_prior_atr_exact=str(prior_atr) if prior_atr is not None else None,
                    formation_bars=[
                        dict(
                            open_time=b.open_time,
                            close_time=b.close_time,
                            open=b.open,
                            high=b.high,
                            low=b.low,
                            close=b.close,
                        )
                        for b in (older, middle, bar)
                    ],
                )
                record(
                    bar,
                    "formation",
                    allowed,
                    "completed_h1_fvg_qualified"
                    if allowed
                    else "atr_warmup"
                    if prior_atr is None
                    else "weak_fvg_middle_body",
                    formation=formation,
                )
                if allowed:
                    candidates.append(formation)
        if len(candidates) > 1:
            record(bar, "context", False, "ambiguous_h1_fvg_formations")
            active, pending = None, None
        elif candidates:
            newest = candidates[0]
            if active is not None and newest["direction"] != active["direction"]:
                record(bar, "invalidation", False, "opposite_qualified_fvg", active=active)
                active = None
            elif active is not None:
                record(
                    bar,
                    "continuity",
                    True,
                    "keep_respected_protection_pending_same_direction",
                    active=active,
                    newest=newest,
                )
            if pending is not None:
                record(
                    bar,
                    "pending_superseded",
                    False,
                    "newest_pending_fvg_supersedes",
                    pending=pending,
                )
            pending = newest
        state = dict(
            direction=active["direction"] if active else None,
            structure_known_at=active["respect_known_at"] if active else None,
            protected_level=active["far_edge"] if active else None,
            observed_at=bar.close_time,
            h1_closure=closure,
            continuity_policy="retain_respected_until_confirmed_replacement",
        )
        if active or pending:
            state["h1_fvg"] = deepcopy(active or pending)
        if pending:
            state["h1_pending_fvg"] = deepcopy(pending)
        events.append(state)
    return dict(context_events=events, decisions=decisions)
