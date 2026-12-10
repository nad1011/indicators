from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from test_h1_m5_account import SPEC

from indicators.domain import Candle, canonical_json


def sample(short=False):
    rows = [(100, 101, 99, 100)] * 14
    rows += [
        (100, 101, 99, 100),
        (100, 106, 99.5, 105),
        (105, 108, 104, 107),
        (103.5, 108, 103, 106),
        (100, 101, 98, 100),
    ]
    if short:
        rows = [(200 - o, 200 - low, 200 - high, 200 - close) for o, high, low, close in rows]
    start = datetime(2026, 1, 5, tzinfo=UTC)
    return [Candle("NAS100", "H1", start + timedelta(hours=i), *row) for i, row in enumerate(rows)]


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("mode", ["fresh", "respected"])
def test_completed_formation_or_first_respect_activates_then_far_close_invalidates(short, mode):
    from indicators.h1_fvg_delivery import DeliveryRule, timeline

    bars = sample(short)
    result = timeline(bars, SPEC, DeliveryRule(mode))
    events = result["context_events"]
    assert events[15]["direction"] is None
    assert events[16]["direction"] == (("short" if short else "long") if mode == "fresh" else None)
    active = events[16 if mode == "fresh" else 17]
    assert active["direction"] == ("short" if short else "long")
    assert active["protected_level"] == (99 if short else 101)
    assert active["h1_fvg"]["formation_known_at"] == bars[16].close_time
    assert active["structure_known_at"] == bars[16 if mode == "fresh" else 17].close_time
    assert events[18]["direction"] is None
    assert canonical_json(result)


def test_wick_far_edge_and_equality_close_do_not_invalidate():
    from indicators.h1_fvg_delivery import DeliveryRule, timeline

    bars = sample()[:17]
    bars.append(Candle("NAS100", "H1", bars[-1].close_time, 104, 105, 99, 101))
    assert timeline(bars, SPEC, DeliveryRule("fresh"))["context_events"][-1]["direction"] == "long"


def test_first_weak_touch_is_consumed_and_later_reclaim_cannot_restore_it():
    from indicators.h1_fvg_delivery import DeliveryRule, timeline

    bars = sample()[:18]
    bars[-1] = replace(bars[-1], close=104, open=105)
    bars.append(Candle("NAS100", "H1", bars[-1].close_time, 104, 108, 103, 107))
    result = timeline(bars, SPEC, DeliveryRule("respected"))
    assert all(c["direction"] is None for c in result["context_events"])
    assert sum(d["reason"] == "first_touch_failed_respect" for d in result["decisions"]) == 1


@pytest.mark.parametrize("case", ["warmup", "weak_body", "doji", "gap"])
def test_invalid_formation_is_not_a_context(case):
    from indicators.h1_fvg_delivery import DeliveryRule, timeline

    bars = sample()[:17]
    if case == "warmup":
        bars = bars[13:]
    elif case == "weak_body":
        bars[15] = replace(bars[15], open=104.5, close=105)
    elif case == "doji":
        bars[15] = replace(bars[15], open=105, close=105)
    else:
        bars[-1] = replace(bars[-1], open_time=bars[-1].open_time + timedelta(hours=1))
    assert timeline(bars, SPEC, DeliveryRule("fresh"))["context_events"][-1]["direction"] is None


def test_future_opposite_formation_does_not_rewrite_snapshots_or_prefix():
    from indicators.h1_fvg_delivery import DeliveryRule, timeline

    bars = sample()
    bars.extend(
        [
            Candle("NAS100", "H1", bars[-1].close_time, 100, 101, 93, 94),
            Candle("NAS100", "H1", bars[-1].close_time + timedelta(hours=1), 94, 95, 92, 93),
        ]
    )
    for mode in ("fresh", "respected"):
        full = timeline(bars, SPEC, DeliveryRule(mode))
        small = timeline(bars[:18], SPEC, DeliveryRule(mode))
        assert canonical_json(full["context_events"][:18]) == canonical_json(
            small["context_events"]
        )
        assert canonical_json(
            [d for d in full["decisions"] if d["known_at"] <= bars[17].close_time]
        ) == canonical_json(small["decisions"])
    assert timeline(bars, SPEC, DeliveryRule("fresh"))["context_events"][-1]["direction"] == "short"


def test_unknown_gap_resets_state_and_expiry_discards_without_restore():
    from indicators.h1_fvg_delivery import DeliveryRule, timeline

    bars = sample()[:17]
    gap = bars + [
        Candle("NAS100", "H1", bars[-1].close_time + timedelta(hours=1), 107, 108, 106, 107)
    ]
    assert timeline(gap, SPEC, DeliveryRule())["context_events"][-1]["direction"] is None
    for _i in range(25):
        bars.append(Candle("NAS100", "H1", bars[-1].close_time, 107, 108, 106, 107))
    events = timeline(bars, SPEC, DeliveryRule())["context_events"]
    assert events[-2]["direction"] == "long" and events[-1]["direction"] is None


def test_undeclared_activation_rejected():
    from indicators.h1_fvg_delivery import DeliveryRule

    with pytest.raises(ValueError, match="declared"):
        DeliveryRule("best_2026")


def test_first_respect_deadline_inclusive_then_no_delayed_activation():
    from indicators.h1_fvg_delivery import DeliveryRule, timeline

    prefix = sample()[:17]
    for _i in range(11):
        prefix.append(Candle("NAS100", "H1", prefix[-1].close_time, 107, 108, 106, 107))
    touch = Candle("NAS100", "H1", prefix[-1].close_time, 103.5, 108, 103, 106)
    allowed = timeline(prefix + [touch], SPEC, DeliveryRule("respected"))
    assert allowed["context_events"][-1]["direction"] == "long"
    prefix.append(Candle("NAS100", "H1", prefix[-1].close_time, 107, 108, 106, 107))
    late = replace(touch, open_time=prefix[-1].close_time)
    rejected = timeline(prefix + [late], SPEC, DeliveryRule("respected"))
    assert rejected["context_events"][-1]["direction"] is None
    assert any(d["reason"] == "first_respect_deadline_expired" for d in rejected["decisions"])


def test_third_observed_closure_preserves_active_but_not_pending_or_contiguous_formation():
    from indicators.h1_fvg_delivery import DeliveryRule, timeline

    day = sample()[:17]
    day[0] = replace(day[0], open=104, high=105, low=103, close=104)
    bars = [replace(b, open_time=b.open_time + timedelta(days=d)) for d in range(4) for b in day]
    fresh = timeline(bars, SPEC, DeliveryRule("fresh"))["context_events"]
    pending = timeline(bars, SPEC, DeliveryRule("respected"))["context_events"]
    assert fresh[17]["direction"] is None and fresh[34]["direction"] is None
    assert fresh[51]["h1_closure"]["recognized"] and fresh[51]["direction"] == "long"
    assert fresh[51]["structure_known_at"] == bars[50].close_time
    assert pending[51]["direction"] is None and "h1_fvg" not in pending[51]
