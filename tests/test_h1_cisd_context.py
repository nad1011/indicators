from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from test_h1_m5_account import SPEC

from indicators.domain import Candle, canonical_json
from indicators.h1_cisd_context import timeline


def sample(short=False):
    start = datetime(2026, 1, 5, 0, tzinfo=UTC)
    rows = [(100, 101, 99, 100)] * 14
    rows += [
        (102, 103, 100, 101),
        (101, 102, 98, 99),
        (99, 104, 98.5, 103),
        (103, 105, 101, 104),
        (104, 104.5, 96, 97),
    ]
    if short:
        rows = [(200 - o, 200 - low, 200 - high, 200 - c) for o, high, low, c in rows]
    return [Candle("NAS100", "H1", start + timedelta(hours=i), *r) for i, r in enumerate(rows)]


@pytest.mark.parametrize("short", [False, True])
def test_closed_h1_delivery_open_cross_and_protected_region(short):
    bars = sample(short)
    result = timeline(bars, SPEC)
    assert result["context_events"][15]["direction"] is None
    state = result["context_events"][16]
    assert state["direction"] == ("short" if short else "long")
    assert state["structure_known_at"] == bars[16].close_time
    assert state["protected_level"] == (102 if short else 98)
    assert state["h1_delivery"]["level"] == (98 if short else 102)
    assert state["h1_delivery"]["run_length"] == 2
    assert state["h1_delivery"]["level_known_at"] == bars[15].close_time
    assert result["context_events"][17]["structure_known_at"] == bars[16].close_time
    assert canonical_json(result)


def test_wick_cross_does_not_change_bias_and_future_cannot_rewrite_it():
    bars = sample()
    weak = bars.copy()
    weak[16] = replace(weak[16], close=101.5)
    assert timeline(weak[:17], SPEC)["context_events"][-1]["direction"] is None
    expected = timeline(bars[:18], SPEC)
    bars[-1] = replace(bars[-1], high=900, low=1)
    full = timeline(bars, SPEC)
    assert full["context_events"][:18] == expected["context_events"]
    assert [d for d in full["decisions"] if d["known_at"] <= bars[17].close_time] == expected[
        "decisions"
    ]


def test_weak_first_cross_consumes_run_and_cannot_delayed_reuse():
    bars = sample()[:17]
    bars[16] = replace(bars[16], open=102, close=102.1)
    bars += [
        Candle("NAS100", "H1", bars[-1].close_time, 102.1, 103, 101, 101.5),
        Candle("NAS100", "H1", bars[-1].close_time + timedelta(hours=1), 101.5, 104, 101, 103.5),
    ]
    result = timeline(bars, SPEC)
    assert result["context_events"][16]["direction"] is None
    assert any(d["reason"] == "weak_first_delivery_cross" for d in result["decisions"])
    # A new opposing run may form; the consumed original two-bar run remains one cross.
    old = [d for d in result["decisions"] if d.get("run_first_open") == bars[14].open_time]
    assert sum(d["stage"] == "cross_consumed" for d in old) == 1


def test_unknown_gap_resets_context_and_run_never_spans_it():
    bars = sample()[:18]
    bars.append(
        Candle("NAS100", "H1", bars[-1].close_time + timedelta(hours=2), 104, 105, 103, 104)
    )
    result = timeline(bars, SPEC)
    assert result["context_events"][-1]["direction"] is None
    assert not result["context_events"][-1]["h1_closure"]["recognized"]


def test_completed_close_beyond_protected_level_invalidates_without_inventing_opposite_signal():
    bars = sample()[:18]
    # Doji cannot confirm CISD; completed adverse close can still invalidate prior protection.
    bars.append(Candle("NAS100", "H1", bars[-1].close_time, 97, 98, 96, 97))
    result = timeline(bars, SPEC)
    assert result["context_events"][-1]["direction"] is None
    assert any(d["reason"] == "protected_delivery_region_broken" for d in result["decisions"])


def test_recurring_closure_only_preserves_bias_and_atr_after_third_observed_gap():
    first_day = sample()[:18]
    bars = [
        replace(bar, open_time=bar.open_time + timedelta(days=day))
        for day in range(4)
        for bar in first_day
    ]
    result = timeline(bars, SPEC)
    contexts = result["context_events"]
    assert contexts[18]["direction"] is None
    assert contexts[36]["direction"] is None
    assert contexts[54]["h1_closure"]["recognized"]
    assert contexts[54]["direction"] == "long"
    assert contexts[54]["structure_known_at"] == bars[52].close_time
    assert timeline(bars[:55], SPEC)["context_events"] == contexts[:55]
    # Known closures still reset the local opposing run segment.
    assert not any(
        d.get("run_first_open", bars[54].open_time) < bars[54].open_time
        for d in result["decisions"]
        if d["known_at"] == bars[54].close_time and d["stage"] == "cross_consumed"
    )
