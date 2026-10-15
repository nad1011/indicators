from dataclasses import replace
from datetime import timedelta

from test_h1_m5_structure import SPEC, START, candles, higher, lower

from indicators.h1_m5_structure_v2 import SignalRule
from indicators.h1_m5_structure_v2 import scan as frozen_scan


def repeated_daily_breaks():
    day = [(96, 97, 93, 96)] * 19 + [
        (95, 97, 93, 96),
        (98, 102, 90, 101),
        (100, 101, 95, 100),
        (100, 104, 99, 103),
    ]
    return [b for n in range(4) for b in candles(day, "H1", START + timedelta(hours=2, days=n))]


def test_only_observed_repeated_hourly_closures_preserve_prior_structure():
    from indicators.h1_session_continuity import structure_timeline

    data = repeated_daily_breaks()
    result = structure_timeline(data, SPEC, 1)
    assert result[23]["direction"] is None
    assert result[46]["direction"] is None
    assert result[69]["direction"] == "long"
    assert result[69]["structure_known_at"] == data[68].close_time
    assert result[69]["observed_at"] == data[69].close_time
    assert result[69]["h1_closure"]["recognized"]
    assert structure_timeline(data[:70], SPEC, 1) == result[:70]


def test_unrecognized_gap_resets_even_after_other_recurring_breaks():
    from indicators.h1_session_continuity import structure_timeline

    data = repeated_daily_breaks()
    shifted = replace(data[-1], open_time=data[-1].close_time + timedelta(hours=7))
    result = structure_timeline(data + [shifted], SPEC, 1)
    assert result[-1]["direction"] is None
    assert not result[-1]["h1_closure"]["recognized"]


def test_no_gap_scan_remains_identical_to_frozen_entry_rules():
    from indicators.h1_session_continuity import scan

    rule = SignalRule(h1_pivot_width=2)
    expected = frozen_scan(lower(), higher(), SPEC, rule)
    result = scan(lower(), higher(), SPEC, rule)
    for row in result["context_events"]:
        row.pop("h1_closure", None)
    for s in result["setups"]:
        s.details["h1_structure"].pop("h1_closure", None)
    result["setups"] = [
        replace(a, setup_id=b.setup_id, version=b.version)
        for a, b in zip(result["setups"], expected["setups"], strict=True)
    ]
    assert result == expected


def test_recognized_closure_never_ignores_a_broken_protected_level():
    from indicators.h1_session_continuity import structure_timeline

    data = repeated_daily_breaks()
    data[69] = replace(data[69], low=89, close=89.5)
    result = structure_timeline(data, SPEC, 1)
    assert result[69]["h1_closure"]["recognized"]
    assert result[69]["direction"] != "long"
