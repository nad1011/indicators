from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, START, candles


def sample(short=False):
    rows = [(100, 101, 99, 100)] * 100
    rows[96] = (100, 102, 99, 101)
    rows += [
        (100, 101, 95, 100),
        (100, 101, 99, 100),
        (100, 101, 99, 100),
        (100, 102, 99, 101),
        (101, 105, 100, 104),
        (104, 104.5, 102, 103),
        (103, 104, 100, 101),
        (101, 103, 100, 102),
        (102, 103, 98, 101),
        (101, 102.5, 99, 102),
        (102, 104, 100, 103.5),
    ]
    bars = candles(rows, "M5")
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    direction = "short" if short else "long"
    contexts = [
        dict(
            observed_at=START + timedelta(hours=i),
            structure_known_at=START + timedelta(hours=i),
            dual_direction=direction,
            slope_direction=direction,
        )
        for i in range(15)
    ]
    return bars, contexts


@pytest.mark.parametrize("short", [False, True])
def test_completed_swing_sequence_enters_before_latest_impulse_extreme_and_protects_leg(short):
    from indicators import confirmed_pullback as m

    bars, contexts = sample(short)
    result = m.scan(bars, contexts, SPEC, m.PullbackRule())
    assert len(result["setups"]) == 1
    setup = result["setups"][0]
    event = setup.details["m5_structure"]
    assert setup.inversion_time == bars[-1].close_time
    assert event["protected"]["pivot_time"] == bars[108].close_time
    assert event["broken"]["pivot_time"] == bars[104].close_time
    assert setup.details["stop_regions"]["regional"]["high" if short else "low"] == (
        102 if short else 98
    )
    assert setup.entry < bars[104].high if not short else setup.entry > bars[104].low


def test_impulse_must_close_through_prior_known_swing_and_pullback_must_be_higher_low():
    from indicators import confirmed_pullback as m

    bars, contexts = sample()
    bars[104] = replace(bars[104], close=101.5)
    assert m.scan(bars, contexts, SPEC, m.PullbackRule())["setups"] == []
    bars, contexts = sample()
    bars[108] = replace(bars[108], low=94)
    assert m.scan(bars, contexts, SPEC, m.PullbackRule())["setups"] == []


def test_extra_hold_uses_exact_next_closed_candle_and_full_stop_leg():
    from indicators import confirmed_pullback as m

    bars, contexts = sample()
    rule = m.PullbackRule("dual", False, True)
    assert m.scan(bars, contexts, SPEC, rule)["setups"] == []
    hold = candles([(103.5, 105, 99, 104.5)], "M5", start=bars[-1].close_time)
    result = m.scan(bars + hold, contexts, SPEC, rule)
    assert len(result["setups"]) == 1
    assert result["setups"][0].inversion_time == hold[0].close_time
    weak = [replace(hold[0], open=104.4)]
    assert m.scan(bars + weak, contexts, SPEC, rule)["setups"] == []


def test_prefix_gap_future_h1_and_future_prices_cannot_rewrite_candidate():
    from indicators import confirmed_pullback as m

    bars, contexts = sample()
    original = m.scan(bars, contexts, SPEC, m.PullbackRule())
    future = candles([(103.5, 999, 1, 103)], "M5", start=bars[-1].close_time)
    full = m.scan(bars + future, contexts, SPEC, m.PullbackRule())
    assert full["setups"] == original["setups"]
    assert [d for d in full["decisions"] if d["known_at"] <= bars[-1].close_time] == original[
        "decisions"
    ]
    gap = bars[:108] + [
        replace(b, open_time=b.open_time + timedelta(minutes=5)) for b in bars[108:]
    ]
    assert m.scan(gap, contexts, SPEC, m.PullbackRule())["setups"] == []
    assert m.scan(bars, contexts[10:], SPEC, m.PullbackRule())["setups"] == []
