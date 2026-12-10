"""Fixed physical-priority merging of independent sources in one structural book."""

from dataclasses import dataclass, replace

from indicators.domain import stable_id
from indicators.h1_m5_management import rounded
from indicators.new_zone_structure import annotate
from indicators.s04_refinement import protect_setup


@dataclass(frozen=True)
class BookRule:
    sources: str = "both"
    full_sweep: bool = False
    cash_only: bool = False

    def __post_init__(self):
        if (
            self.sources not in ("s04", "opening", "both")
            or type(self.full_sweep) is not bool
            or type(self.cash_only) is not bool
            or self.cash_only
            or self.sources == "opening"
            and self.full_sweep
        ):
            raise ValueError("declared shared source policy required")

    @property
    def target_r(self):
        return 2.25


def prepare_source(parent, bars, spec, rule, family):
    if family not in ("s04", "opening") or rule.sources not in (family, "both"):
        raise ValueError("source family excluded by declared policy")
    child = parent
    if family == "s04":
        child = annotate(child, bars, spec)
        if rule.full_sweep:
            child = protect_setup(child, bars, spec, include_pivot=False)
    region = child.details["stop_regions"]["regional"]
    sign = 1 if child.direction == "long" else -1
    stop = rounded(
        (region["low"] if sign == 1 else region["high"])
        - sign * max(spec.tick_size, 0.25 * child.details["atr_inversion"]),
        spec.tick_size,
        sign == -1,
    )
    identity = stable_id("shared-source-book-v1", parent.setup_id, family, rule)
    return replace(
        child,
        setup_id=identity,
        stop_loss=stop,
        take_profit=child.entry + 2.25 * (child.entry - stop),
        actual_rr=2.25,
        details=child.details
        | dict(
            source_family=family,
            shared_parent_setup_id=parent.setup_id,
            execution_rule=rule,
            target_r=2.25,
            region_buffer_atr=0.25,
            campaign_region=region.copy(),
        ),
    )


def merge_sources(sources):
    physical = [(s.inversion_time, s.details["execution_priority"]) for s in sources]
    if len(set(physical)) != len(physical) or len({s.setup_id for s in sources}) != len(sources):
        raise ValueError("duplicate physical source identity")
    ordered = sorted(
        sources,
        key=lambda s: (
            s.inversion_time,
            s.details["execution_priority"],
            s.details.get("shared_parent_setup_id", s.setup_id),
        ),
    )
    chosen, decisions, seen = [], [], {}
    for s in ordered:
        key = (s.inversion_time, s.direction)
        selected = seen.get(key)
        if selected is None:
            chosen.append(s)
            seen[key] = s
        decisions.append(
            dict(
                known_at=s.inversion_time,
                setup_id=s.setup_id,
                source_family=s.details.get("source_family"),
                allowed=selected is None,
                reason="physical_priority_selected"
                if selected is None
                else "same_direction_source_collision",
                selected_setup_id=s.setup_id if selected is None else selected.setup_id,
            )
        )
    return dict(setups=chosen, decisions=decisions)
