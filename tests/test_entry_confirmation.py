from dataclasses import replace
from datetime import timedelta

import pytest
from test_research import bars, setup

from indicators.entry_confirmation import EntryRule, confirm
from indicators.research_search import CandleSeries


def fixture(values):
    data = bars(values)
    signal = setup(data, zone_low=99, zone_high=99.8, details=dict(atr_inversion=1))
    return data, signal


def test_immediate_preserves_original_setup_exactly():
    data, signal = fixture([(100, 101, 99.5, 100)])
    result = confirm(signal, CandleSeries(data), EntryRule("immediate"))
    assert result["allowed"]
    assert result["setup"] is signal
    assert result["wait_bars"] == 0


def test_first_confirmation_only_uses_completed_bars_and_no_next_open_fields():
    data, signal = fixture(
        [(100, 101, 99.5, 100), (100, 100.6, 99.4, 100.5), (100.5, 102, 100, 101)]
    )
    rule = EntryRule("progress", threshold_atr=0.25, maximum_bars=2)
    result = confirm(signal, CandleSeries(data), rule)
    assert result["allowed"]
    assert result["setup"].entry == 100.5
    assert result["decision_time"] == data[1].close_time
    assert result["wait_bars"] == 1
    changed = data[:2] + [replace(data[2], open=500, high=1000, low=1, close=800, spread=999)]
    assert confirm(signal, CandleSeries(changed), rule) == result
    assert confirm(signal, CandleSeries(data[:2]), rule) == result
    assert result["setup"].stop_loss == signal.stop_loss
    assert result["setup"].total == signal.total


def test_waiting_stop_touch_cancels_before_samebar_confirmation():
    data, signal = fixture([(100, 101, 99.5, 100), (100, 103, 97.9, 102), (102, 104, 101, 103)])
    result = confirm(signal, CandleSeries(data), EntryRule("progress"))
    assert not result["allowed"]
    assert result["reason"] == "stop_invalidated_while_waiting"
    assert result["decision_time"] == data[1].close_time


def test_pullback_memory_and_zone_reclaim_require_directional_closed_candle():
    data, signal = fixture(
        [(100, 101, 99.5, 100), (100.5, 101, 99.7, 100.2), (100.2, 100.6, 100.1, 100.5)]
    )
    pullback = confirm(signal, CandleSeries(data), EntryRule("pullback", threshold_atr=0.25))
    assert pullback["wait_bars"] == 2
    assert pullback["retraced"]
    assert pullback["setup"].entry == 100.5
    zone = confirm(signal, CandleSeries(data), EntryRule("zone", threshold_atr=0.05))
    assert zone["wait_bars"] == 2
    # Never touch below the requested depth, though closes point upward.
    too_deep = confirm(
        signal, CandleSeries(data), EntryRule("pullback", threshold_atr=1, maximum_bars=2)
    )
    assert not too_deep["allowed"]
    assert too_deep["reason"] == "confirmation_expired"


def test_breakout_strict_boundary_and_short_symmetry():
    data, signal = fixture([(100, 101, 99.5, 100), (100, 101, 99.8, 101), (101, 102, 100.8, 101.2)])
    rule = EntryRule("breakout", maximum_bars=2)
    long = confirm(signal, CandleSeries(data), rule)
    assert long["wait_bars"] == 2
    mirrored = [
        replace(b, open=400 - b.open, high=400 - b.low, low=400 - b.high, close=400 - b.close)
        for b in data
    ]
    short = replace(
        signal,
        direction="short",
        entry=300,
        stop_loss=302,
        take_profit=296,
        zone_low=300.2,
        zone_high=301,
    )
    reflected = confirm(short, CandleSeries(mirrored), rule)
    assert reflected["wait_bars"] == long["wait_bars"]
    assert reflected["setup"].entry == pytest.approx(400 - long["setup"].entry)


def test_gap_missing_context_expiry_and_invalid_parameters_are_distinct():
    data, signal = fixture([(100, 101, 99.5, 100), (100, 101, 99, 100)])
    rule = EntryRule("progress", maximum_bars=1)
    assert confirm(signal, CandleSeries(data), rule)["reason"] == "confirmation_expired"
    assert (
        confirm(signal, CandleSeries(data[:1]), rule)["reason"] == "confirmation_context_incomplete"
    )
    data[1] = replace(data[1], open_time=data[1].open_time + timedelta(minutes=5))
    assert confirm(signal, CandleSeries(data), rule)["reason"] == "waiting_market_gap"
    assert (
        confirm(replace(signal, details={}), CandleSeries(data), rule)["reason"]
        == "invalid_signal_ATR"
    )
    assert (
        confirm(replace(signal, zone_low=None), CandleSeries(data), EntryRule("zone"))["reason"]
        == "invalid_IFVG_zone"
    )
    for kwargs in [
        dict(mode="bad"),
        dict(mode="progress", threshold_atr=float("nan")),
        dict(mode="zone", threshold_atr=-1),
        dict(mode="pullback", maximum_bars=0),
    ]:
        with pytest.raises(ValueError):
            EntryRule(**kwargs)
