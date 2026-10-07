from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import START, candles, signal
from test_h1_m5_management import SPEC

from indicators.h1_m5_limit_entry import ContextTimeline, LimitRule, episode
from indicators.research import Costs
from indicators.research_search import CandleSeries


def setup():
    s = signal()
    return replace(
        s,
        zone_low=98.5,
        zone_high=99.5,
        details=s.details
        | dict(h1_structure=dict(direction="long", structure_known_at=START, observed_at=START)),
    )


def events():
    return [dict(direction="long", structure_known_at=START, observed_at=START)]


def test_limit_price_fixed_from_known_zone_and_future_prices_never_choose_entry():
    rows = candles(
        [
            (100, 100.1, 99.9, 100),
            (100, 100.2, 99.7, 100),
            (100, 100.1, 99.4, 99.7),
            (99.7, 104, 99.5, 103),
        ],
        "M5",
    )
    out = episode(setup(), CandleSeries(rows), events(), SPEC, Costs(), None, LimitRule("near", 6))
    assert out["limit_price"] == 99.5
    assert out["entry_price"] == 99.5
    assert out["entry_time"] == rows[2].open_time
    assert not out["entry_at_open"]
    alt = rows[:-1] + [replace(rows[-1], high=1000, low=1, close=900)]
    changed = episode(
        setup(), CandleSeries(alt), events(), SPEC, Costs(), None, LimitRule("near", 6)
    )
    assert changed["entry_price"] == out["entry_price"]
    assert changed["limit_price"] == out["limit_price"]


def test_long_ask_touch_and_same_bar_target_ambiguity_are_conservative():
    rows = candles([(100, 100.1, 99.9, 100), (100, 105, 99.5, 100)], "M5")
    out = episode(
        setup(),
        CandleSeries(rows),
        events(),
        SPEC,
        Costs(spread_points=0.1),
        None,
        LimitRule("near", 6),
    )
    assert out["status"] == "pending_at_data_end"
    rows[1] = replace(rows[1], low=99.3)
    out = episode(
        setup(),
        CandleSeries(rows),
        events(),
        SPEC,
        Costs(spread_points=0.1),
        None,
        LimitRule("near", 6),
    )
    assert out["entry_price"] == 99.5
    assert out["exit_time"] is None and out["uncertain"]
    assert out["entry_target_order_ambiguous"]


def test_same_bar_entry_and_stop_counts_loss_and_opposite_h1_cancels():
    rows = candles([(100, 100.1, 99.9, 100), (100, 104, 97, 100)], "M5")
    out = episode(
        setup(), CandleSeries(rows), events(), SPEC, Costs(), None, LimitRule("midpoint", 6)
    )
    assert out["exit_reason"] == "stop_loss"
    opposite = events() + [
        dict(direction="short", structure_known_at=rows[1].open_time, observed_at=rows[1].open_time)
    ]
    cancelled = episode(
        setup(), CandleSeries(rows), opposite, SPEC, Costs(), None, LimitRule("midpoint", 6)
    )
    assert cancelled["status"] == "h1_context_cancelled"


def test_gap_and_expiry_cancel_unfilled_orders():
    rows = candles([(100, 100.1, 99.9, 100)] * 8, "M5")
    out = episode(setup(), CandleSeries(rows), events(), SPEC, Costs(), None, LimitRule("near", 6))
    assert out["status"] == "limit_expired"
    rows[1] = replace(rows[1], open_time=rows[1].open_time + timedelta(minutes=5))
    assert (
        episode(
            setup(), CandleSeries(rows[:2]), events(), SPEC, Costs(), None, LimitRule("near", 6)
        )["status"]
        == "missing_bar_cancelled"
    )


def test_target_at_bar_open_before_intrabar_entry_cannot_create_profit():
    rows = candles([(100, 100.1, 99.9, 100), (104, 105, 97, 100)], "M5")
    out = episode(setup(), CandleSeries(rows), events(), SPEC, Costs(), None, LimitRule("near", 6))
    assert out["exit_reason"] == "stop_loss"
    assert out["pnl_points"] < 0


def test_close_beyond_target_proves_crossing_after_intrabar_entry():
    rows = candles([(100, 100.1, 99.9, 100), (100, 105, 99.4, 104)], "M5")
    out = episode(setup(), CandleSeries(rows), events(), SPEC, Costs(), None, LimitRule())
    assert out["exit_reason"] == "take_profit"
    assert not out["entry_target_order_ambiguous"]


def test_short_bid_touch_ask_stop_and_adverse_slippage():
    original = setup()
    short = replace(
        original,
        direction="short",
        zone_low=100.5,
        zone_high=101.5,
        details=original.details
        | dict(stop_regions={"ifvg": dict(id="short-zone", low=101, high=101.9, known_at=START)}),
    )
    context = [dict(direction="short", structure_known_at=START, observed_at=START)]
    rows = candles([(100, 100.1, 99.9, 100), (100, 100.4, 99.8, 100)], "M5")
    costs = Costs(spread_points=0.2, slippage_points=0.1)
    out = episode(short, CandleSeries(rows), context, SPEC, costs, None, LimitRule())
    assert out["status"] == "pending_at_data_end"
    rows[1] = replace(rows[1], high=101.8)
    out = episode(short, CandleSeries(rows), context, SPEC, costs, None, LimitRule())
    assert out["entry_price"] == pytest.approx(100.4)
    assert out["initial_stop"] == 102
    assert out["exit_reason"] == "stop_loss"
    assert out["exit_price"] == pytest.approx(102.1)


def test_open_fill_and_exact_expiry_boundary():
    rows = candles([(100, 100.1, 99.9, 100)] * 8, "M5")
    rows[6] = replace(rows[6], open=99.3, high=100, low=99.2, close=99.7)
    out = episode(setup(), CandleSeries(rows), events(), SPEC, Costs(), None, LimitRule())
    assert out["entry_price"] == 99.3 and out["entry_at_open"]
    assert out["entry_interval_end"] == rows[6].open_time
    rows[6] = replace(rows[5], open_time=rows[6].open_time)
    rows[7] = replace(rows[7], low=99.3)
    assert (
        episode(setup(), CandleSeries(rows), events(), SPEC, Costs(), None, LimitRule())["status"]
        == "limit_expired"
    )


def test_current_bar_h1_close_does_not_cancel_earlier_intrabar_fill():
    rows = candles([(100, 100.1, 99.9, 100), (100, 100.2, 99.4, 99.7)], "M5")
    context = events() + [
        dict(
            direction="short", structure_known_at=rows[1].close_time, observed_at=rows[1].close_time
        )
    ]
    out = episode(setup(), CandleSeries(rows), context, SPEC, Costs(), None, LimitRule())
    assert out["status"] == "filled"
    with pytest.raises(ValueError, match="ordered unique"):
        ContextTimeline(context[::-1])
    with pytest.raises(ValueError, match="ordered unique"):
        ContextTimeline(events() * 2)


@pytest.mark.parametrize("expiry", [6, 12])
def test_expiry_is_recorded_at_last_eligible_close_even_when_data_ends(expiry):
    rows = candles([(100, 100.1, 99.9, 100)] * (expiry + 1), "M5")
    rule = LimitRule(expiry_bars=expiry)
    out = episode(setup(), CandleSeries(rows), events(), SPEC, Costs(), None, rule)
    assert out["status"] == "limit_expired"
    before = episode(setup(), CandleSeries(rows[:-1]), events(), SPEC, Costs(), None, rule)
    assert before["status"] == "pending_at_data_end"


def test_stale_h1_and_future_stop_region_cancel_pending():
    rows = candles([(100, 100.1, 99.9, 100), (100, 100.2, 99.4, 99.7)], "M5")
    stale = [
        dict(direction="long", observed_at=START, structure_known_at=START - timedelta(hours=24))
    ]
    assert (
        episode(setup(), CandleSeries(rows), stale, SPEC, Costs(), None, LimitRule())["status"]
        == "h1_context_cancelled"
    )
    original = setup()
    future = replace(
        original,
        details=original.details
        | dict(
            stop_regions={
                "ifvg": original.details["stop_regions"]["ifvg"] | dict(known_at=rows[1].close_time)
            }
        ),
    )
    assert (
        episode(future, CandleSeries(rows), events(), SPEC, Costs(), None, LimitRule())["status"]
        == "future_region_rejected"
    )
