from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC
from test_h1_m5_structure import candles
from test_shared_source_m5_protection import fixture

from indicators.domain import canonical_json


def example(short=False):
    bars, s = fixture(short)
    sign = -1 if short else 1
    edge = 98 if short else 102
    s = replace(
        s,
        details=s.details
        | dict(
            source_family="opening",
            m5_structure=s.details["m5_structure"]
            | dict(broken=dict(price=edge, formed_at=bars[0].close_time)),
        ),
    )
    right = candles(
        [(edge, edge + 3, edge - 3, edge + sign * SPEC.tick_size)], "M5", bars[-1].close_time
    )[0]
    return bars, s, right


def test_disabled_and_s04_preserve_original_objects():
    from indicators.opening_followthrough import follow_sources

    bars, s, right = example()
    out = follow_sources([s], bars + [right], SPEC, enabled=False)
    assert out["setups"] == [s] and out["setups"][0] is s
    s04 = replace(s, details=s.details | dict(source_family="s04"))
    assert follow_sources([s04], bars + [right], SPEC, enabled=True)["setups"][0] is s04


@pytest.mark.parametrize("short", [False, True])
def test_mirrored_tick_boundary_whole_wick_union_and_original_tokens(short):
    from indicators.opening_followthrough import follow_sources

    bars, s, right = example(short)
    right = replace(right, high=107, low=93)
    before = canonical_json(s)
    out = follow_sources([s], bars + [right], SPEC, enabled=True)
    child = out["setups"][0]
    assert child.inversion_time == right.close_time and child.entry == right.close
    assert child.details["campaign_region"]["low"] == 93
    assert child.details["campaign_region"]["high"] == 107
    assert child.stop_loss == (109 if short else 91)
    assert child.take_profit == child.entry + 2.25 * (child.entry - child.stop_loss)
    assert child.setup_id != s.setup_id
    for k in (
        "atr_inversion",
        "m5_structure",
        "campaign_evidence",
        "execution_priority",
        "shared_parent_setup_id",
        "execution_rule",
    ):
        assert child.details[k] == s.details[k]
    assert canonical_json(s) == before
    assert [d["reason"] for d in out["follow_decisions"]] == [
        "awaiting_exact_follow_bar",
        "opening_followthrough_confirmed",
    ]
    edge = s.details["m5_structure"]["broken"]["price"]
    bad = replace(right, close=edge)
    assert not follow_sources([s], bars + [bad], SPEC, enabled=True)["setups"]


def test_weak_first_bar_consumes_no_later_retry_and_prefix_is_causal():
    from indicators.opening_followthrough import follow_sources

    bars, s, right = example()
    weak = replace(right, open=right.close)
    later = candles([(102, 110, 101, 109)], "M5", weak.close_time)
    prefix = follow_sources([s], bars, SPEC, enabled=True)
    full = follow_sources([s], bars + [weak] + later, SPEC, enabled=True)
    assert not prefix["setups"] and not full["setups"]
    assert prefix["follow_decisions"] == [
        d for d in full["follow_decisions"] if d["known_at"] <= s.inversion_time
    ]
    assert len(full["follow_decisions"]) == 2
    assert full["follow_decisions"][-1]["reason"] == "opening_followthrough_refused"


def test_gap_refuses_at_observed_time_missing_stays_pending_and_duplicates_fail():
    from indicators.opening_followthrough import follow_sources

    bars, s, right = example()
    gap = replace(right, open_time=right.open_time + timedelta(minutes=5))
    out = follow_sources([s], bars + [gap], SPEC, enabled=True)
    assert not out["setups"]
    assert out["follow_decisions"][-1]["known_at"] == gap.open_time
    assert out["follow_decisions"][-1]["reason"] == "opening_followthrough_gap"
    with pytest.raises(ValueError, match="duplicate"):
        follow_sources([s, replace(s, setup_id="other")], bars, SPEC, enabled=True)
    with pytest.raises(ValueError):
        follow_sources([s], bars, SPEC, enabled=1)
    with pytest.raises(ValueError, match="source"):
        follow_sources([s], bars[:-1], SPEC, enabled=True)


@pytest.mark.parametrize("bad", ["direction", "atr", "future_boundary"])
def test_malformed_original_source_cannot_hide_behind_refusal(bad):
    from indicators.opening_followthrough import follow_sources

    bars, s, right = example()
    if bad == "direction":
        s = replace(s, direction="unknown")
    elif bad == "atr":
        s = replace(s, details=s.details | dict(atr_inversion=0))
    else:
        structure = s.details["m5_structure"] | dict(
            broken=dict(price=102, formed_at=right.close_time)
        )
        s = replace(s, details=s.details | dict(m5_structure=structure))
    weak = replace(right, open=right.close)
    with pytest.raises(ValueError):
        follow_sources([s], bars + [weak], SPEC, enabled=True)
