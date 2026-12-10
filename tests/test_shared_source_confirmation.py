from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC
from test_h1_m5_structure import candles

from indicators.domain import Setup, canonical_json


def example(short=False, family="s04", priority="a"):
    bar = candles([(100, 104, 96, 102)], "M5")[0]
    if short:
        bar = replace(bar, open=100, high=104, low=96, close=98)
    s = Setup(
        "source-" + family,
        "NAS100",
        "short" if short else "long",
        bar.close_time,
        bar.close,
        106 if short else 94,
        80 if short else 120,
        2.25,
        details=dict(
            source_family=family,
            atr_inversion=8.0,
            execution_priority=priority,
            shared_parent_setup_id="parent-" + family,
        ),
    )
    return s, bar


@pytest.mark.parametrize("short", [False, True])
def test_original_atr_body_and_favorable_quarter_inclusive_mirrored(short):
    from indicators.shared_source_confirmation import qualify

    s, b = example(short)
    q = qualify(s, b, SPEC)
    assert q["qualified"] and q["body"] == 2 and q["body_threshold"] == 2
    assert q["close_threshold"] == (98 if short else 102)
    inside = replace(b, close=98.01 if short else 101.99)
    assert not qualify(s, inside, SPEC)["qualified"]
    doji = replace(b, open=b.close)
    assert not qualify(s, doji, SPEC)["qualified"]
    larger = replace(s, details=s.details | dict(atr_inversion=8.01))
    assert not qualify(larger, b, SPEC)["qualified"]


def test_family_gates_preserve_exact_source_objects_and_disabled_control():
    from indicators.shared_source_confirmation import ConfirmationRule, filter_sources

    s, b = example()
    weak = replace(b, close=101)
    s = replace(s, entry=101)
    opening = replace(
        s,
        setup_id="opening",
        details=s.details | dict(source_family="opening", execution_priority="b"),
    )
    control = filter_sources([s, opening], [weak], SPEC, ConfirmationRule())
    assert control["setups"] == [s]
    assert control["setups"][0] is s
    out = filter_sources([s, opening], [weak], SPEC, ConfirmationRule(s04=True))
    assert out["setups"] == [opening]
    assert [d["allowed"] for d in out["quality_decisions"]] == [False, True]
    assert filter_sources([s, opening], [weak], SPEC, ConfirmationRule(opening=True))["setups"] == [
        s
    ]
    assert not filter_sources([s, opening], [weak], SPEC, ConfirmationRule(s04=True, opening=True))[
        "setups"
    ]


def test_gate_precedes_collision_and_same_clock_opposite_direction_is_retained():
    from indicators.shared_source_confirmation import ConfirmationRule, filter_sources

    weak, b = example(family="s04", priority="a")
    weak = replace(weak, details=weak.details | dict(atr_inversion=9))
    strong = replace(
        weak,
        setup_id="opening",
        details=weak.details
        | dict(source_family="opening", atr_inversion=8, execution_priority="z"),
    )
    out = filter_sources([strong, weak], [b], SPEC, ConfirmationRule(s04=True, opening=True))
    assert out["setups"] == [strong]
    assert len(out["merge_decisions"]) == 1
    opposite = replace(
        strong,
        setup_id="opposite",
        direction="short",
        details=strong.details | dict(execution_priority="q"),
    )
    assert len(filter_sources([strong, opposite], [b], SPEC, ConfirmationRule())["setups"]) == 2


def test_future_bars_source_prefix_and_missing_source_bar():
    from indicators.shared_source_confirmation import ConfirmationRule, filter_sources

    s, b = example()
    later = replace(b, open_time=b.close_time, close=103)
    t = replace(
        s,
        setup_id="later",
        inversion_time=later.close_time,
        details=s.details | dict(execution_priority="b"),
    )
    p = filter_sources([s], [b], SPEC, ConfirmationRule(s04=True))
    f = filter_sources([t, s], [b, later], SPEC, ConfirmationRule(s04=True))
    assert canonical_json(p["setups"]) == canonical_json(
        [x for x in f["setups"] if x.inversion_time <= b.close_time]
    )
    assert canonical_json(p["quality_decisions"]) == canonical_json(
        [d for d in f["quality_decisions"] if d["known_at"] <= b.close_time]
    )
    with pytest.raises(ValueError, match="source"):
        filter_sources(
            [s],
            [replace(b, open_time=b.open_time + timedelta(minutes=5))],
            SPEC,
            ConfirmationRule(),
        )


def test_declared_rule_and_family_validation():
    from indicators.shared_source_confirmation import ConfirmationRule, qualify

    assert ConfirmationRule().target_r == 2.25
    assert ConfirmationRule().cash_only is False
    with pytest.raises(ValueError):
        ConfirmationRule(s04=1)
    s, b = example(family="other")
    with pytest.raises(ValueError):
        qualify(s, b, SPEC)
