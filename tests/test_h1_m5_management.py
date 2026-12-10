from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_structure import SPEC, START, candles

from indicators.domain import Setup
from indicators.h1_m5_management import episode, initialize, observe
from indicators.research import Costs
from indicators.research_search import CandleSeries

SPEC = replace(
    SPEC,
    tick_value=0.1,
    volume_min=0.01,
    volume_max=500,
    volume_step=0.01,
    account_currency="USD",
    economics_verified=True,
)


def signal():
    return Setup(
        "s",
        "NAS100",
        "long",
        START + timedelta(minutes=5),
        100,
        98,
        104.5,
        2.25,
        details=dict(
            atr_inversion=1, stop_regions={"ifvg": dict(id="z", low=98.1, high=99, known_at=START)}
        ),
    )


def test_actual_fill_target_and_full_position_exit():
    data = candles([(100, 100.1, 99.9, 100), (100.3, 106, 100, 105)], "M5")
    out = episode(signal(), CandleSeries(data), SPEC, Costs(), None)
    assert out["entry_price"] == 100.3
    assert out["initial_target"] == 105.5
    assert out["initial_gross_rr"] > 2
    assert out["exit_reason"] == "take_profit"
    assert out["partial_fills"] == []
    with pytest.raises(ValueError):
        episode(signal(), CandleSeries(data), SPEC, Costs(), None, target_r=2)


def test_unbounded_hold_financing_reserve_does_not_force_exit_or_fund_sizing():
    first = candles([(100, 100.1, 99.9, 100), (100, 100.2, 99.9, 100)], "M5")
    later = candles([(100, 100.2, 99.9, 100)], "M5", first[-1].close_time + timedelta(days=10))
    swap = dict(long=0.1, short=0.1, triple_weekday=4)
    out = episode(signal(), CandleSeries(first + later), SPEC, Costs(), swap)
    assert out["exit_time"] is None and out["exit_reason"] is None
    assert out["unresolved_open"] and out["uncertain"]
    assert out["financing_points"] > out["financing_reserve_points"]
    shorter = episode(signal(), CandleSeries(first), SPEC, Costs(), swap)
    assert out["budget_points"] == shorter["budget_points"]


def test_or_defense_requires_prior_closed_one_r_and_no_automatic_be():
    data = candles([(100, 100.2, 99.9, 100)] * 6 + [(100, 101, 99, 99.5)], "M5")
    state = initialize(signal(), data[1], SPEC, Costs(), None)
    state["entry_index"] = 1
    liquidity = observe(state, CandleSeries(data), 6, SPEC, "none", False)
    assert liquidity["liquidity_rejection"]
    assert not liquidity["be_allowed"]
    state["prior_closed_above_one_r"] = True
    liquidity = observe(state, CandleSeries(data), 6, SPEC, "none", False)
    assert liquidity["be_allowed"]
    state["continuation_zones"] = [
        dict(id="new-fvg", low=100, high=101, known_at=data[5].close_time, index=5)
    ]
    pull = candles([(100.9, 100.9, 100.1, 100.2)], "M5", data[-1].close_time)
    result = observe(state, CandleSeries(data + pull), 7, SPEC, "none", False)
    assert result["fvg_pullback"] and not result["liquidity_rejection"]
    assert result["be_allowed"]
    calm = candles([(100.2, 100.3, 100.1, 100.2)], "M5", data[-1].close_time)
    assert not observe(state, CandleSeries(data + calm), 7, SPEC, "none", False)["be_allowed"]


def test_same_bar_old_stop_wins_and_be_only_changes_following_bar():
    data = candles([(100, 100.1, 99.9, 100), (100, 105, 97, 104)], "M5")
    out = episode(signal(), CandleSeries(data), SPEC, Costs(), None, support_mode="breakout")
    assert out["exit_reason"] == "stop_loss"
    assert not out["management_updates"]


def test_short_fills_use_ask_to_close_and_bid_to_open():
    data = candles([(100, 100.1, 99.9, 100), (100, 101, 94, 95)], "M5")
    short = replace(
        signal(),
        direction="short",
        stop_loss=102,
        details=dict(
            atr_inversion=1,
            stop_regions={"ifvg": dict(id="z", low=101, high=101.9, known_at=START)},
        ),
    )
    out = episode(short, CandleSeries(data), SPEC, Costs(spread_points=1), None)
    assert out["entry_price"] == 100
    assert out["exit_reason"] == "stop_loss"  # ask high102 hits stop before target


def test_gross_profit_before_exit_fee_is_distinct_from_net_r():
    data = candles([(100, 100.1, 99.9, 100), (100, 110, 100, 108)], "M5")
    out = episode(signal(), CandleSeries(data), SPEC, Costs(slippage_points=1), None)
    assert out["gross_exit_r"] >= 2.25
    assert out["pnl_points"] / out["budget_points"] < out["gross_exit_r"]


def test_supported_extension_does_not_expire_or_force_close():
    from indicators.h1_m5_management import manage, process_bar

    data = candles([(100, 100.1, 99.9, 100)] * 6 + [(100, 102.1, 100, 102)], "M5")
    state = initialize(signal(), data[1], SPEC, Costs(), None)
    state["entry_index"] = 1
    manage(state, CandleSeries(data), 6, SPEC, "breakout", False)
    assert state["active_target"] == 108
    tail = candles([(102, 102.1, 101.9, 102)] * 20, "M5", data[-1].close_time)
    full = CandleSeries(data + tail)
    for i in range(7, len(full.bars)):
        assert not process_bar(state, full.bars[i], SPEC)["exit"]
        manage(state, full, i, SPEC, "breakout", False)
    assert state["exit_time"] is None


def test_be_requires_previous_close_then_only_protects_next_bar():
    data = candles(
        [(100, 100.1, 99.9, 100)] * 6
        + [(100, 102.5, 100, 102.2), (102.2, 102.7, 101, 101.2), (101.2, 101.3, 99.9, 100)],
        "M5",
    )
    out = episode(signal(), CandleSeries(data), SPEC, Costs(), None)
    assert out["exit_reason"] == "breakeven_stop"
    assert out["exit_time"] == data[-1].close_time
    assert out["management_updates"][0]["armed_at"] == data[-2].close_time


def test_short_one_r_activation_uses_executable_ask_close():
    from indicators.h1_m5_management import manage

    short = replace(
        signal(),
        direction="short",
        details=dict(
            atr_inversion=1,
            stop_regions={"ifvg": dict(id="z", low=101, high=101.9, known_at=START)},
        ),
    )
    data = candles([(100, 100.1, 99.9, 100), (100, 100, 97.4, 97.5)], "M5")
    state = initialize(short, data[1], SPEC, Costs(spread_points=1), None)
    manage(state, CandleSeries(data), 1, SPEC, "none", False)
    assert not state["prior_closed_above_one_r"]


def test_new_stop_must_be_legal_at_liquidation_quote():
    data = candles([(100, 100.1, 99.9, 100), (97.5, 98, 97, 97.5)], "M5")
    with pytest.raises(ValueError, match="stop already breached"):
        initialize(signal(), data[1], SPEC, Costs(spread_points=1), None)
    short = replace(
        signal(),
        direction="short",
        details=dict(
            atr_inversion=1,
            stop_regions={"ifvg": dict(id="z", low=101, high=101.9, known_at=START)},
        ),
    )
    data = candles([(100, 100.1, 99.9, 100)] * 2, "M5")
    with pytest.raises(ValueError, match="stop already breached"):
        initialize(short, data[1], SPEC, Costs(spread_points=3), None)


def test_regional_trailing_needs_support_and_locks_above_two_gross_r():
    from indicators.h1_m5_management import manage

    data = candles(
        [
            (100, 100.1, 99.9, 100),
            (100, 100.1, 99.9, 100),
            (104, 104.2, 103.9, 104.1),
            (104.1, 105, 104, 104.9),
            (104.9, 105.2, 104.5, 105),
        ],
        "M5",
    )
    for mode, expected in (("none", False), ("continuation_fvg", True)):
        state = initialize(signal(), data[1], SPEC, Costs(), None)
        state["entry_index"] = 1
        state["active_target"] = 108
        manage(state, CandleSeries(data), 4, SPEC, mode, True)
        trailing = [u for u in state["management_updates"] if u["kind"] == "trailing_stop"]
        assert bool(trailing) is expected
        if trailing:
            assert (trailing[0]["stop"] - state["entry_price"]) / state["gross_risk_points"] > 2


def test_future_m5_changes_cannot_change_previous_management_orders():
    data = candles(
        [(100, 100.1, 99.9, 100)] * 6
        + [(100, 102.5, 100, 102.2), (102.2, 102.7, 101, 101.2), (101.2, 101.3, 100.1, 100.5)],
        "M5",
    )
    a = episode(signal(), CandleSeries(data), SPEC, Costs(), None)
    alt = data[:-1] + [replace(data[-1], high=110, low=97, close=105)]
    b = episode(signal(), CandleSeries(alt), SPEC, Costs(), None)
    cutoff = data[-1].open_time
    assert [e for e in a["management_updates"] if e["armed_at"] <= cutoff] == [
        e for e in b["management_updates"] if e["armed_at"] <= cutoff
    ]
