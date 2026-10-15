"""Predeclared completed H1 consensus gates before unchanged physical merge."""

from bisect import bisect_right
from dataclasses import dataclass

from indicators.shared_source_book import merge_sources


@dataclass(frozen=True)
class TrendGateRule:
    s04: bool = False
    opening: bool = False

    def __post_init__(self):
        if type(self.s04) is not bool or type(self.opening) is not bool:
            raise ValueError("declared boolean family gates required")

    @property
    def cash_only(self):
        return False

    @property
    def target_r(self):
        return 2.25


def filter_sources(candidates, contexts, symbol, rule):
    clocks = [c["observed_at"] for c in contexts]
    if clocks != sorted(set(clocks)):
        raise ValueError("ordered unique completed H1 context required")
    decisions, accepted = [], []
    ordered = sorted(candidates, key=lambda s: (s.inversion_time, s.details["execution_priority"]))
    for source in ordered:
        family = source.details.get("source_family")
        if (
            family not in ("s04", "opening")
            or source.direction not in ("long", "short")
            or source.symbol != symbol
        ):
            raise ValueError("matching source family, direction and symbol required")
        index = bisect_right(clocks, source.inversion_time) - 1
        context = contexts[index] if index >= 0 else None
        boundary = source.inversion_time.replace(minute=0, second=0, microsecond=0)
        fresh = context is not None and context["observed_at"] >= boundary
        aligned = fresh and context.get("dual_direction") == source.direction
        enabled = getattr(rule, family)
        allowed = not enabled or aligned
        decisions.append(
            dict(
                known_at=source.inversion_time,
                setup_id=source.setup_id,
                source_family=family,
                gate_enabled=enabled,
                allowed=allowed,
                reason="h1_consensus_pass"
                if enabled and aligned
                else "h1_consensus_rejected"
                if enabled
                else "h1_consensus_disabled",
                fresh=fresh,
                aligned=aligned,
                h1_context=context.copy() if context is not None else None,
            )
        )
        if allowed:
            accepted.append(source)
    merged = merge_sources(accepted)
    return dict(
        setups=merged["setups"], trend_decisions=decisions, merge_decisions=merged["decisions"]
    )
