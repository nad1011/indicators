from dataclasses import replace
from datetime import timedelta

from test_h1_m5_structure import SPEC, START, candles, higher, lower

from indicators.h1_m5_structure import SignalRule as V1Rule
from indicators.h1_m5_structure import scan as scan_v1
from indicators.h1_m5_structure_v2 import SignalRule, scan, structure_timeline


def test_one_right_bar_h1_structure_is_confirmed_without_future_bar():
    data = candles(
        [(95, 97, 93, 96), (98, 102, 90, 101), (100, 101, 95, 100), (100, 104, 99, 103)], "H1"
    )
    assert structure_timeline(data[:-1], SPEC, 1)[-1]["direction"] is None
    assert structure_timeline(data, SPEC, 1)[-1]["direction"] == "long"
    assert structure_timeline(data, SPEC, 2)[-1]["direction"] is None
    shifted = [replace(b, open_time=b.open_time - timedelta(hours=2)) for b in lower()]
    result = scan(shifted, data, SPEC, SignalRule(h1_pivot_width=1))
    assert result["setups"]
    future = data + candles([(103, 1000, 1, 900)], "H1", START + timedelta(hours=6))
    assert scan(shifted, future, SPEC, SignalRule(h1_pivot_width=1)) == result


def test_two_right_bar_control_preserves_v1_observations():
    old = scan_v1(lower(), higher(), SPEC, V1Rule())
    new = scan(lower(), higher(), SPEC, SignalRule(h1_pivot_width=2))
    assert len(new["setups"]) == len(old["setups"])
    assert new["decisions"] == old["decisions"]
    assert new["context_events"] == old["context_events"]
    assert new["setups"][0].details == old["setups"][0].details
