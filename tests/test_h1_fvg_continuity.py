from datetime import timedelta

import pytest
from test_h1_fvg_delivery import sample
from test_h1_m5_account import SPEC

from indicators.domain import Candle, canonical_json


def continued(short=False):
    bars = sample()[:18]
    rows = [(106, 112, 105.5, 111), (111, 115, 110, 114), (109, 115, 109, 113)]
    for row in rows:
        bars.append(Candle("NAS100", "H1", bars[-1].close_time, *row))
    if short:
        from dataclasses import replace

        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    return bars


@pytest.mark.parametrize("short", [False, True])
def test_new_same_direction_fvg_preserves_old_until_new_first_respect(short):
    from indicators.h1_fvg_continuity import timeline

    bars = continued(short)
    result = timeline(bars, SPEC)
    events = result["context_events"]
    expected = "short" if short else "long"
    assert events[17]["direction"] == expected
    assert events[19]["direction"] == expected
    assert events[19]["h1_fvg"]["formation_known_at"] == bars[16].close_time
    assert events[19]["h1_pending_fvg"]["formation_known_at"] == bars[19].close_time
    assert events[20]["h1_fvg"]["formation_known_at"] == bars[19].close_time
    assert events[20]["structure_known_at"] == bars[20].close_time


def test_pending_weak_touch_keeps_old_valid_protection_and_never_retries():
    from dataclasses import replace

    from indicators.h1_fvg_continuity import timeline

    bars = continued()
    bars[-1] = replace(bars[-1], open=114, close=110)
    bars.append(Candle("NAS100", "H1", bars[-1].close_time, 110, 115, 109, 113))
    events = timeline(bars, SPEC)["context_events"]
    assert events[-1]["h1_fvg"]["formation_known_at"] == bars[16].close_time
    assert events[-1]["direction"] == "long"


def test_future_data_cannot_rewrite_pending_or_protected_snapshots():
    from indicators.h1_fvg_continuity import timeline

    bars = continued()
    small = timeline(bars[:20], SPEC)
    full = timeline(bars, SPEC)
    assert canonical_json(full["context_events"][:20]) == canonical_json(small["context_events"])
    assert canonical_json(
        [d for d in full["decisions"] if d["known_at"] <= bars[19].close_time]
    ) == canonical_json(small["decisions"])


def test_unknown_gap_discards_both_pending_and_active_without_restore():
    from indicators.h1_fvg_continuity import timeline

    bars = continued()[:20]
    bars.append(
        Candle("NAS100", "H1", bars[-1].close_time + timedelta(hours=1), 113, 114, 112, 113)
    )
    event = timeline(bars, SPEC)["context_events"][-1]
    assert event["direction"] is None
    assert "h1_pending_fvg" not in event and "h1_fvg" not in event


def test_active_far_close_cancels_pending_before_pending_can_restore_direction():
    from indicators.h1_fvg_continuity import timeline

    bars = continued()[:20]
    bars.append(Candle("NAS100", "H1", bars[-1].close_time, 102, 109, 100, 100.9))
    bars.append(Candle("NAS100", "H1", bars[-1].close_time, 109, 114, 109, 113))
    events = timeline(bars, SPEC)["context_events"]
    assert events[20]["direction"] is None
    assert events[21]["direction"] is None


def test_opposite_qualified_fvg_cancels_even_when_old_far_edge_still_holds():
    from indicators.h1_fvg_continuity import timeline

    bars = sample()[:18]
    bars.append(Candle("NAS100", "H1", bars[-1].close_time, 106, 106, 101.5, 102))
    bars.append(Candle("NAS100", "H1", bars[-1].close_time, 102, 102.5, 101.5, 102))
    result = timeline(bars, SPEC)
    assert result["context_events"][-2]["direction"] == "long"
    assert result["context_events"][-1]["direction"] is None
    assert result["context_events"][-1]["h1_pending_fvg"]["direction"] == "short"
    assert any(d["reason"] == "opposite_qualified_fvg" for d in result["decisions"])


def test_pending_does_not_extend_old_age_and_old_is_not_revived_after_replacement():
    from indicators.h1_fvg_continuity import timeline

    bars = continued()[:20]
    for _ in range(25):
        bars.append(Candle("NAS100", "H1", bars[-1].close_time, 114, 115, 113, 114))
    events = timeline(bars, SPEC)["context_events"]
    assert events[40]["direction"] == "long"
    assert events[41]["direction"] is None
    assert events[-1]["direction"] is None
    replaced = continued()
    replaced.append(Candle("NAS100", "H1", replaced[-1].close_time, 107, 109, 106, 107))
    # Oldfar101holds, newestfar108fails; restoring the old context would be future selection.
    assert timeline(replaced, SPEC)["context_events"][-1]["direction"] is None


def test_third_observed_closure_preserves_active_but_never_pending():
    from dataclasses import replace

    from indicators.h1_fvg_continuity import timeline

    day = sample()[:18]
    day[0] = replace(day[0], open=104, high=105, low=103, close=104)
    bars = [replace(b, open_time=b.open_time + timedelta(days=d)) for d in range(4) for b in day]
    events = timeline(bars, SPEC)["context_events"]
    assert events[18]["direction"] is None and events[36]["direction"] is None
    assert events[54]["h1_closure"]["recognized"]
    assert events[54]["direction"] == "long"
    assert events[54]["h1_fvg"]["formation_known_at"] == bars[52].close_time
    assert "h1_pending_fvg" not in events[54]
