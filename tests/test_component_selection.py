from dataclasses import replace
from datetime import UTC, datetime

import pytest

from indicators.component_selection import ComponentGate, monthly_goal, snapshot
from indicators.domain import Setup


def setup():
    return Setup(
        "x",
        "NAS100",
        "long",
        datetime(2026, 1, 1, tzinfo=UTC),
        100,
        90,
        120,
        2,
        score=dict(
            sweep=dict(source=15, penetration=5, reclaim=5),
            mss=dict(body=10, body_range=5, break_distance=5),
            plan=dict(rr=10, distance=5),
        ),
        total=65,
    )


def test_components_do_not_rely_on_total_tier_or_smt_bonus():
    s = setup()
    f = snapshot(s)
    assert f == dict(
        anchor=True,
        local=False,
        penetration=True,
        reclaim=True,
        mss_body=True,
        mss_full_body=False,
        mss_range=True,
        mss_break=True,
        distance=True,
        rr=True,
    )
    assert (
        snapshot(
            replace(
                s,
                total=100,
                tier="S",
                smt_status="divergent",
                entry=999,
                take_profit=2000,
                details={"future": 99},
            )
        )
        == f
    )
    assert ComponentGate(("anchor", "mss_body")).allows(f)
    assert not ComponentGate(("anchor", "mss_full_body")).allows(f)
    assert ComponentGate(()).allows({})


def test_missing_invalid_and_low_components_fail_required_conjunctions():
    for invalid in [None, True, float("nan"), float("inf"), 999, "15"]:
        s = setup()
        s.score["sweep"]["source"] = invalid
        f = snapshot(s)
        assert f["anchor"] is None
        assert not ComponentGate(("anchor",)).allows(f)
    assert not ComponentGate(("anchor", "reclaim")).allows(dict(anchor=True))
    assert not ComponentGate(("anchor",)).allows(dict(anchor=1))
    s = setup()
    s.score["sweep"].pop("reclaim")
    assert snapshot(s)["reclaim"] is None
    assert ComponentGate(("anchor",)).allows(snapshot(s))
    assert not ComponentGate(("reclaim",)).allows(snapshot(s))
    assert not ComponentGate(("anchor",)).allows(snapshot(replace(s, score={})))


def test_invalid_rule_declarations_are_rejected():
    for atoms in [("future_r",), ("anchor", "anchor"), ("anchor", "local")]:
        with pytest.raises(ValueError):
            ComponentGate(atoms)


def test_monthly_target_uses_full_duration_and_includes_boundary():
    assert monthly_goal(180, 60) == dict(
        passed=True,
        average_r_per_month=3,
        minimum_r_per_month=3,
        desired_r_per_month=5,
        desired_reached=False,
        reasons=[],
    )
    assert monthly_goal(300, 60)["desired_reached"]
    assert not monthly_goal(179.99, 60)["passed"]
    assert not monthly_goal(-20, 60)["passed"]
    assert monthly_goal(21, 7)["passed"]
    for r, months in [(1, 0), (1, -1), (1, float("nan")), (float("inf"), 60)]:
        with pytest.raises(ValueError):
            monthly_goal(r, months)
