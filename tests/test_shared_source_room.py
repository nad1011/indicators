from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC
from test_target_liquidity_room import ready, refs

from indicators.domain import canonical_json


def fixture(short=False, spread=0):
    bars, parents, costs, state = ready(short, spread)
    source = parents[-1]
    source = replace(source, details=source.details | dict(source_family="s04"))
    opening = replace(
        source,
        setup_id="opening",
        details=source.details | dict(source_family="opening", execution_priority="zzzz"),
    )
    return bars, source, opening, costs, state


@pytest.mark.parametrize("short", [False, True])
def test_mirrored_equality_original_objects_and_per_family_refusal(short):
    from indicators.shared_source_room import SharedRoomRule, filter_sources

    bars, source, opening, costs, state = fixture(short)
    price = state["initial_target"]
    ctx = refs([source], price, "low" if short else "high")
    result = filter_sources([source], bars, SPEC, costs, SharedRoomRule(s04=True), ctx)
    assert result["setups"][0] is source
    ctx[0]["levels"][0]["price"] += SPEC.tick_size * (1 if short else -1)
    assert not filter_sources([source], bars, SPEC, costs, SharedRoomRule(s04=True), ctx)["setups"]
    out = filter_sources([source, opening], bars, SPEC, costs, SharedRoomRule(s04=True), ctx)
    assert out["setups"][0] is opening
    assert [d["allowed"] for d in out["room_decisions"]] == [False, True]
    assert filter_sources([source, opening], bars, SPEC, costs, SharedRoomRule(), ctx)[
        "setups"
    ] == [source]


def test_short_ask_and_future_open_bar_hlc_invariance():
    from indicators.shared_source_room import SharedRoomRule, filter_sources

    bars, source, _, costs, state = fixture(True, 0.5)
    ctx = refs([source], state["initial_target"] - 0.5, "low")
    rule = SharedRoomRule(s04=True)
    before = filter_sources([source], bars, SPEC, costs, rule, ctx)
    assert before["setups"]
    assert before["room_decisions"][0]["evidence"]["short_obstacle_ask_adjustment"] == 0.5
    bars[-1] = replace(bars[-1], high=999, low=1, close=800, volume=9999)
    assert canonical_json(before) == canonical_json(
        filter_sources([source], bars, SPEC, costs, rule, ctx)
    )


def test_missing_next_open_and_strict_causal_prefix():
    from indicators.shared_source_room import SharedRoomRule, filter_sources

    bars, source, _, costs, _ = fixture()
    rule = SharedRoomRule(s04=True)
    assert not filter_sources([source], bars[:-1], SPEC, costs, rule, [])["setups"]
    assert (
        filter_sources([source], bars[:-1], SPEC, costs, SharedRoomRule(), [])["setups"][0]
        is source
    )
    out = filter_sources([source], bars, SPEC, costs, rule, [])
    later = replace(bars[-1], open_time=bars[-1].open_time + timedelta(minutes=5))
    future = dict(
        observed_at=later.close_time,
        levels=[dict(side="high", price=101, known_at=later.close_time)],
    )
    full = filter_sources([source], bars + [later], SPEC, costs, rule, [future])
    assert canonical_json(out) == canonical_json(full)


def test_declared_policy_validation():
    from indicators.shared_source_room import SharedRoomRule, filter_sources

    assert SharedRoomRule().target_r == 2.25 and SharedRoomRule().cash_only is False
    with pytest.raises(ValueError):
        SharedRoomRule(s04=1)
    bars, source, _, costs, _ = fixture()
    bad = replace(source, details=source.details | dict(source_family="other"))
    with pytest.raises(ValueError):
        filter_sources([bad], bars, SPEC, costs, SharedRoomRule(), [])
