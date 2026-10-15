"""Per-family fixed-target room refusal with immutable AE03 source identities."""

from dataclasses import dataclass

from indicators.shared_source_book import merge_sources
from indicators.target_liquidity_room import RoomRule, filter_source


@dataclass(frozen=True)
class SharedRoomRule:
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


def filter_sources(candidates, bars, spec, costs, rule, contexts):
    ordered = sorted(candidates, key=lambda s: (s.inversion_time, s.details["execution_priority"]))
    if any(s.details.get("source_family") not in ("s04", "opening") for s in ordered):
        raise ValueError("declared source family required")
    if len({s.setup_id for s in ordered}) != len(ordered):
        raise ValueError("duplicate source identity")
    decisions = {}
    for family in ("s04", "opening"):
        parents = [s for s in ordered if s.details["source_family"] == family]
        enabled = getattr(rule, family)
        result = filter_source(parents, bars, spec, costs, RoomRule(control=not enabled), contexts)
        # Reused helper children alter IDs/rule metadata. Only consume its journal;
        # actual account receives the exact original AE03 source objects.
        for d in result["decisions"]:
            decisions[d["parent_setup_id"]] = d | dict(source_family=family, gate_enabled=enabled)
    journal = [decisions[s.setup_id] for s in ordered]
    accepted = [s for s in ordered if decisions[s.setup_id]["allowed"]]
    merged = merge_sources(accepted)
    return dict(
        setups=merged["setups"], room_decisions=journal, merge_decisions=merged["decisions"]
    )
