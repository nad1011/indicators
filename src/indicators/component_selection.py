"""Signal component gates and the user's average monthly return criterion."""

import math
from dataclasses import dataclass

# group, component, valid original points, minimum and optional exact match.
ATOMS = dict(
    anchor=("sweep", "source", (8, 15), 15, 15),
    local=("sweep", "source", (8, 15), 8, 8),
    penetration=("sweep", "penetration", (2, 5), 5, None),
    reclaim=("sweep", "reclaim", (2, 5), 5, None),
    mss_body=("mss", "body", (0, 5, 10, 15), 10, None),
    mss_full_body=("mss", "body", (0, 5, 10, 15), 15, None),
    mss_range=("mss", "body_range", (0, 3, 5), 5, None),
    mss_break=("mss", "break_distance", (2, 5), 5, None),
    distance=("plan", "distance", (0, 5), 5, None),
    rr=("plan", "rr", (4, 7, 10), 10, None),
)


def snapshot(setup):
    result = {}
    for name, (group, key, valid, minimum, exact) in ATOMS.items():
        section = setup.score.get(group)
        value = section.get(key) if isinstance(section, dict) else None
        if type(value) not in (int, float) or not math.isfinite(value) or value not in valid:
            result[name] = None
        else:
            result[name] = value == exact if exact is not None else value >= minimum
    return result


@dataclass(frozen=True)
class ComponentGate:
    atoms: tuple[str, ...]

    def __post_init__(self):
        if (
            len(set(self.atoms)) != len(self.atoms)
            or any(a not in ATOMS for a in self.atoms)
            or {"anchor", "local"} <= set(self.atoms)
        ):
            raise ValueError("unknown, repeated or contradictory component predicate")
        object.__setattr__(self, "atoms", tuple(sorted(self.atoms)))

    def allows(self, features):
        return all(features.get(a) is True for a in self.atoms)


def monthly_goal(total_r, months):
    if not math.isfinite(total_r) or not math.isfinite(months) or months <= 0:
        raise ValueError("finite R and positive finite duration required")
    average = total_r / months
    return dict(
        passed=average >= 3,
        average_r_per_month=average,
        minimum_r_per_month=3,
        desired_r_per_month=5,
        desired_reached=average >= 5,
        reasons=[] if average >= 3 else ["average_net_r_below3_per_month"],
    )
