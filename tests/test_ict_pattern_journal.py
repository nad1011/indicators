from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC
from test_ict_sweep_fvg import fixture

from indicators.ict_pattern_journal import entry_reason, regionalize
from indicators.ict_sweep_fvg import PatternRule, scan


def sample(short=False):
    bars, context = fixture(short)
    return scan(bars, context, SPEC, PatternRule())["setups"][0], bars


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("mode", ["sweep", "pullback"])
def test_regional_stop_uses_complete_known_region_and_preserves_pattern(short, mode):
    parent, bars = sample(short)
    child = regionalize(parent, bars, SPEC, mode)
    region = parent.details["stop_regions"][mode]
    assert child.details["parent_setup_id"] == parent.setup_id
    assert child.setup_id != parent.setup_id
    assert child.details["ict_pattern"] == parent.details["ict_pattern"]
    assert child.details["stop_regions"]["regional"]["low"] == region["low"]
    assert child.details["stop_regions"]["regional"]["high"] == region["high"]
    assert child.details["regional_evidence"]["components"] == [dict(name=mode, **region)]
    assert child.details["region_buffer_atr"] == 0.05
    assert regionalize(parent, bars[:-1], SPEC, mode) == child
    assert regionalize(parent, bars, SPEC, mode) == child


@pytest.mark.parametrize(
    "region,reason",
    [
        (None, "missing"),
        (dict(low=108, high=107), "invalid"),
        (dict(low=108, high=109), "breached"),
    ],
)
def test_missing_invalid_and_breached_region_have_no_fallback(region, reason):
    parent, bars = sample()
    if region is not None:
        region["known_at"] = parent.inversion_time
    parent = replace(parent, details=parent.details | dict(stop_regions={"sweep": region}))
    with pytest.raises(ValueError, match=reason):
        regionalize(parent, bars, SPEC, "sweep")


def test_future_region_missing_signal_bar_and_unknown_mode_reject():
    parent, bars = sample()
    region = parent.details["stop_regions"]["sweep"] | dict(
        known_at=parent.inversion_time + timedelta(minutes=5)
    )
    future = replace(parent, details=parent.details | dict(stop_regions={"sweep": region}))
    with pytest.raises(ValueError, match="future"):
        regionalize(future, bars, SPEC, "sweep")
    with pytest.raises(ValueError, match="observed"):
        regionalize(parent, bars[:25], SPEC, "sweep")
    with pytest.raises(ValueError, match="declared"):
        regionalize(parent, bars, SPEC, "ifvg")


def test_public_entry_reason_identifies_actual_ordinary_fvg_sequence_and_fill():
    setup, _ = sample()
    note = entry_reason(setup, 107.25)
    assert "ordinary FVG" in note
    assert "IFVG" not in note
    assert "95" in note and "105" in note and "101" in note and "106" in note
    assert "107.25" in note
    assert "MSS" in note and "H1" in note and "open M5" in note
    for key in ("sweep_time", "mss_time", "fvg_time", "inversion_time"):
        assert getattr(setup, key).isoformat() in note
