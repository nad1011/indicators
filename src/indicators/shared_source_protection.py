"""Known M15 protective union for a fixed shared account; original tokens stay."""

from dataclasses import dataclass, replace

from indicators.h1_m5_management import rounded
from indicators.m15_protective_swing import ProtectionRule, protect_source
from indicators.shared_source_book import merge_sources


@dataclass(frozen=True)
class ProtectionBookRule:
    mode: str = "none"

    def __post_init__(self):
        if self.mode not in ("none", "s04_optional", "s04_required", "both_optional"):
            raise ValueError("declared shared protection policy required")

    @property
    def target_r(self):
        return 2.25

    @property
    def cash_only(self):
        return False


def protect_sources(candidates, bars, spec, rule, contexts=None):
    # Validate physical identities before filtering so malformed duplicates cannot hide.
    merge_sources(candidates)
    for s in candidates:
        if (
            s.symbol != spec.symbol
            or s.direction not in ("long", "short")
            or s.details.get("source_family") not in ("s04", "opening")
        ):
            raise ValueError("matching prepared source family, symbol and direction required")
    enabled = [
        s
        for s in candidates
        if rule.mode == "both_optional"
        or rule.mode.startswith("s04_")
        and s.details["source_family"] == "s04"
    ]
    helper = (
        protect_source(
            enabled, bars, spec, ProtectionRule(required=rule.mode == "s04_required"), contexts
        )
        if enabled
        else dict(setups=[], decisions=[])
    )
    children = {s.setup_id: s for s in helper["setups"]}
    evidence = {d["parent_setup_id"]: d for d in helper["decisions"]}
    accepted, decisions = [], []
    for parent in sorted(
        candidates, key=lambda s: (s.inversion_time, s.details["execution_priority"])
    ):
        d = evidence.get(parent.setup_id)
        required = rule.mode == "s04_required" and parent.details["source_family"] == "s04"
        allowed = not required or d is not None and d["reason"] == "m15_protective_leg_applied"
        child = parent
        if d is not None and d["reason"] == "m15_protective_leg_applied":
            child = children[d["setup_id"]]
            stop = rounded(child.stop_loss, spec.tick_size, parent.direction == "short")
            child = replace(
                child,
                stop_loss=stop,
                take_profit=child.entry + 2.25 * (child.entry - stop),
                details=child.details | dict(execution_rule=parent.details["execution_rule"]),
            )
        decisions.append(
            dict(
                known_at=parent.inversion_time,
                parent_setup_id=parent.setup_id,
                setup_id=child.setup_id if allowed else None,
                source_family=parent.details["source_family"],
                allowed=allowed,
                reason="protection_disabled" if d is None else d["reason"],
                protection_evidence=d.copy() if d is not None else None,
            )
        )
        if allowed:
            accepted.append(child)
    merged = merge_sources(accepted)
    return dict(
        setups=merged["setups"], protection_decisions=decisions, merge_decisions=merged["decisions"]
    )
