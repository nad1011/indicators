"""Causal prior20 tick-activity gate; no changes to observed protective structure."""

from dataclasses import dataclass, replace
from decimal import Decimal

from indicators.domain import stable_id
from indicators.h1_session_continuity import _validate
from indicators.value_reversion import cash_clock


@dataclass(frozen=True)
class ActivityRule:
    control: bool = False
    ifvg_only: bool = False
    cash_only: bool = False

    def __post_init__(self):
        if any(type(v) is not bool for v in (self.control, self.ifvg_only, self.cash_only)):
            raise ValueError("declared boolean activity filters required")
        if self.control and (self.ifvg_only or self.cash_only):
            raise ValueError("control must preserve all original parents")

    @property
    def target_r(self):
        return 2.25


def filter_source(parents, bars, spec, rule):
    _validate(bars, "M5", spec.symbol)
    byclose = {b.close_time: i for i, b in enumerate(bars)}
    selected, decisions = [], []
    for p in parents:
        clock = p.inversion_time
        index = byclose.get(clock)
        reason = None
        evidence = {}
        if index is None:
            reason = "missing_completed_signal_bar"
        elif rule.control:
            selected.append(p)
            reason = "control_qualified"
        elif rule.ifvg_only and p.details.get("source_kind") == "order_block":
            reason = "excluded_order_block"
        elif rule.cash_only and not cash_clock(bars[index].open_time):
            reason = "outside_cash_source_window"
        elif index < 20:
            reason = "insufficient_prior_activity"
        else:
            window = bars[index - 20 : index + 1]
            if any(a.close_time != b.open_time for a, b in zip(window, window[1:], strict=False)):
                reason = "noncontinuous_activity_window"
            elif any(b.volume <= 0 for b in window):
                reason = "nonpositive_activity_count"
            else:
                prior = sum(Decimal(str(b.volume)) for b in window[:-1]) / 20
                current = Decimal(str(window[-1].volume))
                evidence = dict(
                    current_count=float(current),
                    prior_mean=float(prior),
                    prior_mean_exact=str(prior),
                    threshold_multiplier=1.5,
                    window_first_open=window[0].open_time,
                    window_last_close=window[-2].close_time,
                    known_at=clock,
                    not_exchange_volume=True,
                )
                if current < Decimal("1.5") * prior:
                    reason = "below_declared_activity"
                else:
                    child = replace(
                        p,
                        setup_id=stable_id("activity-confirmed-zone-v1", p.setup_id, rule),
                        version="activity-confirmed-zone-v1",
                        details=p.details
                        | dict(
                            parent_setup_id=p.setup_id,
                            execution_rule=rule,
                            activity_evidence=evidence.copy(),
                        ),
                    )
                    selected.append(child)
                    reason = "activity_qualified"
        decisions.append(
            dict(
                parent_setup_id=p.setup_id,
                known_at=clock,
                reason=reason,
                allowed=reason in ("control_qualified", "activity_qualified"),
                evidence=evidence,
            )
        )
    return dict(setups=selected, decisions=decisions)
