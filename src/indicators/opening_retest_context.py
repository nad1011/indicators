"""Closed H1 context gates for immutable opening-range retest sources."""

from bisect import bisect_right
from collections import defaultdict
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class RetestRule:
    mode: str = "none"

    def __post_init__(self):
        if self.mode not in ("none", "source", "break_and_source"):
            raise ValueError("declared retest H1 policy required")

    @property
    def target_r(self):
        return 2.25

    @property
    def cash_only(self):
        return False


def select_retests(parents, journals, contexts, rule):
    stamps = [c["observed_at"] for c in contexts]
    if stamps != sorted(set(stamps)):
        raise ValueError("ordered unique completed H1 contexts required")
    breaks, entries = defaultdict(list), defaultdict(list)
    for d in journals:
        if d["reason"] == "first_break_waiting_retest":
            breaks[d["range_id"]].append(d)
        elif d["reason"] == "completed_session_range_confirmation":
            entries[d["setup_id"]].append(d)

    def context_at(clock):
        index = bisect_right(stamps, clock) - 1
        return contexts[index] if index >= 0 else None

    def aligned(context, clock, direction):
        boundary = clock.replace(minute=0, second=0, microsecond=0)
        return bool(
            context
            and context["slope_direction"] == direction
            and boundary <= context["observed_at"] <= clock
        )

    chosen, decisions = [], []
    if len({s.setup_id for s in parents}) != len(parents):
        raise ValueError("duplicate retest source identity")
    for parent in sorted(
        parents, key=lambda s: (s.inversion_time, s.details["execution_priority"])
    ):
        evidence = parent.details["opening_range"]
        formed = breaks[evidence["id"]]
        confirmed = entries[parent.setup_id]
        if (
            len(formed) != 1
            or len(confirmed) != 1
            or formed[0]["known_at"] >= parent.inversion_time
            or confirmed[0]["known_at"] != parent.inversion_time
            or confirmed[0]["range_id"] != evidence["id"]
            or not formed[0]["allowed"]
            or not confirmed[0]["allowed"]
            or parent.direction not in ("long", "short")
        ):
            raise ValueError("unique causal break and matching completed retest entry required")
        break_clock = formed[0]["known_at"]
        at_break = context_at(break_clock)
        at_source = context_at(parent.inversion_time)
        source_ok = aligned(at_source, parent.inversion_time, parent.direction)
        break_ok = aligned(at_break, break_clock, parent.direction)
        allowed = rule.mode == "none" or source_ok and (rule.mode == "source" or break_ok)
        reason = (
            "retest_h1_disabled"
            if rule.mode == "none"
            else (
                "retest_h1_source_refused"
                if not source_ok
                else "retest_h1_break_refused"
                if not break_ok and rule.mode == "break_and_source"
                else "retest_h1_qualified"
            )
        )
        decisions.append(
            dict(
                known_at=parent.inversion_time,
                setup_id=parent.setup_id,
                range_id=evidence["id"],
                break_known_at=break_clock,
                allowed=allowed,
                reason=reason,
                mode=rule.mode,
                source_context=at_source.copy() if at_source and rule.mode != "none" else {},
                break_context=at_break.copy()
                if at_break and rule.mode == "break_and_source"
                else {},
            )
        )
        if allowed:
            child = (
                parent
                if rule.mode == "none"
                else replace(
                    parent,
                    h1_status="trend_aligned",
                    details=parent.details
                    | dict(
                        h1_structure=at_source.copy(),
                        h1_break_structure=at_break.copy()
                        if rule.mode == "break_and_source"
                        else {},
                        opening_retest_context=dict(mode=rule.mode, break_known_at=break_clock),
                    ),
                )
            )
            chosen.append(child)
    return dict(setups=chosen, decisions=decisions)
