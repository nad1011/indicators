from dataclasses import replace
from datetime import timedelta

import pytest
from test_activity_confirmed_zone import fixture
from test_h1_m5_account import SPEC
from test_h1_m5_structure import candles

from indicators.domain import canonical_json
from indicators.fixed_structure_account import initialize
from indicators.research import Costs


def ready(short=False, spread=0):
    bars, parents = fixture(short)
    bars += candles([(100.1, 100.2, 100, 100.1)], "M5", bars[-1].close_time)
    if short:
        bars[-1] = replace(bars[-1], open=199.9, high=200, low=199.8, close=199.9)
    costs = Costs(spread_points=spread)
    state = initialize(
        parents[-1], bars[-1], SPEC, costs, None, target_r=2.25, stop_mode="regional"
    )
    return bars, parents, costs, state


def refs(parents, price, side):
    clock = parents[-1].inversion_time
    return [
        dict(
            observed_at=clock,
            levels=[
                dict(
                    id="known-obstacle",
                    side=side,
                    price=price,
                    known_at=clock,
                    formed_at=clock - timedelta(minutes=10),
                    kind="pivot",
                    timeframe="M5",
                )
            ],
        )
    ]


@pytest.mark.parametrize("short", [False, True])
def test_fixed_target_at_obstacle_allowed_beyond_obstacle_denied(short):
    from indicators.target_liquidity_room import RoomRule, filter_source

    bars, parents, costs, state = ready(short)
    sign = -1 if short else 1
    side = "low" if short else "high"
    price = state["initial_target"] - (state["costs"].spread_points if short else 0)
    out = filter_source(parents, bars, SPEC, costs, RoomRule(), refs(parents, price, side))
    assert out["setups"]
    child = out["setups"][-1]
    for field in (
        "atr_inversion",
        "m5_structure",
        "campaign_evidence",
        "campaign_region",
        "stop_regions",
        "execution_priority",
    ):
        assert child.details[field] == parents[-1].details[field]
    assert child.stop_loss == parents[-1].stop_loss and child.take_profit == parents[-1].take_profit
    closer = price - sign * SPEC.tick_size
    out = filter_source(parents, bars, SPEC, costs, RoomRule(), refs(parents, closer, side))
    assert not out["setups"]
    assert out["decisions"][-1]["reason"] == "fixed_target_beyond_known_liquidity"


def test_no_obstacle_or_obstacle_behind_entry_is_explicit_pass():
    from indicators.target_liquidity_room import RoomRule, filter_source

    bars, parents, costs, state = ready()
    for context in (
        [],
        refs(parents, state["entry_price"] - 1, "high"),
        refs(parents, state["entry_price"] + 1, "low"),
    ):
        out = filter_source(parents, bars, SPEC, costs, RoomRule(), context)
        assert out["setups"]
        assert out["decisions"][-1]["reason"] == "no_known_obstacle"


def test_short_obstacle_converts_bid_to_executable_ask():
    from indicators.target_liquidity_room import RoomRule, filter_source

    bars, parents, costs, state = ready(True, spread=0.5)
    ctx = refs(parents, state["initial_target"] - 0.5, "low")
    out = filter_source(parents, bars, SPEC, costs, RoomRule(), ctx)
    assert out["setups"]
    e = out["decisions"][-1]["evidence"]
    assert e["short_obstacle_ask_adjustment"] == 0.5
    assert e["obstacle_execution_quote"] == state["initial_target"]
    ctx[0]["levels"][0]["price"] += 0.1
    assert not filter_source(parents, bars, SPEC, costs, RoomRule(), ctx)["setups"]


@pytest.mark.parametrize("case", ["missing", "gap"])
def test_missing_or_gapped_next_open_cannot_fill(case):
    from indicators.target_liquidity_room import RoomRule, filter_source

    bars, parents, costs, _ = ready()
    if case == "missing":
        bars = bars[:-1]
    else:
        bars[-1] = replace(bars[-1], open_time=bars[-1].open_time + timedelta(minutes=5))
    assert not filter_source(parents, bars, SPEC, costs, RoomRule(), [])["setups"]


def test_next_bar_future_ohlc_cannot_change_room_gate():
    from indicators.target_liquidity_room import RoomRule, filter_source

    bars, parents, costs, state = ready()
    ctx = refs(parents, state["initial_target"] + 1, "high")
    before = filter_source(parents, bars, SPEC, costs, RoomRule(), ctx)
    bars[-1] = replace(bars[-1], high=999, low=1, close=800, volume=99999)
    assert canonical_json(before) == canonical_json(
        filter_source(parents, bars, SPEC, costs, RoomRule(), ctx)
    )


def test_historical_spread_floor_matches_actual_account_quotes():
    import math

    from indicators.target_liquidity_room import RoomRule, filter_source

    bars, parents, _, _ = ready()
    costs = Costs("the5ers_historical_spread", use_historical_spread=True)
    spec = replace(SPEC, point=0.01)
    bars[-1] = replace(bars[-1], spread=0)
    a = filter_source(parents, bars, spec, costs, RoomRule(), [])
    bars[-1] = replace(bars[-1], spread=math.ceil(1.52 / spec.point))
    b = filter_source(parents, bars, spec, costs, RoomRule(), [])
    assert canonical_json(a) == canonical_json(b)


def test_future_reference_context_cannot_deny_past_and_h1_is_optional():
    from indicators.target_liquidity_room import RoomRule, filter_source

    bars, parents, costs, state = ready()
    ctx = refs(parents, state["entry_price"] + 1, "high")
    future = [ctx[0] | dict(observed_at=ctx[0]["observed_at"] + timedelta(hours=1))]
    assert filter_source(parents, bars, SPEC, costs, RoomRule(), future)["setups"]
    assert filter_source(parents, bars, SPEC, costs, RoomRule(), [], ctx)["setups"]
    assert not filter_source(parents, bars, SPEC, costs, RoomRule(h1_pivots=True), [], ctx)[
        "setups"
    ]


def test_first_penetration_consumes_pivot_before_new_pivot_confirmation():
    from indicators.target_liquidity_room import obstacles

    bars = candles(
        [
            (100, 101, 99, 100),
            (100, 101, 99, 100),
            (100, 103, 99, 100),
            (100, 101, 99, 100),
            (100, 101, 99, 100),
            (100, 103.1, 99, 102),
        ],
        "M5",
    )
    out = obstacles(bars, SPEC)
    assert not out["context_events"][3]["levels"]
    assert out["context_events"][4]["levels"][0]["price"] == 103
    assert not out["context_events"][5]["levels"]
    assert any(d["reason"] == "first_reference_penetration" for d in out["decisions"])


def test_daily_at_close_is_not_retroactively_swept_and_new_day_replaces_old():
    from indicators.target_liquidity_room import obstacles

    bars = candles([(100, 102, 99, 100)] * 3, "M5")
    a = dict(
        id="day1",
        side="high",
        price=101,
        known_at=bars[0].close_time,
        valid_until=bars[0].close_time + timedelta(hours=96),
        kind="daily",
        source="day",
    )
    b = a | dict(id="day2", known_at=bars[2].close_time, price=105)
    out = obstacles(bars, SPEC, [a, b])
    assert [z["id"] for z in out["context_events"][0]["levels"]] == ["day1"]
    assert not out["context_events"][1]["levels"]
    assert [z["id"] for z in out["context_events"][2]["levels"]] == ["day2"]


def test_gap_clears_pivots_but_retains_daily_and_prefix_is_exact():
    from indicators.target_liquidity_room import obstacles

    bars = candles(
        [
            (100, 101, 99, 100),
            (100, 101, 99, 100),
            (100, 103, 99, 100),
            (100, 101, 99, 100),
            (100, 101, 99, 100),
        ],
        "M5",
    )
    day = dict(
        id="day",
        side="high",
        price=110,
        known_at=bars[0].open_time,
        valid_until=bars[0].open_time + timedelta(hours=96),
        kind="daily",
        source="day",
    )
    bars += candles([(100, 101, 99, 100)], "M5", bars[-1].close_time + timedelta(minutes=5))
    full = obstacles(bars, SPEC, [day])
    assert len(full["context_events"][-2]["levels"]) == 2
    assert [z["id"] for z in full["context_events"][-1]["levels"]] == ["day"]
    assert canonical_json(obstacles(bars[:-1], SPEC, [day])["context_events"]) == canonical_json(
        full["context_events"][:-1]
    )


def test_control_is_exact_parent_and_ifvg_only_filter_explicit():
    from indicators.target_liquidity_room import RoomRule, filter_source

    bars, parents, costs, _ = ready()
    assert (
        filter_source(parents, bars, SPEC, costs, RoomRule(control=True), [])["setups"] == parents
    )
    blocked = [replace(p, details=p.details | dict(source_kind="order_block")) for p in parents]
    out = filter_source(blocked, bars, SPEC, costs, RoomRule(h1_pivots=True, ifvg_only=True), [])
    assert not out["setups"] and out["decisions"][-1]["reason"] == "excluded_order_block"


def test_rule_fixed_target_and_typed_options():
    from indicators.target_liquidity_room import RoomRule

    assert RoomRule().target_r == 2.25 and RoomRule().cash_only is False
    for field in ("control", "h1_pivots", "ifvg_only"):
        with pytest.raises(ValueError):
            RoomRule(**{field: 1})
    with pytest.raises(ValueError):
        RoomRule(control=True, h1_pivots=True)
