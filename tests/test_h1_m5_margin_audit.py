from dataclasses import replace

import pytest
from test_h1_m5_account import START, candles, signal
from test_h1_m5_management import SPEC

from indicators.h1_m5_account import simulate as original_simulate
from indicators.h1_m5_margin_audit import correct, simulate
from indicators.research import Costs
from indicators.research_search import CandleSeries


def test_exit_bar_margin_remains_in_confidence_bound():
    data = candles([(1000, 1000.1, 999.9, 1000), (1000, 1000.5, 999.9, 1000)], "M5")
    short = replace(
        signal(),
        direction="short",
        details=dict(
            atr_inversion=1,
            stop_regions={"ifvg": dict(id="z", low=1000.1, high=1000.3, known_at=START)},
        ),
    )
    series = CandleSeries(data)
    original = original_simulate([short], series, SPEC, Costs(), None)
    assert original["margin_breach_bars"] == 0
    revised = correct(original, series, SPEC, margin_rate=0.04)
    assert revised["margin_breach_bars"] == 1
    assert revised["maximum_margin_money"] > 10000
    assert revised["trades"] == original["trades"]
    assert revised["total_r"] == original["total_r"]
    assert simulate([short], series, SPEC, Costs(), None)["margin_breach_bars"] == 1


def test_open_gap_exit_does_not_inherit_high_after_position_closed():
    from datetime import timedelta

    data = candles([(100, 100.1, 99.9, 100), (100, 100.1, 99.9, 100)], "M5")
    data += candles([(75, 100000, 74, 75)], "M5", data[-1].close_time + timedelta(hours=1))
    original = original_simulate([signal()], CandleSeries(data), SPEC, Costs(), None)
    revised = correct(original, CandleSeries(data), SPEC, margin_rate=0.04)
    assert revised["maximum_margin_money"] < 1000
    assert revised["margin_breach_bars"] == 0


def test_contiguous_open_gap_fill_does_not_duplicate_previous_close_margin():
    data = candles([(100, 100.1, 99.9, 100), (100, 100.1, 99.9, 100), (75, 100000, 74, 75)], "M5")
    original = original_simulate([signal()], CandleSeries(data), SPEC, Costs(), None)
    assert (
        original["trades"][0]["path"][-1]["mark_time"]
        == original["trades"][0]["path"][-2]["mark_time"]
    )
    revised = correct(original, CandleSeries(data), SPEC)
    assert revised["maximum_margin_money"] == pytest.approx(200.2)
