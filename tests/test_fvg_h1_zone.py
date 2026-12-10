from dataclasses import replace
from datetime import timedelta

import pytest
from test_fvg_sweep_optional import sample
from test_h1_m5_account import SPEC

from indicators.domain import canonical_json
from indicators.fvg_h1_zone import ZoneRule, select
from indicators.fvg_sweep_optional import FvgRule, scan


def fixture(short=False, close=104):
    bars, contexts = sample(short)
    if not short:
        bars[-1] = replace(bars[-1], close=close, high=max(bars[-1].high, close))
    parent = scan(bars, contexts, SPEC, FvgRule())["setups"][0]
    from test_h1_m5_account import candles

    last = parent.details["h1_structure"]["observed_at"]
    h1 = candles([(105, 110, 100, 105)] * 6, "H1", start=last - timedelta(hours=6))
    if short:
        h1 = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in h1
        ]
    parent = replace(parent, details=parent.details | dict(execution_priority="physical-parent"))
    return parent, h1, contexts


@pytest.mark.parametrize("short", [False, True])
def test_discount_accepts_known_half_and_keeps_original_stop_and_priority(short):
    parent, h1, contexts = fixture(short)
    result = select([parent], h1, contexts, SPEC, ZoneRule("discount"))
    assert len(result["setups"]) == 1
    child = result["setups"][0]
    assert child.inversion_time == parent.inversion_time
    assert child.details["execution_priority"] == "physical-parent"
    assert child.details["stop_regions"] == parent.details["stop_regions"]
    assert child.details["h1_zone"]["directional_location_exact"] == "0.4"
    assert select([parent], h1, contexts, SPEC, ZoneRule("continuation"))["setups"] == []


def test_boundary_half_qualifies_both_without_float_tolerance():
    parent, h1, contexts = fixture(close=105)
    for zone in ("discount", "continuation"):
        result = select([parent], h1, contexts, SPEC, ZoneRule(zone))
        assert len(result["setups"]) == 1
        assert result["decisions"][0]["evidence"]["directional_location_exact"] == "0.5"
    parent = replace(parent, entry=105.1)
    assert select([parent], h1, contexts, SPEC, ZoneRule("discount"))["setups"] == []
    assert len(select([parent], h1, contexts, SPEC, ZoneRule("continuation"))["setups"]) == 1


@pytest.mark.parametrize("case", ["missing", "stale", "flat", "wrong_context", "outside"])
def test_invalid_reference_or_outside_range_has_recorded_rejection(case):
    parent, h1, contexts = fixture()
    if case == "missing":
        h1 = h1[:5]
    elif case == "stale":
        h1[0] = replace(
            h1[0], open_time=parent.inversion_time - timedelta(hours=24, microseconds=1)
        )
    elif case == "flat":
        h1 = [replace(b, open=100, high=100, low=100, close=100) for b in h1]
    elif case == "wrong_context":
        contexts = [c | dict(direction="short") for c in contexts]
    else:
        parent = replace(parent, entry=111)
    result = select([parent], h1, contexts, SPEC, ZoneRule("discount"))
    assert result["setups"] == []
    assert len(result["decisions"]) == 1 and not result["decisions"][0]["allowed"]


def test_forming_future_h1_and_context_do_not_rewrite_decision():
    parent, h1, contexts = fixture()
    expected = select([parent], h1, contexts, SPEC, ZoneRule("discount"))
    forming = replace(h1[-1], open_time=h1[-1].close_time, high=999, low=1)
    full = select([parent], h1 + [forming], contexts, SPEC, ZoneRule("discount"))
    assert canonical_json(full) == canonical_json(expected)


def test_observed_closure_preserved_and_no_future_context_accepted():
    parent, h1, contexts = fixture()
    h1[:3] = [replace(b, open_time=b.open_time - timedelta(hours=2)) for b in h1[:3]]
    result = select([parent], h1, contexts, SPEC, ZoneRule("discount"))
    assert len(result["setups"]) == 1
    assert result["setups"][0].details["h1_zone"]["observed_closures"] == 1
    assert select([parent], h1, [], SPEC, ZoneRule("discount"))["setups"] == []


def test_undeclared_zone_and_duplicate_inputs_reject():
    with pytest.raises(ValueError, match="declared"):
        ZoneRule("best_2026")
    parent, h1, contexts = fixture()
    with pytest.raises(ValueError, match="unique"):
        select([parent, parent], h1, contexts, SPEC, ZoneRule())
