from dataclasses import replace
from datetime import timedelta

import pytest
from test_shared_source_confirmation import example

from indicators.domain import canonical_json


def context(source, *, dual=None, slope=None, clock=None):
    return dict(
        observed_at=clock or source.inversion_time,
        dual_direction=dual,
        slope_direction=slope,
        ema20=100,
        ema50=99,
        observed_hours=100,
    )


@pytest.mark.parametrize("short", [False, True])
def test_dual_consensus_not_slope_and_exact_original_object(short):
    from indicators.shared_source_trend import TrendGateRule, filter_sources

    s, _ = example(short, family="opening")
    direction = s.direction
    c = context(s, slope=direction)
    assert not filter_sources([s], [c], "NAS100", TrendGateRule(opening=True))["setups"]
    c["dual_direction"] = direction
    out = filter_sources([s], [c], "NAS100", TrendGateRule(opening=True))
    assert out["setups"][0] is s
    assert canonical_json(out["setups"][0]) == canonical_json(s)
    assert out["trend_decisions"][0]["h1_context"] == c


def test_latest_completed_hour_boundary_future_stale_and_missing():
    from indicators.shared_source_trend import TrendGateRule, filter_sources

    s, _ = example()
    s = replace(s, inversion_time=s.inversion_time.replace(minute=0))
    rule = TrendGateRule(s04=True)
    old = context(s, dual="long", clock=s.inversion_time - timedelta(hours=1))
    now = context(s, dual="long")
    future = context(s, dual="short", clock=s.inversion_time + timedelta(hours=1))
    assert filter_sources([s], [old, now, future], "NAS100", rule)["setups"] == [s]
    assert not filter_sources([s], [old, future], "NAS100", rule)["setups"]
    assert not filter_sources([s], [], "NAS100", rule)["setups"]
    later = replace(s, inversion_time=s.inversion_time + timedelta(minutes=55))
    assert filter_sources([later], [now], "NAS100", rule)["setups"] == [later]


def test_family_gate_before_collision_and_disabled_control():
    from indicators.shared_source_trend import TrendGateRule, filter_sources

    s, _ = example(family="s04", priority="a")
    opening = replace(
        s, setup_id="o", details=s.details | dict(source_family="opening", execution_priority="z")
    )
    c = context(s, dual="short")
    out = filter_sources([opening, s], [c], "NAS100", TrendGateRule(s04=True))
    assert out["setups"] == [opening]
    assert len(out["merge_decisions"]) == 1
    assert filter_sources([opening, s], [], "NAS100", TrendGateRule())["setups"] == [s]
    assert not filter_sources([opening, s], [c], "NAS100", TrendGateRule(s04=True, opening=True))[
        "setups"
    ]


def test_prefix_context_journals_and_sources_immutable():
    from indicators.shared_source_trend import TrendGateRule, filter_sources

    s, _ = example()
    later = replace(s, setup_id="later", inversion_time=s.inversion_time + timedelta(hours=1))
    c = context(s, dual="long")
    future = context(later, dual="short")
    rule = TrendGateRule(s04=True)
    full = filter_sources([s, later], [c, future], "NAS100", rule)
    prefix = filter_sources([s], [c], "NAS100", rule)
    assert full["setups"] == prefix["setups"]
    assert full["trend_decisions"][:1] == prefix["trend_decisions"]
    assert "h1_context" not in s.details


def test_policy_and_malformed_context_sources():
    from indicators.shared_source_trend import TrendGateRule, filter_sources

    with pytest.raises(ValueError):
        TrendGateRule(s04=1)
    s, _ = example()
    c = context(s, dual="long")
    assert TrendGateRule().target_r == 2.25 and not TrendGateRule().cash_only
    for contexts in ([c, c], [context(s, clock=s.inversion_time + timedelta(hours=1)), c]):
        with pytest.raises(ValueError):
            filter_sources([s], contexts, "NAS100", TrendGateRule())
    for bad in (
        replace(s, symbol="X"),
        replace(s, direction="bad"),
        replace(s, details=s.details | dict(source_family="bad")),
    ):
        with pytest.raises(ValueError):
            filter_sources([bad], [c], "NAS100", TrendGateRule())
