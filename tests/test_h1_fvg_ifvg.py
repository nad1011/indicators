from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_structure import SPEC, candles, higher, lower

from indicators.domain import canonical_json
from indicators.h1_session_continuity import SignalRule, structure_timeline
from indicators.h1_session_continuity import scan as baseline


@pytest.mark.parametrize("mode", ["inversion", "retest"])
@pytest.mark.parametrize("required", [False, True])
def test_same_original_context_preserves_every_baseline_scanner_field(mode, required):
    from indicators.h1_fvg_ifvg import scan

    bars = lower() + candles([(100.1, 100.3, 99.9, 100.2)], "M5", lower()[-1].close_time)
    rule = SignalRule(h1_hours=24, entry_mode=mode, sweep_required=required)
    expected = baseline(bars, higher(), SPEC, rule)
    assert canonical_json(
        scan(bars, structure_timeline(higher(), SPEC, rule.h1_pivot_width), SPEC, rule)
    ) == canonical_json(expected)


@pytest.mark.parametrize("short", [False, True])
def test_injected_h1_context_controls_ifvg_and_future_cannot_license_earlier_entry(short):
    from indicators.h1_fvg_ifvg import scan

    bars = lower()
    contexts = structure_timeline(higher(), SPEC, 1)
    if short:
        bars = [
            replace(b, open=300 - b.open, high=300 - b.low, low=300 - b.high, close=300 - b.close)
            for b in bars
        ]
        contexts = [
            c | dict(direction="short" if c["direction"] == "long" else None) for c in contexts
        ]
    rule = SignalRule(h1_hours=24)
    expected = scan(bars, contexts, SPEC, rule)
    assert len(expected["setups"]) == 1
    assert expected["setups"][0].direction == ("short" if short else "long")
    assert scan(bars, [c | dict(direction=None) for c in contexts], SPEC, rule)["setups"] == []
    future = contexts + [contexts[-1] | dict(observed_at=bars[-1].close_time + timedelta(hours=1))]
    assert canonical_json(scan(bars, future, SPEC, rule)) == canonical_json(expected)
    assert scan(bars, future[-1:], SPEC, rule)["setups"] == []


def test_retest_confirm_clock_and_original_signal_preserved():
    from indicators.h1_fvg_ifvg import scan

    tail = candles([(100.1, 100.3, 99.9, 100.2)], "M5", lower()[-1].close_time)
    result = scan(
        lower() + tail,
        structure_timeline(higher(), SPEC, 1),
        SPEC,
        SignalRule(h1_hours=24, entry_mode="retest"),
    )
    assert len(result["setups"]) == 1
    assert result["setups"][0].inversion_time == tail[0].close_time
    assert result["setups"][0].details["original_inversion_time"] == lower()[-1].close_time


def test_gap_and_unordered_contexts_do_not_restore_stale_h1():
    from indicators.h1_fvg_ifvg import scan

    contexts = structure_timeline(higher(), SPEC, 1)
    rule = SignalRule(h1_hours=24)
    bars = lower()[:14] + [
        replace(b, open_time=b.open_time + timedelta(minutes=5)) for b in lower()[14:]
    ]
    assert scan(bars, contexts, SPEC, rule)["setups"] == []
    with pytest.raises(ValueError, match="ordered unique"):
        scan(lower(), contexts[::-1], SPEC, rule)
    with pytest.raises(ValueError, match="ordered unique"):
        scan(lower(), contexts + [contexts[-1]], SPEC, rule)
