"""Completed H1 ordinary FVG delivery hypotheses, independent of trade outcomes."""

from collections import deque
from copy import deepcopy
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from indicators.calendar import ObservedCalendar
from indicators.domain import stable_id
from indicators.h1_session_continuity import _validate
from indicators.ict_sweep_fvg import beyond


@dataclass(frozen=True)
class DeliveryRule:
    activation: str = "fresh"

    def __post_init__(self):
        if self.activation not in ("fresh", "respected"):
            raise ValueError("declared H1 FVG activation required")


def timeline(bars, spec, rule=None):
    rule = rule or DeliveryRule()
    _validate(bars, "H1", spec.symbol)
    calendar, ranges = ObservedCalendar(), deque(maxlen=14)
    atrs, events, decisions = [], [], []
    segment, zone, active = 0, None, False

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
            if not recognized:
                zone, active = None, False
                ranges.clear()
                previous = bar.open
            elif not active:
                zone = None
            record(
                bar,
                "closure",
                recognized,
                "recognized_recurring_closure" if recognized else "unknown_closure_reset",
                closure=closure,
            )
        atr = sum(ranges) / Decimal(14) if len(ranges) == 14 else None
        atrs.append(atr)
        high, low, prior = (Decimal(str(v)) for v in (bar.high, bar.low, previous))
        ranges.append(max(high - low, abs(high - prior), abs(low - prior)))

        if zone is not None:
            sign = 1 if zone["direction"] == "long" else -1
            age = bar.close_time - zone["formation_known_at"]
            reason = (
                "formation_age_expired"
                if age > timedelta(hours=24)
                else "protected_fvg_far_close_broken"
                if sign * (Decimal(str(bar.close)) - Decimal(str(zone["far_edge"]))) < 0
                else "first_respect_deadline_expired"
                if not active and age > timedelta(hours=12)
                else None
            )
            if reason:
                record(bar, "invalidation", False, reason, zone=zone)
                zone, active = None, False
            elif not active:
                adverse = bar.low if sign == 1 else bar.high
                touched = sign * (Decimal(str(adverse)) - Decimal(str(zone["near_edge"]))) <= 0
                if touched:
                    body = sign * (Decimal(str(bar.close)) - Decimal(str(bar.open)))
                    allowed = body > 0 and beyond(
                        bar.close, zone["near_edge"], spec.tick_size, sign
                    )
                    record(
                        bar,
                        "first_touch",
                        allowed,
                        "first_touch_respected" if allowed else "first_touch_failed_respect",
                        zone=zone,
                        touch_low=bar.low,
                        touch_high=bar.high,
                        touch_open=bar.open,
                        touch_close=bar.close,
                    )
                    if allowed:
                        zone = zone | dict(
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
                        active = True
                    else:
                        zone = None

        candidates = []
        if i - segment >= 2:
            older, middle = bars[i - 2 : i]
            for direction, sign, gap in [
                ("long", 1, (older.high, bar.low)),
                ("short", -1, (bar.high, older.low)),
            ]:
                if not beyond(gap[1], gap[0], spec.tick_size, 1):
                    continue
                body = sign * (Decimal(str(middle.close)) - Decimal(str(middle.open)))
                middle_atr = atrs[i - 1]
                allowed = middle_atr is not None and body > 0 and body >= Decimal(".5") * middle_atr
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
                    middle_prior_atr_exact=str(middle_atr) if middle_atr is not None else None,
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
                    if middle_atr is None
                    else "weak_fvg_middle_body",
                    formation=formation,
                )
                if allowed:
                    candidates.append(formation)
        if len(candidates) > 1:
            record(bar, "context", False, "ambiguous_h1_fvg_formations")
            zone, active = None, False
        elif candidates:
            if zone is not None:
                record(bar, "superseded", False, "newest_h1_fvg_supersedes", zone=zone)
            zone = candidates[0]
            active = rule.activation == "fresh"
        state = dict(
            direction=zone["direction"] if active else None,
            structure_known_at=(
                zone["formation_known_at"]
                if rule.activation == "fresh"
                else zone["respect_known_at"]
            )
            if active
            else None,
            protected_level=zone["far_edge"] if active else None,
            observed_at=bar.close_time,
            h1_closure=closure,
        )
        if zone is not None:
            state.update(h1_fvg=deepcopy(zone))
        events.append(state)
    return dict(context_events=events, decisions=decisions)
